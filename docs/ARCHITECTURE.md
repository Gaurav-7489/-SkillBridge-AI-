# Architecture, ER and data-flow diagrams

All diagrams are [Mermaid](https://mermaid.js.org/) (rendered natively by GitHub).

## System architecture

```mermaid
flowchart LR
  subgraph Client["Browser (React + Vite + Tailwind)"]
    UI[Pages & components] --> AX[Axios client<br/>token refresh interceptor]
  end
  AX -- "HTTPS /api (JWT bearer)" --> API
  subgraph Server["FastAPI backend"]
    API[Routers<br/>auth · profile · resumes · jobs · skills<br/>roadmaps · interviews · applications · improve · admin]
    API --> SVC[Service layer<br/>business rules, ownership checks]
    SVC --> ML
    subgraph ML["app/ml (no paid APIs)"]
      EX[Text extraction<br/>PyMuPDF · python-docx]
      PA[Resume parser & analysis]
      SK[Taxonomy skill extractor]
      MT[Hybrid job matcher<br/>TF-IDF + SBERT/LSA + skill coverage]
      RM[Roadmap generator]
      IV[Rubric interview evaluator]
    end
    SVC --> ORM[SQLAlchemy 2 models]
  end
  ORM --> PG[(PostgreSQL)]
  SVC --> FS[(Private upload storage<br/>owner-only file serving)]
```

Layering rule: routers validate input and call services; services own transactions and authorisation; `app/ml` is pure Python with no database access so it can be unit-tested in isolation.

## Entity-relationship diagram (26 tables)

```mermaid
erDiagram
  users ||--o| student_profiles : has
  users ||--o{ refresh_tokens : owns
  users ||--o{ password_reset_tokens : requests
  users ||--o{ resumes : uploads
  users ||--o{ user_skills : has
  users ||--o{ job_matches : receives
  users ||--o{ saved_jobs : saves
  users ||--o{ skill_gap_reports : has
  users ||--o{ learning_roadmaps : has
  users ||--o{ mock_interviews : takes
  users ||--o{ job_applications : tracks
  users ||--o{ notifications : gets
  users ||--o{ readiness_snapshots : has
  users ||--o{ admin_activities : "admin actions"
  users ||--o{ reported_content : reports
  resumes ||--o{ extracted_skills : yields
  skills ||--o{ extracted_skills : "detected as"
  skills ||--o{ user_skills : "claimed as"
  skills ||--o{ job_skills : "required by"
  skills ||--o{ learning_resources : "taught by"
  skills ||--o{ roadmap_tasks : "learned in"
  skills ||--o{ interview_questions : "tests"
  jobs ||--o{ job_skills : requires
  jobs ||--o{ job_matches : "scored in"
  jobs ||--o{ saved_jobs : "saved as"
  jobs ||--o{ skill_gap_reports : "target of"
  learning_roadmaps ||--o{ roadmap_tasks : contains
  mock_interviews ||--o{ interview_answers : records
  interview_questions ||--o{ interview_answers : "answered in"
  mock_interviews ||--o| interview_results : summarised_by
  job_applications ||--o{ application_events : "status history"
```

Tables: `users, student_profiles, refresh_tokens, password_reset_tokens, skills, user_skills, learning_resources, resumes, extracted_skills, jobs, job_skills, job_matches, saved_jobs, skill_gap_reports, learning_roadmaps, roadmap_tasks, interview_questions, mock_interviews, interview_answers, interview_results, job_applications, application_events, notifications, admin_activities, reported_content, readiness_snapshots`. The 21 entities named in the project brief are all present; `application_events`, `admin_activities`, `reported_content`, `password_reset_tokens` and `refresh_tokens` are supporting tables. The schema is created by the Alembic migration in `backend/migrations/versions/`.

## Data flow — resume to recommendations

```mermaid
flowchart TD
  A[Upload PDF/DOCX] --> B{Validate: size, magic bytes, extension}
  B -- invalid --> X[422 error envelope]
  B --> C[Extract text<br/>PyMuPDF / python-docx]
  C -- "no text (scanned)" --> X2[Clear error: OCR not supported]
  C --> D[Parse sections, contact, education,<br/>experience months, projects, certifications]
  D --> E[Taxonomy skill extraction<br/>confidence + estimated level + evidence]
  E --> F[(resumes, extracted_skills)]
  F --> G[Sync detected skills to user_skills<br/>manual / roadmap-earned skills preserved]
  G --> H[Hybrid job matching]
  G --> I[Skill-gap report vs target job or role]
  I --> J[Roadmap: prerequisites → stages → weekly plan<br/>curated resources only]
  J --> K[Task completion credits skills<br/>source = roadmap]
  K --> I
  F --> L[Completeness score + recommendations]
  L --> M[Improver: reviewed edits → draft → PDF]
  F & J & N[Mock interviews] --> O[Career readiness snapshot]
```

## Data flow — mock interview

```mermaid
sequenceDiagram
  participant S as Student
  participant API as FastAPI
  participant EV as Rubric evaluator
  participant DB as PostgreSQL
  S->>API: POST /interviews/start (role, category, difficulty)
  API->>DB: pick questions, create mock_interview
  loop each question
    S->>API: POST /interviews/{id}/answers
    API->>EV: answer + key points + reference
    EV-->>API: 5 criteria scores, matched/missed points, feedback
    API->>DB: store interview_answer
  end
  S->>API: POST /interviews/{id}/evaluate
  API->>DB: interview_result (overall, strengths, weaknesses)
```
