"""
Unified Orchestration endpoint — POST /api/v1/assist (Phase 9).
Coordinates Edge AI perception, Spatial Memory, OCR, Grounded AI Reasoning,
and Response Safety Validation with partial-success support.
"""
from fastapi import APIRouter

from app.schemas.reasoning import AssistRequest, AssistResponse
from app.services.orchestration import orchestration_service
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Orchestration"])


@router.post(
    "/assist",
    response_model=AssistResponse,
    summary="Unified multimodal assistance orchestration endpoint",
    description=(
        "Coordinates Edge AI perception, Spatial Memory search, OCR, Grounded AI reasoning, "
        "and Response Safety validation in one request. Supports partial success when "
        "individual modules fail or are in standby mode."
    ),
)
async def assist(req: AssistRequest) -> AssistResponse:
    logger.info(
        "Assist orchestration: request_id=%s user_id=%s perception=%s ocr=%s memory=%s",
        req.request_id,
        req.user_id,
        req.run_perception,
        req.run_ocr,
        bool(req.memory_query_item),
    )
    return await orchestration_service.orchestrate_assist(req)
