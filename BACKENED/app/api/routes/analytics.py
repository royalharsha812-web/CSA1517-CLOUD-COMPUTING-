"""Owner-scoped dashboard summary and interactive customer analytics routes."""

from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_analytics_service
from app.core.dependencies import get_current_user
from app.schemas.analytics import AnalyticsResponse, DashboardSummaryResponse
from app.schemas.common import UserContext
from app.services.analytics_service import AnalyticsService

router = APIRouter(tags=["Dashboard & Analytics"])


@router.get("/api/dashboard/summary", response_model=DashboardSummaryResponse)
def dashboard_summary(
    dataset_id: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> DashboardSummaryResponse:
    return DashboardSummaryResponse(**service.get_dashboard_summary(user.user_id, dataset_id=dataset_id))


@router.get("/api/analytics/overview", response_model=AnalyticsResponse)
def analytics_overview(
    dataset_id: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    contract_type: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> AnalyticsResponse:
    return AnalyticsResponse(
        **service.get_analytics(
            user.user_id,
            dataset_id=dataset_id,
            segment=segment,
            contract_type=contract_type,
            payment_method=payment_method,
            risk_level=risk_level,
        )
    )


@router.get("/api/analytics/churn")
def analytics_churn(
    dataset_id: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    contract_type: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    data = service.get_analytics(
        user.user_id,
        dataset_id=dataset_id,
        segment=segment,
        contract_type=contract_type,
        payment_method=payment_method,
        risk_level=risk_level,
    )
    return {
        "has_data": data["has_data"],
        "dataset_id": data["dataset_id"],
        "target_available": data["target_available"],
        "churn_by_contract": data["churn_by_contract"],
        "churn_by_tenure_band": data["churn_by_tenure_band"],
        "churn_by_payment_method": data["churn_by_payment_method"],
        "unavailable_charts": data["unavailable_charts"],
    }


@router.get("/api/analytics/segments")
def analytics_segments(
    dataset_id: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    data = service.get_analytics(user.user_id, dataset_id=dataset_id)
    return {
        "has_data": data["has_data"],
        "dataset_id": data["dataset_id"],
        "customer_by_segment": data["customer_by_segment"],
        "tenure_distribution": data["tenure_distribution"],
        "charges_distribution": data["charges_distribution"],
    }
