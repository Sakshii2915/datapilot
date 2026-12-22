import os
import re
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from backend.app.core.config import settings


def redact_db_url(url: str) -> str:
    return re.sub(r"://[^/@]+@", "://***:***@", url or "")


def _normalize_sqlite_readonly_url(url: str) -> tuple[str, bool]:
    """Converts SQLite file URLs into URI read-only mode when possible."""
    if url in ("sqlite://", "sqlite:///:memory:"):
        return url, False
    if "mode=ro" in url:
        return url, True
    if url.startswith("sqlite:///file:"):
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}mode=ro", True
    if url.startswith("sqlite:///"):
        raw_path = url[len("sqlite:///"):].split("?")[0]
        if raw_path and raw_path != ":memory:":
            abs_path = os.path.abspath(raw_path).replace("\\", "/")
            return f"sqlite:///file:{abs_path}?mode=ro&uri=true", True
    return url, False


def create_db_engine(url: str, is_readonly: bool = False):
    """
    Creates a SQLAlchemy engine for PostgreSQL or SQLite with safe read-only handling.
    """
    is_sqlite = "sqlite" in url.lower()
    connect_args = {}

    if is_sqlite:
        connect_args["check_same_thread"] = False
        use_uri = False
        if is_readonly:
            url, use_uri = _normalize_sqlite_readonly_url(url)
            if use_uri:
                connect_args["uri"] = True
        engine = create_engine(url, connect_args=connect_args)

        if is_readonly:
            @event.listens_for(engine, "connect")
            def _enforce_sqlite_ro(dbapi_conn, _conn_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA query_only = ON")
                cursor.close()

        return engine

    # PostgreSQL configuration with bounded pooling (suitable for managed Postgres limits)
    return create_engine(
        url,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_pre_ping=True,
        pool_recycle=3600,
        connect_args={"connect_timeout": 5},
    )


# Primary Engine (Read-Write for History and Schema Management)
primary_engine = create_db_engine(settings.DATABASE_URL, is_readonly=False)

# Read-Only Engine (Dedicated for LLM Query Execution)
readonly_engine = create_db_engine(settings.effective_readonly_db_url, is_readonly=True)

# Session factory for primary database
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=primary_engine)


def get_db():
    """FastAPI Dependency for database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
