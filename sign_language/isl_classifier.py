from collections import Counter, deque
import os
import numpy as np
from .preprocessing import LandmarkPreprocessor


class CentroidProbaClassifier:
    """
    High-performance NumPy-based RBF Softmax Centroid Classifier.
    Implements standard Scikit-learn estimator interface (classes_, predict_proba, predict).
    Works natively on standard Python without requiring external binary dependencies.
    """

    def __init__(self, gamma=2.5):
        self.gamma = gamma
        self.classes_ = []
        self.centroids = {}

    def fit(self, X, y):
        self.classes_ = sorted(list(set(y)))
        self.centroids = {}
        for c in self.classes_:
            class_samples = [X[i] for i, label in enumerate(y) if label == c]
            self.centroids[c] = np.mean(class_samples, axis=0)
        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        if X.ndim == 1:
            X = X.reshape(1, -1)

        probas = []
        for row in X:
            scores = []
            for c in self.classes_:
                centroid = self.centroids[c]
                dist_sq = np.sum((row - centroid) ** 2)
                scores.append(-self.gamma * dist_sq)

            scores = np.array(scores)
            scores -= np.max(scores)
            exp_scores = np.exp(scores)
            probs = exp_scores / np.sum(exp_scores)
            probas.append(probs)

        return np.array(probas)

    def predict(self, X):
        probas = self.predict_proba(X)
        return np.array([self.classes_[i] for i in np.argmax(probas, axis=1)])


class ISLClassifier:
    """
    Indian Sign Language (ISL) Static Gesture and Sign Classifier.

    Scope:
    - Bounded specifically to Indian Sign Language (ISL) isolated signs and fingerspelling.
    - Continuous multi-word sign sequence translation requires continuous sequence dataset weights
      and is flagged as a documented prerequisite.
    """

    def __init__(self, confidence_threshold=0.65, model_path=None, smoothing_window=5):
        self.confidence_threshold = confidence_threshold
        self.external_model = None
        self.smoothing_window = smoothing_window
        self.history = deque(maxlen=smoothing_window)

        if model_path is None:
            default_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "isl_model.pkl"))
            if os.path.exists(default_path) and os.environ.get("AURA_USE_ISL_MODEL") == "1":
                model_path = default_path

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
                try:
                    import joblib
                    self.external_model = joblib.load(model_path)
                    print(f"[AURA ISL] Loaded Joblib ISL model from {model_path}")
                except Exception:
                    import pickle
                    with open(model_path, "rb") as f:
                        self.external_model = pickle.load(f)
                    print(f"[AURA ISL] Loaded Pickle ISL model from {model_path}")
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
            raw_result = self._predict_with_external_model(landmarks)
        else:
            # Fallback to deterministic geometric ISL feature classification
            raw_result = self._classify_geometric(landmarks)

        # Apply temporal smoothing via majority voting over recent frames
        self.history.append((raw_result["sign"], raw_result["confidence"]))
        signs = [s for s, c in self.history]
        counts = Counter(signs)
        top_sign, top_count = counts.most_common(1)[0]
        # In ties or transitions, favor latest detection unless previous has strict majority
        if top_count > len(self.history) // 2:
            most_common_sign = top_sign
        else:
            most_common_sign = raw_result["sign"]

        confs = [c for s, c in self.history if s == most_common_sign]
        smoothed_conf = float(np.mean(confs)) if confs else raw_result["confidence"]

        is_known = (most_common_sign != "UNKNOWN" and smoothed_conf >= self.confidence_threshold)
        return {
            "sign": most_common_sign if is_known else "UNKNOWN",
            "confidence": round(smoothed_conf, 2) if is_known else 0.0,
            "is_known": is_known,
            "details": raw_result.get("details", {})
        }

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
                    return self._classify_geometric(landmarks)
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

        # 8b. I LOVE YOU: Thumb, index, and pinky extended, middle and ring folded
        elif t and i and not m and not r and p:
            sign = "I LOVE YOU"
            conf = 0.94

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
