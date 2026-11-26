"""
Reasoning endpoints:
  POST /api/v1/reasoning/answer — Grounded AI reasoning from structured EvidenceBundle
  POST /api/v1/reasoning/vlm    — Frontend IBackendAdapter.queryCloudVLM compatibility endpoint
"""
import time

from fastapi import APIRouter

from app.schemas.reasoning import (
    AssistRequest,
    CloudVLMQueryRequest,
    CloudVLMQueryResponse,
    ReasoningRequest,
    ReasoningResponse,
)
from app.services.orchestration import orchestration_service
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/reasoning", tags=["Reasoning"])


@router.post(
    "/answer",
    response_model=ReasoningResponse,
    summary="Grounded AI reasoning from structured evidence",
    description=(
        "Submit a natural-language question along with an EvidenceBundle containing "
        "detection results, OCR output, spatial memory results, and optional user context. "
        "Returns a grounded answer, structured claims with support levels, contradictions, and "
        "any claims rejected by the hallucination safety layer."
    ),
)
async def reasoning_answer(req: ReasoningRequest) -> ReasoningResponse:
    logger.info(
        "Reasoning request: request_id=%s user_id=%s question=%s",
        req.request_id, req.user_id, req.question[:60],
    )
    return await orchestration_service.run_reasoning(req)


@router.post(
    "/vlm",
    response_model=CloudVLMQueryResponse,
    summary="Frontend IBackendAdapter.queryCloudVLM compatible endpoint",
    description="Runs orchestrated perception + OCR + grounded reasoning for a frontend prompt and optional frame.",
)
async def query_cloud_vlm(req: CloudVLMQueryRequest) -> CloudVLMQueryResponse:
    t0 = time.monotonic()
    assist_req = AssistRequest(
        request_id=req.request_id,
        user_id=req.user_id,
        question=req.prompt,
        image_base64=req.frame_base64,
        run_perception=bool(req.frame_base64),
        run_ocr=bool(req.frame_base64),
        timestamp=req.timestamp,
    )
    assist_res = await orchestration_service.orchestrate_assist(assist_req)
    latency_ms = round((time.monotonic() - t0) * 1000.0, 2)

    # Confidence reflects grounded claim ratio conservatively
    claims = assist_res.reasoning.claims
    if claims:
        grounded_count = sum(1 for c in claims if c.support_level.value == "grounded")
        conf = round(grounded_count / len(claims), 3)
    else:
        conf = 0.0

    return CloudVLMQueryResponse(
        text=assist_res.reasoning.answer,
        confidence=conf,
        latencyMs=latency_ms,
        safety_validation_status=assist_res.reasoning.safety_validation_status,
        reasoning_provider=assist_res.reasoning.reasoning_provider,
        uncertainty_note=assist_res.reasoning.uncertainty_note,
    )
