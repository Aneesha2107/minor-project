"""Aggregated dashboard endpoint (all values derived from the database)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.serialize import job_to_brief
from app.db.session import get_db
from app.models.assessment import AssessmentAttempt
from app.models.career import Application, LearningRecommendation
from app.models.enums import ApplicationStatus, EvidenceStatus, RecommendationStatus
from app.models.job import Job, JobMatch
from app.models.user import StudentProfile, User
from app.services.skills.twin import build_skill_twin

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    twin = build_skill_twin(db, user.id)
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))

    # Top matches.
    top_matches = db.scalars(
        select(JobMatch).where(JobMatch.user_id == user.id)
        .order_by(JobMatch.overall_score.desc()).limit(5)
    ).all()
    recommended = []
    for m in top_matches:
        job = db.get(Job, m.job_id)
        if job:
            recommended.append(job_to_brief(db, job, match_score=m.overall_score,
                                            eligibility_status=m.eligibility_status))

    # Recently discovered.
    recent_jobs = db.scalars(select(Job).order_by(Job.first_seen_at.desc()).limit(5)).all()
    recent = [job_to_brief(db, j) for j in recent_jobs]

    # Top skill gaps from recommendations.
    recs = db.scalars(
        select(LearningRecommendation)
        .where(LearningRecommendation.user_id == user.id,
               LearningRecommendation.status.in_([
                   RecommendationStatus.SUGGESTED.value,
                   RecommendationStatus.PLANNED.value,
                   RecommendationStatus.IN_PROGRESS.value,
               ]))
        .order_by(LearningRecommendation.priority_score.desc()).limit(5)
    ).all()
    gaps = [
        {"id": r.id, "title": r.title, "kind": r.kind, "rationale": r.rationale,
         "priority_score": r.priority_score, "skill_id": r.skill_id}
        for r in recs
    ]

    # Assessment progress.
    attempts = db.scalars(
        select(AssessmentAttempt).where(AssessmentAttempt.user_id == user.id)
    ).all()
    attempts_by_status: dict[str, int] = {}
    for a in attempts:
        attempts_by_status[a.status] = attempts_by_status.get(a.status, 0) + 1

    # Application tracker summary.
    apps = db.scalars(select(Application).where(Application.user_id == user.id)).all()
    apps_by_status: dict[str, int] = {}
    for a in apps:
        apps_by_status[a.status] = apps_by_status.get(a.status, 0) + 1

    next_action = None
    if gaps:
        next_action = {
            "title": gaps[0]["title"],
            "rationale": gaps[0]["rationale"],
            "kind": gaps[0]["kind"],
            "recommendation_id": gaps[0]["id"],
        }
    elif not attempts:
        next_action = {
            "title": "Take your first SQL assessment",
            "rationale": "Practical assessments are the strongest evidence in your Skill Twin.",
            "kind": "ASSESSMENT",
            "recommendation_id": None,
        }

    return {
        "profile_completeness": profile.profile_completeness if profile else 0,
        "onboarding_completed": user.onboarding_completed,
        "skill_twin": twin.model_dump(),
        "recommended_vacancies": [j.model_dump() for j in recommended],
        "recent_opportunities": [j.model_dump() for j in recent],
        "skill_gaps": gaps,
        "next_action": next_action,
        "assessment_progress": {
            "total_attempts": len(attempts),
            "by_status": attempts_by_status,
        },
        "applications_summary": {
            "total": len(apps),
            "by_status": apps_by_status,
        },
        "counts": {
            "verified_skills": twin.summary.verified_count,
            "total_skills": twin.summary.total_skills,
            "applications": len(apps),
        },
    }
