"""Mock-interview service: question generation and rubric-based feedback."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.career import MockInterview, MockInterviewResponse
from app.models.enums import MockInterviewStatus
from app.models.job import Job
from app.models.skill import StudentSkillEvidence, Skill
from app.models.user import User
from app.services.ai.factory import get_ai_provider

DISCLAIMER = (
    "Feedback is AI-assisted practice guidance only. It does not assess "
    "personality, honesty or employability and is not a hiring decision."
)


def _candidate_skills(db: Session, user: User, job: Job | None, limit: int = 5) -> list[str]:
    if job and job.required_skills:
        return list(job.required_skills)[:limit]
    rows = db.execute(
        select(Skill.name)
        .join(StudentSkillEvidence, StudentSkillEvidence.skill_id == Skill.id)
        .where(StudentSkillEvidence.user_id == user.id)
        .order_by(StudentSkillEvidence.evidence_completeness.desc())
        .limit(limit)
    ).all()
    return [r[0] for r in rows]


def start_interview(db: Session, user: User, target_role: str, *, job_id: int | None = None,
                    question_count: int = 5) -> MockInterview:
    job = db.get(Job, job_id) if job_id else None
    skills = _candidate_skills(db, user, job)
    provider = get_ai_provider()
    questions = provider.generate_questions(target_role, question_count, skills)
    interview = MockInterview(
        user_id=user.id,
        job_id=job_id,
        target_role=target_role[:250],
        status=MockInterviewStatus.IN_PROGRESS.value,
        questions=[q.prompt for q in questions],
        used_mock_ai=getattr(provider, "is_mock", True),
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


def answer_question(db: Session, user: User, interview: MockInterview, index: int,
                    answer: str) -> MockInterviewResponse:
    questions = interview.questions or []
    if index < 0 or index >= len(questions):
        raise IndexError("Invalid question index")
    question = questions[index]
    provider = get_ai_provider()
    feedback = provider.evaluate_interview_answer(interview.target_role, question, answer)

    existing = db.scalar(
        select(MockInterviewResponse).where(
            MockInterviewResponse.interview_id == interview.id,
            MockInterviewResponse.question_index == index,
        )
    )
    avg = round(sum(feedback.scores.values()) / len(feedback.scores), 2) if feedback.scores else None
    if existing is None:
        existing = MockInterviewResponse(
            interview_id=interview.id, question_index=index, question=question
        )
        db.add(existing)
    existing.answer = answer
    existing.rubric_scores = feedback.scores
    existing.feedback = feedback.feedback
    existing.score = avg
    db.flush()

    # When all questions answered, finalise.
    answered = db.scalars(
        select(MockInterviewResponse).where(MockInterviewResponse.interview_id == interview.id)
    ).all()
    if len(answered) >= len(questions):
        scores = [r.score for r in answered if r.score is not None]
        interview.overall_score = round(sum(scores) / len(scores), 2) if scores else None
        interview.status = MockInterviewStatus.COMPLETED.value
        interview.completed_at = dt.datetime.now(dt.timezone.utc)
    db.commit()
    db.refresh(existing)
    return existing
