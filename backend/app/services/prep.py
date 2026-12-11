"""JD analysis, requirement→experience matching and Preparation Pack generation (README §11)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from ..ai import tasks
from ..ai.providers import get_llm
from ..db import dumps, loads
from ..models import (AnswerVersion, Case, Framework, JobDescription, JobRequirement, KeyNumber, Metric, PreparationItem,
                      PreparationPack, Question, RequirementCaseMatch, ResearchDocument, Story, Industry)
from .retrieval import search


def analyze_jd(db: Session, jd: JobDescription) -> dict:
    data = tasks.extract_jd(jd.raw_text or "")
    jd.extracted = dumps(data)
    jd.job_function = jd.job_function or data.get("job_function")
    jd.seniority = data.get("seniority")
    db.query(JobRequirement).filter_by(jd_id=jd.id).delete()
    for r in data.get("requirements", []):
        db.add(JobRequirement(jd_id=jd.id, text=r["text"], req_type=r.get("req_type"), competency=r.get("competency"),
                              priority=r.get("priority", "medium"), data_origin=jd.data_origin))
    db.commit()
    return data


def match_requirements(db: Session, jd: JobDescription) -> list[dict]:
    reqs = db.query(JobRequirement).filter_by(jd_id=jd.id).all()
    db.query(RequirementCaseMatch).filter(RequirementCaseMatch.requirement_id.in_([r.id for r in reqs])).delete(synchronize_session=False)
    out = []
    for r in reqs:
        hits = search(db, f"{r.text} {r.competency or ''}", collections=["experience"], entity_types=["case", "story"],
                      origin=jd.data_origin, limit=3)
        best = None
        for h in hits:
            if h["score"] < 0.12:
                continue
            case_id = h["entity_id"] if h["entity_type"] == "case" else (db.get(Story, h["entity_id"]).case_id if db.get(Story, h["entity_id"]) else None)
            conf = "high" if h["score"] > 0.4 else "medium" if h["score"] > 0.25 else "low"
            m = RequirementCaseMatch(requirement_id=r.id, case_id=case_id, story_id=h["entity_id"] if h["entity_type"] == "story" else None,
                                     score=h["score"], rationale=h["why"], evidence=dumps({"snippet": h["snippet"][:400], "label": h["evidence_label"]}),
                                     confidence=conf, priority=r.priority, data_origin=jd.data_origin)
            db.add(m)
            best = best or {"requirement": r.text, "competency": r.competency, "priority": r.priority, "match_title": h["title"],
                            "entity_type": h["entity_type"], "entity_id": h["entity_id"], "case_id": case_id, "why": h["why"],
                            "evidence": h["snippet"][:300], "evidence_label": h["evidence_label"], "confidence": conf,
                            "score": h["score"]}
        out.append(best or {"requirement": r.text, "competency": r.competency, "priority": r.priority, "match_title": None,
                            "confidence": "none", "why": "No supporting record found — knowledge gap."})
    db.commit()
    return out


def build_pack(db: Session, jd: JobDescription) -> PreparationPack:
    extracted = loads(jd.extracted, {}) or analyze_jd(db, jd)
    matches = match_requirements(db, jd)
    origin = jd.data_origin
    comps = extracted.get("competencies", [])
    q_text = f"{jd.position} {jd.job_function} {' '.join(comps)} {' '.join(extracted.get('kpis', []))}"

    case_ids = []
    for m in matches:
        if m.get("case_id") and m["case_id"] not in case_ids:
            case_ids.append(m["case_id"])
    cases = [db.get(Case, cid) for cid in case_ids[:8]]
    case_section = [{"id": c.id, "title": c.title, "company": c.company_name, "verification": c.verification_status,
                     "competencies": loads(c.competencies, []), "why": next((m["why"] for m in matches if m.get("case_id") == c.id), "")}
                    for c in cases if c]

    numbers = db.query(KeyNumber).filter(KeyNumber.case_id.in_(case_ids), KeyNumber.data_origin == origin).all() if case_ids else []
    metric_hits = search(db, q_text, entity_types=["metric"], origin=origin, limit=8)
    fw_hits = search(db, q_text + " framework", entity_types=["framework"], origin=origin, limit=6)
    q_hits = search(db, q_text, entity_types=["question"], origin=origin, limit=10)
    weak = []
    for h in q_hits:
        q = db.get(Question, h["entity_id"])
        if not q:
            continue
        orig = db.query(AnswerVersion).filter_by(question_id=q.id, version_type="original").filter(AnswerVersion.overall_score.isnot(None)).all()
        if orig and min(a.overall_score for a in orig) < 3.3:
            weak.append({"id": q.id, "text": q.text, "score": min(a.overall_score for a in orig)})
    # industry context
    industry_docs = []
    if jd.company:
        industry_docs = search(db, f"{jd.company} {jd.position} industry market", entity_types=["research"], origin=origin, limit=3)

    gaps = [m for m in matches if m["confidence"] in ("none", "low")]
    new_questions = []
    for c in comps[:6]:
        new_questions.append(f"Tell me about a time you demonstrated {c.lower()} in a {jd.job_function or 'similar'} context.")
    for k in extracted.get("kpis", [])[:3]:
        new_questions.append(f"{k} dropped 10% last month. How would you investigate?")
    new_questions.append(f"Why {jd.company or 'this company'}, and why this {jd.position or 'role'}?")

    content = {
        "role_overview": {"company": jd.company, "position": jd.position, "function": jd.job_function, "seniority": jd.seniority,
                          "responsibilities": extracted.get("responsibilities", [])[:8],
                          "required_skills": extracted.get("required_skills", [])[:8],
                          "technical": extracted.get("technical_requirements", []), "kpis": extracted.get("kpis", [])},
        "company_industry_context": [{"title": h["title"], "snippet": h["snippet"][:300], "label": h["evidence_label"]} for h in industry_docs],
        "key_competencies": comps,
        "requirement_matches": matches,
        "relevant_cases": case_section,
        "metrics_to_memorize": [{"id": n.id, "label": n.label, "value": n.value, "unit": n.unit, "verification": n.verification_status}
                                for n in numbers] + [{"id": h["entity_id"], "label": h["title"], "kind": "metric_definition"} for h in metric_hits[:5]],
        "frameworks_to_review": [{"id": h["entity_id"], "title": h["title"], "label": h["evidence_label"]} for h in fw_hits],
        "historical_questions": [{"id": h["entity_id"], "text": h["title"]} for h in q_hits],
        "weak_historical_answers": weak,
        "potential_new_questions": new_questions,
        "knowledge_gaps": [{"requirement": g["requirement"], "competency": g.get("competency")} for g in gaps],
        "schedule": _schedule(jd, len(case_section), len(weak), len(gaps)),
    }
    if get_llm():
        # Optional LLM polish of the potential-questions list; evidence sections stay retrieval-based.
        data, _ = tasks._try_llm("prep_questions", "You predict interview questions for a role.",
                                 f"Role: {content['role_overview']}\nReturn JSON array of 10 likely questions.", 1500)
        if isinstance(data, list) and data:
            content["potential_new_questions"] = [str(x) for x in data][:10]
    pack = PreparationPack(jd_id=jd.id, title=f"{jd.company or 'Company'} — {jd.position or 'Role'}", content=dumps(content),
                           generator="hybrid-retrieval" + (" + llm" if get_llm() else ""), data_origin=origin)
    db.add(pack)
    db.flush()
    pack.markdown = to_markdown(pack, content)
    order = 0
    for c in case_section:
        db.add(PreparationItem(pack_id=pack.id, section="Relevant Personal Cases", ref_type="case", ref_id=c["id"],
                               title=f"Rehearse: {c['title']}", order_index=order, data_origin=origin)); order += 1
    for w in weak:
        db.add(PreparationItem(pack_id=pack.id, section="Weak Historical Answers", ref_type="question", ref_id=w["id"],
                               title=f"Re-practice: {w['text']}", order_index=order, data_origin=origin)); order += 1
    for n in content["metrics_to_memorize"]:
        if "value" in n:
            db.add(PreparationItem(pack_id=pack.id, section="Metrics to Memorize", ref_type="key_number", ref_id=n["id"],
                                   title=f"Memorize: {n['label']} = {n['value']}", order_index=order, data_origin=origin)); order += 1
    for f in fw_hits:
        db.add(PreparationItem(pack_id=pack.id, section="Frameworks to Review", ref_type="framework", ref_id=f["entity_id"],
                               title=f"Review: {f['title']}", order_index=order, data_origin=origin)); order += 1
    db.commit()
    return pack


def _schedule(jd: JobDescription, n_cases: int, n_weak: int, n_gaps: int) -> list[dict]:
    return [
        {"day": "Day 1", "tasks": ["Read role overview & company context", f"Rehearse top {min(3, n_cases)} cases (Case Recall mode)"]},
        {"day": "Day 2", "tasks": [f"Re-practice {n_weak} weak historical answers (Socratic mode)", "Memorize key numbers"]},
        {"day": "Day 3", "tasks": [f"Address {n_gaps} knowledge gaps", "Review frameworks", "Follow-up Challenge on best case"]},
        {"day": "Day before", "tasks": ["Full Mock Interview using this JD", "Prepare questions for the interviewer"]},
    ]


def to_markdown(pack: PreparationPack, c: dict) -> str:
    ro = c["role_overview"]
    L = [f"# Preparation Pack — {pack.title}", "", f"_Origin: {pack.data_origin.upper()} · Generator: {pack.generator}_", "",
         "## 1. Role Overview", f"- **Function:** {ro.get('function')}  ·  **Seniority:** {ro.get('seniority')}"]
    L += [f"- {r}" for r in ro.get("responsibilities", [])]
    if ro.get("kpis"):
        L.append(f"- **KPIs:** {', '.join(ro['kpis'])}")
    L += ["", "## 2. Company & Industry Context"] + ([f"- {x['title']} _({x['label']})_" for x in c["company_industry_context"]] or ["- No research stored yet."])
    L += ["", "## 3. Key Competencies", ", ".join(c["key_competencies"]) or "-"]
    L += ["", "## 4. Requirement → Experience Matching", "", "| Requirement | Experience | Confidence | Why |", "|---|---|---|---|"]
    for m in c["requirement_matches"]:
        L.append(f"| {m['requirement'][:90]} | {m.get('match_title') or '— gap —'} | {m['confidence']} | {(m.get('why') or '')[:80]} |")
    L += ["", "## 5. Relevant Personal Cases"] + [f"- **{x['title']}** ({x['company']}) — {x['verification']}" for x in c["relevant_cases"]]
    L += ["", "## 6. Metrics to Memorize"] + [f"- {x['label']}" + (f": **{x['value']} {x.get('unit') or ''}** ({x['verification']})" if "value" in x else "")
                                              for x in c["metrics_to_memorize"]]
    L += ["", "## 7. Frameworks to Review"] + [f"- {x['title']} _({x['label']})_" for x in c["frameworks_to_review"]]
    L += ["", "## 8. Relevant Historical Questions"] + [f"- {x['text']}" for x in c["historical_questions"]]
    L += ["", "## 9. Weak Historical Answers"] + ([f"- {x['text']} (score {x['score']:.1f})" for x in c["weak_historical_answers"]] or ["- None"])
    L += ["", "## 10. Potential New Questions"] + [f"- {x}" for x in c["potential_new_questions"]]
    L += ["", "## 11. Knowledge Gaps"] + ([f"- {g['requirement']}" for g in c["knowledge_gaps"]] or ["- None"])
    L += ["", "## 12. Recommended Preparation Schedule"]
    for d in c["schedule"]:
        L.append(f"- **{d['day']}:** " + "; ".join(d["tasks"]))
    return "\n".join(L)
