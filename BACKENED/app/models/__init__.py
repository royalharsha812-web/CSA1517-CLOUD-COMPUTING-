"""Export all SQLAlchemy ORM models so Alembic metadata discovers every table."""

from app.database.base import Base
from app.models.customer import Customer
from app.models.dataset import Dataset
from app.models.model_metadata import ModelMetadataRecord
from app.models.prediction import PredictionRecord, PredictionRun
from app.models.retention_insight import RetentionInsightRecord
from app.models.training_run import TrainingRun
from app.models.user import RevokedToken, User

__all__ = [
    "Base",
    "User",
    "RevokedToken",
    "Dataset",
    "Customer",
    "ModelMetadataRecord",
    "TrainingRun",
    "PredictionRun",
    "PredictionRecord",
    "RetentionInsightRecord",
]

