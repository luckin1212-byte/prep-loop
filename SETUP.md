# Setup

## Requirements
- Python 3.11+ (tested 3.13), Node.js 20+ (tested 24), macOS/Linux.
- Optional: `ANTHROPIC_API_KEY` and/or `OPENAI_API_KEY`. Optional local transcription: `pip install faster-whisper`.

## One command
```bash
./start.sh
```
First run creates `backend/.venv`, installs Python and npm dependencies, creates `data/career_intelligence.db`,
seeds the reference library + demo data, and starts both servers.

## Manual
```bash
# backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000          # http://localhost:8000/docs

# frontend (new terminal)
cd frontend
npm install
npm run dev -- --port 3000                           # http://localhost:3000
```
The frontend proxies `/api/*` to `BACKEND_URL` (default `http://127.0.0.1:8000`).
For a production build: `npm run build && npm start`.

## Configuration (`.env` in the project root)
See [.env.example](.env.example). Key settings:

| Variable | Default | Meaning |
|---|---|---|
| `AI_PROVIDER` | `anthropic` | `anthropic`, `openai`, or `local`. Falls back to `local` automatically if the key is missing. |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Any Claude model ID. |
| `EMBEDDING_PROVIDER` | `local` | `local` (offline, default) or `openai`. After switching, run **Settings → Rebuild search index**. |
| `TRANSCRIPTION_PROVIDER` | `openai` | `openai` (sends audio to OpenAI), `faster_whisper` (local), `none`. |
| `DATABASE_URL` | `sqlite:///./data/career_intelligence.db` | SQLite file; see ARCHITECTURE.md for PostgreSQL. |

API keys are read only from the environment; the UI never accepts or stores them.

## Tests
```bash
cd backend && .venv/bin/python -m pytest -q
```
`tests/test_e2e.py` runs the 8 acceptance workflows from the spec (§22.1) against a temporary database with
`AI_PROVIDER=local` (no external calls).

## Importing your real materials
1. In the sidebar set **Data shown → Real** (new records are saved as real unless the filter is *Demo*).
2. **Knowledge Import → Upload**: choose a category (Interview Records, Project Experiences, …), optional company/project, select many files.
3. Watch **Jobs**; then work through **Review queue**: approve cases, confirm numbers (verified / requires verification), link numbers/metrics/frameworks to cases, reject noise.
4. Interviews: **Interview Library → New interview** (paste transcript or upload audio), then *Extract questions* → *Run AI review*.
5. When you no longer need examples: **Settings → Delete demo data** (real data is untouched).

## Backups & export
- **Settings → Back up database** writes a consistent SQLite snapshot to `data/backups/`.
- **Settings → Export** downloads a ZIP with every table as JSON plus original files.
- Everything lives under `data/` — copy that folder to move the app to another machine.

## Troubleshooting
- *"is the backend running on :8000?"* on the dashboard → start the backend first.
- Audio stays "running" → check **Knowledge Import → Jobs** for the error (usually a missing `OPENAI_API_KEY`).
- Legacy `.doc/.ppt/.xls` → re-save as `.docx/.pptx/.xlsx` (originals stay untouched).
- Port 8000 busy → `BACKEND_URL=http://127.0.0.1:8010 npm run dev` and start uvicorn on 8010.
