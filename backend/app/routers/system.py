"""Settings, AI provider status, audit log, demo management, export/backup, reindex."""
from __future__ import annotations

import io
import json
import shutil
import sqlite3
import zipfile

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from .. import config
from ..ai import providers
from ..db import Base, get_db, utcnow
from ..models import AICallLog, SourceFile
from ..services import indexing
from ..taxonomy import (CASE_CATEGORIES, COMPETENCIES, IMPORT_CATEGORIES, INDUSTRIES, JOB_FUNCTIONS, PRACTICE_MODES,
                        QUESTION_CATEGORIES, SCORE_DIMENSIONS, WEAKNESS_PATTERNS)
from .common import ser

router = APIRouter(tags=["system"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True, "time": utcnow().isoformat()}


@router.get("/taxonomy")
def taxonomy():
    return {"job_functions": JOB_FUNCTIONS, "question_categories": QUESTION_CATEGORIES, "case_categories": CASE_CATEGORIES,
            "competencies": COMPETENCIES, "dimensions": [{"key": k, "label": l, "description": d} for k, l, d in SCORE_DIMENSIONS],
            "weakness_patterns": WEAKNESS_PATTERNS, "practice_modes": PRACTICE_MODES, "import_categories": IMPORT_CATEGORIES,
            "industries": INDUSTRIES}


@router.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    s = providers.status()
    s["database_url"] = config.settings.database_url
    s["upload_dir"] = str(config.settings.upload_dir)
    s["external_operations"] = [
        {"operation": "Answer evaluation, question extraction, JD analysis, Socratic coaching, document candidate extraction",
         "external": s["llm_external"], "provider": s["llm_active"]},
        {"operation": "Embeddings for search", "external": s["embedding_external"], "provider": s["embedding_provider"]},
        {"operation": "Audio transcription", "external": s["transcription_provider"] == "openai", "provider": s["transcription_provider"]},
        {"operation": "Search, analytics, spaced repetition, storage", "external": False, "provider": "local"},
    ]
    s["ai_calls"] = {"total": db.query(func.count(AICallLog.id)).scalar(),
                     "external": db.query(func.count(AICallLog.id)).filter(AICallLog.external.is_(True)).scalar()}
    return s


@router.patch("/settings")
def update_settings(data: dict = Body(...)):
    """Switch providers at runtime (API keys are only read from environment variables, never via the API)."""
    allowed = {"ai_provider": {"anthropic", "openai", "local"}, "embedding_provider": {"local", "openai"},
               "transcription_provider": {"openai", "faster_whisper", "none"}}
    for k, v in data.items():
        if k in allowed and v in allowed[k]:
            config.runtime_overrides[k] = v
        elif k in ("anthropic_model", "openai_model") and isinstance(v, str) and v:
            config.runtime_overrides[k] = v
    return providers.status()


@router.get("/ai-log")
def ai_log(db: Session = Depends(get_db)):
    return [ser(x) for x in db.query(AICallLog).order_by(AICallLog.created_at.desc()).limit(200)]


def _tables_child_first():
    return list(reversed(Base.metadata.sorted_tables))


@router.get("/data/stats")
def stats(db: Session = Depends(get_db)):
    out = {}
    for t in Base.metadata.sorted_tables:
        if "data_origin" in t.c:
            rows = db.execute(text(f"SELECT data_origin, COUNT(*) FROM {t.name} GROUP BY data_origin")).all()
            out[t.name] = {r[0]: r[1] for r in rows}
    return out


@router.post("/demo/delete")
def delete_demo(db: Session = Depends(get_db)):
    """Delete every demo record. Real records are untouched (verified by tests/test_separation.py)."""
    deleted = _delete_origin(db, "demo")
    db.commit()
    return {"deleted": deleted}


def _delete_origin(db: Session, origin: str) -> dict:
    deleted = {}
    # demo uploads on disk
    for sf in db.query(SourceFile).filter_by(data_origin=origin).all():
        if sf.stored_path:
            import os
            if os.path.exists(sf.stored_path):
                os.chmod(sf.stored_path, 0o600)
            shutil.rmtree(os.path.dirname(sf.stored_path), ignore_errors=True)
    db.execute(text("PRAGMA foreign_keys=OFF"))
    for t in _tables_child_first():
        if "data_origin" in t.c:
            n = db.execute(text(f"DELETE FROM {t.name} WHERE data_origin = :o"), {"o": origin}).rowcount
            if n:
                deleted[t.name] = n
    db.execute(text("PRAGMA foreign_keys=ON"))
    indexing.ensure_fts()
    db.execute(text("DELETE FROM chunks_fts WHERE chunk_id NOT IN (SELECT id FROM document_chunks)"))
    return deleted


@router.post("/demo/reset")
def reset_demo(db: Session = Depends(get_db)):
    from ..seed.demo import seed_demo

    deleted = _delete_origin(db, "demo")
    db.commit()
    created = seed_demo(db)
    return {"deleted": deleted, "created": created}


@router.post("/reindex")
def reindex(db: Session = Depends(get_db)):
    return indexing.reindex_all(db)


@router.get("/export")
def export(origin: str = "real", include_files: bool = True, db: Session = Depends(get_db)):
    """ZIP with one JSON file per table (filtered by origin) + original uploaded files."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        manifest = {"exported_at": utcnow().isoformat(), "origin": origin, "tables": {}}
        for t in Base.metadata.sorted_tables:
            if "data_origin" not in t.c:
                continue
            q = f"SELECT * FROM {t.name}" + ("" if origin == "all" else " WHERE data_origin = :o")
            res = db.execute(text(q), {"o": origin})
            cols = list(res.keys())
            rows = [dict(zip(cols, r)) for r in res.all()]
            if t.name == "document_chunks":
                for r in rows:
                    r.pop("embedding", None)
            manifest["tables"][t.name] = len(rows)
            z.writestr(f"tables/{t.name}.json", json.dumps(rows, default=str, ensure_ascii=False, indent=1))
        if include_files:
            q = db.query(SourceFile) if origin == "all" else db.query(SourceFile).filter_by(data_origin=origin)
            for sf in q.all():
                if sf.stored_path:
                    try:
                        z.write(sf.stored_path, f"files/{sf.id}/{sf.filename}")
                    except OSError:
                        pass
        z.writestr("manifest.json", json.dumps(manifest, indent=1))
    buf.seek(0)
    name = f"career-intelligence-export-{origin}-{utcnow().strftime('%Y%m%d-%H%M')}.zip"
    return StreamingResponse(buf, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/backup")
def backup():
    """Consistent SQLite online backup into data/backups/."""
    url = config.settings.database_url
    if not url.startswith("sqlite:///"):
        raise HTTPException(400, "Backup endpoint supports SQLite only; use pg_dump for PostgreSQL")
    src_path = url.replace("sqlite:///", "")
    dest = config.settings.backup_dir / f"career_intelligence-{utcnow().strftime('%Y%m%d-%H%M%S')}.db"
    src = sqlite3.connect(src_path)
    dst = sqlite3.connect(dest)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    return {"backup": str(dest), "size_bytes": dest.stat().st_size}


@router.post("/data/delete-real")
def delete_real(data: dict = Body(...), db: Session = Depends(get_db)):
    """Delete ALL real data. Requires {"confirm": "DELETE MY DATA"}."""
    if data.get("confirm") != "DELETE MY DATA":
        raise HTTPException(400, 'Send {"confirm": "DELETE MY DATA"} to proceed')
    deleted = _delete_origin(db, "real")
    db.commit()
    return {"deleted": deleted}
