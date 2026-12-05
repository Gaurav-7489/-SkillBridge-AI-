"""Pure ML-module tests (no HTTP)."""
import pytest

from app.ml.interview_evaluator.evaluator import evaluate_answer, summarise_interview
from app.ml.job_matcher.matcher import JobProfile, MatchConfig, match_jobs
from app.ml.recommendation.roadmap import generate_plan
from app.ml.resume_parser.parser import estimate_experience_months, parse_resume
from app.ml.skill_extractor.extractor import SkillExtractor

SKILLS = [
    {"id": 1, "name": "C++", "category": "PL", "skill_type": "technical", "aliases": ["cpp"]},
    {"id": 2, "name": "C", "category": "PL", "skill_type": "technical", "aliases": []},
    {"id": 3, "name": "Java", "category": "PL", "skill_type": "technical", "aliases": []},
    {"id": 4, "name": "JavaScript", "category": "PL", "skill_type": "technical", "aliases": ["js"]},
    {"id": 5, "name": "Go", "category": "PL", "skill_type": "technical", "aliases": ["golang"]},
    {"id": 6, "name": "Node.js", "category": "BE", "skill_type": "technical", "aliases": ["node js"]},
    {"id": 7, "name": "Excel", "category": "TL", "skill_type": "technical", "aliases": []},
    {"id": 8, "name": "Python", "category": "PL", "skill_type": "technical", "aliases": []},
]


def ex(text, sections=None):
    return {m.name: m for m in SkillExtractor(SKILLS).extract(sections or {"body": text}, text)}


def test_extractor_word_boundaries():
    found = ex("Experienced in JavaScript and Node.js; also C++ and Python.")
    assert set(found) == {"JavaScript", "Node.js", "C++", "Python"}  # no Java from JavaScript, no C from C++


def test_extractor_ambiguous_tokens():
    assert "C" not in ex("See Section C of the report. Go to the next page.")
    assert "Go" not in ex("Go to the next page")
    assert {"C", "Python", "Go"} <= set(ex("Languages: Python, C, Go, SQL"))
    assert "Excel" not in ex("I excel at teamwork")  # lowercase verb


def test_extractor_confidence_uses_context():
    sections = {"skills": "Python, Java", "projects": "Built a data tool in Python and tested Python code"}
    f = ex("", sections)
    assert f["Python"].confidence > f["Java"].confidence
    assert f["Python"].estimated_level >= 2 and f["Java"].estimated_level == 1
    assert "3 years of Python" and ex("5 years of experience with Python at work")["Python"].estimated_level >= 3


def test_experience_months_union_of_ranges():
    lines = ["Dev, Acme, Jan 2020 - Dec 2020", "Intern, Beta, Jun 2020 - Aug 2020"]  # overlapping
    assert estimate_experience_months(lines) == 11
    assert estimate_experience_months(["no dates here"]) == 0


def test_parser_never_guesses_name():
    parsed, _ = parse_resume("EXPERIENCE\nDeveloper at Foo 2020 - 2021\n- built stuff with Python in production systems for clients\nSKILLS\nPython")
    assert parsed["name"] is None and parsed["email"] is None and parsed["phone"] is None


def _job(i, req, opt, text):
    return JobProfile(i, f"Job {i}", text, [{"skill_id": s, "name": f"S{s}", "importance": 3, "min_level": 2} for s in req],
                      [{"skill_id": s, "name": f"S{s}", "importance": 2, "min_level": 1} for s in opt])


def test_matcher_score_monotonic_in_skills():
    jobs = [_job(1, [1, 2, 3], [4], "python backend api developer sql"), _job(2, [7, 8], [], "marketing sales excel reports")]
    low = match_jobs("python developer", {1: 2}, jobs, MatchConfig())
    high = match_jobs("python developer", {1: 3, 2: 3, 3: 3, 4: 2}, jobs, MatchConfig())
    assert high[0]["score"] > low[0]["score"]
    assert high[0]["components"]["required"]["normalized"] == 1.0
    assert [m["name"] for m in low[0]["missing_required"]] == ["S2", "S3"]


def test_matcher_weights_normalise_and_redistribute():
    cfg = MatchConfig(w_tfidf=2, w_semantic=2, w_required=4, w_optional=2)
    assert abs(sum(cfg.weights().values()) - 1) < 1e-9
    r = match_jobs("x", {1: 3}, [_job(1, [1], [], "python")], cfg)[0]  # no optional skills -> weight redistributed
    assert r["components"]["optional"]["weight"] == 0 and abs(sum(c["weight"] for c in r["components"].values()) - 1) < 0.01


def test_partial_credit_capped():
    r = match_jobs("x", {1: 1}, [_job(1, [1], [], "python")], MatchConfig(w_tfidf=0, w_semantic=0, w_optional=0))[0]
    assert r["components"]["required"]["normalized"] == 0.25  # 0.5 * (1/2)
    assert r["skills_to_improve"][0]["name"] == "S1"


Q = {"category": "technical", "difficulty": "medium", "text": "What is the difference between a process and a thread?",
     "key_points": [{"concept": "Memory", "keywords": ["shared memory", "separate memory", "memory space"]},
                    {"concept": "Overhead", "keywords": ["context switch", "lightweight"]},
                    {"concept": "Synchronisation", "keywords": ["lock", "race condition", "synchronis"]}],
     "reference_answer": "A process has its own memory space; threads share memory and need locks."}


def test_evaluator_ranks_quality_and_is_deterministic():
    good = ("A process has its own memory space while threads inside a process share memory, so threads are lightweight and cheap to context switch. "
            "However, shared memory means you need a lock to avoid a race condition, because two threads could update the same data. For example, a web server uses threads per request, then verifies behaviour with tests.")
    mid = "A process is a running program and a thread is a part of it."
    bad = "idk"
    g, m, b = (evaluate_answer(Q, a) for a in (good, mid, bad))
    assert g.score > m.score > b.score
    assert evaluate_answer(Q, good).score == g.score
    assert g.rubric["technical_correctness"] >= 8 and g.feedback["missing_concepts"] == []
    assert "Overhead" in m.feedback["missing_concepts"]
    assert evaluate_answer(Q, "").score == 0 and all(v == 0 for v in evaluate_answer(Q, "").rubric.values())


def test_evaluator_penalises_hedging_and_rewards_star():
    hedge = evaluate_answer(Q, "I am not sure, maybe threads share memory, I guess.")
    sure = evaluate_answer(Q, "Threads share memory, processes have separate memory space.")
    assert sure.rubric["technical_correctness"] > hedge.rubric["technical_correctness"]
    beh = {"category": "behavioural", "difficulty": "medium", "text": "Tell me about a time you solved a hard problem.", "key_points": [], "reference_answer": ""}
    star = ("In my final-year project our team had a bug during the demo week. My task was to find the cause. I decided to add logging, I analysed the requests, and I fixed the race condition. "
            "As a result the demo worked and we delivered on time, and I learned to test earlier.")
    flat = "I solve problems well and always work hard every day for the team and company."
    assert evaluate_answer(beh, star).score > evaluate_answer(beh, flat).score


def test_interview_summary_counts_unanswered_as_zero():
    items = [{"category": "technical", "score": 80.0, "answered": True, "rubric": dict.fromkeys(["relevance", "technical_correctness", "completeness", "clarity", "problem_solving"], 8.0), "missing_concepts": ["Overhead"]},
             {"category": "hr", "score": 0.0, "answered": False, "rubric": {}, "missing_concepts": []}]
    s = summarise_interview(items, 2)
    assert s["overall_score"] == 40.0 and s["answered"] == 1 and s["recommended_topics"] == ["Overhead"]


def test_roadmap_orders_prerequisites_and_stages():
    items = [
        {"skill_id": 1, "slug": "fastapi", "name": "FastAPI", "difficulty": 3, "est_hours": 20, "topics": ["Routing", "Pydantic"], "prerequisites": ["python"], "status": "missing", "priority_score": 5},
        {"skill_id": 2, "slug": "python", "name": "Python", "difficulty": 2, "est_hours": 30, "topics": ["Syntax"], "prerequisites": [], "status": "improve", "priority_score": 3},
        {"skill_id": 3, "slug": "kubernetes", "name": "Kubernetes", "difficulty": 4, "est_hours": 40, "topics": ["Pods"], "prerequisites": ["docker"], "status": "missing", "priority_score": 2},
    ]
    res = {1: [{"id": 10, "title": "FastAPI Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/", "provider": "FastAPI", "resource_type": "documentation"}]}
    plan = generate_plan(items, res, 10, "fresher")
    order = []
    for t in plan["tasks"]:
        if t["skill_id"] and t["skill_id"] not in order:
            order.append(t["skill_id"])
    assert order == [2, 1, 3]  # python -> fastapi -> kubernetes
    stages = [t["stage"] for t in plan["tasks"]]
    assert stages.index("beginner") < stages.index("intermediate") < stages.index("advanced")
    assert max(t["week"] for t in plan["tasks"]) == plan["total_weeks"] or plan["total_weeks"] >= max(t["week"] for t in plan["tasks"])
    assert [t["resource_id"] for t in plan["tasks"] if t["resource_id"]] == [10]
