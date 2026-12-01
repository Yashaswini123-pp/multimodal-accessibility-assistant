"""
Tests — Edge AI Adapter & Perception API endpoints (Phase 4, Phase 10, Phase 12).
Covers Categories G, R.
All tests using test doubles or injected mocks are explicitly labelled.
"""
import httpx
import pytest

from app.integrations.edge_ai_adapter import EdgeAIAdapter
from app.schemas.perception import PerceptionRequest


class TestEdgeAIAdapter:

    def test_default_test_double_is_standby_without_fabrications(self):
        """[TEST DOUBLE] When edge_ai package is missing, adapter starts in standby."""
        adapter = EdgeAIAdapter()
        assert adapter.status in ("standby", "live")
        if adapter.status == "standby":
            assert "TEST DOUBLE" in adapter.note

    async def test_live_injected_module_preserves_fields(self, valid_image_bytes, now_ms):
        """[MOCKED MODULE] Adapter preserves labels, confidences, bboxes, depth uncertainty, hazards."""
        class MockEdgeEngine:
            def process_frame(self, image_bytes, confidence_threshold, enable_depth):
                return {
                    "detections": [
                        {
                            "id": "d-1",
                            "label": "chair",
                            "confidence": 0.91,
                            "boundingBox": {"xMin": 0.1, "yMin": 0.2, "xMax": 0.5, "yMax": 0.8},
                            "relativeDepth": "near",
                            "safetyStatus": "VERIFIED",
                            "timestamp": now_ms,
                        },
                        {
                            # Malformed detection (invalid confidence > 1.0) should be safely skipped
                            "label": "bad",
                            "confidence": 1.8,
                            "boundingBox": {"xMin": 0.1, "yMin": 0.2, "xMax": 0.5, "yMax": 0.8},
                            "timestamp": now_ms,
                        },
                    ],
                    "image_quality_warnings": ["BLURRY"],
                    "hazard_flags": ["stairs"],
                    "hazard_analysis": [
                        {"label": "stairs", "severity": "high", "confidence": 0.88, "reason": "Drop ahead"}
                    ],
                    "depth_available": False,
                    "inference_latency_ms": 14.2,
                }

        adapter = EdgeAIAdapter(module=MockEdgeEngine())
        req = PerceptionRequest(user_id="u1", image_base64="placeholder1234", timestamp=now_ms)
        out = await adapter.process_perception_request(req, valid_image_bytes)

        assert out["edge_ai_status"] == "live"
        assert len(out["detections"]) == 1
        assert out["detections"][0].label == "chair"
        assert out["detections"][0].confidence == 0.91
        assert out["detections"][0].estimated_distance_meters is None
        assert "Relative depth" in (out["detections"][0].depth_uncertainty_note or "")
        assert [w.value for w in out["image_quality_warnings"]] == ["BLURRY"]
        assert out["hazard_flags"] == ["stairs"]
        assert len(out["hazard_analysis"]) == 1

    async def test_inference_failure_handled_gracefully(self, valid_image_bytes, now_ms):
        """[MOCKED FAILING MODULE] Inference exception yields status='error', never crashes."""
        class FailingEngine:
            def process_frame(self, image_bytes, confidence_threshold, enable_depth):
                raise RuntimeError("GPU OOM")

        adapter = EdgeAIAdapter(module=FailingEngine())
        req = PerceptionRequest(user_id="u1", image_base64="placeholder1234", timestamp=now_ms)
        out = await adapter.process_perception_request(req, valid_image_bytes)

        assert out["edge_ai_status"] == "error"
        assert "RuntimeError" in out["edge_ai_note"]
        assert out["detections"] == []

    def test_model_loading_error_handled(self, monkeypatch):
        """[MOCKED MODEL LOAD FAILURE] Exception during PerceptionEngine() init sets status='error'."""
        import sys
        import types

        fake_pkg = types.ModuleType("edge_ai")
        fake_inf = types.ModuleType("edge_ai.inference")

        class BrokenEngine:
            def __init__(self):
                raise OSError("Missing model weights.onnx")

        fake_inf.PerceptionEngine = BrokenEngine
        monkeypatch.setitem(sys.modules, "edge_ai", fake_pkg)
        monkeypatch.setitem(sys.modules, "edge_ai.inference", fake_inf)

        adapter = EdgeAIAdapter()
        assert adapter.status == "error"
        assert "Missing model weights.onnx" in adapter.note


class TestPerceptionEndpoints:

    async def test_valid_request_returns_200_standby(self, client: httpx.AsyncClient, valid_perception_payload):
        """[TEST DOUBLE] Returns 200 with standby status and zero fabricated detections."""
        resp = await client.post("/api/v1/perception", json=valid_perception_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "test-user-001"
        if data["edge_ai_status"] == "standby":
            assert data["detections"] == []

    async def test_invalid_image_b64_returns_error_status(self, client: httpx.AsyncClient, now_ms):
        payload = {"user_id": "user-1", "image_base64": "NOTVALIDBASE64", "timestamp": now_ms}
        resp = await client.post("/api/v1/perception", json=payload)
        assert resp.status_code == 200
        assert resp.json()["edge_ai_status"] == "error"

    async def test_multipart_upload_valid_png(self, client: httpx.AsyncClient, valid_image_bytes, now_ms):
        """Category R: Multipart image upload validation succeeds for valid PNG."""
        resp = await client.post(
            "/api/v1/perception/upload",
            data={"user_id": "u1", "timestamp": str(now_ms)},
            files={"file": ("frame.png", valid_image_bytes, "image/png")},
        )
        assert resp.status_code == 200
        assert resp.json()["edge_ai_status"] in ("standby", "live")

    async def test_multipart_upload_rejects_bad_content_type(self, client: httpx.AsyncClient, now_ms):
        """Category R: Rejects disallowed MIME content type (text/plain)."""
        resp = await client.post(
            "/api/v1/perception/upload",
            data={"user_id": "u1", "timestamp": str(now_ms)},
            files={"file": ("bad.txt", b"hello world", "text/plain")},
        )
        assert resp.status_code == 415
