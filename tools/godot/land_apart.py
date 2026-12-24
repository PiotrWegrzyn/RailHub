"""Says where the land of a new game parts between the Python game and the core, on every start map and on random
places: each layer of the land four rings of lots round the start and where it lies in the world, the land the game
begins on, the lots on offer, the places near and the one a station in each cell is named after. All of it is to be
equal, to the last digit.

    uv run python tools/godot/land_apart.py [--maps poland alps] [--seeds 30]

Random places are those of the seeds from 0 on. The core tells its part with `railcore --place`."""

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import product
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from compare import RAILCORE
from places import lots_within
from plain import plain

from railroads.mapgen.place_map import PIECE, PlaceMap
from railroads.maps import START_MAPS
from railroads.newgame import place_map
from railroads.places import Places
from railroads.settings import MapChoice, Settings
from railroads.sim.lots import Lots
from railroads.sim.tilemap import LAYERS, TileMap

RINGS = 4
SHOWN = 5


def land(tile_map: TileMap) -> dict[str, Any]:
    grid = tile_map.grid
    return {
        "name": tile_map.name,
        "grid": {
            "kind": grid.kind,
            "rows": grid.rows,
            "cols": grid.cols,
            "km_per_cell": grid.km_per_cell,
        },
        "bounds": plain(tile_map.bounds),
        "layers": {layer: getattr(tile_map, layer).ravel().tolist() for layer in LAYERS},
        "locked": None if tile_map.locked is None else tile_map.locked.ravel().astype(int).tolist(),
    }


def leave_out_own(place: PlaceMap) -> None:
    """Has none of the pieces of the world made that lie wholly on the place's own map: they take the most time,
    and no window shows any of them."""
    rows, cols = place.grid.shape
    place._pieces |= dict.fromkeys(product(range(rows // PIECE), range(cols // PIECE)))


def told(asked: str) -> dict[str, Any]:
    """What the core tells of the place, out of the Python game."""
    baked = next((one for one in START_MAPS if one.key == asked), None)
    settings = (
        Settings(int(asked), MapChoice.WORLD)
        if baked is None
        else Settings(0, MapChoice(baked.title))
    )
    place = place_map(settings)
    leave_out_own(place)
    lots = (
        Lots.around_middle(place.middle)
        if baked is None
        else Lots.around(place.middle, baked.start)
    )
    lots.offer(place)
    start = replace(place.window(*lots.window()), locked=lots.locked())
    near = Places.near(start.bounds)
    assert near is not None
    cells = [(row, col) for row in range(start.grid.rows) for col in range(start.grid.cols)]
    return {
        "radius": lots.radius,
        "middle": list(lots.middle),
        "start": land(start),
        "around": land(place.window(*lots.window_of(set(lots_within(1 + RINGS))))),
        "offers": [list(lot) for lot in lots.offers],
        "places": [
            list(one)
            for one in zip(
                near.names,
                near.lon.tolist(),
                near.lat.tolist(),
                near.population.tolist(),
                strict=True,
            )
        ],
        "names": [near.town_at(*start.lonlat(cell)) for cell in cells],
    }


def parted(ours: Any, theirs: Any, at: str = "") -> Iterator[str]:
    """Every value that differs, by where it is."""
    if isinstance(ours, dict) and isinstance(theirs, dict) and ours.keys() == theirs.keys():
        for name in ours:
            yield from parted(ours[name], theirs[name], f"{at}/{name}")
    elif isinstance(ours, list) and isinstance(theirs, list) and len(ours) == len(theirs):
        for number, both in enumerate(zip(ours, theirs, strict=True)):
            yield from parted(*both, f"{at}/{number}") if both[0] != both[1] else ()
    elif ours != theirs:
        yield f"{at}: {str(ours)[:80]} in Python, {str(theirs)[:80]} in the core"


def compared(asked: str) -> tuple[str, int, list[str]]:
    """The place, how many cells were looked at and where they part."""
    done = subprocess.run([RAILCORE, "--place", asked], capture_output=True, text=True, check=False)
    if done.returncode:
        return asked, 0, [done.stderr.strip()]
    ours = told(asked)
    return asked, len(ours["around"]["layers"]["terrain"]), [*parted(ours, json.loads(done.stdout))]


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--maps", nargs="*", default=[one.key for one in START_MAPS])
    args.add_argument("--seeds", type=int, default=30)
    asked = args.parse_args()
    began, cells, wrong = time.time(), 0, 0
    places = [*map(str, range(asked.seeds)), *asked.maps]  # the longest first
    with ProcessPoolExecutor() as processes:
        for name, looked_at, apart in processes.map(compared, places):
            cells += looked_at
            wrong += bool(apart)
            if apart:
                print(f"{name}: {len(apart)} apart", *apart[:SHOWN], sep="\n    ")
    if wrong:
        raise SystemExit(f"{wrong} of {len(places)} places part")
    print(f"{len(places)} places the same, {cells} cells round them, {time.time() - began:.0f} s")


if __name__ == "__main__":
    main()
