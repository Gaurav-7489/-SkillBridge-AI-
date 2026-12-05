from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.ml.recommendation.roadmap import generate_plan
from app.models import LearningResource, LearningRoadmap, RoadmapTask, Skill, StudentProfile, UserSkill
from app.services import jobs as jobs_svc
from app.services import skills as skills_svc
from app.services.common import notify


def generate(db: Session, user_id: int, job_id: int | None, role: str | None, hours: int | None) -> LearningRoadmap:
    if not job_id and not role:
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        role = profile.target_role if profile else None
    if not job_id and not role:
        raise AppError(422, "Select a target job or set a target role in your profile", "no_target")
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
    job = jobs_svc.get_job(db, job_id) if job_id else None
    gap = skills_svc.build_gap_report(db, user_id, job, role)
    if not gap["items"]:
        raise AppError(422, "No skill requirements found for this target", "no_requirements")
    todo = [i for i in gap["items"] if i["status"] != "possessed"]
    if not todo:
        raise AppError(422, "You already meet every skill requirement for this target - nothing to learn!", "no_gaps")

    skills = {s.id: s for s in db.scalars(select(Skill).where(Skill.id.in_([i["skill_id"] for i in todo])))}
    gap_items = [{
        "skill_id": i["skill_id"], "slug": skills[i["skill_id"]].slug, "name": i["name"], "difficulty": skills[i["skill_id"]].difficulty,
        "est_hours": skills[i["skill_id"]].est_hours, "topics": skills[i["skill_id"]].topics or [], "prerequisites": skills[i["skill_id"]].prerequisites or [],
        "status": i["status"], "priority_score": i["priority_score"],
    } for i in todo]
    res_rows = db.scalars(select(LearningResource).where(LearningResource.skill_id.in_(list(skills)))).all()
    resources: dict[int, list[dict]] = {}
    for r in sorted(res_rows, key=lambda r: ({"beginner": 0, "intermediate": 1, "advanced": 2}.get(r.level, 3), not r.is_verified)):
        resources.setdefault(r.skill_id, []).append({"id": r.id, "title": r.title, "url": r.url, "provider": r.provider, "resource_type": r.resource_type})

    hpw = hours or (profile.hours_per_week if profile else 8)
    plan = generate_plan(gap_items, resources, hpw, profile.experience_level if profile else "fresher")

    old = db.scalars(select(LearningRoadmap).where(LearningRoadmap.user_id == user_id, LearningRoadmap.status == "active")).all()
    done_keys = {(t.skill_id, t.title) for o in old for t in o.tasks if t.is_completed}
    for o in old:
        o.status = "archived"
    target_name = gap["target"]
    rm = LearningRoadmap(
        user_id=user_id, job_id=job.id if job else None, title=f"Roadmap: {target_name}", target_role=target_name,
        hours_per_week=hpw, total_weeks=plan["total_weeks"], total_hours=int(plan["total_hours"]),
        target_levels={str(i["skill_id"]): i["min_level"] for i in todo},
    )
    now = datetime.now(timezone.utc)
    for t in plan["tasks"]:
        completed = (t["skill_id"], t["title"]) in done_keys  # keep progress from the previous roadmap
        rm.tasks.append(RoadmapTask(**t, is_completed=completed, completed_at=now if completed else None))
    db.add(rm)
    db.flush()
    _refresh_skill_progress(db, rm, user_id)
    notify(db, user_id, "roadmap", "Learning roadmap ready", f"{len(plan['tasks'])} tasks over ~{plan['total_weeks']} weeks.", f"/app/roadmaps")
    db.commit()
    return rm


def progress(rm: LearningRoadmap) -> dict:
    total = len(rm.tasks)
    done = sum(1 for t in rm.tasks if t.is_completed)
    hours_done = sum(t.est_hours for t in rm.tasks if t.is_completed)
    skill_ids = {t.skill_id for t in rm.tasks if t.skill_id}
    complete_skills = [s for s in skill_ids if _skill_done(rm, s)]
    return {"total_tasks": total, "completed_tasks": done, "percent": round(100 * done / total, 1) if total else 0.0,
            "hours_done": round(hours_done, 1), "skills_total": len(skill_ids), "skills_completed": len(complete_skills)}


def _skill_done(rm: LearningRoadmap, skill_id: int) -> bool:
    tasks = [t for t in rm.tasks if t.skill_id == skill_id]
    return bool(tasks) and all(t.is_completed for t in tasks)


def _refresh_skill_progress(db: Session, rm: LearningRoadmap, user_id: int) -> None:
    """Skills whose tasks are ALL complete are recorded in the user's skill profile (source=roadmap)."""
    for sid in {t.skill_id for t in rm.tasks if t.skill_id}:
        target = int(rm.target_levels.get(str(sid), 2))
        us = db.scalar(select(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == sid))
        if _skill_done(rm, sid):
            if us is None:
                db.add(UserSkill(user_id=user_id, skill_id=sid, level=target, source="roadmap"))
            elif us.level < target and us.source in ("roadmap", "resume"):
                us.level, us.source = target, "roadmap"
        elif us is not None and us.source == "roadmap":
            db.delete(us)


def set_task(db: Session, user_id: int, roadmap_id: int, task_id: int, completed: bool) -> LearningRoadmap:
    rm = get_owned(db, user_id, roadmap_id)
    task = next((t for t in rm.tasks if t.id == task_id), None)
    if not task:
        raise AppError(404, "Task not found", "not_found")
    task.is_completed = completed
    task.completed_at = datetime.now(timezone.utc) if completed else None
    db.flush()
    _refresh_skill_progress(db, rm, user_id)
    db.commit()
    return rm


def get_owned(db: Session, user_id: int, roadmap_id: int) -> LearningRoadmap:
    rm = db.scalar(select(LearningRoadmap).options(joinedload(LearningRoadmap.tasks).joinedload(RoadmapTask.resource), joinedload(LearningRoadmap.tasks).joinedload(RoadmapTask.skill)).where(LearningRoadmap.id == roadmap_id))
    if not rm or rm.user_id != user_id:
        raise AppError(404, "Roadmap not found", "not_found")
    return rm


def serialize(rm: LearningRoadmap, detail: bool = True) -> dict:
    out = {"id": rm.id, "title": rm.title, "target_role": rm.target_role, "job_id": rm.job_id, "hours_per_week": rm.hours_per_week,
           "total_weeks": rm.total_weeks, "total_hours": rm.total_hours, "status": rm.status, "created_at": rm.created_at, "progress": progress(rm)}
    if detail:
        out["tasks"] = [{
            "id": t.id, "stage": t.stage, "week": t.week, "position": t.position, "task_type": t.task_type, "title": t.title,
            "description": t.description, "est_hours": t.est_hours, "is_completed": t.is_completed, "completed_at": t.completed_at,
            "skill": t.skill.name if t.skill else None, "skill_id": t.skill_id,
            "resource": {"id": t.resource.id, "title": t.resource.title, "url": t.resource.url, "provider": t.resource.provider,
                         "is_verified": t.resource.is_verified, "verified_on": t.resource.verified_on} if t.resource else None,
        } for t in sorted(rm.tasks, key=lambda t: t.position)]
    return out
