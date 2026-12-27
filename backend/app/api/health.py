from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.app.database.connection import get_db, primary_engine
from backend.app.core.config import settings
from backend.app.services.llm_service import LLMService

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint verifying system, database, and LLM provider configuration."""
    db_connected = False
    db_type = "unknown"
    try:
        url_str = str(primary_engine.url).lower()
        if "sqlite" in url_str:
            db_type = "SQLite"
            db.execute(text("SELECT 1")).scalar()
        else:
            db_type = "PostgreSQL"
            db.execute(text("SELECT 1")).scalar()
        db_connected = True
    except Exception as e:
        db_connected = False
        db_type = f"Error: {str(e)[:50]}"

    llm_status = LLMService().check_health()

    overall_status = "healthy" if (db_connected and llm_status["llm_operational"]) else "degraded"

    return {
        "status": overall_status,
        "database": "connected" if db_connected else "disconnected",
        "database_type": db_type,
        "llm_provider": llm_status["llm_provider"],
        "llm_mode": llm_status["llm_mode"],
        "llm_model": llm_status["llm_model"],
        "llm_operational": llm_status["llm_operational"],
        "llm_error": llm_status["llm_error"],
        "groq_configured": llm_status["groq_configured"],
        "openai_configured": llm_status["openai_configured"],
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }
