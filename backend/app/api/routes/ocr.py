"""
OCR endpoints:
  POST /api/v1/ocr/read   — base64 JSON image
  POST /api/v1/ocr/upload — multipart/form-data image upload with strict file validation
"""
import time
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.config import settings
from app.schemas.ocr import OCRRequest, OCRResponse
from app.services.orchestration import orchestration_service
from app.utils.image_utils import validate_image_bytes
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/ocr", tags=["OCR"])


@router.post(
    "/read",
    response_model=OCRResponse,
    summary="Extract text from a base64 camera image",
    description=(
        "Submit a base64-encoded JPEG/PNG/WEBP image to extract visible text. "
        "Returns extracted_text (high confidence) and low_confidence_text (uncertain) separately. "
        "Preserves reading order and never invents unreadable text."
    ),
)
async def ocr_read(req: OCRRequest) -> OCRResponse:
    logger.info(
        "OCR request: request_id=%s user_id=%s lang=%s",
        req.request_id, req.user_id, req.language_hint,
    )
    return await orchestration_service.run_ocr(req)


@router.post(
    "/upload",
    response_model=OCRResponse,
    summary="Upload an image file for OCR extraction",
    description="Accepts multipart/form-data JPEG/PNG/WEBP upload with file-size and content-type validation.",
)
async def ocr_upload(
    user_id: str = Form(..., min_length=1, max_length=128),
    language_hint: str = Form(default="en", max_length=10),
    timestamp: Optional[int] = Form(default=None, gt=0),
    file: UploadFile = File(...),
) -> OCRResponse:
    cleaned_user = user_id.strip()
    if not cleaned_user:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="user_id must not be empty.",
        )

    raw_bytes = await file.read(settings.MAX_IMAGE_SIZE_BYTES + 1)
    if len(raw_bytes) > settings.MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Uploaded file exceeds maximum allowed size of {settings.MAX_IMAGE_SIZE_BYTES} bytes.",
        )

    is_valid, reason = validate_image_bytes(
        raw_bytes,
        max_size=settings.MAX_IMAGE_SIZE_BYTES,
        allowed_types=settings.ALLOWED_IMAGE_TYPES,
        declared_content_type=file.content_type or "application/octet-stream",
    )
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
            if "content type" in reason.lower() or "image type" in reason.lower()
            else status.HTTP_400_BAD_REQUEST,
            detail=reason,
        )

    ts = timestamp if timestamp is not None else int(time.time() * 1000)
    req = OCRRequest(
        user_id=cleaned_user,
        image_base64="multipart_upload_placeholder",
        language_hint=language_hint,
        timestamp=ts,
    )
    return await orchestration_service.run_ocr(
        req,
        raw_bytes=raw_bytes,
        declared_content_type=file.content_type,
    )
