from fastapi import APIRouter

from app.api.routes import admin, auth, jobs, learning, profile, resumes, skills

api_router = APIRouter(prefix="/api")
for r in (auth.router, profile.router, resumes.router, jobs.router, skills.router, learning.roadmaps,
          learning.interviews, learning.applications, learning.improve, admin.router):
    api_router.include_router(r)
