from dataclasses import fields

import numpy as np
import pytest
from PIL import Image
from screens import DrawnSheets, make_world

from railroads.sim.constructions import BUILDING_RULES, CELL_SPACE, PORT_KINDS, BuildingKind
from railroads.ui.pixel.art import homes
from railroads.ui.pixel.art.built import HEADING, PROJECTION
from railroads.ui.pixel.art.layouts import HEX_TURN
from railroads.ui.pixel.art.nature import TREES, woods_tree
from railroads.ui.pixel.art.painter import ROOFS, WALLS, drawn_at, turned_on_ground
from railroads.ui.pixel.art.registry import MODELS, SPRITES, _scale_of, fine_sprite
from railroads.ui.pixel.ground_palette import GROWN_FROM_LAND
from railroads.ui.pixel.layer import CLOSE_FROM, chunk_resolution
from railroads.ui.pixel.models import Model, draw_model
from railroads.ui.pixel.scenery import BUILDING_SPRITES, VARIED_SPRITES, Scenery
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import KINDS, SIZES
from railroads.ui.pixel.world import CLOSE, _smoothly_blown_up

AWNING = (200, 30, 40)


@pytest.fixture(scope="module")
def sheet(drawn_sheets: DrawnSheets) -> SpriteSheet:
    return SpriteSheet.from_image(*drawn_sheets[1])


@pytest.mark.parametrize(
    ("pixel_scale", "density", "expected"),
    [
        (1, 2, 2),
        (2, 2, 2),
        (3, 2, 2),
        (CLOSE_FROM, 2, CLOSE),
        (8, 2, CLOSE),
        (6, 1, 2),
        (4, 1, CLOSE),
    ],
)
def test_close_views_draw_chunks_close_where_that_blows_up_evenly(
    pixel_scale: int, density: int, expected: int
) -> None:
    found = chunk_resolution(pixel_scale, density, (1, 2))

    assert found == expected


def test_with_the_depth_test_a_part_standing_out_of_a_big_wall_shows_in_front_of_it() -> None:
    model = Model()
    model.box((-0.3, 0.3), (-0.05, 0.05), (0.0, 0.6), (200, 200, 200))
    model.box((-0.1, 0.1), (0.05, 0.1), (0.05, 0.07), AWNING)
    model.box((-0.1, 0.1), (-0.1, -0.05), (0.05, 0.07), AWNING)

    image, _ = draw_model(model, HEADING, PROJECTION.matrix, 4, depth_test=True)

    pixels = np.asarray(image)[..., :3].reshape(-1, 3)
    reds = (pixels[:, 0] > 120) & (pixels[:, 1] < 60) & (pixels[:, 2] < 70)
    assert reds.any()


def test_up_close_the_ground_is_blended_between_its_pixels_not_blown_up_to_squares() -> None:
    rgb = np.array([[[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]])
    alpha = np.ones((1, 2))

    blended = _smoothly_blown_up(rgb, alpha, 4)

    assert blended.shape == (4, 8, 4)
    assert ((blended[0, :, 0] > 0.05) & (blended[0, :, 0] < 0.95)).any()
    assert (np.diff(blended[0, :, 0]) >= 0).all()


def painted(kind: str, fineness: float) -> Image.Image:
    """The first look of a kind of tree drawn at `fineness`, premultiplied, without the clear
    pixels round it."""
    with drawn_at(fineness):
        tree = woods_tree(kind, 0).image.convert("RGBa")
    return tree.crop(tree.getchannel("a").getbbox())


@pytest.mark.parametrize("kind", TREES)
def test_a_tree_drawn_finer_is_as_many_times_bigger_and_shows_more_of_its_leaves(kind: str) -> None:
    small, big = painted(kind, 4), painted(kind, 16)

    shrunk = np.asarray(big.resize(small.size, Image.Resampling.BOX), dtype=float)
    blurred = np.asarray(big.resize(small.size).resize(big.size), dtype=float)
    assert big.width / small.width == pytest.approx(4, abs=0.4)
    assert big.height / small.height == pytest.approx(4, abs=0.4)
    assert np.abs(shrunk - np.asarray(small, dtype=float)).mean() < 20
    assert np.abs(np.asarray(big, dtype=float) - blurred).mean() > 3


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_of_tree_of_the_woods_has_as_many_looks_of_each_size_the_youngest_first(
    kind: str,
) -> None:
    radii = [tree.radius for tree in TREES[kind]]

    assert radii == sorted(list(SIZES) * (len(radii) // len(SIZES)))


def test_close_chunks_stand_buildings_as_their_pixel_art_blown_up(sheet: SpriteSheet) -> None:
    world = make_world(sheet)
    bare = make_world(sheet)
    bare.scenery = Scenery(*(getattr(bare.scenery, field.name)[:0] for field in fields(Scenery)))
    across, down = world.projection.chunks
    chunks = [(x, y) for x in range(across) for y in range(down)]

    close = any((world.render(*c, CLOSE) != bare.render(*c, CLOSE)).any() for c in chunks)

    assert close


def test_every_building_is_drawn_turned_to_its_hex_but_those_laid_out_along_its_edges() -> None:
    names = {
        kind: BUILDING_SPRITES.get(kind, f"{VARIED_SPRITES.get(kind)}_0") for kind in BuildingKind
    }

    as_drawn = {kind for kind, name in names.items() if name in SPRITES and name not in MODELS}

    whole = {kind for kind in as_drawn if BUILDING_RULES[kind].space == CELL_SPACE}
    assert as_drawn - set(PORT_KINDS) - {
        BuildingKind.OLYMPIC_STADIUM,
        BuildingKind.AMUSEMENT_PARK,
    } <= (GROWN_FROM_LAND & whole)
    assert {BuildingKind.MIRROR_MAKER, BuildingKind.DISTILLERY, BuildingKind.TENEMENT} <= set(
        names
    ) - as_drawn


def test_homes_are_their_painted_pixel_art() -> None:
    with drawn_at(_scale_of("house_0") * 4), turned_on_ground(HEX_TURN):
        painted_house = homes.house(WALLS[0], ROOFS[0])

    house = fine_sprite("house_0", 4)

    assert house.image.tobytes() == painted_house.image.tobytes()
