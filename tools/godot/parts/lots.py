"""The land around the map as it is sold (railroads.sim.lots): how big each lot is, the place's cell the
middle one is centred on, which lots the player owns and how many they bought, and the file in
godot/data/places with what lies round them, "" where start.py knows of none. Null for a game on a map
of its own."""

from railroads.saves import SavedGame


def part(saved: SavedGame) -> dict[str, object] | None:
    lots = saved.game.lots
    if lots is None:
        return None
    return {
        "radius": lots.radius,
        "middle": lots.middle,
        "owned": sorted(lots.owned),
        "bought": lots.bought,
        "place": "",
    }
