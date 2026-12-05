"""Pydantic schema for backend health check responses."""

from datetime import datetime
from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check payload shared between FastAPI backend and Next.js frontend."""

    status: str
    service: str
    environment: str
    timestamp: datetime
    supabase_configured: bool
