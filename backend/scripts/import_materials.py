"""Import organised interview materials (data/imports/<name>_cases.py + <name>_interviews.py) as REAL data.

    cd backend && .venv/bin/python scripts/import_materials.py materials_2026_12

- Runs fully offline: AI_PROVIDER / EMBEDDING_PROVIDER are forced to local, nothing is sent to any external API.
- Backs up the database first (data/backups/).
- Refuses to run twice: aborts if an interview from the same source already exists.
- Does not auto-score anything: imported answers are summaries / notes, not verbatim answers.
"""
from __future__ import annotations

import os
import runpy
import shutil
import sys
from datetime import datetime
from pathlib import Path

os.environ["AI_PROVIDER"] = "local"
os.environ["EMBEDDING_PROVIDER"] = "local"
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.ai import tasks  # noqa: E402
from app.db import SessionLocal, dumps  # noqa: E402
from app.lang import detect  # noqa: E402
from app.models import (Achievement, AnswerVersion, Case, Company, Interview, InterviewQuestionInstance, Question,  # noqa: E402
                        QuestionCluster, Relation)
from app.services import indexing  # noqa: E402
from app.services import interviews as svc  # noqa: E402

ORIGIN = "real"
CASE_FIELDS = ["title", "company_name", "industry", "project_date", "category", "business_context", "problem", "objective", "kpis",
               "my_role", "ownership", "ownership_type", "research", "hypothesis", "strategy", "alternatives", "execution", "challenges",
               "decisions", "results", "lessons", "story_zh", "story_en"]


def backup():
    db_path = ROOT / "data" / "career_intelligence.db"
    dst = ROOT / "data" / "backups" / f"before_import_{datetime.now():%Y%m%d_%H%M%S}.db"
    dst.parent.mkdir(parents=True, exist_ok=True)
    import sqlite3
    src = sqlite3.connect(db_path)
    out = sqlite3.connect(dst)
    src.backup(out)
    out.close(), src.close()
    return dst


def norm(text: str) -> str:
    return tasks.normalize_question(text)


def main(name: str):
    cases_mod = runpy.run_path(str(ROOT / "data" / "imports" / f"{name}_cases.py"))
    ivs_mod = runpy.run_path(str(ROOT / "data" / "imports" / f"{name}_interviews.py"))
    db = SessionLocal()
    marker = f"[import:{name}]"
    if db.query(Interview).filter(Interview.notes.contains(marker)).first():
        sys.exit(f"Already imported ({marker}). Restore a backup first if you want to re-import.")
    print("Backup:", backup())
    from app.db import Base, engine
    from app.migrations import run_migrations
    Base.metadata.create_all(engine)
    run_migrations(engine)  # adds new nullable columns (story_zh, story_en, question language…)
    indexing.ensure_fts()

    # ── cases ──
    case_ids: dict[str, str] = {}
    n_real = db.query(Case).filter_by(data_origin=ORIGIN).count()
    for i, c in enumerate(cases_mod["CASES"], start=1):
        case = Case(data_origin=ORIGIN, verification_status="unverified", code=f"C-{n_real + i:03d}",
                    competencies=dumps(c.get("competencies", [])), job_functions=dumps(c.get("job_functions", [])), tags=dumps(c.get("tags", [])),
                    keywords=dumps(["⚠️ 含内部会议细节，只保存在本机，不要外传"] if c.get("sensitive") else []),
                    **{f: c.get(f) for f in CASE_FIELDS})
        db.add(case)
        db.flush()
        case_ids[c["key"]] = case.id
        for a in c.get("achievements", []):
            note = a.get("note")
            risky = bool(a.get("conflict_group")) or "编的" in (note or "")
            db.add(Achievement(case_id=case.id, statement=a["statement"], value=a.get("value"), data_origin=ORIGIN,
                               initiative_status=a.get("initiative_status"), contribution_type=a.get("contribution_type"),
                               verification_status="requires_verification" if risky else "unverified",
                               conflict_group=f"{name}:{a['conflict_group']}" if a.get("conflict_group") else None,
                               source_ref=dumps({"source": a.get("source"), "note": note})))
        indexing.index_case(db, case)
    db.flush()

    groups: dict[str, list[str]] = {}
    group_cat: dict[str, tuple] = {}
    all_qids: set[str] = set()

    def classify(q: Question, it: dict):
        if it.get("cat"):
            q.category, q.subcategory = it["cat"], it.get("sub")
        all_qids.add(q.id)
        if it.get("group"):
            groups.setdefault(it["group"], [])
            if q.id not in groups[it["group"]]:
                groups[it["group"]].append(q.id)
            group_cat.setdefault(it["group"], (q.category, q.subcategory))
        for ck in it.get("cases", []) or []:
            if not db.query(Relation).filter_by(src_type="question", src_id=q.id, dst_type="case", dst_id=case_ids[ck]).first():
                db.add(Relation(src_type="question", src_id=q.id, rel="answered_with", dst_type="case", dst_id=case_ids[ck],
                                data_origin=ORIGIN))
        for label, text in it.get("prep", []) or []:
            db.add(AnswerVersion(question_id=q.id, version_type="prep", label=label, text=text, data_origin=ORIGIN))

    # ── interviews ──
    for spec in ivs_mod["INTERVIEWS"]:
        notes = (spec.get("notes") or "").strip()
        notes += f"\n\n来源：{spec['source']}\n{marker}"
        iv = Interview(data_origin=ORIGIN, company_name=spec["company_name"], position=spec.get("position"), stage=spec.get("stage"),
                       language=spec["language"], job_function=spec.get("job_function"), industry=spec.get("industry"),
                       interviewer=spec.get("interviewer"), notes=notes, outcome=spec.get("outcome"))
        co = db.query(Company).filter_by(name=iv.company_name, data_origin=ORIGIN).first()
        if not co:
            co = Company(name=iv.company_name, industry=iv.industry, data_origin=ORIGIN)
            db.add(co)
            db.flush()
        iv.company_id = co.id
        db.add(iv)
        db.flush()
        items, lines = [], []
        for it in spec["qa"]:
            fus = [{"question": f["q"], "answer": f.get("a") or ""} for f in it.get("fus", []) or []]
            items.append({"question": it["q"], "answer": it.get("a") or "", "interviewer_feedback": it.get("fb"), "follow_ups": fus})
            lines += [f"Interviewer: {it['q']}", f"Candidate: {it.get('a') or ''}"]
            for f in fus:
                lines += [f"Interviewer: {f['question']}", f"Candidate: {f['answer']}"]
        tv = svc.add_transcript(db, iv, "\n".join(lines), None, "manual", note=f"整理自 {spec['source']}")
        tv.structured_qa = dumps(items)
        db.flush()
        svc.process_interview(db, iv)  # commits; offline classifier; no evaluation

        insts = db.query(InterviewQuestionInstance).filter_by(interview_id=iv.id).order_by(InterviewQuestionInstance.order_index).all()
        k = 0
        for it in spec["qa"]:
            main = insts[k]
            k += 1
            q = db.get(Question, main.question_id)
            classify(q, it)
            _label_and_review(db, main, it)
            for f in it.get("fus", []) or []:
                fi = insts[k]
                k += 1
                fq = db.get(Question, fi.question_id)
                fq.category, fq.subcategory = q.category, q.subcategory
                all_qids.add(fq.id)
                _label_and_review(db, fi, f)
        db.flush()

    # ── prep-only questions ──
    for it in ivs_mod["PREP"]:
        text = norm(it["q"])
        q = db.query(Question).filter_by(text=text, data_origin=ORIGIN).first()
        if not q:
            q = Question(text=text, category=it.get("cat"), subcategory=it.get("sub"), question_type="general", times_asked=0,
                         data_origin=ORIGIN, language=detect(it["q"]), competencies=dumps([]))
            db.add(q)
            db.flush()
        classify(q, {**it, "prep": it["answers"]})
        indexing.index_question(db, q)

    # ── groups → locked clusters; everything else un-clustered ──
    db.flush()
    grouped = {qid for ids in groups.values() for qid in ids}
    for qid in all_qids - grouped:
        db.get(Question, qid).cluster_id = None
    db.flush()
    db.query(QuestionCluster).filter(QuestionCluster.data_origin == ORIGIN, QuestionCluster.locked.is_(False)).delete(
        synchronize_session=False)
    names = ivs_mod["GROUP_NAMES"]
    for g, ids in groups.items():
        cat, _ = group_cat[g]
        cl = QuestionCluster(name=names.get(g, g), category=cat, locked=True, data_origin=ORIGIN, description=g)
        db.add(cl)
        db.flush()
        for qid in ids:
            db.get(Question, qid).cluster_id = cl.id
    db.commit()

    n_iv = db.query(Interview).filter(Interview.notes.contains(marker)).count()
    print(f"Imported {n_iv} interviews, {len(all_qids)} questions, {len(groups)} question groups, {len(case_ids)} cases.")
    print("By language:", {l: db.query(Interview).filter(Interview.notes.contains(marker), Interview.language == l).count()
                           for l in ("zh", "en", "mixed")})
    db.close()


def _label_and_review(db, inst: InterviewQuestionInstance, it: dict):
    orig = db.query(AnswerVersion).filter_by(instance_id=inst.id, version_type="original").first()
    if orig and it.get("label"):
        orig.label = it["label"]
    for label, text in it.get("review", []) or []:
        db.add(AnswerVersion(question_id=inst.question_id, instance_id=inst.id, version_type="external_review", label=label, text=text,
                             data_origin=ORIGIN))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "materials_2026_12")
