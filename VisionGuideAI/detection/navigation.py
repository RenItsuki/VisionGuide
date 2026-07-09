from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum

from .distance import DistanceBand, area_ratio, estimate_distance
from .models import Detection
from .tracker import TrackMemory, motion_detected, moved_significantly


class Region(str, Enum):
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


class GridCell(str, Enum):
    UPPER_LEFT = "upper left"
    UPPER_MIDDLE = "upper middle"
    UPPER_RIGHT = "upper right"
    MIDDLE_LEFT = "middle left"
    CENTER = "center"
    MIDDLE_RIGHT = "middle right"
    LOWER_LEFT = "lower left"
    LOWER_MIDDLE = "lower middle"
    LOWER_RIGHT = "lower right"


@dataclass(frozen=True, slots=True)
class Guidance:
    message: str
    emergency: bool = False
    detection: Detection | None = None
    moving: bool = False


PRIORITY = {
    "person": 1,
    "car": 2,
    "bus": 2,
    "truck": 2,
    "train": 2,
    "bicycle": 3,
    "motorcycle": 4,
    "chair": 5,
    "table": 6,
    "dining table": 6,
    "door": 7,
}


def region_for(detection: Detection, frame_width: int) -> Region:
    x, _ = detection.center
    if x < frame_width / 3:
        return Region.LEFT
    if x > frame_width * 2 / 3:
        return Region.RIGHT
    return Region.CENTER


def grid_cell_for(detection: Detection, frame_size: tuple[int, int]) -> GridCell:
    """Return one of nine screen locations using the detection box center."""
    width, height = frame_size
    x, y = detection.center
    column = 0 if x < width / 3 else 2 if x > width * 2 / 3 else 1
    row = 0 if y < height / 3 else 2 if y > height * 2 / 3 else 1
    cells = (
        (GridCell.UPPER_LEFT, GridCell.UPPER_MIDDLE, GridCell.UPPER_RIGHT),
        (GridCell.MIDDLE_LEFT, GridCell.CENTER, GridCell.MIDDLE_RIGHT),
        (GridCell.LOWER_LEFT, GridCell.LOWER_MIDDLE, GridCell.LOWER_RIGHT),
    )
    return cells[row][column]


class NavigationEngine:
    def __init__(self, repeat_delay: float = 1.5) -> None:
        self.repeat_delay = repeat_delay
        self._tracks: dict[str, TrackMemory] = {}
        self._last_clear_message = 0.0

    def reset(self) -> None:
        self._tracks.clear()
        self._last_clear_message = 0.0

    def evaluate(
        self,
        detections: list[Detection],
        frame_size: tuple[int, int],
        now: float | None = None,
    ) -> Guidance | None:
        now = time.monotonic() if now is None else now
        relevant = [d for d in detections if d.label.lower() in PRIORITY or area_ratio(d, frame_size) >= 0.02]
        if not relevant:
            self._expire(now)
            if now - self._last_clear_message >= 4.0:
                self._last_clear_message = now
                return Guidance("Path is clear.")
            return None

        ordered = sorted(
            relevant,
            key=lambda d: (PRIORITY.get(d.label.lower(), 99), -area_ratio(d, frame_size), -d.confidence),
        )
        candidate = ordered[0]
        band = estimate_distance(candidate, frame_size)
        region = region_for(candidate, frame_size[0])
        cell = grid_cell_for(candidate, frame_size)

        previous: dict[str, TrackMemory | None] = {}
        for detection in relevant:
            key = self._track_key(detection, frame_size)
            old = self._tracks.get(key)
            previous[key] = old
            raw_motion = old is not None and motion_detected(old.center, detection.center, frame_size)
            streak = min(3, old.motion_streak + 1) if raw_motion and old else max(0, old.motion_streak - 1) if old else 0
            self._tracks[key] = TrackMemory(
                last_announced=old.last_announced if old else 0.0,
                last_seen=now,
                center=detection.center,
                motion_streak=streak,
                moving=streak >= 2,
            )

        key = self._track_key(candidate, frame_size)
        memory = self._tracks[key]
        old_memory = previous[key]
        moving = memory.moving
        newly_moving = moving and (old_memory is None or not old_memory.moving)
        emergency = region is Region.CENTER and band is DistanceBand.VERY_CLOSE
        emergency_due = emergency and (memory is None or now - memory.last_announced >= 1.0)
        should_announce = (
            emergency_due
            or old_memory is None
            or newly_moving
            or now - memory.last_announced >= self.repeat_delay
            or (old_memory is not None and moved_significantly(old_memory.center, candidate.center, frame_size))
        )
        if should_announce:
            memory.last_announced = now
        self._expire(now)
        if not should_announce:
            return None

        message = self._message(candidate, region, cell, band, ordered, frame_size, emergency, moving)
        return Guidance(message, emergency=emergency, detection=candidate, moving=moving)

    def _message(
        self,
        detection: Detection,
        region: Region,
        cell: GridCell,
        band: DistanceBand,
        all_detections: list[Detection],
        frame_size: tuple[int, int],
        emergency: bool,
        moving: bool,
    ) -> str:
        label = detection.label.capitalize()
        direction = self._suggest_direction(detection, all_detections, frame_size)
        if emergency:
            return f"Stop! {label} directly ahead. {direction}"
        if moving:
            position = "ahead" if region is Region.CENTER else f"to your {region.value}"
            return f"Moving {label.lower()} {position}, in the {cell.value}. {direction}"
        return f"{label} detected in the {cell.value}, {band.value}. {direction}"

    @staticmethod
    def _blocked(detections: list[Detection], region: Region, frame_size: tuple[int, int]) -> bool:
        return any(region_for(d, frame_size[0]) is region and area_ratio(d, frame_size) >= 0.06 for d in detections)

    def _suggest_direction(
        self, candidate: Detection, detections: list[Detection], frame_size: tuple[int, int]
    ) -> str:
        region = region_for(candidate, frame_size[0])
        left_blocked = self._blocked([d for d in detections if d is not candidate], Region.LEFT, frame_size)
        right_blocked = self._blocked([d for d in detections if d is not candidate], Region.RIGHT, frame_size)
        if region is Region.LEFT:
            return "Move right."
        if region is Region.RIGHT:
            return "Move left."
        if left_blocked and right_blocked:
            return "Stop; both sides are blocked."
        if left_blocked:
            return "Move right."
        if right_blocked:
            return "Move left."
        return "Move slightly right."

    def is_moving(self, detection: Detection, frame_size: tuple[int, int]) -> bool:
        memory = self._tracks.get(self._track_key(detection, frame_size))
        return bool(memory and memory.moving)

    @staticmethod
    def _track_key(detection: Detection, frame_size: tuple[int, int]) -> str:
        identity = detection.track_id if detection.track_id is not None else grid_cell_for(detection, frame_size).value
        return f"{detection.label.lower()}:{identity}"

    def _expire(self, now: float) -> None:
        self._tracks = {key: value for key, value in self._tracks.items() if now - value.last_seen < 2.0}
