"""Protected business management API endpoints."""

from fastapi import APIRouter, Depends, status

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, NotFoundError
from app.core.security import get_current_user, require_business_owner
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.business import (
    BusinessCreate,
    BusinessDeleteResponse,
    BusinessResponse,
    BusinessUpdate,
)
from app.schemas.common import AuthenticatedUser

router = APIRouter(prefix="/businesses", tags=["businesses"])


@router.get(
    "",
    response_model=list[BusinessResponse],
    summary="List authenticated user's businesses",
)
async def list_businesses(
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> list[BusinessResponse]:
    """Return all businesses owned by the authenticated user."""
    rows = await supabase.select(
        "businesses",
        params={
            "owner_id": f"eq.{current_user.id}",
            "select": "*",
            "order": "created_at.asc",
        },
    )
    return [BusinessResponse.model_validate(row) for row in rows]


@router.post(
    "",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new business",
)
async def create_business(
    payload: BusinessCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> BusinessResponse:
    """Create a business owned by the authenticated user."""
    existing_profiles = await supabase.select(
        "profiles",
        params={"id": f"eq.{current_user.id}", "select": "id", "limit": "1"},
    )
    if not existing_profiles:
        await supabase.insert(
            "profiles",
            {
                "id": current_user.id,
                "email": current_user.email,
                "full_name": "",
            },
            upsert=True,
            on_conflict="id",
        )

    row = await supabase.insert(
        "businesses",
        {
            "owner_id": current_user.id,
            "business_name": payload.business_name,
            "business_type": payload.business_type,
            "currency": payload.currency,
        },
    )
    return BusinessResponse.model_validate(row)


@router.get(
    "/{business_id}",
    response_model=BusinessResponse,
    summary="Retrieve business details",
)
async def get_business(
    business: BusinessResponse = Depends(require_business_owner),
) -> BusinessResponse:
    """Return a single business after verifying ownership."""
    return business


@router.patch(
    "/{business_id}",
    response_model=BusinessResponse,
    summary="Update business settings",
)
async def update_business(
    payload: BusinessUpdate,
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> BusinessResponse:
    """Update business name, type, or currency after verifying ownership."""
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise AppError(
            "Provide at least one field to update.",
            status_code=400,
            code="bad_request",
        )

    updated_rows = await supabase.update(
        "businesses",
        params={"id": f"eq.{business.id}"},
        payload=updates,
    )
    if not updated_rows:
        raise NotFoundError("Business not found.")
    return BusinessResponse.model_validate(updated_rows[0])


@router.delete(
    "/{business_id}",
    response_model=BusinessDeleteResponse,
    summary="Delete a business (only when owner has multiple businesses)",
)
async def delete_business(
    business: BusinessResponse = Depends(require_business_owner),
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
    settings: Settings = Depends(get_settings),
) -> BusinessDeleteResponse:
    """Delete a secondary business and clean up stored receipt files."""
    owned_rows = await supabase.select(
        "businesses",
        params={"owner_id": f"eq.{current_user.id}", "select": "id"},
    )
    if len(owned_rows) <= 1:
        raise AppError(
            "You must keep at least one business on your account.",
            status_code=400,
            code="cannot_delete_last_business",
        )

    # Best-effort cleanup of stored receipt objects before cascade deletion.
    docs = await supabase.select(
        "documents",
        params={"business_id": f"eq.{business.id}", "select": "id,file_path"},
    )
    for doc in docs:
        file_path = str(doc.get("file_path", "")).strip()
        if file_path:
            try:
                await supabase.delete_storage_object(
                    bucket=settings.supabase_receipts_bucket,
                    object_path=file_path,
                )
            except Exception:
                pass

    deleted_rows = await supabase.delete(
        "businesses",
        params={"id": f"eq.{business.id}"},
    )
    if not deleted_rows:
        raise NotFoundError("Business not found.")

    return BusinessDeleteResponse(deleted=True, id=business.id)
