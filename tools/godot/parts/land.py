"""The land: the grid, a number a cell for each layer of the map, row by row, and where the map lies
in the world."""

from railroads.saves import SavedGame
from railroads.sim.tilemap import LAYERS, TileMap


def part(saved: SavedGame) -> dict[str, object]:
    return land_part(saved.game.tile_map)


def land_part(land: TileMap) -> dict[str, object]:
    grid = land.grid
    return {
        "name": land.name,
        "grid": {
            "kind": grid.kind,
            "rows": grid.rows,
            "cols": grid.cols,
            "km_per_cell": grid.km_per_cell,
        },
        "bounds": land.bounds,
        "layers": {layer: getattr(land, layer).ravel() for layer in LAYERS},
        "locked": None if land.locked is None else land.locked.ravel().astype(int),
    }
