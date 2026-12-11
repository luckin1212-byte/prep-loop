# Architecture

```
career-intelligence/
├── backend/                 FastAPI + SQLAlchemy (Python)
│   ├── app/
│   │   ├── main.py          app, lifespan (create schema → migrate → seed once), routers
│   │   ├── config.py        env settings + runtime provider overrides
│   │   ├── db.py            engine (SQLite WAL + FK), Base, helpers
│   │   ├── models.py        40 tables (see DATABASE_SCHEMA.md)
│   │   ├── migrations.py    idempotent add-column migrations + schema_migrations
│   │   ├── taxonomy.py      functions, categories, competencies, dimensions, patterns, intervals
│   │   ├── ai/
│   │   │   ├── providers.py LLM (Anthropic/OpenAI), embeddings (local hash / OpenAI), transcription, audit log
│   │   │   └── tasks.py     classify, extract Q&A, evaluate, follow-ups, variations, Socratic, JD, recall grading, grounded Q&A
│   │   ├── services/
│   │   │   ├── ingestion.py upload → store read-only → extract (PDF/DOCX/PPTX/XLSX/CSV/TXT/MD/HTML/audio) → index → candidates
│   │   │   ├── indexing.py  chunking, embeddings, FTS5 index, per-entity renderers, reindex
│   │   │   ├── retrieval.py hybrid search + evidence labels
│   │   │   ├── interviews.py transcripts (versioned), Q&A processing, evaluation, clustering, similarity
│   │   │   ├── practice.py  9 modes, Socratic flow, attempt evaluation & comparison
│   │   │   ├── learning.py  progress rows, weakness patterns, spaced repetition / mastery
│   │   │   ├── prep.py      JD analysis, requirement matching, preparation packs (+ Markdown)
│   │   │   └── analytics.py dashboard, insights, progress
│   │   ├── routers/         system, knowledge (generic CRUD factory), interviews, imports, workflows
│   │   └── seed/            reference.py (general library), demo.py (fictional demo data)
│   ├── tests/test_e2e.py    8 acceptance workflows
│   └── scripts/gen_docs.py  regenerates API_DOCUMENTATION.md + docs/schema_tables.md
├── frontend/                Next.js 16 (App Router) + React 19 + Tailwind 4 + Recharts
│   ├── app/                 one folder per module (13 routes + detail pages)
│   ├── components/          Shell (nav + global search + Demo/Real filter), ui kit, charts, Review, HitList, ReviewQueue, CaseForm
│   └── lib/                 api client (same-origin /api proxy), hooks (useApi, origin context, taxonomy)
└── data/                    (git-ignored) SQLite DB, uploads/<file id>/<original>, backups/
```

## Request flow
Browser → Next.js (`/api/*` rewrite) → FastAPI → services → SQLite. Pages are client components that fetch JSON;
there is no server-side state in the frontend. Long work (file extraction, transcription) runs in background
threads tracked in `ingestion_jobs` (status, progress, message, error) and polled by the UI.

## AI provider abstraction
`ai/providers.py` exposes `get_llm()`, `get_embedder()`, `transcribe()`.
- **LLM**: `AnthropicLLM` (official SDK, `claude-opus-5-5` default, server-side refusal fallback, refusal handling) and
  `OpenAILLM`. `get_llm()` returns `None` when `AI_PROVIDER=local` or no key → tasks use deterministic heuristics.
- Every task in `ai/tasks.py` follows *try LLM → validate JSON shape → else heuristic*, and returns `generator`
  so the UI labels the result (“✦ AI: anthropic:claude-opus-5-5 · sent to external API” vs “⚙ Offline heuristic coach”).
- **Evidence rules** are part of every evaluation/answer prompt: only the candidate's answer and *retrieved stored records*
  count as personal facts; missing facts become `[ADD VERIFIED …]` placeholders.
- **Audit**: each call writes `ai_call_log(task, provider, model, external, chars_sent, ok, error)`.
- Demo seeding forces the local provider so startup never spends money or sends data.

## Retrieval (RAG)
Three logical collections in `document_chunks.collection`: `interview`, `experience`, `professional`.
Each entity (case, story, project, question, interview transcript, metric, framework, research, key number, uploaded document)
is rendered to text, chunked (~900 chars, paragraph-aware, provenance-preserving), embedded and inserted into the FTS5 table.

`retrieval.search()` = `0.45·BM25(normalized) + 0.40·cosine + 0.15·rerank bonus + competency/function boosts`
with metadata filters (company, competencies, category…) and origin filters; results are de-duplicated per entity and carry
`evidence_label`, provenance (page/section/sheet/cell/timestamp) and a human-readable “why”.

The default **local embedder** is a 512-d feature-hashing model with a small interview-domain concept layer
(e.g. *analytics/data/metrics* → one concept) — fully offline. Switch to OpenAI embeddings for stronger semantics.

### Migrating to PostgreSQL + pgvector
Models use portable types (string UUIDs, Text JSON). Steps: set `DATABASE_URL=postgresql+psycopg://…`, change
`document_chunks.embedding` to `Vector(dim)`, replace the FTS5 virtual table with a `tsvector` GIN index, and move
`retrieval.search` scoring into SQL (`<=>` for cosine, `ts_rank` for keywords). Adopt Alembic for migrations.
ChromaDB was intentionally not used: one SQLite file keeps backup/export/delete trivial and consistent.

## Question clustering
Pairwise similarity = 0.35 semantic + 0.15 lexical + 0.2 competency overlap + 0.2 same subcategory + 0.1 same type,
but **0 unless semantic ≥ 0.3 or lexical ≥ 0.25** (taxonomy alone never merges). Greedy single-link clustering at 0.55.
Follow-up-only questions never join main clusters. Manual merges/splits create `locked` clusters that re-clustering keeps.

## Scoring
Nine 1–5 dimensions (relevance, structure, specificity, analytical depth, evidence, business understanding, ownership,
role fit, communication); overall = mean. LLM scores are clamped and re-averaged for consistency. Heuristic scores use
transparent features (question overlap, topic keywords, structure/reasoning/business/result cues, numbers, I vs we, length)
and are documented as longitudinal signals, not objective outcomes.

## Security & privacy
Local-first; CORS limited to localhost; uploads stored `chmod 0440`; API keys only from env; no auth (single-user, bind to
127.0.0.1). The Settings page lists which operations call external APIs. Delete-all-real-data requires a typed confirmation.

## Trade-offs
- **Heuristic fallback vs. LLM quality**: the offline coach is honest but shallow; real feedback quality needs a key.
- **In-process threads vs. a job queue**: fine for one user; switch to RQ/Celery if jobs grow.
- **Client-rendered pages**: simpler for a local tool; no SEO/SSR needs.
- **Transcription speaker roles** are guessed (question marks ⇒ interviewer) and must be reviewed; the transcript editor creates a new version.
