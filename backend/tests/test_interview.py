GOOD = ("A list is mutable so you can change it after creation, while a tuple is immutable and cannot be modified. Lists use square brackets and tuples use parentheses. "
        "Because a tuple is hashable it can be used as a dictionary key, and it is slightly faster and uses less memory, so I use tuples for fixed records. "
        "For example, coordinates are a tuple but a shopping cart is a list.")


def start(client, h, **kw):
    body = {"job_role": "Backend Developer", "difficulty": "medium", "num_questions": 6, **kw}
    r = client.post("/api/interviews/start", headers=h, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_start_selects_balanced_questions(client, student_h):
    iv = start(client, student_h, num_questions=8)
    assert iv["status"] == "in_progress" and iv["total_questions"] == 8
    cats = [q["category"] for q in iv["questions"]]
    assert "technical" in cats and "hr" in cats and "behavioural" in cats
    assert cats.index("hr") < cats.index("technical")  # warm-up first
    assert len({q["question_id"] for q in iv["questions"]}) == 8
    assert all("reference_answer" not in q for q in iv["questions"])  # hidden until finished
    assert client.post("/api/interviews/start", headers=student_h, json={"job_role": "x", "difficulty": "impossible"}).status_code == 422


def test_answer_scoring_is_rubric_based_and_deterministic(client, student_h):
    iv = start(client, student_h)
    tech = next(q for q in iv["questions"] if q["category"] == "technical")
    r1 = client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": tech["question_id"], "answer_text": GOOD}).json()
    assert set(r1["rubric"]) == {"relevance", "technical_correctness", "completeness", "clarity", "problem_solving"}
    assert all(0 <= v <= 10 for v in r1["rubric"].values()) and 0 <= r1["score"] <= 100
    r2 = client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": tech["question_id"], "answer_text": GOOD}).json()
    assert r1["score"] == r2["score"]  # deterministic
    assert r1["feedback"]["strengths"] is not None and "improvements" in r1["feedback"]


def test_answer_belonging_and_status_checks(client, student_h, make_student):
    iv = start(client, student_h)
    other, _ = make_student("o3@x.com")
    qid = iv["questions"][0]["question_id"]
    assert client.get(f"/api/interviews/{iv['id']}", headers=other).status_code == 404
    assert client.post(f"/api/interviews/{iv['id']}/answers", headers=other, json={"question_id": qid, "answer_text": "x" * 30}).status_code == 404
    assert client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": 999999, "answer_text": "hello"}).status_code == 404
    assert client.post(f"/api/interviews/{iv['id']}/evaluate", headers=student_h).status_code == 400  # nothing answered


def test_full_interview_flow_and_report(client, student_h):
    iv = start(client, student_h, num_questions=5)
    for i, q in enumerate(iv["questions"]):
        if i == len(iv["questions"]) - 1:
            break  # leave the last question unanswered on purpose
        text = GOOD if q["category"] == "technical" else "Um, I basically don't know."
        client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": q["question_id"], "answer_text": text})
    res = client.post(f"/api/interviews/{iv['id']}/evaluate", headers=student_h)
    assert res.status_code == 200
    d = res.json()
    assert d["status"] == "completed"
    r = d["result"]
    assert 0 <= r["overall_score"] <= 100 and r["performance_label"] and r["category_scores"] and r["rubric_averages"]
    assert r["answered"] == 4 and r["total_questions"] == 5 and any("unanswered" in w for w in r["weaknesses"])
    assert "not a human interview" in r["disclaimer"]
    assert all("reference_answer" in q for q in d["questions"])  # revealed after completion
    assert client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": iv["questions"][0]["question_id"], "answer_text": "late"}).status_code == 409
    hist = client.get("/api/interviews/history", headers=student_h).json()
    assert len(hist) == 1 and hist[0]["overall_score"] == r["overall_score"]
    assert client.post(f"/api/interviews/{iv['id']}/evaluate", headers=student_h).json()["result"]["overall_score"] == r["overall_score"]  # idempotent


def test_good_answer_beats_bad_answer(client, student_h):
    iv = start(client, student_h, difficulty="easy")
    q = next(q for q in iv["questions"] if q["category"] == "technical")
    good = client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": q["question_id"], "answer_text": GOOD if "list and a tuple" in q["question"] else "Because it is important, first we define the concept, then explain how it works, for example in a project, and finally verify and test the result to handle edge cases."}).json()
    bad = client.post(f"/api/interviews/{iv['id']}/answers", headers=student_h, json={"question_id": q["question_id"], "answer_text": "idk"}).json()
    assert good["score"] > bad["score"] and bad["score"] < 15
