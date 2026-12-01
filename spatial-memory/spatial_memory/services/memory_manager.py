"""
Unified MemoryManager implementation of ISpatialMemoryEngine.
Coordinates storage, item registry, observation ingestion, and search services.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional

from sqlalchemy import delete

from ..config import SpatialMemoryConfig
from ..database.connection import DatabaseConnection
from ..database.schema import PersonalItemEntity, ObservationEventEntity
from ..interfaces.memory_interface import ISpatialMemoryEngine
from ..matching.item_matcher import ItemMatcher
from ..models.item import (
    PersonalItemCreate,
    PersonalItemUpdate,
    PersonalItemResponse,
)
from ..models.observation import (
    ObservationEventCreate,
    ObservationEventResponse,
    LastSeenResult,
    LocationSource,
    ObservationSource,
)
from ..models.settings import (
    UserMemorySettingsUpdate,
    UserMemorySettingsResponse,
)
from ..services.item_service import ItemService
from ..services.observation_service import ObservationService
from ..services.history_service import HistoryService
from ..services.memory_search import MemorySearchService
from ..utils.time_utils import utc_now_iso, parse_utc_iso


class MemoryManager(ISpatialMemoryEngine):
    """
    Main entry point and orchestrator for the Episodic Spatial Memory module.
    Encapsulates all personal item registrations, sensory observations,
    decay calculations, conflict detection, retention policies, and frontend adapter translations.
    """
    def __init__(self, config: Optional[SpatialMemoryConfig] = None):
        self.config = config or SpatialMemoryConfig()
        self.db = DatabaseConnection(self.config)
        self.matcher = ItemMatcher(min_confidence=self.config.min_matching_confidence_threshold)
        
        # Initialize domain services
        self.item_service = ItemService(self.db)
        self.observation_service = ObservationService(self.db, self.matcher)
        self.history_service = HistoryService(self.db)
        self.search_service = MemorySearchService(self.db, self.config, self.matcher)

    @classmethod
    def create_in_memory(cls) -> "MemoryManager":
        """Convenience factory creating a transient in-memory memory manager."""
        return cls(SpatialMemoryConfig.in_memory())

    # -------------------------------------------------------------------------
    # Personal Item Lifecycle
    # -------------------------------------------------------------------------

    def register_item(
        self,
        item_in: PersonalItemCreate,
        prevent_duplicates: bool = False
    ) -> PersonalItemResponse:
        return self.item_service.register_item(item_in, prevent_duplicates=prevent_duplicates)

    def get_item(self, user_id: str, item_id: str) -> Optional[PersonalItemResponse]:
        return self.item_service.get_item(user_id, item_id)

    def list_items(self, user_id: str, category: Optional[str] = None) -> List[PersonalItemResponse]:
        return self.item_service.list_items(user_id, category)

    def search_registered_items(self, user_id: str, query: str) -> List[PersonalItemResponse]:
        return self.item_service.search_registered_items(user_id, query)

    def update_item(
        self,
        user_id: str,
        item_id: str,
        item_update: PersonalItemUpdate
    ) -> Optional[PersonalItemResponse]:
        return self.item_service.update_item(user_id, item_id, item_update)

    def delete_item(self, user_id: str, item_id: str) -> bool:
        return self.item_service.delete_item(user_id, item_id)

    # -------------------------------------------------------------------------
    # Observation Ingestion & History
    # -------------------------------------------------------------------------

    def record_observation(
        self,
        obs_in: ObservationEventCreate,
        auto_match: bool = True
    ) -> ObservationEventResponse:
        return self.observation_service.record_observation(obs_in, auto_match)

    def get_item_history(
        self,
        user_id: str,
        item_id: str,
        limit: int = 50,
        ascending: bool = False,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> List[ObservationEventResponse]:
        return self.history_service.get_item_history(
            user_id=user_id,
            item_id=item_id,
            limit=limit,
            ascending=ascending,
            start_time=start_time,
            end_time=end_time
        )

    def get_oldest_observation(self, user_id: str, item_id: str) -> Optional[ObservationEventResponse]:
        return self.history_service.get_oldest_observation(user_id, item_id)

    def get_room_history(
        self,
        user_id: str,
        room_name: str,
        limit: int = 50
    ) -> List[ObservationEventResponse]:
        return self.history_service.get_room_history(user_id, room_name, limit)

    def detect_conflicts(
        self,
        user_id: str,
        item_id: str,
        window_sec: float = 300.0
    ) -> List[Dict[str, Any]]:
        return self.history_service.detect_conflicts(user_id, item_id, window_sec)

    def delete_observation(self, user_id: str, observation_id: str) -> bool:
        return self.history_service.delete_observation(user_id, observation_id)

    # -------------------------------------------------------------------------
    # Spatial Retrieval & Last-Seen Evaluation
    # -------------------------------------------------------------------------

    def get_latest_observation(self, user_id: str, item_id: str) -> Optional[LastSeenResult]:
        return self.search_service.get_latest_observation_for_item(user_id, item_id)

    def search_item(
        self,
        user_id: str,
        query: str,
        target_room: Optional[str] = None
    ) -> Optional[LastSeenResult]:
        return self.search_service.search_item(user_id, query, target_room)

    def search_all_matching_items(
        self,
        user_id: str,
        query: str,
        target_room: Optional[str] = None
    ) -> List[LastSeenResult]:
        return self.search_service.search_all_matching_items(user_id, query, target_room)

    # -------------------------------------------------------------------------
    # User Settings & Retention Pruning
    # -------------------------------------------------------------------------

    def get_or_create_settings(self, user_id: str) -> UserMemorySettingsResponse:
        return self.item_service.get_or_create_settings(user_id)

    def update_settings(
        self,
        user_id: str,
        settings_update: UserMemorySettingsUpdate
    ) -> UserMemorySettingsResponse:
        return self.item_service.update_settings(user_id, settings_update)

    def apply_retention_policy(self, user_id: str, retention_days: Optional[int] = None) -> int:
        if retention_days is None:
            settings = self.get_or_create_settings(user_id)
            retention_days = settings.retention_days or 90
        return self.history_service.apply_retention_policy(user_id, retention_days)

    def clear_user_data(self, user_id: str) -> None:
        """Purges observations, settings, and items for a user."""
        with self.db.get_session() as session:
            session.execute(delete(ObservationEventEntity).where(ObservationEventEntity.user_id == user_id))
            session.execute(delete(PersonalItemEntity).where(PersonalItemEntity.user_id == user_id))

    def close(self) -> None:
        """Closes the underlying database connection pool."""
        self.db.close()

    # -------------------------------------------------------------------------
    # Frontend Adapter Layer (Member 1 ISpatialMemoryAdapter Compatibility)
    # -------------------------------------------------------------------------

    def get_nodes_adapter(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Maps current active observations to Member 1's SpatialNode[] format:
        { id, label, roomName, position: {x,y,z}, confidence, lastObservedTimestamp, tags }
        """
        items = self.list_items(user_id)
        nodes: List[Dict[str, Any]] = []

        for item in items:
            latest = self.get_latest_observation(user_id, item.item_id)
            if latest and latest.position:
                epoch_ms = int(parse_utc_iso(latest.last_observed_at).timestamp() * 1000)
                nodes.append({
                    "id": latest.item_id,
                    "label": latest.item_name,
                    "roomName": latest.room_name or "Unassigned Room",
                    "position": {
                        "x": latest.position.x,
                        "y": latest.position.y,
                        "z": latest.position.z,
                    },
                    "confidence": latest.effective_confidence,
                    "lastObservedTimestamp": epoch_ms,
                    "tags": [item.category, latest.status.value] + item.aliases,
                })
        return nodes

    def search_item_adapter(
        self,
        user_id: str,
        item_label: str,
        target_room: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Maps search result to Member 1's SpatialSearchResult format:
        { success, item?, message, distanceEstimateMeters?, relativeBearingDegrees? }
        """
        result = self.search_item(user_id, item_label, target_room)
        if not result:
            return {
                "success": False,
                "message": f"Item '{item_label}' not found in spatial memory."
            }

        epoch_ms = int(parse_utc_iso(result.last_observed_at).timestamp() * 1000)
        item_node = None
        if result.position:
            item_node = {
                "id": result.item_id,
                "label": result.item_name,
                "roomName": result.room_name or "Unassigned Room",
                "position": {
                    "x": result.position.x,
                    "y": result.position.y,
                    "z": result.position.z,
                },
                "confidence": result.effective_confidence,
                "lastObservedTimestamp": epoch_ms,
                "tags": [result.category, result.status.value],
            }

        return {
            "success": True,
            "item": item_node,
            "message": result.speech_announcement,
            "distanceEstimateMeters": result.distance_estimate_meters,
            "relativeBearingDegrees": result.relative_bearing_degrees,
            "status": result.status.value,
            "effectiveConfidence": result.effective_confidence,
            "uncertaintyRadiusMeters": result.uncertainty_radius_meters,
            "isCurrentlyVerified": result.is_currently_verified,
        }

    def anchor_item_adapter(
        self,
        user_id: str,
        item_label: str,
        coordinates: Dict[str, float],
        room_name: str = "Unassigned Room"
    ) -> Dict[str, Any]:
        """
        Translates frontend anchorItem() call into item registration and user-confirmed observation.
        """
        # 1. Register or find item
        existing = [it for it in self.list_items(user_id) if it.item_name.lower() == item_label.lower().strip()]
        if existing:
            item = existing[0]
        else:
            item = self.register_item(PersonalItemCreate(
                user_id=user_id,
                item_name=item_label.strip(),
                category="user-anchor",
                description="Manually anchored reference point via frontend"
            ))

        # 2. Record USER_CONFIRMED observation
        obs = self.record_observation(ObservationEventCreate(
            user_id=user_id,
            item_id=item.item_id,
            object_label=item_label.strip().lower(),
            location_description=f"Anchored in {room_name}",
            detection_confidence=1.0,
            matching_confidence=1.0,
            location_confidence=1.0,
            location_source=LocationSource.USER_CONFIRMED,
            observation_source=ObservationSource.USER_VOICE,
            pos_x=coordinates.get("x", 0.0),
            pos_y=coordinates.get("y", 0.0),
            pos_z=coordinates.get("z", 1.0),
            room_name=room_name
        ))

        epoch_ms = int(parse_utc_iso(obs.observed_at).timestamp() * 1000)
        return {
            "id": item.item_id,
            "label": item.item_name,
            "roomName": room_name,
            "position": {"x": obs.pos_x, "y": obs.pos_y, "z": obs.pos_z},
            "confidence": 1.0,
            "lastObservedTimestamp": epoch_ms,
            "tags": ["user-anchor", "USER_CONFIRMED"],
        }
