from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    JobApplication, JobMatch, LearningRoadmap, MockInterview, Resume, User, UserSkill,
)
from app.services import analytics, applications as app_svc, matching, resumes as resumes_svc, roadmaps as rm_svc


def build(db: Session, user: User) -> dict:
    uid = user.id
    resume = resumes_svc.latest_resume(db, uid)
    if resume:  # keep dashboard matches fresh with the user's current skills
        matching.run_match(db, uid, resume.id, limit=25)
    n_skills = db.scalar(select(func.count()).select_from(UserSkill).where(UserSkill.user_id == uid)) or 0
    matches = db.scalars(select(JobMatch).options(joinedload(JobMatch.job)).where(JobMatch.user_id == uid, JobMatch.resume_id == (resume.id if resume else -1)).order_by(JobMatch.score.desc()).limit(25)).all()

    role_scores = defaultdict(list)
    missing: dict[str, dict] = {}
    for m in matches:
        role_scores[m.job.role_family].append(m.score)
        for s in m.details.get("missing_required", []):
            e = missing.setdefault(s["name"], {"name": s["name"], "weight": 0, "jobs": 0})
            e["weight"] += s["importance"]
            e["jobs"] += 1
    recommended_roles = sorted(({"role": r, "avg_score": round(sum(v[:3]) / len(v[:3]), 1)} for r, v in role_scores.items()), key=lambda x: -x["avg_score"])[:4]
    rm = db.scalar(select(LearningRoadmap).options(joinedload(LearningRoadmap.tasks)).where(LearningRoadmap.user_id == uid, LearningRoadmap.status == "active").order_by(LearningRoadmap.created_at.desc()))
    ivs = db.scalars(select(MockInterview).options(joinedload(MockInterview.result)).where(MockInterview.user_id == uid, MockInterview.status == "completed").order_by(MockInterview.completed_at.desc()).limit(5)).unique().all()
    readiness = analytics.snapshot(db, uid)
    db.commit()

    activities = []
    for r in db.scalars(select(Resume).where(Resume.user_id == uid).order_by(Resume.created_at.desc()).limit(5)):
        activities.append({"type": "resume", "text": f"Uploaded resume {r.filename}", "at": r.created_at})
    for iv in ivs:
        activities.append({"type": "interview", "text": f"Completed {iv.job_role} interview ({iv.result.overall_score}/100)", "at": iv.completed_at})
    for a in db.scalars(select(JobApplication).where(JobApplication.user_id == uid).order_by(JobApplication.updated_at.desc()).limit(5)):
        activities.append({"type": "application", "text": f"{a.job_title} at {a.company}: {a.status}", "at": a.updated_at})
    if rm:
        for t in sorted((t for t in rm.tasks if t.completed_at), key=lambda t: t.completed_at, reverse=True)[:3]:
            activities.append({"type": "roadmap", "text": f"Completed: {t.title}", "at": t.completed_at})
    activities.sort(key=lambda a: a["at"], reverse=True)

    return {
        "user": {"id": user.id, "full_name": user.full_name},
        "totals": {"skills": n_skills, "resumes": db.scalar(select(func.count()).select_from(Resume).where(Resume.user_id == uid)) or 0,
                   "applications": db.scalar(select(func.count()).select_from(JobApplication).where(JobApplication.user_id == uid)) or 0,
                   "interviews": len(ivs)},
        "resume": {"id": resume.id, "filename": resume.filename, "completeness": resume.completeness,
                   "strengths": resume.analysis.get("strengths", [])[:3], "weaknesses": resume.analysis.get("weaknesses", [])[:3],
                   "skill_count": len(resume.skills)} if resume else None,
        "recommended_roles": recommended_roles,
        "latest_matches": [{"job_id": m.job_id, "title": m.job.title, "company": m.job.company, "score": m.score, "label": m.details.get("label")} for m in matches[:5]],
        "missing_skills": sorted(missing.values(), key=lambda e: -e["weight"])[:8],
        "roadmap": {**rm_svc.serialize(rm, detail=False)} if rm else None,
        "interviews": [{"id": i.id, "job_role": i.job_role, "score": i.result.overall_score, "at": i.completed_at} for i in reversed(ivs)],
        "readiness": {"overall": readiness["overall"], "band": readiness["band"], "components": {k: v["score"] for k, v in readiness["components"].items()}},
        "applications": app_svc.stats(db, uid)["by_status"],
        "recent_activity": activities[:8],
    }
