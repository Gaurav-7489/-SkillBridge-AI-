from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import AppError
from app.database.session import get_db
from app.models import Skill, User, UserSkill
from app.schemas.misc import AssessIn
from app.services import jobs as jobs_svc
from app.services import skills as svc

router = APIRouter(prefix="/skills", tags=["Skills"])


@router.get("")
def list_skills(q: str | None = None, category: str | None = None, mine: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Skill).where(Skill.is_active.is_(True)).order_by(Skill.category, Skill.name)
    if q:
        stmt = stmt.where(Skill.name.ilike(f"%{q}%"))
    if category:
        stmt = stmt.where(Skill.category == category)
    levels = {u.skill_id: u for u in db.scalars(select(UserSkill).where(UserSkill.user_id == user.id))}
    out = []
    for s in db.scalars(stmt):
        u = levels.get(s.id)
        if mine and not u:
            continue
        out.append({"id": s.id, "name": s.name, "category": s.category, "skill_type": s.skill_type, "difficulty": s.difficulty,
                    "user_level": u.level if u else 0, "level_source": u.source if u else None})
    return out


@router.get("/gaps")
def gaps(job_id: int | None = None, role: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not job_id and not role:
        raise AppError(422, "Provide job_id or role", "missing_target")
    job = jobs_svc.get_job(db, job_id) if job_id else None
    rep = svc.build_gap_report(db, user.id, job, role)
    if not rep["items"]:
        raise AppError(404, "No listings found for this role", "no_requirements")
    db.commit()
    return rep


@router.post("/assess")
def assess(body: AssessIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Self-assessment: set proficiency 0-4 (0 removes the skill). Self-assessed levels override resume estimates."""
    ids = [i.skill_id for i in body.skills]
    valid = set(db.scalars(select(Skill.id).where(Skill.id.in_(ids))))
    if set(ids) - valid:
        raise AppError(422, "Unknown skill id", "invalid_skill")
    existing = {u.skill_id: u for u in db.scalars(select(UserSkill).where(UserSkill.user_id == user.id, UserSkill.skill_id.in_(ids)))}
    for item in body.skills:
        u = existing.get(item.skill_id)
        if item.level == 0:
            if u:
                db.delete(u)
        elif u:
            u.level, u.source = item.level, "self"
        else:
            db.add(UserSkill(user_id=user.id, skill_id=item.skill_id, level=item.level, source="self"))
    db.commit()
    return {"updated": len(body.skills)}
