"""Pydantic schemas for Gemini extraction, AI proposals, documents, and confirmation."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.transaction import (
    EXPENSE_CATEGORIES,
    SALE_CATEGORIES,
    TransactionResponse,
    TransactionType,
    validate_category_for_type,
)

TWO_PLACES = Decimal("0.01")


def _clean_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


def _normalize_category(
    transaction_type: TransactionType | None, category: str | None
) -> str | None:
    if not category:
        return None
    cleaned = category.strip()
    if transaction_type == "sale":
        return cleaned if cleaned in SALE_CATEGORIES else None
    if transaction_type == "expense":
        return cleaned if cleaned in EXPENSE_CATEGORIES else None
    if cleaned in SALE_CATEGORIES or cleaned in EXPENSE_CATEGORIES:
        return cleaned
    return None


class ExtractedItem(BaseModel):
    """Optional line item extracted from a receipt."""

    name: str
    quantity: str | None = None
    amount: Decimal | None = None


class GeminiReceiptExtraction(BaseModel):
    """Structured JSON schema expected from Gemini for receipt images/PDFs."""

    is_readable: bool = True
    transaction_type: TransactionType | None = None
    merchant_name: str | None = None
    receipt_date: date | None = None
    total_amount: Decimal | None = None
    tax_amount: Decimal | None = None
    currency: str | None = None
    description: str | None = None
    suggested_category: str | None = None
    document_type: str = "receipt"
    items: list[ExtractedItem] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    clarification_question: str | None = None

    @field_validator("total_amount", "tax_amount")
    @classmethod
    def ensure_positive_or_none(cls, value: Decimal | None) -> Decimal | None:
        if value is None or value <= Decimal("0"):
            return None
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    @model_validator(mode="after")
    def normalize_fields(self) -> "GeminiReceiptExtraction":
        self.merchant_name = _clean_optional_str(self.merchant_name)
        self.description = _clean_optional_str(self.description)
        self.clarification_question = _clean_optional_str(self.clarification_question)
        self.suggested_category = _normalize_category(
            self.transaction_type, self.suggested_category
        )
        if self.currency:
            self.currency = self.currency.strip().upper()[:3] or None

        missing = list(dict.fromkeys(self.missing_fields))
        if self.total_amount is None and "amount" not in missing:
            missing.append("amount")
        if self.receipt_date is None and "transaction_date" not in missing:
            missing.append("transaction_date")
        if self.transaction_type is None and "transaction_type" not in missing:
            missing.append("transaction_type")
        if self.suggested_category is None and "category" not in missing:
            missing.append("category")
        self.missing_fields = missing
        return self


class GeminiTextExtraction(BaseModel):
    """Structured JSON schema expected from Gemini for natural-language input."""

    transaction_type: TransactionType | None = None
    amount: Decimal | None = None
    currency: str | None = None
    description: str | None = None
    suggested_category: str | None = None
    transaction_date: date | None = None
    missing_fields: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_question: str | None = None

    @field_validator("amount")
    @classmethod
    def ensure_positive_or_none(cls, value: Decimal | None) -> Decimal | None:
        if value is None or value <= Decimal("0"):
            return None
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    @model_validator(mode="after")
    def normalize_fields(self) -> "GeminiTextExtraction":
        self.description = _clean_optional_str(self.description)
        self.clarification_question = _clean_optional_str(self.clarification_question)
        self.suggested_category = _normalize_category(
            self.transaction_type, self.suggested_category
        )
        if self.currency:
            self.currency = self.currency.strip().upper()[:3] or None

        missing = list(dict.fromkeys(self.missing_fields))
        if self.transaction_type is None and "transaction_type" not in missing:
            missing.append("transaction_type")
        if self.amount is None and "amount" not in missing:
            missing.append("amount")
        if self.transaction_date is None and "transaction_date" not in missing:
            missing.append("transaction_date")
        if self.suggested_category is None and "category" not in missing:
            missing.append("category")
        if self.description is None and "description" not in missing:
            missing.append("description")
        self.missing_fields = missing
        if missing:
            self.needs_clarification = True
        return self


class TextCaptureRequest(BaseModel):
    """Request body for natural-language transaction extraction."""

    text: str = Field(..., min_length=2, max_length=1000)

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter a clearer transaction description.")
        return cleaned


class GeminiTextBatchExtraction(BaseModel):
    """Structured JSON schema allowing Gemini to extract one or more transactions from text."""

    transactions: list[GeminiTextExtraction] = Field(default_factory=list)


class TransactionProposalResponse(BaseModel):
    """Editable AI transaction proposal returned to the user before saving."""

    source: Literal["receipt", "text"]
    document_id: str | None = None
    document_type: str | None = None
    merchant_name: str | None = None
    is_readable: bool = True
    transaction_type: TransactionType | None = None
    amount: str | None = None
    tax_amount: str | None = None
    currency: str = "LKR"
    description: str | None = None
    category: str | None = None
    transaction_date: date | None = None
    items: list[ExtractedItem] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_question: str | None = None
    duplicate_warning: str | None = None
    additional_proposals: list["TransactionProposalResponse"] = Field(default_factory=list)


TransactionProposalResponse.model_rebuild()


class TransactionConfirmRequest(BaseModel):
    """Explicit user confirmation payload required to save an AI proposal."""

    transaction_type: TransactionType
    amount: Decimal = Field(..., gt=Decimal("0"), max_digits=14, decimal_places=2)
    description: str = Field(..., min_length=1, max_length=500)
    category: str = Field(..., min_length=1, max_length=80)
    transaction_date: date
    document_id: UUID | None = None

    @field_validator("description", "category")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def validate_category(self) -> "TransactionConfirmRequest":
        validate_category_for_type(self.transaction_type, self.category)
        return self


class TransactionConfirmResponse(BaseModel):
    """Response after user confirms and saves a proposed transaction."""

    transaction: TransactionResponse
    linked_document_id: str | None = None


class DocumentSignedUrlResponse(BaseModel):
    """Short-lived signed URL for viewing a private receipt document."""

    document_id: str
    signed_url: str
    expires_in: int
