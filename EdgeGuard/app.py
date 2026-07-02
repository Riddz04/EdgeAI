"""
EdgeGuard — Offline Edge AI Driver Monitoring System

Entry point and application controller (MVC).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Initialise pygame audio BEFORE OpenCV on macOS to reduce SDL conflicts.
try:
    import pygame

    if not pygame.mixer.get_init():
        pygame.mixer.pre_init(frequency=22050, size=-16, channels=1, buffer=512)
except Exception:
    pass

import cv2
import numpy as np

# Ensure project root is on path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from detector.alertness import AlertnessEngine
from detector.eye_detector import EyeDetector
from detector.face_detector import FACE_OVAL_INDICES, FaceDetector
from detector.head_pose import HeadPoseDetector
from detector.yawn_detector import YawnDetector
from ui.dashboard import Dashboard
from ui.theme import Theme
from utils.alarm import AlarmManager
from utils.camera import WebcamSource
from utils.drawing import (
    draw_eye_contour,
    draw_face_mesh,
    draw_fps,
    draw_mouth_contour,
    draw_status_banner,
)
from utils.math_utils import clamp


class EdgeGuardApp:
    """
    Application controller orchestrating camera, detectors, UI, and alarms.

    Follows MVC: detectors + alertness = Model, Dashboard = View, this class = Controller.
    """

    TARGET_FPS = 30
    FRAME_WIDTH = 640
    FRAME_HEIGHT = 480
    CAMERA_RETRY_INTERVAL = 60  # retry open every N offline frames (~2s at 30fps)

    def __init__(self) -> None:
        self._assets_dir = ROOT / "assets"
        self._logs_dir = ROOT / "logs"
        self._logs_dir.mkdir(exist_ok=True)

        # Camera opens lazily on first frame so macOS can show the permission prompt.
        self._camera = WebcamSource(device_id=0, width=self.FRAME_WIDTH, height=self.FRAME_HEIGHT)
        self._face_detector = FaceDetector()
        self._eye_detector = EyeDetector()
        self._yawn_detector = YawnDetector()
        self._head_detector = HeadPoseDetector()
        self._alertness = AlertnessEngine(log_path=str(self._logs_dir / "trip_logs.csv"))
        self._alarm = AlarmManager(self._assets_dir / "alarm.wav")

        self._dashboard = Dashboard(self._assets_dir)
        self._dashboard.on_close(self.shutdown)
        self._running = True
        self._offline_frames = 0

        self._fps = 0.0
        self._frame_times: list[float] = []
        self._mesh_connections = self._build_mesh_connections()

    @staticmethod
    def _build_mesh_connections() -> list[tuple[int, int]]:
        """Build face oval connections for lightweight mesh overlay."""
        connections = []
        for i in range(len(FACE_OVAL_INDICES) - 1):
            connections.append((FACE_OVAL_INDICES[i], FACE_OVAL_INDICES[i + 1]))
        connections.append((FACE_OVAL_INDICES[-1], FACE_OVAL_INDICES[0]))
        return connections

    def run(self) -> None:
        """Start the main application loop."""
        # Short delay lets the UI render before the camera permission prompt appears.
        self._dashboard.after(300, self._loop)
        self._dashboard.mainloop()

    def _loop(self) -> None:
        if not self._running:
            return

        loop_start = time.perf_counter()

        success, frame = self._camera.read()
        if not success or frame is None:
            self._offline_frames += 1
            if self._offline_frames % self.CAMERA_RETRY_INTERVAL == 1:
                self._camera.reopen()

            hint = self._camera.last_error or (
                "Camera starting… Allow camera access if macOS prompts you."
            )
            self._dashboard.show_camera_placeholder(hint)
            self._dashboard.update_stats({
                "camera_ok": False,
                "fps": 0,
                "alert_message": "Camera Offline",
                "eye_status": "Unknown",
                "head_pose": "Unknown",
                "yawning": False,
                "alertness_score": 100,
                "average_score": 100,
                "blink_count": 0,
                "total_yawns": 0,
                "total_alerts": 0,
                "session_seconds": 0,
            })
            self._dashboard.after(500, self._loop)
            return

        self._offline_frames = 0

        # --- Detection pipeline ---
        face_result = self._face_detector.detect(frame)
        face_found = face_result.metadata.get("face_found", False)
        landmarks = face_result.metadata.get("landmarks")

        eye_result = self._eye_detector.detect(frame, landmarks)
        yawn_result = self._yawn_detector.detect(frame, landmarks)
        head_result = self._head_detector.detect(frame, landmarks)
        alert_state = self._alertness.update(eye_result, yawn_result, head_result, face_found)

        # --- Draw overlays on frame ---
        display = frame.copy()
        h, w = display.shape[:2]

        if face_found and landmarks is not None:
            landmarks_px = self._face_detector.get_landmarks_px(landmarks, w, h)
            draw_face_mesh(display, landmarks_px, self._mesh_connections)

            left_px = eye_result.metadata.get("left_eye_px", [])
            right_px = eye_result.metadata.get("right_eye_px", [])
            eyes_closed = eye_result.metadata.get("eyes_closed", False)
            draw_eye_contour(display, left_px, eyes_closed)
            draw_eye_contour(display, right_px, eyes_closed)

            mouth_px = yawn_result.metadata.get("mouth_px", [])
            draw_mouth_contour(display, mouth_px, yawn_result.metadata.get("yawning", False))

        # Alert banners on video feed
        alert_msg = alert_state.get("alert_message", "All Clear")
        if "DROWSINESS" in alert_msg:
            draw_status_banner(display, alert_msg, Theme.STATUS_RED)
        elif "DISTRACTION" in alert_msg:
            draw_status_banner(display, alert_msg, Theme.STATUS_RED)
        elif "Yawning" in alert_msg:
            draw_status_banner(display, alert_msg, Theme.STATUS_YELLOW, y_offset=40)

        # FPS
        self._update_fps(loop_start)
        draw_fps(display, self._fps)

        # --- Update UI ---
        frame_rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
        self._dashboard.update_frame(frame_rgb, (w, h))

        ui_state = {
            "eye_status": "Closed" if eye_result.metadata.get("eyes_closed") else "Open",
            "head_pose": head_result.metadata.get("direction", "Unknown"),
            "yawning": yawn_result.metadata.get("yawning", False),
            "alertness_score": alert_state.get("score", 100),
            "average_score": alert_state.get("average_score", 100),
            "alert_message": alert_msg,
            "blink_count": eye_result.metadata.get("blink_count", 0),
            "total_yawns": yawn_result.metadata.get("total_yawns", 0),
            "total_alerts": alert_state.get("total_alerts", 0),
            "session_seconds": alert_state.get("session_seconds", 0),
            "camera_ok": True,
            "fps": self._fps,
        }
        self._dashboard.update_stats(ui_state)

        # --- Alarm ---
        self._alarm.update(self._alertness.alarm_should_play)

        delay_ms = max(1, int(1000 / self.TARGET_FPS))
        self._dashboard.after(delay_ms, self._loop)

    def _update_fps(self, loop_start: float) -> None:
        elapsed = time.perf_counter() - loop_start
        self._frame_times.append(elapsed)
        if len(self._frame_times) > 30:
            self._frame_times.pop(0)
        if self._frame_times:
            avg_time = sum(self._frame_times) / len(self._frame_times)
            self._fps = clamp(1.0 / avg_time if avg_time > 0 else 0, 0, 60)

    def shutdown(self) -> None:
        """Clean shutdown of all resources."""
        self._running = False
        self._alarm.shutdown()
        self._alertness.flush_logs()
        self._face_detector.close()
        self._camera.release()
        self._dashboard.destroy()


def main() -> None:
    app = EdgeGuardApp()
    app.run()


if __name__ == "__main__":
    main()
