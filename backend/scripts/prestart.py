"""Pre-start script: runs explicit Alembic migrations and seeds reference metadata."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.core.database import SessionLocal, engine
from app.services.seed_service import seed_reference_data

INITIAL_REVISION = "fa20c8ad23a0"


def run_migrations() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_root / "alembic"))

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    # If upgrading an existing database created before Alembic tracking was enabled,
    # stamp the baseline revision once before applying newer migrations.
    if "issues" in tables and "alembic_version" not in tables:
        command.stamp(alembic_cfg, INITIAL_REVISION)

    command.upgrade(alembic_cfg, "head")

    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()


if __name__ == "__main__":
    run_migrations()
