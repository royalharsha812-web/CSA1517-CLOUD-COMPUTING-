"""Owner-scoped ML model training, listing, and evaluation metrics routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_ml_service, get_repo
from app.core.dependencies import get_current_user
from app.database.base import DataRepository
from app.schemas.common import UserContext
from app.schemas.model_ml import ModelMetadata, ModelTrainRequest
from app.services.ml_service import MLService

router = APIRouter(prefix="/api/models", tags=["Machine Learning Models"])


@router.post("/train", response_model=ModelMetadata, status_code=status.HTTP_201_CREATED)
def train_model(
    payload: ModelTrainRequest,
    user: UserContext = Depends(get_current_user),
    service: MLService = Depends(get_ml_service),
) -> ModelMetadata:
    return ModelMetadata(**service.train_model(user.user_id, payload))


@router.get("", response_model=List[ModelMetadata])
def list_models(
    dataset_id: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    service: MLService = Depends(get_ml_service),
) -> List[ModelMetadata]:
    return [ModelMetadata(**m) for m in service.list_models(user.user_id, dataset_id=dataset_id)]


@router.get("/training-runs")
def list_training_runs(
    dataset_id: Optional[str] = Query(default=None),
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
):
    return repo.list_training_runs(user.user_id, dataset_id=dataset_id)


@router.get("/{model_id}/metrics", response_model=ModelMetadata)
def get_model_metrics(
    model_id: str,
    user: UserContext = Depends(get_current_user),
    service: MLService = Depends(get_ml_service),
) -> ModelMetadata:
    return ModelMetadata(**service.get_model_or_404(user.user_id, model_id))
