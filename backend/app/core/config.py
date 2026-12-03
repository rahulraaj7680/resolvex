"""Application configuration with strict production safety validation."""

from functools import lru_cache
import logging
import secrets
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

_FORBIDDEN_SECRETS = {
    "",
    "changeme",
    "secret",
    "change-this-to-a-secure-random-secret-in-production-32chars",
    "resolvex-dev-secret-key-change-in-production-32bytes",
}

_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(48)


class Settings(BaseSettings):
    APP_NAME: str = "ResolveX"
    APP_ENV: Literal["development", "test", "staging", "production"] = "development"
    DEBUG: bool = False

    DATABASE_URL: str = "sqlite:///./resolvex.db"

    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    REDIS_URL: str = "redis://localhost:6379/0"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Storage: 'local' for development, 's3' for Railway Buckets / S3 / R2 in production
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024
    S3_ENDPOINT_URL: str = ""
    S3_BUCKET_NAME: str = ""
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: str = ""
    S3_REGION: str = "auto"

    # Development-only demo seeding (strictly forbidden in production)
    SEED_DEMO_DATA: bool = False
    DEMO_USER_PASSWORD: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def _validate_security_posture(self) -> "Settings":
        is_prod = self.APP_ENV == "production"

        if is_prod:
            if self.DEBUG:
                raise ValueError("DEBUG must be false when APP_ENV=production.")
            if self.SEED_DEMO_DATA:
                raise ValueError("SEED_DEMO_DATA must be false when APP_ENV=production.")
            if not self.JWT_SECRET_KEY or self.JWT_SECRET_KEY in _FORBIDDEN_SECRETS or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a random secret of at least 32 characters in production."
                )
            if self.sqlalchemy_database_url.startswith("sqlite"):
                raise ValueError("SQLite is not permitted in production; configure a PostgreSQL DATABASE_URL.")
            origins = self.cors_origin_list
            if not origins or "*" in origins:
                raise ValueError("CORS_ORIGINS must specify explicit origins (no '*') in production.")
            if self.STORAGE_BACKEND == "s3" and not (
                self.S3_BUCKET_NAME and self.S3_ACCESS_KEY_ID and self.S3_SECRET_ACCESS_KEY
            ):
                raise ValueError("S3_BUCKET_NAME, S3_ACCESS_KEY_ID, and S3_SECRET_ACCESS_KEY are required when STORAGE_BACKEND=s3.")
        else:
            if not self.JWT_SECRET_KEY:
                logger.warning("JWT_SECRET_KEY not set; using ephemeral per-process development secret.")
                self.JWT_SECRET_KEY = _EPHEMERAL_DEV_SECRET

        return self

    @property
    def sqlalchemy_database_url(self) -> str:
        """Normalize Render/Railway postgres:// or postgresql:// URLs to psycopg v3."""
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://") and "+" not in url.split("://", 1)[0]:
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
