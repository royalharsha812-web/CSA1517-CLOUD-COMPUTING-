"""Schemas for dataset upload, preview, profiling, column mapping, and validation."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ColumnProfile(BaseModel):
    original_name: str
    normalized_name: str
    inferred_type: str  # numeric, categorical, boolean, identifier, datetime
    missing_count: int
    missing_pct: float
    unique_count: int
    sample_values: List[Any] = []


class ColumnMapping(BaseModel):
    target_column: Optional[str] = None
    customer_id_column: Optional[str] = None
    name_column: Optional[str] = None
    email_column: Optional[str] = None
    segment_column: Optional[str] = None
    contract_column: Optional[str] = None
    tenure_column: Optional[str] = None
    monthly_charges_column: Optional[str] = None
    total_charges_column: Optional[str] = None
    payment_method_column: Optional[str] = None
    support_tickets_column: Optional[str] = None
    feature_columns: List[str] = Field(default_factory=list)


class ValidationReport(BaseModel):
    is_valid_csv: bool
    training_eligible: bool
    row_count: int
    column_count: int
    duplicate_rows: int
    total_missing_cells: int
    invalid_numeric_cells: int
    target_column: Optional[str] = None
    target_classes: List[str] = []
    target_distribution: Dict[str, int] = {}
    errors: List[str] = []
    warnings: List[str] = []
    notes: List[str] = []


class DatasetSummary(BaseModel):
    id: str
    name: str
    original_filename: str
    storage_provider: str
    storage_path: str
    processed_path: Optional[str] = None
    file_size_bytes: int
    row_count: int
    column_count: int
    columns: List[str]
    column_profiles: List[ColumnProfile] = []
    column_mapping: Optional[ColumnMapping] = None
    validation_report: Optional[ValidationReport] = None
    is_demo: bool = False
    status: str  # uploaded, validated, analytics_only, error
    created_at: str
    updated_at: str


class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    dataset_name: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    total_rows: int
    preview_rows: int


class DatasetValidateRequest(BaseModel):
    mapping: ColumnMapping
    sync_customers: bool = True

