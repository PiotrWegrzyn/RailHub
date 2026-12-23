"""The player's stations: names, levels, storage upgrades and the facilities standing in them, how
angry people are with the company, and the places stations here are named after. A place that no cell
of the map is nearest to is left out."""

import numpy as np

from railroads.places import (
    NEAREST_KM,
    REACH_KM,
    REACH_KM_PER_SCALE,
    SCALE_PEOPLE,
    Places,
)
from railroads.saves import SavedGame
from railroads.sim import tiles as boards
from railroads.sim.facilities import USES
from railroads.sim.geo import KM_PER_DEGREE_LAT


def part(saved: SavedGame) -> dict[str, object]:
    game, railway = saved.game, saved.game.railway
    names = railway.name_of
    tucked = railway.tucked or {}
    return {
        "stations": [
            {
                "cell": cell,
                "level": railway.level(cell),
                "storage": railway.goods[cell].storage if cell in railway.goods else 0,
                "facilities": sorted(tucked.get(cell, ()), key=lambda f: f.value),
            }
            for cell in railway.stations()
        ],
        "names": [[cell, name] for cell, name in names._names.items()],
        "numbered": names._numbered,
        "places": [] if names.places is None else places(saved, names.places),
        "anger": game.anger.value,
        "opened": opened(saved),
    }


def places(saved: SavedGame, known: Places) -> list[list[object]]:
    """The places some cell of the map is named after (Places.town_at)."""
    if not known.names:
        return []
    land = saved.game.tile_map
    reach = REACH_KM + REACH_KM_PER_SCALE * np.sqrt(known.population / SCALE_PEOPLE)
    used: set[int] = set()
    for row in range(land.grid.rows):
        for col in range(land.grid.cols):
            lon, lat = land.lonlat((row, col))
            dx = (known.lon - lon) * KM_PER_DEGREE_LAT * np.cos(np.radians(lat))
            distance = np.hypot(dx, (known.lat - lat) * KM_PER_DEGREE_LAT)
            used.add(int(np.argmin(distance / reach)))
            closest = int(np.argmin(distance))
            if distance[closest] <= NEAREST_KM:
                used.add(closest)
    return [
        [known.names[i], float(known.lon[i]), float(known.lat[i]), int(known.population[i])]
        for i in sorted(used)
    ]


def opened(saved: SavedGame) -> dict[str, object]:
    """What the boards let the player build and what the facilities' goods fetch, until the core has
    the boards itself."""
    railway = saved.game.railway
    return {
        "era": boards.of_year(railway.year).era,
        "electric": railway.electric_open,
        "maglev": railway.maglev_open,
        "quadruple": railway.quadruple_open,
        "bridges": railway.bridges_open,
        "prices": {good: railway.market_price(good) for good, _ in USES.values()},
    }
