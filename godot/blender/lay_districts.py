"""Lays out the example districts of the Godot trial: two kinds for every age a town goes through, from a village to a city of
blocks of flats.

They are laid as the game lays its own (`railroads.ui.pixel.plot_layouts`): a road along every edge of a cell, homes along it and
gardens, a green, a market, a park or a square in what is left. All stand on a map of their own, `districts.json`, on both sides of
the trial's railway; what the ground is where lies in two pictures.

    uv run python godot/blender/lay_districts.py godot
    godot --path godot -- --layout=districts.json --squares --iso
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))

import district_kit
from district_cities import city_avenue, city_square, town_garden, town_square
from district_flats import city_flats, estate
from district_kit import CELL, HARD, SOFT, District
from district_orchard import SORTS, orchard
from district_towns import small_town_market, small_town_park
from district_villages import village_along_a_lane, village_round_a_green
from estate_things import ESTATE_THINGS

from railroads.ui.pixel.art.plot_things import PLOT_THINGS
from railroads.ui.pixel.art.street_life import LIGHTS, PASSERS

STAGES = (
    (village_along_a_lane, village_round_a_green),
    (small_town_market, small_town_park),
    (town_square, town_garden),
    (city_square, city_avenue),
    (city_flats, estate),
)
"""The two kinds of every age, from a village on."""
PLACES = (
    ((18, 8), (19, 4)),
    ((15, 8), (16, 4)),
    ((12, 8), (10, 4)),
    ((7, 8), (7, 4)),
    ((4, 8), (4, 4)),
)
"""Where each stands, below and above the line the trial's trains run along (`main.gd`): the bigger a town, the bigger its station."""
FIELDS = {
    "farm": ((20, 8), (21, 9), (18, 10), (21, 4), (20, 2), (22, 5)),
    "orchard": ((20, 9), (19, 10), (21, 5), (19, 2)),
}
"""The farms round the villages."""
COLS, ROWS = 23, 12


def table() -> dict[str, int]:
    """How many looks each kind of thing has."""
    looks = {kind: thing.looks for kind, thing in PLOT_THINGS.items()}
    looks |= {kind: one.looks for kind, one in PASSERS.items() if kind not in looks}
    looks |= {kind: many for kind, (_, many, _) in ESTATE_THINGS.items()}
    return looks | {f"lamp_{kind}": 1 for kind in ("gas", *LIGHTS)}


def main() -> None:
    out = Path(sys.argv[1])
    district_kit.learn(table())
    laid, taken = [], {cell: kind for kind, cells in FIELDS.items() for cell in cells}
    for pair, places in zip(STAGES, PLACES, strict=True):
        for build, (i, j) in zip(pair, places, strict=True):
            taken |= {(i + a, j + b): "district" for a in range(2) for b in range(2)}
            laid.append((build(), (i * CELL, j * CELL)))
    for name, stuffs in (("soft", SOFT), ("hard", HARD)):
        pictured([d for d, _ in laid], stuffs, out / "textures" / f"districts_{name}.png")
    cells = [
        {
            "i": i,
            "j": j,
            "terrain": 0,
            "forest": False,
            "b": [[taken[i, j], 6]] if (i, j) in taken else [],
        }
        for j in range(ROWS)
        for i in range(COLS)
    ]
    districts = told(laid)
    (out / "districts.json").write_text(
        json.dumps({"cols": COLS, "rows": ROWS, "cells": cells, "districts": districts})
    )
    orchards = [orchard(look) for look in range(len(SORTS))]
    pictured(orchards, SOFT, out / "textures" / "orchards.png")
    (out / "orchards.json").write_text(
        json.dumps({"districts": told([(d, (0.0, 0.0)) for d in orchards])})
    )


def pictured(laid: list[District], stuffs: tuple[str, ...], path: Path) -> None:
    """What the ground of some districts is where, side by side in one picture, two rows of them when they are many."""
    n, (across, down) = laid[0].ground.x.shape[0], spread(len(laid))
    sheet = np.zeros((down * n, across * n, 4), np.uint8)
    for k, d in enumerate(laid):
        y, x = k % down * n, k // down * n
        sheet[y : y + n, x : x + n] = d.ground.picture(stuffs)
    Image.fromarray(sheet).save(path, optimize=True)


def spread(many: int) -> tuple[int, int]:
    down = 2 if many > 4 else 1
    return math.ceil(many / down), down


def told(laid: list[tuple[District, tuple[float, float]]]) -> list[dict]:
    """Districts as the scene reads them, each with its part of the pictures of their ground."""
    across, down = spread(len(laid))
    all_told = []
    for k, (d, place) in enumerate(laid):
        one = d.as_dict(place)
        one["ground"] = [k // down / across, k % down / down, 1 / across, 1 / down]
        all_told.append(one)
        print(d.name, len(d.homes), "homes,", len(d.things), "things,", len(d.trees), "trees")
    return all_told


if __name__ == "__main__":
    main()
