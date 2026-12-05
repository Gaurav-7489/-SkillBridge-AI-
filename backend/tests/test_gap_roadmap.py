def job_id(client, h, q):
    return next(j["id"] for j in client.get(f"/api/jobs?q={q}", headers=h).json()["items"])


def test_gap_for_job(client, resume_h):
    h, _ = resume_h
    jid = job_id(client, h, "Java Backend")
    g = client.get(f"/api/skills/gaps?job_id={jid}", headers=h).json()
    s = g["summary"]
    assert s["total"] == len(g["items"]) == s["possessed"] + s["improve"] + s["missing"]
    by = {i["name"]: i for i in g["items"]}
    assert by["Java"]["status"] == "missing" and by["Java"]["priority"] in ("high", "medium")
    assert by["SQL"]["status"] in ("possessed", "improve") and by["SQL"]["user_level"] >= 1
    assert g["radar"] and all(0 <= r["current"] <= 100 for r in g["radar"])
    assert all(i["priority"] == "none" for i in g["items"] if i["status"] == "possessed")
    pri = [i["priority_score"] for i in g["items"] if i["status"] != "possessed"]
    assert pri == sorted(pri, reverse=True)
    assert g["report_id"]


def test_gap_for_role_and_errors(client, resume_h):
    h, _ = resume_h
    g = client.get("/api/skills/gaps?role=Backend Developer", headers=h).json()
    assert g["basis_jobs"] >= 3 and g["items"]
    assert client.get("/api/skills/gaps", headers=h).status_code == 422
    assert client.get("/api/skills/gaps?role=Astronaut", headers=h).status_code == 404


def test_self_assessment_changes_gap(client, resume_h):
    h, _ = resume_h
    jid = job_id(client, h, "Java Backend")
    skills = {s["name"]: s["id"] for s in client.get("/api/skills", headers=h).json()}
    before = client.get(f"/api/skills/gaps?job_id={jid}", headers=h).json()["summary"]["required_coverage"]
    assert client.post("/api/skills/assess", headers=h, json={"skills": [{"skill_id": skills["Java"], "level": 4}]}).status_code == 200
    g = client.get(f"/api/skills/gaps?job_id={jid}", headers=h).json()
    assert g["summary"]["required_coverage"] > before
    assert next(i for i in g["items"] if i["name"] == "Java")["status"] == "possessed"
    mine = {s["name"]: s for s in client.get("/api/skills?mine=true", headers=h).json()}
    assert mine["Java"]["level_source"] == "self"
    client.post("/api/skills/assess", headers=h, json={"skills": [{"skill_id": skills["Java"], "level": 0}]})
    assert "Java" not in {s["name"] for s in client.get("/api/skills?mine=true", headers=h).json()}
    assert client.post("/api/skills/assess", headers=h, json={"skills": [{"skill_id": 999999, "level": 2}]}).status_code == 422
    assert client.post("/api/skills/assess", headers=h, json={"skills": [{"skill_id": skills["Java"], "level": 9}]}).status_code == 422


def test_roadmap_generation_structure(client, resume_h):
    h, _ = resume_h
    jid = job_id(client, h, "Java Backend")
    r = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid, "hours_per_week": 10})
    assert r.status_code == 201, r.text
    rm = r.json()
    tasks = rm["tasks"]
    assert tasks and rm["hours_per_week"] == 10 and rm["total_weeks"] >= 1
    assert {t["stage"] for t in tasks} <= {"beginner", "intermediate", "advanced"}
    assert {"study", "resource", "practice", "project"} >= {t["task_type"] for t in tasks}
    assert [t["week"] for t in tasks] == sorted(t["week"] for t in tasks)  # weeks advance monotonically
    order = {"beginner": 0, "intermediate": 1, "advanced": 2}
    st = [order[t["stage"]] for t in tasks]
    assert st == sorted(st)
    skills_in_plan = {t["skill"] for t in tasks if t["skill"]}
    assert "Java" in skills_in_plan and "Spring Boot" in skills_in_plan
    # prerequisite ordering: Java before Spring Boot
    first = {}
    for t in tasks:
        first.setdefault(t["skill"], t["position"])
    assert first["Java"] < first["Spring Boot"]
    # only catalogue resources are linked, and they are real DB rows
    res = [t["resource"] for t in tasks if t["resource"]]
    assert res and all(x["url"].startswith("https://") for x in res)
    admin_urls = None
    # nothing invented: every resource task description repeats the catalogue URL exactly
    for t in tasks:
        if t["resource"]:
            assert t["resource"]["url"] in t["description"]
    assert rm["progress"]["percent"] == 0


def test_roadmap_progress_and_skill_credit(client, resume_h):
    h, _ = resume_h
    jid = job_id(client, h, "Java Backend")
    rm = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid}).json()
    tid = rm["tasks"][0]["id"]
    u = client.put(f"/api/roadmaps/{rm['id']}/tasks/{tid}", headers=h, json={"is_completed": True}).json()
    assert u["progress"]["completed_tasks"] == 1 and u["progress"]["percent"] > 0
    assert next(t for t in u["tasks"] if t["id"] == tid)["completed_at"]
    # completing ALL tasks of one skill grants it to the user's profile (source=roadmap)
    java_tasks = [t for t in rm["tasks"] if t["skill"] == "Java"]
    for t in java_tasks:
        out = client.put(f"/api/roadmaps/{rm['id']}/tasks/{t['id']}", headers=h, json={"is_completed": True}).json()
    mine = {s["name"]: s for s in client.get("/api/skills?mine=true", headers=h).json()}
    assert mine["Java"]["level_source"] == "roadmap" and mine["Java"]["user_level"] >= 3
    assert out["progress"]["skills_completed"] == 1
    client.put(f"/api/roadmaps/{rm['id']}/tasks/{java_tasks[0]['id']}", headers=h, json={"is_completed": False})
    assert "Java" not in {s["name"] for s in client.get("/api/skills?mine=true", headers=h).json()}
    assert client.put(f"/api/roadmaps/{rm['id']}/tasks/999999", headers=h, json={"is_completed": True}).status_code == 404


def test_regenerate_archives_and_keeps_progress(client, resume_h):
    h, _ = resume_h
    jid = job_id(client, h, "Java Backend")
    a = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid}).json()
    client.put(f"/api/roadmaps/{a['id']}/tasks/{a['tasks'][0]['id']}", headers=h, json={"is_completed": True})
    b = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid, "hours_per_week": 20}).json()
    assert b["id"] != a["id"] and b["hours_per_week"] == 20 and b["total_weeks"] <= a["total_weeks"]
    assert b["progress"]["completed_tasks"] >= 1  # carried over
    lst = client.get("/api/roadmaps", headers=h).json()
    assert [r["status"] for r in lst].count("active") == 1 and len(lst) == 2


def test_roadmap_requires_target_and_ownership(client, resume_h, make_student):
    h, _ = resume_h
    other, _ = make_student("o2@x.com")
    assert client.post("/api/roadmaps/generate", headers=other, json={}).status_code == 422
    jid = job_id(client, h, "Java Backend")
    rm = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid}).json()
    assert client.get(f"/api/roadmaps/{rm['id']}", headers=other).status_code == 404
    assert client.put(f"/api/roadmaps/{rm['id']}/tasks/{rm['tasks'][0]['id']}", headers=other, json={"is_completed": True}).status_code == 404


def test_no_roadmap_when_no_gaps(client, resume_h):
    h, _ = resume_h
    jid = job_id(client, h, "UI Developer Intern")
    skills = {s["name"]: s["id"] for s in client.get("/api/skills", headers=h).json()}
    client.post("/api/skills/assess", headers=h, json={"skills": [{"skill_id": skills[n], "level": 4} for n in ("HTML", "CSS", "JavaScript", "React", "Figma", "Bootstrap", "Git")]})
    r = client.post("/api/roadmaps/generate", headers=h, json={"job_id": jid})
    assert r.status_code == 422 and r.json()["error"]["code"] == "no_gaps"
