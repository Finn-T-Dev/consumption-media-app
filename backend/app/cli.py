"""Admin command-line tool for invite-only account management.

Usage (from /backend, virtualenv active):
    python -m app.cli create-user --username alice --email alice@example.com [--admin]
    python -m app.cli list-users
    python -m app.cli reset-password alice
    python -m app.cli deactivate-user alice

There is deliberately no HTTP sign-up endpoint: creating an account requires
shell + database access.
"""

import argparse
import sys
from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.login_limit import clear_attempts
from app.models import User
from app.security import generate_temporary_password, hash_password, normalise_identifier


class CliError(Exception):
    """A user-facing error (bad input, missing user...)."""


def _get_user(session: Session, username: str) -> User:
    user = session.scalar(select(User).where(User.username == normalise_identifier(username)))
    if user is None:
        raise CliError(f"No user named '{username}'.")
    return user


def create_user(session: Session, username: str, email: str, is_admin: bool) -> str:
    """Create an account and return its one-time temporary password."""
    username, email = normalise_identifier(username), normalise_identifier(email)
    if not username or not email or "@" not in email:
        raise CliError("A username and a valid email are required.")
    existing = session.scalar(
        select(User).where(or_(User.username == username, User.email == email))
    )
    if existing is not None:
        raise CliError("That username or email is already in use.")

    temp_password = generate_temporary_password()
    session.add(
        User(
            username=username,
            email=email,
            password_hash=hash_password(temp_password),
            is_admin=is_admin,
            must_change_password=True,
        )
    )
    session.commit()
    return temp_password


def reset_password(session: Session, username: str) -> str:
    """Give the user a new temporary password they must change on next login."""
    user = _get_user(session, username)
    temp_password = generate_temporary_password()
    user.password_hash = hash_password(temp_password)
    user.must_change_password = True
    clear_attempts(session, user.username)  # they may have locked themselves out
    session.commit()
    return temp_password


def deactivate_user(session: Session, username: str) -> None:
    """Block login but keep the user's reviews."""
    user = _get_user(session, username)
    user.is_active = False
    session.commit()


def list_users(session: Session) -> list[User]:
    return list(session.scalars(select(User).order_by(User.id)))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create-user", help="Create a new account")
    create.add_argument("--username", required=True)
    create.add_argument("--email", required=True)
    create.add_argument("--admin", action="store_true", help="Grant admin rights")

    sub.add_parser("list-users", help="List all accounts")

    reset = sub.add_parser("reset-password", help="Issue a new temporary password")
    reset.add_argument("username")

    deactivate = sub.add_parser("deactivate-user", help="Disable an account (reviews kept)")
    deactivate.add_argument("username")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    from app.db import SessionLocal  # imported here so --help works without a database

    try:
        with SessionLocal() as session:
            if args.command == "create-user":
                pw = create_user(session, args.username, args.email, args.admin)
                print(f"Created user '{normalise_identifier(args.username)}'.")
                print(f"Temporary password (shown once, must be changed on first login): {pw}")
            elif args.command == "reset-password":
                pw = reset_password(session, args.username)
                print(f"New temporary password for '{normalise_identifier(args.username)}': {pw}")
            elif args.command == "deactivate-user":
                deactivate_user(session, args.username)
                print(f"Deactivated '{normalise_identifier(args.username)}'.")
            elif args.command == "list-users":
                for u in list_users(session):
                    flags = [
                        f
                        for f, on in (
                            ("admin", u.is_admin),
                            ("inactive", not u.is_active),
                            ("must-change-pw", u.must_change_password),
                        )
                        if on
                    ]
                    print(f"{u.id:>4}  {u.username:<20} {u.email:<30} {', '.join(flags)}")
    except CliError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
