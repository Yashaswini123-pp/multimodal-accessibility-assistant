"""
Edge AI Adapter — Phase 4.

STATUS: INTERFACE + TEST DOUBLE (Member 2's edge-ai module is not yet committed).

This adapter defines the clean interface that the backend expects from Member 2.
When Member 2's module becomes available:
  1. Install / mount the edge_ai Python package or service.
  2. Ensure `edge_ai.inference.PerceptionEngine` implements `IEdgeAIModule`.
  3. Keep the EdgeAIAdapter public interface unchanged.

IMPORTANT: The test double NEVER fabricates detections. It returns an empty list
with a clear status note, so the orchestration layer can report
"edge_ai_status: standby" honestly to the frontend.
"""
from __future__ import annotations

import asyncio
import time
from typing import Optional, Protocol

from app.schemas.perception import (
    DetectionResult,
    HazardAnalysisItem,
    ImageQualityWarning,
    PerceptionRequest,
    RelativeDepthLevel,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)


class IEdgeAIModule(Protocol):
    """
    Protocol (structural interface) that Member 2's edge-ai module must satisfy.
    The backend imports only this protocol, never concrete implementation internals.
    """

    def process_frame(
        self,
        image_bytes: bytes,
        confidence_threshold: float,
        enable_depth: bool,
    ) -> dict:
        """
        Returns a dict with keys:
          detections: list[dict]
          image_quality_warnings: list[str]
          hazard_flags: list[str]
          hazard_analysis: list[dict] (optional)
          depth_available: bool (optional)
          inference_latency_ms: float
        """
        ...


class EdgeAIAdapter:
    """
    Backend adapter for Member 2's Edge AI module.
    Attempts to load the real module; handles model-loading errors gracefully;
    falls back to a clearly labelled test double if module is unavailable.
    """

    def __init__(self, module: Optional[IEdgeAIModule] = None) -> None:
        self._module: Optional[IEdgeAIModule] = None
        self._status: str = "standby"
        self._note: str = "Edge AI module (Member 2) not yet integrated."
        if module is not None:
            self._module = module
            self._status = "live"
            self._note = "Edge AI module injected."
        else:
            self._try_load_real_module()

    def _try_load_real_module(self) -> None:
        """
        Attempt to import and initialize Member 2's edge_ai package.
        Handles both missing module (ImportError) and model-loading errors (Exception).
        """
        try:
            from edge_ai.inference import PerceptionEngine  # type: ignore[import]
            self._module = PerceptionEngine()
            self._status = "live"
            self._note = "Edge AI module loaded from edge_ai package."
            logger.info("Edge AI module loaded successfully.")
        except ImportError:
            logger.warning(
                "edge_ai package not found — using clearly labelled test double. "
                "No detections will be fabricated."
            )
            self._module = _TestDoubleEdgeAI()
            self._status = "standby"
            self._note = (
                "⚠ TEST DOUBLE ACTIVE: Edge AI module (Member 2) is not installed. "
                "This adapter returns no detections. No real perception is running."
            )
        except Exception as exc:
            # Handle model-loading errors cleanly without crashing the backend
            logger.error("Edge AI model failed to load: %s", exc, exc_info=True)
            self._module = None
            self._status = "error"
            self._note = f"Edge AI model loading failed: {type(exc).__name__}: {exc}"

    @property
    def status(self) -> str:
        return self._status

    @property
    def note(self) -> str:
        return self._note

    async def process_perception_request(
        self, req: PerceptionRequest, image_bytes: bytes
    ) -> dict:
        """
        Call the Edge AI module (real or test double) with the image bytes.
        Runs synchronous inference in a worker thread to avoid blocking the event loop.

        SAFETY: Object labels, confidences, bounding boxes, timestamps, image-quality
        warnings, depth uncertainty, and hazard analysis are preserved unchanged.
        """
        if self._module is None or self._status == "error":
            return {
                "detections": [],
                "image_quality_warnings": [],
                "hazard_flags": [],
                "hazard_analysis": [],
                "depth_available": False,
                "inference_latency_ms": None,
                "edge_ai_status": "error",
                "edge_ai_note": self._note,
            }

        t0 = time.monotonic()
        try:
            raw = await asyncio.to_thread(
                self._module.process_frame,
                image_bytes=image_bytes,
                confidence_threshold=req.confidence_threshold,
                enable_depth=req.enable_depth,
            )
        except Exception as exc:
            logger.error("Edge AI process_frame error: %s", exc, exc_info=True)
            return {
                "detections": [],
                "image_quality_warnings": [],
                "hazard_flags": [],
                "hazard_analysis": [],
                "depth_available": False,
                "inference_latency_ms": None,
                "edge_ai_status": "error",
                "edge_ai_note": f"Edge AI inference failed: {type(exc).__name__}",
            }

        elapsed = (time.monotonic() - t0) * 1000.0

        # Validate and coerce raw detections into typed schema objects
        typed_detections: list[DetectionResult] = []
        for raw_det in raw.get("detections", []):
            try:
                det_copy = dict(raw_det)
                # Preserve depth uncertainty cleanly
                if det_copy.get("estimatedDistanceMeters") is None and det_copy.get("estimated_distance_meters") is None:
                    if not det_copy.get("depthUncertaintyNote") and not det_copy.get("depth_uncertainty_note"):
                        rel = det_copy.get("relativeDepth") or det_copy.get("relative_depth") or RelativeDepthLevel.UNKNOWN
                        if rel != RelativeDepthLevel.UNKNOWN:
                            det_copy["depth_uncertainty_note"] = "Relative depth estimate only; exact distance unavailable."
                typed_detections.append(DetectionResult.model_validate(det_copy))
            except Exception as val_err:
                logger.warning("Skipping malformed detection from Edge AI: %s", val_err)

        typed_hazards: list[HazardAnalysisItem] = []
        for raw_haz in raw.get("hazard_analysis", []):
            try:
                typed_hazards.append(HazardAnalysisItem.model_validate(raw_haz))
            except Exception as haz_err:
                logger.warning("Skipping malformed hazard analysis item: %s", haz_err)

        depth_available = bool(
            raw.get("depth_available", False)
            or any(d.estimated_distance_meters is not None for d in typed_detections)
        )

        return {
            "detections": typed_detections,
            "image_quality_warnings": [
                ImageQualityWarning(w)
                for w in raw.get("image_quality_warnings", [])
                if w in ImageQualityWarning.__members__
            ],
            "hazard_flags": list(raw.get("hazard_flags", [])),
            "hazard_analysis": typed_hazards,
            "depth_available": depth_available,
            "inference_latency_ms": raw.get("inference_latency_ms", elapsed),
            "edge_ai_status": self._status,
            "edge_ai_note": self._note if self._status != "live" else None,
        }


class _TestDoubleEdgeAI:
    """
    ⚠ TEST DOUBLE — not a real Edge AI module.
    Returns empty detections. Used when Member 2's module is unavailable.
    """

    def process_frame(
        self,
        image_bytes: bytes,
        confidence_threshold: float,
        enable_depth: bool,
    ) -> dict:
        logger.debug(
            "[TEST DOUBLE] EdgeAI.process_frame called (image_bytes=%d bytes). "
            "Returning empty detections — no real inference performed.",
            len(image_bytes),
        )
        return {
            "detections": [],
            "image_quality_warnings": [],
            "hazard_flags": [],
            "hazard_analysis": [],
            "depth_available": False,
            "inference_latency_ms": 0.0,
        }


# Module-level singleton
edge_ai_adapter = EdgeAIAdapter()
