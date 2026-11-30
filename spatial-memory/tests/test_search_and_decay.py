"""
Tests for temporal confidence decay, uncertainty radius, staleness, and anti-hallucination.
"""

from datetime import datetime, timezone, timedelta
import pytest

from spatial_memory import (
    MemoryManager,
    PersonalItemCreate,
    ObservationEventCreate,
    LocationSource,
    ObservationSource,
    ObservationStatus,
    SpatialMemoryConfig,
)


@pytest.fixture
def memory():
    cfg = SpatialMemoryConfig.in_memory()
    cfg.confidence_decay_half_life_sec = 3600.0  # 1 hour
    cfg.stale_threshold_sec = 86400.0           # 24 hours
    mgr = MemoryManager(cfg)
    yield mgr
    mgr.close()


def test_recent_observation_confirmed_status(memory):
    cane = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Cane", category="mobility"))
    now = datetime.now(timezone.utc)
    t_recent = (now - timedelta(seconds=10)).isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=cane.item_id, object_label="cane",
        location_description="In front of sofa",
        observed_at=t_recent,
        detection_confidence=0.95,
        location_confidence=0.95,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.2, pos_z=1.5, room_name="Living Room"
    ))

    result = memory.search_item("u1", "cane")
    assert result is not None
    assert result.status == ObservationStatus.CONFIRMED_RECENT
    assert result.is_currently_verified is True
    assert result.effective_confidence >= 0.90
    assert "in front of you" in result.speech_announcement.lower()


def test_historical_observation_decays_and_never_claims_presence(memory):
    cane = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Cane", category="mobility"))
    now = datetime.now(timezone.utc)
    # Seen 2 hours ago (2 half-lives: 1.0 -> 0.5 -> 0.25)
    t_2hr_ago = (now - timedelta(hours=2)).isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=cane.item_id, object_label="cane",
        location_description="By the front door",
        observed_at=t_2hr_ago,
        detection_confidence=0.90,
        location_confidence=0.90,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=-1.0, pos_z=2.0, room_name="Hallway"
    ))

    result = memory.search_item("u1", "cane")
    assert result is not None
    assert result.status in (ObservationStatus.LAST_SEEN_HISTORICAL, ObservationStatus.UNCERTAIN)
    # Anti-hallucination guarantee:
    assert result.is_currently_verified is False
    assert result.effective_confidence < 0.90
    assert "was last seen" in result.speech_announcement.lower() or "was seen" in result.speech_announcement.lower()


def test_stale_observation_flagging(memory):
    cane = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Cane", category="mobility"))
    now = datetime.now(timezone.utc)
    # Seen 30 hours ago (> 24 hour staleness threshold)
    t_stale = (now - timedelta(hours=30)).isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=cane.item_id, object_label="cane",
        location_description="On the desk",
        observed_at=t_stale,
        detection_confidence=0.90,
        location_confidence=0.85,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0, pos_z=2.0, room_name="Office"
    ))

    result = memory.search_item("u1", "cane")
    assert result is not None
    assert result.status == ObservationStatus.STALE
    assert result.is_currently_verified is False
    assert "outdated" in result.speech_announcement.lower()


def test_unknown_location_query_handling(memory):
    keys = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Keys", category="keys"))
    now = datetime.now(timezone.utc)
    t_recent = (now - timedelta(seconds=20)).isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=keys.item_id, object_label="keys",
        location_description=None,
        observed_at=t_recent,
        detection_confidence=0.80,
        location_confidence=0.0,
        location_source=LocationSource.UNKNOWN,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=None, pos_z=None
    ))

    result = memory.search_item("u1", "keys")
    assert result is not None
    assert result.status == ObservationStatus.UNKNOWN_LOCATION
    assert result.position is None
    assert "exact location could not be confirmed" in result.speech_announcement.lower()
