"""Schemas for dashboard overview, customer analytics, and rule-based retention insights."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class DashboardSummaryResponse(BaseModel):
    has_data: bool
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    dataset_status: Optional[str] = None
    is_demo: bool = False
    last_updated: Optional[str] = None
    kpis: Dict[str, Any]
    churn_distribution: List[Dict[str, Any]]
    risk_distribution: List[Dict[str, Any]]
    segment_distribution: List[Dict[str, Any]]
    recent_predictions: List[Dict[str, Any]]
    high_risk_preview: List[Dict[str, Any]]


class UnavailableChartNote(BaseModel):
    chart_id: str
    title: str
    reason: str


class AnalyticsResponse(BaseModel):
    has_data: bool
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    total_filtered_customers: int
    available_filters: Dict[str, List[str]]
    churn_by_contract: List[Dict[str, Any]]
    churn_by_tenure_band: List[Dict[str, Any]]
    churn_by_payment_method: List[Dict[str, Any]]
    customer_by_segment: List[Dict[str, Any]]
    tenure_distribution: List[Dict[str, Any]]
    charges_distribution: List[Dict[str, Any]]
    unavailable_charts: List[UnavailableChartNote] = []
    target_available: bool = False


class RetentionInsightItem(BaseModel):
    id: str
    rule_name: str
    priority: str  # High, Medium, Low
    category: str  # Service Quality, Contract & Tenure, Billing & Payment, Account Outreach
    affected_customer_count: int
    sample_customers: List[Dict[str, Any]]
    observation: str
    recommended_action: str
    source_type: str = "Rule-Based Heuristic"


class RetentionInsightsResponse(BaseModel):
    has_data: bool
    dataset_id: Optional[str] = None
    dataset_name: Optional[str] = None
    disclaimer: str
    insights: List[RetentionInsightItem]

