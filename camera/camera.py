import cv2


class Camera:
    """
    AURA webcam manager.

    Handles opening, reading, and releasing
    the webcam.
    """

    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.cap = None

    def open(self):
        """Open the webcam."""

        self.cap = cv2.VideoCapture(
            self.camera_index
        )

        if not self.cap.isOpened():
            raise RuntimeError(
                "ERROR: Could not open camera."
            )

        return True

    def read(self):
        """Read one frame from the webcam."""

        if self.cap is None:
            raise RuntimeError(
                "Camera has not been opened."
            )

        success, frame = self.cap.read()

        if not success:
            return False, None

        return True, frame

    def release(self):
        """Release the webcam."""

        if self.cap is not None:
            self.cap.release()

        self.cap = None

    def is_opened(self):
        """Check whether the webcam is currently open."""

        if self.cap is None:
            return False

        return self.cap.isOpened()