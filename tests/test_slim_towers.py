import math
from collections.abc import Callable
from itertools import pairwise, product

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import HexGrid
from railroads.ui.building_spots import SLOT_RADIUS, cell_spots
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.layouts import HEX_TURN
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Flat, Paint, Scene
from railroads.ui.pixel.art.painter import Sprite, drawn_at, turned_on_ground
from railroads.ui.pixel.art.registry import BLOCKS, SKYSCRAPERS, SLENDER
from railroads.ui.pixel.art.tower_parts import Grid, Side, cut_sides, glow, opening, tower, windows
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet

# How far the middle of half a hex lies from its fence, in metres.
ROOM = (FOOT_REACH / 2 - SLOT_RADIUS * 2 / 3) * CELL_METRES
RESOLUTION = 24
# Which way along a tower's own u and v the viewer stands.
TURN = math.radians(45 + HEX_TURN)
VIEWER = np.array([math.sin(TURN), math.cos(TURN), 0.0])


def picture(build: Callable[[Scene], None]) -> Sprite:
    with drawn_at(RESOLUTION), turned_on_ground(HEX_TURN):
        return tower(build)


def seen_at(sprite: Sprite, u: float, v: float, z: float) -> np.ndarray:
    """The colour a tower's picture shows at a point of it, in its own metres."""
    k = RESOLUTION * PIXEL_CELL_WIDTH / CELL_METRES
    x = u * math.cos(TURN) - v * math.sin(TURN)
    y = u * math.sin(TURN) + v * math.cos(TURN)
    across = sprite.anchor[0] + round(x * k)
    down = sprite.anchor[1] + round((y * TILT - z * math.sqrt(1 - TILT**2)) * k)
    return np.asarray(sprite.image, dtype=np.int64)[down, across]


@pytest.mark.parametrize("build", SLENDER, ids=lambda build: build.__name__)
def test_a_slender_tower_keeps_inside_the_fence_whichever_half_of_its_hex_it_takes(
    build: Callable[[Scene], None],
) -> None:
    scene = Scene()
    turned = np.array([[math.cos(TURN), math.sin(TURN)], [-math.sin(TURN), math.cos(TURN)]])
    edges = [(math.cos(turn), math.sin(turn)) for turn in np.radians(np.arange(0, 360, 60))]

    build(scene)

    corners = np.array(scene.corners)
    on_ground = corners[corners[:, 2] < 0.5, :2] @ turned
    assert (on_ground @ np.array(edges).T).max() <= ROOM


@pytest.mark.parametrize("look", range(BLOCKS, BLOCKS + len(SLENDER)))
def test_a_slender_tower_is_drawn_right_where_its_half_of_the_hex_has_it_stand(look: int) -> None:
    sheet = SpriteSheet.load()
    tile_map = flat_map()
    projection = PixelProjection.of(tile_map.grid, *PLAIN_LOOKS[HexGrid])

    def with_a_tower(cell: tuple[int, int]) -> tuple[Constructions, float, float, int]:
        constructions = Constructions(tile_map)
        constructions.build(Building(cell, BuildingKind.SKYSCRAPER))
        [x], [y], _, [variant], _ = cell_spots(constructions, cell)
        return constructions, x, y, variant

    constructions, x, y, _ = next(
        found
        for found in map(with_a_tower, product(range(3, 9), range(3, 9)))
        if found[-1] % len(SKYSCRAPERS) == look
    )

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    [at] = np.flatnonzero(scenery.sprite == sheet.index(f"skyscraper_{look}"))
    assert math.dist((scenery.x[at], scenery.y[at]), projection.to_pixels(x, y)) < 1


def test_the_walls_round_the_cut_corners_of_a_tower_join_end_to_end() -> None:
    sides = cut_sides(Scene(), (-4.0, 4.0), (-3.0, 3.0), 1.2)

    joints = [
        (one.point(long, 5.0), two.point(0.0, 5.0)) for (one, long), (two, _) in pairwise(sides)
    ]

    assert all(end == pytest.approx(start) for end, start in joints)


@pytest.mark.parametrize("which", range(4), ids=["left corner", "front", "right corner", "flank"])
def test_what_stands_out_of_a_wall_shows_the_end_turned_to_the_viewer(which: int) -> None:
    scene = Scene()
    side, long = cut_sides(scene, (-4.0, 4.0), (-3.0, 3.0), 1.2)[which]

    with turned_on_ground(HEX_TURN):
        side.slab((0.2, long - 0.2), (0.0, 6.0), Paint((200, 200, 200)), (0.0, 0.5))

    _, end, _ = np.array(scene.normals)
    assert end @ VIEWER > 0


def test_a_tower_has_a_window_in_every_bay_of_every_storey_as_high_as_it_says() -> None:
    scene = Scene()
    asked: list[Paint] = []

    def glass() -> Paint:
        asked.append(Paint((40, 60, 80)))
        return asked[-1]

    top = windows(
        Side(scene, (0.0, 0.0)), (0.0, 6.0), 4.0, 5, 3, Grid(2.0), Paint((1, 1, 1)), glass
    )

    assert len(asked) == 5 * 3
    assert top == max(z for _, _, z in scene.corners) == pytest.approx(4.0 + 5 * 2.0)


def test_the_corners_over_an_arched_window_are_wall_and_its_middle_glass() -> None:
    s: Flat = (0.0, 4.0)
    z: Flat = (1.0, 9.0)

    def build(scene: Scene) -> None:
        red, blue = Paint((250, 20, 20)), Paint((20, 20, 250))
        opening(Side(scene, (0.0, 0.0)), s, z, 2.0, red, blue, 0.1)

    sprite = picture(build)

    corners = [seen_at(sprite, u, 0.0, 8.8) for u in (0.2, 3.8)]
    middle = seen_at(sprite, 2.0, 0.0, 8.0)
    assert all(red > 100 > blue for red, _, blue, _ in corners)
    assert middle[2] > 100 > middle[0]


def test_a_room_with_the_light_on_is_as_bright_in_the_shade_as_a_wall_in_the_sun() -> None:
    colour = (180, 150, 100)

    def build(scene: Scene) -> None:
        scene.box((-3, 3), (-3, 3), (0, 8), Paint(colour), ends=glow(colour))

    sprite = picture(build)

    in_the_sun, in_the_shade = (seen_at(sprite, *at, 4.0)[:3].sum() for at in ((0, 3), (3, 0)))
    assert in_the_shade >= in_the_sun


def test_a_towers_picture_is_cut_to_what_shows_and_still_stands_on_its_middle() -> None:
    def build(scene: Scene) -> None:
        scene.box((-2, 2), (-2, 2), (0, 12), Paint((200, 190, 170)))

    sprite = picture(build)

    shown = np.asarray(sprite.image)[..., 3] > 0
    assert all(edge.any() for edge in (shown[0], shown[-1], shown[:, 0], shown[:, -1]))
    assert seen_at(sprite, 0.0, 1.6, 0.0)[3] == 255
    assert seen_at(sprite, 0.0, 2.4, 0.0)[3] < 255
