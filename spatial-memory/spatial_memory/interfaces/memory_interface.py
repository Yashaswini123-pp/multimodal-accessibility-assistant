"""
Abstract interface contracts for Spatial Memory engines and frontend adapters.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

from ..models.item import (
    PersonalItemCreate,
    PersonalItemUpdate,
    PersonalItemResponse,
)
from ..models.observation import (
    ObservationEventCreate,
    ObservationEventResponse,
    LastSeenResult,
)
from ..models.settings import (
    UserMemorySettingsUpdate,
    UserMemorySettingsResponse,
)


class ISpatialMemoryEngine(ABC):
    """
    Formal interface contract for the Episodic Spatial Memory Engine (Member 3).
    Consumed by Member 4 (Cloud Backend) and inter-module services.
    """

    @abstractmethod
    def register_item(self, item_in: PersonalItemCreate, prevent_duplicates: bool = False) -> PersonalItemResponse:
        """Registers a new personal item for a user."""
        pass

    @abstractmethod
    def get_item(self, user_id: str, item_id: str) -> Optional[PersonalItemResponse]:
        """Retrieves a specific personal item scoped by user."""
        pass

    @abstractmethod
    def list_items(self, user_id: str, category: Optional[str] = None) -> List[PersonalItemResponse]:
        """Lists all registered items for a user."""
        pass

    @abstractmethod
    def search_registered_items(self, user_id: str, query: str) -> List[PersonalItemResponse]:
        """Searches registered items by name, category, description, or aliases."""
        pass

    @abstractmethod
    def update_item(self, user_id: str, item_id: str, item_update: PersonalItemUpdate) -> Optional[PersonalItemResponse]:
        """Updates item metadata and aliases."""
        pass

    @abstractmethod
    def delete_item(self, user_id: str, item_id: str) -> bool:
        """Deletes a personal item and cascades to observations."""
        pass

    @abstractmethod
    def record_observation(self, obs_in: ObservationEventCreate, auto_match: bool = True) -> ObservationEventResponse:
        """Records a sensory observation sighting."""
        pass

    @abstractmethod
    def get_item_history(
        self,
        user_id: str,
        item_id: str,
        limit: int = 50,
        ascending: bool = False,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> List[ObservationEventResponse]:
        """Retrieves historical observation sightings for an item."""
        pass

    @abstractmethod
    def get_latest_observation(self, user_id: str, item_id: str) -> Optional[LastSeenResult]:
        """Retrieves latest observation for an item with temporal decay."""
        pass

    @abstractmethod
    def get_oldest_observation(self, user_id: str, item_id: str) -> Optional[ObservationEventResponse]:
        """Retrieves the earliest recorded raw observation for an item."""
        pass

    @abstractmethod
    def search_item(self, user_id: str, query: str, target_room: Optional[str] = None) -> Optional[LastSeenResult]:
        """Searches spatial memory for an item and computes last-seen state."""
        pass

    @abstractmethod
    def detect_conflicts(self, user_id: str, item_id: str, window_sec: float = 300.0) -> List[Dict[str, Any]]:
        """Detects conflicting observations recorded within a close time window."""
        pass

    @abstractmethod
    def apply_retention_policy(self, user_id: str, retention_days: Optional[int] = None) -> int:
        """Prunes historical observations older than retention period."""
        pass

    @abstractmethod
    def get_or_create_settings(self, user_id: str) -> UserMemorySettingsResponse:
        """Gets or initializes user memory retention preferences."""
        pass

    @abstractmethod
    def update_settings(self, user_id: str, settings_update: UserMemorySettingsUpdate) -> UserMemorySettingsResponse:
        """Updates user memory retention preferences."""
        pass

    @abstractmethod
    def clear_user_data(self, user_id: str) -> None:
        """Completely purges memory and items for a user."""
        pass

    # -------------------------------------------------------------------------
    # Frontend Adapter Compatibility (Member 1 ISpatialMemoryAdapter)
    # -------------------------------------------------------------------------

    @abstractmethod
    def get_nodes_adapter(self, user_id: str) -> List[Dict[str, Any]]:
        """Returns registered/anchored spatial items mapped to frontend SpatialNode format."""
        pass

    @abstractmethod
    def search_item_adapter(self, user_id: str, item_label: str, target_room: Optional[str] = None) -> Dict[str, Any]:
        """Returns query result mapped to frontend SpatialSearchResult format."""
        pass

    @abstractmethod
    def anchor_item_adapter(
        self,
        user_id: str,
        item_label: str,
        coordinates: Dict[str, float],
        room_name: str = "Unassigned Room"
    ) -> Dict[str, Any]:
        """Allows direct landmark/item anchoring compatible with frontend anchorItem()."""
        pass
