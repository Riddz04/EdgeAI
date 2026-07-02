"""
TensorFlow Lite detector placeholder for future Edge AI integration.

This module demonstrates how to swap rule-based detectors with a TFLite
model without modifying the application controller or UI layer.

Usage (future):
    detector = TFLiteDetector(model_path="models/drowsiness.tflite")
    result = detector.detect(frame)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import numpy as np

from detector.base_detector import BaseDetector, DetectionResult


class TFLiteDetector(BaseDetector):
    """
    Placeholder TensorFlow Lite detector implementing BaseDetector.

    Replace the ``detect`` body with actual inference once a model is trained.
    The interpreter is lazily loaded to avoid import errors when TFLite is
    not installed.
    """

    name = "tflite_detector"

    def __init__(
        self,
        model_path: str = "models/drowsiness.tflite",
        input_size: tuple[int, int] = (224, 224),
        score_threshold: float = 0.5,
    ) -> None:
        self._model_path = Path(model_path)
        self._input_size = input_size
        self._score_threshold = score_threshold
        self._interpreter: Any = None
        self._input_details: Any = None
        self._output_details: Any = None
        self._loaded = False

    def _load_model(self) -> bool:
        """Lazy-load TFLite interpreter when model file exists."""
        if self._loaded:
            return True
        if not self._model_path.exists():
            return False
        try:
            import tflite_runtime.interpreter as tflite  # type: ignore
        except ImportError:
            try:
                import tensorflow.lite as tflite  # type: ignore
            except ImportError:
                return False

        self._interpreter = tflite.Interpreter(model_path=str(self._model_path))
        self._interpreter.allocate_tensors()
        self._input_details = self._interpreter.get_input_details()
        self._output_details = self._interpreter.get_output_details()
        self._loaded = True
        return True

    def detect(
        self,
        frame: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        **kwargs: Any,
    ) -> DetectionResult:
        """
        Run TFLite inference on the frame.

        Currently returns a placeholder result when no model is present.
        """
        if not self._load_model():
            return DetectionResult(
                label="model_not_loaded",
                confidence=0.0,
                metadata={
                    "message": (
                        f"Place a .tflite model at {self._model_path} and install "
                        "tensorflow or tflite-runtime to enable inference."
                    ),
                },
            )

        import cv2

        resized = cv2.resize(frame, self._input_size)
        input_data = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)
        self._interpreter.set_tensor(self._input_details[0]["index"], input_data)
        self._interpreter.invoke()
        output = self._interpreter.get_tensor(self._output_details[0]["index"])
        score = float(output[0][0]) if output.ndim > 1 else float(output[0])
        drowsy = score >= self._score_threshold

        return DetectionResult(
            label="drowsy" if drowsy else "alert",
            confidence=score,
            metadata={"raw_score": score},
            alert_active=drowsy,
            alert_type="DROWSINESS" if drowsy else None,
        )

    @property
    def is_ready(self) -> bool:
        return self._loaded or self._model_path.exists()
