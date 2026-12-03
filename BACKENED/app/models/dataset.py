"""SQLAlchemy ORM model for uploaded and validated datasets."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JSONType, new_uuid, utc_now


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_provider: Mapped[str] = mapped_column(String(32), nullable=False, default="local")
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    processed_key: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    columns_json: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    column_metadata: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    column_mapping: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    target_column: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="uploaded")
    validation_report: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    __table_args__ = (Index("ix_datasets_owner_created", "owner_user_id", "created_at"),)

