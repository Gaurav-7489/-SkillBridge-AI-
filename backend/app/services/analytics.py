"""Career Readiness Score (separate from job-match scores).

readiness = 0.30*skill_coverage + 0.20*learning_progress + 0.20*interview_performance
          + 0.15*project_completion + 0.15*resume_completeness      (each 0-100)

* skill_coverage       weighted coverage of the target role's skill requirements (profile.target_role);
                       falls back to the average best-3 required-skill coverage across jobs
* learning_progress    % of tasks completed in the active roadmap
* interview_performance mean overall score of the latest 3 completed mock interviews
* project_completion   (projects on the resume + completed roadmap mini-projects) / 3, capped at 100
* resume_completeness  completeness score of the latest resume
Components without any data score 0 and are flagged ``has_data=false`` (they are not hidden).
"""
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Job, JobSkill, LearningRoadmap, MockInterview, ReadinessSnapshot, StudentProfile
from app.services import resumes as resumes_svc
from app.services import skills as skills_svc

WEIGHTS = {"skill_coverage": 0.30, "learning_progress": 0.20, "interview_performance": 0.20, "project_completion": 0.15, "resume_completeness": 0.15}
LABELS = {
    "skill_coverage": "Relevant skill coverage", "learning_progress": "Learning progress", "interview_performance": "Mock interview performance",
    "project_completion": "Project completion", "resume_completeness": "Resume completeness",
}
NEXT_STEPS = {
    "skill_coverage": "Close your highest-priority skill gaps - open Skill Gap and generate a roadmap.",
    "learning_progress": "Work through your learning roadmap this week - tick off completed tasks.",
    "interview_performance": "Practise a mock interview for your target role and review the feedback.",
    "project_completion": "Build and document a project (add it to your resume and GitHub).",
    "resume_completeness": "Upload or improve your resume - add missing sections such as projects, summary and links.",
}


def compute(db: Session, user_id: int) -> dict:
    from app.services import roadmaps as rm_svc

    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
    resume = resumes_svc.latest_resume(db, user_id)
    levels = skills_svc.user_levels(db, user_id)

    # ---- skill coverage
    cov, basis, has = 0.0, "No target role set", False
    if levels:
        if profile and profile.target_role:
            reqs, n = skills_svc.role_requirements(db, profile.target_role)
            if reqs:
                g = skills_svc.compute_gap(levels, reqs)
                cov, basis, has = g["summary"]["overall_coverage"] or 0.0, f"Target role: {profile.target_role} ({n} listings)", True
        if not has:
            jobs = db.scalars(select(Job).options(joinedload(Job.skills).joinedload(JobSkill.skill)).where(Job.is_active.is_(True))).unique().all()
            covs = sorted((skills_svc.compute_gap(levels, skills_svc.job_requirements(j))["summary"]["required_coverage"] or 0 for j in jobs), reverse=True)[:3]
            if covs:
                cov, basis, has = sum(covs) / len(covs), "Average of your 3 best-fitting jobs (set a target role for a precise score)", True

    # ---- learning
    rm = db.scalar(select(LearningRoadmap).options(joinedload(LearningRoadmap.tasks)).where(LearningRoadmap.user_id == user_id, LearningRoadmap.status == "active").order_by(LearningRoadmap.created_at.desc()))
    prog = rm_svc.progress(rm) if rm else None
    learning = prog["percent"] if prog else 0.0
    proj_tasks_done = sum(1 for t in rm.tasks if t.task_type == "project" and t.is_completed) if rm else 0

    # ---- interviews
    ivs = db.scalars(select(MockInterview).options(joinedload(MockInterview.result)).where(MockInterview.user_id == user_id, MockInterview.status == "completed").order_by(MockInterview.completed_at.desc()).limit(3)).unique().all()
    scores = [i.result.overall_score for i in ivs if i.result]
    interview = sum(scores) / len(scores) if scores else 0.0

    # ---- projects & resume
    n_projects = len((resume.parsed or {}).get("projects", [])) if resume else 0
    project = min(100.0, (n_projects + proj_tasks_done) / 3 * 100)
    resume_c = float(resume.completeness or 0) if resume else 0.0

    comps = {
        "skill_coverage": {"score": round(cov, 1), "has_data": has, "detail": basis},
        "learning_progress": {"score": round(learning, 1), "has_data": bool(rm), "detail": f"{prog['completed_tasks']}/{prog['total_tasks']} roadmap tasks done" if prog else "No active roadmap"},
        "interview_performance": {"score": round(interview, 1), "has_data": bool(scores), "detail": f"Average of last {len(scores)} interview(s)" if scores else "No completed interviews"},
        "project_completion": {"score": round(project, 1), "has_data": bool(resume or proj_tasks_done), "detail": f"{n_projects} resume project(s) + {proj_tasks_done} roadmap mini-project(s)"},
        "resume_completeness": {"score": round(resume_c, 1), "has_data": bool(resume), "detail": "Latest resume" if resume else "No resume uploaded"},
    }
    for k, v in comps.items():
        v.update(label=LABELS[k], weight=WEIGHTS[k])
    overall = round(sum(WEIGHTS[k] * comps[k]["score"] for k in WEIGHTS), 1)
    band = "Career ready" if overall >= 80 else "Progressing well" if overall >= 60 else "Building foundations" if overall >= 35 else "Getting started"
    strengths = [f"{v['label']} ({v['score']:.0f}/100)" for v in comps.values() if v["has_data"] and v["score"] >= 70]
    areas = sorted((k for k, v in comps.items() if v["score"] < 50), key=lambda k: -WEIGHTS[k] * (100 - comps[k]["score"]))
    return {
        "overall": overall, "band": band, "components": comps, "strengths": strengths,
        "areas_for_improvement": [f"{LABELS[k]} ({comps[k]['score']:.0f}/100)" for k in areas],
        "next_steps": [NEXT_STEPS[k] for k in areas[:3]],
        "note": "Career readiness is a progress indicator across several areas. It is separate from job-match scores and is not a prediction of hiring outcomes.",
    }


def snapshot(db: Session, user_id: int) -> dict:
    """Compute readiness and upsert today's snapshot for the progress-over-time chart."""
    data = compute(db, user_id)
    today = datetime.now(timezone.utc).date()
    row = db.scalar(select(ReadinessSnapshot).where(ReadinessSnapshot.user_id == user_id, ReadinessSnapshot.day == today))
    comps = {k: v["score"] for k, v in data["components"].items()}
    if row:
        row.overall, row.components = data["overall"], comps
    else:
        db.add(ReadinessSnapshot(user_id=user_id, day=today, overall=data["overall"], components=comps))
    return data


def history(db: Session, user_id: int, limit: int = 60) -> list[dict]:
    rows = db.scalars(select(ReadinessSnapshot).where(ReadinessSnapshot.user_id == user_id).order_by(ReadinessSnapshot.day.desc()).limit(limit)).all()
    return [{"day": r.day.isoformat(), "overall": r.overall, **r.components} for r in reversed(rows)]
