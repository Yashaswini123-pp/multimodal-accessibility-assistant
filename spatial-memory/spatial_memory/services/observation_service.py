"""
Service for ingesting and recording sensory observation events.
Enforces validation rules, handles unknown locations, bounding-box metadata,
and cautious item linking.
"""

from __future__ import annotations
import json
from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database.connection import DatabaseConnection
from ..database.schema import ObservationEventEntity, PersonalItemEntity
from ..matching.item_matcher import ItemMatcher
from ..models.item import PersonalItemResponse
from ..models.observation import (
    ObservationEventCreate,
    ObservationEventResponse,
    LocationSource,
)
from ..utils.time_utils import utc_now_iso


class ObservationService:
    """
    Handles sensory observation event recording, metadata persistence, and linking.
    """
    def __init__(self, db_conn: DatabaseConnection, matcher: Optional[ItemMatcher] = None):
        self.db = db_conn
        self.matcher = matcher or ItemMatcher()

    @staticmethod
    def _entity_to_response(entity: ObservationEventEntity) -> ObservationEventResponse:
        meta = None
        if entity.metadata_json:
            try:
                meta = json.loads(entity.metadata_json)
            except Exception:
                meta = None

        return ObservationEventResponse(
            observation_id=entity.observation_id,
            user_id=entity.user_id,
            item_id=entity.item_id,
            object_label=entity.object_label,
            location_description=entity.location_description,
            observed_at=entity.observed_at,
            detection_confidence=entity.detection_confidence,
            matching_confidence=entity.matching_confidence,
            location_confidence=entity.location_confidence,
            location_source=LocationSource(entity.location_source),
            observation_source=entity.observation_source,
            pos_x=entity.pos_x,
            pos_y=entity.pos_y,
            pos_z=entity.pos_z,
            room_name=entity.room_name,
            metadata_payload=meta
        )

    def record_observation(
        self,
        obs_in: ObservationEventCreate,
        auto_match: bool = True
    ) -> ObservationEventResponse:
        """
        Records a discrete sensory observation event in the database.
        
        If `obs_in.item_id` is None and `auto_match` is True, evaluates candidate
        registered personal items belonging to `user_id`.
        Only links if unambiguous and confidence >= threshold.
        """
        matched_item_id = obs_in.item_id
        matching_conf = obs_in.matching_confidence

        with self.db.get_session() as session:
            # 1. Automatic Personal Item Disambiguation if item_id not provided
            if matched_item_id is None and auto_match:
                stmt = select(PersonalItemEntity).where(PersonalItemEntity.user_id == obs_in.user_id)
                user_entities = session.execute(stmt).scalars().all()
                
                from .item_service import ItemService
                user_items = [ItemService._entity_to_response(item) for item in user_entities]

                match_result = self.matcher.match_item(
                    detected_label=obs_in.object_label,
                    registered_items=user_items,
                    detected_attributes=obs_in.location_description
                )
                
                # Invariant: Never auto-link if the match is ambiguous or below threshold
                if match_result and not match_result.is_ambiguous and match_result.matching_confidence >= self.matcher.min_confidence:
                    matched_item_id = match_result.item_id
                    matching_conf = match_result.matching_confidence

            obs_id = obs_in.observation_id or f"obs_{uuid.uuid4().hex[:12]}"
            meta_str = json.dumps(obs_in.metadata_payload) if obs_in.metadata_payload else None

            # 2. Build Observation ORM Entity
            entity = ObservationEventEntity(
                user_id=obs_in.user_id,
                observation_id=obs_id,
                item_id=matched_item_id,
                object_label=obs_in.object_label,
                location_description=obs_in.location_description,
                observed_at=obs_in.observed_at or utc_now_iso(),
                detection_confidence=obs_in.detection_confidence,
                matching_confidence=matching_conf,
                location_confidence=obs_in.location_confidence,
                location_source=obs_in.location_source.value if hasattr(obs_in.location_source, 'value') else str(obs_in.location_source),
                observation_source=obs_in.observation_source.value if hasattr(obs_in.observation_source, 'value') else str(obs_in.observation_source),
                pos_x=obs_in.pos_x,
                pos_y=obs_in.pos_y,
                pos_z=obs_in.pos_z,
                room_name=obs_in.room_name,
                metadata_json=meta_str,
            )

            session.add(entity)
            session.flush()
            return self._entity_to_response(entity)
