from __future__ import annotations

import time


class FPSCounter:
    def __init__(self, smoothing: float = 0.9) -> None:
        self.smoothing = smoothing
        self._last = time.perf_counter()
        self.value = 0.0

    def tick(self) -> float:
        now = time.perf_counter()
        instant = 1.0 / max(now - self._last, 1e-6)
        self._last = now
        self.value = instant if self.value == 0 else self.smoothing * self.value + (1 - self.smoothing) * instant
        return self.value
