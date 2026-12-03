"""SQLAlchemy ORM model for trained churn prediction model metadata."""

from datetime import datetime
from typing import Any, Dict, List
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JSONType, new_uuid, utc_now


class ModelMetadataRecord(Base):
    __tablename__ = "model_metadata"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_name: Mapped[str] = mapped_column(String(160), nullable=False)
    model_name: Mapped[str] = mapped_column(String(160), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(64), nullable=False)
    algorithm_label: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    target_column: Mapped[str] = mapped_column(String(128), nullable=False)
    feature_columns: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    excluded_columns: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    feature_schema: Mapped[Dict[str, str]] = mapped_column(JSONType, nullable=False, default=dict)
    class_imbalance_strategy: Mapped[str] = mapped_column(String(32), nullable=False, default="none")
    test_size: Mapped[float] = mapped_column(Float, nullable=False, default=0.2)
    random_seed: Mapped[int] = mapped_column(Integer, nullable=False, default=42)
    train_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    test_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    metrics: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    feature_importance: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    explainability_disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_key: Mapped[str] = mapped_column(String(512), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ready")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (Index("ix_models_owner_dataset", "owner_user_id", "dataset_id"),)

