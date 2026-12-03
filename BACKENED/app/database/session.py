"""SQLAlchemy 2.x engine configuration and FastAPI session lifecycle."""

from typing import Generator, Optional
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings

_engine: Optional[Engine] = None
_session_factory: Optional[sessionmaker[Session]] = None


def build_engine(settings: Settings) -> Engine:
    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        kwargs = {"connect_args": connect_args}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
        return create_engine(url, echo=settings.DB_ECHO, **kwargs)

    return create_engine(
        url,
        echo=settings.DB_ECHO,
        pool_pre_ping=True,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=1800,
        connect_args={"connect_timeout": 2},
    )


def get_engine(settings: Optional[Settings] = None) -> Engine:
    global _engine, _session_factory
    if _engine is None:
        cfg = settings or get_settings()
        _engine = build_engine(cfg)
        _session_factory = sessionmaker(bind=self_engine(), autocommit=False, autoflush=False, expire_on_commit=False)
    return _engine


def self_engine() -> Engine:
    assert _engine is not None
    return _engine


def get_session_factory(settings: Optional[Settings] = None) -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        get_engine(settings)
    assert _session_factory is not None
    return _session_factory


def reset_engine() -> None:
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_db_session(settings: Settings) -> Generator[Session, None, None]:
    factory = get_session_factory(settings)
    db = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

