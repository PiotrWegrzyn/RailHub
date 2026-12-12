import itertools
import math
from dataclasses import replace

import numpy as np
import pytest
from screens import PLAIN_LOOKS, make_tile_map

from builders import QUIET, flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import FloatArray, HexGrid
from railroads.sim.growth import Growth
from railroads.sim.tilemap import TileMap
from railroads.ui.building_spots import FARMSTEAD_HEADLAND, FARMSTEAD_OUT
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.crops import CROPS, crop_of
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.art.registry import LIT_FARMS
from railroads.ui.pixel.farmsteads import STAYS, Foot, Grown, moved
from railroads.ui.pixel.ground_palette import FIELD_KINDS, GROVES
from railroads.ui.pixel.scenery import MILD_SPRITES, building_sprite, farmstead_feet, owned_tops
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.streams import HALF_WIDTH, STEPS, stream_distance
from railroads.ui.pixel.world import PixelWorld

CELL = (5, 4)
# Every farmstead: those of farms growing the same wherever they stand only once.
FARMS = [
    (kind, mild)
    for kind in FIELD_KINDS
    for mild in ((False, True) if kind in MILD_SPRITES else (True,))
]
FARM_NAMES = [building_sprite(kind, mild) for kind, mild in FARMS]
# A row of art pixels down the ground, and how far out from the corner of its field a wing along
# one of the edges behind it reaches at least, in cells.
ROW = 1 / (PIXEL_CELL_WIDTH * TILT)
WING = 0.15
# Two edges of a cell for a minor river to run through it by, two courses of them past either side
# of the corner farmsteads stand in, and how much of a farmstead too wide for the dry side of its
# cell may reach over the water.
COURSES = tuple(itertools.combinations(range(6), 2))
BY_THE_HOUSE = ((4, 1), (5, 2))
MOST_WET = 0.15


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    return SpriteSheet.load()


@pytest.fixture(scope="module")
def feet(sheet: SpriteSheet) -> dict[Grown, Foot]:
    return farmstead_feet(sheet)


def with_river(*sides: int) -> TileMap:
    """A map of mild grassland with a minor river running through CELL by these of its sides."""
    tile_map = flat_map(12, 12)
    stream = np.zeros((12, 12), dtype=np.uint8)
    x, y = tile_map.grid.center(*CELL)
    for side in sides:
        row, col = tile_map.grid.cell_at(x + STEPS[side][0], y + STEPS[side][1])
        stream[CELL] |= 1 << side
        stream[row, col] |= 1 << (side + 3) % 6
    return replace(tile_map, stream=stream)


def world_with(tile_map: TileMap, kind: BuildingKind, sheet: SpriteSheet) -> PixelWorld:
    constructions = Constructions(tile_map)
    constructions.build(Building(CELL, kind))
    return PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])


def across_flats(x: FloatArray, y: FloatArray) -> np.ndarray:
    """How far points lie from the middle of a hex towards the nearest of its edges."""
    ways = [(math.cos(turn), math.sin(turn)) for turn in (0, math.pi / 3, 2 * math.pi / 3)]
    return np.max([np.abs(x * dx + y * dy) for dx, dy in ways], axis=0)


def on_foot(foot: Foot, x: FloatArray, y: FloatArray) -> np.ndarray:
    """Which spots, in cells from a farmstead's own, lie on the ground it stands on."""
    strip = np.floor((x - foot.across[0]) * PIXEL_CELL_WIDTH + 0.5).astype(int)
    beside = (strip < 0) | (strip >= len(foot.across))
    strip = np.clip(strip, 0, len(foot.across) - 1)
    return ~beside & (y > np.array(foot.back)[strip]) & (y < np.array(foot.front)[strip])


@pytest.mark.parametrize("farm", FARMS, ids=FARM_NAMES)
def test_a_farmstead_keeps_inside_the_fence_and_off_the_field_before_it(
    feet: dict[Grown, Foot], farm: Grown
) -> None:
    x, y = feet[farm].spots()

    fence = across_flats(x, y - FARMSTEAD_OUT).max()

    assert fence <= 0.5 - FENCE_INSET + 1e-3
    assert y.max() <= FARMSTEAD_HEADLAND + ROW


@pytest.mark.parametrize("farm", [farm for farm in FARMS if building_sprite(*farm) in LIT_FARMS])
def test_a_farmstead_lit_as_a_model_is_built_in_the_scale_of_the_map_along_both_edges_behind_it(
    feet: dict[Grown, Foot], farm: Grown
) -> None:
    across = feet[farm].across

    assert across[0] < -WING < WING < across[-1]


@pytest.mark.parametrize("sides", COURSES)
def test_every_farmstead_stands_dry_whichever_way_a_river_runs_through_its_field(
    feet: dict[Grown, Foot], sides: tuple[int, int]
) -> None:
    tile_map = with_river(*sides)
    cx, cy = tile_map.grid.center(*CELL)
    in_water = {}

    for farm, foot in feet.items():
        across, down = moved(tile_map, CELL, foot)
        x, y = foot.spots()
        rows, cols = (np.full(x.shape, at) for at in CELL)
        at = cx + across + x, cy - FARMSTEAD_OUT + down + y
        gap = stream_distance(tile_map.stream, tile_map.grid, *at, rows, cols)
        in_water[farm] = float((gap < HALF_WIDTH).mean())

    assert max(in_water.values()) < MOST_WET


def test_a_farmstead_no_river_runs_by_stays_in_the_corner_of_its_field(
    feet: dict[Grown, Foot],
) -> None:
    tile_map = with_river()

    moves = {moved(tile_map, CELL, foot) for foot in feet.values()}

    assert moves == {STAYS}


@pytest.mark.parametrize("sides", BY_THE_HOUSE)
@pytest.mark.parametrize("kind", FIELD_KINDS)
def test_nothing_grows_on_the_ground_of_a_farmstead_a_river_runs_by(
    sheet: SpriteSheet, feet: dict[Grown, Foot], kind: BuildingKind, sides: tuple[int, int]
) -> None:
    world = world_with(with_river(*sides), kind, sheet)
    plants = sheet.variants(crop_of(kind, True).tufts if kind in CROPS else GROVES[kind].plant)

    scenery = world.scenery_in(0, 0)

    [house] = np.flatnonzero(scenery.sprite == sheet.index(building_sprite(kind, True)))
    grown = np.isin(scenery.sprite, plants)
    x, y = world.projection.to_plane(scenery.x, scenery.y)
    assert grown.any()
    assert not on_foot(feet[kind, True], x[grown] - x[house], y[grown] - y[house]).any()


def own_lifts(world: PixelWorld, kind: BuildingKind) -> list[set[int]]:
    """How many art pixels the farmstead, what it grows and the bushes or fence round them are
    lifted."""
    scenery = world.scenery_in(0, 0)
    grown = crop_of(kind, True).fields if kind in CROPS else GROVES[kind].plant
    round_them = ("hawthorn", "hazel") if kind in CROPS else ("fence_",)
    own = [(scenery, building_sprite(kind, True)), (scenery, grown), (world.scenery, round_them)]
    return [
        {
            int(stood.lift[at])
            for at, sprite in enumerate(stood.sprite.tolist())
            if world.sheet.names[sprite].startswith(one)
        }
        for stood, one in own
    ]


@pytest.mark.parametrize("kind", [BuildingKind.SUGAR, BuildingKind.FARM, BuildingKind.VINEYARD])
def test_a_farmstead_on_a_slope_is_raised_as_far_as_its_field_and_what_stands_round_them(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    slope = make_tile_map(hills_from_col=2, rise_per_col=150.0, mountains_from_col=CELL[1] + 1)
    world = world_with(slope, kind, sheet)

    lifts = own_lifts(world, kind)

    assert lifts[0] == lifts[1] == lifts[2]
    assert min(lifts[0]) > 0


@pytest.mark.parametrize("kind", [BuildingKind.SUGAR, BuildingKind.FARM, BuildingKind.VINEYARD])
def test_a_farmstead_among_hills_lies_level_with_its_field_and_what_stands_round_them(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    hills = make_tile_map(hills_from_col=2)
    world = world_with(hills, kind, sheet)

    lifts = own_lifts(world, kind)

    assert lifts == [{0}, {0}, {0}]
    assert world.elevation.lift(*hills.grid.center(CELL[0] + np.arange(2, 6), CELL[1])).max() > 1


def test_the_gold_dollar_hangs_over_a_farmstead_where_it_was_moved_off_a_river(
    sheet: SpriteSheet,
) -> None:
    kind = BuildingKind.FARM
    tile_map = with_river(*BY_THE_HOUSE[0])
    growth = Growth(Constructions(tile_map), QUIET)
    growth.build(Building(CELL, kind))
    growth.owners.own(CELL, kind)
    world = PixelWorld(tile_map, growth.constructions, sheet, *PLAIN_LOOKS[HexGrid])

    [(x, y, _)] = owned_tops(growth.constructions, growth.owners, sheet)

    scenery = world.scenery_in(0, 0)
    [house] = np.flatnonzero(scenery.sprite == sheet.index(building_sprite(kind, True)))
    px, py = world.projection.to_pixels(x, y)
    assert (px, py) == pytest.approx((scenery.x[house], scenery.y[house]), abs=1)
