"""Owner-scoped single, batch, history, detail, and CSV export prediction routes."""

from typing import List
from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import get_prediction_service
from app.core.dependencies import get_current_user
from app.schemas.common import UserContext
from app.schemas.prediction import (
    BatchPredictionRequest,
    PredictionRunDetail,
    PredictionRunSummary,
    SinglePredictionRequest,
)
from app.services.prediction_service import PredictionService

router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.post("/single")
def predict_single(
    payload: SinglePredictionRequest,
    user: UserContext = Depends(get_current_user),
    service: PredictionService = Depends(get_prediction_service),
):
    return service.predict_single(payload, user_id=user.user_id, user_email=user.email)


@router.post("/batch", response_model=PredictionRunDetail)
def predict_batch(
    payload: BatchPredictionRequest,
    user: UserContext = Depends(get_current_user),
    service: PredictionService = Depends(get_prediction_service),
) -> PredictionRunDetail:
    return PredictionRunDetail(**service.predict_batch(payload, user_id=user.user_id, user_email=user.email))


@router.get("/history", response_model=List[PredictionRunSummary])
def prediction_history(
    limit: int = Query(default=50, ge=1, le=200),
    user: UserContext = Depends(get_current_user),
    service: PredictionService = Depends(get_prediction_service),
) -> List[PredictionRunSummary]:
    return [PredictionRunSummary(**r) for r in service.list_history(user.user_id, limit=limit)]


@router.get("/{prediction_id}", response_model=PredictionRunDetail)
def get_prediction_run(
    prediction_id: str,
    user: UserContext = Depends(get_current_user),
    service: PredictionService = Depends(get_prediction_service),
) -> PredictionRunDetail:
    return PredictionRunDetail(**service.get_run_detail(user.user_id, prediction_id))


@router.get("/{prediction_id}/export")
def export_prediction_run_csv(
    prediction_id: str,
    user: UserContext = Depends(get_current_user),
    service: PredictionService = Depends(get_prediction_service),
):
    csv_bytes = service.export_run_csv(user.user_id, prediction_id)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="prediction_run_{prediction_id}.csv"'},
    )
