from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from collections.abc import Callable

from ..utils.config import AppConfig


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent: tk.Misc, config: AppConfig, on_save: Callable[[], None]) -> None:
        super().__init__(parent)
        self.title("VisionGuide Settings")
        self.configure(bg="#10151d")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        fields = [
            ("Model path", "model_path", str),
            ("Camera index", "camera_index", int),
            ("Confidence", "confidence", float),
            ("Repeat delay (seconds)", "repeat_delay", float),
            ("Speech rate", "speech_rate", int),
        ]
        self._entries: dict[str, tuple[tk.Entry, type]] = {}
        for row, (label, key, parser) in enumerate(fields):
            tk.Label(self, text=label, bg="#10151d", fg="#dbe7f3").grid(row=row, column=0, padx=16, pady=9, sticky="w")
            entry = tk.Entry(self, width=34, bg="#1b2430", fg="white", insertbackground="white", relief="flat")
            entry.insert(0, str(getattr(config, key)))
            entry.grid(row=row, column=1, padx=16, pady=9)
            self._entries[key] = (entry, parser)
        self.error = tk.Label(self, text="", bg="#10151d", fg="#ff718b")
        self.error.grid(row=len(fields), column=0, columnspan=2)
        ttk.Button(self, text="Save", command=lambda: self._save(config, on_save)).grid(
            row=len(fields) + 1, column=0, columnspan=2, pady=16
        )

    def _save(self, config: AppConfig, on_save: Callable[[], None]) -> None:
        try:
            for key, (entry, parser) in self._entries.items():
                setattr(config, key, parser(entry.get()))
            if not 0.05 <= config.confidence <= 1.0:
                raise ValueError("Confidence must be between 0.05 and 1.0")
            if config.repeat_delay < 0:
                raise ValueError("Repeat delay cannot be negative")
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        on_save()
        self.destroy()
