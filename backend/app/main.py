import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.ratelimit import limiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings.validate_for_production()

app = FastAPI(
    title="SkillBridge AI API",
    version="1.0.0",
    description="Career intelligence & skill-gap analysis platform. Interactive docs: /docs, schema: /openapi.json",
    docs_url="/docs", redoc_url="/redoc",
)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def _rl(request: Request, exc: RateLimitExceeded):
    return JSONResponse({"error": {"code": "rate_limited", "message": "Too many requests. Please slow down and try again shortly.", "details": None}}, status_code=429)


register_error_handlers(app)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")  # allows same-origin PDF preview iframes
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    return resp


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "app": settings.app_name}


app.include_router(api_router)
