"""Hybrid retrieval: FTS5 keyword (BM25) + vector cosine + metadata filters + rerank.

Final score = 0.45·keyword + 0.40·vector + 0.15·rerank-bonus, where the rerank bonus
rewards title matches, verified evidence and personal (non-general) records.
"""
from __future__ import annotations

import json
import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..ai.providers import cosine, get_embedder, tokenize
from ..db import loads
from ..models import DocumentChunk
from ..taxonomy import COMPETENCIES, JOB_FUNCTIONS

EVIDENCE_LABELS = {
    "case": "Verified Personal Experience", "story": "Verified Personal Experience", "project": "Verified Personal Experience",
    "key_number": "Verified Personal Experience", "interview": "Historical Interview Record", "question": "Historical Interview Record",
    "metric": "General Professional Knowledge", "framework": "General Professional Knowledge", "research": "External Research",
    "source_file": "Unverified Information",
}


def evidence_label(entity_type: str, meta: dict) -> str:
    label = EVIDENCE_LABELS.get(entity_type, "Unverified Information")
    if label == "Verified Personal Experience" and meta.get("verification") not in ("verified",):
        return "Unverified Information" if meta.get("verification") == "requires_verification" else "Personal Experience (not yet verified)"
    if entity_type == "metric" and meta.get("knowledge_type") == "personal":
        return "Verified Personal Experience"
    if entity_type == "framework" and meta.get("usage_type") == "personally_used":
        return "Verified Personal Experience"
    return label


def _fts_query(q: str) -> str:
    toks = [t for t in tokenize(q) if re.match(r"^[a-z0-9]+$", t)]
    return " OR ".join(f'"{t}"*' for t in toks[:16])


def _meta_ok(meta: dict, filters: dict) -> bool:
    for k, v in (filters or {}).items():
        if v in (None, "", []):
            continue
        mv = meta.get(k)
        if isinstance(mv, list):
            if v not in mv:
                return False
        elif str(mv or "").lower() != str(v).lower():
            return False
    return True


def search(db: Session, query: str, *, collections: list[str] | None = None, entity_types: list[str] | None = None,
           filters: dict | None = None, origin: str | None = None, limit: int = 10) -> list[dict]:
    if not query.strip():
        return []
    base = db.query(DocumentChunk)
    if collections:
        base = base.filter(DocumentChunk.collection.in_(collections))
    if entity_types:
        base = base.filter(DocumentChunk.entity_type.in_(entity_types))
    if origin in ("demo", "real"):
        base = base.filter(DocumentChunk.data_origin == origin)

    # 1) keyword (BM25)
    kw: dict[str, float] = {}
    fq = _fts_query(query)
    if fq:
        try:
            rows = db.execute(text("SELECT chunk_id, bm25(chunks_fts, 2.0, 1.0) AS s FROM chunks_fts WHERE chunks_fts MATCH :q "
                                   "ORDER BY s LIMIT 300"), {"q": fq}).all()
            if rows:
                best = min(r[1] for r in rows)
                worst = max(r[1] for r in rows)
                span = (worst - best) or 1.0
                kw = {r[0]: 1 - (r[1] - best) / span * 0.8 for r in rows}  # bm25: lower is better
        except Exception:  # noqa: BLE001 - malformed FTS query; vector search still works
            kw = {}

    # 2) vector
    qv = get_embedder().embed([query])[0]
    chunks = base.all()
    q_toks = set(tokenize(query))
    qlow = query.lower()
    q_comps = {c for c in COMPETENCIES if c.lower() in qlow or c.lower().split()[0] in qlow and len(c.split()) > 1 and c.lower().split()[1] in qlow}
    q_funcs = {f for f in JOB_FUNCTIONS if f.lower() in qlow or {"growth pm": "Growth", " pm": "Product Management", "product manager": "Product Management"}.get(next((k for k in ("growth pm", " pm", "product manager") if k in qlow), ""), None) == f}
    by_entity: dict[tuple[str, str], dict] = {}
    for c in chunks:
        meta = loads(c.meta, {})
        if not _meta_ok(meta, filters or {}):
            continue
        vec = cosine(qv, json.loads(c.embedding)) if c.embedding else 0.0
        k = kw.get(c.id, 0.0)
        if vec < 0.05 and k == 0:
            continue
        title = meta.get("title", "")
        title_hit = len(q_toks & set(tokenize(title))) / max(1, len(q_toks))
        bonus = 0.5 * title_hit + (0.3 if meta.get("verification") == "verified" else 0) + (
            0.2 if c.collection == "experience" else 0)
        comp_hits = q_comps & set(meta.get("competencies") or [])
        func_hits = q_funcs & set((meta.get("job_functions") or []) + [meta.get("job_function") or "", meta.get("category") or ""])
        score = 0.45 * k + 0.40 * max(0.0, vec) + 0.15 * bonus + 0.25 * len(comp_hits) + 0.15 * len(func_hits)
        key = (c.entity_type, c.entity_id or c.source_file_id)
        cur = by_entity.get(key)
        if not cur or score > cur["score"]:
            matched = sorted(q_toks & set(tokenize(c.text)))[:6]
            by_entity[key] = {
                "entity_type": c.entity_type, "entity_id": c.entity_id or c.source_file_id, "chunk_id": c.id,
                "collection": c.collection, "title": title, "snippet": c.text[:600], "score": round(score, 4),
                "keyword_score": round(k, 3), "vector_score": round(vec, 3), "data_origin": c.data_origin, "meta": meta,
                "evidence_label": evidence_label(c.entity_type, meta),
                "provenance": {"source_file_id": c.source_file_id, "page": c.page, "section": c.section, "sheet": c.sheet,
                               "cell_range": c.cell_range, "ts_start": c.ts_start},
                "why": (f"Demonstrates {', '.join(sorted(comp_hits))}; " if comp_hits else "") + (
                    f"Relevant to {', '.join(sorted(func_hits))}; " if func_hits else "") +
                       (f"Matches: {', '.join(matched)}" if matched else "Semantic similarity") + (
                    f"; competencies: {', '.join(meta.get('competencies', [])[:3])}" if meta.get("competencies") else ""),
            }
    hits = sorted(by_entity.values(), key=lambda h: h["score"], reverse=True)
    return hits[:limit]
