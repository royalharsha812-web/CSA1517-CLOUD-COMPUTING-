"""FastAPI dependency providers for PostgreSQL repositories and services."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.dependencies import get_db
from app.database.base import DataRepository
from app.database.factory import get_repository
from app.services.analytics_service import AnalyticsService
from app.services.dataset_service import DatasetService
from app.services.ml_service import MLService
from app.services.prediction_service import PredictionService
from app.services.retention_service import RetentionService
from app.services.storage_service import StorageService, get_storage_service


def get_repo(db: Session = Depends(get_db)) -> DataRepository:
    return get_repository(db)


def get_storage(settings: Settings = Depends(get_settings)) -> StorageService:
    return get_storage_service(settings)


def get_dataset_service(
    repo: DataRepository = Depends(get_repo),
    storage: StorageService = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> DatasetService:
    return DatasetService(repo=repo, storage=storage, settings=settings)


def get_ml_service(
    repo: DataRepository = Depends(get_repo),
    storage: StorageService = Depends(get_storage),
    dataset_service: DatasetService = Depends(get_dataset_service),
    settings: Settings = Depends(get_settings),
) -> MLService:
    return MLService(repo=repo, storage=storage, dataset_service=dataset_service, settings=settings)


def get_prediction_service(
    repo: DataRepository = Depends(get_repo),
    ml_service: MLService = Depends(get_ml_service),
    dataset_service: DatasetService = Depends(get_dataset_service),
    settings: Settings = Depends(get_settings),
) -> PredictionService:
    return PredictionService(
        repo=repo,
        ml_service=ml_service,
        dataset_service=dataset_service,
        settings=settings,
    )


def get_analytics_service(repo: DataRepository = Depends(get_repo)) -> AnalyticsService:
    return AnalyticsService(repo=repo)


def get_retention_service(repo: DataRepository = Depends(get_repo)) -> RetentionService:
    return RetentionService(repo=repo)
