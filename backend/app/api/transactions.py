"""Protected transaction CRUD and filtering API endpoints."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.core.security import get_current_user, require_business_owner
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.business import BusinessResponse
from app.schemas.common import AuthenticatedUser
from app.schemas.transaction import (
    TransactionCreate,
    TransactionResponse,
    TransactionType,
    TransactionUpdate,
    validate_category_for_type,
)

router = APIRouter(tags=["transactions"])
TWO_PLACES = Decimal("0.01")


async def _get_owned_transaction(
    transaction_id: UUID,
    current_user: AuthenticatedUser,
    supabase: SupabaseClient,
) -> dict:
    """Fetch a transaction and verify its parent business belongs to current_user."""
    tx_rows = await supabase.select(
        "transactions",
        params={"id": f"eq.{transaction_id}", "select": "*", "limit": "1"},
    )
    if not tx_rows:
        raise NotFoundError("Transaction not found.")

    tx = tx_rows[0]
    biz_rows = await supabase.select(
        "businesses",
        params={"id": f"eq.{tx['business_id']}", "select": "id,owner_id", "limit": "1"},
    )
    if not biz_rows or biz_rows[0]["owner_id"] != current_user.id:
        raise ForbiddenError("You do not have access to this transaction.")

    return tx


@router.get(
    "/businesses/{business_id}/transactions",
    response_model=list[TransactionResponse],
    summary="List transactions for a business with optional filters",
)
async def list_transactions(
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
    transaction_type: TransactionType | None = Query(default=None),
    category: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[TransactionResponse]:
    """Return transactions belonging to the verified business."""
    if start_date and end_date and start_date > end_date:
        raise AppError(
            "start_date cannot be after end_date.",
            status_code=status.HTTP_400_BAD_REQUEST,
            code="invalid_date_range",
        )

    params: list[tuple[str, str]] = [
        ("business_id", f"eq.{business.id}"),
        ("select", "*"),
        ("order", "transaction_date.desc,created_at.desc"),
        ("limit", str(limit)),
        ("offset", str(offset)),
    ]
    if transaction_type is not None:
        params.append(("transaction_type", f"eq.{transaction_type}"))
    if category is not None and category.strip():
        params.append(("category", f"eq.{category.strip()}"))
    if start_date is not None:
        params.append(("transaction_date", f"gte.{start_date.isoformat()}"))
    if end_date is not None:
        params.append(("transaction_date", f"lte.{end_date.isoformat()}"))

    rows = await supabase.select("transactions", params=params)
    return [TransactionResponse.model_validate(row) for row in rows]


@router.post(
    "/businesses/{business_id}/transactions",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a confirmed sale or expense transaction",
)
async def create_transaction(
    payload: TransactionCreate,
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> TransactionResponse:
    """Persist a validated transaction for the verified business."""
    quantized_amount = str(payload.amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
    row = await supabase.insert(
        "transactions",
        {
            "business_id": business.id,
            "transaction_type": payload.transaction_type,
            "amount": quantized_amount,
            "description": payload.description,
            "category": payload.category,
            "transaction_date": payload.transaction_date.isoformat(),
        },
    )
    return TransactionResponse.model_validate(row)


@router.patch(
    "/transactions/{transaction_id}",
    response_model=TransactionResponse,
    summary="Edit an existing transaction",
)
async def update_transaction(
    transaction_id: UUID,
    payload: TransactionUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> TransactionResponse:
    """Update fields on an existing transaction after verifying ownership."""
    existing = await _get_owned_transaction(transaction_id, current_user, supabase)

    effective_type: TransactionType = (
        payload.transaction_type or existing["transaction_type"]
    )
    effective_category = payload.category or existing["category"]
    try:
        validate_category_for_type(effective_type, effective_category)
    except ValueError as exc:
        raise AppError(
            str(exc),
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="validation_error",
        ) from exc

    updates: dict[str, str] = {}
    if payload.transaction_type is not None:
        updates["transaction_type"] = payload.transaction_type
    if payload.amount is not None:
        updates["amount"] = str(
            payload.amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        )
    if payload.description is not None:
        updates["description"] = payload.description
    if payload.category is not None:
        updates["category"] = payload.category
    if payload.transaction_date is not None:
        updates["transaction_date"] = payload.transaction_date.isoformat()

    updated = await supabase.update(
        "transactions",
        params={"id": f"eq.{transaction_id}"},
        payload=updates,
    )
    if not updated:
        raise NotFoundError("Transaction not found.")

    return TransactionResponse.model_validate(updated[0])


@router.delete(
    "/transactions/{transaction_id}",
    summary="Delete an existing transaction",
)
async def delete_transaction(
    transaction_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> dict[str, object]:
    """Delete a transaction after verifying business ownership."""
    await _get_owned_transaction(transaction_id, current_user, supabase)
    await supabase.delete("transactions", params={"id": f"eq.{transaction_id}"})
    return {"deleted": True, "id": str(transaction_id)}
