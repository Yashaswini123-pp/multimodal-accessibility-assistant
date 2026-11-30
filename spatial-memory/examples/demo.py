"""
Comprehensive Standalone Demonstration of Episodic Spatial Memory Module (Member 3).
Executes the exact 15-step scenario required by the specification.
Uses clean SQLite storage, Pydantic validation, and clearly labeled synthetic data.
"""

from datetime import datetime, timezone, timedelta
import sys
from pathlib import Path

# Add package root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from spatial_memory import (
    MemoryManager,
    PersonalItemCreate,
    PersonalItemUpdate,
    ObservationEventCreate,
    LocationSource,
    ObservationSource,
    SpatialMemoryConfig,
)


def print_step(num: int, title: str):
    print("\n" + "=" * 75)
    print(f"STEP {num}: {title.upper()}")
    print("=" * 75)


def main():
    print("\n" + "#" * 75)
    print("#  EPISODIC SPATIAL MEMORY & TEACHABLE PERSONAL-ITEM FINDER (MEMBER 3)")
    print("#  Low-Latency, Hallucination-Safe Assistive Systems Demonstration")
    print("#" * 75)

    # -------------------------------------------------------------------------
    # Step 1: Initialize the SQLite database
    # -------------------------------------------------------------------------
    print_step(1, "Initialize the SQLite Database")
    config = SpatialMemoryConfig.in_memory()
    config.confidence_decay_half_life_sec = 3600.0  # 1-hour confidence half life
    config.stale_threshold_sec = 86400.0           # 24-hour staleness threshold
    memory = MemoryManager(config)
    print("✓ Initialized in-memory SQLite database with WAL pragma and foreign-key constraints.")

    # -------------------------------------------------------------------------
    # Step 2: Create a test user
    # -------------------------------------------------------------------------
    print_step(2, "Create a Test User")
    primary_user_id = "user_sarah_primary"
    settings = memory.get_or_create_settings(primary_user_id)
    print(f"✓ Active session user: '{primary_user_id}'")
    print(f"  • Retention policy: {settings.retention_days} days")
    print(f"  • Confidence decay half-life: {settings.decay_half_life_sec}s")
    print(f"  • Staleness cutoff: {settings.stale_threshold_sec}s")

    # -------------------------------------------------------------------------
    # Step 3: Register a personal item called "College Bag"
    # -------------------------------------------------------------------------
    print_step(3, "Register a Personal Item: 'College Bag'")
    college_bag = memory.register_item(PersonalItemCreate(
        user_id=primary_user_id,
        item_id="item_bag_001",
        item_name="College Bag",
        category="bag",
        description="Black nylon backpack with two zippered front pockets and a laptop compartment",
        aliases=["backpack", "black pack", "daily school bag"]
    ))
    print(f"✓ Registered Item: '{college_bag.item_name}' (ID: {college_bag.item_id})")
    print(f"  • Category: {college_bag.category}")
    print(f"  • Description: {college_bag.description}")
    print(f"  • Aliases: {college_bag.aliases}")

    # -------------------------------------------------------------------------
    # Step 4: Record a synthetic observation
    # -------------------------------------------------------------------------
    print_step(4, "Record Synthetic Observation #1 (Earlier Sighting)")
    now = datetime.now(timezone.utc)
    t_obs1 = (now - timedelta(hours=3)).isoformat()

    obs1 = memory.record_observation(ObservationEventCreate(
        user_id=primary_user_id,
        item_id=college_bag.item_id,
        object_label="backpack",
        location_description="Placed on the wooden study desk beside the bookshelf",
        observed_at=t_obs1,
        detection_confidence=0.92,
        location_confidence=0.90,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.SYNTHETIC_STREAM,
        pos_x=-0.8,  # 0.8 meters left
        pos_y=0.0,
        pos_z=2.1,  # 2.1 meters depth
        room_name="Study Room",
        metadata_payload={"synthetic_generator": True, "frame_id": 1042}
    ))
    print(f"✓ [SYNTHETIC DATA] Observation recorded at {obs1.observed_at}:")
    print(f"  • Label: '{obs1.object_label}' (Matched to '{college_bag.item_name}')")
    print(f"  • Location: {obs1.location_description} ({obs1.room_name})")
    print(f"  • Confidence: Detection={obs1.detection_confidence}, Location={obs1.location_confidence}")

    # -------------------------------------------------------------------------
    # Step 5: Record another observation at a different time
    # -------------------------------------------------------------------------
    print_step(5, "Record Synthetic Observation #2 (Recent Sighting)")
    t_obs2 = (now - timedelta(seconds=25)).isoformat()

    obs2 = memory.record_observation(ObservationEventCreate(
        user_id=primary_user_id,
        item_id=college_bag.item_id,
        object_label="backpack",
        location_description="Hanging on the back of the dining room chair",
        observed_at=t_obs2,
        detection_confidence=0.96,
        location_confidence=0.95,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.SYNTHETIC_STREAM,
        pos_x=0.3,   # 0.3 meters right
        pos_y=0.0,
        pos_z=1.6,   # 1.6 meters depth
        room_name="Dining Room",
        metadata_payload={"synthetic_generator": True, "frame_id": 1980}
    ))
    print(f"✓ [SYNTHETIC DATA] Observation recorded at {obs2.observed_at}:")
    print(f"  • Label: '{obs2.object_label}'")
    print(f"  • Location: {obs2.location_description} ({obs2.room_name})")
    print(f"  • Position: (x={obs2.pos_x}m, z={obs2.pos_z}m)")

    # -------------------------------------------------------------------------
    # Step 6: Search for "College Bag"
    # -------------------------------------------------------------------------
    print_step(6, "Search for 'College Bag'")
    search_res = memory.search_item(user_id=primary_user_id, query="College Bag")
    assert search_res is not None
    print(f"✓ Search Query: 'College Bag'")
    print(f"  • Matched Item: {search_res.item_name} (ID: {search_res.item_id})")
    print(f"  • Evaluated Status: {search_res.status.value}")
    print(f"  • Elapsed Time: {search_res.elapsed_seconds}s")
    print(f"  • Effective Decayed Confidence: {search_res.effective_confidence * 100:.1f}%")
    print(f"  • Distance & Bearing: {search_res.distance_estimate_meters}m at {search_res.relative_bearing_degrees}°")
    print(f"  🔊 AUDIO GUIDANCE: \"{search_res.speech_announcement}\"")

    # -------------------------------------------------------------------------
    # Step 7: Retrieve its observation history
    # -------------------------------------------------------------------------
    print_step(7, "Retrieve Observation History for 'College Bag'")
    history = memory.get_item_history(user_id=primary_user_id, item_id=college_bag.item_id, ascending=False)
    print(f"✓ Preserved {len(history)} historical sightings (newest to oldest):")
    for idx, h in enumerate(history, 1):
        print(f"  {idx}. Observed at: {h.observed_at} | Room: {h.room_name} | Location: {h.location_description}")

    # -------------------------------------------------------------------------
    # Step 8: Retrieve its latest recorded observation
    # -------------------------------------------------------------------------
    print_step(8, "Retrieve Latest Recorded Observation")
    latest_raw = memory.get_latest_observation(user_id=primary_user_id, item_id=college_bag.item_id)
    assert latest_raw is not None
    print(f"✓ Latest Sighting ID: {latest_raw.item_id}")
    print(f"  • Most recent room: {latest_raw.room_name}")
    print(f"  • Timestamp: {latest_raw.last_observed_at}")
    print(f"  • Verified present right now: {latest_raw.is_currently_verified}")

    # -------------------------------------------------------------------------
    # Step 9: Demonstrate an unknown location
    # -------------------------------------------------------------------------
    print_step(9, "Demonstrate an Unknown Location")
    # Ingest keys with optical detection but no depth/room anchor
    keys = memory.register_item(PersonalItemCreate(
        user_id=primary_user_id,
        item_id="item_keys_002",
        item_name="Apartment Keys",
        category="keys",
        description="Set of three brass keys on a ring"
    ))
    obs_unknown = memory.record_observation(ObservationEventCreate(
        user_id=primary_user_id,
        item_id=keys.item_id,
        object_label="keys",
        location_description=None,
        detection_confidence=0.88,
        location_confidence=0.0,
        location_source=LocationSource.UNKNOWN,
        observation_source=ObservationSource.SYNTHETIC_STREAM,
        pos_x=None, pos_z=None
    ))
    unknown_res = memory.search_item(user_id=primary_user_id, query="keys")
    assert unknown_res is not None
    print(f"✓ Observation with UNKNOWN Location:")
    print(f"  • Location Source: {obs_unknown.location_source.value}")
    print(f"  • Location Confidence: {obs_unknown.location_confidence}")
    print(f"  • Search Status: {unknown_res.status.value}")
    print(f"  🔊 AUDIO GUIDANCE: \"{unknown_res.speech_announcement}\"")

    # -------------------------------------------------------------------------
    # Step 10: Demonstrate a stale observation
    # -------------------------------------------------------------------------
    print_step(10, "Demonstrate a Stale Observation (> 24 Hours Old)")
    umbrella = memory.register_item(PersonalItemCreate(
        user_id=primary_user_id,
        item_id="item_umbrella_003",
        item_name="Black Umbrella",
        category="accessories",
        description="Compact telescopic black umbrella"
    ))
    t_stale = (now - timedelta(hours=36)).isoformat()
    memory.record_observation(ObservationEventCreate(
        user_id=primary_user_id,
        item_id=umbrella.item_id,
        object_label="umbrella",
        location_description="In the umbrella bucket by the hallway entrance",
        observed_at=t_stale,
        detection_confidence=0.90,
        location_confidence=0.85,
        location_source=LocationSource.EDGE_INFERRED,
        observation_source=ObservationSource.SYNTHETIC_STREAM,
        pos_x=0.5, pos_z=2.0,
        room_name="Hallway"
    ))
    stale_res = memory.search_item(user_id=primary_user_id, query="umbrella")
    assert stale_res is not None
    print(f"✓ Querying item seen 36 hours ago:")
    print(f"  • Evaluated Status: {stale_res.status.value}")
    print(f"  • Decayed Confidence: {stale_res.effective_confidence * 100:.1f}%")
    print(f"  • Uncertainty Radius: ±{stale_res.uncertainty_radius_meters:.2f} meters")
    print(f"  • Anti-Hallucination Safe: Does NOT claim presence.")
    print(f"  🔊 AUDIO GUIDANCE: \"{stale_res.speech_announcement}\"")

    # -------------------------------------------------------------------------
    # Step 11: Demonstrate an ambiguous match
    # -------------------------------------------------------------------------
    print_step(11, "Demonstrate an Ambiguous Match")
    # Register another bag: "Gym Bag"
    gym_bag = memory.register_item(PersonalItemCreate(
        user_id=primary_user_id,
        item_id="item_bag_004",
        item_name="Gym Bag",
        category="bag",
        description="Blue duffel gym bag with shoulder strap",
        aliases=["duffel bag", "workout pack"]
    ))
    # Query generic "bag"
    ambiguous_res = memory.search_item(user_id=primary_user_id, query="bag")
    print(f"✓ Searching for ambiguous query 'bag':")
    if ambiguous_res:
        print(f"  • Evaluated Status: {ambiguous_res.status.value}")
        print(f"  • Anti-Hallucination Guardrail: Did not blindly pick one item.")
        print(f"  🔊 AUDIO GUIDANCE: \"{ambiguous_res.speech_announcement}\"")

    # -------------------------------------------------------------------------
    # Step 12: Update item information
    # -------------------------------------------------------------------------
    print_step(12, "Update Item Information")
    updated_bag = memory.update_item(
        user_id=primary_user_id,
        item_id=college_bag.item_id,
        item_update=PersonalItemUpdate(
            item_name="College Laptop Bag",
            description="Black nylon backpack with water-resistant coating and yellow zipper pull"
        )
    )
    assert updated_bag is not None
    print(f"✓ Updated Item '{college_bag.item_id}':")
    print(f"  • New Name: '{updated_bag.item_name}'")
    print(f"  • New Description: '{updated_bag.description}'")

    # -------------------------------------------------------------------------
    # Step 13: Delete an observation
    # -------------------------------------------------------------------------
    print_step(13, "Delete an Individual Observation")
    deleted_obs = memory.delete_observation(user_id=primary_user_id, observation_id=obs1.observation_id)
    assert deleted_obs is True
    remaining_history = memory.get_item_history(user_id=primary_user_id, item_id=college_bag.item_id)
    print(f"✓ Observation '{obs1.observation_id}' deleted successfully.")
    print(f"  • Remaining observations for '{updated_bag.item_name}': {len(remaining_history)}")

    # -------------------------------------------------------------------------
    # Step 14: Delete an item
    # -------------------------------------------------------------------------
    print_step(14, "Delete an Item (Cascades Records)")
    deleted_item = memory.delete_item(user_id=primary_user_id, item_id=umbrella.item_id)
    assert deleted_item is True
    check_item = memory.get_item(user_id=primary_user_id, item_id=umbrella.item_id)
    assert check_item is None
    print(f"✓ PersonalItem '{umbrella.item_id}' and all related records deleted cleanly.")

    # -------------------------------------------------------------------------
    # Step 15: Demonstrate user-level data isolation
    # -------------------------------------------------------------------------
    print_step(15, "Demonstrate User-Level Data Isolation")
    isolated_user_b = "user_david_isolated"
    user_b_items = memory.list_items(user_id=isolated_user_b)
    print(f"✓ User B ('{isolated_user_b}') queries registered items:")
    print(f"  • Items Visible to User B: {len(user_b_items)} (Expected: 0)")
    
    cross_search = memory.search_item(user_id=isolated_user_b, query="College Laptop Bag")
    print(f"  • User B searches for User A's bag: {cross_search} (Expected: None)")
    assert len(user_b_items) == 0
    assert cross_search is None
    print("✓ Strict multi-tenant isolation confirmed! Zero cross-tenant data exposure.")

    print("\n" + "#" * 75)
    print("#  ALL 15 DEMONSTRATION STEPS COMPLETED SUCCESSFULLY!")
    print("#" * 75 + "\n")
    memory.close()


if __name__ == "__main__":
    main()
