"""Rule-based resume quality analysis: completeness, strengths, weaknesses, recommendations."""
import re

from app.ml.resume_parser.parser import BULLET

ACTION_VERBS = set(
    """achieved analysed analyzed architected automated built collaborated configured contributed coordinated created
    debugged delivered deployed designed developed devised directed documented drove enhanced engineered established
    evaluated executed expanded facilitated generated implemented improved increased integrated introduced launched led
    maintained managed mentored migrated modelled modeled monitored optimised optimized orchestrated organised organized
    owned performed pioneered planned presented produced programmed proposed prototyped published reduced refactored
    researched resolved restructured reviewed scaled secured shipped simplified solved spearheaded streamlined supervised
    taught tested trained transformed translated tuned upgraded validated wrote trained fine-tuned extracted classified
    predicted visualised visualized authored administered assisted organised""".split()
)
WEAK_PHRASES = [
    r"responsible for", r"worked on", r"helped (?:to |with )?", r"duties included", r"tasked with",
    r"involved in", r"participated in", r"was part of", r"assisted with",
]
METRIC_RX = re.compile(r"(\d+(?:\.\d+)?\s?(?:%|x|k\b|m\b|\+)|\$\s?\d|₹\s?\d|\b\d{2,}\b|\b\d+\s+(?:users|students|customers|requests|records|apis|endpoints|models|projects))", re.IGNORECASE)

# Weights add up to 100
COMPLETENESS_WEIGHTS = {
    "contact": 15, "summary": 10, "education": 15, "experience": 15, "projects": 15,
    "skills": 15, "certifications": 8, "achievements": 7,
}


def bullets_of(text: str, sections: dict[str, str]) -> list[str]:
    """Bullet-style achievement lines from experience/projects (falls back to bullet lines anywhere)."""
    out = []
    for sec in ("experience", "projects"):
        for line in sections.get(sec, "").splitlines():
            line = line.strip()
            if BULLET.match(line):
                out.append(BULLET.sub("", line).strip())
            elif len(line) > 60 and line.endswith("."):
                out.append(line)
    if not out:
        out = [BULLET.sub("", l).strip() for l in text.splitlines() if BULLET.match(l)]
    return [b for b in out if len(b.split()) >= 3]


def starts_with_action_verb(bullet: str) -> bool:
    first = re.sub(r"[^a-z\-]", "", bullet.split()[0].lower()) if bullet.split() else ""
    return first in ACTION_VERBS


def has_metric(bullet: str) -> bool:
    return bool(METRIC_RX.search(bullet))


def completeness(parsed: dict) -> tuple[float, dict]:
    contact_pts = 0
    contact_pts += 5 if parsed.get("email") else 0
    contact_pts += 5 if parsed.get("phone") else 0
    contact_pts += 5 if (parsed.get("linkedin") or parsed.get("github")) else 0
    checks = {
        "contact": contact_pts,
        "summary": 10 if parsed.get("summary") else 0,
        "education": 15 if parsed.get("education") else 0,
        "experience": 15 if parsed.get("experience") else 0,
        "projects": 15 if parsed.get("projects") else 0,
        "skills": 15 if "skills" in parsed.get("sections_found", []) else 0,
        "certifications": 8 if parsed.get("certifications") else 0,
        "achievements": 7 if parsed.get("achievements") else 0,
    }
    return float(sum(checks.values())), checks


def analyse(parsed: dict, sections: dict[str, str], text: str, skills: list) -> dict:
    score, breakdown = completeness(parsed)
    bullets = bullets_of(text, sections)
    n = len(bullets)
    verb_ratio = sum(starts_with_action_verb(b) for b in bullets) / n if n else 0
    metric_ratio = sum(has_metric(b) for b in bullets) / n if n else 0
    tech = [s for s in skills if s.skill_type == "technical"]
    soft = [s for s in skills if s.skill_type == "soft"]
    words = parsed.get("word_count", 0)

    strengths, weaknesses, recs = [], [], []
    if len(tech) >= 8:
        strengths.append(f"Strong technical skill coverage ({len(tech)} technical skills detected).")
    elif len(tech) < 4:
        weaknesses.append(f"Only {len(tech)} technical skills were detected.")
        recs.append("Add a dedicated 'Technical Skills' section listing languages, frameworks, databases and tools you have really used.")
    if soft:
        strengths.append(f"Soft skills mentioned: {', '.join(s.name for s in soft[:4])}.")
    else:
        recs.append("Show soft skills through examples (teamwork, communication, leadership) rather than listing them.")
    if n and verb_ratio >= 0.7:
        strengths.append(f"{round(verb_ratio*100)}% of your bullet points start with an action verb.")
    elif n:
        weaknesses.append(f"Only {round(verb_ratio*100)}% of bullet points start with a strong action verb.")
        recs.append("Start every bullet with a strong action verb (Built, Designed, Implemented, Reduced...).")
    if n and metric_ratio >= 0.35:
        strengths.append("You quantify impact in several bullets.")
    elif n:
        weaknesses.append(f"Only {round(metric_ratio*100)}% of bullet points include numbers or measurable impact.")
        recs.append("Add real measurable outcomes (accuracy, users, time saved, dataset size) where you have them - never invent figures.")
    if n == 0:
        weaknesses.append("No bullet-point achievements were detected under Experience or Projects.")
        recs.append("Describe projects and experience with 2-4 concise bullet points each.")
    if len(parsed.get("projects", [])) >= 2:
        strengths.append(f"{len(parsed['projects'])} projects listed - good evidence of practical work.")
    else:
        weaknesses.append("Fewer than two projects detected.")
        recs.append("Add 2-3 projects with the tech stack used, your role and the outcome.")
    if parsed.get("certifications"):
        strengths.append(f"{len(parsed['certifications'])} certification(s)/course(s) listed.")
    if parsed.get("github") or parsed.get("linkedin"):
        strengths.append("Professional profile links included.")
    else:
        weaknesses.append("No LinkedIn/GitHub link found.")
        recs.append("Add your GitHub and LinkedIn URLs to the header.")
    missing = [k for k in ("summary", "education", "experience", "projects", "skills", "certifications", "achievements") if not parsed.get(k) and k not in parsed.get("sections_found", [])]
    missing = [m for m in missing if not (m == "skills" and "skills" in parsed.get("sections_found", []))]
    if "experience" in missing:
        recs.append("If you have no formal experience, add internships, freelance work, open-source or hackathons under Experience.")
    if not parsed.get("email"):
        weaknesses.append("No email address detected.")
    if words < 200:
        weaknesses.append(f"Resume is very short ({words} words).")
    elif words > 1100:
        weaknesses.append(f"Resume is long ({words} words); aim for 1-2 pages.")
        recs.append("Trim older or low-impact content to keep the resume to 1-2 pages.")
    if not parsed.get("name"):
        weaknesses.append("Your name could not be reliably detected - place it on its own line at the very top.")

    return {
        "completeness": score,
        "completeness_breakdown": breakdown,
        "missing_sections": missing,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "recommendations": recs,
        "stats": {
            "bullet_count": n,
            "action_verb_ratio": round(verb_ratio, 2),
            "metric_ratio": round(metric_ratio, 2),
            "technical_skills": len(tech),
            "soft_skills": len(soft),
            "word_count": words,
        },
    }
