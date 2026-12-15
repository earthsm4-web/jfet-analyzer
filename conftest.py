"""Pytest bootstrap: make the flat ``src/`` modules importable without packaging."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
