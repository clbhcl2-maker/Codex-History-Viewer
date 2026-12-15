"""Resolve state independently of the working directory and the Codex profile."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODEX = Path(os.getenv("CODEX_HOME") or Path.home()/".codex").resolve()
DATA = (Path(os.getenv("LOCALAPPDATA") or Path.home()/"AppData"/"Local")/"CodexLighthouse").resolve()
if DATA.is_relative_to(CODEX):
    raise ValueError("Choose separate Codex and Lighthouse data directories.")

