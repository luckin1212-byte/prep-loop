"""SQLAlchemy models.

Conventions
- Every table: string `id` (uuid hex), `data_origin` ('demo' | 'real'), created/updated timestamps.
- List-valued attributes (competencies, tags, steps…) are stored as JSON text for SQLite
  portability; graph-style links between any two entities live in `relations`.
- Original material is never overwritten: transcripts and answers are versioned rows.
"""
from __future__ import annotations

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text

from .db import Base, created_col, id_col, origin_col, updated_col


def fk(table: str, ondelete: str = "SET NULL", nullable: bool = True, index: bool = True):
    return Column(String(32), ForeignKey(f"{table}.id", ondelete=ondelete), nullable=nullable, index=index)


class Std:
    id = id_col()
    data_origin = origin_col()
    created_at = created_col()
    updated_at = updated_col()


# ───────────────────────────── Source management ─────────────────────────────
class Source(Std, Base):
    __tablename__ = "sources"
    kind = Column(String(32), nullable=False, default="upload")  # upload|google_drive|apple_notes|manual|demo
    name = Column(String(255), nullable=False)
    description = Column(Text)


class SourceFile(Std, Base):
    __tablename__ = "source_files"
    source_id = fk("sources")
    filename = Column(String(512), nullable=False)
    stored_path = Column(String(1024))  # read-only original
    mime_type = Column(String(128))
    extension = Column(String(16))
    size_bytes = Column(Integer)
    sha256 = Column(String(64), index=True)
    category = Column(String(64), index=True)  # Interview Records | Project Experiences | ...
    title = Column(String(512))
    company = Column(String(255))
    project = Column(String(255))
    doc_date = Column(String(32))
    status = Column(String(32), default="uploaded")  # uploaded|processing|extracted|needs_review|approved|failed
    duplicate_of = fk("source_files")
    page_count = Column(Integer)
    text_chars = Column(Integer)
    extracted_text = Column(Text)
    meta = Column(Text)  # JSON
    error = Column(Text)


class DocumentChunk(Std, Base):
    __tablename__ = "document_chunks"
    source_file_id = fk("source_files", ondelete="CASCADE")
    collection = Column(String(16), index=True, nullable=False)  # interview|experience|professional
    entity_type = Column(String(32), index=True)  # source_file|case|story|question|answer|metric|framework|research|interview
    entity_id = Column(String(32), index=True)
    chunk_index = Column(Integer, default=0)
    text = Column(Text, nullable=False)
    page = Column(Integer)
    section = Column(String(512))
    sheet = Column(String(128))
    cell_range = Column(String(64))
    ts_start = Column(Float)
    ts_end = Column(Float)
    embedding = Column(Text)  # JSON float list
    embedding_model = Column(String(64))
    meta = Column(Text)  # JSON metadata for filtering (company, function, competencies...)


class IngestionJob(Std, Base):
    __tablename__ = "ingestion_jobs"
    job_type = Column(String(32), nullable=False)  # extract|transcribe|embed|extract_questions|evaluate|cluster|reindex
    source_file_id = fk("source_files", ondelete="CASCADE")
    target_type = Column(String(32))
    target_id = Column(String(32))
    status = Column(String(16), default="queued", index=True)  # queued|running|done|failed
    progress = Column(Float, default=0)
    message = Column(Text)
    error = Column(Text)
    result = Column(Text)  # JSON
    external_ai = Column(Boolean, default=False)


class ExtractionCandidate(Std, Base):
    """AI/heuristic-extracted item awaiting human review (README §14.5)."""
    __tablename__ = "extraction_candidates"
    source_file_id = fk("source_files", ondelete="CASCADE")
    item_type = Column(String(32), index=True)  # case|metric|number|framework|question|research_fact
    title = Column(String(512))
    payload = Column(Text)  # JSON
    confidence = Column(Float, default=0.5)
    status = Column(String(16), default="pending", index=True)  # pending|approved|rejected|merged
    provenance = Column(Text)  # JSON {page, section, sheet, cell_range, ts}
    conflict_note = Column(Text)
    approved_entity_type = Column(String(32))
    approved_entity_id = Column(String(32))
    extractor = Column(String(64))


# ───────────────────────────── Companies / competencies ─────────────────────────────
class Company(Std, Base):
    __tablename__ = "companies"
    name = Column(String(255), nullable=False, index=True)
    industry = Column(String(128))
    description = Column(Text)


class Competency(Std, Base):
    __tablename__ = "competencies"
    name = Column(String(128), nullable=False, unique=True)
    description = Column(Text)


# ───────────────────────────── Interview management ─────────────────────────────
class Interview(Std, Base):
    __tablename__ = "interviews"
    company_id = fk("companies")
    company_name = Column(String(255), index=True)
    position = Column(String(255))
    job_function = Column(String(64), index=True)
    industry = Column(String(128))
    stage = Column(String(64))
    interview_date = Column(Date, index=True)
    language = Column(String(16), default="en")
    interviewer = Column(String(255))
    notes = Column(Text)
    source_file_id = fk("source_files")
    status = Column(String(32), default="draft")  # draft|transcribed|extracted|reviewed
    outcome = Column(String(32))  # pending|advanced|rejected|offer (user-entered)
    summary = Column(Text)
    current_transcript_id = Column(String(32))


class TranscriptVersion(Std, Base):
    __tablename__ = "transcript_versions"
    interview_id = fk("interviews", ondelete="CASCADE")
    version = Column(Integer, default=1)
    provider = Column(String(64))  # upload|manual|openai|faster_whisper|corrected
    text = Column(Text)
    segments = Column(Text)  # JSON [{start,end,speaker,role,text}]
    note = Column(Text)
    structured_qa = Column(Text)  # JSON [{question, answer, interviewer_feedback, follow_ups:[...]}] for manual entry (used as-is)


class QuestionCluster(Std, Base):
    __tablename__ = "question_clusters"
    name = Column(String(512), nullable=False)
    description = Column(Text)
    category = Column(String(64))
    job_function = Column(String(64))
    competencies = Column(Text)
    locked = Column(Boolean, default=False)  # manual merge/split → don't auto-recluster


class Question(Std, Base):
    """Canonical (normalized) question. Instances in interviews point here."""
    __tablename__ = "questions"
    text = Column(Text, nullable=False)  # normalized question
    category = Column(String(64), index=True)  # General|Behavioral|Product Management|...
    subcategory = Column(String(128), index=True)
    question_type = Column(String(32))  # behavioral|technical|case|product|general|analytical
    job_function = Column(String(64), index=True)
    competencies = Column(Text)  # JSON list
    cluster_id = fk("question_clusters")
    difficulty = Column(Integer)
    mastery_status = Column(String(32), default="new")  # new|weak|needs_improvement|good|strong|mastered
    times_asked = Column(Integer, default=0)
    is_generated = Column(Boolean, default=False)  # AI-generated (not from a real interview)
    language = Column(String(8))  # zh|en — script of the question text


class InterviewQuestionInstance(Std, Base):
    __tablename__ = "interview_question_instances"
    interview_id = fk("interviews", ondelete="CASCADE")
    question_id = fk("questions")
    parent_instance_id = fk("interview_question_instances", ondelete="CASCADE")  # follow-up of
    order_index = Column(Integer, default=0)
    original_text = Column(Text, nullable=False)  # exact interviewer wording — never edited by AI
    is_follow_up = Column(Boolean, default=False)
    ts_start = Column(Float)
    ts_end = Column(Float)
    answer_completeness = Column(String(32))  # complete|partial|missed
    interviewer_feedback = Column(Text)
    clarifications = Column(Text)


class AnswerVersion(Std, Base):
    __tablename__ = "answer_versions"
    question_id = fk("questions", ondelete="CASCADE")
    instance_id = fk("interview_question_instances", ondelete="CASCADE")
    attempt_id = fk("practice_attempts", ondelete="CASCADE")
    version_type = Column(String(32), index=True)  # original|ai_improved|practice|final_preferred|manual|prep|external_review|recommended
    label = Column(String(128))
    text = Column(Text, nullable=False)
    overall_score = Column(Float)
    scores = Column(Text)  # JSON {dimension: 1-5}
    evaluation = Column(Text)  # JSON full review
    evaluator = Column(String(64))  # provider/model or heuristic
    is_preferred = Column(Boolean, default=False)


class PracticeSession(Std, Base):
    __tablename__ = "practice_sessions"
    mode = Column(String(32), index=True)  # weakness|high_frequency|thinking|follow_up|cross_role|mock|case_recall|metrics_recall|framework
    socratic = Column(Boolean, default=True)
    status = Column(String(16), default="active")  # active|completed
    title = Column(String(512))
    config = Column(Text)  # JSON
    turns = Column(Text)  # JSON [{role, content, stage, at}]
    question_id = fk("questions")
    case_id = fk("cases")
    jd_id = fk("job_descriptions")
    ended_at = Column(DateTime(timezone=True))


class PracticeAttempt(Std, Base):
    __tablename__ = "practice_attempts"
    session_id = fk("practice_sessions", ondelete="CASCADE")
    question_id = fk("questions")
    prompt_text = Column(Text)  # question as asked (may be a variation)
    is_variation = Column(Boolean, default=False)
    answer_text = Column(Text, nullable=False)
    thinking_notes = Column(Text)  # user's Socratic responses
    overall_score = Column(Float)
    scores = Column(Text)
    evaluation = Column(Text)
    performance = Column(String(32))  # weak|needs_improvement|good|strong
    previous_attempt_id = fk("practice_attempts")
    evaluator = Column(String(64))


# ───────────────────────────── Experience management ─────────────────────────────
class Project(Std, Base):
    __tablename__ = "projects"
    company_id = fk("companies")
    company_name = Column(String(255), index=True)
    title = Column(String(512), nullable=False)
    industry = Column(String(128))
    start_date = Column(String(32))
    end_date = Column(String(32))
    summary = Column(Text)
    my_role = Column(Text)
    verification_status = Column(String(32), default="unverified")  # verified|unverified|requires_verification


CASE_TEXT_FIELDS = [
    "business_context", "problem", "objective", "kpis", "my_role", "ownership", "research", "hypothesis",
    "strategy", "alternatives", "execution", "challenges", "decisions", "results", "lessons",
]


class Case(Std, Base):
    __tablename__ = "cases"
    project_id = fk("projects", ondelete="CASCADE")
    code = Column(String(32))  # human-readable Case ID
    title = Column(String(512), nullable=False)
    company_name = Column(String(255), index=True)
    industry = Column(String(128))
    project_date = Column(String(64))
    category = Column(String(64), index=True)  # job-function category
    subcategory = Column(String(128))
    business_context = Column(Text)
    problem = Column(Text)
    objective = Column(Text)
    kpis = Column(Text)
    my_role = Column(Text)
    ownership = Column(Text)
    ownership_type = Column(String(32))  # individual|team|company
    research = Column(Text)
    hypothesis = Column(Text)
    strategy = Column(Text)
    alternatives = Column(Text)
    execution = Column(Text)
    challenges = Column(Text)
    decisions = Column(Text)
    results = Column(Text)
    lessons = Column(Text)
    competencies = Column(Text)  # JSON list
    job_functions = Column(Text)  # JSON list
    keywords = Column(Text)  # JSON list
    tags = Column(Text)  # JSON list of short labels (Product, Marketing, …) — several allowed
    story_zh = Column(Text)  # how I tell this case in Chinese interviews (my own wording)
    story_en = Column(Text)  # how I tell this case in English interviews (my own wording)
    source_file_ids = Column(Text)  # JSON list
    verification_status = Column(String(32), default="unverified")
    last_practiced_at = Column(DateTime(timezone=True))


class Story(Std, Base):
    """One project → many stories, each angled at a competency (README §6.3)."""
    __tablename__ = "stories"
    case_id = fk("cases", ondelete="CASCADE")
    project_id = fk("projects", ondelete="CASCADE")
    title = Column(String(512), nullable=False)
    angle = Column(String(128))  # e.g. Driver Acquisition Strategy
    context = Column(Text)
    problem = Column(Text)
    objective = Column(Text)
    my_role = Column(Text)
    analysis = Column(Text)
    actions = Column(Text)
    results = Column(Text)
    competencies = Column(Text)
    job_functions = Column(Text)
    potential_questions = Column(Text)  # JSON list
    verification_status = Column(String(32), default="unverified")


class Achievement(Std, Base):
    __tablename__ = "achievements"
    case_id = fk("cases", ondelete="CASCADE")
    project_id = fk("projects", ondelete="CASCADE")
    statement = Column(Text, nullable=False)
    metric_name = Column(String(128))
    value = Column(String(64))
    unit = Column(String(32))
    period = Column(String(64))
    contribution_type = Column(String(32))  # individual|team|company
    initiative_status = Column(String(32))  # proposed|implemented|experimentally_validated|estimated
    verification_status = Column(String(32), default="requires_verification")
    source_file_id = fk("source_files")
    source_ref = Column(Text)  # JSON provenance
    conflict_group = Column(String(32), index=True)  # same group = conflicting figures, never auto-resolved


class CaseMetric(Std, Base):
    __tablename__ = "case_metrics"
    case_id = fk("cases", ondelete="CASCADE")
    metric_id = fk("metrics", ondelete="CASCADE")
    note = Column(Text)


class CaseFramework(Std, Base):
    __tablename__ = "case_frameworks"
    case_id = fk("cases", ondelete="CASCADE")
    framework_id = fk("frameworks", ondelete="CASCADE")
    note = Column(Text)


# ───────────────────────────── Professional knowledge ─────────────────────────────
class Metric(Std, Base):
    __tablename__ = "metrics"
    name = Column(String(255), nullable=False, index=True)
    abbreviation = Column(String(32), index=True)
    category = Column(String(64), index=True)  # Marketing|Growth|Product|Marketplace|Sales
    definition = Column(Text)
    formula = Column(Text)
    numerator = Column(Text)
    denominator = Column(Text)
    unit = Column(String(32))
    business_meaning = Column(Text)
    when_to_use = Column(Text)
    factors = Column(Text)
    misinterpretations = Column(Text)
    related_metrics = Column(Text)  # JSON list of names
    knowledge_type = Column(String(32), default="general_definition")  # general_definition|personal|benchmark|ai_estimate
    source = Column(Text)
    verification_status = Column(String(32), default="general_knowledge")


class MetricDefinition(Std, Base):
    """Alternative / source-specific definitions of a metric (e.g. company-internal variant)."""
    __tablename__ = "metric_definitions"
    metric_id = fk("metrics", ondelete="CASCADE")
    definition = Column(Text)
    formula = Column(Text)
    context = Column(Text)
    knowledge_type = Column(String(32))
    source = Column(Text)


class KeyNumber(Std, Base):
    """'Numbers I need to remember' (README §7.7)."""
    __tablename__ = "key_numbers"
    label = Column(String(512), nullable=False)
    value = Column(String(64), nullable=False)
    unit = Column(String(32))
    metric_id = fk("metrics")
    metric_definition = Column(Text)
    period = Column(String(64))
    geography = Column(String(64))
    project_id = fk("projects")
    case_id = fk("cases")
    source = Column(Text)
    source_file_id = fk("source_files")
    verification_status = Column(String(32), default="requires_verification")
    memo_status = Column(String(32), default="must_memorize")  # must_memorize|useful|historical|requires_verification
    memorized = Column(Boolean, default=False)
    knowledge_type = Column(String(32), default="personal")


class Framework(Std, Base):
    __tablename__ = "frameworks"
    kind = Column(String(16), default="framework")  # framework|methodology
    name = Column(String(255), nullable=False, index=True)
    category = Column(String(64), index=True)
    definition = Column(Text)
    purpose = Column(Text)
    when_to_use = Column(Text)
    steps = Column(Text)  # JSON list
    example = Column(Text)
    related_metrics = Column(Text)  # JSON
    common_mistakes = Column(Text)
    limitations = Column(Text)
    usage_type = Column(String(32), default="ai_general")  # personally_used|learning_material|ai_general
    source = Column(Text)


class Methodology(Std, Base):
    """Kept for schema parity; frameworks.kind='methodology' is the primary store."""
    __tablename__ = "methodologies"
    name = Column(String(255), nullable=False)
    description = Column(Text)
    framework_id = fk("frameworks")


class Industry(Std, Base):
    __tablename__ = "industries"
    name = Column(String(128), nullable=False)
    description = Column(Text)


RESEARCH_FIELDS = [
    "market_size", "market_growth", "customer_segments", "consumer_behavior", "competitors", "business_models",
    "revenue_models", "trends", "opportunities", "risks", "strategic_implications",
]


class ResearchDocument(Std, Base):
    __tablename__ = "research_documents"
    industry_id = fk("industries")
    title = Column(String(512), nullable=False)
    market_size = Column(Text)
    market_growth = Column(Text)
    customer_segments = Column(Text)
    consumer_behavior = Column(Text)
    competitors = Column(Text)
    business_models = Column(Text)
    revenue_models = Column(Text)
    trends = Column(Text)
    opportunities = Column(Text)
    risks = Column(Text)
    strategic_implications = Column(Text)
    source = Column(Text)
    source_url = Column(Text)
    publication_date = Column(String(32))
    source_file_id = fk("source_files")


class ResearchFact(Std, Base):
    __tablename__ = "research_facts"
    research_document_id = fk("research_documents", ondelete="CASCADE")
    industry_id = fk("industries")
    field = Column(String(64))
    statement = Column(Text, nullable=False)
    value = Column(String(64))
    status = Column(String(32), default="hypothesis")  # verified|historical|estimated|hypothesis|requires_update
    source = Column(Text)
    source_url = Column(Text)
    publication_date = Column(String(32))


# ───────────────────────────── JD matching ─────────────────────────────
class JobDescription(Std, Base):
    __tablename__ = "job_descriptions"
    company = Column(String(255))
    position = Column(String(255))
    job_function = Column(String(64))
    seniority = Column(String(64))
    raw_text = Column(Text)
    extracted = Column(Text)  # JSON
    source_file_id = fk("source_files")
    interview_date = Column(Date)


class JobRequirement(Std, Base):
    __tablename__ = "job_requirements"
    jd_id = fk("job_descriptions", ondelete="CASCADE")
    text = Column(Text, nullable=False)
    req_type = Column(String(32))  # responsibility|skill|technical|kpi|industry|business_objective
    competency = Column(String(128))
    priority = Column(String(16))  # high|medium|low


class RequirementCaseMatch(Std, Base):
    __tablename__ = "requirement_case_matches"
    requirement_id = fk("job_requirements", ondelete="CASCADE")
    case_id = fk("cases", ondelete="CASCADE")
    story_id = fk("stories", ondelete="CASCADE")
    score = Column(Float)
    rationale = Column(Text)
    evidence = Column(Text)  # JSON
    confidence = Column(String(16))  # high|medium|low
    priority = Column(String(16))


class PreparationPack(Std, Base):
    __tablename__ = "preparation_packs"
    jd_id = fk("job_descriptions", ondelete="CASCADE")
    title = Column(String(512))
    content = Column(Text)  # JSON sections
    markdown = Column(Text)
    generator = Column(String(64))


class PreparationItem(Std, Base):
    __tablename__ = "preparation_items"
    pack_id = fk("preparation_packs", ondelete="CASCADE")
    section = Column(String(64))
    ref_type = Column(String(32))
    ref_id = Column(String(32))
    title = Column(Text)
    detail = Column(Text)
    done = Column(Boolean, default=False)
    order_index = Column(Integer, default=0)


# ───────────────────────────── Learning & progress ─────────────────────────────
class ImprovementPattern(Std, Base):
    __tablename__ = "improvement_patterns"
    pattern = Column(String(64), index=True)  # generic_answers|weak_structure|insufficient_metrics|...
    source_type = Column(String(32))  # answer_version|practice_attempt
    source_id = Column(String(32))
    question_id = fk("questions", ondelete="CASCADE")
    detail = Column(Text)


class ReviewSchedule(Std, Base):
    __tablename__ = "review_schedule"
    item_type = Column(String(16), index=True)  # question|case|metric|framework
    item_id = Column(String(32), index=True)
    interval_days = Column(Float, default=1)
    next_review = Column(DateTime(timezone=True), index=True)
    last_result = Column(String(32))
    success_streak = Column(Integer, default=0)
    variation_success = Column(Boolean, default=False)
    mastered = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)


class LearningProgress(Std, Base):
    __tablename__ = "learning_progress"
    competency = Column(String(128), index=True)
    job_function = Column(String(64), index=True)
    score = Column(Float)  # 1-5
    source_type = Column(String(32))  # interview|practice|recall
    source_id = Column(String(32))
    recorded_at = Column(DateTime(timezone=True), index=True)


class KnowledgeRecallAttempt(Std, Base):
    __tablename__ = "knowledge_recall_attempts"
    recall_type = Column(String(16))  # case|metric|framework
    item_id = Column(String(32))
    prompt = Column(Text)
    response = Column(Text)
    score = Column(Float)  # 0-100 accuracy
    feedback = Column(Text)  # JSON


# ───────────────────────────── Knowledge graph & audit ─────────────────────────────
class Relation(Std, Base):
    """Typed edge between any two entities (README §10)."""
    __tablename__ = "relations"
    src_type = Column(String(32), nullable=False)
    src_id = Column(String(32), nullable=False)
    rel = Column(String(64), nullable=False)  # demonstrates|tested_by|uses_metric|uses_framework|contains_story|supports|matches|related_to
    dst_type = Column(String(32), nullable=False)
    dst_id = Column(String(32), nullable=False)
    weight = Column(Float, default=1.0)
    note = Column(Text)
    __table_args__ = (
        Index("ix_rel_src", "src_type", "src_id"),
        Index("ix_rel_dst", "dst_type", "dst_id"),
    )


class AICallLog(Std, Base):
    """Audit trail of every AI operation — shows exactly when data left the machine (README §20)."""
    __tablename__ = "ai_call_log"
    task = Column(String(64))
    provider = Column(String(32))
    model = Column(String(64))
    external = Column(Boolean, default=False)
    chars_sent = Column(Integer, default=0)
    ok = Column(Boolean, default=True)
    error = Column(Text)
