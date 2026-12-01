"""
Spatial search and last-seen evaluation engine.
Implements temporal confidence decay, spatial uncertainty radius expansion,
ambiguous match handling, and anti-hallucination verification.
"""

from __future__ import annotations
from typing import Optional, List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import SpatialMemoryConfig
from ..database.connection import DatabaseConnection
from ..database.schema import ObservationEventEntity, PersonalItemEntity, UserMemorySettingsEntity
from ..matching.item_matcher import ItemMatcher, MatchCandidate
from ..models.item import PersonalItemResponse
from ..models.observation import (
    LastSeenResult,
    ObservationStatus,
    SpatialVector3D,
    LocationSource,
    ObservationSource,
)
from ..utils.time_utils import (
    utc_now,
    compute_elapsed_seconds,
    calculate_temporal_decay,
    calculate_uncertainty_radius,
    calculate_distance_and_bearing,
    format_human_duration,
)


class MemorySearchService:
    """
    Queries spatial memory, resolves items, computes temporal decay,
    and returns hallucination-safe LastSeenResult structures.
    """
    def __init__(
        self,
        db_conn: DatabaseConnection,
        config: Optional[SpatialMemoryConfig] = None,
        matcher: Optional[ItemMatcher] = None
    ):
        self.db = db_conn
        self.config = config or SpatialMemoryConfig()
        self.matcher = matcher or ItemMatcher()

    def _get_user_decay_params(self, session: Session, user_id: str) -> Tuple[float, float]:
        """Returns (half_life_sec, stale_threshold_sec) configured for this user."""
        stmt = select(UserMemorySettingsEntity).where(UserMemorySettingsEntity.user_id == user_id)
        settings = session.execute(stmt).scalar_one_or_none()
        if settings:
            return settings.decay_half_life_sec, settings.stale_threshold_sec
        return self.config.confidence_decay_half_life_sec, self.config.stale_threshold_sec

    def get_latest_observation_for_item(
        self,
        user_id: str,
        item_id: str
    ) -> Optional[LastSeenResult]:
        """
        Retrieves the single most recent observation for a registered item
        and applies dynamic temporal decay and anti-hallucination evaluation.
        """
        with self.db.get_session() as session:
            # 1. Fetch item
            item_stmt = select(PersonalItemEntity).where(
                PersonalItemEntity.user_id == user_id,
                PersonalItemEntity.item_id == item_id
            )
            item_entity = session.execute(item_stmt).scalar_one_or_none()
            if not item_entity:
                return None

            # 2. Fetch latest observation
            obs_stmt = (
                select(ObservationEventEntity)
                .where(
                    ObservationEventEntity.user_id == user_id,
                    ObservationEventEntity.item_id == item_id
                )
                .order_by(ObservationEventEntity.observed_at.desc())
                .limit(1)
            )
            obs_entity = session.execute(obs_stmt).scalar_one_or_none()
            if not obs_entity:
                return None

            half_life, stale_thresh = self._get_user_decay_params(session, user_id)
            return self._evaluate_observation(item_entity, obs_entity, half_life, stale_thresh)

    def search_item(
        self,
        user_id: str,
        query: str,
        target_room: Optional[str] = None
    ) -> Optional[LastSeenResult]:
        """
        Searches for an item by name, aliases, or query string.
        Disambiguates candidate items and returns its evaluated last-known location.
        Gracefully handles ambiguous matches.
        """
        clean_query = query.strip().lower()
        if not clean_query:
            return None

        with self.db.get_session() as session:
            # 1. Fetch all user's registered items
            item_stmt = select(PersonalItemEntity).where(PersonalItemEntity.user_id == user_id)
            entities = session.execute(item_stmt).scalars().all()
            if not entities:
                return None

            from .item_service import ItemService
            pydantic_items = [ItemService._entity_to_response(it) for it in entities]

            # 2. Match item candidates using ItemMatcher
            candidates = self.matcher.find_all_candidates(
                detected_label=clean_query,
                registered_items=pydantic_items
            )
            if not candidates:
                return None

            top_candidate = candidates[0]

            # 3. Retrieve latest observation for this matched candidate
            obs_stmt = (
                select(ObservationEventEntity)
                .where(
                    ObservationEventEntity.user_id == user_id,
                    ObservationEventEntity.item_id == top_candidate.item_id
                )
            )
            if target_room:
                obs_stmt = obs_stmt.where(ObservationEventEntity.room_name == target_room.strip())

            obs_stmt = obs_stmt.order_by(ObservationEventEntity.observed_at.desc()).limit(1)
            obs_entity = session.execute(obs_stmt).scalar_one_or_none()

            if not obs_entity:
                return None

            target_item_entity = next(it for it in entities if it.item_id == top_candidate.item_id)
            half_life, stale_thresh = self._get_user_decay_params(session, user_id)
            eval_result = self._evaluate_observation(
                target_item_entity,
                obs_entity,
                half_life,
                stale_thresh,
                top_candidate
            )
            return eval_result

    def search_all_matching_items(
        self,
        user_id: str,
        query: str,
        target_room: Optional[str] = None
    ) -> List[LastSeenResult]:
        """
        Searches for all candidate items matching the query and returns their evaluated observations.
        """
        clean_query = query.strip().lower()
        if not clean_query:
            return []

        results: List[LastSeenResult] = []
        with self.db.get_session() as session:
            item_stmt = select(PersonalItemEntity).where(PersonalItemEntity.user_id == user_id)
            entities = session.execute(item_stmt).scalars().all()
            if not entities:
                return []

            from .item_service import ItemService
            pydantic_items = [ItemService._entity_to_response(it) for it in entities]

            candidates = self.matcher.find_all_candidates(
                detected_label=clean_query,
                registered_items=pydantic_items
            )
            half_life, stale_thresh = self._get_user_decay_params(session, user_id)

            for cand in candidates:
                obs_stmt = (
                    select(ObservationEventEntity)
                    .where(
                        ObservationEventEntity.user_id == user_id,
                        ObservationEventEntity.item_id == cand.item_id
                    )
                )
                if target_room:
                    obs_stmt = obs_stmt.where(ObservationEventEntity.room_name == target_room.strip())
                obs_stmt = obs_stmt.order_by(ObservationEventEntity.observed_at.desc()).limit(1)
                obs_entity = session.execute(obs_stmt).scalar_one_or_none()
                if obs_entity:
                    target_entity = next(it for it in entities if it.item_id == cand.item_id)
                    results.append(self._evaluate_observation(
                        target_entity, obs_entity, half_life, stale_thresh, cand
                    ))

        return results

    def _evaluate_observation(
        self,
        item: PersonalItemEntity,
        obs: ObservationEventEntity,
        half_life_sec: float,
        stale_threshold_sec: float,
        candidate_info: Optional[MatchCandidate] = None
    ) -> LastSeenResult:
        """
        Applies mathematical decay and anti-hallucination guardrails to an observation.
        """
        elapsed_sec = compute_elapsed_seconds(obs.observed_at)
        
        # Calculate decayed confidence: initial * 2^(-elapsed / half_life)
        base_confidence = obs.location_confidence if obs.location_confidence > 0 else obs.detection_confidence
        effective_conf = calculate_temporal_decay(
            initial_confidence=base_confidence,
            elapsed_seconds=elapsed_sec,
            half_life_seconds=half_life_sec
        )

        # Calculate expanding spatial uncertainty radius
        uncertainty_radius = calculate_uncertainty_radius(
            initial_radius_meters=0.2,
            elapsed_seconds=elapsed_sec,
            drift_rate_meters_per_sec=self.config.uncertainty_drift_rate_m_per_sec
        )

        # Coordinate vector and bearing
        vector: Optional[SpatialVector3D] = None
        dist_m: Optional[float] = None
        bearing_deg: Optional[float] = None

        if obs.pos_x is not None and obs.pos_z is not None:
            vector = SpatialVector3D(x=obs.pos_x, y=obs.pos_y or 0.0, z=obs.pos_z)
            dist_m, bearing_deg = calculate_distance_and_bearing(obs.pos_x, obs.pos_z)

        # Classify Observation Status
        loc_source = LocationSource(obs.location_source)
        obs_source = ObservationSource(obs.observation_source)

        if loc_source == LocationSource.UNKNOWN or (obs.pos_x is None and obs.location_description is None):
            status = ObservationStatus.UNKNOWN_LOCATION
        elif elapsed_sec > stale_threshold_sec:
            status = ObservationStatus.STALE
        elif effective_conf < 0.40 or (candidate_info and candidate_info.is_ambiguous):
            status = ObservationStatus.UNCERTAIN
        elif elapsed_sec <= self.config.recent_threshold_sec and effective_conf >= 0.80:
            status = ObservationStatus.CONFIRMED_RECENT
        else:
            status = ObservationStatus.LAST_SEEN_HISTORICAL

        # Anti-Hallucination Guardrail:
        # Never claim current presence unless seen moments ago with high confidence and unambiguous match
        is_verified_present = (
            elapsed_sec <= self.config.max_presence_claim_age_sec and
            effective_conf >= 0.90 and
            status == ObservationStatus.CONFIRMED_RECENT and
            not (candidate_info and candidate_info.is_ambiguous)
        )

        # Construct accessible speech announcement
        speech = self._build_speech_announcement(
            item_name=item.item_name,
            elapsed_sec=elapsed_sec,
            status=status,
            room_name=obs.room_name,
            location_desc=obs.location_description,
            dist_m=dist_m,
            bearing_deg=bearing_deg,
            effective_conf=effective_conf,
            uncertainty_radius=uncertainty_radius,
            is_verified_present=is_verified_present,
            candidate_info=candidate_info
        )

        return LastSeenResult(
            item_id=item.item_id,
            item_name=item.item_name,
            category=item.category,
            last_observed_at=obs.observed_at,
            elapsed_seconds=round(elapsed_sec, 1),
            status=status,
            location_description=obs.location_description,
            room_name=obs.room_name,
            position=vector,
            distance_estimate_meters=dist_m,
            relative_bearing_degrees=bearing_deg,
            effective_confidence=effective_conf,
            uncertainty_radius_meters=uncertainty_radius,
            is_currently_verified=is_verified_present,
            observation_source=obs_source,
            location_source=loc_source,
            speech_announcement=speech
        )

    @staticmethod
    def _build_speech_announcement(
        item_name: str,
        elapsed_sec: float,
        status: ObservationStatus,
        room_name: Optional[str],
        location_desc: Optional[str],
        dist_m: Optional[float],
        bearing_deg: Optional[float],
        effective_conf: float,
        uncertainty_radius: float,
        is_verified_present: bool,
        candidate_info: Optional[MatchCandidate] = None
    ) -> str:
        """Formats screen-reader audio text ensuring zero deceptive presence claims."""
        duration_text = format_human_duration(elapsed_sec)
        conf_pct = int(round(effective_conf * 100))

        # Check for ambiguity
        if candidate_info and candidate_info.is_ambiguous and candidate_info.competing_candidates:
            competitors = ", ".join(candidate_info.competing_candidates)
            return (
                f"Ambiguous match for your query. Did you mean '{item_name}' or '{competitors}'? "
                f"For {item_name}, it was last observed {duration_text}."
            )

        # Directional phrase
        direction_phrase = ""
        if bearing_deg is not None and dist_m is not None:
            if bearing_deg < -20:
                direction_phrase = f", approximately {dist_m} meters to your left"
            elif bearing_deg > 20:
                direction_phrase = f", approximately {dist_m} meters to your right"
            else:
                direction_phrase = f", approximately {dist_m} meters straight ahead"

        loc_text = location_desc or f"in the {room_name}" if room_name else "at an unspecified location"

        if is_verified_present:
            return f"{item_name} is in front of you {direction_phrase}. Confirmed just now."

        if status == ObservationStatus.UNKNOWN_LOCATION:
            return f"{item_name} was detected {duration_text}, but its exact location could not be confirmed."

        if status == ObservationStatus.STALE:
            return (
                f"{item_name} was last seen {duration_text} {loc_text}. "
                f"This location is outdated (confidence {conf_pct}%) and the item may have moved."
            )

        if status == ObservationStatus.UNCERTAIN:
            return (
                f"{item_name} was seen {duration_text} {loc_text}{direction_phrase}. "
                f"Confidence is low ({conf_pct}%). Please check the surrounding area (uncertainty radius ±{uncertainty_radius}m)."
            )

        # Default historical last-seen
        return (
            f"{item_name} was last seen {duration_text} {loc_text}{direction_phrase}. "
            f"Confidence: {conf_pct}%."
        )
