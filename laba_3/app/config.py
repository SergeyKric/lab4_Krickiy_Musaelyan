import os
from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()


def _parse_duration_minutes(value: str | None, default: int) -> int:
    if not value:
        return default
    normalized = value.strip().lower()
    if normalized.endswith("m"):
        return int(normalized[:-1])
    return int(normalized)


def _parse_duration_days(value: str | None, default: int) -> int:
    if not value:
        return default
    normalized = value.strip().lower()
    if normalized.endswith("d"):
        return int(normalized[:-1])
    return int(normalized)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    APP_ENV = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "production"))
    FLASK_ENV = os.getenv("FLASK_ENV", "production")
    SWAGGER_ENABLED = os.getenv("SWAGGER_ENABLED", "false").lower() == "true"
    SQLALCHEMY_DATABASE_URI = URL.create(
        "postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        database=os.getenv("DB_NAME"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = os.getenv("FLASK_ENV") == "development"

    JWT_ACCESS_SECRET = os.getenv("JWT_ACCESS_SECRET")
    JWT_REFRESH_SECRET = os.getenv("JWT_REFRESH_SECRET")
    JWT_ACCESS_EXPIRATION_MINUTES = _parse_duration_minutes(os.getenv("JWT_ACCESS_EXPIRATION", os.getenv("JWT_ACCESS_EXPIRATION_MINUTES")), 15)
    JWT_REFRESH_EXPIRATION_DAYS = _parse_duration_days(os.getenv("JWT_REFRESH_EXPIRATION", os.getenv("JWT_REFRESH_EXPIRATION_DAYS")), 7)
    JWT_COOKIE_SECURE = os.getenv("JWT_COOKIE_SECURE", "false").lower() == "true"
    JWT_COOKIE_SAMESITE = os.getenv("JWT_COOKIE_SAMESITE", "Lax")

    YANDEX_CLIENT_ID = os.getenv("CLIENT_ID", os.getenv("YANDEX_CLIENT_ID"))
    YANDEX_CLIENT_SECRET = os.getenv("CLIENT_SECRET", os.getenv("YANDEX_CLIENT_SECRET"))
    YANDEX_CALLBACK_URL = os.getenv("CALLBACK_URL", os.getenv("YANDEX_CALLBACK_URL"))
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
