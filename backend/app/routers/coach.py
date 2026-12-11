"""One question, all its history: every past answer, every improvement note, a recommended answer, and new practice answers.

Works on the question's group (locked cluster = same underlying question in other wordings / languages).
- With an LLM configured, `recommend` and `practice` feedback call it (logged in ai_call_log as external).
- Offline, `recommend` only *collects* what you already have (no rewriting, no new facts) and `practice` is saved without a score.
"""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from ..ai import providers, tasks
from ..db import dumps, get_db, loads
from ..lang import detect
from ..models import AnswerVersion, Case, Interview, InterviewQuestionInstance, Question, Relation
from ..services import interviews as svc
from .common import ser

router = APIRouter(tags=["coach"])
PREP_TYPES = ("prep", "manual", "final_preferred")


def _group(db: Session, q: Question) -> list[Question]:
    if q.cluster_id:
        return db.query(Question).filter_by(cluster_id=q.cluster_id).all() or [q]
    return [q]


def _history(db: Session, q: Question) -> dict:
    qs = _group(db, q)
    qids = [x.id for x in qs]
    rows = (db.query(InterviewQuestionInstance, Interview).join(Interview, InterviewQuestionInstance.interview_id == Interview.id)
            .filter(InterviewQuestionInstance.question_id.in_(qids)).order_by(Interview.interview_date, Interview.created_at).all())
    past = []
    for inst, iv in rows:
        answers = db.query(AnswerVersion).filter_by(instance_id=inst.id).all()
        orig = next((a for a in answers if a.version_type == "original"), None)
        past.append({
            "instance_id": inst.id, "interview_id": iv.id, "company": iv.company_name, "stage": iv.stage, "language": iv.language,
            "date": iv.interview_date.isoformat() if iv.interview_date else None, "is_follow_up": inst.is_follow_up,
            "question": inst.original_text, "answer": orig.text if orig else None, "answer_label": orig.label if orig else None,
            "review_notes": [{"label": a.label, "text": a.text} for a in answers if a.version_type in ("external_review", "ai_improved")],
            "follow_ups": [{"question": f.original_text,
                            "answer": (lambda a: a.text if a else None)(db.query(AnswerVersion).filter_by(instance_id=f.id, version_type="original").first())}
                           for f in db.query(InterviewQuestionInstance).filter_by(parent_instance_id=inst.id).order_by(InterviewQuestionInstance.order_index)],
        })
    loose = db.query(AnswerVersion).filter(AnswerVersion.question_id.in_(qids), AnswerVersion.instance_id.is_(None)).order_by(AnswerVersion.created_at).all()
    text_of = {x.id: x.text for x in qs}
    item = lambda a: {**ser(a), "question_text": text_of.get(a.question_id), "language": detect(a.text)}  # noqa: E731
    case_ids = [r.dst_id for r in db.query(Relation).filter(Relation.src_type == "question", Relation.src_id.in_(qids), Relation.dst_type == "case")]
    return {
        "variants": [{"id": x.id, "text": x.text} for x in qs],
        "past": past,
        "prep": [item(a) for a in loose if a.version_type in PREP_TYPES],
        "practice": [item(a) for a in loose if a.version_type == "practice"],
        "recommended": [item(a) for a in loose if a.version_type == "recommended"][::-1],
        "cases": [{"id": c.id, "title": c.title, "company_name": c.company_name} for c in db.query(Case).filter(Case.id.in_(case_ids or [""]))],
    }


@router.get("/questions/{qid}/coach")
def coach(qid: str, db: Session = Depends(get_db)):
    q = db.get(Question, qid) or _404()
    st = providers.status()
    return {**_history(db, q), "ai": {"active": st["llm_external"], "model": st["llm_model"]}}


def _material(db: Session, q: Question, h: dict) -> str:
    parts = []
    for p in h["past"]:
        parts.append(f"[Past interview · {p['company']} {p['stage'] or ''}] Q: {p['question']}\nMy answer ({p['answer_label'] or 'note'}): {p['answer'] or '(not recorded)'}")
        parts += [f"  Review note ({n['label']}): {n['text']}" for n in p["review_notes"]]
        parts += [f"  Follow-up: {f['question']} → {f['answer'] or '(not recorded)'}" for f in p["follow_ups"]]
    parts += [f"[My prep draft · {a['label']}] {a['text']}" for a in h["prep"]]
    parts += [f"[My practice answer · {a['created_at'][:10]}] {a['text']}" for a in h["practice"]]
    for c in h["cases"]:
        case = db.get(Case, c["id"])
        facts = "\n".join(f"{k}: {getattr(case, k)}" for k in ("problem", "my_role", "execution", "results", "lessons") if getattr(case, k))
        parts.append(f"[Case record · {case.title}]\n{facts}")
    return "\n\n".join(parts)


@router.post("/questions/{qid}/recommend")
def recommend(qid: str, data: dict = Body(default={}), db: Session = Depends(get_db)):
    """Build a recommended answer summary from everything you have for this question. Never overwrites earlier ones."""
    q = db.get(Question, qid) or _404()
    h = _history(db, q)
    lang = data.get("lang") or q.language or detect(q.text)
    out_lang = "Chinese (简体中文)" if lang == "zh" else "English"
    material = _material(db, q, h)
    if not material.strip():
        raise HTTPException(400, "这道题还没有任何回答、准备稿或复盘，先写一个练习回答。")
    res, gen = tasks._try_llm(
        "recommend_answer",
        "You are an interview coach. You turn a candidate's own past answers, review notes and prep drafts into one recommended answer.\n"
        + tasks.EVIDENCE_RULES + "\n- Conflicting numbers in the material: do not pick one; write [CHECK: a vs b].",
        f"Question: {q.text}\nWrite everything in {out_lang}. "
        f"{'Chinese interviews probe details: include data definitions, why this approach, alternatives considered, what I personally did.' if lang == 'zh' else 'English interviews are behavioral: STAR, result early, clear I, 60–90 seconds.'}\n\n"
        f"MATERIAL:\n{material}\n\nReturn JSON: {{\"recommended_answer\": str (interview-ready, spoken style), "
        "\"what_improved\": [str] (what is better than past answers and why), \"keep\": [str] (what worked before), "
        "\"avoid\": [str] (mistakes from past answers/reviews), \"likely_follow_ups\": [str], \"missing_facts\": [str]}",
        4000,
    )
    if res and res.get("recommended_answer"):
        res["generator"] = gen
        text = res["recommended_answer"]
    else:
        # offline: collect, don't rewrite
        reviews = [n for p in h["past"] for n in p["review_notes"]]
        base = (next((n for n in reversed(reviews) if "优化" in (n["label"] or "") or "optim" in (n["label"] or "").lower()), None)
                or (h["practice"][-1] if h["practice"] else None) or (h["prep"][-1] if h["prep"] else None)
                or next((p for p in reversed(h["past"]) if p["answer"]), None))
        text = (base.get("text") or base.get("answer")) if base else ""
        res = {"generator": "offline", "recommended_answer": text,
               "base_from": (base.get("label") or base.get("answer_label") or "过往回答") if base else None,
               "what_improved": [], "keep": [f"{n['label']}：{n['text'][:400]}" for n in reviews if n is not base and _is_praise(n)], "likely_follow_ups": [f["question"] for p in h["past"] for f in p["follow_ups"]],
               "avoid": [f"{n['label']}：{n['text'][:400]}" for n in reviews if n is not base and not _is_praise(n)], "missing_facts": []}
    a = AnswerVersion(question_id=q.id, version_type="recommended", label=f"推荐答案 · {res['generator']}", text=text,
                      evaluation=dumps(res), evaluator=res["generator"], data_origin=q.data_origin)
    db.add(a)
    db.commit()
    return {**ser(a), "language": detect(text)}


@router.post("/questions/{qid}/practice")
def practice(qid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    """Save a new practice answer (typed or dictated). With an LLM: score it and suggest improvements against your past answers."""
    q = db.get(Question, qid) or _404()
    text = (data.get("text") or "").strip()
    if not text:
        raise HTTPException(400, "Empty answer")
    a = AnswerVersion(question_id=q.id, version_type="practice", label=f"练习回答{'（语音）' if data.get('voice') else ''}", text=text,
                      data_origin=q.data_origin)
    db.add(a)
    db.flush()
    feedback = None
    if data.get("evaluate", True) and providers.get_llm():
        ev = svc.evidence_for(db, q.text, q.data_origin)
        lang = data.get("lang") or ("en" if (q.language or "").startswith("en") else "zh")
        mine = (db.query(AnswerVersion).filter(AnswerVersion.question_id == q.id, AnswerVersion.id != a.id,
                                               AnswerVersion.version_type.in_(("original", "external_review", "prep", "practice")))
                .order_by(AnswerVersion.created_at.desc()).limit(6).all())
        context = "\n\n".join(f"[{m.version_type} · {m.label or ''}] {(m.text or '')[:1500]}" for m in mine) or None
        last = next((m for m in mine if m.version_type == "practice" and m.scores), None)
        feedback = tasks.evaluate_answer(q.text, text, q.job_function, ev, previous=last.scores if last else None,
                                         lang=lang, context=context)
        a.scores, a.overall_score, a.evaluation, a.evaluator = dumps(feedback["scores"]), feedback["overall_score"], dumps(feedback), feedback["generator"]
    db.commit()
    return {**ser(a), "feedback": feedback}


@router.delete("/answers/{aid}")
def delete_answer(aid: str, db: Session = Depends(get_db)):
    """Only practice answers and generated recommendations can be deleted; interview originals and your docs stay."""
    a = db.get(AnswerVersion, aid) or _404()
    if a.version_type not in ("practice", "recommended"):
        raise HTTPException(400, "Only practice answers and recommendations can be deleted.")
    db.delete(a)
    db.commit()
    return {"ok": True}


def _is_praise(n: dict) -> bool:
    return any(k in (n["label"] or "").lower() for k in ("做得好", "好的地方", "亮点", "strength", "what went well"))


def _404():
    raise HTTPException(404, "Not found")


# ───────────────────────────── Flashcards: question → answer out loud → flip → rate → next ─────────────────────────────
RATING_DAYS = {"again": 0, "hard": 1, "good": 4, "easy": 10}  # base intervals; good/easy grow with each success


@router.get("/flashcards")
def flashcards(origin: str | None = None, lang: str | None = None, scope: str = "due", db: Session = Depends(get_db)):
    """One card per question group (same deck as Review by question). scope: due (due + never reviewed) | all | asked."""
    from datetime import timezone
    from ..db import utcnow
    from ..models import ReviewSchedule
    from .review import _members, groups

    now = utcnow().replace(tzinfo=None)
    cards = []
    for g in groups(origin=origin, lang=lang, db=db):
        if scope == "asked" and not g["times_asked"]:
            continue
        qs, _ = _members(db, g["key"])
        if not qs:
            continue
        rep = max(qs, key=lambda q: ((q.language or detect(q.text)) == lang, q.times_asked or 0))
        rs = db.query(ReviewSchedule).filter_by(item_type="question", item_id=rep.id).first()
        nxt = rs.next_review.replace(tzinfo=None) if rs and rs.next_review else None
        due = nxt is None or nxt <= now
        if scope == "due" and not due:
            continue
        cards.append({"question_id": rep.id, "text": rep.text, "group": g["name"] if g["variants"] > 1 else None,
                      "category": g["category"], "times_asked": g["times_asked"], "companies": g["companies"],
                      "languages": g["languages"], "prepared": g["prepared"], "new": rs is None,
                      "next_review": nxt.isoformat() if nxt else None, "last_rating": rs.last_result if rs else None,
                      "reviews": rs.attempts if rs else 0})
    # overdue first (oldest first), then never-reviewed (most-asked first), then the rest
    cards.sort(key=lambda c: (c["new"], c["next_review"] or "", -c["times_asked"]))
    return cards


@router.post("/flashcards/{qid}/rate")
def rate_card(qid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    """Self-rating after flipping the card. Only moves the card's next review date; never changes scores or answers."""
    from datetime import timedelta
    from ..db import utcnow
    from ..models import ReviewSchedule

    q = db.get(Question, qid) or _404()
    rating = data.get("rating")
    if rating not in RATING_DAYS:
        raise HTTPException(400, f"rating must be one of {list(RATING_DAYS)}")
    rs = db.query(ReviewSchedule).filter_by(item_type="question", item_id=qid).first()
    if not rs:
        rs = ReviewSchedule(item_type="question", item_id=qid, data_origin=q.data_origin, success_streak=0, attempts=0, interval_days=0)
        db.add(rs)
    prev = rs.interval_days or 0
    if rating == "again":
        days, rs.success_streak = 0, 0
    elif rating == "hard":
        days, rs.success_streak = 1, 0
    else:
        rs.success_streak = (rs.success_streak or 0) + 1
        days = max(RATING_DAYS[rating], round(prev * (2 if rating == "good" else 3), 1))
    rs.attempts = (rs.attempts or 0) + 1
    rs.interval_days = days
    rs.last_result = rating
    rs.next_review = utcnow() + (timedelta(minutes=10) if days == 0 else timedelta(days=days))
    db.commit()
    return {"question_id": qid, "rating": rating, "interval_days": days, "next_review": rs.next_review.isoformat()}
