"""FastAPI dependencies: DB session, current user, role guards."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    if not creds:
        raise AppError(401, "Not authenticated", "not_authenticated")
    payload = decode_access_token(creds.credentials)
    if not payload:
        raise AppError(401, "Invalid or expired token", "invalid_token")
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise AppError(401, "Account not found or disabled", "invalid_token")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise AppError(403, "Administrator access required", "forbidden")
    return user
