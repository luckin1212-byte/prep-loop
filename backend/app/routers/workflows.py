"""Search & graph, JD/preparation, Practice Studio, analytics."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.orm import Session

from ..ai import tasks
from ..db import dumps, get_db, loads, utcnow
from ..models import (Case, Framework, JobDescription, JobRequirement, Metric, PracticeSession, PreparationItem, PreparationPack,
                      Question, Relation, RequirementCaseMatch, ReviewSchedule, Story, KeyNumber, Project, ResearchDocument, Interview)
from ..services import analytics, ingestion, practice, prep
from ..services.retrieval import search
from ..taxonomy import COMPETENCIES, PRACTICE_MODES
from .common import origin_filter, ser

router = APIRouter()


# ───────────────────────────── search & knowledge graph ─────────────────────────────
@router.get("/search", tags=["search"])
def global_search(q: str, origin: str | None = None, collection: str | None = None, entity_type: str | None = None,
                  company: str | None = None, competency: str | None = None, limit: int = 20, db: Session = Depends(get_db)):
    filters = {}
    if company:
        filters["company"] = company
    if competency:
        filters["competencies"] = competency
    return search(db, q, collections=[collection] if collection else None, entity_types=[entity_type] if entity_type else None,
                  filters=filters, origin=origin, limit=limit)


@router.post("/ask", tags=["search"])
def ask(data: dict = Body(...), db: Session = Depends(get_db)):
    """Natural-language question over all collections with evidence-labelled answer (README §10.2, §15.3)."""
    q = data["query"]
    hits = search(db, q, origin=data.get("origin"), limit=12)
    ans = tasks.grounded_answer(q, hits)
    return {**ans, "sources": hits}


ENTITY_MODELS = {"case": (Case, "title"), "story": (Story, "title"), "question": (Question, "text"), "metric": (Metric, "name"),
                 "framework": (Framework, "name"), "key_number": (KeyNumber, "label"), "project": (Project, "title"),
                 "research": (ResearchDocument, "title"), "interview": (Interview, "company_name")}


@router.get("/graph", tags=["search"])
def graph(origin: str | None = None, db: Session = Depends(get_db)):
    """Nodes + edges for the knowledge graph: explicit relations plus derived competency edges."""
    nodes, edges = {}, []

    def node(t, i):
        key = f"{t}:{i}"
        if key not in nodes:
            if t == "competency":
                nodes[key] = {"id": key, "type": t, "label": i}
            else:
                m, f = ENTITY_MODELS.get(t, (None, None))
                o = db.get(m, i) if m else None
                if not o:
                    return None
                nodes[key] = {"id": key, "type": t, "label": getattr(o, f), "origin": o.data_origin}
        return key

    for r in origin_filter(db.query(Relation), Relation, origin).all():
        a, b = node(r.src_type, r.src_id), node(r.dst_type, r.dst_id)
        if a and b:
            edges.append({"source": a, "target": b, "rel": r.rel})
    for c in origin_filter(db.query(Case), Case, origin).all():
        a = node("case", c.id)
        for comp in loads(c.competencies, []):
            edges.append({"source": a, "target": node("competency", comp), "rel": "demonstrates"})
        if c.project_id:
            p = node("project", c.project_id)
            if p:
                edges.append({"source": p, "target": a, "rel": "contains_case"})
    for s in origin_filter(db.query(Story), Story, origin).all():
        a = node("story", s.id)
        if s.case_id and node("case", s.case_id):
            edges.append({"source": f"case:{s.case_id}", "target": a, "rel": "contains_story"})
        for comp in loads(s.competencies, []):
            edges.append({"source": a, "target": node("competency", comp), "rel": "demonstrates"})
    for q in origin_filter(db.query(Question), Question, origin).all():
        a = node("question", q.id)
        for comp in loads(q.competencies, []):
            edges.append({"source": node("competency", comp), "target": a, "rel": "tested_by"})
    # coverage: competencies with few supporting cases
    support = {}
    for e in edges:
        if e["rel"] == "demonstrates":
            support[e["target"]] = support.get(e["target"], 0) + 1
    gaps = [{"competency": c, "supporting_records": support.get(f"competency:{c}", 0)} for c in COMPETENCIES
            if support.get(f"competency:{c}", 0) < 2]
    return {"nodes": list(nodes.values()), "edges": edges, "coverage_gaps": gaps}


# ───────────────────────────── JD & preparation ─────────────────────────────
@router.get("/jds", tags=["prep"])
def list_jds(origin: str | None = None, db: Session = Depends(get_db)):
    out = []
    for j in origin_filter(db.query(JobDescription), JobDescription, origin).order_by(JobDescription.created_at.desc()):
        d = ser(j, {"raw_text"})
        d["packs"] = [{"id": p.id, "title": p.title, "created_at": p.created_at.isoformat()}
                      for p in db.query(PreparationPack).filter_by(jd_id=j.id).order_by(PreparationPack.created_at.desc())]
        out.append(d)
    return out


@router.post("/jds", tags=["prep"])
async def create_jd(company: str = Form(""), position: str = Form(""), raw_text: str = Form(""), interview_date: str = Form(""),
                    job_function: str = Form(""), data_origin: str = Form("real"), file: UploadFile | None = File(None),
                    db: Session = Depends(get_db)):
    sfid = None
    if file is not None and file.filename:
        content = await file.read()
        try:
            sf = ingestion.store_upload(db, file.filename, content, category="Personal Profile", data_origin=data_origin,
                                        mime=file.content_type, company=company, title=f"JD — {company} {position}")
        except ValueError as e:
            raise HTTPException(400, str(e))
        pieces, _ = ingestion.extract_pieces(__import__("pathlib").Path(sf.stored_path))
        raw_text = (raw_text + "\n" + "\n".join(p["text"] for p in pieces)).strip()
        sf.status = "extracted"
        sfid = sf.id
    if not raw_text.strip():
        raise HTTPException(400, "Paste a job description or upload a PDF/DOCX")
    jd = JobDescription(company=company or None, position=position or None, raw_text=raw_text, job_function=job_function or None,
                        interview_date=date.fromisoformat(interview_date) if interview_date else None, source_file_id=sfid,
                        data_origin=data_origin)
    db.add(jd)
    db.commit()
    prep.analyze_jd(db, jd)
    return ser(jd)


@router.get("/jds/{jid}", tags=["prep"])
def jd_detail(jid: str, db: Session = Depends(get_db)):
    jd = db.get(JobDescription, jid)
    if not jd:
        raise HTTPException(404)
    d = ser(jd)
    reqs = db.query(JobRequirement).filter_by(jd_id=jid).all()
    d["requirements"] = []
    for r in reqs:
        ms = db.query(RequirementCaseMatch).filter_by(requirement_id=r.id).order_by(RequirementCaseMatch.score.desc()).all()
        d["requirements"].append({**ser(r), "matches": [{**ser(m), "case_title": (db.get(Case, m.case_id).title if m.case_id and db.get(Case, m.case_id) else None),
                                                          "story_title": (db.get(Story, m.story_id).title if m.story_id and db.get(Story, m.story_id) else None)}
                                                         for m in ms]})
    d["packs"] = [ser(p) for p in db.query(PreparationPack).filter_by(jd_id=jid).order_by(PreparationPack.created_at.desc())]
    return d


@router.delete("/jds/{jid}", tags=["prep"])
def delete_jd(jid: str, db: Session = Depends(get_db)):
    jd = db.get(JobDescription, jid)
    if not jd:
        raise HTTPException(404)
    db.delete(jd)
    db.commit()
    return {"deleted": jid}


@router.post("/jds/{jid}/match", tags=["prep"])
def match(jid: str, db: Session = Depends(get_db)):
    jd = db.get(JobDescription, jid)
    if not jd:
        raise HTTPException(404)
    return prep.match_requirements(db, jd)


@router.post("/jds/{jid}/pack", tags=["prep"])
def make_pack(jid: str, db: Session = Depends(get_db)):
    jd = db.get(JobDescription, jid)
    if not jd:
        raise HTTPException(404)
    pack = prep.build_pack(db, jd)
    return pack_detail(pack.id, db)


@router.get("/packs/{pid}", tags=["prep"])
def pack_detail(pid: str, db: Session = Depends(get_db)):
    p = db.get(PreparationPack, pid)
    if not p:
        raise HTTPException(404)
    d = ser(p)
    d["items"] = [ser(i) for i in db.query(PreparationItem).filter_by(pack_id=pid).order_by(PreparationItem.order_index)]
    d["jd"] = ser(db.get(JobDescription, p.jd_id), {"raw_text"})
    return d


@router.patch("/pack-items/{iid}", tags=["prep"])
def toggle_item(iid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    it = db.get(PreparationItem, iid)
    if not it:
        raise HTTPException(404)
    it.done = bool(data.get("done"))
    db.commit()
    return ser(it)


@router.get("/packs/{pid}/export.md", tags=["prep"], response_class=PlainTextResponse)
def export_md(pid: str, db: Session = Depends(get_db)):
    p = db.get(PreparationPack, pid)
    if not p:
        raise HTTPException(404)
    return PlainTextResponse(p.markdown, headers={"Content-Disposition": f'attachment; filename="prep-pack-{pid[:8]}.md"'})


@router.get("/packs/{pid}/export.pdf", tags=["prep"])
def export_pdf(pid: str, db: Session = Depends(get_db)):
    p = db.get(PreparationPack, pid)
    if not p:
        raise HTTPException(404)
    return Response(_md_to_pdf(p.markdown), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="prep-pack-{pid[:8]}.pdf"'})


def _md_to_pdf(md: str) -> bytes:
    """Minimal dependency-free PDF writer (Helvetica, auto-wrapped, multi-page)."""
    import re
    import textwrap

    lines = []
    for raw in md.splitlines():
        s = re.sub(r"[*_`]", "", raw)
        size = 15 if s.startswith("# ") else 12 if s.startswith("## ") else 9.5
        s = s.lstrip("# ").replace("|", " | ")
        s = s.encode("latin-1", "replace").decode("latin-1")
        for w in (textwrap.wrap(s, 100 if size < 10 else 70) or [""]):
            lines.append((size, w))
    pages, cur, y = [], [], 800
    for size, t in lines:
        if y < 50:
            pages.append(cur); cur, y = [], 800
        cur.append((size, y, t)); y -= size + 4
    pages.append(cur)
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for pg in pages:
        stream = "BT\n" + "\n".join(f"/F1 {s} Tf 1 0 0 1 50 {y} Tm ({t.replace(chr(92), chr(92)*2).replace('(', chr(92)+'(').replace(')', chr(92)+')')}) Tj"
                                    for s, y, t in pg) + "\nET"
        objs.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


# ───────────────────────────── practice ─────────────────────────────
@router.get("/practice/modes", tags=["practice"])
def modes():
    return PRACTICE_MODES


@router.post("/practice/sessions", tags=["practice"])
def start(data: dict = Body(...), db: Session = Depends(get_db)):
    try:
        s = practice.start_session(db, mode=data["mode"], socratic=data.get("socratic", True), origin=data.get("origin", "demo"),
                                   question_id=data.get("question_id"), case_id=data.get("case_id"), jd_id=data.get("jd_id"),
                                   metric_id=data.get("metric_id"), framework_id=data.get("framework_id"), perspective=data.get("perspective"))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return practice.serialize(db, s)


@router.get("/practice/sessions", tags=["practice"])
def sessions(origin: str | None = None, db: Session = Depends(get_db)):
    return [{**ser(s, {"turns", "config"}), "attempts": len(practice.serialize(db, s)["attempts"])}
            for s in origin_filter(db.query(PracticeSession), PracticeSession, origin).order_by(PracticeSession.created_at.desc()).limit(100)]


@router.get("/practice/sessions/{sid}", tags=["practice"])
def session(sid: str, db: Session = Depends(get_db)):
    s = db.get(PracticeSession, sid)
    if not s:
        raise HTTPException(404)
    return practice.serialize(db, s)


@router.post("/practice/sessions/{sid}/turn", tags=["practice"])
def turn(sid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    s = db.get(PracticeSession, sid)
    if not s:
        raise HTTPException(404)
    return practice.take_turn(db, s, data.get("content", ""), data.get("action", "answer"))


@router.get("/practice/review-queue", tags=["practice"])
def review_queue(origin: str | None = None, db: Session = Depends(get_db)):
    out = []
    for r in origin_filter(db.query(ReviewSchedule), ReviewSchedule, origin).order_by(ReviewSchedule.next_review).limit(50):
        m, f = ENTITY_MODELS.get(r.item_type if r.item_type != "metric" else "metric", (None, None))
        o = db.get(m, r.item_id) if m else None
        out.append({**ser(r), "title": getattr(o, f) if o else r.item_id,
                    "due": bool(r.next_review and r.next_review.replace(tzinfo=None) <= utcnow().replace(tzinfo=None))})
    return out


# ───────────────────────────── analytics ─────────────────────────────
@router.get("/dashboard", tags=["analytics"])
def dashboard(origin: str | None = None, db: Session = Depends(get_db)):
    return analytics.dashboard(db, origin)


@router.get("/progress", tags=["analytics"])
def progress(origin: str | None = None, db: Session = Depends(get_db)):
    return analytics.progress(db, origin)
