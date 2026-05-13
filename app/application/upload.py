"""Ticket image upload use case (validate, persist under UPLOAD_DIR)."""

from pathlib import Path
from uuid import uuid4

import app.config as app_config

ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
CONTENT_TYPE_TO_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
ALLOWED_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
TICKET_IMAGE_SUBDIR = "tickets"


class InvalidImageFormatError(Exception):
    def __init__(self) -> None:
        self.allowed_types = sorted(ALLOWED_CONTENT_TYPES)


class ImageTooLargeError(Exception):
    def __init__(self, max_bytes: int) -> None:
        self.max_bytes = max_bytes


def _ext_from_content_type(content_type: str | None) -> str:
    if (
        content_type
        and content_type.split(";")[0].strip().lower() in CONTENT_TYPE_TO_EXT
    ):
        return CONTENT_TYPE_TO_EXT[content_type.split(";")[0].strip().lower()]
    return ".jpg"


def _safe_ext(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ".jpg"
    ext = "." + filename.rsplit(".", 1)[-1].lower()
    return ext if ext in ALLOWED_EXTENSIONS else ".jpg"


def save_ticket_image(
    *,
    raw_content_type: str | None,
    original_filename: str | None,
    content: bytes,
) -> dict[str, str]:
    """
    Validate type and size, write under UPLOAD_DIR/tickets/.
    Returns {"url": ...}.
    """
    content_type = (raw_content_type or "").split(";")[0].strip().lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise InvalidImageFormatError

    if len(content) > app_config.UPLOAD_TICKET_IMAGE_MAX_BYTES:
        raise ImageTooLargeError(app_config.UPLOAD_TICKET_IMAGE_MAX_BYTES)

    ext = _ext_from_content_type(raw_content_type) or _safe_ext(
        original_filename
    )
    filename = f"ticket_{uuid4().hex}{ext}"
    subdir = Path(app_config.UPLOAD_DIR) / TICKET_IMAGE_SUBDIR
    subdir.mkdir(parents=True, exist_ok=True)
    target = subdir / filename
    target.write_bytes(content)

    return {"url": f"/uploads/{TICKET_IMAGE_SUBDIR}/{filename}"}
