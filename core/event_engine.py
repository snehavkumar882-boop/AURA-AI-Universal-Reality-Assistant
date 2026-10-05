import time


class CoreEventEngine:

    def __init__(
        self,
        cooldown=5,
        reset_confirmations=5
    ):

        self.cooldown = cooldown
        self.reset_confirmations = reset_confirmations

        # =================================================
        # OBJECTS ALLOWED TO GENERATE SAFETY EVENTS
        # =================================================

        self.event_classes = {
            "person"
        }

        # =================================================
        # EVENT STATE
        # =================================================

        self.event_active = {}

        # =================================================
        # LAST EVENT TIME
        # =================================================

        self.last_event_time = {}

        # =================================================
        # MOVING-AWAY COUNTER
        # =================================================

        self.away_counter = {}

    # =====================================================
    # PROCESS
    # =====================================================

    def process(
        self,
        track_id,
        class_name,
        direction,
        movement,
        risk_level
    ):

        # =================================================
        # DIAGNOSTIC OUTPUT
        # =================================================

        print(
            f"[EVENT ENGINE] "
            f"ID={track_id} "
            f"OBJECT={class_name} "
            f"MOVEMENT={movement} "
            f"RISK={risk_level}"
        )

        # =================================================
        # EVENT CLASS FILTER
        # =================================================
        #
        # Only configured safety-relevant objects
        # are allowed to generate AURA events.
        #
        # Currently:
        #
        # person -> allowed
        # clock  -> ignored
        # chair  -> ignored
        # tv     -> ignored
        # bottle -> ignored
        #
        if class_name not in self.event_classes:

            return None

        # =================================================
        # TRACK KEY
        # =================================================

        key = (
            track_id,
            class_name
        )

        # =================================================
        # MOVING AWAY
        # =================================================

        if movement == "MOVING AWAY":

            self.away_counter[key] = (
                self.away_counter.get(
                    key,
                    0
                ) + 1
            )

            # -------------------------------------------------
            # Require several consecutive MOVING AWAY
            # confirmations before resetting the interaction.
            # -------------------------------------------------

            if (
                self.away_counter[key]
                >= self.reset_confirmations
            ):

                self.reset_track(
                    track_id,
                    class_name
                )

            return None

        # =================================================
        # APPROACHING
        # =================================================

        if movement == "APPROACHING":

            # Person is still approaching.
            # Keep the current interaction active.

            self.away_counter[key] = 0

        else:

            # STABLE or unknown movement
            # does not generate an event.

            return None

        # =================================================
        # LOW RISK
        # =================================================

        if risk_level == "LOW":

            return None

        # =================================================
        # ALREADY ALERTED
        # =================================================

        if self.event_active.get(
            key,
            False
        ):

            return None

        # =================================================
        # COOLDOWN
        # =================================================

        now = time.time()

        last_time = self.last_event_time.get(
            key,
            0
        )

        if (
            now - last_time
            < self.cooldown
        ):

            return None

        # =================================================
        # ACTIVATE EVENT
        # =================================================

        self.event_active[key] = True

        self.last_event_time[key] = now

        # =================================================
        # MESSAGE
        # =================================================

        message = (
            f"{class_name.capitalize()} "
            f"approaching from "
            f"{direction.lower()}"
        )

        # =================================================
        # RETURN EVENT
        # =================================================

        return {

            "track_id": track_id,

            "object": class_name,

            "position": direction,

            "movement": movement,

            "risk": risk_level,

            "message": message,

            "timestamp": now

        }

    # =====================================================
    # RESET TRACK
    # =====================================================

    def reset_track(
        self,
        track_id,
        class_name
    ):

        key = (
            track_id,
            class_name
        )

        # Remove active-event state
        self.event_active.pop(
            key,
            None
        )

        # Remove timestamp
        self.last_event_time.pop(
            key,
            None
        )

        # Remove moving-away counter
        self.away_counter.pop(
            key,
            None
        )

    # =====================================================
    # CLEANUP
    # =====================================================

    def cleanup(self):

        # -------------------------------------------------
        # We intentionally do NOT clear active events
        # when the cooldown expires.
        #
        # The current approach must end through confirmed
        # MOVING AWAY before another event can be generated.
        # -------------------------------------------------

        pass