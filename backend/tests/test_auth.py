def test_register_login_me(client):
    r = client.post("/api/auth/register", json={"full_name": "Ada Lovelace", "email": "Ada@Example.com", "password": "Secret123"})
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "ada@example.com" and body["user"]["role"] == "student"
    assert "password" not in str(body).lower().replace("password_hash", "")
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200 and me.json()["full_name"] == "Ada Lovelace"
    assert client.post("/api/auth/login", json={"email": "ada@example.com", "password": "Secret123"}).status_code == 200


def test_register_validation_and_duplicates(client):
    assert client.post("/api/auth/register", json={"full_name": "A B", "email": "x@y.com", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"full_name": "A B", "email": "x@y.com", "password": "onlyletters"}).status_code == 422
    assert client.post("/api/auth/register", json={"full_name": "A B", "email": "not-an-email", "password": "Secret123"}).status_code == 422
    ok = {"full_name": "A B", "email": "dup@y.com", "password": "Secret123"}
    assert client.post("/api/auth/register", json=ok).status_code == 201
    r = client.post("/api/auth/register", json=ok)
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"


def test_login_failures_are_generic(client, make_student):
    make_student("a@b.com")
    wrong = client.post("/api/auth/login", json={"email": "a@b.com", "password": "Wrong1234"})
    unknown = client.post("/api/auth/login", json={"email": "nobody@b.com", "password": "Wrong1234"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_password_is_hashed_with_argon2(make_student):
    make_student("hash@x.com")
    from sqlalchemy import select
    from app.database.session import SessionLocal
    from app.models import User
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.email == "hash@x.com"))
        assert u.password_hash.startswith("$argon2") and "Passw0rd" not in u.password_hash


def test_protected_routes_need_token(client):
    for path in ("/api/auth/me", "/api/profile", "/api/dashboard", "/api/resumes", "/api/jobs", "/api/applications", "/api/admin/dashboard"):
        assert client.get(path).status_code == 401, path
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_refresh_rotation_and_logout(client, make_student):
    _, tokens = make_student("r@x.com")
    r1 = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r1.status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401  # reuse rejected
    new = r1.json()["refresh_token"]
    assert client.post("/api/auth/logout", json={"refresh_token": new}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": new}).status_code == 401


def test_password_reset_flow(client, make_student):
    _, tokens = make_student("reset@x.com")
    r = client.post("/api/auth/forgot-password", json={"email": "reset@x.com"})
    token = r.json()["dev_reset_token"]
    unknown = client.post("/api/auth/forgot-password", json={"email": "ghost@x.com"})
    assert unknown.status_code == 200 and "dev_reset_token" not in unknown.json()
    assert client.post("/api/auth/reset-password", json={"token": "bad", "new_password": "NewPass123"}).status_code == 400
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "NewPass123"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "Another123"}).status_code == 400  # single use
    assert client.post("/api/auth/login", json={"email": "reset@x.com", "password": "NewPass123"}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401  # signed out everywhere


def test_role_based_authorization(client, student_h, admin_h):
    assert client.get("/api/admin/dashboard", headers=student_h).status_code == 403
    assert client.get("/api/admin/users", headers=student_h).status_code == 403
    assert client.get("/api/admin/dashboard", headers=admin_h).status_code == 200
    job = {"title": "Test Job", "role_family": "QA Engineer", "company": "X", "description": "A long enough description for validation."}
    assert client.post("/api/jobs", headers=student_h, json=job).status_code == 403


def test_disabled_account_cannot_login_or_use_token(client, admin_h, make_student):
    h, tokens = make_student("dis@x.com")
    uid = tokens["user"]["id"]
    assert client.put(f"/api/admin/users/{uid}", headers=admin_h, json={"is_active": False}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "dis@x.com", "password": "Passw0rd!x"}).status_code == 403
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_profile_update_and_picture(client, student_h):
    r = client.put("/api/profile", headers=student_h, json={"university": "Sunrise University", "target_role": "Data Scientist", "interests": ["NLP", " ML "], "graduation_year": 2025, "full_name": "New Name"})
    assert r.status_code == 200
    p = client.get("/api/profile", headers=student_h).json()
    assert p["university"] == "Sunrise University" and p["interests"] == ["NLP", "ML"] and p["full_name"] == "New Name"
    assert client.put("/api/profile", headers=student_h, json={"graduation_year": 1800}).status_code == 422
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    assert client.post("/api/profile/picture", headers=student_h, files={"file": ("a.png", png, "image/png")}).status_code == 200
    assert client.get("/api/profile/picture", headers=student_h).headers["content-type"] == "image/png"
    assert client.get("/api/profile/picture").status_code == 401
    assert client.post("/api/profile/picture", headers=student_h, files={"file": ("a.png", b"not an image", "image/png")}).status_code == 422
