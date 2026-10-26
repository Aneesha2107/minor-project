"""Startup bootstrap: create tables (dev), seed catalogue/assessments/admin."""
from __future__ import annotations

import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models.enums import UserRole
from app.models.user import StudentProfile, User
from app.services.assessments.seed import seed_assessments
from app.services.jobs.factory import ensure_source_rows

logger = logging.getLogger("skilltwin.bootstrap")


def create_tables() -> None:
    # Import models so metadata is populated.
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def seed_all() -> None:
    db = SessionLocal()
    try:
        seed_assessments(db)
        ensure_source_rows(db)
        _bootstrap_admin(db)
    finally:
        db.close()


def _bootstrap_admin(db) -> None:
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        return
    email = settings.bootstrap_admin_email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(settings.bootstrap_admin_password),
            full_name="Administrator",
            role=UserRole.ADMIN.value,
            onboarding_completed=True,
        )
        db.add(user)
        db.flush()
        db.add(StudentProfile(user_id=user.id, display_name="Administrator"))
        db.commit()
        logger.info("Bootstrap administrator created: %s", email)


def bootstrap() -> None:
    create_tables()
    seed_all()
