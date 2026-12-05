from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.skill import Skill


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    role_family: Mapped[str | None] = mapped_column(String(80), index=True)  # null = any role
    category: Mapped[str] = mapped_column(String(20), index=True)  # technical|hr|behavioural|situational
    difficulty: Mapped[str] = mapped_column(String(10), index=True)  # easy|medium|hard
    question_text: Mapped[str] = mapped_column(Text)
    # list of {"concept": str, "keywords": [str, ...]} -- the rubric key points
    key_points: Mapped[list] = mapped_column(JSON, default=list)
    reference_answer: Mapped[str | None] = mapped_column(Text)
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id", ondelete="SET NULL"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    skill: Mapped[Skill | None] = relationship()


class MockInterview(Base):
    __tablename__ = "mock_interviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_role: Mapped[str] = mapped_column(String(100))
    difficulty: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    answers: Mapped[list["InterviewAnswer"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan", order_by="InterviewAnswer.position"
    )
    result: Mapped["InterviewResult"] = relationship(back_populates="interview", uselist=False, cascade="all, delete-orphan")


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"
    __table_args__ = (UniqueConstraint("interview_id", "question_id", name="uq_interview_question"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(ForeignKey("mock_interviews.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("interview_questions.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    answer_text: Mapped[str | None] = mapped_column(Text)
    rubric: Mapped[dict | None] = mapped_column(JSON)  # per-criterion 0-10 scores
    score: Mapped[float | None] = mapped_column(Float)  # 0-100
    feedback: Mapped[dict | None] = mapped_column(JSON)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    interview: Mapped[MockInterview] = relationship(back_populates="answers")
    question: Mapped[InterviewQuestion] = relationship()


class InterviewResult(Base):
    __tablename__ = "interview_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(ForeignKey("mock_interviews.id", ondelete="CASCADE"), unique=True)
    overall_score: Mapped[float] = mapped_column(Float)
    data: Mapped[dict] = mapped_column(JSON)  # rubric averages, category scores, strengths, ...
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    interview: Mapped[MockInterview] = relationship(back_populates="result")
