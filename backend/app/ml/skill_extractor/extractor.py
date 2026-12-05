"""Taxonomy-driven skill extraction.

Approach (rule-based NLP):
1. Every skill in the taxonomy carries aliases. Each alias is compiled into a word-boundary regex.
2. The resume is segmented into sections; every match records which section(s) it appeared in.
3. Confidence and an *estimated* proficiency level are derived from transparent evidence rules
   (mentions + whether the skill is used in projects/experience rather than only listed).

The extractor never invents skills: a skill is returned only when one of its aliases literally
appears in the text.
"""
import re
from dataclasses import dataclass, field

# Aliases that are ambiguous English words / single letters: match case-sensitively and, for
# one-letter names, only in list-like contexts (e.g. "Python, C, Java").
CASE_SENSITIVE = {"c", "r", "go", "excel", "rest", "ml", "os", "oop", "dsa", "eda", "k8s", "ci/cd", "sql"}
LIST_CONTEXT_ONLY = {"c", "r", "go"}
STRICT_CASE = {"c", "r", "go", "excel", "rest", "ml", "os", "sql"}  # lowercase form is an ordinary word/too noisy
PRACTICAL_SECTIONS = {"experience", "projects"}


@dataclass
class SkillMatch:
    skill_id: int
    name: str
    category: str
    skill_type: str
    mentions: int = 0
    sections: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    confidence: float = 0.0
    estimated_level: int = 1


def _term_regex(term: str) -> str:
    esc = re.escape(term.strip())
    esc = esc.replace(r"\ ", r"[\s\-]+")  # allow "node js" / "node-js"
    return rf"(?<![\w+#.]){esc}(?![\w+#]|\.\w)"


class SkillExtractor:
    def __init__(self, skills: list[dict]):
        """skills: [{id, name, category, skill_type, aliases}]"""
        self._skills = {s["id"]: s for s in skills}
        self._patterns: list[tuple[int, re.Pattern, bool, bool]] = []
        for s in skills:
            terms = {s["name"].lower(), *[a.lower() for a in (s.get("aliases") or [])]}
            for term in terms:
                cs = term in CASE_SENSITIVE
                flags = 0 if cs else re.IGNORECASE
                # case-sensitive terms are matched against their canonical casing / upper-case form
                if cs:
                    variants = {term.upper(), term.capitalize()} | (set() if term in STRICT_CASE else {term})
                    rx = "|".join(_term_regex(v) for v in variants)
                else:
                    rx = _term_regex(term)
                self._patterns.append((s["id"], re.compile(rx, flags), term in LIST_CONTEXT_ONLY, cs))

    def extract(self, sections: dict[str, str], full_text: str | None = None) -> list[SkillMatch]:
        """sections: canonical section name -> text (use {'body': text} when unsegmented)."""
        found: dict[int, SkillMatch] = {}
        for sec_name, sec_text in sections.items():
            for sid, rx, list_only, _cs in self._patterns:
                for m in rx.finditer(sec_text):
                    if list_only and not self._list_context(sec_text, m, sec_name):
                        continue
                    sk = self._skills[sid]
                    sm = found.setdefault(
                        sid, SkillMatch(sid, sk["name"], sk["category"], sk.get("skill_type", "technical"))
                    )
                    sm.mentions += 1
                    if sec_name not in sm.sections:
                        sm.sections.append(sec_name)
                    if len(sm.evidence) < 3:
                        snippet = self._snippet(sec_text, m.start(), m.end())
                        if snippet not in sm.evidence:
                            sm.evidence.append(snippet)
        for sm in found.values():
            self._score(sm, full_text or " ".join(sections.values()))
        return sorted(found.values(), key=lambda s: (-s.confidence, s.name))

    # ---- helpers -------------------------------------------------------------------------
    @staticmethod
    def _list_context(text: str, m: re.Match, section: str) -> bool:
        before = text[max(0, m.start() - 2) : m.start()]
        after = text[m.end() : m.end() + 2]
        sep = set(",|/•;:\n")
        in_list = any(c in sep for c in before) or any(c in sep for c in after)
        return in_list and (section in {"skills", "projects", "experience", "body", "summary"})

    @staticmethod
    def _snippet(text: str, s: int, e: int, width: int = 60) -> str:
        a, b = max(0, s - width), min(len(text), e + width)
        return re.sub(r"\s+", " ", text[a:b]).strip()

    @staticmethod
    def _score(sm: SkillMatch, full_text: str) -> None:
        practical = [s for s in sm.sections if s in PRACTICAL_SECTIONS]
        conf = 0.50
        if "skills" in sm.sections:
            conf += 0.20
        if practical:
            conf += 0.20
        conf += 0.04 * min(sm.mentions - 1, 3)
        sm.confidence = round(min(conf, 0.99), 2)
        # Estimated level: 1 listed only, 2 used once, 3 used repeatedly, 4 explicit experience claim
        level = 1
        if practical:
            level = 2
        if len(practical) >= 2 or (practical and sm.mentions >= 3):
            level = 3
        rx = re.compile(rf"(\d+)\+?\s*(?:years?|yrs?)[^.\n]{{0,40}}{re.escape(sm.name)}", re.IGNORECASE)
        m = rx.search(full_text)
        if m and int(m.group(1)) >= 3:
            level = 4
        elif m:
            level = max(level, 3)
        sm.estimated_level = level
