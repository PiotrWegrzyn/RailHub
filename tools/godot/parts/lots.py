"""The land around the map as it is sold (railroads.sim.lots): how big each lot is, the place's cell the
middle one is centred on, which lots the player owns and how many they bought, and the place itself: the key of
its start map, "world" for the random place of the seed, or "tutorial". Null for a game on a map of its own."""

from railroads.saves import SavedGame
from railroads.settings import MapChoice


def part(saved: SavedGame) -> dict[str, object] | None:
    lots, settings = saved.game.lots, saved.settings
    if lots is None or settings is None:
        return None
    baked = settings.map.start_map
    return {
        "radius": lots.radius,
        "middle": lots.middle,
        "owned": sorted(lots.owned),
        "bought": lots.bought,
        "map": "tutorial"
        if settings.map == MapChoice.TUTORIAL
        else baked.key
        if baked
        else "world",
        "seed": settings.seed,
    }
