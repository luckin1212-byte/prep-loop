"""AI tasks. Each task uses the configured LLM when available, otherwise a transparent
offline heuristic. Results always carry `generator` so the UI can label them.

Evidence rule (README §6.5, §15.3): prompts pass only *stored* personal records as
evidence and forbid inventing responsibilities, results, or numbers. Heuristic
improved answers use the user's own sentences plus explicit [placeholders].
"""
from __future__ import annotations

import re
from statistics import mean

from ..taxonomy import (CATEGORY_TO_FUNCTION, COMPETENCIES, DIMENSION_KEYS, QUESTION_CATEGORIES, SCORE_DIMENSIONS,
                        SOCRATIC_STAGES, SUBCATEGORY_COMPETENCIES, SUBCATEGORY_KEYWORDS, WEAKNESS_PATTERNS)
from .providers import AIError, get_llm, tokenize

EVIDENCE_RULES = """Evidence rules (mandatory):
- Use ONLY the candidate's own answer and the VERIFIED RECORDS provided as personal facts.
- Never invent responsibilities, ownership, results, numbers, companies, tools, or framework usage.
- If a stronger answer needs a fact that is not provided, write a placeholder like [ADD VERIFIED METRIC: ...].
- Label anything not supported by the records as a suggestion."""


def _gen_name(llm) -> str:
    return f"{llm.name}:{llm.model}" if llm else "local-heuristic"


def _try_llm(task: str, system: str, prompt: str, max_tokens: int = 8000):
    llm = get_llm()
    if not llm:
        return None, None
    try:
        return llm.complete_json(task, system, prompt, max_tokens), _gen_name(llm)
    except AIError:
        return None, None


# ───────────────────────────── Question classification ─────────────────────────────
def normalize_question(text: str) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    # drop leading pleasantry sentences ("Thanks for joining. Can you…")
    sents = re.split(r"(?<=[.!])\s+", t)
    while len(sents) > 1 and re.match(r"^(thanks|thank you|great|nice|ok|okay|alright|cool|good|perfect|awesome)\b", sents[0], re.I):
        sents = sents[1:]
    t = " ".join(sents)
    t = re.sub(r"^(so|okay|ok|alright|great|cool|um+|uh+|and|well)[,.]?\s+", "", t, flags=re.I)
    t = re.sub(r"^(can|could) you (please )?", "", t, flags=re.I)
    t = t[0].upper() + t[1:] if t else t
    # add a question mark only to Latin-script questions; Chinese text keeps its own punctuation
    if t and t[-1] not in "?.!？。！）)" and not re.match(r"[\u4e00-\u9fff]", t[-1]):
        t += "?"
    return t


def classify_question_heuristic(text: str, job_function_hint: str | None = None) -> dict:
    low = text.lower()
    best, best_hits = None, 0
    for (cat, sub), kws in SUBCATEGORY_KEYWORDS.items():
        hits = sum(1 for k in kws if k in low)
        if hits > best_hits:
            best, best_hits = (cat, sub), hits
    if not best:
        if any(w in low for w in ["tell me about a time", "describe a situation", "give an example", "give me an example"]):
            best = ("Behavioral", "Ownership")
        elif job_function_hint and job_function_hint in ("Product Management",):
            best = ("Product Management", "Product Sense")
        else:
            best = ("General", "Career Motivation")
    cat, sub = best
    if any(w in low for w in ["tell me about a time", "describe a situation", "give an example", "give me an example", "walk me through a"]):
        qtype = "behavioral"
    elif cat in ("Strategy & Operations", "Case Studies") or "estimate" in low or "how would you" in low:
        qtype = "case"
    elif cat == "Data & Analytics":
        qtype = "technical"
    elif cat == "General":
        qtype = "general"
    else:
        qtype = "functional"
    comps = SUBCATEGORY_COMPETENCIES.get(sub, ["Communication"])
    func = CATEGORY_TO_FUNCTION.get(cat, "Other")
    if cat in ("General", "Behavioral") and job_function_hint:
        func = "General Behavioral"
    return {"normalized": normalize_question(text), "category": cat, "subcategory": sub, "question_type": qtype,
            "job_function": func, "competencies": comps, "generator": "local-heuristic"}


def classify_question(text: str, job_function_hint: str | None = None) -> dict:
    cats = {k: v for k, v in QUESTION_CATEGORIES.items()}
    data, gen = _try_llm(
        "classify_question",
        "You classify interview questions into a fixed taxonomy.",
        f"Taxonomy (category -> subcategories): {cats}\nCompetencies: {COMPETENCIES}\n"
        f"Role context: {job_function_hint or 'unknown'}\nQuestion: {text!r}\n"
        "Return {\"normalized\": standardized wording, \"category\", \"subcategory\", "
        "\"question_type\": behavioral|functional|case|technical|general, \"job_function\", \"competencies\": [..]}.",
        1500,
    )
    if data and data.get("category") in QUESTION_CATEGORIES:
        data["generator"] = gen
        data["competencies"] = [c for c in data.get("competencies", []) if c in COMPETENCIES] or ["Communication"]
        return data
    return classify_question_heuristic(text, job_function_hint)


# ───────────────────────────── Transcript → Q/A extraction ─────────────────────────────
_SPEAKER = re.compile(r"^\s*(?:\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s*)?([A-Za-z一-鿿 ]{1,30})\s*[:：]\s*(.*)$")
INTERVIEWER_NAMES = {"interviewer", "i", "q", "面试官", "hm", "recruiter", "hiring manager"}
CANDIDATE_NAMES = {"candidate", "me", "a", "c", "候选人", "我", "you"}


def _ts(s: str | None) -> float | None:
    if not s:
        return None
    parts = [int(p) for p in s.split(":")]
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return float(sec)


def parse_transcript(text: str) -> list[dict]:
    """Parse 'Speaker: text' transcripts into segments with role guesses."""
    segs: list[dict] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = _SPEAKER.match(line)
        if m and len(m.group(2).split()) <= 3:
            spk = m.group(2).strip()
            role = "interviewer" if spk.lower() in INTERVIEWER_NAMES else "candidate" if spk.lower() in CANDIDATE_NAMES else None
            segs.append({"start": _ts(m.group(1)), "end": None, "speaker": spk, "role": role, "text": m.group(3).strip()})
        elif segs:
            segs[-1]["text"] += " " + line.strip()
        else:
            segs.append({"start": None, "end": None, "speaker": None, "role": None, "text": line.strip()})
    # Infer roles for unknown speakers: the speaker asking more questions is the interviewer.
    speakers = {s["speaker"] for s in segs if s["speaker"] and not s["role"]}
    if speakers:
        qcount = {sp: sum(s["text"].count("?") for s in segs if s["speaker"] == sp) for sp in speakers}
        interviewer = max(qcount, key=qcount.get)
        for s in segs:
            if s["speaker"] in speakers and not s["role"]:
                s["role"] = "interviewer" if s["speaker"] == interviewer else "candidate"
    for s in segs:
        if not s["role"]:
            s["role"] = "interviewer" if s["text"].rstrip().endswith("?") else "candidate"
    return segs


FOLLOW_UP_CUES = ["why", "how did you", "what would you", "what if", "and then", "what was your", "how do you know",
                  "what alternatives", "what did you learn", "can you elaborate", "tell me more", "how did you measure",
                  "what happened", "what was the", "so what", "how many", "did you"]
NEW_TOPIC_CUES = ["tell me about", "walk me through", "describe a", "let's move", "next question", "how would you",
                  "why do you want", "what is your", "give me an example", "give an example", "design", "estimate", "imagine",
                  "do you have any questions"]
FEEDBACK_CUES = ["great answer", "good answer", "that's helpful", "i would have liked", "i'd push back", "not quite",
                 "makes sense", "interesting"]


def extract_qa_heuristic(segments: list[dict]) -> list[dict]:
    items: list[dict] = []
    current = None
    pending_q = None
    for seg in segments:
        if seg["role"] == "interviewer":
            text = seg["text"]
            low = text.lower()
            feedback = next((text for c in FEEDBACK_CUES if c in low), None)
            if "?" not in text and not any(c in low for c in NEW_TOPIC_CUES):
                if current and feedback:
                    current["interviewer_feedback"] = (current.get("interviewer_feedback") or "") + text
                continue
            # keep only the question part when feedback precedes it
            qtext = text
            if current and feedback:
                # strip leading feedback sentences, keep the actual question (with its context)
                sents = re.split(r"(?<=[.!])\s+", text)
                fb_sents = [x for x in sents if any(c in x.lower() for c in FEEDBACK_CUES)]
                current["interviewer_feedback"] = " ".join(fb_sents)[:300] or None
                qtext = " ".join(x for x in sents if x not in fb_sents) or text
            is_follow = current is not None and not any(c in low for c in NEW_TOPIC_CUES) and any(
                low.strip().startswith(c) or f" {c}" in low[:60] for c in FOLLOW_UP_CUES)
            pending_q = {"question": qtext.strip(), "answer": "", "ts_start": seg.get("start"), "ts_end": seg.get("end"),
                         "follow_ups": [], "interviewer_feedback": None}
            if is_follow:
                current["follow_ups"].append(pending_q)
            else:
                current = pending_q
                items.append(current)
        else:
            if pending_q is not None:
                pending_q["answer"] = (pending_q["answer"] + " " + seg["text"]).strip()
                if seg.get("end"):
                    pending_q["ts_end"] = seg["end"]
    for it in items:
        for q in [it] + it["follow_ups"]:
            q["answer_completeness"] = "missed" if len(q["answer"].split()) < 8 else "partial" if len(q["answer"].split()) < 40 else "complete"
    return items


def extract_qa(transcript: str, segments: list[dict]) -> tuple[list[dict], str]:
    data, gen = _try_llm(
        "extract_questions",
        "You segment interview transcripts. Preserve the interviewer's exact wording and the candidate's exact answer text. "
        "Never paraphrase or improve answers.",
        "Transcript:\n" + transcript[:60000] + "\n\nReturn a JSON array of main questions: "
        "[{\"question\": exact wording, \"answer\": exact candidate answer, \"ts_start\": seconds|null, \"ts_end\": seconds|null, "
        "\"answer_completeness\": complete|partial|missed, \"interviewer_feedback\": explicit feedback or null, "
        "\"clarifications\": text or null, \"follow_ups\": [same shape without follow_ups]}]",
        16000,
    )
    if isinstance(data, list) and data and isinstance(data[0], dict) and "question" in data[0]:
        return data, gen
    return extract_qa_heuristic(segments), "local-heuristic"


# ───────────────────────────── Answer evaluation ─────────────────────────────
NUM_RE = re.compile(r"(\$\s?\d[\d,.]*|\d+(?:\.\d+)?\s?(?:%|percent(?:age points?)?|pp|x\b|k\b|m\b|million|billion|bps)?|"
                    r"\b(?:two|three|four|five|six|seven|eight|nine|ten|twice|double|half)\b)", re.I)
STRUCTURE_CUES = ["first", "second", "third", "then", "finally", "situation", "task", "action", "result", "because", "therefore",
                  "as a result", "to summarize", "in summary", "two things", "the reason", "after", "so we", "so i", "lesson"]
REASON_CUES = ["because", "so that", "the reason", "trade-off", "tradeoff", "hypothes", "decided", "chose", "choose", "instead of",
               "alternative", "prioritiz", "assum", "rather than", "guardrail", "sized", "which meant", "rejected", "marginal",
               "in order to", "so we", "if i did it again", "why"]
BUSINESS_CUES = ["revenue", "cost", "margin", "customer", "user", "market", "competitor", "growth", "retention", "conversion",
                 "gmv", "profit", "roi", "cac", "ltv", "business", "strategy", "aov", "take rate", "price", "budget", "spend",
                 "demand", "supply", "funnel", "churn", "acquisition", "cpa", "launch", "driver", "rider", "checkout"]
RESULT_CUES = ["result", "increased", "decreased", "reduced", "improved", "grew", "achieved", "impact", "led to", "saved",
               "went from", "rose", "dropped", "fell", "up ", "shipped", "reached"]


def _clamp(v: float) -> int:
    return int(max(1, min(5, round(v))))


def _stems(text: str) -> set[str]:
    return {t[:5] for t in tokenize(text)}


def evaluate_heuristic(question: str, answer: str, job_function: str | None = None) -> dict:
    words = answer.split()
    n = len(words)
    low = answer.lower()
    q_st = _stems(question)
    a_st = _stems(answer)
    overlap = len(q_st & a_st) / max(1, len(q_st))
    cls_q = classify_question_heuristic(question, job_function)
    topic_hit = any(k in low for (_c, sub), kws in SUBCATEGORY_KEYWORDS.items() if sub == cls_q["subcategory"] for k in kws)
    nums = NUM_RE.findall(answer)
    i_count = len(re.findall(r"\b(i|my|me|i'd|i've)\b", low))
    we_count = len(re.findall(r"\b(we|our|us|the team)\b", low))
    struct = sum(1 for c in STRUCTURE_CUES if c in low)
    reason = sum(1 for c in REASON_CUES if c in low)
    biz = sum(1 for c in BUSINESS_CUES if c in low)
    results = sum(1 for c in RESULT_CUES if c in low)
    proper = len(re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][A-Za-z]+\b", answer))
    specific = proper + len(nums) + len(re.findall(r"\b(sql|python|a/b|cohort|dashboard|experiment|survey|interview(?:ed)?)\b", low))
    length_ok = 50 <= n <= 320

    scores = {
        "relevance": _clamp(2 + min(1.8, overlap * 3) + (0.6 if topic_hit else 0) + (0.4 if n > 40 else -0.5)),
        "structure": _clamp(1.6 + min(2.6, struct * 0.55) + (0.4 if length_ok else 0)),
        "specificity": _clamp(1.4 + min(3.2, specific * 0.35) + (0.3 if n > 60 else 0)),
        "analytical_depth": _clamp(1.6 + min(3, reason * 0.75)),
        "evidence": _clamp(1.4 + min(3, len(nums) * 0.8) + (0.5 if results else 0)),
        "business_understanding": _clamp(1.6 + min(3, biz * 0.4)),
        "ownership": _clamp(1.5 + (i_count / max(1, i_count + we_count)) * 2.5 + (0.6 if i_count >= 3 else 0)),
        "role_fit": _clamp(1.9 + min(1.5, biz * 0.2) + min(1, reason * 0.3) + (0.5 if topic_hit else 0)),
        "communication": _clamp(4.6 - (1.4 if n > 380 else 0) - (1.6 if n < 25 else 0) - (0.6 if struct == 0 else 0)),
    }
    overall = round(mean(scores.values()), 2)

    patterns, weaknesses, strengths, missing = [], [], [], []
    if scores["specificity"] <= 2:
        patterns.append("generic_answers"); weaknesses.append("Answer is generic — no concrete situation, product, or company detail.")
    if scores["structure"] <= 2:
        patterns.append("weak_structure"); weaknesses.append("No clear structure (e.g. context → approach → result).")
    if scores["evidence"] <= 2:
        patterns.append("insufficient_metrics"); weaknesses.append("Insufficient quantitative evidence.")
        missing.append("A verified number showing scale or impact")
    if scores["ownership"] <= 2:
        patterns.append("unclear_ownership"); weaknesses.append("Personal contribution is unclear ('we' dominates 'I').")
        missing.append("What you personally owned vs. the team")
    if scores["analytical_depth"] <= 2:
        patterns.append("lack_strategic_thinking"); weaknesses.append("Decisions are stated without the reasoning or alternatives behind them.")
        missing.append("Why this approach was chosen over alternatives")
    if not results:
        patterns.append("weak_business_impact"); weaknesses.append("Does not connect actions to a business outcome.")
        missing.append("The business outcome of your actions")
    if n > 400:
        patterns.append("overly_long"); weaknesses.append("Answer is long; lead with the conclusion.")
    if n < 25:
        patterns.append("weak_communication"); weaknesses.append("Answer is too short to be convincing.")
    if scores["structure"] >= 4: strengths.append("Clear structure")
    if scores["evidence"] >= 4: strengths.append("Uses quantitative evidence")
    if scores["ownership"] >= 4: strengths.append("Clear personal ownership")
    if scores["analytical_depth"] >= 4: strengths.append("Explains reasoning behind decisions")
    if scores["business_understanding"] >= 4: strengths.append("Strong business framing")
    if scores["relevance"] >= 4: strengths.append("Directly addresses the question")
    if not strengths:
        strengths.append("Provides a starting example to build on")

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()]
    improved = _scaffold_improved(question, sentences, missing)
    cls = cls_q
    return {
        "generator": "local-heuristic",
        "scores": scores,
        "overall_score": overall,
        "score_explanation": "Offline heuristic scoring based on structure cues, numbers, reasoning words, ownership language and "
                             "question overlap. Configure an AI provider for a full qualitative review. Scores are for "
                             "longitudinal comparison, not an objective interview outcome.",
        "assessment": {
            "testing": f"{cls['subcategory']} — competencies: {', '.join(cls['competencies'])}",
            "addressed_underlying": "Partially" if scores["relevance"] < 4 else "Yes",
            "convincing": "Likely" if overall >= 3.8 else "Somewhat" if overall >= 2.8 else "Unlikely",
            "evidence_sufficient": scores["evidence"] >= 3,
            "impression": "Structured and evidence-based" if overall >= 3.8 else "Relevant but needs sharper evidence and structure"
            if overall >= 2.8 else "Generic; interviewer may doubt depth of experience",
        },
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": [
            {"change": "Lead with a one-sentence answer, then structure: context → your role → approach → result → learning.",
             "why": "Interviewers evaluate clarity in the first 20 seconds."},
            *([{"change": "Add one verified metric (baseline → outcome, timeframe).", "why": "Evidence makes impact credible."}]
              if scores["evidence"] <= 3 else []),
            *([{"change": "State explicitly what YOU did vs. the team.", "why": "Ownership is scored on 'I' actions."}]
              if scores["ownership"] <= 3 else []),
            *([{"change": "Explain why you chose this approach and what alternative you rejected.", "why": "Shows judgment."}]
              if scores["analytical_depth"] <= 3 else []),
        ],
        "missing_information": missing,
        "reasoning_process": "1) Identify the competency being tested. 2) Pick the single most relevant verified story. "
                             "3) Answer in one line first. 4) Support with role, decision rationale, metric. 5) Close with learning/impact.",
        "improved_answer": improved,
        "follow_up_questions": generate_followups_heuristic(question, answer),
        "patterns": sorted(set(patterns)),
        "word_count": n,
    }


def _scaffold_improved(question: str, sentences: list[str], missing: list[str]) -> str:
    """Restructure the user's OWN sentences; never invents facts."""
    if not sentences:
        return "[No original answer to restructure — draft from a verified case in your Case Library.]"
    head = sentences[0]
    body = sentences[1:-1] if len(sentences) > 2 else sentences[1:]
    tail = sentences[-1] if len(sentences) > 2 else ""
    parts = [f"**Headline:** {head}"]
    if body:
        parts.append("**What I did and why:** " + " ".join(body))
    parts.append("**Why this approach:** [ADD: the reasoning and the alternative you rejected]")
    parts.append(f"**Result:** {tail or '[ADD VERIFIED RESULT: baseline → outcome, timeframe]'}")
    if missing:
        parts.append("**Still missing (verify before using):** " + "; ".join(missing))
    parts.append("_Restructured from your original wording by the offline coach — no new facts were added._")
    return "\n\n".join(parts)


def evaluate_answer(question: str, answer: str, job_function: str | None = None, evidence: list[dict] | None = None,
                    previous: dict | None = None, lang: str | None = None, context: str | None = None) -> dict:
    """Full structured review + 1–5 scores on 9 dimensions. lang="zh"|"en" sets the output language; context adds
    the candidate's own earlier answers / review notes for this question."""
    dims = "\n".join(f"- {k}: {label} — {desc}" for k, label, desc in SCORE_DIMENSIONS)
    ev = "\n".join(f"[{e.get('label', 'record')}] {e.get('text', '')[:1500]}" for e in (evidence or [])) or "(none provided)"
    prev = f"\nPrevious attempt scores: {previous}" if previous else ""
    data, gen = _try_llm(
        "evaluate_answer",
        "You are a rigorous interview coach for Product, Marketing, Growth, Sales, Strategy and Analytics roles. "
        "Be specific and candid. Scores must be consistent across calls so they can be compared over time.\n" + EVIDENCE_RULES,
        f"Target role/function: {job_function or 'unspecified'}\nQuestion: {question}\nCandidate answer:\n{answer}\n\n"
        f"VERIFIED RECORDS:\n{ev}{prev}\n"
        + (f"\nTHE CANDIDATE'S EARLIER ANSWERS AND REVIEW NOTES FOR THIS QUESTION (their own words; facts here count as verified):\n{context}\n" if context else "")
        + {"zh": "\nWrite every text field (strengths, suggestions, improved_answer, etc.) in Simplified Chinese; keep English terms the candidate used.\n",
           "en": "\nWrite every text field in English.\n"}.get(lang or "", "")
        + f"\nScore each dimension 1-5:\n{dims}\n\n"
        "Return JSON: {\"scores\": {dimension_key: int}, \"overall_score\": float, \"score_explanation\": str, "
        "\"assessment\": {\"testing\": str, \"addressed_underlying\": str, \"convincing\": str, \"evidence_sufficient\": bool, \"impression\": str}, "
        "\"strengths\": [str], \"weaknesses\": [str], \"suggestions\": [{\"change\": str, \"why\": str}], "
        "\"missing_information\": [str], \"reasoning_process\": str, \"improved_answer\": str (natural, interview-ready, "
        "uses placeholders for unverified facts), \"follow_up_questions\": [str], "
        f"\"patterns\": subset of {list(WEAKNESS_PATTERNS)} }}",
        8000,
    )
    if data and isinstance(data.get("scores"), dict):
        scores = {k: _clamp(float(data["scores"].get(k, 3))) for k in DIMENSION_KEYS}
        data["scores"] = scores
        data["overall_score"] = round(mean(scores.values()), 2)
        data["patterns"] = [p for p in data.get("patterns", []) if p in WEAKNESS_PATTERNS]
        data["generator"] = gen
        data["word_count"] = len(answer.split())
        return data
    return evaluate_heuristic(question, answer, job_function)


def performance_label(overall: float) -> str:
    if overall >= 4.5:
        return "strong"
    if overall >= 3.7:
        return "good"
    if overall >= 2.7:
        return "needs_improvement"
    return "weak"


# ───────────────────────────── Follow-ups, variations, Socratic ─────────────────────────────
def generate_followups_heuristic(question: str, answer: str, depth: int = 1) -> list[str]:
    low = answer.lower()
    base = ["Why did you choose this approach over the alternatives?",
            "How did you measure success, and what was the baseline?",
            "What was your individual contribution versus the team's?",
            "What would you do differently if you did it again?"]
    if "disagree" in low or "stakeholder" in low:
        base.insert(0, "How did you handle the disagreement, and what did the other side think?")
    if not NUM_RE.search(answer):
        base.insert(0, "Can you quantify the impact?")
    hard = ["If the metric had moved in the opposite direction, what would you have concluded?",
            "What second-order effects did you not anticipate?",
            "How would this approach scale 10x, and what breaks first?",
            "What evidence would convince you that your decision was wrong?"]
    return (base + hard[: max(0, depth - 1) * 2])[:5]


def generate_followups(question: str, answer: str, depth: int = 1) -> list[str]:
    data, _ = _try_llm(
        "follow_up",
        "You are a demanding interviewer. Ask natural follow-up questions that probe the weakest part of the answer.",
        f"Question: {question}\nAnswer: {answer}\nDifficulty level: {depth} (1=standard, 3=very hard). "
        "Return a JSON array of 3-5 follow-up questions.",
        1500,
    )
    if isinstance(data, list) and data:
        return [str(x) for x in data][:5]
    return generate_followups_heuristic(question, answer, depth)


VARIATION_TEMPLATES = [
    ("tell me about a time", "Describe a situation where"),
    ("describe a situation where", "Give me an example of when"),
    ("give me an example of", "Walk me through a time"),
    ("how would you", "What approach would you take to"),
    ("why do you want", "What draws you to"),
]


def question_variation(question: str) -> str:
    data, _ = _try_llm("variation", "Rephrase interview questions so they test the same competency with different wording/context.",
                       f"Question: {question}\nReturn JSON {{\"variation\": str}}.", 800)
    if data and data.get("variation"):
        return data["variation"]
    low = question.lower()
    for a, b in VARIATION_TEMPLATES:
        if low.startswith(a):
            return b + question[len(a):]
    return "Building on that: " + question[0].lower() + question[1:] + " Use a different example than last time."


def socratic_prompt(question: str, stage_idx: int, user_reply: str | None, history: list[dict]) -> dict:
    """Return the coach's next message for the guided thinking flow."""
    stage_key, stage_q = SOCRATIC_STAGES[min(stage_idx, len(SOCRATIC_STAGES) - 1)]
    data, gen = _try_llm(
        "socratic",
        "You are a Socratic interview coach. Never give the model answer during guided thinking. "
        "Briefly react to the candidate's last reply (1-2 sentences: what's good, what's missing), then ask the next guiding question.",
        f"Interview question: {question}\nConversation so far: {history[-8:]}\nCandidate's latest reply: {user_reply}\n"
        f"Next stage: {stage_q}\nReturn JSON {{\"feedback\": str, \"prompt\": str, \"hint\": str}}.",
        1200,
    )
    if data and data.get("prompt"):
        data.update(stage=stage_key, generator=gen)
        return data
    fb = None
    if user_reply is not None:
        n = len(user_reply.split())
        fb = ("Good — that's specific." if n > 25 else "Push further: be more specific.") + (
            " Consider naming the metric or evidence." if not NUM_RE.search(user_reply) and stage_idx >= 4 else "")
    hints = {
        "testing": "Map the question to 1–2 competencies (e.g. Data-Driven Decision Making, Ownership).",
        "underlying_problem": "Rephrase the question as the decision the interviewer wants to see you make.",
        "key_information": "Which facts from your Case Library are essential? Which are noise?",
        "structure": "Pick a structure: STAR, issue tree, funnel, or 'conclusion → 3 reasons'.",
        "assumptions": "State assumptions explicitly; interviewers reward explicit assumptions.",
        "evidence": "Which verified metric or result supports your claim?",
        "alternatives": "Name one alternative you considered and why you rejected it.",
        "conclusion": "Write your one-sentence headline answer.",
    }
    return {"stage": stage_key, "feedback": fb, "prompt": stage_q, "hint": hints[stage_key], "generator": "local-heuristic"}


# ───────────────────────────── JD extraction ─────────────────────────────
def extract_jd_heuristic(text: str) -> dict:
    lines = [l.strip(" •-*\t") for l in text.splitlines() if l.strip()]
    reqs = []
    section = "responsibility"
    for l in lines:
        low = l.lower()
        if re.search(r"(responsibilit|what you'?ll do|the role|you will)", low) and len(l) < 60:
            section = "responsibility"; continue
        if re.search(r"(qualification|requirement|what you'?ll bring|you have|about you|skills)", low) and len(l) < 60:
            section = "skill"; continue
        if re.search(r"(preferred|nice to have|bonus)", low) and len(l) < 60:
            section = "preferred"; continue
        if len(l.split()) < 4 or len(l) > 400:
            continue
        rtype = "technical" if re.search(r"\b(sql|python|tableau|excel|looker|r\b|statistics|a/b)", low) else section
        cls = classify_question_heuristic(l)
        reqs.append({"text": l, "req_type": rtype if rtype != "preferred" else "skill", "competency": cls["competencies"][0],
                     "priority": "medium" if section == "preferred" else "high" if rtype in ("responsibility", "technical") else "medium"})
    func_scores = {}
    low = text.lower()
    for f, kws in {"Product Management": ["product manager", "roadmap", "prd", "product"],
                   "Growth": ["growth", "acquisition", "retention", "funnel"],
                   "Marketing": ["marketing", "campaign", "brand", "channel"],
                   "Sales": ["sales", "quota", "pipeline", "account executive"],
                   "Strategy & Operations": ["strategy", "operations", "bizops", "market entry"],
                   "Data & Analytics": ["analyst", "sql", "analytics", "dashboard"]}.items():
        func_scores[f] = sum(low.count(k) for k in kws)
    func = max(func_scores, key=func_scores.get) if any(func_scores.values()) else "Other"
    seniority = "Senior" if re.search(r"senior|sr\.|lead|principal|[5-9]\+? years", low) else "Entry/Associate" if re.search(
        r"associate|entry|new grad|0-2 years|intern", low) else "Mid-level"
    kpis = sorted({m.upper() for m in re.findall(r"\b(cac|ltv|roas|roi|gmv|dau|mau|retention|conversion|nps|arr|mrr)\b", low)})
    tech = sorted({t for t in ["SQL", "Python", "Tableau", "Excel", "Looker", "Amplitude", "A/B testing", "R"] if t.lower() in low})
    comps = sorted({r["competency"] for r in reqs})
    return {"job_function": func, "seniority": seniority, "responsibilities": [r["text"] for r in reqs if r["req_type"] == "responsibility"][:12],
            "required_skills": [r["text"] for r in reqs if r["req_type"] == "skill"][:12], "technical_requirements": tech,
            "business_objectives": [], "kpis": kpis, "competencies": comps, "industry_knowledge": [],
            "requirements": reqs[:25], "generator": "local-heuristic"}


def extract_jd(text: str) -> dict:
    data, gen = _try_llm(
        "extract_jd",
        "You analyze job descriptions for interview preparation.",
        f"Job description:\n{text[:30000]}\n\nCompetency vocabulary: {COMPETENCIES}\n"
        "Return JSON {\"job_function\", \"seniority\", \"responsibilities\": [str], \"required_skills\": [str], "
        "\"technical_requirements\": [str], \"business_objectives\": [str], \"kpis\": [str], \"competencies\": [str], "
        "\"industry_knowledge\": [str], \"requirements\": [{\"text\", \"req_type\": responsibility|skill|technical|kpi|industry|business_objective, "
        "\"competency\": one from vocabulary, \"priority\": high|medium|low}]}",
        6000,
    )
    if data and isinstance(data.get("requirements"), list):
        data["generator"] = gen
        return data
    return extract_jd_heuristic(text)


# ───────────────────────────── Recall grading ─────────────────────────────
def grade_recall(reference: dict[str, str], response: str) -> dict:
    """Compare a free-text recall attempt against reference fields (case/metric/framework)."""
    data, gen = _try_llm(
        "grade_recall",
        "Grade how accurately a candidate recalled stored facts. Be strict about numbers.",
        f"Reference fields: {reference}\nCandidate recall: {response}\n"
        "Return JSON {\"score\": 0-100, \"per_field\": {field: {\"recalled\": bool, \"note\": str}}, \"missing\": [str], \"incorrect\": [str], \"feedback\": str}",
        2000,
    )
    if data and "score" in data:
        data["generator"] = gen
        return data
    resp_toks = set(tokenize(response))
    resp_nums = set(re.findall(r"\d+(?:\.\d+)?", response))
    per, missing, incorrect = {}, [], []
    for field, val in reference.items():
        if not val:
            continue
        toks = set(tokenize(val))
        nums = set(re.findall(r"\d+(?:\.\d+)?", val))
        cov = len(toks & resp_toks) / max(1, len(toks))
        num_ok = (not nums) or bool(nums & resp_nums)
        ok = cov >= 0.25 and num_ok
        per[field] = {"recalled": ok, "coverage": round(cov, 2), "note": "" if num_ok else "Key number missing or different"}
        if not ok:
            missing.append(field)
        if nums and not num_ok and cov >= 0.25:
            incorrect.append(field)
    score = round(100 * sum(1 for v in per.values() if v["recalled"]) / max(1, len(per)))
    return {"score": score, "per_field": per, "missing": missing, "incorrect": incorrect,
            "feedback": "Recalled well." if score >= 80 else f"Review: {', '.join(missing)}.", "generator": "local-heuristic"}


# ───────────────────────────── Grounded answer over retrieved knowledge ─────────────────────────────
def grounded_answer(query: str, hits: list[dict]) -> dict:
    ctx = "\n".join(f"[{i + 1}] ({h['evidence_label']}) {h['title']}: {h['snippet'][:800]}" for i, h in enumerate(hits[:12]))
    data, gen = _try_llm(
        "grounded_answer",
        "Answer questions about the user's career knowledge base using ONLY the numbered records. Cite records like [1]. "
        "Group statements by evidence type: Verified Personal Experience, Historical Interview Record, General Professional "
        "Knowledge, External Research, AI-Generated Suggestions, Unverified Information. If evidence is missing, say so.\n" + EVIDENCE_RULES,
        f"Question: {query}\nRecords:\n{ctx or '(no records found)'}\nReturn JSON {{\"answer\": markdown str, \"gaps\": [str]}}",
        4000,
    )
    if data and data.get("answer"):
        data["generator"] = gen
        return data
    if not hits:
        return {"answer": "No matching records in your knowledge base. Nothing can be stated from evidence.", "gaps": [query],
                "generator": "local-heuristic"}
    groups: dict[str, list[str]] = {}
    for i, h in enumerate(hits[:8]):
        groups.setdefault(h["evidence_label"], []).append(f"- **{h['title']}** [{i + 1}] — {h.get('why') or h['snippet'][:160]}")
    md = "\n\n".join(f"**{k}**\n" + "\n".join(v) for k, v in groups.items())
    return {"answer": "Most relevant records (ranked by hybrid retrieval):\n\n" + md, "gaps": [], "generator": "local-heuristic"}
