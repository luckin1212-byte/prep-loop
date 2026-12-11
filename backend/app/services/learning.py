"""Progress tracking, weakness patterns, spaced repetition and mastery (README §12.4, §13)."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from ..ai.tasks import performance_label
from ..db import dumps, loads, utcnow
from ..models import ImprovementPattern, LearningProgress, Question, ReviewSchedule
from ..taxonomy import REVIEW_INTERVALS


def record_evaluation(db: Session, *, question: Question | None, evaluation: dict, source_type: str, source_id: str,
                      data_origin: str, when=None):
    when = when or utcnow()
    comps = loads(question.competencies, []) if question else []
    func = question.job_function if question else None
    overall = evaluation.get("overall_score")
    for c in comps or ["Communication"]:
        db.add(LearningProgress(competency=c, job_function=func, score=overall, source_type=source_type, source_id=source_id,
                                recorded_at=when, data_origin=data_origin))
    for p in evaluation.get("patterns", []):
        db.add(ImprovementPattern(pattern=p, source_type=source_type, source_id=source_id,
                                  question_id=question.id if question else None, data_origin=data_origin,
                                  detail=dumps(evaluation.get("weaknesses", [])[:3])))


def update_schedule(db: Session, *, item_type: str, item_id: str, overall: float, is_variation: bool, data_origin: str,
                    when=None) -> ReviewSchedule:
    """Map performance → next review interval. Mastery needs ≥3 consecutive strong/good results,
    including at least one on a *variation* of the question."""
    when = when or utcnow()
    rs = db.query(ReviewSchedule).filter_by(item_type=item_type, item_id=item_id).first()
    if not rs:
        rs = ReviewSchedule(item_type=item_type, item_id=item_id, data_origin=data_origin, success_streak=0, attempts=0)
        db.add(rs)
    label = performance_label(overall)
    rs.attempts = (rs.attempts or 0) + 1
    if label in ("good", "strong"):
        rs.success_streak = (rs.success_streak or 0) + 1
        if is_variation:
            rs.variation_success = True
    else:
        rs.success_streak = 0
    rs.mastered = bool(rs.success_streak >= 3 and rs.variation_success and label == "strong")
    key = "mastered" if rs.mastered else label
    rs.interval_days = REVIEW_INTERVALS[key]
    rs.last_result = key
    rs.next_review = when + timedelta(days=rs.interval_days)
    if item_type == "question":
        q = db.get(Question, item_id)
        if q:
            q.mastery_status = key
    return rs
