from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.models import Job, JobSkill, SavedJob, Skill
from app.schemas.jobs import JobIn
from app.services.common import page_dict, paginate


def serialize(job: Job, saved_ids: set[int] | None = None) -> dict:
    return {
        "id": job.id, "title": job.title, "role_family": job.role_family, "company": job.company, "location": job.location,
        "work_mode": job.work_mode, "employment_type": job.employment_type, "experience_min": job.experience_min,
        "experience_max": job.experience_max, "experience_level": job.experience_level, "salary_range": job.salary_range,
        "description": job.description, "responsibilities": job.responsibilities or [], "qualifications": job.qualifications or [],
        "is_active": job.is_active, "is_sample": job.is_sample, "created_at": job.created_at,
        "skills": sorted(
            [{"skill_id": s.skill_id, "name": s.skill.name, "category": s.skill.category, "is_required": s.is_required,
              "importance": s.importance, "min_level": s.min_level} for s in job.skills],
            key=lambda x: (not x["is_required"], -x["importance"], x["name"]),
        ),
        "is_saved": job.id in (saved_ids or set()),
    }


def saved_ids(db: Session, user_id: int) -> set[int]:
    return set(db.scalars(select(SavedJob.job_id).where(SavedJob.user_id == user_id)))


def list_jobs(db: Session, user_id: int | None, q=None, role=None, level=None, mode=None, skill_ids=None, active_only=True,
              sort="newest", page=1, page_size=12, include_inactive=False):
    stmt = select(Job).options(joinedload(Job.skills).joinedload(JobSkill.skill))
    if active_only and not include_inactive:
        stmt = stmt.where(Job.is_active.is_(True))
    if q:
        like = f"%{q.strip()}%"
        sk = select(JobSkill.job_id).join(Skill).where(Skill.name.ilike(like))
        stmt = stmt.where(or_(Job.title.ilike(like), Job.company.ilike(like), Job.description.ilike(like), Job.id.in_(sk)))
    if role:
        stmt = stmt.where(Job.role_family == role)
    if level:
        stmt = stmt.where(Job.experience_level == level)
    if mode:
        stmt = stmt.where(Job.work_mode == mode)
    for sid in skill_ids or []:  # must require ALL selected skills
        stmt = stmt.where(Job.id.in_(select(JobSkill.job_id).where(JobSkill.skill_id == sid)))
    stmt = stmt.order_by(Job.title.asc() if sort == "title" else Job.created_at.desc(), Job.id.desc())
    rows, total, pages = paginate(db, stmt, page, page_size)
    sv = saved_ids(db, user_id) if user_id else set()
    return page_dict([serialize(j, sv) for j in rows], total, page, page_size, pages)


def get_job(db: Session, job_id: int, active_only=True) -> Job:
    job = db.scalar(select(Job).options(joinedload(Job.skills).joinedload(JobSkill.skill)).where(Job.id == job_id))
    if not job or (active_only and not job.is_active):
        raise AppError(404, "Job not found", "not_found")
    return job


def role_families(db: Session) -> list[str]:
    return list(db.scalars(select(Job.role_family).where(Job.is_active.is_(True)).distinct().order_by(Job.role_family)))


def _apply(job: Job, data: JobIn, db: Session) -> None:
    for f in ("title", "role_family", "company", "location", "work_mode", "employment_type", "experience_min", "experience_max",
              "experience_level", "salary_range", "description", "responsibilities", "qualifications", "is_active"):
        setattr(job, f, getattr(data, f))
    ids = [s.skill_id for s in data.skills]
    found = set(db.scalars(select(Skill.id).where(Skill.id.in_(ids)))) if ids else set()
    if set(ids) - found:
        raise AppError(422, "One or more skill_ids do not exist", "invalid_skill")
    if len(ids) != len(set(ids)):
        raise AppError(422, "Duplicate skills in job", "duplicate_skill")
    job.skills.clear()
    db.flush()
    for s in data.skills:
        job.skills.append(JobSkill(skill_id=s.skill_id, is_required=s.is_required, importance=s.importance, min_level=s.min_level))


def create_job(db: Session, data: JobIn, admin_id: int) -> Job:
    job = Job(created_by=admin_id, is_sample=False, title=data.title, role_family=data.role_family, company=data.company, description=data.description)
    _apply(job, data, db)
    db.add(job)
    db.flush()
    return job


def update_job(db: Session, job_id: int, data: JobIn) -> Job:
    job = get_job(db, job_id, active_only=False)
    _apply(job, data, db)
    db.flush()
    return job
