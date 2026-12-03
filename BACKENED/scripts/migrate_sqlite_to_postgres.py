"""Migration utility to import legacy local SQLite records into PostgreSQL under an owner user."""

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import sys

from sqlalchemy import select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.core.security import normalize_email
from app.database.factory import get_repository
from app.database.session import get_session_factory
from app.models.user import User


def migrate(sqlite_path: Path, owner_email: str) -> None:
    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite file not found: {sqlite_path}")

    settings = get_settings()
    session_factory = get_session_factory(settings)

    src = sqlite3.connect(str(sqlite_path))
    src.row_factory = sqlite3.Row

    with session_factory() as db:
        email = normalize_email(owner_email)
        owner = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if not owner:
            raise RuntimeError(f"Target PostgreSQL owner user '{email}' does not exist. Register the user first.")

        repo = get_repository(db)
        ds_rows = src.execute("SELECT * FROM datasets").fetchall()
        for r in ds_rows:
            if not repo.get_dataset(owner.id, r["id"]):
                repo.create_dataset(
                    owner.id,
                    {
                        "id": r["id"],
                        "name": r["name"],
                        "original_filename": r["original_filename"],
                        "storage_provider": r["storage_provider"],
                        "storage_path": r["storage_path"],
                        "processed_path": r["processed_path"],
                        "file_size_bytes": r["file_size_bytes"],
                        "row_count": r["row_count"],
                        "column_count": r["column_count"],
                        "columns": json.loads(r["columns_json"]),
                        "column_profiles": json.loads(r["column_profiles_json"]),
                        "column_mapping": json.loads(r["column_mapping_json"]) if r["column_mapping_json"] else None,
                        "validation_report": json.loads(r["validation_report_json"]) if r["validation_report_json"] else None,
                        "is_demo": bool(r["is_demo"]),
                        "status": r["status"],
                        "created_at": r["created_at"],
                        "updated_at": r["updated_at"],
                    },
                )

        cust_rows = src.execute("SELECT * FROM customers").fetchall()
        migrated_customers = 0
        for c in cust_rows:
            if not repo.get_customer(owner.id, c["id"]):
                repo.create_customer(
                    owner.id,
                    {
                        "id": c["id"],
                        "dataset_id": c["dataset_id"],
                        "external_customer_id": c["external_customer_id"],
                        "name": c["name"],
                        "email": c["email"],
                        "segment": c["segment"],
                        "contract_type": c["contract_type"],
                        "tenure_months": c["tenure_months"],
                        "monthly_charges": c["monthly_charges"],
                        "total_charges": c["total_charges"],
                        "payment_method": c["payment_method"],
                        "support_tickets": c["support_tickets"],
                        "churn_label": c["churn_label"],
                        "risk_score": c["risk_score"],
                        "risk_level": c["risk_level"],
                        "is_demo": bool(c["is_demo"]),
                        "attributes": json.loads(c["attributes_json"]),
                        "created_at": c["created_at"],
                        "updated_at": c["updated_at"],
                    },
                )
                migrated_customers += 1

        db.commit()
        print(f"Migrated {len(ds_rows)} dataset(s) and {migrated_customers} customer(s) to PostgreSQL for {email}.")
    src.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate legacy SQLite records to PostgreSQL.")
    parser.add_argument("--sqlite-path", default="data/clientpulse.db")
    parser.add_argument("--owner-email", required=True)
    args = parser.parse_args()
    migrate(Path(args.sqlite_path), args.owner_email)

