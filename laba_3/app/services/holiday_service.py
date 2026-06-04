from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.extensions import db
from app.models.holiday import Holiday


class HolidayService:
    @staticmethod
    def _active_query(owner_id: int | None = None):
        query = select(Holiday).where(Holiday.deleted_at.is_(None))
        if owner_id is not None:
            query = query.where(Holiday.owner_id == owner_id)
        return query

    @staticmethod
    def _get_active_holiday(holiday_id: int):
        query = HolidayService._active_query().where(Holiday.id == holiday_id)
        return db.session.scalar(query)

    @staticmethod
    def _commit_or_raise_conflict():
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise ConflictError("Holiday conflicts with existing data.") from error

    @staticmethod
    def _ensure_owner(holiday, user_id: int):
        if holiday.owner_id != user_id:
            raise ForbiddenError("You do not have access to this holiday.")

    @staticmethod
    def get_all(owner_id: int, page: int = 1, limit: int = 10):
        offset = (page - 1) * limit
        base_query = HolidayService._active_query(owner_id=owner_id)
        items_query = base_query.order_by(Holiday.id).offset(offset).limit(limit)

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
    def get_by_id(holiday_id: int, user_id: int):
        holiday = HolidayService._get_active_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found.")
        HolidayService._ensure_owner(holiday, user_id)
        return holiday

    @staticmethod
    def create(holiday_data: dict, user_id: int):
        holiday = Holiday(owner_id=user_id, **holiday_data)
        db.session.add(holiday)
        HolidayService._commit_or_raise_conflict()
        return holiday

    @staticmethod
    def update(holiday_id: int, holiday_data: dict, user_id: int):
        holiday = HolidayService._get_active_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found.")
        HolidayService._ensure_owner(holiday, user_id)

        for key, value in holiday_data.items():
            setattr(holiday, key, value)

        HolidayService._commit_or_raise_conflict()
        return holiday

    @staticmethod
    def soft_delete(holiday_id: int, user_id: int):
        holiday = HolidayService._get_active_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found.")
        HolidayService._ensure_owner(holiday, user_id)
        holiday.soft_delete()
        HolidayService._commit_or_raise_conflict()
