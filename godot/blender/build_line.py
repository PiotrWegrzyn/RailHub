"""Builds what stands along the trial's line, in true metres: the semaphore, its arm and the bridges.

Run: blender -b --factory-startup --python godot/blender/build_line.py -- OUT_DIR [NAME ...] [--quick]

x runs along the track, y to its left and z up from the ground.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bridges
import concrete_bridge
import semaphores
import steel_bridge
import timber_trestle

BUILDS = {
    **semaphores.BUILDS,
    **bridges.BUILDS,
    **steel_bridge.BUILDS,
    **concrete_bridge.BUILDS,
    **timber_trestle.BUILDS,
}


def main() -> None:
    names = [name for name in sys.argv[sys.argv.index("--") + 2 :] if not name.startswith("--")]
    for name in names or BUILDS:
        if name in semaphores.BUILDS:
            BUILDS[name]()
        else:
            BUILDS[name]("--quick" in sys.argv)


if __name__ == "__main__":
    main()
