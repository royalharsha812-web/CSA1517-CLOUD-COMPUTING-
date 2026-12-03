"""FastAPI dependencies for database sessions and default workspace context."""

from datetime import datetime, timezone
from typing import Generator
from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db_session
from app.models.user import User
from app.schemas.common import UserContext

DEFAULT_WORKSPACE_USER_ID = "workspace-default-user"
DEFAULT_WORKSPACE_EMAIL = "analyst@clientpulse.local"
DEFAULT_WORKSPACE_NAME = "Workspace Analyst"


def get_db(settings: Settings = Depends(get_settings)) -> Generator[Session, None, None]:
    yield from get_db_session(settings)


def get_current_user(db: Session = Depends(get_db)) -> UserContext:
    """Provide the default workspace user without requiring authentication."""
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
            last_login_at=now,
        )
        db.add(user)
        db.flush()

    return UserContext(
        user_id=user.id,
        email=user.email,
        display_name=user.full_name,
        role=user.role,
        auth_mode="none",
    )
