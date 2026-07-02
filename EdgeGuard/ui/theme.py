"""
EdgeGuard visual theme — modern blue automotive ADAS dashboard palette.
"""

from __future__ import annotations

from typing import Tuple


class Theme:
    """Centralized color and typography constants."""

    # BGR tuples for OpenCV overlays
    PRIMARY_BLUE: Tuple[int, int, int] = (220, 130, 30)
    DARK_BLUE: Tuple[int, int, int] = (180, 90, 15)
    ACCENT_CYAN: Tuple[int, int, int] = (255, 200, 0)
    STATUS_GREEN: Tuple[int, int, int] = (80, 200, 50)
    STATUS_YELLOW: Tuple[int, int, int] = (0, 200, 255)
    STATUS_RED: Tuple[int, int, int] = (60, 60, 220)
    TEXT_PRIMARY: Tuple[int, int, int] = (255, 255, 255)
    OVERLAY_BG: Tuple[int, int, int] = (80, 50, 20)
    MESH_COLOR: Tuple[int, int, int] = (180, 180, 80)

    # Hex colors for CustomTkinter widgets
    BG_DARK = "#0B1A2E"
    BG_PANEL = "#122640"
    BG_CARD = "#1A3352"
    BORDER = "#2A4A6B"
    TEXT_LIGHT = "#E8F1FA"
    TEXT_MUTED = "#8BA4BC"
    ACCENT = "#00B4D8"
    GREEN = "#2ECC71"
    YELLOW = "#F1C40F"
    RED = "#E74C3C"

    FONT_FAMILY = "Helvetica"
    FONT_TITLE = (FONT_FAMILY, 22, "bold")
    FONT_HEADING = (FONT_FAMILY, 14, "bold")
    FONT_BODY = (FONT_FAMILY, 12)
    FONT_SMALL = (FONT_FAMILY, 10)
    FONT_MONO = ("Courier", 11)

    CORNER_RADIUS = 12
    PANEL_PADDING = 16

    @staticmethod
    def alertness_color(score: float) -> str:
        """Return hex color for alertness score thresholds."""
        if score >= 70:
            return Theme.GREEN
        if score >= 40:
            return Theme.YELLOW
        return Theme.RED

    @staticmethod
    def alertness_bgr(score: float) -> Tuple[int, int, int]:
        """Return BGR color for alertness score overlays."""
        if score >= 70:
            return Theme.STATUS_GREEN
        if score >= 40:
            return Theme.STATUS_YELLOW
        return Theme.STATUS_RED
