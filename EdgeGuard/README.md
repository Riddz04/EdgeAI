# EdgeGuard

**Offline Edge AI Driver Monitoring System**

EdgeGuard is a production-quality, real-time driver drowsiness and distraction detection system that runs entirely on local hardware. No cloud services, no APIs, and no internet connection required.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Mesh-orange)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## Overview

EdgeGuard uses a webcam and MediaPipe Face Mesh to continuously monitor a driver's facial state. It detects eye closure, blink frequency, yawning, head pose, and distraction — then computes a live alertness score and triggers audio/visual alerts when thresholds are exceeded.

Designed for demo readiness and future deployment on Raspberry Pi or Jetson Nano edge devices.

---

## Features

| Feature | Description |
|---------|-------------|
| **Eye Tracking** | Eye Aspect Ratio (EAR) for open/closed classification |
| **Blink Counter** | Real-time blink frequency tracking |
| **Drowsiness Alert** | Triggers after 2+ seconds of eye closure |
| **Yawn Detection** | Mouth Aspect Ratio (MAR) with fatigue scoring |
| **Head Pose** | Yaw/pitch/roll estimation via solvePnP |
| **Distraction Alert** | Triggers when head is away from road for 2+ seconds |
| **Alertness Score** | 0–100 score with green/yellow/red color coding |
| **Audio Alarm** | Looping pygame alarm during critical alerts |
| **Trip Logging** | CSV log of all alert events with timestamps |
| **Live Dashboard** | CustomTkinter ADAS-style monitoring UI |
| **TFLite Ready** | Abstract detector interface for future ML models |

---

## Architecture

EdgeGuard follows a clean **MVC architecture** with modular detectors:

```
┌─────────────────────────────────────────────────────────┐
│                      app.py (Controller)                 │
│  Camera → Face Mesh → Detectors → Alertness → UI/Alarm  │
└─────────────────────────────────────────────────────────┘
         │              │              │           │
    utils/camera   detector/*     detector/    ui/dashboard
                   (Model layer)   alertness    (View layer)
```

### Detector Pipeline

1. **FaceDetector** — MediaPipe Face Mesh (468 landmarks)
2. **EyeDetector** — EAR-based eye state + blink counting
3. **YawnDetector** — MAR-based yawn detection
4. **HeadPoseDetector** — solvePnP head orientation
5. **AlertnessEngine** — Score aggregation + CSV logging

All detectors implement `BaseDetector` — swap in `TFLiteDetector` without UI changes.

---

## Folder Structure

```
EdgeGuard/
├── app.py                  # Application entry point
├── requirements.txt
├── README.md
├── assets/
│   ├── alarm.wav
│   └── logo.png
├── detector/
│   ├── base_detector.py    # Abstract detector interface
│   ├── face_detector.py
│   ├── eye_detector.py
│   ├── yawn_detector.py
│   ├── head_pose.py
│   ├── alertness.py
│   └── tflite_detector.py  # Future TFLite integration
├── ui/
│   ├── dashboard.py
│   └── theme.py
├── utils/
│   ├── math_utils.py
│   ├── drawing.py
│   ├── camera.py           # Camera abstraction
│   └── alarm.py
├── models/
│   └── README.md           # TFLite model placement guide
├── logs/
│   └── trip_logs.csv
├── screenshots/
├── presentation_assets/
└── demo_script.md
```

---

## Installation

### Prerequisites

- Python 3.11+
- Webcam (built-in or USB)
- macOS, Linux, or Windows
- **macOS (Homebrew Python):** Tkinter is not included by default. Install it once:
  ```bash
  brew install python-tk@3.14
  ```
  Use `python-tk@3.11` if your venv uses Python 3.11.
- **macOS Camera:** Grant camera access to **Terminal** or **Cursor** under:
  **System Settings → Privacy & Security → Camera**

### Setup

macOS and modern Linux use an **externally managed** system Python (PEP 668), so install inside a virtual environment:

```bash
cd EdgeGuard

# Option A — automated setup
chmod +x setup.sh
./setup.sh

# Option B — manual setup
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run

```bash
source .venv/bin/activate
python app.py
```

The dashboard launches immediately with the live webcam feed.

> **Note:** On first run, the face landmarker model (`models/face_landmarker.task`) is included. If missing, download it:
> ```bash
> curl -L -o models/face_landmarker.task \
>   "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
> ```

---

## Demo Instructions

1. **Launch** — Run `python app.py`. The dashboard opens with the webcam feed.
2. **Attentive baseline** — Look straight at the camera. Alertness score stays near 100% (green).
3. **Drowsiness** — Close both eyes for 2+ seconds. Banner shows "⚠ DROWSINESS DETECTED" and alarm plays.
4. **Distraction** — Turn head left/right or look down for 2+ seconds. "⚠ DISTRACTION DETECTED" appears.
5. **Yawning** — Open mouth wide and hold. "Yawning Detected" shows and score decreases.
6. **Recovery** — Return to attentive posture. Score recovers slowly; alarm stops.
7. **Logs** — Check `logs/trip_logs.csv` for recorded alert events.

See `demo_script.md` for a detailed 2-minute video walkthrough.

---

## Configuration

Key thresholds in detector modules:

| Parameter | File | Default |
|-----------|------|---------|
| EAR threshold | `eye_detector.py` | 0.21 |
| Drowsiness duration | `eye_detector.py` | 2.0 s |
| MAR threshold | `yawn_detector.py` | 0.55 |
| Yawn hold duration | `yawn_detector.py` | 1.2 s |
| Head yaw threshold | `head_pose.py` | 25° |
| Distraction duration | `head_pose.py` | 2.0 s |

---

## Future Scope

- **TensorFlow Lite models** — Drop-in replacement via `TFLiteDetector` (see `models/README.md`)
- **Raspberry Pi Camera** — Swap `WebcamSource` with `PiCameraSource` in `utils/camera.py`
- **Jetson Nano** — TensorRT-optimized models with same detector interface
- **IR night vision** — Low-light camera support
- **CAN bus integration** — Vehicle speed correlation for context-aware alerts
- **Multi-face detection** — Passenger monitoring
- **Edge telemetry** — Local SQLite history with export

---

## Performance

- Target: **25–30 FPS** on modern laptop hardware
- MediaPipe Face Mesh runs on CPU (GPU optional on supported platforms)
- Alarm audio runs in a background thread
- Minimal memory footprint (~200 MB)

---

## License

MIT License — free for educational and commercial use.

---

## Acknowledgments

- [MediaPipe](https://google.github.io/mediapipe/) — Face Mesh landmarks
- [OpenCV](https://opencv.org/) — Computer vision primitives
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — Modern UI framework
