import json
import re
from typing import Dict, Any, Optional, List
from openai import (
    OpenAI,
    AuthenticationError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    APIError,
)
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.prompts.sql_generation import (
    SQL_GENERATION_SYSTEM_PROMPT,
    build_sql_generation_user_prompt
)
from backend.app.prompts.sql_correction import (
    SQL_CORRECTION_SYSTEM_PROMPT,
    build_sql_correction_user_prompt
)
from backend.app.prompts.result_explanation import (
    RESULT_EXPLANATION_SYSTEM_PROMPT,
    build_result_explanation_user_prompt
)


class LLMServiceError(Exception):
    """Structured exception for LLM provider failures (never silently falls back to mock)."""

    def __init__(self, error_type: str, message: str, status_code: Optional[int] = None):
        self.error_type = error_type
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class LLMService:
    def __init__(self, client: Optional[OpenAI] = None, provider: Optional[str] = None):
        self.provider = (provider or settings.resolved_llm_provider).lower()
        self.is_mock = self.provider == "mock"
        self.timeout_seconds = settings.LLM_TIMEOUT_SECONDS or settings.OPENAI_TIMEOUT_SECONDS
        self.max_retries = settings.LLM_MAX_RETRIES if settings.LLM_MAX_RETRIES is not None else settings.OPENAI_MAX_RETRIES
        self.client: Optional[OpenAI] = client
        self.init_error: Optional[str] = None

        if self.provider == "groq":
            self.api_key = settings.GROQ_API_KEY
            self.model = settings.GROQ_MODEL
            self.base_url: Optional[str] = settings.GROQ_BASE_URL
            self.provider_label = "Groq"
            self.has_key = settings.has_groq_key
        elif self.provider == "openai":
            self.api_key = settings.OPENAI_API_KEY
            self.model = settings.OPENAI_MODEL
            self.base_url = None
            self.provider_label = "OpenAI"
            self.has_key = settings.has_openai_key
        else:
            self.api_key = ""
            self.model = "mock-engine"
            self.base_url = None
            self.provider_label = "Mock"
            self.has_key = False

        if not self.is_mock and self.client is None:
            if not self.has_key:
                key_name = "GROQ_API_KEY" if self.provider == "groq" else "OPENAI_API_KEY"
                self.init_error = f"{self.provider_label} selected, but {key_name} is not configured."
                logger.warning(self.init_error)
            else:
                try:
                    client_kwargs: Dict[str, Any] = {
                        "api_key": self.api_key,
                        "timeout": self.timeout_seconds,
                        "max_retries": self.max_retries,
                    }
                    if self.base_url:
                        client_kwargs["base_url"] = self.base_url
                    self.client = OpenAI(**client_kwargs)
                    logger.info(f"{self.provider_label} client initialized with model: {self.model}")
                except Exception as e:
                    self.init_error = self._sanitize_exception(e)
                    logger.error(f"Failed to initialize {self.provider_label} client: {self.init_error}")
                    self.client = None

    def check_health(self) -> Dict[str, Any]:
        """
        Reports the actual active LLM provider and mode:
        - 'Mock Mode' when deterministic mock generation is active
        - 'Groq Mode' / 'OpenAI Mode' when the provider is configured and operational
        - 'Unavailable' when a live provider is selected/configured but failing
        """
        base_info = {
            "llm_provider": self.provider,
            "llm_model": self.model,
            "groq_configured": settings.has_groq_key,
            "openai_configured": settings.has_openai_key,
        }

        if self.is_mock:
            return {
                **base_info,
                "llm_mode": "Mock Mode",
                "llm_operational": True,
                "llm_error": None,
            }

        if not self.client:
            return {
                **base_info,
                "llm_mode": "Unavailable",
                "llm_operational": False,
                "llm_error": self.init_error or f"{self.provider_label} client is not initialized.",
            }

        try:
            models_resp = self.client.with_options(timeout=5.0, max_retries=0).models.list()
            available_ids = {m.id for m in getattr(models_resp, "data", []) if getattr(m, "id", None)}
            if available_ids and self.model not in available_ids:
                return {
                    **base_info,
                    "llm_mode": "Unavailable",
                    "llm_operational": False,
                    "llm_error": f"Configured model '{self.model}' is not available on {self.provider_label}.",
                }
            return {
                **base_info,
                "llm_mode": f"{self.provider_label} Mode",
                "llm_operational": True,
                "llm_error": None,
            }
        except AuthenticationError as e:
            err = f"{self.provider_label} authentication failed. Check your API key."
            logger.warning(f"{self.provider_label} health check auth error: {self._sanitize_exception(e)}")
            return {
                **base_info,
                "llm_mode": "Unavailable",
                "llm_operational": False,
                "llm_error": err,
            }
        except RateLimitError:
            return {
                **base_info,
                "llm_mode": "Unavailable",
                "llm_operational": False,
                "llm_error": f"{self.provider_label} rate limit or quota exceeded.",
            }
        except (APITimeoutError, APIConnectionError) as e:
            logger.warning(f"{self.provider_label} health check connection/timeout error: {self._sanitize_exception(e)}")
            return {
                **base_info,
                "llm_mode": "Unavailable",
                "llm_operational": False,
                "llm_error": f"Unable to reach {self.provider_label} API (timeout or network error).",
            }
        except APIError as e:
            err = f"{self.provider_label} API error: {self._sanitize_exception(e)}"
            logger.warning(f"{self.provider_label} health check API error: {err}")
            return {
                **base_info,
                "llm_mode": "Unavailable",
                "llm_operational": False,
                "llm_error": err,
            }
        except Exception as e:
            err = f"{self.provider_label} health check failed: {self._sanitize_exception(e)}"
            logger.warning(err)
            return {
                **base_info,
                "llm_mode": "Unavailable",
                "llm_operational": False,
                "llm_error": err,
            }

    def generate_sql(self, question: str, schema_context: str) -> Dict[str, Any]:
        """
        Generates SQL using the active LLM provider (Groq, OpenAI, or Mock Engine).
        Returns dict with keys: 'sql', 'explanation', 'clarification_needed', 'is_mock'.
        Raises LLMServiceError if a live provider fails (never falls back to mock).
        """
        if self.is_mock:
            return self._mock_sql_generation(question)

        self._ensure_client_ready()
        user_prompt = build_sql_generation_user_prompt(question, schema_context)

        raw_text = self._call_chat_completion(
            messages=[
                {"role": "system", "content": SQL_GENERATION_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )
        parsed = self._parse_sql_json_response(raw_text)
        parsed["is_mock"] = False
        return parsed

    def correct_sql(
        self,
        question: str,
        schema_context: str,
        failed_sql: str,
        error_message: str,
        attempt_number: int
    ) -> Dict[str, Any]:
        """
        Invokes LLM to diagnose and correct a failed SQL query.
        Raises LLMServiceError if a live provider fails.
        """
        if self.is_mock:
            return self._mock_sql_correction(question, failed_sql, error_message)

        self._ensure_client_ready()
        user_prompt = build_sql_correction_user_prompt(
            question, schema_context, failed_sql, error_message, attempt_number
        )

        raw_text = self._call_chat_completion(
            messages=[
                {"role": "system", "content": SQL_CORRECTION_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )
        parsed = self._parse_sql_json_response(raw_text)
        parsed["is_mock"] = False
        return parsed

    def explain_results(
        self,
        question: str,
        sql: str,
        columns: List[str],
        rows: List[Dict[str, Any]],
        row_count: int,
        execution_time_ms: float
    ) -> str:
        """
        Generates natural language business explanation grounded in the returned data.
        Raises LLMServiceError if a live provider fails.
        """
        if self.is_mock:
            return self._mock_result_explanation(question, columns, rows, row_count)

        self._ensure_client_ready()
        user_prompt = build_result_explanation_user_prompt(
            question, sql, columns, rows, row_count, execution_time_ms
        )

        raw_text = self._call_chat_completion(
            messages=[
                {"role": "system", "content": RESULT_EXPLANATION_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        explanation = raw_text.strip()
        if not explanation:
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} returned an empty result explanation.",
            )
        return explanation

    # =========================================================================
    # Provider Call & Validation Helpers
    # =========================================================================

    def _ensure_client_ready(self) -> None:
        if not self.client:
            raise LLMServiceError(
                "configuration_error",
                self.init_error or f"{self.provider_label} client is not initialized.",
            )

    def _call_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
        response_format: Optional[Dict[str, str]] = None,
    ) -> str:
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            response = self.client.chat.completions.create(**kwargs)
        except AuthenticationError as e:
            logger.error(f"{self.provider_label} authentication error: {self._sanitize_exception(e)}")
            raise LLMServiceError(
                "authentication_error",
                f"{self.provider_label} authentication failed. Please verify your API key.",
                status_code=401,
            ) from e
        except RateLimitError as e:
            logger.warning(f"{self.provider_label} rate limit error: {self._sanitize_exception(e)}")
            raise LLMServiceError(
                "rate_limit_error",
                f"{self.provider_label} rate limit or free-tier quota exceeded. Please wait and try again.",
                status_code=429,
            ) from e
        except APITimeoutError as e:
            logger.warning(f"{self.provider_label} timeout error: {self._sanitize_exception(e)}")
            raise LLMServiceError(
                "timeout_error",
                f"{self.provider_label} request timed out after {self.timeout_seconds}s.",
                status_code=504,
            ) from e
        except APIConnectionError as e:
            logger.warning(f"{self.provider_label} connection error: {self._sanitize_exception(e)}")
            raise LLMServiceError(
                "connection_error",
                f"Failed to connect to the {self.provider_label} API.",
                status_code=503,
            ) from e
        except APIError as e:
            msg = self._sanitize_exception(e)
            logger.error(f"{self.provider_label} API error: {msg}")
            raise LLMServiceError(
                "api_error",
                f"{self.provider_label} API returned an error: {msg}",
                status_code=getattr(e, "status_code", 502),
            ) from e
        except Exception as e:
            msg = self._sanitize_exception(e)
            logger.error(f"Unexpected {self.provider_label} error: {msg}")
            raise LLMServiceError(
                "api_error",
                f"Unexpected error communicating with {self.provider_label}: {msg}",
            ) from e

        if not getattr(response, "choices", None):
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} response contained no choices.",
            )

        content = getattr(response.choices[0].message, "content", None)
        if not isinstance(content, str) or not content.strip():
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} response contained empty message content.",
            )
        return content

    def _parse_sql_json_response(self, raw_text: str) -> Dict[str, Any]:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} returned invalid JSON: {e.msg}",
            ) from e

        if not isinstance(parsed, dict):
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} response JSON must be an object.",
            )

        sql = parsed.get("sql")
        clarification = parsed.get("clarification_needed")
        explanation = parsed.get("explanation") or ""

        if sql is not None and not isinstance(sql, str):
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} response field 'sql' must be a string or null.",
            )
        if clarification is not None and not isinstance(clarification, str):
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} response field 'clarification_needed' must be a string or null.",
            )
        if (sql is None or not sql.strip()) and (clarification is None or not clarification.strip()):
            raise LLMServiceError(
                "malformed_response",
                f"{self.provider_label} response must include either a non-empty 'sql' query or 'clarification_needed'.",
            )

        return {
            "sql": sql.strip() if isinstance(sql, str) else None,
            "explanation": str(explanation),
            "clarification_needed": clarification.strip() if isinstance(clarification, str) and clarification.strip() else None,
        }

    def _sanitize_exception(self, exc: Exception) -> str:
        msg = str(exc)
        for secret in (self.api_key, settings.GROQ_API_KEY, settings.OPENAI_API_KEY):
            if secret and secret in msg:
                msg = msg.replace(secret, "***")
        return msg[:200]

    # =========================================================================
    # Mock Engine (Explicit Development / Testing Mode Only)
    # =========================================================================

    def _mock_sql_generation(self, question: str) -> Dict[str, Any]:
        """Provides accurate SQL generation for canonical analytics questions."""
        q = question.lower().strip()

        if any(w in q for w in ["weather", "president", "recipe", "capital of", "who wrote", "sports score"]):
            return {
                "sql": None,
                "explanation": "Query is outside the scope of the e-commerce database.",
                "clarification_needed": "The database tracks e-commerce customers, products, categories, orders, order items, and payments. Could you ask a question related to sales, revenue, orders, or customers?",
                "is_mock": True
            }

        if "top" in q and "product" in q and ("revenue" in q or "sales" in q or "earning" in q):
            return {
                "sql": (
                    "SELECT p.product_name, "
                    "ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue, "
                    "SUM(oi.quantity) AS total_units_sold "
                    "FROM products p "
                    "JOIN order_items oi ON p.product_id = oi.product_id "
                    "JOIN orders o ON oi.order_id = o.order_id "
                    "WHERE o.order_status = 'completed' "
                    "GROUP BY p.product_id, p.product_name "
                    "ORDER BY total_revenue DESC "
                    "LIMIT 5"
                ),
                "explanation": "Calculates total revenue and quantity sold for completed orders grouped by product, returning the top 5.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "region" in q:
            return {
                "sql": (
                    "SELECT c.region, "
                    "ROUND(SUM(o.total_amount), 2) AS total_sales, "
                    "COUNT(o.order_id) AS total_orders "
                    "FROM customers c "
                    "JOIN orders o ON c.customer_id = o.customer_id "
                    "WHERE o.order_status = 'completed' "
                    "GROUP BY c.region "
                    "ORDER BY total_sales DESC"
                ),
                "explanation": "Aggregates completed order totals and order counts grouped by customer geographical region, ordered by highest sales.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "monthly" in q or ("month" in q and "revenue" in q):
            return {
                "sql": (
                    "SELECT substr(o.order_date, 1, 7) AS month, "
                    "ROUND(SUM(o.total_amount), 2) AS monthly_revenue, "
                    "COUNT(o.order_id) AS orders_count "
                    "FROM orders o "
                    "WHERE o.order_status = 'completed' "
                    "GROUP BY substr(o.order_date, 1, 7) "
                    "ORDER BY month ASC"
                ),
                "explanation": "Groups completed orders by month (YYYY-MM) and computes monthly revenue and order volume.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "customer" in q and ("most order" in q or "placed the most" in q or "order count" in q):
            return {
                "sql": (
                    "SELECT c.name, c.email, c.city, c.region, "
                    "COUNT(o.order_id) AS total_orders, "
                    "ROUND(SUM(o.total_amount), 2) AS lifetime_value "
                    "FROM customers c "
                    "JOIN orders o ON c.customer_id = o.customer_id "
                    "GROUP BY c.customer_id, c.name, c.email, c.city, c.region "
                    "ORDER BY total_orders DESC "
                    "LIMIT 10"
                ),
                "explanation": "Identifies the most frequent shoppers by counting total orders placed per customer.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "customer" in q and ("spending" in q or "spent" in q or "top" in q):
            return {
                "sql": (
                    "SELECT c.name, c.city, c.region, "
                    "ROUND(SUM(o.total_amount), 2) AS total_spent, "
                    "COUNT(o.order_id) AS order_count "
                    "FROM customers c "
                    "JOIN orders o ON c.customer_id = o.customer_id "
                    "WHERE o.order_status = 'completed' "
                    "GROUP BY c.customer_id, c.name, c.city, c.region "
                    "ORDER BY total_spent DESC "
                    "LIMIT 10"
                ),
                "explanation": "Calculates cumulative spending across completed orders for each customer and returns the top 10.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "categor" in q:
            return {
                "sql": (
                    "SELECT cat.category_name, "
                    "ROUND(SUM(oi.quantity * oi.unit_price), 2) AS category_revenue, "
                    "SUM(oi.quantity) AS total_quantity_sold "
                    "FROM categories cat "
                    "JOIN products p ON cat.category_id = p.category_id "
                    "JOIN order_items oi ON p.product_id = oi.product_id "
                    "JOIN orders o ON oi.order_id = o.order_id "
                    "WHERE o.order_status = 'completed' "
                    "GROUP BY cat.category_id, cat.category_name "
                    "ORDER BY category_revenue DESC"
                ),
                "explanation": "Joins categories with products and completed order items to compare revenue across all merchandise categories.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "average order" in q or "aov" in q or ("average" in q and "value" in q):
            return {
                "sql": (
                    "SELECT ROUND(AVG(total_amount), 2) AS average_order_value, "
                    "ROUND(MIN(total_amount), 2) AS min_order_value, "
                    "ROUND(MAX(total_amount), 2) AS max_order_value, "
                    "COUNT(order_id) AS completed_orders "
                    "FROM orders "
                    "WHERE order_status = 'completed'"
                ),
                "explanation": "Computes average, minimum, and maximum order values across all completed customer orders.",
                "clarification_needed": None,
                "is_mock": True
            }

        if "payment" in q:
            return {
                "sql": (
                    "SELECT payment_method, "
                    "payment_status, "
                    "COUNT(payment_id) AS transaction_count, "
                    "ROUND(SUM(amount), 2) AS total_processed "
                    "FROM payments "
                    "GROUP BY payment_method, payment_status "
                    "ORDER BY total_processed DESC"
                ),
                "explanation": "Breaks down transaction volumes and processed amounts by payment method and payment status.",
                "clarification_needed": None,
                "is_mock": True
            }

        return {
            "sql": (
                "SELECT p.product_name, cat.category_name, p.price, p.stock_quantity "
                "FROM products p "
                "JOIN categories cat ON p.category_id = cat.category_id "
                "ORDER BY p.price DESC "
                "LIMIT 10"
            ),
            "explanation": "Retrieves the highest priced products and their current stock inventory levels.",
            "clarification_needed": None,
            "is_mock": True
        }

    def _mock_sql_correction(self, question: str, failed_sql: str, error_message: str) -> Dict[str, Any]:
        """Fixes common SQL errors like missing joins or column names."""
        corrected_sql = failed_sql

        if "no such column" in error_message.lower() or "column does not exist" in error_message.lower():
            corrected_sql = re.sub(r"\bcustomers\.id\b", "customers.customer_id", corrected_sql, flags=re.IGNORECASE)
            corrected_sql = re.sub(r"\borders\.id\b", "orders.order_id", corrected_sql, flags=re.IGNORECASE)
            corrected_sql = re.sub(r"\bproducts\.id\b", "products.product_id", corrected_sql, flags=re.IGNORECASE)
        elif "group by" in error_message.lower():
            corrected_sql = "SELECT c.region, ROUND(SUM(o.total_amount), 2) AS total_sales FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.region ORDER BY total_sales DESC"

        return {
            "sql": corrected_sql,
            "explanation": f"Corrected column references and grouping to resolve: {error_message[:60]}",
            "clarification_needed": None,
            "is_mock": True
        }

    def _mock_result_explanation(self, question: str, columns: List[str], rows: List[Dict[str, Any]], row_count: int) -> str:
        """Generates an accurate, grounded summary of the query results."""
        if row_count == 0 or not rows:
            return "No matching records were found in the database for the given criteria."

        first_row = rows[0]
        if row_count == 1:
            details = ", ".join([f"{k.replace('_', ' ').title()}: {v}" for k, v in first_row.items()])
            return f"The query returned 1 summary record. Key metrics are: {details}."

        metric_col = None
        label_col = columns[0]
        for col in columns[1:]:
            val = first_row.get(col)
            if isinstance(val, (int, float)):
                metric_col = col
                break

        summary = f"The query successfully analyzed {row_count} records to address: '{question}'.\n\n"
        if metric_col and label_col:
            top_item = first_row.get(label_col)
            top_val = first_row.get(metric_col)
            last_row = rows[-1]
            last_item = last_row.get(label_col)
            last_val = last_row.get(metric_col)

            summary += f"- Top Performer: **{top_item}** leads with **{top_val:,}** ({metric_col.replace('_', ' ')}).\n"
            if row_count > 1:
                summary += f"- Lowest in Range: **{last_item}** recorded **{last_val:,}** ({metric_col.replace('_', ' ')}).\n"

        summary += f"\nTotal entries displayed: {min(row_count, 10)}."
        return summary
