"""Writes what the Godot map draws of each kind of building that has no model of its own: the colour it
shows in on the old game's map from afar and how much of its cell it takes.

    uv run python tools/godot/looks.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.sim.constructions import BuildingKind  # noqa: E402
from railroads.ui.buildings import DOTS  # noqa: E402

OUT = ROOT / "godot/game/map/looks.json"


def main() -> None:
    looks = {
        kind.value: {"colour": "#{:02x}{:02x}{:02x}".format(*DOTS[kind][0]), "dot": DOTS[kind][1]}
        for kind in BuildingKind
        if kind in DOTS
    }
    OUT.write_text(json.dumps(looks, indent=1, ensure_ascii=False) + "\n")
    print(len(looks), "kinds,", [kind.value for kind in BuildingKind if kind not in DOTS], "without")


if __name__ == "__main__":
    main()
