"""Transparent, deterministic job-matching engine.

The engine NEVER asks an LLM for a score. LLMs may only *explain* the
structured comparison produced here. Every component is persisted with the
scoring-model version so results are reproducible and auditable.

Stages
------
A. Eligibility  - explicit requirements (degree, graduation year, experience,
                  location). Kept strictly separate from skill similarity.
B. Requirements - job requirements are normalised at ingest time.
C. Alignment    - each requirement is compared against the Skill Twin.
D. Scoring      - weighted sum of documented components.
E. Explanation  - generated from the structured comparison (AI may phrase it).
F. Recalc       - invoked on evidence/profile/job changes.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import (
    EligibilityStatus,
    EvidenceStatus,
    JobStatus,
    SkillMatchLevel,
)
from app.models.job import Job, JobMatch
from app.models.skill import Skill, StudentSkillEvidence
from app.models.user import StudentProfile, User
from app.services.ai.factory import get_ai_provider

logger = logging.getLogger("skilltwin.matching")

SCORING_MODEL_VERSION = "1.0"

# Experimental, calibratable weights. They must sum to 1.0.
WEIGHTS: dict[str, float] = {
    "required_skills": 0.40,
    "assessment_evidence": 0.25,
    "projects_experience": 0.15,
    "education": 0.10,
    "preferred_skills": 0.10,
}

# Alignment value contributed by each evidence level for a requirement.
LEVEL_VALUE: dict[str, float] = {
    SkillMatchLevel.DEMONSTRATED.value: 1.0,
    SkillMatchLevel.RESUME_SUPPORTED.value: 0.6,
    SkillMatchLevel.CLAIMED_UNVERIFIED.value: 0.35,
    SkillMatchLevel.MISSING_EVIDENCE.value: 0.1,
    SkillMatchLevel.NOT_PRESENT.value: 0.0,
}

DEGREE_ALIASES = {
    "bca": "bca", "bachelor of computer applications": "bca",
    "btech": "btech", "b.tech": "btech", "be": "btech", "b.e": "btech",
    "bsc": "bsc", "b.sc": "bsc", "bachelor of science": "bsc",
    "bcom": "bcom", "b.com": "bcom",
    "ba": "ba", "b.a": "ba",
    "mca": "mca", "mba": "mba", "mtech": "mtech", "m.tech": "mtech",
    "msc": "msc", "m.sc": "msc",
    "bachelor": "bachelor", "master": "master",
}


def _norm_degree(text: str | None) -> str | None:
    if not text:
        return None
    low = text.lower()
    for key, val in DEGREE_ALIASES.items():
        if key in low:
            return val
    return low.strip()[:40] or None


def _twin_level(evidence: StudentSkillEvidence | None) -> str:
    if evidence is None:
        return SkillMatchLevel.NOT_PRESENT.value
    mapping = {
        EvidenceStatus.ASSESSMENT_VERIFIED.value: SkillMatchLevel.DEMONSTRATED.value,
        EvidenceStatus.RESUME_SUPPORTED.value: SkillMatchLevel.RESUME_SUPPORTED.value,
        EvidenceStatus.CLAIMED.value: SkillMatchLevel.CLAIMED_UNVERIFIED.value,
        EvidenceStatus.NEEDS_REASSESSMENT.value: SkillMatchLevel.RESUME_SUPPORTED.value,
        EvidenceStatus.INSUFFICIENT_EVIDENCE.value: SkillMatchLevel.MISSING_EVIDENCE.value,
    }
    return mapping.get(evidence.status, SkillMatchLevel.MISSING_EVIDENCE.value)


def evaluate_eligibility(profile: StudentProfile | None, job: Job) -> tuple[str, list[str]]:
    """Stage A. Returns ``(status, reasons)``. Missing data never means ineligible."""
    if profile is None:
        return EligibilityStatus.ELIGIBILITY_UNKNOWN.value, ["No student profile on file."]

    mismatches: list[str] = []
    unknowns: list[str] = []

    # Experience
    if job.experience_min_years is not None and job.experience_min_years > 0:
        if profile.experience_years is None:
            unknowns.append("Required experience could not be compared (no experience listed).")
        elif profile.experience_years + 0.01 < job.experience_min_years:
            gap = job.experience_min_years - profile.experience_years
            if gap >= 2:
                mismatches.append(
                    f"Role asks for {job.experience_min_years:g}+ years experience; "
                    f"your profile shows {profile.experience_years:g}."
                )
            else:
                mismatches.append(
                    f"Role lists {job.experience_min_years:g}+ years; slight shortfall."
                )

    # Graduation year
    if job.min_graduation_year and profile.graduation_year:
        if profile.graduation_year < job.min_graduation_year:
            mismatches.append(
                f"Role targets graduates from {job.min_graduation_year} or later."
            )
    elif job.min_graduation_year and not profile.graduation_year:
        unknowns.append("Graduation year not provided, so eligibility could not be confirmed.")

    # Degree
    if job.required_degree:
        job_degree = _norm_degree(job.required_degree)
        profile_degree = _norm_degree(profile.degree)
        if not profile_degree:
            unknowns.append("Degree not provided, so degree eligibility is unconfirmed.")
        elif job_degree and profile_degree != job_degree:
            # Only a soft mismatch unless clearly unrelated.
            mismatches.append(
                f"Role mentions '{job.required_degree}'; your degree is '{profile.degree}'."
            )

    # Location (soft)
    if job.work_mode != "REMOTE" and job.city:
        cities = [c.strip().lower() for c in (profile.preferred_cities or "").split(",") if c.strip()]
        if cities and job.city.lower() not in cities:
            mismatches.append(
                f"Role is based in {job.city}, which is not in your preferred locations."
            )

    if any("2 years" in m or "or later" in m or "Role asks for" in m for m in mismatches):
        # Significant, explicitly stated shortfall.
        return EligibilityStatus.INELIGIBLE_BASED_ON_STATED_REQUIREMENTS.value, mismatches
    if mismatches:
        return EligibilityStatus.POSSIBLE_MISMATCH.value, mismatches
    if unknowns:
        return EligibilityStatus.ELIGIBILITY_UNKNOWN.value, unknowns
    return EligibilityStatus.APPEARS_ELIGIBLE.value, ["No stated requirement appears to be unmet."]


def _alignment_for_skill(
    db: Session, user_id: int, skill_id: int | None, name: str
) -> tuple[str, StudentSkillEvidence | None, Skill | None]:
    skill = db.get(Skill, skill_id) if skill_id else None
    if skill is None:
        from app.services.skills.skill_service import resolve_skill

        skill = resolve_skill(db, name, create_if_unknown=False)
    if skill is None:
        return SkillMatchLevel.NOT_PRESENT.value, None, None
    evidence = db.scalar(
        select(StudentSkillEvidence).where(
            StudentSkillEvidence.user_id == user_id,
            StudentSkillEvidence.skill_id == skill.id,
        )
    )
    return _twin_level(evidence), evidence, skill


def compute_match(db: Session, user: User, job: Job, *, persist: bool = True) -> JobMatch:
    """Compute (and by default persist) a transparent match for one job."""
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    required = list(job.required_skills or [])
    preferred = list(job.preferred_skills or [])

    matched_skills: list[dict] = []
    missing_skills: list[dict] = []
    weak_skills: list[dict] = []
    uncertainty: list[str] = []

    required_values: list[float] = []
    assessment_values: list[float] = []
    demonstrated_required = 0
    requirements_with_assessment = 0

    for name in required:
        level, evidence, skill = _alignment_for_skill(db, user.id, None, name)
        entry = {
            "skill_id": skill.id if skill else None,
            "name": skill.name if skill else name,
            "requirement_type": "required",
            "level": level,
            "evidence_status": evidence.status if evidence else None,
            "best_assessment_score": evidence.best_assessment_score if evidence else None,
        }
        required_values.append(LEVEL_VALUE[level])
        if skill and skill.has_assessment:
            requirements_with_assessment += 1
            assessment_values.append(1.0 if level == SkillMatchLevel.DEMONSTRATED.value else (
                0.5 if level == SkillMatchLevel.RESUME_SUPPORTED.value else 0.0
            ))
        if level == SkillMatchLevel.DEMONSTRATED.value:
            demonstrated_required += 1
            matched_skills.append(entry)
        elif level in (SkillMatchLevel.RESUME_SUPPORTED.value,):
            matched_skills.append(entry)
        elif level == SkillMatchLevel.CLAIMED_UNVERIFIED.value:
            weak_skills.append(entry)
        elif level == SkillMatchLevel.MISSING_EVIDENCE.value:
            weak_skills.append(entry)
        else:
            missing_skills.append(entry)

    preferred_values: list[float] = []
    for name in preferred:
        level, evidence, skill = _alignment_for_skill(db, user.id, None, name)
        entry = {
            "skill_id": skill.id if skill else None,
            "name": skill.name if skill else name,
            "requirement_type": "preferred",
            "level": level,
            "evidence_status": evidence.status if evidence else None,
            "best_assessment_score": evidence.best_assessment_score if evidence else None,
        }
        preferred_values.append(LEVEL_VALUE[level])
        if level in (SkillMatchLevel.DEMONSTRATED.value, SkillMatchLevel.RESUME_SUPPORTED.value):
            matched_skills.append(entry)
        elif level == SkillMatchLevel.NOT_PRESENT.value:
            missing_skills.append(entry)

    # --- Component scores (each 0..1) --------------------------------------
    required_score = sum(required_values) / len(required_values) if required_values else 0.0
    if requirements_with_assessment:
        assessment_score = sum(assessment_values) / len(assessment_values)
    else:
        # No required skill offers a practical assessment: we cannot reward
        # assessment evidence. Contribute 0 and record the uncertainty.
        assessment_score = 0.0
        if required:
            uncertainty.append(
                "None of this role's required skills currently have a practical assessment."
            )

    # Projects/experience: overlap between project/experience evidence and requirements.
    req_names_lower = {n.lower() for n in required}
    proj_overlap = 0
    ev_rows = db.scalars(
        select(StudentSkillEvidence).where(
            StudentSkillEvidence.user_id == user.id,
            StudentSkillEvidence.evidence_count > 0,
        )
    ).all()
    relevant = 0
    for row in ev_rows:
        skill = db.get(Skill, row.skill_id)
        if skill and skill.name.lower() in req_names_lower:
            relevant += 1
            if row.project_count > 0:
                proj_overlap += 1
    proj_score = (proj_overlap / len(required)) if required else 0.0
    proj_score = min(1.0, proj_score)

    # Education alignment.
    edu_score = 0.5  # neutral unknown
    edu_detail = "No degree requirement was stated."
    if job.required_degree:
        job_degree = _norm_degree(job.required_degree)
        profile_degree = _norm_degree(profile.degree) if profile else None
        if not profile_degree:
            edu_score = 0.5
            edu_detail = "Degree requirement stated but your degree is unknown."
            uncertainty.append("Your degree is not set, so education alignment is uncertain.")
        elif job_degree == profile_degree:
            edu_score = 1.0
            edu_detail = f"Your degree matches the stated requirement ({job.required_degree})."
        elif job_degree == "bachelor" and profile_degree in ("bca", "bsc", "btech", "bcom", "ba"):
            edu_score = 1.0
            edu_detail = "Your degree satisfies the general bachelor's requirement."
        elif job_degree == "master" and profile_degree in ("mca", "mba", "msc", "mtech"):
            edu_score = 1.0
            edu_detail = "Your degree satisfies the master's requirement."
        else:
            edu_score = 0.3
            edu_detail = f"Role mentions '{job.required_degree}'; your degree is '{profile.degree}'."

    preferred_score = (
        sum(preferred_values) / len(preferred_values) if preferred_values else 0.0
    )

    if not job.description:
        uncertainty.append("This listing has no description, so requirements may be incomplete.")

    # --- Weighted total -----------------------------------------------------
    components = [
        ("required_skills", "Required skill alignment", WEIGHTS["required_skills"], required_score),
        ("assessment_evidence", "Practical assessment evidence", WEIGHTS["assessment_evidence"], assessment_score),
        ("projects_experience", "Projects & experience relevance", WEIGHTS["projects_experience"], proj_score),
        ("education", "Education alignment", WEIGHTS["education"], edu_score),
        ("preferred_skills", "Preferred skill alignment", WEIGHTS["preferred_skills"], preferred_score),
    ]
    overall = sum(w * s for _k, _l, w, s in components) * 100.0

    eligibility_status, eligibility_reasons = evaluate_eligibility(profile, job)

    component_payload = [
        {
            "key": k, "label": lbl, "weight": w,
            "score": round(s, 4), "weighted": round(w * s * 100, 2),
        }
        for k, lbl, w, s in components
    ]

    # --- Stage E: explanation (structured; AI may phrase it) ----------------
    context = {
        "overall_score": overall,
        "job_title": job.title,
        "eligibility_status": eligibility_status,
        "components": component_payload,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "weak_skills": weak_skills,
    }
    provider = get_ai_provider()
    explanation_text = ""
    try:
        explanation = provider.explain_match(context)
        parts = [explanation.summary]
        if explanation.strengths:
            parts.append("Strengths: " + "; ".join(explanation.strengths) + ".")
        if explanation.gaps:
            parts.append("Gaps: " + "; ".join(explanation.gaps) + ".")
        if explanation.next_steps:
            parts.append("Next steps: " + " ".join(explanation.next_steps))
        explanation_text = " ".join(p for p in parts if p)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Match explanation failed: %s", exc)
        explanation_text = f"Estimated alignment with this job description: {int(overall)}%."

    match = db.scalar(
        select(JobMatch).where(JobMatch.user_id == user.id, JobMatch.job_id == job.id)
    )
    if match is None:
        match = JobMatch(user_id=user.id, job_id=job.id)
        db.add(match)
    match.overall_score = round(overall, 2)
    match.eligibility_status = eligibility_status
    match.eligibility_reasons = eligibility_reasons
    match.components = component_payload
    match.matched_skills = matched_skills
    match.missing_skills = missing_skills
    match.weak_skills = weak_skills
    match.explanation = explanation_text
    match.uncertainty_notes = uncertainty
    match.scoring_model_version = SCORING_MODEL_VERSION
    match.job_description_hash = job.description_sha256
    match.calculated_at = dt.datetime.now(dt.timezone.utc)
    if persist:
        db.flush()
    return match


def recalculate_for_user(db: Session, user: User, *, only_job_ids: list[int] | None = None,
                         limit: int = 200) -> int:
    """Stage F: recalc matches for a user. Returns number recalculated."""
    query = select(Job).where(Job.status.notin_([JobStatus.EXPIRED.value]))
    if only_job_ids:
        query = query.where(Job.id.in_(only_job_ids))
    else:
        query = query.limit(limit)
    jobs = db.scalars(query).all()
    count = 0
    for job in jobs:
        compute_match(db, user, job, persist=True)
        count += 1
    db.commit()
    return count


def recalculate_for_job(db: Session, job: Job, limit: int = 500) -> int:
    """Recalc matches for a job across users who already have a match (avoids
    recomputing the entire user base for a single listing)."""
    user_ids = db.scalars(
        select(JobMatch.user_id).where(JobMatch.job_id == job.id)
    ).all()
    count = 0
    for uid in user_ids:
        user = db.get(User, uid)
        if user:
            compute_match(db, user, job, persist=True)
            count += 1
    db.commit()
    return count
