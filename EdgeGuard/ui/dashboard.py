"""
EdgeGuard dashboard view — CustomTkinter ADAS-style monitoring UI.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import customtkinter as ctk
from PIL import Image, ImageTk

from ui.theme import Theme


class StatCard(ctk.CTkFrame):
    """Rounded metric card for the dashboard sidebar."""

    def __init__(
        self,
        master: Any,
        title: str,
        value: str = "--",
        icon: str = "",
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            fg_color=Theme.BG_CARD,
            corner_radius=Theme.CORNER_RADIUS,
            border_width=1,
            border_color=Theme.BORDER,
            **kwargs,
        )
        self._value_label: ctk.CTkLabel

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            header,
            text=f"{icon} {title}" if icon else title,
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_MUTED,
            anchor="w",
        ).pack(side="left")

        self._value_label = ctk.CTkLabel(
            self,
            text=value,
            font=Theme.FONT_HEADING,
            text_color=Theme.TEXT_LIGHT,
            anchor="w",
        )
        self._value_label.pack(fill="x", padx=14, pady=(0, 12))

    def set_value(self, value: str, color: Optional[str] = None) -> None:
        self._value_label.configure(text=value)
        if color:
            self._value_label.configure(text_color=color)


class Dashboard(ctk.CTk):
    """Main EdgeGuard monitoring dashboard (View layer)."""

    def __init__(self, assets_dir: Path) -> None:
        super().__init__()
        self._assets_dir = assets_dir
        self._photo_image: Optional[ImageTk.PhotoImage] = None
        self._logo_image: Optional[ctk.CTkImage] = None

        self.title("EdgeGuard — Driver Monitoring System")
        self.geometry("1280x800")
        self.minsize(1100, 700)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.configure(fg_color=Theme.BG_DARK)

        self._build_header()
        self._build_main()
        self._build_footer()
        self._tick_clock()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color=Theme.BG_PANEL, corner_radius=0, height=72)
        header.pack(fill="x")
        header.pack_propagate(False)

        logo_path = self._assets_dir / "logo.png"
        if logo_path.exists():
            pil_logo = Image.open(logo_path).resize((48, 48), Image.Resampling.LANCZOS)
            self._logo_image = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(48, 48))
            ctk.CTkLabel(header, image=self._logo_image, text="").pack(side="left", padx=(20, 8), pady=12)

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left", pady=12)
        ctk.CTkLabel(
            title_frame,
            text="EdgeGuard",
            font=Theme.FONT_TITLE,
            text_color=Theme.ACCENT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_frame,
            text="Offline Edge AI Driver Monitoring",
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.pack(side="right", padx=20)

        self._clock_label = ctk.CTkLabel(
            right, text="", font=Theme.FONT_BODY, text_color=Theme.TEXT_LIGHT
        )
        self._clock_label.pack(anchor="e")

        self._camera_status = ctk.CTkLabel(
            right, text="● Camera: Initializing", font=Theme.FONT_SMALL, text_color=Theme.YELLOW
        )
        self._camera_status.pack(anchor="e")

        self._fps_label = ctk.CTkLabel(
            right, text="FPS: --", font=Theme.FONT_SMALL, text_color=Theme.TEXT_MUTED
        )
        self._fps_label.pack(anchor="e")

    def _build_main(self) -> None:
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=12)

        # Video feed (center-left)
        video_frame = ctk.CTkFrame(
            main, fg_color=Theme.BG_PANEL, corner_radius=Theme.CORNER_RADIUS,
            border_width=1, border_color=Theme.BORDER,
        )
        video_frame.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self._video_label = ctk.CTkLabel(video_frame, text="Starting camera…", text_color=Theme.TEXT_MUTED)
        self._video_label.pack(fill="both", expand=True, padx=8, pady=8)

        self._overlay_alert = ctk.CTkLabel(
            video_frame,
            text="",
            font=(Theme.FONT_FAMILY, 18, "bold"),
            text_color=Theme.RED,
            fg_color="transparent",
        )
        self._overlay_alert.place(relx=0.5, rely=0.05, anchor="center")

        # Sidebar cards (right)
        sidebar = ctk.CTkFrame(main, fg_color="transparent", width=280)
        sidebar.pack(side="right", fill="y")
        sidebar.pack_propagate(False)

        self._card_eye = StatCard(sidebar, "Eye Status", "Open", icon="👁")
        self._card_eye.pack(fill="x", pady=(0, 10))

        self._card_head = StatCard(sidebar, "Head Pose", "Forward", icon="🧭")
        self._card_head.pack(fill="x", pady=(0, 10))

        self._card_yawn = StatCard(sidebar, "Yawning", "No", icon="😮")
        self._card_yawn.pack(fill="x", pady=(0, 10))

        self._card_score = StatCard(sidebar, "Alertness Score", "100%", icon="📊")
        self._card_score.pack(fill="x", pady=(0, 10))

        self._card_alert = StatCard(sidebar, "Current Alert", "All Clear", icon="🔔")
        self._card_alert.pack(fill="x", pady=(0, 10))

        # Bonus stats
        bonus = ctk.CTkFrame(
            sidebar, fg_color=Theme.BG_CARD, corner_radius=Theme.CORNER_RADIUS,
            border_width=1, border_color=Theme.BORDER,
        )
        bonus.pack(fill="x", pady=(4, 0))

        ctk.CTkLabel(
            bonus, text="Session Stats", font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w", padx=14, pady=(10, 4))

        self._stat_blinks = ctk.CTkLabel(bonus, text="Blinks: 0", font=Theme.FONT_BODY, text_color=Theme.TEXT_LIGHT, anchor="w")
        self._stat_blinks.pack(fill="x", padx=14)

        self._stat_yawns = ctk.CTkLabel(bonus, text="Total Yawns: 0", font=Theme.FONT_BODY, text_color=Theme.TEXT_LIGHT, anchor="w")
        self._stat_yawns.pack(fill="x", padx=14)

        self._stat_alerts = ctk.CTkLabel(bonus, text="Total Alerts: 0", font=Theme.FONT_BODY, text_color=Theme.TEXT_LIGHT, anchor="w")
        self._stat_alerts.pack(fill="x", padx=14)

        self._stat_session = ctk.CTkLabel(bonus, text="Session: 00:00", font=Theme.FONT_BODY, text_color=Theme.TEXT_LIGHT, anchor="w")
        self._stat_session.pack(fill="x", padx=14)

        self._stat_avg = ctk.CTkLabel(bonus, text="Avg Alertness: 100%", font=Theme.FONT_BODY, text_color=Theme.TEXT_LIGHT, anchor="w")
        self._stat_avg.pack(fill="x", padx=14, pady=(0, 12))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=Theme.BG_PANEL, corner_radius=0, height=36)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        ctk.CTkLabel(
            footer,
            text="EdgeGuard v1.0  |  100% Offline  |  No Cloud Required",
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_MUTED,
        ).pack(pady=8)

    def _tick_clock(self) -> None:
        self._clock_label.configure(text=datetime.now().strftime("%H:%M:%S  •  %b %d, %Y"))
        self.after(1000, self._tick_clock)

    def update_frame(self, frame_rgb: Any, display_size: tuple[int, int]) -> None:
        """Update the live webcam feed with a PIL/RGB numpy frame."""
        pil_image = Image.fromarray(frame_rgb)
        pil_image = pil_image.resize(display_size, Image.Resampling.LANCZOS)
        self._photo_image = ImageTk.PhotoImage(image=pil_image)
        self._video_label.configure(image=self._photo_image, text="")

    def show_camera_placeholder(self, message: str) -> None:
        """Show instructions when the camera is unavailable."""
        self._video_label.configure(image=None, text="")
        self._overlay_alert.configure(text="Camera Offline", text_color=Theme.RED)
        # Wrap long permission hints for the video area
        wrapped = message.replace("\n", "\n")
        self._video_label.configure(
            text=f"📷  {wrapped}",
            text_color=Theme.TEXT_MUTED,
            font=(Theme.FONT_FAMILY, 13),
            wraplength=520,
            justify="center",
        )

    def update_stats(self, state: Dict[str, Any]) -> None:
        """Refresh all dashboard cards from controller state."""
        eye = state.get("eye_status", "Unknown")
        eye_color = Theme.RED if eye == "Closed" else Theme.GREEN
        self._card_eye.set_value(eye, eye_color)

        head = state.get("head_pose", "Unknown")
        head_color = Theme.YELLOW if head != "Forward" else Theme.GREEN
        self._card_head.set_value(head, head_color)

        yawning = state.get("yawning", False)
        self._card_yawn.set_value("Yes" if yawning else "No", Theme.YELLOW if yawning else Theme.GREEN)

        score = state.get("alertness_score", 100)
        score_text = f"{score:.0f}%"
        self._card_score.set_value(score_text, Theme.alertness_color(score))

        alert_msg = state.get("alert_message", "All Clear")
        alert_color = Theme.GREEN
        if "DROWSINESS" in alert_msg or "DISTRACTION" in alert_msg:
            alert_color = Theme.RED
        elif "Yawning" in alert_msg:
            alert_color = Theme.YELLOW
        self._card_alert.set_value(alert_msg, alert_color)
        self._overlay_alert.configure(
            text=alert_msg if alert_msg != "All Clear" and alert_msg != "No Face Detected" else ""
        )

        self._stat_blinks.configure(text=f"Blinks: {state.get('blink_count', 0)}")
        self._stat_yawns.configure(text=f"Total Yawns: {state.get('total_yawns', 0)}")
        self._stat_alerts.configure(text=f"Total Alerts: {state.get('total_alerts', 0)}")

        session_sec = int(state.get("session_seconds", 0))
        mins, secs = divmod(session_sec, 60)
        self._stat_session.configure(text=f"Session: {mins:02d}:{secs:02d}")
        self._stat_avg.configure(
            text=f"Avg Alertness: {state.get('average_score', 100):.0f}%",
            text_color=Theme.alertness_color(state.get("average_score", 100)),
        )

        cam_ok = state.get("camera_ok", False)
        self._camera_status.configure(
            text=f"● Camera: {'Active' if cam_ok else 'Offline'}",
            text_color=Theme.GREEN if cam_ok else Theme.RED,
        )
        self._fps_label.configure(text=f"FPS: {state.get('fps', 0):.1f}")

    def on_close(self, callback) -> None:
        self.protocol("WM_DELETE_WINDOW", callback)
