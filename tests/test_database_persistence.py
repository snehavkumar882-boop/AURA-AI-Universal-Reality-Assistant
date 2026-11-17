import os
import pytest
import sqlite3
import tempfile
import time

from core.database import (
    init_database,
    get_db_connection,
    record_event,
    get_recent_events,
    create_session,
    validate_session,
    get_user_settings,
    save_user_settings
)


@pytest.fixture
def temp_db():
    temp_dir = tempfile.mkdtemp()
    db_path = os.path.join(temp_dir, "test_aura.db")
    init_database(db_path)
    yield db_path
    if os.path.exists(db_path):
        os.remove(db_path)


def test_init_database_schema(temp_db):
    conn = get_db_connection(temp_db)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    conn.close()

    assert "users" in tables
    assert "events" in tables
    assert "sessions" in tables
    assert "settings" in tables


def test_record_and_get_events(temp_db):
    event_id = record_event(
        obj="person",
        track_id=101,
        position="CENTER",
        movement="APPROACHING",
        risk="DANGER",
        distance=0.75,
        message="Danger: Approaching person at 0.75m center",
        user_id=1,
        db_path=temp_db
    )
    assert event_id is not None

    events = get_recent_events(limit=10, user_id=1, db_path=temp_db)
    assert len(events) == 1
    assert events[0]["object"] == "person"
    assert events[0]["track_id"] == 101
    assert events[0]["risk"] == "DANGER"
    assert abs(events[0]["distance"] - 0.75) < 1e-3


def test_session_lifecycle(temp_db):
    # Valid session
    token = create_session(user_id=42, duration_seconds=3600, db_path=temp_db)
    assert token is not None
    assert len(token) > 16

    validated_user = validate_session(token, db_path=temp_db)
    assert validated_user == 42

    # Expired session
    expired_token = create_session(user_id=99, duration_seconds=-10, db_path=temp_db)
    assert validate_session(expired_token, db_path=temp_db) is None

    # Invalid token
    assert validate_session("non_existent_token", db_path=temp_db) is None
    assert validate_session(None, db_path=temp_db) is None


def test_settings_persistence(temp_db):
    # Default settings for new user
    defaults = get_user_settings(user_id=10, db_path=temp_db)
    assert defaults["voice_enabled"] is True
    assert defaults["danger_distance"] == 0.90
    assert defaults["caution_distance"] == 1.80

    # Save custom settings
    custom = {
        "voice_enabled": False,
        "voice_rate": 160,
        "danger_distance": 1.15,
        "caution_distance": 2.20,
        "sign_language_enabled": True
    }
    saved = save_user_settings(user_id=10, settings_dict=custom, db_path=temp_db)
    assert saved is True

    # Retrieve and verify persistence
    updated = get_user_settings(user_id=10, db_path=temp_db)
    assert updated["voice_enabled"] is False
    assert updated["voice_rate"] == 160
    assert abs(updated["danger_distance"] - 1.15) < 1e-3
    assert abs(updated["caution_distance"] - 2.20) < 1e-3
    assert updated["sign_language_enabled"] is True
