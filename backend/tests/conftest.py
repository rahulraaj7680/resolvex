"""Pytest fixtures providing an isolated test database and FastAPI TestClient."""

import os
from pathlib import Path
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["SEED_DEMO_DATA"] = "false"

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed_service import seed_database  # noqa: E402


@pytest.fixture()
def test_app(tmp_path: Path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_database(db)
    db.close()

    def _override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db

    # Isolate file uploads in tmp_path
    from app.core.config import get_settings
    settings = get_settings()
    orig_upload_dir = settings.UPLOAD_DIR
    settings.UPLOAD_DIR = str(tmp_path / "uploads")

    with TestClient(app) as client:
        yield client

    settings.UPLOAD_DIR = orig_upload_dir
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def login_headers(client: TestClient, email: str, password: str = "ResolveX@2026") -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
