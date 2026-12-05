"""Protected AI receipt capture, text capture, and explicit confirmation endpoints."""

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.core.security import require_business_owner
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.ai import (
    GeminiTextExtraction,
    TransactionConfirmRequest,
    TransactionConfirmResponse,
    TransactionProposalResponse,
    TextCaptureRequest,
)
from app.schemas.business import BusinessResponse
from app.schemas.transaction import TransactionResponse
from app.services.gemini import GeminiService, get_gemini_service

router = APIRouter(tags=["ai-capture"])

MAX_RECEIPT_BYTES = 5 * 1024 * 1024  # 5 MB (matches Supabase Storage bucket limit)
ALLOWED_RECEIPT_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}
TWO_PLACES = Decimal("0.01")


def _normalize_mime_type(content_type: str | None) -> str:
    raw = (content_type or "").split(";")[0].strip().lower()
    if raw == "image/jpg":
        return "image/jpeg"
    return raw


def _sanitize_filename(filename: str | None) -> str:
    name = Path(filename or "receipt").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name).strip("._")
    return cleaned[:80] or "receipt"


@router.post(
    "/businesses/{business_id}/ai/capture/receipt",
    response_model=TransactionProposalResponse,
    summary="Upload a receipt, store privately, and extract an editable proposal via Gemini",
)
async def capture_receipt(
    file: UploadFile = File(...),
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
    gemini: GeminiService = Depends(get_gemini_service),
    settings: Settings = Depends(get_settings),
) -> TransactionProposalResponse:
    """Validate and store a receipt privately, extract fields via Gemini, and return a proposal."""
    mime_type = _normalize_mime_type(file.content_type)
    if mime_type not in ALLOWED_RECEIPT_MIME_TYPES:
        raise AppError(
            "Unsupported file format. Please upload a PNG, JPG, WebP, or PDF receipt.",
            status_code=status.HTTP_400_BAD_REQUEST,
            code="unsupported_file_type",
        )

    content = await file.read()
    if not content:
        raise AppError(
            "Uploaded file is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
            code="empty_file",
        )
    if len(content) > MAX_RECEIPT_BYTES:
        raise AppError(
            "Receipt file exceeds the 5 MB limit.",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            code="file_too_large",
        )

    document_id = str(uuid4())
    safe_name = _sanitize_filename(file.filename)
    object_path = f"{business.id}/{document_id}_{safe_name}"

    await supabase.upload_storage_object(
        bucket=settings.supabase_receipts_bucket,
        object_path=object_path,
        content=content,
        content_type=mime_type,
    )

    await supabase.insert(
        "documents",
        {
            "id": document_id,
            "business_id": business.id,
            "transaction_id": None,
            "file_path": object_path,
            "document_type": "receipt",
        },
    )

    try:
        extracted = await gemini.extract_receipt(
            file_bytes=content,
            mime_type=mime_type,
            business_name=business.business_name,
            business_type=business.business_type,
            default_currency=business.currency,
        )
    except Exception:
        # Clean up unconfirmed upload so the user can retry without orphan files
        await supabase.delete("documents", params={"id": f"eq.{document_id}"})
        await supabase.delete_storage_object(
            bucket=settings.supabase_receipts_bucket,
            object_path=object_path,
        )
        raise

    if extracted.document_type and extracted.document_type != "receipt":
        await supabase.update(
            "documents",
            params={"id": f"eq.{document_id}"},
            payload={"document_type": extracted.document_type[:50]},
        )

    duplicate_warning: str | None = None
    if extracted.total_amount is not None and extracted.receipt_date is not None:
        amt_str = str(extracted.total_amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
        matches = await supabase.select(
            "transactions",
            params=[
                ("business_id", f"eq.{business.id}"),
                ("amount", f"eq.{amt_str}"),
                ("transaction_date", f"eq.{extracted.receipt_date.isoformat()}"),
                ("limit", "1"),
            ],
        )
        if matches:
            existing = matches[0]
            duplicate_warning = (
                f"Possible duplicate receipt: a {existing['transaction_type']} of "
                f"{business.currency} {amt_str} on {existing['transaction_date']} "
                f"({existing['description']}) is already recorded."
            )

    clarification_question = extracted.clarification_question
    needs_clarification = bool(extracted.missing_fields) or not extracted.is_readable
    if not extracted.is_readable and not clarification_question:
        clarification_question = (
            "This image could not be read clearly as a receipt. "
            "Please upload a clearer photo or fill in the fields manually."
        )

    description = extracted.description
    if not description and extracted.merchant_name:
        description = f"Receipt from {extracted.merchant_name}"

    return TransactionProposalResponse(
        source="receipt",
        document_id=document_id,
        document_type=extracted.document_type,
        merchant_name=extracted.merchant_name,
        is_readable=extracted.is_readable,
        transaction_type=extracted.transaction_type,
        amount=(
            str(extracted.total_amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
            if extracted.total_amount is not None
            else None
        ),
        tax_amount=(
            str(extracted.tax_amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
            if extracted.tax_amount is not None
            else None
        ),
        currency=extracted.currency or business.currency,
        description=description,
        category=extracted.suggested_category,
        transaction_date=extracted.receipt_date,
        items=extracted.items,
        missing_fields=extracted.missing_fields,
        needs_clarification=needs_clarification,
        clarification_question=clarification_question,
        duplicate_warning=duplicate_warning,
    )


def _build_text_proposal(
    extracted: GeminiTextExtraction,
    default_currency: str,
) -> TransactionProposalResponse:
    return TransactionProposalResponse(
        source="text",
        is_readable=True,
        transaction_type=extracted.transaction_type,
        amount=(
            str(extracted.amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
            if extracted.amount is not None
            else None
        ),
        currency=extracted.currency or default_currency,
        description=extracted.description,
        category=extracted.suggested_category,
        transaction_date=extracted.transaction_date,
        missing_fields=extracted.missing_fields,
        needs_clarification=extracted.needs_clarification,
        clarification_question=extracted.clarification_question,
    )


@router.post(
    "/businesses/{business_id}/ai/capture/text",
    response_model=TransactionProposalResponse,
    summary="Interpret a natural-language transaction into one or more editable proposals via Gemini",
)
async def capture_text(
    payload: TextCaptureRequest,
    business: BusinessResponse = Depends(require_business_owner),
    gemini: GeminiService = Depends(get_gemini_service),
) -> TransactionProposalResponse:
    """Interpret plain-language business input via Gemini without saving to the ledger."""
    if hasattr(gemini, "extract_text_transactions"):
        extracted_list = await gemini.extract_text_transactions(
            text=payload.text,
            business_name=business.business_name,
            business_type=business.business_type,
            default_currency=business.currency,
        )
    else:
        single = await gemini.extract_text_transaction(
            text=payload.text,
            business_name=business.business_name,
            business_type=business.business_type,
            default_currency=business.currency,
        )
        extracted_list = [single]

    proposals = [_build_text_proposal(item, business.currency) for item in extracted_list]
    primary = proposals[0]
    if len(proposals) > 1:
        primary.additional_proposals = proposals[1:]
    return primary


@router.post(
    "/businesses/{business_id}/ai/confirm",
    response_model=TransactionConfirmResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Explicitly confirm an AI proposal and save it as a verified transaction",
)
async def confirm_ai_proposal(
    payload: TransactionConfirmRequest,
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
) -> TransactionConfirmResponse:
    """Persist a user-reviewed transaction proposal and link any uploaded receipt document."""
    doc_id_str: str | None = None
    if payload.document_id is not None:
        doc_id_str = str(payload.document_id)
        doc_rows = await supabase.select(
            "documents",
            params={"id": f"eq.{doc_id_str}", "select": "*", "limit": "1"},
        )
        if not doc_rows:
            raise NotFoundError("Referenced receipt document was not found.")
        doc = doc_rows[0]
        if doc["business_id"] != business.id:
            raise ForbiddenError("You do not have access to this document.")
        if doc.get("transaction_id") is not None:
            raise AppError(
                "This receipt document is already linked to a confirmed transaction.",
                status_code=status.HTTP_409_CONFLICT,
                code="conflict",
            )

    quantized_amount = str(payload.amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
    tx_row = await supabase.insert(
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
    transaction = TransactionResponse.model_validate(tx_row)

    if doc_id_str is not None:
        await supabase.update(
            "documents",
            params={"id": f"eq.{doc_id_str}"},
            payload={"transaction_id": transaction.id},
        )

    return TransactionConfirmResponse(
        transaction=transaction,
        linked_document_id=doc_id_str,
    )
