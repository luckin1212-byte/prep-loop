"""Interview intelligence: transcript → questions/answers → evaluation → versions; clustering."""
from __future__ import annotations

from ..lang import detect as lang_detect

from sqlalchemy.orm import Session

from ..ai import tasks
from ..ai.providers import cosine, get_embedder, tokenize
from ..db import dumps, loads
from ..models import (AnswerVersion, Interview, InterviewQuestionInstance, Question, QuestionCluster, Relation,
                      TranscriptVersion)
from . import indexing, learning
from .retrieval import search


def add_transcript(db: Session, iv: Interview, text: str, segments: list[dict] | None, provider: str, note: str | None = None) -> TranscriptVersion:
    """Append a new transcript version (never overwrites earlier versions)."""
    n = db.query(TranscriptVersion).filter_by(interview_id=iv.id).count()
    segs = segments if segments else tasks.parse_transcript(text)
    tv = TranscriptVersion(interview_id=iv.id, version=n + 1, provider=provider, text=text, segments=dumps(segs), note=note,
                           data_origin=iv.data_origin)
    db.add(tv)
    db.flush()
    iv.current_transcript_id = tv.id
    iv.status = "transcribed"
    indexing.ensure_fts()
    indexing.index_interview(db, iv, text, segs)
    return tv


def find_or_create_question(db: Session, original: str, job_function: str | None, data_origin: str,
                            parent_question: Question | None = None) -> Question:
    cls = tasks.classify_question(original, job_function)
    if parent_question is not None and cls.get("generator") == "local-heuristic":
        # offline classifier is weak on short follow-ups → inherit the parent's topic
        cls.update(category=parent_question.category, subcategory=parent_question.subcategory,
                   job_function=parent_question.job_function, competencies=loads(parent_question.competencies, []))
    norm = cls["normalized"]
    # exact normalized match within the same origin → reuse canonical question
    existing = db.query(Question).filter_by(text=norm, data_origin=data_origin).first()
    if existing:
        existing.times_asked = (existing.times_asked or 0) + 1
        return existing
    q = Question(text=norm, category=cls["category"], subcategory=cls["subcategory"], question_type=cls["question_type"],
                 job_function=cls["job_function"], competencies=dumps(cls["competencies"]), times_asked=1, data_origin=data_origin,
                 language=lang_detect(original))
    db.add(q)
    db.flush()
    return q


def process_interview(db: Session, iv: Interview) -> dict:
    """Extract questions & original answers from the current transcript."""
    tv = db.get(TranscriptVersion, iv.current_transcript_id)
    if not tv:
        raise ValueError("Interview has no transcript")
    if tv.structured_qa:  # manual entry: use exactly what the user typed
        items, gen = loads(tv.structured_qa, []), "manual"
    else:
        segs = loads(tv.segments, []) or tasks.parse_transcript(tv.text)
        items, gen = tasks.extract_qa(tv.text, segs)
    # re-processing: remove previous instances (answers attached to instances cascade). Questions stay.
    db.query(InterviewQuestionInstance).filter_by(interview_id=iv.id).delete()
    created = 0
    order = 0
    for it in items:
        parent = _add_instance(db, iv, it, None, order)
        order += 1
        created += 1
        for fu in it.get("follow_ups", []) or []:
            _add_instance(db, iv, fu, parent, order)
            order += 1
            created += 1
    iv.status = "extracted"
    db.flush()
    cluster_questions(db, iv.data_origin)
    for q in db.query(Question).join(InterviewQuestionInstance, InterviewQuestionInstance.question_id == Question.id).filter(
            InterviewQuestionInstance.interview_id == iv.id).all():
        indexing.index_question(db, q)
    db.commit()
    return {"instances": created, "extractor": gen}


def _add_instance(db: Session, iv: Interview, it: dict, parent: InterviewQuestionInstance | None, order: int):
    q = find_or_create_question(db, it["question"], iv.job_function, iv.data_origin,
                                db.get(Question, parent.question_id) if parent else None)
    inst = InterviewQuestionInstance(interview_id=iv.id, question_id=q.id, parent_instance_id=parent.id if parent else None,
                                     order_index=order, original_text=it["question"], is_follow_up=parent is not None,
                                     ts_start=it.get("ts_start"), ts_end=it.get("ts_end"),
                                     answer_completeness=it.get("answer_completeness"),
                                     interviewer_feedback=it.get("interviewer_feedback"), clarifications=it.get("clarifications"),
                                     data_origin=iv.data_origin)
    db.add(inst)
    db.flush()
    if (it.get("answer") or "").strip():
        db.add(AnswerVersion(question_id=q.id, instance_id=inst.id, version_type="original", label=f"Original — {iv.company_name}",
                             text=it["answer"].strip(), data_origin=iv.data_origin, evaluator=None))
    return inst


def evidence_for(db: Session, question_text: str, data_origin: str | None = None, k: int = 4) -> list[dict]:
    hits = search(db, question_text, collections=["experience"], entity_types=["case", "story", "key_number"],
                  origin=data_origin, limit=k)
    return [{"label": h["evidence_label"] + f" · {h['title']}", "text": h["snippet"], "entity_type": h["entity_type"],
             "entity_id": h["entity_id"], "title": h["title"]} for h in hits]


def evaluate_original(db: Session, answer: AnswerVersion, job_function: str | None) -> dict:
    """Evaluate an original answer and store an AI-improved version alongside (never replacing it)."""
    q = db.get(Question, answer.question_id)
    ev = evidence_for(db, q.text, answer.data_origin)
    result = tasks.evaluate_answer(q.text, answer.text, job_function, ev)
    result["evidence_used"] = [{"title": e["title"], "entity_type": e["entity_type"], "entity_id": e["entity_id"]} for e in ev]
    answer.scores = dumps(result["scores"])
    answer.overall_score = result["overall_score"]
    answer.evaluation = dumps(result)
    answer.evaluator = result["generator"]
    db.add(AnswerVersion(question_id=q.id, instance_id=answer.instance_id, version_type="ai_improved",
                         label=f"AI Improved ({result['generator']})", text=result["improved_answer"],
                         evaluator=result["generator"], data_origin=answer.data_origin))
    learning.record_evaluation(db, question=q, evaluation=result, source_type="interview", source_id=answer.id,
                               data_origin=answer.data_origin, when=answer.created_at)
    if not q.mastery_status or q.mastery_status == "new":
        q.mastery_status = tasks.performance_label(result["overall_score"])
    for e in ev[:2]:
        _relate(db, "question", q.id, "related_case" if e["entity_type"] != "key_number" else "related_number", e["entity_type"],
                e["entity_id"], q.data_origin)
    return result


def _relate(db: Session, st, sid, rel, dt, did, origin, weight=1.0):
    if not db.query(Relation).filter_by(src_type=st, src_id=sid, rel=rel, dst_type=dt, dst_id=did).first():
        db.add(Relation(src_type=st, src_id=sid, rel=rel, dst_type=dt, dst_id=did, weight=weight, data_origin=origin))


def evaluate_interview(db: Session, iv: Interview) -> dict:
    n = 0
    scores = []
    for inst in db.query(InterviewQuestionInstance).filter_by(interview_id=iv.id).all():
        for a in db.query(AnswerVersion).filter_by(instance_id=inst.id, version_type="original").all():
            # remove a previous AI improved version for this instance before regenerating (originals untouched)
            db.query(AnswerVersion).filter_by(instance_id=inst.id, version_type="ai_improved").delete()
            r = evaluate_original(db, a, iv.job_function)
            scores.append(r["overall_score"])
            n += 1
    iv.status = "reviewed"
    if scores:
        iv.summary = f"{n} answers reviewed · average score {sum(scores) / len(scores):.2f}/5"
    db.commit()
    return {"evaluated": n}


# ───────────────────────────── clustering ─────────────────────────────
def _question_similarity(a: Question, b: Question, va, vb) -> float:
    sem = cosine(va, vb)
    ta, tb = set(tokenize(a.text)), set(tokenize(b.text))
    lex = len(ta & tb) / max(1, len(ta | tb))
    ca, cb = set(loads(a.competencies, [])), set(loads(b.competencies, []))
    comp = len(ca & cb) / max(1, len(ca | cb))
    same_sub = 1.0 if a.subcategory == b.subcategory else 0.0
    same_type = 1.0 if a.question_type == b.question_type else 0.0
    if sem < 0.3 and lex < 0.25:  # shared taxonomy alone never merges questions
        return 0.0
    return 0.35 * sem + 0.15 * lex + 0.2 * comp + 0.2 * same_sub + 0.1 * same_type


def cluster_questions(db: Session, data_origin: str, threshold: float = 0.55) -> int:
    """Group questions by semantic similarity + shared competency + answer structure (type/subcategory).
    Keyword overlap alone cannot merge two questions; locked (manually edited) clusters are kept."""
    qs = db.query(Question).filter_by(data_origin=data_origin).all()
    locked_ids = {c.id for c in db.query(QuestionCluster).filter_by(locked=True, data_origin=data_origin).all()}
    # questions asked only as follow-ups are context-dependent → never merged into a main-question cluster
    main_ids = {r[0] for r in db.query(InterviewQuestionInstance.question_id).filter(InterviewQuestionInstance.is_follow_up.is_(False))}
    follow_only = {r[0] for r in db.query(InterviewQuestionInstance.question_id).filter(InterviewQuestionInstance.is_follow_up.is_(True))} - main_ids
    free = [q for q in qs if q.cluster_id not in locked_ids]
    if not free:
        return 0
    vecs = get_embedder().embed([q.text for q in free])
    # drop old unlocked clusters, rebuild
    for q in free:
        q.cluster_id = None
    db.flush()
    db.query(QuestionCluster).filter(QuestionCluster.data_origin == data_origin, QuestionCluster.locked.is_(False)).delete(
        synchronize_session=False)
    assigned: list[tuple[QuestionCluster, list[int]]] = []
    for i, q in enumerate(free):
        best, best_s = None, 0.0
        for cl, members in ([] if q.id in follow_only else assigned):
            s = max(_question_similarity(q, free[j], vecs[i], vecs[j]) for j in members)
            if s > best_s:
                best, best_s = (cl, members), s
        if best and best_s >= threshold:
            best[1].append(i)
            q.cluster_id = best[0].id
        else:
            cl = QuestionCluster(name=q.text, category=q.category, job_function=q.job_function, competencies=q.competencies,
                                 data_origin=data_origin, description=q.subcategory)
            db.add(cl)
            db.flush()
            q.cluster_id = cl.id
            if q.id not in follow_only:
                assigned.append((cl, [i]))
    # name each cluster after its most-asked question
    for cl, members in assigned:
        top = max((free[j] for j in members), key=lambda x: x.times_asked or 0)
        cl.name = top.text
    db.flush()
    return len(assigned)


def related_cases_for_question(db: Session, q: Question, k: int = 4) -> list[dict]:
    hits = search(db, q.text + " " + " ".join(loads(q.competencies, [])), collections=["experience"],
                  entity_types=["case", "story"], origin=q.data_origin, limit=k)
    return hits


def similar_questions(db: Session, q: Question, k: int = 6) -> list[dict]:
    others = db.query(Question).filter(Question.id != q.id, Question.data_origin == q.data_origin).all()
    if not others:
        return []
    emb = get_embedder()
    vs = emb.embed([q.text] + [o.text for o in others])
    scored = [(o, _question_similarity(q, o, vs[0], vs[i + 1])) for i, o in enumerate(others)]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [{"id": o.id, "text": o.text, "similarity": round(s, 3), "same_cluster": o.cluster_id == q.cluster_id,
             "category": o.category, "subcategory": o.subcategory} for o, s in scored[:k] if s > 0.3]
