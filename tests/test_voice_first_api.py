import pytest
from unittest.mock import patch, MagicMock

from backend.app import app
from core.manager import vision_manager


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_api_navigation_start_and_stop(client):
    # Mock vision_manager.start and stop
    with patch.object(vision_manager, "start", return_value=(True, "Vision Engine started successfully.")) as mock_start, \
         patch.object(vision_manager, "start_navigation", return_value="Starting AURA navigation. Vision engine is active.") as mock_start_nav, \
         patch.object(vision_manager, "stop_navigation", return_value="Stopping AURA navigation. System in standby.") as mock_stop_nav:

        # Test Start Navigation
        start_res = client.post("/api/aura/navigation/start", json={})
        assert start_res.status_code == 200
        start_data = start_res.get_json()
        assert start_data["success"] is True
        assert start_data["navigation_active"] is True
        mock_start.assert_called_once()
        mock_start_nav.assert_called_once()

        # Test Stop Navigation
        stop_res = client.post("/api/aura/navigation/stop", json={})
        assert stop_res.status_code == 200
        stop_data = stop_res.get_json()
        assert stop_data["success"] is True
        assert stop_data["navigation_active"] is False
        mock_stop_nav.assert_called_once()


def test_api_voice_command_endpoint(client):
    # Missing transcript
    bad_res = client.post("/api/aura/voice/command", json={})
    assert bad_res.status_code == 400

    # Status voice command
    res = client.post("/api/aura/voice/command", json={"transcript": "status"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["command"] == "STATUS"
    assert "AURA is currently" in data["response"]

    # What is ahead command
    ahead_res = client.post("/api/aura/voice/command", json={"transcript": "what is ahead"})
    assert ahead_res.status_code == 200
    ahead_data = ahead_res.get_json()
    assert ahead_data["success"] is True
    assert ahead_data["command"] == "AHEAD"
    assert isinstance(ahead_data["response"], str)


def test_api_announcements_endpoints(client):
    # GET announcements contract
    get_res = client.get("/api/aura/announcements")
    assert get_res.status_code == 200
    data = get_res.get_json()
    assert data["success"] is True
    assert "last_announcement" in data
    assert "history" in data
    assert isinstance(data["history"], list)

    # POST repeat announcement
    with patch.object(vision_manager, "repeat_announcement", return_value="Danger: obstacle ahead.") as mock_repeat:
        rep_res = client.post("/api/aura/announcements/repeat", json={})
        assert rep_res.status_code == 200
        rep_data = rep_res.get_json()
        assert rep_data["success"] is True
        assert rep_data["repeated"] == "Danger: obstacle ahead."


def test_api_settings_extended_fields(client):
    from core.database import create_session
    token = create_session(user_id=1)
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "voice_enabled": True,
        "voice_rate": 195,
        "danger_distance": 0.85,
        "caution_distance": 1.75,
        "speech_volume": 0.90,
        "announcement_frequency": 12.0,
        "high_contrast": True,
        "large_text": True,
        "reduced_motion": False,
        "voice_commands_enabled": True,
        "sign_language_enabled": True
    }

    save_res = client.post("/api/settings", json=payload, headers=headers)
    assert save_res.status_code == 200
    save_data = save_res.get_json()
    assert save_data["success"] is True

    # Retrieve and check fields
    get_res = client.get("/api/settings", headers=headers)
    assert get_res.status_code == 200
    get_data = get_res.get_json()
    settings = get_data["settings"]

    assert settings["voice_rate"] == 195
    assert abs(settings["speech_volume"] - 0.90) < 1e-3
    assert abs(settings["announcement_frequency"] - 12.0) < 1e-3
    assert settings["high_contrast"] is True
    assert settings["large_text"] is True
    assert settings["reduced_motion"] is False
