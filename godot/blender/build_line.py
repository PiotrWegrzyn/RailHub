"""Builds what stands along the trial's line, in true metres: the semaphore and its arm.

Run: blender -b --factory-startup --python godot/blender/build_line.py -- OUT_DIR [NAME ...] [--quick]

x runs along the track, y to its left and z up from the ground.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import semaphores

BUILDS = {**semaphores.BUILDS}


def main() -> None:
    names = [name for name in sys.argv[sys.argv.index("--") + 2 :] if not name.startswith("--")]
    for name in names or BUILDS:
        BUILDS[name]()


if __name__ == "__main__":
    main()
