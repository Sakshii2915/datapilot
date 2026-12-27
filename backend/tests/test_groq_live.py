"""
Live Groq API integration tests.
These tests are skipped unless a real GROQ_API_KEY is configured in the environment/.env.
"""
import pytest
from backend.app.core.config import settings
from backend.app.services.llm_service import LLMService
from backend.app.services.schema_service import SchemaService
from backend.app.services.sql_validator import SQLValidator
from backend.app.services.query_executor import QueryExecutor
from backend.app.services.result_explainer import ResultExplainer
from backend.app.services.sql_generator import SQLGenerationPipeline


requires_live_groq = pytest.mark.skipif(
    not settings.has_groq_key,
    reason="GROQ_API_KEY is not configured; live Groq tests skipped."
)


@requires_live_groq
def test_live_groq_health_check():
    health = LLMService(provider="groq").check_health()
    assert health["llm_provider"] == "groq"
    assert health["llm_mode"] == "Groq Mode"
    assert health["llm_operational"] is True


@requires_live_groq
def test_live_groq_end_to_end_query(test_engine, test_db_session):
    llm = LLMService(provider="groq")
    pipeline = SQLGenerationPipeline(
        schema_service=SchemaService(engine=test_engine),
        sql_validator=SQLValidator(max_limit=100),
        query_executor=QueryExecutor(readonly_engine=test_engine),
        llm_service=llm,
        result_explainer=ResultExplainer(llm_service=llm),
    )
    res = pipeline.process_query("Which five products generated the highest revenue?", db_session=test_db_session)
    assert res.execution_status == "success"
    assert res.is_mock is False
    assert res.row_count > 0
    assert res.explanation
