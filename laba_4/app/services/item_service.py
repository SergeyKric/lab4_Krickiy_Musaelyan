from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.extensions import db
from app.models.item import Item


class ItemService:
    @staticmethod
    def _active_query(owner_id: int | None = None):
        query = select(Item).where(Item.deleted_at.is_(None))
        if owner_id is not None:
            query = query.where(Item.owner_id == owner_id)
        return query

    @staticmethod
    def _get_active_item(item_id: int):
        query = ItemService._active_query().where(Item.id == item_id)
        return db.session.scalar(query)

    @staticmethod
    def _ensure_unique_name(name: str, owner_id: int, exclude_id: int | None = None):
        query = ItemService._active_query(owner_id=owner_id).where(func.lower(Item.name) == name.strip().lower())
        if exclude_id is not None:
            query = query.where(Item.id != exclude_id)

        existing_item = db.session.scalar(query.limit(1))
        if existing_item is not None:
            raise ConflictError("Active item with this name already exists for current user.")

    @staticmethod
    def _commit_or_raise_conflict():
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise ConflictError("Item conflicts with existing data.") from error

    @staticmethod
    def _ensure_owner(item, user_id: int):
        if item.owner_id != user_id:
            raise ForbiddenError("You do not have access to this item.")

    @staticmethod
    def get_all(owner_id: int, page: int = 1, limit: int = 10):
        offset = (page - 1) * limit
        base_query = ItemService._active_query(owner_id=owner_id)
        items_query = base_query.order_by(Item.id).offset(offset).limit(limit)

        total = db.session.scalar(select(func.count()).select_from(base_query.subquery())) or 0
        items = db.session.execute(items_query).scalars().all()
        total_pages = (total + limit - 1) // limit if total else 0

        return {
            "data": items,
            "meta": {
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": total_pages,
            },
        }

    @staticmethod
    def get_by_id(item_id: int, user_id: int):
        item = ItemService._get_active_item(item_id)
        if not item:
            raise NotFoundError("Item not found.")
        ItemService._ensure_owner(item, user_id)
        return item

    @staticmethod
    def create(item_data: dict, user_id: int):
        ItemService._ensure_unique_name(item_data["name"], user_id)
        item = Item(owner_id=user_id, **item_data)
        db.session.add(item)
        ItemService._commit_or_raise_conflict()
        return item

    @staticmethod
    def update(item_id: int, item_data: dict, user_id: int):
        item = ItemService._get_active_item(item_id)
        if not item:
            raise NotFoundError("Item not found.")
        ItemService._ensure_owner(item, user_id)

        if "name" in item_data and item_data["name"] != item.name:
            ItemService._ensure_unique_name(item_data["name"], user_id, exclude_id=item.id)

        for key, value in item_data.items():
            setattr(item, key, value)

        ItemService._commit_or_raise_conflict()
        return item

    @staticmethod
    def soft_delete(item_id: int, user_id: int):
        item = ItemService._get_active_item(item_id)
        if not item:
            raise NotFoundError("Item not found.")
        ItemService._ensure_owner(item, user_id)
        item.soft_delete()
        ItemService._commit_or_raise_conflict()
