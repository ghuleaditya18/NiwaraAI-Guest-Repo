"""Health check endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import check_database_health, get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Check FastAPI service and PostgreSQL database connectivity."""
    check_database_health(db)
    return {
        "status": "ok",
        "database": "connected",
    }
