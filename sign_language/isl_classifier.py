import os
import numpy as np
from .preprocessing import LandmarkPreprocessor


class ISLClassifier:
    """
    Indian Sign Language (ISL) Static Gesture and Sign Classifier.

    Scope:
    - Bounded specifically to Indian Sign Language (ISL) isolated signs and fingerspelling.
    - Continuous multi-word sign sequence translation requires continuous sequence dataset weights
      and is flagged as a documented prerequisite.
    """

    def __init__(self, confidence_threshold=0.65, model_path=None):
        self.confidence_threshold = confidence_threshold
        self.external_model = None
        self.model_path = model_path

        if model_path and os.path.exists(model_path):
            self.load_model(model_path)

    def load_model(self, model_path):
        """
        Load an external trained model for ISL classification.
        Supports PyTorch (.pt, .pth) or Scikit-learn (.pkl, .joblib).
        """
        self.model_path = model_path
        try:
            if model_path.endswith((".pt", ".pth")):
                import torch
                self.external_model = torch.load(model_path, map_location="cpu")
                print(f"[AURA ISL] Loaded PyTorch ISL model from {model_path}")
            elif model_path.endswith((".pkl", ".joblib")):
                import joblib
                self.external_model = joblib.load(model_path)
                print(f"[AURA ISL] Loaded Joblib ISL model from {model_path}")
        except Exception as e:
            print(f"[AURA ISL WARNING] Failed to load external model from {model_path}: {e}")
            self.external_model = None

    def classify(self, landmarks):
        """
        Classify Indian Sign Language (ISL) gesture from 21 hand landmarks.

        Parameters
        ----------
        landmarks : list or np.ndarray of shape (21, 2)

        Returns
        -------
        dict:
            {
                "sign": str,
                "confidence": float,
                "is_known": bool,
                "details": dict
            }
        """
        if landmarks is None or len(landmarks) < 21:
            return {
                "sign": "UNKNOWN",
                "confidence": 0.0,
                "is_known": False,
                "details": {}
            }

        # If external trained model is provided, use it for inference
        if self.external_model is not None:
            return self._predict_with_external_model(landmarks)

        # Fallback to deterministic geometric ISL feature classification
        return self._classify_geometric(landmarks)

    def _predict_with_external_model(self, landmarks):
        try:
            feat = LandmarkPreprocessor.extract_feature_vector(landmarks).reshape(1, -1)
            # Scikit-learn style
            if hasattr(self.external_model, "predict_proba"):
                probs = self.external_model.predict_proba(feat)[0]
                pred_idx = int(np.argmax(probs))
                conf = float(probs[pred_idx])
                classes = getattr(self.external_model, "classes_", [])
                label = str(classes[pred_idx]) if len(classes) > pred_idx else f"SIGN_{pred_idx}"
                if conf < self.confidence_threshold:
                    return {"sign": "UNKNOWN", "confidence": conf, "is_known": False, "details": {}}
                return {"sign": label, "confidence": conf, "is_known": True, "details": {}}
        except Exception as e:
            print(f"[AURA ISL MODEL INFERENCE ERROR] {e}")

        return self._classify_geometric(landmarks)

    def _classify_geometric(self, landmarks):
        """
        Deterministic geometric rule-based classifier for standard Indian Sign Language gestures.
        """
        norm_pts = LandmarkPreprocessor.normalize_landmarks(landmarks)
        states = LandmarkPreprocessor.extract_finger_states(landmarks)

        t = states["thumb"]
        i = states["index"]
        m = states["middle"]
        r = states["ring"]
        p = states["pinky"]

        num_extended = sum([t, i, m, r, p])

        # Distances between specific landmarks for precision
        thumb_index_dist = np.linalg.norm(norm_pts[4] - norm_pts[8])
        index_middle_dist = np.linalg.norm(norm_pts[8] - norm_pts[12])

        sign = "UNKNOWN"
        conf = 0.50

        # 1. HELLO / OPEN PALM / FIVE: All 5 fingers extended
        if t and i and m and r and p:
            sign = "HELLO"
            conf = 0.95

        # 2. FIST / S: All fingers closed
        elif not t and not i and not m and not r and not p:
            sign = "FIST"
            conf = 0.92

        # 3. YES / THUMBS UP: Only thumb extended upward
        elif t and not i and not m and not r and not p:
            # Check thumb tip y is higher (smaller y) than wrist
            if norm_pts[4][1] < norm_pts[0][1]:
                sign = "YES"
                conf = 0.94
            else:
                sign = "THUMB"
                conf = 0.70

        # 4. POINTING / 1 / D: Only index finger extended
        elif not t and i and not m and not r and not p:
            sign = "POINTING"
            conf = 0.93

        # 5. PEACE / V / 2: Index and middle extended, separated
        elif not t and i and m and not r and not p:
            if index_middle_dist > 0.15:
                sign = "V"
                conf = 0.93
            else:
                sign = "U"
                conf = 0.85

        # 6. W / WATER / 3: Index, middle, and ring extended
        elif not t and i and m and r and not p:
            sign = "WATER"
            conf = 0.91

        # 7. L: Thumb and index extended at roughly 90 degrees
        elif t and i and not m and not r and not p:
            sign = "L"
            conf = 0.92

        # 8. Y: Thumb and pinky extended, middle three folded
        elif t and not i and not m and not r and p:
            sign = "Y"
            conf = 0.91

        # 9. OK: Index and thumb close together forming a circle, other 3 extended
        elif thumb_index_dist < 0.20 and m and r and p:
            sign = "OK"
            conf = 0.92

        # 10. STOP / FLAT PALM: 4 fingers extended, thumb tucked
        elif not t and i and m and r and p:
            sign = "STOP"
            conf = 0.90

        # 11. C: Curved hand where thumb and index have moderate curved gap
        elif 0.20 < thumb_index_dist < 0.60 and num_extended in (2, 3, 4):
            sign = "C"
            conf = 0.75

        # Confidence rejection threshold
        is_known = (sign != "UNKNOWN" and conf >= self.confidence_threshold)

        if not is_known:
            sign = "UNKNOWN"

        return {
            "sign": sign,
            "confidence": conf if is_known else 0.0,
            "is_known": is_known,
            "details": {
                "extended_count": num_extended,
                "finger_states": states
            }
        }
