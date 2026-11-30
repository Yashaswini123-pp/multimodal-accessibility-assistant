"""
Pydantic v2 schemas for teachable personal items.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional, List
import uuid

from pydantic import BaseModel, Field, field_validator, ConfigDict


class PersonalItemBase(BaseModel):
    item_name: str = Field(..., min_length=1, max_length=128, description="Display name of the personal item")
    category: str = Field(..., min_length=1, max_length=64, description="Category (e.g. mobility, keys, optics, medication, bag)")
    description: Optional[str] = Field(None, max_length=512, description="Physical attributes, color, shape, and tactile cues")
    aliases: List[str] = Field(default_factory=list, description="Alternative names, nicknames, or aliases for the item")

    @field_validator("item_name", "category")
    @classmethod
    def strip_and_validate_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("String field cannot be empty or solely whitespace.")
        return cleaned

    @field_validator("aliases", mode="before")
    @classmethod
    def clean_aliases(cls, v: Any) -> List[str]:
        if v is None:
            return []
        if isinstance(v, str):
            import json
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(x).strip() for x in parsed if str(x).strip()]
            except Exception:
                return [s.strip() for s in v.split(",") if s.strip()]
        if isinstance(v, (list, tuple, set)):
            return [str(x).strip() for x in v if str(x).strip()]
        return []


def generate_item_id() -> str:
    return f"item_{uuid.uuid4().hex[:12]}"


class PersonalItemCreate(PersonalItemBase):
    user_id: str = Field(..., min_length=1, max_length=64, description="Tenant user ID")
    item_id: str = Field(default_factory=generate_item_id, max_length=64, description="Optional custom UUID; auto-generated if omitted")

    @field_validator("item_id", mode="before")
    @classmethod
    def clean_item_id(cls, v: Optional[str]) -> str:
        if v is None or not str(v).strip():
            return generate_item_id()
        return str(v).strip()


class PersonalItemUpdate(BaseModel):
    item_name: Optional[str] = Field(None, min_length=1, max_length=128)
    category: Optional[str] = Field(None, min_length=1, max_length=64)
    description: Optional[str] = Field(None, max_length=512)
    aliases: Optional[List[str]] = Field(None)

    @field_validator("item_name", "category")
    @classmethod
    def strip_and_validate(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = v.strip()
            if not cleaned:
                raise ValueError("Updated field cannot be empty whitespace.")
            return cleaned
        return v

    @field_validator("aliases", mode="before")
    @classmethod
    def clean_aliases_update(cls, v: Any) -> Optional[List[str]]:
        if v is None:
            return None
        if isinstance(v, (list, tuple, set)):
            return [str(x).strip() for x in v if str(x).strip()]
        return None


class PersonalItemResponse(PersonalItemBase):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    item_id: str
    created_at: str
    updated_at: str
