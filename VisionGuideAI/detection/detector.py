from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import Detection


class YoloDetector:
    """Thin adapter around Ultralytics; the rest of the app stays framework-neutral."""

    def __init__(self, model_path: Path, confidence: float = 0.4, tracker: str = "bytetrack.yaml") -> None:
        from ultralytics import YOLO

        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        self.model = YOLO(str(model_path))
        self.confidence = confidence
        self.tracker = tracker
        self.names: dict[int, str] = self.model.names

    def detect(self, frame: Any) -> list[Detection]:
        results = self.model.track(
            frame,
            persist=True,
            tracker=self.tracker,
            conf=self.confidence,
            verbose=False,
        )
        boxes = results[0].boxes
        if boxes is None:
            return []
        xyxy = boxes.xyxy.int().cpu().tolist()
        classes = boxes.cls.int().cpu().tolist()
        confidences = boxes.conf.cpu().tolist()
        ids = boxes.id.int().cpu().tolist() if boxes.id is not None else [None] * len(xyxy)
        return [
            Detection(tuple(box), float(conf), int(class_id), self.names[int(class_id)], track_id)
            for box, conf, class_id, track_id in zip(xyxy, confidences, classes, ids, strict=True)
        ]
