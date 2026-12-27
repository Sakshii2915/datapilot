"""
Live OpenAI API integration tests.
These tests are skipped unless a real OPENAI_API_KEY is configured in the environment/.env.
"""
import pytest
from backend.app.core.config import settings
from backend.app.services.llm_service import LLMService
from backend.app.services.schema_service import SchemaService
from backend.app.services.sql_validator import SQLValidator
from backend.app.services.query_executor import QueryExecutor
from backend.app.services.result_explainer import ResultExplainer
from backend.app.services.sql_generator import SQLGenerationPipeline


requires_live_openai = pytest.mark.skipif(
    not settings.has_openai_key,
    reason="OPENAI_API_KEY is not configured; live OpenAI tests skipped."
)


@requires_live_openai
def test_live_openai_health_check():
    health = LLMService(provider="openai").check_health()
    assert health["llm_provider"] == "openai"
    assert health["llm_mode"] == "OpenAI Mode"
    assert health["llm_operational"] is True


@requires_live_openai
def test_live_openai_end_to_end_query(test_engine, test_db_session):
    llm = LLMService(provider="openai")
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
