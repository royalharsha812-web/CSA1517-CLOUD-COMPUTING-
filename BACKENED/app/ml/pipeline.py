"""Reproducible Scikit-learn churn prediction pipeline with leakage prevention."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from app.core.exceptions import ValidationAppError

if TYPE_CHECKING:
    import pandas as pd
    from sklearn.pipeline import Pipeline

RANDOM_SEED = 42

POSITIVE_TARGET_TOKENS = {"1", "yes", "true", "y", "churn", "churned", "attrited", "left", "cancelled", "canceled"}
NEGATIVE_TARGET_TOKENS = {"0", "no", "false", "n", "retained", "active", "stayed", "stay", "current"}

LEAKAGE_COLUMN_PATTERNS = {
    "customerid",
    "customer_id",
    "id",
    "uuid",
    "email",
    "phone",
    "name",
    "full_name",
    "customer_name",
    "risk_score",
    "risk_level",
    "churn_probability",
    "predicted_churn",
}


def normalize_target_values(series: pd.Series) -> Tuple[pd.Series, Dict[str, int]]:
    """Map binary churn target labels into 0/1 integers cleanly."""
    import numpy as np
    import pandas as pd

    mapped_vals = []
    unmapped = set()
    for val in series:
        if pd.isna(val):
            mapped_vals.append(np.nan)
            continue
        if isinstance(val, (bool, np.bool_)):
            mapped_vals.append(1 if val else 0)
            continue
        if isinstance(val, (int, float, np.integer, np.floating)):
            if float(val) == 1.0:
                mapped_vals.append(1)
                continue
            if float(val) == 0.0:
                mapped_vals.append(0)
                continue
        token = str(val).strip().lower()
        if token in POSITIVE_TARGET_TOKENS:
            mapped_vals.append(1)
        elif token in NEGATIVE_TARGET_TOKENS:
            mapped_vals.append(0)
        else:
            unmapped.add(str(val))
            mapped_vals.append(np.nan)

    if unmapped:
        sample_bad = ", ".join(sorted(list(unmapped))[:5])
        raise ValidationAppError(
            f"Target column contains unsupported values ({sample_bad}). "
            "Supported binary churn values include Yes/No, True/False, 1/0, or Churned/Retained."
        )

    out = pd.Series(mapped_vals, index=series.index, dtype="float64")
    valid = out.dropna().astype(int)
    dist = {
        "Retained (0)": int((valid == 0).sum()),
        "Churned (1)": int((valid == 1).sum()),
    }
    return out, dist


def classify_risk(probability: float, low_threshold: float, high_threshold: float) -> str:
    if probability >= high_threshold:
        return "High"
    if probability >= low_threshold:
        return "Medium"
    return "Low"


@dataclass
class TrainedModelResult:
    pipeline: Pipeline
    algorithm: str
    algorithm_label: str
    feature_columns: List[str]
    excluded_columns: List[str]
    feature_schema: Dict[str, str]
    numeric_columns: List[str]
    categorical_columns: List[str]
    train_rows: int
    test_rows: int
    metrics: Dict[str, Any]
    feature_importance: List[Dict[str, Any]]
    feature_medians: Dict[str, float]
    explainability_disclaimer: str


def _detect_feature_types(df: pd.DataFrame, feature_cols: List[str]) -> Tuple[List[str], List[str], Dict[str, str]]:
    import pandas as pd

    numeric_cols: List[str] = []
    categorical_cols: List[str] = []
    schema: Dict[str, str] = {}

    for col in feature_cols:
        s = df[col]
        # Try numeric coercion on non-null values
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            numeric_cols.append(col)
            schema[col] = "numeric"
        else:
            non_null = s.dropna()
            coerced = pd.to_numeric(non_null, errors="coerce")
            if len(non_null) > 0 and coerced.notna().mean() >= 0.90:
                numeric_cols.append(col)
                schema[col] = "numeric"
            else:
                categorical_cols.append(col)
                schema[col] = "categorical"
    return numeric_cols, categorical_cols, schema


def _prepare_feature_frame(
    df: pd.DataFrame,
    numeric_cols: List[str],
    categorical_cols: List[str],
) -> pd.DataFrame:
    import numpy as np
    import pandas as pd

    out = pd.DataFrame(index=df.index)
    for col in numeric_cols:
        series = df[col] if col in df.columns else pd.Series(np.nan, index=df.index)
        out[col] = pd.to_numeric(series, errors="coerce")
    for col in categorical_cols:
        series = df[col] if col in df.columns else pd.Series(np.nan, index=df.index)
        out[col] = series.astype(object).where(series.notna(), np.nan)
        # Ensure non-null entries are clean strings for consistent OneHotEncoder handling
        mask = out[col].notna()
        out.loc[mask, col] = out.loc[mask, col].astype(str).str.strip()
        out.loc[out[col] == "", col] = np.nan
    return out


def _extract_global_explainability(
    pipeline: Pipeline,
    algorithm: str,
    numeric_cols: List[str],
    categorical_cols: List[str],
) -> Tuple[List[Dict[str, Any]], str]:
    preprocessor = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]

    feature_names: List[str] = []
    origin_map: List[str] = []

    for col in numeric_cols:
        feature_names.append(col)
        origin_map.append(col)

    if categorical_cols:
        ohe = preprocessor.named_transformers_["cat"].named_steps["encoder"]
        for idx, col in enumerate(categorical_cols):
            cats = ohe.categories_[idx]
            for cat in cats:
                feature_names.append(f"{col}={cat}")
                origin_map.append(col)

    if algorithm == "random_forest":
        importances = classifier.feature_importances_
        grouped: Dict[str, float] = {}
        for orig, imp in zip(origin_map, importances):
            grouped[orig] = grouped.get(orig, 0.0) + float(imp)
        ranked = sorted(grouped.items(), key=lambda x: x[1], reverse=True)
        items = [
            {
                "feature": feat,
                "importance": round(val, 4),
                "direction": "magnitude",
                "raw_coefficient": None,
                "explanation_type": "Random Forest Gini Importance",
            }
            for feat, val in ranked[:12]
        ]
        disclaimer = (
            "Random Forest feature importance reflects how strongly each feature reduced impurity across decision trees. "
            "It indicates statistical predictive contribution in this dataset, not causal proof."
        )
        return items, disclaimer

    # Logistic Regression coefficients
    coefs = classifier.coef_[0]
    grouped_abs: Dict[str, float] = {}
    grouped_signed: Dict[str, float] = {}
    for orig, coef in zip(origin_map, coefs):
        c = float(coef)
        if orig not in grouped_abs or abs(c) > abs(grouped_signed[orig]):
            grouped_signed[orig] = c
        grouped_abs[orig] = max(grouped_abs.get(orig, 0.0), abs(c))

    total_abs = sum(grouped_abs.values()) or 1.0
    ranked = sorted(grouped_abs.items(), key=lambda x: x[1], reverse=True)
    items = [
        {
            "feature": feat,
            "importance": round(val / total_abs, 4),
            "direction": "positive" if grouped_signed[feat] >= 0 else "negative",
            "raw_coefficient": round(grouped_signed[feat], 4),
            "explanation_type": "Logistic Regression Standardized Coefficient",
        }
        for feat, val in ranked[:12]
    ]
    disclaimer = (
        "Logistic Regression coefficients measure log-odds association on standardized features in the fitted model. "
        "Positive values increase estimated churn odds; negative values decrease them. Association does not imply causation."
    )
    return items, disclaimer


def train_churn_model(
    df: pd.DataFrame,
    target_column: str,
    candidate_features: List[str],
    excluded_columns: List[str],
    algorithm: str,
    test_size: float = 0.2,
    class_imbalance_strategy: str = "none",
) -> TrainedModelResult:
    """Train and evaluate a Scikit-learn churn pipeline without data leakage."""
    import numpy as np
    import pandas as pd
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import (
        accuracy_score,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
    )
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    if target_column not in df.columns:
        raise ValidationAppError(f"Target column '{target_column}' does not exist in dataset.")

    y_raw, _ = normalize_target_values(df[target_column])
    valid_mask = y_raw.notna()
    df_clean = df.loc[valid_mask].copy()
    y = y_raw.loc[valid_mask].astype(int)

    if len(df_clean) < 12:
        raise ValidationAppError("At least 12 rows with valid target values are required for model training.")

    class_counts = y.value_counts().to_dict()
    if len(class_counts) < 2:
        raise ValidationAppError("Target column contains only one class. Both churned and retained examples are required.")

    if min(class_counts.values()) < 2:
        raise ValidationAppError("Each target class must have at least 2 samples to perform stratified evaluation.")

    excluded_set = set(excluded_columns) | {target_column}
    auto_excluded = []
    final_features = []
    for col in candidate_features:
        if col not in df_clean.columns or col in excluded_set:
            continue
        norm = col.strip().lower().replace(" ", "_")
        if norm in LEAKAGE_COLUMN_PATTERNS:
            auto_excluded.append(col)
            continue
        # Also skip high-cardinality unique text IDs if string and nearly 100% unique
        if df_clean[col].dtype == object and len(df_clean) >= 20:
            nunique = df_clean[col].nunique(dropna=True)
            if nunique >= int(len(df_clean) * 0.95) and nunique > 15:
                auto_excluded.append(col)
                continue
        final_features.append(col)

    if not final_features:
        raise ValidationAppError("No usable predictive feature columns remain after excluding identifiers and target.")

    numeric_cols, categorical_cols, feature_schema = _detect_feature_types(df_clean, final_features)
    X = _prepare_feature_frame(df_clean, numeric_cols, categorical_cols)

    # Stratified split BEFORE fitting any preprocessing step
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=RANDOM_SEED,
        stratify=y,
    )

    transformers = []
    if numeric_cols:
        transformers.append(
            (
                "num",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numeric_cols,
            )
        )
    if categorical_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                categorical_cols,
            )
        )

    preprocessor = ColumnTransformer(transformers=transformers, remainder="drop")

    class_weight = "balanced" if class_imbalance_strategy == "balanced" else None
    if algorithm == "logistic_regression":
        estimator = LogisticRegression(
            max_iter=1000,
            random_state=RANDOM_SEED,
            class_weight=class_weight,
        )
        algorithm_label = "Logistic Regression"
    elif algorithm == "random_forest":
        estimator = RandomForestClassifier(
            n_estimators=200,
            max_depth=12,
            min_samples_leaf=2,
            random_state=RANDOM_SEED,
            class_weight=class_weight,
            n_jobs=-1,
        )
        algorithm_label = "Random Forest Classifier"
    else:
        raise ValidationAppError(f"Unsupported algorithm: {algorithm}")

    pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", estimator)])
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1]

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    roc_auc: Optional[float] = None
    if len(np.unique(y_test)) == 2:
        roc_auc = round(float(roc_auc_score(y_test, y_prob)), 4)

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": roc_auc,
        "confusion_matrix": cm.tolist(),
        "class_distribution": {
            "train": {"retained_0": int((y_train == 0).sum()), "churned_1": int((y_train == 1).sum())},
            "test": {"retained_0": int((y_test == 0).sum()), "churned_1": int((y_test == 1).sum())},
        },
        "evaluation_note": (
            "Accuracy alone can be misleading on imbalanced churn datasets. "
            "Review Precision, Recall, F1-score, and ROC-AUC together."
        ),
    }

    feature_importance, disclaimer = _extract_global_explainability(
        pipeline, algorithm, numeric_cols, categorical_cols
    )

    feature_medians = {
        col: float(X_train[col].median()) if pd.notna(X_train[col].median()) else 0.0
        for col in numeric_cols
    }

    return TrainedModelResult(
        pipeline=pipeline,
        algorithm=algorithm,
        algorithm_label=algorithm_label,
        feature_columns=final_features,
        excluded_columns=sorted(list(excluded_set | set(auto_excluded))),
        feature_schema=feature_schema,
        numeric_columns=numeric_cols,
        categorical_columns=categorical_cols,
        train_rows=len(X_train),
        test_rows=len(X_test),
        metrics=metrics,
        feature_importance=feature_importance,
        feature_medians=feature_medians,
        explainability_disclaimer=disclaimer,
    )


def predict_with_bundle(
    bundle: Dict[str, Any],
    records: List[Dict[str, Any]],
    low_threshold: float,
    high_threshold: float,
) -> List[Dict[str, Any]]:
    """Run batch or single inference safely with schema validation and local factor estimation."""
    import numpy as np
    import pandas as pd

    pipeline = bundle["pipeline"]
    algorithm: str = bundle["algorithm"]
    numeric_cols: List[str] = bundle["numeric_columns"]
    categorical_cols: List[str] = bundle["categorical_columns"]
    feature_columns: List[str] = bundle["feature_columns"]
    global_importance: List[Dict[str, Any]] = bundle["feature_importance"]
    feature_medians: Dict[str, float] = bundle.get("feature_medians", {})

    raw_df = pd.DataFrame(records)
    for col in feature_columns:
        if col not in raw_df.columns:
            raw_df[col] = np.nan

    prepared = _prepare_feature_frame(raw_df, numeric_cols, categorical_cols)
    probs = pipeline.predict_proba(prepared)[:, 1]
    preds = (probs >= 0.5).astype(int)

    preprocessor = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]

    transformed = None
    transformed_names: List[str] = []
    if algorithm == "logistic_regression":
        transformed = preprocessor.transform(prepared)
        transformed_names.extend(numeric_cols)
        if categorical_cols:
            ohe = preprocessor.named_transformers_["cat"].named_steps["encoder"]
            for idx, col in enumerate(categorical_cols):
                for cat in ohe.categories_[idx]:
                    transformed_names.append(f"{col}={cat}")

    results = []
    for i, rec in enumerate(records):
        prob = float(np.clip(probs[i], 0.0, 1.0))
        pred_cls = int(preds[i])
        risk = classify_risk(prob, low_threshold, high_threshold)

        top_factors: List[Dict[str, Any]] = []
        if algorithm == "logistic_regression" and transformed is not None:
            coefs = classifier.coef_[0]
            contribs = transformed[i] * coefs
            # Group contributions by original feature
            orig_names = list(numeric_cols)
            if categorical_cols:
                ohe = preprocessor.named_transformers_["cat"].named_steps["encoder"]
                for idx, col in enumerate(categorical_cols):
                    orig_names.extend([col] * len(ohe.categories_[idx]))
            grouped: Dict[str, float] = {}
            for orig, val in zip(orig_names, contribs):
                grouped[orig] = grouped.get(orig, 0.0) + float(val)
            ranked = sorted(grouped.items(), key=lambda x: abs(x[1]), reverse=True)[:5]
            for feat, score in ranked:
                raw_val = rec.get(feat)
                direction = "increases_risk" if score > 0 else "decreases_risk"
                verb = "increases" if score > 0 else "reduces"
                top_factors.append(
                    {
                        "feature": feat,
                        "value": None if pd.isna(raw_val) else raw_val,
                        "impact_score": round(abs(score), 4),
                        "direction": direction,
                        "description": f"{feat} ({raw_val if raw_val is not None else 'missing'}) {verb} estimated churn log-odds.",
                    }
                )
        else:
            # Random Forest: combine global model importance with customer's observed values
            for item in global_importance[:5]:
                feat = item["feature"]
                raw_val = rec.get(feat)
                direction = "influential"
                desc_suffix = "is a top predictive feature in the Random Forest model."
                if feat in feature_medians and raw_val is not None:
                    try:
                        num_val = float(raw_val)
                        med = feature_medians[feat]
                        desc_suffix = (
                            f"value {num_val:.2f} vs training median {med:.2f} (high model relevance)."
                        )
                    except (TypeError, ValueError):
                        pass
                top_factors.append(
                    {
                        "feature": feat,
                        "value": None if pd.isna(raw_val) else raw_val,
                        "impact_score": item["importance"],
                        "direction": direction,
                        "description": f"{feat}: {desc_suffix}",
                    }
                )

        results.append(
            {
                "churn_probability": round(prob, 4),
                "churn_probability_pct": round(prob * 100.0, 2),
                "predicted_class": pred_cls,
                "predicted_label": "Likely to Churn" if pred_cls == 1 else "Likely to Stay",
                "risk_level": risk,
                "top_factors": top_factors,
            }
        )
    return results

