"""Protected BizMate AI Assistant (Business Brain) API endpoint."""

from fastapi import APIRouter, Depends

from app.core.security import require_business_owner
from app.core.supabase import SupabaseClient, get_supabase_client
from app.schemas.assistant import AssistantChatRequest, AssistantChatResponse
from app.schemas.business import BusinessResponse
from app.schemas.transaction import TransactionResponse
from app.services.assistant import run_assistant_chat
from app.services.gemini import GeminiService, get_gemini_service

router = APIRouter(tags=["assistant"])


@router.post(
    "/businesses/{business_id}/assistant/chat",
    response_model=AssistantChatResponse,
    summary="Ask BizMate AI Assistant a business question backed by verified records",
)
async def chat_with_assistant(
    payload: AssistantChatRequest,
    business: BusinessResponse = Depends(require_business_owner),
    supabase: SupabaseClient = Depends(get_supabase_client),
    gemini: GeminiService = Depends(get_gemini_service),
) -> AssistantChatResponse:
    """Answer a user question using ONLY approved calculation tools on real database records."""
    rows = await supabase.select(
        "transactions",
        params=[
            ("business_id", f"eq.{business.id}"),
            ("select", "*"),
            ("order", "transaction_date.desc,created_at.desc"),
        ],
    )
    transactions = [TransactionResponse.model_validate(row) for row in rows]

    return await run_assistant_chat(
        request=payload,
        business=business,
        transactions=transactions,
        gemini=gemini,
    )
