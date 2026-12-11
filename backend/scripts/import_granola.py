"""Import one Granola interview from a JSON spec as REAL data. Can be driven by a scheduled agent that reads your Granola notes.

    cd backend && .venv/bin/python scripts/import_granola.py --groups                      # list existing question groups
    cd backend && .venv/bin/python scripts/import_granola.py --imported                    # Granola IDs already imported
    cd backend && .venv/bin/python scripts/import_granola.py ../data/imports/granola/<id>.json [--dry-run]

Spec (JSON):
{
  "source": {"granola_id": "not_…", "url": "…", "title": "…", "date": "YYYY-MM-DD", "total_chars": 8768},
  "interview": {"company_name": "…", "position": "…", "stage": "Round 1 (HR)", "language": "en",
                "interviewer": "…", "industry": "…", "job_function": "…"},
  "transcript": "<verbatim Granola transcript, exactly as returned>",
  "summary": "<Granola AI summary, optional>",
  "qa": [{"q_turns": [0], "q_from": "Tell me about yourself.", "a_turns": [1, 2],
          "group": "<exact existing group name or null>", "case": "<exact case title or null>",
          "clar_turns": [], "fus": [{"q_turns": [5], "a_turns": [6]}]}],
  "discrepancies": ["…"],
  "auto": true
}
Turns are the transcript split on blank lines, numbered from 0. q_from (optional) must be an exact substring of the joined question
turns; the question starts there (to drop small talk before it). Text is never reworded: everything is cut from the transcript.

Safety: offline (local AI), DB backup first, refuses duplicates (marker [import:granola:<id>]), checks the transcript length against
total_chars, keeps every existing question group exactly as it was, never scores anything. Auto imports are marked "needs review" in the app.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

os.environ["AI_PROVIDER"] = "local"
os.environ["EMBEDDING_PROVIDER"] = "local"
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

from app.db import SessionLocal, dumps  # noqa: E402
from app.models import (AnswerVersion, Case, Company, Interview, InterviewQuestionInstance, Question,  # noqa: E402
                        QuestionCluster, Relation)
from app.services import indexing  # noqa: E402
from app.services import interviews as svc  # noqa: E402

ORIGIN = "real"
FILLER = {"Mm-hmm.", "Mhm.", "Yeah.", "Okay.", "Uh-huh.", "Right.", "Sure.", "Got it."}
PENDING = "[auto-import: needs review]"
MARK = "[import:granola:{}]"


def backup() -> Path:
    """Copy the SQLite database to data/backups/ before writing."""
    import sqlite3
    from datetime import datetime
    from app.db import engine
    db_path = Path(engine.url.database)
    dst = db_path.parent / "backups" / f"before_import_{datetime.now():%Y%m%d_%H%M%S}.db"
    dst.parent.mkdir(parents=True, exist_ok=True)
    src, out = sqlite3.connect(db_path), sqlite3.connect(dst)
    src.backup(out)
    out.close(), src.close()
    return dst


def fail(msg: str):
    sys.exit(f"ERROR: {msg}")


def build(spec: dict):
    turns = spec["transcript"].split("\n\n")
    exp = spec["source"].get("total_chars")
    if exp and len(spec["transcript"]) != exp:
        fail(f"transcript length {len(spec['transcript'])} != Granola total_chars {exp}: not verbatim, re-copy it")

    def body(i):
        if not 0 <= i < len(turns):
            fail(f"turn {i} out of range (0–{len(turns) - 1})")
        return turns[i].split(": ", 1)[1] if ": " in turns[i] else turns[i]

    def me(i):  # the candidate's own speech (Granola: Microphone, or a named speaker the spec says is me)
        return turns[i].startswith(tuple(spec.get("my_labels", ["Microphone"])))

    def answer(idx):
        out = [body(i) for i in idx if me(i) and body(i).strip() not in FILLER]
        return "\n".join(out)

    def question(it):
        t = " ".join(body(i) for i in it["q_turns"])
        if it.get("q_from"):
            if it["q_from"] not in t:
                fail(f"q_from not found verbatim in turns {it['q_turns']}: {it['q_from']!r}")
            t = t[t.index(it["q_from"]):]
        return t.strip()

    items = []
    for it in spec["qa"]:
        fus = [{"question": question(f), "answer": answer(f.get("a_turns", []))} for f in it.get("fus", [])]
        clar = "\n".join(body(i) for i in it.get("clar_turns", []))
        items.append({"question": question(it), "answer": answer(it.get("a_turns", [])), "clarifications": clar or None,
                      "follow_ups": fus})
    return items


def run(path: Path, dry: bool):
    spec = json.loads(path.read_text())
    items = build(spec)
    src, ivs = spec["source"], spec["interview"]
    db = SessionLocal()
    marker = MARK.format(src["granola_id"])
    if db.query(Interview).filter(Interview.notes.contains(marker)).first():
        print(f"SKIP already imported: {src['granola_id']}")
        return
    clusters = {c.name: c for c in db.query(QuestionCluster).filter_by(data_origin=ORIGIN, locked=True)}
    for it in spec["qa"]:
        if it.get("group") and it["group"] not in clusters:
            fail(f"unknown group {it['group']!r} (see --groups); use null for a new question")
        if it.get("case") and not db.query(Case).filter_by(title=it["case"], data_origin=ORIGIN).first():
            fail(f"unknown case {it['case']!r}")
    if dry:
        for x in items:
            print("Q:", x["question"][:80], "\n  A:", (x["answer"] or "—")[:80].replace("\n", " / "))
            for f in x["follow_ups"]:
                print("   ↳", f["question"][:60], "|", (f["answer"] or "—")[:40].replace("\n", " / "))
        return

    print("backup:", backup())
    before = {x.id: x.cluster_id for x in db.query(Question).filter_by(data_origin=ORIGIN)}
    notes = ["Imported from Granola (verbatim transcript; may contain speech-recognition errors).", f"Granola note: {src.get('url', '')}"]
    if spec.get("discrepancies"):
        notes += ["", "⚠️ Conflicting figures (kept as said, none chosen automatically):"] + [f"- {d}" for d in spec["discrepancies"]]
    if spec.get("auto"):
        notes += ["", f"{PENDING} Imported automatically: check the company, round and question split, then click “Looks right”."]
    notes += ["", marker]
    summary = f"(Granola AI summary — not verbatim, for reference only)\n{spec['summary']}" if spec.get("summary") else None
    iv = Interview(data_origin=ORIGIN, interview_date=date.fromisoformat(src["date"]), notes="\n".join(notes), summary=summary,
                   outcome="pending", **{k: ivs.get(k) for k in ("company_name", "position", "stage", "language", "interviewer",
                                                                  "industry", "job_function")})
    co = db.query(Company).filter_by(name=iv.company_name, data_origin=ORIGIN).first()
    if not co:
        co = Company(name=iv.company_name, industry=iv.industry, data_origin=ORIGIN)
        db.add(co)
        db.flush()
    iv.company_id = co.id
    db.add(iv)
    db.flush()
    tv = svc.add_transcript(db, iv, spec["transcript"], None, "granola", note=f"Granola transcript · {src.get('title', '')}")
    tv.structured_qa = dumps(items)
    db.flush()
    svc.process_interview(db, iv)  # commits; offline; no evaluation

    for qid, cid in before.items():  # keep every existing group exactly as it was
        db.get(Question, qid).cluster_id = cid
    insts = db.query(InterviewQuestionInstance).filter_by(interview_id=iv.id).order_by(InterviewQuestionInstance.order_index).all()
    for i in insts:
        if i.question_id not in before:
            db.get(Question, i.question_id).cluster_id = None
    db.flush()
    db.query(QuestionCluster).filter(QuestionCluster.data_origin == ORIGIN, QuestionCluster.locked.is_(False)).delete(
        synchronize_session=False)
    for inst, it in zip([i for i in insts if not i.is_follow_up], spec["qa"]):
        q = db.get(Question, inst.question_id)
        if it.get("group") and q.id not in before:
            q.cluster_id = clusters[it["group"]].id
        if it.get("case"):
            case = db.query(Case).filter_by(title=it["case"], data_origin=ORIGIN).first()
            if not db.query(Relation).filter_by(src_type="question", src_id=q.id, dst_type="case", dst_id=case.id).first():
                db.add(Relation(src_type="question", src_id=q.id, rel="answered_with", dst_type="case", dst_id=case.id,
                                data_origin=ORIGIN))
    for inst in insts:
        a = db.query(AnswerVersion).filter_by(instance_id=inst.id, version_type="original").first()
        if a:
            a.label = "Granola transcript (may contain recognition errors)"
        indexing.index_question(db, db.get(Question, inst.question_id))
    db.commit()
    n_main = sum(1 for i in insts if not i.is_follow_up)
    print(f"IMPORTED {src['granola_id']} → interview {iv.id}: {iv.company_name} {iv.stage}, {n_main} questions, {len(insts) - n_main} follow-ups")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--groups" in args:
        db = SessionLocal()
        for c in db.query(QuestionCluster).filter_by(data_origin=ORIGIN, locked=True).order_by(QuestionCluster.name):
            print(c.name)
        print("\nCASES:")
        for c in db.query(Case).filter_by(data_origin=ORIGIN).order_by(Case.title):
            print(c.title)
    elif "--imported" in args:
        import re
        db = SessionLocal()
        for iv in db.query(Interview).filter(Interview.notes.contains("[import:granola:")):
            print(re.search(r"\[import:granola:([^\]]+)\]", iv.notes).group(1), iv.company_name, iv.stage)
    elif args:
        run(Path(args[0]), "--dry-run" in args)
    else:
        print(__doc__)
