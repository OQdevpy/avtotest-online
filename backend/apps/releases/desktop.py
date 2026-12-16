"""Desktop ilovalar uchun avtomatik yangilanish fayllari (electron-updater, generic).

Shef .exe ni admin paneldan bo'laklab yuklaydi (nginx 50 MB cheklovi tufayli),
`finish` da fayl tekshiriladi (Windows PE, nom, versiya), `media/desktop/<app>/`
ga ko'chiriladi va `latest.yml` (versiya, sha512, hajm) yoziladi. Joriy va
bitta oldingi o'rnatuvchi qoladi, eskilari o'chiriladi.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import uuid
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .models import DesktopApp, DesktopRelease, parse_version

PRODUCT = {DesktopApp.STUDENT: "Avto Quiz", DesktopApp.TEACHER: "Avto Teacher"}
MAX_SIZE = 400 * 1024 * 1024
CHUNK_MAX = 25 * 1024 * 1024
KEEP = 2
NAME_RE = re.compile(r"^[A-Za-z0-9 ._()-]{1,150}\.exe$")
VERSION_IN_NAME = re.compile(r"(\d+\.\d+\.\d+)\.exe$", re.I)


class DesktopError(Exception):
    pass


def root() -> Path:
    return Path(settings.MEDIA_ROOT) / "desktop"


def app_dir(app: str) -> Path:
    return root() / app


def _uploads() -> Path:
    path = root() / "_uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def published_version(app: str) -> str:
    try:
        text = (app_dir(app) / "latest.yml").read_text(encoding="utf-8")
    except OSError:
        return ""
    match = re.search(r"^version:\s*(\S+)", text, re.M)
    return match.group(1) if match else ""


def start_upload(app: str, file_name: str, size: int) -> dict:
    if app not in PRODUCT:
        raise DesktopError("Noma'lum ilova.")
    file_name = (file_name or "").strip()
    if not NAME_RE.match(file_name):
        raise DesktopError("Fayl nomi .exe bo'lishi va faqat lotin harf, raqam, bo'sh joy, . _ - dan iborat bo'lishi kerak.")
    if not file_name.startswith(PRODUCT[app]):
        raise DesktopError(f"Bu fayl {PRODUCT[app]} o'rnatuvchisi emas (nomi «{PRODUCT[app]} Setup X.Y.Z.exe» bo'lishi kerak).")
    match = VERSION_IN_NAME.search(file_name)
    if not match:
        raise DesktopError("Fayl nomida versiya yo'q (masalan: «Avto Quiz Setup 2.1.7.exe»).")
    if not 1024 * 1024 <= int(size) <= MAX_SIZE:
        raise DesktopError("Fayl hajmi noto'g'ri.")
    version = match.group(1)
    current = published_version(app)
    if current and parse_version(version) <= parse_version(current):
        raise DesktopError(f"Serverda {current} turibdi — yangi versiya undan katta bo'lishi kerak.")
    upload_id = uuid.uuid4().hex
    meta = {"app": app, "file_name": file_name, "size": int(size), "version": version}
    (_uploads() / f"{upload_id}.json").write_text(json.dumps(meta), encoding="utf-8")
    (_uploads() / f"{upload_id}.part").write_bytes(b"")
    return {"upload_id": upload_id, "version": version, "chunk_size": 20 * 1024 * 1024}


def _meta(upload_id: str) -> tuple[dict, Path]:
    if not re.fullmatch(r"[0-9a-f]{32}", upload_id or ""):
        raise DesktopError("Yuklash topilmadi.")
    meta_path = _uploads() / f"{upload_id}.json"
    part = _uploads() / f"{upload_id}.part"
    if not meta_path.exists() or not part.exists():
        raise DesktopError("Yuklash topilmadi yoki muddati o'tgan.")
    return json.loads(meta_path.read_text(encoding="utf-8")), part


def add_chunk(upload_id: str, offset: int, chunk) -> int:
    meta, part = _meta(upload_id)
    have = part.stat().st_size
    if int(offset) != have:
        raise DesktopError(f"Bo'lak tartibi buzildi (kutilgan joy: {have}).")
    if chunk.size > CHUNK_MAX or have + chunk.size > meta["size"]:
        raise DesktopError("Bo'lak hajmi noto'g'ri.")
    with part.open("ab") as out:
        for piece in chunk.chunks():
            out.write(piece)
    return part.stat().st_size


def finish(upload_id: str, user) -> DesktopRelease:
    meta, part = _meta(upload_id)
    if part.stat().st_size != meta["size"]:
        raise DesktopError("Fayl to'liq yuklanmadi.")
    with part.open("rb") as f:
        if f.read(2) != b"MZ":
            raise DesktopError("Bu Windows dasturi (.exe) emas.")
    digest = hashlib.sha512()
    with part.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    sha512 = base64.b64encode(digest.digest()).decode()

    app, version, name = meta["app"], meta["version"], meta["file_name"]
    current = published_version(app)
    if current and parse_version(version) <= parse_version(current):
        raise DesktopError(f"Serverda {current} turibdi — yangi versiya undan katta bo'lishi kerak.")
    target = app_dir(app)
    target.mkdir(parents=True, exist_ok=True)
    shutil.move(str(part), target / name)
    (_uploads() / f"{upload_id}.json").unlink(missing_ok=True)

    release, _ = DesktopRelease.objects.update_or_create(
        app=app, version=version,
        defaults={"file_name": name, "size": meta["size"], "sha512": sha512, "uploaded_by": user},
    )
    write_latest(release)
    _prune(app)
    return release


def save_blockmap(app: str, version: str, upload) -> str:
    """`<o'rnatuvchi>.exe.blockmap` — differensial yangilanish uchun (gzip JSON, kichik)."""
    release = DesktopRelease.objects.filter(app=app, version=version).first()
    if release is None:
        raise DesktopError("Avval shu versiyaning .exe faylini yuklang.")
    if upload.size > 10 * 1024 * 1024:
        raise DesktopError("Blockmap fayli juda katta.")
    head = upload.read(2)
    upload.seek(0)
    if head != b"\x1f\x8b":
        raise DesktopError("Bu .blockmap fayli emas.")
    name = f"{release.file_name}.blockmap"
    target = app_dir(app) / name
    with (app_dir(app) / f"{name}.tmp").open("wb") as out:
        for piece in upload.chunks():
            out.write(piece)
    (app_dir(app) / f"{name}.tmp").replace(target)
    return name


def write_latest(release: DesktopRelease) -> None:
    """`latest.yml` ni vaqtinchalik fayl orqali yozadi — ilova chala faylni ko'rmaydi."""
    date = timezone.now().strftime("%Y-%m-%dT%H:%M:%S.000Z")
    text = (
        f"version: {release.version}\n"
        f"files:\n"
        f"  - url: {release.file_name}\n"
        f"    sha512: {release.sha512}\n"
        f"    size: {release.size}\n"
        f"path: {release.file_name}\n"
        f"sha512: {release.sha512}\n"
        f"releaseDate: '{date}'\n"
    )
    target = app_dir(release.app)
    tmp = target / "latest.yml.tmp"
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(target / "latest.yml")


def _prune(app: str) -> None:
    exes = sorted(app_dir(app).glob("*.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in exes[KEEP:]:
        old.unlink(missing_ok=True)
        Path(f"{old}.blockmap").unlink(missing_ok=True)


def status() -> list[dict]:
    rows = []
    for app in DesktopApp:
        latest = DesktopRelease.objects.filter(app=app, version=published_version(app)).first()
        rows.append({
            "app": app.value, "label": app.label, "product": PRODUCT[app],
            "published": published_version(app),
            "url": f"/media/desktop/{app.value}/",
            "file_name": latest.file_name if latest else "",
            "blockmap": bool(latest and (app_dir(app) / f"{latest.file_name}.blockmap").exists()),
            "uploaded_at": latest.created_at.isoformat() if latest else None,
            "history": [{"version": r.version, "file_name": r.file_name, "size": r.size,
                         "created_at": r.created_at.isoformat()}
                        for r in DesktopRelease.objects.filter(app=app)[:10]],
        })
    return rows
