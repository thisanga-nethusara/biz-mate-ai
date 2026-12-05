"""Protected financial dashboard summary endpoint."""

from datetime import date
from fastapi import APIRouter, Depends, Query, status

from app.core.exceptions import AppError
from app.core.security import require_business_owner
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.business import BusinessResponse
from app.schemas.transaction import DashboardSummaryResponse, TransactionResponse
from app.services.finance import build_dashboard_summary

router = APIRouter(tags=["dashboard"])


@router.get(
    "/businesses/{business_id}/dashboard/summary",
    response_model=DashboardSummaryResponse,
    summary="Retrieve financial dashboard metrics",
)
async def get_dashboard_summary(
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> DashboardSummaryResponse:
    """Compute real financial dashboard metrics from Supabase transactions using Decimal."""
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
    ]
    if start_date is not None:
        params.append(("transaction_date", f"gte.{start_date.isoformat()}"))
    if end_date is not None:
        params.append(("transaction_date", f"lte.{end_date.isoformat()}"))

    rows = await supabase.select("transactions", params=params)
    transactions = [TransactionResponse.model_validate(row) for row in rows]
    return build_dashboard_summary(business, transactions)
