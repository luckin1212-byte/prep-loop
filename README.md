# Career Intelligence System

An open-source, **local-first** interview coach. Log your interviews, see every answer you ever gave to the same
question, turn your experience into a case bank, and drill with flashcards and Socratic practice — with optional AI
feedback from **your own** Claude or OpenAI API key.

- **Your data stays on your machine.** SQLite database in `data/`, no accounts, no telemetry, no hosted backend.
- **Bring your own key (optional).** Without a key an offline heuristic coach still works. With a key, answers get
  scored and rewritten using only your own records. Every AI call is logged and labelled *local* vs *external*.
- **Practice out loud.** Answer by voice with your browser's built-in speech recognition (no AI tokens), then compare with your past answers.

## Screenshots

<p align="center"><img src="docs/screenshots/1-question.png" alt="Per-question coach: recommended answer built from your past answers, with likely follow-ups" width="900"></p>

| Flashcards | Review by question | Case bank |
|---|---|---|
| ![Flashcard flipped to the reference answer with spaced-repetition ratings](docs/screenshots/2-flashcard.png) | ![Similar questions grouped with recurring weaknesses and scores](docs/screenshots/3-review.png) | ![Case bank grouped by company with verification status](docs/screenshots/4-cases.png) |

<sub>All screenshots use the built-in fictional demo data.</sub>

## Quick start

Requirements: Python 3.11+, Node.js 20+.

```bash
git clone https://github.com/luckin1212-byte/career-intelligence.git && cd career-intelligence
cp .env.example .env                       # optional: then add your key (next line)
./backend/scripts/set_api_key.sh           # optional: paste an Anthropic key (hidden input, saved to .env)
./start.sh                                 # installs deps on first run, starts :8000 + :3000
```

Open **http://localhost:3000**. The app starts with clearly labelled **demo data** so you can explore; delete it in
Settings when you add your own. API docs: **http://localhost:8000/docs**. More: [SETUP.md](SETUP.md).

**AI provider:** set `AI_PROVIDER=anthropic` (default model `claude-opus-5-5`) or `AI_PROVIDER=openai` in `.env`
with the matching key. `AI_PROVIDER=local` forces fully offline mode. API usage is billed to your own account.

**Use it on your phone (optional):** keep it private with [Tailscale](https://tailscale.com):
`tailscale serve --bg 3000`, then add your `*.ts.net` hostname to `ALLOWED_DEV_ORIGINS` in `.env`. Don't expose the
app on the public internet — it has no login.

**Importing transcripts:** paste or upload transcripts in *Interviews → Add interview*.
`backend/scripts/import_granola.py` imports a Granola transcript from a JSON spec (see its docstring).

## Modules

| Module | What works |
|---|---|
| **Dashboard** | Counts, record-backed "what to do next" insights (each tagged with the data origin it came from), recommended practice, upcoming interviews, performance trend, competency heatmap, category/mastery/activity/knowledge-growth charts |
| **Interview Library** | Create from pasted transcript, manual Q&A, or upload (MP3/WAV/M4A/MP4 → background transcription; TXT/DOCX/PDF → text). Timestamps & speaker roles parsed; transcript corrections create **new versions**. Question/answer/follow-up extraction, 9-dimension scoring, full review (assessment, strengths, weaknesses, suggestions, improved answer, follow-ups) |
| **Question Bank** | Normalized questions across interviews, filters (category, subcategory, competency, mastery, company), similar-question clusters (semantic + competency + answer-structure; manual merge/split, locked), detail page with appearances, answer-version side-by-side comparison, trend, related cases/frameworks/metrics, similar questions |
| **Experience & Case Library** | Projects → cases (full §6.2 structure) → competency-angled stories; natural-language case retrieval with "why relevant"; achievements with contribution type / initiative status / verification; **conflicting figures preserved side by side** |
| **Metrics Library** | 56 general definitions (formula, numerator/denominator, meaning, misinterpretations…) kept separate from *your* numbers; "Numbers I need to remember" with memo status, verification and memorized toggle |
| **Framework Library** | 43 frameworks/methodologies; usage type *personally used / learning material / general* — only upgraded by evidence |
| **Industry & Research** | Research notes per industry with per-fact status (verified / historical / estimated / hypothesis / requires update) and publication dates |
| **Interview Preparation** | JD paste/upload → requirement extraction → requirement-to-case matching with confidence & evidence → 12-section preparation pack (saved workspace, checklist), export **Markdown & PDF** |
| **Practice Studio** | 9 modes (weakness, high-frequency, thinking, follow-up challenge, cross-role, mock interview, case recall, metrics recall, framework application). **Socratic by default** (8 guided stages) or Direct mode with example answers. Every attempt scored, saved, compared to the previous one; recommended next exercise |
| **Progress Analytics** | Core metrics, trends, heatmap, weakness-pattern detection with targeted practice links, dimension averages, practice frequency, mastery distribution, recall accuracy |
| **Knowledge Import** | Multi-file upload (PDF, DOCX, PPTX, XLSX, CSV, TXT, MD, HTML, audio), SHA-256 duplicate detection, read-only originals, page/slide/section/sheet+cell/timestamp provenance, background jobs with status, **review queue** (approve / edit / reject / merge / link to case / confirm ownership & verification), conflict flags |
| **Ask & Knowledge Graph** | Hybrid search (FTS5 BM25 + vectors + metadata filters + rerank) across 3 collections; natural-language Q&A grouped by evidence type; graph explorer + competency coverage gaps |
| **Question coach** | Per question: every past answer + review notes, a recommended answer, new practice attempts by voice or text with AI feedback and an improved version |
| **Flashcards** | Question → answer (voice or typed) → reference answer → rate (again / hard / good / easy); spaced repetition; due-today, asked-only and all decks |
| **Settings** | Provider switching, "what leaves this machine" table, AI audit log, demo reset/delete, ZIP export, SQLite backup, reindex, delete-all-real-data |

Spaced repetition: weak 1d · needs improvement 2.5d · good 6d · strong 14d · mastered 30d. **Mastered** requires
3 consecutive good/strong attempts *including at least one variation* of the question.

## Data integrity rules (enforced in code)

- **Demo vs real** — every row has `data_origin`; demo rows show a `DEMO` badge; reset/delete never touch real rows (tested).
- **Never overwrite** — original answers, transcripts and uploaded files are immutable; improvements are new versions.
- **Evidence first** — AI prompts receive only stored records as evidence and must use `[placeholders]` for missing facts;
  the offline coach only restructures your own sentences. Search/Q&A results carry evidence labels.
- **Traceability** — extracted items keep source file, page/slide, section, sheet/cell range, timestamp, extractor and confidence.
- **No silent resolution** — conflicting numbers are stored together and flagged.

## Docs

[SETUP.md](SETUP.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) ·
[API_DOCUMENTATION.md](API_DOCUMENTATION.md)

## Privacy

The app has no login and is meant to run on your own computer. Your interview records, documents and API key live
only in `data/` and `.env`, both git-ignored. When AI is on, the question and the relevant records are sent to the
provider you chose; the app shows this on screen and logs every call (Settings → audit log).

## License

[MIT](LICENSE)
