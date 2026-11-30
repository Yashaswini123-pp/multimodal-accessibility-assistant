"""
Grounded AI Reasoning Service — Phase 7.

Builds a structured evidence context from available sensor outputs and generates
a grounded natural-language answer. All claims are traceable to evidence sources.
"""
from __future__ import annotations

import time
from typing import Optional

from app.integrations.ai_provider import IAIProvider, get_ai_provider
from app.safety.evidence_checker import evidence_checker
from app.safety.uncertainty import (
    phrase_confidence,
    phrase_distance,
    phrase_memory_age,
    phrase_ocr_confidence,
)
from app.schemas.ocr import OCRStatus
from app.schemas.reasoning import (
    ClaimSupportLevel,
    EvidenceBundle,
    ReasoningClaim,
    ReasoningResponse,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ReasoningService:
    """
    Grounded reasoning service. Uses configured AI provider (or injected provider)
    and validates every response via EvidenceChecker.
    """

    def __init__(self, provider: Optional[IAIProvider] = None) -> None:
        self._injected_provider = provider

    def _get_provider(self) -> IAIProvider:
        return self._injected_provider or get_ai_provider()

    async def answer(
        self,
        request_id: str,
        user_id: str,
        question: str,
        evidence: EvidenceBundle,
        timestamp: Optional[int] = None,
    ) -> ReasoningResponse:
        ts = timestamp or int(time.time() * 1000)
        provider = self._get_provider()
        provider_name = provider.__class__.__name__

        # 1. Build grounded context from evidence tailored to question
        context, claims, evidence_sources, uncertainty_note = self._build_context(question, evidence)

        # 2. Build system prompt
        prompt = (
            "You are a hallucination-safe accessibility assistant for visually impaired users. "
            "Answer the user question using ONLY the verified evidence below. "
            "Never invent objects, distances, locations, OCR text, or navigation instructions. "
            "Distinguish direct observations from past memory records and uncertain detections.\n\n"
            f"User Question: {question}"
        )

        # 3. Generate response via provider, falling back cleanly on provider errors
        provider_error_note: Optional[str] = None
        try:
            raw_answer = await provider.generate(prompt=prompt, context=context)
        except Exception as exc:
            logger.error("AI provider generation failed: %s", exc, exc_info=True)
            raw_answer = context
            provider_name = f"{provider_name}->OfflineFallback"
            provider_error_note = f"External AI provider unavailable ({type(exc).__name__}); returned grounded evidence summary."

        # 4. Run response through evidence/safety checker
        depth_available = any(
            d.estimated_distance_meters is not None
            for d in evidence.detections
        )
        validation = evidence_checker.validate_response(
            response_text=raw_answer,
            detections=evidence.detections,
            ocr_result=evidence.ocr_result,
            memory_results=evidence.memory_results,
            hazard_flags=evidence.hazard_flags,
            depth_available=depth_available,
        )

        if provider_error_note:
            uncertainty_note = (
                f"{provider_error_note} {uncertainty_note}" if uncertainty_note else provider_error_note
            )

        return ReasoningResponse(
            request_id=request_id,
            user_id=user_id,
            answer=validation["safe_response"],
            claims=claims,
            rejected_claims=validation["rejected_claims"],
            contradictions=validation["contradictions"],
            evidence_sources=evidence_sources,
            uncertainty_note=uncertainty_note,
            reasoning_provider=provider_name,
            safety_validation_status=validation["validation_status"],
            timestamp=ts,
        )

    def _build_context(
        self,
        question: str,
        evidence: EvidenceBundle,
    ) -> tuple[str, list[ReasoningClaim], list[str], Optional[str]]:
        """
        Convert structured evidence into a grounded natural-language summary.
        Returns (context_text, claims, evidence_sources, uncertainty_note).
        """
        parts: list[str] = []
        claims: list[ReasoningClaim] = []
        evidence_sources: list[str] = []
        uncertainty_parts: list[str] = []

        depth_available = any(
            d.estimated_distance_meters is not None for d in evidence.detections
        )

        # --- Detections ---
        if evidence.detections:
            det_lines: list[str] = []
            for det in evidence.detections:
                dist_phrase = phrase_distance(det.estimated_distance_meters, depth_available)
                conf_phrase = phrase_confidence(det.confidence)
                rel_note = ""
                if det.estimated_distance_meters is None and getattr(det, "relative_depth", None):
                    rel_val = getattr(det.relative_depth, "value", str(det.relative_depth))
                    if rel_val != "unknown":
                        rel_note = f" (appears relatively {rel_val.replace('_', ' ')})"
                line = f"- '{det.label}' is visible in the image {conf_phrase}, {dist_phrase}{rel_note}."
                det_lines.append(line)
                src = f"edge_ai:detection:{det.label}:{det.confidence:.2f}"
                evidence_sources.append(src)
                claims.append(ReasoningClaim(
                    claim=f"'{det.label}' is visible in the image.",
                    support_level=ClaimSupportLevel.GROUNDED,
                    evidence_sources=[src],
                ))
            parts.append("Direct observations from camera perception:\n" + "\n".join(det_lines))
        else:
            uncertainty_parts.append("No objects were detected in the current perception evidence.")

        # --- Image quality warnings ---
        if evidence.image_quality_warnings:
            warn_str = ", ".join(
                getattr(w, "value", str(w)) for w in evidence.image_quality_warnings
            )
            parts.append(f"Image quality warnings: {warn_str}. Detection reliability may be reduced.")
            evidence_sources.append("edge_ai:image_quality")
            claims.append(ReasoningClaim(
                claim=f"Image quality warnings reported: {warn_str}.",
                support_level=ClaimSupportLevel.GROUNDED,
                evidence_sources=["edge_ai:image_quality"],
            ))

        # --- Hazard flags ---
        if evidence.hazard_flags:
            hazard_str = ", ".join(evidence.hazard_flags)
            parts.append(
                f"Items flagged for attention by hazard heuristics: {hazard_str}. "
                f"Note: these are detection flags, not autonomous navigation instructions."
            )
            evidence_sources.append("edge_ai:hazard_analysis")
            claims.append(ReasoningClaim(
                claim=f"Attention flags raised for: {hazard_str}.",
                support_level=ClaimSupportLevel.GROUNDED,
                evidence_sources=["edge_ai:hazard_analysis"],
            ))

        # --- OCR ---
        if evidence.ocr_result is not None:
            ocr = evidence.ocr_result
            conf_phrase = phrase_ocr_confidence(ocr.overall_confidence)
            evidence_sources.append(f"ocr:{ocr.ocr_engine}:{ocr.status.value}")

            if ocr.extracted_text:
                parts.append(
                    f"Extracted text ({conf_phrase}): \"{ocr.extracted_text}\""
                )
                claims.append(ReasoningClaim(
                    claim=f"Extracted text: \"{ocr.extracted_text}\".",
                    support_level=ClaimSupportLevel.GROUNDED,
                    evidence_sources=[f"ocr:{ocr.ocr_engine}:high_confidence"],
                ))
            if ocr.low_confidence_text:
                parts.append(
                    f"Uncertain low-confidence text (may be inaccurate — please move the camera closer): "
                    f"\"{ocr.low_confidence_text}\""
                )
                claims.append(ReasoningClaim(
                    claim=f"Uncertain text detected: \"{ocr.low_confidence_text}\".",
                    support_level=ClaimSupportLevel.UNCERTAIN,
                    evidence_sources=[f"ocr:{ocr.ocr_engine}:low_confidence"],
                ))
                uncertainty_parts.append(
                    "The text is unclear; please move the camera closer for higher confidence."
                )
            if not ocr.extracted_text and not ocr.low_confidence_text:
                if ocr.status == OCRStatus.ENGINE_ERROR:
                    uncertainty_parts.append(
                        f"OCR could not run ({ocr.processing_note or 'engine error'})."
                    )
                else:
                    uncertainty_parts.append("No readable text was extracted from the image.")
        else:
            uncertainty_parts.append("OCR evidence was not provided for this request.")

        # --- Spatial Memory ---
        if evidence.memory_results:
            now_ms = int(time.time() * 1000)
            mem_lines: list[str] = []
            for result in evidence.memory_results:
                node = result.node
                age_hours = max(0.0, (now_ms - node.last_observed_timestamp) / 3_600_000)
                age_phrase = phrase_memory_age(age_hours)
                loc_phrase = "an unknown location" if result.location_unknown else f"'{node.room_name}'"
                line = (
                    f"- '{node.label}' was {age_phrase} in {loc_phrase} "
                    f"(match confidence: {result.match_confidence:.0%}, source: {result.location_source.value})."
                )
                if result.staleness_note:
                    line += f" Note: {result.staleness_note}"
                mem_lines.append(line)
                src = f"spatial_memory:{node.id}"
                evidence_sources.append(src)
                support = (
                    ClaimSupportLevel.GROUNDED
                    if age_hours < 24 and not result.location_unknown
                    else ClaimSupportLevel.UNCERTAIN
                )
                claims.append(ReasoningClaim(
                    claim=f"'{node.label}' was last observed in {loc_phrase}.",
                    support_level=support,
                    evidence_sources=[src],
                ))
            parts.append("Past observations from spatial memory:\n" + "\n".join(mem_lines))
            uncertainty_parts.append(
                "Spatial memory reflects past observations, not confirmed current item locations."
            )
        else:
            uncertainty_parts.append("No spatial memory records matched this query.")

        # --- User context ---
        if evidence.user_context:
            parts.append(f"Additional user context provided: {evidence.user_context}")
            evidence_sources.append("user_context")

        if parts:
            context = "\n\n".join(parts)
        else:
            context = (
                "No sensor detections, OCR text, or spatial memory records are currently available "
                f"to answer: \"{question}\". Please capture a frame or check module status."
            )

        uncertainty_note = " ".join(uncertainty_parts) if uncertainty_parts else None
        return context, claims, evidence_sources, uncertainty_note


# Module-level singleton
reasoning_service = ReasoningService()
