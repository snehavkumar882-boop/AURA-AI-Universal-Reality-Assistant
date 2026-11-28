#!/usr/bin/env python3
"""
AURA ISL Live Sign Checker
Shows real-time sign language predictions, landmark contours, and confidence scores
from a real webcam so a person can quickly verify supported signs.
Press 'Q' to quit. Press 'C' to clear sentence history.
"""

import os
import sys
import time
import cv2

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sign_language.engine import SignLanguageEngine


def run_live_check(camera_index=0):
    print("=" * 60)
    print("  AURA ISL LIVE SIGN CHECKER")
    print("=" * 60)
    print("Starting webcam check on camera index", camera_index)
    print("Instructions:")
    print("  • Hold your hand in front of the camera to test signs.")
    print("  • Supported signs: HELLO, YES, STOP, WATER, OK, POINTING, V, L, Y, FIST, I LOVE YOU")
    print("  • Press 'c' to clear accumulated sentence.")
    print("  • Press 'q' or ESC to exit cleanly.")
    print("=" * 60)

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"[ERROR] Could not open camera {camera_index}. Please check camera connection or permissions.")
        return False

    engine = SignLanguageEngine()
    prev_time = time.time()
    fps = 0.0

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("[WARNING] Empty frame received from camera.")
                time.sleep(0.05)
                continue

            curr_time = time.time()
            fps = 0.9 * fps + 0.1 * (1.0 / max(0.001, curr_time - prev_time))
            prev_time = curr_time

            annotated, state, sentence = engine.process_frame(frame, annotate=True)

            # Draw header banner
            h, w = annotated.shape[:2]
            cv2.rectangle(annotated, (0, 0), (w, 50), (18, 18, 24), -1)
            cv2.putText(annotated, f"AURA ISL LIVE CHECK | FPS: {fps:.1f}", (16, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (56, 189, 248), 2)

            sign_text = f"Sign: {state.get('current_sign', 'NONE')} ({int(state.get('confidence', 0)*100)}%)"
            cv2.putText(annotated, sign_text, (w - 320, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (74, 222, 128), 2)

            # Bottom sentence bar
            cv2.rectangle(annotated, (0, h - 50), (w, h), (18, 18, 24), -1)
            cv2.putText(annotated, f"Sentence: {sentence or '(Empty)'}", (16, h - 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            cv2.imshow("AURA ISL Live Checker", annotated)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), 27):  # 'q' or ESC
                print("[AURA] Exiting live check.")
                break
            elif key == ord('c'):
                engine.clear()
                print("[AURA] Sentence cleared.")

    except KeyboardInterrupt:
        print("\n[AURA] Interrupted by user.")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("[AURA] Camera released successfully.")

    return True


if __name__ == "__main__":
    cam_id = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0
    run_live_check(cam_id)
