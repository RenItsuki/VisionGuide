from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import cv2

from ..detection.detector import YoloDetector
from ..detection.distance import estimate_distance
from ..detection.models import Detection
from ..detection.navigation import NavigationEngine, grid_cell_for, region_for
from ..speech.speech_queue import SpeechQueue
from ..utils.config import AppConfig
from ..utils.fps import FPSCounter
from .landing_page import make_button
from .settings import SettingsDialog


class VisionGuideWindow(tk.Tk):
    BG = "#0b1017"
    PANEL = "#131c27"
    TEXT = "#edf5fc"
    MUTED = "#9fb0c3"
    ACCENT = "#37d4a7"

    def __init__(self, config: AppConfig, project_dir: Path) -> None:
        super().__init__()
        self.config_data = config
        self.project_dir = project_dir
        self.title("VisionGuide AI")
        self.geometry("1180x760")
        self.minsize(900, 650)
        self.configure(bg=self.BG)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._running = threading.Event()
        self._events: queue.Queue[tuple[str, object]] = queue.Queue(maxsize=3)
        self._worker: threading.Thread | None = None
        self._photo = None
        self._build_ui()
        self.speech = SpeechQueue(lambda value: self._emit("voice", value), rate=config.speech_rate)
        self.after(30, self._poll_events)

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=self.BG)
        header.pack(fill="x", padx=30, pady=(24, 14))
        tk.Label(header, text="VISIONGUIDE", font=("Segoe UI Semibold", 13), fg=self.ACCENT, bg=self.BG).pack(anchor="w")
        tk.Label(header, text="AI Navigation Assistant", font=("Segoe UI Semibold", 28), fg=self.TEXT, bg=self.BG).pack(anchor="w")
        tk.Label(header, text="Real-time scene guidance for safer independent movement", font=("Segoe UI", 11), fg=self.MUTED, bg=self.BG).pack(anchor="w", pady=(3, 0))

        body = tk.Frame(self, bg=self.BG)
        body.pack(fill="both", expand=True, padx=30)
        self.video = tk.Label(body, bg="#05080c", fg=self.MUTED, text="Camera preview\n\nPress Start Detection", font=("Segoe UI", 16))
        self.video.pack(side="left", fill="both", expand=True)

        side = tk.Frame(body, bg=self.PANEL, width=280)
        side.pack(side="right", fill="y", padx=(18, 0))
        side.pack_propagate(False)
        tk.Label(side, text="CONTROLS", font=("Segoe UI Semibold", 10), fg=self.MUTED, bg=self.PANEL).pack(anchor="w", padx=22, pady=(24, 12))
        self.start_button = make_button(side, "Start Detection", self.start, accent=True)
        self.start_button.pack(fill="x", padx=20, pady=6)
        self.stop_button = make_button(side, "Stop Detection", self.stop)
        self.stop_button.pack(fill="x", padx=20, pady=6)
        make_button(side, "Settings", self.open_settings).pack(fill="x", padx=20, pady=6)
        make_button(side, "Exit", self.close).pack(fill="x", padx=20, pady=6)
        tk.Label(side, text="CURRENT GUIDANCE", font=("Segoe UI Semibold", 10), fg=self.MUTED, bg=self.PANEL).pack(anchor="w", padx=22, pady=(28, 8))
        self.guidance = tk.Label(side, text="Ready when you are.", wraplength=230, justify="left", font=("Segoe UI Semibold", 15), fg=self.TEXT, bg=self.PANEL)
        self.guidance.pack(anchor="w", padx=22)

        status = tk.Frame(self, bg=self.PANEL)
        status.pack(fill="x", padx=30, pady=(16, 24))
        self.status_vars = {key: tk.StringVar(value=value) for key, value in {
            "Camera": "Ready", "AI": "Not loaded", "Voice": "Starting", "FPS": "0.0"
        }.items()}
        for column, (label, variable) in enumerate(self.status_vars.items()):
            cell = tk.Frame(status, bg=self.PANEL)
            cell.grid(row=0, column=column, sticky="ew", padx=18, pady=12)
            status.grid_columnconfigure(column, weight=1)
            tk.Label(cell, text=label.upper(), font=("Segoe UI Semibold", 9), fg=self.MUTED, bg=self.PANEL).pack(anchor="w")
            tk.Label(cell, textvariable=variable, font=("Segoe UI Semibold", 12), fg=self.TEXT, bg=self.PANEL).pack(anchor="w")

    def start(self) -> None:
        if self._running.is_set():
            return
        self._running.set()
        self.start_button.configure(state="disabled")
        self._worker = threading.Thread(target=self._camera_loop, name="vision", daemon=True)
        self._worker.start()

    def stop(self) -> None:
        self._running.clear()
        self.speech.clear()
        self.start_button.configure(state="normal")
        self.status_vars["Camera"].set("Stopped")
        self.status_vars["FPS"].set("0.0")

    def close(self) -> None:
        self.stop()
        self.speech.close()
        self.destroy()

    def open_settings(self) -> None:
        if self._running.is_set():
            messagebox.showinfo("Stop detection", "Stop detection before changing settings.")
            return
        SettingsDialog(self, self.config_data, lambda: self.config_data.save(self.project_dir / "config.json"))

    def _camera_loop(self) -> None:
        try:
            self._emit("ai", "Loading")
            detector = YoloDetector(self.config_data.resolve_model(self.project_dir), self.config_data.confidence)
            self._emit("ai", f"Loaded ({len(detector.names)} classes)")
            capture = cv2.VideoCapture(self.config_data.camera_index, cv2.CAP_DSHOW)
            if not capture.isOpened():
                raise RuntimeError(f"Could not open camera {self.config_data.camera_index}")
            self._emit("camera", "Active")
            navigation = NavigationEngine(self.config_data.repeat_delay)
            fps = FPSCounter()
            while self._running.is_set():
                ok, frame = capture.read()
                if not ok:
                    raise RuntimeError("Camera stopped returning frames")
                detections = detector.detect(frame)
                height, width = frame.shape[:2]
                guidance = navigation.evaluate(detections, (width, height))
                if guidance:
                    self.speech.say(guidance.message, guidance.emergency)
                    self._emit("guidance", guidance.message)
                self._draw(frame, detections, navigation)
                self._emit("frame", frame)
                self._emit("fps", fps.tick())
        except Exception as exc:
            self._emit("error", str(exc))
        finally:
            if "capture" in locals():
                capture.release()
            self._running.clear()
            self._emit("stopped", None)

    @staticmethod
    def _draw(frame, detections: list[Detection], navigation: NavigationEngine) -> None:
        height, width = frame.shape[:2]
        for x in (width // 3, width * 2 // 3):
            cv2.line(frame, (x, 0), (x, height), (80, 95, 110), 1)
        for y in (height // 3, height * 2 // 3):
            cv2.line(frame, (0, y), (width, y), (80, 95, 110), 1)
        for detection in detections:
            x1, y1, x2, y2 = detection.box
            cell = grid_cell_for(detection, (width, height)).value
            distance = estimate_distance(detection, (width, height)).value
            motion = "moving" if navigation.is_moving(detection, (width, height)) else "still"
            color = (70, 170, 255) if motion == "moving" else (70, 215, 170)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            track = f" #{detection.track_id}" if detection.track_id is not None else ""
            text = f"{detection.label}{track} {detection.confidence:.0%} | {cell} | {motion} | {distance}"
            cv2.putText(frame, text, (x1, max(20, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, color, 2, cv2.LINE_AA)

    def _emit(self, event: str, value: object) -> None:
        try:
            self._events.put_nowait((event, value))
        except queue.Full:
            try:
                self._events.get_nowait()
            except queue.Empty:
                pass
            try:
                self._events.put_nowait((event, value))
            except queue.Full:
                pass

    def _poll_events(self) -> None:
        latest_frame = None
        try:
            while True:
                event, value = self._events.get_nowait()
                if event == "frame":
                    latest_frame = value
                elif event == "fps":
                    self.status_vars["FPS"].set(f"{float(value):.1f}")
                elif event == "guidance":
                    self.guidance.configure(text=str(value))
                elif event == "voice":
                    self.status_vars["Voice"].set(str(value))
                elif event == "ai":
                    self.status_vars["AI"].set(str(value))
                elif event == "camera":
                    self.status_vars["Camera"].set(str(value))
                elif event == "error":
                    self.guidance.configure(text=f"Error: {value}")
                    self.status_vars["Camera"].set("Error")
                elif event == "stopped":
                    self.start_button.configure(state="normal")
        except queue.Empty:
            pass
        if latest_frame is not None:
            self._show_frame(latest_frame)
        if self.winfo_exists():
            self.after(30, self._poll_events)

    def _show_frame(self, frame) -> None:
        from PIL import Image, ImageTk

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        max_width = max(320, self.video.winfo_width())
        max_height = max(240, self.video.winfo_height())
        image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
        self._photo = ImageTk.PhotoImage(image)
        self.video.configure(image=self._photo, text="")
