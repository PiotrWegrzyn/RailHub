"""Hidden military ground: each new map gets a few patches of it from its seed, on land off the
mountains, kept apart so they spread over the map, each grown into a small blob."""

import math

import numpy as np
import numpy.typing as npt

from railroads.sim.happenings import GARRISON_SIZE
from railroads.sim.tilemap import Relief, Terrain, TileMap

type Mask = npt.NDArray[np.bool_]

# How many patches a map gets.
GARRISONS = (1, 3)
# How far apart they are kept, as a share of the even spacing over all the map's land.
SPREAD = 0.6


def place_garrisons(tile_map: TileMap, rng: np.random.Generator) -> Mask:
    """The cells of a new map's military ground, on land the player has."""
    grid = tile_map.grid
    ground = np.zeros(grid.shape, dtype=bool)
    land = tile_map.terrain == Terrain.LAND
    allowed = land & (tile_map.relief != Relief.MOUNTAINS)
    if tile_map.locked is not None:
        allowed &= ~tile_map.locked
    wanted = int(rng.integers(GARRISONS[0], GARRISONS[1] + 1))
    rows, cols = np.nonzero(allowed)
    if not rows.size:
        return ground
    xs, ys = grid.center(rows, cols)
    spacing = min(SPREAD * math.sqrt(int(land.sum()) / wanted), math.sqrt(rows.size / wanted))
    free = np.ones(rows.size, dtype=bool)
    for _ in range(wanted):
        left = np.flatnonzero(free)
        if not left.size:
            break
        pick = int(left[rng.integers(left.size)])
        size = int(rng.integers(GARRISON_SIZE[0], GARRISON_SIZE[1] + 1))
        _grow(ground, allowed, (int(rows[pick]), int(cols[pick])), size, tile_map, rng)
        free &= np.hypot(xs - xs[pick], ys - ys[pick]) >= spacing
    return ground


def _grow(
    ground: Mask,
    allowed: Mask,
    center: tuple[int, int],
    size: int,
    tile_map: TileMap,
    rng: np.random.Generator,
) -> None:
    """Grows a patch out from its centre over land that allows it."""
    ground[center] = True
    edge = [center]
    placed = 1
    while placed < size and edge:
        cell = edge[int(rng.integers(len(edge)))]
        options = [
            near for near in tile_map.grid.neighbours(*cell) if allowed[near] and not ground[near]
        ]
        if not options:
            edge.remove(cell)
            continue
        near = options[int(rng.integers(len(options)))]
        ground[near] = True
        edge.append(near)
        placed += 1
