"""
SQLAlchemy 2.0 ORM Schema for Episodic Spatial Memory.
Enforces composite primary keys on (user_id, ...) for complete tenant data isolation.
"""

from __future__ import annotations
from typing import Optional, List

from sqlalchemy import (
    String, Float, ForeignKeyConstraint, Index
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship
)

import uuid

from ..utils.time_utils import utc_now_iso


def generate_item_id() -> str:
    return f"item_{uuid.uuid4().hex[:12]}"


def generate_observation_id() -> str:
    return f"obs_{uuid.uuid4().hex[:12]}"


class Base(DeclarativeBase):
    pass


class PersonalItemEntity(Base):
    """
    Registered personal belongings owned by a user.
    """
    __tablename__ = "personal_items"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    item_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=generate_item_id)
    item_name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    aliases: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)  # JSON-encoded array
    created_at: Mapped[str] = mapped_column(String(32), default=utc_now_iso, nullable=False)
    updated_at: Mapped[str] = mapped_column(String(32), default=utc_now_iso, onupdate=utc_now_iso, nullable=False)

    # 1:N Relationship to observation history
    observations: Mapped[List["ObservationEventEntity"]] = relationship(
        "ObservationEventEntity",
        back_populates="personal_item",
        cascade="all, delete-orphan",
        order_by="desc(ObservationEventEntity.observed_at)",
        primaryjoin="and_(PersonalItemEntity.user_id==ObservationEventEntity.user_id, "
                    "PersonalItemEntity.item_id==ObservationEventEntity.item_id)"
    )


class ObservationEventEntity(Base):
    """
    Append-only sensory sighting records. Preserves full episodic memory timeline.
    """
    __tablename__ = "observation_events"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    observation_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=generate_observation_id)
    item_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    object_label: Mapped[str] = mapped_column(String(128), nullable=False)
    location_description: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    observed_at: Mapped[str] = mapped_column(String(32), default=utc_now_iso, nullable=False)
    
    # Confidences (0.0 to 1.0)
    detection_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    matching_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    location_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    
    location_source: Mapped[str] = mapped_column(String(32), nullable=False)
    observation_source: Mapped[str] = mapped_column(String(32), nullable=False)

    # Spatial coordinates
    pos_x: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pos_y: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pos_z: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    room_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "item_id"],
            ["personal_items.user_id", "personal_items.item_id"],
            name="fk_obs_user_item",
            ondelete="CASCADE",
            onupdate="CASCADE"
        ),
        Index("idx_obs_user_item_time", "user_id", "item_id", "observed_at"),
        Index("idx_obs_user_label_time", "user_id", "object_label", "observed_at"),
        Index("idx_obs_user_room_time", "user_id", "room_name", "observed_at"),
    )

    personal_item: Mapped[Optional["PersonalItemEntity"]] = relationship(
        "PersonalItemEntity",
        back_populates="observations",
        primaryjoin="and_(ObservationEventEntity.user_id==PersonalItemEntity.user_id, "
                    "ObservationEventEntity.item_id==PersonalItemEntity.item_id)"
    )


class UserMemorySettingsEntity(Base):
    """
    User-specific retention and decay settings.
    """
    __tablename__ = "user_memory_settings"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    retention_days: Mapped[Optional[int]] = mapped_column(nullable=True, default=90)
    decay_half_life_sec: Mapped[float] = mapped_column(Float, default=3600.0)
    stale_threshold_sec: Mapped[float] = mapped_column(Float, default=86400.0)
    created_at: Mapped[str] = mapped_column(String(32), default=utc_now_iso, nullable=False)
    updated_at: Mapped[str] = mapped_column(String(32), default=utc_now_iso, onupdate=utc_now_iso, nullable=False)
