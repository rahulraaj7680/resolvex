"""AI classification, duplicate detection, priority recommendation, and admin analytics tests."""

from tests.conftest import login_headers


def test_ai_classify_duplicates_and_priority(test_app):
    student_h = login_headers(test_app, "student@resolvex.edu")

    # Example from README specification
    cls_resp = test_app.post(
        "/api/v1/ai/classify",
        headers=student_h,
        json={
            "title": "Unusual fan noise in 302",
            "description": "The ceiling fan in classroom 302 is making unusual noise.",
        },
    )
    assert cls_resp.status_code == 200
    cls_data = cls_resp.json()
    assert cls_data["suggested_category_slug"] == "electrical"
    assert cls_data["confidence"] > 0.25

    # Duplicate check against seeded issues
    dup_resp = test_app.post(
        "/api/v1/ai/duplicates",
        headers=student_h,
        json={
            "title": "Ceiling fan rattling noise Classroom 302",
            "description": "The ceiling fan in Classroom 302 wobbles and makes loud rattling noise.",
        },
    )
    assert dup_resp.status_code == 200
    matches = dup_resp.json()["matches"]
    assert len(matches) >= 1
    assert "302" in matches[0]["title"]

    # Priority recommendation for sparking safety hazard
    prio_resp = test_app.post(
        "/api/v1/ai/priority",
        headers=student_h,
        json={
            "title": "Exposed wire sparking in physics lab",
            "description": "Power socket sparking near students in lab.",
            "affected_users_count": 35,
        },
    )
    assert prio_resp.status_code == 200
    prio_data = prio_resp.json()
    assert prio_data["suggested_priority"] in ("high", "critical")
    assert prio_data["score"] >= 55.0
    assert len(prio_data["reasons"]) >= 2


def test_analytics_restricted_to_admin(test_app):
    student_h = login_headers(test_app, "student@resolvex.edu")
    admin_h = login_headers(test_app, "admin@resolvex.edu")

    assert test_app.get("/api/v1/analytics/overview", headers=student_h).status_code == 403

    ov = test_app.get("/api/v1/analytics/overview", headers=admin_h)
    assert ov.status_code == 200
    assert ov.json()["total_issues"] >= 6

    cats = test_app.get("/api/v1/analytics/categories", headers=admin_h)
    assert cats.status_code == 200
    assert len(cats.json()) >= 3

    res = test_app.get("/api/v1/analytics/resolution-time", headers=admin_h)
    assert res.status_code == 200
    assert len(res.json()["staff_performance"]) >= 3
