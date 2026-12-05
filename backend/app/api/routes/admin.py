from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import require_admin
from app.core.errors import AppError
from app.database.session import get_db
from app.models import (
    AdminActivity, InterviewQuestion, Job, LearningResource, ReportedContent, Skill, User,
)
from app.schemas.misc import SkillIn
from app.seed.seed_runner import slugify
from app.services import admin as svc
from app.services import jobs as jobs_svc
from app.services.common import log_admin, page_dict, paginate

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    return svc.dashboard(db)


@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    return svc.analytics(db)


# ---------------------------------------------------------------- users
@router.get("/users")
def users(q: str | None = None, role: str | None = None, active: bool | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    stmt = select(User).order_by(User.created_at.desc())
    if q:
        stmt = stmt.where(or_(User.email.ilike(f"%{q}%"), User.full_name.ilike(f"%{q}%")))
    if role:
        stmt = stmt.where(User.role == role)
    if active is not None:
        stmt = stmt.where(User.is_active.is_(active))
    rows, total, pages = paginate(db, stmt, page, page_size)
    return page_dict([{"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active, "created_at": u.created_at, "last_login_at": u.last_login_at} for u in rows], total, page, page_size, pages)


@router.put("/users/{user_id}")
def update_user(user_id: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise AppError(404, "User not found", "not_found")
    if u.id == admin.id and (body.get("is_active") is False or body.get("role") == "student"):
        raise AppError(400, "You cannot deactivate or demote your own account", "self_modification")
    if "is_active" in body:
        u.is_active = bool(body["is_active"])
    if body.get("role") in ("student", "admin"):
        u.role = body["role"]
    log_admin(db, admin.id, "user.update", "user", u.id, f"active={u.is_active} role={u.role}")
    db.commit()
    return {"id": u.id, "is_active": u.is_active, "role": u.role}


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise AppError(404, "User not found", "not_found")
    if u.id == admin.id:
        raise AppError(400, "You cannot delete your own account", "self_modification")
    log_admin(db, admin.id, "user.delete", "user", u.id, u.email)
    db.delete(u)
    db.commit()


# ----------------------------------------------------------------- jobs
@router.get("/jobs")
def admin_jobs(q: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    return jobs_svc.list_jobs(db, None, q=q, include_inactive=True, page=page, page_size=page_size)


# --------------------------------------------------------------- skills
@router.get("/skills")
def admin_skills(db: Session = Depends(get_db)):
    return [SkillIn.model_validate(s, from_attributes=True).model_dump() | {"id": s.id, "slug": s.slug} for s in db.scalars(select(Skill).order_by(Skill.category, Skill.name))]


@router.post("/skills", status_code=201)
def create_skill(body: SkillIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.scalar(select(Skill.id).where(Skill.name.ilike(body.name))):
        raise AppError(409, "A skill with this name already exists", "duplicate")
    s = Skill(**body.model_dump(), slug=slugify(body.name))
    db.add(s)
    db.flush()
    log_admin(db, admin.id, "skill.create", "skill", s.id, s.name)
    db.commit()
    return {"id": s.id}


@router.put("/skills/{skill_id}")
def update_skill(skill_id: int, body: SkillIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = db.get(Skill, skill_id)
    if not s:
        raise AppError(404, "Skill not found", "not_found")
    for k, v in body.model_dump().items():
        setattr(s, k, v)
    log_admin(db, admin.id, "skill.update", "skill", s.id, s.name)
    db.commit()
    return {"id": s.id}


@router.delete("/skills/{skill_id}", status_code=204)
def delete_skill(skill_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = db.get(Skill, skill_id)
    if not s:
        raise AppError(404, "Skill not found", "not_found")
    log_admin(db, admin.id, "skill.delete", "skill", s.id, s.name)
    db.delete(s)
    db.commit()


# ------------------------------------------------------------ resources
@router.get("/resources")
def resources(db: Session = Depends(get_db)):
    return [{"id": r.id, "skill_id": r.skill_id, "skill": r.skill.name, "title": r.title, "url": r.url, "provider": r.provider,
             "resource_type": r.resource_type, "level": r.level, "is_free": r.is_free, "is_verified": r.is_verified, "verified_on": r.verified_on}
            for r in db.scalars(select(LearningResource).order_by(LearningResource.skill_id, LearningResource.id))]


def _resource_fields(body: dict) -> dict:
    url = str(body.get("url", "")).strip()
    if not url.startswith(("https://", "http://")):
        raise AppError(422, "Resource URL must start with http:// or https://", "invalid_url")
    for f in ("skill_id", "title", "provider"):
        if not body.get(f):
            raise AppError(422, f"{f} is required", "validation_error")
    return {"skill_id": int(body["skill_id"]), "title": body["title"][:200], "url": url[:500], "provider": body["provider"][:100],
            "resource_type": body.get("resource_type", "documentation"), "level": body.get("level", "beginner"), "is_free": bool(body.get("is_free", True))}


@router.post("/resources", status_code=201)
def create_resource(body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    f = _resource_fields(body)
    if not db.get(Skill, f["skill_id"]):
        raise AppError(422, "Unknown skill", "invalid_skill")
    r = LearningResource(**f, is_verified=False)  # admins add resources unverified until probed
    db.add(r)
    db.flush()
    log_admin(db, admin.id, "resource.create", "resource", r.id, r.title)
    db.commit()
    return {"id": r.id}


@router.put("/resources/{rid}")
def update_resource(rid: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(LearningResource, rid)
    if not r:
        raise AppError(404, "Resource not found", "not_found")
    f = _resource_fields(body)
    if f["url"] != r.url:
        r.is_verified, r.verified_on = False, None
    for k, v in f.items():
        setattr(r, k, v)
    log_admin(db, admin.id, "resource.update", "resource", r.id, r.title)
    db.commit()
    return {"id": r.id}


@router.delete("/resources/{rid}", status_code=204)
def delete_resource(rid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(LearningResource, rid)
    if not r:
        raise AppError(404, "Resource not found", "not_found")
    log_admin(db, admin.id, "resource.delete", "resource", r.id, r.title)
    db.delete(r)
    db.commit()


# ------------------------------------------------------------ questions
def _q_out(q: InterviewQuestion) -> dict:
    return {"id": q.id, "role_family": q.role_family, "category": q.category, "difficulty": q.difficulty, "question_text": q.question_text,
            "key_points": q.key_points, "reference_answer": q.reference_answer, "skill_id": q.skill_id, "is_active": q.is_active}


def _q_fields(body: dict) -> dict:
    if body.get("category") not in ("technical", "hr", "behavioural", "situational"):
        raise AppError(422, "Invalid category", "validation_error")
    if body.get("difficulty") not in ("easy", "medium", "hard"):
        raise AppError(422, "Invalid difficulty", "validation_error")
    if len(str(body.get("question_text", "")).strip()) < 10:
        raise AppError(422, "Question text is too short", "validation_error")
    kp = body.get("key_points") or []
    if not all(isinstance(k, dict) and k.get("concept") and isinstance(k.get("keywords"), list) for k in kp):
        raise AppError(422, "key_points must be [{concept, keywords: []}]", "validation_error")
    return {"role_family": body.get("role_family") or None, "category": body["category"], "difficulty": body["difficulty"],
            "question_text": body["question_text"].strip(), "key_points": kp, "reference_answer": body.get("reference_answer"),
            "skill_id": body.get("skill_id") or None, "is_active": bool(body.get("is_active", True))}


@router.get("/questions")
def questions(category: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), db: Session = Depends(get_db)):
    stmt = select(InterviewQuestion).order_by(InterviewQuestion.id)
    if category:
        stmt = stmt.where(InterviewQuestion.category == category)
    rows, total, pages = paginate(db, stmt, page, page_size)
    return page_dict([_q_out(q) for q in rows], total, page, page_size, pages)


@router.post("/questions", status_code=201)
def create_question(body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = InterviewQuestion(**_q_fields(body))
    db.add(q)
    db.flush()
    log_admin(db, admin.id, "question.create", "question", q.id)
    db.commit()
    return _q_out(q)


@router.put("/questions/{qid}")
def update_question(qid: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.get(InterviewQuestion, qid)
    if not q:
        raise AppError(404, "Question not found", "not_found")
    for k, v in _q_fields(body).items():
        setattr(q, k, v)
    log_admin(db, admin.id, "question.update", "question", q.id)
    db.commit()
    return _q_out(q)


@router.delete("/questions/{qid}", status_code=204)
def delete_question(qid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.get(InterviewQuestion, qid)
    if not q:
        raise AppError(404, "Question not found", "not_found")
    log_admin(db, admin.id, "question.delete", "question", q.id)
    db.delete(q)
    db.commit()


# -------------------------------------------------------------- reports
@router.get("/reports")
def reports(status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(ReportedContent).order_by(ReportedContent.created_at.desc()).limit(200)
    if status:
        stmt = stmt.where(ReportedContent.status == status)
    out = []
    for r in db.scalars(stmt):
        label = None
        model = {"job": Job, "resource": LearningResource, "question": InterviewQuestion}[r.target_type]
        t = db.get(model, r.target_id)
        if t:
            label = getattr(t, "title", None) or getattr(t, "question_text", None)
        reporter = db.get(User, r.reporter_id) if r.reporter_id else None
        out.append({"id": r.id, "target_type": r.target_type, "target_id": r.target_id, "target_label": label, "reason": r.reason,
                    "status": r.status, "reporter": reporter.email if reporter else None, "created_at": r.created_at})
    return out


@router.put("/reports/{rid}")
def resolve_report(rid: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(ReportedContent, rid)
    if not r:
        raise AppError(404, "Report not found", "not_found")
    if body.get("status") not in ("resolved", "dismissed", "open"):
        raise AppError(422, "Invalid status", "validation_error")
    r.status = body["status"]
    r.resolved_at = datetime.now(timezone.utc) if r.status != "open" else None
    log_admin(db, admin.id, f"report.{r.status}", r.target_type, r.target_id)
    db.commit()
    return {"id": r.id, "status": r.status}


@router.get("/activity")
def activity(db: Session = Depends(get_db)):
    return [{"id": a.id, "action": a.action, "target_type": a.target_type, "target_id": a.target_id, "detail": a.detail, "at": a.created_at}
            for a in db.scalars(select(AdminActivity).order_by(AdminActivity.created_at.desc()).limit(100))]
