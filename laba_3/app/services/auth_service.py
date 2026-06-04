from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets

import jwt
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.auth.jwt_utils import (
    decode_refresh_token,
    generate_access_token,
    generate_refresh_token,
)
from app.auth.password_utils import hash_password, verify_password
from app.auth.token_utils import hash_token
from app.errors import ConflictError, UnauthorizedError
from app.extensions import db
from app.models.auth_token import AuthToken
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.services.user_service import UserService


class AuthService:
    @staticmethod
    def hash_raw_token(token: str) -> str:
        return hash_token(token)

    @staticmethod
    def get_active_token_by_hash(token_hash: str, token_type: str):
        now = datetime.now(timezone.utc)
        query = select(AuthToken).where(
            AuthToken.token_hash == token_hash,
            AuthToken.token_type == token_type,
            AuthToken.revoked.is_(False),
            AuthToken.deleted_at.is_(None),
            AuthToken.expires_at > now,
        )
        return db.session.scalar(query)

    @staticmethod
    def _store_token(user_id: int, token_type: str, raw_token: str, jti: str, expires_at: datetime):
        token = AuthToken(
            user_id=user_id,
            token_type=token_type,
            jti=jti,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
            revoked=False,
        )
        db.session.add(token)
        return token

    @staticmethod
    def _issue_token_pair(user_id: int):
        access_token, access_jti, access_expires_at = generate_access_token(user_id)
        refresh_token, refresh_jti, refresh_expires_at = generate_refresh_token(user_id)

        AuthService._store_token(user_id, "access", access_token, access_jti, access_expires_at)
        AuthService._store_token(user_id, "refresh", refresh_token, refresh_jti, refresh_expires_at)
        db.session.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "access_expires_at": access_expires_at,
            "refresh_expires_at": refresh_expires_at,
        }

    @staticmethod
    def _revoke_token_record(token_record: AuthToken | None):
        if token_record is None:
            return
        token_record.revoked = True
        token_record.deleted_at = datetime.now(timezone.utc)

    @staticmethod
    def _revoke_raw_token(raw_token: str | None, token_type: str):
        if not raw_token:
            return
        token_record = AuthService.get_active_token_by_hash(hash_token(raw_token), token_type)
        AuthService._revoke_token_record(token_record)

    @staticmethod
    def _revoke_all_user_tokens(user_id: int):
        db.session.execute(
            update(AuthToken)
            .where(
                AuthToken.user_id == user_id,
                AuthToken.revoked.is_(False),
                AuthToken.deleted_at.is_(None),
            )
            .values(revoked=True, deleted_at=datetime.now(timezone.utc))
        )

    @staticmethod
    def register(data: dict):
        email = data.get("email")
        phone = data.get("phone")
        password = data["password"]

        if email and UserService.get_by_email(email):
            raise ConflictError("User with this email already exists.")
        if phone and UserService.get_by_phone(phone):
            raise ConflictError("User with this phone already exists.")

        password_hash, password_salt = hash_password(password)
        user = User(
            email=email,
            phone=phone,
            password_hash=password_hash,
            password_salt=password_salt,
        )
        db.session.add(user)

        try:
            db.session.flush()
            tokens = AuthService._issue_token_pair(user.id)
        except IntegrityError as error:
            db.session.rollback()
            raise ConflictError("User conflicts with existing data.") from error

        return user, tokens

    @staticmethod
    def login(data: dict):
        user = UserService.get_by_contact(email=data.get("email"), phone=data.get("phone"))
        if user is None or not user.password_hash:
            raise UnauthorizedError("Invalid credentials.")

        if not verify_password(data["password"], user.password_hash):
            raise UnauthorizedError("Invalid credentials.")

        tokens = AuthService._issue_token_pair(user.id)
        return user, tokens

    @staticmethod
    def refresh(refresh_token: str | None):
        if not refresh_token:
            raise UnauthorizedError("Refresh token is missing.")

        try:
            payload = decode_refresh_token(refresh_token)
        except jwt.ExpiredSignatureError as exc:
            raise UnauthorizedError("Refresh token expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise UnauthorizedError("Refresh token is invalid.") from exc

        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid refresh token type.")

        stored_refresh = AuthService.get_active_token_by_hash(hash_token(refresh_token), token_type="refresh")
        if stored_refresh is None:
            raise UnauthorizedError("Refresh token was revoked or not found.")

        user = UserService.get_active_user_by_id(int(payload["sub"]))
        if user is None:
            raise UnauthorizedError("User for refresh token was not found.")

        AuthService._revoke_token_record(stored_refresh)
        db.session.commit()
        tokens = AuthService._issue_token_pair(user.id)
        return user, tokens

    @staticmethod
    def oauth_login(user: User):
        tokens = AuthService._issue_token_pair(user.id)
        return user, tokens

    @staticmethod
    def logout_current_session(access_token: str | None, refresh_token: str | None):
        AuthService._revoke_raw_token(access_token, "access")
        AuthService._revoke_raw_token(refresh_token, "refresh")
        db.session.commit()

    @staticmethod
    def logout_all_sessions(user_id: int):
        AuthService._revoke_all_user_tokens(user_id)
        db.session.commit()

    @staticmethod
    def forgot_password(email: str):
        user = UserService.get_by_email(email)
        if user is None:
            return None

        raw_token = secrets.token_urlsafe(48)
        token_hash = hash_token(raw_token)

        reset_token = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )

        db.session.add(reset_token)
        db.session.commit()
        return raw_token

    @staticmethod
    def reset_password(reset_token: str, new_password: str):
        token_hash = hash_token(reset_token)
        token = db.session.scalar(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == token_hash,
                PasswordResetToken.used.is_(False),
                PasswordResetToken.deleted_at.is_(None),
            )
        )

        if token is None or token.expires_at < datetime.now(timezone.utc):
            raise UnauthorizedError("Invalid or expired reset token.")

        user = token.user
        if user is None or user.deleted_at is not None:
            raise UnauthorizedError("User for reset token was not found.")

        password_hash, password_salt = hash_password(new_password)
        user.password_hash = password_hash
        user.password_salt = password_salt
        token.mark_used()

        AuthService._revoke_all_user_tokens(user.id)
        db.session.commit()
        return user
