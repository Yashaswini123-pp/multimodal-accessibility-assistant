"""
Tests for MemoryManager facade and Member 1 Frontend Adapter compatibility.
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


def test_frontend_adapter_anchor_item(memory):
    node = memory.anchor_item_adapter(
        user_id="user_1",
        item_label="Office Desk",
        coordinates={"x": 1.5, "y": 0.0, "z": 2.0},
        room_name="Study / Office"
    )
    assert node["label"] == "Office Desk"
    assert node["roomName"] == "Study / Office"
    assert node["position"]["x"] == 1.5
    assert node["position"]["z"] == 2.0
    assert node["confidence"] == 1.0


def test_frontend_adapter_get_nodes(memory):
    memory.anchor_item_adapter(
        user_id="user_1",
        item_label="Desk",
        coordinates={"x": 1.0, "y": 0.0, "z": 2.0},
        room_name="Office"
    )
    nodes = memory.get_nodes_adapter("user_1")
    assert len(nodes) == 1
    assert nodes[0]["label"] == "Desk"
    assert "position" in nodes[0]


def test_frontend_adapter_search_item(memory):
    memory.anchor_item_adapter(
        user_id="user_1",
        item_label="Keys",
        coordinates={"x": -1.2, "y": 0.0, "z": 1.8},
        room_name="Dining Room"
    )

    # Search existing item
    res = memory.search_item_adapter("user_1", "keys")
    assert res["success"] is True
    assert res["item"] is not None
    assert res["item"]["label"] == "Keys"
    assert res["distanceEstimateMeters"] is not None
    assert res["relativeBearingDegrees"] is not None
    assert res["relativeBearingDegrees"] < 0  # Left angle

    # Search non-existent item
    missing = memory.search_item_adapter("user_1", "backpack")
    assert missing["success"] is False
    assert "not found" in missing["message"]
