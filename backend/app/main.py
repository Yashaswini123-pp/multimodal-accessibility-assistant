"""
Multimodal Accessibility Assistant — FastAPI Backend Application
Phase 2: FastAPI Core

Entry point: uvicorn app.main:app --reload
"""
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.api.routes import health, memory, ocr, orchestration, perception, reasoning, telemetry
from app.config import settings
from app.utils.logging import app_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle logging."""
    from app.integrations.edge_ai_adapter import edge_ai_adapter
    from app.integrations.spatial_memory_adapter import spatial_memory_adapter
    from app.services.ocr_service import ocr_service

    app_logger.info("=" * 60)
    app_logger.info("Multimodal Accessibility Assistant Backend starting...")
    app_logger.info("Environment : %s", settings.ENVIRONMENT)
    app_logger.info("CORS origins: %s", settings.CORS_ORIGINS)
    app_logger.info("Edge AI     : %s — %s", edge_ai_adapter.status, edge_ai_adapter.note)
    app_logger.info("Spatial Mem : %s — %s", spatial_memory_adapter.status, spatial_memory_adapter.note)
    app_logger.info("OCR Engine  : %s", ocr_service.engine_name)
    app_logger.info("AI Provider : %s", settings.AI_PROVIDER_TYPE)
    app_logger.info("=" * 60)
    yield
    app_logger.info("Backend shutting down.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Low-Latency, Hallucination-Safe Edge-Cloud Multimodal Web Assistant Backend. "
        "Provides perception orchestration, OCR, spatial memory integration, "
        "grounded AI reasoning, and evidence-based response safety validation "
        "for visually impaired users."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS Middleware — allow configured frontend origin(s)
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request logging & Request ID middleware (never logs raw images or secrets)
# ---------------------------------------------------------------------------

@app.middleware("http")
async def log_requests(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid4())
    request.state.request_id = req_id
    t0 = time.monotonic()
    response = await call_next(request)
    elapsed = (time.monotonic() - t0) * 1000
    response.headers["X-Request-ID"] = req_id
    app_logger.info(
        "req_id=%s %s %s -> %d (%.1fms)",
        req_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed,
    )
    return response


# ---------------------------------------------------------------------------
# Global exception handlers (never expose stack traces or secrets)
# ---------------------------------------------------------------------------

def _format_validation_errors(errors: list) -> list[dict]:
    """Ensure Pydantic error details are JSON-serializable and never leak raw objects."""
    safe_details: list[dict] = []
    for err in errors:
        safe_details.append({
            "loc": jsonable_encoder(err.get("loc", [])),
            "msg": str(err.get("msg", "Validation error")),
            "type": str(err.get("type", "value_error")),
        })
    return safe_details


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    req_id = getattr(request.state, "request_id", None)
    app_logger.warning("Request validation error on %s: %d error(s)", request.url.path, len(exc.errors()))
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "request_id": req_id,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed. Check the request schema.",
                "details": _format_validation_errors(exc.errors()),
            },
            "timestamp": int(time.time() * 1000),
        },
    )


@app.exception_handler(ValidationError)
async def pydantic_validation_exception_handler(request: Request, exc: ValidationError):
    req_id = getattr(request.state, "request_id", None)
    app_logger.warning("Pydantic validation error on %s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "request_id": req_id,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Schema validation failed.",
                "details": _format_validation_errors(exc.errors()),
            },
            "timestamp": int(time.time() * 1000),
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    req_id = getattr(request.state, "request_id", None)
    detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "request_id": req_id,
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": detail,
            },
            "timestamp": int(time.time() * 1000),
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", None)
    app_logger.error("Unhandled exception on %s: %s", request.url.path, type(exc).__name__, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "request_id": req_id,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. Please try again.",
            },
            "timestamp": int(time.time() * 1000),
        },
    )


# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------

app.include_router(health.router)
app.include_router(perception.router)
app.include_router(memory.router)
app.include_router(ocr.router)
app.include_router(reasoning.router)
app.include_router(orchestration.router)
app.include_router(telemetry.router)
