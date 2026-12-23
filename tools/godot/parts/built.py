"""What is built: for each cell with anything in it its row, its column and what stands there in the
order it was built, a building as its kind alone and track, a station or a facility as its fields."""

from dataclasses import asdict

from railroads.saves import SavedGame
from railroads.sim.constructions import Annex, Building, Station, Track


def part(saved: SavedGame) -> dict[str, object]:
    cells = []
    for (row, col), here in saved.game.constructions.cells():
        things: list[object] = []
        for one in here:
            if isinstance(one, Building):
                things.append(one.kind)
                continue
            fields = asdict(one)
            del fields["cell"]
            what = {Track: "track", Station: "station", Annex: "annex"}[type(one)]
            things.append({"what": what, **fields})
        cells.append([row, col, things])
    return {"cells": cells}
