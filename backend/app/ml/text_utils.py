"""Small, dependency-free text helpers shared by the ML modules."""
import re

_STOP = set(
    "a an the and or of to in on for with at by from as is are was were be been being it its this that these those "
    "i we you he she they them my our your their me us do does did have has had will would can could should may might "
    "not no so if then than also very just about into over under between per via".split()
)

_WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.\-]*")


def normalize_ws(text: str) -> str:
    text = text.replace(" ", " ").replace("•", "•")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def stem(word: str) -> str:
    """Very light suffix stripper (good enough for keyword matching; not linguistic stemming)."""
    w = word.lower()
    for suf in ("ization", "isation", "ations", "ation", "ingly", "ments", "ment", "ness", "ing", "ies", "ied", "ed", "es", "ly", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            if suf in ("ies", "ied"):
                return w[: -len(suf)] + "y"
            return w[: -len(suf)]
    return w


def tokens(text: str) -> list[str]:
    return [t.lower().rstrip(".-") for t in _WORD.findall(text)]


def content_stems(text: str) -> set[str]:
    return {stem(t) for t in tokens(text) if t not in _STOP and len(t) > 1}


def contains_phrase(text_stems_list: list[str], phrase: str) -> bool:
    """True if `phrase` (possibly multi-word) occurs in the stemmed token list."""
    p = [stem(t) for t in tokens(phrase)]
    if not p:
        return False
    n = len(p)
    if n == 1:
        return p[0] in set(text_stems_list)
    return any(text_stems_list[i : i + n] == p for i in range(len(text_stems_list) - n + 1))


def stemmed_list(text: str) -> list[str]:
    return [stem(t) for t in tokens(text)]


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def word_count(text: str) -> int:
    return len(tokens(text))
