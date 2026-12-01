"""
Service for retrieving, querying, and auditing episodic observation history.
Supports chronological sorting, date-based filtering, conflict detection,
and automated retention pruning.
"""

from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from ..database.connection import DatabaseConnection
from ..database.schema import ObservationEventEntity
from ..models.observation import ObservationEventResponse
from .observation_service import ObservationService
from ..utils.time_utils import parse_utc_iso, utc_now_iso


class HistoryService:
    """
    Episodic observation history retrieval and audit log operations.
    Preserves historical timelines per user and per item.
    """
    def __init__(self, db_conn: DatabaseConnection):
        self.db = db_conn

    def get_item_history(
        self,
        user_id: str,
        item_id: str,
        limit: int = 50,
        ascending: bool = False,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> List[ObservationEventResponse]:
        """
        Retrieves the chronological observation history for a specific registered item.
        Supports time range filtering and ascending/descending ordering.
        """
        with self.db.get_session() as session:
            stmt = select(ObservationEventEntity).where(
                ObservationEventEntity.user_id == user_id,
                ObservationEventEntity.item_id == item_id
            )
            if start_time:
                stmt = stmt.where(ObservationEventEntity.observed_at >= start_time)
            if end_time:
                stmt = stmt.where(ObservationEventEntity.observed_at <= end_time)

            if ascending:
                stmt = stmt.order_by(ObservationEventEntity.observed_at.asc())
            else:
                stmt = stmt.order_by(ObservationEventEntity.observed_at.desc())

            stmt = stmt.limit(limit)
            entities = session.execute(stmt).scalars().all()
            return [ObservationService._entity_to_response(e) for e in entities]

    def get_latest_observation(
        self,
        user_id: str,
        item_id: str
    ) -> Optional[ObservationEventResponse]:
        """Retrieves the single most recent raw observation for an item."""
        results = self.get_item_history(user_id=user_id, item_id=item_id, limit=1, ascending=False)
        return results[0] if results else None

    def get_oldest_observation(
        self,
        user_id: str,
        item_id: str
    ) -> Optional[ObservationEventResponse]:
        """Retrieves the earliest recorded observation for an item."""
        results = self.get_item_history(user_id=user_id, item_id=item_id, limit=1, ascending=True)
        return results[0] if results else None

    def get_room_history(
        self,
        user_id: str,
        room_name: str,
        limit: int = 50
    ) -> List[ObservationEventResponse]:
        """
        Retrieves recent observations recorded inside a specific room or zone.
        """
        with self.db.get_session() as session:
            stmt = (
                select(ObservationEventEntity)
                .where(
                    ObservationEventEntity.user_id == user_id,
                    ObservationEventEntity.room_name == room_name.strip()
                )
                .order_by(ObservationEventEntity.observed_at.desc())
                .limit(limit)
            )
            entities = session.execute(stmt).scalars().all()
            return [ObservationService._entity_to_response(e) for e in entities]

    def list_all_observations(
        self,
        user_id: str,
        limit: int = 100
    ) -> List[ObservationEventResponse]:
        """
        Returns full observation timeline for the user across all items and rooms.
        """
        with self.db.get_session() as session:
            stmt = (
                select(ObservationEventEntity)
                .where(ObservationEventEntity.user_id == user_id)
                .order_by(ObservationEventEntity.observed_at.desc())
                .limit(limit)
            )
            entities = session.execute(stmt).scalars().all()
            return [ObservationService._entity_to_response(e) for e in entities]

    def detect_conflicts(
        self,
        user_id: str,
        item_id: str,
        window_sec: float = 300.0
    ) -> List[Dict[str, Any]]:
        """
        Detects conflicting observations for an item recorded within a short temporal window
        (e.g., item reported in Kitchen and Bedroom within 5 minutes).
        """
        history = self.get_item_history(user_id=user_id, item_id=item_id, limit=20, ascending=False)
        conflicts = []

        for i in range(len(history) - 1):
            curr = history[i]
            prev = history[i + 1]

            t_curr = parse_utc_iso(curr.observed_at)
            t_prev = parse_utc_iso(prev.observed_at)
            delta = abs((t_curr - t_prev).total_seconds())

            if delta <= window_sec:
                # Check for spatial divergence (different room or divergent coordinates)
                room_diff = (curr.room_name and prev.room_name and curr.room_name != prev.room_name)
                loc_diff = (
                    curr.location_description and prev.location_description and
                    curr.location_description != prev.location_description
                )
                if room_diff or loc_diff:
                    conflicts.append({
                        "item_id": item_id,
                        "time_delta_seconds": round(delta, 1),
                        "observation_1": {
                            "id": curr.observation_id,
                            "observed_at": curr.observed_at,
                            "room": curr.room_name,
                            "location": curr.location_description,
                            "confidence": curr.location_confidence
                        },
                        "observation_2": {
                            "id": prev.observation_id,
                            "observed_at": prev.observed_at,
                            "room": prev.room_name,
                            "location": prev.location_description,
                            "confidence": prev.location_confidence
                        },
                        "resolution_recommendation": (
                            f"Observation {curr.observation_id} is newer by {int(delta)}s; "
                            f"treating {curr.room_name or 'recent location'} as latest state."
                        )
                    })

        return conflicts

    def apply_retention_policy(self, user_id: str, retention_days: int) -> int:
        """
        Prunes observations older than retention_days for the specified user.
        Preserves registered items.
        """
        if retention_days <= 0:
            return 0

        cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
        with self.db.get_session() as session:
            stmt = delete(ObservationEventEntity).where(
                ObservationEventEntity.user_id == user_id,
                ObservationEventEntity.observed_at < cutoff
            )
            res = session.execute(stmt)
            return res.rowcount

    def delete_observation(self, user_id: str, observation_id: str) -> bool:
        """Deletes a specific observation record (e.g. correcting a false detection)."""
        with self.db.get_session() as session:
            stmt = delete(ObservationEventEntity).where(
                ObservationEventEntity.user_id == user_id,
                ObservationEventEntity.observation_id == observation_id
            )
            result = session.execute(stmt)
            return result.rowcount > 0

    def clear_user_history(self, user_id: str) -> int:
        """Clears all observation history for a user while keeping registered items."""
        with self.db.get_session() as session:
            stmt = delete(ObservationEventEntity).where(ObservationEventEntity.user_id == user_id)
            result = session.execute(stmt)
            return result.rowcount
