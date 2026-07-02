"""
Yawn detection using Mouth Aspect Ratio (MAR).

Detects prolonged mouth opening indicative of yawning and fatigue.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Deque, List, Optional, Tuple

import numpy as np

from detector.base_detector import BaseDetector, DetectionResult
from utils.math_utils import mouth_aspect_ratio_simple, moving_average


# Mouth landmark indices: left corner, right corner, upper lip, lower lip
MOUTH_LEFT = 78
MOUTH_RIGHT = 308
MOUTH_TOP = 13
MOUTH_BOTTOM = 14
MOUTH_CONTOUR = [78, 81, 13, 311, 308, 402, 14, 178]


class YawnDetector(BaseDetector):
    """Rule-based yawn detector using MAR threshold and duration."""

    name = "yawn_detector"

    MAR_THRESHOLD = 0.55
    YAWN_HOLD_SECONDS = 1.2

    def __init__(self) -> None:
        self._mar_history: Deque[float] = deque(maxlen=20)
        self._yawn_start: Optional[float] = None
        self._yawning = False
        self._total_yawns = 0
        self._current_mar = 0.0
        self._yawn_registered = False

    def detect(
        self,
        frame: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        **kwargs,
    ) -> DetectionResult:
        """Compute MAR and detect yawning from facial landmarks."""
        if landmarks is None:
            return DetectionResult(
                label="unknown",
                confidence=0.0,
                metadata={
                    "yawning": False,
                    "mar": 0.0,
                    "total_yawns": self._total_yawns,
                },
            )

        h, w = frame.shape[:2]
        left = (landmarks[MOUTH_LEFT][0] * w, landmarks[MOUTH_LEFT][1] * h)
        right = (landmarks[MOUTH_RIGHT][0] * w, landmarks[MOUTH_RIGHT][1] * h)
        top = (landmarks[MOUTH_TOP][0] * w, landmarks[MOUTH_TOP][1] * h)
        bottom = (landmarks[MOUTH_BOTTOM][0] * w, landmarks[MOUTH_BOTTOM][1] * h)

        self._current_mar = mouth_aspect_ratio_simple(top, bottom, left, right)
        self._mar_history.append(self._current_mar)
        smoothed_mar = moving_average(list(self._mar_history), window=3)

        mouth_open = smoothed_mar > self.MAR_THRESHOLD
        now = time.time()

        if mouth_open:
            if self._yawn_start is None:
                self._yawn_start = now
            yawn_duration = now - self._yawn_start
            if yawn_duration >= self.YAWN_HOLD_SECONDS and not self._yawn_registered:
                self._total_yawns += 1
                self._yawn_registered = True
            self._yawning = yawn_duration >= self.YAWN_HOLD_SECONDS
        else:
            self._yawn_start = None
            self._yawning = False
            self._yawn_registered = False

        mouth_px = self._contour_px(landmarks, w, h)

        return DetectionResult(
            label="yawning" if self._yawning else "normal",
            confidence=min(1.0, smoothed_mar / self.MAR_THRESHOLD) if mouth_open else 0.0,
            metadata={
                "yawning": self._yawning,
                "mouth_open": mouth_open,
                "mar": self._current_mar,
                "smoothed_mar": smoothed_mar,
                "total_yawns": self._total_yawns,
                "mouth_px": mouth_px,
            },
            alert_active=self._yawning,
            alert_type="YAWNING" if self._yawning else None,
        )

    def _contour_px(
        self,
        landmarks: np.ndarray,
        width: int,
        height: int,
    ) -> List[Tuple[int, int]]:
        return [
            (int(landmarks[i][0] * width), int(landmarks[i][1] * height))
            for i in MOUTH_CONTOUR
        ]

    def reset(self) -> None:
        self._mar_history.clear()
        self._yawn_start = None
        self._yawning = False
        self._total_yawns = 0
        self._yawn_registered = False

    @property
    def total_yawns(self) -> int:
        return self._total_yawns
