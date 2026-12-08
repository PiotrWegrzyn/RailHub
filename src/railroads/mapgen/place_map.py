"""The map of a game's place, without an edge: the place's own map in the middle (a baked map or
the map of a random place), and the real world around it, made from the world's files
(railroads.mapgen.world_files) by the same rules as the middle as far as it is asked for.

The land around is made in square pieces of PIECE cells on the middle map's plane, each with
MARGIN cells more round it that are cut off again, so what a cell's neighbours decide (slopes,
corner gaps, streams) joins up across pieces. Every piece is laid flat on the middle map's
projection, so it lies exactly where it lies on the whole. A piece is made only when a window
reaching it is asked for, and kept; past the latitudes the world's files cover there is sea."""

from dataclasses import dataclass, field, replace

import numpy as np

from railroads.mapgen.generate import generate_map
from railroads.mapgen.presets import MIN_RIVER_KM, real_world_strategies
from railroads.mapgen.sources import Elevation
from railroads.mapgen.strategies import VegetationPlaceholder, WaterFromShapes
from railroads.mapgen.world_files import HIGHEST_LAT, LOWEST_LAT, World
from railroads.sim.geo import Bounds
from railroads.sim.grids import HEX_ROW_STEP, HexGrid
from railroads.sim.tilemap import LAYERS, Terrain, TileMap

# A piece's side and the margin made round it, in cells; both even, so every piece starts on
# an even row as a window must.
PIECE = 96
MARGIN = 6
# How far round a piece a river is measured, to tell whether it is long enough to draw
# (railroads.mapgen.strategies.WaterFromShapes).
RIVER_MARGIN_KM = 150.0

type Piece = tuple[int, int]


@dataclass
class PlaceMap:
    """The place's own map (`middle`) and the world's land around it, from `world` with the
    seed the place's map was made with; without `world`, the sea."""

    middle: TileMap
    world: World | None = None
    seed: int = 0
    _pieces: dict[Piece, TileMap | None] = field(default_factory=dict)
    _forest_from: float | None = None

    @property
    def grid(self) -> HexGrid:
        return self.middle.grid  # type: ignore[return-value]

    @property
    def terrain(self) -> np.ndarray:
        """The middle map's terrain."""
        return self.middle.terrain

    def window(self, top: int, left: int, rows: int, cols: int) -> TileMap:
        """The `rows` by `cols` cells from row `top` and column `left` on, the middle map's where
        it has them and the world's around it (TileMap.window)."""
        cut = self.middle.window(top, left, rows, cols)
        if self.world is None:
            return cut
        row, col = np.indices((rows, cols))
        row, col = row + top, col + left
        outside = ~self.middle.grid.contains(row, col)
        if not outside.any():
            return cut
        layers = {layer: getattr(cut, layer).copy() for layer in LAYERS}
        for piece_row in range(top // PIECE, (top + rows - 1) // PIECE + 1):
            for piece_col in range(left // PIECE, (left + cols - 1) // PIECE + 1):
                piece = self._piece((piece_row, piece_col))
                if piece is None:
                    continue
                at_row, at_col = piece_row * PIECE - top, piece_col * PIECE - left
                rows_in = slice(max(at_row, 0), min(at_row + PIECE, rows))
                cols_in = slice(max(at_col, 0), min(at_col + PIECE, cols))
                if rows_in.start >= rows_in.stop or cols_in.start >= cols_in.stop:
                    continue
                into = (
                    slice(rows_in.start - at_row, rows_in.stop - at_row),
                    slice(cols_in.start - at_col, cols_in.stop - at_col),
                )
                keep = outside[rows_in, cols_in]
                for layer in LAYERS:
                    part = layers[layer][rows_in, cols_in]
                    part[keep] = getattr(piece, layer)[into][keep]
        return replace(cut, **layers)

    def _piece(self, piece: Piece) -> TileMap | None:
        if piece not in self._pieces:
            self._pieces[piece] = self._made(piece)
        return self._pieces[piece]

    def _made(self, piece: Piece) -> TileMap | None:
        """A piece of the world's land, or None where it is all sea or past the world's
        files."""
        assert self.world is not None
        top, left = piece[0] * PIECE - MARGIN, piece[1] * PIECE - MARGIN
        side = PIECE + 2 * MARGIN
        bounds = self.middle.window(top, left, side, side).bounds
        if bounds.south < LOWEST_LAT or bounds.north > HIGHEST_LAT:
            return None
        elevation = self.world.elevation_for(bounds)
        if not elevation.covers(bounds):
            return None
        grid = HexGrid(rows=side, cols=side, km_per_cell=self.grid.km_per_cell)
        strategies = self._strategies(bounds, elevation, top, left)
        made = generate_map(self.middle.name, bounds, grid, strategies)
        cut = slice(MARGIN, MARGIN + PIECE)
        return replace(
            made,
            grid=HexGrid(rows=PIECE, cols=PIECE, km_per_cell=grid.km_per_cell),
            **{layer: getattr(made, layer)[cut, cut] for layer in LAYERS},
        )

    def _strategies(self, bounds: Bounds, elevation: Elevation, top: int, left: int) -> dict:
        assert self.world is not None
        strategies = real_world_strategies(
            self.world.natural_earth(bounds),
            elevation,
            self.seed,
            self.world.streams(bounds),
        )
        water = strategies["terrain"]
        vegetation = strategies["vegetation"]
        assert isinstance(water, WaterFromShapes)
        assert isinstance(vegetation, VegetationPlaceholder)
        strategies["terrain"] = replace(
            water, min_river_km=MIN_RIVER_KM, river_margin_km=RIVER_MARGIN_KM
        )
        strategies["vegetation"] = replace(
            vegetation,
            origin=(float(left), top * HEX_ROW_STEP),
            forest_from=self._forest_level(vegetation),
        )
        return strategies

    def _forest_level(self, vegetation: VegetationPlaceholder) -> float:
        """The noise level forests start at, the same for every piece: the one that makes
        forest of its share of the middle map's land."""
        if self._forest_from is None:
            x, y = self.grid.centers()
            land = self.middle.terrain == Terrain.LAND
            noise = vegetation.noise(x, y)[land] if land.any() else vegetation.noise(x, y)
            self._forest_from = float(np.quantile(noise, 1 - vegetation.forest_share))
        return self._forest_from
