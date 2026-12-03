"""Repository factory backed by SQLAlchemy + PostgreSQL."""

from sqlalchemy.orm import Session

from app.database.base import DataRepository
from app.database.postgres_repo import PostgresRepository


def get_repository(db: Session) -> DataRepository:
    return PostgresRepository(db=db)
