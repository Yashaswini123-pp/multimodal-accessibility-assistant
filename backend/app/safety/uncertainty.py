"""
Uncertainty vocabulary and helpers — Phase 8.
Provides consistent, honest uncertainty phrasing used across the backend.
"""
from __future__ import annotations


def phrase_confidence(confidence: float) -> str:
    """Return a natural-language confidence descriptor."""
    if confidence >= 0.90:
        return "with high confidence"
    if confidence >= 0.70:
        return "with moderate confidence"
    if confidence >= 0.50:
        return "with low confidence"
    return "with very low confidence — this observation may be unreliable"


def phrase_distance(distance_m: float | None, depth_available: bool) -> str:
    """
    Return a safe distance phrase.
    NEVER claims exact distance unless depth sensor data is available.
    """
    if distance_m is None:
        return "at an unknown distance"
    if not depth_available:
        return "at an estimated relative distance (no depth sensor — exact measurement unavailable)"
    return f"approximately {distance_m:.1f} metres away"


def phrase_memory_age(age_hours: float) -> str:
    """Return a staleness phrase for memory observations."""
    if age_hours < 1:
        return "observed less than an hour ago"
    if age_hours < 24:
        return f"observed approximately {age_hours:.0f} hour(s) ago"
    days = age_hours / 24
    return (
        f"last observed approximately {days:.0f} day(s) ago — "
        "this location may have changed since then"
    )


def phrase_ocr_confidence(confidence: float | None) -> str:
    """Return an appropriate qualifier for OCR text."""
    if confidence is None:
        return "text detected (confidence unknown)"
    if confidence >= 0.80:
        return "text detected"
    if confidence >= 0.60:
        return "text detected with moderate confidence"
    return "unclear text detected — please move the camera closer for better results"
