# EdgeGuard — 2-Minute Demo Video Script

Use this script to record a polished demo video of EdgeGuard in action.

**Duration:** ~2 minutes  
**Setup:** Webcam facing you, good lighting, `python app.py` running, dashboard visible

---

## Pre-Recording Checklist

- [ ] Close unnecessary applications
- [ ] Set display to 1280×800 or fullscreen the EdgeGuard window
- [ ] Ensure webcam is unobstructed and at eye level
- [ ] Test audio — alarm should be audible but not deafening
- [ ] Clear `logs/trip_logs.csv` (keep header row) for a clean log demo
- [ ] Position yourself 1–2 feet from the camera

---

## Scene 1 — Launch & Introduction (0:00 – 0:20)

### Actions
1. Run `python app.py` from terminal (optional: show command briefly, then switch to dashboard).
2. Dashboard opens with **EdgeGuard** logo, live clock, and **Camera: Active** status.
3. Sit upright, look directly at the camera with eyes open.

### Expected On-Screen
- Live webcam feed with face mesh overlay (cyan wireframe)
- Eye landmarks highlighted in **green** (eyes open)
- **Eye Status:** Open
- **Head Pose:** Forward
- **Alertness Score:** ~97–100% (green)
- **Current Alert:** All Clear
- **FPS:** 25–30
- Session timer counting up

### Narration Cue
> "EdgeGuard is a fully offline driver monitoring system. It tracks eyes, head pose, and yawning in real time — no cloud, no internet."

---

## Scene 2 — Attentive Driving Baseline (0:20 – 0:35)

### Actions
1. Maintain natural driving posture — look forward, blink normally.
2. Briefly point to (or mention) the sidebar cards: Eye Status, Head Pose, Alertness Score.
3. Show blink counter incrementing as you blink naturally.

### Expected On-Screen
- Blink counter increases with each blink
- Score stays high (green)
- Head Pose remains **Forward**
- No alerts, no alarm

### Narration Cue
> "The alertness score starts at 100 and tracks blink frequency, head orientation, and fatigue indicators live."

---

## Scene 3 — Drowsiness Detection (0:35 – 0:55)

### Actions
1. **Close both eyes completely** and hold for **3 full seconds**.
2. Keep head still — only close eyes.
3. Open eyes and return to attentive posture.

### Expected On-Screen
- After ~2 seconds: banner **"⚠ DROWSINESS DETECTED"** on video feed
- **Current Alert** card turns red
- **Alarm.wav** plays (looping siren tone)
- Alertness score drops (yellow/red)
- After opening eyes: alarm stops within 1 second, score begins recovering

### Narration Cue
> "If eyes stay closed for more than two seconds, EdgeGuard triggers a drowsiness alert and plays an audible alarm."

---

## Scene 4 — Distraction Detection (0:55 – 1:15)

### Actions
1. Look **sharply to the left** (turn head ~45°) and hold for **3 seconds**.
2. Return to center.
3. Look **down** toward lap/phone position and hold for **3 seconds**.
4. Return to center.

### Expected On-Screen
- **Head Pose** card shows "Looking Left" then "Looking Down" (yellow)
- After 2 seconds: **"⚠ DISTRACTION DETECTED"** banner
- Alarm plays again
- Score decreases further
- Returning to Forward stops alarm and updates Head Pose to green

### Narration Cue
> "Head pose estimation detects when the driver looks away from the road — left, right, up, or down."

---

## Scene 5 — Yawn Detection (1:15 – 1:30)

### Actions
1. **Open mouth wide** in a yawning motion and hold for **2 seconds**.
2. Close mouth, return to normal.

### Expected On-Screen
- Mouth landmarks highlight in yellow
- **Yawning:** Yes
- **"Yawning Detected"** banner (yellow)
- **Total Yawns** counter increments
- Alertness score drops (no alarm for yawning alone unless combined with other alerts)

### Narration Cue
> "Mouth aspect ratio detects yawning — another strong indicator of driver fatigue."

---

## Scene 6 — Recovery & Session Stats (1:30 – 1:45)

### Actions
1. Sit attentively — eyes open, head forward — for **5 seconds**.
2. Highlight the session stats panel: Blinks, Total Yawns, Total Alerts, Avg Alertness, Session timer.

### Expected On-Screen
- Score slowly recovers toward green
- **Current Alert:** All Clear
- All stats reflect the demo session accurately
- Average alertness shows cumulative session average

### Narration Cue
> "The score recovers when the driver is attentive. Session stats track the full trip."

---

## Scene 7 — Trip Logging & Wrap-Up (1:45 – 2:00)

### Actions
1. Close the application (click X or Alt+F4).
2. Open `logs/trip_logs.csv` in a text editor or terminal:
   ```bash
   cat logs/trip_logs.csv
   ```
3. Show logged entries with timestamps, alert types, scores, and durations.

### Expected On-Screen
- CSV rows for DROWSINESS, DISTRACTION, and YAWNING events
- Each row has: Timestamp, Alert Type, Alertness Score, Duration (s)

### Narration Cue
> "Every alert is logged locally to CSV. EdgeGuard is 100% offline, production-ready, and deployable to Raspberry Pi or Jetson Nano with minimal code changes."

---

## Quick Reference — Trigger Times

| Action | Hold Duration | Alert |
|--------|--------------|-------|
| Close eyes | 2+ seconds | ⚠ DROWSINESS DETECTED + alarm |
| Turn head away | 2+ seconds | ⚠ DISTRACTION DETECTED + alarm |
| Open mouth (yawn) | 1.2+ seconds | Yawning Detected |
| Return to attentive | Immediate | Alarm stops, score recovers |

---

## Troubleshooting During Recording

| Issue | Fix |
|-------|-----|
| Face not detected | Improve lighting, move closer to camera |
| False drowsiness alert | Ensure EAR threshold isn't triggered by squinting |
| Low FPS | Close other apps; reduce background processes |
| No alarm sound | Check system volume; verify `assets/alarm.wav` exists |
| Head pose laggy | Hold head position steady for full 2 seconds |

---

**End of demo script.**
