from fastapi import APIRouter

from app.core.config import get_settings
from app.core.database import check_db_connection

router = APIRouter(tags=["System"])


@router.get("/")
def root():
    return {
        "app": "InterviewGPT API",
        "message": "Backend is running. Open http://localhost:5173 for the InterviewGPT web app, or /docs for API documentation.",
        "health": "/health",
        "docs": "/docs",
    }


@router.get("/health")
def health_check():
    settings = get_settings()
    db_ok = check_db_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database_connected": db_ok,
        "ai_provider": settings.AI_PROVIDER,
    }
