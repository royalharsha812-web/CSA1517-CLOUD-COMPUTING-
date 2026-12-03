"""Dataset upload, CSV parsing, profiling, column mapping, and validation service."""

from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from app.core.config import Settings

if TYPE_CHECKING:
    import pandas as pd
from app.core.exceptions import NotFoundError, ValidationAppError
from app.database.base import DataRepository
from app.ml.pipeline import LEAKAGE_COLUMN_PATTERNS, normalize_target_values
from app.schemas.dataset import ColumnMapping, ColumnProfile, ValidationReport
from app.services.storage_service import StorageService
from app.utils.validators import normalize_column_name, sanitize_filename


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_json_value(val: Any) -> Any:
    import pandas as pd

    if pd.isna(val):
        return None
    if hasattr(val, "item"):
        return val.item()
    return val


def _infer_column_type(col_name: str, series: pd.Series) -> str:
    import pandas as pd

    norm = normalize_column_name(col_name)
    if norm in ("customerid", "customer_id", "id", "uuid", "account_id"):
        return "identifier"
    if "email" in norm:
        return "identifier"
    non_null = series.dropna()
    if len(non_null) == 0:
        return "categorical"
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        uniq = set(non_null.unique().tolist())
        if uniq.issubset({0, 1, 0.0, 1.0}):
            return "boolean"
        return "numeric"
    coerced = pd.to_numeric(non_null, errors="coerce")
    if coerced.notna().mean() >= 0.90:
        return "numeric"
    lowered = set(str(x).strip().lower() for x in non_null.unique()[:20])
    if lowered and lowered.issubset({"yes", "no", "true", "false", "0", "1", "y", "n"}):
        return "boolean"
    return "categorical"


def _find_matching_column(columns: List[str], candidates: Tuple[str, ...]) -> Optional[str]:
    norm_to_orig = {normalize_column_name(c): c for c in columns}
    for cand in candidates:
        if cand in norm_to_orig:
            return norm_to_orig[cand]
    for norm, orig in norm_to_orig.items():
        for cand in candidates:
            if cand in norm:
                return orig
    return None


class DatasetService:
    """Handles dataset lifecycle while separating raw uploads from validated/processed data."""

    def __init__(self, repo: DataRepository, storage: StorageService, settings: Settings) -> None:
        self.repo = repo
        self.storage = storage
        self.settings = settings

    @staticmethod
    def parse_csv_bytes(content: bytes) -> pd.DataFrame:
        import pandas as pd

        if not content or not content.strip():
            raise ValidationAppError("The uploaded CSV file is empty.")

        # Reject obvious binary payloads (null bytes)
        if b"\x00" in content[:4096]:
            raise ValidationAppError("Invalid file content: binary files cannot be processed as CSV.")

        decoded_text: Optional[str] = None
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                decoded_text = content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue

        if decoded_text is None:
            raise ValidationAppError("Unable to decode CSV file using UTF-8 or Latin-1 encoding.")

        try:
            df = pd.read_csv(io.StringIO(decoded_text), keep_default_na=True, na_values=["", " ", "NA", "N/A", "null", "None"])
        except Exception as exc:
            raise ValidationAppError(f"Malformed CSV file could not be parsed: {exc}") from exc

        if df.empty or len(df.columns) == 0:
            raise ValidationAppError("The CSV file contains no data rows or columns.")
        if len(df.columns) > 250:
            raise ValidationAppError("CSV exceeds maximum supported column count (250 columns).")

        # Clean column names while preserving readability and ensuring uniqueness
        seen: Dict[str, int] = {}
        clean_cols: List[str] = []
        for idx, col in enumerate(df.columns):
            base = str(col).strip() or f"column_{idx + 1}"
            if base in seen:
                seen[base] += 1
                clean_cols.append(f"{base}_{seen[base]}")
            else:
                seen[base] = 0
                clean_cols.append(base)
        df.columns = clean_cols
        return df

    @staticmethod
    def build_column_profiles(df: pd.DataFrame) -> List[Dict[str, Any]]:
        total = max(len(df), 1)
        profiles: List[Dict[str, Any]] = []
        for col in df.columns:
            series = df[col]
            missing = int(series.isna().sum())
            samples = [_safe_json_value(v) for v in series.dropna().head(3).tolist()]
            profiles.append(
                ColumnProfile(
                    original_name=col,
                    normalized_name=normalize_column_name(col),
                    inferred_type=_infer_column_type(col, series),
                    missing_count=missing,
                    missing_pct=round((missing / total) * 100.0, 2),
                    unique_count=int(series.nunique(dropna=True)),
                    sample_values=samples,
                ).model_dump()
            )
        return profiles

    @staticmethod
    def suggest_mapping(df: pd.DataFrame) -> ColumnMapping:
        cols = list(df.columns)
        target = _find_matching_column(cols, ("churn", "churned", "is_churn", "attrition", "target", "exited"))
        cust_id = _find_matching_column(cols, ("customerid", "customer_id", "client_id", "account_id", "id"))
        name_col = _find_matching_column(cols, ("customer_name", "name", "full_name", "client_name"))
        email_col = _find_matching_column(cols, ("email", "email_address"))
        segment_col = _find_matching_column(cols, ("segment", "plan", "tier", "internetservice", "subscription_type"))
        contract_col = _find_matching_column(cols, ("contract", "contract_type", "billing_cycle"))
        tenure_col = _find_matching_column(cols, ("tenure", "tenure_months", "months_active", "account_age"))
        monthly_col = _find_matching_column(cols, ("monthlycharges", "monthly_charges", "mrr", "monthly_spend"))
        total_col = _find_matching_column(cols, ("totalcharges", "total_charges", "ltv", "total_spend"))
        payment_col = _find_matching_column(cols, ("paymentmethod", "payment_method", "billing_method"))
        tickets_col = _find_matching_column(cols, ("support_tickets", "tickets", "complaints", "support_calls"))

        exclude_from_features = {c for c in (target, cust_id, name_col, email_col) if c}
        features = [
            c
            for c in cols
            if c not in exclude_from_features and normalize_column_name(c) not in LEAKAGE_COLUMN_PATTERNS
        ]
        return ColumnMapping(
            target_column=target,
            customer_id_column=cust_id,
            name_column=name_col,
            email_column=email_col,
            segment_column=segment_col,
            contract_column=contract_col,
            tenure_column=tenure_col,
            monthly_charges_column=monthly_col,
            total_charges_column=total_col,
            payment_method_column=payment_col,
            support_tickets_column=tickets_col,
            feature_columns=features,
        )

    def upload_csv(
        self,
        owner_user_id: str,
        filename: str,
        content: bytes,
        dataset_name: Optional[str] = None,
        is_demo: bool = False,
    ) -> Dict[str, Any]:
        if not filename or not filename.lower().endswith(".csv"):
            raise ValidationAppError("Only .csv files are supported.")
        if len(content) > self.settings.max_upload_bytes:
            raise ValidationAppError(
                f"File size exceeds the maximum limit of {self.settings.MAX_UPLOAD_SIZE_MB} MB."
            )

        df = self.parse_csv_bytes(content)
        safe_name = sanitize_filename(filename)
        raw_path = self.storage.save_bytes("raw", safe_name, content)

        profiles = self.build_column_profiles(df)
        suggested_mapping = self.suggest_mapping(df)
        now = _now_iso()
        dataset_id = f"ds_{uuid.uuid4().hex[:12]}"

        record = {
            "id": dataset_id,
            "name": (dataset_name or safe_name.rsplit(".", 1)[0]).strip()[:120],
            "original_filename": safe_name,
            "storage_provider": self.storage.provider_name,
            "storage_path": raw_path,
            "processed_path": None,
            "file_size_bytes": len(content),
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": list(df.columns),
            "column_profiles": profiles,
            "column_mapping": suggested_mapping.model_dump(),
            "validation_report": None,
            "is_demo": is_demo,
            "status": "uploaded",
            "created_at": now,
            "updated_at": now,
        }
        return self.repo.create_dataset(owner_user_id, record)

    def get_dataset_or_404(self, owner_user_id: str, dataset_id: str) -> Dict[str, Any]:
        ds = self.repo.get_dataset(owner_user_id, dataset_id)
        if not ds:
            raise NotFoundError("Dataset", dataset_id)
        return ds

    def load_dataframe(self, dataset: Dict[str, Any], prefer_processed: bool = False) -> pd.DataFrame:
        path = dataset.get("processed_path") if prefer_processed and dataset.get("processed_path") else dataset["storage_path"]
        raw_bytes = self.storage.read_bytes(path)
        return self.parse_csv_bytes(raw_bytes)

    def preview_dataset(self, owner_user_id: str, dataset_id: str, limit: int = 25) -> Dict[str, Any]:
        ds = self.get_dataset_or_404(owner_user_id, dataset_id)
        df = self.load_dataframe(ds, prefer_processed=False)
        head_df = df.head(limit)
        rows = [
            {col: _safe_json_value(row[col]) for col in df.columns}
            for _, row in head_df.iterrows()
        ]
        return {
            "dataset_id": ds["id"],
            "dataset_name": ds["name"],
            "columns": list(df.columns),
            "rows": rows,
            "total_rows": int(len(df)),
            "preview_rows": len(rows),
        }

    def validate_and_sync(
        self,
        owner_user_id: str,
        dataset_id: str,
        mapping: ColumnMapping,
        sync_customers: bool = True,
    ) -> Dict[str, Any]:
        ds = self.get_dataset_or_404(owner_user_id, dataset_id)
        df = self.load_dataframe(ds, prefer_processed=False)
        cols = set(df.columns)

        errors: List[str] = []
        warnings: List[str] = []
        notes: List[str] = []

        # Validate mapped columns exist
        mapped_fields = {
            "target_column": mapping.target_column,
            "customer_id_column": mapping.customer_id_column,
            "name_column": mapping.name_column,
            "email_column": mapping.email_column,
            "segment_column": mapping.segment_column,
            "contract_column": mapping.contract_column,
            "tenure_column": mapping.tenure_column,
            "monthly_charges_column": mapping.monthly_charges_column,
            "total_charges_column": mapping.total_charges_column,
            "payment_method_column": mapping.payment_method_column,
            "support_tickets_column": mapping.support_tickets_column,
        }
        for label, col_name in mapped_fields.items():
            if col_name and col_name not in cols:
                errors.append(f"Mapped column '{col_name}' for {label} does not exist in this CSV.")

        for fcol in mapping.feature_columns:
            if fcol not in cols:
                errors.append(f"Selected feature column '{fcol}' does not exist in this CSV.")

        if errors:
            raise ValidationAppError("Column mapping contains missing columns.", details={"errors": errors})

        duplicate_rows = int(df.duplicated().sum())
        if duplicate_rows > 0:
            warnings.append(f"Detected {duplicate_rows} duplicate row(s). Consider deduplicating before production training.")

        total_missing = int(df.isna().sum().sum())
        if total_missing > 0:
            notes.append(
                f"Detected {total_missing} missing cell(s). During model training, numeric gaps use training medians and categorical gaps use the most frequent category."
            )

        # Check numeric coercion for numeric-mapped columns
        import pandas as pd

        invalid_numeric_cells = 0
        for num_col in (mapping.tenure_column, mapping.monthly_charges_column, mapping.total_charges_column, mapping.support_tickets_column):
            if num_col and num_col in df.columns:
                non_null = df[num_col].dropna()
                coerced = pd.to_numeric(non_null, errors="coerce")
                bad = int(coerced.isna().sum())
                if bad > 0:
                    invalid_numeric_cells += bad
                    warnings.append(
                        f"Column '{num_col}' contains {bad} non-numeric value(s) which were coerced to missing values."
                    )
                df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

        # Validate target column usability
        training_eligible = False
        target_classes: List[str] = []
        target_distribution: Dict[str, int] = {}
        normalized_target: Optional[pd.Series] = None

        if mapping.target_column:
            try:
                norm_series, dist = normalize_target_values(df[mapping.target_column])
                normalized_target = norm_series
                target_distribution = dist
                target_classes = [k for k, v in dist.items() if v > 0]
                valid_count = int(norm_series.notna().sum())
                if valid_count < 12:
                    warnings.append(
                        f"Target column '{mapping.target_column}' only has {valid_count} valid rows (minimum 12 needed). Supervised training is disabled."
                    )
                elif len(target_classes) < 2:
                    warnings.append(
                        f"Target column '{mapping.target_column}' contains only one class ({target_classes[0] if target_classes else 'none'}). Both churned and retained records are needed to train a classifier."
                    )
                elif min(dist.values()) < 2:
                    warnings.append(
                        "At least 2 samples per class are needed for stratified train/test splitting. Supervised training is disabled."
                    )
                elif not mapping.feature_columns:
                    warnings.append("Select at least one predictive feature column to enable model training.")
                else:
                    training_eligible = True
                    notes.append("Target column is valid and binary. Dataset is ready for model training.")
            except ValidationAppError as exc:
                warnings.append(
                    f"Target column '{mapping.target_column}' is not usable for binary classification: {exc.message} "
                    "Descriptive analytics remain available, while supervised model training is disabled."
                )
        else:
            notes.append(
                "No churn target column mapped. Descriptive analytics are available, and supervised model training is disabled."
            )

        # Save processed clean CSV separately from raw upload
        processed_csv_bytes = df.to_csv(index=False).encode("utf-8")
        processed_path = self.storage.save_bytes("processed", f"processed_{ds['original_filename']}", processed_csv_bytes)

        report = ValidationReport(
            is_valid_csv=True,
            training_eligible=training_eligible,
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            duplicate_rows=duplicate_rows,
            total_missing_cells=total_missing,
            invalid_numeric_cells=invalid_numeric_cells,
            target_column=mapping.target_column,
            target_classes=target_classes,
            target_distribution=target_distribution,
            errors=errors,
            warnings=warnings,
            notes=notes,
        )

        now = _now_iso()
        status_label = "validated" if training_eligible else "analytics_only"
        updated_ds = self.repo.update_dataset(
            owner_user_id,
            dataset_id,
            {
                "processed_path": processed_path,
                "column_mapping": mapping.model_dump(),
                "validation_report": report.model_dump(),
                "column_profiles": self.build_column_profiles(df),
                "status": status_label,
                "updated_at": now,
            },
        )
        assert updated_ds is not None

        if sync_customers:
            self._sync_customers_from_df(owner_user_id, updated_ds, df, mapping, normalized_target)

        return updated_ds

    def _sync_customers_from_df(
        self,
        owner_user_id: str,
        dataset: Dict[str, Any],
        df: pd.DataFrame,
        mapping: ColumnMapping,
        normalized_target: Optional[pd.Series],
    ) -> int:
        import pandas as pd

        now = _now_iso()
        records: List[Dict[str, Any]] = []
        for idx, row in df.iterrows():
            ext_id = (
                str(row[mapping.customer_id_column]).strip()
                if mapping.customer_id_column and pd.notna(row[mapping.customer_id_column])
                else f"CUST-{idx + 1:04d}"
            )
            name = (
                str(row[mapping.name_column]).strip()
                if mapping.name_column and pd.notna(row[mapping.name_column])
                else f"Customer {ext_id}"
            )
            email = (
                str(row[mapping.email_column]).strip()
                if mapping.email_column and pd.notna(row[mapping.email_column])
                else None
            )
            segment = (
                str(row[mapping.segment_column]).strip()
                if mapping.segment_column and pd.notna(row[mapping.segment_column])
                else "Standard"
            )
            contract = (
                str(row[mapping.contract_column]).strip()
                if mapping.contract_column and pd.notna(row[mapping.contract_column])
                else None
            )
            payment = (
                str(row[mapping.payment_method_column]).strip()
                if mapping.payment_method_column and pd.notna(row[mapping.payment_method_column])
                else None
            )

            def _float_or_none(col_name: Optional[str]) -> Optional[float]:
                if not col_name or col_name not in df.columns or pd.isna(row[col_name]):
                    return None
                try:
                    return float(row[col_name])
                except (TypeError, ValueError):
                    return None

            def _int_or_zero(col_name: Optional[str]) -> int:
                val = _float_or_none(col_name)
                return int(val) if val is not None else 0

            churn_val: Optional[int] = None
            if normalized_target is not None and pd.notna(normalized_target.loc[idx]):
                churn_val = int(normalized_target.loc[idx])

            attrs = {col: _safe_json_value(row[col]) for col in df.columns}
            records.append(
                {
                    "id": f"cust_{uuid.uuid4().hex[:12]}",
                    "dataset_id": dataset["id"],
                    "external_customer_id": ext_id,
                    "name": name,
                    "email": email,
                    "segment": segment,
                    "contract_type": contract,
                    "tenure_months": _float_or_none(mapping.tenure_column),
                    "monthly_charges": _float_or_none(mapping.monthly_charges_column),
                    "total_charges": _float_or_none(mapping.total_charges_column),
                    "payment_method": payment,
                    "support_tickets": _int_or_zero(mapping.support_tickets_column),
                    "churn_label": churn_val,
                    "risk_score": None,
                    "risk_level": None,
                    "is_demo": bool(dataset.get("is_demo", False)),
                    "attributes": attrs,
                    "created_at": now,
                    "updated_at": now,
                }
            )
        return self.repo.replace_dataset_customers(owner_user_id, dataset["id"], records)

