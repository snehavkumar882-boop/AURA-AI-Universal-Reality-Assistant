import numpy as np
import pytest

from core.position import PositionAnalyzer
from core.depth import MetricDepthEstimator
from core.movement import MovementAnalyzer
from core.risk_engine import RiskEngine
from core.event_engine import CoreEventEngine


# ============================================================
# 1. POSITION CLASSIFICATION TESTS
# ============================================================

def test_position_left_center_right():
    pos = PositionAnalyzer(left_ratio=0.35, right_ratio=0.65)
    frame_width = 1000

    # Left: center_x = 200 (< 350)
    assert pos.get_position((100, 100, 300, 300), frame_width) == "LEFT"

    # Center: center_x = 500 (350 <= x <= 650)
    assert pos.get_position((400, 100, 600, 300), frame_width) == "CENTER"

    # Right: center_x = 800 (> 650)
    assert pos.get_position((700, 100, 900, 300), frame_width) == "RIGHT"


def test_position_phrases():
    pos = PositionAnalyzer()
    assert pos.position_phrase("LEFT") == "to your left"
    assert pos.position_phrase("RIGHT") == "to your right"
    assert pos.position_phrase("CENTER") == "in front of you"


# ============================================================
# 2. METRIC DEPTH & INVALID DEPTH HANDLING TESTS
# ============================================================

def test_depth_calculation_valid_region():
    estimator = MetricDepthEstimator(lazy_load=True)
    depth_map = np.ones((100, 100), dtype=float) * 2.50

    # Bounding box [20, 20, 80, 80]
    dist = estimator.get_object_distance(depth_map, (20, 20, 80, 80))
    assert dist == 2.50


def test_depth_invalid_nan_inf_negative():
    estimator = MetricDepthEstimator(lazy_load=True)

    # NaN / Inf depth map
    nan_map = np.full((100, 100), np.nan)
    assert estimator.get_object_distance(nan_map, (20, 20, 80, 80)) is None

    # Negative / Zero depth map
    neg_map = np.full((100, 100), -1.0)
    assert estimator.get_object_distance(neg_map, (20, 20, 80, 80)) is None

    # Out of range (< 0.20m or > 15.0m)
    too_close = np.full((100, 100), 0.10)
    assert estimator.get_object_distance(too_close, (20, 20, 80, 80)) is None

    too_far = np.full((100, 100), 25.0)
    assert estimator.get_object_distance(too_far, (20, 20, 80, 80)) is None


def test_depth_temporal_median_smoothing():
    estimator = MetricDepthEstimator(history_size=5, lazy_load=True)
    depth_map1 = np.full((100, 100), 2.0)
    depth_map2 = np.full((100, 100), 2.1)
    depth_map3 = np.full((100, 100), 2.2)

    bbox = (10, 10, 90, 90)
    estimator.get_object_depth(track_id=1, bbox=bbox, depth_map=depth_map1)
    estimator.get_object_depth(track_id=1, bbox=bbox, depth_map=depth_map2)
    res = estimator.get_object_depth(track_id=1, bbox=bbox, depth_map=depth_map3)

    assert res["is_valid"] is True
    assert res["raw_depth"] == 2.20
    assert res["stable_depth"] == 2.10


# ============================================================
# 3. MOVEMENT ANALYSIS TESTS
# ============================================================

def test_movement_approaching_trend():
    analyzer = MovementAnalyzer(history_size=6, movement_threshold=0.08, confirmations=2)
    track_id = 10

    # Old distances: 2.0m, 1.9m, 1.8m
    # Recent distances: 1.5m, 1.4m, 1.3m (decreasing distance = approaching)
    analyzer.update(track_id, 2.0)
    analyzer.update(track_id, 1.9)
    analyzer.update(track_id, 1.8)
    analyzer.update(track_id, 1.5)
    analyzer.update(track_id, 1.4)
    status = analyzer.update(track_id, 1.3)

    assert status == "APPROACHING"


def test_movement_moving_away_trend():
    analyzer = MovementAnalyzer(history_size=6, movement_threshold=0.08, confirmations=2)
    track_id = 11

    # Old distances: 1.0m, 1.1m, 1.2m
    # Recent distances: 1.6m, 1.7m, 1.8m (increasing distance = moving away)
    analyzer.update(track_id, 1.0)
    analyzer.update(track_id, 1.1)
    analyzer.update(track_id, 1.2)
    analyzer.update(track_id, 1.6)
    analyzer.update(track_id, 1.7)
    status = analyzer.update(track_id, 1.8)

    assert status == "MOVING AWAY"


def test_movement_stable_trend():
    analyzer = MovementAnalyzer(history_size=6, movement_threshold=0.08, confirmations=2)
    track_id = 12

    # Readings all hover around 1.50m
    for _ in range(6):
        status = analyzer.update(track_id, 1.50)

    assert status == "STABLE"


# ============================================================
# 4. DETERMINISTIC RISK CLASSIFICATION TESTS
# ============================================================

def test_deterministic_risk_levels():
    risk_engine = RiskEngine()

    # DANGER 1: Approaching <= 0.90m
    assert risk_engine.classify_deterministic(
        distance=0.85, position="LEFT", movement="APPROACHING"
    ) == "DANGER"

    # DANGER 2: Center position <= 0.70m even if STABLE
    assert risk_engine.classify_deterministic(
        distance=0.65, position="CENTER", movement="STABLE"
    ) == "DANGER"

    # CAUTION: Approaching <= 1.80m
    assert risk_engine.classify_deterministic(
        distance=1.40, position="RIGHT", movement="APPROACHING"
    ) == "CAUTION"

    # LOW: Safe distance (> 1.80m)
    assert risk_engine.classify_deterministic(
        distance=2.50, position="CENTER", movement="APPROACHING"
    ) == "LOW"

    # LOW: Moving away even if within caution distance
    assert risk_engine.classify_deterministic(
        distance=1.40, position="LEFT", movement="MOVING AWAY"
    ) == "LOW"

    # UNKNOWN: Missing or invalid distance
    assert risk_engine.classify_deterministic(
        distance=None, position="CENTER", movement="APPROACHING"
    ) == "UNKNOWN"

    assert risk_engine.classify_deterministic(
        distance=-0.5, position="CENTER", movement="APPROACHING"
    ) == "UNKNOWN"


# ============================================================
# 5. SAFETY EVENT ENGINE & DEDUPLICATION TESTS
# ============================================================

def test_event_engine_deduplication_and_reset():
    engine = CoreEventEngine(cooldown=2.0, reset_confirmations=3, log_file=None)
    track_id = 99
    obj_class = "person"

    # 1. First approaching threat -> triggers event
    evt1 = engine.process(
        track_id=track_id,
        class_name=obj_class,
        direction="CENTER",
        movement="APPROACHING",
        risk_level="DANGER",
        distance=0.80
    )
    assert evt1 is not None
    assert evt1["risk"] == "DANGER"
    assert "Person" in evt1["message"]

    # 2. Immediate subsequent frame -> deduplicated (returns None)
    evt2 = engine.process(
        track_id=track_id,
        class_name=obj_class,
        direction="CENTER",
        movement="APPROACHING",
        risk_level="DANGER",
        distance=0.75
    )
    assert evt2 is None

    # 3. Person moves away (3 confirmations needed to reset)
    engine.process(track_id, obj_class, "CENTER", "MOVING AWAY", "LOW")
    engine.process(track_id, obj_class, "CENTER", "MOVING AWAY", "LOW")
    engine.process(track_id, obj_class, "CENTER", "MOVING AWAY", "LOW")

    # 4. Threat approaches again -> triggers new alert!
    evt3 = engine.process(
        track_id=track_id,
        class_name=obj_class,
        direction="CENTER",
        movement="APPROACHING",
        risk_level="DANGER",
        distance=0.80
    )
    assert evt3 is not None
