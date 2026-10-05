import time


class AuraEventEngine:

    def __init__(
        self,
        cooldown=5,
        reset_confirmations=5
    ):

        self.cooldown = cooldown
        self.reset_confirmations = reset_confirmations

        # -------------------------------------------------
        # Tracks whether an event has already been fired
        # for the current approach.
        # -------------------------------------------------

        self.event_active = {}

        # -------------------------------------------------
        # Last event timestamp
        # -------------------------------------------------

        self.last_event_time = {}

        # -------------------------------------------------
        # Count consecutive MOVING AWAY states
        # -------------------------------------------------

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


            # Only end the current approach after
            # several confirmed moving-away readings.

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

            # Approaching means we are still in the
            # same interaction.

            self.away_counter[key] = 0


        else:

            return None


        # =================================================
        # LOW RISK
        # =================================================

        if risk_level == "LOW":

            return None


        # =================================================
        # ALREADY ALERTED?
        # =================================================

        # THIS IS THE IMPORTANT PART.
        #
        # Once an event has fired for this track,
        # another HIGH/MEDIUM event will NOT fire
        # while the person continues approaching.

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


        self.event_active.pop(
            key,
            None
        )


        self.last_event_time.pop(
            key,
            None
        )


        self.away_counter.pop(
            key,
            None
        )


    # =====================================================
    # CLEANUP
    # =====================================================

    def cleanup(self):

        # IMPORTANT:
        #
        # We intentionally DO NOT remove active events
        # just because the cooldown has expired.
        #
        # The approach must end through confirmed
        # MOVING AWAY.

        pass