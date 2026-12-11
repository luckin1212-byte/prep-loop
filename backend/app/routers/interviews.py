"""Interview Library and Question Bank endpoints."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, BackgroundTasks, Body, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..ai import tasks
from ..ai.providers import AIError, transcribe
from ..db import SessionLocal, dumps, get_db, loads
from ..models import (AnswerVersion, Interview, InterviewQuestionInstance, IngestionJob, PracticeAttempt, Question,
                      QuestionCluster, ReviewSchedule, SourceFile, TranscriptVersion, Company)
from ..services import indexing, ingestion
from ..services import interviews as svc
from ..taxonomy import QUESTION_CATEGORIES
from ..lang import detect as lang_detect, match as lang_match
from .common import apply, origin_filter, ser

router = APIRouter(tags=["interviews"])


def _iv_summary(db: Session, iv: Interview) -> dict:
    d = ser(iv)
    d["question_count"] = db.query(func.count(InterviewQuestionInstance.id)).filter_by(interview_id=iv.id).scalar()
    scores = [a.overall_score for a in db.query(AnswerVersion).join(InterviewQuestionInstance, AnswerVersion.instance_id == InterviewQuestionInstance.id)
              .filter(InterviewQuestionInstance.interview_id == iv.id, AnswerVersion.version_type == "original",
                      AnswerVersion.overall_score.isnot(None))]
    d["avg_score"] = round(sum(scores) / len(scores), 2) if scores else None
    return d


@router.get("/interviews")
def list_interviews(origin: str | None = None, job_function: str | None = None, company: str | None = None,
                    lang: str | None = None, db: Session = Depends(get_db)):
    q = origin_filter(db.query(Interview), Interview, origin)
    if job_function:
        q = q.filter(Interview.job_function == job_function)
    if company:
        q = q.filter(Interview.company_name.ilike(f"%{company}%"))
    return [_iv_summary(db, iv) for iv in q.order_by(Interview.interview_date.desc().nullslast(), Interview.created_at.desc()).all()
            if lang_match(iv.language, lang)]


def _parse_date(v):
    if isinstance(v, str) and v:
        return date.fromisoformat(v[:10])
    return v or None


@router.post("/interviews")
def create_interview(data: dict = Body(...), db: Session = Depends(get_db)):
    data["interview_date"] = _parse_date(data.get("interview_date"))
    iv = Interview(data_origin=data.get("data_origin", "real"))
    apply(iv, data)
    if iv.company_name:
        co = db.query(Company).filter_by(name=iv.company_name, data_origin=iv.data_origin).first()
        if not co:
            co = Company(name=iv.company_name, industry=iv.industry, data_origin=iv.data_origin)
            db.add(co)
            db.flush()
        iv.company_id = co.id
    db.add(iv)
    db.flush()
    if data.get("transcript"):
        svc.add_transcript(db, iv, data["transcript"], None, "upload")
    # manual Q&A entry: [{question, answer, interviewer_feedback, follow_ups:[{question, answer}]}] — kept exactly as typed
    if data.get("qa"):
        items = []
        for item in data["qa"]:
            if not (item.get("question") or "").strip():
                continue
            fus = [{"question": f["question"].strip(), "answer": (f.get("answer") or "").strip()}
                   for f in item.get("follow_ups", []) or [] if (f.get("question") or "").strip()]
            items.append({"question": item["question"].strip(), "answer": (item.get("answer") or "").strip(),
                          "interviewer_feedback": (item.get("interviewer_feedback") or "").strip() or None, "follow_ups": fus})
        lines = []
        for it in items:
            lines += [f"Interviewer: {it['question']}", f"Candidate: {it['answer']}"]
            for fu in it["follow_ups"]:
                lines += [f"Interviewer: {fu['question']}", f"Candidate: {fu['answer']}"]
        tv = svc.add_transcript(db, iv, "\n".join(lines), None, "manual")
        tv.structured_qa = dumps(items)
    db.commit()
    return ser(iv)


@router.patch("/interviews/{iid}")
def update_interview(iid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    iv = db.get(Interview, iid) or _404()
    if "interview_date" in data:
        data["interview_date"] = _parse_date(data["interview_date"])
    apply(iv, data, readonly={"id", "data_origin", "created_at", "updated_at", "current_transcript_id"})
    db.commit()
    return ser(iv)


@router.delete("/interviews/{iid}")
def delete_interview(iid: str, db: Session = Depends(get_db)):
    iv = db.get(Interview, iid) or _404()
    indexing.remove_entity(db, "interview", iv.id)
    db.delete(iv)
    db.commit()
    return {"deleted": iid}


def _404():
    raise HTTPException(404, "Not found")


@router.get("/interviews/{iid}")
def interview_detail(iid: str, db: Session = Depends(get_db)):
    iv = db.get(Interview, iid) or _404()
    d = _iv_summary(db, iv)
    tv = db.get(TranscriptVersion, iv.current_transcript_id) if iv.current_transcript_id else None
    d["transcript"] = ser(tv) if tv else None
    d["transcript_versions"] = [{"id": t.id, "version": t.version, "provider": t.provider, "note": t.note, "created_at": t.created_at.isoformat()}
                                for t in db.query(TranscriptVersion).filter_by(interview_id=iv.id).order_by(TranscriptVersion.version)]
    insts = db.query(InterviewQuestionInstance).filter_by(interview_id=iv.id).order_by(InterviewQuestionInstance.order_index).all()
    out = []
    for inst in insts:
        q = db.get(Question, inst.question_id)
        versions = [ser(a) for a in db.query(AnswerVersion).filter_by(instance_id=inst.id).order_by(AnswerVersion.created_at)]
        out.append({**ser(inst), "question": ser(q) if q else None, "answers": versions})
    d["questions"] = out
    d["source_file"] = ser(db.get(SourceFile, iv.source_file_id), {"extracted_text"}) if iv.source_file_id else None
    return d


@router.post("/interviews/{iid}/transcript")
def add_transcript(iid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    """New transcript version (manual correction or re-upload). Earlier versions are retained."""
    iv = db.get(Interview, iid) or _404()
    tv = svc.add_transcript(db, iv, data.get("text", ""), data.get("segments"), data.get("provider", "corrected"), data.get("note"))
    db.commit()
    return ser(tv)


@router.post("/interviews/{iid}/transcript/{tid}/activate")
def activate_transcript(iid: str, tid: str, db: Session = Depends(get_db)):
    iv = db.get(Interview, iid) or _404()
    tv = db.get(TranscriptVersion, tid) or _404()
    iv.current_transcript_id = tv.id
    db.commit()
    return {"ok": True}


@router.post("/interviews/{iid}/upload")
async def upload_interview_file(iid: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload audio/video/transcript/document for an interview. Audio is transcribed in the background."""
    iv = db.get(Interview, iid) or _404()
    content = await file.read()
    try:
        sf = ingestion.store_upload(db, file.filename, content, category="Interview Records", data_origin=iv.data_origin,
                                    mime=file.content_type, company=iv.company_name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    iv.source_file_id = sf.id
    db.commit()
    if sf.extension in ingestion.AUDIO_EXT:
        job = ingestion.start_job(db, "transcribe", _transcribe_job, iv.id, sf.id, source_file_id=sf.id, target_type="interview",
                                  target_id=iv.id, data_origin=iv.data_origin)
        return {"source_file": ser(sf, {"extracted_text"}), "job": ser(job)}
    pieces, _meta = ingestion.extract_pieces(__import__("pathlib").Path(sf.stored_path))
    text = "\n".join(p["text"] for p in pieces)
    svc.add_transcript(db, iv, text, None, f"upload:{sf.extension}")
    sf.status = "extracted"
    db.commit()
    return {"source_file": ser(sf, {"extracted_text"}), "transcript_chars": len(text)}


def _transcribe_job(job_id: str, iid: str, sfid: str):
    ingestion._set(job_id, status="running", progress=0.2, message="Transcribing audio", external_ai=True)
    db = SessionLocal()
    try:
        iv, sf = db.get(Interview, iid), db.get(SourceFile, sfid)
        res = transcribe(__import__("pathlib").Path(sf.stored_path), iv.language)
        segs = res["segments"]
        # best-effort speaker roles: segments ending in '?' → interviewer
        for s in segs:
            s["role"] = "interviewer" if s["text"].rstrip().endswith("?") else "candidate"
            s["speaker"] = s["role"].title()
        text = "\n".join(f"{s['speaker']}: {s['text']}" for s in segs)
        svc.add_transcript(db, iv, text, segs, res["provider"], "auto-transcribed; speaker roles guessed — please verify")
        sf.status = "extracted"
        db.commit()
        ingestion._set(job_id, status="done", progress=1.0, message=f"{len(segs)} segments transcribed")
    except (AIError, Exception) as e:  # noqa: BLE001
        ingestion._set(job_id, status="failed", error=str(e))
    finally:
        db.close()


@router.post("/interviews/{iid}/process")
def process(iid: str, db: Session = Depends(get_db)):
    iv = db.get(Interview, iid) or _404()
    try:
        return svc.process_interview(db, iv)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/interviews/{iid}/evaluate")
def evaluate(iid: str, db: Session = Depends(get_db)):
    iv = db.get(Interview, iid) or _404()
    return svc.evaluate_interview(db, iv)


@router.post("/answers/{aid}/evaluate")
def evaluate_answer(aid: str, db: Session = Depends(get_db)):
    a = db.get(AnswerVersion, aid) or _404()
    inst = db.get(InterviewQuestionInstance, a.instance_id) if a.instance_id else None
    iv = db.get(Interview, inst.interview_id) if inst else None
    if inst:
        db.query(AnswerVersion).filter_by(instance_id=inst.id, version_type="ai_improved").delete()
    r = svc.evaluate_original(db, a, iv.job_function if iv else None)
    db.commit()
    return r


@router.post("/answers/{aid}/preferred")
def set_preferred(aid: str, db: Session = Depends(get_db)):
    """Mark as Final Preferred Answer: creates a *copy* with version_type=final_preferred (source kept)."""
    a = db.get(AnswerVersion, aid) or _404()
    db.query(AnswerVersion).filter_by(question_id=a.question_id, is_preferred=True).update({"is_preferred": False})
    fp = AnswerVersion(question_id=a.question_id, instance_id=a.instance_id, version_type="final_preferred", label="Final Preferred Answer",
                       text=a.text, overall_score=a.overall_score, scores=a.scores, is_preferred=True, data_origin=a.data_origin,
                       evaluator=f"copied from {a.version_type}")
    db.add(fp)
    db.commit()
    return ser(fp)


@router.post("/questions/{qid}/answers")
def add_answer_version(qid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    q = db.get(Question, qid) or _404()
    a = AnswerVersion(question_id=q.id, version_type=data.get("version_type", "manual"), label=data.get("label", "Manual draft"),
                      text=data["text"], data_origin=q.data_origin)
    db.add(a)
    db.commit()
    return ser(a)


# ───────────────────────────── Question Bank ─────────────────────────────
@router.get("/questions")
def list_questions(origin: str | None = None, category: str | None = None, subcategory: str | None = None,
                   job_function: str | None = None, competency: str | None = None, mastery: str | None = None,
                   company: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    query = origin_filter(db.query(Question), Question, origin)
    for col, v in (("category", category), ("subcategory", subcategory), ("job_function", job_function), ("mastery_status", mastery)):
        if v:
            query = query.filter(getattr(Question, col) == v)
    if q:
        query = query.filter(Question.text.ilike(f"%{q}%"))
    if competency:
        query = query.filter(Question.competencies.ilike(f'%"{competency}"%'))
    rows = query.all()
    out = []
    for x in rows:
        insts = db.query(InterviewQuestionInstance, Interview).join(Interview, InterviewQuestionInstance.interview_id == Interview.id).filter(
            InterviewQuestionInstance.question_id == x.id).all()
        companies = sorted({iv.company_name for _, iv in insts if iv.company_name})
        if company and company not in companies:
            continue
        scores = [a.overall_score for a in db.query(AnswerVersion).filter_by(question_id=x.id).filter(AnswerVersion.overall_score.isnot(None),
                                                                                                    AnswerVersion.version_type.in_(["original", "practice"]))]
        d = ser(x)
        d.update(companies=companies, appearances=len(insts), latest_score=scores[-1] if scores else None,
                 practice_count=db.query(func.count(PracticeAttempt.id)).filter_by(question_id=x.id).scalar())
        out.append(d)
    return sorted(out, key=lambda d: (-(d["appearances"] or 0), d["text"]))


@router.get("/questions/{qid}")
def question_detail(qid: str, db: Session = Depends(get_db)):
    q = db.get(Question, qid) or _404()
    d = ser(q)
    insts = db.query(InterviewQuestionInstance, Interview).join(Interview, InterviewQuestionInstance.interview_id == Interview.id).filter(
        InterviewQuestionInstance.question_id == q.id).all()
    d["appearances"] = [{"instance_id": i.id, "original_text": i.original_text, "interview_id": iv.id, "company": iv.company_name,
                         "position": iv.position, "date": iv.interview_date.isoformat() if iv.interview_date else None,
                         "is_follow_up": i.is_follow_up, "ts_start": i.ts_start, "interviewer_feedback": i.interviewer_feedback}
                        for i, iv in insts]
    d["answers"] = [ser(a) for a in db.query(AnswerVersion).filter_by(question_id=q.id).order_by(AnswerVersion.created_at)]
    d["attempts"] = [ser(a) for a in db.query(PracticeAttempt).filter_by(question_id=q.id).order_by(PracticeAttempt.created_at)]
    d["trend"] = [{"date": a["created_at"][:10], "score": a["overall_score"], "type": a["version_type"]} for a in d["answers"]
                  if a["overall_score"] is not None and a["version_type"] in ("original", "practice")]
    d["follow_ups"] = [{"text": c.original_text, "company": iv.company_name} for i, iv in insts
                       for c in db.query(InterviewQuestionInstance).filter_by(parent_instance_id=i.id)]
    d["related_cases"] = svc.related_cases_for_question(db, q)
    from ..services.retrieval import search
    d["related_frameworks"] = search(db, q.text + " " + (q.subcategory or ""), entity_types=["framework"], origin=q.data_origin, limit=3)
    d["related_metrics"] = search(db, q.text + " " + (q.subcategory or ""), entity_types=["metric"], origin=q.data_origin, limit=3)
    d["similar"] = svc.similar_questions(db, q)
    d["cluster"] = ser(db.get(QuestionCluster, q.cluster_id)) if q.cluster_id else None
    rs = db.query(ReviewSchedule).filter_by(item_type="question", item_id=q.id).first()
    d["review"] = ser(rs) if rs else None
    return d


@router.patch("/questions/{qid}")
def update_question(qid: str, data: dict = Body(...), db: Session = Depends(get_db)):
    q = db.get(Question, qid) or _404()
    apply(q, data, readonly={"id", "data_origin", "created_at", "updated_at"})
    indexing.index_question(db, q)
    db.commit()
    return ser(q)


@router.post("/questions")
def create_question(data: dict = Body(...), db: Session = Depends(get_db)):
    cls = tasks.classify_question(data["text"], data.get("job_function"))
    q = Question(text=cls["normalized"], category=data.get("category") or cls["category"], subcategory=data.get("subcategory") or cls["subcategory"],
                 question_type=cls["question_type"], job_function=data.get("job_function") or cls["job_function"],
                 competencies=dumps(data.get("competencies") or cls["competencies"]), data_origin=data.get("data_origin", "real"),
                 is_generated=data.get("is_generated", False), language=lang_detect(data["text"]))
    db.add(q)
    db.flush()
    indexing.ensure_fts()
    indexing.index_question(db, q)
    db.commit()
    return ser(q)


@router.get("/question-clusters")
def clusters(origin: str | None = None, db: Session = Depends(get_db)):
    out = []
    for c in origin_filter(db.query(QuestionCluster), QuestionCluster, origin).all():
        members = db.query(Question).filter_by(cluster_id=c.id).all()
        if len(members) < 2:
            continue
        out.append({**ser(c), "members": [{"id": m.id, "text": m.text} for m in members]})
    return sorted(out, key=lambda x: -len(x["members"]))


@router.post("/question-clusters/merge")
def merge(data: dict = Body(...), db: Session = Depends(get_db)):
    """Manually merge questions into one locked cluster: {"question_ids": [...], "name": optional}"""
    qs = [db.get(Question, i) for i in data["question_ids"]]
    qs = [q for q in qs if q]
    if len(qs) < 2:
        raise HTTPException(400, "Need at least two questions")
    cl = QuestionCluster(name=data.get("name") or qs[0].text, category=qs[0].category, locked=True, data_origin=qs[0].data_origin)
    db.add(cl)
    db.flush()
    for q in qs:
        q.cluster_id = cl.id
    db.commit()
    return ser(cl)


@router.post("/questions/{qid}/split")
def split(qid: str, db: Session = Depends(get_db)):
    """Remove a question from its cluster into its own locked cluster."""
    q = db.get(Question, qid) or _404()
    cl = QuestionCluster(name=q.text, category=q.category, locked=True, data_origin=q.data_origin)
    db.add(cl)
    db.flush()
    q.cluster_id = cl.id
    db.commit()
    return ser(cl)


@router.post("/question-clusters/recluster")
def recluster(origin: str = "real", db: Session = Depends(get_db)):
    n = svc.cluster_questions(db, origin)
    db.commit()
    return {"clusters": n}


@router.get("/taxonomy/questions")
def question_taxonomy():
    return QUESTION_CATEGORIES
