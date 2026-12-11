# Generated table reference

### `ai_call_log`

| Column | Type | Notes |
|---|---|---|
| `task` | VARCHAR(64) |  |
| `provider` | VARCHAR(32) |  |
| `model` | VARCHAR(64) |  |
| `external` | BOOLEAN |  |
| `chars_sent` | INTEGER |  |
| `ok` | BOOLEAN |  |
| `error` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `companies`

| Column | Type | Notes |
|---|---|---|
| `name` | VARCHAR(255) | indexed |
| `industry` | VARCHAR(128) |  |
| `description` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `competencies`

| Column | Type | Notes |
|---|---|---|
| `name` | VARCHAR(128) |  |
| `description` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `frameworks`

| Column | Type | Notes |
|---|---|---|
| `kind` | VARCHAR(16) |  |
| `name` | VARCHAR(255) | indexed |
| `category` | VARCHAR(64) | indexed |
| `definition` | TEXT |  |
| `purpose` | TEXT |  |
| `when_to_use` | TEXT |  |
| `steps` | TEXT |  |
| `example` | TEXT |  |
| `related_metrics` | TEXT |  |
| `common_mistakes` | TEXT |  |
| `limitations` | TEXT |  |
| `usage_type` | VARCHAR(32) |  |
| `source` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `industries`

| Column | Type | Notes |
|---|---|---|
| `name` | VARCHAR(128) |  |
| `description` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `knowledge_recall_attempts`

| Column | Type | Notes |
|---|---|---|
| `recall_type` | VARCHAR(16) |  |
| `item_id` | VARCHAR(32) |  |
| `prompt` | TEXT |  |
| `response` | TEXT |  |
| `score` | FLOAT |  |
| `feedback` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `learning_progress`

| Column | Type | Notes |
|---|---|---|
| `competency` | VARCHAR(128) | indexed |
| `job_function` | VARCHAR(64) | indexed |
| `score` | FLOAT |  |
| `source_type` | VARCHAR(32) |  |
| `source_id` | VARCHAR(32) |  |
| `recorded_at` | DATETIME | indexed |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `metrics`

| Column | Type | Notes |
|---|---|---|
| `name` | VARCHAR(255) | indexed |
| `abbreviation` | VARCHAR(32) | indexed |
| `category` | VARCHAR(64) | indexed |
| `definition` | TEXT |  |
| `formula` | TEXT |  |
| `numerator` | TEXT |  |
| `denominator` | TEXT |  |
| `unit` | VARCHAR(32) |  |
| `business_meaning` | TEXT |  |
| `when_to_use` | TEXT |  |
| `factors` | TEXT |  |
| `misinterpretations` | TEXT |  |
| `related_metrics` | TEXT |  |
| `knowledge_type` | VARCHAR(32) |  |
| `source` | TEXT |  |
| `verification_status` | VARCHAR(32) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `question_clusters`

| Column | Type | Notes |
|---|---|---|
| `name` | VARCHAR(512) |  |
| `description` | TEXT |  |
| `category` | VARCHAR(64) |  |
| `job_function` | VARCHAR(64) |  |
| `competencies` | TEXT |  |
| `locked` | BOOLEAN |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `relations`

| Column | Type | Notes |
|---|---|---|
| `src_type` | VARCHAR(32) |  |
| `src_id` | VARCHAR(32) |  |
| `rel` | VARCHAR(64) |  |
| `dst_type` | VARCHAR(32) |  |
| `dst_id` | VARCHAR(32) |  |
| `weight` | FLOAT |  |
| `note` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `review_schedule`

| Column | Type | Notes |
|---|---|---|
| `item_type` | VARCHAR(16) | indexed |
| `item_id` | VARCHAR(32) | indexed |
| `interval_days` | FLOAT |  |
| `next_review` | DATETIME | indexed |
| `last_result` | VARCHAR(32) |  |
| `success_streak` | INTEGER |  |
| `variation_success` | BOOLEAN |  |
| `mastered` | BOOLEAN |  |
| `attempts` | INTEGER |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `sources`

| Column | Type | Notes |
|---|---|---|
| `kind` | VARCHAR(32) |  |
| `name` | VARCHAR(255) |  |
| `description` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `methodologies`

| Column | Type | Notes |
|---|---|---|
| `name` | VARCHAR(255) |  |
| `description` | TEXT |  |
| `framework_id` | VARCHAR(32) | FK → `frameworks.id` (SET NULL), indexed |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `metric_definitions`

| Column | Type | Notes |
|---|---|---|
| `metric_id` | VARCHAR(32) | FK → `metrics.id` (CASCADE), indexed |
| `definition` | TEXT |  |
| `formula` | TEXT |  |
| `context` | TEXT |  |
| `knowledge_type` | VARCHAR(32) |  |
| `source` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `projects`

| Column | Type | Notes |
|---|---|---|
| `company_id` | VARCHAR(32) | FK → `companies.id` (SET NULL), indexed |
| `company_name` | VARCHAR(255) | indexed |
| `title` | VARCHAR(512) |  |
| `industry` | VARCHAR(128) |  |
| `start_date` | VARCHAR(32) |  |
| `end_date` | VARCHAR(32) |  |
| `summary` | TEXT |  |
| `my_role` | TEXT |  |
| `verification_status` | VARCHAR(32) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `questions`

| Column | Type | Notes |
|---|---|---|
| `text` | TEXT |  |
| `category` | VARCHAR(64) | indexed |
| `subcategory` | VARCHAR(128) | indexed |
| `question_type` | VARCHAR(32) |  |
| `job_function` | VARCHAR(64) | indexed |
| `competencies` | TEXT |  |
| `cluster_id` | VARCHAR(32) | FK → `question_clusters.id` (SET NULL), indexed |
| `difficulty` | INTEGER |  |
| `mastery_status` | VARCHAR(32) |  |
| `times_asked` | INTEGER |  |
| `is_generated` | BOOLEAN |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `source_files`

| Column | Type | Notes |
|---|---|---|
| `source_id` | VARCHAR(32) | FK → `sources.id` (SET NULL), indexed |
| `filename` | VARCHAR(512) |  |
| `stored_path` | VARCHAR(1024) |  |
| `mime_type` | VARCHAR(128) |  |
| `extension` | VARCHAR(16) |  |
| `size_bytes` | INTEGER |  |
| `sha256` | VARCHAR(64) | indexed |
| `category` | VARCHAR(64) | indexed |
| `title` | VARCHAR(512) |  |
| `company` | VARCHAR(255) |  |
| `project` | VARCHAR(255) |  |
| `doc_date` | VARCHAR(32) |  |
| `status` | VARCHAR(32) |  |
| `duplicate_of` | VARCHAR(32) | FK → `source_files.id` (SET NULL), indexed |
| `page_count` | INTEGER |  |
| `text_chars` | INTEGER |  |
| `extracted_text` | TEXT |  |
| `meta` | TEXT |  |
| `error` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `cases`

| Column | Type | Notes |
|---|---|---|
| `project_id` | VARCHAR(32) | FK → `projects.id` (CASCADE), indexed |
| `code` | VARCHAR(32) |  |
| `title` | VARCHAR(512) |  |
| `company_name` | VARCHAR(255) | indexed |
| `industry` | VARCHAR(128) |  |
| `project_date` | VARCHAR(64) |  |
| `category` | VARCHAR(64) | indexed |
| `subcategory` | VARCHAR(128) |  |
| `business_context` | TEXT |  |
| `problem` | TEXT |  |
| `objective` | TEXT |  |
| `kpis` | TEXT |  |
| `my_role` | TEXT |  |
| `ownership` | TEXT |  |
| `ownership_type` | VARCHAR(32) |  |
| `research` | TEXT |  |
| `hypothesis` | TEXT |  |
| `strategy` | TEXT |  |
| `alternatives` | TEXT |  |
| `execution` | TEXT |  |
| `challenges` | TEXT |  |
| `decisions` | TEXT |  |
| `results` | TEXT |  |
| `lessons` | TEXT |  |
| `competencies` | TEXT |  |
| `job_functions` | TEXT |  |
| `keywords` | TEXT |  |
| `source_file_ids` | TEXT |  |
| `verification_status` | VARCHAR(32) |  |
| `last_practiced_at` | DATETIME |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `document_chunks`

| Column | Type | Notes |
|---|---|---|
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (CASCADE), indexed |
| `collection` | VARCHAR(16) | indexed |
| `entity_type` | VARCHAR(32) | indexed |
| `entity_id` | VARCHAR(32) | indexed |
| `chunk_index` | INTEGER |  |
| `text` | TEXT |  |
| `page` | INTEGER |  |
| `section` | VARCHAR(512) |  |
| `sheet` | VARCHAR(128) |  |
| `cell_range` | VARCHAR(64) |  |
| `ts_start` | FLOAT |  |
| `ts_end` | FLOAT |  |
| `embedding` | TEXT |  |
| `embedding_model` | VARCHAR(64) |  |
| `meta` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `extraction_candidates`

| Column | Type | Notes |
|---|---|---|
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (CASCADE), indexed |
| `item_type` | VARCHAR(32) | indexed |
| `title` | VARCHAR(512) |  |
| `payload` | TEXT |  |
| `confidence` | FLOAT |  |
| `status` | VARCHAR(16) | indexed |
| `provenance` | TEXT |  |
| `conflict_note` | TEXT |  |
| `approved_entity_type` | VARCHAR(32) |  |
| `approved_entity_id` | VARCHAR(32) |  |
| `extractor` | VARCHAR(64) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `improvement_patterns`

| Column | Type | Notes |
|---|---|---|
| `pattern` | VARCHAR(64) | indexed |
| `source_type` | VARCHAR(32) |  |
| `source_id` | VARCHAR(32) |  |
| `question_id` | VARCHAR(32) | FK → `questions.id` (CASCADE), indexed |
| `detail` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `ingestion_jobs`

| Column | Type | Notes |
|---|---|---|
| `job_type` | VARCHAR(32) |  |
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (CASCADE), indexed |
| `target_type` | VARCHAR(32) |  |
| `target_id` | VARCHAR(32) |  |
| `status` | VARCHAR(16) | indexed |
| `progress` | FLOAT |  |
| `message` | TEXT |  |
| `error` | TEXT |  |
| `result` | TEXT |  |
| `external_ai` | BOOLEAN |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `interviews`

| Column | Type | Notes |
|---|---|---|
| `company_id` | VARCHAR(32) | FK → `companies.id` (SET NULL), indexed |
| `company_name` | VARCHAR(255) | indexed |
| `position` | VARCHAR(255) |  |
| `job_function` | VARCHAR(64) | indexed |
| `industry` | VARCHAR(128) |  |
| `stage` | VARCHAR(64) |  |
| `interview_date` | DATE | indexed |
| `language` | VARCHAR(16) |  |
| `interviewer` | VARCHAR(255) |  |
| `notes` | TEXT |  |
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (SET NULL), indexed |
| `status` | VARCHAR(32) |  |
| `outcome` | VARCHAR(32) |  |
| `summary` | TEXT |  |
| `current_transcript_id` | VARCHAR(32) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `job_descriptions`

| Column | Type | Notes |
|---|---|---|
| `company` | VARCHAR(255) |  |
| `position` | VARCHAR(255) |  |
| `job_function` | VARCHAR(64) |  |
| `seniority` | VARCHAR(64) |  |
| `raw_text` | TEXT |  |
| `extracted` | TEXT |  |
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (SET NULL), indexed |
| `interview_date` | DATE |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `research_documents`

| Column | Type | Notes |
|---|---|---|
| `industry_id` | VARCHAR(32) | FK → `industries.id` (SET NULL), indexed |
| `title` | VARCHAR(512) |  |
| `market_size` | TEXT |  |
| `market_growth` | TEXT |  |
| `customer_segments` | TEXT |  |
| `consumer_behavior` | TEXT |  |
| `competitors` | TEXT |  |
| `business_models` | TEXT |  |
| `revenue_models` | TEXT |  |
| `trends` | TEXT |  |
| `opportunities` | TEXT |  |
| `risks` | TEXT |  |
| `strategic_implications` | TEXT |  |
| `source` | TEXT |  |
| `source_url` | TEXT |  |
| `publication_date` | VARCHAR(32) |  |
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (SET NULL), indexed |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `achievements`

| Column | Type | Notes |
|---|---|---|
| `case_id` | VARCHAR(32) | FK → `cases.id` (CASCADE), indexed |
| `project_id` | VARCHAR(32) | FK → `projects.id` (CASCADE), indexed |
| `statement` | TEXT |  |
| `metric_name` | VARCHAR(128) |  |
| `value` | VARCHAR(64) |  |
| `unit` | VARCHAR(32) |  |
| `period` | VARCHAR(64) |  |
| `contribution_type` | VARCHAR(32) |  |
| `initiative_status` | VARCHAR(32) |  |
| `verification_status` | VARCHAR(32) |  |
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (SET NULL), indexed |
| `source_ref` | TEXT |  |
| `conflict_group` | VARCHAR(32) | indexed |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `case_frameworks`

| Column | Type | Notes |
|---|---|---|
| `case_id` | VARCHAR(32) | FK → `cases.id` (CASCADE), indexed |
| `framework_id` | VARCHAR(32) | FK → `frameworks.id` (CASCADE), indexed |
| `note` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `case_metrics`

| Column | Type | Notes |
|---|---|---|
| `case_id` | VARCHAR(32) | FK → `cases.id` (CASCADE), indexed |
| `metric_id` | VARCHAR(32) | FK → `metrics.id` (CASCADE), indexed |
| `note` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `interview_question_instances`

| Column | Type | Notes |
|---|---|---|
| `interview_id` | VARCHAR(32) | FK → `interviews.id` (CASCADE), indexed |
| `question_id` | VARCHAR(32) | FK → `questions.id` (SET NULL), indexed |
| `parent_instance_id` | VARCHAR(32) | FK → `interview_question_instances.id` (CASCADE), indexed |
| `order_index` | INTEGER |  |
| `original_text` | TEXT |  |
| `is_follow_up` | BOOLEAN |  |
| `ts_start` | FLOAT |  |
| `ts_end` | FLOAT |  |
| `answer_completeness` | VARCHAR(32) |  |
| `interviewer_feedback` | TEXT |  |
| `clarifications` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `job_requirements`

| Column | Type | Notes |
|---|---|---|
| `jd_id` | VARCHAR(32) | FK → `job_descriptions.id` (CASCADE), indexed |
| `text` | TEXT |  |
| `req_type` | VARCHAR(32) |  |
| `competency` | VARCHAR(128) |  |
| `priority` | VARCHAR(16) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `key_numbers`

| Column | Type | Notes |
|---|---|---|
| `label` | VARCHAR(512) |  |
| `value` | VARCHAR(64) |  |
| `unit` | VARCHAR(32) |  |
| `metric_id` | VARCHAR(32) | FK → `metrics.id` (SET NULL), indexed |
| `metric_definition` | TEXT |  |
| `period` | VARCHAR(64) |  |
| `geography` | VARCHAR(64) |  |
| `project_id` | VARCHAR(32) | FK → `projects.id` (SET NULL), indexed |
| `case_id` | VARCHAR(32) | FK → `cases.id` (SET NULL), indexed |
| `source` | TEXT |  |
| `source_file_id` | VARCHAR(32) | FK → `source_files.id` (SET NULL), indexed |
| `verification_status` | VARCHAR(32) |  |
| `memo_status` | VARCHAR(32) |  |
| `memorized` | BOOLEAN |  |
| `knowledge_type` | VARCHAR(32) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `practice_sessions`

| Column | Type | Notes |
|---|---|---|
| `mode` | VARCHAR(32) | indexed |
| `socratic` | BOOLEAN |  |
| `status` | VARCHAR(16) |  |
| `title` | VARCHAR(512) |  |
| `config` | TEXT |  |
| `turns` | TEXT |  |
| `question_id` | VARCHAR(32) | FK → `questions.id` (SET NULL), indexed |
| `case_id` | VARCHAR(32) | FK → `cases.id` (SET NULL), indexed |
| `jd_id` | VARCHAR(32) | FK → `job_descriptions.id` (SET NULL), indexed |
| `ended_at` | DATETIME |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `preparation_packs`

| Column | Type | Notes |
|---|---|---|
| `jd_id` | VARCHAR(32) | FK → `job_descriptions.id` (CASCADE), indexed |
| `title` | VARCHAR(512) |  |
| `content` | TEXT |  |
| `markdown` | TEXT |  |
| `generator` | VARCHAR(64) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `research_facts`

| Column | Type | Notes |
|---|---|---|
| `research_document_id` | VARCHAR(32) | FK → `research_documents.id` (CASCADE), indexed |
| `industry_id` | VARCHAR(32) | FK → `industries.id` (SET NULL), indexed |
| `field` | VARCHAR(64) |  |
| `statement` | TEXT |  |
| `value` | VARCHAR(64) |  |
| `status` | VARCHAR(32) |  |
| `source` | TEXT |  |
| `source_url` | TEXT |  |
| `publication_date` | VARCHAR(32) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `stories`

| Column | Type | Notes |
|---|---|---|
| `case_id` | VARCHAR(32) | FK → `cases.id` (CASCADE), indexed |
| `project_id` | VARCHAR(32) | FK → `projects.id` (CASCADE), indexed |
| `title` | VARCHAR(512) |  |
| `angle` | VARCHAR(128) |  |
| `context` | TEXT |  |
| `problem` | TEXT |  |
| `objective` | TEXT |  |
| `my_role` | TEXT |  |
| `analysis` | TEXT |  |
| `actions` | TEXT |  |
| `results` | TEXT |  |
| `competencies` | TEXT |  |
| `job_functions` | TEXT |  |
| `potential_questions` | TEXT |  |
| `verification_status` | VARCHAR(32) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `transcript_versions`

| Column | Type | Notes |
|---|---|---|
| `interview_id` | VARCHAR(32) | FK → `interviews.id` (CASCADE), indexed |
| `version` | INTEGER |  |
| `provider` | VARCHAR(64) |  |
| `text` | TEXT |  |
| `segments` | TEXT |  |
| `note` | TEXT |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `practice_attempts`

| Column | Type | Notes |
|---|---|---|
| `session_id` | VARCHAR(32) | FK → `practice_sessions.id` (CASCADE), indexed |
| `question_id` | VARCHAR(32) | FK → `questions.id` (SET NULL), indexed |
| `prompt_text` | TEXT |  |
| `is_variation` | BOOLEAN |  |
| `answer_text` | TEXT |  |
| `thinking_notes` | TEXT |  |
| `overall_score` | FLOAT |  |
| `scores` | TEXT |  |
| `evaluation` | TEXT |  |
| `performance` | VARCHAR(32) |  |
| `previous_attempt_id` | VARCHAR(32) | FK → `practice_attempts.id` (SET NULL), indexed |
| `evaluator` | VARCHAR(64) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `preparation_items`

| Column | Type | Notes |
|---|---|---|
| `pack_id` | VARCHAR(32) | FK → `preparation_packs.id` (CASCADE), indexed |
| `section` | VARCHAR(64) |  |
| `ref_type` | VARCHAR(32) |  |
| `ref_id` | VARCHAR(32) |  |
| `title` | TEXT |  |
| `detail` | TEXT |  |
| `done` | BOOLEAN |  |
| `order_index` | INTEGER |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `requirement_case_matches`

| Column | Type | Notes |
|---|---|---|
| `requirement_id` | VARCHAR(32) | FK → `job_requirements.id` (CASCADE), indexed |
| `case_id` | VARCHAR(32) | FK → `cases.id` (CASCADE), indexed |
| `story_id` | VARCHAR(32) | FK → `stories.id` (CASCADE), indexed |
| `score` | FLOAT |  |
| `rationale` | TEXT |  |
| `evidence` | TEXT |  |
| `confidence` | VARCHAR(16) |  |
| `priority` | VARCHAR(16) |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

### `answer_versions`

| Column | Type | Notes |
|---|---|---|
| `question_id` | VARCHAR(32) | FK → `questions.id` (CASCADE), indexed |
| `instance_id` | VARCHAR(32) | FK → `interview_question_instances.id` (CASCADE), indexed |
| `attempt_id` | VARCHAR(32) | FK → `practice_attempts.id` (CASCADE), indexed |
| `version_type` | VARCHAR(32) | indexed |
| `label` | VARCHAR(128) |  |
| `text` | TEXT |  |
| `overall_score` | FLOAT |  |
| `scores` | TEXT |  |
| `evaluation` | TEXT |  |
| `evaluator` | VARCHAR(64) |  |
| `is_preferred` | BOOLEAN |  |
| `id` | VARCHAR(32) | PK |
| `data_origin` | VARCHAR(8) | indexed |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |
