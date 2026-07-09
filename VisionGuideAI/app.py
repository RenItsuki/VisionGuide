"""Application factory and public entry point."""

from __future__ import annotations

from pathlib import Path

from .ui.main_window import VisionGuideWindow
from .utils.config import AppConfig


def create_app() -> VisionGuideWindow:
    project_dir = Path(__file__).resolve().parent
    config = AppConfig.load(project_dir / "config.json")
    return VisionGuideWindow(config=config, project_dir=project_dir)


def run() -> None:
    app = create_app()
    app.mainloop()
