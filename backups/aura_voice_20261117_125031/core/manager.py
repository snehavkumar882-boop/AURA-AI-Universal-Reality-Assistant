import cv2
import numpy as np
import threading
import time
import os

from .config import (
    STATE_FILE,
    EVENT_LOG_FILE,
    WEBCAM_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT
)
from .pipeline import AuraPipeline
from .announcement_engine import AuraAnnouncementEngine
from speech.tts import speak


class AuraVisionManager:
    """
    Singleton Lifecycle Manager for AURA Vision Engine B1.
    Controls camera capture, real-time RF-DETR + ByteTrack + Depth Anything V2 pipeline,
    MJPEG frame streaming buffer, and system state reporting.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(AuraVisionManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, camera_index=WEBCAM_INDEX):
        if getattr(self, "_initialized", False):
            return

        self.camera_index = camera_index
        self._pipeline = None
        self.status = "OFFLINE"
        self.error_message = None

        self._thread = None
        self._stop_event = threading.Event()
        self._frame_lock = threading.Lock()
        self.latest_jpeg = None
        self.latest_frame_bgr = None
        self.latest_raw_frame_bgr = None
        self.active_user_id = None
        self.start_time = None

        self.announcement_engine = AuraAnnouncementEngine()
        self.navigation_active = False

        self._initialized = True

    @property
    def pipeline(self):
        if self._pipeline is None:
            self._pipeline = AuraPipeline()
        return self._pipeline

    @pipeline.setter
    def pipeline(self, val):
        self._pipeline = val

    def start(self, user_id=None, camera_index=None, navigation=True):
        """
        Start the vision engine loop in a background thread.
        """
        with self._lock:
            if self.status in ("ONLINE", "STARTING"):
                if navigation and not self.navigation_active:
                    self.start_navigation()
                return True, "Vision Engine is already running."

            self.status = "STARTING"
            self.error_message = None
            self.active_user_id = user_id
            if camera_index is not None:
                self.camera_index = camera_index

            if navigation:
                self.navigation_active = True
                self.announcement_engine.navigation_active = True
                self.announcement_engine.announce("Starting AURA navigation. Vision engine is active.", priority="INFO")

            self._stop_event.clear()
            self._thread = threading.Thread(target=self._worker_loop, daemon=True)
            self._thread.start()

            # Wait briefly for startup
            time.sleep(0.5)
            if self.status == "ERROR":
                return False, self.error_message or "Failed to start camera."

            return True, "Vision Engine started successfully."

    def stop(self):
        """
        Stop the vision engine loop and release resources.
        """
        with self._lock:
            if self.status == "OFFLINE":
                return True, "Vision Engine is already offline."

            self._stop_event.set()
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=3.0)

            self.status = "OFFLINE"
            self.navigation_active = False
            self.announcement_engine.stop_navigation()

            if self._pipeline:
                self._pipeline.shutdown()
            with self._frame_lock:
                self.latest_jpeg = None
                self.latest_frame_bgr = None
                self.latest_raw_frame_bgr = None

            return True, "Vision Engine stopped successfully."

    def start_navigation(self):
        """Turn on verbal navigation announcements."""
        self.navigation_active = True
        return self.announcement_engine.start_navigation()

    def stop_navigation(self):
        """Turn off verbal navigation announcements without killing camera feed."""
        self.navigation_active = False
        return self.announcement_engine.stop_navigation()

    def repeat_announcement(self):
        """Repeat the last spoken announcement."""
        return self.announcement_engine.repeat_last_announcement()

    def describe_surroundings(self):
        """Trigger an immediate surroundings scene description."""
        objs = self.pipeline.latest_objects if self._pipeline else []
        return self.announcement_engine.describe_surroundings(objs)

    def _worker_loop(self):
        """
        Core vision processing loop.
        """
        print(f"[AURA MANAGER] Opening camera device {self.camera_index}...")
        cap = cv2.VideoCapture(self.camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

        if not cap.isOpened():
            err = f"Camera device {self.camera_index} could not be opened. Permission denied or no camera available."
            print(f"[AURA MANAGER ERROR] {err}")
            self.status = "ERROR"
            self.error_message = err
            self.pipeline.shutdown(error=err)
            return

        self.status = "ONLINE"
        self.start_time = time.time()
        print("[AURA MANAGER] Camera connected. Vision Engine B1 is ONLINE.")

        frame_idx = 0
        try:
            while not self._stop_event.is_set():
                ret, frame = cap.read()
                if not ret or frame is None:
                    print("[AURA MANAGER WARNING] Failed to grab camera frame.")
                    time.sleep(0.05)
                    continue

                frame_idx += 1
                # Run metric depth calculation every 5 frames for balance of speed and accuracy
                calculate_depth = (frame_idx % 5 == 0)

                # Process through active B1 pipeline
                objects = self.pipeline.process_frame(frame, calculate_depth=calculate_depth)

                # Process voice announcements for navigation
                try:
                    self.announcement_engine.process_frame(objects)
                except Exception as ann_err:
                    print(f"[AURA ANNOUNCEMENT ERROR] {ann_err}")

                # Annotate frame
                annotated = self._annotate_frame(frame, objects)

                # Compress to JPEG for MJPEG stream
                success, encoded = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if success:
                    with self._frame_lock:
                        self.latest_jpeg = encoded.tobytes()
                        self.latest_frame_bgr = annotated
                        self.latest_raw_frame_bgr = frame.copy()

                time.sleep(0.03)  # ~30 FPS throttle
        except Exception as e:
            print(f"[AURA MANAGER EXCEPTION] {e}")
            self.status = "ERROR"
            self.error_message = str(e)
            self.pipeline.shutdown(error=str(e))
        finally:
            cap.release()
            print("[AURA MANAGER] Camera released.")

    def _annotate_frame(self, frame, objects):
        """
        Render bounding boxes, distances, positions, movement, and risk tags onto the frame.
        """
        annotated = frame.copy()
        for obj in objects:
            x1, y1, x2, y2 = obj["bbox"]
            risk = obj.get("risk", "LOW")
            dist = obj.get("distance")
            pos = obj.get("position", "CENTER")
            mov = obj.get("movement", "STABLE")
            name = obj.get("class_name", "object")
            tid = obj.get("id", 0)

            # Colors according to deterministic safety level
            if risk == "DANGER":
                color = (0, 0, 255)  # Red
            elif risk == "CAUTION":
                color = (0, 165, 255)  # Orange
            elif risk == "UNKNOWN":
                color = (180, 180, 180)  # Grey
            else:
                color = (0, 255, 0)  # Green

            # Bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

            # Header label
            dist_text = f"{dist:.2f}m" if dist is not None else "DEPTH..."
            label = f"{name} #{tid} | {dist_text} | {pos} | {mov}"
            cv2.putText(
                annotated,
                label,
                (x1, max(22, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                color,
                2
            )

        # AURA Status Header
        h, w = annotated.shape[:2]
        cv2.putText(
            annotated,
            f"AURA B1 | RF-DETR + BYTETRACK + METRIC DEPTH | STATUS: {self.status}",
            (15, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2
        )
        return annotated

    def get_latest_frame_bgr(self):
        """Return a safe copy of the latest shared camera frame."""
        with self._frame_lock:
            if self.status != "ONLINE" or self.latest_raw_frame_bgr is None:
                return None
            return self.latest_raw_frame_bgr.copy()

    def get_latest_frame_jpeg(self):
        """
        Retrieve latest JPEG bytes, or generate informative standby card if offline or errored.
        """
        with self._frame_lock:
            if self.status == "ONLINE" and self.latest_jpeg is not None:
                return self.latest_jpeg

        # Standby image generator
        img = np.zeros((360, 640, 3), dtype=np.uint8)
        img[:] = (24, 24, 28)  # Dark charcoal slate

        # Draw border
        cv2.rectangle(img, (10, 10), (630, 350), (45, 45, 55), 2)

        # Title
        cv2.putText(img, "AURA VISION ENGINE", (190, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)

        if self.status == "ERROR":
            cv2.putText(img, "CAMERA HARDWARE / PERMISSION ERROR", (110, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 255), 2)
            msg = self.error_message or "Could not access camera device."
            cv2.putText(img, msg[:60], (60, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 200), 1)
        elif self.status == "STARTING":
            cv2.putText(img, "INITIALIZING CAMERA & MODELS...", (160, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 215, 255), 2)
        else:
            cv2.putText(img, "STATUS: STANDBY / OFFLINE", (185, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (160, 160, 170), 2)
            cv2.putText(img, "Click 'Start Camera' on the Dashboard to activate.", (130, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (200, 200, 200), 1)

        cv2.putText(img, time.strftime("%Y-%m-%d %H:%M:%S"), (240, 310), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100, 100, 110), 1)

        _, encoded = cv2.imencode(".jpg", img)
        return encoded.tobytes()

    def get_state(self):
        """
        Return comprehensive lifecycle and intelligence state dictionary.
        """
        if self._pipeline is not None:
            base_state = self._pipeline.write_state(self._pipeline.latest_objects, engine_status=self.status)
        else:
            base_state = {
                "engine": self.status,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "overall_safety": "LOW",
                "object_count": 0,
                "objects": []
            }
        base_state["status"] = self.status
        base_state["error"] = self.error_message
        base_state["uptime_seconds"] = int(time.time() - self.start_time) if (self.status == "ONLINE" and self.start_time) else 0

        # Voice-first navigation telemetry
        ann_engine = getattr(self, "announcement_engine", None)
        base_state["navigation_active"] = getattr(ann_engine, "navigation_active", False) if ann_engine else False
        base_state["last_announcement"] = getattr(ann_engine, "last_announcement_text", "") if ann_engine else ""
        base_state["last_announcement_time"] = getattr(ann_engine, "last_announcement_time", 0.0) if ann_engine else 0.0
        base_state["announcement_id"] = getattr(ann_engine, "last_announcement_id", 0) if ann_engine else 0
        base_state["announcements"] = list(getattr(ann_engine, "announcement_history", []))[-10:] if ann_engine else []

        return base_state


# Global singleton manager instance
vision_manager = AuraVisionManager()
