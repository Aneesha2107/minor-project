# SkillTwin AI — Implementation Status

_Last updated: 2026-10-13_

This document records what is implemented, how it is verified, what is intentionally
mock/demo in development, and what remains before a production launch. It is written to be
honest about scope: nothing here claims more than it does.

---

## 1. What this project is

SkillTwin AI is a full-stack, evidence-based AI career intelligence platform. Its core idea:
**never let an AI assign arbitrary skill or job-match scores**. Instead:

- Skills carry **evidence states**: `CLAIMED`, `RESUME_SUPPORTED`, `ASSESSMENT_VERIFIED`,
  `NEEDS_REASSESSMENT`, `INSUFFICIENT_EVIDENCE`.
- Scores (match %, evidence completeness, recommendation priority) are computed by
  **deterministic, versioned** engines — anyone can reproduce them from the data.
- Vacancies are only fetched from **configured job sources** (Adzuna), with clearly-labelled
  **demonstration listings** in development so the product is explorable without credentials.

## 2. Backend (FastAPI)

### Implemented

| Area | Notes |
| --- | --- |
| Auth | Register / login / logout / me. bcrypt password hashing, JWT in an httpOnly cookie (`skilltwin_session`), samesite=lax, `COOKIE_SECURE` from env. |
| User + profile | `GET/PATCH /api/v1/users/me`, `GET/PATCH /api/v1/profile`, password change, account deletion (cascade). Profile completeness recomputed on save. |
| Resumes | Upload PDF/DOCX/TXT (`max 5 MB`), validation, extraction (PyMuPDF / python-docx), AI refinement, storage with source excerpt per claim, manual correction endpoint, recompute, delete. |
| Skill catalogue | Canonical skill table + categories with slugs. |
| Skill Twin | Claimed skills (`POST /skills/claim`), manual evidence, deterministic status derivation, evidence completeness, per-skill assessment history. |
| Jobs | Search with filters (q, company, city, state, country, work mode, employment type, internship, entry level, degree, skills, salary, status, source), pagination, sort (relevance/posted/freshness). Sources endpoint. Demo sync endpoint (dev only, `403` in production). |
| Matching | Deterministic `compute_match` (weights below), persisted `JobMatch` rows, eligibility classification, component breakdown, uncertainty notes. Versioned `SCORING_MODEL_VERSION`. |
| Assessments | Seeded SQL challenges (BEGINNER/INTERMEDIATE/ADVANCED); per-attempt isolated, **read-only** in-memory SQLite sandbox (`sqlite3.set_authorizer`, SELECT/WITH only, statement timeout, row cap); deterministic grading against hidden test cases; auto skill recompute + match recalculation on pass. |
| Recommendations | Derived from target-vacancy skill gaps, prioritised, status transitions (suggested → planned → in-progress → completed/dismissed). |
| Applications | Saved jobs + application tracker with status transitions. |
| Mock interviews | Question generation (mock AI), answer submission, rubric-based scoring, overall score. |
| Dashboard | Aggregated view derived entirely from the DB. |
| Admin | Job-source status, manual sync trigger, sync logs, audit events. |
| Scheduler | In-process APScheduler refresher (`ENABLE_SCHEDULER`), guarded against multi-worker use. |
| Audit | `audit_events` table appended for register/login/password/delete/resume/upload edits/syncs. |

### Matching model (currently in force)

Weights for overall score (sum = 1.00), version `1.0`:

| Component | Weight |
| --- | --- |
| Required skills | 0.40 |
| Assessment evidence | 0.25 |
| Projects / experience | 0.15 |
| Education | 0.10 |
| Preferred skills | 0.10 |

Eligibility is separate from the score and is one of `APPEARS_ELIGIBLE`, `POSSIBLE_MISMATCH`,
`INELIGIBLE_BASED_ON_STATED_REQUIREMENTS`, `ELIGIBILITY_UNKNOWN`. Unknowns are reported, not guessed.

### API routes (all under `/api/v1`)

Auth, users, profile, resumes, skills/skill-twin, jobs, matches, assessments, attempts,
recommendations, applications, saved-jobs, mock-interviews, dashboard, admin, config.

### Test status

`backend/tests/` — isolated temp-SQLite database, mock providers:

- `test_auth.py` — register/login/me/logout, duplicate email, bad passwords.
- `test_services.py` — skill twin derivation, resume-ish pipeline, matching math, assessment pass/fail.
- `test_workflow.py` — full journey: register → onboarding profile → skill claim →
  assessment pass (upgrades skill) → match job → application.

**21 tests passing** (run: `.venv\Scripts\python -m pytest`).

## 3. Frontend (Next.js 15, App Router, TypeScript, Tailwind)

### Implemented pages

| Route | Page |
| --- | --- |
| `/` | Marketing/landing page |
| `/login`, `/register` | Auth |
| `/onboarding` | 4-step wizard (profile → targets → optional resume → done) |
| `/dashboard` | Stats, next best action, recommended vacancies, skill evidence, gaps, recent jobs, demo-listing loader |
| `/skill-twin` | Skill list, evidence states + completeness, add-skill claim, verify CTA |
| `/jobs` | Search + filters + pagination + source badges + demo loader |
| `/jobs/[id]` | Detail, apply/save/track, live match breakdown (ring, eligibility, components, skill alignment, uncertainty) |
| `/assessments` | Catalog + attempt history |
| `/assessments/[id]` | Sandbox runner: task, schema, hints, SQL editor, pass/fail + per-test results |
| `/roadmap` | Prioritised recommendations with status control |
| `/applications` | Application tracker + saved jobs |
| `/interviews` | Mock interview creation + Q&A with rubric feedback |
| `/profile` | Personal details, resume management, security (password, delete account) |
| `/admin` | Sources, syncs, audit events (auth-guarded; backend also enforces role) |

CSR data layer: typed `lib/api.ts` (credentials-carrying fetch), `useApi` hook, `useAuth`
context with onboarding redirects, and full `@/` path mapping.

**Build status:** `npm run typecheck` and `npm run build` both pass (Next 15.5.x, patched).

## 4. Verification commands

```bash
# Backend
cd backend
.venv\Scripts\python -m pytest            # 21 tests

# Frontend
cd frontend
npm run typecheck
npm run build
```

## 5. Honest scope / what is demo in development

- **AI provider**: default `mock` is deterministic and offline. Switching to
  `openai_compatible` swaps in a real LLM for *unstructured text refinement* only
  (resume notes, interview feedback) — never for scores. Untrusted text is wrapped in
  delimiters and fenced before prompting.
- **Job data**: default `mock` returns 6 clearly-labelled *demonstration* listings
  (`is_demo=true`, attribution shown). Adzuna is implemented with the documented
  `/bootstrap` search contract; enabling it requires `ADZUNA_APP_ID` + `ADZUNA_APP_KEY`.
- **Assessments**: hidden schema/result checks live in the seed; the sandbox is an
  in-memory SQLite DB created per attempt with a read-only authorizer. It executes student
  SQL in the *same process* under a timeout — adequate for a single-user course/demo, but a
  production deployment should move sandboxing to an isolated worker/database.
- **Deployment**: `docker-compose.yml` + Dockerfiles are provided but **not yet built** on
  this machine (no Docker available). PostgreSQL path is implemented and Alembic migrations
  are generated, but live Postgres was not exercised end-to-end here; `DATABASE_URL` SQLite
  fallback is the actively tested path.
- **Concurrency**: the in-process scheduler (`ENABLE_SCHEDULER=true`) is meant for a single
  API worker. Run one worker or an external scheduler in production.

## 6. Recommended next steps

1. Exercise the Docker Compose stack on a machine with Docker; confirm migrations and CORS
   with PostgreSQL.
2. Add hidden assessment metadata management (admin CRUD for questions/thresholds) instead
   of seed-only datasets.
3. Isolate the SQL sandbox into a subprocess or sidecar DB service for production.
4. Add rate limiting on login and upload endpoints.
5. Wire an e2e test against a live PostgreSQL database (CI).
6. Consider per-user export (GDPR-style) and password-reset flow (email provider).

## 7. Standards honored in the code

- Passwords hashed (bcrypt); no secrets in commits; `.env` files are git-ignored.
- Current user always scoped; ownership checked per row; admin endpoints call
  `require_admin`; account deletion cascades.
- Every visible score/status can be traced to data and to its versioned scoring model.
- All evidence carries a `source_type`, `source_ref` and `confidence`; listings carry
  `source_key`, `source_name`, `verification_status` and freshness timestamps.