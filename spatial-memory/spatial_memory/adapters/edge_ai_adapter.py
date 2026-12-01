"""
Perception adapter translating Member 2 (Edge-AI) inference output into
ObservationEventCreate domain records.
"""

from __future__ import annotations
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from ..models.observation import (
    ObservationEventCreate,
    LocationSource,
    ObservationSource,
)


class EdgeAiPerceptionAdapter:
    """
    Translates raw detection payloads from Member 2's Edge-AI inference pipeline
    into structured ObservationEventCreate models for spatial memory ingestion.
    """

    @staticmethod
    def detection_to_observation(
        user_id: str,
        detection: Dict[str, Any],
        room_name: Optional[str] = None,
        location_description: Optional[str] = None
    ) -> ObservationEventCreate:
        """
        Converts Member 2 DetectionResult schema:
        {
          "id": "det-1",
          "label": "backpack",
          "confidence": 0.94,
          "boundingBox": {"xMin": 0.2, "yMin": 0.1, "xMax": 0.6, "yMax": 0.8},
          "estimatedDistanceMeters": 1.8,
          "safetyStatus": "VERIFIED",
          "timestamp": 1732345678000
        }
        into ObservationEventCreate.
        """
        raw_label = str(detection.get("label", "unknown")).strip()
        det_conf = float(detection.get("confidence", 0.0))
        dist_m = detection.get("estimatedDistanceMeters")
        bbox = detection.get("boundingBox")

        # Determine location coordinates if bounding box and distance available
        pos_x = None
        pos_y = 0.0
        pos_z = dist_m

        if bbox and dist_m is not None:
            # Estimate lateral azimuth from center of bounding box: range [-1.0, 1.0]
            center_x = (bbox.get("xMin", 0.5) + bbox.get("xMax", 0.5)) / 2.0
            # Center offset: 0.5 is dead center (0.0), 0.0 is left (-1.0), 1.0 is right (+1.0)
            azimuth_ratio = (center_x - 0.5) * 2.0
            pos_x = round(azimuth_ratio * dist_m, 2)

        # Determine location source & confidence
        if pos_z is not None:
            loc_source = LocationSource.EDGE_INFERRED
            loc_conf = round(min(1.0, det_conf * 0.95), 2)
        else:
            loc_source = LocationSource.UNKNOWN
            loc_conf = 0.0
            pos_x = None
            pos_z = None

        # Timestamp handling
        ts_ms = detection.get("timestamp")
        if ts_ms:
            obs_time = datetime.fromtimestamp(ts_ms / 1000.0, timezone.utc).isoformat()
        else:
            obs_time = datetime.now(timezone.utc).isoformat()

        # Metadata payload preserving Member 2 raw details
        metadata = {
            "edge_detection_id": detection.get("id"),
            "safety_status": detection.get("safetyStatus", "VERIFIED"),
            "raw_bounding_box": bbox,
            "raw_distance_meters": dist_m
        }

        return ObservationEventCreate(
            user_id=user_id,
            object_label=raw_label,
            location_description=location_description,
            observed_at=obs_time,
            detection_confidence=det_conf,
            matching_confidence=0.0,  # Will be resolved by Member 3 ItemMatcher
            location_confidence=loc_conf,
            location_source=loc_source,
            observation_source=ObservationSource.EDGE_CAMERA,
            pos_x=pos_x,
            pos_y=pos_y if pos_z is not None else None,
            pos_z=pos_z,
            room_name=room_name,
            metadata_payload=metadata
        )
