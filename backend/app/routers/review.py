"""Review by question group: every time a similar question was asked, what I answered, how it scored, and what to fix.

`lang` (zh|en|all) splits Chinese and English interviews: an asked question belongs to a language tab through the
language of the interview it was asked in ("mixed" interviews appear in both); a question that was only prepared
(never asked) belongs to the tab of its own text.
"""
from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db, loads
from ..lang import detect, match
from ..models import (AnswerVersion, Case, ImprovementPattern, Interview, InterviewQuestionInstance, Question, QuestionCluster,
                      Relation, ReviewSchedule)
from ..services import interviews as svc
from ..taxonomy import WEAKNESS_PATTERNS
from .common import origin_filter, ser

router = APIRouter(tags=["review"])

MASTERY_ORDER = ["weak", "needs_improvement", "new", "good", "strong", "mastered"]
PREP_TYPES = ("prep", "manual", "final_preferred")


def _group_key(q: Question) -> str:
    return q.cluster_id or f"q-{q.id}"


def _asked(db: Session, qids: list[str], lang: str | None):
    rows = (db.query(InterviewQuestionInstance, Interview).join(Interview, InterviewQuestionInstance.interview_id == Interview.id)
            .filter(InterviewQuestionInstance.question_id.in_(qids), InterviewQuestionInstance.is_follow_up.is_(False)).all())
    return [(i, iv) for i, iv in rows if match(iv.language, lang)]


def _prep_only(db: Session, qids: list[str]) -> set[str]:
    return {a.question_id for a in db.query(AnswerVersion).filter(AnswerVersion.question_id.in_(qids), AnswerVersion.version_type.in_(PREP_TYPES))}


def _members(db: Session, key: str) -> tuple[list[Question], QuestionCluster | None]:
    if key.startswith("q-"):
        q = db.get(Question, key[2:])
        return ([q] if q else []), None
    cl = db.get(QuestionCluster, key)
    return (db.query(Question).filter_by(cluster_id=key).all() if cl else []), cl


@router.get("/review/groups")
def groups(origin: str | None = None, lang: str | None = None, db: Session = Depends(get_db)):
    main_ids = {r[0] for r in db.query(InterviewQuestionInstance.question_id).filter(InterviewQuestionInstance.is_follow_up.is_(False))}
    prep_ids = {r[0] for r in db.query(AnswerVersion.question_id).filter(AnswerVersion.version_type.in_(("prep",)))}
    by_key: dict[str, list[Question]] = {}
    for q in origin_filter(db.query(Question), Question, origin).all():
        if q.id in main_ids or q.id in prep_ids:
            by_key.setdefault(_group_key(q), []).append(q)
    out = []
    for key, qs in by_key.items():
        qids = [q.id for q in qs]
        insts = _asked(db, qids, lang)
        if not insts:
            # never asked in this language tab: keep only if it is a prepared question written in this language
            if not any(q.id in prep_ids and match(q.language or detect(q.text), lang) for q in qs):
                continue
        dated = sorted([iv.interview_date for _, iv in insts if iv.interview_date])
        inst_ids = [i.id for i, _ in insts]
        scores = [a.overall_score for a in db.query(AnswerVersion).filter(AnswerVersion.instance_id.in_(inst_ids or [""]),
                                                                           AnswerVersion.version_type == "original")
                  .order_by(AnswerVersion.created_at) if a.overall_score is not None]
        cl = db.get(QuestionCluster, key) if not key.startswith("q-") else None
        rep = max(qs, key=lambda q: q.times_asked or 0)
        mastery = min((q.mastery_status or "new" for q in qs), key=lambda m: MASTERY_ORDER.index(m) if m in MASTERY_ORDER else 2)
        out.append({
            "key": key, "name": (cl.name if cl and len(qs) > 1 else rep.text), "category": rep.category, "subcategory": rep.subcategory,
            "variants": len(qs), "times_asked": len(insts), "companies": sorted({iv.company_name for _, iv in insts if iv.company_name}),
            "last_asked": dated[-1].isoformat() if dated else None, "avg_score": round(sum(scores) / len(scores), 2) if scores else None,
            "latest_score": scores[-1] if scores else None, "mastery": mastery, "prepared": any(q.id in prep_ids for q in qs),
            "languages": sorted({iv.language or "en" for _, iv in insts}),
            "data_origin": "demo" if all(q.data_origin == "demo" for q in qs) else "real",
        })
    return sorted(out, key=lambda g: (g["category"] or "", -g["times_asked"], g["name"]))


@router.get("/review/groups/{key}")
def group_detail(key: str, lang: str | None = None, db: Session = Depends(get_db)):
    qs, cl = _members(db, key)
    if not qs:
        raise HTTPException(404, "Group not found")
    qids = [q.id for q in qs]
    asked = []
    for inst, iv in _asked(db, qids, lang):
        answers = db.query(AnswerVersion).filter_by(instance_id=inst.id).all()
        orig = next((a for a in answers if a.version_type == "original"), None)
        improved = next((a for a in answers if a.version_type == "ai_improved"), None)
        notes = [a for a in answers if a.version_type == "external_review"]
        ev = loads(orig.evaluation, {}) if orig else {}
        follow_ups = []
        for fu in db.query(InterviewQuestionInstance).filter_by(parent_instance_id=inst.id).order_by(InterviewQuestionInstance.order_index):
            fa = db.query(AnswerVersion).filter_by(instance_id=fu.id, version_type="original").first()
            follow_ups.append({"question": fu.original_text, "answer": fa.text if fa else None, "score": fa.overall_score if fa else None})
        asked.append({
            "question_id": inst.question_id, "interview_id": iv.id, "company": iv.company_name, "position": iv.position, "stage": iv.stage,
            "language": iv.language, "date": iv.interview_date.isoformat() if iv.interview_date else None, "data_origin": iv.data_origin,
            "original_text": inst.original_text, "interviewer_feedback": inst.interviewer_feedback,
            "answer": orig.text if orig else None, "answer_label": orig.label if orig else None, "answer_id": orig.id if orig else None,
            "score": orig.overall_score if orig else None, "scores": loads(orig.scores, {}) if orig else {},
            "evaluator": orig.evaluator if orig else None,
            "strengths": ev.get("strengths", []), "weaknesses": ev.get("weaknesses", []),
            "improved": improved.text if improved else None,
            "review_notes": [{"label": a.label, "text": a.text} for a in notes],
            "follow_ups": follow_ups,
        })
    asked.sort(key=lambda a: a["date"] or "")

    all_answers = db.query(AnswerVersion).filter(AnswerVersion.question_id.in_(qids)).order_by(AnswerVersion.created_at).all()
    prepared = [{**ser(a), "question_text": next(q.text for q in qs if q.id == a.question_id)}
                for a in all_answers if a.version_type in PREP_TYPES and match(detect(a.text), lang)]
    scored = [a for a in all_answers if a.version_type in ("original", "practice") and a.overall_score is not None]
    best = max(scored, key=lambda a: a.overall_score) if scored else None

    pats = Counter(p.pattern for p in db.query(ImprovementPattern).filter(ImprovementPattern.question_id.in_(qids)))
    weaknesses = [{"pattern": p, "label": WEAKNESS_PATTERNS.get(p, p), "count": n} for p, n in pats.most_common()]
    dims: dict[str, list[float]] = {}
    for a in asked:
        for d, v in (a["scores"] or {}).items():
            dims.setdefault(d, []).append(v)

    case_ids = [r.dst_id for r in db.query(Relation).filter(Relation.src_type == "question", Relation.src_id.in_(qids),
                                                            Relation.dst_type == "case")]
    used_cases = [{"id": c.id, "title": c.title, "company_name": c.company_name} for c in db.query(Case).filter(Case.id.in_(case_ids or [""]))]

    rs = (db.query(ReviewSchedule).filter(ReviewSchedule.item_type == "question", ReviewSchedule.item_id.in_(qids))
          .order_by(ReviewSchedule.next_review).first())
    rep = max(qs, key=lambda q: q.times_asked or 0)
    return {
        "key": key, "name": cl.name if cl and len(qs) > 1 else rep.text, "category": rep.category, "subcategory": rep.subcategory,
        "competencies": sorted({c for q in qs for c in loads(q.competencies, [])}),
        "variants": [{"id": q.id, "text": q.text, "mastery": q.mastery_status} for q in qs],
        "primary_question_id": rep.id,
        "asked": asked,
        "prepared": prepared,
        "best_answer": {**ser(best), "source": "highest_score"} if best else None,
        "recurring_weaknesses": weaknesses,
        "dimension_avgs": {d: round(sum(v) / len(v), 2) for d, v in dims.items()},
        "used_cases": used_cases,
        "related_cases": [] if used_cases else svc.related_cases_for_question(db, rep),
        "next_review": rs.next_review.isoformat() if rs and rs.next_review else None,
        "locked": bool(cl and cl.locked),
    }
