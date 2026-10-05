import joblib


class RiskEngine:
    """
    AURA ML Risk Engine.

    Converts environmental and object information into
    a LOW / MEDIUM / HIGH risk prediction.
    """

    def __init__(
        self,
        model_path="aura_risk_model.pkl"
    ):
        print("Loading AURA ML Risk Model...")

        self.model = joblib.load(
            model_path
        )

        self.risk_names = {
            0: "LOW",
            1: "MEDIUM",
            2: "HIGH"
        }

    def predict(
        self,
        stable_depth,
        movement,
        position,
        object_type
    ):
        """
        Predict the risk level for an object.

        Features used by the trained AURA model:

            stable_depth
            movement_code
            position_code
            object_code
        """

        movement_codes = {
            "STABLE": 0,
            "APPROACHING": 1,
            "MOVING AWAY": 2
        }

        position_codes = {
            "LEFT": 0,
            "CENTER": 1,
            "RIGHT": 2
        }

        if object_type == "person":
            object_code = 0
        else:
            object_code = 1

        movement_code = movement_codes[
            movement
        ]

        position_code = position_codes[
            position
        ]

        features = [[
            stable_depth,
            movement_code,
            position_code,
            object_code
        ]]

        prediction = self.model.predict(
            features
        )[0]

        probabilities = (
            self.model.predict_proba(
                features
            )[0]
        )

        risk_level = self.risk_names[
            prediction
        ]

        confidence = (
            max(probabilities) * 100
        )

        return {
            "risk": risk_level,
            "confidence": confidence,
            "prediction": int(prediction),
            "probabilities": probabilities
        }

    def get_risk_name(self, prediction):
        """
        Convert numerical prediction into
        a human-readable risk label.
        """

        return self.risk_names[
            prediction
        ]