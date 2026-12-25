"""Builds the works and pits drawn anew after real places (since 2026-12-25): the foundry, the distillery, the potato farm's
farmstead, the sand pit and the clay pit, each in a module of its own.

    blender -b --factory-startup --python godot/blender/build_real.py -- godot/models [NAME ...]
"""

import importlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

BUILT = {
    "foundry": "real_foundry",
    "distillery": "real_distillery",
    "potato_farm": "real_potato_farm",
    "sand_pit": "real_sand_pit",
    "clay_pit": "real_clay_pit",
}


def main() -> None:
    names = sys.argv[sys.argv.index("--") + 2 :] or list(BUILT)
    for name in names:
        began = time.time()
        getattr(importlib.import_module(BUILT[name]), name)()
        print(f"REAL {name} took {time.time() - began:.1f} s", flush=True)


if __name__ == "__main__":
    main()
