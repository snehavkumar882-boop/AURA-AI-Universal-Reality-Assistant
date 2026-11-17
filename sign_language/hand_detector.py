import cv2
import numpy as np


class HandDetector:
    """
    OpenCV-based Hand Detection and Landmark Extractor.
    Extracts 21 hand keypoints and bounding boxes from camera frames.
    Works natively on standard OpenCV/NumPy without requiring external proprietary binaries.
    """

    def __init__(self, min_area=3000, max_area=150000):
        self.min_area = min_area
        self.max_area = max_area

    def detect_hand(self, frame_bgr):
        """
        Detect hand in frame using skin color segmentation and contour analysis.

        Parameters
        ----------
        frame_bgr : np.ndarray
            OpenCV BGR image.

        Returns
        -------
        dict or None:
            {
                "bbox": (x1, y1, x2, y2),
                "landmarks": np.ndarray (21, 2),
                "contour": np.ndarray,
                "center": (cx, cy)
            }
        """
        if frame_bgr is None or frame_bgr.size == 0:
            return None

        # Convert to YCrCb for skin tone isolation
        ycrcb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2YCrCb)
        lower_skin = np.array([0, 133, 77], dtype=np.uint8)
        upper_skin = np.array([255, 173, 127], dtype=np.uint8)
        mask = cv2.inRange(ycrcb, lower_skin, upper_skin)

        # Morphological smoothing to remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
        mask = cv2.dilate(mask, kernel, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None

        # Select largest valid contour
        valid_contours = [c for c in contours if self.min_area <= cv2.contourArea(c) <= self.max_area]
        if not valid_contours:
            return None

        hand_contour = max(valid_contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(hand_contour)
        bbox = (x, y, x + w, y + h)

        # Moments for palm centroid
        M = cv2.moments(hand_contour)
        if M["m00"] != 0:
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
        else:
            cx = x + w // 2
            cy = y + h // 2

        # Extract landmarks from contour, convex hull, and defects
        landmarks = self._extract_landmarks_from_contour(hand_contour, (cx, cy), bbox)

        return {
            "bbox": bbox,
            "landmarks": landmarks,
            "contour": hand_contour,
            "center": (cx, cy)
        }

    def _extract_landmarks_from_contour(self, contour, center, bbox):
        """
        Synthesize standard 21 keypoint structure from contour geometry,
        convex hull fingertips, and palm center.
        """
        x1, y1, x2, y2 = bbox
        cx, cy = center
        h = y2 - y1

        # Base wrist is at bottom of bounding box near centroid x
        wrist = np.array([cx, y2], dtype=float)

        # Convex hull for fingertip candidates
        hull = cv2.convexHull(contour, returnPoints=True)
        # Sort hull points by angle / position from left to right
        pts = [p[0] for p in hull if p[0][1] < cy + (h * 0.2)]

        if len(pts) >= 5:
            # Sort horizontally (left to right across hand)
            pts = sorted(pts, key=lambda p: p[0])
            # Sample 5 fingertips
            indices = np.linspace(0, len(pts) - 1, 5, dtype=int)
            fingertips = [pts[i] for i in indices]
        else:
            # Fallback geometric distribution
            fingertips = [
                np.array([x1 + 0.15 * (x2 - x1), y1 + 0.35 * h]),  # Thumb
                np.array([x1 + 0.35 * (x2 - x1), y1]),              # Index
                np.array([x1 + 0.52 * (x2 - x1), y1 - 0.05 * h]),   # Middle
                np.array([x1 + 0.70 * (x2 - x1), y1 + 0.05 * h]),   # Ring
                np.array([x1 + 0.88 * (x2 - x1), y1 + 0.25 * h]),   # Pinky
            ]

        landmarks = np.zeros((21, 2), dtype=float)
        landmarks[0] = wrist

        # Interpolate joints between wrist, MCP, PIP, DIP, and tip for each finger
        mcp_y = cy + (h * 0.1)
        for f_idx, tip in enumerate(fingertips):
            base_idx = 1 + f_idx * 4
            tip_arr = np.array(tip, dtype=float)

            # MCP base
            mcp_x = wrist[0] + (tip_arr[0] - wrist[0]) * 0.55
            mcp = np.array([mcp_x, mcp_y], dtype=float)

            # PIP and DIP intermediate joints
            pip = mcp + (tip_arr - mcp) * 0.45
            dip = mcp + (tip_arr - mcp) * 0.75

            landmarks[base_idx] = mcp
            landmarks[base_idx + 1] = pip
            landmarks[base_idx + 2] = dip
            landmarks[base_idx + 3] = tip_arr

        return landmarks

    def draw_landmarks(self, frame_bgr, hand_data):
        """
        Draw hand skeleton, bounding box, and landmarks on frame.
        """
        if frame_bgr is None or hand_data is None:
            return frame_bgr

        annotated = frame_bgr.copy()
        x1, y1, x2, y2 = hand_data["bbox"]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 128), 2)

        pts = hand_data["landmarks"].astype(int)

        # Draw bones
        finger_chains = [
            [0, 1, 2, 3, 4],       # Thumb
            [0, 5, 6, 7, 8],       # Index
            [0, 9, 10, 11, 12],    # Middle
            [0, 13, 14, 15, 16],   # Ring
            [0, 17, 18, 19, 20]    # Pinky
        ]

        for chain in finger_chains:
            for i in range(len(chain) - 1):
                p1 = tuple(pts[chain[i]])
                p2 = tuple(pts[chain[i + 1]])
                cv2.line(annotated, p1, p2, (255, 200, 0), 2)

        # Draw joints
        for idx, (x, y) in enumerate(pts):
            color = (0, 0, 255) if idx in (4, 8, 12, 16, 20) else (0, 255, 0)
            radius = 4 if idx in (4, 8, 12, 16, 20) else 3
            cv2.circle(annotated, (x, y), radius, color, -1)

        return annotated
