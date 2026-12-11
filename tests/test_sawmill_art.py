import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions, Track
from railroads.sim.grids import Cell, HexGrid
from railroads.ui.building_spots import cell_spots
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.registry import MASTER_RESOLUTION, fine_sprite, shrunk_from
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

PICTURES = ("sawmill", "sawmill_standing")
# Pixels to an art pixel halfway through the zooms of a screen with two pixels to a point.
MIDDLE_ZOOM = 4


def drawn(name: str, resolution: int) -> Sprite:
    return shrunk_from(fine_sprite(name, MASTER_RESOLUTION), MASTER_RESOLUTION // resolution)


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    """The sheet the game ships with, its sawmills drawn afresh."""
    shipped = SpriteSheet.load()
    pixels, anchors = list(shipped.pixels), shipped.anchors.copy()
    for name in PICTURES:
        sprite, at = drawn(name, 1), shipped.index(name)
        pixels[at] = np.asarray(sprite.image, dtype=np.float32) / 255
        anchors[at] = sprite.anchor
    return SpriteSheet(shipped.names, pixels, anchors)


@pytest.mark.parametrize(
    ("cell", "track", "name"),
    [
        ((4, 4), None, "sawmill"),
        ((4, 9), None, "sawmill"),
        ((4, 13), (3, 9), "sawmill_standing"),
        ((4, 16), (3, 9), "sawmill_standing"),
    ],
    ids=["upper half", "lower half", "left of track", "right of track"],
)
def test_a_sawmill_fits_the_half_of_its_cell_it_takes_so_the_game_never_moves_it(
    sheet: SpriteSheet, cell: Cell, track: tuple[int, int] | None, name: str
) -> None:
    tile_map = flat_map()
    constructions = Constructions(tile_map)
    if track is not None:
        constructions.build(Track(cell, track))
    constructions.build(Building(cell, BuildingKind.SAWMILL))
    projection = PixelProjection.of(tile_map.grid, *PLAIN_LOOKS[HexGrid])
    x, y, *_ = cell_spots(constructions, cell)

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index(name))
    wanted = projection.to_pixels(np.array(x), np.array(y))
    assert (scenery.x[at], scenery.y[at]) == pytest.approx((wanted[0][0], wanted[1][0]), abs=1)
    assert not scenery.under_track[at]


@pytest.mark.parametrize("name", PICTURES)
def test_the_steel_of_a_saw_shows_at_a_middle_zoom_whichever_way_the_sawmill_is_turned(
    name: str,
) -> None:
    sprite = drawn(name, MIDDLE_ZOOM)

    red, _, blue, cover = np.moveaxis(np.asarray(sprite.image, dtype=np.int64), -1, 0)

    steel = (cover > 200) & (red > 150) & (blue > red + 5)
    assert steel.any()
