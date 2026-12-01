"""
Tests for multi-tenant data isolation and privacy security.
"""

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


def test_strict_multi_tenant_isolation(memory):
    # Register items for User A and User B
    cane_a = memory.register_item(PersonalItemCreate(
        user_id="user_a",
        item_id="cane_a",
        item_name="Sarah's Cane",
        category="mobility"
    ))
    cane_b = memory.register_item(PersonalItemCreate(
        user_id="user_b",
        item_id="cane_b",
        item_name="David's Cane",
        category="mobility"
    ))

    # Record observation for User A
    memory.record_observation(ObservationEventCreate(
        user_id="user_a",
        item_id=cane_a.item_id,
        object_label="cane",
        detection_confidence=0.95,
        location_confidence=0.90,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0, pos_z=2.0, room_name="Living Room"
    ))

    # User B should see 0 items belonging to User A
    user_b_items = memory.list_items("user_b")
    assert len(user_b_items) == 1
    assert user_b_items[0].item_id == "cane_b"

    # User B querying User A's item returns None
    assert memory.get_item("user_b", "cane_a") is None

    # User B searching for "Sarah's Cane" returns None
    assert memory.search_item("user_b", "Sarah's Cane") is None

    # User B querying User A's observation history returns empty list
    assert memory.get_item_history("user_b", cane_a.item_id) == []

    # Deleting User A's data does not affect User B
    memory.clear_user_data("user_a")
    assert memory.list_items("user_a") == []
    assert len(memory.list_items("user_b")) == 1
