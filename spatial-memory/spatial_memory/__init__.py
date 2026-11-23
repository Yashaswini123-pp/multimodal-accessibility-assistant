"""
Episodic Spatial Memory and Teachable Personal-Item Finder.
Designed for Low-Latency, Hallucination-Safe Assistive Systems.
"""

from .config import SpatialMemoryConfig
from .database.connection import DatabaseConnection
from .interfaces.memory_interface import ISpatialMemoryEngine
from .matching.item_matcher import ItemMatcher, MatchCandidate, VisualMatcherProtocol
from .models.item import (
    PersonalItemBase,
    PersonalItemCreate,
    PersonalItemUpdate,
    PersonalItemResponse,
)
from .models.observation import (
    LocationSource,
    ObservationSource,
    ObservationStatus,
    SpatialVector3D,
    ObservationEventCreate,
    ObservationEventResponse,
    LastSeenResult,
)
from .models.settings import (
    UserMemorySettingsBase,
    UserMemorySettingsCreate,
    UserMemorySettingsUpdate,
    UserMemorySettingsResponse,
)
from .services.item_service import DuplicateItemError
from .services.memory_manager import MemoryManager

__all__ = [
    "SpatialMemoryConfig",
    "DatabaseConnection",
    "ISpatialMemoryEngine",
    "ItemMatcher",
    "MatchCandidate",
    "VisualMatcherProtocol",
    "PersonalItemBase",
    "PersonalItemCreate",
    "PersonalItemUpdate",
    "PersonalItemResponse",
    "DuplicateItemError",
    "UserMemorySettingsBase",
    "UserMemorySettingsCreate",
    "UserMemorySettingsUpdate",
    "UserMemorySettingsResponse",
    "LocationSource",
    "ObservationSource",
    "ObservationStatus",
    "SpatialVector3D",
    "ObservationEventCreate",
    "ObservationEventResponse",
    "LastSeenResult",
    "MemoryManager",
]
