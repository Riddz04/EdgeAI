"""
Audio alarm manager for EdgeGuard alerts.

Uses pygame mixer when available. Falls back to macOS ``afplay`` when pygame
cannot load (common when OpenCV and pygame both bundle SDL on macOS).
"""

from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional


class AlarmManager:
    """Thread-safe looping alarm with pygame or system-audio fallback."""

    def __init__(self, alarm_path: Path) -> None:
        self._alarm_path = alarm_path
        self._playing = False
        self._lock = threading.Lock()
        self._backend: Optional[str] = None
        self._sound = None
        self._afplay_proc: Optional[subprocess.Popen] = None

        if self._init_pygame():
            self._backend = "pygame"
        elif sys.platform == "darwin" and alarm_path.exists():
            self._backend = "afplay"
            print("[AlarmManager] Using macOS afplay fallback for audio alerts.")
        else:
            print("[AlarmManager] No audio backend available — alerts will be visual only.")

    def _init_pygame(self) -> bool:
        try:
            import pygame

            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            if self._alarm_path.exists():
                self._sound = pygame.mixer.Sound(str(self._alarm_path))
            else:
                self._sound = self._generate_fallback_tone()
            return True
        except Exception as exc:
            print(f"[AlarmManager] Pygame unavailable ({exc}) — trying fallback.")
            return False

    def _generate_fallback_tone(self):
        """Generate a simple beep if alarm.wav is missing."""
        import numpy as np
        import pygame

        sample_rate = 22050
        duration = 0.4
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        wave = (np.sin(2 * np.pi * 880 * t) * 32767 * 0.5).astype(np.int16)
        return pygame.sndarray.make_sound(wave)

    def _start_afplay(self) -> None:
        if self._afplay_proc is not None and self._afplay_proc.poll() is None:
            return
        loop_cmd = f'while true; do afplay "{self._alarm_path}"; done'
        self._afplay_proc = subprocess.Popen(
            ["bash", "-c", loop_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def _stop_afplay(self) -> None:
        if self._afplay_proc is not None and self._afplay_proc.poll() is None:
            self._afplay_proc.terminate()
            try:
                self._afplay_proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self._afplay_proc.kill()
        self._afplay_proc = None

    def start(self) -> None:
        """Start looping alarm if not already playing."""
        with self._lock:
            if self._playing:
                return
            if self._backend == "pygame" and self._sound is not None:
                self._sound.play(loops=-1)
                self._playing = True
            elif self._backend == "afplay":
                self._start_afplay()
                self._playing = True

    def stop(self) -> None:
        """Stop the alarm."""
        with self._lock:
            if not self._playing:
                return
            if self._backend == "pygame" and self._sound is not None:
                self._sound.stop()
            elif self._backend == "afplay":
                self._stop_afplay()
            self._playing = False

    def update(self, should_play: bool) -> None:
        """Start or stop alarm based on alert state."""
        if should_play:
            self.start()
        else:
            self.stop()

    def shutdown(self) -> None:
        """Release audio resources."""
        self.stop()
        if self._backend == "pygame":
            try:
                import pygame

                if pygame.mixer.get_init():
                    pygame.mixer.quit()
            except Exception:
                pass
