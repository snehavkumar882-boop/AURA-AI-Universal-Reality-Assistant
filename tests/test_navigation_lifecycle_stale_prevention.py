import time
import threading
from unittest.mock import MagicMock, patch

from speech.tts import AuraTTS
from core.announcement_engine import AuraAnnouncementEngine
from core.manager import AuraVisionManager


def test_tts_epoch_invalidation_on_stop():
    tts = AuraTTS(enabled=True)
    assert tts._epoch == 0

    spoken_messages = []

    # Mock subprocess.Popen inside speak
    with patch("subprocess.Popen") as mock_popen:
        mock_proc = MagicMock()
        mock_proc.poll.return_value = None
        mock_popen.return_value = mock_proc

        # Intentionally hold the lock to simulate a busy speech process
        tts._lock.acquire()
        initial_epoch = tts._epoch

        # Trigger speech in background thread (will block waiting for _lock)
        t = threading.Thread(target=lambda: tts.speak("Stale announcement 1"))
        t.start()
        time.sleep(0.05)

        # Now call stop(), which increments _epoch and invalidates any queued threads
        tts.stop()
        assert tts._epoch == initial_epoch + 1

        # Release the lock so the background thread can acquire it
        tts._lock.release()
        t.join(timeout=1.0)

        # Since epoch changed while waiting for lock, subprocess.Popen should NOT be called
        mock_popen.assert_not_called()


def test_announcement_engine_stop_navigation_cancels_speech():
    mock_tts = MagicMock(spec=AuraTTS)
    mock_tts.is_speaking = False
    mock_tts.enabled = True

    engine = AuraAnnouncementEngine(tts_engine=mock_tts)
    engine.start_navigation()
    assert engine.navigation_active is True

    # Process danger frame
    obj = {
        "id": 10,
        "class_name": "chair",
        "distance": 0.6,
        "position": "CENTER",
        "movement": "APPROACHING",
        "risk": "DANGER"
    }
    engine.process_frame([obj])
    assert mock_tts.speak.called

    # Reset mock and call stop_navigation
    mock_tts.stop.reset_mock()
    msg = engine.stop_navigation()

    assert engine.navigation_active is False
    # Verify tts_engine.stop() was called synchronously
    mock_tts.stop.assert_called()
    assert "Stopping AURA navigation" in msg


def test_vision_manager_navigation_lifecycle():
    vm = AuraVisionManager()
    
    # Start and stop navigation
    start_msg = vm.start_navigation()
    assert vm.navigation_active is True
    assert "Starting AURA navigation" in start_msg

    stop_msg = vm.stop_navigation()
    assert vm.navigation_active is False
    assert "Stopping AURA navigation" in stop_msg
