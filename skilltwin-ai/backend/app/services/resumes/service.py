"""Resume intelligence service: extraction, structuring and persistence."""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enums import EvidenceSource
from app.models.resume import (
    Certification,
    EducationRecord,
    ExperienceRecord,
    Project,
    Resume,
    SkillEvidenceItem,
)
from app.models.user import User
from app.schemas.resume import ExtractedResume
from app.services.ai.factory import get_ai_provider
from app.services.resumes.parser import ValidatedResume, extract_resume_text
from app.services.skills.skill_service import resolve_skill
from app.services.skills.twin import recompute_skill

logger = logging.getLogger("skilltwin.resume")


def process_upload(db: Session, user: User, validated: ValidatedResume) -> Resume:
    """Run the full pipeline and persist the result. Raises on failure."""
    data = validated.data
    sha256 = hashlib.sha256(data).hexdigest()

    # Deactivate prior resumes but keep them for history/audit.
    for old in db.scalars(
        select(Resume).where(Resume.user_id == user.id, Resume.is_active.is_(True))
    ).all():
        old.is_active = False
    db.flush()

    resume = Resume(
        user_id=user.id,
        original_filename=validated.filename[:255],
        content_type=validated.content_type[:120],
        size_bytes=len(data),
        sha256=sha256,
        parser=validated.kind,
        extraction_status="PROCESSING",
        is_active=True,
    )
    db.add(resume)
    db.flush()

    # Persist the file to private storage (never served directly).
    try:
        os.makedirs(settings.resume_storage_dir, exist_ok=True)
        safe_name = f"user{user.id}_resume{resume.id}.{validated.kind}"
        path = os.path.join(settings.resume_storage_dir, safe_name)
        with open(path, "wb") as fh:
            fh.write(data)
        resume.storage_path = path
    except OSError as exc:  # pragma: no cover - env dependent
        logger.warning("Could not persist resume file: %s", exc)

    try:
        text = extract_resume_text(validated)
        resume.raw_text = text
        provider = get_ai_provider()
        resume.ai_provider = provider.name
        extracted: ExtractedResume = provider.analyze_resume(text)
        resume.used_mock_ai = extracted.used_mock_ai
        resume.extracted = extracted.model_dump()
        resume.extraction_status = "COMPLETED"
        db.flush()

        _persist_structured(db, user, resume, extracted)
        db.commit()
        db.refresh(resume)
    except Exception as exc:  # noqa: BLE001 - surface a clean, actionable error
        db.rollback()
        resume = db.get(Resume, resume.id) or resume
        resume.extraction_status = "FAILED"
        resume.extraction_error = str(exc)[:1000]
        db.commit()
        logger.info("Resume extraction failed for user %s: %s", user.id, type(exc).__name__)
        raise
    return resume


def _persist_structured(db: Session, user: User, resume: Resume, extracted: ExtractedResume) -> None:
    # Clear previous structured rows for this user (rebuild from current resume).
    for model in (EducationRecord, Project, ExperienceRecord, Certification):
        for row in db.scalars(select(model).where(model.user_id == user.id)).all():
            db.delete(row)
    for ev in db.scalars(
        select(SkillEvidenceItem).where(
            SkillEvidenceItem.user_id == user.id,
            SkillEvidenceItem.source_type != EvidenceSource.ASSESSMENT.value,
        )
    ).all():
        db.delete(ev)
    db.flush()

    for edu in extracted.education:
        db.add(
            EducationRecord(
                user_id=user.id, resume_id=resume.id, institution=edu.institution,
                degree=edu.degree, field_of_study=edu.field_of_study,
                start_year=edu.start_year, end_year=edu.end_year, grade=edu.grade,
                source_excerpt=edu.source_excerpt,
            )
        )
    for proj in extracted.projects:
        db.add(
            Project(
                user_id=user.id, resume_id=resume.id, title=proj.title[:250],
                description=proj.description, technologies=proj.technologies or [],
                link=proj.link, source_excerpt=proj.source_excerpt,
            )
        )
    for exp in extracted.experience:
        db.add(
            ExperienceRecord(
                user_id=user.id, resume_id=resume.id, company=exp.company,
                title=exp.title, employment_type=exp.employment_type,
                location=exp.location, description=exp.description,
                source_excerpt=exp.source_excerpt,
            )
        )
    for cert in extracted.certifications:
        db.add(
            Certification(
                user_id=user.id, resume_id=resume.id, name=cert.name[:250],
                issuer=cert.issuer, issued_year=cert.issued_year,
                credential_id=cert.credential_id, source_excerpt=cert.source_excerpt,
            )
        )

    skill_ids: set[int] = set()
    for skill in extracted.skills:
        resolved = resolve_skill(db, skill.name, create_if_unknown=True)
        if resolved is None:
            continue
        db.add(
            SkillEvidenceItem(
                user_id=user.id, resume_id=resume.id, skill_id=resolved.id,
                source_type=skill.evidence_source or EvidenceSource.RESUME.value,
                source_ref=resume.original_filename,
                excerpt=(skill.evidence_text or "")[:1000] or None,
                confidence=skill.confidence,
            )
        )
        skill_ids.add(resolved.id)

    # Project technologies also count as project evidence.
    for proj in extracted.projects:
        for tech in proj.technologies:
            resolved = resolve_skill(db, tech, create_if_unknown=False)
            if resolved is None:
                continue
            db.add(
                SkillEvidenceItem(
                    user_id=user.id, resume_id=resume.id, skill_id=resolved.id,
                    source_type=EvidenceSource.PROJECT.value,
                    source_ref=proj.title[:300], excerpt=proj.title[:400],
                    confidence=0.6,
                )
            )
            skill_ids.add(resolved.id)

    db.flush()
    for sid in skill_ids:
        recompute_skill(db, user.id, sid)


def apply_manual_edits(db: Session, user: User, resume: Resume, extracted: ExtractedResume) -> Resume:
    """Apply student corrections to the extracted structure and recompute evidence."""
    resume.extracted = extracted.model_dump()
    resume.reviewed_at = dt.datetime.now(dt.timezone.utc)
    db.flush()
    # Remove structured rows derived from this resume, then re-persist.
    for model in (EducationRecord, Project, ExperienceRecord, Certification):
        for row in db.scalars(
            select(model).where(model.user_id == user.id, model.resume_id == resume.id)
        ).all():
            db.delete(row)
    for ev in db.scalars(
        select(SkillEvidenceItem).where(
            SkillEvidenceItem.user_id == user.id, SkillEvidenceItem.resume_id == resume.id
        )
    ).all():
        db.delete(ev)
    db.flush()
    _persist_structured(db, user, resume, extracted)
    db.commit()
    db.refresh(resume)
    return resume
