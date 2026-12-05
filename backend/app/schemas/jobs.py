from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobSkillIn(BaseModel):
    skill_id: int
    is_required: bool = True
    importance: int = Field(3, ge=1, le=5)
    min_level: int = Field(2, ge=1, le=4)


class JobIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    role_family: str = Field(min_length=2, max_length=80)
    company: str = Field(min_length=1, max_length=150)
    location: str = "Remote"
    work_mode: str = Field("onsite", pattern="^(onsite|hybrid|remote)$")
    employment_type: str = "full-time"
    experience_min: int = Field(0, ge=0, le=40)
    experience_max: int | None = Field(None, ge=0, le=40)
    experience_level: str = Field("entry", pattern="^(internship|entry|mid|senior)$")
    salary_range: str | None = None
    description: str = Field(min_length=20)
    responsibilities: list[str] = []
    qualifications: list[str] = []
    is_active: bool = True
    skills: list[JobSkillIn] = []


class JobSkillOut(BaseModel):
    skill_id: int
    name: str
    category: str
    is_required: bool
    importance: int
    min_level: int


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    role_family: str
    company: str
    location: str
    work_mode: str
    employment_type: str
    experience_min: int
    experience_max: int | None
    experience_level: str
    salary_range: str | None
    description: str
    responsibilities: list[str]
    qualifications: list[str]
    is_active: bool
    is_sample: bool
    created_at: datetime
    skills: list[JobSkillOut] = []
    is_saved: bool = False


class MatchWeights(BaseModel):
    tfidf: float | None = Field(None, ge=0, le=1)
    semantic: float | None = Field(None, ge=0, le=1)
    required: float | None = Field(None, ge=0, le=1)
    optional: float | None = Field(None, ge=0, le=1)


class MatchIn(BaseModel):
    job_id: int | None = None
    resume_id: int | None = None
    weights: MatchWeights | None = None
    limit: int = Field(10, ge=1, le=50)
