import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

import joblib


# ==========================================
# AURA ML RISK MODEL
# ==========================================

print("==========================================")
print("AURA ML RISK MODEL - IMPROVED")
print("==========================================")


# ==========================================
# ENCODING
# ==========================================
#
# Movement:
# STABLE       = 0
# APPROACHING  = 1
# MOVING AWAY  = 2
#
# Position:
# LEFT         = 0
# CENTER       = 1
# RIGHT        = 2
#
# Object:
# PERSON       = 0
# OTHER        = 1
#
# Risk:
# LOW          = 0
# MEDIUM       = 1
# HIGH         = 2
#
# Features:
# [depth, movement, position, object_type, risk]


# ==========================================
# TRAINING DATA
# ==========================================

data = np.array([

    # ==================================================
    # LOW RISK
    # ==================================================

    # Far + stable
    [180, 0, 0, 0, 0],
    [175, 0, 1, 0, 0],
    [170, 0, 2, 0, 0],
    [165, 0, 0, 0, 0],
    [160, 0, 2, 0, 0],

    # Far + moving away
    [180, 2, 0, 0, 0],
    [175, 2, 1, 0, 0],
    [170, 2, 2, 0, 0],
    [160, 2, 0, 0, 0],
    [155, 2, 2, 0, 0],

    # Far + approaching
    [180, 1, 0, 0, 0],
    [175, 1, 2, 0, 0],
    [165, 1, 0, 0, 0],
    [160, 1, 2, 0, 0],

    # Far other objects
    [180, 0, 1, 1, 0],
    [170, 2, 0, 1, 0],
    [165, 2, 2, 1, 0],


    # ==================================================
    # MEDIUM RISK
    # ==================================================

    # Medium + stable
    [140, 0, 0, 0, 1],
    [135, 0, 1, 0, 1],
    [130, 0, 2, 0, 1],
    [125, 0, 0, 0, 1],
    [120, 0, 2, 0, 1],

    # Medium + approaching
    [140, 1, 0, 0, 1],
    [135, 1, 2, 0, 1],
    [130, 1, 0, 0, 1],
    [125, 1, 2, 0, 1],

    # Medium + approaching center
    [140, 1, 1, 0, 1],
    [130, 1, 1, 0, 1],
    [120, 1, 1, 0, 1],

    # Medium + moving away
    [140, 2, 0, 0, 1],
    [130, 2, 1, 0, 1],
    [120, 2, 2, 0, 1],

    # Medium other objects
    [135, 0, 1, 1, 1],
    [125, 1, 1, 1, 1],


    # ==================================================
    # HIGH RISK
    # ==================================================

    # Close + approaching
    [95, 1, 0, 0, 2],
    [90, 1, 1, 0, 2],
    [85, 1, 2, 0, 2],
    [80, 1, 0, 0, 2],
    [75, 1, 1, 0, 2],
    [70, 1, 2, 0, 2],

    # Very close + approaching
    [65, 1, 1, 0, 2],
    [60, 1, 1, 0, 2],
    [55, 1, 1, 0, 2],

    # Close center approaching
    [95, 1, 1, 0, 2],
    [90, 1, 1, 0, 2],
    [85, 1, 1, 0, 2],

    # Close dangerous object approaching
    [85, 1, 1, 1, 2],
    [75, 1, 1, 1, 2],
    [65, 1, 1, 1, 2],


    # ==================================================
    # IMPORTANT: MOVING AWAY
    # ==================================================
    #
    # These examples teach the model that
    # approaching and moving away are NOT equivalent.
    #
    # Close + moving away should generally be
    # LOW or MEDIUM, NOT automatically HIGH.

    # Close + moving away + LEFT
    [95, 2, 0, 0, 1],
    [90, 2, 0, 0, 1],
    [85, 2, 0, 0, 1],
    [80, 2, 0, 0, 1],

    # Close + moving away + RIGHT
    [95, 2, 2, 0, 1],
    [90, 2, 2, 0, 1],
    [85, 2, 2, 0, 1],
    [80, 2, 2, 0, 1],

    # Close + moving away + CENTER
    # Still potentially concerning because
    # the object is very close.
    [95, 2, 1, 0, 1],
    [90, 2, 1, 0, 1],
    [85, 2, 1, 0, 1],

])


# ==========================================
# FEATURES / LABELS
# ==========================================

X = data[:, :4]

y = data[:, 4]


print()
print("Dataset size:", len(data))
print("Features:", X.shape)
print("Labels:", y.shape)


# ==========================================
# TRAIN / TEST SPLIT
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.25,
    random_state=42,
    stratify=y
)


print()
print("Training samples:", len(X_train))
print("Testing samples:", len(X_test))


# ==========================================
# RANDOM FOREST
# ==========================================

model = RandomForestClassifier(
    n_estimators=200,
    max_depth=8,
    min_samples_leaf=2,
    random_state=42
)


print()
print("Training ML model...")


model.fit(
    X_train,
    y_train
)


print("Training complete.")


# ==========================================
# TEST
# ==========================================

y_pred = model.predict(
    X_test
)


# ==========================================
# ACCURACY
# ==========================================

accuracy = accuracy_score(
    y_test,
    y_pred
)


print()
print("==========================================")
print("MODEL ACCURACY")
print("==========================================")


print(
    f"Accuracy: {accuracy * 100:.2f}%"
)


# ==========================================
# CLASSIFICATION REPORT
# ==========================================

print()
print("==========================================")
print("CLASSIFICATION REPORT")
print("==========================================")


print(
    classification_report(
        y_test,
        y_pred,
        target_names=[
            "LOW",
            "MEDIUM",
            "HIGH"
        ],
        zero_division=0
    )
)


# ==========================================
# CONFUSION MATRIX
# ==========================================

print()
print("==========================================")
print("CONFUSION MATRIX")
print("==========================================")


cm = confusion_matrix(
    y_test,
    y_pred
)


print(cm)


# ==========================================
# FEATURE IMPORTANCE
# ==========================================

print()
print("==========================================")
print("FEATURE IMPORTANCE")
print("==========================================")


feature_names = [
    "Depth",
    "Movement",
    "Position",
    "Object Type"
]


for name, importance in zip(
    feature_names,
    model.feature_importances_
):

    print(
        f"{name:15s}: "
        f"{importance:.3f}"
    )


# ==========================================
# SAVE MODEL
# ==========================================

model_file = "aura_risk_model.pkl"


joblib.dump(
    model,
    model_file
)


print()
print("==========================================")
print("MODEL SAVED")
print("==========================================")


print(
    f"Saved as: {model_file}"
)


# ==========================================
# TEST CASES
# ==========================================

print()
print("==========================================")
print("IMPORTANT TEST PREDICTIONS")
print("==========================================")


risk_names = {
    0: "LOW",
    1: "MEDIUM",
    2: "HIGH"
}


test_cases = [

    # ----------------------------------
    # FAR + STABLE
    # ----------------------------------

    ("Far + Stable + Left",
     [170, 0, 0, 0]),

    # ----------------------------------
    # FAR + APPROACHING
    # ----------------------------------

    ("Far + Approaching + Left",
     [170, 1, 0, 0]),

    # ----------------------------------
    # MEDIUM + APPROACHING
    # ----------------------------------

    ("Medium + Approaching + Center",
     [125, 1, 1, 0]),

    # ----------------------------------
    # CLOSE + APPROACHING + CENTER
    # ----------------------------------

    ("Close + Approaching + Center",
     [80, 1, 1, 0]),

    # ----------------------------------
    # CLOSE + MOVING AWAY
    # ----------------------------------

    ("Close + Moving Away + Left",
     [80, 2, 0, 0]),

    ("Close + Moving Away + Center",
     [80, 2, 1, 0]),

    # ----------------------------------
    # FAR + MOVING AWAY
    # ----------------------------------

    ("Far + Moving Away",
     [170, 2, 1, 0]),
]


for description, features in test_cases:

    prediction = model.predict(
        [features]
    )[0]

    probabilities = model.predict_proba(
        [features]
    )[0]

    confidence = max(
        probabilities
    ) * 100


    print()
    print(description)

    print(
        "Features:",
        features
    )

    print(
        "Prediction:",
        risk_names[prediction]
    )

    print(
        f"Confidence: {confidence:.2f}%"
    )


print()
print("==========================================")
print("AURA ML MODEL READY")
print("==========================================")