"""Safe file storage. Files live outside any statically-served directory and are only
streamed through authenticated, ownership-checked endpoints."""
import uuid
from pathlib import Path

from app.core.config import settings


def user_dir(user_id: int) -> Path:
    d = Path(settings.upload_dir) / str(user_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_bytes(user_id: int, data: bytes, ext: str) -> str:
    """Store under a random name (never the client-supplied name). Returns path relative to upload_dir."""
    name = f"{uuid.uuid4().hex}.{ext}"
    (user_dir(user_id) / name).write_bytes(data)
    return f"{user_id}/{name}"


def resolve(rel: str) -> Path:
    base = Path(settings.upload_dir).resolve()
    p = (base / rel).resolve()
    if base not in p.parents:  # path traversal guard
        raise ValueError("invalid path")
    return p


def delete(rel: str | None) -> None:
    if not rel:
        return
    try:
        resolve(rel).unlink(missing_ok=True)
    except ValueError:
        pass
