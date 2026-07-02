"""
Abstract detector interface for EdgeGuard.

All rule-based and future TensorFlow Lite detectors implement this contract
so the application controller can swap backends without UI changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import numpy as np


@dataclass
class DetectionResult:
    """Standardized output from any detector implementation."""

    label: str
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    alert_active: bool = False
    alert_type: Optional[str] = None


class BaseDetector(ABC):
    """
    Abstract base class for all EdgeGuard detectors.

  Subclasses must implement ``detect`` and return a ``DetectionResult``.
  Future TFLite-backed detectors should subclass this and load models in
  ``__init__`` without changing the rest of the application.
    """

    name: str = "base_detector"

    @abstractmethod
    def detect(
        self,
        frame: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        **kwargs: Any,
    ) -> DetectionResult:
        """Run detection on a single video frame."""

    def reset(self) -> None:
        """Reset internal state between sessions. Override if needed."""

    @property
    def is_ready(self) -> bool:
        """Return True when the detector is initialized and usable."""
        return True
