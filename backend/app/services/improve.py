"""Resume improvement assistant (see app/ml/resume_parser/improver.py for the no-fabrication rules)."""
import io

from sqlalchemy.orm import Session

from app.ml.resume_parser import improver
from app.ml.resume_parser.analysis import bullets_of
from app.ml.text_utils import content_stems
from app.services import jobs as jobs_svc
from app.services import resumes as resumes_svc
from app.services import skills as skills_svc


def _resume_skill_names(resume) -> set[str]:
    return {s.skill.name for s in resume.skills}


def analyze(db: Session, user_id: int, resume_id: int, job_id: int | None) -> dict:
    resume = resumes_svc.get_owned(db, user_id, resume_id)
    parsed = resume.parsed or {}
    sections = parsed.get("sections", {})
    bullets = bullets_of(resume.text or "", sections)
    extractor = skills_svc.get_extractor(db)

    def skills_in(text: str) -> list[str]:
        return [m.name for m in extractor.extract({"body": text}, text)]

    out = {
        "resume_id": resume.id,
        "bullet_suggestions": improver.bullet_suggestions(bullets),
        "project_suggestions": improver.project_suggestions(parsed.get("projects", []), skills_in),
        "skills_presentation": improver.group_skills([{"name": s.skill.name, "category": s.skill.category} for s in resume.skills]),
        "job": None, "missing_keywords": [], "other_terms": [],
        "guidance": "Review each suggestion, edit it so it is accurate, then accept it. Add job keywords only for skills you genuinely have.",
    }
    if job_id:
        job = jobs_svc.get_job(db, job_id)
        have = _resume_skill_names(resume)
        out["job"] = {"id": job.id, "title": job.title, "company": job.company}
        out["missing_keywords"] = [
            {"name": js.skill.name, "is_required": js.is_required, "importance": js.importance,
             "advice": "Add this to your resume only if you have genuinely used it; otherwise treat it as a learning goal."}
            for js in sorted(job.skills, key=lambda s: (not s.is_required, -s.importance)) if js.skill.name not in have
        ]
        # Important job-description terms that never appear in the resume (non-taxonomy words)
        job_terms = content_stems(job.description + " " + " ".join(job.responsibilities or []) + " " + " ".join(job.qualifications or []))
        resume_terms = content_stems(resume.text or "")
        words = {}
        for w in (job.description + " " + " ".join(job.responsibilities or [])).split():
            wl = w.strip(".,;:()").lower()
            if len(wl) > 5 and wl.isalpha():
                words.setdefault(wl, 0)
                words[wl] += 1
        from app.ml.text_utils import stem
        out["other_terms"] = sorted({w for w in words if stem(w) in job_terms and stem(w) not in resume_terms})[:12]
    return out


def build_draft(db: Session, user_id: int, resume_id: int, accepted: list[dict], extra_skills: list[str]) -> dict:
    resume = resumes_svc.get_owned(db, user_id, resume_id)
    parsed = resume.parsed or {}
    grouped = improver.group_skills([{"name": s.skill.name, "category": s.skill.category} for s in resume.skills])
    known = {s.skill.name for s in resume.skills}
    extras = [s for s in extra_skills if s not in known]
    return improver.build_draft(parsed, parsed.get("sections", {}), accepted, extras, grouped)


def draft_to_pdf(draft: dict) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer
    from xml.sax.saxutils import escape

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm, title=draft.get("name") or "Resume")
    name_s = ParagraphStyle("n", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor="#0b1f4d")
    contact_s = ParagraphStyle("c", fontName="Helvetica", fontSize=9, leading=12, textColor="#475569")
    h_s = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor="#1d4ed8", spaceBefore=8)
    p_s = ParagraphStyle("p", fontName="Helvetica", fontSize=10, leading=13.5)
    story = []
    if draft.get("name"):
        story.append(Paragraph(escape(draft["name"]), name_s))
    if draft.get("contact"):
        story.append(Paragraph(escape(draft["contact"]), contact_s))
    for sec in draft.get("sections", []):
        story += [Paragraph(escape(sec["title"]).upper(), h_s), HRFlowable(width="100%", thickness=0.6, color="#cbd5e1"), Spacer(1, 3)]
        for line in sec["lines"]:
            if line.startswith("• "):
                story.append(Paragraph(escape(line[2:]), ParagraphStyle("b", parent=p_s, leftIndent=10, bulletIndent=0), bulletText="•"))
            else:
                story.append(Paragraph(escape(line), p_s))
    if not story:
        story.append(Paragraph("(empty draft)", p_s))
    doc.build(story)
    return buf.getvalue()
