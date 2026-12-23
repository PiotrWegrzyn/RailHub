"""Lays out the example districts of the Godot trial: two kinds for every age a town goes through, from a village to a big city.

They are laid as the game lays its own (`railroads.ui.pixel.plot_layouts`): a road along every edge of a cell, homes along it and
gardens, a green, a market, a park or a square in what is left. All stand on a map of their own, `districts.json`, two by two along
the way to the upper right; what the ground is where lies in two pictures.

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
from district_kit import CELL, HARD, SOFT
from district_towns import small_town_market, small_town_park
from district_villages import village_along_a_lane, village_round_a_green

from railroads.ui.pixel.art.plot_things import PLOT_THINGS
from railroads.ui.pixel.art.street_life import LIGHTS, PASSERS

STAGES = (
    (village_along_a_lane, village_round_a_green),
    (small_town_market, small_town_park),
    (town_square, town_garden),
    (city_square, city_avenue),
)
"""The two kinds of every age, from a village on."""


def table() -> dict[str, int]:
    """How many looks each kind of thing has."""
    looks = {kind: thing.looks for kind, thing in PLOT_THINGS.items()}
    looks |= {kind: one.looks for kind, one in PASSERS.items() if kind not in looks}
    return looks | {f"lamp_{kind}": 1 for kind in ("gas", *LIGHTS)}


def main() -> None:
    out = Path(sys.argv[1])
    district_kit.learn(table())
    laid, taken = [], set()
    for age, pair in enumerate(STAGES):
        for kind, build in enumerate(pair):
            i, j = 1 + 3 * age, 1 + 3 * kind
            taken |= {(i + a, j + b) for a in range(2) for b in range(2)}
            laid.append((build(), (i * CELL, j * CELL)))
    n = laid[0][0].ground.x.shape[0]
    across, down = math.ceil(len(laid) / 2), 2
    for name, stuffs in (("soft", SOFT), ("hard", HARD)):
        sheet = np.zeros((down * n, across * n, 4), np.uint8)
        for k, (d, _) in enumerate(laid):
            y, x = k % down * n, k // down * n
            sheet[y : y + n, x : x + n] = d.ground.picture(stuffs)
        Image.fromarray(sheet).save(out / "textures" / f"districts_{name}.png", optimize=True)
    cols, rows = 3 * len(STAGES) + 1, 7
    cells = [
        {
            "i": i,
            "j": j,
            "terrain": 0,
            "forest": False,
            "b": [["district", 6]] if (i, j) in taken else [],
        }
        for j in range(rows)
        for i in range(cols)
    ]
    districts = []
    for k, (d, place) in enumerate(laid):
        one = d.as_dict(place)
        one["ground"] = [k // down / across, k % down / down, 1 / across, 1 / down]
        one["span"] = [-district_kit.MARGIN, district_kit.SPAN + 2 * district_kit.MARGIN]
        districts.append(one)
        print(d.name, len(d.homes), "homes,", len(d.things), "things,", len(d.trees), "trees")
    (out / "districts.json").write_text(
        json.dumps({"cols": cols, "rows": rows, "cells": cells, "districts": districts})
    )


if __name__ == "__main__":
    main()
