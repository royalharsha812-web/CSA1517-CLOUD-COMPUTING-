"""SQLAlchemy ORM models for prediction runs and individual customer predictions."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JSONType, new_uuid, utc_now


class PredictionRun(Base):
    __tablename__ = "prediction_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_type: Mapped[str] = mapped_column(String(24), nullable=False)  # single, batch
    model_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("model_metadata.id", ondelete="SET NULL"), nullable=True, index=True
    )
    model_name: Mapped[str] = mapped_column(String(160), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    dataset_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    dataset_name: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    total_processed: Mapped[int] = mapped_column(Integer, nullable=False)
    high_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    medium_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    low_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_probability: Mapped[float] = mapped_column(Float, nullable=False)
    thresholds: Mapped[Dict[str, float]] = mapped_column(JSONType, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (Index("ix_prediction_runs_owner_created", "owner_user_id", "created_at"),)


class PredictionRecord(Base):
    __tablename__ = "predictions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("prediction_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    external_customer_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    customer_label: Mapped[str] = mapped_column(String(160), nullable=False)
    model_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("model_metadata.id", ondelete="SET NULL"), nullable=True
    )
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    churn_probability: Mapped[float] = mapped_column(Float, nullable=False)
    churn_probability_pct: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_class: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_band: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    top_factors: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    input_features: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (Index("ix_predictions_owner_run", "owner_user_id", "run_id"),)

