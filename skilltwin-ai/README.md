# SkillTwin AI

An **evidence-based AI career intelligence platform**. SkillTwin AI measures what you can
*demonstrably* do — not what a keyword search or an LLM claims you can do.

- **Skill Twin**: every skill is classified into evidence states (claimed, resume-supported,
  assessment-verified, needs re-assessment, insufficient evidence). A deterministic engine
  computes evidence completeness. Future claims are tracked over time.
- **Live hiring intelligence**: vacancies are ingested only from job sources that are actually
  configured (Adzuna) — plus clearly-labelled *demonstration* listings in development mode.
  Nothing is fabricated.
- **Transparent matching**: a deterministic scoring model (`SCORING_MODEL_VERSION`) weighs
  required skills, assessment evidence, projects/experience, education and preferred skills.
  Every component and its weight is surfaced to the user.
- **Practical verification**: SQL assessments run in a safe, read-only sandbox and are graded
  against test cases. Passing upgrades a skill to `ASSESSMENT_VERIFIED`.
- **Career roadmap**: recommendations are derived from the skills that actually appear in your
  target vacancies and where your evidence is weakest.
- **Application tracker** and **rubric-based mock interviews**.

## Repository layout

```
backend/   FastAPI + SQLAlchemy + Alembic (PostgreSQL; SQLite dev fallback)
frontend/  Next.js 15 (App Router) + TypeScript + Tailwind
docs/      Implementation notes and status
```

## Quick start (no Docker)

On Windows you can start the backend and frontend together with the dev launcher
(it waits for both to be ready, streams their logs, and stops both on `Ctrl+C`):

```powershell
# from the repository root, after the one-time setup below
.\scripts\dev.ps1

# if PowerShell blocks the script:
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1

# run on non-default ports
.\scripts\dev.ps1 -BackendPort 8100 -FrontendPort 3100
```

It requires `backend\.venv` and `frontend\node_modules` to already exist.
The instructions below describe the manual setup the launcher assumes.

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
# or: source .venv/bin/activate    # macOS/Linux
pip install -r requirements.txt
copy .env.example .env            # optional overrides
alembic upgrade head
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

The backend runs on `http://localhost:8000` with:
- API docs: `http://localhost:8000/docs`
- Health: `http://localhost:8000/healthz`
- Public config: `http://localhost:8000/api/v1/config`

With the default empty configuration it uses **SQLite**, the **deterministic mock AI provider**
and **mock (demonstration) job listings** — so the whole product can be explored with zero
external services.

Run the test suite:

```bash
.venv\Scripts\python -m pytest
```

### Frontend

```bash
cd frontend
npm install
copy .env.example .env            # optional
npm run dev
```

Open `http://localhost:3000`.

### Postgres (optional)

The backend is built for PostgreSQL. Point `DATABASE_URL` at a Postgres server
(`postgresql+psycopg://user:password@host:5432/skilltwin`) and run `alembic upgrade head`.
No code changes are required.

## Docker Compose (PostgreSQL, full stack)

```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000` (docs at `/docs`)

## Environment quick reference

| Variable | Purpose | Default (dev) |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./skilltwin.db` |
| `SECRET_KEY` | JWT signing secret | dev-only value |
| `AI_PROVIDER` | `mock` \| `openai_compatible` | `mock` |
| `AI_API_KEY` / `AI_MODEL` / `AI_BASE_URL` | OpenAI-compatible provider | empty / `gpt-4o-mini` |
| `JOB_PROVIDER` | `mock` \| `adzuna` (comma-separated) | `mock` |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` | Adzuna API credentials | empty |
| `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD` | Optional first admin account | empty |
| `NEXT_PUBLIC_API_BASE_URL` (frontend) | Backend REST base URL | `http://localhost:8000` |

Full list: `backend/.env.example`.

### Demo mode details

- `POST /api/v1/jobs/sync-demo` loads clearly-labelled **demonstration** listings
  (`is_demo=true`). It returns `403` in `production`.
- Every listing carries its source key, name, attribution and verification state.
- The mock AI provider is deterministic and offline; tasks still emit a structured,
  unchanged extraction so the whole pipeline is testable.

## Design principles

1. **An AI never assigns skill or match scores.** Scoring is deterministic and versioned.
2. **Claims are separated from evidence.** `CLAIMED` is the weakest state; only graded
   assessments can upgrade a skill to `ASSESSMENT_VERIFIED`.
3. **Unsure is honest.** Unknown eligibility, unverified listings and insufficient evidence
   are surfaced explicitly as `ELIGIBILITY_UNKNOWN`, `OPEN_UNVERIFIED` and `INSUFFICIENT_EVIDENCE`.
4. **Sources are attributed.** Adzuna data includes its description hash, source URL and
   verification state; you can always see where a vacancy came from.

## Testing

- Backend: `pytest` (auth, services, full E2E workflow: register → profile → resume →
  assessment → match → application).
- Frontend: `npm run typecheck` and `npm run build`.

See `docs/IMPLEMENTATION_STATUS.md` for the current build status and remaining work.