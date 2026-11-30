"""
Tests — Spatial Memory Adapter & Endpoints (Phase 5, Phase 10, Phase 12).
Covers Categories H, Q.
Spatial Memory uses clearly labelled ephemeral test double when Member 3 is absent.
"""
import time
import httpx

from app.integrations.spatial_memory_adapter import SpatialMemoryAdapter
from app.schemas.memory import MemorySearchRequest


class TestSpatialMemoryUnitAndIsolation:

    async def test_clean_test_double_returns_empty(self, client: httpx.AsyncClient, valid_memory_search_payload):
        """[TEST DOUBLE] Clean state returns empty list, never fabricates memory."""
        resp = await client.post("/api/v1/memory/search", json=valid_memory_search_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["spatial_memory_status"] == "standby"
        assert data["results"] == []

    async def test_all_eight_operations_and_user_isolation(self, client: httpx.AsyncClient, now_ms):
        """
        [TEST DOUBLE] Tests all 8 Spatial Memory operations + strict user-level isolation (Cat H, Q):
        1. Anchor, 2. Record observation, 3. Search, 4. Last-seen,
        5. History, 6. Update, 7. Delete, 8. Clear.
        """
        # 1. Anchor item for user_a
        a_resp = await client.post("/api/v1/memory/anchor", json={
            "user_id": "user_a",
            "item_label": "wallet",
            "room_name": "bedroom",
            "position": {"x": 1.2, "y": 0.8, "z": 0.5},
            "confidence": 0.9,
            "detection_confidence": 0.88,
            "location_confidence": 0.92,
            "location_source": "user_confirmed",
            "tags": ["personal"],
            "timestamp": now_ms,
        })
        assert a_resp.status_code == 200
        node_id = a_resp.json()["node_id"]
        assert node_id

        # 2. Record observation (generic unconfirmed item should NOT pollute personal items)
        obs_resp = await client.post("/api/v1/memory/observations", json={
            "user_id": "user_a",
            "item_label": "chair",
            "room_name": "living room",
            "position": {"x": 0.0, "y": 0.0, "z": 1.0},
            "detection_confidence": 0.78,
            "location_confidence": 0.65,
            "location_source": "edge_ai_perception",
            "is_personal_item_confirmed": False,
            "timestamp": now_ms,
        })
        assert obs_resp.status_code == 200
        assert obs_resp.json()["node_id"] == ""
        assert "unconfirmed" in obs_resp.json()["message"].lower()

        # 3. Search for user_a finds wallet; user_b CANNOT see user_a's wallet!
        sa_resp = await client.post("/api/v1/memory/search", json={
            "user_id": "user_a",
            "item_label": "wallet",
            "timestamp": now_ms,
        })
        assert sa_resp.status_code == 200
        assert len(sa_resp.json()["results"]) == 1
        assert sa_resp.json()["results"][0]["location_source"] == "user_confirmed"

        sb_resp = await client.post("/api/v1/memory/search", json={
            "user_id": "user_b",
            "item_label": "wallet",
            "timestamp": now_ms,
        })
        assert sb_resp.status_code == 200
        assert sb_resp.json()["results"] == []

        # 4. Last-seen retrieval
        ls_resp = await client.get("/api/v1/memory/items/wallet/last-seen", params={"user_id": "user_a"})
        assert ls_resp.status_code == 200
        assert ls_resp.json()["found"] is True
        assert ls_resp.json()["last_seen"]["node"]["roomName"] == "bedroom"

        # 5. History retrieval (user_a sees both observations; user_b sees none)
        hist_a = await client.get("/api/v1/memory/history", params={"user_id": "user_a"})
        hist_b = await client.get("/api/v1/memory/history", params={"user_id": "user_b"})
        assert len(hist_a.json()["observations"]) == 2
        assert len(hist_b.json()["observations"]) == 0

        # 6. Update: user_b CANNOT update user_a's node; user_a CAN update
        upd_b = await client.patch(f"/api/v1/memory/nodes/{node_id}", json={
            "user_id": "user_b",
            "room_name": "garage",
            "timestamp": now_ms,
        })
        assert upd_b.json()["updated"] is False

        upd_a = await client.patch(f"/api/v1/memory/nodes/{node_id}", json={
            "user_id": "user_a",
            "room_name": "hallway",
            "timestamp": now_ms,
        })
        assert upd_a.json()["updated"] is True
        assert upd_a.json()["node"]["roomName"] == "hallway"

        # 7. Delete: user_b CANNOT delete user_a's node; user_a CAN delete
        del_b = await client.delete(f"/api/v1/memory/nodes/{node_id}", params={"user_id": "user_b"})
        assert del_b.json()["deleted"] is False

        del_a = await client.delete(f"/api/v1/memory/nodes/{node_id}", params={"user_id": "user_a"})
        assert del_a.json()["deleted"] is True

        # 8. Clear requires confirm_clear=True
        clr_no = await client.post("/api/v1/memory/clear", json={"user_id": "user_a", "confirm_clear": False})
        assert clr_no.json()["cleared"] is False

        clr_yes = await client.post("/api/v1/memory/clear", json={"user_id": "user_a", "confirm_clear": True})
        assert clr_yes.json()["cleared"] is True

    async def test_stale_unknown_and_ambiguous_handling(self, client: httpx.AsyncClient):
        """[TEST DOUBLE] Tests stale >24h warning, unknown location flag, and ambiguous matches."""
        stale_ts = int(time.time() * 1000) - (48 * 3_600_000)  # 48h ago
        recent_ts = int(time.time() * 1000)

        await client.post("/api/v1/memory/anchor", json={
            "user_id": "u1",
            "item_label": "house keys",
            "room_name": "unknown",
            "position": {"x": 0.0, "y": 0.0, "z": 0.0},
            "confidence": 0.7,
            "location_confidence": 0.2,
            "timestamp": stale_ts,
        })
        await client.post("/api/v1/memory/anchor", json={
            "user_id": "u1",
            "item_label": "car keys",
            "room_name": "kitchen",
            "position": {"x": 1.0, "y": 1.0, "z": 0.0},
            "confidence": 0.85,
            "location_confidence": 0.85,
            "timestamp": recent_ts,
        })

        resp = await client.post("/api/v1/memory/search", json={
            "user_id": "u1",
            "item_label": "keys",
            "timestamp": recent_ts,
        })
        data = resp.json()
        assert data["ambiguous_matches"] is True
        assert "Multiple matching observations" in data["ambiguity_note"]
        stale_hits = [r for r in data["results"] if r["node"]["label"] == "house keys"]
        assert stale_hits[0]["location_unknown"] is True
        assert "hours old" in stale_hits[0]["staleness_note"]

    async def test_spatial_memory_service_failure_handled(self, now_ms):
        """[MOCKED FAILING MODULE] Service errors are caught and returned cleanly."""
        class BrokenMemory:
            def search_item(self, user_id, item_label, target_room):
                raise ConnectionError("Database offline")

        adapter = SpatialMemoryAdapter(module=BrokenMemory())
        req = MemorySearchRequest(user_id="u1", item_label="keys", timestamp=now_ms)
        res = await adapter.search(req)
        assert res.spatial_memory_status == "error"
        assert "ConnectionError" in (res.spatial_memory_note or "")
