#!/usr/bin/env python3
"""
AURA ISL Dataset Recorder
Records normalized landmark samples from a webcam or generates synthetic landmark data
for Indian Sign Language (ISL) gestures. Saves samples in JSON format for training.
"""

import argparse
import json
import os
import sys
import time
import cv2
import numpy as np

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sign_language.hand_detector import HandDetector
from sign_language.preprocessing import LandmarkPreprocessor


SUPPORTED_SIGNS = [
    "HELLO", "STOP", "YES", "FIST", "POINTING",
    "L", "V", "Y", "WATER", "OK", "I LOVE YOU"
]


def generate_synthetic_samples(sign, count=50):
    """Generate realistic normalized landmark feature vectors for a given sign."""
    samples = []
    # Base canonical templates for 21 keypoints (x, y) normalized to wrist (0, 0)
    base_templates = {
        "HELLO": np.array([
            [0.0, 0.0],
            [-0.15, -0.1], [-0.25, -0.2], [-0.35, -0.3], [-0.45, -0.4],
            [-0.1, -0.3], [-0.15, -0.5], [-0.18, -0.7], [-0.2, -0.9],
            [0.0, -0.32], [0.0, -0.55], [0.0, -0.75], [0.0, -0.95],
            [0.1, -0.3], [0.15, -0.5], [0.18, -0.7], [0.2, -0.9],
            [0.2, -0.25], [0.28, -0.45], [0.32, -0.6], [0.35, -0.75]
        ]),
        "FIST": np.array([
            [0.0, 0.0],
            [-0.1, -0.05], [-0.15, -0.1], [-0.12, -0.15], [-0.08, -0.2],
            [-0.08, -0.15], [-0.1, -0.25], [-0.08, -0.22], [-0.05, -0.2],
            [0.0, -0.16], [0.0, -0.26], [0.0, -0.23], [0.0, -0.2],
            [0.08, -0.15], [0.1, -0.25], [0.08, -0.22], [0.05, -0.2],
            [0.15, -0.12], [0.18, -0.2], [0.15, -0.18], [0.12, -0.15]
        ]),
        "YES": np.array([
            [0.0, 0.0],
            [-0.1, -0.15], [-0.15, -0.35], [-0.18, -0.55], [-0.2, -0.75],
            [-0.08, -0.15], [-0.1, -0.25], [-0.08, -0.22], [-0.05, -0.2],
            [0.0, -0.16], [0.0, -0.26], [0.0, -0.23], [0.0, -0.2],
            [0.08, -0.15], [0.1, -0.25], [0.08, -0.22], [0.05, -0.2],
            [0.15, -0.12], [0.18, -0.2], [0.15, -0.18], [0.12, -0.15]
        ]),
        "POINTING": np.array([
            [0.0, 0.0],
            [-0.1, -0.05], [-0.15, -0.1], [-0.12, -0.15], [-0.08, -0.2],
            [-0.05, -0.3], [-0.08, -0.55], [-0.1, -0.75], [-0.1, -0.95],
            [0.0, -0.16], [0.0, -0.26], [0.0, -0.23], [0.0, -0.2],
            [0.08, -0.15], [0.1, -0.25], [0.08, -0.22], [0.05, -0.2],
            [0.15, -0.12], [0.18, -0.2], [0.15, -0.18], [0.12, -0.15]
        ]),
        "V": np.array([
            [0.0, 0.0],
            [-0.1, -0.05], [-0.15, -0.1], [-0.12, -0.15], [-0.08, -0.2],
            [-0.1, -0.3], [-0.15, -0.55], [-0.2, -0.75], [-0.25, -0.95],
            [0.05, -0.3], [0.1, -0.55], [0.15, -0.75], [0.2, -0.95],
            [0.08, -0.15], [0.1, -0.25], [0.08, -0.22], [0.05, -0.2],
            [0.15, -0.12], [0.18, -0.2], [0.15, -0.18], [0.12, -0.15]
        ]),
        "I LOVE YOU": np.array([
            [0.0, 0.0],
            [-0.15, -0.15], [-0.25, -0.3], [-0.35, -0.45], [-0.45, -0.6],
            [-0.08, -0.3], [-0.12, -0.55], [-0.15, -0.75], [-0.18, -0.95],
            [0.0, -0.16], [0.0, -0.26], [0.0, -0.23], [0.0, -0.2],
            [0.08, -0.15], [0.1, -0.25], [0.08, -0.22], [0.05, -0.2],
            [0.2, -0.25], [0.28, -0.45], [0.32, -0.6], [0.35, -0.75]
        ]),
    }

    base = base_templates.get(sign, base_templates["HELLO"])
    for _ in range(count):
        # Add slight jitter/variation
        noise = np.random.normal(0, 0.015, base.shape)
        noisy_pts = base + noise
        feat = LandmarkPreprocessor.extract_feature_vector(noisy_pts)
        samples.append({"sign": sign, "features": feat.tolist()})

    return samples


def record_from_webcam(sign, max_samples=50, output_path="training/data/signs_dataset.json"):
    """Record live hand landmarks from webcam."""
    print(f"\n[AURA RECORDER] Preparing to record sign '{sign}' ({max_samples} samples)...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[AURA RECORDER] No camera available. Using synthetic data generator instead.")
        return generate_synthetic_samples(sign, max_samples)

    detector = HandDetector()
    samples = []
    print("Camera opened. Position your hand and press SPACE to start recording. Press Q to abort.")

    recording = False
    while len(samples) < max_samples:
        ret, frame = cap.read()
        if not ret:
            break

        hand_data = detector.detect_hand(frame)
        display = frame.copy()

        if hand_data:
            display = detector.draw_landmarks(display, hand_data)
            if recording:
                feat = LandmarkPreprocessor.extract_feature_vector(hand_data["landmarks"])
                samples.append({"sign": sign, "features": feat.tolist()})
                cv2.putText(display, f"REC: {len(samples)}/{max_samples}", (30, 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        else:
            if recording:
                cv2.putText(display, "NO HAND DETECTED", (30, 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)

        cv2.putText(display, f"Sign: {sign} | Space: Record | Q: Quit", (30, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("AURA ISL Recorder", display)

        k = cv2.waitKey(1) & 0xFF
        if k == ord('q'):
            break
        elif k == 32:  # Space
            recording = not recording

    cap.release()
    cv2.destroyAllWindows()
    return samples


def main():
    parser = argparse.ArgumentParser(description="AURA ISL Sign Dataset Recorder")
    parser.add_argument("--sign", type=str, default="ALL", help=f"Sign name to record or ALL ({', '.join(SUPPORTED_SIGNS)})")
    parser.add_argument("--samples", type=int, default=30, help="Number of samples per sign")
    parser.add_argument("--synthetic", action="store_true", help="Generate synthetic landmark dataset")
    parser.add_argument("--output", type=str, default="training/data/signs_dataset.json", help="Output JSON path")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    signs_to_record = SUPPORTED_SIGNS if args.sign.upper() == "ALL" else [args.sign.upper()]
    all_data = []

    if os.path.exists(args.output):
        try:
            with open(args.output, "r") as f:
                all_data = json.load(f)
        except Exception:
            all_data = []

    for s in signs_to_record:
        if args.synthetic or not sys.stdin.isatty():
            samples = generate_synthetic_samples(s, args.samples)
        else:
            samples = record_from_webcam(s, args.samples, args.output)
        all_data.extend(samples)
        print(f"Recorded {len(samples)} samples for sign '{s}'. Total: {len(all_data)}")

    with open(args.output, "w") as f:
        json.dump(all_data, f, indent=2)
    print(f"\n[AURA RECORDER] Dataset saved to {args.output} ({len(all_data)} total samples).")


if __name__ == "__main__":
    main()
