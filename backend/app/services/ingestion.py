"""Document ingestion pipeline (README §14.3).

upload → metadata + sha256 (duplicate detection) → original stored read-only →
text/table/slide extraction with provenance → chunk + embed (index) →
candidate extraction (cases, metrics, numbers, frameworks, questions) → human review.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import threading
import traceback
from pathlib import Path

from sqlalchemy.orm import Session

from ..ai.providers import AIError, get_llm, transcribe
from ..config import settings
from ..db import SessionLocal, dumps, loads, utcnow
from ..models import (ExtractionCandidate, Framework, IngestionJob, Metric, SourceFile)
from . import indexing

AUDIO_EXT = {".mp3", ".wav", ".m4a", ".mp4"}
TEXT_EXT = {".txt", ".md", ".markdown", ".html", ".htm", ".csv"}
SUPPORTED = AUDIO_EXT | TEXT_EXT | {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls"}


# ───────────────────────────── storage ─────────────────────────────
def store_upload(db: Session, filename: str, content: bytes, *, category: str | None, data_origin: str = "real",
                 mime: str | None = None, **meta) -> SourceFile:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type {ext}. Supported: {', '.join(sorted(SUPPORTED))}")
    sha = hashlib.sha256(content).hexdigest()
    dup = db.query(SourceFile).filter_by(sha256=sha).first()
    sf = SourceFile(filename=filename, extension=ext, size_bytes=len(content), sha256=sha, category=category,
                    mime_type=mime, data_origin=data_origin, status="uploaded", duplicate_of=dup.id if dup else None,
                    title=meta.get("title") or Path(filename).stem, company=meta.get("company"), project=meta.get("project"),
                    doc_date=meta.get("doc_date"))
    db.add(sf)
    db.flush()
    folder = settings.upload_dir / sf.id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / re.sub(r"[^\w.\- 一-鿿]", "_", filename)
    path.write_bytes(content)
    os.chmod(path, stat.S_IRUSR | stat.S_IRGRP)  # originals are read-only
    sf.stored_path = str(path)
    db.commit()
    return sf


# ───────────────────────────── extraction ─────────────────────────────
def _html_to_text(s: str) -> str:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"[ \t]+", " ", s)


def extract_pieces(path: Path) -> tuple[list[dict], dict]:
    """Return provenance-tagged text pieces [{text, page|sheet|cell_range|section|ts_start}] and file meta."""
    ext = path.suffix.lower()
    pieces: list[dict] = []
    meta: dict = {}
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        meta["page_count"] = len(reader.pages)
        for i, page in enumerate(reader.pages, 1):
            t = (page.extract_text() or "").strip()
            for c in indexing.chunk_text(t):
                pieces.append({"text": c, "page": i})
    elif ext == ".docx":
        import docx

        d = docx.Document(str(path))
        section, buf = None, []

        def flush():
            if buf:
                for c in indexing.chunk_text("\n".join(buf)):
                    pieces.append({"text": c, "section": section})
                buf.clear()

        for p in d.paragraphs:
            if p.style is not None and p.style.name.lower().startswith("heading") and p.text.strip():
                flush()
                section = p.text.strip()
            elif p.text.strip():
                buf.append(p.text.strip())
        flush()
        for ti, table in enumerate(d.tables, 1):
            rows = [" | ".join(c.text.strip() for c in r.cells) for r in table.rows]
            for c in indexing.chunk_text("\n".join(rows)):
                pieces.append({"text": c, "section": f"Table {ti}"})
    elif ext == ".pptx":
        from pptx import Presentation

        prs = Presentation(str(path))
        meta["slide_count"] = len(prs.slides)
        for i, slide in enumerate(prs.slides, 1):
            texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    texts.append(shape.text_frame.text)
                if getattr(shape, "has_table", False) and shape.has_table:
                    for r in shape.table.rows:
                        texts.append(" | ".join(c.text for c in r.cells))
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                texts.append("Notes: " + slide.notes_slide.notes_text_frame.text)
            t = "\n".join(x for x in texts if x.strip())
            title = slide.shapes.title.text if slide.shapes.title is not None and slide.shapes.title.has_text_frame else None
            if t.strip():
                pieces.append({"text": t[:4000], "page": i, "section": title})
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        from openpyxl.utils import get_column_letter

        wb = load_workbook(str(path), data_only=True, read_only=True)
        meta["sheets"] = wb.sheetnames
        for ws in wb.worksheets:
            rows, start = [], None
            for r_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
                vals = ["" if v is None else str(v) for v in row]
                if not any(vals):
                    continue
                start = start or r_idx
                rows.append((r_idx, " | ".join(vals).rstrip(" |")))
                if len(rows) >= 40:
                    ncols = max(len(v.split(" | ")) for _, v in rows)
                    pieces.append({"text": "\n".join(v for _, v in rows), "sheet": ws.title,
                                   "cell_range": f"A{start}:{get_column_letter(max(1, ncols))}{r_idx}"})
                    rows, start = [], None
            if rows:
                ncols = max(len(v.split(" | ")) for _, v in rows)
                pieces.append({"text": "\n".join(v for _, v in rows), "sheet": ws.title,
                               "cell_range": f"A{start}:{get_column_letter(max(1, ncols))}{rows[-1][0]}"})
    elif ext in (".csv",):
        import csv

        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            rows = list(csv.reader(f))
        for i in range(0, len(rows), 40):
            block = rows[i:i + 40]
            pieces.append({"text": "\n".join(" | ".join(r) for r in block), "sheet": "csv", "cell_range": f"rows {i + 1}-{i + len(block)}"})
    elif ext in (".txt", ".md", ".markdown"):
        t = path.read_text(encoding="utf-8", errors="replace")
        section = None
        for block in re.split(r"\n(?=#{1,3} )", t):
            m = re.match(r"#{1,3} (.+)", block)
            if m:
                section = m.group(1).strip()
            for c in indexing.chunk_text(block):
                pieces.append({"text": c, "section": section})
    elif ext in (".html", ".htm"):
        for c in indexing.chunk_text(_html_to_text(path.read_text(encoding="utf-8", errors="replace"))):
            pieces.append({"text": c})
    elif ext in (".doc", ".ppt", ".xls"):
        raise ValueError(f"Legacy {ext} files: please re-save as {ext}x (the original is kept unchanged).")
    elif ext in AUDIO_EXT:
        res = transcribe(path)
        meta["transcription_provider"] = res["provider"]
        meta["segments"] = res["segments"]
        buf, start = [], None
        for s in res["segments"]:
            start = start if start is not None else s["start"]
            buf.append(s["text"])
            if sum(len(b) for b in buf) > 800:
                pieces.append({"text": " ".join(buf), "ts_start": start, "ts_end": s["end"]})
                buf, start = [], None
        if buf:
            pieces.append({"text": " ".join(buf), "ts_start": start})
    return pieces, meta


# ───────────────────────────── candidate extraction ─────────────────────────────
_NC = r"(?:[^.\n]|\.(?=\d))"  # any char except sentence-ending period / newline (decimals allowed)
NUMBER_CTX = re.compile(
    rf"({_NC}{{0,90}}?(?:\$\s?\d[\d,.]*\s?(?:k|m|mm|million|billion)?|\d[\d,.]*\s?(?:%|percent|x\b|k\b|m\b|bps|users|drivers|riders|orders)){_NC}{{0,90}})",
    re.I)
QUESTION_RE = re.compile(r"([A-Z][^?\n]{15,200}\?)")


def extract_candidates_heuristic(db: Session, sf: SourceFile, pieces: list[dict]) -> list[ExtractionCandidate]:
    cands: list[ExtractionCandidate] = []
    metric_names = {(m.abbreviation or m.name).lower(): m for m in db.query(Metric).filter_by(data_origin="demo").all()} | {
        (m.abbreviation or m.name).lower(): m for m in db.query(Metric).filter_by(data_origin="real").all()}
    fw_names = {f.name.lower(): f for f in db.query(Framework).all()}
    seen_nums, seen_metrics, seen_fw, seen_q = set(), set(), set(), set()
    for p in pieces:
        prov = {k: p.get(k) for k in ("page", "section", "sheet", "cell_range", "ts_start") if p.get(k) is not None}
        t = p["text"]
        for m in NUMBER_CTX.finditer(t):
            ctx = m.group(1).strip()
            if ctx in seen_nums or len(ctx) < 12:
                continue
            seen_nums.add(ctx)
            val = re.search(r"\$?\s?\d[\d,.]*\s?(?:%|x|k|m|mm|million|billion|bps)?", ctx)
            cands.append(ExtractionCandidate(source_file_id=sf.id, item_type="number", title=ctx[:200],
                                             payload=dumps({"label": ctx, "value": val.group(0).strip() if val else "", "context": t[:400]}),
                                             confidence=0.4, provenance=dumps(prov), extractor="heuristic", data_origin=sf.data_origin))
        low = t.lower()
        for name, m in metric_names.items():
            if len(name) >= 3 and re.search(rf"\b{re.escape(name)}\b", low) and name not in seen_metrics:
                seen_metrics.add(name)
                cands.append(ExtractionCandidate(source_file_id=sf.id, item_type="metric", title=m.name,
                                                 payload=dumps({"metric_id": m.id, "name": m.name, "context": t[:400]}),
                                                 confidence=0.6, provenance=dumps(prov), extractor="heuristic", data_origin=sf.data_origin))
        for name, f in fw_names.items():
            if len(name) >= 3 and re.search(rf"\b{re.escape(name)}\b", low) and name not in seen_fw:
                seen_fw.add(name)
                cands.append(ExtractionCandidate(source_file_id=sf.id, item_type="framework", title=f.name,
                                                 payload=dumps({"framework_id": f.id, "name": f.name, "context": t[:400]}),
                                                 confidence=0.5, provenance=dumps(prov), extractor="heuristic", data_origin=sf.data_origin))
        for q in QUESTION_RE.findall(t):
            if q not in seen_q and len(seen_q) < 40:
                seen_q.add(q)
                cands.append(ExtractionCandidate(source_file_id=sf.id, item_type="question", title=q.strip(),
                                                 payload=dumps({"question": q.strip()}), confidence=0.45, provenance=dumps(prov),
                                                 extractor="heuristic", data_origin=sf.data_origin))
    # A case candidate per project/experience-type document, pre-filled from section headings.
    if sf.category in ("Project Experiences", "Marketing & Growth", "Product Management", "Sales & Business",
                       "Data & Analytics", "Presentations & Reports"):
        sections = {}
        for p in pieces:
            key = (p.get("section") or "").lower()
            for field, kws in {"business_context": ["background", "context", "overview"], "problem": ["problem", "challenge"],
                               "objective": ["objective", "goal"], "strategy": ["strategy", "approach", "solution"],
                               "execution": ["execution", "implementation", "plan"], "results": ["result", "impact", "outcome"],
                               "lessons": ["lesson", "learning", "takeaway"]}.items():
                if any(k in key for k in kws):
                    sections[field] = (sections.get(field, "") + "\n" + p["text"]).strip()[:3000]
        if not sections and pieces:
            sections["business_context"] = pieces[0]["text"][:1500]
        cands.append(ExtractionCandidate(source_file_id=sf.id, item_type="case", title=sf.title or sf.filename,
                                         payload=dumps({"title": sf.title or sf.filename, "company_name": sf.company,
                                                        **sections}),
                                         confidence=0.3, provenance=dumps({"document": sf.filename}), extractor="heuristic",
                                         data_origin=sf.data_origin))
    return cands


def extract_candidates_llm(sf: SourceFile, pieces: list[dict]) -> list[ExtractionCandidate] | None:
    llm = get_llm()
    if not llm:
        return None
    numbered = "\n".join(f"<piece id={i} prov={json.dumps({k: v for k, v in p.items() if k != 'text'})}>\n{p['text']}\n</piece>"
                         for i, p in enumerate(pieces[:120]))
    try:
        data = llm.complete_json(
            "extract_candidates",
            "You extract structured career knowledge from a user's own documents for later human review. Copy facts exactly; "
            "never infer numbers. Mark ownership only when the text states it.",
            f"Document category: {sf.category}\n{numbered}\n\nReturn a JSON array of items: "
            "{\"item_type\": case|number|metric|framework|question|research_fact, \"title\": str, \"piece_id\": int, "
            "\"confidence\": 0-1, \"payload\": {...}} where case payload uses keys business_context, problem, objective, kpis, "
            "my_role, ownership, ownership_type(individual|team|company|unclear), strategy, execution, results, lessons, "
            "competencies; number payload uses label, value, unit, period, geography, contribution_type, initiative_status "
            "(proposed|implemented|experimentally_validated|estimated); research_fact payload uses statement, value, publication_date.",
            16000,
        )
    except AIError:
        return None
    out = []
    for it in data if isinstance(data, list) else []:
        pid = it.get("piece_id")
        prov = {k: v for k, v in (pieces[pid] if isinstance(pid, int) and 0 <= pid < len(pieces) else {}).items() if k != "text"}
        out.append(ExtractionCandidate(source_file_id=sf.id, item_type=it.get("item_type", "number"), title=str(it.get("title", ""))[:500],
                                       payload=dumps(it.get("payload", {})), confidence=float(it.get("confidence", 0.5)),
                                       provenance=dumps(prov), extractor=f"{llm.name}:{llm.model}", data_origin=sf.data_origin))
    return out


def flag_conflicts(db: Session, sf: SourceFile, cands: list[ExtractionCandidate]):
    """Numbers whose label overlaps an existing key number but whose value differs → conflict note (never auto-resolved)."""
    from ..models import KeyNumber

    existing = db.query(KeyNumber).all()
    for c in cands:
        if c.item_type != "number":
            continue
        p = loads(c.payload, {})
        lab = set(re.findall(r"[a-z]{4,}", (p.get("label") or "").lower()))
        for k in existing:
            klab = set(re.findall(r"[a-z]{4,}", k.label.lower()))
            if lab and klab and len(lab & klab) / len(klab) > 0.6 and p.get("value") and p["value"] != k.value:
                c.conflict_note = f"Possible conflict with stored number '{k.label}' = {k.value} (source: {k.source or 'n/a'}). Both values preserved."


# ───────────────────────────── job runner ─────────────────────────────
def _set(job_id: str, **kw):
    db = SessionLocal()
    try:
        job = db.get(IngestionJob, job_id)
        for k, v in kw.items():
            setattr(job, k, v)
        db.commit()
    finally:
        db.close()


def run_extraction_job(job_id: str, source_file_id: str):
    _set(job_id, status="running", progress=0.1, message="Extracting text")
    db = SessionLocal()
    try:
        sf = db.get(SourceFile, source_file_id)
        sf.status = "processing"
        db.commit()
        pieces, meta = extract_pieces(Path(sf.stored_path))
        sf.extracted_text = "\n\n".join(p["text"] for p in pieces)
        sf.text_chars = len(sf.extracted_text)
        sf.page_count = meta.get("page_count") or meta.get("slide_count")
        sf.meta = dumps({k: v for k, v in meta.items() if k != "segments"})
        db.commit()
        _set(job_id, progress=0.45, message=f"Indexing {len(pieces)} chunks")
        indexing.ensure_fts()
        collection = "interview" if sf.category == "Interview Records" else "professional" if sf.category == "Industry Research" else "experience"
        indexing.index_entity(db, entity_type="source_file", entity_id=sf.id, collection=collection, title=sf.title or sf.filename,
                              body="", meta={"category": sf.category, "company": sf.company, "filename": sf.filename,
                                             "verification": "requires_verification"},
                              data_origin=sf.data_origin, source_file_id=sf.id, provenance=pieces)
        db.commit()
        _set(job_id, progress=0.7, message="Extracting candidate cases, metrics and numbers")
        cands = extract_candidates_llm(sf, pieces)
        external = cands is not None
        if cands is None:
            cands = extract_candidates_heuristic(db, sf, pieces)
        flag_conflicts(db, sf, cands)
        db.add_all(cands)
        sf.status = "needs_review" if cands else "extracted"
        db.commit()
        _set(job_id, status="done", progress=1.0, message=f"{len(pieces)} chunks indexed, {len(cands)} candidates for review",
             result=dumps({"chunks": len(pieces), "candidates": len(cands), "segments": meta.get("segments")}), external_ai=external)
    except Exception as e:  # noqa: BLE001
        db.rollback()
        sf = db.get(SourceFile, source_file_id)
        if sf:
            sf.status, sf.error = "failed", str(e)
            db.commit()
        _set(job_id, status="failed", error=f"{e}", message=traceback.format_exc()[-1500:])
    finally:
        db.close()


def start_job(db: Session, job_type: str, fn, *args, source_file_id: str | None = None, target_type=None, target_id=None,
              data_origin="real") -> IngestionJob:
    job = IngestionJob(job_type=job_type, source_file_id=source_file_id, target_type=target_type, target_id=target_id,
                       status="queued", data_origin=data_origin)
    db.add(job)
    db.commit()
    threading.Thread(target=fn, args=(job.id, *args), daemon=True).start()
    return job


def now_iso():
    return utcnow().isoformat()
