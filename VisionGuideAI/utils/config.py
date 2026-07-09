from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(slots=True)
class AppConfig:
    model_path: str = "../yolo26n.pt"
    camera_index: int = 0
    confidence: float = 0.4
    image_size: int = 640
    repeat_delay: float = 1.5
    speech_rate: int = 185

    @classmethod
    def load(cls, path: Path) -> "AppConfig":
        if not path.exists():
            config = cls()
            config.save(path)
            return config
        values = json.loads(path.read_text(encoding="utf-8"))
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{key: value for key, value in values.items() if key in allowed})

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def resolve_model(self, project_dir: Path) -> Path:
        return (project_dir / self.model_path).resolve()
