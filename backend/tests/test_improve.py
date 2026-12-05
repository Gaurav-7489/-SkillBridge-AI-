def test_improve_analysis_and_no_fabrication(client, resume_h):
    h, r = resume_h
    jid = client.get("/api/jobs?q=Java Backend", headers=h).json()["items"][0]["id"]
    a = client.post("/api/improve/analyze", headers=h, json={"resume_id": r["id"], "job_id": jid})
    assert a.status_code == 200, a.text
    d = a.json()
    sug = d["bullet_suggestions"]
    assert sug and all({"id", "original", "suggested", "reason", "needs_input"} <= set(s) for s in sug)
    resp = next(s for s in sug if s["original"].lower().startswith("responsible for"))
    assert resp["suggested"].startswith("Writing") is False and "Responsible" not in resp["suggested"]
    # suggestions only reword or add [placeholders] - they never add new facts
    for s in sug:
        if s["needs_input"]:
            assert "[" in s["suggested"]
    kw = {k["name"] for k in d["missing_keywords"]}
    assert "Java" in kw and "Python" not in kw
    assert all("only if you have genuinely" in k["advice"] for k in d["missing_keywords"])
    assert d["project_suggestions"] and d["skills_presentation"]
    all_skills = {n for g in d["skills_presentation"] for n in g["skills"]}
    assert "Java" not in all_skills  # presentation only regroups detected skills


def test_draft_and_pdf_export(client, resume_h):
    h, r = resume_h
    d = client.post("/api/improve/analyze", headers=h, json={"resume_id": r["id"]}).json()
    s = next(x for x in d["bullet_suggestions"] if x["original"].startswith("Responsible for"))
    edited = s["suggested"].split(" - [")[0]  # the student reviews/edits the suggestion and removes the placeholder
    s["suggested"] = edited
    draft = client.post("/api/improve/draft", headers=h, json={"resume_id": r["id"], "accepted": [{"original": s["original"], "replacement": edited}], "extra_skills": ["Kubernetes"]})
    assert draft.status_code == 200
    dr = draft.json()
    text = "\n".join(l for sec in dr["sections"] for l in sec["lines"])
    assert s["suggested"] in text and dr["name"] == "Aarav Sharma"
    assert "Additional (confirmed by you): Kubernetes" in text
    pdf = client.post("/api/improve/export-pdf", headers=h, json=dr)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and pdf.headers["content-type"] == "application/pdf"
    assert client.post("/api/improve/export-pdf", json=dr).status_code == 401


def test_improve_ownership(client, resume_h, make_student):
    _, r = resume_h
    other, _ = make_student("o5@x.com")
    assert client.post("/api/improve/analyze", headers=other, json={"resume_id": r["id"]}).status_code == 404
