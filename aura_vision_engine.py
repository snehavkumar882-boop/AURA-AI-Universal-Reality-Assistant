import cv2
import numpy as np
import supervision as sv
import threading
import speech_recognition as sr

import multiprocessing as mp
import queue
import time
import json
import os
import io
import subprocess

from rfdetr.assets.coco_classes import COCO_CLASSES
from collections import defaultdict, deque

from PIL import Image
from transformers import pipeline
from rfdetr import RFDETRSmall

from environment_engine import (
    describe_scene,
    describe_ahead,
    describe_left,
    describe_right
)


# ============================================================
# AURA VISION ENGINE
# ============================================================

CONFIDENCE = 0.55
DEPTH_INTERVAL = 0.8

DEPTH_MODEL_NAME = (
    "depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf"
)

DANGER_DISTANCE = 0.90
CAUTION_DISTANCE = 1.80

CENTER_LEFT = 0.35
CENTER_RIGHT = 0.65

OBJECT_VOICE_COOLDOWN = 10.0
SAFETY_VOICE_COOLDOWN = 5.0

MIN_DISTANCE = 0.20
MAX_DISTANCE = 15.0

EVENT_LOG_FILE = "logs/aura_events.json"
STATE_FILE = "logs/aura_state.json"

os.makedirs("logs", exist_ok=True)


# ============================================================
# GLOBAL STATE
# ============================================================

depth_history = defaultdict(
    lambda: deque(maxlen=9)
)

last_object_voice = {}
last_safety_voice = {}
last_safety_state = {}

voice_lock = threading.Lock()

event_history = deque(maxlen=100)


# ============================================================
# VOICE COMMAND STATE
# ============================================================

voice_command_lock = threading.Lock()

latest_objects = []

command_active = False
last_command_time = 0.0

stop_requested = False

COMMAND_PAUSE_SECONDS = 5.0


# ============================================================
# NEW: AURA SPEAKING STATE
# Prevents microphone from listening while AURA is speaking.
# ============================================================

aura_is_speaking = False


# ============================================================
# VOICE ENGINE
# ============================================================

def speak(message):
    """
    Speak asynchronously using macOS 'say'.

    The aura_is_speaking flag prevents the microphone
    listener from treating AURA's own voice as a command.
    """

    global aura_is_speaking

    def _speak():

        global aura_is_speaking

        with voice_lock:

            aura_is_speaking = True

            try:

                print(
                    f"[AURA VOICE] {message}"
                )

                subprocess.run(
                    ["say", message],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )

            except Exception as e:

                print(
                    f"[VOICE ERROR] {e}"
                )

            finally:

                aura_is_speaking = False

                # Small settling period so the microphone
                # does not immediately capture the tail
                # of AURA's spoken response.
                time.sleep(0.4)

    thread = threading.Thread(
        target=_speak,
        daemon=True
    )

    thread.start()


# ============================================================
# POSITION
# ============================================================

def calculate_position(
    x_center,
    frame_width
):

    relative_x = (
        x_center / frame_width
    )

    if relative_x < CENTER_LEFT:

        return "LEFT"

    elif relative_x > CENTER_RIGHT:

        return "RIGHT"

    else:

        return "CENTER"


# ============================================================
# HUMAN FRIENDLY POSITION
# ============================================================

def position_phrase(position):

    if position == "LEFT":

        return "near to your left"

    elif position == "RIGHT":

        return "near to your right"

    else:

        return "in front of you"


# ============================================================
# MOVEMENT
# ============================================================

def calculate_movement(history):
    clean = [v for v in history if v is not None and np.isfinite(v) and v > 0]
    if len(clean) < 3:
        return "UNKNOWN"

    old_values = clean[:2]
    recent_values = clean[-2:]

    if not old_values or not recent_values:
        return "UNKNOWN"

    old_avg = float(np.mean(old_values))
    recent_avg = float(np.mean(recent_values))

    change = (
        old_avg - recent_avg
    )

    if change > 0.08:

        return "APPROACHING"

    elif change < -0.08:

        return "MOVING AWAY"

    else:

        return "STABLE"


# ============================================================
# SAFETY ENGINE
# ============================================================

def calculate_safety(
    distance,
    position,
    movement
):

    if distance is None:

        return "UNKNOWN"

    if distance <= 0:

        return "UNKNOWN"

    if (
        movement == "APPROACHING"
        and distance <= DANGER_DISTANCE
    ):

        return "DANGER"

    if (
        position == "CENTER"
        and distance <= 0.70
    ):

        return "DANGER"

    if (
        movement == "APPROACHING"
        and distance <= CAUTION_DISTANCE
    ):

        return "CAUTION"

    return "SAFE"


# ============================================================
# NORMAL OBJECT AWARENESS
# ============================================================

def announce_object(
    object_name,
    tracker_id,
    distance,
    position,
    movement
):

    global command_active
    global last_command_time

    if distance is None:
        return

    if distance <= 0:
        return

    if distance < MIN_DISTANCE:
        return

    if distance > MAX_DISTANCE:
        return

    # Do not interrupt an active voice command.
    if command_active:
        return

    # Give the user a quiet period after a command.
    if (
        time.time() - last_command_time
        < COMMAND_PAUSE_SECONDS
    ):
        return

    # Do not create normal narration while AURA itself
    # is currently speaking.
    if aura_is_speaking:
        return

    safety = calculate_safety(
        distance,
        position,
        movement
    )

    # Safety events are handled separately.
    if safety in (
        "CAUTION",
        "DANGER"
    ):
        return

    current_time = time.time()

    object_name = object_name.replace(
        "_",
        " "
    )

    voice_key = (
        object_name,
        position
    )

    previous_time = last_object_voice.get(
        voice_key,
        0
    )

    if (
        current_time - previous_time
        < OBJECT_VOICE_COOLDOWN
    ):
        return

    location = position_phrase(
        position
    )

    message = (
        f"{object_name} "
        f"{location}."
    )

    print(
        f"[AURA VOICE] {message}"
    )

    speak(message)

    last_object_voice[
        voice_key
    ] = current_time


# ============================================================
# SAFETY EVENT
# ============================================================

def handle_safety_event(
    object_name,
    tracker_id,
    distance,
    position,
    movement,
    safety
):

    if safety not in (
        "CAUTION",
        "DANGER"
    ):

        return

    if distance is None:

        return

    if distance <= 0:

        return

    current_time = time.time()

    voice_key = (
        tracker_id,
        safety
    )

    previous_time = (
        last_safety_voice.get(
            voice_key,
            0
        )
    )

    if (
        current_time - previous_time
        < SAFETY_VOICE_COOLDOWN
    ):

        return

    object_name = (
        object_name
        .replace("_", " ")
    )

    if safety == "CAUTION":

        if movement != "APPROACHING":

            return

        message = (
            f"Warning. {object_name} "
            f"approaching from the "
            f"{position.lower()}."
        )

    else:

        message = (
            f"Danger. {object_name} "
            f"very close at "
            f"{distance:.1f} metres."
        )

    print()
    print("=" * 60)
    print("AURA SAFETY EVENT")
    print(
        f"Object:   {object_name}"
    )
    print(
        f"Track ID: {tracker_id}"
    )
    print(
        f"Distance: {distance:.2f}m"
    )
    print(
        f"Position: {position}"
    )
    print(
        f"Movement: {movement}"
    )
    print(
        f"Safety:   {safety}"
    )
    print(
        f"Voice:    {message}"
    )
    print("=" * 60)
    print()

    speak(message)

    last_safety_voice[
        voice_key
    ] = current_time

    create_event(
        object_name=object_name,
        tracker_id=tracker_id,
        distance=distance,
        position=position,
        movement=movement,
        safety=safety,
        message=message
    )


# ============================================================
# CREATE EVENT
# ============================================================

def create_event(
    object_name,
    tracker_id,
    distance,
    position,
    movement,
    safety,
    message
):

    event = {

        "timestamp":
            time.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),

        "object":
            object_name,

        "track_id":
            int(tracker_id),

        "distance":
            round(
                float(distance),
                2
            ),

        "position":
            position,

        "movement":
            movement,

        "safety":
            safety,

        "message":
            message
    }

    event_history.append(
        event
    )

    try:

        with open(
            EVENT_LOG_FILE,
            "w"
        ) as f:

            json.dump(
                list(event_history),
                f,
                indent=4
            )

    except Exception as e:

        print(
            f"[EVENT LOG ERROR] {e}"
        )


# ============================================================
# WRITE CURRENT STATE
# ============================================================

def write_state(
    objects,
    engine_status="ONLINE"
):

    overall_safety = "SAFE"

    for obj in objects:

        safety = obj.get(
            "safety",
            "UNKNOWN"
        )

        if safety == "DANGER":

            overall_safety = "DANGER"

            break

        elif (
            safety == "CAUTION"
            and overall_safety != "DANGER"
        ):

            overall_safety = "CAUTION"

        elif (
            safety == "UNKNOWN"
            and overall_safety == "SAFE"
        ):

            overall_safety = "UNKNOWN"

    state = {

        "engine":
            engine_status,

        "timestamp":
            time.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),

        "overall_safety":
            overall_safety,

        "object_count":
            len(objects),

        "objects":
            objects
    }

    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        temp_file = f"{STATE_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"

        with open(
            temp_file,
            "w"
        ) as f:

            json.dump(
                state,
                f,
                indent=4
            )

        os.replace(
            temp_file,
            STATE_FILE
        )

    except Exception as e:

        print(
            f"[STATE ERROR] {e}"
        )


# ============================================================
# VOICE COMMAND DETECTION
# ============================================================

def detect_command(text):

    if not text:

        return "UNKNOWN"

    text = text.lower().strip()

    # Normalize common speech-recognition variations.
    text = text.replace(
        "what's",
        "whats"
    )

    text = text.replace(
        "aura,",
        ""
    )

    text = text.replace(
        "aura",
        ""
    )

    text = text.strip()

    # --------------------------------------------------------
    # STOP HAS PRIORITY
    # --------------------------------------------------------

    if any(
        phrase in text
        for phrase in [
            "stop",
            "shutdown",
            "shut down",
            "cancel"
        ]
    ):

        return "STOP"

    # --------------------------------------------------------
    # LEFT
    # --------------------------------------------------------

    if (
        "left" in text
        or "to my left" in text
        or "on my left" in text
        or "your left" in text
    ):

        return "LEFT"

    # --------------------------------------------------------
    # RIGHT
    # --------------------------------------------------------

    if (
        "right" in text
        or "to my right" in text
        or "on my right" in text
        or "your right" in text
    ):

        return "RIGHT"

    # --------------------------------------------------------
    # AHEAD
    # --------------------------------------------------------

    if (
        "ahead" in text
        or "in front" in text
        or "front of me" in text
        or "infront" in text
    ):

        return "AHEAD"

    # --------------------------------------------------------
    # CENTER
    # --------------------------------------------------------

    if (
        "center" in text
        or "centre" in text
        or "middle" in text
    ):

        return "CENTER"

    # --------------------------------------------------------
    # AROUND
    # --------------------------------------------------------

    if (
        "around" in text
        or "surrounding" in text
        or "surroundings" in text
        or "near me" in text
        or "around me" in text
    ):

        return "AROUND"

    return "UNKNOWN"


# ============================================================
# GET LATEST OBJECTS
# ============================================================

def get_latest_objects():

    with voice_command_lock:

        return [
            dict(obj)
            for obj in latest_objects
        ]


# ============================================================
# HANDLE VOICE COMMAND
# ============================================================

def handle_voice_command(command):

    objects = get_latest_objects()

    if command == "AROUND":

        response = describe_scene(
            objects
        )

    elif command == "AHEAD":

        response = describe_ahead(
            objects
        )

    elif command == "LEFT":

        response = describe_left(
            objects
        )

    elif command == "RIGHT":

        response = describe_right(
            objects
        )

    elif command == "CENTER":

        center_objects = [
            obj
            for obj in objects
            if obj.get("position") == "CENTER"
        ]

        response = describe_ahead(
            center_objects
        )

    else:

        return

    if not response:

        response = (
            "I don't detect anything "
            "in that area."
        )

    print(
        f"[AURA VOICE] {response}"
    )

    speak(response)


# ============================================================
# VOICE COMMAND LOOP
# ============================================================

def voice_command_loop(stop_event):

    global command_active
    global last_command_time
    global stop_requested

    recognizer = sr.Recognizer()

    # --------------------------------------------------------
    # MICROPHONE SETTINGS
    # --------------------------------------------------------

    recognizer.energy_threshold = 300

    recognizer.dynamic_energy_threshold = True

    recognizer.dynamic_energy_adjustment_damping = 0.15

    recognizer.dynamic_energy_ratio = 1.5

    # Allows natural pauses between words.
    recognizer.pause_threshold = 1.4

    recognizer.phrase_threshold = 0.3

    recognizer.non_speaking_duration = 0.6

    try:

        microphone = sr.Microphone()

    except Exception as e:

        print(
            f"[AURA VOICE] Microphone error: {e}"
        )

        return

    print(
        "[AURA VOICE] "
        "Voice command system ready."
    )

    print(
        "[AURA VOICE] "
        "Calibrating microphone..."
    )

    try:

        with microphone as source:

            recognizer.adjust_for_ambient_noise(
                source,
                duration=1
            )

        print(
            "[AURA VOICE] "
            "Microphone ready."
        )

        print(
            "[AURA VOICE] "
            "Listening for commands..."
        )

    except Exception as e:

        print(
            "[AURA VOICE] "
            f"Microphone calibration failed: {e}"
        )

        return

    # --------------------------------------------------------
    # MAIN LISTENING LOOP
    # --------------------------------------------------------

    while (
        not stop_event.is_set()
        and not stop_requested
    ):

        try:

            # ------------------------------------------------
            # IMPORTANT:
            # Do not listen while AURA is speaking.
            # ------------------------------------------------

            if aura_is_speaking:

                time.sleep(0.15)

                continue

            if command_active:

                time.sleep(0.15)

                continue

            with microphone as source:

                # Check again immediately before opening
                # the microphone listening window.
                if aura_is_speaking:

                    continue

                audio = recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=6
                )

            # ------------------------------------------------
            # AURA may have started speaking while the audio
            # was being captured. Ignore that capture.
            # ------------------------------------------------

            if aura_is_speaking:

                continue

            try:

                text = recognizer.recognize_google(
                    audio
                )

            except sr.UnknownValueError:

                continue

            except sr.RequestError as e:

                print(
                    "[AURA VOICE] "
                    f"Speech service error: {e}"
                )

                time.sleep(1)

                continue

            text = (
                text
                .strip()
                .lower()
            )

            if not text:

                continue

            print(
                f"[AURA VOICE] Heard: {text}"
            )

            command = detect_command(
                text
            )

            # ------------------------------------------------
            # PARTIAL COMMAND RECOVERY
            # ------------------------------------------------

            if command == "UNKNOWN":

                partial_triggers = [

                    "what",

                    "whats",

                    "what is",

                    "show me",

                    "tell me",

                    "where",

                    "look",

                    "on my",

                    "to my",

                    "in front",

                    "around"
                ]

                is_partial = any(
                    trigger in text
                    for trigger in partial_triggers
                )

                if is_partial:

                    print(
                        "[AURA VOICE] "
                        "Partial command detected. "
                        "Listening for continuation..."
                    )

                    try:

                        # Do not listen if AURA is speaking.
                        if aura_is_speaking:

                            continue

                        with microphone as source:

                            continuation_audio = (
                                recognizer.listen(
                                    source,
                                    timeout=3,
                                    phrase_time_limit=4
                                )
                            )

                        if aura_is_speaking:

                            continue

                        continuation = (
                            recognizer
                            .recognize_google(
                                continuation_audio
                            )
                            .strip()
                            .lower()
                        )

                        if continuation:

                            print(
                                "[AURA VOICE] "
                                f"Continuation: "
                                f"{continuation}"
                            )

                            combined_text = (
                                text
                                + " "
                                + continuation
                            )

                            print(
                                "[AURA VOICE] "
                                f"Combined: "
                                f"{combined_text}"
                            )

                            command = detect_command(
                                combined_text
                            )

                    except sr.WaitTimeoutError:

                        pass

                    except sr.UnknownValueError:

                        pass

                    except sr.RequestError as e:

                        print(
                            "[AURA VOICE] "
                            f"Continuation error: {e}"
                        )

            print(
                f"[AURA VOICE] "
                f"COMMAND: {command}"
            )

            # ------------------------------------------------
            # STOP
            # ------------------------------------------------

            if command == "STOP":

                print(
                    "[AURA VOICE] "
                    "AURA KILL SWITCH ACTIVATED"
                )

                stop_requested = True

                stop_event.set()

                break

            # ------------------------------------------------
            # NORMAL COMMAND
            # ------------------------------------------------

            if command != "UNKNOWN":

                command_active = True

                last_command_time = time.time()

                try:

                    handle_voice_command(
                        command
                    )

                except Exception as e:

                    print(
                        "[AURA VOICE] "
                        f"Command handling error: {e}"
                    )

                finally:

                    command_active = False

                    last_command_time = (
                        time.time()
                    )

            else:

                print(
                    "[AURA VOICE] "
                    "Command not recognized."
                )

        except sr.WaitTimeoutError:

            continue

        except KeyboardInterrupt:

            stop_event.set()

            break

        except Exception as e:

            print(
                "[AURA VOICE] "
                f"Listener error: {e}"
            )

            time.sleep(0.5)

    print(
        "[AURA VOICE] "
        "Voice command loop stopped."
    )


# ============================================================
# DEPTH PROCESS
# ============================================================

def depth_process(
    frame_queue,
    depth_queue,
    stop_event
):

    print()
    print(
        "[DEPTH PROCESS] Starting..."
    )

    print(
        "[DEPTH PROCESS] Loading: "
        f"{DEPTH_MODEL_NAME}"
    )

    try:

        depth_model = pipeline(
            "depth-estimation",
            model=DEPTH_MODEL_NAME,
            device="cpu"
        )

    except Exception as e:

        print(
            "[DEPTH PROCESS ERROR] "
            f"Could not load model: {e}"
        )

        return

    print(
        "[DEPTH PROCESS] "
        "Metric depth model loaded."
    )

    while not stop_event.is_set():

        try:

            jpeg_bytes = frame_queue.get(
                timeout=0.2
            )

        except queue.Empty:

            continue

        try:

            image = Image.open(
                io.BytesIO(
                    jpeg_bytes
                )
            ).convert("RGB")

        except Exception as e:

            print(
                "[DEPTH PROCESS ERROR] "
                f"Image decode failed: {e}"
            )

            continue

        try:

            result = depth_model(
                image
            )

        except Exception as e:

            print(
                "[DEPTH PROCESS ERROR] "
                f"Inference failed: {e}"
            )

            continue

        try:

            predicted_depth = (
                result[
                    "predicted_depth"
                ]
            )

            depth_array = (
                predicted_depth
                .squeeze()
                .detach()
                .cpu()
                .numpy()
            )

        except Exception as e:

            print(
                "[DEPTH PROCESS ERROR] "
                f"Could not extract depth: {e}"
            )

            continue

        depth_array = (
            depth_array
            .astype(np.float32)
        )

        depth_array = cv2.resize(
            depth_array,
            (960, 540),
            interpolation=cv2.INTER_LINEAR
        )

        depth_array[
            ~np.isfinite(
                depth_array
            )
        ] = 0.0

        valid_depth = depth_array[
            depth_array > 0
        ]

        if valid_depth.size == 0:

            continue

        min_depth = float(
            np.percentile(
                valid_depth,
                1
            )
        )

        max_depth = float(
            np.percentile(
                valid_depth,
                99
            )
        )

        print(
            "[DEPTH PROCESS] "
            f"Depth ready | "
            f"min={min_depth:.2f} "
            f"max={max_depth:.2f}"
        )

        try:

            while True:

                depth_queue.get_nowait()

        except queue.Empty:

            pass

        try:

            depth_queue.put_nowait(
                depth_array
            )

        except queue.Full:

            pass

    print(
        "[DEPTH PROCESS] Stopped."
    )


# ============================================================
# GET OBJECT DISTANCE
# ============================================================

def get_object_distance(
    depth_map,
    x1,
    y1,
    x2,
    y2
):

    if depth_map is None:

        return None

    if depth_map.size == 0:

        return None

    height, width = (
        depth_map.shape[:2]
    )

    x1 = max(
        0,
        min(
            int(x1),
            width - 1
        )
    )

    x2 = max(
        0,
        min(
            int(x2),
            width
        )
    )

    y1 = max(
        0,
        min(
            int(y1),
            height - 1
        )
    )

    y2 = max(
        0,
        min(
            int(y2),
            height
        )
    )

    if x2 <= x1:

        return None

    if y2 <= y1:

        return None

    box_width = x2 - x1

    box_height = y2 - y1

    cx1 = int(
        x1 + box_width * 0.20
    )

    cx2 = int(
        x2 - box_width * 0.20
    )

    cy1 = int(
        y1 + box_height * 0.20
    )

    cy2 = int(
        y2 - box_height * 0.20
    )

    if cx2 <= cx1:

        cx1 = x1
        cx2 = x2

    if cy2 <= cy1:

        cy1 = y1
        cy2 = y2

    crop = depth_map[
        cy1:cy2,
        cx1:cx2
    ]

    if crop.size == 0:

        return None

    valid = crop[
        np.isfinite(crop)
    ]

    valid = valid[
        valid > 0
    ]

    if valid.size == 0:

        return None

    distance = float(
        np.median(valid)
    )

    return distance


# ============================================================
# MAIN
# ============================================================

def main():

    global latest_objects
    global stop_requested

    print()
    print("=" * 70)
    print(
        "                 AURA VISION ENGINE"
    )
    print("=" * 70)
    print()

    print(
        "RF-DETR:        ENABLED"
    )

    print(
        "ByteTrack:      ENABLED"
    )

    print(
        "Metric Depth:   ENABLED"
    )

    print(
        "Voice:          ENABLED"
    )

    print(
        "Voice Commands: ENABLED"
    )

    print(
        "Safety Engine:  ENABLED"
    )

    print(
        "Dashboard API:  STATE FILE ENABLED"
    )

    print()

    print("=" * 70)
    print()

    # ========================================================
    # RF-DETR
    # ========================================================

    print(
        "[AURA] Loading RF-DETR Small..."
    )

    try:

        model = RFDETRSmall()

    except Exception as e:

        print(
            "[AURA ERROR] "
            f"RF-DETR failed: {e}"
        )

        write_state([], "ERROR")

        return

    print(
        "[AURA] RF-DETR loaded successfully."
    )

    # ========================================================
    # BYTE TRACK
    # ========================================================

    tracker = sv.ByteTrack()

    print(
        "[AURA] ByteTrack initialized."
    )

    # ========================================================
    # CAMERA
    # ========================================================

    cap = cv2.VideoCapture(0)

    cap.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        960
    )

    cap.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        540
    )

    if not cap.isOpened():

        print(
            "[AURA ERROR] "
            "Could not open camera."
        )

        write_state([], "ERROR")

        return

    print(
        "[AURA] Camera started."
    )

    # ========================================================
    # MULTIPROCESSING
    # ========================================================

    frame_queue = mp.Queue(
        maxsize=1
    )

    depth_queue = mp.Queue(
        maxsize=1
    )

    stop_event = mp.Event()

    depth_worker = mp.Process(
        target=depth_process,
        args=(
            frame_queue,
            depth_queue,
            stop_event
        )
    )

    depth_worker.start()

    print(
        "[AURA] Depth process started."
    )

    # ========================================================
    # VOICE THREAD
    # ========================================================

    voice_thread = threading.Thread(
        target=voice_command_loop,
        args=(stop_event,),
        daemon=True
    )

    voice_thread.start()

    print(
        "[AURA] Voice command thread started."
    )

    print()
    print("=" * 60)
    print(
        "              AURA VOICE COMMANDS"
    )
    print("=" * 60)
    print()
    print(
        "  What's around me?"
    )
    print(
        "  What's ahead?"
    )
    print(
        "  What's on my left?"
    )
    print(
        "  What's on my right?"
    )
    print(
        "  What's in the center?"
    )
    print(
        "  AURA, what's on my left?"
    )
    print(
        "  STOP"
    )
    print()
    print("=" * 60)
    print()

    # ========================================================
    # DEPTH STATE
    # ========================================================

    latest_depth = None

    last_depth_send = 0

    # ========================================================
    # FPS
    # ========================================================

    fps_counter = 0

    fps_start = time.time()

    fps = 0.0

    # ========================================================
    # MAIN LOOP
    # ========================================================

    try:

        while True:

            if stop_requested:

                break

            # ------------------------------------------------
            # CAMERA
            # ------------------------------------------------

            ret, frame = cap.read()

            if not ret:

                print(
                    "[AURA ERROR] "
                    "Camera frame failed."
                )

                break

            frame_height, frame_width = (
                frame.shape[:2]
            )

            current_time = time.time()

            # =================================================
            # DEPTH FRAME
            # =================================================

            if (
                current_time
                - last_depth_send
                >= DEPTH_INTERVAL
            ):

                try:

                    success, encoded = (
                        cv2.imencode(
                            ".jpg",
                            frame,
                            [
                                cv2.IMWRITE_JPEG_QUALITY,
                                80
                            ]
                        )
                    )

                    if success:

                        try:

                            while True:

                                frame_queue.get_nowait()

                        except queue.Empty:

                            pass

                        try:

                            frame_queue.put_nowait(
                                encoded.tobytes()
                            )

                            last_depth_send = (
                                current_time
                            )

                        except queue.Full:

                            pass

                except Exception as e:

                    print(
                        "[DEPTH SEND ERROR] "
                        f"{e}"
                    )

            # =================================================
            # GET DEPTH
            # =================================================

            try:

                while True:

                    latest_depth = (
                        depth_queue.get_nowait()
                    )

            except queue.Empty:

                pass

            # =================================================
            # RF-DETR
            # =================================================

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            try:

                detections = model.predict(
                    rgb_frame,
                    threshold=CONFIDENCE
                )

            except Exception as e:

                print(
                    "[RF-DETR ERROR] "
                    f"{e}"
                )

                continue

            # =================================================
            # TRACKING
            # =================================================

            try:

                detections = (
                    tracker.update_with_detections(
                        detections
                    )
                )

            except Exception as e:

                print(
                    "[TRACKING ERROR] "
                    f"{e}"
                )

                continue

            # =================================================
            # CURRENT OBJECTS
            # =================================================

            current_objects = []

            # =================================================
            # PROCESS DETECTIONS
            # =================================================

            for i in range(
                len(detections.xyxy)
            ):

                x1, y1, x2, y2 = map(
                    int,
                    detections.xyxy[i]
                )

                confidence = float(
                    detections.confidence[i]
                )

                class_id = int(
                    detections.class_id[i]
                )

                if (
                    class_id < 0
                    or class_id
                    >= len(COCO_CLASSES)
                ):

                    continue

                object_name = (
                    COCO_CLASSES[
                        class_id
                    ]
                )

                tracker_id = (
                    detections.tracker_id[i]
                )

                if tracker_id is None:

                    continue

                tracker_id = int(
                    tracker_id
                )

                # =================================================
                # CENTER
                # =================================================

                x_center = (
                    x1 + x2
                ) / 2

                y_center = (
                    y1 + y2
                ) / 2

                position = (
                    calculate_position(
                        x_center,
                        frame_width
                    )
                )

                # =================================================
                # DISTANCE
                # =================================================

                distance = (
                    get_object_distance(
                        latest_depth,
                        x1,
                        y1,
                        x2,
                        y2
                    )
                )

                # =================================================
                # MOVEMENT
                # =================================================

                if (
                    distance is not None
                    and distance > 0
                ):

                    depth_history[
                        tracker_id
                    ].append(
                        distance
                    )

                    movement = (
                        calculate_movement(
                            depth_history[
                                tracker_id
                            ]
                        )
                    )

                else:

                    movement = "UNKNOWN"

                # =================================================
                # SAFETY
                # =================================================

                safety = (
                    calculate_safety(
                        distance,
                        position,
                        movement
                    )
                )

                # =================================================
                # VOICE
                # =================================================

                announce_object(
                    object_name,
                    tracker_id,
                    distance,
                    position,
                    movement
                )

                handle_safety_event(
                    object_name,
                    tracker_id,
                    distance,
                    position,
                    movement,
                    safety
                )

                # =================================================
                # DASHBOARD OBJECT
                # =================================================

                current_objects.append({

                    "object":
                        object_name,

                    "track_id":
                        tracker_id,

                    "confidence":
                        round(
                            confidence,
                            2
                        ),

                    "distance":
                        (
                            round(
                                distance,
                                2
                            )
                            if distance is not None
                            else None
                        ),

                    "position":
                        position,

                    "movement":
                        movement,

                    "safety":
                        safety
                })

                # =================================================
                # BOX COLOR
                # =================================================

                if safety == "DANGER":

                    box_color = (
                        0,
                        0,
                        255
                    )

                elif safety == "CAUTION":

                    box_color = (
                        0,
                        165,
                        255
                    )

                elif safety == "UNKNOWN":

                    box_color = (
                        180,
                        180,
                        180
                    )

                else:

                    box_color = (
                        0,
                        255,
                        0
                    )

                # =================================================
                # DRAW BOX
                # =================================================

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    box_color,
                    2
                )

                if (
                    distance is not None
                    and distance > 0
                ):

                    label = (
                        f"{object_name} "
                        f"ID:{tracker_id} "
                        f"{distance:.2f}m "
                        f"{position} "
                        f"{movement}"
                    )

                else:

                    label = (
                        f"{object_name} "
                        f"ID:{tracker_id} "
                        f"{position} "
                        f"DEPTH..."
                    )

                cv2.putText(
                    frame,
                    label,
                    (
                        x1,
                        max(
                            y1 - 10,
                            20
                        )
                    ),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    box_color,
                    2
                )

            # =====================================================
            # UPDATE VOICE STATE
            # =====================================================

            with voice_command_lock:

                latest_objects = [
                    dict(obj)
                    for obj in current_objects
                ]

            # =====================================================
            # DASHBOARD STATE
            # =====================================================

            write_state(
                current_objects,
                "ONLINE"
            )

            # =====================================================
            # FPS
            # =====================================================

            fps_counter += 1

            elapsed = (
                time.time()
                - fps_start
            )

            if elapsed >= 1:

                fps = (
                    fps_counter
                    / elapsed
                )

                fps_counter = 0

                fps_start = (
                    time.time()
                )

            # =====================================================
            # DISPLAY
            # =====================================================

            cv2.putText(
                frame,
                f"AURA | FPS: {fps:.1f}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"Objects: {len(current_objects)}",
                (20, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                "AURA - AI Vision",
                frame
            )

            # =====================================================
            # EXIT
            # =====================================================

            key = (
                cv2.waitKey(1)
                & 0xFF
            )

            if key == ord("q"):

                break

    except KeyboardInterrupt:

        print()

        print(
            "[AURA] Keyboard interrupt."
        )

    finally:

        print()
        print(
            "[AURA] Stopping..."
        )

        # =====================================================
        # STOP EVERYTHING
        # =====================================================

        stop_event.set()

        stop_requested = True

        # =====================================================
        # DEPTH PROCESS
        # =====================================================

        depth_worker.join(
            timeout=3
        )

        if depth_worker.is_alive():

            depth_worker.terminate()

            depth_worker.join()

        # =====================================================
        # QUEUES
        # =====================================================

        try:

            frame_queue.cancel_join_thread()

            depth_queue.cancel_join_thread()

        except Exception:

            pass

        try:

            frame_queue.close()

            depth_queue.close()

        except Exception:

            pass

        # =====================================================
        # VOICE THREAD
        # =====================================================

        if voice_thread.is_alive():

            voice_thread.join(
                timeout=2
            )

        # =====================================================
        # CAMERA
        # =====================================================

        cap.release()

        cv2.destroyAllWindows()

        # =====================================================
        # OFFLINE STATE
        # =====================================================

        write_state(
            [],
            "OFFLINE"
        )

        print(
            "[AURA] Vision engine stopped."
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    mp.set_start_method(
        "spawn",
        force=True
    )

    main()