"""
Tests for OpenAI integration using a MOCKED OpenAI SDK client.
These tests verify request/response handling, structured errors, health status,
SQLGlot re-validation on corrections, and no silent fallback to mock mode.
They do NOT claim live OpenAI API verification.
"""
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest
from openai import AuthenticationError, RateLimitError, APITimeoutError

from backend.app.core.config import settings
from backend.app.services.llm_service import LLMService, LLMServiceError
from backend.app.services.schema_service import SchemaService
from backend.app.services.sql_validator import SQLValidator
from backend.app.services.query_executor import QueryExecutor
from backend.app.services.result_explainer import ResultExplainer
from backend.app.services.sql_generator import SQLGenerationPipeline


def _make_completion(content: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


def _make_httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


@pytest.fixture
def openai_llm_service(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-fake-key-12345")
    mock_client = MagicMock()
    mock_client.with_options.return_value = mock_client
    service = LLMService(client=mock_client, provider="openai")
    assert service.is_mock is False
    return service, mock_client


def test_openai_sql_generation_and_explanation_success(openai_llm_service, test_engine, test_db_session):
    service, mock_client = openai_llm_service

    sql_payload = json.dumps({
        "sql": "SELECT p.product_name, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue FROM products p JOIN order_items oi ON p.product_id = oi.product_id GROUP BY p.product_id, p.product_name ORDER BY total_revenue DESC LIMIT 5",
        "explanation": "Top 5 products by revenue.",
        "clarification_needed": None,
    })
    mock_client.chat.completions.create.side_effect = [
        _make_completion(sql_payload),
        _make_completion("Based on the returned rows, the top product leads revenue."),
    ]

    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=service,
        result_explainer=ResultExplainer(llm_service=service),
    )

    res = pipeline.process_query("What are the top 5 products by revenue?", db_session=test_db_session)
    assert res.execution_status == "success"
    assert res.is_mock is False
    assert res.row_count > 0
    assert "Based on the returned rows" in res.explanation


def test_openai_malformed_json_raises_error_no_mock_fallback(openai_llm_service):
    service, mock_client = openai_llm_service
    mock_client.chat.completions.create.return_value = _make_completion("not valid json {{{")

    with pytest.raises(LLMServiceError) as exc_info:
        service.generate_sql("Top products?", "Table: products")
    assert exc_info.value.error_type == "malformed_response"


def test_openai_missing_sql_and_clarification_raises_error(openai_llm_service):
    service, mock_client = openai_llm_service
    mock_client.chat.completions.create.return_value = _make_completion(
        json.dumps({"sql": None, "clarification_needed": None, "explanation": "empty"})
    )

    with pytest.raises(LLMServiceError) as exc_info:
        service.generate_sql("Top products?", "Table: products")
    assert exc_info.value.error_type == "malformed_response"


def test_openai_authentication_error_no_mock_fallback(openai_llm_service, test_engine, test_db_session):
    service, mock_client = openai_llm_service
    mock_client.chat.completions.create.side_effect = AuthenticationError(
        message="Invalid API key",
        response=_make_httpx_response(401),
        body={"error": {"message": "Incorrect API key"}},
    )

    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=service,
        result_explainer=ResultExplainer(llm_service=service),
    )

    res = pipeline.process_query("What are the top 5 products by revenue?", db_session=test_db_session)
    assert res.execution_status == "error"
    assert res.generated_sql is None
    assert "authentication_error" in res.error_message


def test_openai_rate_limit_error_no_mock_fallback(openai_llm_service):
    service, mock_client = openai_llm_service
    mock_client.chat.completions.create.side_effect = RateLimitError(
        message="Rate limit exceeded",
        response=_make_httpx_response(429),
        body={"error": {"message": "Rate limit exceeded"}},
    )

    with pytest.raises(LLMServiceError) as exc_info:
        service.generate_sql("Top products?", "Table: products")
    assert exc_info.value.error_type == "rate_limit_error"


def test_openai_timeout_error_no_mock_fallback(openai_llm_service):
    service, mock_client = openai_llm_service
    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    mock_client.chat.completions.create.side_effect = APITimeoutError(request=req)

    with pytest.raises(LLMServiceError) as exc_info:
        service.generate_sql("Top products?", "Table: products")
    assert exc_info.value.error_type == "timeout_error"


def test_health_check_modes(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    # 1. Mock Mode
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    mock_mode_health = LLMService().check_health()
    assert mock_mode_health["llm_mode"] == "Mock Mode"
    assert mock_mode_health["llm_operational"] is True
    assert mock_mode_health["openai_configured"] is False

    # 2. OpenAI Mode (operational)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-fake-key-12345")
    ok_client = MagicMock()
    ok_client.with_options.return_value = ok_client
    ok_client.models.list.return_value = SimpleNamespace(data=[SimpleNamespace(id="gpt-4o-mini")])
    openai_health = LLMService(client=ok_client).check_health()
    assert openai_health["llm_mode"] == "OpenAI Mode"
    assert openai_health["llm_operational"] is True
    assert openai_health["openai_configured"] is True

    # 3. Unavailable (auth failure)
    bad_client = MagicMock()
    bad_client.with_options.return_value = bad_client
    bad_client.models.list.side_effect = AuthenticationError(
        message="Invalid API key",
        response=_make_httpx_response(401),
        body=None,
    )
    unavail_health = LLMService(client=bad_client).check_health()
    assert unavail_health["llm_mode"] == "Unavailable"
    assert unavail_health["llm_operational"] is False
    assert unavail_health["openai_configured"] is True
    assert unavail_health["llm_error"] is not None


def test_error_correction_revalidates_with_sqlglot(openai_llm_service, test_engine, test_db_session):
    service, mock_client = openai_llm_service

    # Attempt 0: valid SELECT syntax, but references nonexistent column -> DB execution error
    # Attempt 1 (correction): tries unsafe DROP TABLE -> MUST be rejected by SQLGlot!
    # Attempt 2 (correction): valid SELECT -> succeeds!
    mock_client.chat.completions.create.side_effect = [
        _make_completion(json.dumps({
            "sql": "SELECT nonexistent_col FROM customers LIMIT 5",
            "explanation": "Initial attempt",
            "clarification_needed": None,
        })),
        _make_completion(json.dumps({
            "sql": "DROP TABLE customers",
            "explanation": "Unsafe correction",
            "clarification_needed": None,
        })),
        _make_completion(json.dumps({
            "sql": "SELECT name, region FROM customers LIMIT 5",
            "explanation": "Fixed column name",
            "clarification_needed": None,
        })),
        _make_completion("Returned 5 customers from the database."),
    ]

    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=service,
        result_explainer=ResultExplainer(llm_service=service),
    )

    res = pipeline.process_query("Show 5 customers", db_session=test_db_session)
    assert res.execution_status == "success"
    assert res.correction_attempts == 2
    assert res.row_count == 5
    assert "SELECT" in res.generated_sql.upper()


def test_result_explanation_empty_and_error_handling(openai_llm_service):
    service, mock_client = openai_llm_service

    # Empty result grounding
    mock_client.chat.completions.create.return_value = _make_completion(
        "No matching records were found for the specified filter."
    )
    explanation = service.explain_results(
        question="Orders from Mars",
        sql="SELECT * FROM orders WHERE 1=0 LIMIT 100",
        columns=["order_id"],
        rows=[],
        row_count=0,
        execution_time_ms=1.2,
    )
    assert "No matching records" in explanation

    # API error during explanation must raise LLMServiceError, not return mock text
    mock_client.chat.completions.create.side_effect = RateLimitError(
        message="Quota exceeded",
        response=_make_httpx_response(429),
        body=None,
    )
    with pytest.raises(LLMServiceError) as exc_info:
        service.explain_results(
            question="Orders",
            sql="SELECT order_id FROM orders LIMIT 5",
            columns=["order_id"],
            rows=[{"order_id": 1}],
            row_count=1,
            execution_time_ms=1.0,
        )
    assert exc_info.value.error_type == "rate_limit_error"
