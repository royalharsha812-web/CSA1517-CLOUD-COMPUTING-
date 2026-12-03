"""Database connectivity, constraint, and transaction rollback tests."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database.init_db import check_db_connection
from app.models.user import User


def test_database_connectivity_unique_email_and_rollback(test_env):
    assert check_db_connection(test_env["engine"]) is True
    session_factory = test_env["session_factory"]

    with session_factory() as db:
        u1 = User(
            full_name="Workspace User One",
            email="workspace1@example.com",
            role="analyst",
        )
        db.add(u1)
        db.commit()

    # Duplicate email constraint must raise IntegrityError and rollback cleanly
    with session_factory() as db:
        u_dup = User(
            full_name="Workspace User Dup",
            email="workspace1@example.com",
            role="analyst",
        )
        db.add(u_dup)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    # Explicit rollback leaves no uncommitted row
    with session_factory() as db:
        u_temp = User(
            full_name="Temp Rollback",
            email="rollback@example.com",
            role="analyst",
        )
        db.add(u_temp)
        db.flush()
        db.rollback()

        found = db.execute(select(User).where(User.email == "rollback@example.com")).scalar_one_or_none()
        assert found is None

