"""Practical assessment endpoints."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.assessment import (
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
    AssessmentResult,
)
from app.models.enums import AttemptStatus
from app.models.skill import Skill
from app.models.user import User
from app.schemas.assessment import (
    AssessmentDetail,
    AssessmentPublic,
    AttemptPublic,
    SubmitResult,
    TestResultPublic,
)
from app.services.assessments.evaluator import evaluate_submission
from app.services.matching.engine import recalculate_for_user
from app.services.skills.twin import recompute_skill

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.get("", response_model=list[AssessmentPublic])
def list_assessments(db: Session = Depends(get_db)) -> list[AssessmentPublic]:
    rows = db.scalars(
        select(Assessment).where(Assessment.is_active.is_(True)).order_by(Assessment.order_index)
    ).all()
    out = []
    for a in rows:
        skill = db.get(Skill, a.skill_id)
        item = AssessmentPublic.model_validate(a)
        item.skill_name = skill.name if skill else None
        out.append(item)
    return out


@router.get("/{assessment_id}", response_model=AssessmentDetail)
def get_assessment(assessment_id: int, db: Session = Depends(get_db)) -> AssessmentDetail:
    a = db.get(Assessment, assessment_id)
    if a is None or not a.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    skill = db.get(Skill, a.skill_id)
    questions = db.scalars(
        select(AssessmentQuestion).where(AssessmentQuestion.assessment_id == a.id)
    ).all()
    detail = AssessmentDetail.model_validate(a)
    detail.skill_name = skill.name if skill else None
    detail.sample_questions = [
        {
            "id": q.id,
            "prompt": q.prompt,
            "comparison": q.comparison,
            "is_hidden": q.is_hidden,
        }
        for q in questions
        if not q.is_hidden
    ]
    return detail


@router.post("/{assessment_id}/start", response_model=AttemptPublic, status_code=status.HTTP_201_CREATED)
def start_attempt(assessment_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)) -> AttemptPublic:
    a = db.get(Assessment, assessment_id)
    if a is None or not a.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    attempt = AssessmentAttempt(
        user_id=user.id, assessment_id=a.id, status=AttemptStatus.IN_PROGRESS.value
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return AttemptPublic.model_validate(attempt)


@router.post("/{assessment_id}/submit", response_model=SubmitResult)
def submit_attempt(
    assessment_id: int,
    payload: dict,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubmitResult:
    query = (payload or {}).get("query", "")
    if not isinstance(query, str) or not query.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A SQL query is required.")

    a = db.get(Assessment, assessment_id)
    if a is None or not a.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    questions = list(
        db.scalars(
            select(AssessmentQuestion)
            .where(AssessmentQuestion.assessment_id == a.id)
            .order_by(AssessmentQuestion.order_index)
        ).all()
    )
    if not questions:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Assessment has no test cases.")

    outcome = evaluate_submission(a, query, questions)

    attempt = AssessmentAttempt(
        user_id=user.id,
        assessment_id=a.id,
        status=(AttemptStatus.PASSED.value if outcome.passed else AttemptStatus.FAILED.value),
        query_text=query[:20000],
        score=outcome.score,
        passed=outcome.passed,
        execution_error=outcome.execution_error,
        duration_ms=outcome.student_result.duration_ms if outcome.student_result else None,
        submitted_at=dt.datetime.now(dt.timezone.utc),
    )
    db.add(attempt)
    db.flush()
    db.add(
        AssessmentResult(
            attempt_id=attempt.id,
            user_id=user.id,
            assessment_id=a.id,
            score=outcome.score,
            passed=outcome.passed,
            test_results=[
                {
                    "index": r.index, "passed": r.passed,
                    "expected_columns": r.expected_columns, "actual_columns": r.actual_columns,
                    "detail": r.detail, "error": r.error,
                }
                for r in outcome.test_results
            ],
            feedback=outcome.feedback,
        )
    )
    db.commit()

    # Update the Skill Twin and recalculate affected matches.
    recompute_skill(db, user.id, a.skill_id)
    db.commit()
    recalc_count = recalculate_for_user(db, user, limit=200)

    db.refresh(attempt)
    return SubmitResult(
        attempt=AttemptPublic.model_validate(attempt),
        score=outcome.score,
        passed=outcome.passed,
        test_results=[TestResultPublic(**r.__dict__) for r in outcome.test_results],
        feedback=outcome.feedback,
        skill_updated=True,
        matches_recalculated=recalc_count,
    )


@router.get("/attempts/mine", response_model=list[AttemptPublic])
def my_attempts(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[AttemptPublic]:
    rows = db.scalars(
        select(AssessmentAttempt)
        .where(AssessmentAttempt.user_id == user.id)
        .order_by(AssessmentAttempt.created_at.desc())
    ).all()
    return [AttemptPublic.model_validate(r) for r in rows]
