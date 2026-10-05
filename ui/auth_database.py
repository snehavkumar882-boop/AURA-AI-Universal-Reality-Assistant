import sqlite3
import os


# ============================================================
# AURA AUTHENTICATION DATABASE
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATA_DIR = os.path.join(
    BASE_DIR,
    "data"
)

DATABASE_PATH = os.path.join(
    DATA_DIR,
    "users.db"
)


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def initialize_database():

    os.makedirs(
        DATA_DIR,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            username TEXT UNIQUE NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password_hash TEXT NOT NULL,

            face_encoding TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()

    connection.close()


# ============================================================
# CREATE USER
# ============================================================

def create_user(
    name,
    username,
    email,
    password_hash,
    face_encoding=None
):

    initialize_database()

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    cursor = connection.cursor()

    try:

        cursor.execute("""
            INSERT INTO users
            (
                name,
                username,
                email,
                password_hash,
                face_encoding
            )

            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            username,
            email,
            password_hash,
            face_encoding
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:

        connection.close()


# ============================================================
# FIND USER
# ============================================================

def get_user(
    username
):

    initialize_database()

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        WHERE username = ?
    """, (
        username,
    ))

    user = cursor.fetchone()

    connection.close()

    if user is None:
        return None

    return dict(user)


# ============================================================
# UPDATE FACE ENCODING
# ============================================================

def update_face_encoding(
    username,
    face_encoding
):

    initialize_database()

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE users

        SET face_encoding = ?

        WHERE username = ?
    """, (
        face_encoding,
        username
    ))

    connection.commit()

    connection.close()


# ============================================================
# CHECK USERNAME
# ============================================================

def username_exists(
    username
):

    return get_user(
        username
    ) is not None


# ============================================================
# CHECK EMAIL
# ============================================================

def email_exists(
    email
):

    initialize_database()

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    cursor = connection.cursor()

    cursor.execute("""
        SELECT id
        FROM users
        WHERE email = ?
    """, (
        email,
    ))

    result = cursor.fetchone()

    connection.close()

    return result is not None


# ============================================================
# TEST DATABASE
# ============================================================

if __name__ == "__main__":

    initialize_database()

    print(
        "AURA authentication database initialized."
    )

    print(
        f"Database location: {DATABASE_PATH}"
    )