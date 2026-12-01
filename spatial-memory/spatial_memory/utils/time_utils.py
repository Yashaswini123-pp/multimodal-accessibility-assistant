"""
Time, decay, and coordinate mathematics utilities for Episodic Spatial Memory.
All timestamps are strictly UTC.
"""

from __future__ import annotations
from datetime import datetime, timezone
import math
from typing import Optional, Tuple


def utc_now() -> datetime:
    """Returns the current UTC timezone-aware datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Returns the current UTC timestamp formatted as an ISO-8601 string."""
    return utc_now().isoformat()


def parse_utc_iso(timestamp_str: str) -> datetime:
    """
    Parses an ISO-8601 string into a timezone-aware UTC datetime.
    Supports 'Z' and offset-based strings.
    """
    clean_str = timestamp_str.replace("Z", "+00:00")
    dt = datetime.fromisoformat(clean_str)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_elapsed_seconds(observed_at: datetime | str, reference_time: Optional[datetime] = None) -> float:
    """
    Calculates elapsed time in seconds between observation timestamp and reference time (defaults to now).
    """
    if isinstance(observed_at, str):
        obs_dt = parse_utc_iso(observed_at)
    else:
        obs_dt = observed_at if observed_at.tzinfo else observed_at.replace(tzinfo=timezone.utc)
        obs_dt = obs_dt.astimezone(timezone.utc)

    ref_dt = reference_time or utc_now()
    if ref_dt.tzinfo is None:
        ref_dt = ref_dt.replace(tzinfo=timezone.utc)
    ref_dt = ref_dt.astimezone(timezone.utc)

    delta = (ref_dt - obs_dt).total_seconds()
    return max(0.0, delta)


def calculate_temporal_decay(
    initial_confidence: float,
    elapsed_seconds: float,
    half_life_seconds: float = 3600.0,
    min_confidence_floor: float = 0.05
) -> float:
    """
    Calculates decayed confidence using exponential half-life decay:
        C(t) = C_0 * 2^(-elapsed / half_life)
    Guarantees output stays within [min_confidence_floor, initial_confidence].
    """
    if initial_confidence <= 0.0:
        return 0.0
    if elapsed_seconds <= 0.0:
        return round(initial_confidence, 4)
    if half_life_seconds <= 0.0:
        return min_confidence_floor

    decay_factor = math.pow(0.5, elapsed_seconds / half_life_seconds)
    effective_confidence = initial_confidence * decay_factor
    return round(max(min_confidence_floor, min(initial_confidence, effective_confidence)), 4)


def calculate_uncertainty_radius(
    initial_radius_meters: float,
    elapsed_seconds: float,
    drift_rate_meters_per_sec: float = 0.00028,
    max_radius_cap: float = 25.0
) -> float:
    """
    Calculates expanding uncertainty radius around the last-observed position:
        R(t) = R_0 + (drift_rate * elapsed)
    Reflects the likelihood that movable objects have migrated.
    """
    if initial_radius_meters < 0:
        initial_radius_meters = 0.1
    expansion = drift_rate_meters_per_sec * max(0.0, elapsed_seconds)
    total_radius = initial_radius_meters + expansion
    return round(min(max_radius_cap, total_radius), 2)


def calculate_distance_and_bearing(
    x: Optional[float],
    z: Optional[float]
) -> Tuple[Optional[float], Optional[float]]:
    """
    Calculates Euclidean 2D distance and relative bearing azimuth from observer at (0, 0)
    looking along the +Z axis with +X to the right.
    
    Returns:
        (distance_meters, relative_bearing_degrees)
        bearing: -90° (hard left) to +90° (hard right), 0° is straight ahead.
    """
    if x is None or z is None:
        return None, None

    distance = math.hypot(x, z)
    if distance == 0.0:
        return 0.0, 0.0

    # Azimuth ratio in range [-1.0, 1.0]
    azimuth_ratio = max(-1.0, min(1.0, x / distance))
    # Convert to degrees: arcsin in radians * (180 / pi)
    bearing_degrees = math.degrees(math.asin(azimuth_ratio))

    return round(distance, 2), round(bearing_degrees, 1)


def format_human_duration(elapsed_seconds: float) -> str:
    """
    Converts elapsed seconds into natural language accessible descriptions.
    e.g. 'moments ago', '3 minutes ago', '2 hours ago', '1 day ago'
    """
    if elapsed_seconds < 20:
        return "just now"
    if elapsed_seconds < 60:
        return f"{int(elapsed_seconds)} seconds ago"
    minutes = int(elapsed_seconds // 60)
    if minutes == 1:
        return "1 minute ago"
    if minutes < 60:
        return f"{minutes} minutes ago"
    hours = int(minutes // 60)
    if hours == 1:
        return "1 hour ago"
    if hours < 24:
        return f"{hours} hours ago"
    days = int(hours // 24)
    if days == 1:
        return "1 day ago"
    return f"{days} days ago"
