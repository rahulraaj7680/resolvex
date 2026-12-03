"""Authentication and registration security tests."""

from tests.conftest import login_headers


def test_student_register_login_and_me(test_app):
    resp = test_app.post(
        "/api/v1/auth/register",
        json={
            "email": "newstudent@resolvex.edu",
            "full_name": "Meera Iyer",
            "password": "StrongPassword123",
            "role": "student",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "newstudent@resolvex.edu"
    assert data["user"]["role"] == "student"

    me = test_app.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Meera Iyer"


def test_cannot_self_register_as_admin_or_staff(test_app):
    for role in ("admin", "staff"):
        resp = test_app.post(
            "/api/v1/auth/register",
            json={
                "email": f"hacker_{role}@resolvex.edu",
                "full_name": "Unauthorized Escalation",
                "password": "Password123",
                "role": role,
            },
        )
        assert resp.status_code == 403


def test_protected_endpoint_requires_valid_token(test_app):
    assert test_app.get("/api/v1/issues").status_code == 401
    assert test_app.get("/api/v1/issues", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    headers = login_headers(test_app, "student@resolvex.edu")
    assert test_app.get("/api/v1/issues", headers=headers).status_code == 200
