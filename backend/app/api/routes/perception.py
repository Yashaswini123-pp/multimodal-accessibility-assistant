"""
Perception endpoints:
  POST /api/v1/perception        — base64 JSON camera frame
  POST /api/v1/perception/upload — multipart/form-data image upload with strict file validation
"""
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.config import settings
from app.schemas.perception import PerceptionRequest, PerceptionResponse
from app.services.orchestration import orchestration_service
from app.utils.image_utils import validate_image_bytes
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Perception"])


@router.post(
    "/perception",
    response_model=PerceptionResponse,
    summary="Process a base64 camera frame through Edge AI perception",
    description=(
        "Submit a base64-encoded JPEG/PNG/WEBP camera frame. "
        "Returns object detections, image quality warnings, depth uncertainty, and hazard flags. "
        "If Edge AI module (Member 2) is not installed, returns standby status with no detections."
    ),
)
async def process_perception(req: PerceptionRequest) -> PerceptionResponse:
    logger.info(
        "Perception request: request_id=%s user_id=%s",
        req.request_id, req.user_id,
    )
    return await orchestration_service.run_perception(req)


@router.post(
    "/perception/upload",
    response_model=PerceptionResponse,
    summary="Upload an image file for Edge AI perception",
    description="Accepts multipart/form-data JPEG/PNG/WEBP upload with size and content-type validation.",
)
async def upload_perception(
    user_id: str = Form(..., min_length=1, max_length=128),
    timestamp: int = Form(..., gt=0),
    confidence_threshold: float = Form(default=0.45, ge=0.0, le=1.0),
    enable_depth: bool = Form(default=False),
    file: UploadFile = File(...),
) -> PerceptionResponse:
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

    req = PerceptionRequest(
        user_id=cleaned_user,
        image_base64="multipart_upload_placeholder",
        timestamp=timestamp,
        confidence_threshold=confidence_threshold,
        enable_depth=enable_depth,
    )
    return await orchestration_service.run_perception(
        req,
        raw_bytes=raw_bytes,
        declared_content_type=file.content_type,
    )
