"""Health check and workspace settings status routes."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends

from app.api.deps import get_repo
from app.core.config import Settings, get_settings
from app.core.dependencies import get_current_user
from app.core.exceptions import ValidationAppError
from app.database.base import DataRepository
from app.database.init_db import check_db_connection
from app.database.session import get_engine
from app.schemas.common import (
    HealthResponse,
    SettingsStatusResponse,
    SettingsUpdateRequest,
    UserContext,
)

router = APIRouter(tags=["Health & Settings"])


@router.get("/")
def root_info(settings: Settings = Depends(get_settings)):
    return {
        "service": f"{settings.APP_NAME} API",
        "version": settings.APP_VERSION,
        "status": "running",
        "health": "/api/health",
        "docs": "/docs",
    }


@router.get("/api/health", response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    db_ok = check_db_connection(get_engine(settings))
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        storage_provider=settings.STORAGE_PROVIDER,
        data_provider="postgresql",
        auth_mode="none",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/api/settings/status", response_model=SettingsStatusResponse)
def get_settings_status(
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
) -> SettingsStatusResponse:
    prefs = repo.get_preferences(user.user_id)
    low_t = float(prefs.get("low_risk_threshold", settings.RISK_THRESHOLD_LOW))
    high_t = float(prefs.get("high_risk_threshold", settings.RISK_THRESHOLD_HIGH))
    display_name = prefs.get("display_name", user.display_name)

    gcp_proj = bool(settings.GCP_PROJECT_ID and settings.GCP_PROJECT_ID != "your-gcp-project-id")
    gcs_bucket = bool(settings.GCS_BUCKET_NAME and settings.GCS_BUCKET_NAME != "your-clientpulse-bucket")

    guidance = [
        "PostgreSQL (SQLAlchemy 2.x + Alembic) is the primary relational database for datasets, customers, models, and predictions.",
        "File objects (uploaded CSVs and Joblib model artifacts) use local disk storage by default (STORAGE_PROVIDER=local).",
        "Set STORAGE_PROVIDER=gcs and GCS_BUCKET_NAME to store CSVs and artifacts in Google Cloud Storage (optional).",
        "Authentication is disabled; all workspace routes are directly accessible.",
    ]

    return SettingsStatusResponse(
        app_name=settings.APP_NAME,
        environment=settings.ENVIRONMENT,
        storage_provider=settings.STORAGE_PROVIDER,
        storage_label="Google Cloud Storage" if settings.STORAGE_PROVIDER == "gcs" else "Local Filesystem",
        data_provider="postgresql",
        data_label="PostgreSQL (SQLAlchemy + Alembic)",
        auth_mode="none",
        cloud_configured={
            "gcs": settings.STORAGE_PROVIDER == "gcs" and gcs_bucket,
            "postgresql": check_db_connection(get_engine(settings)),
        },
        gcp_project_configured=gcp_proj,
        gcs_bucket_configured=gcs_bucket,
        firebase_configured=False,
        max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
        risk_threshold_low=low_t,
        risk_threshold_high=high_t,
        user_profile={
            "user_id": user.user_id,
            "email": user.email,
            "display_name": display_name,
            "role": user.role,
            "auth_mode": "none",
            "default_dataset_id": prefs.get("default_dataset_id"),
        },
        guidance=guidance,
    )


@router.put("/api/settings/preferences")
def update_preferences(
    payload: SettingsUpdateRequest,
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
):
    existing = repo.get_preferences(user.user_id)
    low = (
        payload.low_risk_threshold
        if payload.low_risk_threshold is not None
        else float(existing.get("low_risk_threshold", settings.RISK_THRESHOLD_LOW))
    )
    high = (
        payload.high_risk_threshold
        if payload.high_risk_threshold is not None
        else float(existing.get("high_risk_threshold", settings.RISK_THRESHOLD_HIGH))
    )
    if low >= high:
        raise ValidationAppError("Low risk threshold must be strictly less than high risk threshold.")

    updated = {
        "user_id": user.user_id,
        "email": user.email,
        "display_name": payload.display_name or existing.get("display_name") or user.display_name,
        "role": user.role,
        "low_risk_threshold": round(low, 2),
        "high_risk_threshold": round(high, 2),
        "default_dataset_id": (
            payload.default_dataset_id
            if payload.default_dataset_id is not None
            else existing.get("default_dataset_id")
        ),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    return repo.upsert_preferences(user.user_id, updated)
