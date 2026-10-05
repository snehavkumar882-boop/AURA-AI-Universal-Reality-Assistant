import cv2
import face_recognition
import json

from ui.auth_database import get_user, update_face_encoding


def register_face(username):
    """
    Capture the user's face from the webcam
    and store the face encoding in the AURA database.
    """

    # --------------------------------------------------------
    # CHECK USER
    # --------------------------------------------------------

    user = get_user(username)

    if user is None:
        print("❌ User not found.")
        return False

    print()
    print("========================================")
    print("        AURA FACE REGISTRATION")
    print("========================================")
    print()
    print("Look directly at the camera.")
    print("Press Q to cancel.")
    print()

    # --------------------------------------------------------
    # OPEN CAMERA
    # --------------------------------------------------------

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("❌ Could not open webcam.")
        return False

    registered = False

    while True:

        success, frame = camera.read()

        if not success:
            print("❌ Failed to read webcam frame.")
            break

        # ----------------------------------------------------
        # CONVERT BGR → RGB
        # ----------------------------------------------------

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # ----------------------------------------------------
        # DETECT FACES
        # ----------------------------------------------------

        face_locations = face_recognition.face_locations(
            rgb_frame
        )

        # ----------------------------------------------------
        # EXACTLY ONE FACE REQUIRED
        # ----------------------------------------------------

        if len(face_locations) == 0:

            message = "No face detected"

            cv2.putText(
                frame,
                message,
                (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )

        elif len(face_locations) > 1:

            message = "Only one face allowed"

            cv2.putText(
                frame,
                message,
                (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )

        else:

            # ------------------------------------------------
            # ONE FACE FOUND
            # ------------------------------------------------

            message = "Face detected - registering..."

            cv2.putText(
                frame,
                message,
                (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            # ------------------------------------------------
            # CREATE FACE ENCODING
            # ------------------------------------------------

            encodings = face_recognition.face_encodings(
                rgb_frame,
                face_locations
            )

            if len(encodings) == 1:

                face_encoding = encodings[0]

                # Convert numpy array → JSON string
                face_encoding_json = json.dumps(
                    face_encoding.tolist()
                )

                # ------------------------------------------------
                # SAVE TO DATABASE
                # ------------------------------------------------

                update_face_encoding(
                    username,
                    face_encoding_json
                )

                registered = True

                print()
                print("✅ Face registered successfully.")
                print(f"User: {username}")
                print()

                # Draw rectangle
                top, right, bottom, left = face_locations[0]

                cv2.rectangle(
                    frame,
                    (left, top),
                    (right, bottom),
                    (0, 255, 0),
                    2
                )

                cv2.imshow(
                    "AURA - Face Registration",
                    frame
                )

                cv2.waitKey(1500)

                break

        # ----------------------------------------------------
        # DRAW FACE BOXES
        # ----------------------------------------------------

        for top, right, bottom, left in face_locations:

            cv2.rectangle(
                frame,
                (left, top),
                (right, bottom),
                (255, 0, 0),
                2
            )

        # ----------------------------------------------------
        # SHOW CAMERA
        # ----------------------------------------------------

        cv2.imshow(
            "AURA - Face Registration",
            frame
        )

        # ----------------------------------------------------
        # Q = QUIT
        # ----------------------------------------------------

        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("Face registration cancelled.")
            break

    # --------------------------------------------------------
    # CLEANUP
    # --------------------------------------------------------

    camera.release()
    cv2.destroyAllWindows()

    return registered


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    username = input(
        "Enter username to register face: "
    ).strip()

    register_face(username)