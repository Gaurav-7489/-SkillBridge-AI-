import random
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.ml.interview_evaluator import llm
from app.ml.interview_evaluator.evaluator import CRITERIA, evaluate_answer, summarise_interview
from app.models import InterviewAnswer, InterviewQuestion, InterviewResult, MockInterview
from app.services.common import notify
from app.services import analytics

CATEGORY_ORDER = ["hr", "technical", "behavioural", "situational"]
DIFF_WEIGHTS = {"easy": {"easy": 7, "medium": 3, "hard": 0}, "medium": {"easy": 2, "medium": 6, "hard": 2}, "hard": {"easy": 0, "medium": 4, "hard": 6}}


def _category_counts(n: int) -> dict[str, int]:
    c = {"hr": max(1, round(n * 0.15)), "behavioural": max(1, round(n * 0.2)), "situational": max(1, round(n * 0.15))}
    c["technical"] = max(1, n - sum(c.values()))
    return c


def start(db: Session, user_id: int, job_role: str, difficulty: str, n: int) -> MockInterview:
    pool = db.scalars(select(InterviewQuestion).where(InterviewQuestion.is_active.is_(True))).all()
    role_l = job_role.strip().lower()
    pool = [q for q in pool if q.role_family is None or q.role_family.lower() == role_l or q.category != "technical" and q.role_family is None]
    rng = random.Random()
    chosen: list[InterviewQuestion] = []
    for cat, cnt in _category_counts(n).items():
        cand = [q for q in pool if q.category == cat and q not in chosen]
        weights = [DIFF_WEIGHTS[difficulty][q.difficulty] * (3 if (q.role_family or "").lower() == role_l else 1) + 0.01 for q in cand]
        for _ in range(min(cnt, len(cand))):
            pick = rng.choices(range(len(cand)), weights=weights)[0]
            chosen.append(cand.pop(pick))
            weights.pop(pick)
    if len(chosen) < n:  # top up from anything left
        rest = [q for q in pool if q not in chosen]
        rng.shuffle(rest)
        chosen += rest[: n - len(chosen)]
    if not chosen:
        raise AppError(422, "No interview questions are available for this role yet", "no_questions")
    chosen.sort(key=lambda q: CATEGORY_ORDER.index(q.category))
    iv = MockInterview(user_id=user_id, job_role=job_role.strip(), difficulty=difficulty)
    for i, q in enumerate(chosen, 1):
        iv.answers.append(InterviewAnswer(question_id=q.id, position=i))
    db.add(iv)
    db.commit()
    return get_owned(db, user_id, iv.id)


def get_owned(db: Session, user_id: int, interview_id: int) -> MockInterview:
    iv = db.scalar(select(MockInterview).options(joinedload(MockInterview.answers).joinedload(InterviewAnswer.question), joinedload(MockInterview.result)).where(MockInterview.id == interview_id))
    if not iv or iv.user_id != user_id:
        raise AppError(404, "Interview not found", "not_found")
    return iv


def _q_dict(q: InterviewQuestion) -> dict:
    return {"category": q.category, "difficulty": q.difficulty, "text": q.question_text, "key_points": q.key_points, "reference_answer": q.reference_answer}


def submit_answer(db: Session, user_id: int, interview_id: int, question_id: int, text: str) -> dict:
    iv = get_owned(db, user_id, interview_id)
    if iv.status != "in_progress":
        raise AppError(409, "This interview is already completed", "interview_completed")
    ans = next((a for a in iv.answers if a.question_id == question_id), None)
    if not ans:
        raise AppError(404, "Question is not part of this interview", "not_found")
    text = text.strip()
    sim = None
    from app.ml.job_matcher.semantic import sbert_available, semantic_similarities
    if text and ans.question.reference_answer and sbert_available():
        sims, backend = semantic_similarities(text, [ans.question.reference_answer])
        sim = sims[0] if backend == "sbert" else None
    r = evaluate_answer(_q_dict(ans.question), text, sim)
    ans.answer_text, ans.rubric, ans.score, ans.feedback = text, r.rubric, r.score, {**r.feedback, "word_count": r.word_count}
    ans.answered_at = datetime.now(timezone.utc)
    db.commit()
    return answer_dict(ans, reveal=False)


def answer_dict(a: InterviewAnswer, reveal: bool) -> dict:
    out = {
        "question_id": a.question_id, "position": a.position, "category": a.question.category, "difficulty": a.question.difficulty,
        "question": a.question.question_text, "answer_text": a.answer_text, "answered": bool(a.answer_text),
        "score": a.score, "rubric": a.rubric, "feedback": a.feedback,
    }
    if reveal:  # reference answer is shown only after the interview is finished
        out["reference_answer"] = a.question.reference_answer
    return out


def complete(db: Session, user_id: int, interview_id: int) -> dict:
    iv = get_owned(db, user_id, interview_id)
    if iv.status == "completed" and iv.result:
        return serialize(iv)
    if not any(a.answer_text for a in iv.answers):
        raise AppError(400, "Answer at least one question before finishing the interview", "no_answers")
    items = [{
        "category": a.question.category, "score": a.score or 0.0, "answered": bool(a.answer_text),
        "rubric": a.rubric or {c: 0 for c in CRITERIA}, "missing_concepts": (a.feedback or {}).get("missing_concepts", []),
    } for a in iv.answers]
    summary = summarise_interview(items, len(iv.answers))
    note = llm.narrative_feedback(iv.job_role, summary)
    if note:
        summary["coach_note"] = note
    iv.status, iv.completed_at = "completed", datetime.now(timezone.utc)
    iv.result = InterviewResult(overall_score=summary["overall_score"], data=summary)
    notify(db, user_id, "interview", "Mock interview completed", f"You scored {summary['overall_score']}/100 ({summary['performance_label']}).", f"/app/interviews/{iv.id}")
    db.flush()
    analytics.snapshot(db, user_id)
    db.commit()
    return serialize(get_owned(db, user_id, interview_id))


def serialize(iv: MockInterview) -> dict:
    done = iv.status == "completed"
    return {
        "id": iv.id, "job_role": iv.job_role, "difficulty": iv.difficulty, "status": iv.status, "started_at": iv.started_at,
        "completed_at": iv.completed_at, "total_questions": len(iv.answers), "answered": sum(1 for a in iv.answers if a.answer_text),
        "questions": [answer_dict(a, reveal=done) for a in iv.answers],
        "result": iv.result.data if iv.result else None, "overall_score": iv.result.overall_score if iv.result else None,
    }


def history(db: Session, user_id: int) -> list[dict]:
    rows = db.scalars(select(MockInterview).options(joinedload(MockInterview.result), joinedload(MockInterview.answers)).where(MockInterview.user_id == user_id).order_by(MockInterview.started_at.desc())).unique().all()
    return [{
        "id": iv.id, "job_role": iv.job_role, "difficulty": iv.difficulty, "status": iv.status, "started_at": iv.started_at,
        "completed_at": iv.completed_at, "total_questions": len(iv.answers), "answered": sum(1 for a in iv.answers if a.answer_text),
        "overall_score": iv.result.overall_score if iv.result else None,
    } for iv in rows]
