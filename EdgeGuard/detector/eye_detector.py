"""
Eye state detection using Eye Aspect Ratio (EAR).

Tracks blink frequency, eye closure duration, and open/closed classification.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Deque, List, Optional, Tuple

import numpy as np

from detector.base_detector import BaseDetector, DetectionResult
from detector.face_detector import LEFT_EYE_INDICES, RIGHT_EYE_INDICES
from utils.math_utils import eye_aspect_ratio, moving_average


class EyeDetector(BaseDetector):
    """Rule-based eye and blink detector using EAR thresholds."""

    name = "eye_detector"

    EAR_THRESHOLD = 0.21
    EAR_CONSEC_FRAMES = 2
    DROWSINESS_SECONDS = 2.0

    def __init__(self) -> None:
        self._ear_history: Deque[float] = deque(maxlen=30)
        self._closed_frame_count = 0
        self._eyes_closed_start: Optional[float] = None
        self._blink_count = 0
        self._was_closed = False
        self._left_ear = 0.0
        self._right_ear = 0.0
        self._avg_ear = 0.0

    def detect(
        self,
        frame: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        **kwargs,
    ) -> DetectionResult:
        """Compute EAR and classify eye state from facial landmarks."""
        if landmarks is None:
            return self._no_face_result()

        h, w = frame.shape[:2]
        left_pts = self._landmarks_to_coords(landmarks, LEFT_EYE_INDICES, w, h)
        right_pts = self._landmarks_to_coords(landmarks, RIGHT_EYE_INDICES, w, h)

        self._left_ear = eye_aspect_ratio(left_pts)
        self._right_ear = eye_aspect_ratio(right_pts)
        self._avg_ear = (self._left_ear + self._right_ear) / 2.0
        self._ear_history.append(self._avg_ear)

        smoothed_ear = moving_average(list(self._ear_history), window=3)
        eyes_closed = smoothed_ear < self.EAR_THRESHOLD

        if eyes_closed:
            self._closed_frame_count += 1
            if self._eyes_closed_start is None:
                self._eyes_closed_start = time.time()
        else:
            if self._was_closed and self._closed_frame_count >= self.EAR_CONSEC_FRAMES:
                self._blink_count += 1
            self._closed_frame_count = 0
            self._eyes_closed_start = None

        self._was_closed = eyes_closed

        closed_duration = 0.0
        if self._eyes_closed_start is not None:
            closed_duration = time.time() - self._eyes_closed_start

        drowsy = closed_duration >= self.DROWSINESS_SECONDS

        status = "Closed" if eyes_closed else "Open"
        return DetectionResult(
            label=status.lower(),
            confidence=min(1.0, smoothed_ear / self.EAR_THRESHOLD) if not eyes_closed else 0.0,
            metadata={
                "left_ear": self._left_ear,
                "right_ear": self._right_ear,
                "avg_ear": self._avg_ear,
                "smoothed_ear": smoothed_ear,
                "eyes_closed": eyes_closed,
                "closed_duration": closed_duration,
                "blink_count": self._blink_count,
                "left_eye_px": self._indices_to_px(landmarks, LEFT_EYE_INDICES, w, h),
                "right_eye_px": self._indices_to_px(landmarks, RIGHT_EYE_INDICES, w, h),
            },
            alert_active=drowsy,
            alert_type="DROWSINESS" if drowsy else None,
        )

    def _no_face_result(self) -> DetectionResult:
        return DetectionResult(
            label="unknown",
            confidence=0.0,
            metadata={
                "eyes_closed": False,
                "closed_duration": 0.0,
                "blink_count": self._blink_count,
                "avg_ear": 0.0,
            },
        )

    @staticmethod
    def _landmarks_to_coords(
        landmarks: np.ndarray,
        indices: List[int],
        width: int,
        height: int,
    ) -> List[Tuple[float, float]]:
        return [(landmarks[i][0] * width, landmarks[i][1] * height) for i in indices]

    @staticmethod
    def _indices_to_px(
        landmarks: np.ndarray,
        indices: List[int],
        width: int,
        height: int,
    ) -> List[Tuple[int, int]]:
        return [
            (int(landmarks[i][0] * width), int(landmarks[i][1] * height))
            for i in indices
        ]

    def reset(self) -> None:
        self._ear_history.clear()
        self._closed_frame_count = 0
        self._eyes_closed_start = None
        self._blink_count = 0
        self._was_closed = False

    @property
    def blink_count(self) -> int:
        return self._blink_count
