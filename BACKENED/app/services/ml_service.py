"""Machine learning training, model versioning, and artifact persistence service."""

import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.config import Settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.database.base import DataRepository
from app.ml.pipeline import RANDOM_SEED, train_churn_model
from app.schemas.model_ml import ModelTrainRequest
from app.services.dataset_service import DatasetService
from app.services.storage_service import StorageService


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MLService:
    """Orchestrates training, evaluation, and Joblib artifact management."""

    def __init__(
        self,
        repo: DataRepository,
        storage: StorageService,
        dataset_service: DatasetService,
        settings: Settings,
    ) -> None:
        self.repo = repo
        self.storage = storage
        self.dataset_service = dataset_service
        self.settings = settings

    def train_model(self, owner_user_id: str, req: ModelTrainRequest) -> Dict[str, Any]:
        started_at = _now_iso()
        dataset = self.dataset_service.get_dataset_or_404(owner_user_id, req.dataset_id)
        report = dataset.get("validation_report") or {}
        mapping = dataset.get("column_mapping") or {}

        if not report or not report.get("training_eligible"):
            raise ValidationAppError(
                "This dataset is not validated for supervised training. "
                "Please validate the dataset with a valid binary churn target column first."
            )

        target_col = mapping.get("target_column")
        if not target_col:
            raise ValidationAppError("Target column is missing from dataset mapping.")

        candidate_features = mapping.get("feature_columns") or [
            c for c in dataset["columns"] if c != target_col
        ]

        df = self.dataset_service.load_dataframe(dataset, prefer_processed=True)
        auto_id_exclusions = [
            col
            for col in (
                mapping.get("customer_id_column"),
                mapping.get("name_column"),
                mapping.get("email_column"),
            )
            if col
        ]
        all_excluded = list(set(req.excluded_columns) | set(auto_id_exclusions))

        trained = train_churn_model(
            df=df,
            target_column=target_col,
            candidate_features=candidate_features,
            excluded_columns=all_excluded,
            algorithm=req.algorithm,
            test_size=req.test_size,
            class_imbalance_strategy=req.class_imbalance_strategy,
        )

        existing_models = self.repo.list_models(owner_user_id, dataset_id=dataset["id"])
        version_num = len(existing_models) + 1
        version = f"v{version_num}.0"
        model_id = f"mdl_{uuid.uuid4().hex[:12]}"
        display_name = (
            req.model_name.strip()
            if req.model_name and req.model_name.strip()
            else f"{trained.algorithm_label} ({version})"
        )

        bundle = {
            "model_id": model_id,
            "version": version,
            "algorithm": trained.algorithm,
            "pipeline": trained.pipeline,
            "feature_columns": trained.feature_columns,
            "feature_schema": trained.feature_schema,
            "numeric_columns": trained.numeric_columns,
            "categorical_columns": trained.categorical_columns,
            "feature_importance": trained.feature_importance,
            "feature_medians": trained.feature_medians,
            "target_column": target_col,
        }
        import joblib

        buf = io.BytesIO()
        joblib.dump(bundle, buf)
        artifact_path = self.storage.save_bytes("models", f"{model_id}_{version}.joblib", buf.getvalue())

        record = {
            "id": model_id,
            "name": display_name,
            "algorithm": trained.algorithm,
            "algorithm_label": trained.algorithm_label,
            "version": version,
            "dataset_id": dataset["id"],
            "dataset_name": dataset["name"],
            "target_column": target_col,
            "feature_columns": trained.feature_columns,
            "excluded_columns": trained.excluded_columns,
            "feature_schema": trained.feature_schema,
            "class_imbalance_strategy": req.class_imbalance_strategy,
            "test_size": req.test_size,
            "random_seed": RANDOM_SEED,
            "train_rows": trained.train_rows,
            "test_rows": trained.test_rows,
            "metrics": trained.metrics,
            "feature_importance": trained.feature_importance,
            "explainability_disclaimer": trained.explainability_disclaimer,
            "artifact_path": artifact_path,
            "is_demo": bool(dataset.get("is_demo", False)),
            "status": "ready",
            "created_at": _now_iso(),
        }
        training_run = {
            "id": f"tr_{uuid.uuid4().hex[:12]}",
            "status": "completed",
            "configuration": {
                "algorithm": req.algorithm,
                "test_size": req.test_size,
                "class_imbalance_strategy": req.class_imbalance_strategy,
                "excluded_columns": trained.excluded_columns,
                "feature_columns": trained.feature_columns,
                "random_seed": RANDOM_SEED,
            },
            "started_at": started_at,
            "completed_at": _now_iso(),
            "error_summary": None,
        }
        return self.repo.create_model(owner_user_id, record, training_run)

    def get_model_or_404(self, owner_user_id: str, model_id: str) -> Dict[str, Any]:
        model = self.repo.get_model(owner_user_id, model_id)
        if not model:
            raise NotFoundError("Model", model_id)
        return model

    def load_model_bundle(self, owner_user_id: str, model_id: str) -> Dict[str, Any]:
        import joblib

        model = self.get_model_or_404(owner_user_id, model_id)
        raw_bytes = self.storage.read_bytes(model["artifact_path"])
        return joblib.load(io.BytesIO(raw_bytes))

    def list_models(self, owner_user_id: str, dataset_id: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.repo.list_models(owner_user_id, dataset_id=dataset_id)

