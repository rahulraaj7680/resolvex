"""Notification REST and WebSocket real-time notification tests."""

from tests.conftest import login_headers


def test_notifications_rest_and_websocket(test_app):
    student_h = login_headers(test_app, "student@resolvex.edu")
    resp = test_app.get("/api/v1/notifications", headers=student_h)
    assert resp.status_code == 200
    notifs = resp.json()
    assert len(notifs) >= 1

    notif_id = notifs[0]["id"]
    mark = test_app.patch(f"/api/v1/notifications/{notif_id}/read", headers=student_h)
    assert mark.status_code == 200
    assert mark.json()["is_read"] is True

    token = student_h["Authorization"].split(" ", 1)[1]
    with test_app.websocket_connect(f"/api/v1/ws/notifications?token={token}") as ws:
        ws.send_text("ping")
        pong = ws.receive_json()
        assert pong == {"type": "pong"}
