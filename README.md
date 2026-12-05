# BizMate AI

AI-powered business operations and financial record-keeping assistant for Sri Lankan small businesses! (default currency: `LKR`).

## Core Workflow

1. Upload a receipt photo or enter a transaction in natural language.
2. Backend sends the input to Google Gemini and validates a structured proposal.
3. User reviews, edits, and explicitly confirms the transaction.
4. Confirmed record is persisted in Supabase PostgreSQL (`NUMERIC(14,2)`).
5. Dashboard metrics and charts update from real database calculations.
6. BizMate AI Assistant answers business questions using approved backend calculation functions.

## Tech Stack

- **Frontend:** Next.js, TypeScript (strict), Tailwind CSS, shadcn/ui (target host: Cloudflare Workers)
- **Backend:** Python FastAPI, Pydantic, `Decimal` financial math (target host: Cloudflare Python Workers if compatible, otherwise conventional Python host)
- **Database, Auth & Storage:** Supabase PostgreSQL, Supabase Auth, Supabase Private Storage
- **AI:** Google Gemini API (server-side only)

## Repository Structure

```text
bizmate-ai/
├── frontend/          # Next.js TypeScript application
├── backend/           # FastAPI service & tests
├── database/          # SQL migrations and seed scripts
├── docs/              # Architecture, API contracts, and demo script
├── .env.example       # Environment variable placeholders
├── AGENTS.md          # Permanent engineering and AI safety rules
├── PROGRESS.md        # Daily progress, decisions, and blockers
└── README.md
```

## Setup (Local Development)

Setup instructions will be expanded as each day's deliverables are implemented. See [.env.example](.env.example) for required environment variables and [PROGRESS.md](PROGRESS.md) for current development status.
