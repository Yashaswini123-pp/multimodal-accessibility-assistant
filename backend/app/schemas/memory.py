"""
Spatial Memory schemas — aligned with frontend types/spatial.ts and Phase 5 requirements.
Supports:
  1. Registering personal items
  2. Recording observations
  3. Searching personal-item memories (with ambiguity, staleness, unknown-location handling)
  4. Retrieving last-seen info
  5. Retrieving observation history
  6. Updating memories
  7. Deleting memories
  8. Clearing a user's memory (with explicit confirmation)
"""
from __future__ import annotations

from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class LocationSource(str, Enum):
    EDGE_AI_PERCEPTION = "edge_ai_perception"
    USER_CONFIRMED = "user_confirmed"
    SPATIAL_MEMORY_GRAPH = "spatial_memory_graph"
    FRONTEND_SYNC = "frontend_sync"
    UNKNOWN = "unknown"


class SpatialVector3(BaseModel):
    x: float
    y: float
    z: float


class SpatialNode(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    label: str = Field(..., min_length=1, max_length=200)
    room_name: str = Field(default="unknown", alias="roomName", min_length=1, max_length=200)
    position: SpatialVector3
    confidence: float = Field(..., ge=0.0, le=1.0)
    detection_confidence: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, alias="detectionConfidence"
    )
    location_confidence: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, alias="locationConfidence"
    )
    location_source: LocationSource = Field(
        default=LocationSource.UNKNOWN, alias="locationSource"
    )
    last_observed_timestamp: int = Field(..., gt=0, alias="lastObservedTimestamp")
    tags: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}

    @field_validator("label", "room_name")
    @classmethod
    def non_empty_node_strings(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class MemoryObservation(BaseModel):
    """Single historical observation record for an item."""
    observation_id: str = Field(default_factory=lambda: str(uuid4()))
    node_id: str
    item_label: str
    room_name: str
    position: SpatialVector3
    detection_confidence: float = Field(..., ge=0.0, le=1.0)
    location_confidence: float = Field(..., ge=0.0, le=1.0)
    location_source: LocationSource = LocationSource.UNKNOWN
    observed_timestamp: int = Field(..., gt=0)


class MemorySearchRequest(BaseModel):
    """Request to search spatial memory for a personal item."""
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    item_label: str = Field(..., min_length=1, max_length=200)
    target_room: Optional[str] = Field(default=None, max_length=200)
    max_results: int = Field(default=5, ge=1, le=50)
    timestamp: int = Field(..., gt=0, description="Client epoch milliseconds")

    @field_validator("user_id", "item_label", "request_id")
    @classmethod
    def non_empty_string(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class MemorySearchResult(BaseModel):
    """Single memory search match."""
    node: SpatialNode
    match_confidence: float = Field(
        ..., ge=0.0, le=1.0,
        description="Confidence this node matches the search query."
    )
    detection_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    location_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    location_source: LocationSource = LocationSource.UNKNOWN
    location_unknown: bool = Field(
        default=False,
        description="True when room/location is 'unknown' or location confidence is too low."
    )
    staleness_note: Optional[str] = Field(
        default=None,
        description="Human-readable warning if observation is stale."
    )


class MemorySearchResponse(BaseModel):
    """Response from spatial memory search."""
    request_id: str
    user_id: str
    item_label: str
    results: list[MemorySearchResult] = Field(default_factory=list)
    ambiguous_matches: bool = Field(
        default=False,
        description="True when multiple distinct items/locations match the query similarly."
    )
    ambiguity_note: Optional[str] = Field(
        default=None,
        description="Clarification prompt when multiple ambiguous candidates exist."
    )
    spatial_memory_status: str = Field(
        default="standby",
        description="'live', 'standby', or 'error'."
    )
    spatial_memory_note: Optional[str] = None
    timestamp: int


class MemoryAnchorRequest(BaseModel):
    """Register a new personal item or spatial observation."""
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    item_label: str = Field(..., min_length=1, max_length=200)
    room_name: str = Field(..., min_length=1, max_length=200)
    position: SpatialVector3
    confidence: float = Field(..., ge=0.0, le=1.0)
    detection_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    location_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    location_source: LocationSource = LocationSource.USER_CONFIRMED
    tags: list[str] = Field(default_factory=list)
    timestamp: int = Field(..., gt=0)

    @field_validator("user_id", "item_label", "room_name", "request_id")
    @classmethod
    def clean_obs_strings(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped

    @field_validator("user_id", "item_label", "room_name")
    @classmethod
    def sanitise_strings(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class MemoryAnchorResponse(BaseModel):
    node_id: str
    status: str
    message: str
    spatial_memory_status: str = "standby"
    timestamp: int


class ObservationRecordRequest(BaseModel):
    """Record a supported observation for an item."""
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    item_label: str = Field(..., min_length=1, max_length=200)
    room_name: str = Field(default="unknown", min_length=1, max_length=200)
    position: SpatialVector3
    detection_confidence: float = Field(..., ge=0.0, le=1.0)
    location_confidence: float = Field(..., ge=0.0, le=1.0)
    location_source: LocationSource = LocationSource.EDGE_AI_PERCEPTION
    is_personal_item_confirmed: bool = Field(
        default=False,
        description="Must NOT assume a generic label is a personal item unless confirmed."
    )
    tags: list[str] = Field(default_factory=list)
    timestamp: int = Field(..., gt=0)

    @field_validator("user_id", "item_label", "room_name", "request_id")
    @classmethod
    def clean_obs_strings(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field must not be empty or whitespace.")
        return stripped


class ObservationRecordResponse(BaseModel):
    observation_id: str
    node_id: str
    status: str
    message: str
    spatial_memory_status: str = "standby"
    timestamp: int


class MemoryLastSeenResponse(BaseModel):
    user_id: str
    item_label: str
    found: bool
    last_seen: Optional[MemorySearchResult] = None
    message: str
    spatial_memory_status: str = "standby"
    timestamp: int


class MemoryHistoryResponse(BaseModel):
    user_id: str
    item_label: Optional[str] = None
    observations: list[MemoryObservation] = Field(default_factory=list)
    spatial_memory_status: str = "standby"
    spatial_memory_note: Optional[str] = None
    timestamp: int


class MemoryNodesResponse(BaseModel):
    user_id: str
    nodes: list[SpatialNode] = Field(default_factory=list)
    spatial_memory_status: str = "standby"
    spatial_memory_note: Optional[str] = None
    timestamp: int


class MemoryUpdateRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=128)
    room_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    position: Optional[SpatialVector3] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    location_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    location_source: Optional[LocationSource] = None
    tags: Optional[list[str]] = None
    timestamp: int = Field(..., gt=0)

    @field_validator("user_id")
    @classmethod
    def clean_update_user_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("user_id must not be empty or whitespace.")
        return stripped

    @field_validator("room_name")
    @classmethod
    def clean_optional_room_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            raise ValueError("room_name must not be empty or whitespace.")
        return stripped


class MemoryUpdateResponse(BaseModel):
    node_id: str
    updated: bool
    node: Optional[SpatialNode] = None
    message: str
    spatial_memory_status: str = "standby"
    timestamp: int


class MemoryDeleteResponse(BaseModel):
    node_id: str
    deleted: bool
    message: str
    spatial_memory_status: str = "standby"
    timestamp: int


class MemoryClearRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=128)
    confirm_clear: bool = Field(
        default=False,
        description="Explicit authorization confirmation required to clear user memory."
    )

    @field_validator("user_id")
    @classmethod
    def clean_clear_user_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("user_id must not be empty or whitespace.")
        return stripped


class MemoryClearResponse(BaseModel):
    user_id: str
    cleared: bool
    deleted_count: int = 0
    message: str
    spatial_memory_status: str = "standby"
    timestamp: int


class MemorySyncRequest(BaseModel):
    """Batch sync spatial nodes from frontend IBackendAdapter.syncSpatialMemory."""
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    nodes: list[SpatialNode] = Field(default_factory=list)

    @field_validator("user_id", "request_id")
    @classmethod
    def clean_sync_ids(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Identifier must not be empty or whitespace.")
        return stripped


class MemorySyncResponse(BaseModel):
    synced_count: int = Field(..., alias="syncedCount")
    timestamp: int
    spatial_memory_status: str = "standby"

    model_config = {"populate_by_name": True}
