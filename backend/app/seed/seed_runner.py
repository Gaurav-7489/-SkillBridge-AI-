"""Idempotent database seeding: skills, resources, jobs, interview questions, demo accounts."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models import (
    InterviewQuestion, Job, JobSkill, LearningResource, Skill, StudentProfile, User,
)
from app.seed.jobs_data import FAMILIES, JOBS
from app.seed.questions_data import Q
from app.seed.resources_data import R
from app.seed.skills_data import SKILLS


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("+", "p").replace("#", "sharp")).strip("-")


def seed_skills(db: Session) -> dict[str, Skill]:
    existing = {s.name: s for s in db.scalars(select(Skill))}
    by_lower = {name.lower(): name for name, *_ in SKILLS}
    for name, cat, typ, diff, hours, aliases, prereqs, topics in SKILLS:
        if name in existing:
            continue
        s = Skill(
            name=name, slug=slugify(name), category=cat, skill_type=typ, difficulty=diff, est_hours=hours,
            aliases=aliases, topics=topics,
            prerequisites=[slugify(by_lower[p]) for p in prereqs if p in by_lower],
        )
        db.add(s)
        existing[name] = s
    db.flush()
    return existing


def seed_resources(db: Session, skills: dict[str, Skill]) -> int:
    have = {(r.skill_id, r.url) for r in db.scalars(select(LearningResource))}
    n = 0
    for skill, title, url, provider, typ, level in R:
        s = skills[skill]
        if (s.id, url) in have:
            continue
        db.add(LearningResource(skill_id=s.id, title=title, url=url, provider=provider, resource_type=typ, level=level))
        n += 1
    return n


def seed_jobs(db: Session, skills: dict[str, Skill]) -> int:
    if db.scalar(select(Job.id).limit(1)):
        return 0
    for title, fam, company, loc, mode, level, emin, emax, extra, req, opt in JOBS:
        f = FAMILIES[fam]
        desc = f"{company} is looking for a {title}. {f['blurb']} {extra}"
        job = Job(
            title=title, role_family=fam, company=company, location=loc, work_mode=mode, experience_level=level,
            experience_min=emin, experience_max=emax, description=desc, responsibilities=f["resp"], qualifications=f["qual"],
            employment_type="internship" if level == "internship" else "full-time", is_sample=True,
        )
        for items, is_req in ((req, True), (opt, False)):
            for name, imp, lvl in items:
                job.skills.append(JobSkill(skill_id=skills[name].id, is_required=is_req, importance=imp, min_level=lvl))
        db.add(job)
    return len(JOBS)


def seed_questions(db: Session, skills: dict[str, Skill]) -> int:
    if db.scalar(select(InterviewQuestion.id).limit(1)):
        return 0
    for role, cat, diff, text, points, ref, skill in Q:
        db.add(InterviewQuestion(
            role_family=role, category=cat, difficulty=diff, question_text=text,
            key_points=[{"concept": c, "keywords": kws} for c, kws in points], reference_answer=ref,
            skill_id=skills[skill].id if skill else None,
        ))
    return len(Q)


def seed_users(db: Session) -> None:
    for email, pw, name, role in (
        (settings.seed_admin_email, settings.seed_admin_password, "SkillBridge Admin", "admin"),
        (settings.seed_demo_student_email, settings.seed_demo_student_password, "Demo Student", "student"),
    ):
        if db.scalar(select(User).where(User.email == email)):
            continue
        u = User(email=email, password_hash=hash_password(pw), full_name=name, role=role)
        u.profile = StudentProfile(target_role="Full Stack Developer" if role == "student" else None, interests=[])
        db.add(u)


def run_seed(db: Session) -> dict:
    skills = seed_skills(db)
    summary = {
        "skills": len(skills),
        "resources_added": seed_resources(db, skills),
        "jobs_added": seed_jobs(db, skills),
        "questions_added": seed_questions(db, skills),
    }
    seed_users(db)
    db.commit()
    return summary
