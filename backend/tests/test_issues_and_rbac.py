"""End-to-end issue lifecycle, assignment, file upload, and RBAC enforcement tests."""

from tests.conftest import login_headers


def test_full_issue_lifecycle_and_rbac(test_app):
    student_h = login_headers(test_app, "student@resolvex.edu")
    faculty_h = login_headers(test_app, "faculty@resolvex.edu")
    admin_h = login_headers(test_app, "admin@resolvex.edu")
    staff_h = login_headers(test_app, "electrician@resolvex.edu")

    locations = test_app.get("/api/v1/meta/locations").json()
    staff_list = test_app.get("/api/v1/meta/staff", headers=admin_h).json()
    electrician = next(s for s in staff_list if s["email"] == "electrician@resolvex.edu")

    # 1. Student creates an issue without category/priority -> AI auto-populates both
    create_resp = test_app.post(
        "/api/v1/issues",
        headers=student_h,
        json={
            "title": "Ceiling fan in classroom 302 making unusual noise",
            "description": "The ceiling fan in classroom 302 is making unusual noise during afternoon classes.",
            "location_id": locations[0]["id"],
            "affected_users_count": 40,
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    issue = create_resp.json()
    issue_id = issue["id"]
    assert issue["status"] == "submitted"
    assert issue["category_name"] == "Electrical / Equipment"
    assert issue["latest_ai"]["suggested_category_slug"] == "electrical"

    # 2. Faculty (different reporter) cannot read student's private issue
    assert test_app.get(f"/api/v1/issues/{issue_id}", headers=faculty_h).status_code == 403

    # 3. Student cannot assign staff or change priority
    assert test_app.patch(
        f"/api/v1/issues/{issue_id}", headers=student_h, json={"priority": "critical"}
    ).status_code == 403
    assert test_app.post(
        "/api/v1/assignments",
        headers=student_h,
        json={"issue_id": issue_id, "staff_id": electrician["id"]},
    ).status_code == 403

    # 4. Admin assigns issue to electrician
    assign_resp = test_app.post(
        "/api/v1/assignments",
        headers=admin_h,
        json={"issue_id": issue_id, "staff_id": electrician["id"], "notes": "Check capacitor and bearings"},
    )
    assert assign_resp.status_code == 201
    assert assign_resp.json()["staff_id"] == electrician["id"]

    # 5. Staff transitions assigned -> in_progress -> resolved and uploads evidence
    prog_resp = test_app.patch(
        f"/api/v1/issues/{issue_id}",
        headers=staff_h,
        json={"status": "in_progress", "note": "Started inspection"},
    )
    assert prog_resp.status_code == 200
    assert prog_resp.json()["status"] == "in_progress"

    upload_resp = test_app.post(
        f"/api/v1/issues/{issue_id}/attachments",
        headers=staff_h,
        files={"file": ("repaired_fan.png", b"\x89PNG\r\n\x1a\nfakeimagebytes", "image/png")},
        data={"is_resolution_evidence": "true"},
    )
    assert upload_resp.status_code == 201
    att = upload_resp.json()
    assert att["is_resolution_evidence"] is True
    assert att["url"] == f"/api/v1/issues/{issue_id}/attachments/{att['id']}"

    # Authenticated RBAC on attachment downloads
    assert test_app.get(att["url"]).status_code == 401
    assert test_app.get(att["url"], headers=faculty_h).status_code == 403
    dl_resp = test_app.get(att["url"], headers=student_h)
    assert dl_resp.status_code == 200
    assert dl_resp.content == b"\x89PNG\r\n\x1a\nfakeimagebytes"

    res_resp = test_app.patch(
        f"/api/v1/issues/{issue_id}",
        headers=staff_h,
        json={"status": "resolved", "note": "Replaced fan bearing"},
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "resolved"

    # 6. Student submits feedback, then admin closes issue
    fb_resp = test_app.patch(
        f"/api/v1/issues/{issue_id}",
        headers=student_h,
        json={"feedback_rating": 5, "feedback_comment": "Fixed quickly!"},
    )
    assert fb_resp.status_code == 200
    assert fb_resp.json()["feedback_rating"] == 5

    close_resp = test_app.patch(
        f"/api/v1/issues/{issue_id}",
        headers=admin_h,
        json={"status": "closed"},
    )
    assert close_resp.status_code == 200
    detail = close_resp.json()
    assert detail["status"] == "closed"
    assert len(detail["history"]) >= 5
    assert len(detail["attachments"]) == 1
