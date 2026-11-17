import pytest
from backend.app import app
from core.database import create_session


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_settings_requires_bearer_token(client):
    # Unauthenticated request
    res = client.get("/api/settings")
    assert res.status_code == 401
    assert res.get_json()["success"] is False

    # Dev bypass header must NOT work
    res_bypass = client.get("/api/settings", headers={"X-Dev-Bypass": "true"})
    assert res_bypass.status_code == 401

    # Valid Bearer token must succeed
    token = create_session(user_id=1)
    res_auth = client.get("/api/settings", headers={"Authorization": f"Bearer {token}"})
    assert res_auth.status_code == 200
    assert res_auth.get_json()["success"] is True


def test_face_register_idor_prevention(client):
    # User 1 is authenticated
    token = create_session(user_id=1)

    # Attempt to register biometric data for User 999 (IDOR attack)
    res_idor = client.post(
        "/api/face/register",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "user_id": 999,
            "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD..."
        }
    )
    # Must be forbidden (403)
    assert res_idor.status_code == 403
    assert res_idor.get_json()["success"] is False
    assert "Unauthorized" in res_idor.get_json()["message"]
