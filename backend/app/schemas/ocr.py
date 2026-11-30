"""
OCR schemas.
Clearly distinguishes raw/extracted text from uncertain or interpreted text.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class OCRStatus(str, Enum):
    SUCCESS = "success"
    LOW_CONFIDENCE = "low_confidence"
    NO_TEXT = "no_text"
    UNREADABLE = "unreadable"
    ENGINE_ERROR = "engine_error"


class OCRRequest(BaseModel):
    """
    Request to extract text from an image.
    image_base64: base64-encoded JPEG/PNG/WEBP camera frame.
    """
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(..., min_length=1, max_length=128)
    image_base64: str = Field(..., min_length=10)
    language_hint: Optional[str] = Field(
        default="en",
        max_length=10,
        description="BCP-47 language hint (e.g. 'en', 'fr')."
    )
    timestamp: int = Field(..., gt=0, description="Client epoch milliseconds")

    @field_validator("user_id", "request_id")
    @classmethod
    def non_empty_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Identifier must not be empty or whitespace.")
        return stripped


class OCRWord(BaseModel):
    text: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    line_num: Optional[int] = Field(default=None, ge=0)
    block_num: Optional[int] = Field(default=None, ge=0)


class OCRResponse(BaseModel):
    """
    Response from OCR service.
    extracted_text represents only raw text extracted at or above confidence threshold.
    low_confidence_text, if present, is clearly distinguished as uncertain.
    interpreted_text is kept strictly separate (never mixed into extracted_text).
    """
    request_id: str
    user_id: str
    status: OCRStatus
    extracted_text: Optional[str] = Field(
        default=None,
        description="Raw text extracted at or above confidence threshold in reading order. None if no confirmed text found."
    )
    low_confidence_text: Optional[str] = Field(
        default=None,
        description="Raw text extracted below confidence threshold. Must be presented as uncertain to users."
    )
    interpreted_text: Optional[str] = Field(
        default=None,
        description="Optional corrected/interpreted summary, always kept separate from raw extracted_text."
    )
    is_interpreted: bool = Field(
        default=False,
        description="False when only raw OCR text is returned."
    )
    text_order_preserved: bool = Field(
        default=True,
        description="Indicates reading order (block/line/word) was preserved from OCR engine."
    )
    words: list[OCRWord] = Field(
        default_factory=list,
        description="Per-word extraction with individual confidence scores."
    )
    overall_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    ocr_engine: str = Field(default="unknown")
    processing_note: Optional[str] = None
    timestamp: int
