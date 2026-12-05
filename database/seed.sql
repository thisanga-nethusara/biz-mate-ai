-- ============================================================================
-- BizMate AI — Fictional Demonstration Dataset: Lanka Mart
-- CLEARLY LABELED FICTIONAL DEMO DATA FOR HACKATHON DEMONSTRATION ONLY.
--
-- Prerequisites:
--   1. Register a user in BizMate AI (/register).
--   2. Complete onboarding (/onboarding) with business_name = 'Lanka Mart'.
--   3. Run this script in Supabase SQL Editor.
-- ============================================================================

DO $$
DECLARE
    v_business_id UUID;
BEGIN
    SELECT id
    INTO v_business_id
    FROM public.businesses
    WHERE lower(trim(business_name)) = 'lanka mart'
    ORDER BY created_at ASC
    LIMIT 1;

    IF v_business_id IS NULL THEN
        RAISE EXCEPTION 'No business named "Lanka Mart" found. Register and complete onboarding for Lanka Mart first.';
    END IF;

    -- Remove previous fictional demo rows for Lanka Mart only if re-seeding
    DELETE FROM public.transactions
    WHERE business_id = v_business_id
      AND description LIKE '[DEMO] %';

    INSERT INTO public.transactions (
        business_id,
        transaction_type,
        amount,
        description,
        category,
        transaction_date
    ) VALUES
        -- Previous month historical records (for month-over-month charts & insights)
        (v_business_id, 'sale', 24500.00, '[DEMO] Grocery counter sales - Week 1', 'Product Sales', (CURRENT_DATE - INTERVAL '32 days')::DATE),
        (v_business_id, 'expense', 14200.00, '[DEMO] Ceylon Wholesale rice and dhal restock', 'Stock Purchase', (CURRENT_DATE - INTERVAL '31 days')::DATE),
        (v_business_id, 'sale', 28900.00, '[DEMO] Beverage and snack retail sales', 'Product Sales', (CURRENT_DATE - INTERVAL '25 days')::DATE),
        (v_business_id, 'expense', 35000.00, '[DEMO] Monthly shop rent', 'Rent', (CURRENT_DATE - INTERVAL '24 days')::DATE),
        (v_business_id, 'expense', 4800.00, '[DEMO] CEB electricity bill (previous month)', 'Electricity', (CURRENT_DATE - INTERVAL '21 days')::DATE),
        (v_business_id, 'sale', 19400.00, '[DEMO] Weekend household essentials sales', 'Product Sales', (CURRENT_DATE - INTERVAL '18 days')::DATE),

        -- Last week records
        (v_business_id, 'expense', 18500.00, '[DEMO] Dairy and bakery supplier order', 'Stock Purchase', (CURRENT_DATE - INTERVAL '9 days')::DATE),
        (v_business_id, 'sale', 26750.00, '[DEMO] Counter retail sales', 'Product Sales', (CURRENT_DATE - INTERVAL '8 days')::DATE),
        (v_business_id, 'expense', 2400.00, '[DEMO] Pettah market delivery van hire', 'Transport', (CURRENT_DATE - INTERVAL '7 days')::DATE),
        (v_business_id, 'sale', 15200.00, '[DEMO] Delivery & packaging service fees', 'Service Revenue', (CURRENT_DATE - INTERVAL '5 days')::DATE),

        -- This week / recent records
        (v_business_id, 'expense', 22500.00, '[DEMO] Cooking oil and sugar wholesale stock', 'Stock Purchase', (CURRENT_DATE - INTERVAL '3 days')::DATE),
        (v_business_id, 'expense', 12000.00, '[DEMO] Part-time cashier weekly wages', 'Salaries', (CURRENT_DATE - INTERVAL '2 days')::DATE),
        (v_business_id, 'sale', 31400.00, '[DEMO] Daily grocery retail sales', 'Product Sales', (CURRENT_DATE - INTERVAL '1 day')::DATE),
        (v_business_id, 'sale', 18600.00, '[DEMO] Morning retail counter sales', 'Product Sales', CURRENT_DATE);
END $$;
