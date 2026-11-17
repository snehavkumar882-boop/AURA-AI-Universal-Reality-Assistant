# AURA — AI Universal Reality Assistant
## Voice-First Accessible Environmental Awareness and Multi-Modal Accessibility Platform

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-59%20passing-brightgreen.svg)]()
[![Detection: RF-DETR](https://img.shields.io/badge/detector-RF--DETR%20Small-orange.svg)]()
[![Tracking: ByteTrack](https://img.shields.io/badge/tracker-ByteTrack-yellow.svg)]()
[![Depth: Depth Anything V2](https://img.shields.io/badge/depth-Depth%20Anything%20V2%20Metric%20Indoor-purple.svg)]()
[![Accessibility](https://img.shields.io/badge/accessibility-Voice--First%20%2B%20Text--First%20ISL-success.svg)]()

**AURA** is an intelligent, multi-modal assistive reality prototype engineered with **two distinct, dedicated accessibility experiences**:
1. **Mode 1 — AURA Navigation (Voice-First)**: Designed for visually impaired and blind users. Delivers non-visual spatial awareness through real-time object detection (**RF-DETR Small**), multi-target tracking (**ByteTrack**), metric depth estimation (**Depth Anything V2 Metric Indoor Small**), deterministic safety risk classification, high-priority emergency interruptions, and natural language voice queries.
2. **Mode 2 — AURA Communication (Text-First)**: Designed for deaf, hard-of-hearing, and non-speaking users. Operates with zero reliance on audio, featuring high-contrast visual alert strobes, real-time Indian Sign Language (ISL) recognition, live sentence builder with audio synthesis to hearing companions, and interactive text-to-sign fingerspelling dictionary.

---

## 🏛 System Architecture

```mermaid
flowchart TD
    subgraph PERCEPTION["Vision Engine B1"]
        CAM["Camera Device /cv2.VideoCapture/"] --> DET["RF-DETR Small Object Detection"]
        DET --> TRK["ByteTrack Association & Identity Aging"]
        CAM --> DEP["Depth Anything V2 Metric Depth (HF Transformers)"]
        TRK & DEP --> MOV["Movement Trend Analyzer<br/>(Approaching / Moving Away / Stable)"]
        TRK --> POS["Spatial Position Analyzer<br/>(Left / Center / Right)"]
        MOV & POS & DEP --> RISK["Deterministic Risk Engine<br/>(LOW / CAUTION / DANGER)"]
        RISK --> EVT["Event Engine<br/>(Deduplication & Cooldown)"]
    end

    subgraph MODE_A["Mode 1: Voice-First Navigation (/navigation.html)"]
        EVT --> ANN["AuraAnnouncementEngine"]
        ANN --> TTS["AuraTTS / Web Speech API<br/>(Epoch Cancellation & Lock Sync)"]
        ANN --> ARIA_A["Live Assertive Region (aria-live='assertive')"]
        AUDIO_CUES["Web Audio API Tones<br/>(High Alert Beep • Warning Chime)"]
        STT["Voice Command Dispatcher<br/>(Space, M key, 'what is ahead')"]
        CAM_EXP["Companion Preview / Collapse (C key)"]
    end

    subgraph MODE_B["Mode 2: Text-First Communication (/communication.html)"]
        VIS_ALERT["Visual Hazard Banner<br/>(Flashing Red DANGER • Flashing Amber CAUTION)"]
        ISL_CAM["ISL Camera Feed & Landmarks<br/>/api/aura/sign-language/video_feed"]
        ISL_RECOG["ISL Isolated Gesture Recognizer<br/>(HELLO • WATER • STOP • A-Z)"]
        S_BUILD["Live Sentence Builder<br/>[SPACE] [BACKSPACE] [CLEAR]"]
        SPEAKER["Speech Output for Non-Speaking Users<br/>/api/aura/sign-language/speak"]
        T2S["Text-to-Sign Visual Fingerspelling<br/>/api/aura/text-to-sign"]
        S_BUILD --> SPEAKER
    end

    subgraph BACKEND["Flask API & SQLite Storage (Port 5000)"]
        PERCEPTION --> MGR["AuraVisionManager (Singleton)"]
        MGR --> STREAM["MJPEG Video Streams<br/>/api/aura/video_feed"]
        MGR --> STATE["Atomic JSON State Telemetry<br/>/api/aura/state"]
        EVT --> DB[("SQLite Database: aura.db<br/>users • events • sessions • settings")]
        SEC["Bearer Token Authentication & IDOR Protection"]
        BIOM["Multi-Format Face Biometrics<br/>(Pickle Bytes & JSON Vectors)"]
    end

    subgraph PORTAL["Accessible Entry Portal (/index.html)"]
        GUIDE["Spoken Audio Guide (Key A)"]
        MODE_CHOOSE["Mode Chooser (Key 1 / N vs Key 2 / C)"]
        AUTH_FORM["Accessible Login & Face ID"]
    end
```

---

## 🚀 Turnkey Launch & Hands-Free macOS Voice Control

### 1. Launch with One Command
AURA includes a turnkey launch script that starts the backend (port 5000) and frontend (port 8000), tests backend health, and opens the Accessible Portal:
```bash
./launch_aura.sh
```
*(Press `Ctrl+C` at any time to cleanly stop all servers and release camera hardware).*

### 2. Hands-Free macOS Siri Integration ("Hey Siri, Open AURA")
Visually impaired users can launch AURA without touching the screen or typing:
1. Run the one-time configuration script:
   ```bash
   ./scripts/setup_siri_shortcut.sh
   ```
2. Now, simply say to your Mac:
   > **"Hey Siri, open Open AURA"** or **"Hey Siri, open AURA"**
3. The shortcut starts background services and immediately opens the Voice Navigation Portal with spoken audio orientation!

---

## 🧭 The Two Distinct Accessibility Experiences

### Mode 1: AURA Navigation (Voice-First Accessible)
- **URL**: `http://127.0.0.1:8000/navigation.html`
- **Target Audience**: Blind and visually impaired individuals.
- **Key Features**:
  - **Zero Visual Requirement**: The user does not need to look at the screen.
  - **Immediate Spoken Guidance**: Spoken natural language alerts with proper English grammar (e.g., *"An obstacle is very close at approximately 0.8 metres in front of you"*).
  - **Deterministic Risk Alerts**: Obstacles $\le 0.90\text{m}$ trigger urgent `DANGER` announcements that immediately cancel and interrupt routine descriptions.
  - **Web Audio Sound Cues**: Distinct acoustic tone frequencies (880Hz double-beep for danger, 440Hz chime for caution).
  - **Epoch Invalidation**: Halting navigation immediately cancels any queued or pending background speech threads, preventing stale announcements.
  - **Companion Camera Preview**: Visual camera stream can be collapsed (`Key C`) so it does not distract non-sighted users while remaining available for sighted guides or faculty review.
- **Keyboard Shortcuts**:
  - `Spacebar`: Toggle Start / Stop Navigation.
  - `M`: Ask AURA Voice Assistant.
  - `R`: Repeat last announcement.
  - `S`: Describe surroundings.
  - `C`: Toggle companion camera feed.
  - `H`: Speak help guide.
  - `1`: Mode Chooser Portal.
  - `2`: Switch to Mode 2 (Sign Language).

### Mode 2: AURA Communication (Text-First & Sign Language)
- **URL**: `http://127.0.0.1:8000/communication.html`
- **Target Audience**: Deaf, hard-of-hearing, and non-speaking individuals.
- **Key Features**:
  - **Zero Audio Reliance**: Operates entirely through visual notifications and text.
  - **High-Contrast Visual Alert Strobe**: Prominent flashing banner at the top of the screen (red for DANGER, amber for CAUTION) that immediately catches peripheral vision.
  - **Live Indian Sign Language (ISL) Recognizer**: Real-time camera feed with hand landmark tracking and recognition of isolated gestures (`HELLO`, `YES`, `STOP`, `WATER`, `OK`, alphabet).
  - **Sentence Builder**: Accumulate signs into complete phrases with `[SPACE]`, `[BACKSPACE]`, and `[CLEAR]`.
  - **Assistive Vocalization (`Speak Out Loud`)**: Allows a non-speaking user to vocalize their composed sentence through the computer speaker to communicate with hearing companions.
  - **Text-to-Sign Visual Dictionary**: Type any English sentence to view visual fingerspelling cards and gesture illustrations.

### Accessible Entry Portal
- **URL**: `http://127.0.0.1:8000/index.html`
- Spoken Audio Orientation (`Key A`) explaining both modes.
- Keyboard-accessible Mode Chooser cards (`Key 1/N` or `Key 2/C`).
- Accessible login with User ID/Password and Facial Biometrics (Face ID).

---

## 🔒 Security Hardening & Biometric Repair

1. **Biometric Multi-Format Decoder**: `load_face_embedding()` safely decodes Python pickle binary blobs (`b'\x80...'`), JSON string vectors, raw numpy float buffers, and base64 payloads without `UnicodeDecodeError`. Automatically upgrades legacy pickle records to JSON on successful match.
2. **Elimination of Dev Bypasses**: The insecure `X-Dev-Bypass` header has been removed. All protected endpoints strictly require valid `Bearer` session tokens.
3. **IDOR Prevention**: Biometric face registration verifies that the session token matches the target user ID, preventing cross-user tampering.
4. **Atomic State Persistence**: Concurrency-safe state writes use unique PID and thread-specific temporary files (`f"{STATE_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"`) and `os.replace`, preventing missing directory and collision errors.
5. **Robust Numeric Slices**: Slices in movement and depth estimation strictly filter finite positive floats, completely eliminating `RuntimeWarning: Mean of empty slice`.

---

## 🧪 Comprehensive Automated Test Suite (59 Tests, 100% Passing)

Run the full automated test suite using the project virtual environment:
```bash
PYTHONPATH=. ./ac/bin/pytest tests -v
```

### Complete Test Coverage Breakdown:
| Test Module | Tests | Verifies |
| :--- | :---: | :--- |
| `tests/test_depth_and_movement_robustness.py` | 4 | No `RuntimeWarning: Mean of empty slice`, NaN/Inf rejection, English grammar with `with_article` ("an obstacle", never "a object 85"), tracker aging with empty detections. |
| `tests/test_face_biometric_decoding.py` | 2 | Multi-format biometric decoding (pickle `b'\x80'`, JSON string, numpy array, invalid bytes) and SQLite database biometric decoding. |
| `tests/test_navigation_lifecycle_stale_prevention.py` | 3 | TTS epoch invalidation on `stop()`, dropping stale queued speech threads, announcement engine `stop_navigation()` synchronous cancellation, manager lifecycle. |
| `tests/test_security_authorization.py` | 2 | Enforced Bearer authentication on `/api/settings`, removal of `X-Dev-Bypass`, IDOR prevention on `/api/face/register`. |
| `tests/test_voice_navigation.py` | 4 | Spoken navigation voice intents, danger priority interruption, cooldown suppression, settings update sync. |
| `tests/test_voice_first_api.py` | 4 | Navigation start/stop endpoints, voice command dispatcher, announcement contracts, extended accessibility settings. |
| `tests/test_speech_interaction.py` | 3 | Spoken parsing, command execution, non-blocking TTS loopback prevention. |
| `tests/test_manager_lifecycle.py` | 5 | Singleton manager lifecycle, camera standby JPEG generation, error handling, mock capture loops. |
| `tests/test_environmental_awareness.py` | 10 | Spatial sectors (`LEFT`, `CENTER`, `RIGHT`), metric depth ROI sampling, NaN/Inf rejection, temporal median window, movement trends, deterministic risk invariants. |
| `tests/test_event_flow.py` | 1 | Event deduplication, cooldowns, and moving-away reset. |
| `tests/test_tracking_identity.py` | 1 | ByteTrack identity persistence across frame occlusions. |
| `tests/test_database_persistence.py` | 4 | SQLite schema migrations, safety event recording, session expiry, user settings persistence. |
| `tests/test_backend_api.py` | 6 | PBKDF2 authentication, registration, legacy password migration, state and events endpoints. |
| `tests/test_api_v2_contracts.py` | 5 | MJPEG video streaming headers, ISL sign dictionary, contextual assistant safety precedence. |
| `tests/test_sign_language.py` | 5 | Landmark normalization, finger angle extraction, isolated ISL classifier, sentence builder. |

**Total: 59 passed, 0 failed.**

---

## 🎬 Faculty & Examiner Demonstration Walkthrough

Follow this step-by-step script for an academic review or evaluation:

1. **Demonstrate Hands-Free Voice Launch**:
   - Run `./launch_aura.sh` or trigger via Siri.
   - Point out the browser opening directly to `http://127.0.0.1:8000/index.html`.
   - Press **Key A** to trigger the Spoken Audio Guide. Listen to the spoken instructions.

2. **Demonstrate Mode 1 (AURA Navigation)**:
   - Press **Key 1** to enter Voice Navigation (`navigation.html`).
   - Press **Spacebar** to activate navigation. Listen to: *"Starting AURA navigation. Vision engine is active."*
   - Move an obstacle close to the camera lens ($\le 0.9\text{m}$).
   - Observe the **High Alert Audio Beep** and urgent voice interruption: *"Danger: [object] at [distance] metres in front of you. Please pause."*
   - Press **Key M** and say *"What is ahead?"* to demonstrate natural spatial queries.
   - Press **Key R** to repeat the announcement.
   - Press **Spacebar** to stop navigation. Confirm that active speech immediately ceases with zero stale announcements.

3. **Demonstrate Mode 2 (AURA Communication)**:
   - Click **Communication (2)** in the top header or press **Key 2** to enter `communication.html`.
   - Observe the absence of audio requirement.
   - Click on the ISL palette (`HELLO`, `WATER`, `STOP`).
   - Notice the accumulated sentence appearing in the Live Sentence Builder.
   - Click **"Speak Out Loud"** to demonstrate how a non-speaking individual communicates with hearing colleagues.
   - In the Text-to-Sign box, type `HELLO` and click **"Translate to Signs"** to observe the visual fingerspelling cards.

4. **Verify Automated Test Suite**:
   - Run `PYTHONPATH=. ./ac/bin/pytest tests -v` in Terminal and show 59 tests passing in ~6 seconds.

---

## ⚖ Ethics, Accessibility & Regulatory Notice
AURA is an academic and research prototype designed to advance non-visual environmental awareness and sign language communication technologies. It is not certified as a primary medical mobility aid or replacement for a white cane, guide dog, or human interpreter.
