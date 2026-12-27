# DataPilot — 2–3 Minute Portfolio Demo Walkthrough Script

**Stack:** FastAPI + Python 3.12 · SQLGlot AST Security · Groq (`openai/gpt-oss-20b`) · SQLite / PostgreSQL · React 18 + Vite + Recharts  
**Local URLs:** Frontend `http://localhost:5174/` · Backend `http://127.0.0.1:8001` · Swagger `http://127.0.0.1:8001/docs`

---

## 0:00 – 0:30 | Overview & Architecture (Dashboard Tab)

1. Open `http://localhost:5174/`.
2. Point to the top navigation bar:
   > *"DataPilot is a Natural Language to SQL analytics agent. Here in the navbar, it is connected to our SQLite e-commerce database, protected by the SQLGlot AST Guard, and running live in Groq Mode using `openai/gpt-oss-20b`."*
3. Highlight the live schema KPI cards (`6 Tables`, `120 Orders`, `30 Customers`, `27 Products`) populated dynamically from `/api/schema`.

---

## 0:30 – 1:15 | Live Natural-Language-to-SQL & Grounded Explanation (Query Assistant Tab)

1. Click **Open AI Assistant** (or select a featured prompt).
2. Enter and run:
   ```
   Which five products generated the highest revenue?
   ```
3. Walk through the response:
   - Point out the 5-stage pipeline indicators turning emerald as each stage completes (`Schema Context` → `LLM SQL Generation` → `SQLGlot AST Security` → `Read-Only Execution` → `AI Result Explanation`).
   - Point out the **`Groq Mode (openai/gpt-oss-20b)`** badge.
   - Show the **`Generated SQL Query`** with the **`AST Validated`** badge.
   - Read the **`Executive Insights & Findings`** card, noting that the summary is grounded directly in the returned database rows.

---

## 1:15 – 1:50 | Interactive Data & Charts (Results Explorer & Visual Analytics Tabs)

1. Click **Inspect Data Table** to open **Results Explorer**:
   - Show the structured rows, column sorting, search filter, and **Export CSV** button.
2. Return to **Query Assistant** and run:
   ```
   What is the monthly revenue trend?
   ```
3. Click **View Visual Charts** to open **Visual Analytics**:
   - Show the auto-selected Recharts Line chart for time-series data (`month` vs `revenue`).
   - Briefly toggle between **Line**, **Area**, and **Bar** chart types.

---

## 1:50 – 2:20 | Schema Intelligence & Audit History (Schema Explorer & History Tabs)

1. Open **Schema Explorer**:
   - Select `orders` or `customers` to show column types, `PRIMARY KEY` / `FK →` badges, and **Distinct High-Signal Values** injected into the LLM prompt to prevent schema hallucinations.
2. Open **Query History**:
   - Show the audit log of executed questions, status badges, execution times (`ms`), and click **View SQL** on a past entry.

---

## 2:20 – 2:50 | SQLGlot Security Gate (Swagger UI)

1. Open `http://127.0.0.1:8001/docs` and expand `POST /api/query/validate`.
2. Click **Try it out** and submit:
   ```json
   {
     "sql": "DROP TABLE customers"
   }
   ```
3. Execute and highlight the response:
   - `"is_valid": false`
   - `"error": "Security rejection: Only read-only SELECT queries are permitted (received Drop)."`
   > *"Every generated or custom query passes through SQLGlot AST parsing before reaching the read-only database connection, blocking DDL/DML and multi-statement injection."*
