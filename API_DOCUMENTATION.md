# API Documentation

Base URL: `http://localhost:8000` (the frontend proxies `/api/*`). Interactive docs: **http://localhost:8000/docs** (OpenAPI/Swagger).

Conventions: JSON in/out; list endpoints accept `?origin=demo|real` (omit for both) and `?q=` text search; generic CRUD resources support `GET /x`, `GET /x/{id}`, `POST /x`, `PATCH /x/{id}`, `DELETE /x/{id}`. Errors return `{"detail": "…"}` with a 4xx/5xx status.

## Analytics

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/dashboard` | Dashboard |
| `GET` | `/api/progress` | Progress |

## Experience

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/achievements` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/achievements` | Create Item |
| `DELETE` | `/api/achievements/{item_id}` | Delete Item |
| `GET` | `/api/achievements/{item_id}` | Get Item |
| `PATCH` | `/api/achievements/{item_id}` | Update Item |
| `GET` | `/api/cases` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/cases` | Create Item |
| `POST` | `/api/cases/retrieve` | Case retrieval by natural-language query + optional competency/function/category filters (README §6.4). |
| `POST` | `/api/cases/{case_id}/links` | Attach metrics/frameworks to a case: {"metric_ids": [...], "framework_ids": [...]} |
| `DELETE` | `/api/cases/{item_id}` | Delete Item |
| `GET` | `/api/cases/{item_id}` | Get Item |
| `PATCH` | `/api/cases/{item_id}` | Update Item |
| `GET` | `/api/companies` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/companies` | Create Item |
| `DELETE` | `/api/companies/{item_id}` | Delete Item |
| `GET` | `/api/companies/{item_id}` | Get Item |
| `PATCH` | `/api/companies/{item_id}` | Update Item |
| `GET` | `/api/projects` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/projects` | Create Item |
| `DELETE` | `/api/projects/{item_id}` | Delete Item |
| `GET` | `/api/projects/{item_id}` | Get Item |
| `PATCH` | `/api/projects/{item_id}` | Update Item |
| `GET` | `/api/stories` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/stories` | Create Item |
| `DELETE` | `/api/stories/{item_id}` | Delete Item |
| `GET` | `/api/stories/{item_id}` | Get Item |
| `PATCH` | `/api/stories/{item_id}` | Update Item |

## Import

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/import/candidates` | Candidates |
| `POST` | `/api/import/candidates/merge` | Merge duplicates: keep `keep_id`, mark others merged (their payloads appended under `merged_from`). |
| `PATCH` | `/api/import/candidates/{cid}` | Edit Candidate |
| `POST` | `/api/import/candidates/{cid}/approve` | Approve a candidate → create the real knowledge-base record with provenance. |
| `POST` | `/api/import/candidates/{cid}/reject` | Reject |
| `GET` | `/api/import/categories` | Categories |
| `GET` | `/api/import/files` | List Files |
| `DELETE` | `/api/import/files/{fid}` | Delete File |
| `GET` | `/api/import/files/{fid}` | File Detail |
| `PATCH` | `/api/import/files/{fid}` | Edit metadata only (category, company, project, date, title). The original file is never modified. |
| `GET` | `/api/import/files/{fid}/original` | Original |
| `POST` | `/api/import/files/{fid}/reprocess` | Reprocess |
| `GET` | `/api/import/integrations` | Integrations |
| `POST` | `/api/import/upload` | Upload |
| `GET` | `/api/jobs` | Jobs |
| `GET` | `/api/jobs/{jid}` | Job |

## Interviews

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/answers/{aid}/evaluate` | Evaluate Answer |
| `POST` | `/api/answers/{aid}/preferred` | Mark as Final Preferred Answer: creates a *copy* with version_type=final_preferred (source kept). |
| `GET` | `/api/interviews` | List Interviews |
| `POST` | `/api/interviews` | Create Interview |
| `DELETE` | `/api/interviews/{iid}` | Delete Interview |
| `GET` | `/api/interviews/{iid}` | Interview Detail |
| `PATCH` | `/api/interviews/{iid}` | Update Interview |
| `POST` | `/api/interviews/{iid}/evaluate` | Evaluate |
| `POST` | `/api/interviews/{iid}/process` | Process |
| `POST` | `/api/interviews/{iid}/transcript` | New transcript version (manual correction or re-upload). Earlier versions are retained. |
| `POST` | `/api/interviews/{iid}/transcript/{tid}/activate` | Activate Transcript |
| `POST` | `/api/interviews/{iid}/upload` | Upload audio/video/transcript/document for an interview. Audio is transcribed in the background. |
| `GET` | `/api/question-clusters` | Clusters |
| `POST` | `/api/question-clusters/merge` | Manually merge questions into one locked cluster: {"question_ids": [...], "name": optional} |
| `POST` | `/api/question-clusters/recluster` | Recluster |
| `GET` | `/api/questions` | List Questions |
| `POST` | `/api/questions` | Create Question |
| `GET` | `/api/questions/{qid}` | Question Detail |
| `PATCH` | `/api/questions/{qid}` | Update Question |
| `POST` | `/api/questions/{qid}/answers` | Add Answer Version |
| `POST` | `/api/questions/{qid}/split` | Remove a question from its cluster into its own locked cluster. |
| `GET` | `/api/taxonomy/questions` | Question Taxonomy |

## Knowledge

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/frameworks` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/frameworks` | Create Item |
| `DELETE` | `/api/frameworks/{item_id}` | Delete Item |
| `GET` | `/api/frameworks/{item_id}` | Get Item |
| `PATCH` | `/api/frameworks/{item_id}` | Update Item |
| `GET` | `/api/key-numbers` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/key-numbers` | Create Item |
| `DELETE` | `/api/key-numbers/{item_id}` | Delete Item |
| `GET` | `/api/key-numbers/{item_id}` | Get Item |
| `PATCH` | `/api/key-numbers/{item_id}` | Update Item |
| `POST` | `/api/key-numbers/{kid}/memorized` | Toggle Memorized |
| `GET` | `/api/metric-definitions` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/metric-definitions` | Create Item |
| `DELETE` | `/api/metric-definitions/{item_id}` | Delete Item |
| `GET` | `/api/metric-definitions/{item_id}` | Get Item |
| `PATCH` | `/api/metric-definitions/{item_id}` | Update Item |
| `GET` | `/api/metrics` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/metrics` | Create Item |
| `DELETE` | `/api/metrics/{item_id}` | Delete Item |
| `GET` | `/api/metrics/{item_id}` | Get Item |
| `PATCH` | `/api/metrics/{item_id}` | Update Item |

## Practice

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/practice/modes` | Modes |
| `GET` | `/api/practice/review-queue` | Review Queue |
| `GET` | `/api/practice/sessions` | Sessions |
| `POST` | `/api/practice/sessions` | Start |
| `GET` | `/api/practice/sessions/{sid}` | Session |
| `POST` | `/api/practice/sessions/{sid}/turn` | Turn |

## Prep

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/jds` | List Jds |
| `POST` | `/api/jds` | Create Jd |
| `DELETE` | `/api/jds/{jid}` | Delete Jd |
| `GET` | `/api/jds/{jid}` | Jd Detail |
| `POST` | `/api/jds/{jid}/match` | Match |
| `POST` | `/api/jds/{jid}/pack` | Make Pack |
| `PATCH` | `/api/pack-items/{iid}` | Toggle Item |
| `GET` | `/api/packs/{pid}` | Pack Detail |
| `GET` | `/api/packs/{pid}/export.md` | Export Md |
| `GET` | `/api/packs/{pid}/export.pdf` | Export Pdf |

## Research

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/industries` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/industries` | Create Item |
| `DELETE` | `/api/industries/{item_id}` | Delete Item |
| `GET` | `/api/industries/{item_id}` | Get Item |
| `PATCH` | `/api/industries/{item_id}` | Update Item |
| `GET` | `/api/research` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/research` | Create Item |
| `GET` | `/api/research-facts` | List with optional ?origin=demo/real, ?q= text search and equality filters on whitelisted columns. |
| `POST` | `/api/research-facts` | Create Item |
| `DELETE` | `/api/research-facts/{item_id}` | Delete Item |
| `GET` | `/api/research-facts/{item_id}` | Get Item |
| `PATCH` | `/api/research-facts/{item_id}` | Update Item |
| `DELETE` | `/api/research/{item_id}` | Delete Item |
| `GET` | `/api/research/{item_id}` | Get Item |
| `PATCH` | `/api/research/{item_id}` | Update Item |

## Search

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/ask` | Natural-language question over all collections with evidence-labelled answer (README §10.2, §15.3). |
| `GET` | `/api/graph` | Nodes + edges for the knowledge graph: explicit relations plus derived competency edges. |
| `GET` | `/api/search` | Global Search |

## System

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/ai-log` | Ai Log |
| `POST` | `/api/backup` | Consistent SQLite online backup into data/backups/. |
| `POST` | `/api/data/delete-real` | Delete ALL real data. Requires {"confirm": "DELETE MY DATA"}. |
| `GET` | `/api/data/stats` | Stats |
| `POST` | `/api/demo/delete` | Delete every demo record. Real records are untouched (verified by tests/test_separation.py). |
| `POST` | `/api/demo/reset` | Reset Demo |
| `GET` | `/api/export` | ZIP with one JSON file per table (filtered by origin) + original uploaded files. |
| `GET` | `/api/health` | Health |
| `POST` | `/api/reindex` | Reindex |
| `GET` | `/api/settings` | Get Settings |
| `PATCH` | `/api/settings` | Switch providers at runtime (API keys are only read from environment variables, never via the API). |
| `GET` | `/api/taxonomy` | Taxonomy |
