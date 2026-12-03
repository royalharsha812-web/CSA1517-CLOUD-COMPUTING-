"""FastAPI application entrypoint for ClientPulse Analytics."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    analytics,
    customers,
    datasets,
    health,
    models,
    predictions,
    retention,
)
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.security import RateLimitMiddleware
from app.database.init_db import check_db_connection
from app.database.session import get_engine
from app.services.storage_service import get_storage_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings_provider = app.dependency_overrides.get(get_settings, get_settings)
    settings = settings_provider()
    setup_logging(settings.LOG_LEVEL)
    logger = get_logger(__name__)
    engine = get_engine(settings)
    db_connected = check_db_connection(engine)
    get_storage_service(settings)
    logger.info(
        "ClientPulse Analytics backend started",
        extra={
            "extra_data": {
                "environment": settings.ENVIRONMENT,
                "storage_provider": settings.STORAGE_PROVIDER,
                "data_provider": "postgresql",
                "database_connected": db_connected,
                "auth_mode": "none",
            }
        },
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ClientPulse Analytics API",
        description=(
            "Advanced Customer Relationship Analytics & Churn Prediction System API. "
            "Backed by PostgreSQL (SQLAlchemy 2.x + Alembic), Scikit-learn churn prediction pipelines, "
            "and local/GCS file storage."
        ),
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(
        RateLimitMiddleware,
        requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE,
    )

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(datasets.router)
    app.include_router(customers.router)
    app.include_router(analytics.router)
    app.include_router(models.router)
    app.include_router(predictions.router)
    app.include_router(retention.router)

    return app


app = create_app()
