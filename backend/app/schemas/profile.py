from pydantic import BaseModel, ConfigDict, Field


class ProfileIn(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=150)
    phone: str | None = Field(None, max_length=30)
    location: str | None = Field(None, max_length=120)
    bio: str | None = Field(None, max_length=1500)
    university: str | None = Field(None, max_length=200)
    degree: str | None = Field(None, max_length=120)
    field_of_study: str | None = Field(None, max_length=120)
    graduation_year: int | None = Field(None, ge=1990, le=2100)
    interests: list[str] | None = None
    target_role: str | None = Field(None, max_length=120)
    experience_level: str | None = Field(None, pattern="^(fresher|junior|mid)$")
    hours_per_week: int | None = Field(None, ge=1, le=60)
    linkedin_url: str | None = Field(None, max_length=255)
    github_url: str | None = Field(None, max_length=255)


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    phone: str | None = None
    location: str | None = None
    bio: str | None = None
    university: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    graduation_year: int | None = None
    interests: list[str] = []
    target_role: str | None = None
    experience_level: str = "fresher"
    hours_per_week: int = 8
    linkedin_url: str | None = None
    github_url: str | None = None
    has_picture: bool = False
