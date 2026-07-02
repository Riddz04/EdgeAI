"""
Face detection and landmark extraction using MediaPipe Face Landmarker.

Uses the MediaPipe Tasks API (v0.10+) with a bundled TFLite model.
Provides normalized 478-point facial landmarks for downstream detectors.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python.core import base_options as base_options_lib
from mediapipe.tasks.python.vision import face_landmarker as face_landmarker_lib
from mediapipe.tasks.python.vision.core import vision_task_running_mode

from detector.base_detector import BaseDetector, DetectionResult


# MediaPipe Face Mesh landmark indices (compatible across Tasks API)
LEFT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
MOUTH_INDICES = [78, 308, 13, 14, 82, 312]
FACE_OVAL_INDICES = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
    397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
    172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109,
]
HEAD_POSE_INDICES = {
    "nose_tip": 1,
    "chin": 152,
    "left_eye": 33,
    "right_eye": 263,
    "left_mouth": 61,
    "right_mouth": 291,
}

_DEFAULT_MODEL = Path(__file__).resolve().parent.parent / "models" / "face_landmarker.task"


class FaceDetector(BaseDetector):
    """MediaPipe Face Landmarker wrapper implementing the BaseDetector interface."""

    name = "face_detector"

    def __init__(
        self,
        model_path: Optional[str] = None,
        max_num_faces: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        resolved_model = Path(model_path) if model_path else _DEFAULT_MODEL
        if not resolved_model.exists():
            raise FileNotFoundError(
                f"Face landmarker model not found at {resolved_model}. "
                "Download from: https://storage.googleapis.com/mediapipe-models/"
                "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
            )

        options = face_landmarker_lib.FaceLandmarkerOptions(
            base_options=base_options_lib.BaseOptions(
                model_asset_path=str(resolved_model),
                delegate=base_options_lib.BaseOptions.Delegate.CPU,
            ),
            running_mode=vision_task_running_mode.VisionTaskRunningMode.IMAGE,
            num_faces=max_num_faces,
            min_face_detection_confidence=min_detection_confidence,
            min_face_presence_confidence=min_tracking_confidence,
            min_tracking_confidence=min_tracking_confidence,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=False,
        )
        self._landmarker = face_landmarker_lib.FaceLandmarker.create_from_options(options)
        self._last_landmarks: Optional[np.ndarray] = None

    def detect(
        self,
        frame: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        **kwargs,
    ) -> DetectionResult:
        """Detect face and extract landmarks from BGR frame."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = self._landmarker.detect(mp_image)
        face_found = bool(results.face_landmarks)

        if face_found:
            face_lms = results.face_landmarks[0]
            lm_array = np.array(
                [[lm.x, lm.y, lm.z] for lm in face_lms],
                dtype=np.float32,
            )
            self._last_landmarks = lm_array
            return DetectionResult(
                label="face_detected",
                confidence=1.0,
                metadata={
                    "landmarks": lm_array,
                    "face_found": True,
                },
            )

        self._last_landmarks = None
        return DetectionResult(
            label="no_face",
            confidence=0.0,
            metadata={"landmarks": None, "face_found": False},
        )

    def get_landmarks_px(
        self,
        landmarks: np.ndarray,
        frame_width: int,
        frame_height: int,
    ) -> List[Tuple[int, int]]:
        """Convert normalized landmarks to pixel coordinates."""
        return [
            (int(lm[0] * frame_width), int(lm[1] * frame_height))
            for lm in landmarks
        ]

    def get_feature_points(
        self,
        landmarks: np.ndarray,
        indices: List[int],
        frame_width: int,
        frame_height: int,
    ) -> List[Tuple[int, int]]:
        """Extract specific landmark subset as pixel coordinates."""
        return [
            (int(landmarks[i][0] * frame_width), int(landmarks[i][1] * frame_height))
            for i in indices
        ]

    def reset(self) -> None:
        self._last_landmarks = None

    def close(self) -> None:
        """Release MediaPipe resources."""
        self._landmarker.close()
