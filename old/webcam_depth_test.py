from ultralytics import YOLO
from transformers import pipeline
from PIL import Image

import cv2
import numpy as np
import time
import joblib

from collections import defaultdict, deque

from event_engine import AuraEventEngine


# =========================================================
# SETTINGS
# =========================================================

DEPTH_INTERVAL = 5
HISTORY_SIZE = 9

MOVEMENT_THRESHOLD = 6.0
MOVEMENT_CONFIRMATIONS = 2

AWAY_RESET_CONFIRMATIONS = 5

YOLO_CONFIDENCE = 0.70


# =========================================================
# LOAD MODELS
# =========================================================

print("Loading YOLO...")

yolo_model = YOLO("yolo11n.pt")


print("Loading Depth model...")

depth_model = pipeline(
    "depth-estimation",
    model="depth-anything/Depth-Anything-V2-Small-hf"
)


print("Loading AURA ML Risk Model...")

risk_model = joblib.load(
    "aura_risk_model.pkl"
)


print("Loading AURA Event Engine...")

event_engine = AuraEventEngine(
    cooldown=5,
    reset_confirmations=AWAY_RESET_CONFIRMATIONS
)


# =========================================================
# READY
# =========================================================

print()
print("==========================================")
print("AURA SYSTEM READY")
print("==========================================")
print("YOLO           : ENABLED")
print("Tracking       : ENABLED")
print("Depth          : ENABLED")
print("Stable Depth   : ENABLED")
print("Movement       : STABILIZED")
print("Position       : ENABLED")
print("ML Risk        : ENABLED")
print("Event Engine   : ENABLED")
print("==========================================")
print()


# =========================================================
# RISK LABELS
# =========================================================

risk_names = {
    0: "LOW",
    1: "MEDIUM",
    2: "HIGH"
}


# =========================================================
# CAMERA
# =========================================================

camera = cv2.VideoCapture(0)

if not camera.isOpened():

    print("ERROR: Could not open camera.")
    exit()


# =========================================================
# DEPTH HISTORY
# =========================================================

depth_histories = defaultdict(
    lambda: deque(
        maxlen=HISTORY_SIZE
    )
)


# =========================================================
# MOVEMENT
# =========================================================

movement_status = defaultdict(
    lambda: "STABLE"
)


movement_votes = defaultdict(
    lambda: deque(
        maxlen=MOVEMENT_CONFIRMATIONS
    )
)


# =========================================================
# EVENT STATE
# =========================================================

# Tracks which IDs have already produced an event
# during the current approach.

fired_events = set()


# Number of confirmed MOVING AWAY readings

away_counts = defaultdict(int)


# =========================================================
# DEPTH
# =========================================================

latest_depth_map = None

frame_count = 0


# =========================================================
# FPS
# =========================================================

previous_time = time.time()


# =========================================================
# DISPLAY EVENT
# =========================================================

last_event_message = ""

last_event_risk = ""

last_event_time = 0


# =========================================================
# MAIN LOOP
# =========================================================

while True:

    success, frame = camera.read()

    if not success:

        print("Camera frame failed.")

        break


    frame_count += 1


    # =====================================================
    # DEPTH
    # =====================================================

    depth_time = 0.0

    new_depth = False


    if (
        latest_depth_map is None
        or frame_count % DEPTH_INTERVAL == 0
    ):

        depth_start = time.time()


        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )


        pil_image = Image.fromarray(
            rgb_frame
        )


        depth_result = depth_model(
            pil_image
        )


        latest_depth_map = np.array(
            depth_result["depth"]
        )


        latest_depth_map = cv2.resize(
            latest_depth_map,
            (
                frame.shape[1],
                frame.shape[0]
            )
        )


        depth_time = (
            time.time() - depth_start
        )


        new_depth = True


    # =====================================================
    # YOLO TRACKING
    # =====================================================

    yolo_start = time.time()


    results = yolo_model.track(
        frame,
        persist=True,
        verbose=False
    )


    yolo_time = (
        time.time() - yolo_start
    )


    # =====================================================
    # DETECTIONS
    # =====================================================

    if latest_depth_map is not None:

        for result in results:

            if result.boxes is None:

                continue


            for box in result.boxes:

                # =========================================
                # CONFIDENCE
                # =========================================

                confidence = float(
                    box.conf[0]
                )


                if confidence < YOLO_CONFIDENCE:

                    continue


                # =========================================
                # TRACK ID
                # =========================================

                if box.id is None:

                    continue


                track_id = int(
                    box.id[0]
                )


                # =========================================
                # CLASS
                # =========================================

                class_id = int(
                    box.cls[0]
                )


                class_name = result.names[
                    class_id
                ]


                # =========================================
                # BOX
                # =========================================

                x1, y1, x2, y2 = (
                    box.xyxy[0].tolist()
                )


                x1 = max(
                    0,
                    int(x1)
                )

                y1 = max(
                    0,
                    int(y1)
                )

                x2 = min(
                    frame.shape[1] - 1,
                    int(x2)
                )

                y2 = min(
                    frame.shape[0] - 1,
                    int(y2)
                )


                if x2 <= x1 or y2 <= y1:

                    continue


                # =========================================
                # DEPTH
                # =========================================

                object_depth = latest_depth_map[
                    y1:y2,
                    x1:x2
                ]


                if object_depth.size == 0:

                    continue


                raw_depth = float(
                    np.median(
                        object_depth
                    )
                )


                # =========================================
                # HISTORY
                # =========================================

                if new_depth:

                    depth_histories[
                        track_id
                    ].append(
                        raw_depth
                    )


                history = depth_histories[
                    track_id
                ]


                if len(history) == 0:

                    continue


                stable_depth = float(
                    np.median(
                        history
                    )
                )


                # =========================================
                # MOVEMENT
                # =========================================

                movement = movement_status[
                    track_id
                ]


                if (
                    new_depth
                    and len(history) >= 6
                ):

                    values = list(
                        history
                    )


                    old_values = values[:-3]

                    recent_values = values[-3:]


                    old_average = float(
                        np.mean(
                            old_values
                        )
                    )


                    recent_average = float(
                        np.mean(
                            recent_values
                        )
                    )


                    trend = (
                        recent_average
                        - old_average
                    )


                    # -------------------------------------
                    # APPROACHING
                    # -------------------------------------

                    if (
                        trend
                        > MOVEMENT_THRESHOLD
                    ):

                        movement_votes[
                            track_id
                        ].append(
                            "APPROACHING"
                        )


                    # -------------------------------------
                    # MOVING AWAY
                    # -------------------------------------

                    elif (
                        trend
                        < -MOVEMENT_THRESHOLD
                    ):

                        movement_votes[
                            track_id
                        ].append(
                            "MOVING AWAY"
                        )


                    # -------------------------------------
                    # STABLE
                    # -------------------------------------

                    else:

                        movement_votes[
                            track_id
                        ].append(
                            "STABLE"
                        )


                    votes = list(
                        movement_votes[
                            track_id
                        ]
                    )


                    if (
                        len(votes)
                        >= MOVEMENT_CONFIRMATIONS
                    ):

                        recent_votes = votes[
                            -MOVEMENT_CONFIRMATIONS:
                        ]


                        if all(
                            v == "APPROACHING"
                            for v in recent_votes
                        ):

                            movement = (
                                "APPROACHING"
                            )


                        elif all(
                            v == "MOVING AWAY"
                            for v in recent_votes
                        ):

                            movement = (
                                "MOVING AWAY"
                            )


                        elif all(
                            v == "STABLE"
                            for v in recent_votes
                        ):

                            movement = "STABLE"


                    movement_status[
                        track_id
                    ] = movement


                # =================================================
                # APPROACH / AWAY EVENT STATE
                # =================================================

                if movement == "MOVING AWAY":

                    away_counts[
                        track_id
                    ] += 1


                    # ---------------------------------------------
                    # RESET ONLY AFTER 5 CONFIRMED AWAY READINGS
                    # ---------------------------------------------

                    if (
                        away_counts[
                            track_id
                        ]
                        >= AWAY_RESET_CONFIRMATIONS
                    ):

                        fired_events.discard(
                            track_id
                        )

                        away_counts[
                            track_id
                        ] = 0


                        event_engine.reset_track(
                            track_id,
                            class_name
                        )


                elif movement == "APPROACHING":

                    away_counts[
                        track_id
                    ] = 0


                # =================================================
                # POSITION
                # =================================================

                center_x = (
                    x1 + x2
                ) / 2


                image_width = (
                    frame.shape[1]
                )


                if (
                    center_x
                    < image_width * 0.35
                ):

                    direction = "LEFT"


                elif (
                    center_x
                    > image_width * 0.65
                ):

                    direction = "RIGHT"


                else:

                    direction = "CENTER"


                # =================================================
                # MOVEMENT CODE
                # =================================================

                movement_code = {

                    "STABLE": 0,

                    "APPROACHING": 1,

                    "MOVING AWAY": 2

                }[
                    movement
                ]


                # =================================================
                # POSITION CODE
                # =================================================

                position_code = {

                    "LEFT": 0,

                    "CENTER": 1,

                    "RIGHT": 2

                }[
                    direction
                ]


                # =================================================
                # OBJECT CODE
                # =================================================

                object_code = (
                    0
                    if class_name == "person"
                    else 1
                )


                # =================================================
                # ML
                # =================================================

                features = [[

                    stable_depth,

                    movement_code,

                    position_code,

                    object_code

                ]]


                prediction = risk_model.predict(
                    features
                )[0]


                probabilities = (
                    risk_model.predict_proba(
                        features
                    )[0]
                )


                risk_level = risk_names[
                    prediction
                ]


                risk_confidence = (
                    max(probabilities)
                    * 100
                )


                # =================================================
                # EVENT ENGINE
                # =================================================

                event = None


                # -------------------------------------------------
                # IMPORTANT:
                # Do NOT even call the Event Engine again
                # once this track already fired.
                # -------------------------------------------------

                if (
                    movement == "APPROACHING"
                    and risk_level != "LOW"
                    and track_id not in fired_events
                ):

                    event = event_engine.process(

                        track_id=track_id,

                        class_name=class_name,

                        direction=direction,

                        movement=movement,

                        risk_level=risk_level

                    )


                # =================================================
                # EVENT DETECTED
                # =================================================

                if event is not None:

                    # ---------------------------------------------
                    # LOCK THIS TRACK
                    # ---------------------------------------------

                    fired_events.add(
                        track_id
                    )


                    last_event_message = (
                        event["message"]
                    )


                    last_event_risk = (
                        event["risk"]
                    )


                    last_event_time = (
                        time.time()
                    )


                    print()
                    print()
                    print(
                        "=========================================="
                    )

                    print(
                        "🚨 AURA EVENT DETECTED"
                    )

                    print(
                        "=========================================="
                    )

                    print(
                        f"ID       : "
                        f"{event['track_id']}"
                    )

                    print(
                        f"Object   : "
                        f"{event['object']}"
                    )

                    print(
                        f"Position : "
                        f"{event['position']}"
                    )

                    print(
                        f"Movement : "
                        f"{event['movement']}"
                    )

                    print(
                        f"Risk     : "
                        f"{event['risk']}"
                    )

                    print(
                        f"Message  : "
                        f"{event['message']}"
                    )

                    print(
                        "=========================================="
                    )


                # =================================================
                # DRAW BOX
                # =================================================

                cv2.rectangle(

                    frame,

                    (x1, y1),

                    (x2, y2),

                    (0, 255, 0),

                    2

                )


                # =================================================
                # DISPLAY
                # =================================================

                cv2.putText(

                    frame,

                    f"ID:{track_id} {class_name}",

                    (
                        x1,
                        max(
                            25,
                            y1 - 40
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.6,

                    (0, 255, 0),

                    2

                )


                cv2.putText(

                    frame,

                    f"Raw:{raw_depth:.0f} "
                    f"Stable:{stable_depth:.0f}",

                    (
                        x1,
                        max(
                            50,
                            y1 - 15
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.6,

                    (0, 255, 255),

                    2

                )


                cv2.putText(

                    frame,

                    direction,

                    (
                        x1 + 5,
                        min(
                            y1 + 30,
                            frame.shape[0] - 65
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.7,

                    (255, 255, 0),

                    2

                )


                cv2.putText(

                    frame,

                    movement,

                    (
                        x1 + 5,
                        min(
                            y1 + 60,
                            frame.shape[0] - 40
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.7,

                    (0, 165, 255),

                    2

                )


                cv2.putText(

                    frame,

                    f"ML RISK: {risk_level} "
                    f"{risk_confidence:.1f}%",

                    (
                        x1 + 5,
                        min(
                            y1 + 90,
                            frame.shape[0] - 10
                        )
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.65,

                    (0, 0, 255),

                    2

                )


    # =========================================================
    # CLEANUP
    # =========================================================

    event_engine.cleanup()


    # =========================================================
    # FPS
    # =========================================================

    current_time = time.time()

    frame_time = (
        current_time
        - previous_time
    )

    previous_time = current_time


    if frame_time > 0:

        fps = 1 / frame_time

    else:

        fps = 0


    cv2.putText(

        frame,

        f"FPS: {fps:.1f}",

        (20, 40),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.8,

        (0, 255, 0),

        2

    )


    cv2.putText(

        frame,

        f"YOLO: {yolo_time:.2f}s",

        (20, 75),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (0, 255, 255),

        2

    )


    if new_depth:

        depth_text = (
            f"Depth: {depth_time:.2f}s"
        )

    else:

        depth_text = "Depth: cached"


    cv2.putText(

        frame,

        depth_text,

        (20, 110),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (255, 255, 0),

        2

    )


    cv2.putText(

        frame,

        "AURA: ML + EVENT ENGINE",

        (20, 145),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (0, 255, 0),

        2

    )


    # =========================================================
    # LAST EVENT
    # =========================================================

    event_age = (
        time.time()
        - last_event_time
    )


    if (
        last_event_message
        and event_age < 5
    ):

        prefix = (
            "DANGER: "
            if last_event_risk == "HIGH"
            else "WARNING: "
        )


        cv2.putText(

            frame,

            prefix + last_event_message,

            (
                20,
                frame.shape[0] - 30
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.65,

            (0, 0, 255),

            2

        )


    # =========================================================
    # SHOW
    # =========================================================

    cv2.imshow(

        "AURA - Live ML + Event Engine",

        frame

    )


    # =========================================================
    # QUIT
    # =========================================================

    if (
        cv2.waitKey(1)
        & 0xFF
        == ord("q")
    ):

        break


# =========================================================
# CLEANUP
# =========================================================

camera.release()

cv2.destroyAllWindows()


print()
print()
print(
    "=========================================="
)

print(
    "AURA LIVE SYSTEM STOPPED"
)

print(
    "=========================================="
)