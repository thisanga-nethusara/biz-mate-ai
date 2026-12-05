"""Protected document listing, signed URL access, and unconfirmed cleanup endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.core.security import require_business_owner
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.ai import DocumentSignedUrlResponse
from app.schemas.business import BusinessResponse

router = APIRouter(tags=["documents"])


async def _get_owned_document(
    business: BusinessResponse,
    document_id: UUID,
    supabase: SupabaseClient,
) -> dict[str, Any]:
    rows = await supabase.select(
        "documents",
        params={"id": f"eq.{document_id}", "select": "*", "limit": "1"},
    )
    if not rows:
        raise NotFoundError("Document not found.")
    doc = rows[0]
    if doc["business_id"] != business.id:
        raise ForbiddenError("You do not have access to this document.")
    return doc


@router.get(
    "/businesses/{business_id}/documents",
    summary="List documents for a verified business",
)
async def list_documents(
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> list[dict[str, Any]]:
    """Return receipt/document metadata belonging to the verified business."""
    return await supabase.select(
        "documents",
        params={
            "business_id": f"eq.{business.id}",
            "select": "*",
            "order": "created_at.desc",
        },
    )


@router.get(
    "/businesses/{business_id}/documents/{document_id}/url",
    response_model=DocumentSignedUrlResponse,
    summary="Generate a short-lived signed URL for a private receipt document",
)
async def get_document_signed_url(
    document_id: UUID,
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
    settings: Settings = Depends(get_settings),
) -> DocumentSignedUrlResponse:
    """Return an authorized 5-minute signed URL for viewing a stored receipt."""
    doc = await _get_owned_document(business, document_id, supabase)
    expires_in = 300
    signed_url = await supabase.create_signed_url(
        bucket=settings.supabase_receipts_bucket,
        object_path=str(doc["file_path"]),
        expires_in=expires_in,
    )
    return DocumentSignedUrlResponse(
        document_id=str(document_id),
        signed_url=signed_url,
        expires_in=expires_in,
    )


@router.delete(
    "/businesses/{business_id}/documents/{document_id}",
    summary="Discard an unconfirmed receipt document when cancelling a proposal",
)
async def discard_unconfirmed_document(
    document_id: UUID,
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Delete an unlinked receipt document and its private storage file."""
    doc = await _get_owned_document(business, document_id, supabase)
    if doc.get("transaction_id") is not None:
        raise AppError(
            "Cannot discard a receipt already linked to a confirmed transaction.",
            status_code=status.HTTP_409_CONFLICT,
            code="conflict",
        )

    await supabase.delete_storage_object(
        bucket=settings.supabase_receipts_bucket,
        object_path=str(doc["file_path"]),
    )
    await supabase.delete("documents", params={"id": f"eq.{document_id}"})
    return {"deleted": True, "id": str(document_id)}
