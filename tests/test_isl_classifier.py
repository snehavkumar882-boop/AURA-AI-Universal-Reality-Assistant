"""
SIMULATED automated fixture tests for Indian Sign Language (ISL) Classifier and Sentence Builder.

HONEST METHODOLOGY DISCLOSURE:
These tests use synthetic mathematical landmark fixtures to verify that geometric decision
boundaries and the sentence builder operate correctly in software.
They DO NOT prove real-world accuracy on biological human hands under varied lighting and camera conditions.
Real-world verification is marked as REAL-HARDWARE: NOT VERIFIED until human-tested with a webcam.
"""

import numpy as np
import pytest
from sign_language.isl_classifier import ISLClassifier
from sign_language.engine import SignLanguageEngine
from sign_language.sentence_builder import SentenceBuilder


def create_fixture(thumb=False, index=False, middle=False, ring=False, pinky=False):
    """
    Synthesize 21 hand landmarks in pixel coordinates (e.g. 640x480 frame).
    Wrist is at (320, 400).
    Fingers point upward (y decreases as fingers extend).
    """
    pts = np.zeros((21, 2), dtype=float)
    # Wrist
    pts[0] = [320.0, 400.0]

    # Thumb: 1, 2, 3, 4
    if thumb:
        pts[1] = [280.0, 360.0]
        pts[2] = [250.0, 320.0]
        pts[3] = [230.0, 280.0]
        pts[4] = [210.0, 240.0]  # Extended upward & left
    else:
        pts[1] = [290.0, 370.0]
        pts[2] = [300.0, 350.0]
        pts[3] = [310.0, 340.0]
        pts[4] = [315.0, 335.0]  # Folded in

    # Index: 5, 6, 7, 8
    pts[5] = [290.0, 280.0]
    if index:
        pts[6] = [285.0, 230.0]
        pts[7] = [280.0, 180.0]
        pts[8] = [275.0, 130.0]  # Extended upward
    else:
        pts[6] = [290.0, 310.0]
        pts[7] = [292.0, 330.0]
        pts[8] = [295.0, 340.0]  # Folded

    # Middle: 9, 10, 11, 12
    pts[9] = [320.0, 275.0]
    if middle:
        pts[10] = [320.0, 220.0]
        pts[11] = [320.0, 170.0]
        pts[12] = [320.0, 120.0]  # Extended upward
    else:
        pts[10] = [320.0, 310.0]
        pts[11] = [320.0, 330.0]
        pts[12] = [320.0, 340.0]  # Folded

    # Ring: 13, 14, 15, 16
    pts[13] = [350.0, 280.0]
    if ring:
        pts[14] = [355.0, 230.0]
        pts[15] = [360.0, 180.0]
        pts[16] = [365.0, 130.0]  # Extended upward
    else:
        pts[14] = [350.0, 310.0]
        pts[15] = [348.0, 330.0]
        pts[16] = [345.0, 340.0]  # Folded

    # Pinky: 17, 18, 19, 20
    pts[17] = [375.0, 290.0]
    if pinky:
        pts[18] = [385.0, 250.0]
        pts[19] = [395.0, 200.0]
        pts[20] = [405.0, 150.0]  # Extended upward
    else:
        pts[18] = [375.0, 320.0]
        pts[19] = [372.0, 335.0]
        pts[20] = [370.0, 345.0]  # Folded

    return pts


def test_classifier_all_supported_fixtures():
    classifier = ISLClassifier(smoothing_window=1)

    # 1. HELLO: All 5 fingers extended
    hello_pts = create_fixture(thumb=True, index=True, middle=True, ring=True, pinky=True)
    res = classifier.classify(hello_pts)
    assert res["sign"] == "HELLO"
    assert res["is_known"] is True

    # 2. FIST: All 5 fingers folded
    fist_pts = create_fixture(thumb=False, index=False, middle=False, ring=False, pinky=False)
    res = classifier.classify(fist_pts)
    assert res["sign"] == "FIST"
    assert res["is_known"] is True

    # 3. YES: Only thumb extended
    yes_pts = create_fixture(thumb=True, index=False, middle=False, ring=False, pinky=False)
    res = classifier.classify(yes_pts)
    assert res["sign"] == "YES"
    assert res["is_known"] is True

    # 4. POINTING: Only index extended
    pointing_pts = create_fixture(thumb=False, index=True, middle=False, ring=False, pinky=False)
    res = classifier.classify(pointing_pts)
    assert res["sign"] == "POINTING"
    assert res["is_known"] is True

    # 5. V / PEACE: Index and middle extended
    v_pts = create_fixture(thumb=False, index=True, middle=True, ring=False, pinky=False)
    # Ensure separation between index tip (8) and middle tip (12)
    v_pts[8] = [260.0, 130.0]
    v_pts[12] = [340.0, 120.0]
    res = classifier.classify(v_pts)
    assert res["sign"] == "V"
    assert res["is_known"] is True

    # 6. WATER / W: Index, middle, and ring extended
    water_pts = create_fixture(thumb=False, index=True, middle=True, ring=True, pinky=False)
    res = classifier.classify(water_pts)
    assert res["sign"] == "WATER"
    assert res["is_known"] is True

    # 7. L: Thumb and index extended
    l_pts = create_fixture(thumb=True, index=True, middle=False, ring=False, pinky=False)
    res = classifier.classify(l_pts)
    assert res["sign"] == "L"
    assert res["is_known"] is True

    # 8. Y: Thumb and pinky extended
    y_pts = create_fixture(thumb=True, index=False, middle=False, ring=False, pinky=True)
    res = classifier.classify(y_pts)
    assert res["sign"] == "Y"
    assert res["is_known"] is True

    # 9. I LOVE YOU: Thumb, index, and pinky extended
    ily_pts = create_fixture(thumb=True, index=True, middle=False, ring=False, pinky=True)
    res = classifier.classify(ily_pts)
    assert res["sign"] == "I LOVE YOU"
    assert res["is_known"] is True

    # 10. STOP: Index, middle, ring, pinky extended, thumb folded
    stop_pts = create_fixture(thumb=False, index=True, middle=True, ring=True, pinky=True)
    res = classifier.classify(stop_pts)
    assert res["sign"] == "STOP"
    assert res["is_known"] is True


def test_sentence_builder_sequence_accumulation():
    """Replays a synthetic gesture sequence and tests automatic sentence construction."""
    builder = SentenceBuilder(stability_frames=3, cooldown_seconds=0.1)

    # 1. Present HELLO for 3 frames -> should emit HELLO
    for _ in range(3):
        emitted = builder.update("HELLO", is_known=True)
    assert emitted == "HELLO"
    assert builder.get_sentence() == "HELLO"

    # 2. Continuous hold of HELLO -> should NOT emit again or spam sentence
    for _ in range(5):
        emitted = builder.update("HELLO", is_known=True)
        assert emitted is None
    assert builder.get_sentence() == "HELLO"

    # 3. Transition to neutral/UNKNOWN for 2 frames
    builder.update("UNKNOWN", is_known=False)
    builder.update("UNKNOWN", is_known=False)

    # 4. Present WATER for 3 frames -> should append to sentence
    for _ in range(3):
        emitted = builder.update("WATER", is_known=True)
    assert emitted == "WATER"
    assert builder.get_sentence() == "HELLO WATER"

    # 5. Space, Backspace, Clear controls
    builder.add_space()
    assert builder.get_sentence() == "HELLO WATER"
    builder.backspace()  # removes space token
    builder.backspace()  # removes WATER
    assert builder.get_sentence() == "HELLO"
    builder.clear()
    assert builder.get_sentence() == ""
