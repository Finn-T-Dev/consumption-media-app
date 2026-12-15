import pytest
from sqlalchemy.orm import Session

from app.cli import (
    CliError,
    build_parser,
    create_user,
    deactivate_user,
    list_users,
    reset_password,
)
from app.security import verify_password


def test_create_user_stores_hash_and_forces_password_change(db_session: Session) -> None:
    temp = create_user(db_session, "  Alice ", "Alice@Example.com", is_admin=False)

    [user] = list_users(db_session)
    assert user.username == "alice"
    assert user.email == "alice@example.com"
    assert user.password_hash != temp
    assert verify_password(temp, user.password_hash)
    assert user.must_change_password
    assert user.is_active
    assert not user.is_admin


def test_create_admin(db_session: Session) -> None:
    create_user(db_session, "root", "root@example.com", is_admin=True)
    assert list_users(db_session)[0].is_admin


def test_duplicate_username_or_email_rejected(db_session: Session) -> None:
    create_user(db_session, "alice", "alice@example.com", is_admin=False)
    with pytest.raises(CliError):
        create_user(db_session, "ALICE", "other@example.com", is_admin=False)
    with pytest.raises(CliError):
        create_user(db_session, "bob", "alice@example.com", is_admin=False)


def test_invalid_email_rejected(db_session: Session) -> None:
    with pytest.raises(CliError):
        create_user(db_session, "alice", "not-an-email", is_admin=False)


def test_reset_password_issues_new_temp_password(db_session: Session) -> None:
    old = create_user(db_session, "alice", "alice@example.com", is_admin=False)
    user = list_users(db_session)[0]
    user.must_change_password = False
    db_session.commit()

    new = reset_password(db_session, "alice")
    assert new != old
    assert verify_password(new, user.password_hash)
    assert not verify_password(old, user.password_hash)
    assert user.must_change_password


def test_deactivate_user(db_session: Session) -> None:
    create_user(db_session, "alice", "alice@example.com", is_admin=False)
    deactivate_user(db_session, "alice")
    assert not list_users(db_session)[0].is_active


def test_unknown_user_errors(db_session: Session) -> None:
    with pytest.raises(CliError):
        reset_password(db_session, "nobody")


def test_parser_requires_username_and_email() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["create-user", "--username", "alice"])
