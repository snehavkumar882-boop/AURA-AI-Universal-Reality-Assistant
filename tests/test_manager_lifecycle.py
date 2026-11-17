import pytest
import numpy as np
import cv2
from unittest.mock import MagicMock, patch

from core.manager import AuraVisionManager


def test_vision_manager_singleton():
    m1 = AuraVisionManager()
    m2 = AuraVisionManager()
    assert m1 is m2


def test_vision_manager_standby_frame_jpeg():
    manager = AuraVisionManager()
    manager.status = "OFFLINE"
    jpeg_bytes = manager.get_latest_frame_jpeg()

    assert isinstance(jpeg_bytes, bytes)
    assert len(jpeg_bytes) > 0
    # Standard JPEG SOI marker
    assert jpeg_bytes[:2] == b"\xff\xd8"


def test_vision_manager_error_frame_jpeg():
    manager = AuraVisionManager()
    manager.status = "ERROR"
    manager.error_message = "Mock camera access failure"
    jpeg_bytes = manager.get_latest_frame_jpeg()

    assert isinstance(jpeg_bytes, bytes)
    assert len(jpeg_bytes) > 0
    assert jpeg_bytes[:2] == b"\xff\xd8"


def test_vision_manager_state_structure():
    manager = AuraVisionManager()
    state = manager.get_state()

    assert "engine" in state or "status" in state
    assert "overall_safety" in state
    assert "object_count" in state
    assert "objects" in state
    assert isinstance(state["objects"], list)


def test_vision_manager_mock_start_stop():
    manager = AuraVisionManager()

    # Test controlled start/stop with mocked VideoCapture
    with patch("cv2.VideoCapture") as mock_cap_cls:
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (True, np.zeros((480, 640, 3), dtype=np.uint8))
        mock_cap_cls.return_value = mock_cap

        # Mock the pipeline processing to avoid neural network loading in unit test
        mock_pipeline = MagicMock()
        mock_pipeline.process_frame.return_value = []
        mock_pipeline.latest_objects = []
        mock_pipeline.write_state.return_value = {
            "engine": "ONLINE",
            "overall_safety": "LOW",
            "object_count": 0,
            "objects": []
        }
        manager.pipeline = mock_pipeline

        started, msg = manager.start(user_id=1, camera_index=99)
        assert started is True
        assert manager.status == "ONLINE"

        stopped, stop_msg = manager.stop()
        assert stopped is True
        assert manager.status == "OFFLINE"
