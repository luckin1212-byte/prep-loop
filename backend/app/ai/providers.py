"""Provider abstraction for LLM, embeddings and transcription.

- `get_llm()` returns an AnthropicLLM / OpenAILLM, or None when AI_PROVIDER=local or no key is
  configured. Callers then fall back to the deterministic offline heuristics in `ai/heuristics.py`.
- Every call is written to `ai_call_log` with `external=True|False`, so the UI can show
  exactly which operations sent data outside this machine.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import re
from pathlib import Path

from .. import config
from ..db import SessionLocal
from ..models import AICallLog

log = logging.getLogger("ai")


def _log_call(task: str, provider: str, model: str, external: bool, chars: int, ok: bool = True, error: str | None = None):
    db = SessionLocal()
    try:
        db.add(AICallLog(task=task, provider=provider, model=model, external=external, chars_sent=chars, ok=ok, error=error))
        db.commit()
    except Exception:  # logging must never break a request
        db.rollback()
    finally:
        db.close()


class AIError(RuntimeError):
    pass


def extract_json(text: str):
    """Parse the first JSON object/array in a model response."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        end = text.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                continue
    raise AIError("Model did not return valid JSON")


# ───────────────────────────── LLMs ─────────────────────────────
class BaseLLM:
    name = "base"
    external = True

    def __init__(self, model: str):
        self.model = model

    def _complete(self, system: str, prompt: str, max_tokens: int) -> str:
        raise NotImplementedError

    def complete(self, task: str, system: str, prompt: str, max_tokens: int = 8000) -> str:
        try:
            out = self._complete(system, prompt, max_tokens)
            _log_call(task, self.name, self.model, self.external, len(system) + len(prompt))
            return out
        except Exception as e:  # noqa: BLE001
            _log_call(task, self.name, self.model, self.external, len(system) + len(prompt), ok=False, error=str(e)[:500])
            raise AIError(f"{self.name} call failed: {e}") from e

    def complete_json(self, task: str, system: str, prompt: str, max_tokens: int = 8000):
        system = system + "\n\nRespond with a single valid JSON value only. No prose, no markdown fences."
        return extract_json(self.complete(task, system, prompt, max_tokens))


class AnthropicLLM(BaseLLM):
    name = "anthropic"
    # Models that accept the server-side refusal fallback beta.
    _FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-fable-5-2", "claude-fable-5-1", "claude-sonnet-5-5"}

    def __init__(self, model: str, api_key: str):
        super().__init__(model)
        import anthropic

        self.client = anthropic.Anthropic(api_key=api_key)

    def _complete(self, system: str, prompt: str, max_tokens: int) -> str:
        kwargs = dict(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            output_config={"effort": "medium"},
        )
        if self.model in self._FALLBACK_MODELS:
            resp = self.client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        else:
            resp = self.client.messages.create(**kwargs)
        if resp.stop_reason == "refusal":
            raise AIError("The model declined this request")
        return "".join(b.text for b in resp.content if b.type == "text")


class OpenAILLM(BaseLLM):
    name = "openai"

    def __init__(self, model: str, api_key: str):
        super().__init__(model)
        import openai

        self.client = openai.OpenAI(api_key=api_key)

    def _complete(self, system: str, prompt: str, max_tokens: int) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            max_completion_tokens=max_tokens,
        )
        return resp.choices[0].message.content or ""


def get_llm() -> BaseLLM | None:
    provider = config.get("ai_provider")
    if provider == "anthropic" and config.settings.anthropic_api_key:
        return AnthropicLLM(config.get("anthropic_model"), config.settings.anthropic_api_key)
    if provider == "openai" and config.settings.openai_api_key:
        return OpenAILLM(config.get("openai_model"), config.settings.openai_api_key)
    return None


# ───────────────────────────── Embeddings ─────────────────────────────
_TOKEN = re.compile(r"[a-z0-9一-鿿]+")
STOP = set("""a an the and or of to in on for with by at from as is are was were be been it its this that these those
i we you they he she my our your their me us them do did does have has had not but if then so than too very can could
would should will just about into over under what which who whom how why when where tell time describe give example""".split())


def tokenize(text: str) -> list[str]:
    toks = []
    for t in _TOKEN.findall(text.lower()):
        if re.match(r"^[一-鿿]+$", t):
            toks.extend(list(t))  # CJK: character unigrams
        elif t not in STOP and len(t) > 1:
            toks.append(t[:-1] if t.endswith("s") and len(t) > 4 else t)  # crude stemming
    return toks


# Concept groups give the offline embedder a little semantic reach (prefix match → shared concept token).
CONCEPTS = {
    "c_data": ["data", "analytic", "metric", "insight", "number", "quantitat", "dashboard", "sql"],
    "c_decide": ["decision", "decide", "recommend", "strategy", "strateg", "choice", "chose", "influenc", "judgment"],
    "c_conflict": ["disagree", "conflict", "pushback", "push back", "tension", "difficult"],
    "c_failure": ["fail", "mistake", "went wrong", "setback", "regret"],
    "c_intro": ["yourself", "resume", "background", "introduce", "walk me through your"],
    "c_motivation": ["why do you want", "why this", "why us", "why join", "motivat", "interest"],
    "c_lead": ["lead", "leadership", "influence without", "mentor", "manag"],
    "c_team": ["team", "collaborat", "cross-functional", "stakeholder"],
    "c_experiment": ["experiment", "a/b", "test", "hypothes", "significan"],
    "c_growth": ["acquisition", "acquire", "growth", "activation", "retention", "churn", "referral", "funnel"],
    "c_market": ["market size", "estimate", "sizing", "tam", "how many"],
    "c_product": ["product", "feature", "design", "user experience", "ux"],
    "c_prioritize": ["prioritiz", "trade-off", "tradeoff", "roadmap"],
    "c_example": ["tell me about a time", "describe a situation", "give an example", "give me an example", "walk me through a time"],
}


def concept_tokens(text: str) -> list[str]:
    low = text.lower()
    return [c for c, kws in CONCEPTS.items() if any(k in low for k in kws)]


class LocalHashEmbedder:
    """Offline feature-hashing embedder (unigrams + bigrams). No data leaves the machine.

    Not as semantic as a neural model, but deterministic and good enough for hybrid
    retrieval together with FTS keyword search and metadata filters.
    """
    name = "local-hash-512-v2"
    external = False
    dim = 512

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            vec = [0.0] * self.dim
            toks = tokenize(text)
            concepts = concept_tokens(text)
            grams = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])] + concepts * 2
            for g in grams:
                h = int(hashlib.md5(g.encode()).hexdigest(), 16)
                w = 1.6 if g.startswith("c_") else 0.5 if "_" in g else 1.0
                vec[h % self.dim] += w * (1 if (h >> 9) & 1 else -1)
            n = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([round(v / n, 5) for v in vec])
        return out


class OpenAIEmbedder:
    external = True

    def __init__(self, model: str, api_key: str):
        import openai

        self.client = openai.OpenAI(api_key=api_key)
        self.name = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self.client.embeddings.create(model=self.name, input=texts)
        _log_call("embedding", "openai", self.name, True, sum(len(t) for t in texts))
        return [d.embedding for d in resp.data]


def get_embedder():
    if config.get("embedding_provider") == "openai" and config.settings.openai_api_key:
        return OpenAIEmbedder(config.settings.openai_embedding_model, config.settings.openai_api_key)
    return LocalHashEmbedder()


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


# ───────────────────────────── Transcription ─────────────────────────────
def transcribe(path: Path, language: str | None = None) -> dict:
    """Return {"text", "segments": [{start, end, text, speaker}], "provider"}.

    Speaker labels are best-effort; the UI allows manual correction.
    """
    provider = config.get("transcription_provider")
    if provider == "openai":
        if not config.settings.openai_api_key:
            raise AIError("TRANSCRIPTION_PROVIDER=openai but OPENAI_API_KEY is not set")
        import openai

        client = openai.OpenAI(api_key=config.settings.openai_api_key)
        with open(path, "rb") as f:
            kwargs = dict(model=config.settings.openai_transcription_model, file=f, response_format="verbose_json",
                          timestamp_granularities=["segment"])
            if language in ("en", "zh"):
                kwargs["language"] = language
            resp = client.audio.transcriptions.create(**kwargs)
        _log_call("transcription", "openai", config.settings.openai_transcription_model, True, path.stat().st_size)
        segs = [{"start": s.start, "end": s.end, "text": s.text.strip(), "speaker": None} for s in (resp.segments or [])]
        return {"text": resp.text, "segments": segs, "provider": "openai"}
    if provider == "faster_whisper":
        try:
            from faster_whisper import WhisperModel  # optional dependency
        except ImportError as e:
            raise AIError("faster-whisper is not installed: pip install faster-whisper") from e
        model = WhisperModel("small", compute_type="int8")
        segments, _info = model.transcribe(str(path), language=language if language in ("en", "zh") else None)
        segs = [{"start": s.start, "end": s.end, "text": s.text.strip(), "speaker": None} for s in segments]
        _log_call("transcription", "faster_whisper", "small", False, 0)
        return {"text": "\n".join(s["text"] for s in segs), "segments": segs, "provider": "faster_whisper"}
    raise AIError("No transcription provider configured (set TRANSCRIPTION_PROVIDER)")


def status() -> dict:
    llm_provider = config.get("ai_provider")
    llm = get_llm()
    emb = get_embedder()
    return {
        "ai_provider": llm_provider,
        "llm_active": llm.name if llm else "local-heuristic",
        "llm_model": llm.model if llm else "offline heuristics",
        "llm_external": bool(llm),
        "embedding_provider": emb.name,
        "embedding_external": emb.external,
        "transcription_provider": config.get("transcription_provider"),
        "anthropic_key_set": bool(config.settings.anthropic_api_key),
        "openai_key_set": bool(config.settings.openai_api_key),
    }
