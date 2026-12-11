"""Dashboard and Progress Analytics. Every insight is computed from stored rows and carries
the data origin it was computed from (README §3.2)."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import loads, utcnow
from ..models import (AnswerVersion, Case, DocumentChunk, ExtractionCandidate, ImprovementPattern, Interview,
                      KeyNumber, KnowledgeRecallAttempt, LearningProgress, PracticeAttempt, PracticeSession, PreparationPack,
                      Question, ReviewSchedule, SourceFile, Story, JobDescription, Metric, Framework)
from ..taxonomy import JOB_FUNCTIONS, WEAKNESS_PATTERNS


def _o(q, model, origin):
    return q.filter(model.data_origin == origin) if origin in ("demo", "real") else q


def counts(db: Session, origin: str | None) -> dict:
    c = lambda m: _o(db.query(func.count(m.id)), m, origin).scalar()  # noqa: E731
    mastered = _o(db.query(func.count(Question.id)).filter(Question.mastery_status == "mastered"), Question, origin).scalar()
    return {"interviews": c(Interview), "questions": c(Question), "cases": c(Case), "stories": c(Story),
            "practice_sessions": c(PracticeSession), "practice_attempts": c(PracticeAttempt), "questions_mastered": mastered,
            "documents": c(SourceFile), "metrics": c(Metric), "frameworks": c(Framework), "key_numbers": c(KeyNumber),
            "pending_review": _o(db.query(func.count(ExtractionCandidate.id)).filter(ExtractionCandidate.status == "pending"),
                                 ExtractionCandidate, origin).scalar()}


def competency_heatmap(db: Session, origin: str | None) -> dict:
    rows = _o(db.query(LearningProgress), LearningProgress, origin).all()
    cell = defaultdict(list)
    for r in rows:
        if r.score is not None:
            cell[(r.job_function or "Other", r.competency)].append(r.score)
    comps = sorted({k[1] for k in cell})
    funcs = [f for f in JOB_FUNCTIONS if any(k[0] == f for k in cell)]
    data = [{"function": f, "competency": c, "avg": round(sum(v) / len(v), 2), "n": len(v)} for (f, c), v in cell.items()]
    return {"functions": funcs, "competencies": comps, "cells": data}


def trends(db: Session, origin: str | None) -> dict:
    perf = defaultdict(lambda: {"interview": [], "practice": []})
    for a in _o(db.query(AnswerVersion).filter(AnswerVersion.version_type == "original", AnswerVersion.overall_score.isnot(None)), AnswerVersion, origin):
        perf[a.created_at.date().isoformat()]["interview"].append(a.overall_score)
    for a in _o(db.query(PracticeAttempt).filter(PracticeAttempt.overall_score.isnot(None)), PracticeAttempt, origin):
        perf[a.created_at.date().isoformat()]["practice"].append(a.overall_score)
    perf_series = [{"date": d, "interview": round(sum(v["interview"]) / len(v["interview"]), 2) if v["interview"] else None,
                    "practice": round(sum(v["practice"]) / len(v["practice"]), 2) if v["practice"] else None}
                   for d, v in sorted(perf.items())]
    act = Counter()
    for a in _o(db.query(PracticeAttempt), PracticeAttempt, origin):
        act[a.created_at.date().isoformat()] += 1
    for r in _o(db.query(KnowledgeRecallAttempt), KnowledgeRecallAttempt, origin):
        act[r.created_at.date().isoformat()] += 1
    activity = [{"date": d, "count": n} for d, n in sorted(act.items())]
    growth = Counter()
    for m in (Case, Question, KeyNumber, SourceFile):
        for (ts,) in _o(db.query(m.created_at), m, origin):
            growth[ts.date().isoformat()] += 1
    cum, kb = 0, []
    for d, n in sorted(growth.items()):
        cum += n
        kb.append({"date": d, "total": cum})
    cats = Counter(q.category for q in _o(db.query(Question), Question, origin))
    mastery = Counter(q.mastery_status or "new" for q in _o(db.query(Question), Question, origin))
    return {"performance": perf_series, "activity": activity, "knowledge_growth": kb,
            "category_distribution": [{"category": k, "count": v} for k, v in cats.most_common()],
            "mastery_distribution": [{"status": k, "count": v} for k, v in mastery.items()]}


def dimension_averages(db: Session, origin: str | None) -> list[dict]:
    sums = defaultdict(list)
    for (s,) in _o(db.query(AnswerVersion.scores).filter(AnswerVersion.scores.isnot(None)), AnswerVersion, origin):
        for k, v in (loads(s, {}) or {}).items():
            sums[k].append(v)
    for (s,) in _o(db.query(PracticeAttempt.scores).filter(PracticeAttempt.scores.isnot(None)), PracticeAttempt, origin):
        for k, v in (loads(s, {}) or {}).items():
            sums[k].append(v)
    return [{"dimension": k, "avg": round(sum(v) / len(v), 2), "n": len(v)} for k, v in sums.items()]


def weakness_patterns(db: Session, origin: str | None) -> list[dict]:
    rows = _o(db.query(ImprovementPattern), ImprovementPattern, origin).all()
    recent_cut = utcnow() - timedelta(days=30)
    cnt, recent = Counter(), Counter()
    for r in rows:
        cnt[r.pattern] += 1
        if r.created_at and r.created_at.replace(tzinfo=recent_cut.tzinfo) >= recent_cut:
            recent[r.pattern] += 1
    return [{"pattern": p, "label": WEAKNESS_PATTERNS.get(p, p), "count": n, "last_30_days": recent[p]} for p, n in cnt.most_common()]


def insights(db: Session, origin: str | None) -> list[dict]:
    """Actionable, record-backed insights. Each carries `basis` (counts) and `origin`."""
    out = []
    if origin:
        tag = origin
    else:  # label by what the records actually are, so demo-derived insights are never presented as yours
        has_real = any(db.query(m.id).filter(m.data_origin == "real").first() for m in (AnswerVersion, PracticeAttempt, Case))
        has_demo = any(db.query(m.id).filter(m.data_origin == "demo").first() for m in (AnswerVersion, PracticeAttempt, Case))
        tag = "all" if has_real and has_demo else "real" if has_real else "demo"
    pats = weakness_patterns(db, origin)
    if pats and pats[0]["count"] >= 2:
        p = pats[0]
        out.append({"kind": "weakness", "text": f"Your answers most often show **{p['label']}** ({p['count']} occurrences).",
                    "action": {"type": "practice", "mode": "weakness"}, "basis": f"{p['count']} evaluated answers", "origin": tag})
    # weakest category by original-answer score
    by_cat = defaultdict(list)
    for a, q in _o(db.query(AnswerVersion, Question).join(Question, AnswerVersion.question_id == Question.id).filter(
            AnswerVersion.version_type == "original", AnswerVersion.overall_score.isnot(None)), AnswerVersion, origin):
        by_cat[q.subcategory or q.category].append(a.overall_score)
    weak = [(k, sum(v) / len(v), len(v)) for k, v in by_cat.items() if len(v) >= 2]
    if weak:
        k, avg, n = min(weak, key=lambda x: x[1])
        if avg < 3.5:
            out.append({"kind": "category", "text": f"You have repeatedly struggled with **{k}** questions (avg {avg:.1f}/5 over {n} answers).",
                        "action": {"type": "question_bank", "subcategory": k}, "basis": f"{n} answers", "origin": tag})
    # evidence dimension
    dims = {d["dimension"]: d for d in dimension_averages(db, origin)}
    if dims.get("evidence") and dims["evidence"]["avg"] < 3:
        out.append({"kind": "dimension", "text": f"Your answers often lack quantitative evidence (Evidence avg {dims['evidence']['avg']}/5).",
                    "action": {"type": "practice", "mode": "metrics_recall"}, "basis": f"{dims['evidence']['n']} scored answers", "origin": tag})
    # cases not practiced recently
    stale_cut = utcnow() - timedelta(days=21)
    stale = [c for c in _o(db.query(Case), Case, origin).all()
             if not c.last_practiced_at or c.last_practiced_at.replace(tzinfo=stale_cut.tzinfo) < stale_cut]
    if stale:
        fn = Counter(f for c in stale for f in loads(c.job_functions, [])).most_common(1)
        label = f" {fn[0][0]}-related" if fn else ""
        out.append({"kind": "cases", "text": f"You have {len(stale)}{label} cases that have not been practiced in the last 3 weeks.",
                    "action": {"type": "practice", "mode": "case_recall"}, "basis": f"{len(stale)} cases", "origin": tag})
    due = _o(db.query(ReviewSchedule).filter(ReviewSchedule.next_review <= utcnow()), ReviewSchedule, origin).count()
    if due:
        out.append({"kind": "review", "text": f"{due} item{'s are' if due != 1 else ' is'} due for spaced-repetition review today.",
                    "action": {"type": "practice", "mode": "weakness"}, "basis": "review schedule", "origin": tag})
    packs = _o(db.query(PreparationPack, JobDescription).join(JobDescription, PreparationPack.jd_id == JobDescription.id), PreparationPack, origin).all()
    for p, jd in packs[-2:]:
        out.append({"kind": "prep", "text": f"Before your **{jd.company}** interview, review the metrics in your preparation pack.",
                    "action": {"type": "prep", "pack_id": p.id}, "basis": "preparation pack", "origin": tag})
    return out


def recommendations(db: Session, origin: str | None) -> list[dict]:
    recs = []
    due = _o(db.query(ReviewSchedule).filter(ReviewSchedule.next_review <= utcnow(), ReviewSchedule.item_type == "question"),
             ReviewSchedule, origin).order_by(ReviewSchedule.next_review).limit(3).all()
    for r in due:
        q = db.get(Question, r.item_id)
        if q:
            recs.append({"title": q.text, "reason": f"Due for review (last result: {r.last_result})", "mode": "weakness", "question_id": q.id})
    weak = _o(db.query(Question).filter(Question.mastery_status.in_(["weak", "needs_improvement"])), Question, origin).limit(5).all()
    for q in weak:
        if not any(x.get("question_id") == q.id for x in recs):
            recs.append({"title": q.text, "reason": f"Mastery: {q.mastery_status.replace('_', ' ')}", "mode": "weakness", "question_id": q.id})
    return recs[:6]


def recently_added(db: Session, origin: str | None) -> list[dict]:
    items = []
    for m, kind, title in [(Case, "case", "title"), (Question, "question", "text"), (SourceFile, "document", "filename"),
                           (Interview, "interview", "company_name"), (KeyNumber, "number", "label")]:
        for r in _o(db.query(m), m, origin).order_by(m.created_at.desc()).limit(4):
            items.append({"kind": kind, "id": r.id, "title": getattr(r, title), "created_at": r.created_at.isoformat(), "origin": r.data_origin})
    return sorted(items, key=lambda x: x["created_at"], reverse=True)[:10]


def recall_performance(db: Session, origin: str | None) -> list[dict]:
    agg = defaultdict(list)
    for r in _o(db.query(KnowledgeRecallAttempt), KnowledgeRecallAttempt, origin):
        agg[r.recall_type].append(r.score or 0)
    return [{"type": k, "avg": round(sum(v) / len(v), 1), "n": len(v)} for k, v in agg.items()]


def dashboard(db: Session, origin: str | None) -> dict:
    upcoming = _o(db.query(JobDescription).filter(JobDescription.interview_date.isnot(None)), JobDescription, origin).order_by(
        JobDescription.interview_date).all()
    return {"counts": counts(db, origin), "heatmap": competency_heatmap(db, origin), "trends": trends(db, origin),
            "insights": insights(db, origin), "recommendations": recommendations(db, origin),
            "recent": recently_added(db, origin), "dimensions": dimension_averages(db, origin),
            "upcoming": [{"id": j.id, "company": j.company, "position": j.position, "date": j.interview_date.isoformat(),
                          "origin": j.data_origin} for j in upcoming],
            "chunks": _o(db.query(func.count(DocumentChunk.id)), DocumentChunk, origin).scalar()}


def progress(db: Session, origin: str | None) -> dict:
    attempts = _o(db.query(PracticeAttempt), PracticeAttempt, origin).all()
    scored = [a.overall_score for a in attempts if a.overall_score is not None]
    weeks = Counter(a.created_at.strftime("%G-W%V") for a in attempts)
    return {
        "core": {"questions_practiced": len({a.question_id for a in attempts if a.question_id}),
                 "average_score": round(sum(scored) / len(scored), 2) if scored else None,
                 "questions_mastered": counts(db, origin)["questions_mastered"], "practice_frequency": [{"week": k, "count": v} for k, v in sorted(weeks.items())],
                 "recall": recall_performance(db, origin)},
        "heatmap": competency_heatmap(db, origin), "trends": trends(db, origin), "dimensions": dimension_averages(db, origin),
        "patterns": weakness_patterns(db, origin), "insights": insights(db, origin),
    }
