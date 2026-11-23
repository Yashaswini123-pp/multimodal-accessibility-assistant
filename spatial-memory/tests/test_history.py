"""
Tests for episodic observation history, date filtering, conflict detection, and retention.
"""

from datetime import datetime, timezone, timedelta
import pytest

from spatial_memory import (
    MemoryManager,
    PersonalItemCreate,
    ObservationEventCreate,
    LocationSource,
    ObservationSource,
)


@pytest.fixture
def memory():
    mgr = MemoryManager.create_in_memory()
    yield mgr
    mgr.close()


def test_history_date_filtering_and_sorting(memory):
    item = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Cane", category="mobility"))
    now = datetime.now(timezone.utc)

    t1 = (now - timedelta(hours=3)).isoformat()
    t2 = (now - timedelta(hours=2)).isoformat()
    t3 = (now - timedelta(hours=1)).isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="cane",
        observed_at=t1, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0, pos_z=1.0, room_name="Bedroom"
    ))
    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="cane",
        observed_at=t2, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.5, pos_z=2.0, room_name="Living Room"
    ))
    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="cane",
        observed_at=t3, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=-0.2, pos_z=1.5, room_name="Hallway"
    ))

    # Oldest to newest
    asc_history = memory.get_item_history("u1", item.item_id, ascending=True)
    assert asc_history[0].observed_at == t1
    assert asc_history[-1].observed_at == t3

    # Date range filtering: between t1 and t2
    ranged = memory.get_item_history("u1", item.item_id, start_time=t1, end_time=t2)
    assert len(ranged) == 2

    # Oldest and latest helpers
    oldest = memory.get_oldest_observation("u1", item.item_id)
    assert oldest is not None
    assert oldest.observed_at == t1


def test_conflict_detection(memory):
    item = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Keys", category="keys"))
    now = datetime.now(timezone.utc)

    # Two sightings within 1 minute in completely different rooms
    t1 = (now - timedelta(seconds=60)).isoformat()
    t2 = now.isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="keys",
        observed_at=t1, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0, pos_z=1.0, room_name="Kitchen", location_description="On the kitchen island"
    ))
    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="keys",
        observed_at=t2, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=1.0, pos_z=2.0, room_name="Bedroom", location_description="On the bedside table"
    ))

    conflicts = memory.detect_conflicts("u1", item.item_id, window_sec=120.0)
    assert len(conflicts) == 1
    assert conflicts[0]["time_delta_seconds"] <= 60.0
    assert "Kitchen" in str(conflicts[0])
    assert "Bedroom" in str(conflicts[0])


def test_retention_pruning(memory):
    item = memory.register_item(PersonalItemCreate(user_id="u1", item_name="Cane", category="mobility"))
    now = datetime.now(timezone.utc)

    old_time = (now - timedelta(days=100)).isoformat()
    recent_time = (now - timedelta(days=5)).isoformat()

    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="cane",
        observed_at=old_time, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0, pos_z=1.0, room_name="Old Room"
    ))
    memory.record_observation(ObservationEventCreate(
        user_id="u1", item_id=item.item_id, object_label="cane",
        observed_at=recent_time, detection_confidence=0.9, location_confidence=0.9,
        location_source=LocationSource.EDGE_INFERRED, observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0, pos_z=1.0, room_name="Recent Room"
    ))

    assert len(memory.get_item_history("u1", item.item_id)) == 2

    # Prune observations older than 30 days
    pruned = memory.apply_retention_policy("u1", retention_days=30)
    assert pruned == 1

    remaining = memory.get_item_history("u1", item.item_id)
    assert len(remaining) == 1
    assert remaining[0].room_name == "Recent Room"
