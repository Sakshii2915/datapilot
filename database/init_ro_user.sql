-- ====================================================================
-- DataPilot: Read-Only User Setup (PostgreSQL Security Layer)
-- NOTE: In production, create datapilot_ro with a strong random password
-- generated outside version control before running the GRANT statements:
--   CREATE ROLE datapilot_ro WITH LOGIN PASSWORD '<STRONG_PASSWORD>' CONNECTION LIMIT 20;
-- ====================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'datapilot_ro') THEN
        CREATE ROLE datapilot_ro WITH LOGIN PASSWORD 'CHANGE_ME_LOCAL_ONLY' CONNECTION LIMIT 20;
    END IF;
END
$$;

-- Role-level defense-in-depth timeouts
ALTER ROLE datapilot_ro SET statement_timeout = '10s';
ALTER ROLE datapilot_ro SET idle_in_transaction_session_timeout = '15s';
ALTER ROLE datapilot_ro SET default_transaction_read_only = on;

-- Minimal connection & schema usage permissions
GRANT CONNECT ON DATABASE datapilot TO datapilot_ro;
GRANT USAGE ON SCHEMA public TO datapilot_ro;

-- Explicitly revoke everything first (never expose query_history or future tables)
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM datapilot_ro;
REVOKE CREATE ON SCHEMA public FROM datapilot_ro;

-- Grant SELECT ONLY on the 6 approved analytics business tables
GRANT SELECT ON TABLE
    public.categories,
    public.products,
    public.customers,
    public.orders,
    public.order_items,
    public.payments
TO datapilot_ro;

-- Explicitly ensure internal audit/history table is unreadable by LLM queries
REVOKE SELECT ON TABLE public.query_history FROM datapilot_ro;
