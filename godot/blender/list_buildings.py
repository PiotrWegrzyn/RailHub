"""Lists the models of the old game's buildings for the map: which stand for a kind of building, and for farms their farmstead.

    PYTHONPATH=src uv run python godot/blender/list_buildings.py

writes `godot/models/buildings.json`: `models`, the looks of each kind by the kind's name, its own model and any further ones of the
same name with a number from 2 up; `steads`, by the kind of farm, its
farmstead as `model` (and `mild`, the one it has where it is not hot), where the middle of its yard lies from the cell's as `at`
(x, z) and how far its buildings reach round where they stand there as `feet` (x, z and reach), all in metres and by the
model's name; and `ports`, by the kind of port, the model of it for each way the water may lie from it as `facing`, against the
clock from the way x runs, the `quay` along a side with water past it and the `corner` between two such, both made for the side
x runs to and the corner clockwise from it. Only what there is a model of is listed."""

import json
import math
import struct
from pathlib import Path

import numpy as np

from railroads.sim.constructions import BUILDING_RULES, CELL_SPACE, PORT_KINDS, BuildingKind
from railroads.ui.pixel.ground_palette import FIELD_KINDS, HERD_KINDS
from railroads.ui.pixel.scenery import BUILDING_SPRITES, VARIED_SPRITES

MODELS = Path(__file__).resolve().parents[1] / "models"
CELL = 73.0
OUT = 0.42 * CELL
"""How far from the middle of its cell the yard of a farmstead lies, towards the corner at the back (`ui/building_spots.py`)."""
BACK = math.radians(150)
"""Which corner that is, against the clock from the way x runs."""
WHOLE = {*HERD_KINDS, BuildingKind.MINK_FARM}
"""Farms whose model fills their cell, animals and all."""
ANEW = {
    BuildingKind.HOUSE,
    BuildingKind.FLATS,
    BuildingKind.FARM,
    BuildingKind.ORCHARD,
}
"""Houses, blocks of flats, wheat farms and orchards were drawn anew for the look trial (`build_homes.py`, `build_blocks.py`, `build_farms.py`)."""
NEW = {
    "club": "tavern",
    "juice works": "winery",
    "big juice works": "big_winery",
    "mega juice works": "mega_winery",
}
"""Kinds the game has got since this tool's own copy of it was cut, and what the old game shows for them."""
TALL = 1.8
LOWER = {"potato_farm": 1.2}
"""From how many metres up a farmstead counts as standing there: as high as a man, or lower where heaps and wagons fill its yard."""


def solid(name: str) -> np.ndarray:
    """Where a model stands higher than `TALL`: x and z of its corners."""
    data = (MODELS / f"{name}.glb").read_bytes()
    long = struct.unpack_from("<I", data, 12)[0]
    model, rest = json.loads(data[20 : 20 + long]), data[28 + long :]
    found = []
    for mesh in model["meshes"]:
        if mesh["name"] != "body":
            continue
        for piece in mesh["primitives"]:
            one = model["accessors"][piece["attributes"]["POSITION"]]
            start = model["bufferViews"][one["bufferView"]].get("byteOffset", 0)
            found.append(np.frombuffer(rest, "<f4", one["count"] * 3, start).reshape(-1, 3))
    at = np.concatenate(found)
    return at[at[:, 1] > LOWER.get(name, TALL)][:, [0, 2]]


def feet(name: str, many: int = 4) -> list[list[float]]:
    """Circles over what stands in a farmstead: the middle of each and how far it reaches."""
    at = np.unique(np.round(solid(name) * 2) / 2, axis=0)
    middles = [at[0]]
    while len(middles) < many:
        middles.append(at[np.argmax(np.min([np.hypot(*(at - m).T) for m in middles], axis=0))])
    for _ in range(12):
        own = np.argmin([np.hypot(*(at - m).T) for m in middles], axis=0)
        middles = [
            at[own == k].mean(axis=0) if (own == k).any() else m for k, m in enumerate(middles)
        ]
    found = []
    for k, middle in enumerate(middles):
        far = np.hypot(*(at[own == k] - middle).T)
        if len(far):
            found.append([round(float(c), 1) for c in (*middle, max(1.5, np.quantile(far, 0.95)))])
    return found


def main() -> None:
    there = {path.stem for path in MODELS.glob("*.glb")}
    models, steads, ports = {}, {}, {}
    for kind in PORT_KINDS:
        name = BUILDING_SPRITES[kind]
        facing = {str(way): f"{name}_{(60 - way) % 360}" for way in range(0, 360, 60)}
        if set(facing.values()) <= there:
            ports[kind.value] = {
                "facing": facing,
                "quay": f"{name}_quay",
                "corner": f"{name}_corner",
            }
    for kind in BuildingKind:
        if kind in ANEW or kind not in BUILDING_SPRITES and kind not in VARIED_SPRITES:
            continue
        name = VARIED_SPRITES.get(kind) or BUILDING_SPRITES[kind]
        looks = [name, *(f"{name}_{k}" for k in range(2, 10))]
        if kind in VARIED_SPRITES:
            looks = [f"{name}_{k}" for k in range(30)]
        looks = [look for look in looks if look in there]
        if not looks:
            continue
        if kind in FIELD_KINDS or kind in WHOLE:
            fills = kind in WHOLE
            spot = (
                [0.0, 0.0]
                if fills
                else [round(OUT * math.cos(BACK), 2), round(-OUT * math.sin(BACK), 2)]
            )
            steads[kind.value] = {
                "model": name,
                "at": spot,
                "fills": fills,
                "feet": {name: feet(name)},
            }
            if f"{name}_beet" in there:
                steads[kind.value] |= {"mild": f"{name}_beet"}
                steads[kind.value]["feet"][f"{name}_beet"] = feet(f"{name}_beet")
        else:
            models[kind.value] = looks
    models |= {kind: [name] for kind, name in NEW.items() if name in there}
    found = {"models": models, "steads": steads, "ports": ports}
    (MODELS / "buildings.json").write_text(json.dumps(found, indent=1) + "\n")
    whole = sum(
        rules.space == CELL_SPACE for kind, rules in BUILDING_RULES.items() if kind.value in models
    )
    drawn = {*models, *steads, *ports, *(kind.value for kind in ANEW)}
    missing = [kind.value for kind in BuildingKind if kind.value not in drawn] or ["none"]
    print(
        f"{len(models)} kinds, {whole} of them over a whole cell, {len(steads)} farms and {len(ports)} ports; no model of: {', '.join(missing)}"
    )


if __name__ == "__main__":
    main()
