import numpy as np
import pytest

from railroads.ui.pixel import road_paint
from railroads.ui.pixel.ground_palette import ROAD_METRES
from railroads.ui.pixel.road_surfaces import DIRT, SETTS, STREET

# A road running down the plane from (0, 0), and the plane points of a picture over it, `pixels`
# pixels to an art pixel.
DOWN = np.array([[0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0]])
TO_PLANE = np.array([[1 / 32, 0.0], [0.0, 1 / 16]])


def picture(kind: int, pixels: int, gap: float = 9.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A road of `kind` drawn over four art pixels round the middle of DOWN, `gap` cells from a
    minor river: its colours, how fully it covers each pixel and how far each lies from it."""
    py, px = (np.mgrid[0 : 4 * pixels, -4 * pixels : 4 * pixels] + 0.5) / pixels
    x, y = (px * TO_PLANE[0, 0]).ravel(), (py * TO_PLANE[1, 1] + 0.4).ravel()
    distance, across, along, which = road_paint.nearest_roads(x, y, DOWN, 1.0)
    at = (x, y, distance, across)
    if kind == DIRT:
        return *road_paint.track(*at), distance
    way = road_paint.way_of(DOWN, which)
    feet = road_paint.feet_of(DOWN, which, TO_PLANE, pixels)
    lay = road_paint.setts if kind == SETTS else road_paint.street
    colour, cover = lay(*at, along, way, feet, pixels)
    over = np.full(x.shape, gap)
    outer = road_paint.OUTER[kind]
    colour, cover = road_paint.bridged(
        colour, cover, outer, distance, across, along, over, way, feet
    )
    return colour, cover, distance


@pytest.mark.parametrize("kind", [SETTS, STREET])
def test_setts_show_stone_by_stone_up_close_and_as_one_plain_colour_as_bright_from_afar(
    kind: int,
) -> None:
    near, _, near_distance = picture(kind, 24)
    far, _, far_distance = picture(kind, 4)

    close = near[near_distance * ROAD_METRES < 3]
    afar = far[far_distance * ROAD_METRES < 3]
    assert close.std(axis=0).min() > 8
    assert afar.std(axis=0).max() < 2
    np.testing.assert_allclose(close.mean(axis=0), afar.mean(axis=0), rtol=0.06)


def test_a_street_crosses_a_minor_river_between_parapets_with_its_shadow_on_the_water() -> None:
    dry, dry_cover, distance = picture(STREET, 24)

    colour, cover, _ = picture(STREET, 24, gap=0.0)

    out = distance * ROAD_METRES
    edge = road_paint.OUTER[STREET] * ROAD_METRES
    carriageway = out < edge - 2
    parapet = (out > edge - 0.8) & (out < edge - 0.2)
    beyond = (out > edge + 0.4) & (out < edge + 1.5)
    np.testing.assert_array_equal(colour[carriageway], dry[carriageway])
    assert np.abs(colour[parapet] - dry[parapet]).max() > 5
    assert (cover[parapet] > 0.9).all()
    assert (dry_cover[beyond] == 0).all()
    assert (cover[beyond] > 0.1).mean() == pytest.approx(0.5, abs=0.1)
    assert (colour[beyond & (cover > 0)] == 0).all()
