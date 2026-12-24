"""How the world grows: the luck its next draws come from, what its chances can't be worked out from again, how
long buildings have starved, what supply levels put up so far, the one-off buildings and what history built.
Where lines of buildings are named, they go by their first kind."""

import json

import numpy as np
import numpy.typing as npt
from mended import renew
from plain import plain

from railroads.saves import SavedGame
from railroads.sim.constructions import BuildingKind
from railroads.sim.growth import Growth
from railroads.sim.novelties import Novelties
from railroads.sim.points import Points
from railroads.sim.tiles import Tile


def part(saved: SavedGame) -> dict[str, object]:
    growth = saved.game.growth
    renew(growth)
    return {
        "luck": luck(saved.rng),
        "odds": {"served": served(growth), "shut": shut(growth), "highest": highest(growth)},
        "starving": starving(growth),
        "died_out": growth.died_out,
        "ordered_year": growth._ordered_year,
        "known": [kind for kind in BuildingKind if kind in growth._known],
        "ordering": [tile for tile in Tile if tile in growth._ordering_tiles],
        "novelties": novelties(growth.novelties),
        "history": growth.happenings is not None,
        # The towns they opened by.
        "gun_factories": [] if growth.happenings is None else growth.happenings.gun_factories,
        "garrisons": garrisons(growth),
    }


def luck(rng: np.random.Generator) -> dict[str, object]:
    """Where the generator stands, numbers of 128 bits as four of 32, the highest first."""
    held = rng.bit_generator.state

    def words(number: int) -> list[int]:
        return [number >> low & 0xFFFFFFFF for low in (96, 64, 32, 0)]

    return {
        "state": words(held["state"]["state"]),
        "step": words(held["state"]["inc"]),
        "left": held["uinteger"] if held["has_uint32"] else None,
    }


def cells_of(growth: Growth, flats: npt.NDArray[np.intp]) -> list[list[int]]:
    return [[*divmod(flat, growth.grid.cols)] for flat in flats.tolist()]


def served(growth: Growth) -> dict[Points | BuildingKind, list[object]]:
    """The served points of each kind and of each line whose own breed it, where there are any."""
    channels = [*Points, *(place.ladder.kinds[0] for place in growth._places)]
    found = {}
    for channel in channels:
        points = growth._served.get(channel)
        if points is None or not (points > 0).any():
            continue
        flats = np.flatnonzero(points > 0)
        found[channel] = list(zip(cells_of(growth, flats), points[flats].tolist(), strict=True))
    return found


def shut(growth: Growth) -> dict[BuildingKind, list[list[int]]]:
    """The cells each land lists though it no longer allows them, under the first line growing on it."""
    found, seen = {}, set()
    for place in growth._places:
        land = json.dumps(plain(place.ladder.land))
        if land in seen:
            continue
        seen.add(land)
        closed = place.cells[place.land[place.cells] <= 0]
        if closed.size:
            found[place.ladder.kinds[0]] = cells_of(growth, closed)
    return found


def highest(growth: Growth) -> dict[BuildingKind, float]:
    return {place.ladder.kinds[0]: place.highest for place in growth._places}


def starving(growth: Growth) -> list[tuple[BuildingKind, list[int], int, int]]:
    """Each kind and cell where some starve: for how many months, and the fewest in any of them."""
    held = growth._starving or {}
    found = []
    for kind in (kind for kind in BuildingKind if kind in held):
        flats = np.flatnonzero(held[kind][0])
        months, fewest = held[kind][:, flats].tolist()
        found += [
            (kind, *each) for each in zip(cells_of(growth, flats), months, fewest, strict=True)
        ]
    return found


def novelties(held: Novelties | None) -> dict[str, object] | None:
    if held is None:
        return None
    return {
        "picked": [novelty.kind for novelty in held.picked],
        "olympic_chance": held.olympic_chance,
        "built": [kind for kind in BuildingKind if kind in held.built],
        "hosts": held.hosts,
        "railway_works": getattr(held, "railway_works", 0),
        "works": getattr(held, "works", []),
    }


def garrisons(growth: Growth) -> list[list[int]] | None:
    held = growth.constructions.tile_map.garrisons
    return None if held is None else np.argwhere(held).tolist()
