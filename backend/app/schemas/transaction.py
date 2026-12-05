"""Pydantic schemas for transactions and financial dashboard summaries."""

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

from pydantic import BaseModel, Field, field_serializer, field_validator, model_validator

TransactionType = Literal["sale", "expense"]

SALE_CATEGORIES: tuple[str, ...] = (
    "Product Sales",
    "Service Revenue",
    "Other Income",
)

EXPENSE_CATEGORIES: tuple[str, ...] = (
    "Stock Purchase",
    "Rent",
    "Electricity",
    "Transport",
    "Salaries",
    "Other Expenses",
)

TWO_PLACES = Decimal("0.01")


def validate_category_for_type(transaction_type: TransactionType, category: str) -> str:
    """Validate that a transaction category matches the given sale or expense type."""
    allowed = SALE_CATEGORIES if transaction_type == "sale" else EXPENSE_CATEGORIES
    if category not in allowed:
        raise ValueError(
            f"Invalid category '{category}' for {transaction_type}. Allowed: {', '.join(allowed)}."
        )
    return category


class TransactionCreate(BaseModel):
    """Validated payload for creating a confirmed sale or expense."""

    transaction_type: TransactionType
    amount: Decimal = Field(..., gt=Decimal("0"), max_digits=14, decimal_places=2)
    description: str = Field(..., min_length=1, max_length=500)
    category: str = Field(..., min_length=1, max_length=80)
    transaction_date: date

    @field_validator("description", "category")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def check_category_matches_type(self) -> "TransactionCreate":
        validate_category_for_type(self.transaction_type, self.category)
        return self


class TransactionUpdate(BaseModel):
    """Validated partial update payload for an existing transaction."""

    transaction_type: TransactionType | None = None
    amount: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=14, decimal_places=2)
    description: str | None = Field(default=None, min_length=1, max_length=500)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    transaction_date: date | None = None

    @field_validator("description", "category")
    @classmethod
    def strip_optional_non_empty(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "TransactionUpdate":
        if all(
            getattr(self, field) is None
            for field in (
                "transaction_type",
                "amount",
                "description",
                "category",
                "transaction_date",
            )
        ):
            raise ValueError("At least one field must be provided for update.")
        return self


class TransactionResponse(BaseModel):
    """Serialized transaction record preserving Decimal precision as a 2-decimal string."""

    id: str
    business_id: str
    transaction_type: TransactionType
    amount: Decimal
    description: str
    category: str
    transaction_date: date
    created_at: datetime

    @field_serializer("amount")
    def serialize_amount(self, value: Decimal) -> str:
        return str(value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))


class DailyCashflowPoint(BaseModel):
    """Daily sales, expenses, and operating result aggregated with Decimal."""

    date: date
    sales: str
    expenses: str
    operating_result: str


class MonthlyCashflowPoint(BaseModel):
    """Monthly (YYYY-MM) sales, expenses, and operating result aggregated with Decimal."""

    month: str
    sales: str
    expenses: str
    operating_result: str


class CategoryBreakdownItem(BaseModel):
    """Total expense amount and share of total expenses per category."""

    category: str
    total: str
    percentage: str
    count: int


class DashboardSummaryResponse(BaseModel):
    """Verified financial dashboard summary calculated from database records."""

    business_id: str
    currency: str
    total_sales: str
    total_expenses: str
    operating_result: str
    operating_result_note: str
    transaction_count: int
    recent_transactions: list[TransactionResponse]
    daily_series: list[DailyCashflowPoint]
    monthly_series: list[MonthlyCashflowPoint]
    expense_breakdown: list[CategoryBreakdownItem]
