# Requirements checklist

| Requirement | Status | Where |
|---|---|---|
| Auth/profile: register, login, JWT, refresh, reset, profile, picture | Done | backend/app/api/routes/auth.py, profile.py; tests/test_auth.py |
| Dashboard with real data | Done | services/dashboard.py; frontend Dashboard.jsx |
| Resume analyzer (PDF/DOCX), skills, completeness, preview | Done | ml/resume_parser, ml/skill_extractor; test_resume.py |
| Hybrid job matching, explainable, adjustable weights, save jobs | Done (SBERT unverified here; LSA tested) | ml/job_matcher; test_jobs_matching.py |
| Skill gap analysis + self-assessment | Done | services/skills.py; test_gap_roadmap.py |
| Learning roadmap with curated resources and progress | Done (links unverified until script run) | ml/recommendation/roadmap.py |
| Mock interview with rubric feedback and report | Done | ml/interview_evaluator; test_interview.py |
| Resume improver with PDF export, no fabrication | Done | ml/resume_parser/improver.py; test_improve.py |
| Application tracker: Kanban/list/stats/history | Done | services/applications.py; Applications.jsx |
| Career readiness analytics with history | Done | services/analytics.py; Analytics.jsx |
| Admin panel: analytics, users, jobs, skills, resources, questions, reports | Done | routes/admin.py; AdminPages.jsx |
| 21 required DB entities + Alembic migration | Done (26 tables) | backend/migrations |
| Security: hashing, rate limit, upload validation, owner-only files | Done | core/, services/resumes.py |
| Landing page with real stats, no fake testimonials/payments | Done | Landing.jsx, /api/public/stats |
| Backend tests | 63 passing | backend/tests |
| Frontend tests | 16 passing | frontend/tests |
| Docker + Compose | Written; config validated; not built here | docker-compose.yml, Dockerfiles |
| Vercel/Render deployment files | Written; not deployed | vercel.json, render.yaml |
| README, architecture/ER/data-flow docs, report outline | Done | README.md, docs/ |
| Resource link verification | Script written; could not be run (no internet in sandbox) | scripts: app/scripts/verify_resources.py |
| Postman collection | Not provided — OpenAPI schema and /docs instead | docs/openapi.json |
