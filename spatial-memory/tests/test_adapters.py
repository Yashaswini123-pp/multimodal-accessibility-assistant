"""
Tests for Edge-AI perception adapter and frontend adapter contracts.
"""

from spatial_memory import (
    MemoryManager,
    PersonalItemCreate,
)
from spatial_memory.adapters.edge_ai_adapter import EdgeAiPerceptionAdapter
from spatial_memory.models.observation import LocationSource


def test_edge_ai_adapter_with_bounding_box():
    raw_detection = {
        "id": "det-99",
        "label": "backpack",
        "confidence": 0.94,
        "boundingBox": {"xMin": 0.2, "yMin": 0.1, "xMax": 0.6, "yMax": 0.8},
        "estimatedDistanceMeters": 2.0,
        "safetyStatus": "VERIFIED",
        "timestamp": 1732345678000
    }

    obs = EdgeAiPerceptionAdapter.detection_to_observation(
        user_id="user_1",
        detection=raw_detection,
        room_name="Living Room",
        location_description="On the floor"
    )

    assert obs.user_id == "user_1"
    assert obs.object_label == "backpack"
    assert obs.detection_confidence == 0.94
    assert obs.pos_z == 2.0
    assert obs.location_source == LocationSource.EDGE_INFERRED
    assert obs.metadata_payload is not None
    assert obs.metadata_payload["edge_detection_id"] == "det-99"


def test_edge_ai_adapter_without_distance():
    raw_detection = {
        "id": "det-100",
        "label": "keys",
        "confidence": 0.85,
        "boundingBox": None,
        "estimatedDistanceMeters": None,
        "safetyStatus": "VERIFIED"
    }

    obs = EdgeAiPerceptionAdapter.detection_to_observation(
        user_id="user_1",
        detection=raw_detection
    )

    assert obs.object_label == "keys"
    assert obs.location_source == LocationSource.UNKNOWN
    assert obs.location_confidence == 0.0
    assert obs.pos_x is None
    assert obs.pos_z is None
