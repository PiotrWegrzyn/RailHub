"""Writes the land round a start that the player can buy there, as the world doesn't grow in the Godot
version: the place's own land with nobody living on it, and each lot near the start as it comes when bought
in the start's year, grown by itself from the start of history as railroads.land grows it.

    uv run python tools/godot/places.py SAVE.save godot/data/places/poland-1868.json [--rings 3]
    uv run python tools/godot/places.py --new poland --year 1850 --seed 7 godot/data/places/new-poland-1850.json

A start finds the file of its own name (start.py), so write the place first. It holds
- "bounds": where the place's own map lies in the world,
- "window": the rows and columns of it the rest covers, as top row, left column, rows and columns: every
  lot that can come into view while the player buys those here,
- "layers": a list of numbers for each layer of the land in the window, row by row, or in "runs" the same
  as [value, cells on end, value, cells on end, ...] where that is shorter,
- "lots": for each lot within `rings` rings of the seven a game starts on that has land enough to be sold
  and isn't the player's: "lot"; "changed", what growing changed of its land, as [row, col, value, ...] by
  layer; "built", [row, col, [kinds]] in the order they went up; and "names", the places stations there are
  named after that the start doesn't know. Rows and columns are the window's.
Every lot grows by random numbers of its own, so the file comes out the same every time."""

import argparse
import sys
import time
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from multiprocessing import get_context
from multiprocessing.reduction import ForkingPickler
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

import numpy as np
import numpy.typing as npt
from parts import building
from plain import plain
from start import game_asked_for, written

from railroads.land import TOP_UP_SHARE, _grow_novelties, quarter_of_top_ups
from railroads.mapgen.seeding import seed_growth_steps
from railroads.newgame import place_map
from railroads.places import (
    NEAREST_KM,
    REACH_KM,
    REACH_KM_PER_SCALE,
    SCALE_PEOPLE,
    Places,
)
from railroads.saves import SavedGame
from railroads.settings import Settings
from railroads.sim.clock import HISTORY_START, MONTHS_PER_YEAR
from railroads.sim.constructions import Building
from railroads.sim.geo import KM_PER_DEGREE_LAT
from railroads.sim.grids import BoolGrid, Cell
from railroads.sim.growth import Growth
from railroads.sim.ladders import GROWTH
from railroads.sim.lots import LEAST_LAND, Lot, Lots, Window
from railroads.sim.steps import finish
from railroads.sim.tilemap import LAYERS, Terrain, TileMap
from railroads.sim.tiles import activate

# How many lots grow at once, each in a process of its own.
SIDE_BY_SIDE = 3

type Grown = tuple[Growth, np.random.Generator]


def frozen[K, V](items: Mapping[K, V]) -> MappingProxyType[K, V]:
    return MappingProxyType(items)


# The boards and rules hold mappings nobody may change, which processes can't hand each other as they are.
ForkingPickler.register(MappingProxyType, lambda held: (frozen, (dict(held),)))


def place_of(saved: SavedGame, rings: int = 3) -> dict[str, object]:
    """What the file of a game's place holds, as told above."""
    lots, settings = saved.game.lots, saved.settings
    if lots is None or settings is None:
        raise SystemExit("This game has no land around it to sell")
    place = place_map(settings)
    sold = [
        lot
        for lot in lots_within(1 + rings)
        if steps_out(lot) > 1
        and lot not in lots.owned
        and lots.land_share(lot, place) >= LEAST_LAND
    ]
    window = lots.window_of(lots_seen_in(lots, lots.window_of(lots.owned | set(sold))))
    land = place.window(*window)
    known = Places.near(land.bounds)
    names = saved.game.railway.name_of.places
    told = [] if names is None else [tuple(one) for one in building.places(saved, names)]
    found = []
    for lot, (grown, rng) in zip(sold, all_grown(saved, sold), strict=True):
        _grow_novelties(saved.game, grown, rng)
        there = lots.window_of({lot})
        at = there[0] - window[0], there[1] - window[1]
        inside = lots.in_lots(there, {lot})
        bare = place.window(*there)
        found.append(
            {
                "lot": lot,
                "changed": changed(bare, grown.constructions.tile_map, inside, at),
                "built": built(grown, at),
                "names": [
                    one for one in named_after(bare, inside, known) if tuple(one) not in told
                ],
            }
        )
    return plain(
        {"bounds": place.middle.bounds, "window": window} | layers_of(land) | {"lots": found}
    )


def steps_out(lot: Lot) -> int:
    """How many lots a lot is from the one in the middle."""
    q, r = lot
    return max(abs(q), abs(r), abs(q + r))


def lots_within(steps: int) -> list[Lot]:
    side = range(-steps, steps + 1)
    return [(q, r) for q in side for r in side if steps_out((q, r)) <= steps]


def lots_seen_in(lots: Lots, window: Window) -> set[Lot]:
    """Every lot with a cell in a window of the place's map, as a game's map shows them."""
    q, r = lots.lots_of(window)
    return set(zip(q.ravel().tolist(), r.ravel().tolist(), strict=True))


def all_grown(saved: SavedGame, sold: Sequence[Lot]) -> Iterable[Grown]:
    """The lots grown up to the game's year, in their order."""
    game = saved.game
    with ProcessPoolExecutor(
        SIDE_BY_SIDE, get_context("spawn"), activate, (game.railway.tiles,)
    ) as processes:
        yield from processes.map(
            partial(grown_alone, saved.settings, game.lots, game.growth.year), sold
        )


def grown_alone(settings: Settings, lots: Lots, year: int, lot: Lot) -> Grown:
    """One lot grown as railroads.land.buy_lot_steps does it, and its random numbers to go on with."""
    window = lots.window_of({lot})
    inside = lots.in_lots(window, {lot})
    rng = np.random.default_rng([settings.seed, *(one % 2**32 for one in lot)])
    grown = finish(
        seed_growth_steps(
            replace(place_map(settings).window(*window), locked=~inside),
            rng,
            replace(GROWTH, top_ups=quarter_of_top_ups(rng), orders_share=TOP_UP_SHARE),
            months=(year - HISTORY_START) * MONTHS_PER_YEAR,
        )
    )
    return grown, rng


def changed(bare: TileMap, grown: TileMap, inside: BoolGrid, at: Cell) -> dict[str, list[int]]:
    found = {}
    for layer in LAYERS:
        now = getattr(grown, layer)
        cells = np.argwhere((now != getattr(bare, layer)) & inside)
        if len(cells):
            values = now[cells[:, 0], cells[:, 1]]
            found[layer] = np.column_stack([cells + at, values]).ravel().tolist()
    return found


def built(grown: Growth, at: Cell) -> list[list[object]]:
    found = []
    for (row, col), here in grown.constructions.cells():
        kinds = [one.kind for one in here if isinstance(one, Building)]
        if kinds:
            found.append([row + at[0], col + at[1], kinds])
    return found


def named_after(land: TileMap, inside: BoolGrid, known: Places | None) -> list[list[object]]:
    """The places stations on the land of a lot are named after (Places.town_at)."""
    if known is None or not known.names:
        return []
    reach = REACH_KM + REACH_KM_PER_SCALE * np.sqrt(known.population / SCALE_PEOPLE)
    used: set[int] = set()
    for cell in np.argwhere(inside & (land.terrain == Terrain.LAND)).tolist():
        lon, lat = land.lonlat(tuple(cell))
        dx = (known.lon - lon) * KM_PER_DEGREE_LAT * np.cos(np.radians(lat))
        distance = np.hypot(dx, (known.lat - lat) * KM_PER_DEGREE_LAT)
        depth = distance / reach
        deepest, closest = int(np.argmin(depth)), int(np.argmin(distance))
        if depth[deepest] <= 1.0:
            used.add(deepest)
        elif distance[closest] <= NEAREST_KM:
            used.add(closest)
    return [
        [known.names[i], float(known.lon[i]), float(known.lat[i]), int(known.population[i])]
        for i in sorted(used)
    ]


def layers_of(land: TileMap) -> dict[str, dict[str, list[int]]]:
    whole, runs = {}, {}
    for layer in LAYERS:
        values = getattr(land, layer).ravel()
        short = in_runs(values)
        if len(short) < values.size:
            runs[layer] = short
        else:
            whole[layer] = values.tolist()
    return {"layers": whole, "runs": runs}


def in_runs(values: npt.NDArray[np.integer]) -> list[int]:
    starts = np.flatnonzero(np.diff(values, prepend=values[0] + 1))
    lengths = np.diff(starts, append=values.size)
    return np.column_stack([values[starts], lengths]).ravel().tolist()


def main() -> None:
    began = time.time()
    args = argparse.ArgumentParser()
    args.add_argument("--rings", type=int, default=3)
    saved, asked = game_asked_for(args)
    place = place_of(saved, asked.rings)
    size = written(asked.out, place)
    many = len(place["lots"])
    print(f"{asked.out.stem}: {many} lots in {size:.2f} MB, {time.time() - began:.0f} s")


if __name__ == "__main__":
    main()
