"""Tests verifying production security validation, migration/seeding guards, and FTS pre-filtering."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.services.seed_service import seed_database


def test_production_config_fails_safely_on_missing_secrets_or_insecure_flags():
    # Missing JWT_SECRET_KEY in production
    with pytest.raises(ValidationError):
        Settings(
            APP_ENV="production",
            DATABASE_URL="postgresql://user:pass@localhost:5432/resolvex",
            CORS_ORIGINS="https://app.example.com",
            JWT_SECRET_KEY="",
        )

    # DEBUG=true forbidden in production
    with pytest.raises(ValidationError):
        Settings(
            APP_ENV="production",
            DEBUG=True,
            DATABASE_URL="postgresql://user:pass@localhost:5432/resolvex",
            CORS_ORIGINS="https://app.example.com",
            JWT_SECRET_KEY="x" * 40,
        )

    # SEED_DEMO_DATA=true forbidden in production
    with pytest.raises(ValidationError):
        Settings(
            APP_ENV="production",
            SEED_DEMO_DATA=True,
            DATABASE_URL="postgresql://user:pass@localhost:5432/resolvex",
            CORS_ORIGINS="https://app.example.com",
            JWT_SECRET_KEY="x" * 40,
        )

    # SQLite forbidden in production
    with pytest.raises(ValidationError):
        Settings(
            APP_ENV="production",
            DATABASE_URL="sqlite:///./resolvex.db",
            CORS_ORIGINS="https://app.example.com",
            JWT_SECRET_KEY="x" * 40,
        )

    # Wildcard CORS forbidden in production
    with pytest.raises(ValidationError):
        Settings(
            APP_ENV="production",
            DATABASE_URL="postgresql://user:pass@localhost:5432/resolvex",
            CORS_ORIGINS="*",
            JWT_SECRET_KEY="x" * 40,
        )

    # Valid production config normalizes postgres:// to postgresql+psycopg://
    prod = Settings(
        APP_ENV="production",
        DATABASE_URL="postgres://user:pass@db.internal:5432/resolvex",
        CORS_ORIGINS="https://resolvex.example.com",
        JWT_SECRET_KEY="a-very-strong-random-production-jwt-secret-key-64chars",
    )
    assert prod.sqlalchemy_database_url == "postgresql+psycopg://user:pass@db.internal:5432/resolvex"


def test_seed_database_refuses_to_run_in_production(monkeypatch):
    from app.core import config as cfg_mod

    prod_settings = Settings(
        APP_ENV="production",
        DATABASE_URL="postgresql://user:pass@db.internal:5432/resolvex",
        CORS_ORIGINS="https://resolvex.example.com",
        JWT_SECRET_KEY="a-very-strong-random-production-jwt-secret-key-64chars",
    )
    monkeypatch.setattr("app.services.seed_service.get_settings", lambda: prod_settings)
    with pytest.raises(RuntimeError, match="forbidden when APP_ENV=production"):
        seed_database(None)  # type: ignore[arg-type]
    cfg_mod.get_settings.cache_clear()
