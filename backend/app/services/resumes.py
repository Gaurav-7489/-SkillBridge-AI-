import logging
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.ml.resume_parser import analysis as analysis_mod
from app.ml.resume_parser.extract_text import ExtractionError, detect_type, extract_text
from app.ml.resume_parser.parser import parse_resume
from app.models import ExtractedSkill, Resume
from app.services import skills as skills_svc
from app.services.common import notify
from app.utils import files

log = logging.getLogger("skillbridge.resume")


@lru_cache(maxsize=1)
def _nlp():
    """spaCy NER is optional (used only as a fallback for name detection)."""
    try:
        import spacy

        return spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
    except Exception:
        log.info("spaCy model not available; using rule-based name detection only")
        return None


def analyse_text(db: Session, text: str) -> dict:
    parsed, sec_text = parse_resume(text, _nlp())
    extractor = skills_svc.get_extractor(db)
    sections = {k: v for k, v in sec_text.items() if v} or {}
    header = text.split("\n\n")[0] if not sections else ""
    if parsed["sections_found"]:
        # Anything before the first heading (header/summary lines) is analysed as 'body'
        first = min((text.find(l) for l in text.splitlines() if l.strip() and l.strip().lower().rstrip(":") in parsed["sections_found"]), default=0)
        pre = text[:max(first, 0)] if first > 0 else ""
        sections = {**({"body": pre} if pre.strip() else {}), **sections}
    else:
        sections = {"body": text}
    matches = extractor.extract(sections, text)
    result = analysis_mod.analyse(parsed, sec_text, text, matches)
    return {"parsed": parsed, "sections": sec_text, "matches": matches, "analysis": result}


def process_upload(db: Session, user_id: int, filename: str, data: bytes) -> Resume:
    if not data:
        raise AppError(400, "The uploaded file is empty", "empty_file")
    if len(data) > settings.max_resume_mb * 1024 * 1024:
        raise AppError(413, f"File is too large (max {settings.max_resume_mb} MB)", "file_too_large")
    try:
        ftype = detect_type(data, filename or "")
        text = extract_text(data, ftype)
    except ExtractionError as e:
        raise AppError(422, str(e), "unreadable_document") from e

    res = analyse_text(db, text)
    rel = files.save_bytes(user_id, data, ftype)
    resume = Resume(
        user_id=user_id, filename=(filename or "resume")[:255], stored_path=rel, file_type=ftype, file_size=len(data), text=text,
        parsed={**res["parsed"], "sections": res["sections"]}, analysis=res["analysis"], completeness=res["analysis"]["completeness"],
    )
    for m in res["matches"]:
        resume.skills.append(ExtractedSkill(
            skill_id=m.skill_id, mentions=m.mentions, confidence=m.confidence, estimated_level=m.estimated_level,
            sections=m.sections, evidence=m.evidence,
        ))
    db.add(resume)
    db.flush()
    skills_svc.sync_from_latest_resume(db, user_id)
    notify(db, user_id, "resume", "Resume analysed", f"{len(res['matches'])} skills detected in {resume.filename}.", f"/app/resumes/{resume.id}")
    db.commit()
    return resume


def get_owned(db: Session, user_id: int, resume_id: int) -> Resume:
    r = db.get(Resume, resume_id)
    if not r or r.user_id != user_id:  # same 404 for foreign/non-existent: no existence leak
        raise AppError(404, "Resume not found", "not_found")
    return r


def latest_resume(db: Session, user_id: int) -> Resume | None:
    return db.scalar(select(Resume).where(Resume.user_id == user_id, Resume.status == "processed").order_by(Resume.created_at.desc(), Resume.id.desc()).limit(1))


def serialize(r: Resume, detail: bool = False) -> dict:
    out = {
        "id": r.id, "filename": r.filename, "file_type": r.file_type, "file_size": r.file_size, "status": r.status,
        "completeness": r.completeness, "created_at": r.created_at, "skill_count": len(r.skills),
    }
    if detail:
        out["text"] = r.text
        out["parsed"] = {k: v for k, v in (r.parsed or {}).items() if k != "sections"}
        out["skills"] = sorted(
            [{"skill_id": s.skill_id, "name": s.skill.name, "category": s.skill.category, "skill_type": s.skill.skill_type,
              "mentions": s.mentions, "confidence": s.confidence, "estimated_level": s.estimated_level,
              "sections": s.sections, "evidence": s.evidence} for s in r.skills],
            key=lambda x: (-x["confidence"], x["name"]),
        )
        out["analysis"] = r.analysis
    return out


def delete_resume(db: Session, user_id: int, resume_id: int) -> None:
    r = get_owned(db, user_id, resume_id)
    files.delete(r.stored_path)
    db.delete(r)
    db.flush()
    skills_svc.sync_from_latest_resume(db, user_id)
    db.commit()
