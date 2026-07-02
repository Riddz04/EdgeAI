"""
Camera source abstraction for EdgeGuard.

Swap ``WebcamSource`` with ``PiCameraSource`` or ``JetsonCameraSource``
on embedded deployments without changing the application controller.
"""

from __future__ import annotations

import sys
import time
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

import cv2
import numpy as np


class CameraSource(ABC):
    """Abstract camera interface for cross-platform video input."""

    @abstractmethod
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Return (success, BGR frame)."""

    @abstractmethod
    def release(self) -> None:
        """Release camera resources."""

    @property
    @abstractmethod
    def is_opened(self) -> bool:
        """Return True if the camera is ready."""

    @property
    def last_error(self) -> str:
        """Human-readable description of the last open/read failure."""
        return ""

    def reopen(self) -> bool:
        """Attempt to (re)open the camera. Override in subclasses."""
        return self.is_opened

    def set_resolution(self, width: int, height: int) -> None:
        """Optional resolution configuration."""


def _macos_camera_hint() -> str:
    app = "Cursor" if "cursor" in sys.argv[0].lower() else "Terminal"
    return (
        f"Camera access denied. On macOS go to:\n"
        f"System Settings → Privacy & Security → Camera\n"
        f"Enable access for {app} (or Python), then restart the app."
    )


class WebcamSource(CameraSource):
    """Standard USB/built-in webcam via OpenCV VideoCapture."""

    MAX_OPEN_ATTEMPTS = 3

    def __init__(self, device_id: int = 0, width: int = 640, height: int = 480) -> None:
        self._device_id = device_id
        self._width = width
        self._height = height
        self._cap: Optional[cv2.VideoCapture] = None
        self._last_error = ""
        self._candidate_devices = self._build_device_candidates(device_id)

    @staticmethod
    def _build_device_candidates(primary: int) -> List[int]:
        candidates = [primary]
        for idx in (1, 2):
            if idx not in candidates:
                candidates.append(idx)
        return candidates

    def _backend(self) -> int:
        """Prefer AVFoundation on macOS for built-in FaceTime cameras."""
        if sys.platform == "darwin" and hasattr(cv2, "CAP_AVFOUNDATION"):
            return cv2.CAP_AVFOUNDATION
        return cv2.CAP_ANY

    def open(self) -> bool:
        """Open the webcam, trying multiple device indices if needed."""
        if self._cap is not None and self._cap.isOpened():
            return True

        self.release()
        backend = self._backend()

        for device_id in self._candidate_devices:
            for attempt in range(self.MAX_OPEN_ATTEMPTS):
                cap = cv2.VideoCapture(device_id, backend)
                if cap.isOpened():
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
                    cap.set(cv2.CAP_PROP_FPS, 30)
                    # Warm-up read — first frame can fail on macOS until permission granted
                    time.sleep(0.15)
                    ok, frame = cap.read()
                    if ok and frame is not None:
                        self._cap = cap
                        self._device_id = device_id
                        self._last_error = ""
                        return True
                    cap.release()
                else:
                    if cap is not None:
                        cap.release()
                time.sleep(0.25)

        if sys.platform == "darwin":
            self._last_error = _macos_camera_hint()
        else:
            self._last_error = "No camera found. Check that a webcam is connected."
        return False

    def reopen(self) -> bool:
        """Release and re-open the camera (useful after granting macOS permission)."""
        self.release()
        return self.open()

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        if not self.open():
            return False, None
        assert self._cap is not None
        success, frame = self._cap.read()
        if not success or frame is None:
            self._last_error = "Camera read failed — retrying connection."
            self.release()
            return False, None
        return True, frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    @property
    def is_opened(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    @property
    def last_error(self) -> str:
        return self._last_error

    def set_resolution(self, width: int, height: int) -> None:
        self._width = width
        self._height = height
        if self.is_opened and self._cap is not None:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)


class PiCameraSource(CameraSource):
    """
    Raspberry Pi camera placeholder.

    Implement with ``picamera2`` when deploying to Raspberry Pi:
        from picamera2 import Picamera2
    """

    def __init__(self, width: int = 640, height: int = 480) -> None:
        self._width = width
        self._height = height
        self._opened = False
        self._picam = None
        self._last_error = ""
        try:
            from picamera2 import Picamera2  # type: ignore

            self._picam = Picamera2()
            config = self._picam.create_preview_configuration(
                main={"size": (width, height), "format": "RGB888"}
            )
            self._picam.configure(config)
            self._picam.start()
            self._opened = True
        except ImportError:
            self._last_error = "picamera2 not installed."

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        if self._picam is None:
            return False, None
        frame_rgb = self._picam.capture_array()
        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        return True, frame_bgr

    def release(self) -> None:
        if self._picam is not None:
            self._picam.stop()
            self._opened = False

    @property
    def is_opened(self) -> bool:
        return self._opened

    @property
    def last_error(self) -> str:
        return self._last_error
