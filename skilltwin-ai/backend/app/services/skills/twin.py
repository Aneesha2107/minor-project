"""The digital Skill Twin: a recalculable, evidence-based projection.

Evidence statuses (highest to lowest):

* ``ASSESSMENT_VERIFIED``     - passed a practical assessment (strongest).
* ``RESUME_SUPPORTED``        - resume/project/experience/certification evidence.
* ``CLAIMED``                 - student self-reported only.
* ``INSUFFICIENT_EVIDENCE``   - no usable evidence.

``NEEDS_REASSESSMENT`` is applied to previously verified skills whose
assessment evidence has aged beyond the re-assessment window. The Skill Twin is
always recomputed from raw evidence, never incremented blindly.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.assessment import Assessment, AssessmentAttempt, AssessmentResult
from app.models.enums import AttemptStatus, EvidenceStatus
from app.models.resume import SkillEvidenceItem
from app.models.skill import Skill, StudentSkillEvidence
from app.schemas.skill import (
    SkillEvidencePublicLite,
    SkillTwinResponse,
    SkillTwinSkill,
    SkillTwinSummary,
)

REASSESSMENT_WINDOW_DAYS = 540


def get_or_create_evidence(db: Session, user_id: int, skill_id: int) -> StudentSkillEvidence:
    row = db.scalar(
        select(StudentSkillEvidence).where(
            StudentSkillEvidence.user_id == user_id,
            StudentSkillEvidence.skill_id == skill_id,
        )
    )
    if row is None:
        row = StudentSkillEvidence(user_id=user_id, skill_id=skill_id)
        db.add(row)
        db.flush()
    return row


def _evidence_completeness(items: list[SkillEvidenceItem], passed_assessments: int) -> float:
    """Deterministic 0-1 measure of how much supporting evidence exists.

    This measures evidence *quantity/quality*, NOT proficiency.
    """
    score = 0.0
    if any(i.source_type == "RESUME" for i in items):
        score += 0.35
    if any(i.source_type == "PROJECT" for i in items):
        score += 0.20
    if any(i.source_type in ("EXPERIENCE",) for i in items):
        score += 0.15
    if any(i.source_type == "CERTIFICATION" for i in items):
        score += 0.10
    if passed_assessments > 0:
        score += 0.30
    return round(min(1.0, score), 2)


def recompute_skill(db: Session, user_id: int, skill_id: int) -> StudentSkillEvidence:
    """Rebuild a single skill's projected evidence state from raw evidence."""
    row = get_or_create_evidence(db, user_id, skill_id)

    items = list(
        db.scalars(
            select(SkillEvidenceItem).where(
                SkillEvidenceItem.user_id == user_id,
                SkillEvidenceItem.skill_id == skill_id,
                SkillEvidenceItem.is_active.is_(True),
            )
        ).all()
    )

    # Passed assessments for this skill.
    passed_query = (
        select(AssessmentResult, AssessmentAttempt)
        .join(AssessmentAttempt, AssessmentResult.attempt_id == AssessmentAttempt.id)
        .join(Assessment, AssessmentResult.assessment_id == Assessment.id)
        .where(
            AssessmentResult.user_id == user_id,
            Assessment.skill_id == skill_id,
            AssessmentResult.passed.is_(True),
        )
    )
    passed_rows = list(db.execute(passed_query).all())
    passed = len(passed_rows)
    best_score = max((r.score for r, _ in passed_rows), default=None)
    last_assessed = max((a.submitted_at for _, a in passed_rows if a.submitted_at), default=None)

    attempted = db.scalar(
        select(func.count(AssessmentAttempt.id))
        .join(Assessment, AssessmentAttempt.assessment_id == Assessment.id)
        .where(
            AssessmentAttempt.user_id == user_id,
            Assessment.skill_id == skill_id,
            AssessmentAttempt.status.in_([AttemptStatus.PASSED.value, AttemptStatus.FAILED.value]),
        )
    ) or 0

    project_count = sum(1 for i in items if i.source_type == "PROJECT")
    evidence_count = len(items)

    resume_supported = any(
        i.source_type in ("RESUME", "PROJECT", "EXPERIENCE", "CERTIFICATION") for i in items
    )

    # Determine status.
    now = dt.datetime.now(dt.timezone.utc)
    if passed:
        if last_assessed and (now - _ensure_aware(last_assessed)).days > REASSESSMENT_WINDOW_DAYS:
            status = EvidenceStatus.NEEDS_REASSESSMENT.value
        else:
            status = EvidenceStatus.ASSESSMENT_VERIFIED.value
    elif resume_supported:
        status = EvidenceStatus.RESUME_SUPPORTED.value
    elif row.self_reported_proficiency:
        status = EvidenceStatus.CLAIMED.value
    elif evidence_count:
        status = EvidenceStatus.RESUME_SUPPORTED.value
    else:
        status = EvidenceStatus.INSUFFICIENT_EVIDENCE.value

    row.status = status
    row.best_assessment_score = best_score
    row.assessments_passed = passed
    row.assessments_attempted = attempted
    row.project_count = project_count
    row.evidence_count = evidence_count
    row.evidence_completeness = _evidence_completeness(items, passed)
    row.last_evidence_at = max((i.created_at for i in items), default=None)
    row.last_assessed_at = last_assessed
    row.is_active = True
    db.flush()
    return row


def _ensure_aware(value: dt.datetime) -> dt.datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=dt.timezone.utc)
    return value


def recompute_user(db: Session, user_id: int) -> int:
    """Recompute all skills that currently have any evidence for a user."""
    skill_ids = set(
        db.scalars(
            select(SkillEvidenceItem.skill_id).where(
                SkillEvidenceItem.user_id == user_id, SkillEvidenceItem.is_active.is_(True)
            )
        ).all()
    )
    skill_ids |= set(
        db.scalars(
            select(Assessment.skill_id)
            .join(AssessmentAttempt, AssessmentAttempt.assessment_id == Assessment.id)
            .where(AssessmentAttempt.user_id == user_id)
        ).all()
    )
    for sid in skill_ids:
        recompute_skill(db, user_id, sid)
    db.commit()
    return len(skill_ids)


def build_skill_twin(db: Session, user_id: int) -> SkillTwinResponse:
    rows = list(
        db.scalars(
            select(StudentSkillEvidence)
            .where(StudentSkillEvidence.user_id == user_id)
            .order_by(StudentSkillEvidence.status)
        ).all()
    )
    skills = []
    by_status: dict[str, int] = {}
    evidence_coverage_sum = 0.0

    for row in rows:
        skill = db.get(Skill, row.skill_id)
        if skill is None:
            continue
        category = None
        if skill.category_id:
            from app.models.skill import SkillCategory

            cat = db.get(SkillCategory, skill.category_id)
            category = cat.name if cat else None

        items = list(
            db.scalars(
                select(SkillEvidenceItem)
                .where(
                    SkillEvidenceItem.user_id == user_id,
                    SkillEvidenceItem.skill_id == row.skill_id,
                    SkillEvidenceItem.is_active.is_(True),
                )
                .order_by(SkillEvidenceItem.created_at.desc())
                .limit(5)
            ).all()
        )
        by_status[row.status] = by_status.get(row.status, 0) + 1
        evidence_coverage_sum += row.evidence_completeness

        suggested = db.scalar(
            select(Assessment.id)
            .where(
                Assessment.skill_id == row.skill_id,
                Assessment.is_active.is_(True),
            )
            .order_by(Assessment.order_index)
        )
        skills.append(
            SkillTwinSkill(
                skill_id=skill.id,
                slug=skill.slug,
                name=skill.name,
                category=category,
                status=EvidenceStatus(row.status),
                self_reported_proficiency=row.self_reported_proficiency,
                best_assessment_score=row.best_assessment_score,
                assessments_passed=row.assessments_passed,
                assessments_attempted=row.assessments_attempted,
                project_count=row.project_count,
                evidence_count=row.evidence_count,
                evidence_completeness=row.evidence_completeness,
                last_evidence_at=row.last_evidence_at,
                last_assessed_at=row.last_assessed_at,
                has_assessment=skill.has_assessment,
                suggested_assessment_id=suggested,
                evidence=[
                    SkillEvidencePublicLite.model_validate(i) for i in items
                ],
                updated_at=row.updated_at,
            )
        )

    total = len(skills)
    verified = by_status.get(EvidenceStatus.ASSESSMENT_VERIFIED.value, 0)
    resume_supported = by_status.get(EvidenceStatus.RESUME_SUPPORTED.value, 0)
    claimed_only = by_status.get(EvidenceStatus.CLAIMED.value, 0)
    summary = SkillTwinSummary(
        total_skills=total,
        by_status=by_status,
        verified_count=verified,
        resume_supported_count=resume_supported,
        claimed_only_count=claimed_only,
        evidence_coverage=round(evidence_coverage_sum / total, 2) if total else 0.0,
    )
    categories = sorted({s.category for s in skills if s.category})
    return SkillTwinResponse(summary=summary, skills=skills, categories=categories)
