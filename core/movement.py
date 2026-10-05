from collections import defaultdict, deque
import numpy as np


class MovementAnalyzer:
    """
    AURA stabilized movement analysis.

    Determines whether a tracked object is:
        - STABLE
        - APPROACHING
        - MOVING AWAY

    Movement is based on depth trends over time
    and confirmation votes to reduce noisy predictions.
    """

    def __init__(
        self,
        history_size=9,
        movement_threshold=6.0,
        confirmations=2
    ):
        self.history_size = history_size
        self.movement_threshold = movement_threshold
        self.confirmations = confirmations

        # Depth history for every tracked object
        self.depth_histories = defaultdict(
            lambda: deque(
                maxlen=self.history_size
            )
        )

        # Current confirmed movement state
        self.movement_status = defaultdict(
            lambda: "STABLE"
        )

        # Recent movement evidence
        self.movement_votes = defaultdict(
            lambda: deque(
                maxlen=self.confirmations
            )
        )

    def update(self, track_id, depth, new_depth=True):
        """
        Update movement information for one tracked object.

        Args:
            track_id: Tracking ID.
            depth: Current stable/raw depth value.
            new_depth: Whether this is a new depth measurement.

        Returns:
            Confirmed movement state.
        """

        if depth is None:
            return self.movement_status[track_id]

        if new_depth:
            self.depth_histories[
                track_id
            ].append(float(depth))

        history = self.depth_histories[
            track_id
        ]

        movement = self.movement_status[
            track_id
        ]

        # Need enough history before calculating a trend
        if (
            new_depth
            and len(history) >= 6
        ):

            values = list(history)

            # Older readings
            old_values = values[:-3]

            # Recent readings
            recent_values = values[-3:]

            old_average = float(
                np.mean(old_values)
            )

            recent_average = float(
                np.mean(recent_values)
            )

            # Positive trend = approaching
            # Negative trend = moving away
            trend = (
                recent_average
                - old_average
            )

            if trend > self.movement_threshold:

                self.movement_votes[
                    track_id
                ].append(
                    "APPROACHING"
                )

            elif trend < -self.movement_threshold:

                self.movement_votes[
                    track_id
                ].append(
                    "MOVING AWAY"
                )

            else:

                self.movement_votes[
                    track_id
                ].append(
                    "STABLE"
                )

            votes = list(
                self.movement_votes[
                    track_id
                ]
            )

            # Confirm only after enough matching votes
            if len(votes) >= self.confirmations:

                recent_votes = votes[
                    -self.confirmations:
                ]

                if all(
                    vote == "APPROACHING"
                    for vote in recent_votes
                ):

                    movement = "APPROACHING"

                elif all(
                    vote == "MOVING AWAY"
                    for vote in recent_votes
                ):

                    movement = "MOVING AWAY"

                elif all(
                    vote == "STABLE"
                    for vote in recent_votes
                ):

                    movement = "STABLE"

                # Mixed votes:
                # keep previous confirmed state

            self.movement_status[
                track_id
            ] = movement

        return movement

    def get_history(self, track_id):
        """
        Return depth history for a tracked object.
        """

        return list(
            self.depth_histories[
                track_id
            ]
        )

    def get_status(self, track_id):
        """
        Return the current confirmed movement.
        """

        return self.movement_status[
            track_id
        ]

    def clear_track(self, track_id):
        """
        Remove movement history when an object
        disappears permanently.
        """

        self.depth_histories.pop(
            track_id,
            None
        )

        self.movement_status.pop(
            track_id,
            None
        )

        self.movement_votes.pop(
            track_id,
            None
        )