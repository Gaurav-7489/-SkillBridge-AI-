from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AdminActivity, ExtractedSkill, InterviewQuestion, Job, JobApplication, LearningResource, MockInterview,
    ReportedContent, Resume, Skill, User,
)


def dashboard(db: Session) -> dict:
    cnt = lambda m, *w: db.scalar(select(func.count()).select_from(m).where(*w)) or 0  # noqa: E731
    recent = db.scalars(select(AdminActivity).order_by(AdminActivity.created_at.desc()).limit(8)).all()
    return {
        "totals": {
            "students": cnt(User, User.role == "student"), "active_students": cnt(User, User.role == "student", User.is_active.is_(True)),
            "admins": cnt(User, User.role == "admin"), "jobs": cnt(Job), "active_jobs": cnt(Job, Job.is_active.is_(True)),
            "skills": cnt(Skill), "resources": cnt(LearningResource), "questions": cnt(InterviewQuestion),
            "resumes": cnt(Resume), "interviews_completed": cnt(MockInterview, MockInterview.status == "completed"),
            "applications": cnt(JobApplication), "open_reports": cnt(ReportedContent, ReportedContent.status == "open"),
        },
        "recent_activity": [{"id": a.id, "action": a.action, "target_type": a.target_type, "target_id": a.target_id, "detail": a.detail, "at": a.created_at} for a in recent],
    }


def analytics(db: Session) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=29)
    signups = dict(db.execute(select(func.date(User.created_at), func.count()).where(User.created_at >= since, User.role == "student").group_by(func.date(User.created_at))).all())
    days = [(since + timedelta(days=i)).date() for i in range(30)]
    top_skills = db.execute(select(Skill.name, func.count(ExtractedSkill.id).label("n")).join(ExtractedSkill, ExtractedSkill.skill_id == Skill.id).group_by(Skill.name).order_by(func.count(ExtractedSkill.id).desc()).limit(10)).all()
    apps = dict(db.execute(select(JobApplication.status, func.count()).group_by(JobApplication.status)).all())
    from app.models import InterviewResult
    avg_iv = db.scalar(select(func.avg(InterviewResult.overall_score)))
    avg_resume = db.scalar(select(func.avg(Resume.completeness)))
    roles = db.execute(select(Job.role_family, func.count()).where(Job.is_active.is_(True)).group_by(Job.role_family).order_by(func.count().desc())).all()
    return {
        "signups_last_30_days": [{"day": d.isoformat(), "count": signups.get(d, signups.get(d.isoformat(), 0))} for d in days],
        "top_detected_skills": [{"name": n, "count": c} for n, c in top_skills],
        "applications_by_status": apps,
        "avg_interview_score": round(avg_iv, 1) if avg_iv is not None else None,
        "avg_resume_completeness": round(avg_resume, 1) if avg_resume is not None else None,
        "jobs_by_role": [{"role": r, "count": c} for r, c in roles],
    }
