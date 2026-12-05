from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.errors import AppError
from app.database.session import get_db
from app.models import ExtractedSkill, Resume, User
from app.services import resumes as svc
from app.utils import files

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", status_code=201)
async def upload(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = await file.read(settings.max_resume_mb * 1024 * 1024 + 1)  # bounded read
    r = svc.process_upload(db, user.id, file.filename or "resume", data)
    return svc.serialize(r, detail=True)


@router.get("")
def list_resumes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).options(joinedload(Resume.skills)).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())).unique().all()
    return [svc.serialize(r) for r in rows]


@router.get("/{resume_id}")
def get_resume(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.serialize(svc.get_owned(db, user.id, resume_id), detail=True)


@router.get("/{resume_id}/analysis")
def get_analysis(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = svc.get_owned(db, user.id, resume_id)
    d = svc.serialize(r, detail=True)
    return {"resume_id": r.id, "filename": r.filename, "parsed": d["parsed"], "skills": d["skills"], **(r.analysis or {})}


@router.get("/{resume_id}/file")
def download(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Private file preview: owner-only, never served as a static file."""
    r = svc.get_owned(db, user.id, resume_id)
    try:
        path = files.resolve(r.stored_path)
    except ValueError:
        raise AppError(404, "File not found", "not_found")
    if not path.exists():
        raise AppError(404, "File not found", "not_found")
    mt = "application/pdf" if r.file_type == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(path, media_type=mt, filename=r.filename, content_disposition_type="inline", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    svc.delete_resume(db, user.id, resume_id)
