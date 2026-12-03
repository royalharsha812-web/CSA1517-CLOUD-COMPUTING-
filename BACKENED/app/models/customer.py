"""SQLAlchemy ORM model for customer records."""

from datetime import datetime
from typing import Any, Dict, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JSONType, new_uuid, utc_now


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True, index=True
    )
    external_customer_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    segment: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    contract_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    tenure_months: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    monthly_charges: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_charges: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    payment_method: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    support_tickets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    churn_label: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(24), nullable=True, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    attributes: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    __table_args__ = (
        Index("ix_customers_owner_dataset", "owner_user_id", "dataset_id"),
        Index("ix_customers_owner_risk", "owner_user_id", "risk_level"),
    )

