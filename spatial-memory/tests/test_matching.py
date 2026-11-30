"""
Tests for ItemMatcher disambiguation, alias matching, ambiguity handling,
and anti-hallucination verification.
"""

from spatial_memory.matching.item_matcher import ItemMatcher, VisualMatcherProtocol
from spatial_memory.models.item import PersonalItemResponse


def test_item_matcher_alias_matching():
    matcher = ItemMatcher(min_confidence=0.5)

    items = [
        PersonalItemResponse(
            user_id="u1",
            item_id="bag_01",
            item_name="College Bag",
            category="bag",
            description="Black backpack",
            aliases=["school bag", "daily pack"],
            created_at="2026-11-23T00:00:00Z",
            updated_at="2026-11-23T00:00:00Z"
        )
    ]

    # Match by alias
    match = matcher.match_item("daily pack", items)
    assert match is not None
    assert match.item_id == "bag_01"
    assert match.matching_confidence > 0.8
    assert match.visual_identification_verified is False


def test_item_matcher_ambiguous_matches():
    matcher = ItemMatcher(min_confidence=0.5, ambiguity_delta_threshold=0.15)

    items = [
        PersonalItemResponse(
            user_id="u1",
            item_id="bag_01",
            item_name="College Bag",
            category="bag",
            description="Black nylon bag",
            aliases=["backpack"],
            created_at="2026-11-23T00:00:00Z",
            updated_at="2026-11-23T00:00:00Z"
        ),
        PersonalItemResponse(
            user_id="u1",
            item_id="bag_02",
            item_name="Gym Bag",
            category="bag",
            description="Blue sports bag",
            aliases=["duffel bag"],
            created_at="2026-11-23T00:00:00Z",
            updated_at="2026-11-23T00:00:00Z"
        ),
    ]

    # Query generic "bag"
    candidates = matcher.find_all_candidates("bag", items)
    assert len(candidates) >= 2
    # Both should be flagged as ambiguous
    assert candidates[0].is_ambiguous is True
    assert "Gym Bag" in candidates[0].competing_candidates or "College Bag" in candidates[0].competing_candidates


def test_item_matcher_visual_protocol():
    class MockVisualMatcher:
        def match_visual_embeddings(self, q, t):
            return 0.95

    matcher = ItemMatcher(visual_matcher=MockVisualMatcher())
    items = [
        PersonalItemResponse(
            user_id="u1",
            item_id="c1",
            item_name="Cane",
            category="mobility",
            description="",
            aliases=[],
            created_at="2026-11-23T00:00:00Z",
            updated_at="2026-11-23T00:00:00Z"
        )
    ]

    match = matcher.match_item("cane", items, visual_features=[0.1, 0.2])
    assert match is not None
    assert match.visual_identification_verified is True
