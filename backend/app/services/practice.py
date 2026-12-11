"""Practice Studio engine: 9 modes, Socratic flow, adaptive feedback, attempt comparison."""
from __future__ import annotations

import random

from sqlalchemy.orm import Session

from ..ai import tasks
from ..db import dumps, loads, utcnow
from ..models import (AnswerVersion, Case, Framework, JobDescription, KnowledgeRecallAttempt, Metric, PracticeAttempt,
                      PracticeSession, Question, ReviewSchedule, Story)
from ..taxonomy import CASE_CATEGORIES, PRACTICE_MODES, SOCRATIC_STAGES
from . import learning
from .interviews import evidence_for

PERSPECTIVES = ["Marketing", "Product Management", "Growth", "Strategy & Operations"]

FRAMEWORK_PROBLEMS = [
    "A food-delivery app's weekly orders dropped 8% in one city while competitors grew. Diagnose and recommend.",
    "A B2B SaaS tool wants to enter the SMB segment. Should it, and how?",
    "An audiobook subscription has strong acquisition but 40% month-2 churn. What do you do?",
    "A ride-hailing marketplace has long rider wait times at night. How would you fix it?",
    "Leadership asks you to prioritize 6 roadmap features with half the planned engineering capacity.",
]


def _q(db, origin):
    return db.query(Question).filter(Question.data_origin == origin) if origin in ("demo", "real") else db.query(Question)


def pick_question(db: Session, mode: str, origin: str | None, exclude: set[str] = frozenset()) -> Question | None:
    qs = [q for q in _q(db, origin).all() if q.id not in exclude]
    if not qs:
        return None
    if mode == "high_frequency":
        return max(qs, key=lambda q: (q.times_asked or 0, random.random()))
    if mode in ("weakness", "follow_up", "thinking"):
        due = {r.item_id: r for r in db.query(ReviewSchedule).filter_by(item_type="question").all()}
        rank = {"weak": 0, "needs_improvement": 1, "new": 2, "good": 3, "strong": 4, "mastered": 5}
        def key(q):
            r = due.get(q.id)
            overdue = 0 if (r and r.next_review and r.next_review.replace(tzinfo=None) <= utcnow().replace(tzinfo=None)) else 1
            return (overdue, rank.get(q.mastery_status or "new", 2), random.random())
        return min(qs, key=key)
    return random.choice(qs)


def _turn(role: str, content: str, **kw) -> dict:
    return {"role": role, "content": content, "at": utcnow().isoformat(), **kw}


def start_session(db: Session, *, mode: str, socratic: bool, origin: str, question_id=None, case_id=None, jd_id=None,
                  metric_id=None, framework_id=None, perspective=None) -> PracticeSession:
    if mode not in PRACTICE_MODES:
        raise ValueError(f"Unknown mode {mode}")
    s = PracticeSession(mode=mode, socratic=socratic, data_origin=origin, status="active", title=PRACTICE_MODES[mode])
    cfg: dict = {"idx": 0, "stage": 0, "queue": []}
    turns: list[dict] = []

    if mode in ("weakness", "high_frequency", "thinking", "follow_up"):
        q = db.get(Question, question_id) if question_id else pick_question(db, mode, origin)
        if not q:
            raise ValueError("No questions available. Add an interview or reset demo data.")
        variation = mode == "weakness" and db.query(PracticeAttempt).filter_by(question_id=q.id).count() >= 2
        prompt = tasks.question_variation(q.text) if variation else q.text
        cfg["queue"] = [{"kind": "question", "question_id": q.id, "prompt": prompt, "is_variation": variation}]
        s.question_id = q.id
        if mode == "thinking":
            s.socratic = socratic = True
    elif mode == "cross_role":
        c = db.get(Case, case_id) if case_id else random.choice(db.query(Case).filter_by(data_origin=origin).all() or [None])
        if not c:
            raise ValueError("No cases available.")
        persp = [perspective] if perspective else PERSPECTIVES
        cfg["queue"] = [{"kind": "cross_role", "case_id": c.id, "perspective": p,
                         "prompt": f"Explain your '{c.title}' experience from a **{p}** perspective: what problem, what decisions, "
                                   f"which metrics, and what it shows about you as a {p} candidate."} for p in persp]
        s.case_id = c.id
    elif mode == "mock":
        jd = db.get(JobDescription, jd_id) if jd_id else None
        qs = []
        if jd:
            from .retrieval import search
            hits = search(db, f"{jd.position} {jd.job_function} {jd.raw_text[:300] if jd.raw_text else ''}", entity_types=["question"],
                          origin=origin, limit=8)
            qs = [db.get(Question, h["entity_id"]) for h in hits]
        if len(qs) < 5:
            pool = _q(db, origin).all()
            random.shuffle(pool)
            qs += [q for q in pool if q not in qs][: 5 - len(qs)]
        intro = [q for q in qs if q and q.subcategory == "Self Introduction"][:1]
        ordered = intro + [q for q in qs if q and q not in intro]
        cfg["queue"] = [{"kind": "question", "question_id": q.id, "prompt": q.text, "is_variation": False} for q in ordered[:6]]
        s.jd_id = jd.id if jd else None
        s.title = f"Mock Interview — {jd.company + ' ' + (jd.position or '') if jd else 'General'}"
        s.socratic = socratic = False
    elif mode == "case_recall":
        c = db.get(Case, case_id) if case_id else min(db.query(Case).filter_by(data_origin=origin).all() or [None],
                                                       key=lambda x: (x.last_practiced_at is not None, x.last_practiced_at or utcnow()) if x else 0)
        if not c:
            raise ValueError("No cases available.")
        cfg["queue"] = [{"kind": "case_recall", "case_id": c.id, "prompt": f"From memory, recall **{c.title}**: business context, problem, "
                                                                           f"objective, your role, strategy, execution, results and key metrics."}]
        s.case_id = c.id
        s.socratic = socratic = False
    elif mode == "metrics_recall":
        ms = [db.get(Metric, metric_id)] if metric_id else random.sample(db.query(Metric).filter_by(data_origin=origin).all() or [], k=min(3, db.query(Metric).filter_by(data_origin=origin).count()))
        if not ms:
            raise ValueError("No metrics available.")
        cfg["queue"] = [{"kind": "metric_recall", "metric_id": m.id, "prompt": f"Define **{m.name}**{f' ({m.abbreviation})' if m.abbreviation else ''}: "
                                                                                f"definition, formula, when you'd use it, how to interpret it, and related metrics."} for m in ms]
        s.socratic = socratic = False
    elif mode == "framework":
        f = db.get(Framework, framework_id) if framework_id else None
        problem = random.choice(FRAMEWORK_PROBLEMS)
        cfg["queue"] = [{"kind": "framework", "framework_id": f.id if f else None, "problem": problem,
                         "prompt": f"Business problem: {problem}\n\n" + (f"Apply **{f.name}** to structure your answer." if f
                                                                         else "Select the most appropriate framework, justify the choice, and apply it.")}]
    s.config = dumps(cfg)
    first = cfg["queue"][0]
    turns.append(_turn("coach", first["prompt"], kind="question", item=0))
    if socratic and first["kind"] in ("question", "cross_role", "framework"):
        sp = tasks.socratic_prompt(first["prompt"], 0, None, [])
        turns.append(_turn("coach", sp["prompt"], kind="socratic", stage=sp["stage"], hint=sp.get("hint")))
    s.turns = dumps(turns)
    db.add(s)
    db.commit()
    return s


def _reference_for(db: Session, item: dict) -> tuple[str, dict]:
    if item["kind"] == "case_recall":
        c = db.get(Case, item["case_id"])
        return c.title, {k: getattr(c, k) for k in ["business_context", "problem", "objective", "my_role", "strategy", "execution", "results", "kpis"]}
    if item["kind"] == "metric_recall":
        m = db.get(Metric, item["metric_id"])
        return m.name, {"definition": m.definition, "formula": m.formula, "when_to_use": m.when_to_use,
                        "related_metrics": ", ".join(loads(m.related_metrics, []))}
    return "", {}


def take_turn(db: Session, s: PracticeSession, content: str, action: str) -> dict:
    """action: think (Socratic step) | answer (submit attempt) | example (Direct mode) | next (advance queue)."""
    cfg = loads(s.config, {})
    turns = loads(s.turns, [])
    item = cfg["queue"][cfg["idx"]]
    out: dict = {"session_id": s.id}

    if action == "think":
        turns.append(_turn("user", content, kind="thinking", stage=SOCRATIC_STAGES[min(cfg["stage"], 7)][0]))
        cfg["stage"] += 1
        if cfg["stage"] < len(SOCRATIC_STAGES):
            sp = tasks.socratic_prompt(item["prompt"], cfg["stage"], content, turns)
            if sp.get("feedback"):
                turns.append(_turn("coach", sp["feedback"], kind="socratic_feedback"))
            turns.append(_turn("coach", sp["prompt"], kind="socratic", stage=sp["stage"], hint=sp.get("hint")))
        else:
            turns.append(_turn("coach", "Great — you've built your reasoning. Now give your full interview answer.", kind="ready"))
    elif action == "example":
        text = _example_answer(db, s, item)
        turns.append(_turn("coach", text, kind="example"))
    elif action == "answer":
        turns.append(_turn("user", content, kind="answer"))
        if item["kind"] in ("case_recall", "metric_recall"):
            title, ref = _reference_for(db, item)
            g = tasks.grade_recall(ref, content)
            ka = KnowledgeRecallAttempt(recall_type="case" if item["kind"] == "case_recall" else "metric",
                                        item_id=item.get("case_id") or item.get("metric_id"), prompt=item["prompt"], response=content,
                                        score=g["score"], feedback=dumps(g), data_origin=s.data_origin)
            db.add(ka)
            learning.update_schedule(db, item_type=ka.recall_type, item_id=ka.item_id, overall=1 + g["score"] / 25,
                                     is_variation=False, data_origin=s.data_origin)
            if item["kind"] == "case_recall":
                c = db.get(Case, item["case_id"]); c.last_practiced_at = utcnow()
            turns.append(_turn("coach", g["feedback"], kind="recall_feedback", result=g, reference=ref))
            out["recall"] = {**g, "reference": ref, "title": title}
        else:
            out["feedback"] = _evaluate_attempt(db, s, item, content, turns)
    elif action == "next":
        if cfg["idx"] + 1 < len(cfg["queue"]):
            cfg["idx"] += 1
            cfg["stage"] = 0
            nxt = cfg["queue"][cfg["idx"]]
            turns.append(_turn("coach", nxt["prompt"], kind="question", item=cfg["idx"]))
            if s.socratic and nxt["kind"] in ("question", "cross_role", "framework"):
                sp = tasks.socratic_prompt(nxt["prompt"], 0, None, [])
                turns.append(_turn("coach", sp["prompt"], kind="socratic", stage=sp["stage"], hint=sp.get("hint")))
        else:
            s.status = "completed"
            s.ended_at = utcnow()
            turns.append(_turn("coach", "Session complete. Review your feedback in Progress Analytics.", kind="done"))
    elif action == "follow_up_answer":
        # answer to a generated follow-up (Follow-up Challenge)
        turns.append(_turn("user", content, kind="answer"))
        fu_q = cfg.get("current_follow_up") or item["prompt"]
        res = tasks.evaluate_answer(fu_q, content, None)
        depth = cfg.get("depth", 1) + 1
        cfg["depth"] = depth
        fus = tasks.generate_followups(fu_q, content, depth)
        cfg["current_follow_up"] = fus[0] if fus else None
        if res["overall_score"] < 3:
            learning.record_evaluation(db, question=None, evaluation={**res, "patterns": ["poor_follow_up"]},
                                       source_type="practice", source_id=s.id, data_origin=s.data_origin)
        turns.append(_turn("coach", f"Follow-up handled: {res['overall_score']:.1f}/5. " + ("; ".join(res["weaknesses"][:2]) or "Solid."),
                           kind="follow_up_feedback", result={"scores": res["scores"], "overall_score": res["overall_score"]}))
        if fus and depth <= 3:
            turns.append(_turn("coach", fus[0], kind="follow_up", depth=depth))
    s.config = dumps(cfg)
    s.turns = dumps(turns)
    db.commit()
    out["session"] = serialize(db, s)
    return out


def _example_answer(db: Session, s: PracticeSession, item: dict) -> str:
    if item.get("question_id"):
        pref = db.query(AnswerVersion).filter_by(question_id=item["question_id"]).filter(
            AnswerVersion.version_type.in_(["final_preferred", "ai_improved"])).order_by(AnswerVersion.is_preferred.desc(),
                                                                                         AnswerVersion.created_at.desc()).first()
        if pref:
            return f"**Example ({pref.version_type.replace('_', ' ')})** — based on your stored records:\n\n{pref.text}"
    ev = evidence_for(db, item["prompt"], s.data_origin, 2)
    if ev:
        return ("**Suggested approach (AI suggestion)** — no stored answer yet. Build it from these verified records:\n\n" +
                "\n".join(f"- {e['title']}: {e['text'][:200]}…" for e in ev) +
                "\n\nStructure: headline → context → your role → decision & why → measurable result → learning.")
    return "No stored example. Structure: headline → context → your role → decision & why → measurable result → learning."


def _evaluate_attempt(db: Session, s: PracticeSession, item: dict, content: str, turns: list[dict]) -> dict:
    qid = item.get("question_id")
    q = db.get(Question, qid) if qid else None
    prompt = item["prompt"]
    func = item.get("perspective") or (q.job_function if q else None)
    ev = evidence_for(db, prompt, s.data_origin, 3)
    prev = db.query(PracticeAttempt).filter_by(question_id=qid).order_by(PracticeAttempt.created_at.desc()).first() if qid else None
    if not prev and qid:
        orig = db.query(AnswerVersion).filter_by(question_id=qid, version_type="original").filter(AnswerVersion.overall_score.isnot(None)).first()
        prev_scores = {"overall_score": orig.overall_score, "scores": loads(orig.scores, {}), "source": "original interview answer"} if orig else None
    else:
        prev_scores = {"overall_score": prev.overall_score, "scores": loads(prev.scores, {}), "source": "previous practice"} if prev else None
    thinking = "\n".join(t["content"] for t in turns if t.get("kind") == "thinking")
    res = tasks.evaluate_answer(prompt, content, func, ev, prev_scores)
    label = tasks.performance_label(res["overall_score"])
    att = PracticeAttempt(session_id=s.id, question_id=qid, prompt_text=prompt, is_variation=item.get("is_variation", False),
                          answer_text=content, thinking_notes=thinking or None, overall_score=res["overall_score"],
                          scores=dumps(res["scores"]), evaluation=dumps(res), performance=label,
                          previous_attempt_id=prev.id if prev else None, evaluator=res["generator"], data_origin=s.data_origin)
    db.add(att)
    db.flush()
    if q:
        n = db.query(AnswerVersion).filter_by(question_id=qid, version_type="practice").count()
        db.add(AnswerVersion(question_id=qid, attempt_id=att.id, version_type="practice", label=f"Practice Attempt {n + 1}",
                             text=content, overall_score=res["overall_score"], scores=dumps(res["scores"]), evaluation=dumps(res),
                             evaluator=res["generator"], data_origin=s.data_origin))
        learning.update_schedule(db, item_type="question", item_id=qid, overall=res["overall_score"],
                                 is_variation=item.get("is_variation", False), data_origin=s.data_origin)
    if item.get("case_id"):
        c = db.get(Case, item["case_id"]); c.last_practiced_at = utcnow()
    learning.record_evaluation(db, question=q, evaluation=res, source_type="practice", source_id=att.id, data_origin=s.data_origin)
    comparison = None
    if prev_scores:
        delta = round(res["overall_score"] - prev_scores["overall_score"], 2)
        dim_delta = {k: res["scores"][k] - prev_scores["scores"].get(k, res["scores"][k]) for k in res["scores"]}
        comparison = {"previous_score": prev_scores["overall_score"], "current_score": res["overall_score"], "delta": delta,
                      "trend": "improved" if delta > 0.15 else "regressed" if delta < -0.15 else "flat", "source": prev_scores["source"],
                      "dimension_delta": dim_delta,
                      "remaining_weaknesses": [k for k, v in res["scores"].items() if v <= 2]}
    next_rec = _next_exercise(res)
    feedback = {**res, "performance": label, "comparison": comparison, "next_exercise": next_rec, "attempt_id": att.id,
                "evidence_used": [{"title": e["title"], "entity_type": e["entity_type"], "entity_id": e["entity_id"]} for e in ev]}
    turns.append(_turn("coach", f"Score {res['overall_score']:.1f}/5 ({label.replace('_', ' ')}).", kind="feedback", result=feedback))
    if s.mode == "follow_up":
        fus = res.get("follow_up_questions") or tasks.generate_followups(prompt, content, 1)
        cfg = loads(s.config, {})
        if fus:
            turns.append(_turn("coach", fus[0], kind="follow_up", depth=1))
    return feedback


def _next_exercise(res: dict) -> dict:
    p = res.get("patterns", [])
    if "insufficient_metrics" in p:
        return {"mode": "metrics_recall", "why": "Your answer lacked quantitative evidence — drill your key numbers."}
    if "weak_structure" in p or "lack_strategic_thinking" in p:
        return {"mode": "thinking", "why": "Practise building the structure before answering."}
    if "unclear_ownership" in p:
        return {"mode": "case_recall", "why": "Recall exactly what you owned in your cases."}
    if res["overall_score"] >= 4:
        return {"mode": "follow_up", "why": "Strong answer — test it under follow-up pressure."}
    return {"mode": "weakness", "why": "Repeat with a variation of this question."}


def serialize(db: Session, s: PracticeSession) -> dict:
    d = s.to_dict()
    d["config"] = loads(s.config, {})
    d["turns"] = loads(s.turns, [])
    d["attempts"] = [a.to_dict() for a in db.query(PracticeAttempt).filter_by(session_id=s.id).order_by(PracticeAttempt.created_at)]
    return d
