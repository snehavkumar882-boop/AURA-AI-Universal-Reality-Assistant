import numpy as np
import pytest

from sign_language.preprocessing import LandmarkPreprocessor
from sign_language.isl_classifier import ISLClassifier
from sign_language.sentence_builder import SentenceBuilder


def _create_mock_landmarks(extended_fingers=(True, True, True, True, True)):
    """
    Synthesize 21 hand landmarks with specific finger extension patterns.
    extended_fingers: (thumb, index, middle, ring, pinky)
    """
    pts = np.zeros((21, 2), dtype=float)
    # Wrist at (100, 200)
    pts[0] = [100.0, 200.0]

    # Finger indices: [thumb, index, middle, ring, pinky]
    mcp_indices = [1, 5, 9, 13, 17]
    tip_indices = [4, 8, 12, 16, 20]
    pip_indices = [2, 6, 10, 14, 18]

    x_offsets = [60.0, 80.0, 100.0, 120.0, 140.0]

    for i in range(5):
        ext = extended_fingers[i]
        mcp = mcp_indices[i]
        tip = tip_indices[i]
        pip = pip_indices[i]

        pts[mcp] = [x_offsets[i], 160.0]
        pts[pip] = [x_offsets[i], 140.0]

        if i == 0:
            # Thumb extends laterally away from palm
            pts[tip] = [30.0, 120.0] if ext else [95.0, 160.0]
        else:
            # Fingers 1-4 extend vertically upward
            pts[tip] = [x_offsets[i], 80.0] if ext else [x_offsets[i], 155.0]

    return pts


def test_landmark_preprocessing_normalization():
    pts = _create_mock_landmarks()
    norm = LandmarkPreprocessor.normalize_landmarks(pts)

    assert norm.shape == (21, 2)
    # Wrist must be at origin (0, 0)
    assert np.allclose(norm[0], [0.0, 0.0])


def test_finger_state_extraction():
    # Only index extended
    pts = _create_mock_landmarks(extended_fingers=(False, True, False, False, False))
    states = LandmarkPreprocessor.extract_finger_states(pts)

    assert states["index"] is True
    assert states["middle"] is False
    assert states["ring"] is False
    assert states["pinky"] is False


def test_isl_classifier_known_signs():
    classifier = ISLClassifier(confidence_threshold=0.60)

    # HELLO / ALL EXTENDED
    pts_hello = _create_mock_landmarks(extended_fingers=(True, True, True, True, True))
    res_hello = classifier.classify(pts_hello)
    assert res_hello["is_known"] is True
    assert res_hello["sign"] == "HELLO"

    # FIST / NONE EXTENDED
    pts_fist = _create_mock_landmarks(extended_fingers=(False, False, False, False, False))
    res_fist = classifier.classify(pts_fist)
    assert res_fist["is_known"] is True
    assert res_fist["sign"] == "FIST"

    # POINTING / ONLY INDEX
    pts_point = _create_mock_landmarks(extended_fingers=(False, True, False, False, False))
    res_point = classifier.classify(pts_point)
    assert res_point["is_known"] is True
    assert res_point["sign"] == "POINTING"

    # PEACE / V / INDEX + MIDDLE
    pts_v = _create_mock_landmarks(extended_fingers=(False, True, True, False, False))
    # Give index and middle horizontal separation for V
    pts_v[8][0] = 70.0
    pts_v[12][0] = 130.0
    res_v = classifier.classify(pts_v)
    assert res_v["is_known"] is True
    assert res_v["sign"] == "V"


def test_isl_classifier_unknown_rejection():
    classifier = ISLClassifier(confidence_threshold=0.99)  # High threshold triggers rejection
    pts = _create_mock_landmarks()
    res = classifier.classify(pts)
    assert res["sign"] == "UNKNOWN"
    assert res["is_known"] is False


def test_sentence_builder_temporal_and_controls():
    builder = SentenceBuilder(stability_frames=3, cooldown_seconds=0.1)

    # 1. Transient noise (only 2 frames) should NOT be emitted
    builder.update("HELLO", is_known=True)
    builder.update("HELLO", is_known=True)
    assert builder.get_sentence() == ""

    # 2. 3rd consecutive frame -> commits HELLO
    emitted = builder.update("HELLO", is_known=True)
    assert emitted == "HELLO"
    assert builder.get_sentence() == "HELLO"

    # 3. Add space
    builder.add_space()

    # 4. Commit WATER
    for _ in range(3):
        builder.update("WATER", is_known=True)

    assert builder.get_sentence() == "HELLO WATER"

    # 5. Backspace removes WATER
    builder.backspace()
    assert builder.get_sentence() == "HELLO"

    # 6. Clear removes all
    builder.clear()
    assert builder.get_sentence() == ""
