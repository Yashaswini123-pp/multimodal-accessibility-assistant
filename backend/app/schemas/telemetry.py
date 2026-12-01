"""
Telemetry schemas — aligned with frontend types/telemetry.ts TelemetryMetrics.
"""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class TelemetryMetrics(BaseModel):
    edge_latency_ms: float = Field(..., ge=0.0, alias="edgeLatencyMs")
    cloud_latency_ms: float = Field(..., ge=0.0, alias="cloudLatencyMs")
    network_rtt_ms: float = Field(..., ge=0.0, alias="networkRttMs")
    fps: float = Field(..., ge=0.0)
    confidence_threshold: float = Field(..., ge=0.0, le=1.0, alias="confidenceThreshold")
    frame_drop_count: int = Field(..., ge=0, alias="frameDropCount")
    last_updated: int = Field(..., gt=0, alias="lastUpdated")
    user_id: str = Field(default="anonymous", min_length=1, max_length=128)

    model_config = {"populate_by_name": True}

    @field_validator("user_id")
    @classmethod
    def clean_telemetry_user_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("user_id must not be empty or whitespace.")
        return stripped


class TelemetryAck(BaseModel):
    status: str = "recorded"
    timestamp: int
