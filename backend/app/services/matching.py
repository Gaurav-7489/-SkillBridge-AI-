"""Job matching service: loads jobs/skills from the DB and calls the hybrid matcher."""
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.ml.job_matcher.matcher import JobProfile, MatchConfig, match_jobs
from app.models import Job, JobMatch, JobSkill, Skill
from app.services import jobs as jobs_svc
from app.services import resumes as resumes_svc
from app.services import skills as skills_svc


def job_text(job: Job) -> str:
    skills = " ".join(js.skill.name for js in job.skills)
    return " ".join([job.title, job.role_family, job.description, " ".join(job.responsibilities or []), " ".join(job.qualifications or []), skills])


def profile_of(job: Job) -> JobProfile:
    req = [{"skill_id": s.skill_id, "name": s.skill.name, "importance": s.importance, "min_level": s.min_level} for s in job.skills if s.is_required]
    opt = [{"skill_id": s.skill_id, "name": s.skill.name, "importance": s.importance, "min_level": s.min_level} for s in job.skills if not s.is_required]
    return JobProfile(job.id, job.title, job_text(job), req, opt, job.experience_min)


def _background(db: Session) -> list[str]:
    return [f"{s.name} {' '.join(s.aliases or [])} {' '.join(s.topics or [])}" for s in db.scalars(select(Skill).where(Skill.is_active.is_(True)))]


def build_config(weights) -> MatchConfig:
    cfg = MatchConfig()
    if weights:
        for k, attr in (("tfidf", "w_tfidf"), ("semantic", "w_semantic"), ("required", "w_required"), ("optional", "w_optional")):
            v = getattr(weights, k, None)
            if v is not None:
                setattr(cfg, attr, v)
        if sum(cfg.weights().values()) == 0 or all(getattr(weights, k, None) in (None, 0) for k in ("tfidf", "semantic", "required", "optional")):
            raise AppError(422, "At least one match weight must be greater than zero", "invalid_weights")
    return cfg


def run_match(db: Session, user_id: int, resume_id: int | None = None, job_id: int | None = None, weights=None, limit: int = 10) -> dict:
    resume = resumes_svc.get_owned(db, user_id, resume_id) if resume_id else resumes_svc.latest_resume(db, user_id)
    if not resume or not resume.text:
        raise AppError(400, "Upload a resume first to compute job matches", "no_resume")
    if job_id:
        jobs = [jobs_svc.get_job(db, job_id)]
    else:
        jobs = db.scalars(select(Job).options(joinedload(Job.skills).joinedload(JobSkill.skill)).where(Job.is_active.is_(True))).unique().all()
    levels = skills_svc.user_levels(db, user_id)
    cfg = build_config(weights)
    # When matching a single job we still fit TF-IDF/LSA on all jobs so IDF weights are meaningful
    corpus_jobs = jobs if not job_id else db.scalars(select(Job).options(joinedload(Job.skills).joinedload(JobSkill.skill)).where(Job.is_active.is_(True))).unique().all()
    profiles = [profile_of(j) for j in corpus_jobs]
    results = match_jobs(resume.text, levels, profiles, cfg, _background(db))
    by_id = {j.id: j for j in corpus_jobs}
    if job_id:
        results = [r for r in results if r["job_id"] == job_id]
    results.sort(key=lambda r: -r["score"])
    results = results[:limit] if not job_id else results

    for r in results:  # persist (upsert) latest results for dashboard / history
        row = db.scalar(select(JobMatch).where(JobMatch.user_id == user_id, JobMatch.resume_id == resume.id, JobMatch.job_id == r["job_id"]))
        if row:
            row.score, row.details = r["score"], r
        else:
            db.add(JobMatch(user_id=user_id, resume_id=resume.id, job_id=r["job_id"], score=r["score"], details=r))
        j = by_id[r["job_id"]]
        r["job"] = {"id": j.id, "title": j.title, "company": j.company, "location": j.location, "role_family": j.role_family,
                    "work_mode": j.work_mode, "experience_level": j.experience_level}
    db.commit()
    return {"resume_id": resume.id, "results": results, "config": {"weights": cfg.weights()}}
