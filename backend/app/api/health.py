"""Health check API endpoint."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Backend health check")
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return backend service availability and environment readiness."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
        supabase_configured=settings.supabase_configured,
    )
