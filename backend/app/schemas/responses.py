"""
Shared response schemas used across all endpoints.
"""
from __future__ import annotations

import time
from typing import Any, Optional

from pydantic import BaseModel, Field


def _now_ms() -> int:
    return int(time.time() * 1000)


class HealthStatus(BaseModel):
    status: str = "ok"
    version: str
    environment: str
    edge_ai_adapter: str = "standby"
    spatial_memory_adapter: str = "standby"
    ocr_engine: str
    reasoning_provider: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    field: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standardised error response — never exposes stack traces or secrets."""
    request_id: Optional[str] = None
    error: ErrorDetail
    timestamp: int = Field(default_factory=_now_ms)


class APIResponse(BaseModel):
    """Generic wrapper for successful responses."""
    request_id: Optional[str] = None
    status: str = "success"
    data: Any = None
    timestamp: int = Field(default_factory=_now_ms)
