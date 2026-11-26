"""
Perception schemas — aligned with frontend types/telemetry.ts BoundingBox,
DetectionResult, SafetyVerificationStatus, plus depth uncertainty & hazard analysis.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


class SafetyVerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    STANDBY = "STANDBY"
    UNCERTAIN = "UNCERTAIN"


class RelativeDepthLevel(str, Enum):
    VERY_NEAR = "very_near"
    NEAR = "near"
    MEDIUM = "medium"
    FAR = "far"
    UNKNOWN = "unknown"


class HazardSeverity(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    UNKNOWN = "unknown"


class BoundingBox(BaseModel):
    """Normalised bounding box coordinates [0.0 – 1.0]."""
    x_min: float = Field(..., ge=0.0, le=1.0, alias="xMin")
    y_min: float = Field(..., ge=0.0, le=1.0, alias="yMin")
    x_max: float = Field(..., ge=0.0, le=1.0, alias="xMax")
    y_max: float = Field(..., ge=0.0, le=1.0, alias="yMax")

    model_config = {"populate_by_name": True}

    @model_validator(mode="after")
    def validate_box_ordering(self) -> "BoundingBox":
        if self.x_min >= self.x_max:
            raise ValueError("x_min must be strictly less than x_max")
        if self.y_min >= self.y_max:
            raise ValueError("y_min must be strictly less than y_max")
        return self


class DetectionResult(BaseModel):
    """Single object detection result from Edge AI."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    label: str = Field(..., min_length=1, max_length=200)
    confidence: float = Field(..., ge=0.0, le=1.0)
    bounding_box: BoundingBox = Field(..., alias="boundingBox")
    relative_depth: RelativeDepthLevel = Field(
        default=RelativeDepthLevel.UNKNOWN,
        alias="relativeDepth",
        description="Qualitative depth estimate when metric depth sensor is unavailable."
    )
    depth_uncertainty_note: Optional[str] = Field(
        default=None,
        alias="depthUncertaintyNote",
        description="Explicit note describing depth uncertainty or approximation."
    )
    estimated_distance_meters: Optional[float] = Field(
        default=None,
        alias="estimatedDistanceMeters",
        description="Distance in metres — only present if calibrated depth sensor is available; approximate.",
        ge=0.0,
    )
    safety_status: SafetyVerificationStatus = Field(
        default=SafetyVerificationStatus.STANDBY, alias="safetyStatus"
    )
    timestamp: int = Field(..., gt=0, description="Epoch milliseconds")

    model_config = {"populate_by_name": True}

    @field_validator("label")
    @classmethod
    def clean_label(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Detection label must not be empty or whitespace.")
        return stripped


class HazardAnalysisItem(BaseModel):
    """Structured hazard analysis output preserved from Edge AI."""
    label: str = Field(..., min_length=1, max_length=200)
    severity: HazardSeverity = HazardSeverity.UNKNOWN
    confidence: float = Field(..., ge=0.0, le=1.0)
    reason: Optional[str] = Field(default=None, max_length=300)

    @field_validator("label")
    @classmethod
    def clean_hazard_label(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Hazard label must not be empty or whitespace.")
        return stripped


class ImageQualityWarning(str, Enum):
    BLURRY = "BLURRY"
    DARK = "DARK"
    OVEREXPOSED = "OVEREXPOSED"
    OCCLUDED = "OCCLUDED"


class PerceptionRequest(BaseModel):
    """
    Request to process a camera frame through Edge AI perception.
    Image data must be base64-encoded JPEG/PNG/WEBP.
    """
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    image_base64: str = Field(
        ...,
        min_length=10,
        description="Base64-encoded camera frame (JPEG/PNG/WEBP).",
    )
    timestamp: int = Field(..., gt=0, description="Client epoch milliseconds")
    enable_depth: bool = Field(default=False)
    confidence_threshold: float = Field(default=0.45, ge=0.0, le=1.0)

    @field_validator("user_id", "request_id")
    @classmethod
    def sanitise_ids(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Identifier must not be empty or whitespace.")
        return stripped


class PerceptionResponse(BaseModel):
    """Structured response from perception pipeline."""
    request_id: str
    user_id: str
    detections: list[DetectionResult] = Field(default_factory=list)
    image_quality_warnings: list[ImageQualityWarning] = Field(default_factory=list)
    hazard_flags: list[str] = Field(
        default_factory=list,
        description="Labels that passed hazard heuristics — not autonomous navigation instructions."
    )
    hazard_analysis: list[HazardAnalysisItem] = Field(
        default_factory=list,
        description="Detailed hazard metadata preserved from Edge AI when provided."
    )
    depth_available: bool = Field(
        default=False,
        description="True only if calibrated metric depth measurements were provided."
    )
    edge_ai_status: str = Field(
        default="standby",
        description="'live', 'standby', or 'error'."
    )
    edge_ai_note: Optional[str] = Field(
        default=None,
        description="Human-readable status note about Edge AI availability."
    )
    inference_latency_ms: Optional[float] = None
    timestamp: int
