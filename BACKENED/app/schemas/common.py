"""Common schemas for authentication, settings, and paginated responses."""

from typing import Any, Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class UserContext(BaseModel):
    user_id: str
    email: str
    display_name: str
    role: str = "analyst"
    auth_mode: str = "local_dev"


class HealthResponse(BaseModel):
    status: str = "healthy"
    app_name: str
    version: str
    environment: str
    storage_provider: str
    data_provider: str
    auth_mode: str
    timestamp: str


class SettingsStatusResponse(BaseModel):
    app_name: str
    environment: str
    storage_provider: str
    storage_label: str
    data_provider: str
    data_label: str
    auth_mode: str
    cloud_configured: Dict[str, bool]
    gcp_project_configured: bool
    gcs_bucket_configured: bool
    firebase_configured: bool
    max_upload_size_mb: int
    risk_threshold_low: float
    risk_threshold_high: float
    user_profile: Dict[str, Any]
    guidance: List[str]


class SettingsUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    low_risk_threshold: Optional[float] = Field(default=None, ge=0.05, le=0.50)
    high_risk_threshold: Optional[float] = Field(default=None, ge=0.40, le=0.95)
    default_dataset_id: Optional[str] = None

