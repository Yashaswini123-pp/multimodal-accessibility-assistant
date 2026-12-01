"""
Telemetry ingestion endpoint — POST /api/v1/telemetry/report.
Compatible with frontend IBackendAdapter.reportTelemetry.
"""
import time

from fastapi import APIRouter

from app.schemas.telemetry import TelemetryAck, TelemetryMetrics
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/telemetry", tags=["Telemetry"])


@router.post(
    "/report",
    response_model=TelemetryAck,
    summary="Ingest frontend operational telemetry metrics",
)
async def report_telemetry(metrics: TelemetryMetrics) -> TelemetryAck:
    logger.info(
        "Telemetry: user_id=%s edge=%.1fms cloud=%.1fms fps=%.1f drops=%d",
        metrics.user_id,
        metrics.edge_latency_ms,
        metrics.cloud_latency_ms,
        metrics.fps,
        metrics.frame_drop_count,
    )
    return TelemetryAck(status="recorded", timestamp=int(time.time() * 1000))
