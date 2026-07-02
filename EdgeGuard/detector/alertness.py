"""
Alertness scoring engine and trip event logging.

Aggregates detector outputs into a 0–100 alertness score, manages active
alerts, and persists events to CSV.
"""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from detector.base_detector import DetectionResult
from utils.math_utils import clamp


@dataclass
class AlertState:
    """Tracks an active alert and its duration."""

    alert_type: str
    start_time: float = field(default_factory=time.time)
    logged: bool = False

    @property
    def duration(self) -> float:
        return time.time() - self.start_time


class AlertnessEngine:
    """
    Combines eye, yawn, and head-pose signals into a unified alertness score.

    Score starts at 100 and decreases with fatigue indicators, recovering
    slowly when the driver is attentive.
    """

    SCORE_DECAY_CLOSED = 0.35
    SCORE_DECAY_YAWN = 0.25
    SCORE_DECAY_DISTRACTION = 0.30
    SCORE_RECOVERY = 0.08
    MIN_SCORE = 0.0
    MAX_SCORE = 100.0

    def __init__(self, log_path: str = "logs/trip_logs.csv") -> None:
        self.score = 100.0
        self._score_sum = 0.0
        self._score_samples = 0
        self._active_alerts: Dict[str, AlertState] = {}
        self._total_alerts = 0
        self._session_start = time.time()
        self._log_path = Path(log_path)
        self._ensure_log_file()
        self._current_alert_message = "All Clear"
        self._alert_history: List[str] = []

    def update(
        self,
        eye_result: DetectionResult,
        yawn_result: DetectionResult,
        head_result: DetectionResult,
        face_found: bool,
    ) -> Dict:
        """Update alertness score and alert states from detector results."""
        eye_meta = eye_result.metadata
        yawn_meta = yawn_result.metadata
        head_meta = head_result.metadata

        if not face_found:
            self._current_alert_message = "No Face Detected"
            return self._build_state()

        # Decay score based on active conditions
        if eye_meta.get("eyes_closed"):
            self.score -= self.SCORE_DECAY_CLOSED
        if yawn_meta.get("yawning"):
            self.score -= self.SCORE_DECAY_YAWN
        if head_meta.get("distracted"):
            self.score -= self.SCORE_DECAY_DISTRACTION

        # Recover when attentive
        attentive = (
            not eye_meta.get("eyes_closed")
            and not yawn_meta.get("yawning")
            and not head_meta.get("distracted")
            and head_meta.get("direction") == "Forward"
        )
        if attentive:
            self.score += self.SCORE_RECOVERY

        self.score = clamp(self.score, self.MIN_SCORE, self.MAX_SCORE)
        self._score_sum += self.score
        self._score_samples += 1

        # Process alerts with priority: drowsiness > distraction > yawning
        alerts: List[tuple[str, DetectionResult]] = []
        if eye_result.alert_active:
            alerts.append(("DROWSINESS", eye_result))
        if head_result.alert_active:
            alerts.append(("DISTRACTION", head_result))
        if yawn_result.alert_active:
            alerts.append(("YAWNING", yawn_result))

        active_types = {a[0] for a in alerts}
        for alert_type, result in alerts:
            self._activate_alert(alert_type)

        for alert_type in list(self._active_alerts.keys()):
            if alert_type not in active_types:
                self._deactivate_alert(alert_type)

        self._update_alert_message(alerts)
        return self._build_state()

    def _activate_alert(self, alert_type: str) -> None:
        if alert_type not in self._active_alerts:
            self._active_alerts[alert_type] = AlertState(alert_type=alert_type)
            self._total_alerts += 1
            self._alert_history.append(alert_type)

    def _deactivate_alert(self, alert_type: str) -> None:
        if alert_type in self._active_alerts:
            state = self._active_alerts.pop(alert_type)
            if not state.logged:
                self._log_event(alert_type, state.duration)
                state.logged = True

    def _update_alert_message(self, alerts: List[tuple]) -> None:
        if not alerts:
            self._current_alert_message = "All Clear"
            return
        priority = {"DROWSINESS": 0, "DISTRACTION": 1, "YAWNING": 2}
        alerts.sort(key=lambda a: priority.get(a[0], 99))
        alert_type = alerts[0][0]
        messages = {
            "DROWSINESS": "⚠ DROWSINESS DETECTED",
            "DISTRACTION": "⚠ DISTRACTION DETECTED",
            "YAWNING": "Yawning Detected",
        }
        self._current_alert_message = messages.get(alert_type, alert_type)

    def _build_state(self) -> Dict:
        session_elapsed = time.time() - self._session_start
        avg_score = self.score
        if self._score_samples > 0:
            avg_score = self._score_sum / self._score_samples

        any_alert = len(self._active_alerts) > 0
        primary_alert = None
        if self._active_alerts:
            priority = ["DROWSINESS", "DISTRACTION", "YAWNING"]
            for p in priority:
                if p in self._active_alerts:
                    primary_alert = p
                    break

        return {
            "score": round(self.score, 1),
            "average_score": round(avg_score, 1),
            "alert_active": any_alert,
            "primary_alert": primary_alert,
            "alert_message": self._current_alert_message,
            "active_alerts": list(self._active_alerts.keys()),
            "total_alerts": self._total_alerts,
            "session_seconds": session_elapsed,
        }

    def _ensure_log_file(self) -> None:
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._log_path.exists():
            with open(self._log_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    ["Timestamp", "Alert Type", "Alertness Score", "Duration (s)"]
                )

    def _log_event(self, alert_type: str, duration: float) -> None:
        with open(self._log_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    alert_type,
                    round(self.score, 1),
                    round(duration, 2),
                ]
            )

    def flush_logs(self) -> None:
        """Log any still-active alerts on shutdown."""
        for alert_type, state in list(self._active_alerts.items()):
            if not state.logged:
                self._log_event(alert_type, state.duration)
                state.logged = True
        self._active_alerts.clear()

    def reset(self) -> None:
        self.score = 100.0
        self._score_sum = 0.0
        self._score_samples = 0
        self._active_alerts.clear()
        self._total_alerts = 0
        self._session_start = time.time()
        self._current_alert_message = "All Clear"

    @property
    def alarm_should_play(self) -> bool:
        """True when drowsiness or distraction alert requires audio."""
        return "DROWSINESS" in self._active_alerts or "DISTRACTION" in self._active_alerts
