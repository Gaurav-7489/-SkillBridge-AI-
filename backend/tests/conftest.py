"""Test configuration: runs against a real PostgreSQL database (TEST_DATABASE_URL), applying the
Alembic migrations so the migration path is exercised too."""
import io
import os
import tempfile

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://skillbridge:skillbridge@localhost:5432/skillbridge_test")
os.environ["DATABASE_URL"] = TEST_DB
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["ENVIRONMENT"] = "test"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="sb_uploads_")
os.environ["EXPOSE_RESET_TOKEN"] = "true"
os.environ["SEMANTIC_BACKEND"] = "lsa"  # deterministic + offline in CI

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import delete, text

from app.database.session import SessionLocal, engine
from app.main import app
from app.models import Job, User
from app.seed.seed_runner import run_seed, seed_users

SAMPLE_RESUME = """Aarav Sharma
aarav.sharma@example.com | +91 98765 43210 | github.com/aarav-sharma | linkedin.com/in/aarav-sharma

Summary
Final-year BCA student specialising in AI/ML with hands-on web development projects.

Education
Bachelor of Computer Applications (BCA), Sunrise University, 2022 - 2025
CGPA: 8.4/10

Technical Skills
Languages: Python, JavaScript, SQL
Frameworks: React, FastAPI, Tailwind CSS
Tools: Git, Docker, PostgreSQL, Postman

Experience
Software Intern, Nimbus Tech, Jun 2024 - Aug 2024
• Developed REST APIs using FastAPI and PostgreSQL for an internal dashboard.
• Responsible for writing unit tests with pytest.
• Collaborated with a team of 5 developers in agile sprints.

Projects
Resume Analyzer
• Built an NLP pipeline with spaCy and scikit-learn to extract skills from resumes.
• Created a React frontend and deployed it with Docker.
Expense Tracker
• Worked on a Flask app with SQL database.

Certifications
• Python for Data Science, NPTEL
• AWS Cloud Practitioner Essentials

Achievements
• Winner, college hackathon 2024
"""


def make_docx(text_: str) -> bytes:
    from docx import Document

    d = Document()
    for line in text_.splitlines():
        d.add_paragraph(line)
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def make_pdf(text_: str) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    b = io.BytesIO()
    c = canvas.Canvas(b, pagesize=A4)
    y = 800
    for line in text_.splitlines():
        c.drawString(40, y, line.replace("•", "-"))
        y -= 14
        if y < 40:
            c.showPage()
            y = 800
    c.save()
    return b.getvalue()


@pytest.fixture(scope="session", autouse=True)
def _database():
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "migrations"))
    command.upgrade(cfg, "head")
    with SessionLocal() as db:
        run_seed(db)
    yield


@pytest.fixture(autouse=True)
def _clean():
    yield
    with SessionLocal() as db:
        db.execute(delete(User))
        db.execute(delete(Job).where(Job.is_sample.is_(False)))
        db.commit()
        seed_users(db)
        db.commit()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin_h(client):
    return _login(client, "admin@skillbridge.ai", "Admin@12345")


@pytest.fixture
def make_student(client):
    def _make(email="stu@example.com", name="Test Student", password="Passw0rd!x"):
        r = client.post("/api/auth/register", json={"full_name": name, "email": email, "password": password})
        assert r.status_code == 201, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}, r.json()
    return _make


@pytest.fixture
def student_h(make_student):
    return make_student()[0]


@pytest.fixture
def resume_h(client, student_h):
    """A student who has already uploaded the sample resume."""
    r = client.post("/api/resumes/upload", headers=student_h, files={"file": ("resume.docx", make_docx(SAMPLE_RESUME), "application/octet-stream")})
    assert r.status_code == 201, r.text
    return student_h, r.json()
