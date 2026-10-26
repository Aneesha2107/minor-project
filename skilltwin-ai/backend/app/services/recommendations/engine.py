"""Career-growth recommendation engine.

Recommendations are derived from *actual job requirements* and the student's
Skill Twin, not generic content. A skill is prioritised when it:

1. appears frequently across the student's relevant vacancies,
2. is required by attractive, plausibly-eligible opportunities,
3. has limited verified evidence in the Skill Twin, and
4. can be improved via an achievable assessment or project.
"""
from __future__ import annotations

import collections
import hashlib
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assessment import Assessment
from app.models.career import LearningRecommendation
from app.models.enums import EligibilityStatus, RecommendationStatus
from app.models.job import Job, JobMatch
from app.models.skill import Skill, StudentSkillEvidence
from app.models.user import StudentProfile, User
from app.services.ai.factory import get_ai_provider

logger = logging.getLogger("skilltwin.recommendations")

_LEVEL_VALUE = {
    "ASSESSMENT_VERIFIED": 1.0,
    "RESUME_SUPPORTED": 0.5,
    "CLAIMED": 0.25,
    "NEEDS_REASSESSMENT": 0.4,
    "INSUFFICIENT_EVIDENCE": 0.0,
}


def _fingerprint(kind: str, skill_name: str | None) -> str:
    raw = f"{kind}:{(skill_name or '').lower()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def generate_recommendations(db: Session, user: User, *, limit: int = 8) -> list[LearningRecommendation]:
    matches = list(
        db.scalars(
            select(JobMatch).where(JobMatch.user_id == user.id).order_by(JobMatch.overall_score.desc())
        ).all()
    )
    relevant = [
        m for m in matches
        if m.eligibility_status != EligibilityStatus.INELIGIBLE_BASED_ON_STATED_REQUIREMENTS.value
    ]

    # Frequency weighting across relevant jobs.
    freq: collections.Counter[str] = collections.Counter()
    related_jobs: dict[str, list[int]] = collections.defaultdict(list)
    for match in relevant:
        job = db.get(Job, match.job_id)
        if job is None:
            continue
        weight = 1.0 + (match.overall_score / 200.0)  # favour better-aligned roles
        for name in (job.required_skills or []):
            freq[name] += weight
            related_jobs[name].append(job.id)

    # Current evidence level per skill.
    skill_rows = {s.name: s for s in db.scalars(select(Skill)).all()}
    evidence_by_skill: dict[int, StudentSkillEvidence] = {
        e.skill_id: e for e in db.scalars(
            select(StudentSkillEvidence).where(StudentSkillEvidence.user_id == user.id)
        ).all()
    }

    scored: list[tuple[float, str, str | None, list[int]]] = []
    for name, score in freq.most_common():
        skill = skill_rows.get(name)
        skill_id = skill.id if skill else None
        evidence = evidence_by_skill.get(skill_id) if skill_id else None
        current_value = _LEVEL_VALUE.get(evidence.status if evidence else "INSUFFICIENT_EVIDENCE", 0.0)
        gap = 1.0 - current_value
        if gap <= 0.0:
            continue
        priority = score * gap
        scored.append((priority, name, skill_id, related_jobs.get(name, [])[:5]))

    scored.sort(reverse=True)

    # Ask the AI layer for project ideas for the top gaps (structured, optional).
    provider = get_ai_provider()
    top_gap_names = [s[1] for s in scored[:6]]
    project_ideas: dict[str, dict] = {}
    try:
        recs = provider.recommend_projects({"gap_skills": top_gap_names, "role": None})
        for rec in recs:
            for skill_name in rec.skill_names:
                project_ideas.setdefault(
                    skill_name,
                    {"title": rec.title, "description": rec.description, "rationale": rec.rationale},
                )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Project recommendation generation failed: %s", exc)

    existing = {
        r.fingerprint: r
        for r in db.scalars(
            select(LearningRecommendation).where(LearningRecommendation.user_id == user.id)
        ).all()
    }

    created: list[LearningRecommendation] = []
    for priority, name, skill_id, job_ids in scored[:limit]:
        skill = db.get(Skill, skill_id) if skill_id else None
        has_assessment = bool(skill and skill.has_assessment)
        kind = "ASSESSMENT" if has_assessment else "PROJECT"

        if has_assessment:
            assessment = db.scalar(
                select(Assessment)
                .where(Assessment.skill_id == skill_id, Assessment.is_active.is_(True))
                .order_by(Assessment.order_index)
            )
            title = f"Complete a {name} assessment"
            description = (
                f"Verify your {name} ability with a practical, automatically graded "
                f"challenge: {assessment.title if assessment else name}."
            )
            rationale = (
                f"{name} appears in {freq[name]:.0f} weighting across your relevant vacancies "
                f"but is not yet assessment-verified."
            )
            assessment_id = assessment.id if assessment else None
        else:
            idea = project_ideas.get(name)
            title = idea["title"] if idea else f"Build a project demonstrating {name}"
            description = idea["description"] if idea else (
                f"Create a concrete, documented project that uses {name} and add it to your profile."
            )
            rationale = idea["rationale"] if idea else (
                f"{name} is required by roles you can plausibly pursue but has weak evidence."
            )
            assessment_id = None

        fp = _fingerprint(kind, name)
        row = existing.get(fp)
        if row is None:
            row = LearningRecommendation(
                user_id=user.id, skill_id=skill_id, title=title, kind=kind,
                description=description, rationale=rationale, related_job_ids=job_ids,
                priority_score=round(priority, 3), status=RecommendationStatus.SUGGESTED.value,
                assessment_id=assessment_id, fingerprint=fp,
            )
            db.add(row)
        else:
            # Refresh dynamic fields but preserve student status.
            row.title = title
            row.description = description
            row.rationale = rationale
            row.related_job_ids = job_ids
            row.priority_score = round(priority, 3)
            row.assessment_id = assessment_id
        db.flush()
        created.append(row)

    db.commit()
    return created
