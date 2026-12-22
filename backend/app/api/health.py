from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db, primary_engine, readonly_engine
from backend.app.core.config import settings
from backend.app.core.logging import logger

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(response: Response, db: Session = Depends(get_db)):
    """Readiness probe verifying primary and read-only DB connectivity."""
    primary_ok = False
    readonly_ok = False
    db_type = "SQLite" if "sqlite" in str(primary_engine.url).lower() else "PostgreSQL"

    try:
        db.execute(text("SELECT 1")).scalar()
        primary_ok = True
    except Exception as e:
        logger.error(f"Primary DB health check failed: {e}")

    try:
        with readonly_engine.connect() as conn:
            conn.execute(text("SELECT 1")).scalar()
        readonly_ok = True
    except Exception as e:
        logger.error(f"Read-only DB health check failed: {e}")

    all_ok = primary_ok and readonly_ok
    if not all_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "healthy" if all_ok else "unhealthy",
        "database": "connected" if primary_ok else "disconnected",
        "readonly_database": "connected" if readonly_ok else "disconnected",
        "database_type": db_type,
        "openai_configured": bool(settings.OPENAI_API_KEY and not settings.is_mock_llm),
        "llm_mode": "mock" if settings.is_mock_llm else "live",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/live")
def liveness_check():
    """Lightweight liveness probe."""
    return {"status": "alive", "version": settings.VERSION}
