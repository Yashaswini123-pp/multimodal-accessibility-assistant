"""
Tests — Pydantic schema validation (Phase 3).
Covers Categories C, D.
"""
import pytest
from pydantic import ValidationError

from app.schemas.perception import (
    BoundingBox,
    DetectionResult,
    PerceptionRequest,
    RelativeDepthLevel,
    SafetyVerificationStatus,
)
from app.schemas.memory import MemorySearchRequest, ObservationRecordRequest, SpatialVector3
from app.schemas.ocr import OCRRequest
from app.schemas.reasoning import AssistRequest, EvidenceBundle, ReasoningRequest
from app.schemas.telemetry import TelemetryMetrics


class TestBoundingBox:
    def test_valid_bounding_box(self):
        bb = BoundingBox(xMin=0.1, yMin=0.1, xMax=0.9, yMax=0.9)
        assert bb.x_min == 0.1

    def test_inverted_x_rejected(self):
        with pytest.raises(ValidationError):
            BoundingBox(xMin=0.9, yMin=0.1, xMax=0.1, yMax=0.9)

    def test_inverted_y_rejected(self):
        with pytest.raises(ValidationError):
            BoundingBox(xMin=0.1, yMin=0.9, xMax=0.9, yMax=0.1)

    def test_out_of_range_rejected(self):
        with pytest.raises(ValidationError):
            BoundingBox(xMin=-0.1, yMin=0.0, xMax=1.0, yMax=1.0)

    def test_equal_coords_rejected(self):
        with pytest.raises(ValidationError):
            BoundingBox(xMin=0.5, yMin=0.0, xMax=0.5, yMax=1.0)


class TestPerceptionSchemas:
    def test_valid_request(self, valid_image_b64, now_ms):
        req = PerceptionRequest(
            user_id="user-1",
            image_base64=valid_image_b64,
            timestamp=now_ms,
        )
        assert req.user_id == "user-1"

    def test_empty_user_id_rejected(self, valid_image_b64, now_ms):
        with pytest.raises(ValidationError):
            PerceptionRequest(user_id="   ", image_base64=valid_image_b64, timestamp=now_ms)

    def test_invalid_timestamp_rejected(self, valid_image_b64):
        with pytest.raises(ValidationError):
            PerceptionRequest(user_id="u1", image_base64=valid_image_b64, timestamp=-5)

    def test_confidence_out_of_range_rejected(self, valid_image_b64, now_ms):
        with pytest.raises(ValidationError):
            PerceptionRequest(
                user_id="u1",
                image_base64=valid_image_b64,
                timestamp=now_ms,
                confidence_threshold=1.5,
            )

    def test_missing_image_rejected(self, now_ms):
        with pytest.raises(ValidationError):
            PerceptionRequest(user_id="u1", timestamp=now_ms)

    def test_detection_preserves_depth_uncertainty(self, now_ms):
        det = DetectionResult(
            label="chair",
            confidence=0.82,
            boundingBox=BoundingBox(xMin=0.1, yMin=0.2, xMax=0.5, yMax=0.8),
            relativeDepth=RelativeDepthLevel.NEAR,
            depthUncertaintyNote="Approximate relative depth only",
            safetyStatus=SafetyVerificationStatus.VERIFIED,
            timestamp=now_ms,
        )
        assert det.estimated_distance_meters is None
        assert det.relative_depth == RelativeDepthLevel.NEAR
        assert "Approximate" in (det.depth_uncertainty_note or "")


class TestMemoryAndOCRAndReasoningSchemas:
    def test_valid_memory_search(self, now_ms):
        req = MemorySearchRequest(user_id="user-1", item_label="keys", timestamp=now_ms)
        assert req.item_label == "keys"

    def test_empty_item_label_rejected(self, now_ms):
        with pytest.raises(ValidationError):
            MemorySearchRequest(user_id="u1", item_label="  ", timestamp=now_ms)

    def test_max_results_clamped(self, now_ms):
        with pytest.raises(ValidationError):
            MemorySearchRequest(user_id="u1", item_label="bag", timestamp=now_ms, max_results=100)

    def test_observation_defaults_to_unconfirmed_personal_item(self, now_ms):
        obs = ObservationRecordRequest(
            user_id="u1",
            item_label="bottle",
            position=SpatialVector3(x=1.0, y=0.0, z=1.0),
            detection_confidence=0.75,
            location_confidence=0.5,
            timestamp=now_ms,
        )
        assert obs.is_personal_item_confirmed is False

    def test_valid_ocr_request(self, valid_image_b64, now_ms):
        req = OCRRequest(user_id="u1", image_base64=valid_image_b64, timestamp=now_ms)
        assert req.language_hint == "en"

    def test_valid_reasoning_and_assist_request(self, now_ms):
        req = ReasoningRequest(
            user_id="u1",
            question="What is visible?",
            evidence=EvidenceBundle(),
            timestamp=now_ms,
        )
        assert req.question == "What is visible?"

        assist = AssistRequest(user_id="u1", question="Describe scene", timestamp=now_ms)
        assert assist.run_perception is True

    def test_empty_question_rejected(self, now_ms):
        with pytest.raises(ValidationError):
            ReasoningRequest(
                user_id="u1",
                question="   ",
                evidence=EvidenceBundle(),
                timestamp=now_ms,
            )

    def test_telemetry_schema_compatibility(self, now_ms):
        t = TelemetryMetrics(
            edgeLatencyMs=12.4,
            cloudLatencyMs=45.0,
            networkRttMs=18.0,
            fps=24.5,
            confidenceThreshold=0.5,
            frameDropCount=1,
            lastUpdated=now_ms,
        )
        assert t.edge_latency_ms == 12.4
