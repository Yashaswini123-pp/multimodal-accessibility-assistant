"""
Tests — API Orchestration, Partial Failures, Timeouts, Frontend Contract Compatibility (Phases 9, 11, 12).
Covers Categories O, P, S, T.
"""
import asyncio
import httpx

from app.services.orchestration import OrchestrationService


class TestOrchestrationPartialSuccessAndTimeouts:

    async def test_assist_endpoint_runs_cleanly_in_standby(
        self, client: httpx.AsyncClient, valid_image_b64, now_ms
    ):
        """Category S: Unified /api/v1/assist returns structured response across modules."""
        resp = await client.post("/api/v1/assist", json={
            "user_id": "u1",
            "question": "What is visible and what does the sign say?",
            "image_base64": valid_image_b64,
            "run_perception": True,
            "run_ocr": True,
            "memory_query_item": "keys",
            "timestamp": now_ms,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "perception" in data
        assert "ocr" in data
        assert "memory" in data
        assert "reasoning" in data
        assert len(data["module_statuses"]) == 4

    async def test_partial_success_when_ocr_fails_but_perception_and_memory_succeed(
        self, client: httpx.AsyncClient, valid_image_b64, now_ms, monkeypatch
    ):
        """
        Category O [MOCKED OCR TIMEOUT]:
        When OCR times out/fails, /api/v1/assist preserves perception and memory outputs
        and reports overall_status='partial_success'.
        """
        from app.services.orchestration import orchestration_service
        from app.schemas.ocr import OCRResponse, OCRStatus

        async def failing_ocr(*args, **kwargs):
            return OCRResponse(
                request_id="r",
                user_id="u1",
                status=OCRStatus.ENGINE_ERROR,
                processing_note="Simulated OCR engine crash",
                ocr_engine="tesseract",
                timestamp=now_ms,
            )

        monkeypatch.setattr(orchestration_service, "run_ocr", failing_ocr)
        resp = await client.post("/api/v1/assist", json={
            "user_id": "u1",
            "question": "Describe the scene",
            "image_base64": valid_image_b64,
            "run_perception": True,
            "run_ocr": True,
            "memory_query_item": "keys",
            "timestamp": now_ms,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["overall_status"] == "partial_success"
        assert data["perception"] is not None
        assert data["ocr"]["status"] == "engine_error"
        ocr_mod = [m for m in data["module_statuses"] if m["module"] == "ocr"][0]
        assert ocr_mod["status"] == "error"

    async def test_timeout_handling_in_orchestration(self, valid_image_b64, now_ms, monkeypatch):
        """Category P [MOCKED SLOW ADAPTER]: Verifies asyncio timeout guards on Edge AI & Memory."""
        from app.integrations import edge_ai_adapter, spatial_memory_adapter
        from app.schemas.memory import MemorySearchRequest
        from app.schemas.perception import PerceptionRequest

        async def slow_edge(*args, **kwargs):
            await asyncio.sleep(0.5)
            return {}

        async def slow_mem(*args, **kwargs):
            await asyncio.sleep(0.5)
            return {}

        orch = OrchestrationService()
        orch.EDGE_AI_TIMEOUT = 0.05
        orch.SPATIAL_MEMORY_TIMEOUT = 0.05

        monkeypatch.setattr(edge_ai_adapter.edge_ai_adapter, "process_perception_request", slow_edge)
        monkeypatch.setattr(spatial_memory_adapter.spatial_memory_adapter, "search", slow_mem)

        p_res = await orch.run_perception(
            PerceptionRequest(user_id="u1", image_base64=valid_image_b64, timestamp=now_ms)
        )
        assert p_res.edge_ai_status == "error"
        assert "timed out" in (p_res.edge_ai_note or "").lower()

        m_res = await orch.run_memory_search(
            MemorySearchRequest(user_id="u1", item_label="keys", timestamp=now_ms)
        )
        assert m_res.spatial_memory_status == "error"
        assert "timed out" in (m_res.spatial_memory_note or "").lower()


class TestFrontendContractCompatibility:

    async def test_query_cloud_vlm_contract(self, client: httpx.AsyncClient, valid_image_b64, now_ms):
        """Category T: /api/v1/reasoning/vlm matches frontend IBackendAdapter.queryCloudVLM."""
        resp = await client.post("/api/v1/reasoning/vlm", json={
            "prompt": "Describe what is in front of me",
            "frameBase64": valid_image_b64,
            "timestamp": now_ms,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "text" in data
        assert 0.0 <= data["confidence"] <= 1.0
        assert "latencyMs" in data

    async def test_sync_spatial_memory_contract(self, client: httpx.AsyncClient, now_ms):
        """Category T: /api/v1/memory/sync matches frontend IBackendAdapter.syncSpatialMemory."""
        resp = await client.post("/api/v1/memory/sync", json={
            "user_id": "u1",
            "nodes": [
                {
                    "id": "node-1",
                    "label": "cane",
                    "roomName": "entryway",
                    "position": {"x": 0.5, "y": 1.0, "z": 0.2},
                    "confidence": 0.9,
                    "lastObservedTimestamp": now_ms,
                    "tags": ["mobility"],
                }
            ],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["syncedCount"] == 1
        assert "timestamp" in data

    async def test_report_telemetry_contract(self, client: httpx.AsyncClient, now_ms):
        """Category T: /api/v1/telemetry/report matches frontend IBackendAdapter.reportTelemetry."""
        resp = await client.post("/api/v1/telemetry/report", json={
            "edgeLatencyMs": 14.5,
            "cloudLatencyMs": 55.2,
            "networkRttMs": 12.1,
            "fps": 29.5,
            "confidenceThreshold": 0.5,
            "frameDropCount": 0,
            "lastUpdated": now_ms,
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "recorded"
