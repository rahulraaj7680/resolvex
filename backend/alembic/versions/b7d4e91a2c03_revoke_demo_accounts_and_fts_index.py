"""Revoke publicly exposed demo accounts and add PostgreSQL FTS index for duplicate search.

Revision ID: b7d4e91a2c03
Revises: fa20c8ad23a0
Create Date: 2026-12-03 22:55:00
"""

import secrets
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.core.security import hash_password

revision: str = "b7d4e91a2c03"
down_revision: Union[str, None] = "fa20c8ad23a0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EXPOSED_DEMO_EMAILS = (
    "admin@resolvex.edu",
    "student@resolvex.edu",
    "faculty@resolvex.edu",
    "electrician@resolvex.edu",
    "plumber@resolvex.edu",
    "itsupport@resolvex.edu",
)


def upgrade() -> None:
    bind = op.get_bind()

    # Rotate & disable any pre-seeded demo accounts so leaked passwords cannot authenticate.
    users_tbl = sa.table(
        "users",
        sa.column("email", sa.String),
        sa.column("hashed_password", sa.String),
        sa.column("is_active", sa.Boolean),
    )
    rotated_hash = hash_password(secrets.token_urlsafe(32))
    op.execute(
        users_tbl.update()
        .where(users_tbl.c.email.in_(EXPOSED_DEMO_EMAILS))
        .values(hashed_password=rotated_hash, is_active=False)
    )

    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_issues_fts ON issues "
            "USING GIN (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '')))"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_issues_fts")
