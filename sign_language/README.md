# AURA Indian Sign Language (ISL) Communication Module

## Overview
This module implements the vision-based Sign Language Communication pipeline for AURA (AI Universal Reality Assistant), specifically bounded to **Indian Sign Language (ISL)** isolated signs and fingerspelling.

## Critical Methodology and Scope Notice
- **Isolated Static Sign Classification Only**: This engine classifies isolated static hand shapes and finger positions.
- **NOT Continuous ISL Sentence Translation**: Multi-word continuous fluent Indian Sign Language translation with dynamic motion trajectories, two-hand grammar, and facial expressions is **NOT IMPLEMENTED**. Full continuous translation requires an annotated continuous ISL video corpus (such as INCLUDE or ISLRTC) and temporal sequence models (such as 3D CNNs or Transformers).
- **Academic Prototype / Geometric Heuristics**: Hand landmark estimation is rule-based and synthetic contour-derived; it does not claim to be a clinically validated anatomical model.
- **Real-World Hardware Verification**: Simulated fixture tests prove software and threshold logic only. **Real-world recognition accuracy is NOT VERIFIED until tested by a person using a real webcam under actual lighting conditions.**

## Architecture
```
Camera Frame
    ↓
OpenCV Skin Tone Segmentation & Contour Extraction
    ↓
21-Keypoint Hand Landmark Synthesis & Normalization
    ↓
Indian Sign Language (ISL) Feature Extraction
    ↓
ISL Classifier (Trained Pickle Model / Deterministic Geometric Heuristics)
    ↓
Temporal Majority-Voting Debouncing & Sentence Assembly (with Backspace/Clear)
    ↓
TTS Voice Readout (AuraTTS through backend only — no browser speech)
```

## Supported ISL Gestures & Signs
- **Greetings & Core Words**:
  - `HELLO`: Open palm facing forward (all 5 fingers extended)
  - `YES`: Thumbs-up gesture
  - `STOP`: Vertical flat palm facing camera (thumb tucked)
  - `WATER`: W-shape gesture (index, middle, ring extended)
  - `OK`: Index and thumb circular contact with remaining fingers upright
  - `I LOVE YOU`: Thumb, index, and pinky extended; middle and ring folded
- **Fingerspelling & Numbers**:
  - `POINTING / 1 / D`: Index finger extended
  - `PEACE / V / 2`: Index and middle fingers extended in V-shape
  - `L`: Thumb and index extended at 90 degrees
  - `Y`: Thumb and pinky extended, other fingers folded
  - `FIST / S`: Closed fist
  - `C`: Curved C hand shape
- **Controls**:
  - `BACKSPACE` / `CORRECT`: Removes the previous token
  - `SPACE`: Inserts a word separator
  - `CLEAR`: Clears the sentence buffer
  - `SPEAK` / `FINISH`: Speaks the assembled sentence aloud via AuraTTS

## Training Tools
The module provides standalone training utilities:
1. `training/record_signs.py`:
   - Records normalized 21-point landmark vectors from a live webcam per sign.
   - Usage: `python training/record_signs.py --sign HELLO --samples 50`
   - Generates/updates: `training/data/signs_dataset.json`
2. `training/train_signs.py`:
   - Trains an ISL classifier and exports `models/isl_model.pkl`.
   - Usage: `python training/train_signs.py`
3. `training/check_live.py`:
   - Real-time webcam validation tool displaying predictions, landmarks, confidence, and FPS.
   - Usage: `python training/check_live.py`
