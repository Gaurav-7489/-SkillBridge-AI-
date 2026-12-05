from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.models import ApplicationEvent, Job, JobApplication, SavedJob
from app.models.tracking import APPLICATION_STATUSES
from app.services.common import notify


def serialize(a: JobApplication, with_events: bool = False) -> dict:
    out = {
        "id": a.id, "company": a.company, "job_title": a.job_title, "job_id": a.job_id, "status": a.status,
        "applied_date": a.applied_date, "interview_date": a.interview_date, "job_url": a.job_url, "notes": a.notes,
        "created_at": a.created_at, "updated_at": a.updated_at,
    }
    if with_events:
        out["history"] = [{"from_status": e.from_status, "to_status": e.to_status, "note": e.note, "created_at": e.created_at} for e in a.events]
    return out


def get_owned(db: Session, user_id: int, app_id: int) -> JobApplication:
    a = db.scalar(select(JobApplication).options(joinedload(JobApplication.events)).where(JobApplication.id == app_id))
    if not a or a.user_id != user_id:
        raise AppError(404, "Application not found", "not_found")
    return a


def create(db: Session, user_id: int, data) -> JobApplication:
    if data.job_id and not db.get(Job, data.job_id):
        raise AppError(422, "Job does not exist", "invalid_job")
    a = JobApplication(user_id=user_id, **data.model_dump())
    if a.status != "saved" and not a.applied_date:
        a.applied_date = datetime.now(timezone.utc).date()
    a.events.append(ApplicationEvent(from_status=None, to_status=a.status, note="Created"))
    db.add(a)
    db.commit()
    return a


def update(db: Session, user_id: int, app_id: int, data) -> JobApplication:
    a = get_owned(db, user_id, app_id)
    changes = data.model_dump(exclude_unset=True)
    old_status = a.status
    new_status = changes.get("status")
    for k, v in changes.items():
        setattr(a, k, v)
    if new_status and new_status != old_status:
        a.events.append(ApplicationEvent(from_status=old_status, to_status=new_status))
        if new_status == "applied" and not a.applied_date:
            a.applied_date = datetime.now(timezone.utc).date()
        if new_status in ("interview", "selected"):
            notify(db, user_id, "application", f"Application moved to {new_status.capitalize()}", f"{a.job_title} at {a.company}", "/app/applications")
    db.commit()
    return a


def delete(db: Session, user_id: int, app_id: int) -> None:
    db.delete(get_owned(db, user_id, app_id))
    db.commit()


def stats(db: Session, user_id: int) -> dict:
    counts = dict(db.execute(select(JobApplication.status, func.count()).where(JobApplication.user_id == user_id).group_by(JobApplication.status)).all())
    by_status = {s: counts.get(s, 0) for s in APPLICATION_STATUSES}
    total = sum(by_status.values())
    submitted = total - by_status["saved"]
    reached = db.scalar(
        select(func.count(func.distinct(ApplicationEvent.application_id))).join(JobApplication).where(
            JobApplication.user_id == user_id, ApplicationEvent.to_status.in_(["interview", "selected"]))
    ) or 0
    upcoming = db.scalars(select(JobApplication).where(JobApplication.user_id == user_id, JobApplication.interview_date >= datetime.now(timezone.utc)).order_by(JobApplication.interview_date).limit(5)).all()
    return {
        "total": total, "by_status": by_status, "submitted": submitted,
        "interview_rate": round(100 * reached / submitted, 1) if submitted else None,
        "offer_rate": round(100 * by_status["selected"] / submitted, 1) if submitted else None,
        "upcoming_interviews": [serialize(a) for a in upcoming],
    }


def save_job(db: Session, user_id: int, job: Job) -> None:
    if not db.scalar(select(SavedJob.id).where(SavedJob.user_id == user_id, SavedJob.job_id == job.id)):
        db.add(SavedJob(user_id=user_id, job_id=job.id))
    if not db.scalar(select(JobApplication.id).where(JobApplication.user_id == user_id, JobApplication.job_id == job.id)):
        a = JobApplication(user_id=user_id, job_id=job.id, company=job.company, job_title=job.title, status="saved")
        a.events.append(ApplicationEvent(from_status=None, to_status="saved", note="Saved from job board"))
        db.add(a)
    db.commit()


def unsave_job(db: Session, user_id: int, job_id: int) -> None:
    sj = db.scalar(select(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == job_id))
    if sj:
        db.delete(sj)
    app = db.scalar(select(JobApplication).where(JobApplication.user_id == user_id, JobApplication.job_id == job_id, JobApplication.status == "saved"))
    if app:
        db.delete(app)
    db.commit()
