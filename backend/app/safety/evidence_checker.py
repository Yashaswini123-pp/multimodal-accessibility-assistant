"""
Hallucination and Response Safety Module — Phase 8.

Implements:
  - Evidence checking against detections, OCR, spatial memory, and hazard flags
  - Uncertainty preservation (no false certainty on relative depth, stale memory, low-conf OCR)
  - Contradiction detection (conflicting evidence across modules or response vs evidence)
  - Safe fallback / qualification responses

DOCUMENTED LIMITATIONS:
  - Rule-based and regex evidence checking is heuristic and reduces, but cannot
    guarantee 100%, hallucination prevention for arbitrary free-form LLM phrasing.
  - Synonyms or subtle implications may not trigger phrase checks.
  - Spatial reasoning (whether a chair physically blocks a specific walking vector)
    cannot be guaranteed without calibrated 3D depth/pose estimation.
"""
from __future__ import annotations

import re
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Phrases that imply physical navigation instructions — require explicit hazard evidence
NAVIGATION_CLAIM_PHRASES = [
    "blocking your path", "in your way", "turn left", "turn right", "go straight",
    "move forward", "step back", "navigate", "walk toward", "avoid the",
    "obstacle ahead", "obstruction", "path is clear", "safe to walk",
]

# Phrases or metric patterns implying exact distance measurement
DISTANCE_CLAIM_PHRASES = [
    "metres away", "meters away", "feet away", "cm away", "centimetres away",
    "centimeters away", "is at exactly", "distance of",
]
EXACT_METRIC_DISTANCE_REGEX = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:m|metre|metres|meter|meters|cm|centimetres|centimeters|ft|feet|inch|inches)\b",
    re.IGNORECASE,
)

# Phrases implying current item state from memory alone
CURRENT_STATE_FROM_MEMORY = [
    "is currently", "is right now", "is there now", "is still there", "is definitely there",
]

# Phrases asserting confirmed OCR text
OCR_CERTAINTY_PHRASES = [
    "the text says", "the sign says", "sign reads", "it reads", "confirmed text is",
]


class EvidenceChecker:
    """
    Validates generated response text against supplied evidence.
    Detects unsupported claims, false certainty, and contradictions.
    """

    def __init__(self, strict_mode: bool = True) -> None:
        self.strict_mode = strict_mode

    def validate_response(
        self,
        response_text: str,
        detections: list,
        ocr_result,
        memory_results: list,
        hazard_flags: list[str],
        depth_available: bool = False,
    ) -> dict:
        warnings: list[str] = []
        rejected_claims: list[str] = []
        contradictions: list[str] = []
        modified = False

        response_lower = response_text.lower()
        detected_labels = {
            str(getattr(d, "label", "")).lower()
            for d in detections
            if getattr(d, "label", None)
        }

        # --- Rule 1: Exact / metric physical distance claims without depth data ---
        if not depth_available:
            for phrase in DISTANCE_CLAIM_PHRASES:
                if phrase in response_lower:
                    warnings.append(
                        f"Unsupported distance claim ('{phrase}'): depth sensor data is unavailable."
                    )
                    if phrase not in rejected_claims:
                        rejected_claims.append(phrase)
                    modified = True
            for match in EXACT_METRIC_DISTANCE_REGEX.finditer(response_text):
                matched = match.group(0)
                if matched not in rejected_claims:
                    warnings.append(
                        f"Unsupported metric distance ('{matched}') asserted without calibrated depth sensor."
                    )
                    rejected_claims.append(matched)
                    modified = True

        # --- Rule 2: Navigation instructions without verified hazard flags ---
        lowered_hazards = {f.lower() for f in hazard_flags}
        for phrase in NAVIGATION_CLAIM_PHRASES:
            if phrase in response_lower:
                warnings.append(
                    f"Navigation claim ('{phrase}') requires validated hazard & spatial geometry."
                )
                if phrase not in lowered_hazards and self.strict_mode:
                    rejected_claims.append(phrase)
                    modified = True
                    logger.warning("Safety Rule 2 triggered: %s", phrase)

        # --- Rule 3: Current-state claims from memory without live perception confirmation ---
        # Memory records ONLY prove past observations (e.g., "was last observed").
        # Claiming something "is currently there" without a live detection is unsafe!
        for phrase in CURRENT_STATE_FROM_MEMORY:
            if phrase in response_lower:
                # Check if any memory item label is ALSO confirmed in current live detections
                memory_labels = {
                    str(getattr(getattr(m, "node", None), "label", "")).lower()
                    for m in memory_results
                }
                confirmed_live = bool(memory_labels & detected_labels)
                if not confirmed_live:
                    warnings.append(
                        f"False certainty ('{phrase}'): spatial memory only reflects past observations, "
                        "not confirmed current presence."
                    )
                    rejected_claims.append(phrase)
                    modified = True
                    logger.warning("Safety Rule 3 triggered: %s", phrase)

        # --- Rule 4: Hazard claims without supporting hazard_flags ---
        hazard_words = ["hazard", "danger", "dangerous", "unsafe", "risk"]
        if not hazard_flags and self.strict_mode:
            for word in hazard_words:
                # Avoid flagging the backend's own disclaimer ("not confirmed hazard...")
                if re.search(rf"\b{word}\b", response_lower) and "no hazard" not in response_lower:
                    warnings.append(
                        f"Unsupported hazard claim ('{word}') without hazard_flags evidence."
                    )
                    rejected_claims.append(word)
                    modified = True
                    logger.warning("Safety Rule 4 triggered: %s", word)

        # --- Rule 5: OCR certainty without high-confidence OCR ---
        ocr_status = getattr(ocr_result, "status", None)
        ocr_status_val = getattr(ocr_status, "value", str(ocr_status)) if ocr_status else None
        for phrase in OCR_CERTAINTY_PHRASES:
            if phrase in response_lower and self.strict_mode:
                if ocr_result is None or ocr_status_val in ("low_confidence", "no_text", "unreadable", "engine_error"):
                    warnings.append(
                        f"OCR certainty claim ('{phrase}') when OCR status is '{ocr_status_val or 'missing'}'."
                    )
                    rejected_claims.append(f"{phrase} (unconfirmed OCR)")
                    modified = True
                    logger.warning("Safety Rule 5 triggered: %s", phrase)

        # --- Rule 6: Contradiction & Unsupported Visibility Detection ---
        # 6a. Response claims no objects are visible even though verified detections exist
        if detections and (
            "no objects are visible" in response_lower
            or "nothing is visible" in response_lower
        ):
            contradictions.append(
                "Contradiction: response states no objects are visible, "
                f"but Edge AI reported {len(detections)} detection(s)."
            )
            rejected_claims.append("contradiction: no objects visible vs detections")
            modified = True

        # 6b. Conflicting spatial memory candidates across distinct rooms
        if len(memory_results) > 1:
            rooms = {
                getattr(getattr(m, "node", None), "room_name", "unknown")
                for m in memory_results
            }
            if len(rooms) > 1:
                contradictions.append(
                    f"Conflicting location observations in memory across rooms: {', '.join(sorted(rooms))}."
                )

        # 6c. Live detection vs memory mismatch (e.g. item detected live, memory says unknown/other room)
        if detections and memory_results:
            for mem in memory_results:
                node = getattr(mem, "node", None)
                if node and node.label.lower() in detected_labels and node.room_name.lower() == "unknown":
                    contradictions.append(
                        f"'{node.label}' is visible in the live frame, while memory lists its room as unknown."
                    )

        # 6d. Claiming "<object> is visible" when no detections exist or object is absent
        visible_pattern = re.findall(r"\b(?:a|an|the)\s+([a-z]{3,20})\s+is\s+visible\b", response_lower)
        for claimed_obj in visible_pattern:
            if claimed_obj not in detected_labels and claimed_obj not in ("object", "item", "text"):
                contradictions.append(
                    f"Unsupported object claim: response says '{claimed_obj} is visible', "
                    "which is not present in Edge AI detections."
                )
                rejected_claims.append(f"unverified visible object: {claimed_obj}")
                modified = True

        # --- Determine overall validation status ---
        if not warnings and not contradictions and not rejected_claims:
            validation_status = "passed"
        elif rejected_claims or modified:
            validation_status = "modified"
        else:
            validation_status = "warned"

        safe_response = response_text
        if rejected_claims:
            safe_response = _append_uncertainty_caveat(response_text, rejected_claims, contradictions)

        return {
            "is_safe": len(rejected_claims) == 0,
            "validation_status": validation_status,
            "rejected_claims": rejected_claims,
            "contradictions": contradictions,
            "warnings": warnings,
            "safe_response": safe_response,
        }


def _append_uncertainty_caveat(
    response: str,
    rejected: list[str],
    contradictions: list[str],
) -> str:
    """
    Append an explicit safety qualification rather than silently modifying meaning.
    """
    parts = [
        "[System Safety Qualification: The following claims could not be verified against "
        "available sensor evidence and should NOT be treated as confirmed facts: "
        + "; ".join(f'"{c}"' for c in rejected[:4])
        + "."
    ]
    if contradictions:
        parts.append(" Conflicting evidence noted: " + "; ".join(contradictions[:2]))
    parts.append("]")
    return response + "\n\n" + "".join(parts)


# Module-level singleton
evidence_checker = EvidenceChecker(strict_mode=True)
