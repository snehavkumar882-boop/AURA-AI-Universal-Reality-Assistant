import cv2
import numpy as np
from collections import defaultdict, deque
from PIL import Image

try:
    import torch
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    TRANSFORMERS_DEPTH_AVAILABLE = True
except Exception:
    TRANSFORMERS_DEPTH_AVAILABLE = False

from .config import (
    DEPTH_MODEL_NAME,
    MIN_VALID_DISTANCE,
    MAX_VALID_DISTANCE
)


class MetricDepthEstimator:
    """
    AURA Metric Depth Estimator using Depth Anything V2.
    Estimates absolute physical distances in meters.
    Provides robust handling for invalid or unreliable depth regions.
    """

    def __init__(
        self,
        model_name=DEPTH_MODEL_NAME,
        history_size=9,
        lazy_load=True
    ):
        self.model_name = model_name
        self.history_size = history_size
        self.depth_histories = defaultdict(lambda: deque(maxlen=self.history_size))
        self.latest_depth_map = None

        self.processor = None
        self.model = None
        self.device = None

        if not lazy_load:
            self._load_model()

    def _load_model(self):
        if self.model is not None or not TRANSFORMERS_DEPTH_AVAILABLE:
            return

        try:
            if torch.backends.mps.is_available():
                self.device = torch.device("mps")
            else:
                self.device = torch.device("cpu")

            self.processor = AutoImageProcessor.from_pretrained(self.model_name)
            self.model = AutoModelForDepthEstimation.from_pretrained(self.model_name)
            self.model.to(self.device)
            self.model.eval()
        except Exception as e:
            print(f"[AURA DEPTH WARNING] Model load deferred or unavailable: {e}")
            self.model = None

    def estimate(self, frame_bgr):
        """
        Estimate metric depth map from OpenCV BGR frame.

        Returns
        -------
        np.ndarray or None:
            2D numpy array representing depth in meters, or None.
        """
        if frame_bgr is None:
            return None

        if self.model is None:
            self._load_model()
            if self.model is None:
                return None

        height, width = frame_bgr.shape[:2]

        try:
            # Resize for efficient depth processing
            small_frame = cv2.resize(frame_bgr, (518, 518))
            rgb = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            image = Image.fromarray(rgb)

            inputs = self.processor(images=image, return_tensors="pt")
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model(**inputs)
                predicted_depth = outputs.predicted_depth

                # Interpolate to original frame resolution
                predicted_depth = torch.nn.functional.interpolate(
                    predicted_depth.unsqueeze(1),
                    size=(height, width),
                    mode="bicubic",
                    align_corners=False
                )

                depth_map = predicted_depth[0, 0].detach().cpu().numpy()

            self.latest_depth_map = depth_map
            return depth_map

        except Exception as e:
            print(f"[AURA DEPTH ERROR] Depth inference failed: {e}")
            return None

    def get_object_distance(self, depth_map, bbox):
        """
        Extract physical distance in meters for a bounding box.
        Applies central subregion cropping (insetting by 20% to avoid boundary edges)
        and invalid-depth rejection.

        Parameters
        ----------
        depth_map : np.ndarray
            2D array of depth measurements.
        bbox : tuple
            (x1, y1, x2, y2)

        Returns
        -------
        float or None:
            Estimated distance in meters, or None if unreliable/invalid.
        """
        if depth_map is None or depth_map.size == 0 or bbox is None:
            return None

        height, width = depth_map.shape[:2]
        x1, y1, x2, y2 = bbox

        x1 = max(0, min(int(x1), width - 1))
        x2 = max(0, min(int(x2), width))
        y1 = max(0, min(int(y1), height - 1))
        y2 = max(0, min(int(y2), height))

        if x2 <= x1 or y2 <= y1:
            return None

        box_w = x2 - x1
        box_h = y2 - y1

        # Central 60% region to reject background contamination
        cx1 = int(x1 + box_w * 0.20)
        cx2 = int(x2 - box_w * 0.20)
        cy1 = int(y1 + box_h * 0.20)
        cy2 = int(y2 - box_h * 0.20)

        if cx2 <= cx1:
            cx1, cx2 = x1, x2
        if cy2 <= cy1:
            cy1, cy2 = y1, y2

        crop = depth_map[cy1:cy2, cx1:cx2]
        if crop.size == 0:
            return None

        # Filter out NaN, Inf, non-positive, or unrealistic values
        valid = crop[np.isfinite(crop)]
        valid = valid[valid > 0]

        # Require that at least 25% of ROI pixels are valid
        if valid.size < max(5, int(0.25 * crop.size)):
            return None

        # Check bounds [MIN_VALID_DISTANCE, MAX_VALID_DISTANCE]
        median_val = float(np.median(valid))
        if median_val < MIN_VALID_DISTANCE or median_val > MAX_VALID_DISTANCE:
            return None

        return round(median_val, 2)

    def get_object_depth(self, track_id, bbox, depth_map=None, update_history=True):
        """
        Calculate raw and smoothed stable depth for a tracked object.
        """
        dm = depth_map if depth_map is not None else self.latest_depth_map
        raw_depth = self.get_object_distance(dm, bbox)

        if raw_depth is None:
            # Retain last stable depth if available, or return None
            history = self.depth_histories[track_id]
            stable_depth = float(np.median(history)) if len(history) > 0 else None
            return {
                "raw_depth": None,
                "stable_depth": stable_depth,
                "is_valid": False
            }

        if update_history:
            self.depth_histories[track_id].append(raw_depth)

        history = self.depth_histories[track_id]
        stable_depth = round(float(np.median(history)), 2)

        return {
            "raw_depth": raw_depth,
            "stable_depth": stable_depth,
            "is_valid": True
        }

    def clear_track(self, track_id):
        self.depth_histories.pop(track_id, None)


# Backward compatibility alias
DepthEstimator = MetricDepthEstimator