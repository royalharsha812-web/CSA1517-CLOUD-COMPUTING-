"""Schemas for single/batch churn prediction and prediction history."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PredictionFactor(BaseModel):
    feature: str
    value: Any = None
    impact_score: float
    direction: str  # increases_risk, decreases_risk, influential
    description: str


class SinglePredictionRequest(BaseModel):
    model_id: str
    customer_id: Optional[str] = None
    features: Dict[str, Any] = Field(default_factory=dict)
    save_to_history: bool = True


class BatchPredictionRequest(BaseModel):
    model_id: str
    dataset_id: str


class PredictionItem(BaseModel):
    id: str
    run_id: str
    customer_id: Optional[str] = None
    external_customer_id: Optional[str] = None
    customer_label: str
    model_id: str
    model_version: str
    churn_probability: float
    churn_probability_pct: float
    predicted_class: int
    predicted_label: str
    risk_level: str  # Low, Medium, High
    top_factors: List[PredictionFactor] = []
    input_features: Dict[str, Any] = {}
    disclaimer: str
    created_at: str


class PredictionRunSummary(BaseModel):
    id: str
    run_type: str  # single, batch
    model_id: str
    model_name: str
    model_version: str
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    total_processed: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    avg_probability: float
    thresholds: Dict[str, float]
    status: str
    created_by: str
    created_at: str


class PredictionRunDetail(BaseModel):
    run: PredictionRunSummary
    predictions: List[PredictionItem]
    disclaimer: str

