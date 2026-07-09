from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class TrackMemory:
    last_announced: float = 0.0
    last_seen: float = 0.0
    center: tuple[float, float] = (0.0, 0.0)
    motion_streak: int = 0
    moving: bool = False


def moved_significantly(
    old: tuple[float, float], new: tuple[float, float], frame_size: tuple[int, int], threshold: float = 0.12
) -> bool:
    width, height = frame_size
    dx = (new[0] - old[0]) / max(1, width)
    dy = (new[1] - old[1]) / max(1, height)
    return (dx * dx + dy * dy) ** 0.5 >= threshold


def motion_detected(
    old: tuple[float, float], new: tuple[float, float], frame_size: tuple[int, int], threshold: float = 0.008
) -> bool:
    """Detect per-frame box movement while filtering ordinary detector jitter."""
    return moved_significantly(old, new, frame_size, threshold)
