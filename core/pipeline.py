import time

from .detector import ObjectDetector
from .tracker import ObjectTracker
from .depth import DepthEstimator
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
    YOLO Detection
          ↓
    Object Tracking
          ↓
    Depth Estimation
          ↓
    Movement Analysis
          ↓
    Position Analysis
          ↓
    ML Risk Prediction
          ↓
    Event Engine
          ↓
    Processed Object State
    """

    def __init__(
        self,
        yolo_model="yolo11n.pt",
        risk_model="aura_risk_model.pkl",
        depth_model="depth-anything/Depth-Anything-V2-Small-hf",
    ):

        print("=" * 60)
        print("Initializing AURA Pipeline...")
        print("=" * 60)

        # =================================================
        # YOLO DETECTOR
        # =================================================

        self.detector = ObjectDetector(
            model_path=yolo_model,
            confidence=0.70
        )

        # =================================================
        # OBJECT TRACKER
        # =================================================

        self.tracker = ObjectTracker()

        # =================================================
        # DEPTH ESTIMATOR
        # =================================================

        self.depth = DepthEstimator(
            model_name=depth_model,
            history_size=9
        )

        # =================================================
        # MOVEMENT ANALYZER
        # =================================================

        self.movement = MovementAnalyzer(
            history_size=9,
            movement_threshold=6.0,
            confirmations=2
        )

        # =================================================
        # POSITION ANALYZER
        # =================================================

        self.position = PositionAnalyzer(
            left_ratio=0.35,
            right_ratio=0.65
        )

        # =================================================
        # ML RISK ENGINE
        # =================================================

        self.risk = RiskEngine(
            model_path=risk_model
        )

        # =================================================
        # EVENT ENGINE
        # =================================================

        self.events = CoreEventEngine(
            cooldown=5,
            reset_confirmations=5
        )

        # =================================================
        # PIPELINE STATE
        # =================================================

        self.frame_count = 0

        self.last_process_time = time.time()

        print("AURA Pipeline Ready.")
        print("=" * 60)

    # =====================================================
    # PROCESS ONE FRAME
    # =====================================================

    def process_frame(
        self,
        frame,
        calculate_depth=True
    ):
        """
        Process one camera frame through the
        complete AURA intelligence pipeline.

        Parameters
        ----------
        frame:
            OpenCV BGR frame.

        calculate_depth:
            Whether to calculate a new depth map.

        Returns
        -------
        list
            List containing complete state for
            every successfully processed object.
        """

        self.frame_count += 1

        # =================================================
        # 1. YOLO DETECTION
        # =================================================

        detections = self.detector.detect(
            frame
        )

        # =================================================
        # 2. OBJECT TRACKING
        # =================================================

        tracked_objects = self.tracker.update(
            detections
        )

        # =================================================
        # 3. DEPTH ESTIMATION
        # =================================================

        # Calculate depth when requested OR when
        # no previous depth map exists.

        if (
            calculate_depth
            or self.depth.latest_depth_map is None
        ):

            self.depth.estimate(
                frame
            )

        # =================================================
        # RESULT STORAGE
        # =================================================

        processed_objects = []

        # =================================================
        # 4. PROCESS EACH TRACKED OBJECT
        # =================================================

        for obj in tracked_objects:

            # -------------------------------------------------
            # Basic object information
            # -------------------------------------------------

            track_id = obj["id"]

            class_name = obj["class_name"]

            bbox = obj["bbox"]

            confidence = obj["confidence"]

            center = obj["center"]

            # -------------------------------------------------
            # DEPTH
            # -------------------------------------------------

            depth_data = self.depth.get_object_depth(
                track_id=track_id,
                bbox=bbox
            )

            # If depth cannot be obtained,
            # skip this object safely.

            if depth_data is None:
                continue

            raw_depth = depth_data[
                "raw_depth"
            ]

            stable_depth = depth_data[
                "stable_depth"
            ]

            # =================================================
            # MOVEMENT
            # =================================================

            movement = self.movement.update(
                track_id=track_id,
                depth=raw_depth,
                new_depth=calculate_depth
            )

            # =================================================
            # POSITION
            # =================================================

            direction = self.position.get_position(
                bbox=bbox,
                frame_width=frame.shape[1]
            )

            # =================================================
            # ML RISK
            # =================================================

            risk_data = self.risk.predict(
                stable_depth=stable_depth,
                movement=movement,
                position=direction,
                object_type=class_name
            )

            risk_level = risk_data[
                "risk"
            ]

            risk_confidence = risk_data[
                "confidence"
            ]

            # =================================================
            # EVENT ENGINE
            # =================================================

            event = self.events.process(
                track_id=track_id,
                class_name=class_name,
                direction=direction,
                movement=movement,
                risk_level=risk_level
            )

            # =================================================
            # COMPLETE OBJECT STATE
            # =================================================

            object_state = {

                "id": track_id,

                "class_name": class_name,

                "confidence": confidence,

                "bbox": bbox,

                "center": center,

                "raw_depth": raw_depth,

                "stable_depth": stable_depth,

                "movement": movement,

                "position": direction,

                "risk": risk_level,

                "risk_confidence": risk_confidence,

                "event": event,

            }

            processed_objects.append(
                object_state
            )

        # =================================================
        # CLEAN EVENT ENGINE
        # =================================================

        self.events.cleanup()

        # =================================================
        # RETURN COMPLETE PIPELINE RESULT
        # =================================================

        return processed_objects

    # =====================================================
    # RESET TRACK
    # =====================================================

    def reset_track(
        self,
        track_id,
        class_name
    ):
        """
        Reset all stored information associated
        with one tracked object.
        """

        # -------------------------------------------------
        # DEPTH HISTORY
        # -------------------------------------------------

        self.depth.clear_track(
            track_id
        )

        # -------------------------------------------------
        # MOVEMENT HISTORY
        # -------------------------------------------------

        self.movement.clear_track(
            track_id
        )

        # -------------------------------------------------
        # EVENT STATE
        # -------------------------------------------------

        self.events.reset_track(
            track_id,
            class_name
        )

    # =====================================================
    # RESET ENTIRE PIPELINE
    # =====================================================

    def reset(self):
        """
        Reset the complete AURA pipeline state.

        Useful when restarting the camera or
        beginning a completely new scene.
        """

        print("Resetting AURA Pipeline...")

        # Re-create tracker
        self.tracker = ObjectTracker()

        # Re-create depth estimator
        self.depth = DepthEstimator(
            model_name=self.depth.model_name
            if hasattr(self.depth, "model_name")
            else "depth-anything/Depth-Anything-V2-Small-hf",
            history_size=9
        )

        # Re-create movement analyzer
        self.movement = MovementAnalyzer(
            history_size=9,
            movement_threshold=6.0,
            confirmations=2
        )

        # Re-create event engine
        self.events = CoreEventEngine(
            cooldown=5,
            reset_confirmations=5
        )

        self.frame_count = 0

        self.last_process_time = time.time()

        print("AURA Pipeline Reset Complete.")

    # =====================================================
    # PIPELINE STATUS
    # =====================================================

    def get_status(self):
        """
        Return basic pipeline runtime information.
        """

        return {
            "frame_count": self.frame_count,
            "pipeline": "AURA",
            "detector": "YOLO",
            "tracking": True,
            "depth": True,
            "movement": True,
            "position": True,
            "risk_engine": True,
            "event_engine": True,
        }