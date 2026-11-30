"""
Tests — Grounded AI Reasoning & Hallucination Safety (Phases 7, 8, 12).
Covers Categories K, L, M, N.
"""
import time
import httpx

from app.safety.evidence_checker import EvidenceChecker
from app.safety.uncertainty import phrase_confidence, phrase_distance, phrase_memory_age
from app.schemas.memory import LocationSource, MemorySearchResult, SpatialNode, SpatialVector3
from app.schemas.ocr import OCRResponse, OCRStatus
from app.schemas.perception import BoundingBox, DetectionResult, SafetyVerificationStatus
from app.schemas.reasoning import EvidenceBundle
from app.services.reasoning_service import ReasoningService


class TestEvidenceCheckerAndContradictions:

    def setup_method(self):
        self.checker = EvidenceChecker(strict_mode=True)

    def test_clean_grounded_response_passes(self):
        det = DetectionResult(
            label="chair",
            confidence=0.88,
            boundingBox=BoundingBox(xMin=0.1, yMin=0.1, xMax=0.5, yMax=0.8),
            safetyStatus=SafetyVerificationStatus.VERIFIED,
            timestamp=1000,
        )
        result = self.checker.validate_response(
            response_text="A chair is visible in the image.",
            detections=[det],
            ocr_result=None,
            memory_results=[],
            hazard_flags=[],
            depth_available=False,
        )
        assert result["is_safe"] is True
        assert result["validation_status"] == "passed"

    def test_exact_metric_distance_without_depth_rejected(self):
        """Category L: Exact metric distance without depth sensor must be flagged."""
        result = self.checker.validate_response(
            response_text="The object is 2.5 metres away.",
            detections=[],
            ocr_result=None,
            memory_results=[],
            hazard_flags=[],
            depth_available=False,
        )
        assert result["is_safe"] is False
        assert result["validation_status"] == "modified"
        assert result["rejected_claims"]

    def test_navigation_claim_without_hazard_rejected(self):
        """Category L: 'blocking your path' without hazard evidence is rejected."""
        result = self.checker.validate_response(
            response_text="There is a chair blocking your path.",
            detections=[],
            ocr_result=None,
            memory_results=[],
            hazard_flags=[],
            depth_available=False,
        )
        assert result["is_safe"] is False
        assert "blocking your path" in result["rejected_claims"]

    def test_stale_memory_cannot_assert_current_location(self):
        """Category M/L: Even when memory exists, 'is currently there' without live detection is unsafe."""
        node = SpatialNode(
            label="bag",
            roomName="bedroom",
            position=SpatialVector3(x=1.0, y=0.0, z=0.0),
            confidence=0.9,
            lastObservedTimestamp=1000,
        )
        mem = [MemorySearchResult(node=node, match_confidence=0.9)]
        result = self.checker.validate_response(
            response_text="Your bag is currently in the bedroom.",
            detections=[],  # No live detection confirming it!
            ocr_result=None,
            memory_results=mem,
            hazard_flags=[],
            depth_available=False,
        )
        assert result["is_safe"] is False
        assert "is currently" in result["rejected_claims"]

    def test_low_confidence_ocr_asserted_as_certain_rejected(self):
        """Category L/M: Low confidence OCR cannot be presented as 'the text says'."""
        ocr = OCRResponse(
            request_id="r1",
            user_id="u1",
            status=OCRStatus.LOW_CONFIDENCE,
            extracted_text=None,
            low_confidence_text="E??T",
            ocr_engine="tesseract",
            timestamp=1000,
        )
        result = self.checker.validate_response(
            response_text="The text says EXIT.",
            detections=[],
            ocr_result=ocr,
            memory_results=[],
            hazard_flags=[],
            depth_available=False,
        )
        assert result["is_safe"] is False
        assert result["validation_status"] == "modified"

    def test_contradiction_no_objects_when_detections_exist(self):
        """Category N: Contradiction detected when response denies detections that exist."""
        det = DetectionResult(
            label="chair",
            confidence=0.92,
            boundingBox=BoundingBox(xMin=0.1, yMin=0.1, xMax=0.5, yMax=0.8),
            timestamp=1000,
        )
        result = self.checker.validate_response(
            response_text="No objects are visible in the frame.",
            detections=[det],
            ocr_result=None,
            memory_results=[],
            hazard_flags=[],
        )
        assert result["contradictions"]
        assert result["is_safe"] is False

    def test_contradiction_invented_visible_object(self):
        """Category N/L: Rejects hallucinated visible object not present in detections."""
        result = self.checker.validate_response(
            response_text="A dog is visible near the door.",
            detections=[],
            ocr_result=None,
            memory_results=[],
            hazard_flags=[],
        )
        assert result["is_safe"] is False
        assert any("dog" in c for c in result["rejected_claims"])

    def test_contradiction_conflicting_memory_rooms(self):
        """Category N: Flags conflicting room locations across multiple memory nodes."""
        n1 = SpatialNode(label="keys", roomName="kitchen", position=SpatialVector3(x=0, y=0, z=0), confidence=0.8, lastObservedTimestamp=1000)
        n2 = SpatialNode(label="keys", roomName="office", position=SpatialVector3(x=2, y=0, z=0), confidence=0.8, lastObservedTimestamp=2000)
        res = self.checker.validate_response(
            response_text="Keys were observed in memory records.",
            detections=[],
            ocr_result=None,
            memory_results=[
                MemorySearchResult(node=n1, match_confidence=0.8),
                MemorySearchResult(node=n2, match_confidence=0.8),
            ],
            hazard_flags=[],
        )
        assert any("Conflicting location observations" in c for c in res["contradictions"])


class TestGroundedReasoningService:

    async def test_provider_failure_falls_back_safely(self):
        """Category K [MOCKED FAILING AI PROVIDER]: Falls back to grounded context without crashing."""
        class BrokenAIProvider:
            async def generate(self, prompt: str, context: str) -> str:
                raise TimeoutError("Cloud VLM timeout")

        svc = ReasoningService(provider=BrokenAIProvider())
        res = await svc.answer(
            request_id="req-fail",
            user_id="u1",
            question="What is visible?",
            evidence=EvidenceBundle(),
            timestamp=1000,
        )
        assert "OfflineFallback" in res.reasoning_provider
        assert "No sensor detections" in res.answer
        assert "External AI provider unavailable" in (res.uncertainty_note or "")

    async def test_hallucinating_provider_is_caught_by_safety_layer(self):
        """Category K/L [MOCKED HALLUCINATING AI]: Safety layer flags unsupported claims from LLM."""
        class HallucinatingAI:
            async def generate(self, prompt: str, context: str) -> str:
                return "A bicycle is visible and it is 2 metres away blocking your path."

        svc = ReasoningService(provider=HallucinatingAI())
        res = await svc.answer(
            request_id="req-hal",
            user_id="u1",
            question="What is ahead?",
            evidence=EvidenceBundle(),
            timestamp=1000,
        )
        assert res.safety_validation_status == "modified"
        assert res.rejected_claims
        assert "System Safety Qualification" in res.answer


class TestReasoningEndpointAndUncertainty:

    def test_uncertainty_helpers(self):
        assert "high" in phrase_confidence(0.95)
        assert "moderate" in phrase_confidence(0.75)
        assert "low" in phrase_confidence(0.55)
        assert "very low" in phrase_confidence(0.2)
        assert "unavailable" in phrase_distance(1.5, depth_available=False)
        assert "unknown" in phrase_distance(None, depth_available=False)
        assert "hour" in phrase_memory_age(2.0)
        assert "day" in phrase_memory_age(48.0)

    async def test_reasoning_endpoint_empty_evidence_is_honest(self, client: httpx.AsyncClient, valid_reasoning_payload):
        resp = await client.post("/api/v1/reasoning/answer", json=valid_reasoning_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "no sensor detections" in data["answer"].lower() or "unavailable" in data["answer"].lower()
        assert data["safety_validation_status"] == "passed"

    async def test_reasoning_endpoint_with_detection_and_ocr(self, client: httpx.AsyncClient, now_ms):
        payload = {
            "user_id": "u1",
            "question": "What does the sign say and what objects are visible?",
            "evidence": {
                "detections": [
                    {
                        "id": "det-1",
                        "label": "door",
                        "confidence": 0.91,
                        "boundingBox": {"xMin": 0.1, "yMin": 0.1, "xMax": 0.6, "yMax": 0.9},
                        "relativeDepth": "near",
                        "safetyStatus": "VERIFIED",
                        "timestamp": now_ms,
                    }
                ],
                "ocr_result": {
                    "request_id": "o1",
                    "user_id": "u1",
                    "status": "success",
                    "extracted_text": "EXIT",
                    "ocr_engine": "tesseract",
                    "overall_confidence": 0.94,
                    "timestamp": now_ms,
                },
                "image_quality_warnings": [],
                "hazard_flags": [],
                "memory_results": [],
            },
            "timestamp": now_ms,
        }
        resp = await client.post("/api/v1/reasoning/answer", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "door" in data["answer"].lower()
        assert "exit" in data["answer"].lower()
        assert len(data["claims"]) >= 2
        assert len(data["evidence_sources"]) >= 2
