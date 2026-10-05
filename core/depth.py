from transformers import pipeline
from PIL import Image

import cv2
import numpy as np
from collections import defaultdict, deque


class DepthEstimator:
    """
    AURA Depth Estimation + Stable Depth module.

    Uses Depth Anything V2 to generate a depth map
    and maintains a history for each tracked object.
    """

    def __init__(
        self,
        model_name="depth-anything/Depth-Anything-V2-Small-hf",
        history_size=9
    ):
        print("Loading Depth model...")

        self.depth_model = pipeline(
            "depth-estimation",
            model=model_name
        )

        self.history_size = history_size

        self.depth_histories = defaultdict(
            lambda: deque(
                maxlen=self.history_size
            )
        )

        self.latest_depth_map = None

    def estimate(self, frame):
        """
        Generate a depth map from a BGR OpenCV frame.

        Returns:
            resized depth map
        """

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        pil_image = Image.fromarray(
            rgb_frame
        )

        depth_result = self.depth_model(
            pil_image
        )

        depth_map = np.array(
            depth_result["depth"]
        )

        depth_map = cv2.resize(
            depth_map,
            (
                frame.shape[1],
                frame.shape[0]
            )
        )

        self.latest_depth_map = depth_map

        return depth_map

    def get_object_depth(
        self,
        track_id,
        bbox,
        update_history=True
    ):
        """
        Calculate raw and stable depth for
        a tracked object.

        Args:
            track_id: Object tracking ID
            bbox: (x1, y1, x2, y2)
            update_history: Whether to add the
                            reading to history.

        Returns:
            {
                "raw_depth": float,
                "stable_depth": float
            }
        """

        if self.latest_depth_map is None:
            return None

        x1, y1, x2, y2 = bbox

        object_depth = self.latest_depth_map[
            y1:y2,
            x1:x2
        ]

        if object_depth.size == 0:
            return None

        raw_depth = float(
            np.median(object_depth)
        )

        if update_history:
            self.depth_histories[
                track_id
            ].append(raw_depth)

        history = self.depth_histories[
            track_id
        ]

        if len(history) == 0:
            stable_depth = raw_depth
        else:
            stable_depth = float(
                np.median(history)
            )

        return {
            "raw_depth": raw_depth,
            "stable_depth": stable_depth
        }

    def get_history(self, track_id):
        """
        Return the depth history of a tracked object.
        """

        return list(
            self.depth_histories[
                track_id
            ]
        )

    def clear_track(self, track_id):
        """
        Remove stored depth history for
        a disappeared object.
        """

        if track_id in self.depth_histories:
            del self.depth_histories[track_id]