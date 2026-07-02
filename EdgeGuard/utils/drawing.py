"""
OpenCV drawing utilities for EdgeGuard video overlays.
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from ui.theme import Theme


def draw_translucent_panel(
    frame: np.ndarray,
    top_left: Tuple[int, int],
    bottom_right: Tuple[int, int],
    color: Tuple[int, int, int] = Theme.OVERLAY_BG,
    alpha: float = 0.55,
) -> None:
    """Draw a semi-transparent rectangle overlay on *frame*."""
    x1, y1 = top_left
    x2, y2 = bottom_right
    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def draw_status_banner(
    frame: np.ndarray,
    text: str,
    color: Tuple[int, int, int],
    y_offset: int = 40,
) -> None:
    """Draw a centered alert banner at the top of the frame."""
    h, w = frame.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.9
    thickness = 2
    (text_w, text_h), _ = cv2.getTextSize(text, font, scale, thickness)
    x = (w - text_w) // 2
    y = y_offset + text_h
    draw_translucent_panel(frame, (x - 20, y - text_h - 10), (x + text_w + 20, y + 10), color, 0.7)
    cv2.putText(frame, text, (x, y), font, scale, Theme.TEXT_PRIMARY, thickness, cv2.LINE_AA)


def draw_landmark_points(
    frame: np.ndarray,
    points: Iterable[Tuple[int, int]],
    color: Tuple[int, int, int] = Theme.ACCENT_CYAN,
    radius: int = 2,
) -> None:
    """Draw small circles at landmark pixel positions."""
    for x, y in points:
        cv2.circle(frame, (x, y), radius, color, -1, lineType=cv2.LINE_AA)


def draw_eye_contour(
    frame: np.ndarray,
    points: List[Tuple[int, int]],
    closed: bool,
) -> None:
    """Highlight eye region with color based on open/closed state."""
    color = Theme.STATUS_RED if closed else Theme.STATUS_GREEN
    if len(points) >= 2:
        pts = np.array(points, dtype=np.int32)
        cv2.polylines(frame, [pts], True, color, 1, cv2.LINE_AA)
    draw_landmark_points(frame, points, color)


def draw_mouth_contour(
    frame: np.ndarray,
    points: List[Tuple[int, int]],
    yawning: bool,
) -> None:
    """Highlight mouth region."""
    color = Theme.STATUS_YELLOW if yawning else Theme.ACCENT_CYAN
    if len(points) >= 2:
        pts = np.array(points, dtype=np.int32)
        cv2.polylines(frame, [pts], False, color, 1, cv2.LINE_AA)


def draw_face_mesh(
    frame: np.ndarray,
    landmarks_px: Sequence[Tuple[int, int]],
    connections: Optional[Iterable[Tuple[int, int]]] = None,
) -> None:
    """Draw lightweight face mesh wireframe."""
    if connections:
        for i, j in connections:
            if i < len(landmarks_px) and j < len(landmarks_px):
                cv2.line(
                    frame,
                    landmarks_px[i],
                    landmarks_px[j],
                    Theme.MESH_COLOR,
                    1,
                    cv2.LINE_AA,
                )
    draw_landmark_points(frame, landmarks_px, Theme.MESH_COLOR, radius=1)


def draw_fps(frame: np.ndarray, fps: float) -> None:
    """Draw FPS counter in top-left corner."""
    cv2.putText(
        frame,
        f"FPS: {fps:.1f}",
        (12, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        Theme.TEXT_PRIMARY,
        2,
        cv2.LINE_AA,
    )
