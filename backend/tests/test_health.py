"""
Tests — Application startup, health endpoint, CORS, OpenAPI, error handling.
Covers Categories A, B, E, F.
"""
import httpx
from fastapi import APIRouter

from app.main import app


class TestHealthAndCore:

    async def test_app_lifespan_startup_shutdown(self):
        """Category A: Lifespan startup & shutdown run cleanly without error."""
        async with app.router.lifespan_context(app):
            assert app.title
            assert app.version

    async def test_root_returns_200(self, client: httpx.AsyncClient):
        resp = await client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert "service" in data
        assert data["docs"] == "/docs"
        assert data["health"] == "/health"

    async def test_health_returns_200_and_schema(self, client: httpx.AsyncClient):
        """Category B: Health endpoint returns expected structured fields."""
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["edge_ai_adapter"] in ("standby", "live", "error")
        assert data["spatial_memory_adapter"] in ("standby", "live", "error")
        assert isinstance(data["ocr_engine"], str)
        assert isinstance(data["reasoning_provider"], str)

    async def test_request_id_header_propagated(self, client: httpx.AsyncClient):
        resp = await client.get("/health", headers={"X-Request-ID": "trace-123"})
        assert resp.status_code == 200
        assert resp.headers.get("x-request-id") == "trace-123"

    async def test_docs_and_openapi_accessible(self, client: httpx.AsyncClient):
        docs_resp = await client.get("/docs")
        assert docs_resp.status_code == 200
        schema_resp = await client.get("/openapi.json")
        assert schema_resp.status_code == 200
        paths = schema_resp.json()["paths"]
        assert "/health" in paths
        assert "/api/v1/perception" in paths
        assert "/api/v1/memory/search" in paths
        assert "/api/v1/ocr/read" in paths
        assert "/api/v1/reasoning/answer" in paths
        assert "/api/v1/assist" in paths

    async def test_cors_allows_configured_frontend_origin(self, client: httpx.AsyncClient):
        """Category E: CORS allows http://localhost:3000."""
        resp = await client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    async def test_cors_blocks_unconfigured_origin(self, client: httpx.AsyncClient):
        """Category E: Unconfigured origin does not receive ACAO header."""
        resp = await client.get("/health", headers={"Origin": "https://evil.example.com"})
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") is None

    async def test_validation_error_format_never_exposes_traces(self, client: httpx.AsyncClient):
        """Category F: Structured 422 JSON error on malformed body."""
        resp = await client.post("/api/v1/memory/search", json={"user_id": "  "})
        assert resp.status_code == 422
        data = resp.json()
        assert data["error"]["code"] == "VALIDATION_ERROR"
        assert "timestamp" in data
        assert "Traceback" not in resp.text

    async def test_unhandled_exception_masks_stack_trace(self):
        """Category F: Unhandled 500 masks internal exception stack traces."""
        boom_router = APIRouter()

        @boom_router.get("/__test_boom")
        async def boom():
            raise RuntimeError("SECRET_INTERNAL_TOKEN_LEAK")

        app.include_router(boom_router)
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app, raise_app_exceptions=False),
                base_url="http://test",
            ) as err_client:
                resp = await err_client.get("/__test_boom")
                assert resp.status_code == 500
                data = resp.json()
                assert data["error"]["code"] == "INTERNAL_ERROR"
                assert "SECRET_INTERNAL_TOKEN_LEAK" not in resp.text
                assert "Traceback" not in resp.text
        finally:
            app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") != "/__test_boom"]
