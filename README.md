# SkillBridge AI — Career Intelligence & Skill Gap Analysis Platform

A full-stack web application that analyses a student's resume, matches it against job descriptions, finds skill gaps, builds a learning roadmap, runs rubric-based mock interviews, helps improve the resume, tracks applications and reports career readiness. Built as a BCA (AI/ML) final-year project and portfolio piece.

**It works without any paid API.** NLP/ML runs locally (TF-IDF, LSA, optional Sentence-Transformers, rule-based parsing, taxonomy extraction). An LLM endpoint is optional.

> **Integrity statement.** Every number in the UI is computed from stored data. Seeded jobs are *fictional samples*. Match scores are **not** hiring probabilities and interview scores are **not** a validated assessment. See [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Modules
| # | Module | What it does |
|---|--------|--------------|
| 1 | Auth & profile | Register/login, Argon2id hashes, 15-min JWT + rotating refresh tokens, password reset, profile + private picture |
| 2 | Dashboard | Real counts, top matches, next roadmap tasks, upcoming interviews, readiness |
| 3 | Resume analyzer | PDF/DOCX → text → sections, contact, education, experience, projects, certifications, skills with confidence/level, completeness score |
| 4 | Job matching | Hybrid TF-IDF + semantic + required/optional skill coverage, explainable components, adjustable weights, save jobs |
| 5 | Skill gap | Possessed / improve / missing per skill, prioritised, manual self-assessment |
| 6 | Learning roadmap | Prerequisite-ordered stages and weekly plan, curated resources, task completion credits skills |
| 7 | Mock interview | 64 seeded questions, per-answer rubric feedback, final report |
| 8 | Resume improver | Reviewable suggestions, placeholders for facts only you know, editable draft, PDF export |
| 9 | Application tracker | Kanban (drag & drop) / list, stats, status history, interview dates |
| 10 | Career readiness | Weighted score, component breakdown, strengths, next steps, daily trend |
| 11 | Admin panel | Analytics, users, jobs (with skill requirements), skills, resources, questions, reported content |

## Tech stack
React 18 · Vite 6 · Tailwind 4 · React Router 6 · Axios · Recharts · Lucide — FastAPI · SQLAlchemy 2 · Pydantic 2 · Alembic · PostgreSQL · slowapi — scikit-learn · PyMuPDF · python-docx · reportlab · optional spaCy & sentence-transformers — pytest · Vitest + Testing Library — Docker / Compose.

## Folder structure
```
.
├── backend/
│   ├── app/
│   │   ├── api/routes/        # auth, profile, resumes, jobs, skills, learning (roadmaps, interviews, applications, improve), admin
│   │   ├── core/              # config, security (Argon2/JWT), errors, deps, rate limit
│   │   ├── database/          # engine/session
│   │   ├── ml/                # skill_extractor, resume_parser, job_matcher, recommendation, interview_evaluator
│   │   ├── models/            # SQLAlchemy models (26 tables)
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── seed/              # skills, jobs, questions, resources + runner
│   │   ├── services/          # business logic
│   │   └── scripts/           # seed.py, verify_resources.py
│   ├── migrations/            # Alembic
│   ├── tests/                 # pytest (63 tests, real PostgreSQL)
│   └── Dockerfile
├── frontend/
│   ├── src/{components,context,hooks,layouts,pages,services,styles,utils}
│   ├── tests/                 # Vitest (16 tests)
│   ├── Dockerfile · nginx.conf · vercel.json
├── docs/                      # ARCHITECTURE, METHODOLOGY, REPORT_OUTLINE, REQUIREMENTS_CHECKLIST, openapi.json
├── docker-compose.yml · render.yaml · .env.example
```

## Quick start (local, no Docker)
Prerequisites: Python 3.12, Node 20, PostgreSQL 14+.

On Windows, run `start.bat`. On macOS/Linux, run `chmod +x start.sh && ./start.sh`.
The launchers create the Python virtual environment and local `.env` files if missing,
install/check dependencies, apply database migrations, seed demo data, and start the API
and frontend. Start PostgreSQL first and create the database configured by `DATABASE_URL`
(the default is the `skillbridge` database); edit `.env` if your local database credentials differ.

```bash
# 1. database
createdb skillbridge   # or: psql -c "CREATE USER skillbridge PASSWORD 'skillbridge' CREATEDB" && createdb -O skillbridge skillbridge
```
```bash
# 2. configuration (edit SECRET_KEY etc.)
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(64))"   # paste into SECRET_KEY
```
```bash
# 3. backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# optional: pip install -r requirements-ml.txt   (Sentence-Transformers; ~1 GB with PyTorch)
alembic upgrade head
python -m app.scripts.seed
uvicorn app.main:app --reload --port 8000        # API docs: http://localhost:8000/docs
```
```bash
# 4. frontend (new terminal)
cd frontend
cp .env.example .env     # VITE_API_URL=http://localhost:8000
npm install
npm run dev              # http://localhost:5173
```

## Docker
```bash
cp .env.example .env     # set SECRET_KEY (compose refuses to start without it)
docker compose up --build
# frontend http://localhost:5173 · API http://localhost:8000/docs
```
The backend container runs `alembic upgrade head` and the idempotent seed on start. Add `--build-arg WITH_SBERT=1` to the backend build to include Sentence-Transformers.

## Environment variables
See [.env.example](.env.example) (every variable is commented). Key ones: `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `ACCESS_TOKEN_MINUTES`, `MAX_UPLOAD_MB`, `SEMANTIC_BACKEND` (`auto|sbert|lsa`), `MATCH_WEIGHT_*`, `SMTP_*` (password-reset email; with `EXPOSE_RESET_TOKEN=true` the API also returns the token in the response, development only — never in production), `SEED_*` (initial accounts), `LLM_*` (optional), `VITE_API_URL` (frontend, build-time).

## Demo accounts (created by the seed — change them in production)
| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@skillbridge.ai` | `Admin@12345` |
| Student | `student@skillbridge.ai` | `Student@12345` |

The demo student starts empty: upload a resume to see matching, gaps and roadmaps. Set `SEED_ADMIN_PASSWORD` (and the others) before any public deployment.

## Tests — results from this build
```bash
cd backend && pytest -q          # 63 passed
cd frontend && npm test          # 16 passed
cd frontend && npm run build     # production build succeeds
```
* **Backend (63):** auth/refresh/reset/rate limits, resume upload & parsing (DOCX and PDF), ownership isolation, matching, gap, roadmap, interviews, applications, analytics, improver/PDF, and ML unit tests. They run against a real PostgreSQL database created through the Alembic migration.
* **Frontend (16):** UI primitives, formatting helpers, API error mapping, route guards, login validation and error display.
* **Manual end-to-end (Playwright + Chromium against the real backend):** register → dashboard → upload DOCX → resume analysis → job list with match scores → skill gap → roadmap → interviews → improver → add application → readiness → admin login and all admin pages. Screenshots were reviewed by eye; this was a manual run, not a committed automated suite.

## Deployment
**Backend on Render:** push the repo, create a *Blueprint* from `render.yaml` (Docker web service + managed Postgres). Set `CORS_ORIGINS` to your frontend URL and a strong `SEED_ADMIN_PASSWORD`. `postgres://` URLs from Render are normalised automatically. Use `SEMANTIC_BACKEND=lsa` on small free instances.

**Frontend on Vercel:** import the repo, set *Root Directory* to `frontend`, add `VITE_API_URL=https://<your-render-service>.onrender.com`. `vercel.json` provides the SPA rewrite.

Production checklist: strong `SECRET_KEY`, `ENVIRONMENT=production`, HTTPS only, restrict `CORS_ORIGINS`, persistent volume or object storage for `uploads/`, SMTP configured, change demo passwords.

## Security measures
Argon2id passwords · short-lived JWT + rotating hashed refresh tokens · single-use hashed reset tokens · rate limiting on auth routes · upload validation (extension, size, magic bytes) and random server-side filenames · private owner-only file serving · ORM parameterised queries · Pydantic validation · consistent error envelope that never leaks stack traces · CORS allow-list · security headers · role-based admin routes.

## Known limitations
* **Sentence-Transformers path is unverified here.** The build sandbox could not download model weights, so tests exercise the LSA fallback. The SBERT code path exists and is selected automatically when `sentence-transformers` is installed and the model can be loaded; please test it on a networked machine.
* **Docker images were not built or run here** (no Docker daemon in the build environment); `docker compose config` validates. Treat the Docker/Render files as untested until you run them once.
* **Learning-resource links are not verified yet.** All 90 URLs are curated official documentation pages, but the sandbox had no internet access to check them. Run `python -m app.scripts.verify_resources` on a networked machine; the roadmap UI shows a "verified" badge only after that.
* No OCR: scanned/image-only PDFs are rejected with a clear message.
* Skill taxonomy is 83 skills; skill levels are heuristic estimates; parsing of unusual layouts can be imperfect.
* Seeded jobs are fictional samples, not live vacancies. Interview scoring is keyword/rubric based.
* Frontend E2E was run manually, not as a committed Playwright suite. The JS bundle is a single ~860 kB chunk (no route-level code splitting yet).
* Email delivery is untested against a real SMTP server.

## Documentation
* [Architecture, ER & data-flow diagrams](docs/ARCHITECTURE.md)
* [Scoring methodology](docs/METHODOLOGY.md)
* [Final-year report outline](docs/REPORT_OUTLINE.md)
* [Requirements checklist](docs/REQUIREMENTS_CHECKLIST.md)
* [OpenAPI schema](docs/openapi.json) (78 operations; interactive at `/docs`)
