import time
from collections import deque
from environment_engine import describe_scene, describe_ahead, describe_left, describe_right, extract_object_fields
from speech.tts import AuraTTS, speak as default_speak, is_speaking as default_is_speaking


class AuraAnnouncementEngine:
    """
    Voice-First Environmental Announcement Coordinator.
    Bridges computer vision pipeline detections to spoken speech alerts.

    Features:
    - Event-based announcements with deduplication and cooldowns.
    - Safety precedence: Urgent DANGER alerts interrupt non-urgent speech.
    - Periodic scene descriptions for continuous spatial awareness.
    - Repeat last announcement support.
    - Configurable speech rate, volume, and frequency.
    """

    def __init__(
        self,
        voice_enabled=True,
        voice_rate=185,
        speech_volume=1.0,
        danger_cooldown=4.0,
        caution_cooldown=6.0,
        scene_interval=10.0,
        tts_engine=None
    ):
        self.enabled = voice_enabled
        self.navigation_active = False
        self.voice_rate = voice_rate
        self.speech_volume = speech_volume
        self.danger_cooldown = danger_cooldown
        self.caution_cooldown = caution_cooldown
        self.scene_interval = scene_interval

        self.last_announced_danger = {}
        self.last_announced_caution = {}
        self.last_scene_description_time = 0.0
        self.last_scene_text = ""

        self.last_announcement_text = ""
        self.last_announcement_time = 0.0
        self.last_announcement_id = 0
        self.announcement_history = deque(maxlen=50)

        self.tts_engine = tts_engine if tts_engine is not None else AuraTTS(enabled=self.enabled, rate=self.voice_rate)

    def update_settings(self, settings_dict):
        """Update operational parameters from user settings."""
        if not settings_dict:
            return

        if "voice_enabled" in settings_dict:
            self.enabled = bool(settings_dict["voice_enabled"])
            self.tts_engine.enabled = self.enabled

        if "voice_rate" in settings_dict:
            try:
                self.voice_rate = int(settings_dict["voice_rate"])
                self.tts_engine.rate = self.voice_rate
            except (ValueError, TypeError):
                pass

        if "speech_volume" in settings_dict:
            try:
                self.speech_volume = float(settings_dict["speech_volume"])
            except (ValueError, TypeError):
                pass

        if "announcement_frequency" in settings_dict:
            try:
                self.scene_interval = max(3.0, float(settings_dict["announcement_frequency"]))
            except (ValueError, TypeError):
                pass

        if "danger_cooldown" in settings_dict:
            try:
                self.danger_cooldown = float(settings_dict["danger_cooldown"])
            except (ValueError, TypeError):
                pass

        if "caution_cooldown" in settings_dict:
            try:
                self.caution_cooldown = float(settings_dict["caution_cooldown"])
            except (ValueError, TypeError):
                pass

    def start_navigation(self):
        """Activate navigation announcement loop."""
        self.navigation_active = True
        msg = "Starting AURA navigation. Vision engine is active."
        self.announce(msg, priority="INFO")
        return msg

    def stop_navigation(self):
        """Deactivate navigation announcement loop."""
        self.navigation_active = False
        if self.tts_engine:
            self.tts_engine.stop()
        msg = "Stopping AURA navigation. System in standby."
        self.announce(msg, priority="INFO")
        return msg

    def repeat_last_announcement(self):
        """Repeat the last spoken announcement aloud."""
        msg = self.last_announcement_text if self.last_announcement_text else "No previous announcement to repeat."
        self.announce(msg, priority="USER_QUERY")
        return msg

    def describe_surroundings(self, objects):
        """Manually trigger an immediate scene description."""
        scene = describe_scene(objects)
        self.announce(scene, priority="USER_QUERY")
        return scene

    def process_frame(self, objects):
        """
        Evaluate frame objects for safety alerts or periodic spatial awareness.
        Called on every processed camera frame.

        Parameters
        ----------
        objects : list of dict

        Returns
        -------
        dict or None:
            Announcement payload if an announcement was generated.
        """
        if not self.navigation_active or not self.enabled:
            return None

        now = time.time()
        if not objects:
            return None

        # ----------------------------------------------------
        # 1. PRIORITY SAFETY: DANGER
        # ----------------------------------------------------
        for obj in objects:
            name, dist, pos, mov, safety, tid = extract_object_fields(obj)

            if safety in ("DANGER", "HIGH"):
                last_time = self.last_announced_danger.get(tid, 0.0)
                if (now - last_time) >= self.danger_cooldown:
                    dist_str = f"at {dist:.1f} metres" if dist is not None else "very close"
                    msg = f"Danger: {name} {dist_str} in front of you. Please pause." if pos == "CENTER" else f"Danger: {name} {dist_str} to your {pos.lower()}."
                    self.last_announced_danger[tid] = now
                    # Interrupt any lower priority speech
                    return self.announce(msg, priority="DANGER")

        # ----------------------------------------------------
        # 2. PRIORITY SAFETY: CAUTION
        # ----------------------------------------------------
        for obj in objects:
            name, dist, pos, mov, safety, tid = extract_object_fields(obj)

            if safety == "CAUTION" and mov == "APPROACHING":
                last_time = self.last_announced_caution.get(tid, 0.0)
                if (now - last_time) >= self.caution_cooldown:
                    dist_str = f"at {dist:.1f} metres" if dist is not None else ""
                    msg = f"Caution: {name} approaching {dist_str} from {pos.lower()}."
                    self.last_announced_caution[tid] = now
                    return self.announce(msg, priority="CAUTION")

        # ----------------------------------------------------
        # 3. PERIODIC SPATIAL SCENE DESCRIPTION
        # ----------------------------------------------------
        # Do not announce routine scene description if any danger object is present
        has_active_danger = any(
            extract_object_fields(o)[4] in ("DANGER", "HIGH") for o in objects
        )
        if has_active_danger:
            return None

        if (now - self.last_scene_description_time) >= self.scene_interval:
            # Do not speak scene description if TTS is already speaking an urgent alert
            if self.tts_engine.is_speaking:
                return None

            scene_text = describe_scene(objects)
            # Only announce if scene changed or periodic reminder interval elapsed
            if scene_text:
                self.last_scene_description_time = now
                self.last_scene_text = scene_text
                return self.announce(scene_text, priority="INFO")

        return None

    def announce(self, message, priority="INFO"):
        """
        Speak an announcement and record it to telemetry history.
        """
        if not message:
            return None

        now = time.time()
        self.last_announcement_text = message
        self.last_announcement_time = now
        self.last_announcement_id += 1

        payload = {
            "id": self.last_announcement_id,
            "text": message,
            "priority": priority,
            "timestamp": now,
            "time_str": time.strftime("%H:%M:%S", time.localtime(now))
        }

        self.announcement_history.append(payload)

        # Urgent DANGER interrupts ongoing speech
        if priority == "DANGER":
            self.tts_engine.stop()

        if self.enabled:
            self.tts_engine.speak(message, block=False)

        return payload
