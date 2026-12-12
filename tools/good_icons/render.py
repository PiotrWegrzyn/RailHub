"""Renders the goods as small models on a lit stage, each into <out>/<good>.png with a picture of
the model alone beside it (<good>.mask.png) for its outline; sheet.py then makes the game's icons
of them. Every models*.py here gives a MODELS map of goods to the functions building them.

Run with: blender -b --factory-startup -P tools/good_icons/render.py -- build/good_icons [goods]
"""

import importlib
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import lib

MODELS = {}
for path in sorted(HERE.glob("models*.py")):
    MODELS.update(importlib.import_module(path.stem).MODELS)

args = sys.argv[sys.argv.index("--") + 1 :]
out = Path(args[0])
out.mkdir(parents=True, exist_ok=True)
for name in args[1:] or list(MODELS):
    started = time.time()
    lib.reset()
    MODELS[name]()
    lib.fit(lib.bpy.context.scene.camera)
    lib.render(str(out / f"{name}.png"))
    print(f"rendered {name} in {time.time() - started:.1f}s", flush=True)
