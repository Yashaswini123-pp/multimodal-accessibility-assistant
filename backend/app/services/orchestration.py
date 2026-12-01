"""
API Orchestration Service — Phase 9.

Coordinates Edge AI perception, Spatial Memory, OCR, Grounded AI Reasoning,
and Response Safety Validation.

Implements:
  - Calling only the modules needed for each request (avoiding duplicate inference)
  - Concurrent async execution where modules are independent
  - Explicit per-module timeouts
  - Partial success (one failed module never breaks successful modules)
  - Honest status reporting
"""
from __future__ import annotations

import asyncio
import time
from typing import Optional

from app.config import settings
from app.integrations.edge_ai_adapter import edge_ai_adapter
from app.integrations.spatial_memory_adapter import spatial_memory_adapter
from app.schemas.memory import MemorySearchRequest, MemorySearchResponse
from app.schemas.ocr import OCRRequest, OCRResponse, OCRStatus
from app.schemas.perception import PerceptionRequest, PerceptionResponse
from app.schemas.reasoning import (
    AssistRequest,
    AssistResponse,
    EvidenceBundle,
    ModuleExecutionStatus,
    ReasoningRequest,
    ReasoningResponse,
)
from app.services.ocr_service import ocr_service
from app.services.reasoning_service import reasoning_service
from app.utils.image_utils import decode_base64_bytes_safe, validate_image_bytes
from app.utils.logging import get_logger

logger = get_logger(__name__)


class OrchestrationService:
    """
    Master orchestrator. Coordinates modules cleanly without duplicating their logic.
    """

    EDGE_AI_TIMEOUT = 10.0
    SPATIAL_MEMORY_TIMEOUT = 5.0
    OCR_TIMEOUT = 8.0
    REASONING_TIMEOUT = 15.0

    async def run_perception(
        self,
        req: PerceptionRequest,
        raw_bytes: Optional[bytes] = None,
        declared_content_type: Optional[str] = None,
    ) -> PerceptionResponse:
        """Process a camera frame (base64 or raw uploaded bytes) through Edge AI."""
        ts = int(time.time() * 1000)

        if raw_bytes is not None:
            is_valid, validation_error = validate_image_bytes(
                raw_bytes,
                max_size=settings.MAX_IMAGE_SIZE_BYTES,
                allowed_types=settings.ALLOWED_IMAGE_TYPES,
                declared_content_type=declared_content_type,
            )
            image_bytes = raw_bytes if is_valid else b""
            err_msg = None if is_valid else validation_error
        else:
            image_bytes, err_msg = self._decode_validate_image(req.image_base64)

        if err_msg:
            return PerceptionResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                detections=[],
                edge_ai_status="error",
                edge_ai_note=err_msg,
                timestamp=ts,
            )

        try:
            result = await asyncio.wait_for(
                edge_ai_adapter.process_perception_request(req, image_bytes),
                timeout=self.EDGE_AI_TIMEOUT,
            )
        except asyncio.TimeoutError:
            logger.error("Edge AI timed out after %.1fs", self.EDGE_AI_TIMEOUT)
            result = {
                "detections": [],
                "image_quality_warnings": [],
                "hazard_flags": [],
                "hazard_analysis": [],
                "depth_available": False,
                "inference_latency_ms": None,
                "edge_ai_status": "error",
                "edge_ai_note": f"Edge AI module timed out after {self.EDGE_AI_TIMEOUT}s.",
            }

        return PerceptionResponse(
            request_id=req.request_id,
            user_id=req.user_id,
            detections=result["detections"],
            image_quality_warnings=result["image_quality_warnings"],
            hazard_flags=result["hazard_flags"],
            hazard_analysis=result.get("hazard_analysis", []),
            depth_available=result.get("depth_available", False),
            edge_ai_status=result["edge_ai_status"],
            edge_ai_note=result.get("edge_ai_note"),
            inference_latency_ms=result.get("inference_latency_ms"),
            timestamp=ts,
        )

    async def run_ocr(
        self,
        req: OCRRequest,
        raw_bytes: Optional[bytes] = None,
        declared_content_type: Optional[str] = None,
    ) -> OCRResponse:
        """Run OCR on base64 or raw uploaded bytes."""
        if raw_bytes is not None:
            is_valid, validation_error = validate_image_bytes(
                raw_bytes,
                max_size=settings.MAX_IMAGE_SIZE_BYTES,
                allowed_types=settings.ALLOWED_IMAGE_TYPES,
                declared_content_type=declared_content_type,
            )
            image_bytes = raw_bytes if is_valid else b""
            err_msg = None if is_valid else validation_error
        else:
            image_bytes, err_msg = self._decode_validate_image(req.image_base64)

        if err_msg:
            return OCRResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                status=OCRStatus.UNREADABLE,
                processing_note=err_msg,
                ocr_engine=ocr_service.engine_name,
                timestamp=int(time.time() * 1000),
            )

        try:
            return await asyncio.wait_for(
                ocr_service.extract_text(
                    image_bytes=image_bytes,
                    user_id=req.user_id,
                    request_id=req.request_id,
                    language_hint=req.language_hint or "en",
                    timestamp=req.timestamp,
                ),
                timeout=self.OCR_TIMEOUT,
            )
        except asyncio.TimeoutError:
            logger.error("OCR timed out after %.1fs", self.OCR_TIMEOUT)
            return OCRResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                status=OCRStatus.ENGINE_ERROR,
                processing_note=f"OCR timed out after {self.OCR_TIMEOUT}s. Try again.",
                ocr_engine=ocr_service.engine_name,
                timestamp=int(time.time() * 1000),
            )

    async def run_memory_search(self, req: MemorySearchRequest) -> MemorySearchResponse:
        """Search spatial memory for a personal item."""
        try:
            return await asyncio.wait_for(
                spatial_memory_adapter.search(req),
                timeout=self.SPATIAL_MEMORY_TIMEOUT,
            )
        except asyncio.TimeoutError:
            logger.error("Spatial memory timed out after %.1fs", self.SPATIAL_MEMORY_TIMEOUT)
            return MemorySearchResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                item_label=req.item_label,
                results=[],
                spatial_memory_status="error",
                spatial_memory_note=f"Spatial memory timed out after {self.SPATIAL_MEMORY_TIMEOUT}s.",
                timestamp=int(time.time() * 1000),
            )

    async def run_reasoning(self, req: ReasoningRequest) -> ReasoningResponse:
        """Run grounded reasoning over assembled evidence."""
        try:
            return await asyncio.wait_for(
                reasoning_service.answer(
                    request_id=req.request_id,
                    user_id=req.user_id,
                    question=req.question,
                    evidence=req.evidence,
                    timestamp=req.timestamp,
                ),
                timeout=self.REASONING_TIMEOUT,
            )
        except asyncio.TimeoutError:
            logger.error("Reasoning timed out after %.1fs", self.REASONING_TIMEOUT)
            return ReasoningResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                answer="The reasoning service timed out. Please try again.",
                uncertainty_note="Reasoning timed out — no answer could be generated.",
                reasoning_provider="timeout",
                safety_validation_status="blocked",
                timestamp=int(time.time() * 1000),
            )

    async def orchestrate_assist(self, req: AssistRequest) -> AssistResponse:
        """
        Unified orchestration workflow (Phase 9):
          1. Validate image once (no duplicate decoding/validation).
          2. Run requested perception, OCR, and memory search concurrently.
          3. Preserve partial results if any individual module errors or times out.
          4. Assemble EvidenceBundle from available outputs.
          5. Run Grounded Reasoning + Response Safety Validation.
        """
        now_ms = int(time.time() * 1000)
        module_statuses: list[ModuleExecutionStatus] = []

        # Validate image once if needed by perception or OCR
        image_bytes: Optional[bytes] = None
        image_err: Optional[str] = None
        if (req.run_perception or req.run_ocr) and req.image_base64:
            image_bytes, image_err = self._decode_validate_image(req.image_base64)
            if image_err:
                image_bytes = None

        perception_resp: Optional[PerceptionResponse] = None
        ocr_resp: Optional[OCRResponse] = None
        memory_resp: Optional[MemorySearchResponse] = None

        async def _do_perception():
            t0 = time.monotonic()
            if not req.run_perception:
                return None, ModuleExecutionStatus(module="edge_ai", status="skipped")
            if not req.image_base64:
                return None, ModuleExecutionStatus(
                    module="edge_ai", status="skipped", error="No image provided."
                )
            if image_err or image_bytes is None:
                return (
                    PerceptionResponse(
                        request_id=req.request_id,
                        user_id=req.user_id,
                        detections=[],
                        edge_ai_status="error",
                        edge_ai_note=image_err,
                        timestamp=now_ms,
                    ),
                    ModuleExecutionStatus(
                        module="edge_ai",
                        status="error",
                        error=image_err,
                        latency_ms=(time.monotonic() - t0) * 1000,
                    ),
                )
            p_req = PerceptionRequest(
                request_id=req.request_id,
                user_id=req.user_id,
                image_base64=req.image_base64,
                timestamp=req.timestamp,
                enable_depth=req.enable_depth,
                confidence_threshold=req.confidence_threshold,
            )
            res = await self.run_perception(p_req, raw_bytes=image_bytes)
            st = "ok" if res.edge_ai_status == "live" else res.edge_ai_status
            return res, ModuleExecutionStatus(
                module="edge_ai",
                status=st,
                error=res.edge_ai_note if res.edge_ai_status == "error" else None,
                latency_ms=(time.monotonic() - t0) * 1000,
            )

        async def _do_ocr():
            t0 = time.monotonic()
            if not req.run_ocr:
                return None, ModuleExecutionStatus(module="ocr", status="skipped")
            if not req.image_base64:
                return None, ModuleExecutionStatus(
                    module="ocr", status="skipped", error="No image provided."
                )
            if image_err or image_bytes is None:
                err_resp = OCRResponse(
                    request_id=req.request_id,
                    user_id=req.user_id,
                    status=OCRStatus.UNREADABLE,
                    processing_note=image_err,
                    ocr_engine=ocr_service.engine_name,
                    timestamp=now_ms,
                )
                return err_resp, ModuleExecutionStatus(
                    module="ocr",
                    status="error",
                    error=image_err,
                    latency_ms=(time.monotonic() - t0) * 1000,
                )
            o_req = OCRRequest(
                request_id=req.request_id,
                user_id=req.user_id,
                image_base64=req.image_base64,
                language_hint=req.language_hint,
                timestamp=req.timestamp,
            )
            res = await self.run_ocr(o_req, raw_bytes=image_bytes)
            st = "error" if res.status in (OCRStatus.ENGINE_ERROR, OCRStatus.UNREADABLE) else "ok"
            return res, ModuleExecutionStatus(
                module="ocr",
                status=st,
                error=res.processing_note if st == "error" else None,
                latency_ms=(time.monotonic() - t0) * 1000,
            )

        async def _do_memory():
            t0 = time.monotonic()
            if not req.memory_query_item:
                return None, ModuleExecutionStatus(module="spatial_memory", status="skipped")
            m_req = MemorySearchRequest(
                request_id=req.request_id,
                user_id=req.user_id,
                item_label=req.memory_query_item,
                target_room=req.target_room,
                timestamp=req.timestamp,
            )
            res = await self.run_memory_search(m_req)
            st = "ok" if res.spatial_memory_status == "live" else res.spatial_memory_status
            return res, ModuleExecutionStatus(
                module="spatial_memory",
                status=st,
                error=res.spatial_memory_note if res.spatial_memory_status == "error" else None,
                latency_ms=(time.monotonic() - t0) * 1000,
            )

        (p_out, p_status), (o_out, o_status), (m_out, m_status) = await asyncio.gather(
            _do_perception(),
            _do_ocr(),
            _do_memory(),
        )
        perception_resp = p_out
        ocr_resp = o_out
        memory_resp = m_out
        module_statuses.extend([p_status, o_status, m_status])

        # Build evidence bundle ONLY from available outputs
        evidence = EvidenceBundle(
            detections=perception_resp.detections if perception_resp else [],
            image_quality_warnings=perception_resp.image_quality_warnings if perception_resp else [],
            hazard_flags=perception_resp.hazard_flags if perception_resp else [],
            ocr_result=ocr_resp,
            memory_results=memory_resp.results if memory_resp else [],
            user_context=req.user_context,
        )

        # Grounded reasoning + safety validation
        r_t0 = time.monotonic()
        r_req = ReasoningRequest(
            request_id=req.request_id,
            user_id=req.user_id,
            question=req.question,
            evidence=evidence,
            timestamp=req.timestamp,
        )
        reasoning_resp = await self.run_reasoning(r_req)
        module_statuses.append(
            ModuleExecutionStatus(
                module="reasoning",
                status="error" if reasoning_resp.safety_validation_status == "blocked" else "ok",
                latency_ms=(time.monotonic() - r_t0) * 1000,
            )
        )

        executed_statuses = [s.status for s in module_statuses if s.status != "skipped"]
        if any(st in ("error", "timeout") for st in executed_statuses):
            if any(st in ("ok", "standby") for st in executed_statuses):
                overall_status = "partial_success"
            else:
                overall_status = "error"
        else:
            overall_status = "success"

        return AssistResponse(
            request_id=req.request_id,
            user_id=req.user_id,
            overall_status=overall_status,
            perception=perception_resp,
            ocr=ocr_resp,
            memory=memory_resp,
            reasoning=reasoning_resp,
            module_statuses=module_statuses,
            timestamp=now_ms,
        )

    def _decode_validate_image(self, image_base64: str) -> tuple[bytes, Optional[str]]:
        """
        Safely decode base64 image and validate size/type.
        Returns (image_bytes, None) on success, (b'', error_message) on failure.
        """
        image_bytes, dec_err = decode_base64_bytes_safe(
            image_base64, max_bytes=settings.MAX_IMAGE_SIZE_BYTES
        )
        if dec_err:
            return b"", dec_err

        is_valid, reason = validate_image_bytes(
            image_bytes,
            max_size=settings.MAX_IMAGE_SIZE_BYTES,
            allowed_types=settings.ALLOWED_IMAGE_TYPES,
        )
        if not is_valid:
            return b"", reason

        return image_bytes, None


# Module-level singleton
orchestration_service = OrchestrationService()
