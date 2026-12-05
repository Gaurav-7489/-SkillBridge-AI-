def mk(client, h, **kw):
    body = {"company": "Acme", "job_title": "Developer", **kw}
    r = client.post("/api/applications", headers=h, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_application_crud_and_history(client, student_h):
    a = mk(client, student_h, status="saved", notes="Referral from Sam")
    assert a["status"] == "saved" and len(a["history"]) == 1
    u = client.put(f"/api/applications/{a['id']}", headers=student_h, json={"status": "applied"}).json()
    assert u["status"] == "applied" and u["applied_date"]  # auto-stamped
    u = client.put(f"/api/applications/{a['id']}", headers=student_h, json={"status": "interview", "interview_date": "2099-01-01T10:00:00Z", "notes": "Prepare DSA"}).json()
    assert [e["to_status"] for e in u["history"]] == ["saved", "applied", "interview"]
    assert u["notes"] == "Prepare DSA"
    assert client.get(f"/api/applications/{a['id']}", headers=student_h).json()["interview_date"].startswith("2099-01-01")
    assert client.put(f"/api/applications/{a['id']}", headers=student_h, json={"status": "bogus"}).status_code == 422
    assert client.delete(f"/api/applications/{a['id']}", headers=student_h).status_code == 204
    assert client.get(f"/api/applications/{a['id']}", headers=student_h).status_code == 404


def test_application_isolation(client, student_h, make_student):
    other, _ = make_student("o4@x.com")
    a = mk(client, student_h)
    assert client.get(f"/api/applications/{a['id']}", headers=other).status_code == 404
    assert client.put(f"/api/applications/{a['id']}", headers=other, json={"status": "applied"}).status_code == 404
    assert client.delete(f"/api/applications/{a['id']}", headers=other).status_code == 404
    assert client.get("/api/applications", headers=other).json() == []
    assert client.post("/api/applications", headers=student_h, json={"company": "", "job_title": "x"}).status_code == 422


def test_application_stats(client, student_h):
    mk(client, student_h, status="saved")
    a = mk(client, student_h, status="applied")
    b = mk(client, student_h, status="applied")
    client.put(f"/api/applications/{a['id']}", headers=student_h, json={"status": "interview", "interview_date": "2099-05-05T09:00:00Z"})
    client.put(f"/api/applications/{b['id']}", headers=student_h, json={"status": "rejected"})
    s = client.get("/api/applications/stats", headers=student_h).json()
    assert s["total"] == 3 and s["by_status"]["saved"] == 1 and s["by_status"]["interview"] == 1 and s["by_status"]["rejected"] == 1
    assert s["submitted"] == 2 and s["interview_rate"] == 50.0 and len(s["upcoming_interviews"]) == 1


def test_readiness_is_database_driven(client, student_h, resume_h):
    h, _ = resume_h
    r0 = client.get("/api/analytics/readiness", headers=h).json()
    assert 0 <= r0["overall"] <= 100 and set(r0["components"]) == {"skill_coverage", "learning_progress", "interview_performance", "project_completion", "resume_completeness"}
    assert r0["components"]["resume_completeness"]["score"] > 70 and r0["components"]["learning_progress"]["has_data"] is False
    assert abs(r0["overall"] - sum(c["weight"] * c["score"] for c in r0["components"].values())) < 0.2
    assert "not a prediction" in r0["note"]
    # do real work -> score must rise
    jid = client.get("/api/jobs?q=Java Backend", headers=h).json()["items"][0]["id"]
    rm = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid}).json()
    for t in rm["tasks"][:6]:
        client.put(f"/api/roadmaps/{rm['id']}/tasks/{t['id']}", headers=h, json={"is_completed": True})
    iv = client.post("/api/interviews/start", headers=h, json={"job_role": "Backend Developer", "difficulty": "easy", "num_questions": 3}).json()
    client.post(f"/api/interviews/{iv['id']}/answers", headers=h, json={"question_id": iv["questions"][0]["question_id"], "answer_text": "I am a BCA student who built a project with Python and FastAPI. My goal is to grow as a backend developer and I learned a lot."})
    client.post(f"/api/interviews/{iv['id']}/evaluate", headers=h)
    r1 = client.get("/api/analytics/readiness", headers=h).json()
    assert r1["components"]["learning_progress"]["score"] > 0 and r1["components"]["interview_performance"]["score"] > 0
    assert r1["overall"] > r0["overall"]
    assert len(r1["history"]) >= 1 and r1["next_steps"] is not None


def test_dashboard_and_notifications(client, resume_h):
    h, _ = resume_h
    client.post("/api/jobs/match", headers=h, json={})
    d = client.get("/api/dashboard", headers=h).json()
    assert d["totals"]["skills"] > 5 and d["resume"]["completeness"] > 70
    assert d["latest_matches"] and d["recommended_roles"] and d["missing_skills"] is not None
    assert d["readiness"]["overall"] >= 0 and d["recent_activity"]
    n = client.get("/api/notifications", headers=h).json()
    assert n["unread"] >= 1 and any(x["kind"] == "resume" for x in n["items"])
    client.put(f"/api/notifications/{n['items'][0]['id']}/read", headers=h)
    client.put("/api/notifications/read-all", headers=h)
    assert client.get("/api/notifications", headers=h).json()["unread"] == 0


def test_admin_panel(client, admin_h, student_h, resume_h):
    d = client.get("/api/admin/dashboard", headers=admin_h).json()
    assert d["totals"]["students"] >= 1 and d["totals"]["jobs"] >= 20 and d["totals"]["skills"] >= 80
    a = client.get("/api/admin/analytics", headers=admin_h).json()
    assert len(a["signups_last_30_days"]) == 30 and a["top_detected_skills"] and a["jobs_by_role"]
    users = client.get("/api/admin/users?q=stu", headers=admin_h).json()
    assert users["total"] >= 1 and all("password" not in k for u in users["items"] for k in u)
    me = client.get("/api/auth/me", headers=admin_h).json()
    assert client.put(f"/api/admin/users/{me['id']}", headers=admin_h, json={"is_active": False}).status_code == 400
    assert client.delete(f"/api/admin/users/{me['id']}", headers=admin_h).status_code == 400
    assert client.get("/api/admin/analytics", headers=student_h).status_code == 403


def test_admin_skills_resources_questions_crud(client, admin_h):
    s = client.post("/api/admin/skills", headers=admin_h, json={"name": "Rust", "category": "Programming Languages", "aliases": ["rustlang"], "difficulty": 4, "est_hours": 50, "topics": ["Ownership"]})
    assert s.status_code == 201
    sid = s.json()["id"]
    assert client.post("/api/admin/skills", headers=admin_h, json={"name": "rust", "category": "x"}).status_code in (409, 422)
    assert client.put(f"/api/admin/skills/{sid}", headers=admin_h, json={"name": "Rust", "category": "Programming Languages", "difficulty": 5, "est_hours": 60}).status_code == 200
    r = client.post("/api/admin/resources", headers=admin_h, json={"skill_id": sid, "title": "The Rust Book", "url": "https://doc.rust-lang.org/book/", "provider": "Rust project"})
    assert r.status_code == 201
    assert client.post("/api/admin/resources", headers=admin_h, json={"skill_id": sid, "title": "x", "url": "javascript:alert(1)", "provider": "p"}).status_code == 422
    q = client.post("/api/admin/questions", headers=admin_h, json={"category": "technical", "difficulty": "easy", "question_text": "What is ownership in Rust?", "skill_id": sid,
                                                                "key_points": [{"concept": "Single owner", "keywords": ["owner", "ownership"]}]})
    assert q.status_code == 201
    assert client.post("/api/admin/questions", headers=admin_h, json={"category": "weird", "difficulty": "easy", "question_text": "What is ownership in Rust?"}).status_code == 422
    assert client.get("/api/admin/questions?category=technical", headers=admin_h).json()["total"] >= 40
    assert client.delete(f"/api/admin/questions/{q.json()['id']}", headers=admin_h).status_code == 204
    assert client.delete(f"/api/admin/resources/{r.json()['id']}", headers=admin_h).status_code == 204
    assert client.delete(f"/api/admin/skills/{sid}", headers=admin_h).status_code == 204
    acts = client.get("/api/admin/activity", headers=admin_h).json()
    assert {"skill.create", "resource.create", "question.create"} <= {a["action"] for a in acts}


def test_content_reports_flow(client, admin_h, student_h):
    jid = client.get("/api/jobs", headers=student_h).json()["items"][0]["id"]
    assert client.post("/api/reports", headers=student_h, json={"target_type": "job", "target_id": jid, "reason": "Looks like a duplicate listing"}).status_code == 201
    assert client.post("/api/reports", headers=student_h, json={"target_type": "user", "target_id": 1, "reason": "invalid type here"}).status_code == 422
    reps = client.get("/api/admin/reports?status=open", headers=admin_h).json()
    assert len(reps) == 1 and reps[0]["target_label"]
    assert client.put(f"/api/admin/reports/{reps[0]['id']}", headers=admin_h, json={"status": "resolved"}).status_code == 200
    assert client.get("/api/admin/reports?status=open", headers=admin_h).json() == []
    assert client.get("/api/admin/reports", headers=student_h).status_code == 403


def test_public_stats_are_real(client):
    s = client.get("/api/public/stats").json()
    assert s["jobs"] >= 20 and s["skills"] >= 80 and s["students"] >= 1
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/openapi.json").status_code == 200
