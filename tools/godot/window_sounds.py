"""Writes the sounds the Python game makes (railroads.ui.sounds) into godot/game/windows/sounds/.

    uv run python tools/godot/window_sounds.py"""

import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.ui.sounds import MAKERS, RATE

OUT = ROOT / "godot" / "game" / "windows" / "sounds"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, made in MAKERS.items():
        with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((made() * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    main()
