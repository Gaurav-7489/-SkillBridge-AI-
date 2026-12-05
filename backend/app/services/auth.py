from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token, hash_password, hash_token, new_opaque_token, utcnow, verify_password,
)
from app.models import PasswordResetToken, RefreshToken, StudentProfile, User
from app.services.common import notify
from app.utils.email import send_email

_DUMMY_HASH = hash_password("dummy-password-for-timing")


def _issue_tokens(db: Session, user: User) -> dict:
    raw, hashed = new_opaque_token()
    db.add(RefreshToken(user_id=user.id, token_hash=hashed, expires_at=utcnow() + timedelta(days=settings.refresh_token_days)))
    db.commit()
    return {"access_token": create_access_token(user.id, user.role), "refresh_token": raw, "token_type": "bearer", "user": user}


def register(db: Session, full_name: str, email: str, password: str) -> dict:
    email = email.lower().strip()
    if db.scalar(select(User.id).where(User.email == email)):
        raise AppError(409, "An account with this email already exists", "email_taken")
    user = User(email=email, full_name=full_name.strip(), password_hash=hash_password(password), role="student")
    user.profile = StudentProfile(interests=[])
    db.add(user)
    db.flush()
    notify(db, user.id, "welcome", "Welcome to SkillBridge AI", "Upload your resume to get your first skill analysis.", "/app/resumes")
    db.commit()
    return _issue_tokens(db, user)


def login(db: Session, email: str, password: str) -> dict:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    # Verify against a dummy hash for unknown users so response time doesn't reveal existence
    ok = verify_password(password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok:
        raise AppError(401, "Incorrect email or password", "invalid_credentials")
    if not user.is_active:
        raise AppError(403, "This account has been disabled", "account_disabled")
    user.last_login_at = utcnow()
    return _issue_tokens(db, user)


def refresh(db: Session, raw: str) -> dict:
    rt = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw)))
    if not rt or rt.revoked or rt.expires_at < utcnow():
        raise AppError(401, "Invalid or expired refresh token", "invalid_token")
    user = db.get(User, rt.user_id)
    if not user or not user.is_active:
        raise AppError(401, "Account not found or disabled", "invalid_token")
    rt.revoked = True  # rotation: each refresh token is single-use
    return _issue_tokens(db, user)


def logout(db: Session, raw: str | None) -> None:
    if raw:
        rt = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw)))
        if rt:
            rt.revoked = True
            db.commit()


def forgot_password(db: Session, email: str) -> str | None:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if not user or not user.is_active:
        return None
    raw, hashed = new_opaque_token()
    db.add(PasswordResetToken(user_id=user.id, token_hash=hashed, expires_at=utcnow() + timedelta(minutes=settings.password_reset_minutes)))
    db.commit()
    link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw}"
    send_email(user.email, "Reset your SkillBridge AI password",
               f"Hi {user.full_name},\n\nUse this link to reset your password (valid {settings.password_reset_minutes} minutes):\n{link}\n\nIf you didn't request this, ignore this email.")
    return raw


def reset_password(db: Session, raw: str, new_password: str) -> None:
    t = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw)))
    if not t or t.used or t.expires_at < utcnow():
        raise AppError(400, "This reset link is invalid or has expired", "invalid_reset_token")
    user = db.get(User, t.user_id)
    user.password_hash = hash_password(new_password)
    t.used = True
    for rt in db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked.is_(False))):
        rt.revoked = True  # sign out everywhere
    db.commit()
