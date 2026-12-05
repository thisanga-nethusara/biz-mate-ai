"""Decimal-only financial calculation engine for BizMate AI."""

from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from app.schemas.business import BusinessResponse
from app.schemas.transaction import (
    CategoryBreakdownItem,
    DailyCashflowPoint,
    DashboardSummaryResponse,
    MonthlyCashflowPoint,
    TransactionResponse,
)

ZERO = Decimal("0.00")
TWO_PLACES = Decimal("0.01")
HUNDRED = Decimal("100")


def to_money(value: Decimal | str | int) -> Decimal:
    """Convert a numeric value to a quantized 2-decimal Decimal without using floats."""
    if isinstance(value, float):
        raise TypeError("Floating-point values are prohibited in financial calculations.")
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def format_money(value: Decimal) -> str:
    """Format a Decimal as a fixed 2-decimal string."""
    return str(value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))


def calculate_total_sales(transactions: list[TransactionResponse]) -> Decimal:
    """Sum all recorded sale transactions using Decimal."""
    total = ZERO
    for tx in transactions:
        if tx.transaction_type == "sale":
            total += to_money(tx.amount)
    return total.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_total_expenses(transactions: list[TransactionResponse]) -> Decimal:
    """Sum all recorded expense transactions using Decimal."""
    total = ZERO
    for tx in transactions:
        if tx.transaction_type == "expense":
            total += to_money(tx.amount)
    return total.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_operating_result(transactions: list[TransactionResponse]) -> Decimal:
    """Compute operating result = recorded sales minus recorded operating expenses."""
    sales = calculate_total_sales(transactions)
    expenses = calculate_total_expenses(transactions)
    return (sales - expenses).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def get_recent_transactions(
    transactions: list[TransactionResponse], limit: int = 5
) -> list[TransactionResponse]:
    """Return the most recent transactions sorted by transaction_date and created_at descending."""
    ordered = sorted(
        transactions,
        key=lambda tx: (tx.transaction_date, tx.created_at),
        reverse=True,
    )
    return ordered[:limit]


def calculate_daily_series(
    transactions: list[TransactionResponse],
) -> list[DailyCashflowPoint]:
    """Aggregate sales, expenses, and operating result per transaction date ascending."""
    buckets: dict[date, dict[str, Decimal]] = defaultdict(
        lambda: {"sales": ZERO, "expenses": ZERO}
    )
    for tx in transactions:
        amount = to_money(tx.amount)
        if tx.transaction_type == "sale":
            buckets[tx.transaction_date]["sales"] += amount
        else:
            buckets[tx.transaction_date]["expenses"] += amount

    points: list[DailyCashflowPoint] = []
    for tx_date in sorted(buckets.keys()):
        sales = buckets[tx_date]["sales"]
        expenses = buckets[tx_date]["expenses"]
        points.append(
            DailyCashflowPoint(
                date=tx_date,
                sales=format_money(sales),
                expenses=format_money(expenses),
                operating_result=format_money(sales - expenses),
            )
        )
    return points


def calculate_monthly_series(
    transactions: list[TransactionResponse],
) -> list[MonthlyCashflowPoint]:
    """Aggregate sales, expenses, and operating result per YYYY-MM month ascending."""
    buckets: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"sales": ZERO, "expenses": ZERO}
    )
    for tx in transactions:
        month_key = tx.transaction_date.strftime("%Y-%m")
        amount = to_money(tx.amount)
        if tx.transaction_type == "sale":
            buckets[month_key]["sales"] += amount
        else:
            buckets[month_key]["expenses"] += amount

    points: list[MonthlyCashflowPoint] = []
    for month_key in sorted(buckets.keys()):
        sales = buckets[month_key]["sales"]
        expenses = buckets[month_key]["expenses"]
        points.append(
            MonthlyCashflowPoint(
                month=month_key,
                sales=format_money(sales),
                expenses=format_money(expenses),
                operating_result=format_money(sales - expenses),
            )
        )
    return points


def calculate_expense_breakdown(
    transactions: list[TransactionResponse],
) -> list[CategoryBreakdownItem]:
    """Aggregate expense totals and percentage shares by category, sorted largest first."""
    totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    counts: dict[str, int] = defaultdict(int)
    total_expenses = ZERO

    for tx in transactions:
        if tx.transaction_type == "expense":
            amount = to_money(tx.amount)
            totals[tx.category] += amount
            counts[tx.category] += 1
            total_expenses += amount

    if total_expenses == ZERO:
        return []

    items: list[CategoryBreakdownItem] = []
    for category, cat_total in sorted(
        totals.items(), key=lambda pair: (-pair[1], pair[0])
    ):
        pct = ((cat_total / total_expenses) * HUNDRED).quantize(
            TWO_PLACES, rounding=ROUND_HALF_UP
        )
        items.append(
            CategoryBreakdownItem(
                category=category,
                total=format_money(cat_total),
                percentage=str(pct),
                count=counts[category],
            )
        )
    return items


def build_dashboard_summary(
    business: BusinessResponse,
    transactions: list[TransactionResponse],
    recent_limit: int = 5,
) -> DashboardSummaryResponse:
    """Build the complete dashboard summary payload using Decimal math only."""
    total_sales = calculate_total_sales(transactions)
    total_expenses = calculate_total_expenses(transactions)
    operating_result = (total_sales - total_expenses).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP
    )

    return DashboardSummaryResponse(
        business_id=business.id,
        currency=business.currency,
        total_sales=format_money(total_sales),
        total_expenses=format_money(total_expenses),
        operating_result=format_money(operating_result),
        operating_result_note=(
            "Recorded sales minus recorded operating expenses "
            "(not a statutory accounting profit calculation)."
        ),
        transaction_count=len(transactions),
        recent_transactions=get_recent_transactions(transactions, limit=recent_limit),
        daily_series=calculate_daily_series(transactions),
        monthly_series=calculate_monthly_series(transactions),
        expense_breakdown=calculate_expense_breakdown(transactions),
    )
