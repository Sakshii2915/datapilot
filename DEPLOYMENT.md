# DataPilot Deployment Guide

## Architecture
- **Frontend:** React 18 + Vite 5 static build (Vercel / Cloudflare Pages, or unprivileged Nginx container on port `8080`).
- **Backend:** FastAPI + SQLGlot AST Validator + OpenAI SDK (non-root container on port `8000`).
- **Database:** PostgreSQL 16 with **two roles**:
  - `DATABASE_URL`: read-write role for schema & `query_history`.
  - `READONLY_DATABASE_URL`: restricted `datapilot_ro` role with `SELECT` ONLY on the 6 business tables (`categories`, `products`, `customers`, `orders`, `order_items`, `payments`), `default_transaction_read_only = on`, and `statement_timeout = '10s'`.

## Database Setup (Managed PostgreSQL)
1. Apply `database/schema.sql`.
2. Create `datapilot_ro` with a strong generated password, then apply the `ALTER ROLE` / `REVOKE` / `GRANT` statements from `database/init_ro_user.sql`.
3. Seed sample analytics data once:
   ```bash
   DATABASE_URL="postgresql://..." python database/seed.py
   ```
4. Verify `datapilot_ro` cannot read `query_history` or write to any table:
   ```sql
   SET ROLE datapilot_ro;
   SELECT COUNT(*) FROM products;       -- succeeds
   SELECT COUNT(*) FROM query_history;  -- MUST fail (permission denied)
   DELETE FROM products;                -- MUST fail (permission denied)
   ```

## Required Production Environment Variables
See `.env.example`:
- `ENVIRONMENT=production`
- `ALLOW_MOCK_LLM=false`
- `OPENAI_API_KEY=<secret>`
- `DATABASE_URL=<rw-postgres-url>`
- `READONLY_DATABASE_URL=<ro-postgres-url>`
- `CORS_ORIGINS=https://<your-frontend-domain>`
- `API_AUTH_TOKEN=<strong-token>` (strongly recommended for public demos)
- `RATE_LIMIT_PER_MINUTE=30`
- `VITE_API_URL=https://<your-backend-domain>/api` (build-time, if frontend is on a separate domain)

## Start Commands
- **Docker Compose (local / VPS):**
  ```bash
  cp .env.example .env  # fill real secrets
  docker compose up --build -d
  ```
- **Backend direct (Render / Railway / Fly.io):**
  Build with repo root context `.` and `backend/Dockerfile`, or run:
  ```bash
  PYTHONPATH=. uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers
  ```

## Health Checks
- Liveness: `GET /api/live` (`200`)
- Readiness: `GET /api/health` (`200` when both primary and read-only DBs respond; `503` otherwise)
