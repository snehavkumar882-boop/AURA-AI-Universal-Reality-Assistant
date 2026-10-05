from flask import Flask, request, jsonify
from flask_cors import CORS

import sqlite3
import os
import json
import base64
import io

import numpy as np
import face_recognition


# ============================================================
# AURA BACKEND
# ============================================================

app = Flask(__name__)
CORS(app)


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
                password,
                None,
                phone,
                profile_picture
            )

        )


        user_id = cursor.lastrowid

        db.commit()

        db.close()


        return jsonify({

            "success": True,

            "message":
                "Account created successfully.",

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
    # PASSWORD CHECK
    #
    # NOTE:
    # Existing implementation retained.
    # Password hashing can be added during security
    # hardening.
    # --------------------------------------------------------

    if password != user["password_hash"]:

        db.close()

        return jsonify({

            "success": False,

            "message":
                "Invalid User ID or password."

        }), 401


    db.close()


    return jsonify({

        "success": True,

        "message":
            "Login successful.",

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

    user_id = data.get(
        "user_id"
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


    if not user_id:

        return jsonify({

            "success": False,

            "message":
                "User ID is missing."

        }), 400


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

            stored_embedding = (
                json.loads(
                    user["face_embedding"]
                )
            )


            known_encoding = np.array(
                stored_embedding
            )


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

                db.close()


                print(
                    "FACE LOGIN SUCCESS: "
                    f"{user['username']}"
                )


                return jsonify({

                    "success": True,

                    "message":
                        "Face recognized successfully.",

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
# AURA VISION STATE
# ============================================================

@app.route(
    "/api/aura/state",
    methods=["GET"]
)
def aura_state():

    try:

        if not os.path.exists(
            STATE_FILE
        ):

            return jsonify({

                "success": True,

                "engine": "OFFLINE",

                "overall_safety":
                    "UNKNOWN",

                "object_count": 0,

                "objects": []

            }), 200


        with open(
            STATE_FILE,
            "r"
        ) as file:

            state = json.load(
                file
            )


        return jsonify({

            "success": True,

            **state

        }), 200


    except Exception as error:

        print(
            "AURA state error:",
            error
        )


        return jsonify({

            "success": False,

            "message":
                "Could not read AURA state."

        }), 500


# ============================================================
# AURA EVENTS
# ============================================================

@app.route(
    "/api/aura/events",
    methods=["GET"]
)
def aura_events():

    try:

        if not os.path.exists(
            EVENT_LOG_FILE
        ):

            return jsonify({

                "success": True,

                "events": []

            }), 200


        with open(
            EVENT_LOG_FILE,
            "r"
        ) as file:

            events = json.load(
                file
            )


        return jsonify({

            "success": True,

            "events": events

        }), 200


    except Exception as error:

        print(
            "AURA events error:",
            error
        )


        return jsonify({

            "success": False,

            "message":
                "Could not read AURA events."

        }), 500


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