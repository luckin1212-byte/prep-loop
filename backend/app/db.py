"""Database engine, session and base model with shared columns."""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Column, DateTime, String, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)

if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def new_id() -> str:
    return uuid.uuid4().hex


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """All tables get a stable string id, data_origin (demo|real) and timestamps."""

    def to_dict(self, exclude: set[str] | None = None) -> dict:
        out = {}
        for col in self.__table__.columns:
            if exclude and col.name in exclude:
                continue
            v = getattr(self, col.name)
            if isinstance(v, (datetime, date)):
                v = v.isoformat()
            out[col.name] = v
        return out


def id_col():
    return Column(String(32), primary_key=True, default=new_id)


def origin_col():
    # 'demo' | 'real' — mandatory separation (README §19)
    return Column(String(8), nullable=False, default="real", index=True)


def created_col():
    return Column(DateTime(timezone=True), default=utcnow, nullable=False)


def updated_col():
    return Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def dumps(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def loads(v, default=None):
    if v is None or v == "":
        return default
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return default
