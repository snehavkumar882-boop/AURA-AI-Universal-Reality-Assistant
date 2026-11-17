# AURA Indian Sign Language (ISL) Communication Module

## Overview
This module implements the vision-based Sign Language Communication pipeline for AURA (AI Universal Reality Assistant), specifically bounded to **Indian Sign Language (ISL)**.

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
ISL Classifier (Deterministic Geometric + External Model Loader)
    ↓
Temporal Debouncing & Sentence Assembly (with Backspace/Clear)
    ↓
TTS Voice Readout (AuraTTS)
```

## Supported ISL Gestures & Signs
- **Greetings & Phrases**:
  - `HELLO`: Open palm facing forward (all 5 fingers extended)
  - `YES`: Thumbs-up gesture
  - `STOP`: Vertical flat palm facing camera
  - `WATER`: W-shape gesture (index, middle, ring extended)
  - `OK`: Index and thumb circular contact with remaining fingers upright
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

## Limitations & Missing Prerequisites
- **Isolated Sign & Fingerspelling Mode**: The currently implemented Phase 1 pipeline recognizes isolated static hand shapes and finger positions.
- **Continuous Sign Language Translation**: Multi-word, continuous fluent Indian Sign Language translation requiring dynamic transitions, two-hand coordination, and facial grammar is **not marked as complete**. Full continuous translation requires a specialized temporal sequence model (such as an LSTM or Transformer) trained on an annotated continuous ISL video corpus (e.g., INCLUDE or ISLRTC datasets).
- **External Model Weights**: The engine includes `load_model(weights_path)` to seamlessly load PyTorch (`.pt`) or Joblib (`.joblib`) weights when trained on custom ISL datasets.
