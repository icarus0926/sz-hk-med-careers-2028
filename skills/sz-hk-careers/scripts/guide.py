"""Stable entry point through the local skill directory or its junction."""

import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[3] / "career.py"), run_name="__main__")
