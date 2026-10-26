"""Mock interview endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.career import MockInterview
from app.models.user import User
from app.schemas.assessment import (
    InterviewAnswer,
    InterviewCreate,
    InterviewPublic,
    InterviewResponsePublic,
)
from app.services.interviews.service import DISCLAIMER, answer_question, start_interview

router = APIRouter(prefix="/mock-interviews", tags=["mock-interviews"])


@router.post("", response_model=InterviewPublic, status_code=status.HTTP_201_CREATED)
def create_interview(payload: InterviewCreate, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)) -> InterviewPublic:
    interview = start_interview(
        db, user, payload.target_role, job_id=payload.job_id,
        question_count=payload.question_count,
    )
    return InterviewPublic.model_validate(interview)


@router.get("", response_model=list[InterviewPublic])
def list_interviews(user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)) -> list[InterviewPublic]:
    rows = db.scalars(
        select(MockInterview)
        .where(MockInterview.user_id == user.id)
        .order_by(MockInterview.created_at.desc())
    ).all()
    return [InterviewPublic.model_validate(r) for r in rows]


def _owned(db: Session, user: User, interview_id: int) -> MockInterview:
    row = db.get(MockInterview, interview_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    return row


@router.get("/disclaimer")
def get_disclaimer() -> dict:
    return {"disclaimer": DISCLAIMER}


@router.get("/{interview_id}", response_model=InterviewPublic)
def get_interview(interview_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)) -> InterviewPublic:
    return InterviewPublic.model_validate(_owned(db, user, interview_id))


@router.post("/{interview_id}/answer", response_model=InterviewResponsePublic)
def submit_answer(interview_id: int, payload: InterviewAnswer,
                  user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)) -> InterviewResponsePublic:
    interview = _owned(db, user, interview_id)
    try:
        response = answer_question(db, user, interview, payload.question_index, payload.answer)
    except IndexError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return InterviewResponsePublic.model_validate(response)
