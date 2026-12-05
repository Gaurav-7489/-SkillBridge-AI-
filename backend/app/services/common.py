"""Shared service helpers: pagination, notifications, admin logging."""
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AdminActivity, Notification


def paginate(db: Session, stmt, page: int, page_size: int):
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).unique().all()
    return rows, total or 0, max(1, math.ceil((total or 0) / page_size))


def page_dict(items, total, page, page_size, pages):
    return {"items": items, "total": total, "page": page, "page_size": page_size, "pages": pages}


def notify(db: Session, user_id: int, kind: str, title: str, message: str | None = None, link: str | None = None):
    db.add(Notification(user_id=user_id, kind=kind, title=title, message=message, link=link))


def log_admin(db: Session, admin_id: int, action: str, target_type: str | None = None, target_id: int | None = None, detail: str | None = None):
    db.add(AdminActivity(admin_id=admin_id, action=action, target_type=target_type, target_id=target_id, detail=(detail or "")[:300]))
