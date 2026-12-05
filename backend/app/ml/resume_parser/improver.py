"""Resume improvement suggestions.

Every suggestion is a *proposal* the student reviews. The engine only:
  * rewrites weak phrasing without adding facts (e.g. "Responsible for managing X" -> "Managed X"),
  * adds clearly-marked placeholders such as [add measurable result] that the student must fill in,
  * flags job keywords that are missing - to be added only if the student genuinely has the skill.
It never invents employers, titles, dates, degrees, certifications or achievements.
"""
import re
import uuid

from app.ml.resume_parser.analysis import ACTION_VERBS, WEAK_PHRASES, has_metric, starts_with_action_verb

GERUND_TO_PAST = {
    "managing": "Managed", "developing": "Developed", "building": "Built", "designing": "Designed", "creating": "Created",
    "maintaining": "Maintained", "testing": "Tested", "writing": "Wrote", "implementing": "Implemented", "leading": "Led",
    "analysing": "Analysed", "analyzing": "Analyzed", "handling": "Handled", "coordinating": "Coordinated",
    "organising": "Organised", "organizing": "Organized", "preparing": "Prepared", "deploying": "Deployed",
    "monitoring": "Monitored", "optimizing": "Optimized", "optimising": "Optimised", "supporting": "Supported",
    "conducting": "Conducted", "training": "Trained", "researching": "Researched", "integrating": "Integrated",
    "debugging": "Debugged", "documenting": "Documented", "automating": "Automated", "reviewing": "Reviewed",
    "delivering": "Delivered", "maintaining": "Maintained", "providing": "Provided", "performing": "Performed",
}
PLACEHOLDER = "[add measurable result, e.g. %, time saved, users, dataset size]"
FIRST_PERSON = re.compile(r"^(i|we)\s+(?:was|am|have|had|did)?\s*", re.IGNORECASE)


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def _sid() -> str:
    return uuid.uuid4().hex[:8]


def bullet_suggestions(bullets: list[str], limit: int = 25) -> list[dict]:
    out: list[dict] = []
    for b in bullets:
        text = b.strip()
        low = text.lower()
        sugg = None
        # 1. weak lead phrases -> safe verb rewrite
        for wp in WEAK_PHRASES:
            m = re.match(rf"^({wp})\s*(\w+)?\s*(.*)$", low)
            if m:
                word = (m.group(2) or "")
                rest_start = len(m.group(1)) + 1
                if word in GERUND_TO_PAST:
                    rewritten = GERUND_TO_PAST[word] + " " + text[rest_start + len(word) :].strip()
                    reason = f"'{m.group(1).strip().capitalize()}' is passive. Starting with the action verb '{GERUND_TO_PAST[word]}' is stronger and says the same thing."
                    sugg = {"type": "weak_phrase", "suggested": rewritten, "reason": reason, "needs_input": False}
                else:
                    rewritten = "[Action verb that reflects what you actually did] " + text[len(m.group(1)) :].strip()
                    sugg = {
                        "type": "weak_phrase", "suggested": rewritten, "needs_input": True,
                        "reason": f"'{m.group(1).strip().capitalize()}' describes duties, not impact. Replace the bracket with a verb that is true for you (built, designed, tested, analysed...).",
                    }
                break
        if sugg is None and FIRST_PERSON.match(text):
            rewritten = _cap(FIRST_PERSON.sub("", text))
            sugg = {"type": "first_person", "suggested": rewritten, "needs_input": False,
                    "reason": "Resumes avoid first-person pronouns; start directly with the action."}
        if sugg is None and not starts_with_action_verb(text):
            sugg = {"type": "no_action_verb", "suggested": "[Action verb] " + text[:1].lower() + text[1:], "needs_input": True,
                    "reason": "Begin the bullet with a strong action verb that accurately describes your contribution."}
        base = sugg["suggested"] if sugg else text
        if not has_metric(text) and len(text.split()) >= 5:
            if sugg is None:
                sugg = {"type": "no_metric", "suggested": f"{text.rstrip('.')} - {PLACEHOLDER}", "needs_input": True,
                        "reason": "No measurable outcome. Add a real number or concrete result if you have one - leave the bullet as is if you don't."}
            else:
                sugg["suggested"] = f"{base.rstrip('.')} - {PLACEHOLDER}"
                sugg["needs_input"] = True
                sugg["reason"] += " Also add a measurable result if you have one."
        elif len(text.split()) < 6 and sugg is None:
            sugg = {"type": "too_short", "suggested": text + " - [explain what, how (tools used) and the outcome]", "needs_input": True,
                    "reason": "Very short bullet. Say what you did, with which tools, and what it achieved."}
        if sugg:
            sugg.update({"id": _sid(), "original": text})
            out.append(sugg)
        if len(out) >= limit:
            break
    return out


def project_suggestions(projects: list[dict], skill_names_by_text) -> list[dict]:
    out = []
    for p in projects:
        title = p.get("title", "")
        details = p.get("details", [])
        body = title + " " + " ".join(details)
        used = skill_names_by_text(body)
        notes = []
        if len(details) < 2:
            notes.append("Add 2-3 bullets: the problem, what you built, and the outcome.")
        if not used:
            notes.append("Mention the technologies used (only those you actually used).")
        if not any(has_metric(d) for d in details):
            notes.append("Add a measurable result if available (users, accuracy, performance, dataset size).")
        if notes:
            out.append({"id": _sid(), "project": title or "(untitled project)", "detected_tech": used, "suggestions": notes})
    return out


def group_skills(detected: list[dict]) -> list[dict]:
    """Present *detected* skills grouped by category (no new skills added)."""
    groups: dict[str, list[str]] = {}
    for s in detected:
        groups.setdefault(s["category"], []).append(s["name"])
    return [{"category": c, "skills": sorted(v)} for c, v in sorted(groups.items())]


def build_draft(parsed: dict, sections: dict[str, str], accepted: list[dict], extra_skills: list[str], grouped: list[dict]) -> dict:
    """Assemble a plain, ATS-friendly draft. `accepted` = [{original, replacement}] chosen by the student."""
    def apply(text: str) -> str:
        for a in accepted:
            orig, new = a.get("original", ""), a.get("replacement", "")
            if orig and new and orig in text:
                text = text.replace(orig, new)
        return text

    out_sections = []
    if parsed.get("summary"):
        out_sections.append({"title": "Summary", "lines": [apply(parsed["summary"])]})
    skill_lines = []
    for g in grouped:
        names = list(g["skills"])
        skill_lines.append(f"{g['category']}: {', '.join(names)}")
    if extra_skills:
        skill_lines.append("Additional (confirmed by you): " + ", ".join(sorted(set(extra_skills))))
    if skill_lines:
        out_sections.append({"title": "Skills", "lines": skill_lines})
    for key, title in (("experience", "Experience"), ("projects", "Projects")):
        entries = parsed.get(key) or []
        lines = []
        for e in entries:
            if e.get("title"):
                lines.append(e["title"])
            lines.extend("• " + apply(d) for d in e.get("details", []))
        if lines:
            out_sections.append({"title": title, "lines": lines})
    edu = []
    for e in parsed.get("education") or []:
        bits = [x for x in (e.get("degree"), e.get("institution"), e.get("year")) if x]
        if bits:
            edu.append(" | ".join(bits) + (f" | {e['grade']}" if e.get("grade") else ""))
    if edu:
        out_sections.append({"title": "Education", "lines": edu})
    if parsed.get("certifications"):
        out_sections.append({"title": "Certifications", "lines": ["• " + c for c in parsed["certifications"]]})
    if parsed.get("achievements"):
        out_sections.append({"title": "Achievements", "lines": ["• " + a for a in parsed["achievements"]]})
    contact = " | ".join(x for x in (parsed.get("email"), parsed.get("phone"), parsed.get("linkedin"), parsed.get("github")) if x)
    return {"name": parsed.get("name") or "", "contact": contact, "sections": out_sections}
