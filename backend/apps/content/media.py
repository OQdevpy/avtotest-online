"""Savol rasmlari, audiosi va videosi.

Rasmlar har doim WebP'da saqlanadi — mobil ilova va web bir xil formatni
kutadi, hajmi ham kichik. Fayl nomiga qisqa tasodifiy qo'shimcha qo'shiladi,
shuning uchun rasm almashtirilganda mijozdagi kesh yangilanadi.
"""

import secrets
from pathlib import Path

from django.conf import settings
from PIL import Image, UnidentifiedImageError

IMAGE_DIR = "images"
AUDIO_DIR = "audio"
VIDEO_DIR = "videos"
WEBP_QUALITY = 85
AUDIO_EXTENSIONS = {".mp3", ".m4a", ".aac", ".ogg", ".wav"}
# Telefonlar ikkalasini ham o'ynaydi; .mov — iPhone'da olingan video.
VIDEO_EXTENSIONS = {".mp4", ".m4v", ".mov", ".webm"}


class UnreadableImage(Exception):
    """Fayl rasm emas yoki ochib bo'lmaydi."""


class UnsupportedAudio(Exception):
    """Audio kengaytmasi qo'llab-quvvatlanmaydi."""


class UnsupportedVideo(Exception):
    """Video kengaytmasi qo'llab-quvvatlanmaydi."""


def media_path(relative: str) -> Path:
    return Path(settings.MEDIA_ROOT) / relative


def unique_name(stem: str) -> str:
    """Kesh yangilanishi uchun nomga qisqa tasodifiy qo'shimcha."""
    return f"{stem}_{secrets.token_hex(3)}"


def to_webp(source, dest_stem: str, max_side: int | None = None) -> str:
    """Rasmni WebP qilib `media/images/` ga yozadi va nisbiy yo'lni qaytaradi.

    `max_side` berilsa, katta rasm shu o'lchamgacha kichraytiriladi (nisbat saqlanadi).
    """
    target_dir = media_path(IMAGE_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)
    relative = f"{IMAGE_DIR}/{dest_stem}.webp"
    try:
        with Image.open(source) as image:
            image = image.convert("RGB")
            if max_side:
                image.thumbnail((max_side, max_side))
            image.save(media_path(relative), "WEBP", quality=WEBP_QUALITY)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise UnreadableImage("Faylni rasm sifatida o'qib bo'lmadi.") from exc
    return relative


def _save_as_is(source, directory: str, dest_stem: str, extension: str) -> str:
    target_dir = media_path(directory)
    target_dir.mkdir(parents=True, exist_ok=True)
    relative = f"{directory}/{dest_stem}{extension}"
    with media_path(relative).open("wb") as handle:
        for chunk in source.chunks():
            handle.write(chunk)
    return relative


def save_audio(source, dest_stem: str, original_name: str) -> str:
    """Audio faylni `media/audio/` ga yozadi va nisbiy yo'lni qaytaradi."""
    extension = Path(original_name).suffix.lower()
    if extension not in AUDIO_EXTENSIONS:
        raise UnsupportedAudio(
            f"Qo'llab-quvvatlanadigan kengaytmalar: {', '.join(sorted(AUDIO_EXTENSIONS))}"
        )
    return _save_as_is(source, AUDIO_DIR, dest_stem, extension)


def save_video(source, dest_stem: str, original_name: str) -> str:
    """Video faylni `media/videos/` ga o'zgartirmasdan yozadi (vertikal ham, gorizontal ham)."""
    extension = Path(original_name).suffix.lower()
    if extension not in VIDEO_EXTENSIONS:
        raise UnsupportedVideo(
            f"Qo'llab-quvvatlanadigan kengaytmalar: {', '.join(sorted(VIDEO_EXTENSIONS))}"
        )
    return _save_as_is(source, VIDEO_DIR, dest_stem, extension)


IMAGE_SUFFIXES = {".webp", ".png", ".jpg", ".jpeg", ".gif"}


def normalize_media_path(value: str) -> str:
    """Admin'dan nusxalangan rasm manzilini `images/...` ko'rinishiga keltiradi.

    `https://admin.prava777.uz/media/images/a.webp`, `/media/images/a.webp`,
    `media/images/a.webp` va `images/a.webp` — hammasi `images/a.webp` bo'ladi.
    """
    value = (value or "").strip().strip('"').strip("'").split("?")[0].split("#")[0]
    marker = "/" + settings.MEDIA_URL.strip("/") + "/"
    if marker in value:
        value = value.split(marker, 1)[1]
    value = value.lstrip("/")
    prefix = settings.MEDIA_URL.strip("/") + "/"
    if value.startswith(prefix):
        value = value[len(prefix):]
    return value


def remove_quietly(relative: str) -> None:
    """Eski faylni o'chiradi; yo'q bo'lsa jim o'tadi."""
    if not relative:
        return
    try:
        media_path(relative).unlink(missing_ok=True)
    except OSError:
        pass
