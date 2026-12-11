"""Lightweight, idempotent schema migrations.

`create_all` creates new tables; this module adds columns that were introduced after a
database already existed (SQLite `ALTER TABLE ADD COLUMN`). Each migration is recorded in
`schema_migrations`. For PostgreSQL, switch to Alembic (models are already portable).
"""
from __future__ import annotations

from sqlalchemy import inspect, text

from .db import Base

MIGRATIONS: list[tuple[str, str]] = [
    # ("0002_example", "ALTER TABLE cases ADD COLUMN example TEXT"),
]


def run_migrations(engine):
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (id TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)"))
        done = {r[0] for r in conn.execute(text("SELECT id FROM schema_migrations"))}
        for mid, sql in MIGRATIONS:
            if mid not in done:
                conn.execute(text(sql))
                conn.execute(text("INSERT INTO schema_migrations(id) VALUES (:i)"), {"i": mid})
        # Auto-add any model column missing from an existing table (nullable, no default).
        insp = inspect(conn)
        for table in Base.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            existing = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in existing:
                    conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {col.name} {col.type.compile(conn.dialect)}'))
