"""Tests for transaction CRUD, filters, authorization, dashboard summary, and MVP registration."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
import jwt

from app.core.config import Settings, get_settings
from app.core.supabase import get_supabase_client
from app.main import create_app

TEST_JWT_SECRET = "test-super-secret-jwt-key-at-least-32-chars"
USER_A_ID = "11111111-1111-1111-1111-111111111111"
USER_B_ID = "22222222-2222-2222-2222-222222222222"
BIZ_A_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
BIZ_B_ID = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


class FakeLedgerSupabase:
    """In-memory PostgREST/Auth Admin stub supporting businesses, transactions, and users."""

    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        self.profiles: dict[str, dict[str, Any]] = {}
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
                "business_name": "Competitor Mart",
                "business_type": "Retail",
                "currency": "LKR",
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        ]
        self.transactions: list[dict[str, Any]] = []

    async def create_confirmed_user(
        self, *, email: str, password: str, full_name: str
    ) -> dict[str, Any]:
        user_id = str(uuid4())
        user = {
            "id": user_id,
            "email": email,
            "user_metadata": {"full_name": full_name},
        }
        self.users[email] = user
        return user

    @staticmethod
    def _to_pairs(params: dict[str, str] | list[tuple[str, str]] | None) -> list[tuple[str, str]]:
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
                elif key == "owner_id" and val.startswith("eq."):
                    rows = [r for r in rows if r["owner_id"] == val[3:]]
            return rows

        if table == "transactions":
            rows = list(self.transactions)
            for key, val in pairs:
                if key == "id" and val.startswith("eq."):
                    rows = [r for r in rows if r["id"] == val[3:]]
                elif key == "business_id" and val.startswith("eq."):
                    rows = [r for r in rows if r["business_id"] == val[3:]]
                elif key == "transaction_type" and val.startswith("eq."):
                    rows = [r for r in rows if r["transaction_type"] == val[3:]]
                elif key == "category" and val.startswith("eq."):
                    rows = [r for r in rows if r["category"] == val[3:]]
                elif key == "transaction_date" and val.startswith("gte."):
                    rows = [r for r in rows if r["transaction_date"] >= val[4:]]
                elif key == "transaction_date" and val.startswith("lte."):
                    rows = [r for r in rows if r["transaction_date"] <= val[4:]]
            rows.sort(key=lambda r: (r["transaction_date"], r["created_at"]), reverse=True)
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
        if table == "profiles":
            self.profiles[payload["id"]] = dict(payload)
            return dict(payload)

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
            return record

        return dict(payload)

    async def update(
        self,
        table: str,
        *,
        params: dict[str, str] | list[tuple[str, str]],
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if table != "transactions":
            return []
        pairs = self._to_pairs(params)
        target_id = next((v[3:] for k, v in pairs if k == "id" and v.startswith("eq.")), None)
        updated: list[dict[str, Any]] = []
        for row in self.transactions:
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
        if table != "transactions":
            return []
        pairs = self._to_pairs(params)
        target_id = next((v[3:] for k, v in pairs if k == "id" and v.startswith("eq.")), None)
        deleted = [r for r in self.transactions if r["id"] == target_id]
        self.transactions = [r for r in self.transactions if r["id"] != target_id]
        return deleted


def _token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "email": "owner@lankamart.lk",
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


def _client(*, debug: bool = True) -> tuple[TestClient, FakeLedgerSupabase]:
    app = create_app()
    fake_db = FakeLedgerSupabase()
    settings = Settings(
        app_env="test",
        debug=debug,
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        supabase_service_role_key="service-role-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_supabase_client] = lambda: fake_db
    return TestClient(app), fake_db


def test_register_creates_confirmed_user_without_email_verification() -> None:
    """POST /auth/register creates a confirmed user and profile row."""
    client, db = _client()
    resp = client.post(
        "/auth/register",
        json={
            "full_name": "Kasun Perera",
            "email": "Kasun@LankaMart.lk",
            "password": "password123",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "kasun@lankamart.lk"
    assert body["full_name"] == "Kasun Perera"
    assert body["id"] in db.profiles


def test_transaction_crud_filters_and_dashboard_summary() -> None:
    """Full transaction lifecycle updates dashboard summary with Decimal accuracy."""
    client, _ = _client()
    headers = {"Authorization": f"Bearer {_token(USER_A_ID)}"}

    # Create a sale and two expenses
    sale_resp = client.post(
        f"/businesses/{BIZ_A_ID}/transactions",
        headers=headers,
        json={
            "transaction_type": "sale",
            "amount": "12500.50",
            "description": "Daily grocery sales",
            "category": "Product Sales",
            "transaction_date": "2026-12-04",
        },
    )
    assert sale_resp.status_code == 201
    sale_id = sale_resp.json()["id"]
    assert sale_resp.json()["amount"] == "12500.50"

    exp1 = client.post(
        f"/businesses/{BIZ_A_ID}/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "amount": "3000.25",
            "description": "Supplier rice stock",
            "category": "Stock Purchase",
            "transaction_date": "2026-12-03",
        },
    )
    assert exp1.status_code == 201

    exp2 = client.post(
        f"/businesses/{BIZ_A_ID}/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "amount": "1500.00",
            "description": "CEB electricity bill",
            "category": "Electricity",
            "transaction_date": "2026-12-04",
        },
    )
    assert exp2.status_code == 201
    exp2_id = exp2.json()["id"]

    # Filter by type + date range
    filtered = client.get(
        f"/businesses/{BIZ_A_ID}/transactions?transaction_type=expense&start_date=2026-12-04&end_date=2026-12-04",
        headers=headers,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["id"] == exp2_id

    # Patch expense amount
    patched = client.patch(
        f"/transactions/{exp2_id}",
        headers=headers,
        json={"amount": "2000.00"},
    )
    assert patched.status_code == 200
    assert patched.json()["amount"] == "2000.00"

    # Dashboard summary reflects real records
    summary_resp = client.get(
        f"/businesses/{BIZ_A_ID}/dashboard/summary",
        headers=headers,
    )
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["total_sales"] == "12500.50"
    assert summary["total_expenses"] == "5000.25"
    assert summary["operating_result"] == "7500.25"
    assert summary["transaction_count"] == 3
    assert len(summary["expense_breakdown"]) == 2

    # Delete sale and re-check summary
    del_resp = client.delete(f"/transactions/{sale_id}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    after_del = client.get(
        f"/businesses/{BIZ_A_ID}/dashboard/summary",
        headers=headers,
    )
    assert after_del.json()["total_sales"] == "0.00"
    assert after_del.json()["operating_result"] == "-5000.25"


def test_transaction_authorization_and_validation() -> None:
    """Cross-business transaction access is forbidden (403) and invalid amounts fail (422)."""
    client, _ = _client()
    headers_a = {"Authorization": f"Bearer {_token(USER_A_ID)}"}
    headers_b = {"Authorization": f"Bearer {_token(USER_B_ID)}"}

    # User A cannot list or create on User B's business
    assert (
        client.get(f"/businesses/{BIZ_B_ID}/transactions", headers=headers_a).status_code
        == 403
    )
    assert (
        client.post(
            f"/businesses/{BIZ_B_ID}/transactions",
            headers=headers_a,
            json={
                "transaction_type": "sale",
                "amount": "100.00",
                "description": "Unauthorized",
                "category": "Product Sales",
                "transaction_date": "2026-12-04",
            },
        ).status_code
        == 403
    )

    # User B creates a transaction; User A cannot edit or delete it
    created = client.post(
        f"/businesses/{BIZ_B_ID}/transactions",
        headers=headers_b,
        json={
            "transaction_type": "sale",
            "amount": "500.00",
            "description": "Competitor sale",
            "category": "Product Sales",
            "transaction_date": "2026-12-04",
        },
    )
    tx_b_id = created.json()["id"]

    assert (
        client.patch(
            f"/transactions/{tx_b_id}",
            headers=headers_a,
            json={"amount": "1.00"},
        ).status_code
        == 403
    )
    assert client.delete(f"/transactions/{tx_b_id}", headers=headers_a).status_code == 403

    # Negative/zero amount and mismatched category return 422
    assert (
        client.post(
            f"/businesses/{BIZ_A_ID}/transactions",
            headers=headers_a,
            json={
                "transaction_type": "sale",
                "amount": "-10.00",
                "description": "Invalid",
                "category": "Product Sales",
                "transaction_date": "2026-12-04",
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/businesses/{BIZ_A_ID}/transactions",
            headers=headers_a,
            json={
                "transaction_type": "sale",
                "amount": "100.00",
                "description": "Wrong category",
                "category": "Electricity",
                "transaction_date": "2026-12-04",
            },
        ).status_code
        == 422
    )
