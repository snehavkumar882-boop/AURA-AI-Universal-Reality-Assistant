import pytest
import os
import json
import sqlite3
import tempfile

from backend.app import app
from core.auth import hash_password, verify_password


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_api_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True


def test_api_register_and_login_flow(client):
    unique_user = f"test_user_{os.urandom(4).hex()}"
    payload = {
        "full_name": "Test Engineer",
        "username": unique_user,
        "email": f"{unique_user}@example.com",
        "password": "SecurePassword123!",
        "confirm_password": "SecurePassword123!",
        "phone": "+91 9876543210"
    }

    # 1. Registration
    reg_res = client.post("/api/register", json=payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.get_json()
    assert reg_data["success"] is True

    # 2. Duplicate registration rejected
    dup_res = client.post("/api/register", json=payload)
    assert dup_res.status_code == 409

    # 3. Successful Login
    login_res = client.post("/api/login", json={
        "username": unique_user,
        "password": "SecurePassword123!"
    })
    assert login_res.status_code == 200
    login_data = login_res.get_json()
    assert login_data["success"] is True
    assert login_data["user"]["username"] == unique_user

    # 4. Failed Login (wrong password)
    fail_res = client.post("/api/login", json={
        "username": unique_user,
        "password": "WrongPassword!"
    })
    assert fail_res.status_code == 401

    # 5. Failed Login (nonexistent user)
    notfound_res = client.post("/api/login", json={
        "username": "nonexistent_aura_user_404",
        "password": "SomePassword"
    })
    assert notfound_res.status_code == 401


def test_password_hashing_and_legacy_migration():
    password = "MyTestPassword"
    hashed = hash_password(password)

    # Must contain salt separator
    assert ":" in hashed
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

    # Legacy plaintext password verification
    assert verify_password("legacy_plain", "legacy_plain") is True
    assert verify_password("wrong", "legacy_plain") is False


def test_api_aura_state_endpoint(client):
    res = client.get("/api/aura/state")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "engine" in data
    assert "overall_safety" in data


def test_api_aura_events_endpoint(client):
    res = client.get("/api/aura/events")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "events" in data


def test_api_aura_sign_language_endpoint(client):
    res = client.get("/api/aura/sign-language")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "Indian Sign Language (ISL)" in data["sign_language"]
    assert "supported_signs" in data
