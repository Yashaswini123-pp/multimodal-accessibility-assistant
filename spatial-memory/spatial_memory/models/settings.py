"""
Pydantic v2 schemas for User Memory Settings and retention preferences.
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

from ..utils.time_utils import utc_now_iso


class UserMemorySettingsBase(BaseModel):
    retention_days: Optional[int] = Field(default=90, ge=1, le=3650, description="Observation retention period in days; None for indefinite")
    decay_half_life_sec: float = Field(default=3600.0, gt=0.0, description="Confidence decay half life in seconds")
    stale_threshold_sec: float = Field(default=86400.0, gt=0.0, description="Staleness threshold in seconds")


class UserMemorySettingsCreate(UserMemorySettingsBase):
    user_id: str = Field(..., min_length=1, max_length=64)


class UserMemorySettingsUpdate(BaseModel):
    retention_days: Optional[int] = Field(None, ge=1, le=3650)
    decay_half_life_sec: Optional[float] = Field(None, gt=0.0)
    stale_threshold_sec: Optional[float] = Field(None, gt=0.0)


class UserMemorySettingsResponse(UserMemorySettingsBase):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    created_at: str
    updated_at: str
