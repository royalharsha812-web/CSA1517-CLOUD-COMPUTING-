"""initial PostgreSQL schema

Revision ID: 0001_initial_pg
Revises: 
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_pg"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSON_OR_JSONB = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="analyst"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("low_risk_threshold", sa.Float(), nullable=False, server_default="0.30"),
        sa.Column("high_risk_threshold", sa.Float(), nullable=False, server_default="0.65"),
        sa.Column("default_dataset_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "revoked_tokens",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("jti"),
    )
    op.create_index("ix_revoked_tokens_jti", "revoked_tokens", ["jti"], unique=True)
    op.create_index("ix_revoked_tokens_user_id", "revoked_tokens", ["user_id"], unique=False)
    op.create_index("ix_revoked_tokens_expires", "revoked_tokens", ["expires_at"], unique=False)

    op.create_table(
        "datasets",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_provider", sa.String(length=32), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("processed_key", sa.String(length=512), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("column_count", sa.Integer(), nullable=False),
        sa.Column("columns_json", JSON_OR_JSONB, nullable=False),
        sa.Column("column_metadata", JSON_OR_JSONB, nullable=False),
        sa.Column("column_mapping", JSON_OR_JSONB, nullable=True),
        sa.Column("target_column", sa.String(length=128), nullable=True),
        sa.Column("validation_status", sa.String(length=32), nullable=False),
        sa.Column("validation_report", JSON_OR_JSONB, nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_datasets_owner_user_id", "datasets", ["owner_user_id"], unique=False)
    op.create_index("ix_datasets_owner_created", "datasets", ["owner_user_id", "created_at"], unique=False)

    op.create_table(
        "customers",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), nullable=True),
        sa.Column("external_customer_id", sa.String(length=120), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("segment", sa.String(length=100), nullable=True),
        sa.Column("contract_type", sa.String(length=100), nullable=True),
        sa.Column("tenure_months", sa.Float(), nullable=True),
        sa.Column("monthly_charges", sa.Float(), nullable=True),
        sa.Column("total_charges", sa.Float(), nullable=True),
        sa.Column("payment_method", sa.String(length=120), nullable=True),
        sa.Column("support_tickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("churn_label", sa.Integer(), nullable=True),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("risk_level", sa.String(length=24), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("attributes", JSON_OR_JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_customers_owner_user_id", "customers", ["owner_user_id"], unique=False)
    op.create_index("ix_customers_dataset_id", "customers", ["dataset_id"], unique=False)
    op.create_index("ix_customers_external_customer_id", "customers", ["external_customer_id"], unique=False)
    op.create_index("ix_customers_segment", "customers", ["segment"], unique=False)
    op.create_index("ix_customers_contract_type", "customers", ["contract_type"], unique=False)
    op.create_index("ix_customers_churn_label", "customers", ["churn_label"], unique=False)
    op.create_index("ix_customers_risk_level", "customers", ["risk_level"], unique=False)
    op.create_index("ix_customers_owner_dataset", "customers", ["owner_user_id", "dataset_id"], unique=False)
    op.create_index("ix_customers_owner_risk", "customers", ["owner_user_id", "risk_level"], unique=False)

    op.create_table(
        "model_metadata",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), nullable=False),
        sa.Column("dataset_name", sa.String(length=160), nullable=False),
        sa.Column("model_name", sa.String(length=160), nullable=False),
        sa.Column("algorithm", sa.String(length=64), nullable=False),
        sa.Column("algorithm_label", sa.String(length=100), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("target_column", sa.String(length=128), nullable=False),
        sa.Column("feature_columns", JSON_OR_JSONB, nullable=False),
        sa.Column("excluded_columns", JSON_OR_JSONB, nullable=False),
        sa.Column("feature_schema", JSON_OR_JSONB, nullable=False),
        sa.Column("class_imbalance_strategy", sa.String(length=32), nullable=False),
        sa.Column("test_size", sa.Float(), nullable=False),
        sa.Column("random_seed", sa.Integer(), nullable=False),
        sa.Column("train_rows", sa.Integer(), nullable=False),
        sa.Column("test_rows", sa.Integer(), nullable=False),
        sa.Column("metrics", JSON_OR_JSONB, nullable=False),
        sa.Column("feature_importance", JSON_OR_JSONB, nullable=False),
        sa.Column("explainability_disclaimer", sa.Text(), nullable=False),
        sa.Column("artifact_key", sa.String(length=512), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_model_metadata_owner_user_id", "model_metadata", ["owner_user_id"], unique=False)
    op.create_index("ix_model_metadata_dataset_id", "model_metadata", ["dataset_id"], unique=False)
    op.create_index("ix_models_owner_dataset", "model_metadata", ["owner_user_id", "dataset_id"], unique=False)

    op.create_table(
        "training_runs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), nullable=False),
        sa.Column("model_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("configuration", JSON_OR_JSONB, nullable=False),
        sa.Column("metrics", JSON_OR_JSONB, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["model_id"], ["model_metadata.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_training_runs_owner_user_id", "training_runs", ["owner_user_id"], unique=False)
    op.create_index("ix_training_runs_dataset_id", "training_runs", ["dataset_id"], unique=False)
    op.create_index("ix_training_runs_model_id", "training_runs", ["model_id"], unique=False)
    op.create_index("ix_training_runs_owner_dataset", "training_runs", ["owner_user_id", "dataset_id"], unique=False)

    op.create_table(
        "prediction_runs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("run_type", sa.String(length=24), nullable=False),
        sa.Column("model_id", sa.String(length=64), nullable=True),
        sa.Column("model_name", sa.String(length=160), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), nullable=True),
        sa.Column("dataset_name", sa.String(length=160), nullable=True),
        sa.Column("total_processed", sa.Integer(), nullable=False),
        sa.Column("high_risk_count", sa.Integer(), nullable=False),
        sa.Column("medium_risk_count", sa.Integer(), nullable=False),
        sa.Column("low_risk_count", sa.Integer(), nullable=False),
        sa.Column("avg_probability", sa.Float(), nullable=False),
        sa.Column("thresholds", JSON_OR_JSONB, nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["model_id"], ["model_metadata.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_prediction_runs_owner_user_id", "prediction_runs", ["owner_user_id"], unique=False)
    op.create_index("ix_prediction_runs_model_id", "prediction_runs", ["model_id"], unique=False)
    op.create_index("ix_prediction_runs_dataset_id", "prediction_runs", ["dataset_id"], unique=False)
    op.create_index("ix_prediction_runs_owner_created", "prediction_runs", ["owner_user_id", "created_at"], unique=False)

    op.create_table(
        "predictions",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("run_id", sa.String(length=64), nullable=False),
        sa.Column("customer_id", sa.String(length=64), nullable=True),
        sa.Column("external_customer_id", sa.String(length=120), nullable=True),
        sa.Column("customer_label", sa.String(length=160), nullable=False),
        sa.Column("model_id", sa.String(length=64), nullable=True),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("churn_probability", sa.Float(), nullable=False),
        sa.Column("churn_probability_pct", sa.Float(), nullable=False),
        sa.Column("predicted_class", sa.Integer(), nullable=False),
        sa.Column("predicted_label", sa.String(length=64), nullable=False),
        sa.Column("risk_band", sa.String(length=24), nullable=False),
        sa.Column("top_factors", JSON_OR_JSONB, nullable=False),
        sa.Column("input_features", JSON_OR_JSONB, nullable=False),
        sa.Column("disclaimer", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["model_id"], ["model_metadata.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["run_id"], ["prediction_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_predictions_owner_user_id", "predictions", ["owner_user_id"], unique=False)
    op.create_index("ix_predictions_run_id", "predictions", ["run_id"], unique=False)
    op.create_index("ix_predictions_customer_id", "predictions", ["customer_id"], unique=False)
    op.create_index("ix_predictions_risk_band", "predictions", ["risk_band"], unique=False)
    op.create_index("ix_predictions_owner_run", "predictions", ["owner_user_id", "run_id"], unique=False)

    op.create_table(
        "retention_insights",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), nullable=True),
        sa.Column("customer_id", sa.String(length=64), nullable=True),
        sa.Column("prediction_id", sa.String(length=64), nullable=True),
        sa.Column("rule_key", sa.String(length=64), nullable=False),
        sa.Column("rule_name", sa.String(length=200), nullable=False),
        sa.Column("recommendation_category", sa.String(length=80), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False),
        sa.Column("affected_customer_count", sa.Integer(), nullable=False),
        sa.Column("observation", sa.Text(), nullable=False),
        sa.Column("recommendation_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["prediction_id"], ["predictions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_retention_insights_owner_user_id", "retention_insights", ["owner_user_id"], unique=False)
    op.create_index("ix_retention_insights_dataset_id", "retention_insights", ["dataset_id"], unique=False)
    op.create_index("ix_retention_owner_dataset", "retention_insights", ["owner_user_id", "dataset_id"], unique=False)


def downgrade() -> None:
    op.drop_table("retention_insights")
    op.drop_table("predictions")
    op.drop_table("prediction_runs")
    op.drop_table("training_runs")
    op.drop_table("model_metadata")
    op.drop_table("customers")
    op.drop_table("datasets")
    op.drop_table("revoked_tokens")
    op.drop_table("users")

