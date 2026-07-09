from __future__ import annotations

import base64
import os
import queue
import subprocess
import threading
from collections.abc import Callable


class SpeechQueue:
    def __init__(self, on_status: Callable[[str], None] | None = None, rate: int = 185) -> None:
        self._queue: queue.PriorityQueue[tuple[int, int, str]] = queue.PriorityQueue()
        self._counter = 0
        self._stop = threading.Event()
        self._on_status = on_status or (lambda _status: None)
        self._rate = rate
        self._engine = None
        self._speech_process: subprocess.Popen | None = None
        self._thread = threading.Thread(target=self._worker, name="speech", daemon=True)
        self._thread.start()

    def say(self, message: str, emergency: bool = False) -> None:
        if emergency:
            self.clear()
            # pyttsx3's Windows driver accepts stop from another thread. This
            # lets a hazard preempt a lower-priority sentence already playing.
            if self._engine is not None:
                try:
                    self._engine.stop()
                except RuntimeError:
                    pass
            self._stop_current_process()
        self._counter += 1
        self._queue.put((0 if emergency else 1, self._counter, message))

    def clear(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                return

    def close(self) -> None:
        self._stop.set()
        self.clear()
        self._stop_current_process()

    def _worker(self) -> None:
        if os.name == "nt":
            self._on_status("Ready")
            self._windows_sapi_worker()
            return

        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", self._rate)
            self._engine = engine
            self._on_status("Ready")
        except Exception:
            self._on_status("Unavailable (install pyttsx3)")
            return
        while not self._stop.is_set():
            try:
                _, _, message = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                self._on_status("Speaking")
                engine.say(message)
                engine.runAndWait()
            finally:
                self._on_status("Ready")
                self._queue.task_done()
        self._engine = None

    def _windows_sapi_worker(self) -> None:
        while not self._stop.is_set():
            try:
                _, _, message = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                self._on_status("Speaking")
                self._speak_with_windows_sapi(message)
            finally:
                self._on_status("Ready")
                self._queue.task_done()

    def _speak_with_windows_sapi(self, message: str) -> None:
        text = message.replace("'", "''")
        sapi_rate = max(-10, min(10, round((self._rate - 185) / 18)))
        script = "\n".join(
            [
                "Add-Type -AssemblyName System.Speech",
                "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer",
                f"$synth.Rate = {sapi_rate}",
                "$synth.Volume = 100",
                f"$synth.Speak('{text}')",
                "$synth.Dispose()",
            ]
        )
        encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        self._speech_process = subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        self._speech_process.wait()
        self._speech_process = None

    def _stop_current_process(self) -> None:
        process = self._speech_process
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
