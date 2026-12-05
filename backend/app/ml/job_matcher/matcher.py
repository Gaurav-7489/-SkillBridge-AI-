"""Hybrid, explainable job matching.

final = w_tfidf*T + w_semantic*S + w_required*R + w_optional*O        (each component in [0, 1])

T  TF-IDF cosine similarity between resume text and job text (keyword overlap), calibrated.
S  Semantic cosine similarity (Sentence-Transformers or LSA), calibrated.
R  Weighted coverage of REQUIRED skills (weight = importance; partial credit below min level).
O  Weighted coverage of OPTIONAL skills.

Weights are configurable (settings / request). If a job lists no optional skills, the optional
weight is redistributed proportionally. The score measures alignment between a resume and a job
description. It is NOT a probability of being shortlisted or hired.
"""
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings
from app.ml.job_matcher.semantic import semantic_similarities

DISCLAIMER = (
    "This score measures how closely your resume text and skills align with the job description. "
    "It is not a prediction of whether you will be shortlisted or hired."
)
LEVEL_NAMES = {0: "none", 1: "beginner", 2: "working", 3: "proficient", 4: "expert"}


@dataclass
class MatchConfig:
    w_tfidf: float = field(default_factory=lambda: settings.match_weight_tfidf)
    w_semantic: float = field(default_factory=lambda: settings.match_weight_semantic)
    w_required: float = field(default_factory=lambda: settings.match_weight_required)
    w_optional: float = field(default_factory=lambda: settings.match_weight_optional)
    # Calibration: raw cosine -> [0,1].  tfidf: raw/cap ; semantic: (raw-lo)/(hi-lo)
    tfidf_cap: float = 0.40
    sem_lo_sbert: float = 0.15
    sem_hi_sbert: float = 0.65
    sem_lo_lsa: float = 0.10
    sem_hi_lsa: float = 0.80

    def weights(self) -> dict[str, float]:
        w = {"tfidf": self.w_tfidf, "semantic": self.w_semantic, "required": self.w_required, "optional": self.w_optional}
        w = {k: max(0.0, v) for k, v in w.items()}
        total = sum(w.values()) or 1.0
        return {k: v / total for k, v in w.items()}


@dataclass
class JobProfile:
    id: int
    title: str
    text: str  # title + description + responsibilities + qualifications
    required: list[dict]  # [{skill_id, name, importance, min_level}]
    optional: list[dict]
    experience_min: int = 0


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def label_for(score: float) -> str:
    if score >= 75:
        return "Strong match"
    if score >= 55:
        return "Good match"
    if score >= 35:
        return "Partial match"
    return "Low match"


def _coverage(items: list[dict], user_levels: dict[int, int]):
    """Return (coverage 0..1, matched, partial, missing)."""
    total = sum(i["importance"] for i in items)
    if not total:
        return None, [], [], []
    got, matched, partial, missing = 0.0, [], [], []
    for it in items:
        lvl = user_levels.get(it["skill_id"], 0)
        need = max(1, it["min_level"])
        entry = {**it, "user_level": lvl}
        if lvl >= need:
            got += it["importance"]
            matched.append(entry)
        elif lvl > 0:
            got += it["importance"] * 0.5 * (lvl / need)  # partial credit, capped at 50%
            partial.append(entry)
        else:
            missing.append(entry)
    return got / total, matched, partial, missing


def match_jobs(
    resume_text: str, user_levels: dict[int, int], jobs: list[JobProfile], config: MatchConfig | None = None,
    background: list[str] | None = None,
) -> list[dict]:
    """Score `resume_text` + skills against every job. One TF-IDF/semantic fit is shared by all jobs."""
    cfg = config or MatchConfig()
    if not jobs:
        return []
    texts = [j.text for j in jobs]
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2), min_df=1, max_features=10000)
    X = vec.fit_transform(texts + (background or []) + [resume_text])
    tfidf_raw = cosine_similarity(X[-1], X[: len(jobs)])[0]
    sem_raw, backend = semantic_similarities(resume_text, texts, background)
    lo, hi = (cfg.sem_lo_sbert, cfg.sem_hi_sbert) if backend == "sbert" else (cfg.sem_lo_lsa, cfg.sem_hi_lsa)

    results = []
    w0 = cfg.weights()
    for i, job in enumerate(jobs):
        w = dict(w0)
        req_cov, req_m, req_p, req_x = _coverage(job.required, user_levels)
        opt_cov, opt_m, opt_p, opt_x = _coverage(job.optional, user_levels)
        comps = {
            "tfidf": _clip(float(tfidf_raw[i]) / cfg.tfidf_cap),
            "semantic": _clip((float(sem_raw[i]) - lo) / (hi - lo)),
        }
        if req_cov is None:
            w["required"] = 0
        else:
            comps["required"] = req_cov
        if opt_cov is None:
            w["optional"] = 0
        else:
            comps["optional"] = opt_cov
        total_w = sum(w.values()) or 1.0
        w = {k: v / total_w for k, v in w.items()}
        score = 100 * sum(w[k] * comps.get(k, 0.0) for k in w)

        raw = {"tfidf": float(tfidf_raw[i]), "semantic": float(sem_raw[i]), "required": req_cov, "optional": opt_cov}
        components = {
            k: {
                "raw": None if raw[k] is None else round(raw[k], 4),
                "normalized": None if k not in comps else round(comps[k], 4),
                "weight": round(w.get(k, 0), 4),
                "contribution": round(100 * w.get(k, 0) * comps.get(k, 0.0), 2),
            }
            for k in ("tfidf", "semantic", "required", "optional")
        }
        matching = [_brief(x) for x in req_m + opt_m]
        improve = [_brief(x) for x in req_p + opt_p]
        missing_req = [_brief(x) for x in sorted(req_x, key=lambda s: -s["importance"])]
        missing_opt = [_brief(x) for x in sorted(opt_x, key=lambda s: -s["importance"])]
        recommended = (missing_req + [_brief(x) for x in req_p] + missing_opt)[:6]
        results.append(
            {
                "job_id": job.id,
                "score": round(score, 1),
                "label": label_for(score),
                "components": components,
                "matching_skills": matching,
                "skills_to_improve": improve,
                "missing_required": missing_req,
                "missing_optional": missing_opt,
                "recommended_skills": recommended,
                "reasons": _reasons(components, req_m, req_p, req_x, opt_m, opt_x, backend),
                "semantic_backend": backend,
                "weights": {k: round(v, 3) for k, v in w.items()},
                "disclaimer": DISCLAIMER,
            }
        )
    return results


def _brief(x: dict) -> dict:
    return {
        "skill_id": x["skill_id"],
        "name": x["name"],
        "importance": x["importance"],
        "min_level": x["min_level"],
        "user_level": x["user_level"],
    }


def _reasons(comps, req_m, req_p, req_x, opt_m, opt_x, backend) -> list[str]:
    r = []
    n_req = len(req_m) + len(req_p) + len(req_x)
    if n_req:
        r.append(f"You meet {len(req_m)} of {n_req} required skills" + (f" and partially meet {len(req_p)}" if req_p else "") + ".")
        if req_x:
            r.append("Missing required: " + ", ".join(x["name"] for x in sorted(req_x, key=lambda s: -s["importance"])[:4]) + ".")
    if opt_m:
        r.append("Bonus skills you already have: " + ", ".join(x["name"] for x in opt_m[:4]) + ".")
    t = comps["tfidf"]["normalized"]
    r.append(
        "Your resume wording overlaps strongly with the job description."
        if t >= 0.6
        else "Your resume shares some keywords with the job description."
        if t >= 0.3
        else "Your resume shares few keywords with the job description - consider tailoring it."
    )
    s = comps["semantic"]["normalized"]
    label = "Sentence-Transformer" if backend == "sbert" else "LSA"
    r.append(f"Overall topical similarity ({label} semantic model): {round(s * 100)}%.")
    return r
