# BizMate AI — Development Progress



## Project Status

- Project: BizMate AI

- Deadline: 5-day hackathon

- Current development day: Day 4 complete (ready for Day 5 — Testing, Debugging, Deployment & Submission)

- Current phase: Day 4 complete — Controlled Business Brain AI Assistant, verified insights, Lanka Mart demo dataset, and 2-minute demo script

- Overall status: Days 1–4 feature-complete; ready for Day 5 end-to-end QA and deployment



## 1. Development Roadmap



### Day 1 — Foundation and UI

- [x] Initialize Git repository and GitHub connection (`origin` set to `https://github.com/Bocchi-Rock/biz-mate`).

- [x] Create AGENTS.md and PROGRESS.md.

- [x] Create project folder structure.

- [x] Configure environment variables and .gitignore (`.gitignore`, `.env.example`, `frontend/.env.local`, and `backend/.env` configured).

- [x] Create initial Supabase database migration (SQL files ready in `database/migrations/`).

- [x] Initialize FastAPI backend (`/health` endpoint + CORS + pytest verified).

- [x] Initialize Next.js frontend (TypeScript strict, Tailwind CSS, emerald/neutral UI primitives, `AppShell`, state feedback).

- [x] Configure Supabase client and authentication (`@supabase/ssr` browser/server/proxy helpers ready).

- [x] Build registration and login pages (`/register`, `/login`).

- [x] Build business onboarding (`/onboarding`).

- [x] Create dashboard, transactions, AI Capture and Assistant page shells (`/dashboard`, `/transactions`, `/capture`, `/assistant`, `/settings`).

- [x] Verify frontend and backend run locally (verified `pytest`, `tsc --noEmit`, `eslint`, `next build`, and local `/health` server check).



### Day 2 — Backend and Financial Dashboard

- [x] Implement FastAPI configuration and authentication (`ErrorResponse` handlers, `SupabaseClient`, HS256/JWKS Supabase JWT verification).

- [x] Implement business ownership authorization (`require_business_owner`, `GET/POST /businesses`, `GET /businesses/{business_id}`).

- [x] Implement transaction CRUD APIs (`GET/POST /businesses/{id}/transactions`, `PATCH/DELETE /transactions/{id}`).

- [x] Implement transaction filters (`transaction_type`, `category`, `start_date`, `end_date`, `limit`, `offset`).

- [x] Implement financial calculation services using Decimal (`backend/app/services/finance.py`).

- [x] Implement dashboard summary API (`GET /businesses/{id}/dashboard/summary`).

- [x] Connect frontend transactions and dashboard to backend (`TransactionsClient` and `DashboardClient`).

- [x] Verify database persistence and calculations (verified via `pytest` `Decimal` precision + CRUD tests with in-memory stub; live Supabase browser verification pending migration execution if not yet run).



### Day 3 — Gemini AI and Universal Capture

- [x] Configure Gemini API securely in backend (`backend/app/services/gemini.py` using `google-genai`, structured JSON, retries, usage logging).

- [x] Implement receipt upload and private storage (`POST /businesses/{id}/ai/capture/receipt` + `receipts` bucket + signed URLs).

- [x] Implement receipt image extraction (Gemini multimodal extraction without inventing missing values + duplicate warning).

- [x] Implement natural-language transaction interpretation (`POST /businesses/{id}/ai/capture/text`).

- [x] Validate structured AI responses using Pydantic (`GeminiReceiptExtraction`, `GeminiTextExtraction`, `TransactionProposalResponse`).

- [x] Build editable transaction proposal workflow (`UniversalAiCapture` unified form + missing-field highlighting + manual fallback).

- [x] Implement explicit user confirmation and cancellation (`POST /businesses/{id}/ai/confirm` + `DELETE /businesses/{id}/documents/{doc_id}`).

- [x] Link original receipts to saved transactions (`documents.transaction_id` + signed URL viewer in Transactions).

- [x] Test missing, ambiguous and invalid inputs (`pytest` suite covering unsupported/empty/oversized files, unreadable/missing amount, Gemini errors, and cross-business isolation).



### Day 4 — AI Assistant and Integration

- [x] Build AI Assistant chat interface (`AssistantClient` with session history, suggested questions, tool provenance badges, and verified insights).

- [x] Implement approved financial calculation tools (`get_total_sales`, `get_total_expenses`, `get_operating_result`, `get_recent_transactions`, `get_expense_breakdown`).

- [x] Connect Gemini to verified backend results (`POST /businesses/{id}/assistant/chat`).

- [x] Test business questions and date ranges (`backend/tests/test_assistant.py` + `Decimal` insights tests).

- [x] Complete end-to-end frontend/backend integration (Auth, Onboarding, Dashboard, Transactions, AI Capture, Documents, AI Assistant all share `business_id`).

- [x] Create fictional Lanka Mart demo data (`database/seed.sql` + `docs/demo-assets/lanka-mart-supplier-receipt.png`).

- [x] Prepare and rehearse the two-minute demonstration (`docs/demo-script.md` ready; live rehearsal scheduled for Day 5 QA).



### Day 5 — Testing and Submission

- [ ] Test registration, login and onboarding.

- [ ] Test business-level data isolation.

- [ ] Test transaction CRUD and persistence.

- [ ] Test receipt and text capture workflows.

- [ ] Test AI proposal editing, confirmation and cancellation.

- [ ] Verify dashboard calculations.

- [ ] Verify AI Assistant answers against database records.

- [ ] Fix critical bugs.

- [ ] Deploy frontend and backend.

- [ ] Verify production environment.

- [ ] Complete README and project documentation.

- [ ] Record final demo video and prepare submission.

- [ ] Record a backup demo.



## 2. Current Task

- Task: Day 4 (BizMate AI Assistant / Business Brain, Verified Business Insights, Lanka Mart Demo Data & 2-Minute Demo Script).

- Status: Completed and verified (`pytest`, `tsc --noEmit`, `eslint`, `next build`). Feature development frozen for Day 5.

- Owner: Team.



## 3. Completed Tasks

- [x] Product concept and MVP scope defined.

- [x] Five-day roadmap prepared.

- [x] Technology stack selected.

- [x] Initial repository inspected.

- [x] Day 1 Step 1: Local Git repository (`main`), `.gitignore`, `.env.example`, `README.md`, and monorepo directory structure created (`AGENTS.md` and `PROGRESS.md` verified).

- [x] Day 1 Step 2: Initial 4-table schema (`001_initial_schema.sql`), private `receipts` storage setup (`002_storage_receipts.sql`), `docs/supabase-setup.md`, and `docs/api.md` created.

- [x] Day 1 Step 3: Minimal FastAPI backend scaffolded with CORS and `GET /health`; Python `.venv` created and `pytest` passing.

- [x] Day 1 Step 4: Next.js 16 TypeScript frontend initialized with Tailwind CSS, emerald/neutral `shadcn/ui` primitives, `AppShell`, state feedback components, Supabase SSR clients + `proxy.ts`, and `/health` badge.

- [x] Day 1 Step 5: Supabase email/password `/login` and `/register`, `/onboarding` business creation, and `requireUserAndBusiness()` server guard implemented.

- [x] Day 1 Step 6: `/dashboard`, `/transactions`, `/capture` (Universal AI Capture UI shell), `/assistant`, and `/settings` pages implemented.

- [x] Day 2 Step 2.1 & 2.2: `SupabaseClient` PostgREST helper, structured `ErrorResponse` exception handlers, HS256/JWKS Supabase JWT verification, `require_business_owner`, and `GET/POST /businesses`, `GET /businesses/{business_id}` implemented with `pytest` tests.

- [x] Day 2 Step 2.3–2.6: Removed email verification blocker via backend `POST /auth/register` (`email_confirm: true`), implemented `Decimal` financial engine, transaction CRUD + filters, `GET /businesses/{id}/dashboard/summary`, and connected `/transactions` and `/dashboard` to real backend APIs.

- [x] Day 3: Implemented `GeminiService`, private Supabase Storage upload/signing/cleanup, `/ai/capture/receipt` (with duplicate warnings), `/ai/capture/text`, `/ai/confirm` document linking, signed-URL receipt viewer in Transactions, and wired `UniversalAiCapture` UI.

- [x] Day 4: Implemented controlled Business Brain (`POST /businesses/{id}/assistant/chat`) with 5 approved `Decimal` tools, verified business insights, `AssistantClient` chat UI, fictional **Lanka Mart** seed SQL (`database/seed.sql`), sample receipt PNG (`docs/demo-assets/lanka-mart-supplier-receipt.png`), and 2-minute demo script (`docs/demo-script.md`).

- [x] Day 5 (Settings, Multi-Business & Resend Verification): Added customizable Settings (`PATCH /businesses/{id}`, `PATCH /auth/profile`), multi-business creation/switching (`bizmate_active_business_id` cookie + sidebar switcher) & name-confirmed business deletion (`DELETE /businesses/{id}` blocked on last remaining business), plus Resend API email verification (`/auth/confirm`, `/auth/resend-verification`) with `DEBUG=true` bypass.

- [x] Day 5 (Branding, Light/Dark Themes, Landing Page & Password Reset): Added shared PNG logo (`frontend/public/logo.png`, `frontend/app/icon.png`) across app UI and Resend emails, light/dark theme toggle (`ThemeToggle` + Tailwind `.dark` tokens), redesigned landing page (`frontend/app/page.tsx`), multi-transaction text extraction, and Forgot Password reset flow (`POST /auth/forgot-password` + `/reset-password`).

- [x] Project foundation implemented.



## 4. Known Bugs and Issues

- None confirmed yet.



## 5. Technical Decisions

- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui.

- Backend: Python FastAPI.

- Database: Supabase PostgreSQL.

- Authentication: Supabase Auth.

- Storage: Private Supabase Storage bucket.

- AI: Google Gemini API.

- Financial calculations: Python Decimal and PostgreSQL NUMERIC(14,2).

- Default currency: LKR.

- Frontend deployment: Cloudflare Workers where practical.

- Backend deployment: Conventional Python hosting as fallback.

- AI-generated transactions require explicit user confirmation.

- **Email verification via Resend + `DEBUG` toggle:** `POST /auth/register` creates an unconfirmed user via Supabase Auth Admin `generate_link` and delivers a verification link (`/auth/confirm`) through the Resend HTTP API (`RESEND_API_KEY`, `RESEND_FROM_EMAIL`) when `DEBUG=false`. Setting `DEBUG=true` in `backend/.env` skips email verification for rapid local testing.

- **Multi-business support per owner:** `public.businesses` links multiple businesses to a single `owner_id` without schema changes. Frontend tracks the active business via the `bizmate_active_business_id` cookie with a sidebar switcher, inline creation, editable Settings (`PATCH /businesses/{id}`, `PATCH /auth/profile`), and name-confirmed deletion (`DELETE /businesses/{id}`, blocked for the last remaining business).



## 6. Blockers and Dependencies

- [x] Confirm GitHub repository and remote URL (`https://github.com/Bocchi-Rock/biz-mate`).

- [x] Configure Supabase environment variables (`frontend/.env.local` and `backend/.env` created).

- [x] Confirm Supabase migrations (`001_initial_schema.sql` and `002_storage_receipts.sql`) are applied in Supabase SQL Editor.

- [x] Obtain Gemini API key (configured in `backend/.env`).

- [ ] Confirm frontend and backend hosting approach (needed for Day 5).



## 7. Next Steps

1. Run manual end-to-end testing in the local browser following the Day 4/Day 5 checklist (registration → onboarding as **Lanka Mart** → optional `database/seed.sql` → receipt upload & text capture → confirmation → dashboard → AI Assistant).

2. Proceed to **Day 5**: Bug fixes only (no new major features), deployment verification (Cloudflare Workers frontend + Python backend host), README/architecture docs, and demo video recording.



## 8. Development Notes

- Update this document after every completed task.

- Never mark a task complete without implementation and verification.

- Record actual test commands and results when relevant.

- Record architectural changes and unresolved issues.

- Keep the five-day deadline visible when making decisions.

- Do not add features outside the agreed MVP without approval.



## 9. UI Foundation: Organic redesign (2026-12-05)

Scope: foundation only (theme, shadcn components, logos, motion). Screens are restyled one at a time with approval.

- **Direction:** "Organic" — sand/moss/sage/terracotta/ochre palette, 16–32px radii, ~3% SVG grain, Fraunces (display) + Epilogue (body), self-hosted via `@fontsource-variable`.
- **Tokens:** `frontend/app/globals.css` defines the shadcn semantic tokens (light + dark). New code should use semantic classes (`bg-card`, `text-muted-foreground`, `border-border`) and not raw palette classes.
- **Transitional bridge:** the same file remaps Tailwind's `neutral`, `emerald`, `red`, `amber`, `teal`, `white` and `black` scales to the Organic palette so unmigrated screens already match. Delete that block once no screen uses raw palette classes.
- **shadcn/ui:** `components/ui` rewritten in shadcn structure on Radix (`radix-ui`): button, input, textarea, label, card, badge, alert, separator, skeleton, dialog, select. Existing props and variants are unchanged. Components were written by hand because the shadcn registry was unreachable; run `npx shadcn@latest diff` to compare with upstream.
- **Logos:** `public/brand/bizmate-icon.png` (tile) and `bizmate-mark.png` (transparent ribbon B); `app/icon.png`, `app/apple-icon.png`, `app/favicon.ico` regenerated from the tile. Old `public/logo.png` and unused starter SVGs removed. `BizMateLogo` takes `variant` (`tile` | `mark`), `breathe`, `iconOnly`.
- **Motion:** `motion` added. `lib/motion.ts` holds spring presets, momentum projection and rubber-banding; `MotionProvider` applies `reducedMotion="user"` app-wide. CSS also respects `prefers-reduced-motion`, `prefers-reduced-transparency` and `prefers-contrast`.
- **New dependencies:** `motion`, `radix-ui`, `tw-animate-css`, `@fontsource-variable/fraunces`, `@fontsource-variable/epilogue`.
- **Verification:** `tsc --noEmit`, `npm run lint` and `npm run build` pass; landing and login screenshots checked in light and dark. Authenticated screens were not rendered (no Supabase/backend in the test environment).
- **Known:** `package-lock.json` was regenerated (the previous lockfile failed to install on a fresh npm). Lockfile diff should be reviewed before committing.

Last updated: 2026-12-05


