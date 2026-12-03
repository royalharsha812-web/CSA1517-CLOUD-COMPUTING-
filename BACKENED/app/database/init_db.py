"""Database connectivity check helper (schema is managed via Alembic migrations)."""

from sqlalchemy import Engine, text


def check_db_connection(engine: Engine) -> bool:
    """Execute a lightweight SELECT 1 check against the configured database."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

