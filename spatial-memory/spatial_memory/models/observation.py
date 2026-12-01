"""
Pydantic v2 schemas for sensory observation events and spatial query results.
"""

from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, List
import uuid

from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict

from ..utils.time_utils import utc_now_iso


class LocationSource(str, Enum):
    USER_CONFIRMED = "USER_CONFIRMED"  # User manually anchored or voice confirmed
    EDGE_INFERRED = "EDGE_INFERRED"    # Depth sensor, bounding box spatial estimation
    CLOUD_VLM = "CLOUD_VLM"            # Member 4 Cloud VLM fallback resolution
    UNKNOWN = "UNKNOWN"                # Sighted object without resolvable spatial anchor


class ObservationSource(str, Enum):
    EDGE_CAMERA = "EDGE_CAMERA"              # Direct optical video feed (Member 2)
    USER_VOICE = "USER_VOICE"                # Spoken declaration (Member 1)
    EXTERNAL_SENSOR = "EXTERNAL_SENSOR"      # BLE beacon, RFID tag, accessory
    SYNTHETIC_STREAM = "SYNTHETIC_STREAM"    # Test simulation stream


class ObservationStatus(str, Enum):
    CONFIRMED_RECENT = "CONFIRMED_RECENT"          # Seen < 60s ago with high confidence
    LAST_SEEN_HISTORICAL = "LAST_SEEN_HISTORICAL"  # Valid historical observation
    STALE = "STALE"                                # Older than staleness threshold (> 24 hrs)
    UNCERTAIN = "UNCERTAIN"                        # Low confidence or heavily decayed
    UNKNOWN_LOCATION = "UNKNOWN_LOCATION"          # Object sighted without spatial coordinates
    OBSERVED_ABSENT = "OBSERVED_ABSENT"            # Looked at past spot, object was missing


class SpatialVector3D(BaseModel):
    x: float = Field(..., description="Lateral offset in meters (+X is right, -X is left)")
    y: float = Field(default=0.0, description="Vertical offset in meters (+Y is up, -Y is down)")
    z: float = Field(..., description="Depth / forward distance in meters (+Z is straight ahead)")


def generate_observation_id() -> str:
    return f"obs_{uuid.uuid4().hex[:12]}"


class ObservationEventCreate(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=64)
    observation_id: str = Field(default_factory=generate_observation_id, max_length=64)
    item_id: Optional[str] = Field(default=None, max_length=64, description="Matched personal item ID if known")
    object_label: str = Field(..., min_length=1, max_length=128, description="Raw label from edge detector e.g. 'bottle'")
    location_description: Optional[str] = Field(default=None, max_length=256, description="e.g. 'On the kitchen counter'")
    observed_at: Optional[str] = Field(default_factory=utc_now_iso, description="UTC ISO-8601 timestamp")
    
    # Confidence metrics (strictly bounded [0.0, 1.0])
    detection_confidence: float = Field(..., ge=0.0, le=1.0)
    matching_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    location_confidence: float = Field(default=0.0, ge=0.0, le=1.0)

    location_source: LocationSource
    observation_source: ObservationSource

    # Spatial coordinates
    pos_x: Optional[float] = None
    pos_y: Optional[float] = None
    pos_z: Optional[float] = None
    room_name: Optional[str] = Field(default=None, max_length=64)
    metadata_payload: Optional[dict] = Field(default=None, description="Optional bounding box or sensor metadata")

    @field_validator("observation_id", mode="before")
    @classmethod
    def clean_observation_id(cls, v: Optional[str]) -> str:
        if v is None or not str(v).strip():
            return generate_observation_id()
        return str(v).strip()

    @field_validator("object_label")
    @classmethod
    def clean_label(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not cleaned:
            raise ValueError("object_label cannot be empty.")
        return cleaned

    @model_validator(mode="after")
    def validate_unknown_location_rules(self) -> "ObservationEventCreate":
        # Rule: UNKNOWN locations must have zero location confidence and no coordinates
        if self.location_source == LocationSource.UNKNOWN:
            if self.location_confidence > 0.0:
                raise ValueError("location_confidence must be 0.0 when location_source is UNKNOWN")
            if self.pos_x is not None or self.pos_z is not None:
                raise ValueError("Spatial coordinates cannot be supplied for an UNKNOWN location_source")
        
        # Rule: USER_CONFIRMED locations must have non-trivial confidence
        if self.location_source == LocationSource.USER_CONFIRMED:
            if self.location_confidence < 0.5:
                raise ValueError("USER_CONFIRMED location requires location_confidence >= 0.5")

        return self


class ObservationEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    observation_id: str
    user_id: str
    item_id: Optional[str]
    object_label: str
    location_description: Optional[str]
    observed_at: str
    detection_confidence: float
    matching_confidence: float
    location_confidence: float
    location_source: LocationSource
    observation_source: ObservationSource
    pos_x: Optional[float]
    pos_y: Optional[float]
    pos_z: Optional[float]
    room_name: Optional[str]
    metadata_payload: Optional[dict] = None


class LastSeenResult(BaseModel):
    """
    Evaluated in-memory at query time. Encapsulates hallucination-safe temporal decay
    and accessible audio guidance for visually impaired users.
    """
    item_id: str
    item_name: str
    category: str
    last_observed_at: str
    elapsed_seconds: float
    status: ObservationStatus
    location_description: Optional[str]
    room_name: Optional[str]
    position: Optional[SpatialVector3D]
    distance_estimate_meters: Optional[float]
    relative_bearing_degrees: Optional[float]
    effective_confidence: float
    uncertainty_radius_meters: float
    is_currently_verified: bool = False
    observation_source: ObservationSource
    location_source: LocationSource
    speech_announcement: str
