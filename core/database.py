import sqlite3
import os
import time
from .config import DATABASE_PATH


def get_db_connection(db_path=DATABASE_PATH):
    """
    Get a SQLite connection with row factory enabled.
    Ensures parent directory exists.
    """
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_database(db_path=DATABASE_PATH):
    """
    Initialize all required AURA tables:
    - users: user accounts and face embeddings
    - events: persisted safety events
    - sessions: authentication sessions
    - settings: user configuration
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # 1. Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            face_embedding BLOB,
            phone TEXT,
            profile_picture TEXT,
            face_encoding TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. Events table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            object TEXT NOT NULL,
            track_id INTEGER,
            position TEXT,
            movement TEXT,
            risk TEXT NOT NULL,
            distance REAL,
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    # 3. Sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # 4. Settings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            user_id INTEGER PRIMARY KEY,
            voice_enabled BOOLEAN DEFAULT 1,
            voice_rate INTEGER DEFAULT 185,
            danger_distance REAL DEFAULT 0.90,
            caution_distance REAL DEFAULT 1.80,
            sign_language_enabled BOOLEAN DEFAULT 1,
            speech_volume REAL DEFAULT 1.0,
            announcement_frequency REAL DEFAULT 10.0,
            high_contrast BOOLEAN DEFAULT 0,
            large_text BOOLEAN DEFAULT 0,
            reduced_motion BOOLEAN DEFAULT 0,
            voice_commands_enabled BOOLEAN DEFAULT 1,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Migration check for new settings columns
    cursor.execute("PRAGMA table_info(settings)")
    existing_cols = {col[1] for col in cursor.fetchall()}
    new_cols = [
        ("speech_volume", "REAL DEFAULT 1.0"),
        ("announcement_frequency", "REAL DEFAULT 10.0"),
        ("high_contrast", "BOOLEAN DEFAULT 0"),
        ("large_text", "BOOLEAN DEFAULT 0"),
        ("reduced_motion", "BOOLEAN DEFAULT 0"),
        ("voice_commands_enabled", "BOOLEAN DEFAULT 1")
    ]
    for col_name, col_def in new_cols:
        if col_name not in existing_cols:
            try:
                cursor.execute(f"ALTER TABLE settings ADD COLUMN {col_name} {col_def}")
            except Exception:
                pass

    conn.commit()
    conn.close()


def record_event(obj, track_id, position, movement, risk, distance, message, user_id=None, db_path=DATABASE_PATH):
    """
    Persist a safety event to the database.
    """
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO events (user_id, object, track_id, position, movement, risk, distance, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
        """, (
            user_id,
            str(obj).lower(),
            int(track_id) if track_id is not None else None,
            str(position).upper() if position else None,
            str(movement).upper() if movement else None,
            str(risk).upper(),
            float(distance) if distance is not None else None,
            str(message)
        ))
        conn.commit()
        event_id = cursor.lastrowid
        conn.close()
        return event_id
    except Exception as e:
        print(f"[AURA DB ERROR] Failed to record event: {e}")
        return None


def get_recent_events(limit=50, user_id=None, db_path=DATABASE_PATH):
    """
    Fetch recent safety events from database.
    """
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        if user_id is not None:
            cursor.execute("""
                SELECT id, object, track_id, position, movement, risk, distance, message, created_at
                FROM events
                WHERE user_id = ? OR user_id IS NULL
                ORDER BY id DESC LIMIT ?
            """, (user_id, limit))
        else:
            cursor.execute("""
                SELECT id, object, track_id, position, movement, risk, distance, message, created_at
                FROM events
                ORDER BY id DESC LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        events = [dict(r) for r in rows]
        conn.close()
        return events
    except Exception as e:
        print(f"[AURA DB ERROR] Failed to read events: {e}")
        return []


def create_session(user_id, duration_seconds=86400, db_path=DATABASE_PATH):
    """
    Generate and save a session token for an authenticated user.
    """
    token = os.urandom(24).hex()
    expires_at = time.time() + duration_seconds
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sessions (token, user_id, expires_at)
            VALUES (?, ?, ?)
        """, (token, user_id, expires_at))
        conn.commit()
        conn.close()
        return token
    except Exception as e:
        print(f"[AURA DB ERROR] Failed to create session: {e}")
        return None


def validate_session(token, db_path=DATABASE_PATH):
    """
    Validate session token and return user_id if active.
    """
    if not token:
        return None
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT user_id, expires_at FROM sessions WHERE token = ?
        """, (token,))
        row = cursor.fetchone()
        conn.close()

        if row and row["expires_at"] > time.time():
            return row["user_id"]
        return None
    except Exception as e:
        print(f"[AURA DB ERROR] Failed to validate session: {e}")
        return None


def get_user_settings(user_id, db_path=DATABASE_PATH):
    """
    Retrieve user settings or return defaults.
    """
    defaults = {
        "voice_enabled": True,
        "voice_rate": 185,
        "danger_distance": 0.90,
        "caution_distance": 1.80,
        "sign_language_enabled": True,
        "speech_volume": 1.0,
        "announcement_frequency": 10.0,
        "high_contrast": False,
        "large_text": False,
        "reduced_motion": False,
        "voice_commands_enabled": True
    }
    if not user_id:
        return defaults

    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM settings WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            res = dict(defaults)
            for k in defaults:
                if k in row.keys() and row[k] is not None:
                    if isinstance(defaults[k], bool):
                        res[k] = bool(row[k])
                    elif isinstance(defaults[k], int):
                        res[k] = int(row[k])
                    elif isinstance(defaults[k], float):
                        res[k] = float(row[k])
                    else:
                        res[k] = row[k]
            return res
        return defaults
    except Exception as e:
        print(f"[AURA DB ERROR] Failed to read settings: {e}")
        return defaults


def save_user_settings(user_id, settings_dict, db_path=DATABASE_PATH):
    """
    Save or update user settings in the database.
    """
    if not user_id:
        return False
    try:
        current = get_user_settings(user_id, db_path=db_path)
        current.update(settings_dict)

        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO settings (
                user_id, voice_enabled, voice_rate, danger_distance, caution_distance,
                sign_language_enabled, speech_volume, announcement_frequency,
                high_contrast, large_text, reduced_motion, voice_commands_enabled, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id) DO UPDATE SET
                voice_enabled=excluded.voice_enabled,
                voice_rate=excluded.voice_rate,
                danger_distance=excluded.danger_distance,
                caution_distance=excluded.caution_distance,
                sign_language_enabled=excluded.sign_language_enabled,
                speech_volume=excluded.speech_volume,
                announcement_frequency=excluded.announcement_frequency,
                high_contrast=excluded.high_contrast,
                large_text=excluded.large_text,
                reduced_motion=excluded.reduced_motion,
                voice_commands_enabled=excluded.voice_commands_enabled,
                updated_at=datetime('now')
        """, (
            user_id,
            1 if current.get("voice_enabled", True) else 0,
            int(current.get("voice_rate", 185)),
            float(current.get("danger_distance", 0.90)),
            float(current.get("caution_distance", 1.80)),
            1 if current.get("sign_language_enabled", True) else 0,
            float(current.get("speech_volume", 1.0)),
            float(current.get("announcement_frequency", 10.0)),
            1 if current.get("high_contrast", False) else 0,
            1 if current.get("large_text", False) else 0,
            1 if current.get("reduced_motion", False) else 0,
            1 if current.get("voice_commands_enabled", True) else 0
        ))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[AURA DB ERROR] Failed to save settings: {e}")
        return False
