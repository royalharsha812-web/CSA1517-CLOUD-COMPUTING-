"""SQLAlchemy ORM model for persisted rule-based retention insights."""

from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, new_uuid, utc_now


class RetentionInsightRecord(Base):
    __tablename__ = "retention_insights"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True, index=True
    )
    customer_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True
    )
    prediction_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("predictions.id", ondelete="SET NULL"), nullable=True
    )
    rule_key: Mapped[str] = mapped_column(String(64), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    recommendation_category: Mapped[str] = mapped_column(String(80), nullable=False)
    priority: Mapped[str] = mapped_column(String(24), nullable=False)
    affected_customer_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    observation: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (Index("ix_retention_owner_dataset", "owner_user_id", "dataset_id"),)

