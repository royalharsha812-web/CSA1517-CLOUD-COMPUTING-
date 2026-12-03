"""Schemas for customer records and CRUD operations."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CustomerBase(BaseModel):
    external_customer_id: Optional[str] = Field(default=None, max_length=100)
    name: str = Field(..., min_length=1, max_length=120)
    email: Optional[str] = Field(default=None, max_length=160)
    segment: Optional[str] = Field(default="Standard", max_length=80)
    contract_type: Optional[str] = Field(default=None, max_length=80)
    tenure_months: Optional[float] = Field(default=None, ge=0, le=1200)
    monthly_charges: Optional[float] = Field(default=None, ge=0, le=1000000)
    total_charges: Optional[float] = Field(default=None, ge=0, le=100000000)
    payment_method: Optional[str] = Field(default=None, max_length=100)
    support_tickets: Optional[int] = Field(default=0, ge=0, le=10000)
    churn_label: Optional[int] = Field(default=None, ge=0, le=1)
    attributes: Dict[str, Any] = Field(default_factory=dict)


class CustomerCreate(CustomerBase):
    dataset_id: Optional[str] = None


class CustomerUpdate(BaseModel):
    external_customer_id: Optional[str] = Field(default=None, max_length=100)
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[str] = Field(default=None, max_length=160)
    segment: Optional[str] = Field(default=None, max_length=80)
    contract_type: Optional[str] = Field(default=None, max_length=80)
    tenure_months: Optional[float] = Field(default=None, ge=0, le=1200)
    monthly_charges: Optional[float] = Field(default=None, ge=0, le=1000000)
    total_charges: Optional[float] = Field(default=None, ge=0, le=100000000)
    payment_method: Optional[str] = Field(default=None, max_length=100)
    support_tickets: Optional[int] = Field(default=None, ge=0, le=10000)
    churn_label: Optional[int] = Field(default=None, ge=0, le=1)
    attributes: Optional[Dict[str, Any]] = None


class CustomerRecord(CustomerBase):
    id: str
    dataset_id: Optional[str] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None  # Low, Medium, High
    is_demo: bool = False
    created_at: str
    updated_at: str


class CustomerListResponse(BaseModel):
    items: List[CustomerRecord]
    total: int
    page: int
    page_size: int
    total_pages: int

