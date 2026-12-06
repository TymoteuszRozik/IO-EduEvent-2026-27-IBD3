"""Połączenie z bazą (PostgreSQL) i wspólna klasa bazowa modeli ORM.

Wszystkie moduły używają tego samego `Base` i tej samej bazy, dlatego
modele innych modułów mogą mieć ForeignKey("users.id").
"""
from functools import lru_cache
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if url.startswith("sqlite"):
        # SQLite (tylko do szybkiego podglądu bez PostgreSQL)
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url, pool_pre_ping=True)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=True)


def get_db() -> Iterator[Session]:
    """Zależność FastAPI: jedna sesja bazy na jedno żądanie."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()
