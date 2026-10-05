import json

import face_recognition

from ui.auth_database import (
    get_user,
    update_face_encoding
)


# ============================================================
# AURA FACE AUTHENTICATION
# ============================================================


def encode_face(image_path):
    """
    Create a face encoding from an image file.

    Returns:
        face encoding as a list
        None if no face is detected
    """

    image = face_recognition.load_image_file(
        image_path
    )

    face_locations = face_recognition.face_locations(
        image
    )

    if len(face_locations) == 0:
        return None

    if len(face_locations) > 1:
        return None

    encodings = face_recognition.face_encodings(
        image,
        face_locations
    )

    if not encodings:
        return None

    return encodings[0].tolist()


# ============================================================
# SAVE FACE
# ============================================================


def register_face(
    username,
    image_path
):
    """
    Encode and save a user's face.
    """

    user = get_user(
        username
    )

    if user is None:
        return False, "User not found."

    encoding = encode_face(
        image_path
    )

    if encoding is None:
        return False, "Exactly one face must be visible."

    update_face_encoding(
        username,
        json.dumps(encoding)
    )

    return True, "Face registered successfully."


# ============================================================
# GET STORED FACE
# ============================================================


def get_face_encoding(
    username
):
    """
    Retrieve a stored face encoding.
    """

    user = get_user(
        username
    )

    if user is None:
        return None

    stored_encoding = user.get(
        "face_encoding"
    )

    if not stored_encoding:
        return None

    try:
        return json.loads(
            stored_encoding
        )

    except (
        json.JSONDecodeError,
        TypeError
    ):
        return None


# ============================================================
# VERIFY FACE
# ============================================================


def verify_face(
    username,
    image_path,
    tolerance=0.5
):
    """
    Compare a camera/image face against
    the user's stored face encoding.
    """

    stored_encoding = get_face_encoding(
        username
    )

    if stored_encoding is None:
        return False

    current_encoding = encode_face(
        image_path
    )

    if current_encoding is None:
        return False

    matches = face_recognition.compare_faces(
        [stored_encoding],
        current_encoding,
        tolerance=tolerance
    )

    return bool(
        matches and matches[0]
    )


# ============================================================
# TEST
# ============================================================


if __name__ == "__main__":

    print(
        "AURA face authentication module: OK"
    )