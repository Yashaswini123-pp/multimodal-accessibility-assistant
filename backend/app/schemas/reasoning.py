"""
Reasoning & Orchestration schemas — grounded AI reasoning and unified assist flow.
"""
from __future__ import annotations

import time
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from app.schemas.perception import DetectionResult, ImageQualityWarning, PerceptionResponse
from app.schemas.memory import MemorySearchResult, MemorySearchResponse
from app.schemas.ocr import OCRResponse


class EvidenceBundle(BaseModel):
    """
    All available evidence for the reasoning service.
    Only fields with actual data should be populated.
    Missing fields are treated as 'no evidence available' — not as absence of objects.
    """
    detections: list[DetectionResult] = Field(default_factory=list)
    image_quality_warnings: list[ImageQualityWarning] = Field(default_factory=list)
    hazard_flags: list[str] = Field(default_factory=list)
    ocr_result: Optional[OCRResponse] = None
    memory_results: list[MemorySearchResult] = Field(default_factory=list)
    user_context: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Additional user-supplied context (voice command, natural language query)."
    )


class ReasoningRequest(BaseModel):
    """
    Request for grounded AI reasoning.
    The reasoning engine must only use evidence in the provided EvidenceBundle.
    """
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Natural language question from the user."
    )
    evidence: EvidenceBundle
    timestamp: int = Field(..., gt=0)

    @field_validator("user_id", "question", "request_id")
    @classmethod
    def non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class ClaimSupportLevel(str, Enum):
    GROUNDED = "grounded"       # Directly supported by evidence
    INFERRED = "inferred"       # Plausible inference from evidence; must be labelled
    UNCERTAIN = "uncertain"     # Insufficient evidence; presented with caveat
    UNSUPPORTED = "unsupported" # Claim rejected; not in evidence


class ReasoningClaim(BaseModel):
    """An individual claim made in the response with its evidence support level."""
    claim: str
    support_level: ClaimSupportLevel
    evidence_sources: list[str] = Field(
        default_factory=list,
        description="Human-readable labels identifying which evidence items support this claim."
    )


class ReasoningResponse(BaseModel):
    """
    Grounded reasoning response.
    """
    request_id: str
    user_id: str
    answer: str
    claims: list[ReasoningClaim] = Field(default_factory=list)
    rejected_claims: list[str] = Field(
        default_factory=list,
        description="Claims that were rejected or qualified by the safety validator."
    )
    contradictions: list[str] = Field(
        default_factory=list,
        description="Conflicting evidence or claims detected during validation."
    )
    evidence_sources: list[str] = Field(
        default_factory=list,
        description="Summary of evidence sources used to answer the question."
    )
    uncertainty_note: Optional[str] = Field(
        default=None,
        description="Explanation of information that is unavailable or uncertain."
    )
    reasoning_provider: str = Field(default="OfflineStructuredProvider")
    safety_validation_status: str = Field(
        default="passed",
        description="'passed', 'modified', 'warned', or 'blocked'."
    )
    timestamp: int


class ModuleExecutionStatus(BaseModel):
    """Reports per-module execution state in orchestrated workflows (partial success support)."""
    module: str
    status: str  # "ok", "standby", "error", "timeout", "skipped"
    error: Optional[str] = None
    latency_ms: Optional[float] = None


class AssistRequest(BaseModel):
    """
    Unified multimodal orchestration request (Phase 9).
    Coordinates Perception, Spatial Memory, OCR, Grounded Reasoning, and Safety Validation.
    """
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    question: str = Field(..., min_length=1, max_length=500)
    image_base64: Optional[str] = Field(
        default=None,
        description="Optional base64 camera frame. Required for perception/OCR."
    )
    run_perception: bool = Field(default=True)
    run_ocr: bool = Field(default=False)
    memory_query_item: Optional[str] = Field(default=None, max_length=200)
    target_room: Optional[str] = Field(default=None, max_length=200)
    enable_depth: bool = Field(default=False)
    confidence_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    language_hint: str = Field(default="en", max_length=10)
    user_context: Optional[str] = Field(default=None, max_length=1000)
    timestamp: int = Field(..., gt=0)

    @field_validator("user_id", "question", "request_id")
    @classmethod
    def non_empty_assist(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class AssistResponse(BaseModel):
    """
    Unified orchestration response supporting partial success.
    """
    request_id: str
    user_id: str
    overall_status: str = Field(
        default="success",
        description="'success', 'partial_success', or 'error'."
    )
    perception: Optional[PerceptionResponse] = None
    ocr: Optional[OCRResponse] = None
    memory: Optional[MemorySearchResponse] = None
    reasoning: ReasoningResponse
    module_statuses: list[ModuleExecutionStatus] = Field(default_factory=list)
    timestamp: int


class CloudVLMQueryRequest(BaseModel):
    """Compatibility schema for frontend IBackendAdapter.queryCloudVLM."""
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(default="default-user", min_length=1, max_length=128)
    prompt: str = Field(..., min_length=1, max_length=500)
    frame_base64: Optional[str] = Field(default=None, alias="frameBase64")
    timestamp: int = Field(default_factory=lambda: int(time.time() * 1000), gt=0)

    model_config = {"populate_by_name": True}

    @field_validator("user_id", "prompt", "request_id")
    @classmethod
    def clean_vlm_strings(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class CloudVLMQueryResponse(BaseModel):
    """Matches frontend IBackendAdapter.queryCloudVLM return shape + safety fields."""
    text: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    latency_ms: float = Field(..., alias="latencyMs")
    safety_validation_status: str = "passed"
    reasoning_provider: str = "OfflineStructuredProvider"
    uncertainty_note: Optional[str] = None

    model_config = {"populate_by_name": True}
