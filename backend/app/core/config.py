"""Application settings loaded from environment variables (see .env.example)."""
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "SkillBridge AI"
    environment: str = "development"  # development | production | test
    database_url: str = "postgresql+psycopg://skillbridge:skillbridge@localhost:5432/skillbridge"

    @field_validator("database_url")
    @classmethod
    def _normalise_db_url(cls, v: str) -> str:
        # Hosts such as Render/Heroku hand out postgres:// or postgresql:// URLs; we use the psycopg3 driver.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    # --- security ---
    secret_key: str = "change-me-in-production-please-use-a-long-random-string"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    password_reset_minutes: int = 30
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_enabled: bool = True
    auth_rate_limit: str = "10/minute"

    # --- uploads ---
    upload_dir: str = str(BASE_DIR / "uploads")
    max_resume_mb: int = 5
    max_image_mb: int = 2

    # --- email (console backend by default; SMTP optional) ---
    frontend_url: str = "http://localhost:5173"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "no-reply@skillbridge.local"
    # Dev convenience: include reset token in the API response (never enable in production)
    expose_reset_token: bool = False

    # --- demo seed accounts ---
    seed_admin_email: str = "admin@skillbridge.ai"
    seed_admin_password: str = "Admin@12345"
    seed_demo_student_email: str = "student@skillbridge.ai"
    seed_demo_student_password: str = "Student@12345"

    # --- ML configuration ---
    # Hybrid match weights (normalised to sum to 1 at runtime)
    match_weight_tfidf: float = 0.15
    match_weight_semantic: float = 0.25
    match_weight_required: float = 0.45
    match_weight_optional: float = 0.15
    semantic_backend: str = "auto"  # auto | sbert | lsa
    sbert_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # --- optional LLM feedback (never required; never changes scores) ---
    llm_base_url: str = ""  # any OpenAI-compatible endpoint
    llm_api_key: str = ""
    llm_model: str = ""

    @field_validator("environment")
    @classmethod
    def _env(cls, v: str) -> str:
        return v.lower()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def validate_for_production(self) -> None:
        if self.is_production and (self.secret_key.startswith("change-me") or len(self.secret_key) < 32):
            raise RuntimeError("SECRET_KEY must be a random string (>=32 chars) in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
