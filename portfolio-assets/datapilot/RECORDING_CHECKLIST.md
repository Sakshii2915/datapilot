# DataPilot — Demo Recording & Pre-Flight Checklist

## 1. API-Key & Repository Security
- [ ] Confirm `.env` is **never** opened on screen during recording.
- [ ] Confirm `.env` is excluded from Git:
  ```powershell
  git check-ignore -v .env
  ```
- [ ] Confirm no API keys exist in `portfolio-assets/datapilot/` or any tracked file.

---

## 2. Server Startup
Run from `c:\Users\saras\Desktop\data pilot`:

1. **Seed SQLite database (if needed):**
   ```powershell
   backend\venv\Scripts\python.exe database\seed.py
   ```
2. **Start FastAPI Backend (`port 8001`):**
   ```powershell
   backend\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload
   ```
3. **Start React + Vite Frontend (`port 5174`):**
   ```powershell
   npm --prefix frontend run dev
   ```

---

## 3. Groq Health Verification
- [ ] Verify backend health before recording:
  ```powershell
  curl.exe -s http://127.0.0.1:8001/api/health
  ```
- [ ] Confirm JSON response includes:
  - `"status": "healthy"`
  - `"database": "connected"`
  - `"llm_provider": "groq"`
  - `"llm_mode": "Groq Mode"`
  - `"llm_model": "openai/gpt-oss-20b"`
  - `"llm_operational": true`

---

## 4. Browser Setup
- [ ] Open `http://localhost:5174/` in a clean browser profile/window (bookmarks bar hidden, zoom `100%`).
- [ ] Open `http://127.0.0.1:8001/docs` in a second tab for the SQLGlot security demonstration.
- [ ] Confirm the top navbar shows `SQLite`, `SQLGlot AST Guard`, and `Groq Mode (openai/gpt-oss-20b)`.
- [ ] Optionally clear noisy test history before recording (`Clear History` in **Query History**).

---

## 5. Recording Precautions (Groq Free Tier)
- **Rate Limits (`openai/gpt-oss-20b` Free Tier):** 10 requests/min (RPM) and 100 requests/day (RPD).
- Each natural-language query uses ~2 API calls (SQL generation + result explanation, or +1 if auto-corrected).
- **Pacing:** Wait ~10–15 seconds between live queries while narrating the SQL, table, and explanation so you stay comfortably under 10 RPM and avoid `429` rate-limit errors during recording.
- **No Silent Mock Fallback:** If a `429` or network error occurs, DataPilot surfaces the real error message rather than faking results—pause 15 seconds and re-run if needed.
