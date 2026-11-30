"""
Configuration settings for the Episodic Spatial Memory Module.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import os
from pathlib import Path


@dataclass
class SpatialMemoryConfig:
    """
    Runtime configuration for database connections, temporal decay parameters,
    and anti-hallucination thresholds.
    """
    # Database Settings
    db_path: str = field(
        default_factory=lambda: os.getenv(
            "SPATIAL_MEMORY_DB_PATH",
            str(Path.home() / ".spatial_memory" / "spatial_memory.db")
        )
    )
    sqlite_wal_mode: bool = True
    sqlite_busy_timeout_ms: int = 5000

    # Temporal Decay & Staleness Parameters
    # Half-life: time (in seconds) after which location confidence halves if not re-observed
    confidence_decay_half_life_sec: float = 3600.0  # 1 hour
    
    # Staleness threshold: observations older than this (in seconds) are classified as STALE
    stale_threshold_sec: float = 86400.0  # 24 hours
    
    # Recent sight threshold: observations within this (in seconds) can be CONFIRMED_RECENT
    recent_threshold_sec: float = 60.0  # 1 minute

    # Drift velocity: rate (meters/sec) at which spatial uncertainty radius expands over time
    uncertainty_drift_rate_m_per_sec: float = 0.00028  # ~1 meter per hour

    # Matching & Confidence Cutoffs
    min_matching_confidence_threshold: float = 0.60
    min_detection_confidence_threshold: float = 0.50

    # Anti-Hallucination Guardrails
    # Never claim current presence if observation is older than this (seconds)
    max_presence_claim_age_sec: float = 15.0

    @classmethod
    def in_memory(cls) -> "SpatialMemoryConfig":
        """Factory for an in-memory SQLite database configuration (ideal for tests)."""
        return cls(db_path=":memory:")
