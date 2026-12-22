import re
import time
from datetime import datetime, date
from decimal import Decimal
from typing import Dict, Any
from sqlalchemy import text, Engine
from backend.app.core.config import settings
from backend.app.core.logging import logger


def serialize_row_value(val: Any) -> Any:
    """Serializes SQL row values into JSON-compatible types."""
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return val


class QueryExecutor:
    def __init__(self, readonly_engine: Engine, timeout_seconds: int = 10, max_rows: int = 100):
        self.engine = readonly_engine
        self.timeout_seconds = timeout_seconds or settings.QUERY_TIMEOUT_SECONDS
        self.max_rows = max_rows or settings.MAX_RESULT_ROWS

    def execute_query(self, sanitized_sql: str) -> Dict[str, Any]:
        """Executes validated read-only SQL with DB-level timeout and row cap."""
        start_time = time.perf_counter()
        url_lower = str(self.engine.url).lower()
        is_postgres = "postgres" in url_lower
        is_sqlite = "sqlite" in url_lower

        try:
            with self.engine.connect() as conn:
                if is_postgres:
                    timeout_ms = max(1000, int(self.timeout_seconds * 1000))
                    conn.execute(text(f"SET LOCAL statement_timeout = {timeout_ms}"))
                elif is_sqlite:
                    deadline = time.monotonic() + float(self.timeout_seconds)
                    raw_conn = conn.connection.driver_connection
                    if hasattr(raw_conn, "set_progress_handler"):
                        def _check_deadline():
                            return 1 if time.monotonic() > deadline else 0
                        raw_conn.set_progress_handler(_check_deadline, 10000)

                try:
                    cursor_result = conn.execute(text(sanitized_sql))
                finally:
                    if is_sqlite:
                        raw_conn = conn.connection.driver_connection
                        if hasattr(raw_conn, "set_progress_handler"):
                            raw_conn.set_progress_handler(None, 0)

                execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)

                if cursor_result.returns_rows:
                    columns = list(cursor_result.keys())
                    raw_rows = cursor_result.fetchmany(self.max_rows)
                    rows = [
                        {col: serialize_row_value(row[i]) for i, col in enumerate(columns)}
                        for row in raw_rows
                    ]
                    row_count = len(rows)
                else:
                    columns = []
                    rows = []
                    row_count = 0

                return {
                    "status": "success",
                    "execution_time_ms": execution_time_ms,
                    "columns": columns,
                    "rows": rows,
                    "row_count": row_count,
                    "error": None,
                }

        except Exception as e:
            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
            raw_err = str(e)
            logger.error(f"Query execution failed: {self._sanitize_error(raw_err)}")
            sanitized_err = self._sanitize_error(raw_err)

            return {
                "status": "error",
                "execution_time_ms": execution_time_ms,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "error": sanitized_err,
            }

    def _sanitize_error(self, error_str: str) -> str:
        """Removes internal connection strings or credentials from error messages."""
        msg = error_str
        if "(Background on this error at:" in msg:
            msg = msg.split("(Background on this error at:")[0].strip()
        msg = re.sub(r"[a-zA-Z0-9+]+://[^/@\s]+@", "://***:***@", msg)
        return msg
