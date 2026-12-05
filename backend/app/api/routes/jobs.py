from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.database.session import get_db
from app.models import User
from app.schemas.jobs import JobIn, MatchIn
from app.services import applications as app_svc
from app.services import jobs as svc
from app.services import matching
from app.services.common import log_admin

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("")
def list_jobs(
    q: str | None = None, role: str | None = None, level: str | None = None, mode: str | None = None,
    skill_ids: list[int] = Query(default=[]), sort: str = Query("newest", pattern="^(newest|title)$"),
    page: int = Query(1, ge=1), page_size: int = Query(12, ge=1, le=50),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return svc.list_jobs(db, user.id, q, role, level, mode, skill_ids, sort=sort, page=page, page_size=page_size)


@router.get("/roles")
def roles(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.role_families(db)


@router.get("/saved")
def saved(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ids = svc.saved_ids(db, user.id)
    return [svc.serialize(svc.get_job(db, i, active_only=False), ids) for i in sorted(ids)]


@router.post("/match")
def match(body: MatchIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return matching.run_match(db, user.id, body.resume_id, body.job_id, body.weights, body.limit)


@router.get("/{job_id}")
def get_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.serialize(svc.get_job(db, job_id), svc.saved_ids(db, user.id))


@router.post("", status_code=201)
def create_job(body: JobIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    job = svc.create_job(db, body, admin.id)
    log_admin(db, admin.id, "job.create", "job", job.id, job.title)
    db.commit()
    return svc.serialize(svc.get_job(db, job.id, active_only=False))


@router.put("/{job_id}")
def update_job(job_id: int, body: JobIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    job = svc.update_job(db, job_id, body)
    log_admin(db, admin.id, "job.update", "job", job.id, job.title)
    db.commit()
    return svc.serialize(svc.get_job(db, job_id, active_only=False))


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    job = svc.get_job(db, job_id, active_only=False)
    log_admin(db, admin.id, "job.delete", "job", job.id, job.title)
    db.delete(job)
    db.commit()


@router.post("/{job_id}/save", status_code=201)
def save_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app_svc.save_job(db, user.id, svc.get_job(db, job_id))
    return {"is_saved": True}


@router.delete("/{job_id}/save")
def unsave_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app_svc.unsave_job(db, user.id, job_id)
    return {"is_saved": False}
