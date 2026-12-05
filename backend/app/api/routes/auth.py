from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.ratelimit import limiter
from app.database.session import get_db
from app.schemas.auth import ForgotIn, LoginIn, RefreshIn, RegisterIn, ResetIn, TokenOut, UserOut
from app.schemas.common import Message
from app.services import auth as svc

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenOut, status_code=201)
@limiter.limit(settings.auth_rate_limit)
def register(request: Request, body: RegisterIn, db: Session = Depends(get_db)):
    return svc.register(db, body.full_name, body.email, body.password)


@router.post("/login", response_model=TokenOut)
@limiter.limit(settings.auth_rate_limit)
def login(request: Request, body: LoginIn, db: Session = Depends(get_db)):
    return svc.login(db, body.email, body.password)


@router.post("/refresh", response_model=TokenOut)
@limiter.limit("30/minute")
def refresh(request: Request, body: RefreshIn, db: Session = Depends(get_db)):
    return svc.refresh(db, body.refresh_token)


@router.post("/logout", response_model=Message)
def logout(body: RefreshIn, db: Session = Depends(get_db)):
    svc.logout(db, body.refresh_token)
    return {"message": "Logged out"}


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user)):
    return user


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot(request: Request, body: ForgotIn, db: Session = Depends(get_db)):
    token = svc.forgot_password(db, body.email)
    out = {"message": "If an account with that email exists, a reset link has been sent."}
    if settings.expose_reset_token and not settings.is_production and token:
        out["dev_reset_token"] = token  # development convenience only
    return out


@router.post("/reset-password", response_model=Message)
@limiter.limit("10/minute")
def reset(request: Request, body: ResetIn, db: Session = Depends(get_db)):
    svc.reset_password(db, body.token, body.new_password)
    return {"message": "Password updated. Please sign in."}
