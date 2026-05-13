"""Upload endpoints (e.g. ticket image).

Client resizes before upload; server only validates and stores.
"""

from fastapi import APIRouter, File, UploadFile

from app.application import upload as upload_app
from app.errors import api_error

router = APIRouter(tags=["Upload"])


@router.post("/ticket-image")
async def upload_ticket_image(
    file: UploadFile = File(
        ...,
        description="Image (JPEG/PNG/WebP); client resizes before upload",
    ),
):
    """
    Upload a ticket image. Returns URL path to use as ticket image_url.
    Max size: UPLOAD_TICKET_IMAGE_MAX_BYTES. Allowed: JPEG, PNG, WebP.
    """
    content = await file.read()
    try:
        return upload_app.save_ticket_image(
            raw_content_type=file.content_type,
            original_filename=file.filename,
            content=content,
        )
    except upload_app.InvalidImageFormatError as e:
        raise api_error(
            422,
            "INVALID_IMAGE_FORMAT",
            "Invalid image type.",
            details={"allowed_types": e.allowed_types},
        )
    except upload_app.ImageTooLargeError as e:
        raise api_error(
            422,
            "IMAGE_TOO_LARGE",
            "Image exceeds maximum allowed size.",
            details={"max_bytes": e.max_bytes},
        )
