"""Optional CLI helper to seed a demo dataset into PostgreSQL for the default workspace."""

from datetime import datetime, timezone
from pathlib import Path
import sys

from sqlalchemy import select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.core.dependencies import (
    DEFAULT_WORKSPACE_EMAIL,
    DEFAULT_WORKSPACE_NAME,
    DEFAULT_WORKSPACE_USER_ID,
)
from app.database.factory import get_repository
from app.database.session import get_session_factory
from app.models.user import User
from app.services.dataset_service import DatasetService
from app.services.demo_service import generate_demo_csv_bytes, load_demo_dataset
from app.services.storage_service import get_storage_service


def main() -> None:
    settings = get_settings()
    sample_path = BACKEND_ROOT / "scripts" / "sample_telco_saas_churn.csv"
    sample_path.write_bytes(generate_demo_csv_bytes(num_rows=180, seed=42))
    print(f"Wrote sample CSV to: {sample_path}")

    session_factory = get_session_factory(settings)
    with session_factory() as db:
        user = db.execute(select(User).where(User.id == DEFAULT_WORKSPACE_USER_ID)).scalar_one_or_none()
        if not user:
            now = datetime.now(timezone.utc)
            user = User(
                id=DEFAULT_WORKSPACE_USER_ID,
                full_name=DEFAULT_WORKSPACE_NAME,
                email=DEFAULT_WORKSPACE_EMAIL,
                password_hash=None,
                auth_provider="none",
                role="admin",
                is_active=True,
                is_verified=True,
                created_at=now,
                updated_at=now,
            )
            db.add(user)
            db.flush()

        repo = get_repository(db)
        storage = get_storage_service(settings)
        dataset_service = DatasetService(repo=repo, storage=storage, settings=settings)
        ds = load_demo_dataset(dataset_service, owner_user_id=user.id)
        db.commit()
        print(f"Seeded demo dataset in PostgreSQL: {ds['id']} ({ds['row_count']} rows)")


if __name__ == "__main__":
    main()
