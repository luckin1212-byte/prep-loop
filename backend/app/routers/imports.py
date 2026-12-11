"""Knowledge Import: upload, ingestion jobs, extraction review/approval (README §14)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..db import dumps, get_db, loads
from ..models import (Achievement, Case, DocumentChunk, ExtractionCandidate, Framework, IngestionJob, KeyNumber, Question,
                      ResearchFact, SourceFile, CaseMetric, CaseFramework, Relation)
from ..services import indexing, ingestion
from ..taxonomy import IMPORT_CATEGORIES
from .common import apply, origin_filter, ser

router = APIRouter(tags=["import"])


@router.get("/import/categories")
def categories():
    return IMPORT_CATEGORIES


@router.post("/import/upload")
async def upload(files: list[UploadFile] = File(...), category: str = Form("Project Experiences"), company: str | None = Form(None),
                 project: str | None = Form(None), data_origin: str = Form("real"), db: Session = Depends(get_db)):
    out = []
    for f in files:
        content = await f.read()
        try:
            sf = ingestion.store_upload(db, f.filename, content, category=category, data_origin=data_origin, mime=f.content_type,
                                        company=company, project=project)
        except ValueError as e:
            out.append({"filename": f.filename, "error": str(e)})
            continue
        job = ingestion.start_job(db, "extract", ingestion.run_extraction_job, sf.id, source_file_id=sf.id, data_origin=data_origin)
        out.append({"source_file": ser(sf, {"extracted_text"}), "job": ser(job),
                    "duplicate_of": sf.duplicate_of})
    return out


@router.get("/import/files")
def list_files(origin: str | None = None, category: str | None = None, db: Session = Depends(get_db)):
    q = origin_filter(db.query(SourceFile), SourceFile, origin)
    if category:
        q = q.filter(SourceFile.category == category)
    out = []
    for sf in q.order_by(SourceFile.created_at.desc()).all():
        d = ser(sf, {"extracted_text"})
        d["pending"] = db.query(ExtractionCandidate).filter_by(source_file_id=sf.id, status="pending").count()
        d["chunks"] = db.query(DocumentChunk).filter_by(source_file_id=sf.id).count()
        out.append(d)
    return out


@router.get("/import/files/{fid}")
def file_detail(fid: str, db: Session = Depends(get_db)):
    sf = db.get(SourceFile, fid)
    if not sf:
        raise HTTPException(404)
    d = ser(sf)
    d["chunks"] = [ser(c, {"embedding"}) for c in db.query(DocumentChunk).filter_by(source_file_id=fid).order_by(DocumentChunk.chunk_index)]
    d["candidates"] = [ser(c) for c in db.query(ExtractionCandidate).filter_by(source_file_id=fid)]
    d["jobs"] = [ser(j) for j in db.query(IngestionJob).filter_by(source_file_id=fid)]
    return d


@router.get("/import/files/{fid}/original")
def original(fid: str, db: Session = Depends(get_db)):
    sf = db.get(SourceFile, fid)
    if not sf or not sf.stored_path:
        raise HTTPException(404)
    return FileResponse(sf.stored_path, filename=sf.filename)


@router.patch("/import/files/{fid}")
def update_file(fid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    """Edit metadata only (category, company, project, date, title). The original file is never modified."""
    sf = db.get(SourceFile, fid)
    if not sf:
        raise HTTPException(404)
    for k in ("category", "company", "project", "doc_date", "title"):
        if k in data:
            setattr(sf, k, data[k])
    db.commit()
    return ser(sf, {"extracted_text"})


@router.delete("/import/files/{fid}")
def delete_file(fid: str, db: Session = Depends(get_db)):
    sf = db.get(SourceFile, fid)
    if not sf:
        raise HTTPException(404)
    indexing.remove_entity(db, "source_file", sf.id)
    import os, shutil
    if sf.stored_path and os.path.exists(sf.stored_path):
        os.chmod(sf.stored_path, 0o600)
        shutil.rmtree(os.path.dirname(sf.stored_path), ignore_errors=True)
    db.delete(sf)
    db.commit()
    return {"deleted": fid}


@router.post("/import/files/{fid}/reprocess")
def reprocess(fid: str, db: Session = Depends(get_db)):
    sf = db.get(SourceFile, fid)
    if not sf:
        raise HTTPException(404)
    db.query(ExtractionCandidate).filter_by(source_file_id=fid, status="pending").delete()
    db.commit()
    job = ingestion.start_job(db, "extract", ingestion.run_extraction_job, sf.id, source_file_id=sf.id, data_origin=sf.data_origin)
    return ser(job)


@router.get("/jobs")
def jobs(status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(IngestionJob)
    if status:
        q = q.filter(IngestionJob.status == status)
    return [ser(j) for j in q.order_by(IngestionJob.created_at.desc()).limit(100)]


@router.get("/jobs/{jid}")
def job(jid: str, db: Session = Depends(get_db)):
    j = db.get(IngestionJob, jid)
    if not j:
        raise HTTPException(404)
    return ser(j)


# ───────────────────────────── review ─────────────────────────────
@router.get("/import/candidates")
def candidates(status: str = "pending", item_type: str | None = None, origin: str | None = None, db: Session = Depends(get_db)):
    q = origin_filter(db.query(ExtractionCandidate).filter(ExtractionCandidate.status == status), ExtractionCandidate, origin)
    if item_type:
        q = q.filter(ExtractionCandidate.item_type == item_type)
    out = []
    for c in q.order_by(ExtractionCandidate.confidence.desc()).limit(500):
        d = ser(c)
        sf = db.get(SourceFile, c.source_file_id)
        d["source_filename"] = sf.filename if sf else None
        out.append(d)
    return out


@router.patch("/import/candidates/{cid}")
def edit_candidate(cid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    c = db.get(ExtractionCandidate, cid)
    if not c:
        raise HTTPException(404)
    apply(c, data, readonly={"id", "source_file_id", "data_origin", "created_at", "updated_at"})
    db.commit()
    return ser(c)


@router.post("/import/candidates/{cid}/reject")
def reject(cid: str, db: Session = Depends(get_db)):
    c = db.get(ExtractionCandidate, cid)
    if not c:
        raise HTTPException(404)
    c.status = "rejected"
    db.commit()
    return ser(c)


@router.post("/import/candidates/merge")
def merge_candidates(data: dict = Body(...), db: Session = Depends(get_db)):
    """Merge duplicates: keep `keep_id`, mark others merged (their payloads appended under `merged_from`)."""
    keep = db.get(ExtractionCandidate, data["keep_id"])
    if not keep:
        raise HTTPException(404)
    p = loads(keep.payload, {})
    p.setdefault("merged_from", [])
    for oid in data.get("merge_ids", []):
        o = db.get(ExtractionCandidate, oid)
        if o and o.id != keep.id:
            p["merged_from"].append({"id": o.id, "title": o.title, "payload": loads(o.payload, {})})
            o.status = "merged"
    keep.payload = dumps(p)
    db.commit()
    return ser(keep)


@router.post("/import/candidates/{cid}/approve")
def approve(cid: str, data: dict = Body(default={}), db: Session = Depends(get_db)):
    """Approve a candidate → create the real knowledge-base record with provenance.
    Body may override payload fields and set `verification_status`, `case_id`, `ownership_type`…"""
    c = db.get(ExtractionCandidate, cid)
    if not c:
        raise HTTPException(404)
    p = {**loads(c.payload, {}), **data.get("payload", {})}
    sf = db.get(SourceFile, c.source_file_id)
    prov = {**loads(c.provenance, {}), "source_file_id": c.source_file_id, "filename": sf.filename if sf else None,
            "candidate_id": c.id, "extractor": c.extractor, "confidence": c.confidence}
    origin = c.data_origin
    verification = data.get("verification_status", "verified")
    indexing.ensure_fts()
    if c.item_type == "case":
        case = Case(title=p.get("title") or c.title, company_name=p.get("company_name") or (sf.company if sf else None),
                    category=data.get("category") or p.get("category"), data_origin=origin, verification_status=verification,
                    source_file_ids=dumps([c.source_file_id]), competencies=dumps(p.get("competencies", [])),
                    job_functions=dumps(p.get("job_functions", [])), project_id=data.get("project_id"))
        for f in ["business_context", "problem", "objective", "kpis", "my_role", "ownership", "ownership_type", "research", "hypothesis",
                  "strategy", "alternatives", "execution", "challenges", "decisions", "results", "lessons"]:
            if p.get(f):
                setattr(case, f, p[f] if isinstance(p[f], str) else dumps(p[f]))
        db.add(case)
        db.flush()
        case.code = f"C-{db.query(Case).count():03d}"
        indexing.index_case(db, case)
        etype, eid = "case", case.id
    elif c.item_type == "number":
        k = KeyNumber(label=p.get("label") or c.title, value=p.get("value") or "?", unit=p.get("unit"), period=p.get("period"),
                      geography=p.get("geography"), case_id=data.get("case_id"), project_id=data.get("project_id"),
                      source=f"{prov['filename']} {_prov_str(prov)}", source_file_id=c.source_file_id, verification_status=verification,
                      memo_status=data.get("memo_status", "must_memorize" if verification == "verified" else "requires_verification"),
                      data_origin=origin)
        db.add(k)
        db.flush()
        if data.get("case_id"):
            db.add(Achievement(case_id=data["case_id"], statement=k.label, value=k.value, unit=k.unit, period=k.period,
                               contribution_type=p.get("contribution_type") or data.get("contribution_type"),
                               initiative_status=p.get("initiative_status") or data.get("initiative_status"),
                               verification_status=verification, source_file_id=c.source_file_id, source_ref=dumps(prov), data_origin=origin))
        indexing.index_key_number(db, k)
        etype, eid = "key_number", k.id
    elif c.item_type == "metric":
        etype, eid = "metric", p.get("metric_id")
        if data.get("case_id") and eid:
            db.add(CaseMetric(case_id=data["case_id"], metric_id=eid, note=p.get("context", "")[:300], data_origin=origin))
            db.add(Relation(src_type="case", src_id=data["case_id"], rel="uses_metric", dst_type="metric", dst_id=eid, data_origin=origin))
    elif c.item_type == "framework":
        etype, eid = "framework", p.get("framework_id")
        fw = db.get(Framework, eid) if eid else None
        if data.get("case_id") and eid:
            db.add(CaseFramework(case_id=data["case_id"], framework_id=eid, data_origin=origin))
            db.add(Relation(src_type="case", src_id=data["case_id"], rel="uses_framework", dst_type="framework", dst_id=eid, data_origin=origin))
            if fw and fw.data_origin == origin and data.get("personally_used"):
                fw.usage_type = "personally_used"
        elif fw and fw.usage_type == "ai_general":
            fw.usage_type = "learning_material"
    elif c.item_type == "question":
        from ..ai import tasks
        cls = tasks.classify_question(p.get("question") or c.title)
        q = Question(text=cls["normalized"], category=cls["category"], subcategory=cls["subcategory"], question_type=cls["question_type"],
                     job_function=cls["job_function"], competencies=dumps(cls["competencies"]), data_origin=origin)
        db.add(q)
        db.flush()
        indexing.index_question(db, q)
        etype, eid = "question", q.id
    elif c.item_type == "research_fact":
        f = ResearchFact(statement=p.get("statement") or c.title, value=p.get("value"), status=data.get("status", "hypothesis"),
                         source=prov["filename"], publication_date=p.get("publication_date"), data_origin=origin,
                         industry_id=data.get("industry_id"), research_document_id=data.get("research_document_id"))
        db.add(f)
        db.flush()
        etype, eid = "research_fact", f.id
    else:
        raise HTTPException(400, f"Unknown item type {c.item_type}")
    c.status = "approved"
    c.approved_entity_type, c.approved_entity_id = etype, eid
    if sf and not db.query(ExtractionCandidate).filter_by(source_file_id=sf.id, status="pending").count():
        sf.status = "approved"
    db.commit()
    return {"candidate": ser(c), "entity_type": etype, "entity_id": eid}


def _prov_str(p: dict) -> str:
    parts = []
    if p.get("page"):
        parts.append(f"p.{p['page']}")
    if p.get("section"):
        parts.append(f"§{p['section']}")
    if p.get("sheet"):
        parts.append(f"sheet {p['sheet']} {p.get('cell_range') or ''}")
    if p.get("ts_start") is not None:
        parts.append(f"@{p['ts_start']}s")
    return "(" + ", ".join(parts) + ")" if parts else ""


@router.get("/import/integrations")
def integrations():
    return [
        {"id": "google_drive", "name": "Google Drive / Docs", "status": "not_configured",
         "note": "Planned: official Drive API with explicit OAuth (drive.readonly scope only). Until then, export files and upload them here."},
        {"id": "apple_notes", "name": "Apple Notes", "status": "manual",
         "note": "Export notes (File → Export as PDF, or a Shortcuts 'Get Notes → Save File' flow) and upload the files."},
    ]
