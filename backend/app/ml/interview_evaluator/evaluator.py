"""Transparent, rubric-based interview answer evaluation.

Five criteria, each scored 0-10 from observable text features (no randomness, no hidden model):

 relevance              TF-IDF similarity to the question/reference + key-concept coverage (+ semantic
                        similarity when a Sentence-Transformer is available)
 technical_correctness  weighted coverage of the expected key concepts, minus hedging. This measures
                        *concept coverage*, not verified factual truth. For HR/behavioural answers it
                        measures specificity and substance instead.
 completeness           length vs. an expected range + coverage of key points (+ STAR structure)
 clarity                sentence length, filler words, repetition, signposting
 problem_solving        reasoning / structure / trade-off / validation language

The weighted result (0-100) is an automated practice signal. It is NOT a human interview or a
validated hiring assessment.
"""
import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.text_utils import contains_phrase, sentences, stemmed_list, word_count

CRITERIA = ["relevance", "technical_correctness", "completeness", "clarity", "problem_solving"]
CRITERIA_LABELS = {
    "relevance": "Relevance",
    "technical_correctness": "Technical correctness",
    "completeness": "Completeness",
    "clarity": "Clarity",
    "problem_solving": "Problem-solving approach",
}
WEIGHTS = {
    "technical": {"relevance": .20, "technical_correctness": .30, "completeness": .20, "clarity": .10, "problem_solving": .20},
    "hr": {"relevance": .25, "technical_correctness": .15, "completeness": .25, "clarity": .25, "problem_solving": .10},
    "behavioural": {"relevance": .20, "technical_correctness": .15, "completeness": .30, "clarity": .15, "problem_solving": .20},
    "situational": {"relevance": .20, "technical_correctness": .20, "completeness": .20, "clarity": .15, "problem_solving": .25},
}
LENGTH_TARGET = {  # (min, max) words by category then difficulty
    "technical": {"easy": (30, 110), "medium": (50, 170), "hard": (70, 240)},
    "hr": {"easy": (40, 130), "medium": (50, 150), "hard": (60, 180)},
    "behavioural": {"easy": (70, 220), "medium": (90, 260), "hard": (100, 300)},
    "situational": {"easy": (50, 170), "medium": (70, 220), "hard": (90, 260)},
}
FILLERS = ["um", "uh", "like", "basically", "you know", "kind of", "sort of", "actually", "literally", "i guess", "stuff", "things like that"]
HEDGES = ["i don't know", "i dont know", "not sure", "no idea", "i think maybe", "maybe", "i guess", "probably something"]
PS_MARKERS = {
    "reasoning": ["because", "therefore", "so that", "as a result", "which means", "since", "due to", "this allows", "in order to"],
    "steps": ["first", "second", "then", "next", "finally", "after that", "step"],
    "alternatives": ["alternatively", "instead", "trade-off", "tradeoff", "compared to", "versus", "however", "on the other hand", "pros and cons"],
    "validation": ["test", "validate", "verify", "monitor", "edge case", "measure", "metric", "debug", "review", "benchmark"],
    "examples": ["for example", "for instance", "e.g", "such as", "in my project", "in one project"],
}
STAR = {
    "situation": ["when i was", "in my", "during", "at my", "our team", "the project", "situation", "we had", "there was", "once"],
    "task": ["my task", "my role", "i was responsible", "i needed to", "the goal", "the challenge", "i had to", "objective", "was asked"],
    "action": ["i decided", "i built", "i created", "i implemented", "i worked", "i organised", "i organized", "i led", "i talked", "i proposed", "i started", "i took", "i wrote", "i analysed", "i analyzed", "i fixed", "i set up"],
    "result": ["as a result", "result", "outcome", "improved", "reduced", "increased", "delivered", "learned", "achieved", "succeeded", "it worked", "we completed", "saved"],
}


@dataclass
class EvalResult:
    rubric: dict
    score: float
    feedback: dict
    word_count: int


def _clip10(x: float) -> float:
    return round(max(0.0, min(10.0, x)), 1)


def _count(text_l: str, phrases: list[str]) -> int:
    return sum(1 for p in phrases if re.search(rf"(?<!\w){re.escape(p)}", text_l))


def evaluate_answer(question: dict, answer: str, semantic_sim: float | None = None) -> EvalResult:
    """question: {category, difficulty, text, key_points: [{concept, keywords}], reference_answer}"""
    cat = question.get("category", "technical")
    diff = question.get("difficulty", "medium")
    text = (answer or "").strip()
    wc = word_count(text)
    low = text.lower()
    key_points = question.get("key_points") or []
    stems = stemmed_list(text)

    covered, missing = [], []
    for kp in key_points:
        if any(contains_phrase(stems, kw) for kw in kp.get("keywords", [])):
            covered.append(kp["concept"])
        else:
            missing.append(kp["concept"])
    coverage = len(covered) / len(key_points) if key_points else 0.5

    # ---- relevance
    ref = " ".join([question["text"], question.get("reference_answer") or "", " ".join(k for kp in key_points for k in kp.get("keywords", []))])
    tfidf_sim = 0.0
    if wc >= 3:
        try:
            X = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit_transform([ref, text])
            tfidf_sim = float(cosine_similarity(X[0], X[1])[0][0])
        except ValueError:
            tfidf_sim = 0.0
    tfidf_n = min(1.0, tfidf_sim / 0.45)
    if semantic_sim is not None:
        sem_n = max(0.0, min(1.0, (semantic_sim - 0.15) / 0.55))
        rel = 0.35 * tfidf_n + 0.35 * min(1.0, coverage * 1.15) + 0.30 * sem_n
    else:
        rel = 0.45 * tfidf_n + 0.55 * min(1.0, coverage * 1.15)
    if wc < 8:
        rel *= 0.3
    relevance = _clip10(rel * 10)

    # ---- technical correctness / content substance
    hedges = _count(low, HEDGES)
    if cat in ("technical", "situational"):
        tech = coverage * 10 - min(2.0, hedges * 1.0)
        if wc < 8:
            tech *= 0.3
    else:  # hr / behavioural: specificity & substance
        specific = len(re.findall(r"\b\d+(?:\.\d+)?\s?(?:%|percent|hours?|days?|weeks?|months?|users?|people|members)?\b", text))
        named = len(re.findall(r"\b(?:project|team|client|course|internship|hackathon|college|deadline|bug|feature)\b", low))
        tech = 3 + min(3.5, coverage * 5) + min(1.5, specific * 0.5) + min(2.0, named * 0.5) - min(2.0, hedges)
        if wc < 15:
            tech *= 0.4
    technical = _clip10(tech)

    # ---- completeness
    lo, hi = LENGTH_TARGET.get(cat, LENGTH_TARGET["technical"]).get(diff, (50, 170))
    if wc >= lo:
        length_f = 1.0 if wc <= hi else max(0.6, 1 - (wc - hi) / (hi * 2))
    else:
        length_f = wc / lo
    star_hits = {k: _count(low, v) > 0 for k, v in STAR.items()}
    star_cov = sum(star_hits.values()) / 4
    if cat == "behavioural":
        comp = 0.5 * star_cov + 0.3 * length_f + 0.2 * coverage
    elif cat == "situational":
        comp = 0.45 * coverage + 0.3 * length_f + 0.25 * min(1, star_cov + 0.25)
    else:
        comp = 0.55 * coverage + 0.45 * length_f
    completeness = _clip10(comp * 10)

    # ---- clarity
    sents = sentences(text)
    avg_len = wc / len(sents) if sents else 0
    filler_rate = _count(low, FILLERS) / max(wc, 1)
    uniq = len(set(stems)) / max(len(stems), 1)
    signposts = _count(low, ["first", "second", "finally", "for example", "in summary", "overall", "in conclusion", "because", "therefore"])
    clar = 7.0
    if avg_len > 35:
        clar -= min(3, (avg_len - 35) / 8)
    if 0 < avg_len < 5:
        clar -= 2
    clar -= min(3.0, filler_rate * 40)
    clar -= 2.0 if uniq < 0.5 else 0
    clar += min(2.0, signposts * 0.7)
    clar += 0.5 if text[:1].isupper() and text.rstrip()[-1:] in ".!?" else 0
    if wc < 10:
        clar = min(clar, 3.0)
    clarity = _clip10(clar)

    # ---- problem solving
    groups_hit = {g: _count(low, v) for g, v in PS_MARKERS.items()}
    ps = sum(min(2, c) * 1.0 for c in groups_hit.values()) + sum(1 for c in groups_hit.values() if c) * 0.6
    if re.search(r"o\(|complexity|latency|scal", low):
        ps += 1.0
    if wc < 15:
        ps *= 0.4
    problem_solving = _clip10(ps)

    rubric = {
        "relevance": relevance, "technical_correctness": technical, "completeness": completeness,
        "clarity": clarity, "problem_solving": problem_solving,
    }
    w = WEIGHTS.get(cat, WEIGHTS["technical"])
    score = round(sum(w[c] * rubric[c] for c in CRITERIA) * 10, 1)
    if not text:
        rubric = {c: 0.0 for c in CRITERIA}
        score = 0.0

    return EvalResult(
        rubric=rubric, score=score, word_count=wc,
        feedback=_feedback(cat, rubric, covered, missing, wc, (lo, hi), star_hits, hedges, avg_len, filler_rate, groups_hit, text),
    )


def _feedback(cat, r, covered, missing, wc, rng, star_hits, hedges, avg_len, filler_rate, ps_hits, text) -> dict:
    strengths, improve = [], []
    if not text:
        return {"strengths": [], "improvements": ["No answer was submitted."], "covered_concepts": [], "missing_concepts": missing}
    if covered:
        strengths.append("You covered: " + ", ".join(covered[:4]) + ".")
    if missing and r["technical_correctness"] < 8:
        improve.append("Consider addressing: " + ", ".join(missing[:4]) + ".")
    if r["relevance"] < 4:
        improve.append("Stay closer to what the question asks; define the key term first, then explain.")
    elif r["relevance"] >= 7:
        strengths.append("Your answer is on-topic and uses the expected terminology.")
    if wc < rng[0]:
        improve.append(f"Your answer is short ({wc} words). Aim for roughly {rng[0]}-{rng[1]} words with an example.")
    elif wc > rng[1] * 1.5:
        improve.append(f"Your answer is long ({wc} words). Be more concise (target {rng[0]}-{rng[1]} words).")
    elif r["completeness"] >= 7:
        strengths.append("Good depth and appropriate length.")
    if cat == "behavioural":
        gaps = [k.capitalize() for k, v in star_hits.items() if not v]
        if gaps:
            improve.append("Use the STAR structure - add: " + ", ".join(gaps) + ".")
        else:
            strengths.append("Clear STAR structure (Situation, Task, Action, Result).")
    if hedges:
        improve.append("Avoid hedging phrases such as 'not sure' or 'maybe'; state what you do know confidently.")
    if avg_len > 35:
        improve.append("Break long sentences into shorter ones.")
    if filler_rate > 0.03:
        improve.append("Reduce filler words (like, basically, you know).")
    if r["clarity"] >= 7:
        strengths.append("Clear and well-structured writing.")
    if r["problem_solving"] < 4:
        improve.append("Explain your reasoning: use 'because', mention trade-offs, steps, and how you would verify the result.")
    elif r["problem_solving"] >= 7:
        strengths.append("You showed structured reasoning (steps, trade-offs or validation).")
    return {"strengths": strengths, "improvements": improve, "covered_concepts": covered, "missing_concepts": missing}


def summarise_interview(items: list[dict], total_questions: int) -> dict:
    """items: [{category, score, rubric, missing_concepts, skill}] for answered questions."""
    answered = [i for i in items if i["score"] is not None and i.get("answered")]
    scores = [(i["score"] if i.get("answered") else 0.0) for i in items]
    overall = round(sum(scores) / max(total_questions, 1), 1)
    rubric_avg = {c: round(sum(i["rubric"][c] for i in answered) / len(answered), 1) if answered else 0.0 for c in CRITERIA}
    by_cat: dict[str, list[float]] = {}
    for i in items:
        by_cat.setdefault(i["category"], []).append(i["score"] if i.get("answered") else 0.0)
    cat_scores = {k: round(sum(v) / len(v), 1) for k, v in by_cat.items()}

    strengths = [f"{CRITERIA_LABELS[c]}: {v}/10" for c, v in sorted(rubric_avg.items(), key=lambda x: -x[1]) if v >= 7]
    weaknesses = [f"{CRITERIA_LABELS[c]}: {v}/10" for c, v in sorted(rubric_avg.items(), key=lambda x: x[1]) if v < 5 and answered]
    best = max(cat_scores.items(), key=lambda x: x[1], default=None)
    if best and best[1] >= 60:
        strengths.append(f"Strongest category: {best[0].capitalize()} ({best[1]}/100)")
    for k, v in cat_scores.items():
        if v < 45:
            weaknesses.append(f"{k.capitalize()} questions scored {v}/100")
    skipped = total_questions - len(answered)
    if skipped:
        weaknesses.append(f"{skipped} question(s) left unanswered (scored 0)")

    suggestions = []
    for c, v in sorted(rubric_avg.items(), key=lambda x: x[1])[:2]:
        if v < 7 and answered:
            suggestions.append({
                "relevance": "Restate the question's key term and answer it directly before adding detail.",
                "technical_correctness": "Revise the core concepts for the topics listed below and practise explaining them in your own words.",
                "completeness": "Practise giving full answers: definition, how it works, an example, and a trade-off.",
                "clarity": "Use short sentences and signposts (first, then, finally, for example).",
                "problem_solving": "Show your reasoning: state assumptions, steps, alternatives and how you would validate the result.",
            }[c])
    freq: dict[str, int] = {}
    for i in items:
        for m in i.get("missing_concepts", []) or []:
            freq[m] = freq.get(m, 0) + 1
    topics = [k for k, _ in sorted(freq.items(), key=lambda x: -x[1])[:8]]
    label = "Excellent" if overall >= 80 else "Good" if overall >= 65 else "Fair" if overall >= 50 else "Needs more practice"
    return {
        "overall_score": overall, "performance_label": label, "rubric_averages": rubric_avg, "category_scores": cat_scores,
        "strengths": strengths, "weaknesses": weaknesses, "suggestions": suggestions, "recommended_topics": topics,
        "answered": len(answered), "total_questions": total_questions,
        "disclaimer": "Automated practice feedback from a transparent rubric. It is not a human interview and not a validated hiring assessment.",
    }
