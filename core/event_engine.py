import time
import json
import os
from collections import deque
from .config import EVENT_LOG_FILE


class CoreEventEngine:
    """
    AURA Safety Event Engine.
    Handles event generation, alert deduplication, cooldowns,
    and state transitions.
    """

    def __init__(
        self,
        cooldown=5.0,
        reset_confirmations=3,
        event_classes=None,
        log_file=EVENT_LOG_FILE
    ):
        self.cooldown = cooldown
        self.reset_confirmations = reset_confirmations
        self.log_file = log_file

        # Safety-critical objects allowed to trigger safety alarms
        if event_classes is not None:
            self.event_classes = set(event_classes)
        else:
            self.event_classes = {
                "person", "car", "bicycle", "motorcycle",
                "bus", "truck", "dog", "cat"
            }

        self.event_active = {}
        self.last_event_time = {}
        self.away_counter = {}
        self.history = deque(maxlen=100)

    def process(
        self,
        track_id,
        class_name,
        direction,
        movement,
        risk_level,
        distance=None
    ):
        """
        Process object state and generate alert event if warranted.

        Returns
        -------
        dict or None:
            Event dict if new alert is generated, else None.
        """
        class_name = str(class_name).lower()
        direction = str(direction).upper()
        movement = str(movement).upper()
        risk_level = str(risk_level).upper()

        # Class filter
        if self.event_classes and class_name not in self.event_classes:
            return None

        key = (track_id, class_name)

        # Handle MOVING AWAY reset
        if movement == "MOVING AWAY":
            self.away_counter[key] = self.away_counter.get(key, 0) + 1
            if self.away_counter[key] >= self.reset_confirmations:
                self.reset_track(track_id, class_name)
            return None

        # Reset moving-away counter if approaching
        if movement == "APPROACHING":
            self.away_counter[key] = 0
        else:
            # STABLE or unknown movement does not generate an event
            return None

        # Ignore LOW or UNKNOWN risk
        if risk_level in ("LOW", "UNKNOWN", "SAFE"):
            return None

        # Deduplication: already actively alerted
        if self.event_active.get(key, False):
            return None

        # Cooldown check
        now = time.time()
        last_time = self.last_event_time.get(key, 0)
        if now - last_time < self.cooldown:
            return None

        # Trigger new event
        self.event_active[key] = True
        self.last_event_time[key] = now

        readable_name = class_name.replace("_", " ").capitalize()
        dist_str = f" at {distance:.1f}m" if distance is not None else ""

        if risk_level in ("DANGER", "HIGH"):
            message = f"Danger: {readable_name} approaching from {direction.lower()}{dist_str}."
        else:
            message = f"Warning: {readable_name} approaching from {direction.lower()}{dist_str}."

        event = {
            "track_id": int(track_id),
            "object": class_name,
            "position": direction,
            "movement": movement,
            "risk": risk_level,
            "distance": round(float(distance), 2) if distance is not None else None,
            "message": message,
            "timestamp": now,
            "time_str": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))
        }

        self.history.append(event)
        self._save_log()

        try:
            from .database import record_event
            record_event(
                obj=class_name,
                track_id=track_id,
                position=direction,
                movement=movement,
                risk=risk_level,
                distance=distance,
                message=message
            )
        except Exception:
            pass

        return event

    def reset_track(self, track_id, class_name):
        key = (track_id, str(class_name).lower())
        self.event_active.pop(key, None)
        self.last_event_time.pop(key, None)
        self.away_counter.pop(key, None)

    def _save_log(self):
        if not self.log_file:
            return
        try:
            os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            with open(self.log_file, "w") as f:
                json.dump(list(self.history), f, indent=4)
        except Exception as e:
            print(f"[AURA EVENT LOG ERROR] {e}")

    def get_events(self):
        return list(self.history)


# Backward compatibility alias
AuraEventEngine = CoreEventEngine