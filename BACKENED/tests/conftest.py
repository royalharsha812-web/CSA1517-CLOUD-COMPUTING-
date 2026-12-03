"""Pytest fixtures providing isolated SQLAlchemy/Alembic database and FastAPI TestClient."""

import os
from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from alembic import command
from alembic.config import Config
from app.core.config import Settings, get_settings
from app.database.session import get_engine, get_session_factory, reset_engine
from app.main import create_app
from app.services.storage_service import reset_storage_service


@pytest.fixture()
def test_env(tmp_path: Path):
    reset_engine()
    reset_storage_service()

    external_pg = os.environ.get("TEST_DATABASE_URL", "").strip()
    db_url = external_pg or f"sqlite:///{(tmp_path / 'test_clientpulse.db').as_posix()}"

    test_settings = Settings(
        APP_ENV="test",
        DATABASE_URL=db_url,
        STORAGE_PROVIDER="local",
        UPLOAD_DIR=str(tmp_path / "uploads"),
        MODEL_DIR=str(tmp_path / "models"),
        RATE_LIMIT_REQUESTS_PER_MINUTE=1000,
    )

    engine = get_engine(test_settings)
    if db_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    # Apply actual Alembic migrations
    alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    get_settings.cache_clear()
    prev_env = os.environ.get("APP_ENV")
    prev_db = os.environ.get("DATABASE_URL")
    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = db_url
    try:
        command.upgrade(alembic_cfg, "head")
    finally:
        if prev_env is None:
            os.environ.pop("APP_ENV", None)
        else:
            os.environ["APP_ENV"] = prev_env
        if prev_db is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db
        get_settings.cache_clear()

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings
    session_factory = get_session_factory(test_settings)

    with TestClient(app) as client:
        yield {
            "client": client,
            "settings": test_settings,
            "session_factory": session_factory,
            "engine": engine,
        }

    app.dependency_overrides.clear()
    reset_engine()
    reset_storage_service()


@pytest.fixture()
def client(test_env):
    return test_env["client"]
