"""Reusable Google Gemini service for structured receipt and text extraction."""

import asyncio
from datetime import date, timedelta, timezone
import logging
import time
from typing import TypeVar

from fastapi import Depends, status
from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.schemas.ai import (
    GeminiReceiptExtraction,
    GeminiTextBatchExtraction,
    GeminiTextExtraction,
)
from app.schemas.assistant import (
    AssistantChatTurn,
    AssistantSynthesizedReply,
    AssistantToolPlan,
)
from app.schemas.transaction import EXPENSE_CATEGORIES, SALE_CATEGORIES

logger = logging.getLogger("bizmate.ai")
SRI_LANKA_TZ = timezone(timedelta(hours=5, minutes=30))

T = TypeVar("T", bound=BaseModel)


class AiServiceError(AppError):
    """Raised when Gemini is unconfigured, unreachable, or returns invalid output."""

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_502_BAD_GATEWAY,
        code: str = "ai_service_error",
    ) -> None:
        super().__init__(detail=detail, status_code=status_code, code=code)


def _today_sl() -> date:
    from datetime import datetime

    return datetime.now(SRI_LANKA_TZ).date()


def _receipt_prompt(business_name: str, business_type: str, default_currency: str) -> str:
    return (
        f"You are an accurate financial data extractor for a Sri Lankan small business "
        f"named '{business_name}' (type: {business_type}, default currency: {default_currency}).\n"
        "Analyze the uploaded receipt or bill image/PDF and extract structured transaction fields.\n"
        "Strict rules:\n"
        "1. NEVER invent or guess missing numbers, dates, or merchant names. If a value is blurry, "
        "cut off, or absent, set it to null and add the field name ('amount', 'transaction_date', "
        "'transaction_type', 'category') to missing_fields.\n"
        "2. Set is_readable to false if the image is not a financial document or is completely unreadable.\n"
        "3. transaction_type should normally be 'expense' for supplier/utility/shop purchase receipts, "
        "or 'sale' only if it is clearly a sales receipt issued to a customer; otherwise null.\n"
        f"4. Allowed sale categories: {', '.join(SALE_CATEGORIES)}.\n"
        f"5. Allowed expense categories: {', '.join(EXPENSE_CATEGORIES)}.\n"
        "6. Only pick suggested_category from the allowed list above; otherwise set null.\n"
        "7. Format dates strictly as YYYY-MM-DD and amounts as plain decimal numbers without currency symbols.\n"
        "8. Provide a concise clarification_question if any required field is missing or uncertain."
    )


def _text_prompt(
    text: str,
    business_name: str,
    business_type: str,
    default_currency: str,
    reference_date: date,
) -> str:
    return (
        f"You are a financial transaction interpreter for '{business_name}' "
        f"(type: {business_type}, default currency: {default_currency}).\n"
        f"Today's local Sri Lanka date is {reference_date.isoformat()}.\n"
        "Convert the user's message into a structured transaction proposal.\n"
        "Strict rules:\n"
        "1. NEVER invent missing amounts, dates, or transaction types. If the amount is missing, "
        "set amount to null, add 'amount' to missing_fields, set needs_clarification=true, and ask "
        "a clear clarification_question.\n"
        "2. Resolve relative dates like 'today' or 'yesterday' using Today's local date above. "
        "If no date or relative time is mentioned and the date is ambiguous, set transaction_date to null "
        "and include 'transaction_date' in missing_fields.\n"
        "3. transaction_type must be 'sale', 'expense', or null if unclear.\n"
        f"4. Allowed sale categories: {', '.join(SALE_CATEGORIES)}.\n"
        f"5. Allowed expense categories: {', '.join(EXPENSE_CATEGORIES)}.\n"
        "6. Default currency to 'LKR' when rupees/Rs./LKR are mentioned or implied.\n"
        "7. If the user's message describes multiple separate sales or expenses "
        "(e.g. a sale AND an electricity expense), extract EACH transaction as its own "
        "entry in the transactions list.\n"
        f"User input: {text}"
    )


class GeminiService:
    """Server-side Google Gemini wrapper with structured JSON output and retries."""

    def __init__(self, api_key: str, model: str = "gemini-3.5-flash-lite") -> None:
        self.api_key = api_key.strip()
        self.model = model.strip() or "gemini-3.5-flash-lite"

    def _get_client(self) -> genai.Client:
        if not self.api_key or "your-gemini-api-key" in self.api_key:
            raise AiServiceError(
                "Gemini API key is not configured on the backend.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                code="ai_not_configured",
            )
        return genai.Client(api_key=self.api_key)

    async def _generate_structured(
        self,
        *,
        operation: str,
        contents: object,
        schema_cls: type[T],
        max_retries: int = 2,
    ) -> T:
        client = self._get_client()
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema_cls,
            temperature=0.1,
        )

        last_error: Exception | None = None
        for attempt in range(max_retries + 1):
            started = time.monotonic()
            try:
                response = await asyncio.to_thread(
                    client.models.generate_content,
                    model=self.model,
                    contents=contents,
                    config=config,
                )
                raw_text = (response.text or "").strip()
                if not raw_text:
                    raise ValueError("Gemini returned an empty response.")
                parsed = schema_cls.model_validate_json(raw_text)
                elapsed_ms = int((time.monotonic() - started) * 1000)
                logger.info(
                    "gemini_success operation=%s model=%s latency_ms=%d attempt=%d",
                    operation,
                    self.model,
                    elapsed_ms,
                    attempt + 1,
                )
                return parsed
            except (ValidationError, ValueError) as exc:
                elapsed_ms = int((time.monotonic() - started) * 1000)
                logger.warning(
                    "gemini_invalid_json operation=%s model=%s latency_ms=%d error=%s",
                    operation,
                    self.model,
                    elapsed_ms,
                    exc,
                )
                raise AiServiceError(
                    "AI returned an unreadable structured response. Please retry or enter details manually.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    code="ai_invalid_response",
                ) from exc
            except Exception as exc:
                last_error = exc
                elapsed_ms = int((time.monotonic() - started) * 1000)
                status_code = getattr(exc, "code", None)
                logger.warning(
                    "gemini_attempt_failed operation=%s model=%s attempt=%d latency_ms=%d error=%s detail=%s",
                    operation,
                    self.model,
                    attempt + 1,
                    elapsed_ms,
                    type(exc).__name__,
                    str(exc),
                )
                # Do not retry non-transient 4xx client errors (except 429 rate limits).
                if isinstance(status_code, int) and 400 <= status_code < 500 and status_code != 429:
                    break
                if attempt < max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))

        raise AiServiceError(
            f"AI extraction failed temporarily ({type(last_error).__name__ if last_error else 'unknown'}). "
            "Please retry or enter the transaction manually."
        )

    async def extract_receipt(
        self,
        *,
        file_bytes: bytes,
        mime_type: str,
        business_name: str,
        business_type: str,
        default_currency: str = "LKR",
    ) -> GeminiReceiptExtraction:
        """Extract structured receipt fields from an uploaded image or PDF."""
        prompt = _receipt_prompt(business_name, business_type, default_currency)
        contents = [
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ]
        return await self._generate_structured(
            operation="receipt_extraction",
            contents=contents,
            schema_cls=GeminiReceiptExtraction,
        )

    async def extract_text_transactions(
        self,
        *,
        text: str,
        business_name: str,
        business_type: str,
        default_currency: str = "LKR",
        reference_date: date | None = None,
    ) -> list[GeminiTextExtraction]:
        """Interpret natural-language input into one or more structured transaction proposals."""
        ref_date = reference_date or _today_sl()
        prompt = _text_prompt(
            text=text,
            business_name=business_name,
            business_type=business_type,
            default_currency=default_currency,
            reference_date=ref_date,
        )
        batch = await self._generate_structured(
            operation="text_extraction",
            contents=prompt,
            schema_cls=GeminiTextBatchExtraction,
        )
        if batch.transactions:
            return batch.transactions
        return [
            GeminiTextExtraction(
                needs_clarification=True,
                clarification_question="Could not identify a transaction. Please enter the amount and details manually.",
            )
        ]

    async def extract_text_transaction(
        self,
        *,
        text: str,
        business_name: str,
        business_type: str,
        default_currency: str = "LKR",
        reference_date: date | None = None,
    ) -> GeminiTextExtraction:
        """Interpret natural-language transaction text into a single structured proposal."""
        results = await self.extract_text_transactions(
            text=text,
            business_name=business_name,
            business_type=business_type,
            default_currency=default_currency,
            reference_date=reference_date,
        )
        return results[0]

    async def plan_assistant_tools(
        self,
        *,
        question: str,
        history: list[AssistantChatTurn],
        business_name: str,
        business_type: str,
        currency: str,
        reference_date: date | None = None,
    ) -> AssistantToolPlan:
        """Select which approved backend financial calculation tools to run."""
        ref_date = reference_date or _today_sl()
        history_text = "\n".join(
            f"{turn.role}: {turn.content}" for turn in history[-6:]
        )
        prompt = (
            f"You are the tool planner for BizMate AI Assistant serving '{business_name}' "
            f"({business_type}, currency: {currency}).\n"
            f"Today's local Sri Lanka date is {ref_date.isoformat()}.\n"
            "Select ONLY from these five approved backend tools:\n"
            "- get_total_sales(start_date, end_date)\n"
            "- get_total_expenses(start_date, end_date)\n"
            "- get_operating_result(start_date, end_date)\n"
            "- get_recent_transactions(limit, start_date, end_date)\n"
            "- get_expense_breakdown(start_date, end_date)\n\n"
            "Rules:\n"
            "1. Resolve relative time phrases like 'today', 'this week', 'this month', or 'last month' "
            "into exact YYYY-MM-DD start_date and end_date values relative to Today's date.\n"
            "2. If no date range is specified, leave start_date and end_date as null.\n"
            "3. Never invent SQL or write operations. Only select from the 5 tools above.\n"
            f"Recent conversation:\n{history_text or '(none)'}\n\n"
            f"Current question: {question}"
        )
        return await self._generate_structured(
            operation="assistant_plan",
            contents=prompt,
            schema_cls=AssistantToolPlan,
        )

    async def synthesize_assistant_answer(
        self,
        *,
        question: str,
        business_name: str,
        currency: str,
        tool_results_json: str,
        insights: list[str],
        insufficient_data: bool,
    ) -> AssistantSynthesizedReply:
        """Explain verified backend calculation results in clear natural language."""
        prompt = (
            f"You are BizMate AI Assistant for '{business_name}' (currency: {currency}).\n"
            "Answer the business owner's question using ONLY the verified backend results below.\n"
            "Strict rules:\n"
            "1. NEVER invent numbers, dates, categories, or transactions not present in Verified Results.\n"
            "2. If Verified Results show zero transactions or insufficient_data=true, state clearly "
            "that there are not enough recorded transactions yet for that period.\n"
            "3. Operating result means recorded sales minus recorded operating expenses — never call it statutory profit.\n"
            "4. Keep the answer concise, helpful, and easy for a small business owner to read.\n\n"
            f"User question: {question}\n"
            f"Insufficient data flag: {insufficient_data}\n"
            f"Verified Results JSON:\n{tool_results_json}\n\n"
            f"Verified Insights:\n{insights}"
        )
        return await self._generate_structured(
            operation="assistant_answer",
            contents=prompt,
            schema_cls=AssistantSynthesizedReply,
        )


def get_gemini_service(
    settings: Settings = Depends(get_settings),
) -> GeminiService:
    """FastAPI dependency returning a configured GeminiService."""
    return GeminiService(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
    )
