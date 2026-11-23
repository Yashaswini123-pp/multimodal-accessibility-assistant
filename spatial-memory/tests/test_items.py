"""
Tests for PersonalItem entity lifecycle, validation, aliases, duplicate prevention,
and UserMemorySettings.
"""

import pytest
from pydantic import ValidationError

from spatial_memory import (
    MemoryManager,
    PersonalItemCreate,
    PersonalItemUpdate,
    DuplicateItemError,
    UserMemorySettingsUpdate,
)


@pytest.fixture
def memory():
    mgr = MemoryManager.create_in_memory()
    yield mgr
    mgr.close()


def test_register_personal_item_with_aliases(memory):
    item = memory.register_item(PersonalItemCreate(
        user_id="user_1",
        item_name="College Bag",
        category="bag",
        description="Black backpack",
        aliases=["backpack", "school pack"]
    ))
    assert item.user_id == "user_1"
    assert item.item_name == "College Bag"
    assert item.category == "bag"
    assert "backpack" in item.aliases
    assert "school pack" in item.aliases


def test_duplicate_registration_prevention(memory):
    memory.register_item(
        PersonalItemCreate(user_id="user_1", item_name="Keys", category="access"),
        prevent_duplicates=True
    )
    # Attempting to register same name for same user raises DuplicateItemError
    with pytest.raises(DuplicateItemError):
        memory.register_item(
            PersonalItemCreate(user_id="user_1", item_name="keys", category="access"),
            prevent_duplicates=True
        )

    # Different user can register item with the same name without conflict
    diff_user_item = memory.register_item(
        PersonalItemCreate(user_id="user_2", item_name="keys", category="access"),
        prevent_duplicates=True
    )
    assert diff_user_item.user_id == "user_2"


def test_search_registered_items(memory):
    memory.register_item(PersonalItemCreate(
        user_id="user_1",
        item_name="Folding Cane",
        category="mobility",
        description="Red reflective roller tip",
        aliases=["white cane", "roller cane"]
    ))
    memory.register_item(PersonalItemCreate(
        user_id="user_1",
        item_name="House Keys",
        category="access",
        description="Brass ring",
        aliases=["front door key"]
    ))

    # Search by alias
    res1 = memory.search_registered_items("user_1", "roller cane")
    assert len(res1) == 1
    assert res1[0].item_name == "Folding Cane"

    # Search by description token
    res2 = memory.search_registered_items("user_1", "brass")
    assert len(res2) == 1
    assert res2[0].item_name == "House Keys"


def test_user_memory_settings_lifecycle(memory):
    settings = memory.get_or_create_settings("user_1")
    assert settings.retention_days == 90
    assert settings.decay_half_life_sec == 3600.0

    updated = memory.update_settings("user_1", UserMemorySettingsUpdate(
        retention_days=30,
        decay_half_life_sec=1800.0
    ))
    assert updated.retention_days == 30
    assert updated.decay_half_life_sec == 1800.0


def test_update_and_delete_personal_item(memory):
    item = memory.register_item(PersonalItemCreate(user_id="user_1", item_name="Old Name", category="misc"))
    updated = memory.update_item("user_1", item.item_id, PersonalItemUpdate(
        item_name="New Name",
        aliases=["alias1", "alias2"]
    ))
    assert updated.item_name == "New Name"
    assert updated.aliases == ["alias1", "alias2"]

    assert memory.delete_item("user_1", item.item_id) is True
    assert memory.get_item("user_1", item.item_id) is None
