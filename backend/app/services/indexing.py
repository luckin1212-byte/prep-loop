"""Chunking, embedding and the FTS5 keyword index.

Three collections (README §15.1):
  interview    – interviews, questions, answers, practice
  experience   – projects, cases, stories, achievements, personal documents
  professional – metrics, frameworks, research, learning material
Vectors are stored on `document_chunks.embedding` (JSON). The schema keeps vectors in a
plain column so a later move to pgvector is a column-type change, not a redesign.
"""
from __future__ import annotations

import json
import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..ai.providers import get_embedder
from ..db import engine, loads
from ..models import (Case, DocumentChunk, Framework, Interview, Metric, Project, Question, ResearchDocument,
                      RESEARCH_FIELDS, CASE_TEXT_FIELDS, AnswerVersion, Story, KeyNumber)

FTS_DDL = "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(chunk_id UNINDEXED, title, body, tokenize='unicode61')"


def ensure_fts():
    with engine.begin() as conn:
        conn.execute(text(FTS_DDL))


def chunk_text(t: str, size: int = 900, overlap: int = 150) -> list[str]:
    t = re.sub(r"[ \t]+", " ", t or "").strip()
    if len(t) <= size:
        return [t] if t else []
    paras = re.split(r"\n\s*\n", t)
    chunks, cur = [], ""
    for p in paras:
        if len(cur) + len(p) + 2 <= size:
            cur = f"{cur}\n\n{p}" if cur else p
            continue
        if cur:
            chunks.append(cur)
        while len(p) > size:
            chunks.append(p[:size])
            p = p[size - overlap:]
        cur = p
    if cur:
        chunks.append(cur)
    return chunks


def _fts_insert(db: Session, chunks: list[DocumentChunk], title: str):
    for c in chunks:
        db.execute(text("INSERT INTO chunks_fts(chunk_id, title, body) VALUES (:i, :t, :b)"), {"i": c.id, "t": title, "b": c.text})


def remove_entity(db: Session, entity_type: str, entity_id: str):
    ids = [r[0] for r in db.query(DocumentChunk.id).filter_by(entity_type=entity_type, entity_id=entity_id).all()]
    if ids:
        db.execute(text(f"DELETE FROM chunks_fts WHERE chunk_id IN ({','.join(':i' + str(n) for n in range(len(ids)))})"),
                   {f"i{n}": v for n, v in enumerate(ids)})
        db.query(DocumentChunk).filter(DocumentChunk.id.in_(ids)).delete(synchronize_session=False)


def index_entity(db: Session, *, entity_type: str, entity_id: str, collection: str, title: str, body: str,
                 meta: dict, data_origin: str, source_file_id: str | None = None, provenance: list[dict] | None = None):
    """(Re)index one entity. `provenance` optionally maps chunks to page/sheet/timestamp."""
    remove_entity(db, entity_type, entity_id)
    pieces = provenance or [{"text": c} for c in chunk_text(body)]
    pieces = [p for p in pieces if p.get("text", "").strip()]
    if not pieces:
        return []
    embedder = get_embedder()
    vecs = embedder.embed([f"{title}\n{p['text']}" for p in pieces])
    meta = {**meta, "title": title}
    rows = []
    for i, (p, v) in enumerate(zip(pieces, vecs)):
        c = DocumentChunk(collection=collection, entity_type=entity_type, entity_id=entity_id, chunk_index=i, text=p["text"],
                          page=p.get("page"), section=p.get("section"), sheet=p.get("sheet"), cell_range=p.get("cell_range"),
                          ts_start=p.get("ts_start"), ts_end=p.get("ts_end"), embedding=json.dumps(v),
                          embedding_model=embedder.name, meta=json.dumps(meta, ensure_ascii=False), data_origin=data_origin,
                          source_file_id=source_file_id)
        db.add(c)
        rows.append(c)
    db.flush()
    _fts_insert(db, rows, title)
    return rows


# ───────────── entity → text renderers ─────────────
def index_case(db: Session, c: Case):
    body = "\n".join(f"{f.replace('_', ' ').title()}: {getattr(c, f)}" for f in CASE_TEXT_FIELDS if getattr(c, f))
    meta = {"company": c.company_name, "category": c.category, "competencies": loads(c.competencies, []),
            "job_functions": loads(c.job_functions, []), "verification": c.verification_status, "industry": c.industry}
    index_entity(db, entity_type="case", entity_id=c.id, collection="experience", title=c.title, body=body, meta=meta,
                 data_origin=c.data_origin)


def index_story(db: Session, s: Story):
    body = "\n".join(f"{k.title()}: {getattr(s, k)}" for k in ["context", "problem", "objective", "my_role", "analysis", "actions", "results"]
                     if getattr(s, k))
    meta = {"competencies": loads(s.competencies, []), "job_functions": loads(s.job_functions, []), "case_id": s.case_id,
            "verification": s.verification_status}
    index_entity(db, entity_type="story", entity_id=s.id, collection="experience", title=s.title, body=body, meta=meta,
                 data_origin=s.data_origin)


def index_project(db: Session, p: Project):
    index_entity(db, entity_type="project", entity_id=p.id, collection="experience", title=p.title,
                 body=f"{p.summary or ''}\nMy role: {p.my_role or ''}", meta={"company": p.company_name, "industry": p.industry},
                 data_origin=p.data_origin)


def index_question(db: Session, q: Question):
    answers = db.query(AnswerVersion).filter_by(question_id=q.id, version_type="original").all()
    body = q.text + "\n" + "\n".join(f"Original answer: {a.text}" for a in answers[:3])
    meta = {"category": q.category, "subcategory": q.subcategory, "job_function": q.job_function,
            "competencies": loads(q.competencies, []), "mastery": q.mastery_status}
    index_entity(db, entity_type="question", entity_id=q.id, collection="interview", title=q.text, body=body, meta=meta,
                 data_origin=q.data_origin)


def index_interview(db: Session, iv: Interview, transcript: str | None, segments: list[dict] | None):
    meta = {"company": iv.company_name, "job_function": iv.job_function, "stage": iv.stage,
            "date": iv.interview_date.isoformat() if iv.interview_date else None}
    prov = None
    if segments:
        prov, buf, start = [], [], None
        for s in segments:
            if start is None:
                start = s.get("start")
            buf.append(f"{s.get('speaker') or s.get('role')}: {s['text']}")
            if sum(len(b) for b in buf) > 800:
                prov.append({"text": "\n".join(buf), "ts_start": start, "ts_end": s.get("end") or s.get("start")})
                buf, start = [], None
        if buf:
            prov.append({"text": "\n".join(buf), "ts_start": start})
    index_entity(db, entity_type="interview", entity_id=iv.id, collection="interview",
                 title=f"{iv.company_name} — {iv.position} ({iv.stage or 'interview'})", body=transcript or iv.notes or "",
                 meta=meta, data_origin=iv.data_origin, provenance=prov)


def index_metric(db: Session, m: Metric):
    body = "\n".join(f"{k}: {v}" for k, v in [("Definition", m.definition), ("Formula", m.formula), ("Meaning", m.business_meaning),
                                               ("When to use", m.when_to_use), ("Misinterpretations", m.misinterpretations)] if v)
    index_entity(db, entity_type="metric", entity_id=m.id, collection="professional",
                 title=f"{m.name}{f' ({m.abbreviation})' if m.abbreviation else ''}", body=body,
                 meta={"category": m.category, "knowledge_type": m.knowledge_type}, data_origin=m.data_origin)


def index_key_number(db: Session, k: KeyNumber):
    index_entity(db, entity_type="key_number", entity_id=k.id, collection="experience", title=k.label,
                 body=f"{k.label}: {k.value} {k.unit or ''} ({k.period or ''}, {k.geography or ''}). Source: {k.source or 'n/a'}",
                 meta={"verification": k.verification_status}, data_origin=k.data_origin)


def index_framework(db: Session, f: Framework):
    steps = loads(f.steps, [])
    body = "\n".join(x for x in [f.definition, f.purpose, f.when_to_use, "Steps: " + "; ".join(steps) if steps else "", f.example] if x)
    index_entity(db, entity_type="framework", entity_id=f.id, collection="professional", title=f.name, body=body,
                 meta={"category": f.category, "usage_type": f.usage_type}, data_origin=f.data_origin)


def index_research(db: Session, r: ResearchDocument):
    body = "\n".join(f"{k.replace('_', ' ').title()}: {getattr(r, k)}" for k in RESEARCH_FIELDS if getattr(r, k))
    index_entity(db, entity_type="research", entity_id=r.id, collection="professional", title=r.title, body=body,
                 meta={"industry_id": r.industry_id, "publication_date": r.publication_date}, data_origin=r.data_origin)


def reindex_all(db: Session) -> dict:
    ensure_fts()
    db.execute(text("DELETE FROM chunks_fts"))
    db.query(DocumentChunk).filter(DocumentChunk.entity_type != "source_file").delete(synchronize_session=False)
    counts = {}
    for model, fn in [(Case, index_case), (Story, index_story), (Project, index_project), (Question, index_question),
                      (Metric, index_metric), (Framework, index_framework), (ResearchDocument, index_research),
                      (KeyNumber, index_key_number)]:
        rows = db.query(model).all()
        for r in rows:
            fn(db, r)
        counts[model.__tablename__] = len(rows)
    from ..models import TranscriptVersion
    for iv in db.query(Interview).all():
        tv = db.get(TranscriptVersion, iv.current_transcript_id) if iv.current_transcript_id else None
        index_interview(db, iv, tv.text if tv else None, loads(tv.segments, None) if tv else None)
    # source files keep their page-level provenance chunks: re-add them to FTS
    for c in db.query(DocumentChunk).filter_by(entity_type="source_file").all():
        _fts_insert(db, [c], loads(c.meta, {}).get("title", ""))
    db.commit()
    return counts
