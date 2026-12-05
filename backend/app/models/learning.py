from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.skill import LearningResource, Skill


class SkillGapReport(Base):
    __tablename__ = "skill_gap_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    role_name: Mapped[str | None] = mapped_column(String(150))
    coverage: Mapped[float] = mapped_column(Float)
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200))
    target_role: Mapped[str] = mapped_column(String(150))
    hours_per_week: Mapped[int] = mapped_column(Integer, default=8)
    total_weeks: Mapped[int] = mapped_column(Integer, default=0)
    total_hours: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)  # active | archived
    target_levels: Mapped[dict] = mapped_column(JSON, default=dict)  # skill_id -> level granted on completion
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tasks: Mapped[list["RoadmapTask"]] = relationship(
        back_populates="roadmap", cascade="all, delete-orphan", order_by="RoadmapTask.position"
    )


class RoadmapTask(Base):
    __tablename__ = "roadmap_tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    roadmap_id: Mapped[int] = mapped_column(ForeignKey("learning_roadmaps.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id", ondelete="SET NULL"))
    resource_id: Mapped[int | None] = mapped_column(ForeignKey("learning_resources.id", ondelete="SET NULL"))
    stage: Mapped[str] = mapped_column(String(20))  # beginner | intermediate | advanced
    week: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)
    task_type: Mapped[str] = mapped_column(String(20))  # study | resource | practice | project
    title: Mapped[str] = mapped_column(String(250))
    description: Mapped[str | None] = mapped_column(Text)
    est_hours: Mapped[float] = mapped_column(Float, default=1)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    roadmap: Mapped[LearningRoadmap] = relationship(back_populates="tasks")
    skill: Mapped[Skill | None] = relationship()
    resource: Mapped[LearningResource | None] = relationship()
