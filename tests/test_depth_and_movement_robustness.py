import warnings
import numpy as np
import pytest

from core.movement import MovementAnalyzer
from aura_vision_engine import calculate_movement
from environment_engine import clean_object_name, with_article, describe_object
from core.tracker import ByteTrackManager


def test_movement_analyzer_handles_empty_and_invalid_slices_without_warning():
    analyzer = MovementAnalyzer()

    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)

        # 1. Update with invalid/empty values
        res1 = analyzer.update(track_id=1, distance=None)
        assert res1 == "UNKNOWN"

        res2 = analyzer.update(track_id=1, distance=-0.5)
        assert res2 == "UNKNOWN"

        # 2. Update with NaNs or non-finite numbers directly inserted
        analyzer.depth_histories[2].extend([np.nan, np.inf, None, 2.5])
        res3 = analyzer.update(track_id=2, distance=2.4)
        # Should not throw RuntimeWarning: Mean of empty slice
        assert res3 in ("STABLE", "APPROACHING", "MOVING AWAY", "UNKNOWN")


def test_aura_vision_engine_calculate_movement_robustness():
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)

        # Empty history
        assert calculate_movement([]) == "UNKNOWN"
        # 1 or 2 items
        assert calculate_movement([1.5]) == "UNKNOWN"
        assert calculate_movement([1.5, 1.4]) == "UNKNOWN"
        # Non-finite items
        assert calculate_movement([np.nan, None, np.inf]) == "UNKNOWN"
        # Valid approaching trend
        assert calculate_movement([3.0, 2.9, 2.0, 1.8]) == "APPROACHING"


def test_environment_engine_grammar_and_obstacle_fallback():
    # Verify clean_object_name sanitizes raw detector indices
    assert clean_object_name("object_85") == "obstacle"
    assert clean_object_name("class_12") == "obstacle"
    assert clean_object_name("dining_table") == "dining table"
    assert clean_object_name("") == "obstacle"

    # Verify with_article handles vowels and consonants correctly
    assert with_article("obstacle") == "an obstacle"
    assert with_article("apple") == "an apple"
    assert with_article("orange") == "an orange"
    assert with_article("chair") == "a chair"
    assert with_article("person") == "a person"

    # Verify describe_object never produces "a object 85"
    obj = {
        "class_name": "object_85",
        "distance": 1.2,
        "position": "CENTER",
        "risk": "SAFE"
    }
    desc = describe_object(obj)
    assert "a object 85" not in desc
    assert "an obstacle" in desc


def test_tracker_empty_detections_ages_out():
    tracker = ByteTrackManager()
    # Pass empty detections list
    result = tracker.update([])
    assert result == []
