"""Command line tools. Run from the backend folder:

    python -m app.cli create-platform-admin --name "Alex Admin" --email admin@yourcompany.com

The password is read at runtime from the PLATFORM_ADMIN_PASSWORD environment variable or, if that
is not set, typed in a hidden prompt. It is never stored anywhere except as a bcrypt hash, and no
credentials are hardcoded in this project. This is the ONLY way to create a platform admin."""

import argparse
import getpass
import os
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.core.enums import Role
from app.core.security import hash_password, password_problem
from app.database.connection import SessionLocal
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService


def create_platform_admin(name: str, email: str, password: str, db_session=None) -> User:
    try:
        clean_email = str(TypeAdapter(EmailStr).validate_python(email)).lower()
    except ValidationError:
        raise SystemExit("That is not a valid email address.") from None
    if len(name.strip()) < 2:
        raise SystemExit("Name must have at least 2 characters.")
    problem = password_problem(password)
    if problem:
        raise SystemExit(problem)

    db = db_session or SessionLocal()
    try:
        users = UserRepository(db)
        if users.get_by_email(clean_email):
            raise SystemExit("An account with this email already exists.")
        admin = users.add(
            User(
                name=name.strip(),
                email=clean_email,
                password_hash=hash_password(password),
                role=Role.PLATFORM_ADMIN.value,
                organization_id=None,
            )
        )
        AuditService(db).record(
            action="platform_admin.created",
            actor_id=None,  # created from the server's command line, not through the API
            target_type="user",
            target_id=admin.id,
            details={"email": clean_email},
        )
        db.commit()
        return admin
    finally:
        if db_session is None:
            db.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("create-platform-admin", help="Create a platform admin account")
    cmd.add_argument("--name", required=True)
    cmd.add_argument("--email", required=True)
    args = parser.parse_args(argv)

    if args.command == "create-platform-admin":
        password = os.environ.get("PLATFORM_ADMIN_PASSWORD") or getpass.getpass("Password for the new admin: ")
        if not os.environ.get("PLATFORM_ADMIN_PASSWORD") and getpass.getpass("Repeat password: ") != password:
            print("The passwords do not match.", file=sys.stderr)
            return 1
        admin = create_platform_admin(args.name, args.email, password)
        print(f"Platform admin created: {admin.email} (id {admin.id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
