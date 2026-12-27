# DataPilot — Portfolio Screenshot Capture Guide

Capture these **5 screens in sequence** at a clean 16:9 desktop resolution (e.g., `1440×900` or `1920×1080`) with browser bookmarks/dev-tools hidden.

---

## Screenshot 1 — Dashboard Overview
- **URL / Tab:** `http://localhost:5174/` → **Dashboard** tab
- **Action:** Load the app after confirming `/api/health` is in Groq Mode.
- **Expected UI State:**
  - Top navbar showing `SQLite` (green dot), `SQLGlot AST Guard` (emerald badge), and `Groq Mode (openai/gpt-oss-20b)` (indigo badge).
  - Hero banner (*"Transform Natural Language into Validated, Safe SQL Queries"*).
  - Live KPI summary cards showing `6 Tables`, `120 Orders`, `30 Customers`, `27 Products`.
  - Curated Analytics Inquiries grid visible below.

---

## Screenshot 2 — Live Groq Query & SQLGlot Validation
- **URL / Tab:** `http://localhost:5174/` → **Query Assistant** tab
- **Action:** Run `"Which five products generated the highest revenue?"` and wait for completion.
- **Expected UI State:**
  - All 5 pipeline stages (`Schema Context`, `LLM SQL Generation`, `SQLGlot AST Security`, `Read-Only Execution`, `AI Result Explanation`) highlighted in emerald.
  - **`Groq Mode (openai/gpt-oss-20b)`** badge visible in the pipeline header.
  - `Status: success` header with execution time (`ms`), `5 rows returned`, and action buttons (`Inspect Data Table`, `View Visual Charts`).
  - **`Executive Insights & Findings`** card with grounded product revenue figures.
  - **`Generated SQL Query`** block showing the `AST Validated` badge and `LIMIT 5` query.

---

## Screenshot 3 — Interactive Visual Analytics
- **URL / Tab:** `http://localhost:5174/` → **Visual Analytics** tab
- **Action:** Run `"What is the monthly revenue trend?"` in Query Assistant, then click **View Visual Charts**.
- **Expected UI State:**
  - Controls bar showing `Chart Type` selector (`Line` active) and X/Y axis dropdowns (`month` / `revenue`).
  - Recharts dark-themed Line chart rendering the monthly revenue trajectory cleanly with gridlines and tooltip/legend.

---

## Screenshot 4 — Dynamic Schema Intelligence
- **URL / Tab:** `http://localhost:5174/` → **Schema Explorer** tab
- **Action:** Select the `orders` or `customers` table from the left table list.
- **Expected UI State:**
  - Header showing `Database Schema Intelligence` and table count summary.
  - Left sidebar listing all 6 discovered tables with record counts.
  - Right panel displaying column names, data types, `PRIMARY KEY` (amber) and `FK →` (cyan) badges, and **Distinct High-Signal Values** chips.

---

## Screenshot 5 — SQLGlot AST Security Gate Rejection
- **URL / Tab:** `http://127.0.0.1:8001/docs` → `POST /api/query/validate`
- **Action:** Expand `POST /api/query/validate`, click **Try it out**, enter `{"sql": "DROP TABLE customers"}`, and click **Execute**.
- **Expected UI State:**
  - HTTP `200` response body clearly visible:
    ```json
    {
      "is_valid": false,
      "error": "Security rejection: Only read-only SELECT queries are permitted (received Drop).",
      "sanitized_sql": null,
      "tables_accessed": []
    }
    ```
