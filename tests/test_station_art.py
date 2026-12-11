import math
from itertools import pairwise

import numpy as np
import pytest
from screens import PLAIN_LOOKS, DrawnSheets

from builders import flat_map
from railroads.sim.constructions import Constructions, Station, Track, TrackWidth
from railroads.sim.grids import Cell, FloatArray, HexGrid
from railroads.ui.pixel.art.lit_scene import CELL_METRES, LYING, Scene
from railroads.ui.pixel.art.station_parts import EDGE_FROM_TRACK
from railroads.ui.pixel.art.stations import (
    EVERY_LOOK,
    LOOKS,
    REACHES,
    STATIONS,
    TURNED_LINES,
    Look,
    station_ground,
    station_over,
    station_sprite,
)
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.road_surfaces import STREET
from railroads.ui.pixel.scenery import Scenery, station_look
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.station_overs import StationOvers
from railroads.ui.pixel.track_art import DOUBLE_SPACING, ISLAND_TRACKS
from railroads.ui.pixel.world import PixelWorld

HALT = (5, 5)
# The two ends of the track through a station for each way it runs on the screen.
ENDS = {"across": (0, 6), "falling": (2, 8), "upright": (3, 9), "rising": (4, 10)}
SPREADS = {
    TrackWidth.SINGLE: 0.0,
    TrackWidth.DOUBLE: DOUBLE_SPACING / 2,
    TrackWidth.QUADRUPLE: DOUBLE_SPACING / 2 + ISLAND_TRACKS,
}


def halt(line: str, width: TrackWidth = TrackWidth.SINGLE) -> Constructions:
    """A station on track running `line` on the screen, with a piece of track this wide joining
    it at each end."""
    constructions = Constructions(flat_map(11, 11))
    constructions.build(Station(HALT, ENDS[line]))
    grid = constructions.tile_map.grid
    for point in ENDS[line]:
        beyond, entry = grid.track_exit(HALT, point)
        ends = tuple(sorted((entry, (entry + 6) % 12)))
        constructions.build(Track(beyond, ends, width))
    return constructions


def scenery_of(
    constructions: Constructions,
    levels: dict[Cell, int] | None = None,
    streets: FloatArray | None = None,
) -> tuple[Scenery, SpriteSheet, PixelProjection]:
    sheet = SpriteSheet.load()
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    scenery = Scenery.of(
        constructions.tile_map, constructions, projection, sheet, levels, None, streets
    )
    return scenery, sheet, projection


def stations_in(scenery: Scenery, sheet: SpriteSheet) -> list[str]:
    return [name for i in scenery.sprite.tolist() if (name := sheet.names[i]) in STATIONS]


def look_at_level(level: int, wanted: str) -> Cell:
    """A cell where a station of this level takes the look named."""
    cells = ((row, col) for row in range(2, 40) for col in range(2, 40))
    return next(cell for cell in cells if station_look(cell, level).name == wanted)


def test_the_shipped_sheet_has_every_look_of_every_level_turned_each_way_track_runs() -> None:
    shipped = set(SpriteSheet.load().names)

    missing = [
        name(look, line)
        for look in EVERY_LOOK
        for line in TURNED_LINES
        for name in (station_sprite, station_ground)
        if name(look, line) not in shipped
    ]

    assert missing == []


@pytest.mark.parametrize("level", range(1, len(LOOKS) + 1))
def test_stations_of_a_level_take_all_its_looks_by_where_they_stand_and_no_other(
    level: int,
) -> None:
    cells = [(row, col) for row in range(20) for col in range(20)]

    taken = [station_look(cell, level) for cell in cells]

    assert {look.name for look in taken} == {look.name for look in LOOKS[level - 1]}
    assert taken == [station_look(cell, level) for cell in cells]


@pytest.mark.parametrize("line", list(TURNED_LINES))
@pytest.mark.parametrize("width", list(SPREADS))
def test_a_station_stands_exactly_by_its_outer_track_however_wide_that_is(
    line: str, width: TrackWidth
) -> None:
    constructions = halt(line, width)

    scenery, sheet, projection = scenery_of(constructions)

    grid = constructions.tile_map.grid
    cx, cy = (float(v) for v in grid.center(*HALT))
    at = np.flatnonzero(scenery.sprite == sheet.index(station_sprite(station_look(HALT, 1), line)))
    x = float(scenery.x[at[0]] + scenery.off_x[at[0]])
    y = float(scenery.y[at[0]] + scenery.off_y[at[0]])
    away = np.array(projection.to_plane(x, y), dtype=float) - (cx, cy)
    (ax, ay), (bx, by) = (grid.track_steps()[end] for end in ENDS[line])
    along = np.array((bx - ax, by - ay)) / math.hypot(bx - ax, by - ay)
    assert float(np.hypot(*away)) == pytest.approx(SPREADS[width], abs=1e-6)
    assert float(away @ along) == pytest.approx(0.0, abs=1e-6)
    assert away[1] <= 1e-9


def test_a_platform_lies_under_the_track_and_its_station_over_it() -> None:
    constructions = halt("across")

    scenery, sheet, _ = scenery_of(constructions)

    look = station_look(HALT, 1)
    ground, house = (
        int(np.flatnonzero(scenery.sprite == sheet.index(name(look, "across")))[0])
        for name in (station_ground, station_sprite)
    )
    assert scenery.under_track[ground] and scenery.flat[ground]
    assert not scenery.under_track[house]
    assert ground < house


def test_an_added_platform_is_built_in_a_look_of_the_level_below_its_stations() -> None:
    constructions = halt("across")
    added = (3, 5)
    constructions.build(Station(added, ENDS["across"], HALT))

    scenery, sheet, _ = scenery_of(constructions, {HALT: 5})

    names = stations_in(scenery, sheet)
    assert station_sprite(station_look(HALT, 5), "across") in names
    assert station_sprite(station_look(added, 4), "across") in names


def low_things(look: Look) -> FloatArray:
    """Where everything that stands in a station reaches along its track and across it, up to six
    metres above the ground."""
    scene = Scene()
    look.build(scene)
    standing = np.repeat((np.array(scene.flags) & LYING) == 0, scene.counts)
    corners = np.array(scene.corners)[standing]
    return corners[corners[:, 2] < 6, :2]


@pytest.mark.parametrize("look", EVERY_LOOK, ids=lambda look: look.name)
def test_what_stands_in_a_station_keeps_off_the_track_and_inside_its_hex(look: Look) -> None:
    u, v = low_things(look).T

    reaches = [
        u * math.cos(math.radians(turn)) + v * math.sin(math.radians(turn))
        for turn in range(0, 360, 30)
    ]

    assert v.max() < -EDGE_FROM_TRACK
    assert max(float(reach.max()) for reach in reaches) < CELL_METRES / 2


@pytest.mark.parametrize("level", range(1, len(LOOKS) + 1))
def test_nothing_in_the_stations_of_a_level_stands_further_out_than_that_level_reaches(
    level: int,
) -> None:
    u, v = np.concatenate([low_things(look) for look in LOOKS[level - 1]]).T

    long, deep = REACHES[level - 1]

    assert np.abs(u).max() <= long
    assert -v.min() <= deep


def lamps_round(line: str, level: int) -> set[tuple[int, int]]:
    """Where the lamps of the six streets round a station of this level stand."""
    constructions = halt(line)
    cx, cy = (float(v) for v in constructions.tile_map.grid.center(*HALT))
    corners = [
        (cx + math.sin(math.radians(turn)) / 3**0.5, cy + math.cos(math.radians(turn)) / 3**0.5)
        for turn in range(0, 420, 60)
    ]
    streets = np.array([(*start, *end, STREET) for start, end in pairwise(corners)])
    scenery, sheet, _ = scenery_of(constructions, {HALT: level}, streets)
    lamps = scenery.sprite == sheet.index("street_lamp")
    return set(zip(scenery.x[lamps].tolist(), scenery.y[lamps].tolist(), strict=True))


def test_no_street_lamp_stands_in_the_house_of_a_great_station() -> None:
    small = [lamps_round(line, 1) for line in TURNED_LINES]

    great = [lamps_round(line, 5) for line in TURNED_LINES]

    assert all(lit <= every for lit, every in zip(great, small, strict=True))
    assert sum(map(len, great)) < sum(map(len, small))


@pytest.mark.parametrize("width", list(SPREADS))
def test_a_footbridge_reaches_over_every_track_of_its_station(width: TrackWidth) -> None:
    cell = look_at_level(2, "spired")
    grid = HexGrid(rows=44, cols=44, km_per_cell=2.0)
    constructions = Constructions(flat_map(grid=grid))
    constructions.build(Station(cell, ENDS["across"]))
    beside = grid.track_exit(cell, 0)[0]
    constructions.build(Track(beside, ENDS["across"], width))

    scenery, sheet, _ = scenery_of(constructions, {cell: 2})

    look = station_look(cell, 2)
    names = stations_in(scenery, sheet)
    assert names.count(station_over(look, "across", int(width))) == 1
    assert names.index(station_over(look, "across", int(width))) > names.index(
        station_sprite(look, "across")
    )


class DrawList:
    def __init__(self) -> None:
        self.clips: list[tuple] = []
        self.images: list[tuple] = []

    def push_clip_rect(self, *clip: object) -> None:
        self.clips.append(clip)

    def pop_clip_rect(self) -> None:
        pass

    def add_image(self, *image: object) -> None:
        self.images.append(image)


def test_a_footbridge_is_drawn_again_only_over_what_passes_under_it(
    drawn_sheets: DrawnSheets, monkeypatch: pytest.MonkeyPatch
) -> None:
    cell = look_at_level(2, "spired")
    tile_map = flat_map(grid=HexGrid(rows=44, cols=44, km_per_cell=2.0))
    constructions = Constructions(tile_map)
    constructions.build(Station(cell, ENDS["across"]))
    sheet = SpriteSheet.from_image(*drawn_sheets[1])
    look = PLAIN_LOOKS[HexGrid]
    world = PixelWorld(tile_map, constructions, sheet, *look, station_levels={cell: 2})
    x, y = (float(v) for v in world.projection.to_pixels(*tile_map.grid.center(*cell)))
    overs, draw_list = StationOvers(world), DrawList()
    monkeypatch.setattr(
        "railroads.ui.pixel.station_overs.hello_imgui.create_texture_gpu_from_rgba_data",
        lambda pixels: type("Texture", (), {"texture_id": lambda _: 1})(),
    )

    overs.draw_over(draw_list, (x + 12, y - 3, x + 20, y), (0, 0), 1.0, 1)
    away = len(draw_list.images)
    overs.draw_over(draw_list, (x - 8, y - 3, x - 2, y), (0, 0), 1.0, 1)

    assert away == 0
    assert len(draw_list.images) == 1
