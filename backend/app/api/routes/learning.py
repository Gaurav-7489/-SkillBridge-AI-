"""Roadmaps, interviews, applications, resume-improvement endpoints."""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import InterviewQuestion, LearningRoadmap, RoadmapTask, User
from app.schemas.misc import (
    AnswerIn, ApplicationIn, ApplicationUpdate, DraftIn, ImproveAnalyzeIn, ImproveDraftIn, InterviewStartIn,
    RoadmapGenerateIn, TaskUpdateIn,
)
from app.services import applications as app_svc
from app.services import improve as improve_svc
from app.services import interviews as iv_svc
from app.services import roadmaps as rm_svc
from app.models import JobApplication

roadmaps = APIRouter(prefix="/roadmaps", tags=["Learning Roadmaps"])
interviews = APIRouter(prefix="/interviews", tags=["Mock Interviews"])
applications = APIRouter(prefix="/applications", tags=["Applications"])
improve = APIRouter(prefix="/improve", tags=["Resume Improvement"])


# ------------------------------------------------------------------ roadmaps
@roadmaps.post("/generate", status_code=201)
def generate(body: RoadmapGenerateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rm = rm_svc.generate(db, user.id, body.job_id, body.role, body.hours_per_week)
    return rm_svc.serialize(rm_svc.get_owned(db, user.id, rm.id))


@roadmaps.get("")
def list_roadmaps(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(LearningRoadmap).options(joinedload(LearningRoadmap.tasks)).where(LearningRoadmap.user_id == user.id).order_by(LearningRoadmap.created_at.desc())).unique().all()
    return [rm_svc.serialize(r, detail=False) for r in rows]


@roadmaps.get("/{roadmap_id}")
def get_roadmap(roadmap_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return rm_svc.serialize(rm_svc.get_owned(db, user.id, roadmap_id))


@roadmaps.put("/{roadmap_id}/tasks/{task_id}")
def update_task(roadmap_id: int, task_id: int, body: TaskUpdateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rm = rm_svc.set_task(db, user.id, roadmap_id, task_id, body.is_completed)
    return rm_svc.serialize(rm_svc.get_owned(db, user.id, rm.id))


# ---------------------------------------------------------------- interviews
@interviews.post("/start", status_code=201)
def start(body: InterviewStartIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return iv_svc.serialize(iv_svc.start(db, user.id, body.job_role, body.difficulty, body.num_questions))


@interviews.get("/history")
def history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return iv_svc.history(db, user.id)


@interviews.get("/{interview_id}")
def get_interview(interview_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return iv_svc.serialize(iv_svc.get_owned(db, user.id, interview_id))


@interviews.post("/{interview_id}/answers")
def answer(interview_id: int, body: AnswerIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return iv_svc.submit_answer(db, user.id, interview_id, body.question_id, body.answer_text)


@interviews.post("/{interview_id}/evaluate")
def evaluate(interview_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return iv_svc.complete(db, user.id, interview_id)


# -------------------------------------------------------------- applications
@applications.post("", status_code=201)
def create_app(body: ApplicationIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return app_svc.serialize(app_svc.create(db, user.id, body), True)


@applications.get("")
def list_apps(status: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(JobApplication).where(JobApplication.user_id == user.id).order_by(JobApplication.updated_at.desc())
    if status:
        stmt = stmt.where(JobApplication.status == status)
    return [app_svc.serialize(a) for a in db.scalars(stmt)]


@applications.get("/stats")
def app_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return app_svc.stats(db, user.id)


@applications.get("/{app_id}")
def get_app(app_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return app_svc.serialize(app_svc.get_owned(db, user.id, app_id), True)


@applications.put("/{app_id}")
def update_app(app_id: int, body: ApplicationUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return app_svc.serialize(app_svc.update(db, user.id, app_id, body), True)


@applications.delete("/{app_id}", status_code=204)
def delete_app(app_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app_svc.delete(db, user.id, app_id)


# ------------------------------------------------------- resume improvement
@improve.post("/analyze")
def improve_analyze(body: ImproveAnalyzeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return improve_svc.analyze(db, user.id, body.resume_id, body.job_id)


@improve.post("/draft")
def improve_draft(body: ImproveDraftIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return improve_svc.build_draft(db, user.id, body.resume_id, [a.model_dump() for a in body.accepted], body.extra_skills)


@improve.post("/export-pdf")
def export_pdf(body: DraftIn, user: User = Depends(get_current_user)):
    pdf = improve_svc.draft_to_pdf(body.model_dump())
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="improved-resume.pdf"'})
