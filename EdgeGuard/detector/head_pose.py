"""
Head pose estimation for driver distraction detection.

Uses solvePnP with a generic 3D face model and MediaPipe landmarks
to estimate yaw, pitch, and roll. Detects when the driver looks away
from the road for an extended period.
"""

from __future__ import annotations

import time
from typing import Dict, Optional, Tuple

import cv2
import numpy as np

from detector.base_detector import BaseDetector, DetectionResult
from detector.face_detector import HEAD_POSE_INDICES


# Generic 3D face model points (millimeters) for solvePnP
_MODEL_POINTS = np.array(
    [
        (0.0, 0.0, 0.0),          # Nose tip
        (0.0, -63.6, -12.5),      # Chin
        (-43.3, 32.7, -26.0),     # Left eye left corner
        (43.3, 32.7, -26.0),      # Right eye right corner
        (-28.9, -28.9, -24.1),    # Left mouth corner
        (28.9, -28.9, -24.1),     # Right mouth corner
    ],
    dtype=np.float64,
)


class HeadPoseDetector(BaseDetector):
    """Estimate head orientation and detect distraction."""

    name = "head_pose_detector"

    YAW_THRESHOLD = 25.0
    PITCH_DOWN_THRESHOLD = 18.0
    PITCH_UP_THRESHOLD = 15.0
    DISTRACTION_SECONDS = 2.0

    def __init__(self) -> None:
        self._yaw = 0.0
        self._pitch = 0.0
        self._roll = 0.0
        self._direction = "Forward"
        self._distracted = False
        self._distraction_start: Optional[float] = None
        self._distraction_duration = 0.0

    def detect(
        self,
        frame: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        **kwargs,
    ) -> DetectionResult:
        """Estimate head pose and classify gaze direction."""
        if landmarks is None:
            return self._no_face_result()

        h, w = frame.shape[:2]
        image_points = self._get_image_points(landmarks, w, h)

        focal_length = w
        center = (w / 2.0, h / 2.0)
        camera_matrix = np.array(
            [[focal_length, 0, center[0]], [0, focal_length, center[1]], [0, 0, 1]],
            dtype=np.float64,
        )
        dist_coeffs = np.zeros((4, 1))

        success, rotation_vector, _ = cv2.solvePnP(
            _MODEL_POINTS,
            image_points,
            camera_matrix,
            dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE,
        )

        if not success:
            return self._no_face_result()

        self._yaw, self._pitch, self._roll = self._rotation_to_euler(rotation_vector)
        self._direction = self._classify_direction(self._yaw, self._pitch)
        looking_away = self._direction != "Forward"
        now = time.time()

        if looking_away:
            if self._distraction_start is None:
                self._distraction_start = now
            self._distraction_duration = now - self._distraction_start
        else:
            self._distraction_start = None
            self._distraction_duration = 0.0

        self._distracted = self._distraction_duration >= self.DISTRACTION_SECONDS

        return DetectionResult(
            label=self._direction.lower().replace(" ", "_"),
            confidence=1.0 - min(abs(self._yaw) / 90.0, 1.0),
            metadata={
                "yaw": self._yaw,
                "pitch": self._pitch,
                "roll": self._roll,
                "direction": self._direction,
                "looking_away": looking_away,
                "distraction_duration": self._distraction_duration,
                "distracted": self._distracted,
            },
            alert_active=self._distracted,
            alert_type="DISTRACTION" if self._distracted else None,
        )

    def _get_image_points(
        self,
        landmarks: np.ndarray,
        width: int,
        height: int,
    ) -> np.ndarray:
        indices = [
            HEAD_POSE_INDICES["nose_tip"],
            HEAD_POSE_INDICES["chin"],
            HEAD_POSE_INDICES["left_eye"],
            HEAD_POSE_INDICES["right_eye"],
            HEAD_POSE_INDICES["left_mouth"],
            HEAD_POSE_INDICES["right_mouth"],
        ]
        points = []
        for idx in indices:
            points.append([landmarks[idx][0] * width, landmarks[idx][1] * height])
        return np.array(points, dtype=np.float64)

    @staticmethod
    def _rotation_to_euler(rotation_vector: np.ndarray) -> Tuple[float, float, float]:
        rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
        sy = np.sqrt(rotation_matrix[0, 0] ** 2 + rotation_matrix[1, 0] ** 2)
        singular = sy < 1e-6

        if not singular:
            pitch = np.degrees(np.arctan2(rotation_matrix[2, 1], rotation_matrix[2, 2]))
            yaw = np.degrees(np.arctan2(-rotation_matrix[2, 0], sy))
            roll = np.degrees(np.arctan2(rotation_matrix[1, 0], rotation_matrix[0, 0]))
        else:
            pitch = np.degrees(np.arctan2(-rotation_matrix[1, 2], rotation_matrix[1, 1]))
            yaw = np.degrees(np.arctan2(-rotation_matrix[2, 0], sy))
            roll = 0.0

        return float(yaw), float(pitch), float(roll)

    def _classify_direction(self, yaw: float, pitch: float) -> str:
        if yaw < -self.YAW_THRESHOLD:
            return "Looking Left"
        if yaw > self.YAW_THRESHOLD:
            return "Looking Right"
        if pitch < -self.PITCH_DOWN_THRESHOLD:
            return "Looking Down"
        if pitch > self.PITCH_UP_THRESHOLD:
            return "Looking Up"
        return "Forward"

    def _no_face_result(self) -> DetectionResult:
        return DetectionResult(
            label="unknown",
            confidence=0.0,
            metadata={
                "direction": "Unknown",
                "yaw": 0.0,
                "pitch": 0.0,
                "roll": 0.0,
                "distracted": False,
                "distraction_duration": 0.0,
            },
        )

    def reset(self) -> None:
        self._distraction_start = None
        self._distraction_duration = 0.0
        self._distracted = False
