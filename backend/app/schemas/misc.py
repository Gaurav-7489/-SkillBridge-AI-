from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=2, max_length=60)
    skill_type: str = Field("technical", pattern="^(technical|soft)$")
    aliases: list[str] = []
    difficulty: int = Field(2, ge=1, le=5)
    est_hours: int = Field(20, ge=1, le=500)
    topics: list[str] = []
    prerequisites: list[str] = []
    description: str | None = None
    is_active: bool = True


class SkillOut(SkillIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str


class AssessItem(BaseModel):
    skill_id: int
    level: int = Field(ge=0, le=4)


class AssessIn(BaseModel):
    skills: list[AssessItem] = Field(min_length=1, max_length=200)


class RoadmapGenerateIn(BaseModel):
    job_id: int | None = None
    role: str | None = None
    hours_per_week: int | None = Field(None, ge=1, le=60)


class TaskUpdateIn(BaseModel):
    is_completed: bool


class InterviewStartIn(BaseModel):
    job_role: str = Field(min_length=2, max_length=100)
    difficulty: str = Field("medium", pattern="^(easy|medium|hard)$")
    num_questions: int = Field(8, ge=3, le=15)


class AnswerIn(BaseModel):
    question_id: int
    answer_text: str = Field(max_length=5000)


class ApplicationIn(BaseModel):
    company: str = Field(min_length=1, max_length=150)
    job_title: str = Field(min_length=1, max_length=200)
    job_id: int | None = None
    status: str = Field("saved", pattern="^(saved|applied|assessment|interview|selected|rejected)$")
    applied_date: date | None = None
    interview_date: datetime | None = None
    job_url: str | None = Field(None, max_length=500)
    notes: str | None = Field(None, max_length=4000)


class ApplicationUpdate(BaseModel):
    company: str | None = Field(None, min_length=1, max_length=150)
    job_title: str | None = Field(None, min_length=1, max_length=200)
    status: str | None = Field(None, pattern="^(saved|applied|assessment|interview|selected|rejected)$")
    applied_date: date | None = None
    interview_date: datetime | None = None
    job_url: str | None = Field(None, max_length=500)
    notes: str | None = Field(None, max_length=4000)


class ReportIn(BaseModel):
    target_type: str = Field(pattern="^(job|resource|question)$")
    target_id: int
    reason: str = Field(min_length=5, max_length=500)


class ImproveAnalyzeIn(BaseModel):
    resume_id: int
    job_id: int | None = None


class AcceptedChange(BaseModel):
    original: str
    replacement: str


class ImproveDraftIn(BaseModel):
    resume_id: int
    accepted: list[AcceptedChange] = []
    extra_skills: list[str] = []


class DraftSection(BaseModel):
    title: str
    lines: list[str]


class DraftIn(BaseModel):
    name: str = ""
    contact: str = ""
    sections: list[DraftSection]
