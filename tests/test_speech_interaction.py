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
