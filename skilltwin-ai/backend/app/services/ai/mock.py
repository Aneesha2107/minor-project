"""Deterministic, offline AI provider used for development and tests.

This provider performs no network calls and never fabricates qualifications.
It uses transparent heuristics to structure resume text and is clearly flagged
as ``is_mock = True`` so downstream code and the UI can label output as
simulated. It is intentionally conservative: it only emits information that is
present in, or directly inferable from, the supplied text.
"""
from __future__ import annotations

import re

from app.schemas.resume import (
    CertificationItem,
    EducationItem,
    ExperienceItem,
    ExtractedResume,
    ExtractedSkill,
    ProjectItem,
)
from app.services.ai.base import (
    AIProvider,
    InterviewFeedback,
    JobRequirementExtraction,
    MatchExplanation,
    ProjectRecommendation,
)
from app.services.skills.catalogue import normalize_skill_name

_YEAR = re.compile(r"(19|20)\d{2}")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:\+?\d[\d\s\-()]{8,}\d)")

_SKILL_VERBS = re.compile(
    r"\b(used|using|developed|built|created|implemented|designed|worked with|"
    r"experienced in|proficient in|familiar with|knowledge of|skills?)\b",
    re.IGNORECASE,
)

_SECTION_HEADERS = {
    "education": ["education", "academic", "qualification", "academics"],
    "projects": ["projects", "project", "academic projects", "personal projects"],
    "experience": ["experience", "work experience", "internship", "internships", "employment"],
    "certifications": ["certifications", "certificates", "courses", "achievements"],
    "skills": ["skills", "technical skills", "core competencies", "technologies"],
}


def _split_sections(text: str) -> dict[str, list[str]]:
    lines = [ln.strip() for ln in text.splitlines()]
    sections: dict[str, list[str]] = {k: [] for k in _SECTION_HEADERS}
    current: str | None = None
    for line in lines:
        low = line.lower().strip(" :•-\t")
        matched = None
        if 0 < len(low) <= 40:
            for key, headers in _SECTION_HEADERS.items():
                if any(h == low or low.startswith(h) for h in headers):
                    matched = key
                    break
        if matched:
            current = matched
            continue
        if current and line:
            sections[current].append(line)
    return sections


def _first_year(text: str) -> int | None:
    m = _YEAR.search(text)
    return int(m.group(0)) if m else None


class MockAIProvider(AIProvider):
    name = "mock"
    is_mock = True

    def analyze_resume(self, text: str) -> ExtractedResume:
        sections = _split_sections(text)
        result = ExtractedResume(used_mock_ai=True)

        email = _EMAIL.search(text)
        phone = _PHONE.search(text)
        result.contact_email = email.group(0) if email else None
        result.contact_phone = phone.group(0) if phone else None

        # Education
        for line in sections["education"][:6]:
            years = _YEAR.findall(line)
            end_year = int(years[-1]) if years else None
            degree = line
            institution = None
            for sep in [" at ", " from ", ",", " - "]:
                if sep in line:
                    parts = line.split(sep, 1)
                    if any(k in parts[1].lower() for k in ["college", "university", "institute", "school"]):
                        degree, institution = parts[0].strip(), parts[1].strip()
                        break
            result.education.append(
                EducationItem(
                    institution=institution,
                    degree=degree[:200],
                    end_year=end_year,
                    source_excerpt=line[:300],
                )
            )

        # Projects
        for line in sections["projects"][:10]:
            if len(line) < 3:
                continue
            techs = self._skills_from_text(line)
            title = line.split(":", 1)[0][:200] if ":" in line else line[:120]
            result.projects.append(
                ProjectItem(
                    title=title.strip(),
                    description=line[:500],
                    technologies=[t[1] for t in techs],
                    source_excerpt=line[:300],
                )
            )

        # Experience
        for line in sections["experience"][:10]:
            if len(line) < 3:
                continue
            result.experience.append(
                ExperienceItem(
                    title=line[:200],
                    description=line[:500],
                    source_excerpt=line[:300],
                )
            )

        # Certifications
        for line in sections["certifications"][:10]:
            if len(line) < 3:
                continue
            result.certifications.append(
                CertificationItem(
                    name=line[:200],
                    issued_year=_first_year(line),
                    source_excerpt=line[:300],
                )
            )

        # Skills: combine explicit skills section and verbs elsewhere.
        raw_skills: list[tuple[str, str | None]] = []  # (name, excerpt)
        for line in sections["skills"]:
            for token in re.split(r"[,|/•\n]", line):
                token = token.strip(" -.")
                if 1 < len(token) <= 40:
                    raw_skills.append((token, line[:200]))
        for line in text.splitlines():
            if _SKILL_VERBS.search(line):
                for slug, matched in self._skills_from_text(line):
                    raw_skills.append((matched, line[:200]))

        seen: set[str] = set()
        for name, excerpt in raw_skills:
            norm = normalize_skill_name(name)
            if not norm:
                continue
            slug, canonical = norm
            if slug in seen:
                continue
            seen.add(slug)
            result.skills.append(
                ExtractedSkill(
                    name=canonical,
                    evidence_source="RESUME",
                    evidence_text=excerpt,
                    confidence=0.6,
                )
            )

        if not result.skills and not result.education and not result.projects:
            result.warnings.append(
                "We could not confidently extract structured data from this document. "
                "You can add skills and details manually."
            )
        return result

    @staticmethod
    def _skills_from_text(line: str) -> list[tuple[str, str]]:
        from app.services.skills.catalogue import find_skills_in_text

        return find_skills_in_text(line)

    def extract_job_requirements(self, description: str) -> JobRequirementExtraction:
        text = description or ""
        lower = text.lower()
        requirements = JobRequirementExtraction(used_mock=True)

        from app.services.skills.catalogue import find_skills_in_text

        skill_hits = find_skills_in_text(text)

        required_context = ["required", "must have", "requirements", "mandatory", "essential", "you will need"]
        preferred_context = ["preferred", "nice to have", "good to have", "bonus", "plus", "desirable"]

        # Classify by proximity to requirement keywords on the same line.
        for line in text.splitlines():
            low = line.lower()
            line_skills = find_skills_in_text(line)
            if not line_skills:
                continue
            if any(k in low for k in preferred_context):
                for slug, name in line_skills:
                    canonical = normalize_skill_name(name)
                    if canonical and canonical[1] not in requirements.preferred_skills:
                        requirements.preferred_skills.append(canonical[1])
            elif any(k in low for k in required_context):
                for slug, name in line_skills:
                    canonical = normalize_skill_name(name)
                    if canonical and canonical[1] not in requirements.required_skills:
                        requirements.required_skills.append(canonical[1])

        # Any discovered skill not yet classified becomes required (conservative
        # for matching: better to show a possible gap than to hide a requirement).
        for _slug, name in skill_hits:
            canonical = normalize_skill_name(name)
            if not canonical:
                continue
            if canonical[1] in requirements.required_skills or canonical[1] in requirements.preferred_skills:
                continue
            requirements.required_skills.append(canonical[1])

        exp = re.search(r"(\d+)\s*\+?\s*(?:years?|yrs?)", lower)
        if exp:
            requirements.experience = exp.group(0)
        for degree in ["b.tech", "btech", "bca", "mca", "b.sc", "bsc", "mba", "be", "b.e", "bachelor", "master"]:
            if degree in lower:
                requirements.education = degree.upper()
                break

        responsibilities = [
            ln.strip(" -•\t")
            for ln in text.splitlines()
            if re.match(r"^\s*[-•*]", ln) and 10 < len(ln.strip()) < 200
        ][:8]
        requirements.responsibilities = responsibilities
        return requirements

    def explain_match(self, context: dict) -> MatchExplanation:
        parts = context.get("components", [])
        matched = context.get("matched_skills", [])
        missing = context.get("missing_skills", [])
        weak = context.get("weak_skills", [])
        score = context.get("overall_score", 0)

        strengths = [f"{m['name']} ({m.get('level', 'matched')})" for m in matched[:5]]
        gaps = [m["name"] for m in missing[:5]] + [f"{w['name']} (verify)" for w in weak[:5]]
        next_steps: list[str] = []
        for m in missing[:3]:
            next_steps.append(f"Build or document evidence of {m['name']} (project or assessment).")
        for w in weak[:3]:
            next_steps.append(f"Complete an assessment for {w['name']} to verify your ability.")

        summary_parts = [f"Estimated alignment with this job description: {int(round(score))}%."]
        weak_component = None
        if parts:
            weak_component = min(parts, key=lambda c: c.get("score", 1))
            summary_parts.append(
                f"The lowest-scoring factor is \"{weak_component.get('label')}\" "
                f"({int(round(weak_component.get('score', 0) * 100))}%)."
            )
        if not summary_parts:
            summary_parts.append("No components available.")
        return MatchExplanation(
            summary=" ".join(summary_parts),
            strengths=strengths,
            gaps=gaps,
            next_steps=next_steps or ["Keep your Skill Twin evidence up to date."],
            used_mock=True,
        )

    def recommend_projects(self, context: dict) -> list[ProjectRecommendation]:
        gap_skills = context.get("gap_skills", [])
        recs: list[ProjectRecommendation] = []
        templates = {
            "SQL": ("Interactive analytics with SQL",
                    "Design a star-schema mini warehouse and answer 10 business questions with SQL.",
                    "SQL appears in many of your target roles but has limited verified evidence."),
            "Power BI": ("End-to-end Power BI dashboard",
                         "Import a public dataset, model it, and build an interactive dashboard with KPIs.",
                         "Power BI is frequently required but missing from your evidence."),
            "Microsoft Excel": ("Excel analysis workbook",
                                "Build a pivot-table driven analysis with charts and a summary sheet.",
                                "Excel is a common requirement with no current evidence in your profile."),
            "Python": ("Python data-cleaning project",
                       "Clean and transform a messy CSV dataset and publish a short notebook.",
                       "Python is required across your target roles; a concrete project strengthens evidence."),
            "Pandas": ("Pandas exploration notebook",
                       "Analyse a dataset with groupby/merge/reshape and document insights.",
                       "Pandas evidence would strengthen your data roles."),
        }
        for skill in gap_skills[:4]:
            if skill in templates:
                title, desc, why = templates[skill]
            else:
                title = f"Portfolio project demonstrating {skill}"
                desc = f"Build a small, real project that uses {skill} and document it clearly."
                why = f"{skill} is required by roles you can plausibly pursue but is missing from your evidence."
            recs.append(
                ProjectRecommendation(
                    title=title, description=desc, rationale=why,
                    skill_names=[skill], used_mock=True,
                )
            )
        return recs

    def generate_questions(self, role: str, count: int, skills: list[str]) -> list:
        from app.services.ai.base import GeneratedQuestion

        base = [
            (f"Walk me through a project where you used {skills[0]}." if skills
             else "Walk me through the project you are most proud of.",
             "Look for concrete actions, tools and outcomes."),
            ("Describe a technical problem you solved and how you approached it.",
             "Look for structured reasoning and debugging method."),
            ("How would you explain a complex technical concept to a non-technical stakeholder?",
             "Look for clarity and audience awareness."),
            (f"Why are you interested in the {role} role and what makes you a good fit?",
             "Look for motivation and role-specific evidence."),
            ("Tell me about a time you received critical feedback. How did you respond?",
             "Look for reflection and growth mindset."),
        ]
        while len(base) < count:
            base.append(
                (f"Describe how you would improve your skills for the {role} role over 3 months.",
                 "Look for a realistic, specific plan.")
            )
        return [GeneratedQuestion(prompt=p, rubric_hint=h) for p, h in base[:count]]

    def evaluate_interview_answer(self, role: str, question: str, answer: str) -> InterviewFeedback:
        words = len(answer.split())
        has_example = any(w in answer.lower() for w in ["for example", "i built", "we used", "in my project", "for instance"])
        has_metric = bool(re.search(r"\d+", answer))
        correctness = 3.0
        completeness = min(5.0, max(1.0, words / 25))
        reasoning = 3.5 if has_example else 2.5
        clarity = 3.5 if words >= 15 else 2.0
        examples = 4.0 if has_example else 2.0
        scores = {
            "technical_correctness": round(correctness, 1),
            "completeness": round(completeness, 1),
            "reasoning": round(reasoning, 1),
            "clarity": round(clarity, 1),
            "use_of_examples": round(examples, 1),
        }
        tips = []
        if not has_example:
            tips.append("Add a concrete example (what you built, tools used, outcome).")
        if not has_metric:
            tips.append("Quantify the impact where possible (numbers, percentages, time saved).")
        if words < 25:
            tips.append("Expand your answer with more detail and structure.")
        feedback = (
            "This simulated evaluation estimates response quality using simple, "
            "transparent heuristics. It is a practice aid, not a hiring judgement. "
            + ("Suggestions: " + " ".join(tips) if tips else "Good structure; keep adding measurable impact.")
        )
        return InterviewFeedback(scores=scores, feedback=feedback, used_mock=True)
