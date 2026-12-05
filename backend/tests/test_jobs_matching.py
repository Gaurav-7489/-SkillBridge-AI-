def test_browse_search_filter_paginate(client, student_h):
    r = client.get("/api/jobs?page_size=5", headers=student_h).json()
    assert r["total"] >= 20 and len(r["items"]) == 5 and r["pages"] >= 4 and r["page"] == 1
    p2 = client.get("/api/jobs?page_size=5&page=2", headers=student_h).json()
    assert {j["id"] for j in r["items"]}.isdisjoint({j["id"] for j in p2["items"]})
    q = client.get("/api/jobs?q=FastAPI", headers=student_h).json()
    assert q["total"] >= 1 and all("fastapi" in (j["title"] + j["description"] + str(j["skills"])).lower() for j in q["items"])
    role = client.get("/api/jobs?role=Data Scientist", headers=student_h).json()
    assert role["total"] >= 2 and all(j["role_family"] == "Data Scientist" for j in role["items"])
    lvl = client.get("/api/jobs?level=internship", headers=student_h).json()
    assert lvl["total"] >= 1 and all(j["experience_level"] == "internship" for j in lvl["items"])
    mode = client.get("/api/jobs?mode=remote", headers=student_h).json()
    assert all(j["work_mode"] == "remote" for j in mode["items"])
    assert client.get("/api/jobs?q=zzzzqqq", headers=student_h).json()["total"] == 0
    roles = client.get("/api/jobs/roles", headers=student_h).json()
    assert "Backend Developer" in roles


def test_filter_by_skill(client, student_h):
    skills = client.get("/api/skills?q=Docker", headers=student_h).json()
    sid = skills[0]["id"]
    r = client.get(f"/api/jobs?skill_ids={sid}", headers=student_h).json()
    assert r["total"] >= 1
    for j in r["items"]:
        assert sid in {s["skill_id"] for s in j["skills"]}


def test_job_detail_and_404(client, student_h):
    jid = client.get("/api/jobs", headers=student_h).json()["items"][0]["id"]
    d = client.get(f"/api/jobs/{jid}", headers=student_h).json()
    assert d["qualifications"] and d["responsibilities"] and d["skills"] and d["description"]
    assert client.get("/api/jobs/999999", headers=student_h).status_code == 404


def test_match_requires_resume(client, student_h):
    r = client.post("/api/jobs/match", headers=student_h, json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "no_resume"


def test_match_is_explainable(client, resume_h):
    h, _ = resume_h
    r = client.post("/api/jobs/match", headers=h, json={"limit": 30}).json()
    res = r["results"]
    assert len(res) >= 20 and res == sorted(res, key=lambda x: -x["score"])
    top = res[0]
    assert 0 <= top["score"] <= 100 and top["label"]
    assert set(top["components"]) == {"tfidf", "semantic", "required", "optional"}
    assert abs(sum(c["weight"] for c in top["components"].values()) - 1) < 0.01
    assert abs(sum(c["contribution"] for c in top["components"].values()) - top["score"]) < 0.5  # contributions add up to the score
    assert top["matching_skills"] and top["reasons"] and "not a prediction" in top["disclaimer"]
    assert top["semantic_backend"] == "lsa"
    # the resume is a Python/FastAPI/React profile -> a backend/full-stack job must beat a DevOps/ML job
    by_title = {x["job"]["title"]: x for x in res}
    assert by_title["Python Backend Developer (FastAPI)"]["score"] > by_title["Junior DevOps Engineer"]["score"]
    assert by_title["Python Backend Developer (FastAPI)"]["score"] > by_title["Java Backend Engineer"]["score"]
    java = by_title["Java Backend Engineer"]
    assert "Java" in {s["name"] for s in java["missing_required"]}
    assert not ({s["name"] for s in java["missing_required"]} & {s["name"] for s in java["matching_skills"]})


def test_match_single_job_and_weights(client, resume_h):
    h, _ = resume_h
    jid = next(j["id"] for j in client.get("/api/jobs?q=FastAPI", headers=h).json()["items"] if "Backend" in j["title"])
    base = client.post("/api/jobs/match", headers=h, json={"job_id": jid}).json()["results"]
    assert len(base) == 1
    only_skills = client.post("/api/jobs/match", headers=h, json={"job_id": jid, "weights": {"tfidf": 0, "semantic": 0, "required": 1, "optional": 0}}).json()["results"][0]
    assert only_skills["components"]["required"]["weight"] == 1.0 and only_skills["components"]["tfidf"]["weight"] == 0
    assert abs(only_skills["score"] - 100 * only_skills["components"]["required"]["normalized"]) < 0.2
    bad = client.post("/api/jobs/match", headers=h, json={"job_id": jid, "weights": {"tfidf": 0, "semantic": 0, "required": 0, "optional": 0}})
    assert bad.status_code == 422


def test_more_skills_means_higher_score(client, resume_h):
    h, _ = resume_h
    jid = next(j["id"] for j in client.get("/api/jobs?q=Java Backend", headers=h).json()["items"])
    before = client.post("/api/jobs/match", headers=h, json={"job_id": jid}).json()["results"][0]["score"]
    skills = {s["name"]: s["id"] for s in client.get("/api/skills", headers=h).json()}
    client.post("/api/skills/assess", headers=h, json={"skills": [{"skill_id": skills[n], "level": 3} for n in ("Java", "Spring Boot", "Microservices")]})
    after = client.post("/api/jobs/match", headers=h, json={"job_id": jid}).json()["results"][0]["score"]
    assert after > before + 5


def test_save_unsave_job_creates_application(client, student_h):
    jid = client.get("/api/jobs", headers=student_h).json()["items"][0]["id"]
    assert client.post(f"/api/jobs/{jid}/save", headers=student_h).status_code == 201
    assert client.get(f"/api/jobs/{jid}", headers=student_h).json()["is_saved"] is True
    apps = client.get("/api/applications?status=saved", headers=student_h).json()
    assert len(apps) == 1 and apps[0]["job_id"] == jid
    assert client.post(f"/api/jobs/{jid}/save", headers=student_h).status_code == 201  # idempotent
    assert len(client.get("/api/applications", headers=student_h).json()) == 1
    assert len(client.get("/api/jobs/saved", headers=student_h).json()) == 1
    client.delete(f"/api/jobs/{jid}/save", headers=student_h)
    assert client.get("/api/applications", headers=student_h).json() == []


def test_admin_job_crud(client, admin_h, student_h):
    skills = client.get("/api/skills", headers=admin_h).json()
    py = next(s["id"] for s in skills if s["name"] == "Python")
    body = {"title": "Platform Engineer", "role_family": "Backend Developer", "company": "TestCo", "description": "Build internal platform tooling with Python.",
            "skills": [{"skill_id": py, "is_required": True, "importance": 5, "min_level": 3}]}
    c = client.post("/api/jobs", headers=admin_h, json=body)
    assert c.status_code == 201
    jid = c.json()["id"]
    assert c.json()["is_sample"] is False and c.json()["skills"][0]["name"] == "Python"
    body["title"] = "Senior Platform Engineer"
    body["is_active"] = False
    assert client.put(f"/api/jobs/{jid}", headers=admin_h, json=body).json()["title"] == "Senior Platform Engineer"
    assert client.get(f"/api/jobs/{jid}", headers=student_h).status_code == 404  # inactive hidden from students
    assert any(j["id"] == jid for j in client.get("/api/admin/jobs", headers=admin_h).json()["items"])
    assert client.post("/api/jobs", headers=admin_h, json={**body, "skills": [{"skill_id": 999999}]}).status_code == 422
    assert client.post("/api/jobs", headers=admin_h, json={"title": "x"}).status_code == 422
    assert client.delete(f"/api/jobs/{jid}", headers=student_h).status_code == 403
    assert client.delete(f"/api/jobs/{jid}", headers=admin_h).status_code == 204
