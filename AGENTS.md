\# BizMate AI — Agent Development Instructions



\## 1. Project Overview

BizMate AI is an AI-powered business operations and financial record-keeping assistant for Sri Lankan small businesses. Default currency: LKR.



Core workflow: Receipt photo or natural-language input → Gemini interpretation → editable transaction proposal → user confirmation → Supabase database → dashboard → AI-powered financial insights.



\## 2. MVP Scope

Must implement:

\- Supabase email/password authentication.

\- Business onboarding and profile.

\- Sales and expense CRUD.

\- Financial dashboard based on real database records.

\- Receipt image upload and Gemini extraction.

\- Natural-language transaction capture.

\- Editable proposal and explicit user confirmation.

\- AI assistant answering questions using approved backend calculation functions.



Do not add voice, inventory, payroll, customer management, invoicing, WhatsApp, multi-branch support or advanced accounting features unless explicitly approved.



\## 3. Technology Stack

\- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui.

\- Backend: Python FastAPI, Pydantic.

\- Database: Supabase PostgreSQL.

\- Authentication: Supabase Auth.

\- Storage: Supabase Storage, private receipt bucket.

\- AI: Google Gemini API through the backend.

\- Frontend hosting: Cloudflare Workers where practical.

\- Backend hosting: Cloudflare Python Workers only if compatible; otherwise use a conventional Python host.

\- Version control: Git and GitHub.



Keep frontend and backend separate. Develop locally first. Prefer simple, maintainable solutions.



\## 4. Initial Database Schema

Use only these initial tables unless an approved feature requires more:

\- profiles: id, full\_name, email, created\_at.

\- businesses: id, owner\_id, business\_name, business\_type, currency, created\_at.

\- transactions: id, business\_id, transaction\_type, amount, description, category, transaction\_date, created\_at.

\- documents: id, business\_id, transaction\_id, file\_path, document\_type, created\_at.



Use UUID primary keys, foreign keys, appropriate indexes and constraints. Store money using PostgreSQL NUMERIC(14,2). Use timezone-aware timestamps where appropriate. Apply Row Level Security and business ownership checks. Never apply destructive migrations without explicit approval.



\## 5. Financial Accuracy Rules

\- Use Python Decimal for monetary calculations.

\- Never use floating-point arithmetic for financial calculations.

\- Store amounts using PostgreSQL NUMERIC.

\- Never invent missing transaction values, dates or categories.

\- Validate all inputs using Pydantic.

\- Distinguish sales, expenses, operating result and cash movement.

\- Operating result for the MVP means recorded sales minus recorded operating expenses; do not label it statutory accounting profit.

\- Dashboard figures must come from actual database records.



\## 6. AI Rules

\- Call Gemini only from the backend.

\- Keep Gemini API keys server-side.

\- Request structured JSON and validate every response.

\- Represent missing or uncertain values explicitly.

\- Ask the user for clarification when information is ambiguous.

\- AI may propose financial transactions but must NEVER directly save confirmed financial records.

\- The user must review and explicitly confirm every proposed transaction before saving.

\- Never allow arbitrary AI-generated SQL.

\- AI assistant must use approved backend functions and verified database calculations only.



\## 7. Security

\- Never commit API keys, passwords, service-role keys or secrets.

\- Keep environment files out of Git.

\- Use .env.example with placeholders only.

\- Verify authentication and business ownership on every protected backend request.

\- Enforce Supabase RLS policies.

\- Use private receipt storage and validate uploaded files.

\- Protect transaction confirmation and document access.

\- Never expose Supabase service-role credentials in frontend code.



\## 8. Code Quality

\- Use TypeScript strict mode.

\- Use clear, reusable components and services.

\- Use Pydantic models for backend validation.

\- Keep API contracts documented and consistent.

\- Include loading, empty, success and error states.

\- Write tests for financial calculations, authorization and important workflows.

\- Avoid unnecessary dependencies and overengineering.

\- Do not replace working code without a clear reason.



\## 9. Development Workflow

\- Read this file before making changes.

\- Read the project roadmap and PROGRESS.md.

\- Inspect existing code before editing.

\- Work one task at a time.

\- Present an implementation plan and affected files before significant changes.

\- Wait for approval before significant implementation or destructive operations.

\- Test changes before marking tasks complete.

\- Update PROGRESS.md after each completed task.

\- Document changes to architecture, database schemas and API contracts.

\- Use Git feature branches and reviewable commits where practical.

\- Keep the main branch working.



\## 10. Five-Day Hackathon Priorities

Day 1: Project foundation, database design, authentication, onboarding and essential UI.

Day 2: FastAPI, transaction CRUD, financial calculations and dashboard.

Day 3: Gemini integration, receipt extraction, text capture and confirmation workflow.

Day 4: AI assistant, integration, demo data and demo preparation.

Day 5: Testing, bug fixes, deployment verification and submission.



Do not skip ahead. Day 5 is exclusively for testing, debugging, deployment verification and submission. If a technical issue threatens the deadline, choose the simplest reliable fallback.



\## 11. Communication

Before each task, explain the objective, implementation plan, affected files and dependencies. After implementation, report files changed, commands executed, test results, known issues and the next proposed task. Be honest about incomplete work. Never claim tests passed unless they were actually run.



Primary principle: Build a working BizMate AI MVP within five days. Prioritize simplicity, reliability, financial accuracy and a successful demonstration.

