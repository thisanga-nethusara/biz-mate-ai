"""BizMate AI FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.ai_capture import router as ai_capture_router
from app.api.assistant import router as assistant_router
from app.api.auth import router as auth_router
from app.api.businesses import router as businesses_router
from app.api.dashboard import router as dashboard_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.transactions import router as transactions_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.4.0",
        description="Backend API for BizMate AI — Sri Lankan small business financial assistant.",
    )

    register_exception_handlers(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(businesses_router)
    app.include_router(transactions_router)
    app.include_router(dashboard_router)
    app.include_router(ai_capture_router)
    app.include_router(documents_router)
    app.include_router(assistant_router)

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {"service": settings.app_name, "docs": "/docs", "health": "/health"}

    return app


app = create_app()
