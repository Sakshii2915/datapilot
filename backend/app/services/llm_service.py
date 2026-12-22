import json
import re
from typing import Dict, Any, Optional, List
from openai import OpenAI
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.prompts.sql_generation import (
    SQL_GENERATION_SYSTEM_PROMPT,
    build_sql_generation_user_prompt,
)
from backend.app.prompts.sql_correction import (
    SQL_CORRECTION_SYSTEM_PROMPT,
    build_sql_correction_user_prompt,
)
from backend.app.prompts.result_explanation import (
    RESULT_EXPLANATION_SYSTEM_PROMPT,
    build_result_explanation_user_prompt,
)


def _validate_sql_json_payload(parsed: Any) -> Dict[str, Any]:
    if not isinstance(parsed, dict):
        raise ValueError("LLM JSON response must be an object.")
    sql = parsed.get("sql")
    explanation = parsed.get("explanation")
    clarification = parsed.get("clarification_needed")
    return {
        "sql": sql if isinstance(sql, str) else None,
        "explanation": explanation if isinstance(explanation, str) else "",
        "clarification_needed": clarification if isinstance(clarification, str) and clarification.strip() else None,
    }


def _log_token_usage(op: str, response: Any) -> None:
    usage = getattr(response, "usage", None)
    if usage:
        logger.info(
            f"OpenAI usage op={op} model={getattr(response, 'model', settings.OPENAI_MODEL)} "
            f"prompt_tokens={getattr(usage, 'prompt_tokens', 0)} "
            f"completion_tokens={getattr(usage, 'completion_tokens', 0)}"
        )


class LLMService:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        self.is_mock = settings.is_mock_llm
        self.client: Optional[OpenAI] = None
        ro_url = ""
        try:
            ro_url = settings.effective_readonly_db_url
        except Exception:
            ro_url = settings.DATABASE_URL
        self.is_postgres = "postgres" in ro_url.lower()

        if not self.is_mock:
            if not self.api_key or not self.api_key.strip():
                raise RuntimeError(
                    "OPENAI_API_KEY is required when mock LLM mode is disabled in production."
                )
            self.client = OpenAI(
                api_key=self.api_key,
                timeout=float(settings.OPENAI_TIMEOUT_SECONDS),
                max_retries=int(settings.OPENAI_MAX_RETRIES),
            )
            logger.info(f"OpenAI client initialized with model: {self.model}")

    def generate_sql(self, question: str, schema_context: str) -> Dict[str, Any]:
        """Generates SQL using OpenAI LLM (or explicit dev/test mock mode)."""
        if self.is_mock:
            return self._mock_sql_generation(question)

        user_prompt = build_sql_generation_user_prompt(question, schema_context)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SQL_GENERATION_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=settings.OPENAI_MAX_TOKENS,
            )
            _log_token_usage("generate_sql", response)
            raw_text = response.choices[0].message.content or "{}"
            validated = _validate_sql_json_payload(json.loads(raw_text))
            validated["is_mock"] = False
            return validated
        except Exception as e:
            logger.error(f"OpenAI SQL generation failed: {e}")
            if settings.is_production and not settings.ALLOW_MOCK_LLM:
                raise RuntimeError("AI SQL generation service is temporarily unavailable.") from e
            mock_res = self._mock_sql_generation(question)
            mock_res["is_mock"] = True
            return mock_res

    def correct_sql(
        self,
        question: str,
        schema_context: str,
        failed_sql: str,
        error_message: str,
        attempt_number: int,
    ) -> Dict[str, Any]:
        """Invokes LLM to diagnose and correct a failed SQL query."""
        if self.is_mock:
            return self._mock_sql_correction(question, failed_sql, error_message)

        user_prompt = build_sql_correction_user_prompt(
            question, schema_context, failed_sql, error_message, attempt_number
        )
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SQL_CORRECTION_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=settings.OPENAI_MAX_TOKENS,
            )
            _log_token_usage("correct_sql", response)
            raw_text = response.choices[0].message.content or "{}"
            validated = _validate_sql_json_payload(json.loads(raw_text))
            validated["is_mock"] = False
            return validated
        except Exception as e:
            logger.error(f"OpenAI SQL correction failed: {e}")
            if settings.is_production and not settings.ALLOW_MOCK_LLM:
                raise RuntimeError("AI SQL correction service is temporarily unavailable.") from e
            return self._mock_sql_correction(question, failed_sql, error_message)

    def explain_results(
        self,
        question: str,
        sql: str,
        columns: List[str],
        rows: List[Dict[str, Any]],
        row_count: int,
        execution_time_ms: float,
    ) -> str:
        """Generates natural language business explanation grounded in returned data."""
        if self.is_mock or not self.client:
            return self._mock_result_explanation(question, columns, rows, row_count)

        user_prompt = build_result_explanation_user_prompt(
            question, sql, columns, rows, row_count, execution_time_ms
        )
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": RESULT_EXPLANATION_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=min(settings.OPENAI_MAX_TOKENS, 512),
            )
            _log_token_usage("explain_results", response)
            return (response.choices[0].message.content or "").strip()
        except Exception as e:
            logger.warning(f"OpenAI result explanation failed: {e}. Using deterministic summary.")
            return self._mock_result_explanation(question, columns, rows, row_count)

    # =========================================================================
    # Mock Engine (Explicit dev/test mode only; disabled when ALLOW_MOCK_LLM=false)
    # =========================================================================

    def _mock_sql_generation(self, question: str) -> Dict[str, Any]:
        q = question.lower().strip()

        if any(w in q for w in ["weather", "president", "recipe", "capital of", "who wrote", "sports score"]):
            return {
                "sql": None,
                "explanation": "Query is outside the scope of the e-commerce database.",
                "clarification_needed": (
                    "The database tracks e-commerce customers, products, categories, orders, "
                    "order items, and payments. Could you ask a question related to sales, revenue, orders, or customers?"
                ),
                "is_mock": True,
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
                "is_mock": True,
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
                "is_mock": True,
            }

        if "monthly" in q or ("month" in q and "revenue" in q):
            month_expr = "TO_CHAR(o.order_date, 'YYYY-MM')" if self.is_postgres else "substr(o.order_date, 1, 7)"
            return {
                "sql": (
                    f"SELECT {month_expr} AS month, "
                    "ROUND(SUM(o.total_amount), 2) AS monthly_revenue, "
                    "COUNT(o.order_id) AS orders_count "
                    "FROM orders o "
                    "WHERE o.order_status = 'completed' "
                    f"GROUP BY {month_expr} "
                    "ORDER BY month ASC"
                ),
                "explanation": "Groups completed orders by month (YYYY-MM) and computes monthly revenue and order volume.",
                "clarification_needed": None,
                "is_mock": True,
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
                "is_mock": True,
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
                "is_mock": True,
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
                "is_mock": True,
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
                "is_mock": True,
            }

        if "payment" in q:
            return {
                "sql": (
                    "SELECT payment_method, payment_status, "
                    "COUNT(payment_id) AS transaction_count, "
                    "ROUND(SUM(amount), 2) AS total_processed "
                    "FROM payments "
                    "GROUP BY payment_method, payment_status "
                    "ORDER BY total_processed DESC"
                ),
                "explanation": "Breaks down transaction volumes and processed amounts by payment method and payment status.",
                "clarification_needed": None,
                "is_mock": True,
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
            "is_mock": True,
        }

    def _mock_sql_correction(self, question: str, failed_sql: str, error_message: str) -> Dict[str, Any]:
        corrected_sql = failed_sql or ""
        if "no such column" in error_message.lower() or "column does not exist" in error_message.lower():
            corrected_sql = re.sub(r"\bcustomers\.id\b", "customers.customer_id", corrected_sql, flags=re.IGNORECASE)
            corrected_sql = re.sub(r"\borders\.id\b", "orders.order_id", corrected_sql, flags=re.IGNORECASE)
            corrected_sql = re.sub(r"\bproducts\.id\b", "products.product_id", corrected_sql, flags=re.IGNORECASE)
        elif "group by" in error_message.lower():
            corrected_sql = (
                "SELECT c.region, ROUND(SUM(o.total_amount), 2) AS total_sales "
                "FROM customers c JOIN orders o ON c.customer_id = o.customer_id "
                "GROUP BY c.region ORDER BY total_sales DESC"
            )
        return {
            "sql": corrected_sql,
            "explanation": f"Corrected column references and grouping to resolve: {error_message[:60]}",
            "clarification_needed": None,
            "is_mock": True,
        }

    def _mock_result_explanation(
        self, question: str, columns: List[str], rows: List[Dict[str, Any]], row_count: int
    ) -> str:
        if row_count == 0 or not rows:
            return "No matching records were found in the database for the given criteria."
        first_row = rows[0]
        if row_count == 1:
            details = ", ".join([f"{k.replace('_', ' ').title()}: {v}" for k, v in first_row.items()])
            return f"The query returned 1 summary record. Key metrics are: {details}."
        metric_col = None
        label_col = columns[0]
        for col in columns[1:]:
            if isinstance(first_row.get(col), (int, float)):
                metric_col = col
                break
        summary = f"The query successfully analyzed {row_count} records to address: '{question}'.\n\n"
        if metric_col and label_col:
            top_item, top_val = first_row.get(label_col), first_row.get(metric_col)
            last_row = rows[-1]
            last_item, last_val = last_row.get(label_col), last_row.get(metric_col)
            summary += f"- Top Performer: **{top_item}** leads with **{top_val:,}** ({metric_col.replace('_', ' ')}).\n"
            if row_count > 1:
                summary += f"- Lowest in Range: **{last_item}** recorded **{last_val:,}** ({metric_col.replace('_', ' ')}).\n"
        summary += f"\nTotal entries displayed: {min(row_count, 10)}."
        return summary
