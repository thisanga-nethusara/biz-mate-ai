-- ============================================================================
-- BizMate AI — Private Receipt Storage Setup (Migration 002)
-- Creates a private 'receipts' bucket and scopes access to the owning business.
-- Object path convention: <business_id>/<document_uuid>_<filename>
-- Review carefully before applying in Supabase SQL Editor.
-- ============================================================================

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'receipts',
    'receipts',
    FALSE,
    5242880, -- 5 MB
    ARRAY['image/jpeg', 'image/png', 'image/webp', 'application/pdf']
)
ON CONFLICT (id) DO UPDATE
SET
    public = EXCLUDED.public,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;

-- Storage RLS policies: first folder segment must be a business_id owned by auth.uid()
DROP POLICY IF EXISTS "receipts_select_own_business" ON storage.objects;
CREATE POLICY "receipts_select_own_business"
    ON storage.objects FOR SELECT
    USING (
        bucket_id = 'receipts'
        AND EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id::text = (storage.foldername(name))[1]
              AND b.owner_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "receipts_insert_own_business" ON storage.objects;
CREATE POLICY "receipts_insert_own_business"
    ON storage.objects FOR INSERT
    WITH CHECK (
        bucket_id = 'receipts'
        AND EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id::text = (storage.foldername(name))[1]
              AND b.owner_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "receipts_delete_own_business" ON storage.objects;
CREATE POLICY "receipts_delete_own_business"
    ON storage.objects FOR DELETE
    USING (
        bucket_id = 'receipts'
        AND EXISTS (
            SELECT 1
            FROM public.businesses b
            WHERE b.id::text = (storage.foldername(name))[1]
              AND b.owner_id = auth.uid()
        )
    );
