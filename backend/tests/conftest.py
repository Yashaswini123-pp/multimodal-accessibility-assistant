"""
conftest.py — pytest fixtures shared across all test modules.
Uses httpx.AsyncClient + ASGITransport (fast, non-blocking on Python 3.15).
"""
import base64
import io
import time
from typing import AsyncGenerator

import httpx
import pytest
from PIL import Image, ImageDraw

from app.integrations.spatial_memory_adapter import spatial_memory_adapter
from app.main import app


@pytest.fixture
async def client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Async ASGI test client against FastAPI app."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.fixture(autouse=True)
def reset_spatial_memory_test_double():
    """Ensure clean test-double state before every test."""
    if hasattr(spatial_memory_adapter._module, "reset"):
        spatial_memory_adapter._module.reset()
    yield
    if hasattr(spatial_memory_adapter._module, "reset"):
        spatial_memory_adapter._module.reset()


def _make_white_image_bytes(width: int = 100, height: int = 100, fmt: str = "PNG") -> bytes:
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _make_text_image_bytes(text: str = "EXIT ROOM 101", width: int = 320, height: int = 100) -> bytes:
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((20, 40), text, fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def valid_image_bytes() -> bytes:
    return _make_white_image_bytes()


@pytest.fixture
def valid_image_b64(valid_image_bytes: bytes) -> str:
    return base64.b64encode(valid_image_bytes).decode()


@pytest.fixture
def text_image_bytes() -> bytes:
    return _make_text_image_bytes()


@pytest.fixture
def text_image_b64(text_image_bytes: bytes) -> str:
    return base64.b64encode(text_image_bytes).decode()


@pytest.fixture
def invalid_b64() -> str:
    return "NOT_VALID_BASE64!!!"


@pytest.fixture
def now_ms() -> int:
    return int(time.time() * 1000)


@pytest.fixture
def valid_perception_payload(valid_image_b64: str, now_ms: int):
    return {
        "user_id": "test-user-001",
        "image_base64": valid_image_b64,
        "timestamp": now_ms,
        "confidence_threshold": 0.45,
    }


@pytest.fixture
def valid_ocr_payload(valid_image_b64: str, now_ms: int):
    return {
        "user_id": "test-user-001",
        "image_base64": valid_image_b64,
        "timestamp": now_ms,
        "language_hint": "en",
    }


@pytest.fixture
def valid_memory_search_payload(now_ms: int):
    return {
        "user_id": "test-user-001",
        "item_label": "keys",
        "timestamp": now_ms,
    }


@pytest.fixture
def valid_reasoning_payload(now_ms: int):
    return {
        "user_id": "test-user-001",
        "question": "What objects are visible?",
        "evidence": {
            "detections": [],
            "image_quality_warnings": [],
            "hazard_flags": [],
            "memory_results": [],
        },
        "timestamp": now_ms,
    }
