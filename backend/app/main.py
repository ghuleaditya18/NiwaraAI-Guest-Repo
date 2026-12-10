"""FastAPI application entry point for NiwaraAI Guest Interface."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import assistant, health, hotel, knowledge, service_requests
from app.core.config import get_settings
from app.core.database import DatabaseConnectionError


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Phase 1 backend API and PostgreSQL integration for NiwaraAI Guest Interface.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(DatabaseConnectionError)
    async def database_connection_error_handler(
        _request: Request, exc: DatabaseConnectionError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": str(exc),
                "error_code": "DATABASE_UNAVAILABLE",
            },
        )

    @application.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(
        _request: Request, _exc: SQLAlchemyError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "A database error occurred while processing the request.",
                "error_code": "DATABASE_ERROR",
            },
        )

    api_prefix = "/api/v1"
    application.include_router(health.router, prefix=api_prefix)
    application.include_router(hotel.router, prefix=api_prefix)
    application.include_router(knowledge.router, prefix=api_prefix)
    application.include_router(assistant.router, prefix=api_prefix)
    application.include_router(service_requests.router, prefix=api_prefix)

    return application


app = create_app()
