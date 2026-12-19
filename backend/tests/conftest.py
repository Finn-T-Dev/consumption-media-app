"""Shared pytest fixtures.

Tests run against a separate Postgres database (`<your db name>_test`) so they never
touch real data. Each test runs inside a transaction that is rolled back afterwards,
so tests can't affect each other even when the code under test calls commit().
"""

import os
from collections.abc import Iterator

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# Fixed settings for tests, set before the app reads its config. Overrides backend/.env.
os.environ["JWT_SECRET"] = "test-only-secret-that-is-long-enough"
os.environ["COOKIE_SECURE"] = "true"
os.environ["RAWG_API_KEY"] = "test-rawg-key"  # so a test can never use the real quota
os.environ["TMDB_API_KEY"] = "test-tmdb-key"

from app.config import get_settings
from app.db import Base, get_db
from app.main import app  # also registers every model on Base.metadata


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = make_url(get_settings().database_url)
    test_db = f"{url.database}_test"

    # Create the test database on first run (needs a connection to the server's
    # default 'postgres' database, in autocommit mode).
    admin_dsn = url.set(drivername="postgresql", database="postgres").render_as_string(
        hide_password=False
    )
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (test_db,)).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(test_db)))

    test_engine = create_engine(url.set(database=test_db))
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    with engine.connect() as connection:
        transaction = connection.begin()
        # "create_savepoint": session.commit() only releases a savepoint, so the
        # outer transaction can still be rolled back at the end of the test.
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db_session
    # https, because the session cookie is Secure and wouldn't be sent back over http.
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()
