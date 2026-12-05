# Supabase Setup Guide

Follow these steps to configure Supabase for local development without exposing secrets in Git.

## 1. Create the Supabase Project

1. Sign in to Supabase and create a new project (e.g., `bizmate-ai-dev`).
2. Under **Authentication → Providers → Email**, ensure **Email** sign-in is enabled.
   - For fast hackathon local testing, you may optionally disable **Confirm email** under **Authentication → Providers → Email** so newly registered users can immediately onboard without email verification delays.

## 2. Review and Apply Database Migrations

Open **SQL Editor** in your Supabase dashboard and run these files in order:

1. [`database/migrations/001_initial_schema.sql`](../database/migrations/001_initial_schema.sql)
   - Creates `profiles`, `businesses`, `transactions`, and `documents`.
   - Adds UUID primary keys, `NUMERIC(14,2)` money column, `LKR` default currency, constraints, indexes, auto-profile trigger, and Row Level Security (RLS).
2. [`database/migrations/002_storage_receipts.sql`](../database/migrations/002_storage_receipts.sql)
   - Creates the private `receipts` Storage bucket (5 MB limit; JPEG, PNG, WebP, PDF) and business-scoped storage RLS policies.

## 3. Configure Local Environment Variables

Create the two ignored local `.env` files using [`.env.example`](../.env.example):

- `frontend/.env.local`:
  - `NEXT_PUBLIC_SUPABASE_URL`
  - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
  - `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
- `backend/.env`:
  - `APP_ENV=development`
  - `FRONTEND_ORIGIN=http://localhost:3000`
  - `SUPABASE_URL`
  - `SUPABASE_ANON_KEY`
  - `SUPABASE_SERVICE_ROLE_KEY` (server-side only; **never** put this in `frontend/.env.local`)
  - `SUPABASE_JWT_SECRET`
  - `SUPABASE_RECEIPTS_BUCKET=receipts`
  - `GEMINI_API_KEY` (needed from Day 3)
  - `GEMINI_MODEL=gemini-2.5-flash`
