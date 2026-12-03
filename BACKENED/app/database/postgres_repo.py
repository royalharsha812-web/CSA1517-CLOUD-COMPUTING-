"""SQLAlchemy 2.x PostgreSQL repository enforcing strict owner_user_id data scoping."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import asc, desc, func, or_, select, delete
from sqlalchemy.orm import Session

from app.database.base import DataRepository
from app.models.customer import Customer
from app.models.dataset import Dataset
from app.models.model_metadata import ModelMetadataRecord
from app.models.prediction import PredictionRecord, PredictionRun
from app.models.retention_insight import RetentionInsightRecord
from app.models.training_run import TrainingRun
from app.models.user import User


def _dt_to_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _parse_iso(val: Optional[str]) -> datetime:
    if not val:
        return datetime.now(timezone.utc)
    dt = datetime.fromisoformat(val)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


class PostgresRepository(DataRepository):
    """Authoritative relational repository backed by PostgreSQL + SQLAlchemy 2.x."""

    provider_name = "postgresql"

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _dataset_to_dict(row: Dataset) -> Dict[str, Any]:
        return {
            "id": row.id,
            "owner_user_id": row.owner_user_id,
            "name": row.name,
            "original_filename": row.original_filename,
            "storage_provider": row.storage_provider,
            "storage_path": row.storage_key,
            "processed_path": row.processed_key,
            "file_size_bytes": row.file_size,
            "row_count": row.row_count,
            "column_count": row.column_count,
            "columns": row.columns_json or [],
            "column_profiles": row.column_metadata or [],
            "column_mapping": row.column_mapping,
            "target_column": row.target_column,
            "validation_report": row.validation_report,
            "is_demo": row.is_demo,
            "status": row.validation_status,
            "created_at": _dt_to_iso(row.created_at),
            "updated_at": _dt_to_iso(row.updated_at),
        }

    @staticmethod
    def _customer_to_dict(row: Customer) -> Dict[str, Any]:
        return {
            "id": row.id,
            "owner_user_id": row.owner_user_id,
            "dataset_id": row.dataset_id,
            "external_customer_id": row.external_customer_id,
            "name": row.name,
            "email": row.email,
            "segment": row.segment,
            "contract_type": row.contract_type,
            "tenure_months": row.tenure_months,
            "monthly_charges": row.monthly_charges,
            "total_charges": row.total_charges,
            "payment_method": row.payment_method,
            "support_tickets": row.support_tickets,
            "churn_label": row.churn_label,
            "risk_score": row.risk_score,
            "risk_level": row.risk_level,
            "is_demo": row.is_demo,
            "attributes": row.attributes or {},
            "created_at": _dt_to_iso(row.created_at),
            "updated_at": _dt_to_iso(row.updated_at),
        }

    @staticmethod
    def _model_to_dict(row: ModelMetadataRecord) -> Dict[str, Any]:
        return {
            "id": row.id,
            "owner_user_id": row.owner_user_id,
            "name": row.model_name,
            "algorithm": row.algorithm,
            "algorithm_label": row.algorithm_label,
            "version": row.model_version,
            "dataset_id": row.dataset_id,
            "dataset_name": row.dataset_name,
            "target_column": row.target_column,
            "feature_columns": row.feature_columns or [],
            "excluded_columns": row.excluded_columns or [],
            "feature_schema": row.feature_schema or {},
            "class_imbalance_strategy": row.class_imbalance_strategy,
            "test_size": row.test_size,
            "random_seed": row.random_seed,
            "train_rows": row.train_rows,
            "test_rows": row.test_rows,
            "metrics": row.metrics or {},
            "feature_importance": row.feature_importance or [],
            "explainability_disclaimer": row.explainability_disclaimer,
            "artifact_path": row.artifact_key,
            "is_active": row.is_active,
            "is_demo": row.is_demo,
            "status": row.status,
            "created_at": _dt_to_iso(row.created_at),
        }

    @staticmethod
    def _run_to_dict(row: PredictionRun) -> Dict[str, Any]:
        return {
            "id": row.id,
            "owner_user_id": row.owner_user_id,
            "run_type": row.run_type,
            "model_id": row.model_id or "",
            "model_name": row.model_name,
            "model_version": row.model_version,
            "dataset_id": row.dataset_id,
            "dataset_name": row.dataset_name,
            "total_processed": row.total_processed,
            "high_risk_count": row.high_risk_count,
            "medium_risk_count": row.medium_risk_count,
            "low_risk_count": row.low_risk_count,
            "avg_probability": row.avg_probability,
            "thresholds": row.thresholds or {},
            "status": row.status,
            "created_by": row.created_by,
            "created_at": _dt_to_iso(row.created_at),
        }

    @staticmethod
    def _pred_to_dict(row: PredictionRecord) -> Dict[str, Any]:
        return {
            "id": row.id,
            "run_id": row.run_id,
            "customer_id": row.customer_id,
            "external_customer_id": row.external_customer_id,
            "customer_label": row.customer_label,
            "model_id": row.model_id or "",
            "model_version": row.model_version,
            "churn_probability": row.churn_probability,
            "churn_probability_pct": row.churn_probability_pct,
            "predicted_class": row.predicted_class,
            "predicted_label": row.predicted_label,
            "risk_level": row.risk_band,
            "top_factors": row.top_factors or [],
            "input_features": row.input_features or {},
            "disclaimer": row.disclaimer,
            "created_at": _dt_to_iso(row.created_at),
        }

    # --- Datasets ---
    def create_dataset(self, owner_user_id: str, dataset: Dict[str, Any]) -> Dict[str, Any]:
        obj = Dataset(
            id=dataset["id"],
            owner_user_id=owner_user_id,
            name=dataset["name"],
            original_filename=dataset["original_filename"],
            storage_provider=dataset["storage_provider"],
            storage_key=dataset["storage_path"],
            processed_key=dataset.get("processed_path"),
            file_size=dataset["file_size_bytes"],
            row_count=dataset["row_count"],
            column_count=dataset["column_count"],
            columns_json=dataset["columns"],
            column_metadata=dataset.get("column_profiles", []),
            column_mapping=dataset.get("column_mapping"),
            target_column=(dataset.get("column_mapping") or {}).get("target_column"),
            validation_status=dataset["status"],
            validation_report=dataset.get("validation_report"),
            is_demo=bool(dataset.get("is_demo", False)),
            created_at=_parse_iso(dataset.get("created_at")),
            updated_at=_parse_iso(dataset.get("updated_at")),
        )
        self.db.add(obj)
        self.db.flush()
        return self._dataset_to_dict(obj)

    def update_dataset(
        self, owner_user_id: str, dataset_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        obj = self.db.execute(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        if not obj:
            return None

        if "name" in updates:
            obj.name = updates["name"]
        if "processed_path" in updates:
            obj.processed_key = updates["processed_path"]
        if "status" in updates:
            obj.validation_status = updates["status"]
        if "row_count" in updates:
            obj.row_count = updates["row_count"]
        if "column_count" in updates:
            obj.column_count = updates["column_count"]
        if "columns" in updates:
            obj.columns_json = updates["columns"]
        if "column_profiles" in updates:
            obj.column_metadata = updates["column_profiles"]
        if "column_mapping" in updates:
            obj.column_mapping = updates["column_mapping"]
            obj.target_column = (updates["column_mapping"] or {}).get("target_column")
        if "validation_report" in updates:
            obj.validation_report = updates["validation_report"]
        obj.updated_at = _parse_iso(updates.get("updated_at"))
        self.db.flush()
        return self._dataset_to_dict(obj)

    def get_dataset(self, owner_user_id: str, dataset_id: str) -> Optional[Dict[str, Any]]:
        obj = self.db.execute(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        return self._dataset_to_dict(obj) if obj else None

    def list_datasets(self, owner_user_id: str) -> List[Dict[str, Any]]:
        rows = (
            self.db.execute(
                select(Dataset)
                .where(Dataset.owner_user_id == owner_user_id)
                .order_by(desc(Dataset.created_at))
            )
            .scalars()
            .all()
        )
        return [self._dataset_to_dict(r) for r in rows]

    def delete_dataset(self, owner_user_id: str, dataset_id: str) -> bool:
        obj = self.db.execute(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        if not obj:
            return False
        self.db.delete(obj)
        self.db.flush()
        return True

    # --- Customers ---
    def replace_dataset_customers(
        self, owner_user_id: str, dataset_id: str, customers: List[Dict[str, Any]]
    ) -> int:
        # Ensure dataset belongs to owner before replacing rows
        ds = self.db.execute(
            select(Dataset.id).where(Dataset.id == dataset_id, Dataset.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        if not ds:
            return 0

        self.db.execute(
            delete(Customer).where(Customer.dataset_id == dataset_id, Customer.owner_user_id == owner_user_id)
        )
        objs = [
            Customer(
                id=c["id"],
                owner_user_id=owner_user_id,
                dataset_id=dataset_id,
                external_customer_id=c.get("external_customer_id"),
                name=c["name"],
                email=c.get("email"),
                segment=c.get("segment"),
                contract_type=c.get("contract_type"),
                tenure_months=c.get("tenure_months"),
                monthly_charges=c.get("monthly_charges"),
                total_charges=c.get("total_charges"),
                payment_method=c.get("payment_method"),
                support_tickets=c.get("support_tickets", 0),
                churn_label=c.get("churn_label"),
                risk_score=c.get("risk_score"),
                risk_level=c.get("risk_level"),
                is_demo=bool(c.get("is_demo", False)),
                attributes=c.get("attributes", {}),
                created_at=_parse_iso(c.get("created_at")),
                updated_at=_parse_iso(c.get("updated_at")),
            )
            for c in customers
        ]
        self.db.add_all(objs)
        self.db.flush()
        return len(objs)

    def create_customer(self, owner_user_id: str, customer: Dict[str, Any]) -> Dict[str, Any]:
        obj = Customer(
            id=customer["id"],
            owner_user_id=owner_user_id,
            dataset_id=customer.get("dataset_id"),
            external_customer_id=customer.get("external_customer_id"),
            name=customer["name"],
            email=customer.get("email"),
            segment=customer.get("segment"),
            contract_type=customer.get("contract_type"),
            tenure_months=customer.get("tenure_months"),
            monthly_charges=customer.get("monthly_charges"),
            total_charges=customer.get("total_charges"),
            payment_method=customer.get("payment_method"),
            support_tickets=customer.get("support_tickets", 0),
            churn_label=customer.get("churn_label"),
            risk_score=customer.get("risk_score"),
            risk_level=customer.get("risk_level"),
            is_demo=bool(customer.get("is_demo", False)),
            attributes=customer.get("attributes", {}),
            created_at=_parse_iso(customer.get("created_at")),
            updated_at=_parse_iso(customer.get("updated_at")),
        )
        self.db.add(obj)
        self.db.flush()
        return self._customer_to_dict(obj)

    def get_customer(self, owner_user_id: str, customer_id: str) -> Optional[Dict[str, Any]]:
        obj = self.db.execute(
            select(Customer).where(Customer.id == customer_id, Customer.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        return self._customer_to_dict(obj) if obj else None

    def update_customer(
        self, owner_user_id: str, customer_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        obj = self.db.execute(
            select(Customer).where(Customer.id == customer_id, Customer.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        if not obj:
            return None

        for field in (
            "external_customer_id",
            "name",
            "email",
            "segment",
            "contract_type",
            "tenure_months",
            "monthly_charges",
            "total_charges",
            "payment_method",
            "support_tickets",
            "churn_label",
            "risk_score",
            "risk_level",
            "attributes",
        ):
            if field in updates:
                setattr(obj, field, updates[field])
        obj.updated_at = _parse_iso(updates.get("updated_at"))
        self.db.flush()
        return self._customer_to_dict(obj)

    def delete_customer(self, owner_user_id: str, customer_id: str) -> bool:
        obj = self.db.execute(
            select(Customer).where(Customer.id == customer_id, Customer.owner_user_id == owner_user_id)
        ).scalar_one_or_none()
        if not obj:
            return False
        self.db.delete(obj)
        self.db.flush()
        return True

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
    ) -> Tuple[List[Dict[str, Any]], int]:
        filters = [Customer.owner_user_id == owner_user_id]
        if dataset_id:
            filters.append(Customer.dataset_id == dataset_id)
        if search:
            like = f"%{search.strip()}%"
            filters.append(
                or_(
                    Customer.name.ilike(like),
                    Customer.external_customer_id.ilike(like),
                    Customer.email.ilike(like),
                    Customer.segment.ilike(like),
                )
            )
        if churn_status == "churned":
            filters.append(Customer.churn_label == 1)
        elif churn_status == "active":
            filters.append(Customer.churn_label == 0)
        elif churn_status == "unknown":
            filters.append(Customer.churn_label.is_(None))
        if risk_level:
            filters.append(Customer.risk_level == risk_level)
        if segment:
            filters.append(Customer.segment == segment)
        if contract_type:
            filters.append(Customer.contract_type == contract_type)

        sort_map = {
            "name": Customer.name,
            "tenure_months": Customer.tenure_months,
            "monthly_charges": Customer.monthly_charges,
            "total_charges": Customer.total_charges,
            "risk_score": Customer.risk_score,
            "support_tickets": Customer.support_tickets,
            "created_at": Customer.created_at,
        }
        order_col = sort_map.get(sort_by, Customer.created_at)
        order_expr = asc(order_col).nulls_last() if sort_order.lower() == "asc" else desc(order_col).nulls_last()

        total = self.db.execute(select(func.count(Customer.id)).where(*filters)).scalar_one()
        offset = max(0, (page - 1) * page_size)
        rows = (
            self.db.execute(
                select(Customer).where(*filters).order_by(order_expr).offset(offset).limit(page_size)
            )
            .scalars()
            .all()
        )
        return [self._customer_to_dict(r) for r in rows], int(total)

    def get_all_customers_for_dataset(self, owner_user_id: str, dataset_id: str) -> List[Dict[str, Any]]:
        rows = (
            self.db.execute(
                select(Customer)
                .where(Customer.owner_user_id == owner_user_id, Customer.dataset_id == dataset_id)
                .order_by(asc(Customer.created_at))
            )
            .scalars()
            .all()
        )
        return [self._customer_to_dict(r) for r in rows]

    def bulk_update_customer_risks(self, owner_user_id: str, updates: List[Dict[str, Any]]) -> None:
        if not updates:
            return
        ids = [u["id"] for u in updates]
        update_map = {u["id"]: u for u in updates}
        rows = (
            self.db.execute(
                select(Customer).where(Customer.owner_user_id == owner_user_id, Customer.id.in_(ids))
            )
            .scalars()
            .all()
        )
        for row in rows:
            u = update_map[row.id]
            row.risk_score = u["risk_score"]
            row.risk_level = u["risk_level"]
            row.updated_at = _parse_iso(u.get("updated_at"))
        self.db.flush()

    # --- ML Models & Training Runs ---
    def create_model(
        self, owner_user_id: str, model: Dict[str, Any], training_run: Dict[str, Any]
    ) -> Dict[str, Any]:
        mdl = ModelMetadataRecord(
            id=model["id"],
            owner_user_id=owner_user_id,
            dataset_id=model["dataset_id"],
            dataset_name=model["dataset_name"],
            model_name=model["name"],
            algorithm=model["algorithm"],
            algorithm_label=model["algorithm_label"],
            model_version=model["version"],
            target_column=model["target_column"],
            feature_columns=model["feature_columns"],
            excluded_columns=model["excluded_columns"],
            feature_schema=model["feature_schema"],
            class_imbalance_strategy=model["class_imbalance_strategy"],
            test_size=model["test_size"],
            random_seed=model["random_seed"],
            train_rows=model["train_rows"],
            test_rows=model["test_rows"],
            metrics=model["metrics"],
            feature_importance=model["feature_importance"],
            explainability_disclaimer=model["explainability_disclaimer"],
            artifact_key=model["artifact_path"],
            is_active=True,
            is_demo=bool(model.get("is_demo", False)),
            status=model["status"],
            created_at=_parse_iso(model.get("created_at")),
        )
        self.db.add(mdl)
        self.db.flush()

        tr = TrainingRun(
            id=training_run["id"],
            owner_user_id=owner_user_id,
            dataset_id=model["dataset_id"],
            model_id=mdl.id,
            status=training_run["status"],
            configuration=training_run["configuration"],
            metrics=model["metrics"],
            started_at=_parse_iso(training_run.get("started_at")),
            completed_at=_parse_iso(training_run.get("completed_at")),
            error_summary=training_run.get("error_summary"),
        )
        self.db.add(tr)
        self.db.flush()
        return self._model_to_dict(mdl)

    def get_model(self, owner_user_id: str, model_id: str) -> Optional[Dict[str, Any]]:
        obj = self.db.execute(
            select(ModelMetadataRecord).where(
                ModelMetadataRecord.id == model_id, ModelMetadataRecord.owner_user_id == owner_user_id
            )
        ).scalar_one_or_none()
        return self._model_to_dict(obj) if obj else None

    def list_models(self, owner_user_id: str, dataset_id: Optional[str] = None) -> List[Dict[str, Any]]:
        filters = [ModelMetadataRecord.owner_user_id == owner_user_id]
        if dataset_id:
            filters.append(ModelMetadataRecord.dataset_id == dataset_id)
        rows = (
            self.db.execute(
                select(ModelMetadataRecord).where(*filters).order_by(desc(ModelMetadataRecord.created_at))
            )
            .scalars()
            .all()
        )
        return [self._model_to_dict(r) for r in rows]

    def list_training_runs(self, owner_user_id: str, dataset_id: Optional[str] = None) -> List[Dict[str, Any]]:
        filters = [TrainingRun.owner_user_id == owner_user_id]
        if dataset_id:
            filters.append(TrainingRun.dataset_id == dataset_id)
        rows = (
            self.db.execute(select(TrainingRun).where(*filters).order_by(desc(TrainingRun.started_at)))
            .scalars()
            .all()
        )
        return [
            {
                "id": r.id,
                "owner_user_id": r.owner_user_id,
                "dataset_id": r.dataset_id,
                "model_id": r.model_id,
                "status": r.status,
                "configuration": r.configuration,
                "metrics": r.metrics,
                "started_at": _dt_to_iso(r.started_at),
                "completed_at": _dt_to_iso(r.completed_at),
                "error_summary": r.error_summary,
            }
            for r in rows
        ]

    # --- Predictions & Runs ---
    def create_prediction_run(
        self, owner_user_id: str, run: Dict[str, Any], predictions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        run_obj = PredictionRun(
            id=run["id"],
            owner_user_id=owner_user_id,
            run_type=run["run_type"],
            model_id=run.get("model_id"),
            model_name=run["model_name"],
            model_version=run["model_version"],
            dataset_id=run.get("dataset_id"),
            dataset_name=run.get("dataset_name"),
            total_processed=run["total_processed"],
            high_risk_count=run["high_risk_count"],
            medium_risk_count=run["medium_risk_count"],
            low_risk_count=run["low_risk_count"],
            avg_probability=run["avg_probability"],
            thresholds=run["thresholds"],
            status=run["status"],
            created_by=run["created_by"],
            created_at=_parse_iso(run.get("created_at")),
        )
        self.db.add(run_obj)
        self.db.flush()

        pred_objs = [
            PredictionRecord(
                id=p["id"],
                owner_user_id=owner_user_id,
                run_id=run_obj.id,
                customer_id=p.get("customer_id"),
                external_customer_id=p.get("external_customer_id"),
                customer_label=p["customer_label"],
                model_id=p.get("model_id"),
                model_version=p["model_version"],
                churn_probability=p["churn_probability"],
                churn_probability_pct=p["churn_probability_pct"],
                predicted_class=p["predicted_class"],
                predicted_label=p["predicted_label"],
                risk_band=p["risk_level"],
                top_factors=p.get("top_factors", []),
                input_features=p.get("input_features", {}),
                disclaimer=p["disclaimer"],
                created_at=_parse_iso(p.get("created_at")),
            )
            for p in predictions
        ]
        self.db.add_all(pred_objs)
        self.db.flush()
        return self._run_to_dict(run_obj)

    def list_prediction_runs(self, owner_user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        rows = (
            self.db.execute(
                select(PredictionRun)
                .where(PredictionRun.owner_user_id == owner_user_id)
                .order_by(desc(PredictionRun.created_at))
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [self._run_to_dict(r) for r in rows]

    def get_prediction_run(self, owner_user_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        obj = self.db.execute(
            select(PredictionRun).where(
                PredictionRun.id == run_id, PredictionRun.owner_user_id == owner_user_id
            )
        ).scalar_one_or_none()
        return self._run_to_dict(obj) if obj else None

    def get_predictions_for_run(self, owner_user_id: str, run_id: str) -> List[Dict[str, Any]]:
        rows = (
            self.db.execute(
                select(PredictionRecord)
                .where(PredictionRecord.owner_user_id == owner_user_id, PredictionRecord.run_id == run_id)
                .order_by(desc(PredictionRecord.churn_probability))
            )
            .scalars()
            .all()
        )
        return [self._pred_to_dict(r) for r in rows]

    # --- Retention Insights ---
    def replace_dataset_retention_insights(
        self, owner_user_id: str, dataset_id: str, insights: List[Dict[str, Any]]
    ) -> None:
        self.db.execute(
            delete(RetentionInsightRecord).where(
                RetentionInsightRecord.owner_user_id == owner_user_id,
                RetentionInsightRecord.dataset_id == dataset_id,
            )
        )
        objs = [
            RetentionInsightRecord(
                id=f"{dataset_id}_{ins['id']}",
                owner_user_id=owner_user_id,
                dataset_id=dataset_id,
                customer_id=(ins.get("sample_customers") or [{}])[0].get("id"),
                prediction_id=None,
                rule_key=ins["id"],
                rule_name=ins["rule_name"],
                recommendation_category=ins["category"],
                priority=ins["priority"],
                affected_customer_count=ins["affected_customer_count"],
                observation=ins["observation"],
                recommendation_text=ins["recommended_action"],
                status="active",
            )
            for ins in insights
        ]
        self.db.add_all(objs)
        self.db.flush()

    # --- Preferences ---
    def get_preferences(self, user_id: str) -> Dict[str, Any]:
        user = self.db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
        if not user:
            return {}
        return {
            "user_id": user.id,
            "email": user.email,
            "display_name": user.full_name,
            "role": user.role,
            "low_risk_threshold": user.low_risk_threshold,
            "high_risk_threshold": user.high_risk_threshold,
            "default_dataset_id": user.default_dataset_id,
            "updated_at": _dt_to_iso(user.updated_at),
        }

    def upsert_preferences(self, user_id: str, prefs: Dict[str, Any]) -> Dict[str, Any]:
        user = self.db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
        if not user:
            return {}
        if prefs.get("display_name"):
            user.full_name = prefs["display_name"]
        if "low_risk_threshold" in prefs:
            user.low_risk_threshold = float(prefs["low_risk_threshold"])
        if "high_risk_threshold" in prefs:
            user.high_risk_threshold = float(prefs["high_risk_threshold"])
        if "default_dataset_id" in prefs:
            user.default_dataset_id = prefs["default_dataset_id"]
        user.updated_at = datetime.now(timezone.utc)
        self.db.flush()
        return self.get_preferences(user_id)

