"""
Spatial Memory Adapter — Phase 5.

STATUS: INTERFACE + TEST DOUBLE (Member 3's spatial-memory module is not yet committed).

Supports all 8 spatial memory operations:
  1. Registering personal items (`anchor`)
  2. Recording supported observations (`record_observation`)
  3. Searching personal-item memories (`search`)
  4. Retrieving last-seen information (`get_last_seen`)
  5. Retrieving observation history (`get_history`)
  6. Updating memories (`update_node`)
  7. Deleting memories (`delete_node`)
  8. Clearing a user's memory where authorized (`clear_user_memory`)

Enforces strict user-level data isolation (`user_id` scoped everywhere).
Never assumes a generic object label is a confirmed personal item match.
"""
from __future__ import annotations

import asyncio
import time
from typing import Optional, Protocol
from uuid import uuid4

from app.schemas.memory import (
    LocationSource,
    MemoryAnchorRequest,
    MemoryAnchorResponse,
    MemoryClearRequest,
    MemoryClearResponse,
    MemoryDeleteResponse,
    MemoryHistoryResponse,
    MemoryLastSeenResponse,
    MemoryNodesResponse,
    MemoryObservation,
    MemorySearchRequest,
    MemorySearchResponse,
    MemorySearchResult,
    MemorySyncRequest,
    MemorySyncResponse,
    MemoryUpdateRequest,
    MemoryUpdateResponse,
    ObservationRecordRequest,
    ObservationRecordResponse,
    SpatialNode,
    SpatialVector3,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)

STALE_THRESHOLD_HOURS = 24
LOW_LOCATION_CONFIDENCE_THRESHOLD = 0.40


class ISpatialMemoryModule(Protocol):
    """Protocol that Member 3's spatial_memory module must satisfy."""

    def search_item(self, user_id: str, item_label: str, target_room: Optional[str]) -> list[dict]: ...

    def anchor_item(
        self,
        user_id: str,
        item_label: str,
        room_name: str,
        position: dict,
        confidence: float,
        tags: list[str],
        detection_confidence: Optional[float] = None,
        location_confidence: Optional[float] = None,
        location_source: str = "user_confirmed",
        timestamp: Optional[int] = None,
    ) -> dict: ...

    def record_observation(
        self,
        user_id: str,
        item_label: str,
        room_name: str,
        position: dict,
        detection_confidence: float,
        location_confidence: float,
        location_source: str,
        is_personal_item_confirmed: bool,
        tags: list[str],
        timestamp: int,
    ) -> dict: ...

    def get_nodes(self, user_id: str) -> list[dict]: ...

    def get_history(self, user_id: str, item_label: Optional[str] = None) -> list[dict]: ...

    def update_node(self, user_id: str, node_id: str, updates: dict) -> Optional[dict]: ...

    def delete_node(self, user_id: str, node_id: str) -> bool: ...

    def clear_memory(self, user_id: str) -> int: ...


class SpatialMemoryAdapter:
    """
    Backend adapter for Member 3's Spatial Memory module.
    Supports dependency injection or loads real package; falls back to clearly labelled
    ephemeral user-isolated test double when Member 3's module is unavailable.
    """

    def __init__(self, module: Optional[ISpatialMemoryModule] = None) -> None:
        self._module: Optional[ISpatialMemoryModule] = None
        self._status: str = "standby"
        self._note: str = "Spatial Memory module (Member 3) not yet integrated."
        if module is not None:
            self._module = module
            self._status = "live"
            self._note = "Spatial Memory module injected."
        else:
            self._try_load_real_module()

    def _try_load_real_module(self) -> None:
        try:
            from spatial_memory.store import SpatialMemoryStore  # type: ignore[import]
            self._module = SpatialMemoryStore()
            self._status = "live"
            self._note = "Spatial Memory module loaded from spatial_memory package."
            logger.info("Spatial Memory module loaded successfully.")
        except ImportError:
            logger.warning(
                "spatial_memory package not found — using clearly labelled test double. "
                "No real persistent memory is used."
            )
            self._module = _TestDoubleSpatialMemory()
            self._status = "standby"
            self._note = (
                "⚠ TEST DOUBLE ACTIVE (ephemeral in-memory only): Spatial Memory module (Member 3) "
                "is not installed. No persistent spatial memory database is active."
            )
        except Exception as exc:
            logger.error("Spatial Memory module failed to load: %s", exc, exc_info=True)
            self._module = None
            self._status = "error"
            self._note = f"Spatial Memory initialization failed: {type(exc).__name__}: {exc}"

    @property
    def status(self) -> str:
        return self._status

    @property
    def note(self) -> str:
        return self._note

    async def search(self, req: MemorySearchRequest) -> MemorySearchResponse:
        """Search for a personal item in spatial memory scoped strictly to req.user_id."""
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return MemorySearchResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                item_label=req.item_label,
                results=[],
                spatial_memory_status="error",
                spatial_memory_note=self._note,
                timestamp=now_ms,
            )

        try:
            raw_results = await asyncio.to_thread(
                self._module.search_item,
                user_id=req.user_id,
                item_label=req.item_label,
                target_room=req.target_room,
            )
        except Exception as exc:
            logger.error("Spatial memory search error: %s", exc, exc_info=True)
            return MemorySearchResponse(
                request_id=req.request_id,
                user_id=req.user_id,
                item_label=req.item_label,
                results=[],
                spatial_memory_status="error",
                spatial_memory_note=f"Spatial memory search failed: {type(exc).__name__}",
                timestamp=now_ms,
            )

        typed_results: list[MemorySearchResult] = []
        for raw in raw_results[: req.max_results]:
            try:
                node_data = raw.get("node", raw)
                # Enforce user isolation defensively if owner_id is present in raw data
                owner_id = raw.get("user_id") or node_data.get("user_id")
                if owner_id is not None and owner_id != req.user_id:
                    logger.warning("Blocked cross-user memory leak attempt for user_id=%s", req.user_id)
                    continue

                node = SpatialNode.model_validate(node_data)
                match_conf = float(raw.get("match_confidence", node.confidence))
                det_conf = raw.get("detection_confidence", node.detection_confidence)
                loc_conf = raw.get("location_confidence", node.location_confidence)
                loc_src = LocationSource(raw.get("location_source", node.location_source))

                is_unknown_loc = (
                    node.room_name.strip().lower() in ("unknown", "")
                    or (loc_conf is not None and loc_conf < LOW_LOCATION_CONFIDENCE_THRESHOLD)
                )

                age_hours = max(0.0, (now_ms - node.last_observed_timestamp) / 3_600_000)
                staleness_note: Optional[str] = None
                if age_hours > STALE_THRESHOLD_HOURS:
                    staleness_note = (
                        f"This observation is approximately {age_hours:.0f} hours old "
                        f"and may no longer reflect the current location."
                    )

                typed_results.append(
                    MemorySearchResult(
                        node=node,
                        match_confidence=match_conf,
                        detection_confidence=det_conf,
                        location_confidence=loc_conf,
                        location_source=loc_src,
                        location_unknown=is_unknown_loc,
                        staleness_note=staleness_note,
                    )
                )
            except Exception as parse_err:
                logger.warning("Skipping malformed memory result: %s", parse_err)

        # Detect ambiguous matches (multiple distinct rooms or candidate nodes)
        ambiguous = len(typed_results) > 1
        ambiguity_note: Optional[str] = None
        if ambiguous:
            rooms = sorted({r.node.room_name for r in typed_results})
            ambiguity_note = (
                f"Multiple matching observations ({len(typed_results)}) found for '{req.item_label}' "
                f"across location(s): {', '.join(rooms)}. Please clarify which item or room you mean."
            )

        return MemorySearchResponse(
            request_id=req.request_id,
            user_id=req.user_id,
            item_label=req.item_label,
            results=typed_results,
            ambiguous_matches=ambiguous,
            ambiguity_note=ambiguity_note,
            spatial_memory_status=self._status,
            spatial_memory_note=self._note if self._status != "live" else None,
            timestamp=now_ms,
        )

    async def anchor(self, req: MemoryAnchorRequest) -> MemoryAnchorResponse:
        """Register a new personal item observation."""
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return MemoryAnchorResponse(
                node_id="",
                status="error",
                message=self._note,
                spatial_memory_status="error",
                timestamp=now_ms,
            )
        try:
            created = await asyncio.to_thread(
                self._module.anchor_item,
                user_id=req.user_id,
                item_label=req.item_label,
                room_name=req.room_name,
                position=req.position.model_dump(),
                confidence=req.confidence,
                tags=req.tags,
                detection_confidence=req.detection_confidence,
                location_confidence=req.location_confidence,
                location_source=req.location_source.value,
                timestamp=req.timestamp,
            )
            node_id = created.get("id", str(uuid4()))
            return MemoryAnchorResponse(
                node_id=node_id,
                status="anchored",
                message=f"Item '{req.item_label}' anchored in '{req.room_name}'.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("Spatial memory anchor error: %s", exc, exc_info=True)
            return MemoryAnchorResponse(
                node_id="",
                status="error",
                message=f"Anchor failed: {type(exc).__name__}",
                spatial_memory_status="error",
                timestamp=now_ms,
            )

    async def record_observation(self, req: ObservationRecordRequest) -> ObservationRecordResponse:
        """
        Record a perception observation.
        Does NOT automatically promote an unconfirmed generic label into a confirmed personal item.
        """
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return ObservationRecordResponse(
                observation_id="",
                node_id="",
                status="error",
                message=self._note,
                spatial_memory_status="error",
                timestamp=now_ms,
            )
        try:
            res = await asyncio.to_thread(
                self._module.record_observation,
                user_id=req.user_id,
                item_label=req.item_label,
                room_name=req.room_name,
                position=req.position.model_dump(),
                detection_confidence=req.detection_confidence,
                location_confidence=req.location_confidence,
                location_source=req.location_source.value,
                is_personal_item_confirmed=req.is_personal_item_confirmed,
                tags=req.tags,
                timestamp=req.timestamp,
            )
            qualifier = "" if req.is_personal_item_confirmed else " (generic detection — unconfirmed personal item)"
            return ObservationRecordResponse(
                observation_id=res.get("observation_id", str(uuid4())),
                node_id=res.get("node_id", ""),
                status="recorded",
                message=f"Observation recorded for '{req.item_label}'{qualifier}.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("Record observation error: %s", exc, exc_info=True)
            return ObservationRecordResponse(
                observation_id="",
                node_id="",
                status="error",
                message=f"Record observation failed: {type(exc).__name__}",
                spatial_memory_status="error",
                timestamp=now_ms,
            )

    async def get_last_seen(self, user_id: str, item_label: str) -> MemoryLastSeenResponse:
        """Retrieve most recent last-seen information for an item scoped to user_id."""
        now_ms = int(time.time() * 1000)
        search_resp = await self.search(
            MemorySearchRequest(user_id=user_id, item_label=item_label, max_results=10, timestamp=now_ms)
        )
        if search_resp.spatial_memory_status == "error":
            return MemoryLastSeenResponse(
                user_id=user_id,
                item_label=item_label,
                found=False,
                message=search_resp.spatial_memory_note or "Spatial memory unavailable.",
                spatial_memory_status="error",
                timestamp=now_ms,
            )
        if not search_resp.results:
            return MemoryLastSeenResponse(
                user_id=user_id,
                item_label=item_label,
                found=False,
                message=f"No recorded sightings found for '{item_label}'.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        latest = max(search_resp.results, key=lambda r: r.node.last_observed_timestamp)
        loc_desc = "an unknown location" if latest.location_unknown else f"'{latest.node.room_name}'"
        return MemoryLastSeenResponse(
            user_id=user_id,
            item_label=item_label,
            found=True,
            last_seen=latest,
            message=f"'{latest.node.label}' was last observed in {loc_desc} (past observation).",
            spatial_memory_status=self._status,
            timestamp=now_ms,
        )

    async def get_nodes(self, user_id: str) -> MemoryNodesResponse:
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return MemoryNodesResponse(
                user_id=user_id,
                nodes=[],
                spatial_memory_status="error",
                spatial_memory_note=self._note,
                timestamp=now_ms,
            )
        try:
            raw_nodes = await asyncio.to_thread(self._module.get_nodes, user_id=user_id)
            nodes = [SpatialNode.model_validate(n) for n in raw_nodes]
            return MemoryNodesResponse(
                user_id=user_id,
                nodes=nodes,
                spatial_memory_status=self._status,
                spatial_memory_note=self._note if self._status != "live" else None,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("get_nodes error: %s", exc, exc_info=True)
            return MemoryNodesResponse(
                user_id=user_id,
                nodes=[],
                spatial_memory_status="error",
                spatial_memory_note=f"Failed to retrieve nodes: {type(exc).__name__}",
                timestamp=now_ms,
            )

    async def get_history(self, user_id: str, item_label: Optional[str] = None) -> MemoryHistoryResponse:
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return MemoryHistoryResponse(
                user_id=user_id,
                item_label=item_label,
                observations=[],
                spatial_memory_status="error",
                spatial_memory_note=self._note,
                timestamp=now_ms,
            )
        try:
            raw_obs = await asyncio.to_thread(
                self._module.get_history, user_id=user_id, item_label=item_label
            )
            observations = [MemoryObservation.model_validate(o) for o in raw_obs]
            return MemoryHistoryResponse(
                user_id=user_id,
                item_label=item_label,
                observations=observations,
                spatial_memory_status=self._status,
                spatial_memory_note=self._note if self._status != "live" else None,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("get_history error: %s", exc, exc_info=True)
            return MemoryHistoryResponse(
                user_id=user_id,
                item_label=item_label,
                observations=[],
                spatial_memory_status="error",
                spatial_memory_note=f"Failed to retrieve history: {type(exc).__name__}",
                timestamp=now_ms,
            )

    async def update_node(self, node_id: str, req: MemoryUpdateRequest) -> MemoryUpdateResponse:
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return MemoryUpdateResponse(
                node_id=node_id,
                updated=False,
                message=self._note,
                spatial_memory_status="error",
                timestamp=now_ms,
            )
        updates = req.model_dump(exclude_none=True, exclude={"user_id"})
        if "location_source" in updates and isinstance(updates["location_source"], LocationSource):
            updates["location_source"] = updates["location_source"].value
        try:
            updated_raw = await asyncio.to_thread(
                self._module.update_node, user_id=req.user_id, node_id=node_id, updates=updates
            )
            if updated_raw is None:
                return MemoryUpdateResponse(
                    node_id=node_id,
                    updated=False,
                    message="Memory node not found for this user.",
                    spatial_memory_status=self._status,
                    timestamp=now_ms,
                )
            return MemoryUpdateResponse(
                node_id=node_id,
                updated=True,
                node=SpatialNode.model_validate(updated_raw),
                message="Memory node updated.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("update_node error: %s", exc, exc_info=True)
            return MemoryUpdateResponse(
                node_id=node_id,
                updated=False,
                message=f"Update failed: {type(exc).__name__}",
                spatial_memory_status="error",
                timestamp=now_ms,
            )

    async def delete_node(self, user_id: str, node_id: str) -> MemoryDeleteResponse:
        now_ms = int(time.time() * 1000)
        if self._module is None or self._status == "error":
            return MemoryDeleteResponse(
                node_id=node_id,
                deleted=False,
                message=self._note,
                spatial_memory_status="error",
                timestamp=now_ms,
            )
        try:
            deleted = await asyncio.to_thread(
                self._module.delete_node, user_id=user_id, node_id=node_id
            )
            return MemoryDeleteResponse(
                node_id=node_id,
                deleted=bool(deleted),
                message="Memory node deleted." if deleted else "Memory node not found for this user.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("delete_node error: %s", exc, exc_info=True)
            return MemoryDeleteResponse(
                node_id=node_id,
                deleted=False,
                message=f"Delete failed: {type(exc).__name__}",
                spatial_memory_status="error",
                timestamp=now_ms,
            )

    async def clear_user_memory(self, req: MemoryClearRequest) -> MemoryClearResponse:
        now_ms = int(time.time() * 1000)
        if not req.confirm_clear:
            return MemoryClearResponse(
                user_id=req.user_id,
                cleared=False,
                deleted_count=0,
                message="Explicit confirmation (confirm_clear=true) is required to clear memory.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        if self._module is None or self._status == "error":
            return MemoryClearResponse(
                user_id=req.user_id,
                cleared=False,
                deleted_count=0,
                message=self._note,
                spatial_memory_status="error",
                timestamp=now_ms,
            )
        try:
            count = await asyncio.to_thread(self._module.clear_memory, user_id=req.user_id)
            return MemoryClearResponse(
                user_id=req.user_id,
                cleared=True,
                deleted_count=int(count or 0),
                message=f"Cleared {int(count or 0)} memory record(s) for user '{req.user_id}'.",
                spatial_memory_status=self._status,
                timestamp=now_ms,
            )
        except Exception as exc:
            logger.error("clear_user_memory error: %s", exc, exc_info=True)
            return MemoryClearResponse(
                user_id=req.user_id,
                cleared=False,
                deleted_count=0,
                message=f"Clear failed: {type(exc).__name__}",
                spatial_memory_status="error",
                timestamp=now_ms,
            )

    async def sync_nodes(self, req: MemorySyncRequest) -> MemorySyncResponse:
        """Batch synchronize spatial nodes from frontend adapter."""
        now_ms = int(time.time() * 1000)
        synced = 0
        for node in req.nodes:
            anchor_req = MemoryAnchorRequest(
                user_id=req.user_id,
                item_label=node.label,
                room_name=node.room_name,
                position=node.position,
                confidence=node.confidence,
                detection_confidence=node.detection_confidence,
                location_confidence=node.location_confidence,
                location_source=LocationSource.FRONTEND_SYNC,
                tags=node.tags,
                timestamp=node.last_observed_timestamp,
            )
            resp = await self.anchor(anchor_req)
            if resp.status == "anchored":
                synced += 1
        return MemorySyncResponse(
            syncedCount=synced,
            timestamp=now_ms,
            spatial_memory_status=self._status,
        )


# ---------------------------------------------------------------------------
# Ephemeral User-Isolated Test Double
# ---------------------------------------------------------------------------

class _TestDoubleSpatialMemory:
    """
    ⚠ TEST DOUBLE — not Member 3's real Spatial Memory module.
    Uses ephemeral in-memory storage strictly isolated by user_id.
    Starts empty on initialization so clean searches return no results.
    """

    def __init__(self) -> None:
        self._nodes_by_user: dict[str, dict[str, dict]] = {}
        self._history_by_user: dict[str, list[dict]] = {}

    def reset(self) -> None:
        """Clear all ephemeral test-double state."""
        self._nodes_by_user.clear()
        self._history_by_user.clear()

    def search_item(self, user_id: str, item_label: str, target_room: Optional[str]) -> list[dict]:
        user_nodes = self._nodes_by_user.get(user_id, {})
        query = item_label.strip().lower()
        matches: list[dict] = []
        for node in user_nodes.values():
            label_lower = node["label"].lower()
            tags_lower = [t.lower() for t in node.get("tags", [])]
            if query in label_lower or label_lower in query or query in tags_lower:
                if target_room and node["roomName"].lower() != target_room.strip().lower():
                    continue
                exact = 1.0 if query == label_lower else 0.75
                matches.append({
                    "node": node,
                    "match_confidence": round(exact * node["confidence"], 3),
                    "detection_confidence": node.get("detectionConfidence"),
                    "location_confidence": node.get("locationConfidence"),
                    "location_source": node.get("locationSource", "unknown"),
                })
        matches.sort(key=lambda m: m["node"]["lastObservedTimestamp"], reverse=True)
        return matches

    def anchor_item(
        self,
        user_id: str,
        item_label: str,
        room_name: str,
        position: dict,
        confidence: float,
        tags: list[str],
        detection_confidence: Optional[float] = None,
        location_confidence: Optional[float] = None,
        location_source: str = "user_confirmed",
        timestamp: Optional[int] = None,
    ) -> dict:
        ts = timestamp or int(time.time() * 1000)
        node_id = str(uuid4())
        node = {
            "id": node_id,
            "label": item_label,
            "roomName": room_name,
            "position": position,
            "confidence": confidence,
            "detectionConfidence": detection_confidence,
            "locationConfidence": location_confidence if location_confidence is not None else confidence,
            "locationSource": location_source,
            "lastObservedTimestamp": ts,
            "tags": list(tags),
        }
        self._nodes_by_user.setdefault(user_id, {})[node_id] = node
        self._history_by_user.setdefault(user_id, []).append({
            "observation_id": str(uuid4()),
            "node_id": node_id,
            "item_label": item_label,
            "room_name": room_name,
            "position": position,
            "detection_confidence": detection_confidence if detection_confidence is not None else confidence,
            "location_confidence": location_confidence if location_confidence is not None else confidence,
            "location_source": location_source,
            "observed_timestamp": ts,
        })
        return node

    def record_observation(
        self,
        user_id: str,
        item_label: str,
        room_name: str,
        position: dict,
        detection_confidence: float,
        location_confidence: float,
        location_source: str,
        is_personal_item_confirmed: bool,
        tags: list[str],
        timestamp: int,
    ) -> dict:
        obs_id = str(uuid4())
        node_id = ""
        if is_personal_item_confirmed:
            created = self.anchor_item(
                user_id=user_id,
                item_label=item_label,
                room_name=room_name,
                position=position,
                confidence=detection_confidence,
                tags=tags,
                detection_confidence=detection_confidence,
                location_confidence=location_confidence,
                location_source=location_source,
                timestamp=timestamp,
            )
            node_id = created["id"]
        else:
            # Record observation in history without falsely registering an unconfirmed personal item
            self._history_by_user.setdefault(user_id, []).append({
                "observation_id": obs_id,
                "node_id": "",
                "item_label": item_label,
                "room_name": room_name,
                "position": position,
                "detection_confidence": detection_confidence,
                "location_confidence": location_confidence,
                "location_source": location_source,
                "observed_timestamp": timestamp,
            })
        return {"observation_id": obs_id, "node_id": node_id}

    def get_nodes(self, user_id: str) -> list[dict]:
        return list(self._nodes_by_user.get(user_id, {}).values())

    def get_history(self, user_id: str, item_label: Optional[str] = None) -> list[dict]:
        obs = self._history_by_user.get(user_id, [])
        if item_label:
            q = item_label.strip().lower()
            obs = [o for o in obs if q in o["item_label"].lower()]
        return list(reversed(obs))

    def update_node(self, user_id: str, node_id: str, updates: dict) -> Optional[dict]:
        user_nodes = self._nodes_by_user.get(user_id, {})
        if node_id not in user_nodes:
            return None
        node = user_nodes[node_id]
        if "room_name" in updates:
            node["roomName"] = updates["room_name"]
        if "position" in updates:
            node["position"] = updates["position"]
        if "confidence" in updates:
            node["confidence"] = updates["confidence"]
        if "location_confidence" in updates:
            node["locationConfidence"] = updates["location_confidence"]
        if "location_source" in updates:
            node["locationSource"] = updates["location_source"]
        if "tags" in updates:
            node["tags"] = updates["tags"]
        if "timestamp" in updates:
            node["lastObservedTimestamp"] = updates["timestamp"]
        return node

    def delete_node(self, user_id: str, node_id: str) -> bool:
        user_nodes = self._nodes_by_user.get(user_id, {})
        if node_id in user_nodes:
            del user_nodes[node_id]
            return True
        return False

    def clear_memory(self, user_id: str) -> int:
        count = len(self._nodes_by_user.get(user_id, {}))
        self._nodes_by_user.pop(user_id, None)
        self._history_by_user.pop(user_id, None)
        return count


# Module-level singleton
spatial_memory_adapter = SpatialMemoryAdapter()
