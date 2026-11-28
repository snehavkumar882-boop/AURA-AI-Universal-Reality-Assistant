import pytest
from speech.voice_commands import VoiceCommandDispatcher
from speech.tts import AuraTTS


def test_voice_command_parsing():
    dispatcher = VoiceCommandDispatcher()

    # STOP keywords
    assert dispatcher.parse_command("stop") == "STOP"
    assert dispatcher.parse_command("aura stop now") == "STOP"
    assert dispatcher.parse_command("emergency stop") == "STOP"
    assert dispatcher.parse_command("kill switch") == "STOP"

    # Environment queries
    assert dispatcher.parse_command("what's around me") == "AROUND"
    assert dispatcher.parse_command("what is ahead") == "AHEAD"
    assert dispatcher.parse_command("what's on my left") == "LEFT"
    assert dispatcher.parse_command("what is on my right") == "RIGHT"

    # Status & Accessibility
    assert dispatcher.parse_command("status check") == "STATUS"
    assert dispatcher.parse_command("enable sign language") == "SIGN_LANGUAGE"
    assert dispatcher.parse_command("help") == "HELP"

    # Unknown
    assert dispatcher.parse_command("random gibberish phrase") == "UNKNOWN"


def test_voice_command_execution():
    dispatcher = VoiceCommandDispatcher()

    test_objects = [
        {
            "object": "person",
            "track_id": 1,
            "distance": 0.8,
            "position": "CENTER",
            "movement": "APPROACHING",
            "safety": "DANGER"
        }
    ]

    around_resp = dispatcher.execute_command("AROUND", test_objects)
    assert "person" in around_resp.lower()

    stop_resp = dispatcher.execute_command("STOP", test_objects)
    assert "stopping" in stop_resp.lower()

    status_resp = dispatcher.execute_command("STATUS", test_objects, engine_status="ONLINE")
    assert "online" in status_resp.lower()


def test_tts_nonblocking_state():
    tts = AuraTTS(enabled=False)  # Disabled audio for CI / test suite
    assert tts.is_speaking is False
    tts.speak("Test announcement")
    assert tts.is_speaking is False


def test_tts_deduplication_within_8_seconds(monkeypatch):
    """Proves two identical calls within 8 seconds result in exactly ONE say invocation."""
    calls = []

    class MockProcess:
        def __init__(self, cmd, *args, **kwargs):
            calls.append(cmd)
        def wait(self):
            return 0
        def poll(self):
            return 0

    monkeypatch.setattr("subprocess.Popen", MockProcess)
    monkeypatch.setattr("sys.platform", "darwin")

    tts = AuraTTS(enabled=True)
    # First call - should invoke say
    tts.speak("Obstacle ahead", block=True)
    assert len(calls) == 1
    assert "Obstacle ahead" in calls[0]

    # Second identical call immediately (within 8s) - should be suppressed
    tts.speak("Obstacle ahead", block=True)
    assert len(calls) == 1

    # Interleaved message should be spoken
    tts.speak("Clear path", block=True)
    assert len(calls) == 2
    assert "Clear path" in calls[1]

    # Original message still within 8s should still be suppressed
    tts.speak("Obstacle ahead", block=True)
    assert len(calls) == 2


def test_tts_never_speaks_nan(monkeypatch):
    """Proves a message containing nan metres is never passed to say."""
    calls = []

    class MockProcess:
        def __init__(self, cmd, *args, **kwargs):
            calls.append(cmd)
        def wait(self):
            return 0
        def poll(self):
            return 0

    monkeypatch.setattr("subprocess.Popen", MockProcess)
    monkeypatch.setattr("sys.platform", "darwin")

    tts = AuraTTS(enabled=True)
    tts.speak("Person at nan metres away", block=True)
    assert len(calls) == 1
    spoken_cmd = " ".join(calls[0])
    assert "nan" not in spoken_cmd.lower()
    assert "nearby" in spoken_cmd.lower()


def test_environment_engine_nan_sanitization():
    """Proves environment_engine never outputs nan into speech strings."""
    import math
    from environment_engine import distance_phrase, describe_object, extract_object_fields

    # Test distance_phrase with NaN and Inf
    assert "nan" not in distance_phrase(float("nan")).lower()
    assert distance_phrase(float("nan")) == "nearby"
    assert "inf" not in distance_phrase(float("inf")).lower()
    assert distance_phrase(float("inf")) == "nearby"

    # Test describe_object with NaN distance
    obj = {
        "class_name": "chair",
        "distance": float("nan"),
        "position": "CENTER",
        "movement": "STABLE",
        "risk": "DANGER"
    }
    desc = describe_object(obj)
    assert "nan" not in desc.lower()

    # Test extract_object_fields
    name, dist, pos, mov, safety, tid = extract_object_fields(obj)
    assert dist is None  # sanitized from NaN to None
