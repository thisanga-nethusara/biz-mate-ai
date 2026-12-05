"""Tests for Gemini extraction schemas, private receipt storage, AI capture, and confirmation."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
import jwt

from app.core.config import Settings, get_settings
from app.core.supabase import get_supabase_client
from app.main import create_app
from app.schemas.ai import GeminiReceiptExtraction, GeminiTextExtraction
from app.services.gemini import AiServiceError, get_gemini_service

TEST_JWT_SECRET = "test-super-secret-jwt-key-at-least-32-chars"
USER_A_ID = "11111111-1111-1111-1111-111111111111"
USER_B_ID = "22222222-2222-2222-2222-222222222222"
BIZ_A_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
BIZ_B_ID = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


class FakeAiSupabase:
    """In-memory stub simulating PostgREST and private Storage operations."""

    def __init__(self) -> None:
        self.businesses: list[dict[str, Any]] = [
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
                "business_name": "Competitor Store",
                "business_type": "Retail",
                "currency": "LKR",
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        ]
        self.transactions: list[dict[str, Any]] = []
        self.documents: list[dict[str, Any]] = []
        self.storage: dict[str, bytes] = {}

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
            for key, val in pairs:
                if key == "id" and val.startswith("eq."):
                    rows = [r for r in rows if r["id"] == val[3:]]
            return rows

        if table == "transactions":
            rows = list(self.transactions)
            for key, val in pairs:
                if key == "business_id" and val.startswith("eq."):
                    rows = [r for r in rows if r["business_id"] == val[3:]]
                elif key == "amount" and val.startswith("eq."):
                    rows = [r for r in rows if r["amount"] == val[3:]]
                elif key == "transaction_date" and val.startswith("eq."):
                    rows = [r for r in rows if r["transaction_date"] == val[3:]]
            return rows

        if table == "documents":
            rows = list(self.documents)
            for key, val in pairs:
                if key == "id" and val.startswith("eq."):
                    rows = [r for r in rows if r["id"] == val[3:]]
                elif key == "business_id" and val.startswith("eq."):
                    rows = [r for r in rows if r["business_id"] == val[3:]]
            return rows

        return []

    async def insert(
        self,
        table: str,
        payload: dict[str, Any],
        *,
        upsert: bool = False,
        on_conflict: str | None = None,
    ) -> dict[str, Any]:
        if table == "documents":
            record = {
                "id": payload.get("id") or str(uuid4()),
                "business_id": payload["business_id"],
                "transaction_id": payload.get("transaction_id"),
                "file_path": payload["file_path"],
                "document_type": payload["document_type"],
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self.documents.append(record)
            return dict(record)

        if table == "transactions":
            record = {
                "id": str(uuid4()),
                "business_id": payload["business_id"],
                "transaction_type": payload["transaction_type"],
                "amount": payload["amount"],
                "description": payload["description"],
                "category": payload["category"],
                "transaction_date": payload["transaction_date"],
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self.transactions.append(record)
            return dict(record)

        return dict(payload)

    async def update(
        self,
        table: str,
        *,
        params: dict[str, str] | list[tuple[str, str]],
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        pairs = self._to_pairs(params)
        target_id = next((v[3:] for k, v in pairs if k == "id" and v.startswith("eq.")), None)
        rows = self.documents if table == "documents" else self.transactions
        updated = []
        for row in rows:
            if row["id"] == target_id:
                row.update(payload)
                updated.append(dict(row))
        return updated

    async def delete(
        self,
        table: str,
        *,
        params: dict[str, str] | list[tuple[str, str]],
    ) -> list[dict[str, Any]]:
        pairs = self._to_pairs(params)
        target_id = next((v[3:] for k, v in pairs if k == "id" and v.startswith("eq.")), None)
        if table == "documents":
            deleted = [r for r in self.documents if r["id"] == target_id]
            self.documents = [r for r in self.documents if r["id"] != target_id]
            return deleted
        return []

    async def upload_storage_object(
        self,
        *,
        bucket: str,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        self.storage[f"{bucket}/{object_path}"] = content
        return object_path

    async def create_signed_url(
        self,
        *,
        bucket: str,
        object_path: str,
        expires_in: int = 300,
    ) -> str:
        return f"https://example.supabase.co/storage/v1/object/sign/{bucket}/{object_path}?token=signed"

    async def delete_storage_object(self, *, bucket: str, object_path: str) -> None:
        self.storage.pop(f"{bucket}/{object_path}", None)


class FakeGeminiService:
    """Configurable stub replacing live Gemini API calls in unit tests."""

    def __init__(
        self,
        *,
        receipt_result: GeminiReceiptExtraction | None = None,
        text_result: GeminiTextExtraction | None = None,
        fail: bool = False,
    ) -> None:
        self.receipt_result = receipt_result
        self.text_result = text_result
        self.fail = fail

    async def extract_receipt(self, **kwargs: Any) -> GeminiReceiptExtraction:
        if self.fail:
            raise AiServiceError("Simulated Gemini failure")
        assert self.receipt_result is not None
        return self.receipt_result

    async def extract_text_transaction(self, **kwargs: Any) -> GeminiTextExtraction:
        if self.fail:
            raise AiServiceError("Simulated Gemini failure")
        assert self.text_result is not None
        return self.text_result


def _token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "email": "owner@lankamart.lk",
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


def _client(
    gemini_stub: FakeGeminiService | None = None,
) -> tuple[TestClient, FakeAiSupabase]:
    app = create_app()
    fake_db = FakeAiSupabase()
    settings = Settings(
        app_env="test",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        supabase_service_role_key="service-role-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: fake_db
    if gemini_stub is not None:
        app.dependency_overrides[get_gemini_service] = lambda: gemini_stub
    return TestClient(app), fake_db


def test_receipt_validation_rejects_unsupported_empty_and_oversized() -> None:
    """Unsupported mime types, empty files, and >5MB files are rejected cleanly."""
    client, _ = _client(FakeGeminiService())
    headers = {"Authorization": f"Bearer {_token(USER_A_ID)}"}

    bad_type = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/receipt",
        headers=headers,
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_type.status_code == 400
    assert bad_type.json()["code"] == "unsupported_file_type"

    empty = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/receipt",
        headers=headers,
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert empty.status_code == 400
    assert empty.json()["code"] == "empty_file"

    too_big = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/receipt",
        headers=headers,
        files={"file": ("huge.jpg", b"x" * (5 * 1024 * 1024 + 1), "image/jpeg")},
    )
    assert too_big.status_code == 413
    assert too_big.json()["code"] == "file_too_large"


def test_receipt_capture_proposes_without_saving_and_warns_duplicate() -> None:
    """Receipt upload stores private document, never saves transaction, and warns on duplicates."""
    extraction = GeminiReceiptExtraction(
        is_readable=True,
        transaction_type="expense",
        merchant_name="Ceylon Wholesale",
        receipt_date=date(2026, 12, 4),
        total_amount=Decimal("3000.00"),
        currency="LKR",
        description="Wholesale rice bags",
        suggested_category="Stock Purchase",
        document_type="receipt",
    )
    client, db = _client(FakeGeminiService(receipt_result=extraction))
    headers = {"Authorization": f"Bearer {_token(USER_A_ID)}"}

    # Pre-seed an existing matching transaction to trigger duplicate warning
    db.transactions.append(
        {
            "id": str(uuid4()),
            "business_id": BIZ_A_ID,
            "transaction_type": "expense",
            "amount": "3000.00",
            "description": "Earlier rice purchase",
            "category": "Stock Purchase",
            "transaction_date": "2026-12-04",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    resp = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/receipt",
        headers=headers,
        files={"file": ("receipt.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "receipt"
    assert body["amount"] == "3000.00"
    assert body["category"] == "Stock Purchase"
    assert body["document_id"] is not None
    assert "Possible duplicate receipt" in (body["duplicate_warning"] or "")
    # Crucial invariant: extraction never writes to transactions
    assert len(db.transactions) == 1
    assert len(db.documents) == 1
    assert db.documents[0]["transaction_id"] is None
    assert len(db.storage) == 1


def test_gemini_failure_cleans_up_unlinked_receipt() -> None:
    """If Gemini extraction fails, the uploaded receipt and document row are cleaned up."""
    client, db = _client(FakeGeminiService(fail=True))
    headers = {"Authorization": f"Bearer {_token(USER_A_ID)}"}

    resp = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/receipt",
        headers=headers,
        files={"file": ("receipt.jpg", b"fake-jpeg", "image/jpeg")},
    )
    assert resp.status_code == 502
    assert resp.json()["code"] == "ai_service_error"
    assert len(db.documents) == 0
    assert len(db.storage) == 0


def test_text_capture_missing_amount_asks_for_clarification() -> None:
    """Ambiguous text without amount returns null amount and needs_clarification=True."""
    extraction = GeminiTextExtraction(
        transaction_type="sale",
        amount=None,
        currency="LKR",
        description="Sold groceries",
        suggested_category="Product Sales",
        transaction_date=date(2026, 12, 4),
        clarification_question="What was the total sale amount in LKR?",
    )
    client, db = _client(FakeGeminiService(text_result=extraction))
    headers = {"Authorization": f"Bearer {_token(USER_A_ID)}"}

    resp = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/text",
        headers=headers,
        json={"text": "I sold groceries today"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["amount"] is None
    assert body["needs_clarification"] is True
    assert "amount" in body["missing_fields"]
    assert len(db.transactions) == 0


def test_confirm_proposal_links_document_and_enforces_ownership() -> None:
    """Explicit confirmation saves transaction, links document, and blocks cross-business access."""
    extraction = GeminiReceiptExtraction(
        is_readable=True,
        transaction_type="expense",
        merchant_name="CEB",
        receipt_date=date(2026, 12, 4),
        total_amount=Decimal("1500.00"),
        currency="LKR",
        description="Electricity bill",
        suggested_category="Electricity",
    )
    client, db = _client(FakeGeminiService(receipt_result=extraction))
    headers_a = {"Authorization": f"Bearer {_token(USER_A_ID)}"}
    headers_b = {"Authorization": f"Bearer {_token(USER_B_ID)}"}

    capture = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/receipt",
        headers=headers_a,
        files={"file": ("ceb.png", b"png-bytes", "image/png")},
    )
    doc_id = capture.json()["document_id"]

    # User B cannot confirm or sign URL for User A's document
    assert (
        client.post(
            f"/businesses/{BIZ_B_ID}/ai/confirm",
            headers=headers_b,
            json={
                "transaction_type": "expense",
                "amount": "1500.00",
                "description": "Hijacked",
                "category": "Electricity",
                "transaction_date": "2026-12-04",
                "document_id": doc_id,
            },
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/businesses/{BIZ_A_ID}/documents/{doc_id}/url",
            headers=headers_b,
        ).status_code
        == 403
    )

    # User A confirms and links document
    confirm = client.post(
        f"/businesses/{BIZ_A_ID}/ai/confirm",
        headers=headers_a,
        json={
            "transaction_type": "expense",
            "amount": "1500.00",
            "description": "CEB electricity bill",
            "category": "Electricity",
            "transaction_date": "2026-12-04",
            "document_id": doc_id,
        },
    )
    assert confirm.status_code == 201
    confirmed_tx_id = confirm.json()["transaction"]["id"]
    assert confirm.json()["linked_document_id"] == doc_id
    assert db.documents[0]["transaction_id"] == confirmed_tx_id

    # Signed URL works for owning business
    signed = client.get(
        f"/businesses/{BIZ_A_ID}/documents/{doc_id}/url",
        headers=headers_a,
    )
    assert signed.status_code == 200
    assert "signed_url" in signed.json()

    # Confirmed linked document cannot be discarded
    discard_linked = client.delete(
        f"/businesses/{BIZ_A_ID}/documents/{doc_id}",
        headers=headers_a,
    )
    assert discard_linked.status_code == 409

    # Re-confirming the same document_id is blocked
    reconfirm = client.post(
        f"/businesses/{BIZ_A_ID}/ai/confirm",
        headers=headers_a,
        json={
            "transaction_type": "expense",
            "amount": "1500.00",
            "description": "Duplicate confirm",
            "category": "Electricity",
            "transaction_date": "2026-12-04",
            "document_id": doc_id,
        },
    )
    assert reconfirm.status_code == 409


def test_text_capture_extracts_multiple_transactions() -> None:
    """Multi-transaction text input returns primary proposal plus additional_proposals."""

    class BatchFakeGemini(FakeGeminiService):
        async def extract_text_transactions(self, **kwargs: Any) -> list[GeminiTextExtraction]:
            return [
                GeminiTextExtraction(
                    transaction_type="sale",
                    amount=Decimal("12500.00"),
                    currency="LKR",
                    description="Sold groceries",
                    suggested_category="Product Sales",
                    transaction_date=date(2026, 12, 4),
                ),
                GeminiTextExtraction(
                    transaction_type="expense",
                    amount=Decimal("2000.00"),
                    currency="LKR",
                    description="Paid for electricity",
                    suggested_category="Electricity",
                    transaction_date=date(2026, 12, 4),
                ),
            ]

    client, _ = _client(BatchFakeGemini())
    resp = client.post(
        f"/businesses/{BIZ_A_ID}/ai/capture/text",
        headers={"Authorization": f"Bearer {_token(USER_A_ID)}"},
        json={"text": "I sold groceries worth 12,500 rupees today. and paid 2,000 rupees for electricity"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["transaction_type"] == "sale"
    assert body["amount"] == "12500.00"
    assert len(body["additional_proposals"]) == 1
    assert body["additional_proposals"][0]["transaction_type"] == "expense"
    assert body["additional_proposals"][0]["amount"] == "2000.00"
    assert body["additional_proposals"][0]["category"] == "Electricity"
