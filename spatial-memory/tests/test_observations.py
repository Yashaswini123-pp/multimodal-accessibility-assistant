"""
Tests for sensory ObservationEvent ingestion, validation, and linking.
"""

import pytest
from pydantic import ValidationError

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


def test_record_observation_with_known_location(memory):
    obs = memory.record_observation(ObservationEventCreate(
        user_id="user_1",
        object_label="cane",
        location_description="Leaning on the desk",
        detection_confidence=0.92,
        location_confidence=0.88,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=-0.5,
        pos_y=0.0,
        pos_z=1.5,
        room_name="Office"
    ))
    assert obs.user_id == "user_1"
    assert obs.object_label == "cane"
    assert obs.pos_x == -0.5
    assert obs.room_name == "Office"
    assert obs.observation_id.startswith("obs_")


def test_unknown_location_validation_rules():
    # Valid unknown location: 0.0 location_confidence and no coordinates
    obs = ObservationEventCreate(
        user_id="user_1",
        object_label="keys",
        detection_confidence=0.85,
        location_confidence=0.0,
        location_source=LocationSource.UNKNOWN,
        observation_source=ObservationSource.EDGE_CAMERA
    )
    assert obs.location_source == LocationSource.UNKNOWN
    assert obs.location_confidence == 0.0

    # Invalid: UNKNOWN location with non-zero location_confidence
    with pytest.raises(ValidationError):
        ObservationEventCreate(
            user_id="user_1",
            object_label="keys",
            detection_confidence=0.85,
            location_confidence=0.5,  # Invalid for UNKNOWN
            location_source=LocationSource.UNKNOWN,
            observation_source=ObservationSource.EDGE_CAMERA
        )

    # Invalid: UNKNOWN location with fabricated coordinates
    with pytest.raises(ValidationError):
        ObservationEventCreate(
            user_id="user_1",
            object_label="keys",
            detection_confidence=0.85,
            location_confidence=0.0,
            location_source=LocationSource.UNKNOWN,
            observation_source=ObservationSource.EDGE_CAMERA,
            pos_x=1.0,  # Invalid
            pos_z=2.0
        )


def test_automatic_personal_item_linking(memory):
    item = memory.register_item(PersonalItemCreate(
        user_id="user_1",
        item_id="cane_123",
        item_name="White Folding Cane",
        category="mobility"
    ))

    # Ingest observation with object_label="cane" and item_id=None
    obs = memory.record_observation(ObservationEventCreate(
        user_id="user_1",
        object_label="cane",
        detection_confidence=0.90,
        location_confidence=0.85,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.EDGE_CAMERA,
        pos_x=0.0,
        pos_z=2.0,
        room_name="Hallway"
    ))

    # Verify auto-linked to cane_123
    assert obs.item_id == "cane_123"
    assert obs.matching_confidence >= 0.60
