from __future__ import annotations

from sqlalchemy import or_, select

from app.errors import ConflictError
from app.extensions import db
from app.models.user import User


class UserService:
    @staticmethod
    def get_active_user_by_id(user_id: int):
        return db.session.scalar(select(User).where(User.id == user_id, User.deleted_at.is_(None)))

    @staticmethod
    def get_by_email(email: str):
        return db.session.scalar(select(User).where(User.email == email, User.deleted_at.is_(None)))

    @staticmethod
    def get_by_phone(phone: str):
        return db.session.scalar(select(User).where(User.phone == phone, User.deleted_at.is_(None)))

    @staticmethod
    def get_by_yandex_id(yandex_id: str):
        return db.session.scalar(select(User).where(User.yandex_id == yandex_id, User.deleted_at.is_(None)))

    @staticmethod
    def get_by_contact(email: str | None = None, phone: str | None = None):
        contact_filters = []
        if email:
            contact_filters.append(User.email == email)
        if phone:
            contact_filters.append(User.phone == phone)
        if not contact_filters:
            return None
        return db.session.scalar(select(User).where(or_(*contact_filters), User.deleted_at.is_(None)))

    @staticmethod
    def create(**kwargs):
        if kwargs.get("email") and UserService.get_by_email(kwargs["email"]):
            raise ConflictError("User with this email already exists.")
        if kwargs.get("phone") and UserService.get_by_phone(kwargs["phone"]):
            raise ConflictError("User with this phone already exists.")
        if kwargs.get("yandex_id") and UserService.get_by_yandex_id(kwargs["yandex_id"]):
            raise ConflictError("User with this Yandex account already exists.")

        user = User(**kwargs)
        db.session.add(user)
        db.session.commit()
        return user
