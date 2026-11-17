import pytest
import json
from unittest.mock import patch, MagicMock

from backend.app import app
from core.database import create_session


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_mjpeg_video_feed_headers_and_content(client):
    # Request stream with 2 frames limit for automated test
    response = client.get("/api/aura/video_feed?frames=2")
    assert response.status_code == 200
    assert "multipart/x-mixed-replace; boundary=frame" in response.headers["Content-Type"]

    data = response.data
    assert b"--frame" in data
    assert b"Content-Type: image/jpeg" in data
    assert b"\xff\xd8" in data


def test_sign_language_video_feed(client):
    response = client.get("/api/aura/sign-language/video_feed?frames=2")
    assert response.status_code == 200
    assert "multipart/x-mixed-replace; boundary=frame" in response.headers["Content-Type"]
    assert b"--frame" in response.data


def test_text_to_sign_conversion(client):
    # Test core word match
    resp = client.post(
        "/api/aura/text-to-sign",
        json={"text": "HELLO WATER"}
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert data["sign_language"] == "Indian Sign Language (ISL)"
    assert len(data["tokens"]) == 2
    assert data["tokens"][0]["token"] == "HELLO"
    assert data["tokens"][0]["type"] == "word"
    assert data["tokens"][1]["token"] == "WATER"

    # Test fingerspelling letters
    resp2 = client.post(
        "/api/aura/text-to-sign",
        json={"text": "AURA"}
    )
    assert resp2.status_code == 200
    data2 = resp2.get_json()
    assert len(data2["tokens"]) == 4
    for tok in data2["tokens"]:
        assert tok["type"] == "letter"


def test_assistant_query_safety_precedence(client):
    # Invariant: If environmental state is DANGER, the assistant CANNOT claim safety
    mock_danger_state = {
        "engine": "ONLINE",
        "overall_safety": "DANGER",
        "objects": [
            {
                "id": 1,
                "class_name": "car",
                "distance": 0.65,
                "position": "CENTER",
                "movement": "APPROACHING",
                "risk": "DANGER"
            }
        ]
    }

    with patch("core.manager.vision_manager.get_state", return_value=mock_danger_state):
        resp = client.post(
            "/api/aura/assistant/query",
            json={"prompt": "Is the path ahead safe for me?"}
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["safety_level"] == "DANGER"
        # Must alert danger, not claim safe
        response_text = data["response"].lower()
        assert "danger" in response_text or "hazard" in response_text or "pause" in response_text


def test_settings_endpoint_auth_and_persistence(client):
    # Unauthorized request without session token
    resp_unauth = client.post(
        "/api/settings",
        json={"danger_distance": 1.20}
    )
    assert resp_unauth.status_code == 401
    assert resp_unauth.get_json()["success"] is False

    # Authorized request with session token
    test_user_id = 77
    token = create_session(user_id=test_user_id)

    resp_auth = client.post(
        "/api/settings",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "danger_distance": 1.25,
            "caution_distance": 2.10,
            "voice_enabled": False,
            "voice_rate": 175
        }
    )
    assert resp_auth.status_code == 200
    data = resp_auth.get_json()
    assert data["success"] is True
    assert data["settings"]["danger_distance"] == 1.25

    # Verify retrieval
    get_resp = client.get(
        "/api/settings",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert get_resp.status_code == 200
    assert get_resp.get_json()["settings"]["danger_distance"] == 1.25
    assert get_resp.get_json()["settings"]["voice_enabled"] is False
