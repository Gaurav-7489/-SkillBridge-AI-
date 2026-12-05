from tests.conftest import SAMPLE_RESUME, make_docx, make_pdf


def names(resume):
    return {s["name"] for s in resume["skills"]}


def test_upload_docx_extracts_structured_data_and_skills(resume_h):
    _, r = resume_h
    assert {"Python", "JavaScript", "SQL", "React", "FastAPI", "Docker", "PostgreSQL", "Git", "Tailwind CSS", "Testing", "NLP", "Scikit-learn", "spaCy"} <= names(r)
    p = r["parsed"]
    assert p["name"] == "Aarav Sharma" and p["email"] == "aarav.sharma@example.com"
    assert p["github"] and p["linkedin"]
    assert len(p["projects"]) == 2 and len(p["certifications"]) == 2
    assert p["education"][0]["year"] in ("2025", "2022")
    assert 2 <= p["experience_months"] <= 4  # Jun-Aug 2024


def test_no_invented_skills(resume_h):
    _, r = resume_h
    # skills that are not in the resume must never be reported
    absent = {"Kubernetes", "Java", "Terraform", "Angular", "Deep Learning", "MongoDB", "Leadership"}
    assert not (absent & names(r)), absent & names(r)  # "JavaScript" must not trigger "Java"
    for s in r["skills"]:
        assert s["evidence"], f"{s['name']} has no evidence snippet"


def test_pdf_upload_and_analysis(client, student_h):
    r = client.post("/api/resumes/upload", headers=student_h, files={"file": ("cv.pdf", make_pdf(SAMPLE_RESUME), "application/pdf")})
    assert r.status_code == 201
    rid = r.json()["id"]
    a = client.get(f"/api/resumes/{rid}/analysis", headers=student_h).json()
    assert a["completeness"] >= 80 and "Python" in {s["name"] for s in a["skills"]}
    assert a["strengths"] and a["recommendations"] is not None and "stats" in a


def test_experience_confidence_and_levels(resume_h):
    _, r = resume_h
    py = next(s for s in r["skills"] if s["name"] == "Python")
    assert py["confidence"] >= 0.7 and py["estimated_level"] >= 1
    assert "skills" in py["sections"]


def test_invalid_files_rejected_gracefully(client, student_h):
    f = lambda name, data: client.post("/api/resumes/upload", headers=student_h, files={"file": (name, data, "application/octet-stream")})  # noqa: E731
    r = f("fake.pdf", b"this is just text pretending to be a pdf")
    assert r.status_code == 422 and r.json()["error"]["code"] == "unreadable_document"
    assert f("a.txt", b"hello" * 100).status_code == 422
    assert f("a.docx", b"PK\x03\x04garbage").status_code == 422
    assert f("empty.pdf", b"").status_code == 400
    assert f("big.pdf", b"%PDF-1.4 " + b"0" * (6 * 1024 * 1024)).status_code == 413
    assert f("tiny.docx", make_docx("hi")).status_code == 422  # too little text
    assert client.get("/api/resumes", headers=student_h).json() == []  # nothing stored


def test_resume_privacy(client, resume_h, make_student):
    h, r = resume_h
    other, _ = make_student("other@x.com")
    rid = r["id"]
    assert client.get(f"/api/resumes/{rid}", headers=other).status_code == 404
    assert client.get(f"/api/resumes/{rid}/file", headers=other).status_code == 404
    assert client.get(f"/api/resumes/{rid}/file").status_code == 401
    assert client.delete(f"/api/resumes/{rid}", headers=other).status_code == 404
    f = client.get(f"/api/resumes/{rid}/file", headers=h)
    assert f.status_code == 200 and len(f.content) > 100
    assert client.get("/api/resumes", headers=other).json() == []


def test_delete_resume_removes_skills(client, resume_h):
    h, r = resume_h
    assert client.get("/api/skills?mine=true", headers=h).json()
    assert client.delete(f"/api/resumes/{r['id']}", headers=h).status_code == 204
    assert client.get("/api/skills?mine=true", headers=h).json() == []
    assert client.get(f"/api/resumes/{r['id']}", headers=h).status_code == 404
