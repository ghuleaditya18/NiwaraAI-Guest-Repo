"""PostgreSQL SQLAlchemy engine, session management, and health checks."""

from collections.abc import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


class DatabaseConnectionError(RuntimeError):
    """Raised when the database is misconfigured or unreachable."""


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine for the provided database URL."""
    if not database_url or not database_url.strip():
        raise DatabaseConnectionError(
            "DATABASE_URL is not configured. Set it in backend/.env."
        )
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def get_engine() -> Engine:
    """Return the lazily initialized application database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = build_engine(settings.database_url)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the lazily initialized SQLAlchemy session factory."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
        )
    return _session_factory


def reset_db_state() -> None:
    """Reset cached engine and session factory (used in tests)."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped database session."""
    try:
        session_factory = get_session_factory()
        db = session_factory()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Unable to initialize database session.") from exc

    try:
        yield db
    finally:
        db.close()


def check_database_health(db: Session) -> bool:
    """Run a lightweight connectivity check against PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Database connectivity check failed.") from exc
