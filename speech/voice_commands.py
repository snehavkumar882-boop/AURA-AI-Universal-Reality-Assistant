import time
from environment_engine import (
    describe_scene,
    describe_ahead,
    describe_left,
    describe_right,
    describe_nearby,
    describe_approaching
)


class VoiceCommandDispatcher:
    """
    Parses and executes user voice commands for AURA.
    Includes deduplication and quiet intervals to avoid spamming the user.
    """

    def __init__(self, command_cooldown=2.0):
        self.command_cooldown = command_cooldown
        self.last_command = None
        self.last_command_time = 0.0
        self.last_announcement = None

    def parse_command(self, text):
        """
        Extract intended intent from raw spoken transcript.

        Returns
        -------
        str: "START", "STOP", "AROUND", "AHEAD", "LEFT", "RIGHT", "CENTER",
             "NEARBY", "APPROACHING", "REPEAT", "STATUS", "SIGN_LANGUAGE",
             "HELP", or "UNKNOWN"
        """
        if not text:
            return "UNKNOWN"

        text = text.lower().strip()
        # Strip wake-word
        cleaned = text.replace("aura", "").strip()

        # Emergency stop / stop navigation has highest priority
        stop_keywords = [
            "stop navigation", "stop camera", "stop", "shutdown",
            "shut down", "kill switch", "emergency stop", "halt",
            "pause navigation", "turn off navigation"
        ]
        for kw in stop_keywords:
            if kw in cleaned:
                return "STOP"

        # Start navigation
        start_keywords = [
            "start navigation", "start camera", "start", "begin navigation",
            "activate navigation", "start aura", "enable navigation", "start listening"
        ]
        for kw in start_keywords:
            if kw in cleaned:
                return "START"

        # Repeat last announcement
        if any(p in cleaned for p in ["repeat", "say again", "say that again", "what did you say", "what was that", "repeat announcement"]):
            return "REPEAT"

        if "sign language" in cleaned or "sign recognize" in cleaned or "signs" in cleaned:
            return "SIGN_LANGUAGE"

        if "status" in cleaned or "how are you" in cleaned or "system check" in cleaned:
            return "STATUS"

        if "help" in cleaned or "what can you do" in cleaned or "commands" in cleaned or "instructions" in cleaned:
            return "HELP"

        # Approaching objects query
        if any(p in cleaned for p in ["what is approaching", "what's approaching", "is anything approaching", "approaching"]):
            return "APPROACHING"

        # Nearby objects query
        if any(p in cleaned for p in ["what objects are nearby", "what is nearby", "nearby objects", "nearby", "what is near"]):
            return "NEARBY"

        # Scene description queries
        if any(p in cleaned for p in [
            "what's around me", "what is around me", "around me", "what's around", "around",
            "describe surroundings", "describe scene", "describe environment", "describe what you see", "what do you see"
        ]):
            return "AROUND"

        if any(p in cleaned for p in ["what's ahead", "what is ahead", "ahead", "in front of me", "front", "what is in front"]):
            return "AHEAD"

        if any(p in cleaned for p in ["what's on my left", "what is on my left", "on my left", "left side", "left"]):
            return "LEFT"

        if any(p in cleaned for p in ["what's on my right", "what is on my right", "on my right side", "what is on my right side", "on my right", "right side", "right"]):
            return "RIGHT"

        if any(p in cleaned for p in ["center", "middle"]):
            return "CENTER"

        return "UNKNOWN"

    def execute_command(self, command, objects=None, engine_status="ONLINE", vision_manager=None):
        """
        Generate verbal response text for a given command.

        Parameters
        ----------
        command : str
        objects : list of dict or None
        engine_status : str
        vision_manager : AuraVisionManager or None

        Returns
        -------
        str or None:
            Spoken response message.
        """
        if objects is None:
            objects = []

        now = time.time()
        self.last_command = command
        self.last_command_time = now

        msg = None

        if command == "START":
            if vision_manager is not None:
                try:
                    vision_manager.start(navigation=True)
                except Exception as e:
                    print(f"[VOICE COMMAND START ERROR] {e}")
            msg = "Starting AURA navigation. Vision engine is active."

        elif command == "STOP":
            if vision_manager is not None:
                try:
                    vision_manager.stop()
                except Exception as e:
                    print(f"[VOICE COMMAND STOP ERROR] {e}")
            msg = "Stopping AURA navigation. System in standby."

        elif command == "REPEAT":
            msg = self.last_announcement if self.last_announcement else "No previous announcement to repeat."

        elif command == "AROUND":
            msg = describe_scene(objects)

        elif command == "AHEAD":
            msg = describe_ahead(objects)

        elif command == "LEFT":
            msg = describe_left(objects)

        elif command == "RIGHT":
            msg = describe_right(objects)

        elif command == "NEARBY":
            msg = describe_nearby(objects)

        elif command == "APPROACHING":
            msg = describe_approaching(objects)

        elif command == "CENTER":
            center_objs = [o for o in objects if str(o.get("position", "")).upper() == "CENTER"]
            msg = describe_ahead(center_objs)

        elif command == "STATUS":
            count = len(objects)
            danger_count = len([
                o for o in objects
                if str(o.get("risk") or o.get("safety", "")).upper() in ("DANGER", "HIGH")
            ])
            msg = f"AURA is currently {engine_status.lower()}. {count} objects tracked. {danger_count} danger alerts active."

        elif command == "SIGN_LANGUAGE":
            msg = "Sign language mode is available in the accessibility tab. Isolated signs and fingerspelling are supported."

        elif command == "HELP":
            msg = "Available voice commands: Start navigation, Stop navigation, Describe surroundings, What is ahead, What is on my left, What is on my right, What is approaching, What objects are nearby, Repeat, and Status."

        elif command == "UNKNOWN":
            msg = "I did not understand that command. Say help for available commands."

        if msg:
            self.last_announcement = msg

        return msg
