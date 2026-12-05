"""Tests for BizMate AI Assistant (Business Brain) tools, insights, and authorization."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient
import jwt
from pydantic import ValidationError
import pytest

from app.core.config import Settings, get_settings
from app.core.supabase import get_supabase_client
from app.main import create_app
from app.schemas.assistant import (
    AssistantSynthesizedReply,
    AssistantToolCall,
    AssistantToolPlan,
)
from app.schemas.business import BusinessResponse
from app.schemas.transaction import TransactionResponse
from app.services.assistant import generate_business_insights
from app.services.gemini import get_gemini_service

TEST_JWT_SECRET = "test-super-secret-jwt-key-at-least-32-chars"
USER_A_ID = "11111111-1111-1111-1111-111111111111"
USER_B_ID = "22222222-2222-2222-2222-222222222222"
BIZ_A_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
BIZ_B_ID = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


class FakeAssistantSupabase:
    """In-memory business + transaction repository for assistant tests."""

    def __init__(self, transactions: list[dict[str, Any]] | None = None) -> None:
        self.businesses = [
            {
                "id": BIZ_A_ID,
                "owner_id": USER_A_ID,
                "business_name": "Lanka Mart",
                "business_type": "Retail / Grocery Shop",
                "currency": "LKR",
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            {
                "id": BIZ_B_ID,
                "owner_id": USER_B_ID,
                "business_name": "Other Mart",
                "business_type": "Retail",
                "currency": "LKR",
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        ]
        self.transactions = list(transactions or [])

    @staticmethod
    def _to_pairs(
        params: dict[str, str] | list[tuple[str, str]] | None,
    ) -> list[tuple[str, str]]:
        if params is None:
            return []
        if isinstance(params, dict):
            return list(params.items())
        return list(params)

    async def select(
        self,
        table: str,
        *,
        params: dict[str, str] | list[tuple[str, str]] | None = None,
    ) -> list[dict[str, Any]]:
        pairs = self._to_pairs(params)
        if table == "businesses":
            rows = list(self.businesses)
            for k, v in pairs:
                if k == "id" and v.startswith("eq."):
                    rows = [r for r in rows if r["id"] == v[3:]]
            return rows
        if table == "transactions":
            rows = list(self.transactions)
            for k, v in pairs:
                if k == "business_id" and v.startswith("eq."):
                    rows = [r for r in rows if r["business_id"] == v[3:]]
            return rows
        return []


class FakeAssistantGemini:
    """Deterministic stub verifying tool results passed to Gemini synthesis."""

    def __init__(self, plan: AssistantToolPlan) -> None:
        self.plan = plan
        self.last_tool_results_json: str = ""
        self.last_insufficient_data: bool = False

    async def plan_assistant_tools(self, **kwargs: Any) -> AssistantToolPlan:
        return self.plan

    async def synthesize_assistant_answer(
        self,
        *,
        tool_results_json: str,
        insufficient_data: bool,
        **kwargs: Any,
    ) -> AssistantSynthesizedReply:
        self.last_tool_results_json = tool_results_json
        self.last_insufficient_data = insufficient_data
        return AssistantSynthesizedReply(
            answer=f"Verified summary generated from {len(self.plan.tools)} tool(s)."
        )


def _token(user_id: str) -> str:
    return jwt.encode(
        {
            "sub": user_id,
            "email": "owner@lankamart.lk",
            "role": "authenticated",
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def _build_client(
    transactions: list[dict[str, Any]],
    plan: AssistantToolPlan,
) -> tuple[TestClient, FakeAssistantGemini]:
    app = create_app()
    fake_db = FakeAssistantSupabase(transactions=transactions)
    fake_gemini = FakeAssistantGemini(plan=plan)
    settings = Settings(
        app_env="test",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        supabase_service_role_key="service-role-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: fake_db
    app.dependency_overrides[get_gemini_service] = lambda: fake_gemini
    return TestClient(app), fake_gemini


def test_unapproved_tool_name_is_rejected_by_schema() -> None:
    """AssistantToolPlan must reject arbitrary SQL or non-approved tool names."""
    with pytest.raises(ValidationError):
        AssistantToolPlan(
            tools=[AssistantToolCall(tool_name="execute_sql")]  # type: ignore[arg-type]
        )


def test_assistant_handles_empty_ledger_without_inventing_data() -> None:
    """Empty business records return insufficient_data=True directly."""
    plan = AssistantToolPlan(tools=[AssistantToolCall(tool_name="get_total_sales")])
    client, _ = _build_client(transactions=[], plan=plan)

    resp = client.post(
        f"/businesses/{BIZ_A_ID}/assistant/chat",
        headers={"Authorization": f"Bearer {_token(USER_A_ID)}"},
        json={"question": "How much did I sell today?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["insufficient_data"] is True
    assert body["tools_used"] == []
    assert body["insights"] == []


def test_assistant_executes_approved_decimal_tools_and_blocks_other_users() -> None:
    """Assistant calculates verified Decimal totals for scoped dates and enforces 403 isolation."""
    sample_txs = [
        {
            "id": "tx-1",
            "business_id": BIZ_A_ID,
            "transaction_type": "sale",
            "amount": "15000.00",
            "description": "Morning grocery sales",
            "category": "Product Sales",
            "transaction_date": "2026-12-04",
            "created_at": "2026-12-04T09:00:00+00:00",
        },
        {
            "id": "tx-2",
            "business_id": BIZ_A_ID,
            "transaction_type": "expense",
            "amount": "22000.00",
            "description": "Wholesale rice stock",
            "category": "Stock Purchase",
            "transaction_date": "2026-12-03",
            "created_at": "2026-12-03T10:00:00+00:00",
        },
        {
            "id": "tx-other",
            "business_id": BIZ_B_ID,
            "transaction_type": "sale",
            "amount": "999999.00",
            "description": "Other business sale",
            "category": "Product Sales",
            "transaction_date": "2026-12-04",
            "created_at": "2026-12-04T11:00:00+00:00",
        },
    ]
    plan = AssistantToolPlan(
        tools=[
            AssistantToolCall(
                tool_name="get_operating_result",
                start_date=date(2026, 12, 1),
                end_date=date(2026, 12, 31),
            ),
            AssistantToolCall(tool_name="get_expense_breakdown"),
        ]
    )
    client, fake_gemini = _build_client(transactions=sample_txs, plan=plan)

    # Cross-business access is blocked
    forbidden = client.post(
        f"/businesses/{BIZ_B_ID}/assistant/chat",
        headers={"Authorization": f"Bearer {_token(USER_A_ID)}"},
        json={"question": "What are their sales?"},
    )
    assert forbidden.status_code == 403

    # Owning business gets exact Decimal results (never leaks BIZ_B_ID's 999999.00)
    resp = client.post(
        f"/businesses/{BIZ_A_ID}/assistant/chat",
        headers={"Authorization": f"Bearer {_token(USER_A_ID)}"},
        json={"question": "What is my operating result and biggest expense this month?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["insufficient_data"] is False
    assert len(body["tools_used"]) == 2
    assert body["tools_used"][0]["result"]["total_sales"] == "15000.00"
    assert body["tools_used"][0]["result"]["total_expenses"] == "22000.00"
    assert body["tools_used"][0]["result"]["operating_result"] == "-7000.00"
    assert body["tools_used"][1]["result"]["categories"][0]["category"] == "Stock Purchase"
    assert "999999" not in fake_gemini.last_tool_results_json


def test_generate_business_insights_requires_supporting_data() -> None:
    """Insights compare periods and categories accurately when supporting data exists."""
    business = BusinessResponse(
        id=BIZ_A_ID,
        owner_id=USER_A_ID,
        business_name="Lanka Mart",
        business_type="Retail",
        currency="LKR",
        created_at=datetime(2026, 11, 1, tzinfo=timezone.utc),
    )
    txs = [
        TransactionResponse(
            id="1",
            business_id=BIZ_A_ID,
            transaction_type="sale",
            amount=Decimal("20000.00"),
            description="November sales",
            category="Product Sales",
            transaction_date=date(2026, 11, 27),
            created_at=datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc),
        ),
        TransactionResponse(
            id="2",
            business_id=BIZ_A_ID,
            transaction_type="sale",
            amount=Decimal("10000.00"),
            description="December sales",
            category="Product Sales",
            transaction_date=date(2026, 12, 4),
            created_at=datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc),
        ),
        TransactionResponse(
            id="3",
            business_id=BIZ_A_ID,
            transaction_type="expense",
            amount=Decimal("15000.00"),
            description="Stock purchase",
            category="Stock Purchase",
            transaction_date=date(2026, 12, 4),
            created_at=datetime(2026, 12, 4, 11, 0, tzinfo=timezone.utc),
        ),
    ]

    insights = generate_business_insights(
        business, txs, reference_date=date(2026, 12, 4)
    )
    assert any("higher than your recorded sales" in item for item in insights)
    assert any("largest expense category is Stock Purchase" in item for item in insights)
    assert any("sales have decreased this month" in item for item in insights)
