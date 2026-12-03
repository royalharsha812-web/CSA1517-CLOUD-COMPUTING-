"""Schemas for ML model training, evaluation metrics, and explainability."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ModelTrainRequest(BaseModel):
    dataset_id: str
    algorithm: str = Field(..., pattern="^(logistic_regression|random_forest)$")
    model_name: Optional[str] = Field(default=None, max_length=100)
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    class_imbalance_strategy: str = Field(default="none", pattern="^(none|balanced)$")
    excluded_columns: List[str] = Field(default_factory=list)


class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float
    direction: Optional[str] = None  # positive, negative, magnitude
    raw_coefficient: Optional[float] = None
    explanation_type: str


class ModelMetrics(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: Optional[float] = None
    confusion_matrix: List[List[int]]
    class_distribution: Dict[str, Dict[str, int]]
    evaluation_note: str


class ModelMetadata(BaseModel):
    id: str
    name: str
    algorithm: str
    algorithm_label: str
    version: str
    dataset_id: str
    dataset_name: str
    target_column: str
    feature_columns: List[str]
    excluded_columns: List[str]
    feature_schema: Dict[str, str]
    class_imbalance_strategy: str
    test_size: float
    random_seed: int
    train_rows: int
    test_rows: int
    metrics: ModelMetrics
    feature_importance: List[FeatureImportanceItem]
    explainability_disclaimer: str
    artifact_path: str
    is_demo: bool = False
    status: str
    created_at: str

