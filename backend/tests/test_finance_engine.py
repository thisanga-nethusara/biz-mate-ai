"""Tests for the Decimal-only financial calculation engine."""

from datetime import date, datetime, timezone
from decimal import Decimal
import pytest

from app.schemas.business import BusinessResponse
from app.schemas.transaction import TransactionResponse
from app.services.finance import (
    build_dashboard_summary,
    calculate_daily_series,
    calculate_expense_breakdown,
    calculate_monthly_series,
    calculate_operating_result,
    calculate_total_expenses,
    calculate_total_sales,
    to_money,
)


def _tx(
    tx_id: str,
    tx_type: str,
    amount: str,
    category: str,
    tx_date: date,
) -> TransactionResponse:
    return TransactionResponse(
        id=tx_id,
        business_id="biz-1",
        transaction_type=tx_type,  # type: ignore[arg-type]
        amount=Decimal(amount),
        description=f"{category} entry",
        category=category,
        transaction_date=tx_date,
        created_at=datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc),
    )


def _business() -> BusinessResponse:
    return BusinessResponse(
        id="biz-1",
        owner_id="user-1",
        business_name="Lanka Mart",
        business_type="Retail / Grocery Shop",
        currency="LKR",
        created_at=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
    )


def test_to_money_rejects_floats() -> None:
    """Passing a float into financial helpers must raise TypeError."""
    with pytest.raises(TypeError):
        to_money(10.5)  # type: ignore[arg-type]


def test_decimal_precision_without_float_drift() -> None:
    """0.10 + 0.20 must equal exact 0.30 and preserve large LKR precision."""
    transactions = [
        _tx("1", "sale", "0.10", "Product Sales", date(2026, 12, 1)),
        _tx("2", "sale", "0.20", "Product Sales", date(2026, 12, 1)),
        _tx("3", "sale", "1000000.55", "Service Revenue", date(2026, 12, 2)),
        _tx("4", "expense", "250000.25", "Stock Purchase", date(2026, 12, 2)),
    ]

    assert calculate_total_sales(transactions) == Decimal("1000000.85")
    assert calculate_total_expenses(transactions) == Decimal("250000.25")
    assert calculate_operating_result(transactions) == Decimal("750000.60")


def test_empty_transactions_summary() -> None:
    """Empty ledger produces zero totals and empty series without errors."""
    summary = build_dashboard_summary(_business(), [])

    assert summary.total_sales == "0.00"
    assert summary.total_expenses == "0.00"
    assert summary.operating_result == "0.00"
    assert summary.transaction_count == 0
    assert summary.recent_transactions == []
    assert summary.daily_series == []
    assert summary.monthly_series == []
    assert summary.expense_breakdown == []


def test_negative_operating_result_and_series_aggregation() -> None:
    """Daily, monthly, and expense breakdown calculations match exact Decimal totals."""
    transactions = [
        _tx("1", "sale", "5000.00", "Product Sales", date(2026, 11, 20)),
        _tx("2", "expense", "8000.00", "Stock Purchase", date(2026, 11, 20)),
        _tx("3", "expense", "2000.00", "Electricity", date(2026, 12, 4)),
    ]

    daily = calculate_daily_series(transactions)
    assert len(daily) == 2
    assert daily[0].date == date(2026, 11, 20)
    assert daily[0].operating_result == "-3000.00"
    assert daily[1].date == date(2026, 12, 4)
    assert daily[1].operating_result == "-2000.00"

    monthly = calculate_monthly_series(transactions)
    assert [m.month for m in monthly] == ["2026-11", "2026-12"]
    assert monthly[0].sales == "5000.00"
    assert monthly[0].expenses == "8000.00"

    breakdown = calculate_expense_breakdown(transactions)
    assert len(breakdown) == 2
    assert breakdown[0].category == "Stock Purchase"
    assert breakdown[0].total == "8000.00"
    assert breakdown[0].percentage == "80.00"
    assert breakdown[1].category == "Electricity"
    assert breakdown[1].total == "2000.00"
    assert breakdown[1].percentage == "20.00"
