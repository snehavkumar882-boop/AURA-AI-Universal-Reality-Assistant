import time
import json
import os
import threading

from .config import (
    STATE_FILE,
    EVENT_LOG_FILE,
    DETECTION_CONFIDENCE,
    DEPTH_MODEL_NAME
)
from .detector import RFDETRDetector
from .tracker import ByteTrackManager
from .depth import MetricDepthEstimator
from .movement import MovementAnalyzer
from .position import PositionAnalyzer
from .risk_engine import RiskEngine
from .event_engine import CoreEventEngine


class AuraPipeline:
    """
    Central AURA intelligence pipeline.

    FLOW
    ----
    Camera Frame
          ↓
    RF-DETR Small Detection
          ↓
    ByteTrack Object Tracking
          ↓
    Metric Depth Estimation (Depth Anything V2)
          ↓
    Movement Analysis (Approach/Departure Trends)
          ↓
    Spatial Position Analysis (Left/Center/Right)
          ↓
    Deterministic Risk Classification (LOW/CAUTION/DANGER)
          ↓
    Event Engine (Alert Generation & Deduplication)
          ↓
    JSON State & Event Reporting (Dashboard API / Logs)
    """

    def __init__(
        self,
        detector=None,
        tracker=None,
        depth=None,
        movement=None,
        position=None,
        risk=None,
        events=None,
        state_file=STATE_FILE,
        event_log_file=EVENT_LOG_FILE,
        confidence=DETECTION_CONFIDENCE
    ):
        print("=" * 60)
        print("Initializing AURA Intelligence Pipeline...")
        print("=" * 60)

        self.detector = detector if detector is not None else RFDETRDetector(confidence=confidence)
        self.tracker = tracker if tracker is not None else ByteTrackManager()
        self.depth = depth if depth is not None else MetricDepthEstimator(model_name=DEPTH_MODEL_NAME)
        self.movement = movement if movement is not None else MovementAnalyzer()
        self.position = position if position is not None else PositionAnalyzer()
        self.risk = risk if risk is not None else RiskEngine()
        self.events = events if events is not None else CoreEventEngine(log_file=event_log_file)

        self.state_file = state_file
        self.event_log_file = event_log_file

        self.frame_count = 0
        self.status = "ONLINE"
        self.latest_objects = []

        print("AURA Pipeline Ready.")
        print("=" * 60)

    def process_frame(self, frame_bgr, calculate_depth=True):
        """
        Process one OpenCV BGR camera frame through the full pipeline.

        Parameters
        ----------
        frame_bgr : np.ndarray
            OpenCV BGR image.
        calculate_depth : bool
            Whether to recompute depth map on this frame.

        Returns
        -------
        list of dict:
            Processed objects with bounding boxes, metric depths,
            movement trends, spatial positions, and risk levels.
        """
        if frame_bgr is None:
            return []

        self.frame_count += 1
        frame_height, frame_width = frame_bgr.shape[:2]

        # 1. Detection
        detections = self.detector.detect(frame_bgr)

        # 2. Tracking
        tracked_objects = self.tracker.update(detections)

        # 3. Depth estimation
        if calculate_depth or self.depth.latest_depth_map is None:
            self.depth.estimate(frame_bgr)

        processed_objects = []

        # 4. Enriched object processing
        for obj in tracked_objects:
            track_id = obj["id"]
            class_name = obj["class_name"]
            bbox = obj["bbox"]
            conf = obj["confidence"]
            center = obj["center"]

            # Depth
            depth_info = self.depth.get_object_depth(
                track_id=track_id,
                bbox=bbox,
                update_history=calculate_depth
            )

            raw_depth = depth_info.get("raw_depth")
            stable_depth = depth_info.get("stable_depth")
            dist_to_use = stable_depth if stable_depth is not None else raw_depth

            # Movement
            movement = self.movement.update(
                track_id=track_id,
                distance=dist_to_use,
                new_measurement=calculate_depth
            )

            # Spatial Position
            pos_label = self.position.get_position(
                bbox=bbox,
                frame_width=frame_width
            )

            # Risk Classification
            risk_info = self.risk.predict(
                distance=dist_to_use,
                movement=movement,
                position=pos_label,
                object_type=class_name
            )

            risk_level = risk_info["risk"]
            risk_conf = risk_info["confidence"]

            # Safety Event Engine
            event = self.events.process(
                track_id=track_id,
                class_name=class_name,
                direction=pos_label,
                movement=movement,
                risk_level=risk_level,
                distance=dist_to_use
            )

            record = {
                "id": track_id,
                "class_name": class_name,
                "confidence": round(conf, 2),
                "bbox": bbox,
                "center": center,
                "distance": dist_to_use,
                "raw_depth": raw_depth,
                "stable_depth": stable_depth,
                "movement": movement,
                "position": pos_label,
                "risk": risk_level,
                "risk_confidence": risk_conf,
                "event": event
            }
            processed_objects.append(record)

        self.latest_objects = processed_objects
        self.write_state(processed_objects, engine_status="ONLINE")

        return processed_objects

    def write_state(self, objects, engine_status="ONLINE"):
        """
        Write current AURA state to JSON for dashboard / API consumers.
        """
        self.status = engine_status

        if engine_status != "ONLINE":
            overall_safety = "UNAVAILABLE"
        elif not objects:
            overall_safety = "SAFE"
        else:
            overall_safety = "LOW"
            for obj in objects:
                safety = obj.get("risk", "LOW")
                if safety in ("DANGER", "HIGH"):
                    overall_safety = "DANGER"
                    break
                elif safety == "CAUTION" and overall_safety != "DANGER":
                    overall_safety = "CAUTION"
                elif safety == "UNKNOWN" and overall_safety == "LOW":
                    overall_safety = "UNKNOWN"

        state_payload = {
            "engine": engine_status,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "overall_safety": overall_safety,
            "object_count": len(objects),
            "objects": objects
        }

        if not self.state_file:
            return state_payload

        try:
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            temp_path = f"{self.state_file}.{os.getpid()}.{threading.get_ident()}.tmp"
            with open(temp_path, "w") as f:
                json.dump(state_payload, f, indent=4)
            os.replace(temp_path, self.state_file)
        except Exception as e:
            print(f"[AURA STATE ERROR] Could not persist state: {e}")

        return state_payload

    def shutdown(self, error=None):
        """
        Perform safe shutdown and mark state as OFFLINE or ERROR.
        """
        status = "ERROR" if error else "OFFLINE"
        self.status = status
        self.write_state([], engine_status=status)
        print(f"[AURA PIPELINE] Shutdown complete. State: {status}")