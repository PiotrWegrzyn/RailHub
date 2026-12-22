"""Writes the game's own train models out as faces in metres, for Blender to build on.

Run from the repository's root: uv run python godot/blender/game_faces.py OUT_DIR NAME ...

NAME is an engine or unit, such as `general` or `general/jupiter` in another livery, which gives `eng_NAME.json`
and what runs behind it, `tnd_NAME.json`, `unit_NAME_0.json` or `tail_NAME.json`; or a car by its good and
generation, such as `coal/2`, `coal/2/empty` or `dining/2`, which gives `car_coal_2.json`.

The faces are the ones the game paints its closest picture from, x forward, y to the left of the train and z up
from the rail tops, as Blender has them.
"""

import json
import sys
from pathlib import Path

from railroads.sim.goods import Good
from railroads.ui.pixel.train_scale import MODEL_METRES
from railroads.ui.pixel.trains import MODELS, Look

PREFIXES = {Look.ENGINE: "eng", Look.TENDER: "tnd", Look.UNIT: "unit", Look.TAIL: "tail"}
GOODS = {good.name.lower(): good for good in Good}


def faces(look: object) -> list[dict]:
    """The faces of a look's close-up picture. The map is mirrored, its y down the screen, so v turns over."""
    return [
        {
            "at": [
                [round(c * MODEL_METRES * way, 5) for c, way in zip(p, (1, -1, 1), strict=True)]
                for p in f.corners
            ],
            "color": f.color,
            "normal": [f.normal[0], -f.normal[1], f.normal[2]],
            "polish": f.polish,
        }
        for f in MODELS[look]().faces
        if f.drawn(True, finest=True)
    ]


def looks(name: str) -> dict[str, object]:
    """The looks a name stands for, by the file each goes to."""
    head, *rest = name.split("/")
    if head == "dining":
        return {f"car_dining_{rest[0]}": (Look.DINING, int(rest[0]))}
    if head in GOODS:
        full = rest[1:] != ["empty"]
        return {"_".join(("car", head, *rest)): (GOODS[head], full, int(rest[0]))}
    found = {}
    for look in MODELS:
        if look[0] in PREFIXES and look[1] == head:
            tail = tuple(str(part) for part in look[2:])
            if look[0] is Look.UNIT or tail == tuple(rest):
                found["_".join((PREFIXES[look[0]], head, *tail))] = look
    return found


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:]:
        found = looks(name)
        if not found:
            sys.exit(f"The game has no model named {name}")
        for file, look in found.items():
            (out / f"{file}.json").write_text(json.dumps(faces(look)))
            print(file)


if __name__ == "__main__":
    main()
