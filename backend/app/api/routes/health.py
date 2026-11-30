"""
Health endpoint — GET / and GET /health
"""
from fastapi import APIRouter

from app.config import settings
from app.integrations.edge_ai_adapter import edge_ai_adapter
from app.integrations.spatial_memory_adapter import spatial_memory_adapter
from app.schemas.responses import HealthStatus
from app.services.ocr_service import ocr_service
from app.integrations.ai_provider import get_ai_provider

router = APIRouter(tags=["Health"])


@router.get("/", summary="Root — service info")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }


@router.get(
    "/health",
    response_model=HealthStatus,
    summary="Health check — module adapter statuses",
)
async def health():
    """
    Returns the operational status of all backend modules.
    Use this endpoint to verify the backend is running and to check
    which integration modules are live vs. in standby / test-double mode.
    """
    provider = get_ai_provider()
    return HealthStatus(
        status="ok",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        edge_ai_adapter=edge_ai_adapter.status,
        spatial_memory_adapter=spatial_memory_adapter.status,
        ocr_engine=ocr_service.engine_name,
        reasoning_provider=provider.__class__.__name__,
    )
