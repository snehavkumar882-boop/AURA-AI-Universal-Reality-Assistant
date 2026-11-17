"""
AURA Core Intelligence Package.
Contains real-time perception, tracking, depth estimation,
spatial awareness, movement dynamics, and safety event engines.
"""

from .config import (
    DETECTION_CONFIDENCE,
    DEPTH_MODEL_NAME,
    DANGER_DISTANCE,
    CAUTION_DISTANCE,
    STATE_FILE,
    EVENT_LOG_FILE
)
from .detector import RFDETRDetector, ObjectDetector
from .tracker import ByteTrackManager, ObjectTracker
from .depth import MetricDepthEstimator, DepthEstimator
from .position import PositionAnalyzer
from .movement import MovementAnalyzer
from .risk_engine import RiskEngine
from .event_engine import CoreEventEngine
from .pipeline import AuraPipeline

__all__ = [
    "RFDETRDetector",
    "ObjectDetector",
    "ByteTrackManager",
    "ObjectTracker",
    "MetricDepthEstimator",
    "DepthEstimator",
    "PositionAnalyzer",
    "MovementAnalyzer",
    "RiskEngine",
    "CoreEventEngine",
    "AuraPipeline"
]
