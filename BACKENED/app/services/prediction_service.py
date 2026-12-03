"""Prediction service supporting single-customer, batch dataset runs, history, and CSV export."""

import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.config import Settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.database.base import DataRepository
from app.ml.pipeline import predict_with_bundle
from app.schemas.prediction import BatchPredictionRequest, SinglePredictionRequest
from app.services.dataset_service import DatasetService
from app.services.ml_service import MLService
from app.utils.validators import sanitize_csv_cell_for_export

PROBABILISTIC_DISCLAIMER = (
    "Model predictions represent probabilistic risk estimates derived from historical patterns, "
    "not guaranteed customer outcomes."
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class PredictionService:
    """Executes single and batch predictions and persists prediction history."""

    def __init__(
        self,
        repo: DataRepository,
        ml_service: MLService,
        dataset_service: DatasetService,
        settings: Settings,
    ) -> None:
        self.repo = repo
        self.ml_service = ml_service
        self.dataset_service = dataset_service
        self.settings = settings

    def _get_thresholds(self, user_id: str) -> Dict[str, float]:
        prefs = self.repo.get_preferences(user_id)
        low = float(prefs.get("low_risk_threshold", self.settings.RISK_THRESHOLD_LOW))
        high = float(prefs.get("high_risk_threshold", self.settings.RISK_THRESHOLD_HIGH))
        if low >= high:
            low = self.settings.RISK_THRESHOLD_LOW
            high = self.settings.RISK_THRESHOLD_HIGH
        return {"low": low, "high": high}

    @staticmethod
    def _validate_feature_payload(features: Dict[str, Any], bundle: Dict[str, Any]) -> Dict[str, Any]:
        schema: Dict[str, str] = bundle["feature_schema"]
        cleaned: Dict[str, Any] = {}
        for col, expected_type in schema.items():
            val = features.get(col)
            if val is None or (isinstance(val, str) and val.strip() == ""):
                cleaned[col] = None
                continue
            if expected_type == "numeric":
                try:
                    cleaned[col] = float(val)
                except (TypeError, ValueError) as exc:
                    raise ValidationAppError(
                        f"Feature '{col}' expects a numeric value, received '{val}'."
                    ) from exc
            else:
                cleaned[col] = str(val).strip()
        return cleaned

    def predict_single(self, req: SinglePredictionRequest, user_id: str, user_email: str) -> Dict[str, Any]:
        model_meta = self.ml_service.get_model_or_404(user_id, req.model_id)
        bundle = self.ml_service.load_model_bundle(user_id, req.model_id)
        thresholds = self._get_thresholds(user_id)

        customer = None
        merged_features: Dict[str, Any] = {}
        customer_label = "Ad-hoc Customer Profile"
        external_id = None
        dataset_id = model_meta["dataset_id"]

        if req.customer_id:
            customer = self.repo.get_customer(user_id, req.customer_id)
            if not customer:
                raise NotFoundError("Customer", req.customer_id)
            merged_features.update(customer.get("attributes") or {})
            customer_label = customer.get("name") or customer.get("external_customer_id") or customer["id"]
            external_id = customer.get("external_customer_id")
            dataset_id = customer.get("dataset_id") or dataset_id

        if req.features:
            merged_features.update(req.features)

        if not merged_features:
            raise ValidationAppError("Provide either a valid customer_id or feature values for prediction.")

        validated_features = self._validate_feature_payload(merged_features, bundle)
        outputs = predict_with_bundle(
            bundle=bundle,
            records=[validated_features],
            low_threshold=thresholds["low"],
            high_threshold=thresholds["high"],
        )
        out = outputs[0]
        now = _now_iso()
        run_id = f"run_{uuid.uuid4().hex[:12]}"
        pred_id = f"pred_{uuid.uuid4().hex[:12]}"

        pred_record = {
            "id": pred_id,
            "run_id": run_id,
            "customer_id": customer["id"] if customer else None,
            "external_customer_id": external_id,
            "customer_label": customer_label,
            "model_id": model_meta["id"],
            "model_version": model_meta["version"],
            "churn_probability": out["churn_probability"],
            "churn_probability_pct": out["churn_probability_pct"],
            "predicted_class": out["predicted_class"],
            "predicted_label": out["predicted_label"],
            "risk_level": out["risk_level"],
            "top_factors": out["top_factors"],
            "input_features": validated_features,
            "disclaimer": PROBABILISTIC_DISCLAIMER,
            "created_at": now,
        }

        if req.save_to_history:
            dataset = self.repo.get_dataset(user_id, dataset_id) if dataset_id else None
            run_record = {
                "id": run_id,
                "run_type": "single",
                "model_id": model_meta["id"],
                "model_name": model_meta["name"],
                "model_version": model_meta["version"],
                "dataset_id": dataset_id,
                "dataset_name": dataset["name"] if dataset else None,
                "total_processed": 1,
                "high_risk_count": 1 if out["risk_level"] == "High" else 0,
                "medium_risk_count": 1 if out["risk_level"] == "Medium" else 0,
                "low_risk_count": 1 if out["risk_level"] == "Low" else 0,
                "avg_probability": out["churn_probability"],
                "thresholds": thresholds,
                "status": "completed",
                "created_by": user_email,
                "created_at": now,
            }
            self.repo.create_prediction_run(user_id, run_record, [pred_record])

        if customer:
            self.repo.update_customer(
                user_id,
                customer["id"],
                {
                    "risk_score": out["churn_probability"],
                    "risk_level": out["risk_level"],
                    "updated_at": now,
                },
            )

        return {
            "prediction": pred_record,
            "model": {
                "id": model_meta["id"],
                "name": model_meta["name"],
                "algorithm_label": model_meta["algorithm_label"],
                "version": model_meta["version"],
            },
            "thresholds": thresholds,
            "disclaimer": PROBABILISTIC_DISCLAIMER,
        }

    def predict_batch(self, req: BatchPredictionRequest, user_id: str, user_email: str) -> Dict[str, Any]:
        model_meta = self.ml_service.get_model_or_404(user_id, req.model_id)
        dataset = self.dataset_service.get_dataset_or_404(user_id, req.dataset_id)
        bundle = self.ml_service.load_model_bundle(user_id, req.model_id)
        thresholds = self._get_thresholds(user_id)

        customers = self.repo.get_all_customers_for_dataset(user_id, req.dataset_id)
        if not customers:
            raise ValidationAppError("The selected dataset has no customer records to score.")

        records = [self._validate_feature_payload(c.get("attributes") or {}, bundle) for c in customers]
        outputs = predict_with_bundle(
            bundle=bundle,
            records=records,
            low_threshold=thresholds["low"],
            high_threshold=thresholds["high"],
        )

        now = _now_iso()
        run_id = f"run_{uuid.uuid4().hex[:12]}"
        predictions: List[Dict[str, Any]] = []
        risk_updates: List[Dict[str, Any]] = []
        high_c = med_c = low_c = 0
        prob_sum = 0.0

        for cust, rec, out in zip(customers, records, outputs):
            prob = out["churn_probability"]
            risk = out["risk_level"]
            prob_sum += prob
            if risk == "High":
                high_c += 1
            elif risk == "Medium":
                med_c += 1
            else:
                low_c += 1

            predictions.append(
                {
                    "id": f"pred_{uuid.uuid4().hex[:12]}",
                    "run_id": run_id,
                    "customer_id": cust["id"],
                    "external_customer_id": cust.get("external_customer_id"),
                    "customer_label": cust.get("name") or cust.get("external_customer_id") or cust["id"],
                    "model_id": model_meta["id"],
                    "model_version": model_meta["version"],
                    "churn_probability": prob,
                    "churn_probability_pct": out["churn_probability_pct"],
                    "predicted_class": out["predicted_class"],
                    "predicted_label": out["predicted_label"],
                    "risk_level": risk,
                    "top_factors": out["top_factors"],
                    "input_features": rec,
                    "disclaimer": PROBABILISTIC_DISCLAIMER,
                    "created_at": now,
                }
            )
            risk_updates.append(
                {
                    "id": cust["id"],
                    "risk_score": prob,
                    "risk_level": risk,
                    "updated_at": now,
                }
            )

        run_record = {
            "id": run_id,
            "run_type": "batch",
            "model_id": model_meta["id"],
            "model_name": model_meta["name"],
            "model_version": model_meta["version"],
            "dataset_id": dataset["id"],
            "dataset_name": dataset["name"],
            "total_processed": len(predictions),
            "high_risk_count": high_c,
            "medium_risk_count": med_c,
            "low_risk_count": low_c,
            "avg_probability": round(prob_sum / max(len(predictions), 1), 4),
            "thresholds": thresholds,
            "status": "completed",
            "created_by": user_email,
            "created_at": now,
        }
        self.repo.create_prediction_run(user_id, run_record, predictions)
        self.repo.bulk_update_customer_risks(user_id, risk_updates)

        return {
            "run": run_record,
            "predictions": predictions[:100],
            "disclaimer": PROBABILISTIC_DISCLAIMER,
        }

    def list_history(self, owner_user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        return self.repo.list_prediction_runs(owner_user_id, limit=limit)

    def get_run_detail(self, owner_user_id: str, run_id: str) -> Dict[str, Any]:
        run = self.repo.get_prediction_run(owner_user_id, run_id)
        if not run:
            raise NotFoundError("Prediction run", run_id)
        preds = self.repo.get_predictions_for_run(owner_user_id, run_id)
        return {
            "run": run,
            "predictions": preds,
            "disclaimer": PROBABILISTIC_DISCLAIMER,
        }

    def export_run_csv(self, owner_user_id: str, run_id: str) -> bytes:
        detail = self.get_run_detail(owner_user_id, run_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "prediction_id",
                "customer_id",
                "customer_label",
                "model_version",
                "churn_probability",
                "churn_probability_pct",
                "predicted_label",
                "risk_level",
                "top_factor",
                "created_at",
            ]
        )
        for p in detail["predictions"]:
            top_factor = p["top_factors"][0]["description"] if p.get("top_factors") else ""
            writer.writerow(
                [
                    sanitize_csv_cell_for_export(p["id"]),
                    sanitize_csv_cell_for_export(p.get("external_customer_id") or p.get("customer_id") or ""),
                    sanitize_csv_cell_for_export(p["customer_label"]),
                    sanitize_csv_cell_for_export(p["model_version"]),
                    p["churn_probability"],
                    p["churn_probability_pct"],
                    sanitize_csv_cell_for_export(p["predicted_label"]),
                    sanitize_csv_cell_for_export(p["risk_level"]),
                    sanitize_csv_cell_for_export(top_factor),
                    sanitize_csv_cell_for_export(p["created_at"]),
                ]
            )
        return buf.getvalue().encode("utf-8")

