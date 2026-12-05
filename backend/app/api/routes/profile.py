from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.errors import AppError
from app.database.session import get_db
from app.models import (
    Job, MockInterview, Notification, ReportedContent, Resume, Skill, StudentProfile, User,
)
from app.schemas.misc import ReportIn
from app.schemas.profile import ProfileIn
from app.services import analytics, dashboard as dash
from app.utils import files

router = APIRouter(tags=["Profile & Dashboard"])
IMAGE_MAGIC = {b"\x89PNG\r\n\x1a\n": ("png", "image/png"), b"\xff\xd8\xff": ("jpg", "image/jpeg"), b"RIFF": ("webp", "image/webp")}


def _profile_out(user: User, p: StudentProfile) -> dict:
    return {
        "id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role,
        "phone": p.phone, "location": p.location, "bio": p.bio, "university": p.university, "degree": p.degree,
        "field_of_study": p.field_of_study, "graduation_year": p.graduation_year, "interests": p.interests or [],
        "target_role": p.target_role, "experience_level": p.experience_level, "hours_per_week": p.hours_per_week,
        "linkedin_url": p.linkedin_url, "github_url": p.github_url, "has_picture": bool(p.picture_path),
    }


def _get_profile(db: Session, user: User) -> StudentProfile:
    p = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if not p:
        p = StudentProfile(user_id=user.id, interests=[])
        db.add(p)
        db.flush()
    return p


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _profile_out(user, _get_profile(db, user))


@router.put("/profile")
def update_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_profile(db, user)
    data = body.model_dump(exclude_unset=True)
    if "full_name" in data:
        user.full_name = (data.pop("full_name") or user.full_name).strip()
    if "interests" in data:
        data["interests"] = [i.strip() for i in (data["interests"] or []) if i.strip()][:20]
    for k, v in data.items():
        setattr(p, k, v)
    db.commit()
    return _profile_out(user, p)


@router.post("/profile/picture")
async def upload_picture(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = await file.read(settings.max_image_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_image_mb * 1024 * 1024:
        raise AppError(413, f"Image too large (max {settings.max_image_mb} MB)", "file_too_large")
    kind = next((v for magic, v in IMAGE_MAGIC.items() if data.startswith(magic) and (magic != b"RIFF" or data[8:12] == b"WEBP")), None)
    if not kind:
        raise AppError(422, "Only PNG, JPEG or WEBP images are allowed", "invalid_image")
    p = _get_profile(db, user)
    files.delete(p.picture_path)
    p.picture_path = files.save_bytes(user.id, data, kind[0])
    db.commit()
    return {"has_picture": True}


@router.get("/profile/picture")
def get_picture(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_profile(db, user)
    if not p.picture_path:
        raise AppError(404, "No profile picture", "not_found")
    path = files.resolve(p.picture_path)
    mt = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}[path.suffix.lstrip(".")]
    return FileResponse(path, media_type=mt, headers={"Cache-Control": "private, max-age=60", "X-Content-Type-Options": "nosniff"})


@router.delete("/profile/picture", status_code=204)
def delete_picture(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_profile(db, user)
    files.delete(p.picture_path)
    p.picture_path = None
    db.commit()


@router.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return dash.build(db, user)


@router.get("/analytics/readiness")
def readiness(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = analytics.snapshot(db, user.id)
    db.commit()
    return {**data, "history": analytics.history(db, user.id)}


# ---- notifications ----
@router.get("/notifications")
def notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(30)).all()
    unread = db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False)))
    return {"unread": unread or 0, "items": [{"id": n.id, "kind": n.kind, "title": n.title, "message": n.message, "link": n.link, "is_read": n.is_read, "created_at": n.created_at} for n in rows]}


@router.put("/notifications/read-all")
def read_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(update(Notification).where(Notification.user_id == user.id).values(is_read=True))
    db.commit()
    return {"message": "ok"}


@router.put("/notifications/{nid}/read")
def read_one(nid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise AppError(404, "Notification not found", "not_found")
    n.is_read = True
    db.commit()
    return {"message": "ok"}


# ---- content reports ----
@router.post("/reports", status_code=201)
def report_content(body: ReportIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(ReportedContent(reporter_id=user.id, target_type=body.target_type, target_id=body.target_id, reason=body.reason))
    db.commit()
    return {"message": "Thanks - an administrator will review this report."}


# ---- public landing-page statistics (real counts, no auth) ----
@router.get("/public/stats", tags=["Public"])
def public_stats(db: Session = Depends(get_db)):
    c = lambda m, *w: db.scalar(select(func.count()).select_from(m).where(*w)) or 0  # noqa: E731
    return {
        "students": c(User, User.role == "student"), "jobs": c(Job, Job.is_active.is_(True)), "skills": c(Skill),
        "resumes_analysed": c(Resume, Resume.status == "processed"),
        "interviews_completed": c(MockInterview, MockInterview.status == "completed"),
    }
