import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app.core.config import settings
from backend.app.core.logging import setup_logging, logger, request_id_ctx
from backend.app.database.connection import primary_engine, readonly_engine
from backend.app.models.ecommerce import Base
import backend.app.models.history  # Ensures history model is registered with Base
from backend.app.api.health import router as health_router
from backend.app.api.schema import router as schema_router
from backend.app.api.query import router as query_router

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail fast or warn appropriately on startup
    try:
        Base.metadata.create_all(bind=primary_engine)
        logger.info("Database schema verified on startup.")
    except Exception as e:
        logger.error(f"Database initialization warning: {e}")
        if settings.is_production:
            raise

    yield

    primary_engine.dispose()
    readonly_engine.dispose()
    logger.info("Database engines disposed cleanly.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Natural Language to SQL Analytics Agent API powered by GenAI and SQLGlot AST validation.",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
    lifespan=lifespan,
)

# Strict CORS configuration (never combine '*' with allow_credentials=True)
origins = settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else []
allow_creds = "*" not in origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_creds,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
)


@app.middleware("http")
async def request_context_and_security_headers(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    token = request_id_ctx.set(req_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    finally:
        request_id_ctx.reset(token)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server exception")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again later."},
    )


# Mount API Routers
app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(schema_router, prefix=settings.API_V1_STR)
app.include_router(query_router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "health_check": f"{settings.API_V1_STR}/health",
    }
