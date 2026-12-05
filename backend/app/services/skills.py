"""Skill taxonomy access, user skill profile, and skill-gap analysis."""
import hashlib
import json
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml.skill_extractor.extractor import SkillExtractor
from app.models import Job, JobSkill, Resume, Skill, SkillGapReport, UserSkill

LEVEL_NAMES = {0: "none", 1: "beginner", 2: "working", 3: "proficient", 4: "expert"}
_cache: dict = {"sig": None, "extractor": None}
_lock = threading.Lock()


def get_extractor(db: Session) -> SkillExtractor:
    rows = db.execute(select(Skill.id, Skill.name, Skill.category, Skill.skill_type, Skill.aliases, Skill.is_active)).all()
    data = [{"id": r.id, "name": r.name, "category": r.category, "skill_type": r.skill_type, "aliases": r.aliases or []} for r in rows if r.is_active]
    sig = hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()
    with _lock:
        if _cache["sig"] != sig:
            _cache.update(sig=sig, extractor=SkillExtractor(data))
        return _cache["extractor"]


def user_levels(db: Session, user_id: int) -> dict[int, int]:
    return {u.skill_id: u.level for u in db.scalars(select(UserSkill).where(UserSkill.user_id == user_id))}


def sync_from_latest_resume(db: Session, user_id: int) -> None:
    """Resume-sourced skills mirror the newest processed resume; self/roadmap skills are kept."""
    latest = db.scalar(select(Resume).where(Resume.user_id == user_id, Resume.status == "processed").order_by(Resume.created_at.desc(), Resume.id.desc()).limit(1))
    existing = {u.skill_id: u for u in db.scalars(select(UserSkill).where(UserSkill.user_id == user_id))}
    wanted = {es.skill_id: es.estimated_level for es in (latest.skills if latest else [])}
    for sid, lvl in wanted.items():
        u = existing.get(sid)
        if u is None:
            db.add(UserSkill(user_id=user_id, skill_id=sid, level=lvl, source="resume"))
        elif u.source == "resume":
            u.level = lvl
    for sid, u in existing.items():
        if u.source == "resume" and sid not in wanted:
            db.delete(u)


def job_requirements(job: Job) -> list[dict]:
    return [
        {"skill_id": js.skill_id, "name": js.skill.name, "category": js.skill.category, "is_required": js.is_required,
         "importance": js.importance, "min_level": js.min_level}
        for js in job.skills
    ]


def role_requirements(db: Session, role: str) -> tuple[list[dict], int]:
    """Aggregate requirements across all active jobs of a role family."""
    jobs = db.scalars(select(Job).where(Job.is_active.is_(True), Job.role_family.ilike(role))).unique().all()
    agg: dict[int, dict] = {}
    for j in jobs:
        for js in j.skills:
            a = agg.setdefault(js.skill_id, {"skill_id": js.skill_id, "name": js.skill.name, "category": js.skill.category, "n": 0, "req": 0, "imp": 0, "lvl": 0})
            a["n"] += 1
            a["req"] += 1 if js.is_required else 0
            a["imp"] += js.importance
            a["lvl"] += js.min_level
    out = []
    for a in agg.values():
        if a["n"] / len(jobs) < 0.3 and a["req"] == 0:
            continue  # ignore rare optional skills
        out.append({
            "skill_id": a["skill_id"], "name": a["name"], "category": a["category"],
            "is_required": a["req"] / a["n"] >= 0.5, "importance": round(a["imp"] / a["n"]),
            "min_level": max(1, round(a["lvl"] / a["n"])),
        })
    return out, len(jobs)


def compute_gap(levels: dict[int, int], reqs: list[dict]) -> dict:
    items = []
    for r in reqs:
        lvl = levels.get(r["skill_id"], 0)
        need = r["min_level"]
        if lvl >= need:
            status, gap = "possessed", 0
        elif lvl > 0:
            status, gap = "improve", need - lvl
        else:
            status, gap = "missing", need
        ratio = gap / need if need else 0
        score = round(r["importance"] * (1.5 if r["is_required"] else 1.0) * ratio, 2)
        priority = "none" if status == "possessed" else "high" if score >= 4.5 else "medium" if score >= 2.5 else "low"
        items.append({**r, "user_level": lvl, "level_name": LEVEL_NAMES[lvl], "required_level_name": LEVEL_NAMES[need],
                      "status": status, "gap": gap, "priority": priority, "priority_score": score})
    items.sort(key=lambda i: (i["status"] == "possessed", -i["priority_score"], i["name"]))

    def cov(sub):
        tot = sum(i["importance"] for i in sub)
        if not tot:
            return None
        got = sum(i["importance"] * (1 if i["status"] == "possessed" else 0.5 * i["user_level"] / i["min_level"] if i["status"] == "improve" else 0) for i in sub)
        return round(100 * got / tot, 1)

    req_items = [i for i in items if i["is_required"]]
    opt_items = [i for i in items if not i["is_required"]]
    cats: dict[str, dict] = {}
    for i in items:
        c = cats.setdefault(i["category"], {"category": i["category"], "required": [], "current": []})
        c["required"].append(i["min_level"] * 25)
        c["current"].append(min(i["user_level"], i["min_level"]) * 25 if i["user_level"] else 0)
    radar = [{"category": c["category"], "required": round(sum(c["required"]) / len(c["required"])), "current": round(sum(c["current"]) / len(c["current"]))} for c in cats.values()]
    counts = {s: sum(1 for i in items if i["status"] == s) for s in ("possessed", "improve", "missing")}
    return {
        "items": items,
        "summary": {"required_coverage": cov(req_items), "optional_coverage": cov(opt_items), "overall_coverage": cov(items), **counts, "total": len(items)},
        "radar": radar,
    }


def build_gap_report(db: Session, user_id: int, job: Job | None, role: str | None, persist: bool = True) -> dict:
    levels = user_levels(db, user_id)
    if job:
        reqs, title, n_jobs = job_requirements(job), f"{job.title} - {job.company}", 1
    else:
        reqs, n_jobs = role_requirements(db, role or "")
        title = f"{role} (aggregated from {n_jobs} listings)"
    gap = compute_gap(levels, reqs)
    gap.update({"target": title, "job_id": job.id if job else None, "role": role if not job else job.role_family, "basis_jobs": n_jobs})
    if persist:
        rep = SkillGapReport(user_id=user_id, job_id=job.id if job else None, role_name=gap["role"], coverage=gap["summary"]["overall_coverage"] or 0, data=gap)
        db.add(rep)
        db.flush()
        gap["report_id"] = rep.id
    return gap
