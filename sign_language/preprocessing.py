import numpy as np


class LandmarkPreprocessor:
    """
    Indian Sign Language (ISL) Landmark Feature Preprocessor.
    Normalizes hand keypoints for translation, scale, and orientation invariance.
    """

    @staticmethod
    def normalize_landmarks(landmarks):
        """
        Normalize 21 hand landmarks relative to the wrist (landmark 0)
        and scale by the palm size (distance from wrist to middle MCP landmark 9).

        Parameters
        ----------
        landmarks : list of (x, y) or np.ndarray of shape (21, 2)

        Returns
        -------
        np.ndarray of shape (21, 2):
            Normalized landmarks with wrist at (0, 0) and unit palm scale.
        """
        pts = np.array(landmarks, dtype=float)
        if pts.shape[0] != 21:
            return pts

        # 1. Translation invariance: shift wrist (point 0) to origin
        wrist = pts[0].copy()
        shifted = pts - wrist

        # 2. Scale invariance: normalize by distance between wrist (0) and middle MCP (9)
        palm_size = np.linalg.norm(shifted[9])
        if palm_size < 1e-6:
            # Fallback to bounding box diagonal
            min_pt = np.min(shifted, axis=0)
            max_pt = np.max(shifted, axis=0)
            palm_size = np.linalg.norm(max_pt - min_pt)

        if palm_size > 1e-6:
            normalized = shifted / palm_size
        else:
            normalized = shifted

        return normalized

    @staticmethod
    def extract_finger_states(landmarks):
        """
        Determine whether each of the 5 fingers is EXTENDED or FOLDED.

        Landmark indices:
            Thumb:  Tip 4,  IP 3,  MCP 2
            Index:  Tip 8,  PIP 6, MCP 5
            Middle: Tip 12, PIP 10, MCP 9
            Ring:   Tip 16, PIP 14, MCP 13
            Pinky:  Tip 20, PIP 18, MCP 17
            Wrist:  0

        Returns
        -------
        dict:
            {
                "thumb": bool,
                "index": bool,
                "middle": bool,
                "ring": bool,
                "pinky": bool
            }
        """
        pts = np.array(landmarks, dtype=float)
        if len(pts) < 21:
            return {f: False for f in ["thumb", "index", "middle", "ring", "pinky"]}

        wrist = pts[0]

        # For fingers 1-4 (Index, Middle, Ring, Pinky):
        # A finger is extended if its tip is further from the wrist than its PIP joint
        index_ext = np.linalg.norm(pts[8] - wrist) > np.linalg.norm(pts[6] - wrist)
        middle_ext = np.linalg.norm(pts[12] - wrist) > np.linalg.norm(pts[10] - wrist)
        ring_ext = np.linalg.norm(pts[16] - wrist) > np.linalg.norm(pts[14] - wrist)
        pinky_ext = np.linalg.norm(pts[20] - wrist) > np.linalg.norm(pts[18] - wrist)

        # For Thumb:
        # Thumb is extended if distance between tip (4) and pinky MCP (17)
        # is greater than the thumb MCP base (2) to pinky MCP (17)
        thumb_ext = np.linalg.norm(pts[4] - pts[17]) > np.linalg.norm(pts[2] - pts[17])

        return {
            "thumb": bool(thumb_ext),
            "index": bool(index_ext),
            "middle": bool(middle_ext),
            "ring": bool(ring_ext),
            "pinky": bool(pinky_ext)
        }

    @staticmethod
    def extract_feature_vector(landmarks):
        """
        Convert 21 landmarks into a 47-dimensional feature vector for ML classifiers:
        - 42 normalized coordinates (21 * 2)
        - 5 binary finger extension states
        """
        norm_pts = LandmarkPreprocessor.normalize_landmarks(landmarks)
        coords = norm_pts.flatten()
        states = LandmarkPreprocessor.extract_finger_states(landmarks)
        states_vec = np.array([
            1.0 if states[f] else 0.0
            for f in ["thumb", "index", "middle", "ring", "pinky"]
        ])
        return np.concatenate([coords, states_vec])
