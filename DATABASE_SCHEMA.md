# Database Schema

SQLite (WAL, foreign keys ON) via SQLAlchemy. 40 tables + `chunks_fts` (FTS5) + `schema_migrations`.
Full column-level reference (generated from the models): [docs/schema_tables.md](docs/schema_tables.md).

## Conventions (every table)
| Column | Purpose |
|---|---|
| `id` | 32-char UUID hex — stable across export/import and PostgreSQL migration |
| `data_origin` | `demo` \| `real` (indexed). Mandatory demo/real separation |
| `created_at`, `updated_at` | UTC timestamps |

List-like attributes (competencies, steps, scores, evaluation…) are JSON text for portability; cross-entity links use FK
columns, junction tables (`case_metrics`, `case_frameworks`) and the generic `relations` graph table.

## Entity groups

**Source management** — `sources`, `source_files` (original path, sha256, duplicate_of, category, status, extracted text),
`document_chunks` (collection, entity_type/id, text, page, section, sheet, cell_range, ts_start/end, embedding, meta),
`ingestion_jobs` (type, status, progress, message, error, external_ai), `extraction_candidates` (item_type, payload, confidence,
provenance, conflict_note, status pending/approved/rejected/merged, approved_entity_*).

**Interview management** — `companies`, `interviews` (metadata, status, current_transcript_id), `transcript_versions`
(append-only), `question_clusters` (locked flag), `questions` (normalized text, category/subcategory, type, function,
competencies, cluster, mastery_status, times_asked), `interview_question_instances` (exact original wording, parent_instance_id
for follow-ups, timestamps, completeness, feedback), `answer_versions` (original | ai_improved | practice | final_preferred | manual;
scores, evaluation, evaluator — never updated in place except evaluation of the same original), `practice_sessions`
(mode, socratic, turns JSON, config queue), `practice_attempts` (prompt, variation flag, answer, thinking notes, scores,
previous_attempt_id).

**Experience management** — `projects`, `cases` (all §6.2 fields, ownership_type, verification_status, source_file_ids,
last_practiced_at), `stories` (case_id + project_id; angle, competencies, potential questions), `achievements`
(contribution_type individual/team/company; initiative_status proposed/implemented/experimentally_validated/estimated;
verification; `conflict_group` — rows sharing a group are conflicting figures kept side by side), `case_metrics`, `case_frameworks`.

**Professional knowledge** — `metrics` (knowledge_type general_definition/personal/benchmark/ai_estimate), `metric_definitions`,
`key_numbers` (value, unit, period, geography, source, verification_status, memo_status, memorized), `frameworks`
(kind framework/methodology, usage_type personally_used/learning_material/ai_general), `methodologies`, `industries`,
`research_documents`, `research_facts` (status verified/historical/estimated/hypothesis/requires_update, publication_date, source_url).

**JD matching** — `job_descriptions`, `job_requirements`, `competencies`, `requirement_case_matches` (score, rationale,
evidence, confidence), `preparation_packs` (content JSON + markdown), `preparation_items` (checklist).

**Learning & progress** — `improvement_patterns` (one row per detected weakness pattern per evaluation), `review_schedule`
(interval, next_review, streak, variation_success, mastered), `learning_progress` (competency × function × score × time),
`knowledge_recall_attempts`.

**Graph & audit** — `relations` (src_type/src_id —rel→ dst_type/dst_id; e.g. case `uses_metric` metric,
case `contains_story` story, question `related_case` case), `ai_call_log`.

## Indexes
`data_origin` on every table; FKs; `questions(category, subcategory, job_function)`, `interviews(interview_date, company_name)`,
`document_chunks(collection, entity_type, entity_id)`, `review_schedule(item_type, item_id, next_review)`,
`relations(src_type, src_id)` and `(dst_type, dst_id)`, `source_files.sha256`.

## Migrations
`app/migrations.py` records applied steps in `schema_migrations` and auto-adds new nullable model columns to existing
tables, so upgrading never requires recreating the database. The `demo_seeded` marker ensures demo data is created once
and only returns through **Reset demo data**.
