"""Rule-based structured resume parsing (sections, contact info, education, experience, ...)."""
import re
from datetime import date

from app.ml.text_utils import normalize_ws

SECTION_PATTERNS = {
    "summary": r"(professional\s+)?(summary|profile|objective|career objective|about me)",
    "education": r"(academic\s+)?(education|qualifications?|academics)(\s+(and|&)\s+training)?",
    "experience": r"(work\s+|professional\s+|internship\s+)?(experience|employment( history)?|internships?)(\s+(and|&)\s+internships?)?",
    "projects": r"((academic|personal|key|major|selected)\s+)?projects?(\s+experience)?",
    "skills": r"((technical|core|key|it)\s+)?(skills|competencies|technologies|tech stack|skills\s*(and|&)\s*tools)",
    "certifications": r"(certifications?|certificates?|licen[sc]es?|courses|training|licen[sc]es? (and|&) certifications?)",
    "achievements": r"(achievements?|awards?|honou?rs?|accomplishments?|extra[- ]?curricular( activities)?|activities|leadership)",
    "languages": r"languages?",
    "interests": r"(interests|hobbies)",
}
_SECTION_RX = {k: re.compile(rf"^\s*(?:{v})\s*[:\-]?\s*$", re.IGNORECASE) for k, v in SECTION_PATTERNS.items()}

BULLET = re.compile(r"^\s*(?:[•\-*▪●◦–·➢✓»]|\d+[.)])\s+")
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)\d{3,4}[\s\-]?\d{3,4}(?!\d)")
LINKEDIN = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s,;|)]+", re.IGNORECASE)
GITHUB = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[^\s,;|)]+", re.IGNORECASE)

DEGREE_RX = re.compile(
    r"\b(b\.?\s?tech|m\.?\s?tech|b\.?\s?e\b|m\.?\s?e\b|bca|mca|b\.?\s?sc|m\.?\s?sc|b\.?\s?com|m\.?\s?com|bba|mba|"
    r"bachelor(?:'s)?|master(?:'s)?|ph\.?\s?d|doctorate|diploma|associate degree|high school|higher secondary|"
    r"secondary school|12th|10th|hsc|ssc|b\.?a\b|m\.?a\b)\b",
    re.IGNORECASE,
)
INSTITUTION_RX = re.compile(r"\b(university|college|institute|school|academy|polytechnic|iit|nit)\b", re.IGNORECASE)
GRADE_RX = re.compile(r"(?:cgpa|gpa|grade|percentage|score)\s*[:\-]?\s*([\d.]+\s*(?:/\s*\d+)?\s*%?)|(\d{2}(?:\.\d+)?\s*%)", re.IGNORECASE)
YEAR_RX = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
DATE_RANGE = re.compile(
    r"(?P<s>(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s+)?(?:19|20)\d{2}|\d{1,2}/(?:19|20)\d{2})"
    r"\s*(?:-|–|—|to)\s*"
    r"(?P<e>(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s+)?(?:19|20)\d{2}|\d{1,2}/(?:19|20)\d{2}|present|current|ongoing|now)",
    re.IGNORECASE,
)
NON_NAME = {"resume", "curriculum vitae", "cv", "profile", "contact", "summary", "objective"}


def split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Returns (header_lines, {section: lines}). Header = lines before the first heading."""
    header: list[str] = []
    sections: dict[str, list[str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if current:
                sections[current].append("")
            continue
        sec = _heading(line)
        if sec:
            current = sec
            sections.setdefault(current, [])
            continue
        (sections[current] if current else header).append(line)
    return header, sections


def _heading(line: str) -> str | None:
    clean = line.strip(" :-–—_*#|").strip()
    if len(clean) > 45 or len(clean.split()) > 5 or BULLET.match(line):
        return None
    for name, rx in _SECTION_RX.items():
        if rx.match(clean):
            return name
    return None


def _to_months(token: str) -> int | None:
    token = token.strip().lower().rstrip(".,")
    today = date.today()
    if token in {"present", "current", "ongoing", "now"}:
        return today.year * 12 + today.month
    m = re.match(r"(\d{1,2})/(\d{4})", token)
    if m:
        return int(m.group(2)) * 12 + int(m.group(1))
    m = re.match(r"([a-z]+)\.?,?\s+(\d{4})", token)
    if m and m.group(1)[:3] in MONTHS:
        return int(m.group(2)) * 12 + MONTHS[m.group(1)[:3]]
    m = re.match(r"(\d{4})", token)
    if m:
        return int(m.group(1)) * 12 + 6  # year only: assume mid-year
    return None


def estimate_experience_months(lines: list[str]) -> int:
    spans = []
    for m in DATE_RANGE.finditer("\n".join(lines)):
        s, e = _to_months(m.group("s")), _to_months(m.group("e"))
        if s and e and e >= s and (e - s) < 12 * 40:
            spans.append((s, e))
    spans.sort()
    total, cur_end = 0, None
    for s, e in spans:  # union of intervals so overlapping jobs are not double-counted
        if cur_end is None or s > cur_end:
            total += e - s
            cur_end = e
        elif e > cur_end:
            total += e - cur_end
            cur_end = e
    return total


def _clean_bullet(line: str) -> str:
    return BULLET.sub("", line).strip()


def parse_entries(lines: list[str]) -> list[dict]:
    """Group lines into entries: a non-bullet short line starts an entry; bullets/long lines are details."""
    entries: list[dict] = []
    cur = None
    for line in lines:
        if not line:
            continue
        is_bullet = bool(BULLET.match(line))
        if not is_bullet and len(line) <= 110 and not line.endswith("."):
            cur = {"title": line, "details": []}
            entries.append(cur)
        else:
            if cur is None:
                cur = {"title": "", "details": []}
                entries.append(cur)
            cur["details"].append(_clean_bullet(line))
    return entries


def parse_resume(text: str, nlp=None) -> dict:
    text = normalize_ws(text)
    header, secs = split_sections(text)
    sec_text = {k: "\n".join(v).strip() for k, v in secs.items()}
    head_text = "\n".join(header)

    emails = EMAIL.findall(text)
    phones = [p.strip() for p in PHONE.findall(head_text or text[:600]) if len(re.sub(r"\D", "", p)) >= 8]
    linkedin = LINKEDIN.search(text)
    github = GITHUB.search(text)

    parsed = {
        "name": _guess_name(header, nlp),
        "email": emails[0] if emails else None,
        "phone": phones[0] if phones else None,
        "linkedin": linkedin.group(0) if linkedin else None,
        "github": github.group(0) if github else None,
        "summary": sec_text.get("summary") or None,
        "education": _education(secs.get("education", [])),
        "experience": [],
        "experience_months": 0,
        "projects": [],
        "certifications": _certifications(text, secs.get("certifications", [])),
        "achievements": [_clean_bullet(l) for l in secs.get("achievements", []) if l],
        "sections_found": [k for k in secs if sec_text.get(k)],
        "word_count": len(text.split()),
    }
    exp_lines = secs.get("experience", [])
    parsed["experience"] = [e for e in parse_entries(exp_lines) if e["title"] or e["details"]]
    parsed["experience_months"] = estimate_experience_months(exp_lines)
    parsed["projects"] = [e for e in parse_entries(secs.get("projects", [])) if e["title"]]
    stated = re.search(r"(\d+(?:\.\d+)?)\+?\s*years?\s+of\s+(?:professional\s+)?experience", text, re.IGNORECASE)
    parsed["stated_years_experience"] = float(stated.group(1)) if stated else None
    return parsed, sec_text


def _guess_name(header: list[str], nlp) -> str | None:
    for line in header[:6]:
        clean = line.strip()
        if clean.lower() in NON_NAME or "@" in clean or re.search(r"\d", clean) or len(clean) > 40:
            continue
        if re.fullmatch(r"[A-Za-z][A-Za-z.'\-]+(?:\s+[A-Za-z][A-Za-z.'\-]+){1,3}", clean):
            return clean.title() if clean.isupper() else clean
    if nlp is not None and header:
        doc = nlp("\n".join(header[:6]))
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                return ent.text.strip()
    return None  # never guess


def _education(lines: list[str]) -> list[dict]:
    out, buf = [], []
    for line in lines + [""]:
        if line:
            buf.append(line)
            continue
        if buf:
            out.extend(_education_block(buf))
            buf = []
    return [e for e in out if e["degree"] or e["institution"]]


def _education_block(block: list[str]) -> list[dict]:
    entries, cur = [], None
    for line in block:
        has_deg = bool(DEGREE_RX.search(line))
        if has_deg and (cur is None or cur.get("degree")):
            cur = {"degree": _clean_bullet(line), "institution": None, "year": None, "grade": None}
            entries.append(cur)
        elif cur is None:
            cur = {"degree": None, "institution": None, "year": None, "grade": None}
            entries.append(cur)
        if INSTITUTION_RX.search(line) and not cur["institution"]:
            cur["institution"] = _clean_bullet(line)
        years = YEAR_RX.findall(line)
        if years and not cur["year"]:
            cur["year"] = years[-1]
        g = GRADE_RX.search(line)
        if g and not cur["grade"]:
            cur["grade"] = (g.group(1) or g.group(2)).strip()
    return entries


def _certifications(text: str, lines: list[str]) -> list[str]:
    certs = [_clean_bullet(l) for l in lines if l and len(l) > 4]
    if not certs:
        for line in text.splitlines():
            if re.search(r"\b(certified|certification|certificate)\b", line, re.IGNORECASE) and len(line) < 140:
                certs.append(_clean_bullet(line.strip()))
    seen, out = set(), []
    for c in certs:
        if c.lower() not in seen:
            seen.add(c.lower())
            out.append(c)
    return out[:15]
