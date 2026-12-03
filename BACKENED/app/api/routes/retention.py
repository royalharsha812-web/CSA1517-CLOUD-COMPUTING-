"""Owner-scoped rule-based retention insights routes."""

from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_retention_service
from app.core.dependencies import get_current_user
from app.schemas.analytics import RetentionInsightsResponse
from app.schemas.common import UserContext
from app.services.retention_service import RetentionService

router = APIRouter(prefix="/api/retention", tags=["Retention Insights"])


@router.get("/insights", response_model=RetentionInsightsResponse)
def get_retention_insights(
    dataset_id: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    service: RetentionService = Depends(get_retention_service),
) -> RetentionInsightsResponse:
    return RetentionInsightsResponse(**service.get_insights(user.user_id, dataset_id=dataset_id))
