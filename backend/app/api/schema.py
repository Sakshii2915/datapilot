from typing import List
from fastapi import APIRouter, HTTPException, Depends
from backend.app.schemas.schema import DatabaseSchemaResponse, TableSchema
from backend.app.services.schema_service import SchemaService
from backend.app.database.connection import primary_engine
from backend.app.core.security import require_api_auth, require_writable_mode

router = APIRouter(prefix="/schema", tags=["Schema Intelligence"])

# Shared process-level singleton so TTL caching is effective across requests
_shared_schema_service = SchemaService(engine=primary_engine)


def get_schema_service() -> SchemaService:
    return _shared_schema_service


@router.get("", response_model=DatabaseSchemaResponse)
def get_full_schema(schema_service: SchemaService = Depends(get_schema_service)):
    """Returns the dynamic database schema for permitted analytics tables."""
    return schema_service.get_database_schema()


@router.get("/tables", response_model=List[str])
def list_tables(schema_service: SchemaService = Depends(get_schema_service)):
    """Returns the list of all permitted business tables."""
    schema = schema_service.get_database_schema()
    return [t.name for t in schema.tables]


@router.get("/tables/{table_name}", response_model=TableSchema)
def get_table_details(table_name: str, schema_service: SchemaService = Depends(get_schema_service)):
    """Returns detailed schema, columns, constraints, and sample values for a single table."""
    table = schema_service.get_table_schema(table_name)
    if not table:
        raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found in database.")
    return table


@router.post("/refresh", dependencies=[Depends(require_writable_mode), Depends(require_api_auth)])
def refresh_schema_cache(schema_service: SchemaService = Depends(get_schema_service)):
    """Forces cache invalidation and re-inspects the live database schema."""
    schema_service.refresh_cache()
    schema = schema_service.get_database_schema(force_refresh=True)
    return {"message": "Schema cache refreshed successfully", "table_count": len(schema.tables)}
