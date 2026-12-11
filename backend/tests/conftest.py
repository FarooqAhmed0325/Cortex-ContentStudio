"""Shared test setup.

Tests run against an in-memory SQLite database and a fake LLM, so they need
neither PostgreSQL nor a Groq API key. Environment variables are set BEFORE the
app is imported so the real .env file is never used by the tests."""

import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["GROQ_API_KEY"] = ""
os.environ["ALLOW_REGISTRATION"] = "true"
os.environ["SMTP_HOST"] = ""
os.environ["FRONTEND_URL"] = "http://testserver"
os.environ["INVITATION_EXPIRE_HOURS"] = "168"
os.environ["EXPORT_DIR"] = tempfile.mkdtemp(prefix="cortex-test-exports-")

from typing import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401
from app.database.base import Base  # noqa: E402
from app.database.connection import get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.llm_adapter import get_llm_adapter  # noqa: E402
from app.services.template_service import sync_templates_from_files  # noqa: E402
from app.services.email_service import get_email_provider  # noqa: E402
from tests.fakes import CapturingEmailProvider, FakeLLMAdapter  # noqa: E402


@pytest.fixture()
def session_factory() -> Iterator[sessionmaker]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared in-memory database for all threads
    )

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_connection, _record):  # enforce foreign keys like PostgreSQL does
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as seed_session:
        sync_templates_from_files(seed_session)
    yield factory
    engine.dispose()


@pytest.fixture()
def db(session_factory) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture()
def fake_llm() -> FakeLLMAdapter:
    return FakeLLMAdapter()


@pytest.fixture()
def emails() -> CapturingEmailProvider:
    return CapturingEmailProvider()


@pytest.fixture()
def client(session_factory, fake_llm, emails) -> Iterator[TestClient]:
    app = create_app()

    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_llm_adapter] = lambda: fake_llm
    app.dependency_overrides[get_email_provider] = lambda: emails
    # Not used as a context manager on purpose: startup would touch the real engine.
    yield TestClient(app)
    app.dependency_overrides.clear()
