import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import (
    Building,
    BuildingKind,
    Constructions,
    Station,
    Track,
    TrackWidth,
)
from railroads.sim.grids import Cell, FloatArray, HexGrid
from railroads.ui.pixel.art.stations import STATIONS, station_sprite
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import Scenery, station_look
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.stand_shader import standing
from railroads.ui.pixel.track_art import GUIDEWAY, LOOK, Layer, TrackShapes
from railroads.ui.pixel.world import PixelWorld

HALT = (6, 4)
# The two ends of the track through a station for each way it runs on the screen.
ENDS = {"across": (0, 6), "falling": (2, 8), "upright": (3, 9), "rising": (4, 10)}


def guided_world(line: str, beside: dict[Cell, BuildingKind] | None = None) -> PixelWorld:
    """A grand station on double maglev track running `line` on the screen, with these buildings
    near it."""
    constructions = Constructions(flat_map(14, 14))
    grid = constructions.tile_map.grid
    constructions.build(Station(HALT, ENDS[line]))
    for point in ENDS[line]:
        cell = HALT
        for _ in range(2):
            cell, entry = grid.track_exit(cell, point)
            ends = tuple(sorted((entry, (entry + 6) % 12)))
            constructions.build(Track(cell, ends, TrackWidth.DOUBLE, maglev=True))
    for cell, kind in (beside or {}).items():
        constructions.build(Building(cell, kind))
    sheet = SpriteSheet.load()
    look = PLAIN_LOOKS[HexGrid]
    return PixelWorld(constructions.tile_map, constructions, sheet, *look, station_levels={HALT: 5})


def beams(world: PixelWorld) -> FloatArray:
    """The guideways alone in the first chunk, as RGBA pixels from 0 to 1."""
    pieces = world.constructions.track()
    return world.track.layer(pieces, 0, 0, CHUNK, CHUNK, layer=Layer.GUIDEWAYS)


def solid_pixels(world: PixelWorld, scenery: Scenery, at: int) -> tuple[FloatArray, FloatArray]:
    """Where in the first chunk something standing there is solid, and its colours there."""
    sprite = int(scenery.sprite[at])
    pixels, (ax, ay) = world.sheet.pixels[sprite], world.sheet.anchors[sprite]
    rows, cols = np.nonzero(pixels[..., 3] == 1)
    top = round(float(scenery.y[at] - scenery.lift[at])) - ay
    left = round(float(scenery.x[at])) - ax
    inside = (rows + top >= 0) & (rows + top < CHUNK) & (cols + left >= 0) & (cols + left < CHUNK)
    rows, cols = rows[inside], cols[inside]
    return np.stack([rows + top, cols + left]), pixels[rows, cols, :3] * 255


@pytest.mark.parametrize("line", list(ENDS))
def test_a_guideway_runs_before_the_station_it_passes(line: str) -> None:
    world = guided_world(line)
    house = station_sprite(station_look(HALT, 5), line)
    concrete = beams(world)

    chunk = world.render(0, 0)

    solid = concrete[..., 3] == 1
    scenery = world.scenery_in(0, 0)
    at = int(np.flatnonzero(scenery.sprite == world.sheet.index(house))[0])
    (rows, cols), _ = solid_pixels(world, scenery, at)
    if line != "upright":
        assert solid[rows, cols].any()
    assert np.abs(chunk[solid][:, :3] - concrete[solid][:, :3] * 255).max() <= 1


@pytest.mark.parametrize("line", list(ENDS))
def test_nothing_of_a_station_stands_before_its_own_guideway(line: str) -> None:
    world = guided_world(line)

    scenery = world.scenery_in(0, 0)

    names = [world.sheet.names[i] for i in scenery.sprite.tolist()]
    own = np.array([name in STATIONS for name in names])
    assert own.any()
    assert not scenery.before_guideways[own].any()


@pytest.mark.parametrize(
    ("line", "cell", "kind", "before"),
    [
        ("falling", (7, 3), BuildingKind.SKYSCRAPER, True),
        ("across", (6, 3), BuildingKind.TENEMENT, False),
    ],
)
def test_a_guideway_hides_what_stands_behind_it_and_not_what_stands_before_it(
    line: str, cell: Cell, kind: BuildingKind, before: bool
) -> None:
    world = guided_world(line, {cell: kind})
    solid = beams(world)[..., 3] == 1

    chunk = world.render(0, 0)

    scenery = world.scenery_in(0, 0)
    house = int(np.flatnonzero(np.isin(scenery.sprite, world.sheet.variants(kind.name.lower())))[0])
    (rows, cols), colours = solid_pixels(world, scenery, house)
    over = solid[rows, cols]
    off = np.abs(chunk[rows[over], cols[over], :3] - colours[over]).max(axis=1)
    assert over.sum() > 5
    assert bool(scenery.before_guideways[house]) == before
    assert float((off <= 1).mean()) == (1.0 if before else 0.0)


def test_the_graphics_card_draws_the_guideways_after_the_rest_of_the_track() -> None:
    world = guided_world("across")

    shapes = TrackShapes.unpacked(world.track_shapes(0, 0, 2))

    def painted(colour: tuple[int, int, int]) -> np.ndarray:
        wanted = np.array(colour) / 255
        return np.flatnonzero(np.isclose(shapes.triangles[:, 2:5], wanted, atol=1e-4).all(axis=1))

    rails, concrete = painted(LOOK.rail_head), painted(GUIDEWAY)
    assert 0 < shapes.guideways < len(shapes.triangles)
    assert len(rails) and rails.max() < shapes.guideways
    assert len(concrete) and concrete.min() >= shapes.guideways


def test_the_graphics_card_is_told_what_stands_before_the_guideways() -> None:
    world = guided_world("falling", {(7, 3): BuildingKind.SKYSCRAPER})
    sheet, scenery = world.sheet, world.scenery_in(0, 0)

    laid = standing(scenery, sheet.sizes, sheet.anchors, (0, 0), 1, 1)

    assert set(sheet.variants("skyscraper")) & set(laid.sprite[laid.before].tolist())
    assert int(laid.before.sum()) == int(scenery.before_guideways.sum())
