"""Run VisionGuide AI.

Recommended:
    python -m VisionGuideAI.main

Also supported for VS Code / direct execution:
    python VisionGuideAI/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path


if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from VisionGuideAI.app import run
else:
    from .app import run


if __name__ == "__main__":
    run()
