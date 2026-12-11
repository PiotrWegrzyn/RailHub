import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map, layer
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.sim.tilemap import Terrain, TileMap
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import BUILDING_SPRITES, HIDING_ALPHA, Scenery, lone_trees
from railroads.ui.pixel.sheet import SpriteSheet

CAMP = (5, 10)
# How far from its camp a tree round it may stand, in art pixels.
NEAR = 20
NEXT_DOOR = (BuildingKind.SAWMILL, BuildingKind.HOUSE, BuildingKind.HOUSE, BuildingKind.HOUSE)


class Camp:
    """The scenery of a map with a camp on CAMP and whatever else is built, and the sprites of it
    the tests ask about."""

    def __init__(self, tile_map: TileMap, constructions: Constructions, camp: BuildingKind) -> None:
        self.sheet = SpriteSheet.load()
        self.projection = PixelProjection.of(tile_map.grid, *PLAIN_LOOKS[HexGrid])
        self.scenery = Scenery.of(tile_map, constructions, self.projection, self.sheet)
        [at] = np.flatnonzero(self.scenery.sprite == self.sheet.index(BUILDING_SPRITES[camp]))
        away = np.hypot(
            self.scenery.x - self.scenery.x[at],
            self.scenery.y - self.scenery.y[at],
        )
        trees = np.isin(self.scenery.sprite, lone_trees(self.sheet)) & (away < NEAR)
        self.trees = np.flatnonzero(trees)

    def named(self, *prefixes: str) -> list[int]:
        names = [self.sheet.names[sprite] for sprite in self.scenery.sprite]
        return [at for at, name in enumerate(names) if name.startswith(prefixes)]

    def shown(self, which: list[int]) -> set[tuple[int, int]]:
        """The art pixels these of the scenery show on."""
        pixels: set[tuple[int, int]] = set()
        for at in which:
            sprite = self.scenery.sprite[at]
            rows, cols = np.nonzero(self.sheet.pixels[sprite][..., 3] > HIDING_ALPHA)
            x = cols + int(self.scenery.x[at]) - self.sheet.anchors[sprite][0]
            y = rows + int(self.scenery.y[at]) - self.sheet.anchors[sprite][1]
            pixels |= set(zip(x.tolist(), y.tolist(), strict=True))
        return pixels


@pytest.mark.parametrize("camp", [BuildingKind.LOGGING_CAMP, BuildingKind.TRAPPER])
def test_the_trees_round_a_camp_hide_nothing_built_next_door(camp: BuildingKind) -> None:
    tile_map = flat_map()
    constructions = Constructions(tile_map)
    constructions.build(Building(CAMP, camp))
    for cell in tile_map.grid.neighbours(*CAMP):
        for kind in NEXT_DOOR:
            constructions.build(Building(cell, kind))

    scene = Camp(tile_map, constructions, camp)

    assert not scene.shown(scene.trees.tolist()) & scene.shown(scene.named("sawmill", "house_"))


def test_the_trees_round_a_trapper_hide_none_of_the_homes_sharing_its_cell() -> None:
    tile_map = flat_map()
    constructions = Constructions(tile_map)
    for kind in (BuildingKind.TRAPPER, *[BuildingKind.HOUSE] * 3):
        constructions.build(Building(CAMP, kind))

    scene = Camp(tile_map, constructions, BuildingKind.TRAPPER)

    assert not scene.shown(scene.trees.tolist()) & scene.shown(scene.named("house_"))


def test_the_trees_round_a_camp_stand_on_land_where_water_lies_next_to_it() -> None:
    grid = flat_map().grid
    terrain = layer(*grid.shape, Terrain.LAND)
    for cell in grid.neighbours(*CAMP):
        terrain[cell] = Terrain.LAKE
    tile_map = flat_map(terrain=terrain)
    constructions = Constructions(tile_map)
    constructions.build(Building(CAMP, BuildingKind.LOGGING_CAMP))

    scene = Camp(tile_map, constructions, BuildingKind.LOGGING_CAMP)

    at = scene.projection.to_plane(scene.scenery.x[scene.trees], scene.scenery.y[scene.trees])
    rows, cols = grid.cell_at(*at)
    assert len(scene.trees) > 0
    assert (terrain[rows, cols] == Terrain.LAND).all()


def test_a_camp_on_open_land_has_trees_all_round_it_but_in_front() -> None:
    tile_map = flat_map()
    constructions = Constructions(tile_map)
    constructions.build(Building(CAMP, BuildingKind.LOGGING_CAMP))

    scene = Camp(tile_map, constructions, BuildingKind.LOGGING_CAMP)

    [camp] = scene.named("logging_camp")
    across = scene.scenery.x[scene.trees] - scene.scenery.x[camp]
    down = scene.scenery.y[scene.trees] - scene.scenery.y[camp]
    assert (across < 0).any() and (across > 0).any() and (down < 0).any()
    assert len(scene.trees) >= 6
