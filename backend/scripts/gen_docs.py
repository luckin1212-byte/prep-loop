"""Regenerate docs/API_DOCUMENTATION.md and DATABASE_SCHEMA.md tables from the code.
Run: cd backend && .venv/bin/python scripts/gen_docs.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.main import app
from app.db import Base
from app import models  # noqa
from pathlib import Path

root = Path(__file__).resolve().parents[2]

# ---- API ----
groups = {}
for path, ops in app.openapi()["paths"].items():
    for m, op in ops.items():
        tag = (op.get("tags") or ["other"])[0]
        doc = (op.get("description") or op.get("summary") or "").strip().split("\n")[0]
        groups.setdefault(tag, []).append((path, m.upper(), doc))
api = ["# API Documentation", "", "Base URL: `http://localhost:8000` (the frontend proxies `/api/*`). Interactive docs: **http://localhost:8000/docs** (OpenAPI/Swagger).", "",
       "Conventions: JSON in/out; list endpoints accept `?origin=demo|real` (omit for both) and `?q=` text search; generic CRUD resources support `GET /x`, `GET /x/{id}`, `POST /x`, `PATCH /x/{id}`, `DELETE /x/{id}`. Errors return `{\"detail\": \"…\"}` with a 4xx/5xx status.", ""]
for tag in sorted(groups):
    api += [f"## {tag.title()}", "", "| Method | Path | Description |", "|---|---|---|"]
    seen = set()
    for path, m, doc in sorted(groups[tag]):
        if (path, m) in seen:
            continue
        seen.add((path, m))
        api.append(f"| `{m}` | `{path}` | {doc.replace('|', '/')} |")
    api.append("")
(root / "API_DOCUMENTATION.md").write_text("\n".join(api))

# ---- DB ----
db = []
for t in Base.metadata.sorted_tables:
    db += [f"### `{t.name}`", "", "| Column | Type | Notes |", "|---|---|---|"]
    for c in t.columns:
        notes = []
        if c.primary_key: notes.append("PK")
        for fk in c.foreign_keys: notes.append(f"FK → `{fk.target_fullname}` ({fk.ondelete or 'NO ACTION'})")
        if c.index: notes.append("indexed")
        db.append(f"| `{c.name}` | {c.type} | {', '.join(notes)} |")
    db.append("")
(root / "docs").mkdir(exist_ok=True)
(root / "docs" / "schema_tables.md").write_text("# Generated table reference\n\n" + "\n".join(db))
print("ok", sum(len(v) for v in groups.values()), "routes,", len(Base.metadata.sorted_tables), "tables")
