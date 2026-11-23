"""
Service for managing teachable PersonalItem lifecycle, aliases, duplicate handling,
user memory settings, and tenant isolation.
"""

from __future__ import annotations
import json
from typing import List, Optional
import uuid

from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import Session

from ..database.connection import DatabaseConnection
from ..database.schema import PersonalItemEntity, UserMemorySettingsEntity
from ..models.item import (
    PersonalItemCreate,
    PersonalItemUpdate,
    PersonalItemResponse,
)
from ..models.settings import (
    UserMemorySettingsCreate,
    UserMemorySettingsUpdate,
    UserMemorySettingsResponse,
)
from ..utils.time_utils import utc_now_iso


class DuplicateItemError(ValueError):
    """Raised when an item with identical name is registered for the same user."""
    pass


class ItemService:
    """
    CRUD management for personal items and user memory settings with strict user_id scoping.
    """
    def __init__(self, db_conn: DatabaseConnection):
        self.db = db_conn

    @staticmethod
    def _entity_to_response(entity: PersonalItemEntity) -> PersonalItemResponse:
        aliases_list = []
        if entity.aliases:
            try:
                parsed = json.loads(entity.aliases)
                if isinstance(parsed, list):
                    aliases_list = parsed
            except Exception:
                aliases_list = [s.strip() for s in entity.aliases.split(",") if s.strip()]

        return PersonalItemResponse(
            user_id=entity.user_id,
            item_id=entity.item_id,
            item_name=entity.item_name,
            category=entity.category,
            description=entity.description,
            aliases=aliases_list,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    def register_item(
        self,
        item_in: PersonalItemCreate,
        prevent_duplicates: bool = False
    ) -> PersonalItemResponse:
        """
        Registers a new personal item.
        If prevent_duplicates is True, raises DuplicateItemError if an item
        with the same name already exists for this user.
        """
        now_str = utc_now_iso()
        item_id = item_in.item_id or f"item_{uuid.uuid4().hex[:12]}"
        aliases_json = json.dumps(item_in.aliases) if item_in.aliases else None

        with self.db.get_session() as session:
            if prevent_duplicates:
                existing_stmt = select(PersonalItemEntity).where(
                    PersonalItemEntity.user_id == item_in.user_id,
                    func.lower(PersonalItemEntity.item_name) == item_in.item_name.lower().strip()
                )
                existing = session.execute(existing_stmt).scalar_one_or_none()
                if existing:
                    raise DuplicateItemError(
                        f"Item '{item_in.item_name}' is already registered for user '{item_in.user_id}'."
                    )

            entity = PersonalItemEntity(
                user_id=item_in.user_id,
                item_id=item_id,
                item_name=item_in.item_name,
                category=item_in.category,
                description=item_in.description,
                aliases=aliases_json,
                created_at=now_str,
                updated_at=now_str,
            )
            session.add(entity)
            session.flush()
            return self._entity_to_response(entity)

    def get_item(self, user_id: str, item_id: str) -> Optional[PersonalItemResponse]:
        """Retrieves a specific personal item scoped by user_id."""
        with self.db.get_session() as session:
            stmt = select(PersonalItemEntity).where(
                PersonalItemEntity.user_id == user_id,
                PersonalItemEntity.item_id == item_id
            )
            entity = session.execute(stmt).scalar_one_or_none()
            if entity:
                return self._entity_to_response(entity)
            return None

    def list_items(self, user_id: str, category: Optional[str] = None) -> List[PersonalItemResponse]:
        """Lists all items registered to the user, optionally filtered by category."""
        with self.db.get_session() as session:
            stmt = select(PersonalItemEntity).where(PersonalItemEntity.user_id == user_id)
            if category:
                stmt = stmt.where(PersonalItemEntity.category == category.strip())
            stmt = stmt.order_by(PersonalItemEntity.created_at.desc())
            entities = session.execute(stmt).scalars().all()
            return [self._entity_to_response(e) for e in entities]

    def search_registered_items(self, user_id: str, query: str) -> List[PersonalItemResponse]:
        """Searches registered items by name, aliases, category, or description."""
        clean_q = query.strip().lower()
        if not clean_q:
            return []

        all_items = self.list_items(user_id)
        results = []
        for it in all_items:
            if (
                clean_q in it.item_name.lower()
                or clean_q in it.category.lower()
                or (it.description and clean_q in it.description.lower())
                or any(clean_q in alias.lower() for alias in it.aliases)
            ):
                results.append(it)
        return results

    def update_item(
        self,
        user_id: str,
        item_id: str,
        item_update: PersonalItemUpdate
    ) -> Optional[PersonalItemResponse]:
        """Updates metadata and aliases of a user's registered personal item."""
        update_data = {k: v for k, v in item_update.model_dump().items() if v is not None}
        if not update_data:
            return self.get_item(user_id, item_id)

        if "aliases" in update_data and update_data["aliases"] is not None:
            update_data["aliases"] = json.dumps(update_data["aliases"])

        update_data["updated_at"] = utc_now_iso()

        with self.db.get_session() as session:
            stmt = (
                update(PersonalItemEntity)
                .where(
                    PersonalItemEntity.user_id == user_id,
                    PersonalItemEntity.item_id == item_id
                )
                .values(**update_data)
                .returning(PersonalItemEntity)
            )
            entity = session.execute(stmt).scalar_one_or_none()
            if entity:
                return self._entity_to_response(entity)
            return None

    def delete_item(self, user_id: str, item_id: str) -> bool:
        """Deletes a registered item and cascades to observations."""
        with self.db.get_session() as session:
            stmt = delete(PersonalItemEntity).where(
                PersonalItemEntity.user_id == user_id,
                PersonalItemEntity.item_id == item_id
            )
            result = session.execute(stmt)
            return result.rowcount > 0

    # -------------------------------------------------------------------------
    # User Memory Settings & Retention
    # -------------------------------------------------------------------------

    def get_or_create_settings(self, user_id: str) -> UserMemorySettingsResponse:
        """Retrieves user memory settings or initializes default preferences."""
        with self.db.get_session() as session:
            stmt = select(UserMemorySettingsEntity).where(UserMemorySettingsEntity.user_id == user_id)
            entity = session.execute(stmt).scalar_one_or_none()
            if not entity:
                now_str = utc_now_iso()
                entity = UserMemorySettingsEntity(
                    user_id=user_id,
                    retention_days=90,
                    decay_half_life_sec=3600.0,
                    stale_threshold_sec=86400.0,
                    created_at=now_str,
                    updated_at=now_str
                )
                session.add(entity)
                session.flush()
            return UserMemorySettingsResponse.model_validate(entity)

    def update_settings(
        self,
        user_id: str,
        settings_update: UserMemorySettingsUpdate
    ) -> UserMemorySettingsResponse:
        """Updates user-specific memory retention and decay settings."""
        self.get_or_create_settings(user_id)  # Ensure exists
        update_data = {k: v for k, v in settings_update.model_dump().items() if v is not None}
        update_data["updated_at"] = utc_now_iso()

        with self.db.get_session() as session:
            stmt = (
                update(UserMemorySettingsEntity)
                .where(UserMemorySettingsEntity.user_id == user_id)
                .values(**update_data)
                .returning(UserMemorySettingsEntity)
            )
            entity = session.execute(stmt).scalar_one()
            return UserMemorySettingsResponse.model_validate(entity)
