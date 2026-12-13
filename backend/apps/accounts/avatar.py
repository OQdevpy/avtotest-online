"""Profil rasmi: yuklangan rasm kvadratga kesiladi, 512 px JPEG qilinadi."""

from __future__ import annotations

import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

SIZE = 512
MAX_BYTES = 10 * 1024 * 1024


class AvatarError(ValueError):
    pass


def avatar_path(instance, filename: str) -> str:
    return f"avatars/{instance.pk}/{uuid.uuid4().hex[:12]}.jpg"


def process(upload) -> ContentFile:
    """Rasmni tekshiradi va 512×512 JPEG ga aylantiradi (EXIF burilishi hisobga olinadi)."""
    if upload.size > MAX_BYTES:
        raise AvatarError("Rasm 10 MB dan katta.")
    try:
        with Image.open(upload) as im:
            im = ImageOps.exif_transpose(im)
            im = ImageOps.fit(im.convert("RGB"), (SIZE, SIZE), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=85, optimize=True)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise AvatarError("Rasm fayli o'qilmadi.") from exc
    return ContentFile(buf.getvalue(), name="avatar.jpg")


def set_avatar(user, upload) -> None:
    content = process(upload)
    old = user.avatar.name if user.avatar else ""
    user.avatar.save("avatar.jpg", content, save=False)
    user.save(update_fields=["avatar"])
    if old:
        user.avatar.storage.delete(old)


def clear_avatar(user) -> None:
    if user.avatar:
        name = user.avatar.name
        user.avatar = ""
        user.save(update_fields=["avatar"])
        user.avatar.storage.delete(name)
