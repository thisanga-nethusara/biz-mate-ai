"""Supabase JWT verification and business ownership authorization."""

from functools import lru_cache
from typing import Any
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from jwt import InvalidTokenError, PyJWKClient

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.business import BusinessResponse
from app.schemas.common import AuthenticatedUser

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def verify_supabase_jwt(token: str, settings: Settings) -> AuthenticatedUser:
    """Verify a Supabase Auth access token using HS256 secret or project JWKS."""
    try:
        header = jwt.get_unverified_header(token)
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid authentication token header.") from exc

    alg = header.get("alg")
    if alg not in ("HS256", "RS256", "ES256"):
        raise UnauthorizedError("Unsupported token signing algorithm.")

    try:
        if alg == "HS256":
            if not settings.supabase_jwt_secret:
                raise UnauthorizedError(
                    "Backend SUPABASE_JWT_SECRET is not configured."
                )
            payload: dict[str, Any] = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
        else:
            if not settings.supabase_url:
                raise UnauthorizedError(
                    "Backend SUPABASE_URL is not configured for JWKS verification."
                )
            jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
            signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                audience="authenticated",
            )
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id.strip():
        raise UnauthorizedError("Token missing subject claim.")

    email = payload.get("email")
    role = payload.get("role")
    return AuthenticatedUser(
        id=user_id,
        email=email if isinstance(email, str) else "",
        role=role if isinstance(role, str) else "authenticated",
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """FastAPI dependency that authenticates the caller via Bearer JWT."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing Bearer authentication token.")
    return verify_supabase_jwt(credentials.credentials, settings)


async def require_business_owner(
    business_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> BusinessResponse:
    """
    Verify that the requested business exists and belongs to the authenticated user.
    Prevents trusting client-supplied business IDs across accounts.
    """
    rows = await supabase.select(
        "businesses",
        params={"id": f"eq.{business_id}", "select": "*", "limit": "1"},
    )
    if not rows:
        raise NotFoundError("Business not found.")

    business = BusinessResponse.model_validate(rows[0])
    if business.owner_id != current_user.id:
        raise ForbiddenError("You do not have access to this business.")

    return business
