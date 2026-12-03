"""Administrative CLI for provisioning privileged accounts and reference data safely."""

import argparse
import getpass
import os
import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.domain import User, UserRole
from app.services.seed_service import seed_reference_data


def create_privileged_user(email: str, full_name: str, role: UserRole, password: str, specialty: str | None) -> None:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters.")
    db = SessionLocal()
    try:
        seed_reference_data(db)
        normalized = email.lower().strip()
        existing = db.scalar(select(User).where(User.email == normalized))
        if existing:
            existing.hashed_password = hash_password(password)
            existing.role = role
            existing.full_name = full_name.strip()
            existing.is_active = True
            if specialty:
                existing.specialty = specialty
            action = "Updated"
        else:
            db.add(
                User(
                    email=normalized,
                    full_name=full_name.strip(),
                    hashed_password=hash_password(password),
                    role=role,
                    specialty=specialty,
                    is_active=True,
                )
            )
            action = "Created"
        db.commit()
        print(f"{action} {role.value} account for {normalized}")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="ResolveX administrative CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    create_cmd = sub.add_parser("create-user", help="Create or rotate an admin/staff account")
    create_cmd.add_argument("--email", required=True)
    create_cmd.add_argument("--name", required=True)
    create_cmd.add_argument("--role", choices=["admin", "staff"], default="admin")
    create_cmd.add_argument("--specialty", default=None)

    sub.add_parser("seed-reference", help="Seed campus departments, locations, and categories")

    args = parser.parse_args()
    if args.command == "seed-reference":
        db = SessionLocal()
        try:
            seed_reference_data(db)
            print("Campus reference data ensured.")
        finally:
            db.close()
        return

    if args.command == "create-user":
        pw = os.environ.get("RESOLVEX_USER_PASSWORD") or getpass.getpass("Password (min 12 chars): ")
        create_privileged_user(args.email, args.name, UserRole(args.role), pw, args.specialty)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
