#!/usr/bin/env python3
"""
AURA ISL Model Trainer
Trains an Indian Sign Language (ISL) gesture classifier from landmark features
and saves the trained model to models/isl_model.pkl.
Compatible with scikit-learn or native NumPy softmax centroid classifier.
"""

import argparse
import json
import os
import pickle
import sys
import numpy as np

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sign_language.isl_classifier import CentroidProbaClassifier
from training.record_signs import generate_synthetic_samples, SUPPORTED_SIGNS


def train_model(dataset_path="training/data/signs_dataset.json", output_path="models/isl_model.pkl"):
    print(f"[AURA TRAINER] Loading dataset from {dataset_path}...")

    # If dataset doesn't exist, generate synthetic dataset
    if not os.path.exists(dataset_path):
        print(f"[AURA TRAINER] Dataset not found at {dataset_path}. Generating synthetic dataset...")
        os.makedirs(os.path.dirname(dataset_path), exist_ok=True)
        synthetic_data = []
        for s in SUPPORTED_SIGNS:
            synthetic_data.extend(generate_synthetic_samples(s, count=60))
        with open(dataset_path, "w") as f:
            json.dump(synthetic_data, f, indent=2)
        print(f"[AURA TRAINER] Created synthetic dataset with {len(synthetic_data)} samples.")

    with open(dataset_path, "r") as f:
        data = json.load(f)

    if not data:
        raise ValueError(f"Dataset at {dataset_path} is empty.")

    X = np.array([d["features"] for d in data], dtype=float)
    y = [d["sign"] for d in data]

    print(f"[AURA TRAINER] Training on {len(X)} samples across {len(set(y))} unique sign classes...")

    # Attempt scikit-learn first
    model = None
    try:
        from sklearn.ensemble import RandomForestClassifier
        print("[AURA TRAINER] Using Scikit-Learn RandomForestClassifier...")
        model = RandomForestClassifier(n_estimators=60, random_state=42)
        model.fit(X, y)
    except ImportError:
        print("[AURA TRAINER] Scikit-Learn not installed. Using native CentroidProbaClassifier...")
        model = CentroidProbaClassifier(gamma=3.0)
        model.fit(X, y)

    # Validate on training data
    preds = model.predict(X)
    acc = np.mean(preds == np.array(y)) * 100.0
    print(f"[AURA TRAINER] Training Accuracy: {acc:.2f}% across classes: {list(model.classes_)}")

    # Save model
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        pickle.dump(model, f)

    print(f"[AURA TRAINER] Model successfully saved to {output_path} ({os.path.getsize(output_path)} bytes).")
    return model


def main():
    parser = argparse.ArgumentParser(description="AURA ISL Model Trainer")
    parser.add_argument("--data", type=str, default="training/data/signs_dataset.json", help="Dataset path")
    parser.add_argument("--output", type=str, default="models/isl_model.pkl", help="Output model pickle path")
    args = parser.parse_args()

    train_model(args.data, args.output)


if __name__ == "__main__":
    main()
