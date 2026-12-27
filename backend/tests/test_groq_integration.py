"""
Tests for Groq integration using a MOCKED OpenAI-compatible SDK client.
Verifies provider resolution (Groq preferred over OpenAI), SQL generation,
error handling (auth, 429 rate limits, timeouts, malformed JSON),
no silent fallback to Mock Mode, health reporting, and SQLGlot security.
These tests do NOT claim live Groq API verification.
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
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


@pytest.fixture
def groq_llm_service(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_fake_groq_key_12345")
    monkeypatch.setattr(settings, "GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-optional-openai-key")
    mock_client = MagicMock()
    mock_client.with_options.return_value = mock_client
    service = LLMService(client=mock_client)
    assert service.provider == "groq"
    assert service.model == "openai/gpt-oss-20b"
    assert service.is_mock is False
    return service, mock_client


def test_groq_preferred_over_openai_in_auto_mode(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_fake_key")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-fake-key")
    assert settings.resolved_llm_provider == "groq"


def test_groq_sql_generation_and_explanation_success(groq_llm_service, test_engine, test_db_session):
    service, mock_client = groq_llm_service

    sql_payload = json.dumps({
        "sql": "SELECT cat.category_name, COUNT(DISTINCT o.order_id) AS order_count FROM categories cat JOIN products p ON cat.category_id = p.category_id JOIN order_items oi ON p.product_id = oi.product_id JOIN orders o ON oi.order_id = o.order_id GROUP BY cat.category_id, cat.category_name ORDER BY order_count DESC",
        "explanation": "Counts orders per category.",
        "clarification_needed": None,
    })
    mock_client.chat.completions.create.side_effect = [
        _make_completion(sql_payload),
        _make_completion("Electronics leads all categories by order count."),
    ]

    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=service,
        result_explainer=ResultExplainer(llm_service=service),
    )

    res = pipeline.process_query("Which category has the most orders?", db_session=test_db_session)
    assert res.execution_status == "success"
    assert res.is_mock is False
    assert res.row_count > 0
    assert "LIMIT 100" in res.generated_sql
    assert "Electronics leads" in res.explanation


def test_groq_rate_limit_no_mock_fallback(groq_llm_service, test_engine, test_db_session):
    service, mock_client = groq_llm_service
    mock_client.chat.completions.create.side_effect = RateLimitError(
        message="Rate limit reached for openai/gpt-oss-20b",
        response=_make_httpx_response(429),
        body={"error": {"message": "Rate limit reached"}},
    )

    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=service,
        result_explainer=ResultExplainer(llm_service=service),
    )

    res = pipeline.process_query("Which five products generated the highest revenue?", db_session=test_db_session)
    assert res.execution_status == "error"
    assert res.generated_sql is None
    assert "rate_limit_error" in res.error_message


def test_groq_auth_timeout_and_malformed_errors(groq_llm_service):
    service, mock_client = groq_llm_service

    mock_client.chat.completions.create.side_effect = AuthenticationError(
        message="Invalid Groq API key",
        response=_make_httpx_response(401),
        body=None,
    )
    with pytest.raises(LLMServiceError) as exc_auth:
        service.generate_sql("Top products?", "Table: products")
    assert exc_auth.value.error_type == "authentication_error"

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    mock_client.chat.completions.create.side_effect = APITimeoutError(request=req)
    with pytest.raises(LLMServiceError) as exc_timeout:
        service.generate_sql("Top products?", "Table: products")
    assert exc_timeout.value.error_type == "timeout_error"

    mock_client.chat.completions.create.side_effect = None
    mock_client.chat.completions.create.return_value = _make_completion("not-json")
    with pytest.raises(LLMServiceError) as exc_json:
        service.generate_sql("Top products?", "Table: products")
    assert exc_json.value.error_type == "malformed_response"


def test_groq_health_reporting(monkeypatch):
    # Explicit groq with missing key -> Unavailable (never silent Mock Mode)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    unavail = LLMService().check_health()
    assert unavail["llm_provider"] == "groq"
    assert unavail["llm_mode"] == "Unavailable"
    assert unavail["llm_operational"] is False

    # Operational Groq Mode
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_fake_key")
    ok_client = MagicMock()
    ok_client.with_options.return_value = ok_client
    ok_client.models.list.return_value = SimpleNamespace(data=[SimpleNamespace(id="openai/gpt-oss-20b")])
    healthy = LLMService(client=ok_client).check_health()
    assert healthy["llm_provider"] == "groq"
    assert healthy["llm_mode"] == "Groq Mode"
    assert healthy["llm_model"] == "openai/gpt-oss-20b"
    assert healthy["llm_operational"] is True
    assert healthy["groq_configured"] is True


def test_groq_unsafe_sql_rejected_by_sqlglot(groq_llm_service, test_engine, test_db_session):
    service, mock_client = groq_llm_service
    monkeypatch_limit = 3
    mock_client.chat.completions.create.return_value = _make_completion(
        json.dumps({
            "sql": "DROP TABLE customers",
            "explanation": "Unsafe SQL",
            "clarification_needed": None,
        })
    )

    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=service,
        result_explainer=ResultExplainer(llm_service=service),
    )

    res = pipeline.process_query("Drop all customer records", db_session=test_db_session)
    assert res.execution_status == "rejected"
    assert "Security/Validation Rejection" in res.error_message
    assert res.correction_attempts == monkeypatch_limit
