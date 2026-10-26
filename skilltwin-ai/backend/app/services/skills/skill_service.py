"""Canonical skill resolution and catalogue seeding."""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.skill import Skill, SkillCategory
from app.services.skills.catalogue import CATEGORIES, normalize_skill_name

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slugify(name: str) -> str:
    return _SLUG_RE.sub("_", name.strip().lower()).strip("_")[:120]


def ensure_catalogue(db: Session) -> None:
    """Idempotently seed the canonical skill catalogue from code."""
    existing = {s.slug: s for s in db.scalars(select(Skill)).all()}
    cat_cache: dict[str, SkillCategory] = {
        c.name: c for c in db.scalars(select(SkillCategory)).all()
    }
    for cat_name, skills in CATEGORIES.items():
        category = cat_cache.get(cat_name)
        if category is None:
            category = SkillCategory(name=cat_name)
            db.add(category)
            db.flush()
            cat_cache[cat_name] = category
        for slug, name, has_assessment, aliases in skills:
            if slug in existing:
                continue
            skill = Skill(
                slug=slug,
                name=name,
                category_id=category.id,
                has_assessment=has_assessment,
                aliases=",".join(aliases) if aliases else None,
            )
            db.add(skill)
            existing[slug] = skill
    db.commit()


def resolve_skill(db: Session, name: str, create_if_unknown: bool = False) -> Skill | None:
    """Resolve a raw skill name to a canonical Skill.

    Known names are normalised via the alias catalogue. If ``create_if_unknown``
    is true, a new canonical skill row is created for a plausible skill name
    (used for skills present in a student's resume but absent from the seed
    catalogue). Otherwise ``None`` is returned.
    """
    if not name or len(name.strip()) < 2:
        return None
    norm = normalize_skill_name(name)
    if norm:
        slug = norm[0]
        skill = db.scalar(select(Skill).where(Skill.slug == slug))
        if skill:
            return skill
    slug = _slugify(name)
    if not slug:
        return None
    skill = db.scalar(select(Skill).where(Skill.slug == slug))
    if skill:
        return skill
    if not create_if_unknown:
        return None
    # Guard against junk strings (too long / too many words).
    if len(name) > 60 or len(name.split()) > 6:
        return None
    skill = Skill(slug=slug, name=name.strip()[:120])
    db.add(skill)
    db.flush()
    return skill
