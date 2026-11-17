import os

# ============================================================
# AURA SYSTEM CONFIGURATION
# ============================================================

# Base paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
STATE_FILE = os.path.join(LOGS_DIR, "aura_state.json")
EVENT_LOG_FILE = os.path.join(LOGS_DIR, "aura_events.json")
DATABASE_PATH = os.path.join(BASE_DIR, "database", "aura.db")

os.makedirs(LOGS_DIR, exist_ok=True)

# Detection & Tracking
DETECTION_CONFIDENCE = 0.55
WEBCAM_INDEX = 0
FRAME_WIDTH = 960
FRAME_HEIGHT = 540

# Metric Depth Thresholds (in meters)
DEPTH_MODEL_NAME = "depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf"
DEPTH_INTERVAL_SECONDS = 0.8
MIN_VALID_DISTANCE = 0.20
MAX_VALID_DISTANCE = 15.0
DANGER_DISTANCE = 0.90
CAUTION_DISTANCE = 1.80

# Spatial Positions
CENTER_LEFT_RATIO = 0.35
CENTER_RIGHT_RATIO = 0.65

# Movement Analysis
MOVEMENT_THRESHOLD = 0.08  # Depth delta threshold in meters
MOVEMENT_HISTORY_SIZE = 9
MOVEMENT_CONFIRMATIONS = 2

# Voice Announcements & Cooldowns
OBJECT_VOICE_COOLDOWN = 10.0
SAFETY_VOICE_COOLDOWN = 5.0
COMMAND_PAUSE_SECONDS = 5.0
DEFAULT_VOICE_ENABLED = True
