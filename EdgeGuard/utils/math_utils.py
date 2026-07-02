"""
Geometric calculations for facial feature analysis.

EAR (Eye Aspect Ratio) and MAR (Mouth Aspect Ratio) are industry-standard
heuristic metrics used in driver monitoring systems.
"""

from __future__ import annotations

from typing import Iterable, Sequence, Tuple

import numpy as np


def euclidean_distance(p1: Sequence[float], p2: Sequence[float]) -> float:
    """Compute Euclidean distance between two 2D/3D points."""
    return float(np.linalg.norm(np.array(p1) - np.array(p2)))


def eye_aspect_ratio(eye_points: Iterable[Sequence[float]]) -> float:
    """
    Calculate Eye Aspect Ratio (EAR) from six landmark points.

    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)

    Lower values indicate eye closure.
    """
    points = list(eye_points)
    if len(points) < 6:
        return 0.0

    vertical_1 = euclidean_distance(points[1], points[5])
    vertical_2 = euclidean_distance(points[2], points[4])
    horizontal = euclidean_distance(points[0], points[3])

    if horizontal == 0:
        return 0.0

    return (vertical_1 + vertical_2) / (2.0 * horizontal)


def mouth_aspect_ratio(mouth_points: Iterable[Sequence[float]]) -> float:
    """
    Calculate Mouth Aspect Ratio (MAR) from six lip landmark points.

    Higher values indicate mouth opening (yawning).
    """
    points = list(mouth_points)
    if len(points) < 6:
        return 0.0

    vertical_1 = euclidean_distance(points[2], points[10] if len(points) > 10 else points[3])
    vertical_2 = euclidean_distance(points[4], points[8] if len(points) > 8 else points[5])
    horizontal = euclidean_distance(points[0], points[6] if len(points) > 6 else points[3])

    if horizontal == 0:
        return 0.0

    return (vertical_1 + vertical_2) / (2.0 * horizontal)


def mouth_aspect_ratio_simple(
    top: Sequence[float],
    bottom: Sequence[float],
    left: Sequence[float],
    right: Sequence[float],
) -> float:
    """Simplified MAR using four mouth corner landmarks."""
    vertical = euclidean_distance(top, bottom)
    horizontal = euclidean_distance(left, right)
    if horizontal == 0:
        return 0.0
    return vertical / horizontal


def clamp(value: float, low: float, high: float) -> float:
    """Clamp *value* to the inclusive range [low, high]."""
    return max(low, min(high, value))


def moving_average(values: Sequence[float], window: int = 5) -> float:
    """Return the mean of the last *window* values."""
    if not values:
        return 0.0
    subset = values[-window:]
    return float(np.mean(subset))


def landmark_to_pixel(
    landmark: Sequence[float],
    frame_width: int,
    frame_height: int,
) -> Tuple[int, int]:
    """Convert normalized MediaPipe landmark to pixel coordinates."""
    x = int(landmark[0] * frame_width)
    y = int(landmark[1] * frame_height)
    return x, y
