# BizMate AI — 2-Minute Hackathon Demo Script

**Demo Business:** **Lanka Mart** (Fictional Sri Lankan Retail / Grocery Shop, `LKR`)

## Preparation Before Presenting

1. Start Backend (`http://localhost:8000`) and Frontend (`http://localhost:3000`).
2. Sign in to **Lanka Mart** (or register and complete onboarding as `Lanka Mart`).
3. Optional: Run [`database/seed.sql`](../database/seed.sql) in Supabase SQL Editor to populate realistic historical sales and expenses for **Lanka Mart** so charts and month-over-month insights are populated.
4. Keep [`docs/demo-assets/lanka-mart-supplier-receipt.png`](demo-assets/lanka-mart-supplier-receipt.png) handy on Desktop/Downloads for quick upload.

---

## 2-Minute Sequence

| Time | Segment | Live Action & Talking Points |
| :--- | :--- | :--- |
| **0:00 – 0:15** | **Problem** | Explain that Sri Lankan SME owners track daily sales and supplier bills in notebooks or WhatsApp, making cash flow and monthly expenses hard to track. Show the clean **Lanka Mart** dashboard. |
| **0:15 – 0:45** | **Receipt Scan (AI Capture)** | Open **AI Capture** → **Receipt Photo** → upload `lanka-mart-supplier-receipt.png` → click **Extract transaction proposal**. Highlight Gemini extracting `CEYLON WHOLESALE SUPPLIERS`, `LKR 12,500.00`, `2026-12-04`, and `Stock Purchase`. Emphasize **human-in-the-loop**: edit a note if desired, then click **Confirm & save**. |
| **0:45 – 1:05** | **Natural Language Sale** | Switch to **Text Input** → type: `"I sold groceries worth 18,500 rupees today."` → click **Extract transaction proposal** → review the structured `Sale` (`Product Sales`, `LKR 18,500.00`) → click **Confirm & save**. |
| **1:05 – 1:25** | **Updated Dashboard & Receipt Link** | Open **Dashboard** to show updated **Recorded Sales**, **Recorded Expenses**, **Operating Result** (`Sales - Expenses`), Daily chart, and Expense Breakdown. Briefly click **Transactions** and open the linked receipt signed URL. |
| **1:25 – 1:50** | **AI Business Assistant** | Open **AI Assistant** → click `"What are my total expenses this month?"` or `"What is my operating result?"`. Point out the **Verified tools** badges (`get_operating_result`, `get_expense_breakdown`) and **Verified Insights** proving zero hallucinated math or arbitrary SQL. |
| **1:50 – 2:00** | **Wrap-up** | Summarize: everyday photos and plain language → verified `Decimal`/`NUMERIC` records → actionable financial clarity for Sri Lankan small businesses. |
