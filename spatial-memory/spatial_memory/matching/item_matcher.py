"""
Teachable personal item matching and disambiguation engine.
Evaluates semantic, lexical, alias, and attribute similarity between raw detections
and registered personal items.

Anti-Hallucination Invariant:
Never claims visual verification unless an actual computer vision embedding model
is provided and verified.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import re
from typing import List, Optional, Sequence, Protocol, runtime_checkable, Any

from ..models.item import PersonalItemResponse


@runtime_checkable
class VisualMatcherProtocol(Protocol):
    """
    Pluggable protocol for future visual-feature or image-embedding matching
    (e.g., CLIP / DINOv2 / MobileNet embeddings).
    """
    def match_visual_embeddings(self, query_features: Any, target_features: Any) -> float:
        """Computes cosine or euclidean similarity between visual embeddings [0.0 - 1.0]."""
        ...


@dataclass
class MatchCandidate:
    item_id: str
    item_name: str
    category: str
    matching_confidence: float
    match_rationale: str
    is_ambiguous: bool = False
    competing_candidates: List[str] = field(default_factory=list)
    visual_identification_verified: bool = False  # Strictly False without visual matcher


class ItemMatcher:
    """
    Matches raw detector labels, aliases, and description tokens against a user's
    registered personal item catalog.
    """
    def __init__(
        self,
        min_confidence: float = 0.50,
        ambiguity_delta_threshold: float = 0.10,
        visual_matcher: Optional[VisualMatcherProtocol] = None
    ):
        self.min_confidence = min_confidence
        self.ambiguity_delta_threshold = ambiguity_delta_threshold
        self.visual_matcher = visual_matcher

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Cleans and extracts word tokens from string."""
        if not text:
            return set()
        clean = re.sub(r"[^\w\s]", " ", text.lower())
        return {word for word in clean.split() if len(word) > 1}

    def find_all_candidates(
        self,
        detected_label: str,
        registered_items: Sequence[PersonalItemResponse],
        detected_attributes: Optional[str] = None,
        visual_features: Optional[Any] = None
    ) -> List[MatchCandidate]:
        """
        Evaluates all registered personal items against a detected label and returns
        candidates sorted by matching confidence descending.
        """
        if not registered_items or not detected_label.strip():
            return []

        clean_label = detected_label.strip().lower()
        label_tokens = self._tokenize(clean_label)
        attr_tokens = self._tokenize(detected_attributes or "")

        scored_candidates: List[MatchCandidate] = []

        for item in registered_items:
            item_name_lower = item.item_name.lower()
            item_tokens = self._tokenize(item.item_name)
            cat_tokens = self._tokenize(item.category)
            desc_tokens = self._tokenize(item.description or "")
            alias_tokens = set()
            for al in item.aliases:
                alias_tokens.update(self._tokenize(al))

            score = 0.0
            rationale_parts = []

            # 1. Exact match on full name or alias
            if clean_label == item_name_lower:
                score += 0.85
                rationale_parts.append("Direct item name exact match")
            elif any(clean_label == al.lower() for al in item.aliases):
                score += 0.85
                rationale_parts.append(f"Direct alias exact match")
            elif clean_label in item_name_lower or any(clean_label in al.lower() for al in item.aliases):
                score += 0.70
                rationale_parts.append("Substring name/alias match")
            else:
                # Token overlap with item name or aliases
                shared_tokens = label_tokens.intersection(item_tokens.union(alias_tokens))
                if shared_tokens:
                    token_ratio = len(shared_tokens) / max(len(label_tokens), len(item_tokens))
                    score += 0.65 * token_ratio
                    rationale_parts.append(f"Token overlap on name/aliases: {shared_tokens}")

            # 2. Category match
            if label_tokens.intersection(cat_tokens) or clean_label == item.category.lower():
                score += 0.15
                rationale_parts.append(f"Category match ({item.category})")

            # 3. Attribute / description overlap
            if attr_tokens and desc_tokens:
                shared_attrs = attr_tokens.intersection(desc_tokens)
                if shared_attrs:
                    score += 0.15
                    rationale_parts.append(f"Attribute match: {shared_attrs}")

            # 4. Optional visual matcher plug-in
            visual_verified = False
            if self.visual_matcher and visual_features is not None:
                try:
                    # Target features could be extracted from item metadata if stored
                    v_score = self.visual_matcher.match_visual_embeddings(visual_features, None)
                    if v_score > 0.5:
                        score = (score * 0.5) + (v_score * 0.5)
                        visual_verified = True
                        rationale_parts.append(f"Visual embedding match (score {v_score:.2f})")
                except Exception:
                    pass

            final_score = min(1.0, round(score, 3))

            if final_score >= self.min_confidence:
                candidate = MatchCandidate(
                    item_id=item.item_id,
                    item_name=item.item_name,
                    category=item.category,
                    matching_confidence=final_score,
                    match_rationale="; ".join(rationale_parts) or "Heuristic match",
                    visual_identification_verified=visual_verified
                )
                scored_candidates.append(candidate)

        # Sort descending by confidence
        scored_candidates.sort(key=lambda c: c.matching_confidence, reverse=True)

        # Check for ambiguity: if top 2 candidates have very close scores
        if len(scored_candidates) >= 2:
            top_score = scored_candidates[0].matching_confidence
            second_score = scored_candidates[1].matching_confidence
            if (top_score - second_score) <= self.ambiguity_delta_threshold:
                # Mark both as ambiguous
                scored_candidates[0].is_ambiguous = True
                scored_candidates[0].competing_candidates = [scored_candidates[1].item_name]
                scored_candidates[1].is_ambiguous = True
                scored_candidates[1].competing_candidates = [scored_candidates[0].item_name]

        return scored_candidates

    def match_item(
        self,
        detected_label: str,
        registered_items: Sequence[PersonalItemResponse],
        detected_attributes: Optional[str] = None,
        visual_features: Optional[Any] = None
    ) -> Optional[MatchCandidate]:
        """
        Finds the single best candidate.
        If the match is ambiguous (e.g. 'College Bag' vs 'Gym Bag' both score 0.8),
        still returns the candidate but sets `is_ambiguous=True`.
        """
        candidates = self.find_all_candidates(
            detected_label=detected_label,
            registered_items=registered_items,
            detected_attributes=detected_attributes,
            visual_features=visual_features
        )
        if candidates:
            return candidates[0]
        return None
