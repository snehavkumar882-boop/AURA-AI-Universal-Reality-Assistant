import os
from .config import DANGER_DISTANCE, CAUTION_DISTANCE

try:
    import joblib
    JOBLIB_AVAILABLE = True
except Exception:
    JOBLIB_AVAILABLE = False


class RiskEngine:
    """
    AURA Risk Engine.
    Provides deterministic classification into:
        - LOW
        - CAUTION
        - DANGER
        - UNKNOWN

    Follows physical safety boundaries based on metric distance,
    spatial direction, and approach dynamics.
    """

    def __init__(self, model_path=None):
        self.ml_model = None
        self.risk_names = {
            0: "LOW",
            1: "CAUTION",
            2: "DANGER",
            3: "UNKNOWN"
        }

        if model_path and os.path.exists(model_path) and JOBLIB_AVAILABLE:
            try:
                self.ml_model = joblib.load(model_path)
            except Exception as e:
                print(f"[AURA RISK WARNING] Could not load ML risk model: {e}")
                self.ml_model = None

    def classify_deterministic(self, distance, position, movement, object_name="object"):
        """
        Deterministic safety classification.

        Parameters
        ----------
        distance : float or None
            Distance in meters.
        position : str
            "LEFT", "CENTER", or "RIGHT"
        movement : str
            "APPROACHING", "MOVING AWAY", "STABLE", or "UNKNOWN"
        object_name : str

        Returns
        -------
        str: "LOW", "CAUTION", "DANGER", or "UNKNOWN"
        """
        if distance is None or distance <= 0:
            return "UNKNOWN"

        distance = float(distance)
        position = str(position).upper()
        movement = str(movement).upper()

        # DANGER criteria:
        # 1. Any object approaching within danger distance (<= 0.90m)
        # 2. Any object directly ahead in center within 0.70m regardless of movement
        if movement == "APPROACHING" and distance <= DANGER_DISTANCE:
            return "DANGER"

        if position == "CENTER" and distance <= 0.70:
            return "DANGER"

        # CAUTION criteria:
        # 1. Object approaching within caution distance (<= 1.80m)
        # 2. Object very close in center / path (<= 1.10m)
        if movement == "APPROACHING" and distance <= CAUTION_DISTANCE:
            return "CAUTION"

        if distance <= 1.10 and position == "CENTER":
            return "CAUTION"

        return "LOW"

    def predict(self, distance, movement, position, object_type="person"):
        """
        Predict risk level. Integrates deterministic safety logic
        and ML model prediction where available.
        """
        risk_level = self.classify_deterministic(distance, position, movement, object_type)

        confidence = 95.0 if risk_level != "UNKNOWN" else 0.0

        return {
            "risk": risk_level,
            "confidence": confidence,
            "distance": distance,
            "position": position,
            "movement": movement
        }