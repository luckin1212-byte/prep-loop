"""End-to-end acceptance tests (README §22.1) against an isolated temp database.

Run:  cd backend && .venv/bin/python -m pytest -q
AI_PROVIDER is forced to 'local' so tests never call external APIs.
"""
from __future__ import annotations

import io
import os
import tempfile
import time

import pytest

TMP = tempfile.mkdtemp(prefix="ci-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{TMP}/test.db"
os.environ["UPLOAD_DIR"] = f"{TMP}/uploads"
os.environ["BACKUP_DIR"] = f"{TMP}/backups"
os.environ["AI_PROVIDER"] = "local"
os.environ["EMBEDDING_PROVIDER"] = "local"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # runs startup → creates schema + seeds demo
        yield c


def wait_job(client, job_id, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = client.get(f"/api/jobs/{job_id}").json()
        if j["status"] in ("done", "failed"):
            return j
        time.sleep(0.2)
    raise AssertionError("job timed out")


def test_1_document_import(client):
    doc = (b"# Project Background\nWe launched Brightcart (real test) loyalty program to grow repeat purchase rate.\n\n"
           b"# Results\nRepeat purchase rate increased from 22% to 29% within 3 months. CAC fell by $4 per customer.\n"
           b"# Lessons\nUse cohort analysis before scaling incentives.\n")
    r = client.post("/api/import/upload", files=[("files", ("loyalty.md", io.BytesIO(doc), "text/markdown"))],
                    data={"category": "Project Experiences", "company": "Brightcart", "data_origin": "real"})
    assert r.status_code == 200, r.text
    job = wait_job(client, r.json()[0]["job"]["id"])
    assert job["status"] == "done", job
    fid = r.json()[0]["source_file"]["id"]
    detail = client.get(f"/api/import/files/{fid}").json()
    assert detail["chunks"] and detail["chunks"][0]["section"]  # provenance kept
    cands = detail["candidates"]
    kinds = {c["item_type"] for c in cands}
    assert "number" in kinds and "case" in kinds
    # review: approve the case and one number
    case_c = next(c for c in cands if c["item_type"] == "case")
    a = client.post(f"/api/import/candidates/{case_c['id']}/approve", json={"verification_status": "verified"}).json()
    num_c = next(c for c in cands if c["item_type"] == "number" and "22%" in c["title"])
    n = client.post(f"/api/import/candidates/{num_c['id']}/approve", json={"case_id": a["entity_id"]}).json()
    assert n["entity_type"] == "key_number"
    # retrieve through search
    hits = client.get("/api/search", params={"q": "loyalty repeat purchase", "origin": "real"}).json()
    assert any(h["entity_id"] == a["entity_id"] for h in hits)
    # original file preserved and read-only
    sf = client.get(f"/api/import/files/{fid}").json()
    assert not os.access(sf["stored_path"], os.W_OK)


def test_2_interview_review(client):
    transcript = ("Interviewer: Tell me about a time you led a project under ambiguity?\n"
                  "Candidate: I led the loyalty program launch at Brightcart. Because we lacked data, I first ran 12 customer interviews, "
                  "then chose a points model over discounts. As a result repeat purchase rate rose from 22% to 29%.\n"
                  "Interviewer: Why points instead of discounts?\n"
                  "Candidate: Discounts train customers to wait for deals.\n")
    iv = client.post("/api/interviews", json={"company_name": "TestCo", "position": "PM", "job_function": "Product Management",
                                              "interview_date": "2026-11-20", "transcript": transcript, "data_origin": "real"}).json()
    p = client.post(f"/api/interviews/{iv['id']}/process").json()
    assert p["instances"] == 2
    client.post(f"/api/interviews/{iv['id']}/evaluate")
    d = client.get(f"/api/interviews/{iv['id']}").json()
    main = d["questions"][0]
    assert d["questions"][1]["is_follow_up"] and d["questions"][1]["parent_instance_id"] == main["id"]
    types = {a["version_type"] for a in main["answers"]}
    assert {"original", "ai_improved"} <= types
    orig = next(a for a in main["answers"] if a["version_type"] == "original")
    assert orig["text"].startswith("I led the loyalty program")  # original preserved verbatim
    assert set(orig["scores"]) >= {"relevance", "evidence", "ownership"} and orig["evaluation"]["improved_answer"]
    # transcript correction creates a new version; old one kept
    client.post(f"/api/interviews/{iv['id']}/transcript", json={"text": transcript + "Interviewer: Thanks!", "note": "fix"})
    assert len(client.get(f"/api/interviews/{iv['id']}").json()["transcript_versions"]) == 2


def test_3_question_bank_similar(client):
    qs = client.get("/api/questions", params={"origin": "demo"}).json()
    q = next(x for x in qs if x["text"].startswith("Tell me about a time you used data"))
    assert q["appearances"] >= 2 and len(q["companies"]) >= 2
    d = client.get(f"/api/questions/{q['id']}").json()
    sims = [s for s in d["similar"] if s["same_cluster"]]
    assert any("data-driven" in s["text"] for s in sims)
    assert any(a["version_type"] == "original" for a in d["answers"]) and any(a["version_type"] == "practice" for a in d["answers"])
    assert d["related_cases"]


def test_4_case_retrieval(client):
    hits = client.post("/api/cases/retrieve", json={"query": "Which cases demonstrate stakeholder management?", "origin": "demo"}).json()
    assert hits and "Stakeholder Management" in hits[0]["why"]
    assert hits[0]["evidence_label"]


def test_5_jd_matching(client):
    jd = client.post("/api/jds", data={"company": "MarketCo", "position": "Growth PM", "data_origin": "demo",
                                       "raw_text": "Responsibilities\n- Own user acquisition and referral programs\n- Run A/B tests to improve checkout conversion\n"
                                                   "Qualifications\n- Strong SQL and cohort analysis\n- Influence stakeholders"}).json()
    pack = client.post(f"/api/jds/{jd['id']}/pack").json()
    c = pack["content"]
    assert c["requirement_matches"] and any(m.get("match_title") for m in c["requirement_matches"])
    assert c["relevant_cases"] and pack["markdown"].startswith("# Preparation Pack")
    assert client.get(f"/api/packs/{pack['id']}/export.pdf").content.startswith(b"%PDF")


def test_6_practice_socratic(client):
    qs = client.get("/api/questions", params={"origin": "demo"}).json()
    q = next(x for x in qs if x["text"].startswith("Tell me about a time you used data"))
    s = client.post("/api/practice/sessions", json={"mode": "weakness", "socratic": True, "origin": "demo", "question_id": q["id"]}).json()
    assert any(t["kind"] == "socratic" for t in s["turns"])
    s2 = client.post(f"/api/practice/sessions/{s['id']}/turn", json={"action": "think", "content": "They test data-driven decision making."}).json()
    assert s2["session"]["config"]["stage"] == 1
    r = client.post(f"/api/practice/sessions/{s['id']}/turn", json={"action": "answer", "content":
        "I owned the driver funnel; 31% completed onboarding. Because drop-off calls showed inspection was the bottleneck, I chose weekend "
        "slots over a bigger bonus. Completion rose to 52% and cost per driver fell 38%."}).json()
    fb = r["feedback"]
    assert fb["comparison"] and "previous_score" in fb["comparison"] and fb["next_exercise"]
    assert len(client.get(f"/api/questions/{q['id']}").json()["attempts"]) >= 4


def test_7_progress_analytics(client):
    before = client.get("/api/progress", params={"origin": "demo"}).json()
    n_before = sum(c["n"] for c in before["heatmap"]["cells"])
    s = client.post("/api/practice/sessions", json={"mode": "high_frequency", "socratic": False, "origin": "demo"}).json()
    client.post(f"/api/practice/sessions/{s['id']}/turn", json={"action": "answer", "content": "Short answer."})
    after = client.get("/api/progress", params={"origin": "demo"}).json()
    assert sum(c["n"] for c in after["heatmap"]["cells"]) > n_before
    assert after["trends"]["performance"] and after["patterns"]
    dash = client.get("/api/dashboard", params={"origin": "demo"}).json()
    assert dash["insights"] and all(i["origin"] == "demo" for i in dash["insights"])


def test_8_data_separation(client):
    real_before = client.get("/api/data/stats").json()
    real_counts = {t: v.get("real", 0) for t, v in real_before.items()}
    r = client.post("/api/demo/reset").json()
    assert r["created"]["interviews"] == 4
    after = client.get("/api/data/stats").json()
    assert {t: v.get("real", 0) for t, v in after.items()} == real_counts
    client.post("/api/demo/delete")
    after2 = client.get("/api/data/stats").json()
    assert all(v.get("demo", 0) == 0 for v in after2.values())
    assert {t: v.get("real", 0) for t, v in after2.items()} == real_counts
    # real knowledge still searchable, app works with zero demo data
    assert client.get("/api/search", params={"q": "loyalty", "origin": "real"}).json()
    assert client.get("/api/dashboard", params={"origin": "demo"}).json()["counts"]["interviews"] == 0
