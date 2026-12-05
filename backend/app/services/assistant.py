"""Controlled Business Brain service: executes ONLY approved Decimal tools and verified insights."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import json
from typing import Any

from app.schemas.assistant import (
    ApprovedToolName,
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantToolCall,
    AssistantToolResult,
)
from app.schemas.business import BusinessResponse
from app.schemas.transaction import TransactionResponse
from app.services.finance import (
    calculate_expense_breakdown,
    calculate_operating_result,
    calculate_total_expenses,
    calculate_total_sales,
    format_money,
    get_recent_transactions,
)
from app.services.gemini import GeminiService

SRI_LANKA_TZ = timezone(timedelta(hours=5, minutes=30))
ZERO = Decimal("0.00")


def _today_sl() -> date:
    return datetime.now(SRI_LANKA_TZ).date()


def _filter_by_date(
    transactions: list[TransactionResponse],
    start_date: date | None,
    end_date: date | None,
) -> list[TransactionResponse]:
    filtered = transactions
    if start_date is not None:
        filtered = [tx for tx in filtered if tx.transaction_date >= start_date]
    if end_date is not None:
        filtered = [tx for tx in filtered if tx.transaction_date <= end_date]
    return filtered


def tool_get_total_sales(
    transactions: list[TransactionResponse],
    currency: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Approved tool: calculate total recorded sales using Decimal."""
    scoped = _filter_by_date(transactions, start_date, end_date)
    sales = [tx for tx in scoped if tx.transaction_type == "sale"]
    total = calculate_total_sales(scoped)
    return {
        "currency": currency,
        "total_sales": format_money(total),
        "sale_count": len(sales),
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
    }


def tool_get_total_expenses(
    transactions: list[TransactionResponse],
    currency: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Approved tool: calculate total recorded expenses using Decimal."""
    scoped = _filter_by_date(transactions, start_date, end_date)
    expenses = [tx for tx in scoped if tx.transaction_type == "expense"]
    total = calculate_total_expenses(scoped)
    return {
        "currency": currency,
        "total_expenses": format_money(total),
        "expense_count": len(expenses),
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
    }


def tool_get_operating_result(
    transactions: list[TransactionResponse],
    currency: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Approved tool: calculate sales, expenses, and operating result using Decimal."""
    scoped = _filter_by_date(transactions, start_date, end_date)
    total_sales = calculate_total_sales(scoped)
    total_expenses = calculate_total_expenses(scoped)
    operating_result = calculate_operating_result(scoped)
    return {
        "currency": currency,
        "total_sales": format_money(total_sales),
        "total_expenses": format_money(total_expenses),
        "operating_result": format_money(operating_result),
        "transaction_count": len(scoped),
        "note": "Recorded sales minus recorded operating expenses (not statutory accounting profit).",
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
    }


def tool_get_recent_transactions(
    transactions: list[TransactionResponse],
    currency: str,
    limit: int = 5,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Approved tool: return most recent verified transactions."""
    scoped = _filter_by_date(transactions, start_date, end_date)
    recent = get_recent_transactions(scoped, limit=limit)
    return {
        "currency": currency,
        "count": len(recent),
        "transactions": [
            {
                "id": tx.id,
                "transaction_type": tx.transaction_type,
                "amount": format_money(tx.amount),
                "category": tx.category,
                "description": tx.description,
                "transaction_date": tx.transaction_date.isoformat(),
            }
            for tx in recent
        ],
    }


def tool_get_expense_breakdown(
    transactions: list[TransactionResponse],
    currency: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Approved tool: return expense breakdown by category using Decimal."""
    scoped = _filter_by_date(transactions, start_date, end_date)
    items = calculate_expense_breakdown(scoped)
    return {
        "currency": currency,
        "categories": [item.model_dump() for item in items],
    }


def _month_bounds(ref_date: date, months_ago: int = 0) -> tuple[date, date]:
    year = ref_date.year
    month = ref_date.month - months_ago
    while month <= 0:
        month += 12
        year -= 1
    first_day = date(year, month, 1)
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    return first_day, next_month - timedelta(days=1)


def generate_business_insights(
    business: BusinessResponse,
    transactions: list[TransactionResponse],
    reference_date: date | None = None,
) -> list[str]:
    """Generate factual business insights strictly when supporting database records exist."""
    if not transactions:
        return []

    ref = reference_date or _today_sl()
    currency = business.currency
    insights: list[str] = []

    # 1. Current month expenses vs sales
    month_start, month_end = _month_bounds(ref, months_ago=0)
    this_month_txs = _filter_by_date(transactions, month_start, month_end)
    if this_month_txs:
        month_sales = calculate_total_sales(this_month_txs)
        month_expenses = calculate_total_expenses(this_month_txs)
        if month_expenses > month_sales:
            insights.append(
                f"Your recorded expenses ({currency} {format_money(month_expenses)}) are higher than "
                f"your recorded sales ({currency} {format_money(month_sales)}) this month."
            )
        elif month_sales > ZERO:
            insights.append(
                f"Your recorded sales ({currency} {format_money(month_sales)}) exceed your recorded "
                f"expenses ({currency} {format_money(month_expenses)}) this month."
            )

    # 2. Largest expense category overall
    breakdown = calculate_expense_breakdown(transactions)
    if breakdown:
        top = breakdown[0]
        insights.append(
            f"Your largest expense category is {top.category} "
            f"({currency} {top.total}, {top.percentage}% of recorded expenses)."
        )

    # 3. Week-over-week sales comparison (only if both weeks have recorded sales)
    this_week_start = ref - timedelta(days=ref.weekday())
    last_week_start = this_week_start - timedelta(days=7)
    last_week_end = this_week_start - timedelta(days=1)
    this_week_sales = calculate_total_sales(
        _filter_by_date(transactions, this_week_start, ref)
    )
    last_week_sales = calculate_total_sales(
        _filter_by_date(transactions, last_week_start, last_week_end)
    )
    if this_week_sales > ZERO and last_week_sales > ZERO:
        if this_week_sales > last_week_sales:
            insights.append(
                f"You recorded more sales this week ({currency} {format_money(this_week_sales)}) "
                f"compared with last week ({currency} {format_money(last_week_sales)})."
            )
        elif this_week_sales < last_week_sales:
            insights.append(
                f"Your recorded sales this week ({currency} {format_money(this_week_sales)}) are lower "
                f"than last week ({currency} {format_money(last_week_sales)})."
            )

    # 4. Month-over-month sales comparison (only if both months have recorded sales)
    prev_start, prev_end = _month_bounds(ref, months_ago=1)
    this_month_sales = calculate_total_sales(this_month_txs)
    prev_month_sales = calculate_total_sales(
        _filter_by_date(transactions, prev_start, prev_end)
    )
    if this_month_sales > ZERO and prev_month_sales > ZERO:
        if this_month_sales > prev_month_sales:
            insights.append(
                f"Your sales have increased this month ({currency} {format_money(this_month_sales)}) "
                f"compared with last month ({currency} {format_money(prev_month_sales)})."
            )
        elif this_month_sales < prev_month_sales:
            insights.append(
                f"Your sales have decreased this month ({currency} {format_money(this_month_sales)}) "
                f"compared with last month ({currency} {format_money(prev_month_sales)})."
            )

    return insights


def execute_tool_call(
    call: AssistantToolCall,
    business: BusinessResponse,
    transactions: list[TransactionResponse],
) -> AssistantToolResult:
    """Execute one approved calculation tool safely."""
    start_date = call.start_date
    end_date = call.end_date
    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date

    name: ApprovedToolName = call.tool_name
    params: dict[str, Any] = {
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
    }

    if name == "get_total_sales":
        result = tool_get_total_sales(transactions, business.currency, start_date, end_date)
    elif name == "get_total_expenses":
        result = tool_get_total_expenses(transactions, business.currency, start_date, end_date)
    elif name == "get_operating_result":
        result = tool_get_operating_result(transactions, business.currency, start_date, end_date)
    elif name == "get_recent_transactions":
        limit = call.limit or 5
        params["limit"] = limit
        result = tool_get_recent_transactions(
            transactions, business.currency, limit, start_date, end_date
        )
    elif name == "get_expense_breakdown":
        result = tool_get_expense_breakdown(transactions, business.currency, start_date, end_date)
    else:
        raise ValueError(f"Unapproved tool requested: {name}")

    return AssistantToolResult(tool_name=name, parameters=params, result=result)


async def run_assistant_chat(
    *,
    request: AssistantChatRequest,
    business: BusinessResponse,
    transactions: list[TransactionResponse],
    gemini: GeminiService,
    reference_date: date | None = None,
) -> AssistantChatResponse:
    """Orchestrate tool planning, verified Decimal calculations, insights, and answer generation."""
    ref_date = reference_date or _today_sl()

    if not transactions:
        return AssistantChatResponse(
            answer=(
                f"{business.business_name} does not have any confirmed transactions recorded yet. "
                "Add a sale or expense using Universal AI Capture or Transactions, and I will "
                "answer your questions using your verified business records."
            ),
            tools_used=[],
            insights=[],
            insufficient_data=True,
        )

    plan = await gemini.plan_assistant_tools(
        question=request.question,
        history=request.history,
        business_name=business.business_name,
        business_type=business.business_type,
        currency=business.currency,
        reference_date=ref_date,
    )

    planned_calls = plan.tools or [
        AssistantToolCall(tool_name="get_operating_result"),
        AssistantToolCall(tool_name="get_expense_breakdown"),
        AssistantToolCall(tool_name="get_recent_transactions", limit=5),
    ]

    tool_results = [
        execute_tool_call(call, business, transactions)
        for call in planned_calls
    ]

    insights = (
        generate_business_insights(business, transactions, reference_date=ref_date)
        if plan.include_insights
        else []
    )

    insufficient_data = all(
        (
            res.result.get("transaction_count", 1) == 0
            or res.result.get("sale_count", 1) == 0
            or res.result.get("expense_count", 1) == 0
            or res.result.get("count", 1) == 0
            or (
                res.tool_name == "get_expense_breakdown"
                and len(res.result.get("categories", [])) == 0
            )
        )
        for res in tool_results
    )

    serialized_results = json.dumps(
        [res.model_dump() for res in tool_results],
        indent=2,
    )
    synthesized = await gemini.synthesize_assistant_answer(
        question=request.question,
        business_name=business.business_name,
        currency=business.currency,
        tool_results_json=serialized_results,
        insights=insights,
        insufficient_data=insufficient_data,
    )

    return AssistantChatResponse(
        answer=synthesized.answer,
        tools_used=tool_results,
        insights=insights,
        insufficient_data=insufficient_data,
    )
