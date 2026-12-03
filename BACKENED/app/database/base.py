"""SQLAlchemy declarative Base, PostgreSQL JSONB type helper, and Repository interface."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


# Uses native JSONB on PostgreSQL and standard JSON on other test dialects
JSONType = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    """Single declarative base for all SQLAlchemy ORM models."""


class DataRepository(ABC):
    """Repository abstraction implemented by PostgresRepository."""

    provider_name: str = "postgresql"

    # Datasets (owner-scoped)
    @abstractmethod
    def create_dataset(self, owner_user_id: str, dataset: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def update_dataset(self, owner_user_id: str, dataset_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def get_dataset(self, owner_user_id: str, dataset_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_datasets(self, owner_user_id: str) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def delete_dataset(self, owner_user_id: str, dataset_id: str) -> bool: ...

    # Customers (owner-scoped)
    @abstractmethod
    def replace_dataset_customers(
        self, owner_user_id: str, dataset_id: str, customers: List[Dict[str, Any]]
    ) -> int: ...

    @abstractmethod
    def create_customer(self, owner_user_id: str, customer: Dict[str, Any]) -> Dict[str, Any]: ...

    @abstractmethod
    def get_customer(self, owner_user_id: str, customer_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def update_customer(
        self, owner_user_id: str, customer_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def delete_customer(self, owner_user_id: str, customer_id: str) -> bool: ...

    @abstractmethod
    def list_customers(
        self,
        owner_user_id: str,
        dataset_id: Optional[str] = None,
        search: Optional[str] = None,
        churn_status: Optional[str] = None,
        risk_level: Optional[str] = None,
        segment: Optional[str] = None,
        contract_type: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]: ...

    @abstractmethod
    def get_all_customers_for_dataset(self, owner_user_id: str, dataset_id: str) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def bulk_update_customer_risks(self, owner_user_id: str, updates: List[Dict[str, Any]]) -> None: ...

    # ML Models & Training Runs (owner-scoped)
    @abstractmethod
    def create_model(
        self, owner_user_id: str, model: Dict[str, Any], training_run: Dict[str, Any]
    ) -> Dict[str, Any]: ...

    @abstractmethod
    def get_model(self, owner_user_id: str, model_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def list_models(self, owner_user_id: str, dataset_id: Optional[str] = None) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def list_training_runs(self, owner_user_id: str, dataset_id: Optional[str] = None) -> List[Dict[str, Any]]: ...

    # Predictions & Runs (owner-scoped)
    @abstractmethod
    def create_prediction_run(
        self, owner_user_id: str, run: Dict[str, Any], predictions: List[Dict[str, Any]]
    ) -> Dict[str, Any]: ...

    @abstractmethod
    def list_prediction_runs(self, owner_user_id: str, limit: int = 50) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def get_prediction_run(self, owner_user_id: str, run_id: str) -> Optional[Dict[str, Any]]: ...

    @abstractmethod
    def get_predictions_for_run(self, owner_user_id: str, run_id: str) -> List[Dict[str, Any]]: ...

    # Retention Insights (owner-scoped)
    @abstractmethod
    def replace_dataset_retention_insights(
        self, owner_user_id: str, dataset_id: str, insights: List[Dict[str, Any]]
    ) -> None: ...

    # User Preferences
    @abstractmethod
    def get_preferences(self, user_id: str) -> Dict[str, Any]: ...

    @abstractmethod
    def upsert_preferences(self, user_id: str, prefs: Dict[str, Any]) -> Dict[str, Any]: ...
