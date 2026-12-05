-- ============================================================================
-- BizMate AI — Initial Database Schema (Migration 001)
-- Four initial MVP tables: profiles, businesses, transactions, documents.
-- Review carefully before applying in Supabase SQL Editor.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ----------------------------------------------------------------------------
-- 1. profiles
-- Stores application profile info linked 1:1 with Supabase auth.users.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 2. businesses
-- Stores small business profiles owned by a user. Default currency: LKR.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.businesses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    business_name TEXT NOT NULL CHECK (char_length(trim(business_name)) > 0),
    business_type TEXT NOT NULL CHECK (char_length(trim(business_type)) > 0),
    currency TEXT NOT NULL DEFAULT 'LKR' CHECK (char_length(trim(currency)) = 3),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_businesses_owner_id
    ON public.businesses (owner_id);

-- ----------------------------------------------------------------------------
-- 3. transactions
-- Confirmed sales and expenses only. Monetary amounts use NUMERIC(14,2).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES public.businesses(id) ON DELETE CASCADE,
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('sale', 'expense')),
    amount NUMERIC(14,2) NOT NULL CHECK (amount > 0),
    description TEXT NOT NULL CHECK (char_length(trim(description)) > 0),
    category TEXT NOT NULL CHECK (char_length(trim(category)) > 0),
    transaction_date DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transactions_business_date
    ON public.transactions (business_id, transaction_date DESC, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_transactions_business_type
    ON public.transactions (business_id, transaction_type);

-- ----------------------------------------------------------------------------
-- 4. documents
-- Uploaded receipts and source documents linked to a business (and optionally
-- to a confirmed transaction once saved).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES public.businesses(id) ON DELETE CASCADE,
    transaction_id UUID REFERENCES public.transactions(id) ON DELETE SET NULL,
    file_path TEXT NOT NULL CHECK (char_length(trim(file_path)) > 0),
    document_type TEXT NOT NULL DEFAULT 'receipt' CHECK (char_length(trim(document_type)) > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_documents_business_id
    ON public.documents (business_id);

CREATE INDEX IF NOT EXISTS idx_documents_transaction_id
    ON public.documents (transaction_id);

-- ----------------------------------------------------------------------------
-- Automatic profile creation on auth.users signup
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name, email)
    VALUES (
        NEW.id,
        COALESCE(NEW.raw_user_meta_data ->> 'full_name', ''),
        COALESCE(NEW.email, '')
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_new_user();

-- ----------------------------------------------------------------------------
-- Row Level Security (RLS)
-- ----------------------------------------------------------------------------
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.businesses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;

-- profiles policies
DROP POLICY IF EXISTS "profiles_select_own" ON public.profiles;
CREATE POLICY "profiles_select_own"
    ON public.profiles FOR SELECT
    USING (id = auth.uid());

DROP POLICY IF EXISTS "profiles_insert_own" ON public.profiles;
CREATE POLICY "profiles_insert_own"
    ON public.profiles FOR INSERT
    WITH CHECK (id = auth.uid());

DROP POLICY IF EXISTS "profiles_update_own" ON public.profiles;
CREATE POLICY "profiles_update_own"
    ON public.profiles FOR UPDATE
    USING (id = auth.uid())
    WITH CHECK (id = auth.uid());

-- businesses policies
DROP POLICY IF EXISTS "businesses_select_own" ON public.businesses;
CREATE POLICY "businesses_select_own"
    ON public.businesses FOR SELECT
    USING (owner_id = auth.uid());

DROP POLICY IF EXISTS "businesses_insert_own" ON public.businesses;
CREATE POLICY "businesses_insert_own"
    ON public.businesses FOR INSERT
    WITH CHECK (owner_id = auth.uid());

DROP POLICY IF EXISTS "businesses_update_own" ON public.businesses;
CREATE POLICY "businesses_update_own"
    ON public.businesses FOR UPDATE
    USING (owner_id = auth.uid())
    WITH CHECK (owner_id = auth.uid());

DROP POLICY IF EXISTS "businesses_delete_own" ON public.businesses;
CREATE POLICY "businesses_delete_own"
    ON public.businesses FOR DELETE
    USING (owner_id = auth.uid());

-- transactions policies (scoped via business ownership)
DROP POLICY IF EXISTS "transactions_select_own_business" ON public.transactions;
CREATE POLICY "transactions_select_own_business"
    ON public.transactions FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = transactions.business_id
              AND b.owner_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "transactions_insert_own_business" ON public.transactions;
CREATE POLICY "transactions_insert_own_business"
    ON public.transactions FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = transactions.business_id
              AND b.owner_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "transactions_update_own_business" ON public.transactions;
CREATE POLICY "transactions_update_own_business"
    ON public.transactions FOR UPDATE
    USING (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = transactions.business_id
              AND b.owner_id = auth.uid()
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = transactions.business_id
              AND b.owner_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "transactions_delete_own_business" ON public.transactions;
CREATE POLICY "transactions_delete_own_business"
    ON public.transactions FOR DELETE
    USING (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = transactions.business_id
              AND b.owner_id = auth.uid()
        )
    );

-- documents policies (scoped via business ownership + optional transaction same-business check)
DROP POLICY IF EXISTS "documents_select_own_business" ON public.documents;
CREATE POLICY "documents_select_own_business"
    ON public.documents FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = documents.business_id
              AND b.owner_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "documents_insert_own_business" ON public.documents;
CREATE POLICY "documents_insert_own_business"
    ON public.documents FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = documents.business_id
              AND b.owner_id = auth.uid()
        )
        AND (
            documents.transaction_id IS NULL
            OR EXISTS (
                SELECT 1
                FROM public.transactions t
                WHERE t.id = documents.transaction_id
                  AND t.business_id = documents.business_id
            )
        )
    );

DROP POLICY IF EXISTS "documents_update_own_business" ON public.documents;
CREATE POLICY "documents_update_own_business"
    ON public.documents FOR UPDATE
    USING (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = documents.business_id
              AND b.owner_id = auth.uid()
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = documents.business_id
              AND b.owner_id = auth.uid()
        )
        AND (
            documents.transaction_id IS NULL
            OR EXISTS (
                SELECT 1
                FROM public.transactions t
                WHERE t.id = documents.transaction_id
                  AND t.business_id = documents.business_id
            )
        )
    );

DROP POLICY IF EXISTS "documents_delete_own_business" ON public.documents;
CREATE POLICY "documents_delete_own_business"
    ON public.documents FOR DELETE
    USING (
        EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id = documents.business_id
              AND b.owner_id = auth.uid()
        )
    );
