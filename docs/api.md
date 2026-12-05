# BizMate AI — API Contract

Base URL (local development): `http://localhost:8000`
Interactive OpenAPI docs: `http://localhost:8000/docs`

## Consistent Error Contract

All HTTP, validation, authentication, and authorization errors return:

```json
{
  "status_code": 401,
  "code": "unauthorized",
  "detail": "Missing Bearer authentication token.",
  "errors": null
}
```

## Public Endpoints

### `GET /health`
Verifies backend service availability and environment readiness.

### `POST /auth/register`
Creates a Supabase Auth user and `profiles` row. When `DEBUG=true`, marks the user confirmed immediately; when `DEBUG=false`, generates a signup token and sends a verification email via Resend pointing to `/auth/confirm`.

### `POST /auth/resend-verification`
Resends an email verification link via Resend for an unconfirmed account (no-op when `DEBUG=true`).

### `POST /auth/forgot-password`
Generates a Supabase `recovery` token and sends a branded password reset email via Resend pointing to `/auth/confirm?type=recovery&next=/reset-password`.

## Protected Endpoints (Require `Authorization: Bearer <supabase_access_token>`)

### Owner Profile
- `GET /auth/me` — Returns the authenticated owner's profile (`id`, `full_name`, `email`).
- `PATCH /auth/profile` — Updates the owner's `full_name` in `profiles` and Supabase Auth metadata.

### Businesses
- `GET /businesses` — Lists all businesses owned by the authenticated user.
- `POST /businesses` — Creates a business (`owner_id` derived strictly from JWT; supports multiple businesses per owner).
- `GET /businesses/{business_id}` — Retrieves a single business after ownership check.
- `PATCH /businesses/{business_id}` — Updates `business_name`, `business_type`, or `currency` after ownership check.
- `DELETE /businesses/{business_id}` — Deletes a business and cleans up stored receipt objects (blocked if owner has only 1 business).

### Transactions & Dashboard
- `GET /businesses/{business_id}/transactions` — Lists transactions (`transaction_type`, `category`, `start_date`, `end_date`, `limit`, `offset`).
- `POST /businesses/{business_id}/transactions` — Creates a confirmed sale or expense.
- `PATCH /transactions/{transaction_id}` — Partially updates a transaction after parent business ownership check.
- `DELETE /transactions/{transaction_id}` — Deletes a transaction after parent business ownership check.
- `GET /businesses/{business_id}/dashboard/summary` — Real `Decimal` summary (`total_sales`, `total_expenses`, `operating_result`, `transaction_count`, `recent_transactions`, `daily_series`, `monthly_series`, `expense_breakdown`).

### Universal AI Capture & Documents (Day 3)
- `POST /businesses/{business_id}/ai/capture/receipt` — Multipart upload (`PNG`, `JPG`, `WebP`, `PDF` up to 5 MB). Stores privately in `receipts` bucket, inserts unlinked `documents` row, extracts structured proposal via Gemini, checks for possible duplicates, and **never** writes to `transactions`.
- `POST /businesses/{business_id}/ai/capture/text` — Accepts `{"text": "..."}` and returns a structured `TransactionProposalResponse` with explicit `missing_fields` / `clarification_question` if ambiguous.
- `POST /businesses/{business_id}/ai/confirm` — Explicit user confirmation endpoint. Validates proposal, persists confirmed transaction in `transactions`, and links `document_id` if provided.
- `GET /businesses/{business_id}/documents` — Lists document metadata for the business.
- `GET /businesses/{business_id}/documents/{document_id}/url` — Returns a 5-minute signed URL for viewing a private receipt.
- `DELETE /businesses/{business_id}/documents/{document_id}` — Discards an unlinked receipt when cancelling a proposal.

### AI Assistant / Business Brain (Day 4)
- `POST /businesses/{business_id}/assistant/chat` — Accepts `{"question": "...", "history": [...]}`. Gemini selects from 5 approved calculation tools (`get_total_sales`, `get_total_expenses`, `get_operating_result`, `get_recent_transactions`, `get_expense_breakdown`), backend executes them with `Decimal` on verified database records, generates factual insights, and returns a grounded answer plus `tools_used`, `insights`, and `insufficient_data`.
