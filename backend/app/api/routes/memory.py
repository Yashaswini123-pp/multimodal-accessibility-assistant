"""
Spatial Memory endpoints (Phase 5):
  POST   /api/v1/memory/search
  POST   /api/v1/memory/anchor
  POST   /api/v1/memory/observations
  GET    /api/v1/memory/items/{item_label}/last-seen
  GET    /api/v1/memory/history
  GET    /api/v1/memory/nodes
  PATCH  /api/v1/memory/nodes/{node_id}
  DELETE /api/v1/memory/nodes/{node_id}
  POST   /api/v1/memory/clear
  POST   /api/v1/memory/sync
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.integrations.spatial_memory_adapter import spatial_memory_adapter
from app.schemas.memory import (
    MemoryAnchorRequest,
    MemoryAnchorResponse,
    MemoryClearRequest,
    MemoryClearResponse,
    MemoryDeleteResponse,
    MemoryHistoryResponse,
    MemoryLastSeenResponse,
    MemoryNodesResponse,
    MemorySearchRequest,
    MemorySearchResponse,
    MemorySyncRequest,
    MemorySyncResponse,
    MemoryUpdateRequest,
    MemoryUpdateResponse,
    ObservationRecordRequest,
    ObservationRecordResponse,
)
from app.services.orchestration import orchestration_service
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/memory", tags=["Spatial Memory"])


@router.post(
    "/search",
    response_model=MemorySearchResponse,
    summary="Search spatial memory for a personal item",
)
async def memory_search(req: MemorySearchRequest) -> MemorySearchResponse:
    logger.info(
        "Memory search: request_id=%s user_id=%s item=%s",
        req.request_id, req.user_id, req.item_label,
    )
    return await orchestration_service.run_memory_search(req)


@router.post(
    "/anchor",
    response_model=MemoryAnchorResponse,
    summary="Register a new personal item in spatial memory",
)
async def memory_anchor(req: MemoryAnchorRequest) -> MemoryAnchorResponse:
    logger.info(
        "Memory anchor: request_id=%s user_id=%s item=%s room=%s",
        req.request_id, req.user_id, req.item_label, req.room_name,
    )
    return await spatial_memory_adapter.anchor(req)


@router.post(
    "/observations",
    response_model=ObservationRecordResponse,
    summary="Record a perception observation in spatial memory",
)
async def record_observation(req: ObservationRecordRequest) -> ObservationRecordResponse:
    logger.info(
        "Record observation: request_id=%s user_id=%s item=%s confirmed=%s",
        req.request_id, req.user_id, req.item_label, req.is_personal_item_confirmed,
    )
    return await spatial_memory_adapter.record_observation(req)


def _require_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{field_name} must not be empty or whitespace.",
        )
    return cleaned


@router.get(
    "/items/{item_label}/last-seen",
    response_model=MemoryLastSeenResponse,
    summary="Retrieve last-seen information for an item",
)
async def get_last_seen(
    item_label: str,
    user_id: str = Query(..., min_length=1, max_length=128),
) -> MemoryLastSeenResponse:
    return await spatial_memory_adapter.get_last_seen(
        user_id=_require_non_empty(user_id, "user_id"),
        item_label=_require_non_empty(item_label, "item_label"),
    )


@router.get(
    "/history",
    response_model=MemoryHistoryResponse,
    summary="Retrieve observation history for a user",
)
async def get_history(
    user_id: str = Query(..., min_length=1, max_length=128),
    item_label: Optional[str] = Query(default=None, max_length=200),
) -> MemoryHistoryResponse:
    cleaned_item = item_label.strip() if item_label is not None else None
    if cleaned_item == "":
        cleaned_item = None
    return await spatial_memory_adapter.get_history(
        user_id=_require_non_empty(user_id, "user_id"),
        item_label=cleaned_item,
    )


@router.get(
    "/nodes",
    response_model=MemoryNodesResponse,
    summary="Retrieve all spatial memory nodes for a user",
)
async def get_nodes(
    user_id: str = Query(..., min_length=1, max_length=128),
) -> MemoryNodesResponse:
    return await spatial_memory_adapter.get_nodes(user_id=_require_non_empty(user_id, "user_id"))


@router.patch(
    "/nodes/{node_id}",
    response_model=MemoryUpdateResponse,
    summary="Update a spatial memory node owned by the user",
)
async def update_node(node_id: str, req: MemoryUpdateRequest) -> MemoryUpdateResponse:
    return await spatial_memory_adapter.update_node(
        node_id=_require_non_empty(node_id, "node_id"),
        req=req,
    )


@router.delete(
    "/nodes/{node_id}",
    response_model=MemoryDeleteResponse,
    summary="Delete a spatial memory node owned by the user",
)
async def delete_node(
    node_id: str,
    user_id: str = Query(..., min_length=1, max_length=128),
) -> MemoryDeleteResponse:
    return await spatial_memory_adapter.delete_node(
        user_id=_require_non_empty(user_id, "user_id"),
        node_id=_require_non_empty(node_id, "node_id"),
    )


@router.post(
    "/clear",
    response_model=MemoryClearResponse,
    summary="Clear all spatial memory for a user (requires explicit confirmation)",
)
async def clear_user_memory(req: MemoryClearRequest) -> MemoryClearResponse:
    return await spatial_memory_adapter.clear_user_memory(req)


@router.post(
    "/sync",
    response_model=MemorySyncResponse,
    summary="Synchronize spatial memory nodes from frontend",
)
async def sync_spatial_memory(req: MemorySyncRequest) -> MemorySyncResponse:
    return await spatial_memory_adapter.sync_nodes(req)
