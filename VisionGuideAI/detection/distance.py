from __future__ import annotations

from enum import Enum

from .models import Detection


class DistanceBand(str, Enum):
    VERY_CLOSE = "very close"
    CLOSE = "nearby"
    MEDIUM = "ahead"
    FAR = "far away"


def area_ratio(detection: Detection, frame_size: tuple[int, int]) -> float:
    width, height = frame_size
    x1, y1, x2, y2 = detection.box
    return max(0, x2 - x1) * max(0, y2 - y1) / max(1, width * height)


def estimate_distance(detection: Detection, frame_size: tuple[int, int]) -> DistanceBand:
    """Estimate proximity from box area; this is guidance, not metric depth."""
    ratio = area_ratio(detection, frame_size)
    if ratio >= 0.32:
        return DistanceBand.VERY_CLOSE
    if ratio >= 0.14:
        return DistanceBand.CLOSE
    if ratio >= 0.035:
        return DistanceBand.MEDIUM
    return DistanceBand.FAR
