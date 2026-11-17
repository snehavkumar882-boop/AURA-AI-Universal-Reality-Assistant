from collections import defaultdict, deque
import numpy as np

from .config import (
    MOVEMENT_THRESHOLD,
    MOVEMENT_HISTORY_SIZE,
    MOVEMENT_CONFIRMATIONS
)


class MovementAnalyzer:
    """
    AURA stabilized movement analysis.
    Determines whether a tracked object is:
        - STABLE
        - APPROACHING
        - MOVING AWAY
        - UNKNOWN

    Evaluates metric depth trends over time with confirmation voting
    to suppress noisy measurements.
    """

    def __init__(
        self,
        history_size=MOVEMENT_HISTORY_SIZE,
        movement_threshold=MOVEMENT_THRESHOLD,
        confirmations=MOVEMENT_CONFIRMATIONS
    ):
        self.history_size = history_size
        self.movement_threshold = movement_threshold
        self.confirmations = confirmations

        self.depth_histories = defaultdict(
            lambda: deque(maxlen=self.history_size)
        )
        self.movement_status = defaultdict(lambda: "STABLE")
        self.movement_votes = defaultdict(
            lambda: deque(maxlen=self.confirmations)
        )

    def update(self, track_id, distance, new_measurement=True):
        """
        Update movement status for a tracked object.

        Parameters
        ----------
        track_id : int
        distance : float or None
            Physical distance in meters.
        new_measurement : bool

        Returns
        -------
        str: "APPROACHING", "MOVING AWAY", "STABLE", or "UNKNOWN"
        """
        if distance is None or distance <= 0:
            if len(self.depth_histories[track_id]) == 0:
                return "UNKNOWN"
            return self.movement_status[track_id]

        if new_measurement:
            self.depth_histories[track_id].append(float(distance))

        history = self.depth_histories[track_id]

        # Filter valid finite positive values
        values = [v for v in history if v is not None and np.isfinite(v) and v > 0]
        if len(values) < 3:
            return "UNKNOWN"

        split = max(1, len(values) // 2)
        old_values = values[:split]
        recent_values = values[-split:]

        if not old_values or not recent_values:
            return "UNKNOWN"

        old_avg = float(np.mean(old_values))
        recent_avg = float(np.mean(recent_values))

        # Decreasing distance (old_avg > recent_avg) means APPROACHING
        change = old_avg - recent_avg

        if change > self.movement_threshold:
            vote = "APPROACHING"
        elif change < -self.movement_threshold:
            vote = "MOVING AWAY"
        else:
            vote = "STABLE"

        self.movement_votes[track_id].append(vote)
        votes = list(self.movement_votes[track_id])

        # Require confirmed votes
        if len(votes) >= self.confirmations:
            recent_votes = votes[-self.confirmations:]
            if all(v == "APPROACHING" for v in recent_votes):
                self.movement_status[track_id] = "APPROACHING"
            elif all(v == "MOVING AWAY" for v in recent_votes):
                self.movement_status[track_id] = "MOVING AWAY"
            elif all(v == "STABLE" for v in recent_votes):
                self.movement_status[track_id] = "STABLE"
        else:
            self.movement_status[track_id] = vote

        return self.movement_status[track_id]

    def get_status(self, track_id):
        return self.movement_status[track_id]

    def clear_track(self, track_id):
        self.depth_histories.pop(track_id, None)
        self.movement_status.pop(track_id, None)
        self.movement_votes.pop(track_id, None)