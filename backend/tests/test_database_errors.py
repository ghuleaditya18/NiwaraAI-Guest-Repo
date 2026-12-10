"""Tests for database configuration and SQLAlchemy error handling."""

from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.database import DatabaseConnectionError, build_engine, get_db
from app.main import create_app


def test_empty_database_url_raises_connection_error() -> None:
    """Empty DATABASE_URL must raise a clear DatabaseConnectionError."""
    with pytest.raises(DatabaseConnectionError):
        build_engine("")


def test_health_endpoint_returns_503_on_database_error() -> None:
    """Health endpoint returns HTTP 503 when database execution fails."""
    app = create_app()

    class BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    def override_broken_db() -> Generator[BrokenSession, None, None]:
        yield BrokenSession()

    app.dependency_overrides[get_db] = override_broken_db
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    app.dependency_overrides.clear()

    assert response.status_code == 503
    body = response.json()
    assert body["error_code"] == "DATABASE_UNAVAILABLE"


def test_knowledge_endpoint_returns_503_on_database_error() -> None:
    """Knowledge endpoint handles SQLAlchemy errors cleanly with HTTP 503."""
    app = create_app()

    class BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT", {}, Exception("database offline"))

    def override_broken_db() -> Generator[BrokenSession, None, None]:
        yield BrokenSession()

    app.dependency_overrides[get_db] = override_broken_db
    with TestClient(app) as client:
        response = client.get("/api/v1/knowledge")
    app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json()["error_code"] == "DATABASE_UNAVAILABLE"
