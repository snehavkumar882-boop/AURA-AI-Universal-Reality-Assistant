import pytest
import time
from unittest.mock import MagicMock

from speech.voice_commands import VoiceCommandDispatcher
from core.announcement_engine import AuraAnnouncementEngine


def test_voice_commands_new_intents():
    dispatcher = VoiceCommandDispatcher()

    # START intents
    assert dispatcher.parse_command("start navigation") == "START"
    assert dispatcher.parse_command("aura start") == "START"
    assert dispatcher.parse_command("activate navigation") == "START"

    # STOP intents
    assert dispatcher.parse_command("stop navigation") == "STOP"
    assert dispatcher.parse_command("emergency stop") == "STOP"
    assert dispatcher.parse_command("halt") == "STOP"

    # REPEAT intents
    assert dispatcher.parse_command("repeat") == "REPEAT"
    assert dispatcher.parse_command("say that again") == "REPEAT"
    assert dispatcher.parse_command("what did you say") == "REPEAT"

    # NEARBY & APPROACHING intents
    assert dispatcher.parse_command("what objects are nearby") == "NEARBY"
    assert dispatcher.parse_command("what is approaching") == "APPROACHING"


def test_voice_command_execution_with_vision_manager():
    dispatcher = VoiceCommandDispatcher()
    mock_vm = MagicMock()
    mock_vm.status = "ONLINE"

    objects = [
        {"class_name": "chair", "distance": 1.2, "position": "CENTER", "movement": "APPROACHING", "risk": "CAUTION", "id": 10},
        {"class_name": "person", "distance": 0.8, "position": "LEFT", "movement": "APPROACHING", "risk": "DANGER", "id": 11}
    ]

    # START command actuates vision manager
    resp = dispatcher.execute_command("START", objects=objects, vision_manager=mock_vm)
    assert "Starting AURA navigation" in resp
    mock_vm.start.assert_called_once_with(navigation=True)

    # STOP command actuates vision manager
    resp = dispatcher.execute_command("STOP", objects=objects, vision_manager=mock_vm)
    assert "Stopping AURA navigation" in resp
    mock_vm.stop.assert_called_once()

    # APPROACHING query
    resp = dispatcher.execute_command("APPROACHING", objects=objects)
    assert "approaching" in resp.lower() or "person" in resp.lower()
    assert "chair" in resp or "person" in resp

    # NEARBY query
    resp = dispatcher.execute_command("NEARBY", objects=objects)
    assert "person" in resp or "chair" in resp

    # REPEAT query returns last announcement
    repeat_resp = dispatcher.execute_command("REPEAT", objects=objects)
    assert repeat_resp == resp


def test_announcement_engine_danger_priority_and_cooldown():
    mock_tts = MagicMock()
    mock_tts.is_speaking = False

    engine = AuraAnnouncementEngine(
        voice_enabled=True,
        danger_cooldown=3.0,
        caution_cooldown=5.0,
        scene_interval=10.0,
        tts_engine=mock_tts
    )
    engine.navigation_active = True

    danger_obj = [{
        "class_name": "obstacle",
        "distance": 0.70,
        "position": "CENTER",
        "movement": "APPROACHING",
        "risk": "DANGER",
        "id": 1
    }]

    # First detection of danger announces immediately
    ann = engine.process_frame(danger_obj)
    assert ann is not None
    assert ann["priority"] == "DANGER"
    assert "Danger: obstacle" in ann["text"]
    assert "in front of you" in ann["text"]
    mock_tts.stop.assert_called()  # Danger interrupts ongoing speech
    mock_tts.speak.assert_called_with(ann["text"], block=False)

    # Immediate second detection of same obstacle ID within cooldown is suppressed
    mock_tts.speak.reset_mock()
    ann2 = engine.process_frame(danger_obj)
    assert ann2 is None
    mock_tts.speak.assert_not_called()

    # Repeat returns the danger announcement
    repeated = engine.repeat_last_announcement()
    assert repeated == ann["text"]


def test_announcement_engine_settings_update():
    mock_tts = MagicMock()
    engine = AuraAnnouncementEngine(tts_engine=mock_tts)

    engine.update_settings({
        "voice_enabled": False,
        "voice_rate": 210,
        "speech_volume": 0.85,
        "announcement_frequency": 15.0
    })

    assert engine.enabled is False
    assert engine.voice_rate == 210
    assert engine.speech_volume == 0.85
    assert engine.scene_interval == 15.0
