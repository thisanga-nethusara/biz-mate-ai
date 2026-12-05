"""Shared Pydantic schemas for errors and authenticated identity."""

from typing import Any
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Consistent error payload returned by all backend endpoints."""

    status_code: int
    code: str
    detail: str
    errors: list[dict[str, Any]] | None = None


class AuthenticatedUser(BaseModel):
    """Verified Supabase user extracted from the request JWT."""

    id: str
    email: str = ""
    role: str = "authenticated"
