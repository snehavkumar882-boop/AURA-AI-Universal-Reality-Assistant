from functools import wraps
import threading
import time
from flask import Flask, request, jsonify, Response
from flask_cors import CORS

import sqlite3
import os
import json
import base64
import io
import pickle

import numpy as np
try:
    import face_recognition
except Exception:
    face_recognition = None  # face login disabled

from core.auth import hash_password, verify_password
from core.manager import vision_manager
from core.database import (
    DATABASE_PATH,
    init_database,
    record_event,
    get_recent_events,
    create_session,
    validate_session,
    get_user_settings,
    save_user_settings
)
from core.assistant import AuraContextualAssistant
from sign_language.text_to_sign import convert_text_to_sign
from sign_language.engine import SignLanguageEngine
from speech.voice_commands import VoiceCommandDispatcher


# ============================================================
# AURA BACKEND
# ============================================================

app = Flask(__name__)
CORS(app)

# Initialize SQLite database schema
try:
    init_database(DATABASE_PATH)
except Exception as _db_init_err:
    print(f"[AURA DATABASE INIT WARNING] {_db_init_err}")

assistant = AuraContextualAssistant()
voice_dispatcher = VoiceCommandDispatcher()
isl_engine = SignLanguageEngine(tts_enabled=False)
isl_processing_lock = threading.Lock()


def _isl_frame():
    getter = getattr(vision_manager, "get_latest_frame_bgr", None)
    if callable(getter):
        return getter()
    lock = getattr(vision_manager, "_frame_lock", None)
    if lock is None:
        frame = getattr(vision_manager, "latest_frame_bgr", None)
        return None if frame is None else frame.copy()
    with lock:
        frame = getattr(vision_manager, "latest_frame_bgr", None)
        return None if frame is None else frame.copy()



def get_authenticated_user_id():
    """
    Extract and validate session token from Authorization header or parameters.
    """
    auth_header = request.headers.get("Authorization", "")
    token = None
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    if not token:
        token = request.args.get("token")
    if not token and request.is_json:
        token = (request.get_json(silent=True) or {}).get("token")

    if token:
        return validate_session(token)

    return None


def load_face_embedding(raw):
    """
    Safely decode face embedding from multiple storage formats:
    - Python pickle binary bytes (b'\x80...')
    - JSON text string
    - Raw numpy float buffer
    - Base64 encoded string
    """
    if raw is None:
        return None
    try:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            b = bytes(raw)
            if b.startswith(b"\x80"):
                try:
                    emb = pickle.loads(b)
                    return np.array(emb, dtype=float)
                except Exception:
                    pass
            try:
                emb = json.loads(b.decode("utf-8", errors="ignore"))
                return np.array(emb, dtype=float)
            except Exception:
                pass
            try:
                arr = np.frombuffer(b, dtype=np.float64)
                if len(arr) == 128:
                    return arr
            except Exception:
                pass
        elif isinstance(raw, str):
            try:
                emb = json.loads(raw)
                return np.array(emb, dtype=float)
            except Exception:
                pass
            try:
                b = base64.b64decode(raw)
                return load_face_embedding(b)
            except Exception:
                pass
        elif isinstance(raw, (list, tuple, np.ndarray)):
            return np.array(raw, dtype=float)
    except Exception as e:
        print(f"[AURA FACE DECODER ERROR] Could not decode embedding: {e}")
    return None


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATABASE_PATH = os.path.join(
    BASE_DIR,
    "database",
    "aura.db"
)

STATE_FILE = os.path.join(
    BASE_DIR,
    "logs",
    "aura_state.json"
)

EVENT_LOG_FILE = os.path.join(
    BASE_DIR,
    "logs",
    "aura_events.json"
)


# ============================================================
# DATABASE
# ============================================================

def get_db():

    db = sqlite3.connect(
        DATABASE_PATH
    )

    db.row_factory = sqlite3.Row

    return db


# ============================================================
# HEALTH CHECK
# ============================================================

@app.route(
    "/api/health",
    methods=["GET"]
)
def health():

    return jsonify({

        "success": True,

        "message":
            "AURA backend is running."

    })


# ============================================================
# ACCOUNT REGISTRATION
# ============================================================

@app.route(
    "/api/register",
    methods=["POST"]
)
def register():

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )

    full_name = (
        data.get(
            "full_name",
            ""
        ).strip()
    )

    username = (
        data.get(
            "username",
            ""
        ).strip()
    )

    email = (
        data.get(
            "email",
            ""
        ).strip()
    )

    password = data.get(
        "password",
        ""
    )

    confirm_password = data.get(
        "confirm_password",
        password
    )

    phone = (
        data.get(
            "phone",
            ""
        ).strip()
    )

    profile_picture = data.get(
        "profile_picture",
        ""
    )


    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    if not full_name:

        return jsonify({

            "success": False,

            "message":
                "Full name is required."

        }), 400


    if not username:

        return jsonify({

            "success": False,

            "message":
                "User ID is required."

        }), 400


    if not email:

        return jsonify({

            "success": False,

            "message":
                "Email is required."

        }), 400


    if not password:

        return jsonify({

            "success": False,

            "message":
                "Password is required."

        }), 400


    if password != confirm_password:

        return jsonify({

            "success": False,

            "message":
                "Passwords do not match."

        }), 400


    if not phone:

        return jsonify({

            "success": False,

            "message":
                "Phone number is required."

        }), 400


    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    db = get_db()

    try:

        # ----------------------------------------------------
        # CHECK USERNAME
        # ----------------------------------------------------

        existing_username = db.execute(

            """
            SELECT id
            FROM users
            WHERE username = ?
            """,

            (username,)

        ).fetchone()


        if existing_username:

            db.close()

            return jsonify({

                "success": False,

                "message":
                    "User ID already exists."

            }), 409


        # ----------------------------------------------------
        # CHECK EMAIL
        # ----------------------------------------------------

        existing_email = db.execute(

            """
            SELECT id
            FROM users
            WHERE email = ?
            """,

            (email,)

        ).fetchone()


        if existing_email:

            db.close()

            return jsonify({

                "success": False,

                "message":
                    "Email is already registered."

            }), 409


        # ----------------------------------------------------
        # INSERT USER
        # ----------------------------------------------------

        cursor = db.execute(

            """
            INSERT INTO users
            (
                full_name,
                username,
                email,
                password_hash,
                face_embedding,
                created_at,
                phone,
                profile_picture
            )
            VALUES (?, ?, ?, ?, ?, datetime('now'), ?, ?)
            """,

            (
                full_name,
                username,
                email,
                hash_password(password),
                None,
                phone,
                profile_picture
            )

        )


        user_id = cursor.lastrowid

        db.commit()

        db.close()

        token = create_session(user_id)
        save_user_settings(user_id, {})

        return jsonify({

            "success": True,

            "message":
                "Account created successfully.",

            "token":
                token,

            "user": {

                "id":
                    user_id,

                "full_name":
                    full_name,

                "username":
                    username,

                "email":
                    email,

                "phone":
                    phone
            }

        }), 201


    except Exception as error:

        db.rollback()

        db.close()

        print(
            "Registration error:",
            error
        )

        return jsonify({

            "success": False,

            "message":
                "Could not create account."

        }), 500


# ============================================================
# USERNAME + PASSWORD LOGIN
# ============================================================

@app.route(
    "/api/login",
    methods=["POST"]
)
def login():

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )


    username = (
        data.get(
            "username",
            ""
        ).strip()
    )

    password = data.get(
        "password",
        ""
    )


    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    if not username:

        return jsonify({

            "success": False,

            "message":
                "User ID is required."

        }), 400


    if not password:

        return jsonify({

            "success": False,

            "message":
                "Password is required."

        }), 400


    # --------------------------------------------------------
    # FIND USER
    # --------------------------------------------------------

    db = get_db()


    user = db.execute(

        """
        SELECT
            id,
            full_name,
            username,
            email,
            phone,
            password_hash
        FROM users
        WHERE username = ?
        """,

        (username,)

    ).fetchone()


    if not user:

        db.close()

        return jsonify({

            "success": False,

            "message":
                "Invalid User ID or password."

        }), 401


    # --------------------------------------------------------
    # PASSWORD CHECK (Salted PBKDF2 with Legacy Upgrade)
    # --------------------------------------------------------

    stored_hash = user["password_hash"]
    if not verify_password(password, stored_hash):

        db.close()

        return jsonify({

            "success": False,

            "message":
                "Invalid User ID or password."

        }), 401

    # Seamless security upgrade: If user had an unhashed plaintext password, hash it now
    if ":" not in stored_hash:
        try:
            upgraded_hash = hash_password(password)
            db.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (upgraded_hash, user["id"])
            )
            db.commit()
        except Exception as e:
            print(f"[SECURITY MIGRATION WARNING] Could not upgrade hash: {e}")


    token = create_session(user["id"])
    db.close()


    return jsonify({

        "success": True,

        "message":
            "Login successful.",

        "token":
            token,

        "user": {

            "id":
                user["id"],

            "full_name":
                user["full_name"],

            "username":
                user["username"],

            "email":
                user["email"],

            "phone":
                user["phone"]

        }

    }), 200


# ============================================================
# FACE EMBEDDING CREATION
# ============================================================

def create_face_embedding(
    image_data
):

    """
    Converts a base64 camera image into a
    128-dimensional face embedding.
    """

    try:

        # ----------------------------------------------------
        # REMOVE DATA URL PREFIX
        # ----------------------------------------------------

        if "," in image_data:

            image_data = (
                image_data.split(
                    ",",
                    1
                )[1]
            )


        # ----------------------------------------------------
        # BASE64 DECODE
        # ----------------------------------------------------

        image_bytes = (
            base64.b64decode(
                image_data
            )
        )


        # ----------------------------------------------------
        # LOAD IMAGE
        # ----------------------------------------------------

        image = (
            face_recognition
            .load_image_file(
                io.BytesIO(
                    image_bytes
                )
            )
        )


        # ----------------------------------------------------
        # FIND FACES
        # ----------------------------------------------------

        face_locations = (
            face_recognition
            .face_locations(
                image
            )
        )


        if len(face_locations) == 0:

            return (
                None,
                "No face detected. "
                "Please position your face inside the frame."
            )


        if len(face_locations) > 1:

            return (
                None,
                "Multiple faces detected. "
                "Please make sure only one person is visible."
            )


        # ----------------------------------------------------
        # CREATE FACE ENCODING
        # ----------------------------------------------------

        encodings = (
            face_recognition
            .face_encodings(
                image,
                face_locations
            )
        )


        if not encodings:

            return (
                None,
                "Could not create a face encoding. "
                "Please try again."
            )


        embedding = encodings[0]


        return (
            embedding.tolist(),
            None
        )


    except Exception as error:

        print(
            "Face embedding error:",
            error
        )

        return (
            None,
            "Could not process the face image."
        )


# ============================================================
# FACE REGISTRATION
# ============================================================

@app.route(
    "/api/face/register",
    methods=["POST"]
)
def face_register():

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )


    image = data.get(
        "image"
    )

    authenticated_id = get_authenticated_user_id()
    user_id = authenticated_id or data.get("user_id")

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    if not image:

        return jsonify({

            "success": False,

            "message":
                "Face image is missing."

        }), 400


    if not user_id:

        return jsonify({

            "success": False,

            "message":
                "User ID is missing."

        }), 400


    if authenticated_id and data.get("user_id") and int(data.get("user_id")) != authenticated_id:

        return jsonify({

            "success": False,

            "message":
                "Unauthorized: Cannot register biometric data for another user."

        }), 403


    # --------------------------------------------------------
    # CREATE EMBEDDING
    # --------------------------------------------------------

    embedding, error = (
        create_face_embedding(
            image
        )
    )


    if error:

        return jsonify({

            "success": False,

            "message":
                error

        }), 400


    # --------------------------------------------------------
    # FIND USER
    # --------------------------------------------------------

    db = get_db()


    user = db.execute(

        """
        SELECT id, username
        FROM users
        WHERE id = ?
        """,

        (user_id,)

    ).fetchone()


    if not user:

        db.close()

        return jsonify({

            "success": False,

            "message":
                "User account not found."

        }), 404


    # --------------------------------------------------------
    # SAVE FACE EMBEDDING
    # --------------------------------------------------------

    db.execute(

        """
        UPDATE users
        SET face_embedding = ?
        WHERE id = ?
        """,

        (
            json.dumps(
                embedding
            ),
            user_id
        )

    )


    db.commit()

    db.close()


    print(
        "Face registered successfully "
        f"for user: {user['username']}"
    )


    return jsonify({

        "success": True,

        "message":
            "Face registered successfully.",

        "user_id":
            user["id"],

        "username":
            user["username"]

    }), 200


# ============================================================
# FACE LOGIN
# ============================================================

@app.route(
    "/api/face/login",
    methods=["POST"]
)
def face_login():

    data = (
        request.get_json(
            silent=True
        )
        or {}
    )


    image = data.get(
        "image"
    )


    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    if not image:

        return jsonify({

            "success": False,

            "message":
                "Face image is missing."

        }), 400


    # --------------------------------------------------------
    # CREATE LOGIN EMBEDDING
    # --------------------------------------------------------

    unknown_embedding, error = (
        create_face_embedding(
            image
        )
    )


    if error:

        return jsonify({

            "success": False,

            "message":
                error

        }), 400


    unknown_encoding = np.array(
        unknown_embedding
    )


    # --------------------------------------------------------
    # GET REGISTERED USERS
    # --------------------------------------------------------

    db = get_db()


    users = db.execute(

        """
        SELECT
            id,
            full_name,
            username,
            email,
            phone,
            face_embedding
        FROM users
        WHERE face_embedding IS NOT NULL
        """

    ).fetchall()


    # --------------------------------------------------------
    # COMPARE FACE
    # --------------------------------------------------------

    for user in users:

        try:
            known_encoding = load_face_embedding(user["face_embedding"])
            if known_encoding is None:
                continue

            distance = (
                face_recognition
                .face_distance(
                    [known_encoding],
                    unknown_encoding
                )[0]
            )

            print(
                f"Face distance for "
                f"{user['username']}: "
                f"{distance:.4f}"
            )

            # ------------------------------------------------
            # MATCH THRESHOLD
            # ------------------------------------------------

            if distance < 0.50:
                # Migrate legacy pickle format to JSON if applicable
                if isinstance(user["face_embedding"], (bytes, bytearray, memoryview)):
                    try:
                        db.execute(
                            "UPDATE users SET face_embedding = ? WHERE id = ?",
                            (json.dumps(known_encoding.tolist()), user["id"])
                        )
                        db.commit()
                    except Exception:
                        pass

                token = create_session(user["id"])
                db.close()


                print(
                    "FACE LOGIN SUCCESS: "
                    f"{user['username']}"
                )


                return jsonify({

                    "success": True,

                    "message":
                        "Face recognized successfully.",

                    "token":
                        token,

                    "user": {

                        "id":
                            user["id"],

                        "full_name":
                            user["full_name"],

                        "username":
                            user["username"],

                        "email":
                            user["email"],

                        "phone":
                            user["phone"]

                    }

                }), 200


        except Exception as error:

            print(
                f"Could not compare "
                f"user {user['id']}:",
                error
            )


    # --------------------------------------------------------
    # NO MATCH
    # --------------------------------------------------------

    db.close()


    print(
        "FACE LOGIN FAILED"
    )


    return jsonify({

        "success": False,

        "message":
            "Face not recognized. "
            "Please try again."

    }), 401


# ============================================================
# AURA VISION LIFECYCLE & STREAMING
# ============================================================

@app.route(
    "/api/aura/start",
    methods=["POST"]
)
def aura_start():
    user_id = get_authenticated_user_id()
    data = request.get_json(silent=True) or {}
    camera_index = data.get("camera_index", None)

    success, message = vision_manager.start(user_id=user_id, camera_index=camera_index)
    return jsonify({
        "success": success,
        "message": message,
        "status": vision_manager.status,
        "error": vision_manager.error_message
    }), (200 if success else 400)


@app.route(
    "/api/aura/stop",
    methods=["POST"]
)
def aura_stop():
    success, message = vision_manager.stop()
    return jsonify({
        "success": success,
        "message": message,
        "status": vision_manager.status
    }), 200


@app.route(
    "/api/aura/navigation/start",
    methods=["POST"]
)
def aura_navigation_start():
    user_id = get_authenticated_user_id()
    data = request.get_json(silent=True) or {}
    camera_index = data.get("camera_index", None)

    success, message = vision_manager.start(user_id=user_id, camera_index=camera_index, navigation=True)
    if not success:
        return jsonify({
            "success": False,
            "message": message,
            "status": vision_manager.status,
            "navigation_active": False,
            "error": vision_manager.error_message
        }), 400

    ann_msg = vision_manager.start_navigation()
    return jsonify({
        "success": True,
        "message": ann_msg or message,
        "status": vision_manager.status,
        "navigation_active": True
    }), 200


@app.route(
    "/api/aura/navigation/stop",
    methods=["POST"]
)
def aura_navigation_stop():
    ann_msg = vision_manager.stop_navigation()
    return jsonify({
        "success": True,
        "message": ann_msg,
        "status": vision_manager.status,
        "navigation_active": False
    }), 200


@app.route(
    "/api/aura/voice/command",
    methods=["POST"]
)
def aura_voice_command():
    data = request.get_json(silent=True) or {}
    transcript = data.get("transcript") or data.get("command") or data.get("query") or ""
    if not str(transcript).strip():
        return jsonify({
            "success": False,
            "message": "Transcript is required."
        }), 400

    cmd = voice_dispatcher.parse_command(str(transcript))
    objs = vision_manager.pipeline.latest_objects if vision_manager._pipeline else []
    response_text = voice_dispatcher.execute_command(
        cmd,
        objects=objs,
        engine_status=vision_manager.status,
        vision_manager=vision_manager
    )

    if getattr(vision_manager, "announcement_engine", None) and response_text and cmd not in ("START", "STOP"):
        vision_manager.announcement_engine.announce(response_text, priority="USER_QUERY")

    return jsonify({
        "success": True,
        "command": cmd,
        "transcript": transcript,
        "response": response_text,
        "navigation_active": getattr(vision_manager, "navigation_active", False),
        "status": vision_manager.status
    }), 200


@app.route(
    "/api/aura/announcements",
    methods=["GET"]
)
def aura_announcements():
    ann = getattr(vision_manager, "announcement_engine", None)
    if ann is None:
        return jsonify({
            "success": True,
            "last_announcement": "",
            "last_announcement_time": 0.0,
            "announcement_id": 0,
            "history": [],
            "navigation_active": False
        }), 200

    return jsonify({
        "success": True,
        "last_announcement": ann.last_announcement_text,
        "last_announcement_time": ann.last_announcement_time,
        "announcement_id": ann.last_announcement_id,
        "history": list(ann.announcement_history),
        "navigation_active": ann.navigation_active
    }), 200


@app.route(
    "/api/aura/announcements/repeat",
    methods=["POST"]
)
def aura_announcements_repeat():
    repeated = vision_manager.repeat_announcement()
    return jsonify({
        "success": True,
        "repeated": repeated,
        "last_announcement": repeated
    }), 200


@app.route(
    "/api/aura/video_feed",
    methods=["GET"]
)
def video_feed():
    frames = request.args.get("frames", None)
    max_frames = int(frames) if frames and frames.isdigit() else None

    def generate():
        count = 0
        while True:
            if max_frames is not None and count >= max_frames:
                break
            frame_bytes = vision_manager.get_latest_frame_jpeg()
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
            )
            count += 1
            time.sleep(0.04)

    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route(
    "/api/aura/sign-language/video_feed",
    methods=["GET"]
)
def sign_language_video_feed():
    frames = request.args.get("frames", None)
    max_frames = int(frames) if frames and frames.isdigit() else None

    # Reuse an existing camera session, or start the shared vision manager without spoken navigation
    if vision_manager.status not in ("ONLINE", "STARTING"):
        vision_manager.start(navigation=False)

    def generate():
        count = 0
        while True:
            if max_frames is not None and count >= max_frames:
                break

            frame = _isl_frame()
            if frame is None or vision_manager.status != "ONLINE":
                standby_bytes = vision_manager.get_latest_frame_jpeg()
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + standby_bytes + b"\r\n"
                )
                count += 1
                time.sleep(0.08)
                continue

            try:
                with isl_processing_lock:
                    annotated, state, _ = isl_engine.process_frame(
                        frame, annotate=True
                    )

                if annotated is None:
                    standby_bytes = vision_manager.get_latest_frame_jpeg()
                    yield (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n\r\n"
                        + standby_bytes + b"\r\n"
                    )
                    count += 1
                    time.sleep(0.08)
                    continue

                ok, encoded = __import__("cv2").imencode(
                    ".jpg", annotated,
                    [__import__("cv2").IMWRITE_JPEG_QUALITY, 80]
                )
                if not ok:
                    continue

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + encoded.tobytes() + b"\r\n"
                )
                count += 1
            except GeneratorExit:
                raise
            except Exception as exc:
                print("[AURA ISL ERROR]", exc)
                time.sleep(0.1)

            time.sleep(0.04)

    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/api/aura/sign-language/state", methods=["GET"])
def aura_sign_language_state():
    with isl_processing_lock:
        state = isl_engine.get_state()

    state["camera_available"] = vision_manager.status == "ONLINE"
    if not state["camera_available"]:
        state["status"] = "CAMERA_UNAVAILABLE"

    return jsonify({"success": True, **state}), 200


# ============================================================
# AURA VISION STATE
# ============================================================

@app.route(
    "/api/aura/state",
    methods=["GET"]
)
def aura_state():
    try:
        state = vision_manager.get_state()
        return jsonify({
            "success": True,
            **state
        }), 200
    except Exception as error:
        print("AURA state error:", error)
        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, "r") as file:
                    state = json.load(file)
                return jsonify({
                    "success": True,
                    **state
                }), 200
        except Exception:
            pass

        return jsonify({
            "success": False,
            "message": "Could not read AURA state."
        }), 500


# ============================================================
# AURA EVENTS
# ============================================================

@app.route(
    "/api/aura/events",
    methods=["GET"]
)
def aura_events():
    user_id = get_authenticated_user_id()
    limit = int(request.args.get("limit", 50))

    # Query persistent database first
    db_events = get_recent_events(limit=limit, user_id=user_id)
    if db_events:
        return jsonify({
            "success": True,
            "events": db_events,
            "source": "database"
        }), 200

    # Fallback to JSON log file
    try:
        if os.path.exists(EVENT_LOG_FILE):
            with open(EVENT_LOG_FILE, "r") as file:
                events = json.load(file)
            return jsonify({
                "success": True,
                "events": events[-limit:],
                "source": "file_log"
            }), 200
    except Exception as error:
        print("AURA events error:", error)

    return jsonify({
        "success": True,
        "events": [],
        "source": "empty"
    }), 200


# ============================================================
# SIGN LANGUAGE COMMUNICATION & TEXT-TO-SIGN
# ============================================================

@app.route(
    "/api/aura/sign-language",
    methods=["GET"]
)
def aura_sign_language():
    return jsonify({
        "success": True,
        "sign_language": "Indian Sign Language (ISL)",
        "mode": "Isolated Sign & Fingerspelling",
        "supported_signs": [
            "HELLO", "YES", "STOP", "WATER", "OK",
            "POINTING", "V", "L", "Y", "FIST", "C"
        ],
        "controls": ["BACKSPACE", "SPACE", "CLEAR", "SPEAK"],
        "continuous_translation_supported": False,
        "prerequisites": "Pretrained sequence model required for continuous sentence translation",
        "status": "READY"
    }), 200


@app.route(
    "/api/aura/sign-language/clear",
    methods=["POST"]
)
def aura_sign_language_clear():
    with isl_processing_lock:
        isl_engine.clear()
    return jsonify({
        "success": True,
        "message": "Sign language sentence cleared."
    }), 200


@app.route(
    "/api/aura/sign-language/speak",
    methods=["POST"]
)
def aura_sign_language_speak():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()

    if not text:
        return jsonify({
            "success": False,
            "message": "Text is required."
        }), 400

    from speech.tts import speak
    speak(f"Sign language says: {text}")

    return jsonify({
        "success": True,
        "message": f"Spoken: {text}"
    }), 200


@app.route("/api/aura/speech/say", methods=["POST"])
def aura_speech_say():
    text = str((request.get_json(silent=True) or {}).get("text", "")).strip()[:300]
    if not text:
        return jsonify({"success": False, "message": "Text is required."}), 400
    from speech.tts import speak
    speak(text)
    return jsonify({"success": True}), 200


@app.route("/api/aura/speech/stop", methods=["POST"])
def aura_speech_stop():
    from speech.tts import stop as stop_speech
    stop_speech()
    return jsonify({"success": True}), 200


@app.route(
    "/api/aura/text-to-sign",
    methods=["POST"]
)
def text_to_sign():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({
            "success": False,
            "message": "Text is required for sign language conversion."
        }), 400

    result = convert_text_to_sign(text)
    return jsonify(result), 200


# ============================================================
# CONTEXTUAL AI ASSISTANT
# ============================================================

@app.route(
    "/api/aura/assistant/query",
    methods=["POST"]
)
def assistant_query():
    data = request.get_json(silent=True) or {}
    prompt = data.get("prompt", "").strip()
    if not prompt:
        return jsonify({
            "success": False,
            "message": "Prompt is required."
        }), 400

    current_state = vision_manager.get_state()
    resp = assistant.query(prompt, current_state=current_state)
    return jsonify(resp), 200


# ============================================================
# USER SETTINGS CONFIGURATION
# ============================================================

@app.route(
    "/api/settings",
    methods=["GET"]
)
def settings_get():
    user_id = get_authenticated_user_id()
    if not user_id:
        return jsonify({
            "success": False,
            "message": "Authentication required to read settings."
        }), 401

    settings = get_user_settings(user_id)
    return jsonify({
        "success": True,
        "user_id": user_id,
        "settings": settings
    }), 200


@app.route(
    "/api/settings",
    methods=["POST"]
)
def settings_post():
    user_id = get_authenticated_user_id()
    if not user_id:
        return jsonify({
            "success": False,
            "message": "Authentication required to save settings."
        }), 401

    data = request.get_json(silent=True) or {}
    success = save_user_settings(user_id, data)
    if success and getattr(vision_manager, "announcement_engine", None):
        try:
            vision_manager.announcement_engine.update_settings(data)
        except Exception as _sync_err:
            print(f"[AURA SETTINGS SYNC WARNING] {_sync_err}")

    return jsonify({
        "success": success,
        "message": "Settings saved successfully." if success else "Failed to save settings.",
        "settings": get_user_settings(user_id)
    }), (200 if success else 500)


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":

    print()

    print(
        "=" * 50
    )

    print(
        " AURA BACKEND"
    )

    print(
        " Running on "
        "http://127.0.0.1:5000"
    )

    print(
        "=" * 50
    )

    print()


    app.run(

        host="127.0.0.1",

        port=5000,

        debug=False

    )