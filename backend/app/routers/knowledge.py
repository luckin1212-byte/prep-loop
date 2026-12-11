"""Experience & Case Library, Metrics, Frameworks, Industry Research — CRUD + detail views."""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import dumps, get_db, loads
from ..models import (Achievement, Case, CaseFramework, CaseMetric, Framework, Industry, KeyNumber, Metric, MetricDefinition,
                      Project, Question, Relation, ResearchDocument, ResearchFact, SourceFile, Story, Company)
from ..services import indexing
from ..services.retrieval import search
from .common import crud_router, ser


def _rel(db: Session, typ: str, id_: str) -> list[dict]:
    out = []
    for r in db.query(Relation).filter((Relation.src_type == typ) & (Relation.src_id == id_) |
                                       (Relation.dst_type == typ) & (Relation.dst_id == id_)).all():
        out.append(ser(r))
    return out


def _case_detail(db: Session, c: Case) -> dict:
    metrics = [ser(m) for m in db.query(Metric).join(CaseMetric, CaseMetric.metric_id == Metric.id).filter(CaseMetric.case_id == c.id)]
    fws = [ser(f) for f in db.query(Framework).join(CaseFramework, CaseFramework.framework_id == Framework.id).filter(CaseFramework.case_id == c.id)]
    q_ids = [r.src_id for r in db.query(Relation).filter_by(dst_type="case", dst_id=c.id, src_type="question")]
    sources = [ser(s, {"extracted_text"}) for s in db.query(SourceFile).filter(SourceFile.id.in_(loads(c.source_file_ids, []) or [""]))]
    achievements = [ser(a) for a in db.query(Achievement).filter_by(case_id=c.id)]
    groups = {}
    for a in achievements:
        if a.get("conflict_group"):
            groups.setdefault(a["conflict_group"], []).append(a)
    return {
        "project": ser(db.get(Project, c.project_id)) if c.project_id else None,
        "stories": [ser(s) for s in db.query(Story).filter_by(case_id=c.id)],
        "achievements": achievements,
        "conflicts": [v for v in groups.values() if len(v) > 1],
        "key_numbers": [ser(k) for k in db.query(KeyNumber).filter_by(case_id=c.id)],
        "metrics": metrics, "frameworks": fws, "sources": sources,
        "related_questions": [ser(q) for q in db.query(Question).filter(Question.id.in_(q_ids or [""]))],
        "linked_questions": _linked_questions(db, q_ids),
    }


def _linked_questions(db: Session, q_ids: list[str]) -> list[dict]:
    """Questions this case was used for, with where each was asked (interview language decides zh/en tab)."""
    from ..lang import detect
    from ..models import AnswerVersion, Interview, InterviewQuestionInstance
    out = []
    for q in db.query(Question).filter(Question.id.in_(q_ids or [""])):
        asked = []
        for inst, iv in (db.query(InterviewQuestionInstance, Interview).join(Interview, InterviewQuestionInstance.interview_id == Interview.id)
                         .filter(InterviewQuestionInstance.question_id == q.id)):
            a = db.query(AnswerVersion).filter_by(instance_id=inst.id, version_type="original").first()
            asked.append({"interview_id": iv.id, "company": iv.company_name, "language": iv.language or "en", "stage": iv.stage,
                          "original_text": inst.original_text, "is_follow_up": inst.is_follow_up, "answer": a.text if a else None})
        langs = sorted({x["language"] for x in asked}) or [q.language or detect(q.text)]
        out.append({"id": q.id, "text": q.text, "languages": langs, "asked": asked})
    return out


def _case_changed(db, c):
    indexing.ensure_fts()
    if not c.code:
        n = db.query(Case).count()
        c.code = f"{'D' if c.data_origin == 'demo' else 'C'}-{n:03d}"
    indexing.index_case(db, c)


def _metric_detail(db: Session, m: Metric) -> dict:
    case_ids = [cm.case_id for cm in db.query(CaseMetric).filter_by(metric_id=m.id)]
    return {"definitions": [ser(d) for d in db.query(MetricDefinition).filter_by(metric_id=m.id)],
            "related_cases": [{"id": c.id, "title": c.title, "verification_status": c.verification_status, "data_origin": c.data_origin}
                              for c in db.query(Case).filter(Case.id.in_(case_ids or [""]))],
            "my_numbers": [ser(k) for k in db.query(KeyNumber).filter_by(metric_id=m.id)]}


def _framework_detail(db: Session, f: Framework) -> dict:
    case_ids = [cf.case_id for cf in db.query(CaseFramework).filter_by(framework_id=f.id)]
    q_hits = search(db, f"{f.name} {f.when_to_use or ''}", entity_types=["question"], origin=f.data_origin, limit=5)
    return {"related_cases": [{"id": c.id, "title": c.title} for c in db.query(Case).filter(Case.id.in_(case_ids or [""]))],
            "related_questions": [{"id": h["entity_id"], "text": h["title"]} for h in q_hits]}


def _research_detail(db: Session, r: ResearchDocument) -> dict:
    return {"facts": [ser(f) for f in db.query(ResearchFact).filter_by(research_document_id=r.id)],
            "industry": ser(db.get(Industry, r.industry_id)) if r.industry_id else None}


def _project_detail(db: Session, p: Project) -> dict:
    return {"cases": [ser(c) for c in db.query(Case).filter_by(project_id=p.id)],
            "stories": [ser(s) for s in db.query(Story).filter_by(project_id=p.id)]}


def _unindex(typ):
    return lambda db, o: indexing.remove_entity(db, typ, o.id)


router = APIRouter()
router.include_router(crud_router(Company, "/companies", search_fields=("name",)), tags=["experience"])
router.include_router(crud_router(Project, "/projects", search_fields=("title", "summary", "company_name"),
                                  on_change=lambda db, p: (indexing.ensure_fts(), indexing.index_project(db, p)),
                                  on_delete=_unindex("project"), extra_detail=_project_detail), tags=["experience"])
router.include_router(crud_router(Case, "/cases", search_fields=("title", "problem", "results", "company_name"),
                                  filters=("category", "project_id", "verification_status"),
                                  on_change=_case_changed, on_delete=_unindex("case"), extra_detail=_case_detail), tags=["experience"])
router.include_router(crud_router(Story, "/stories", search_fields=("title", "angle"), filters=("case_id", "project_id"),
                                  on_change=lambda db, s: (indexing.ensure_fts(), indexing.index_story(db, s)),
                                  on_delete=_unindex("story")), tags=["experience"])
router.include_router(crud_router(Achievement, "/achievements", filters=("case_id", "verification_status")), tags=["experience"])
router.include_router(crud_router(Metric, "/metrics", search_fields=("name", "abbreviation", "definition"),
                                  filters=("category", "knowledge_type"), order_by="name",
                                  on_change=lambda db, m: (indexing.ensure_fts(), indexing.index_metric(db, m)),
                                  on_delete=_unindex("metric"), extra_detail=_metric_detail), tags=["knowledge"])
router.include_router(crud_router(MetricDefinition, "/metric-definitions", filters=("metric_id",)), tags=["knowledge"])
router.include_router(crud_router(KeyNumber, "/key-numbers", search_fields=("label",),
                                  filters=("memo_status", "verification_status", "case_id", "project_id"),
                                  on_change=lambda db, k: (indexing.ensure_fts(), indexing.index_key_number(db, k)),
                                  on_delete=_unindex("key_number")), tags=["knowledge"])
router.include_router(crud_router(Framework, "/frameworks", search_fields=("name", "definition"), filters=("category", "usage_type", "kind"),
                                  order_by="name", on_change=lambda db, f: (indexing.ensure_fts(), indexing.index_framework(db, f)),
                                  on_delete=_unindex("framework"), extra_detail=_framework_detail), tags=["knowledge"])
router.include_router(crud_router(Industry, "/industries", order_by="name"), tags=["research"])
router.include_router(crud_router(ResearchDocument, "/research", search_fields=("title",), filters=("industry_id",),
                                  on_change=lambda db, r: (indexing.ensure_fts(), indexing.index_research(db, r)),
                                  on_delete=_unindex("research"), extra_detail=_research_detail), tags=["research"])
router.include_router(crud_router(ResearchFact, "/research-facts", filters=("research_document_id", "industry_id", "status")), tags=["research"])


@router.post("/cases/{case_id}/links", tags=["experience"])
def link_case(case_id: str, data: dict = Body(...), db: Session = Depends(get_db)):
    """Attach metrics/frameworks to a case: {"metric_ids": [...], "framework_ids": [...]}"""
    c = db.get(Case, case_id)
    if not c:
        raise HTTPException(404)
    for mid in data.get("metric_ids", []):
        if not db.query(CaseMetric).filter_by(case_id=c.id, metric_id=mid).first():
            db.add(CaseMetric(case_id=c.id, metric_id=mid, data_origin=c.data_origin))
            db.add(Relation(src_type="case", src_id=c.id, rel="uses_metric", dst_type="metric", dst_id=mid, data_origin=c.data_origin))
    for fid in data.get("framework_ids", []):
        if not db.query(CaseFramework).filter_by(case_id=c.id, framework_id=fid).first():
            db.add(CaseFramework(case_id=c.id, framework_id=fid, data_origin=c.data_origin))
            db.add(Relation(src_type="case", src_id=c.id, rel="uses_framework", dst_type="framework", dst_id=fid, data_origin=c.data_origin))
    db.commit()
    return {"ok": True}


@router.post("/cases/retrieve", tags=["experience"])
def retrieve_cases(data: dict = Body(...), db: Session = Depends(get_db)):
    """Case retrieval by natural-language query + optional competency/function/category filters (README §6.4)."""
    filters = {k: data.get(k) for k in ("competencies", "job_functions", "category", "company") if data.get(k)}
    hits = search(db, data.get("query", ""), collections=["experience"], entity_types=["case", "story"], filters=filters,
                  origin=data.get("origin"), limit=data.get("limit", 8))
    return hits


@router.post("/key-numbers/{kid}/memorized", tags=["knowledge"])
def toggle_memorized(kid: str, data: dict = Body(default={}), db: Session = Depends(get_db)):
    k = db.get(KeyNumber, kid)
    if not k:
        raise HTTPException(404)
    k.memorized = bool(data.get("memorized", not k.memorized))
    db.commit()
    return ser(k)
