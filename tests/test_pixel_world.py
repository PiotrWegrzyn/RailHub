import json
import math
import pickle
from dataclasses import fields, replace

import numpy as np
import pytest
from screens import PLAIN_LOOKS, DrawnSheets, make_tile_map, make_world

from builders import flat_map
from railroads.sim.constructions import (
    BUILDING_RULES,
    CELL_SPACE,
    MERGED,
    PORT_KINDS,
    Building,
    BuildingKind,
    Constructions,
    Station,
    Track,
    TrackWidth,
)
from railroads.sim.grids import Cell, Grid, HexGrid, SquareGrid
from railroads.sim.tilemap import Relief, Temperature, Terrain, TileMap, Vegetation
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.ui.building_spots import laid_out
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel import track_art
from railroads.ui.pixel.art.crossing_names import SIDE_LOOKS, side_name
from railroads.ui.pixel.art.fences import FENCE_ANCHORS
from railroads.ui.pixel.art.layouts import HEX_TURN, LAYOUT_TURNS
from railroads.ui.pixel.art.painter import WALLS
from railroads.ui.pixel.art.plot_grounds import PLOT_GROUNDS
from railroads.ui.pixel.art.ports import (
    KINDS,
    PORT_GROUNDS,
    PORT_HEADINGS,
    port_quayside,
    port_sprite,
)
from railroads.ui.pixel.art.registry import SPRITES
from railroads.ui.pixel.art.stations import STATION_GROUNDS, STATIONS, station_sprite
from railroads.ui.pixel.ground import _depths
from railroads.ui.pixel.ground_palette import (
    AROUND,
    ASPHALT_HALF,
    CLEARING_DEPTH,
    CLEARING_DROP,
    EDGE_WANDERS,
    GROVE_FLOOR,
    IN_THE_WOODS,
    MILL_CLEARING,
    YARD_LEAST,
    YARD_SHARE,
)
from railroads.ui.pixel.lattice import Lattice
from railroads.ui.pixel.layer import resolution_for
from railroads.ui.pixel.noise import noise
from railroads.ui.pixel.plot_layouts import LAYOUTS
from railroads.ui.pixel.projection import CHUNK, ChunkPlacement, PixelProjection, hash01
from railroads.ui.pixel.relief import MOST_LIFT, raycast
from railroads.ui.pixel.road_surfaces import STREET
from railroads.ui.pixel.scenery import (
    BUILDING_SPRITES,
    Scenery,
    lies_flat,
    pictures_of,
    station_look,
)
from railroads.ui.pixel.sheet import FINE, FINEST, SHEET_INDEX, SpriteSheet
from railroads.ui.pixel.track_art import (
    TRIANGLE_FLOATS,
    TrackShapes,
    _raised_strip,
    _triangles,
    station_line,
)
from railroads.ui.pixel.track_preview import ghost
from railroads.ui.pixel.track_ribbons import FLAT_SHINE, RAILS, RAILS_REACH, SHAPE
from railroads.ui.pixel.woods import KINDS as TREE_KINDS
from railroads.ui.pixel.woods import TREE_WIDE
from railroads.ui.pixel.world import (
    CLOSE,
    FINER_TRACK,
    HIDDEN_BEYOND,
    MIST_SHOWS,
    TRACK_FINEST,
    PixelWorld,
)

GAME_LOOK = (-45.0, float(np.sqrt(2)))
LAID_SUFFIXES = tuple(f"_{layout}" for layout, turn in LAYOUT_TURNS.items() if turn != HEX_TURN)


@pytest.fixture(scope="module")
def sheet(drawn_sheets: DrawnSheets) -> SpriteSheet:
    return SpriteSheet.from_image(*drawn_sheets[1])


def test_sheet_holds_every_sprite_once_without_overlaps(drawn_sheets: DrawnSheets) -> None:
    image, places = drawn_sheets[1]

    boxes = [(x, y, x + w, y + h) for x, y, w, h, _, _ in places.values()]
    overlaps = [
        (a, b)
        for i, a in enumerate(boxes)
        for b in boxes[i + 1 :]
        if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    ]
    assert list(places) == [name for name in SPRITES if name in places]
    assert all(name.endswith(LAID_SUFFIXES) for name in SPRITES if name not in places)
    assert overlaps == []
    assert all(x1 <= image.width and y1 <= image.height for _, _, x1, y1 in boxes)


def test_every_sprite_stands_on_an_anchor_inside_it(drawn_sheets: DrawnSheets) -> None:
    _, places = drawn_sheets[1]

    # A child two pixels high may lose the one it stands on, and a slim lamp its foot.
    outside = {
        name
        for name, (_, _, w, h, ax, ay) in places.items()
        if h > 2 and not (0 <= ax < w and 0 <= ay < h) and not name.startswith("street_light_slim")
    }

    beside_their_spot = {port_quayside(kind, way) for kind in KINDS for way in PORT_HEADINGS}
    beside_their_spot |= {side_name(look, way) for look in SIDE_LOOKS for way in range(6)}
    assert outside <= beside_their_spot | PORT_GROUNDS.keys() | STATIONS.keys()


def test_shipped_sheet_has_the_sprites_the_game_draws() -> None:
    shipped = SpriteSheet.load()

    assert shipped.names == list(json.loads(SHEET_INDEX.read_text()))
    assert shipped.names == [name for name in SPRITES if name in shipped.names]
    assert all(name.endswith(LAID_SUFFIXES) for name in SPRITES if name not in shipped.names)
    assert all(pixels[..., 3].max() > 0 for pixels in shipped.pixels)


def test_variants_are_found_by_name(sheet: SpriteSheet) -> None:
    houses = sheet.variants("house")

    assert [sheet.names[i] for i in houses] == [f"house_{i}" for i in range(len(WALLS))]
    assert sheet.variants("farm") == []


def test_hash_is_repeatable_and_spread_between_zero_and_one() -> None:
    keys = np.arange(10_000)

    first, again, other = hash01(keys, 3), hash01(keys, 3), hash01(keys, 4)

    assert (first == again).all()
    assert (first != other).mean() > 0.99
    assert 0 <= first.min() and first.max() < 1
    assert abs(first.mean() - 0.5) < 0.02


@pytest.mark.parametrize("grid_type", [HexGrid, SquareGrid], ids=["hex", "square"])
def test_projection_turns_pixels_back_into_the_same_map_points(grid_type: type[Grid]) -> None:
    projection = PixelProjection.of(make_tile_map(grid_type).grid, *PLAIN_LOOKS[grid_type])

    px, py = projection.to_pixels(3.25, 7.5)

    assert projection.to_plane(px, py) == pytest.approx((3.25, 7.5))


@pytest.mark.parametrize("grid_type", [HexGrid, SquareGrid], ids=["hex", "square"])
def test_the_whole_map_fits_in_the_picture(grid_type: type[Grid]) -> None:
    grid = make_tile_map(grid_type).grid
    projection = PixelProjection.of(grid, *PLAIN_LOOKS[grid_type])
    width, height = grid.size()

    px, py = projection.to_pixels([0, width, width, 0], [0, 0, height, height])

    assert (px >= 0).all() and (px <= projection.size[0]).all()
    assert (py >= 0).all() and (py <= projection.size[1]).all()


def test_hexagons_are_one_pixel_cell_wide_and_squares_two_to_one_diamonds() -> None:
    hexes = PixelProjection.of(make_tile_map(HexGrid).grid, *PLAIN_LOOKS[HexGrid])
    squares = PixelProjection.of(make_tile_map(SquareGrid).grid, *PLAIN_LOOKS[SquareGrid])

    hex_step = np.subtract(hexes.to_pixels(1, 0), hexes.to_pixels(0, 0))
    east = np.subtract(squares.to_pixels(1, 0), squares.to_pixels(0, 0))

    assert hex_step == pytest.approx((PIXEL_CELL_WIDTH, 0))
    assert east == pytest.approx((PIXEL_CELL_WIDTH / 2, -PIXEL_CELL_WIDTH / 2 * TILT))


def test_the_scenery_of_the_map_holds_trees_of_the_woods_only_round_camps_and_is_sorted_back_to_front(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet)
    scenery = world.scenery

    trees = np.isin(scenery.sprite, sheet.variants("pine") + sheet.variants("leafy"))
    camps = np.isin(scenery.sprite, [sheet.index(BUILDING_SPRITES[k]) for k in IN_THE_WOODS])
    clearing = max(YARD_LEAST, float(sheet.sizes[:, 0].max()) * YARD_SHARE) * MILL_CLEARING
    gaps = np.hypot(
        scenery.x[trees][:, None] - scenery.x[camps][None, :],
        scenery.y[trees][:, None] - scenery.y[camps][None, :],
    )
    by_camp = (gaps <= clearing + abs(CLEARING_DROP)).any(axis=1)
    tree_x, tree_y = world.projection.to_plane(scenery.x[trees], scenery.y[trees])
    tree_rows, tree_cols = world.tile_map.grid.cell_at(tree_x, tree_y)
    in_forest = world.tile_map.vegetation[tree_rows, tree_cols] == Vegetation.FOREST
    assert not (in_forest & ~by_camp).any()
    assert scenery.wild[trees].all()
    assert not scenery.wild[camps].any()
    assert (np.diff(scenery.depth) >= 0).all()


def standing_in(scenery: Scenery) -> set[tuple[int, int, int]]:
    return set(zip(*(v.tolist() for v in (scenery.x, scenery.y, scenery.sprite)), strict=True))


def woods_of(world: PixelWorld, chunk: tuple[int, int]) -> set[tuple[int, int, int]]:
    """Where each tree of the woods in a chunk's scenery stands, and its sprite: the trees growing
    wild there that the scenery of the whole map does not hold."""
    stood = world.scenery_in(*chunk)
    sheet = world.sheet
    trees = stood.wild & np.isin(
        stood.sprite, [i for kind in TREE_KINDS for i in sheet.variants(kind)]
    )
    wild = (values[trees].tolist() for values in (stood.x, stood.y, stood.sprite))
    return set(zip(*wild, strict=True)) - standing_in(world.scenery)


def test_the_trees_of_a_chunks_woods_stand_where_woods_cover_the_ground_among_everything_else(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet)

    scenery = world.scenery_in(0, 0)

    trees = np.array(sorted(woods_of(world, (0, 0))))
    assert len(trees) > 100
    assert world.ground.woods_at(*np.floor(trees[:, :2]).T).all()
    assert np.isin(trees[:, 2], [i for kind in TREE_KINDS for i in sheet.variants(kind)]).all()
    assert (np.diff(scenery.depth) >= 0).all()


def test_what_stands_in_a_chunk_is_the_same_worked_out_in_steps_or_at_once(
    sheet: SpriteSheet,
) -> None:
    at_once = make_world(sheet).scenery_in(0, 0)
    world = make_world(sheet)

    steps = 1
    while not world.scenery_ready((0, 0), 0.0):
        steps += 1

    stepped = world.scenery_in(0, 0)
    assert steps > 3
    for field in fields(at_once):
        np.testing.assert_array_equal(getattr(stepped, field.name), getattr(at_once, field.name))


def test_a_chunk_begun_in_steps_is_finished_once_it_is_needed(sheet: SpriteSheet) -> None:
    at_once = make_world(sheet).scenery_in(0, 0)
    world = make_world(sheet)
    begun = world.scenery_ready((0, 0), 0.0)

    finished = world.scenery_in(0, 0)

    assert not begun
    assert standing_in(finished) == standing_in(at_once)


def test_what_stands_in_a_chunk_begun_before_a_building_came_up_is_begun_again(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet)
    cell = (2, 9)
    world.scenery_ready((1, 0), 0.0)

    world.constructions.build(Building(cell, BuildingKind.FACTORY))
    world.buildings_changed({cell})
    while not world.scenery_ready((1, 0), 0.0):
        pass

    anew = PixelWorld(world.tile_map, world.constructions, sheet, *PLAIN_LOOKS[HexGrid])
    assert standing_in(world.scenery_in(1, 0)) == standing_in(anew.scenery_in(1, 0))


def test_chunks_beside_each_other_stand_the_same_trees_where_they_meet(sheet: SpriteSheet) -> None:
    world = make_world(sheet)
    left, right = woods_of(world, (0, 0)), woods_of(world, (1, 0))

    def by_the_edge(trees: set[tuple[int, int, int]]) -> set[tuple[int, int, int]]:
        return {(x, y, look) for x, y, look in trees if abs(x - CHUNK) < TREE_WIDE}

    assert by_the_edge(left)
    assert by_the_edge(left) == by_the_edge(right)


def test_trees_felled_for_a_building_are_gone_from_the_scenery_of_their_chunk(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet)
    cell = (2, 9)
    px, py = (float(v) for v in world.projection.to_pixels(*world.tile_map.grid.center(*cell)))
    chunk = int(px) // CHUNK, int(py) // CHUNK

    def by_it() -> int:
        return sum(np.hypot(x - px, y - py) < 6 for x, y, _ in woods_of(world, chunk))

    before = by_it()

    world.constructions.build(Building(cell, BuildingKind.FACTORY))
    world.buildings_changed({cell})

    assert before > 0
    assert by_it() == 0


@pytest.mark.parametrize("look", [PLAIN_LOOKS[HexGrid], GAME_LOOK])
def test_a_station_house_is_drawn_over_the_buildings_in_the_cells_behind_it(
    sheet: SpriteSheet, look: tuple[float, float]
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    station = (10, 4)
    constructions.build(Station(station))
    projection = PixelProjection.of(tile_map.grid, *look)
    station_y = projection.to_pixels(*tile_map.grid.center(*station))[1]
    behind = [
        cell
        for cell in tile_map.grid.within(station, 1)
        if projection.to_pixels(*tile_map.grid.center(*cell))[1] < station_y - 1e-6
    ]
    for cell in behind:
        for _ in range(4):
            constructions.build(Building(cell, BuildingKind.HOUSE))

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    names = [sheet.names[i] for i in scenery.sprite.tolist()]
    line = station_line(constructions, projection, station)
    station_house = names.index(station_sprite(station_look(station, 1), line))
    houses = np.isin(scenery.sprite, sheet.variants("house"))
    assert np.flatnonzero(houses).max() < station_house


def woods_and_meadow(world: PixelWorld) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    grid = world.tile_map.grid
    px, py = world.projection.to_pixels(*grid.center(3, 9))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)
    picture = world.render(*chunk)
    left, top = chunk[0] * CHUNK, chunk[1] * CHUNK
    iy, ix = np.mgrid[0:CHUNK, 0:CHUNK]
    r, c = grid.cell_at(*world.projection.to_plane(left + ix + 0.5, top + iy + 0.5))
    inside = grid.contains(r, c)
    r, c = np.clip(r, 0, grid.rows - 1), np.clip(c, 0, grid.cols - 1)
    forest = inside & (world.tile_map.vegetation[r, c] == Vegetation.FOREST)
    meadow = inside & (world.tile_map.vegetation[r, c] == Vegetation.GRASS) & (r >= 9)
    return picture, forest, meadow


def test_woods_are_drawn_darker_than_meadow_with_crowns_and_floor(sheet: SpriteSheet) -> None:
    world = make_world(sheet, houses=0)

    picture, forest, meadow = woods_and_meadow(world)

    woods = picture[forest][:, :3].astype(int)
    grass = picture[meadow][:, :3].astype(int)
    assert woods.sum(axis=1).mean() < 0.75 * grass.sum(axis=1).mean()
    assert len(np.unique(woods, axis=0)) > 20


def test_a_chunk_over_ground_leaves_the_floor_of_its_woods_to_the_graphics_card_when_asked(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet, houses=0)
    _, forest, _ = woods_and_meadow(world)
    grid = world.tile_map.grid
    px, py = world.projection.to_pixels(*grid.center(3, 9))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)

    wooded = world.render(*chunk, over_ground=True)
    bare = world.render(*chunk, over_ground=True, surfaces=False)

    iy, ix = np.mgrid[0:CHUNK, 0:CHUNK]
    woods = world.ground.woods_at(chunk[0] * CHUNK + ix, chunk[1] * CHUNK + iy)
    between = forest & woods & (bare[..., 3] == 0)
    assert between.sum() > 30
    assert (wooded[between][:, 3] > 100).mean() > 0.9


def test_the_crowns_of_the_woods_stand_close_and_leave_little_of_their_floor_showing(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet, houses=0)
    _, forest, _ = woods_and_meadow(world)
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(3, 9))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)
    iy, ix = np.mgrid[0:CHUNK, 0:CHUNK]
    woods = forest & world.ground.woods_at(chunk[0] * CHUNK + ix, chunk[1] * CHUNK + iy)

    standing = world.render(*chunk, over_ground=True, surfaces=False)

    assert (standing[woods][:, 3] > 0).mean() > 0.9


def test_a_chunk_over_ground_leaves_the_floors_of_its_groves_to_the_graphics_card_when_asked(
    sheet: SpriteSheet,
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((12, 3), BuildingKind.DATE_PALMS))
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    px, py = world.projection.to_pixels(*tile_map.grid.center(12, 3))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)
    floor = np.zeros((CHUNK, CHUNK, 4))
    shown = np.ones((CHUNK, CHUNK), dtype=bool)
    world.ground.grove_floors(floor, chunk[0] * CHUNK, chunk[1] * CHUNK, 1, shown=shown)

    drawn = world.render(*chunk, over_ground=True)
    bare = world.render(*chunk, over_ground=True, surfaces=False)

    between = (floor[..., 3] > 0.9 * GROVE_FLOOR) & (bare[..., 3] == 0)
    assert between.sum() > 20
    assert (drawn[between][:, 3] > 100).all()


def floor_round(world: PixelWorld, cell: Cell) -> tuple[np.ndarray, int, int]:
    grid = world.tile_map.grid
    canvas = np.ones((CHUNK, CHUNK, 4), dtype=np.float32)
    px, py = world.projection.to_pixels(*grid.center(*cell))
    left, top = int(px) - CHUNK // 2, int(py) - CHUNK // 2
    world.ground.woods_floor(canvas, left, top, 1)
    return canvas, left, top


def test_woods_clear_round_what_is_built_in_them(sheet: SpriteSheet) -> None:
    world = make_world(sheet, houses=0)
    world.constructions.build(Building((2, 9), BuildingKind.FACTORY))
    world.buildings_changed({(2, 9)})

    canvas, _, _ = floor_round(world, (2, 9))

    factory = canvas[CHUNK // 2 - 2 : CHUNK // 2 + 3, CHUNK // 2 - 2 : CHUNK // 2 + 3, :3]
    assert (factory == 1).all()


def clearing_reach(world: PixelWorld, left: int, top: int) -> np.ndarray:
    """How far each pixel of a chunk from (`left`, `top`) lies from the middle of the first
    logging camp's clearing, as a share of the clearing's reach that way."""
    xs, feet, reaches = world.ground.clearings
    iy, ix = np.mgrid[0:CHUNK, 0:CHUNK]
    across = (left + ix + 0.5 - xs[0]) / reaches[0]
    down = (top + iy + 0.5 - feet[0] - CLEARING_DROP) / (reaches[0] * CLEARING_DEPTH)
    return np.hypot(across, down)


def test_a_logging_camp_stands_in_a_clearing_felled_under_it_with_woods_all_round_it(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet, houses=0)
    camp = sheet.index("logging_camp")
    standing = world.scenery.sprite == camp
    x, y = world.scenery.x[standing][0], world.scenery.y[standing][0]
    half = sheet.sizes[camp][0] / 2

    canvas, left, top = floor_round(world, (4, 8))

    iy, ix = np.mgrid[0:CHUNK, 0:CHUNK]
    wooded = (canvas[..., :3] < 1).any(axis=-1)
    under = (np.abs(left + ix + 0.5 - x) < half - 2) & (np.abs(top + iy + 0.5 - y) < 3)
    reach = clearing_reach(world, left, top)
    round_it = (reach > 1.1) & (reach < 1.6)
    assert not wooded[under].any()
    assert wooded[round_it].mean() > 0.8


def test_a_logging_camp_keeps_woods_in_its_cell_after_the_forest_there_is_cleared(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet, houses=0)
    grid = world.tile_map.grid
    world.tile_map.set_vegetation(np.array([4 * grid.cols + 8]), Vegetation.GRASS)
    world.buildings_changed({(4, 8)})

    canvas, left, top = floor_round(world, (4, 8))

    iy, ix = np.mgrid[0:CHUNK, 0:CHUNK]
    r, c = grid.cell_at(*world.projection.to_plane(left + ix + 0.5, top + iy + 0.5))
    in_cell = (r == 4) & (c == 8)
    wooded = (canvas[..., :3] < 1).any(axis=-1)
    beyond = in_cell & (clearing_reach(world, left, top) > 1.0)
    assert beyond.sum() > 10
    assert wooded[beyond].mean() > 0.6


def test_every_building_gets_its_sprite(sheet: SpriteSheet) -> None:
    scenery = make_world(sheet).scenery

    names = [sheet.names[i] for i in scenery.sprite]

    assert sum(name.startswith("house_") for name in names) == 3
    assert names.count("logging_camp") == 1
    assert names.count("farm") == 1


def painted_width(sheet: SpriteSheet, name: str) -> int:
    columns = np.flatnonzero((sheet.pixels[sheet.index(name)][..., 3] > 0.1).any(axis=0))
    return int(columns[-1] - columns[0] + 1)


@pytest.mark.parametrize("small", list(MERGED))
def test_big_and_mega_works_have_sprites_of_their_own_no_smaller_than_the_one_they_grew_from(
    sheet: SpriteSheet, small: BuildingKind
) -> None:
    big, mega = MERGED[small]

    names = [BUILDING_SPRITES[kind] for kind in (small, big, mega)]
    painted = [(sheet.pixels[sheet.index(name)][..., 3] > 0.5).sum() for name in names]

    assert len(set(names)) == 3
    assert painted[0] < painted[1] < painted[2] or BUILDING_RULES[small].space == CELL_SPACE


def test_no_works_but_a_port_is_drawn_wider_than_a_cell(sheet: SpriteSheet) -> None:
    names = {name for kind, name in BUILDING_SPRITES.items() if kind not in PORT_KINDS}

    widths = [painted_width(sheet, name) for name in names]

    assert max(widths) < PIXEL_CELL_WIDTH


def test_a_port_is_drawn_with_its_pier_running_out_towards_the_water(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((6, 1), BuildingKind.BIG_PORT))
    projection = PixelProjection.of(tile_map.grid, *GAME_LOOK)

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    assert sheet.index(port_sprite("big_port", 180)) in scenery.sprite.tolist()


def test_a_mega_works_stands_with_its_foot_inside_its_cell(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((10, 4), BuildingKind.MEGA_TEXTILE_MILL))
    projection = PixelProjection.of(tile_map.grid, *GAME_LOOK)
    mega = sheet.index(BUILDING_SPRITES[BuildingKind.MEGA_TEXTILE_MILL])

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    at = int(np.flatnonzero(scenery.sprite == mega)[0])
    painted = sheet.pixels[mega][..., 3] > 0.1
    lowest = painted.shape[0] - 1 - np.argmax(painted[::-1], axis=0)
    ax, ay = sheet.anchors[mega]
    on_ground = np.flatnonzero(painted.any(axis=0) & (lowest >= ay - 3))
    corners = np.array([projection.to_pixels(*c) for c in tile_map.grid.corners(10, 4)])
    assert scenery.x[at] - ax + on_ground.min() >= corners[:, 0].min() - 1
    assert scenery.x[at] - ax + on_ground.max() <= corners[:, 0].max() + 1


def track_hidden(world: PixelWorld, sheet: SpriteSheet, building: int, behind: bool = True) -> int:
    """How many pixels of the track drawn into the world at its true size, as close up, one
    building in its scenery covers: a pixel counts as track where most of it is solid track.
    Without the track `behind` it, only what it covers no further up the picture than its foot."""
    width, height = world.projection.size
    fine = world.track.layer(world.constructions.track(), 0, 0, width, height, FINEST)[..., 3]
    track = fine.reshape(height, FINEST, width, FINEST).mean(axis=(1, 3)) > 0.5
    index = int(world.scenery.sprite[building])
    ax, ay = sheet.anchors[index]
    left, top = int(world.scenery.x[building]) - ax, int(world.scenery.y[building]) - ay
    painted = sheet.pixels[index][..., 3] > 0.5
    rows, columns = np.nonzero(painted)
    if not behind:
        rows, columns = rows[rows >= ay], columns[rows >= ay]
    return int(track[rows + top, columns + left].sum())


@pytest.mark.parametrize("ends", [(0, 6), (2, 8), (4, 10), (0, 4)])
def test_buildings_in_a_cell_with_track_stand_off_the_track(
    sheet: SpriteSheet, ends: tuple[int, int]
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    for _ in range(3):
        constructions.build(Building((10, 4), BuildingKind.HOUSE))
    constructions.build(Building((10, 4), BuildingKind.BRICKWORKS))
    constructions.build(Track((10, 4), ends))

    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    buildings = np.flatnonzero(
        np.isin(world.scenery.sprite, [*sheet.variants("house"), sheet.index("brickworks")])
    )
    assert len(buildings) == 4
    assert [track_hidden(world, sheet, int(i), behind=False) for i in buildings] == [0] * 4
    assert not world.scenery.under_track.any()


@pytest.mark.parametrize(
    ("kind", "ends", "width"),
    [
        (BuildingKind.HOSPITAL, (2, 9), TrackWidth.DOUBLE),
        (BuildingKind.TAVERN, (0, 4), TrackWidth.QUADRUPLE),
        (BuildingKind.SOY_SAUCE_BREWERY, (4, 10), TrackWidth.QUADRUPLE),
        (BuildingKind.HOUSE, (0, 6), TrackWidth.QUADRUPLE),
    ],
)
def test_a_building_beside_track_stays_in_its_sixths_and_off_the_road_round_its_hex(
    sheet: SpriteSheet, kind: BuildingKind, ends: tuple[int, int], width: TrackWidth
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    cell = (10, 4)
    constructions.build(Building(cell, kind))
    constructions.build(Track(cell, ends, width))
    grid = tile_map.grid
    sixths = next(sides for sides, _ in laid_out(constructions, cell) if sides)
    projection = PixelProjection.of(grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    (at,) = np.flatnonzero(np.isin(scenery.sprite, pictures_of(sheet, kind)))
    index = int(scenery.sprite[at])
    painted = sheet.pixels[index][..., 3] > 0.1
    lowest = painted.shape[0] - 1 - np.argmax(painted[::-1], axis=0)
    anchor = sheet.anchors[index]
    columns = np.flatnonzero(painted.any(axis=0) & (lowest >= anchor[1] - 3))
    front = np.stack([columns, lowest[columns]], axis=1) - anchor
    foot = np.concatenate([front, -front]) + (scenery.x[at], scenery.y[at])
    middle = np.array(projection.to_pixels(*grid.center(*cell)))
    corners = np.array([projection.to_pixels(*c) for c in grid.corners(*cell)]) - middle
    edges = np.roll(corners, -1, axis=0) - corners
    outward = np.stack([edges[:, 1], -edges[:, 0]], axis=1)
    outward /= (
        np.hypot(*outward.T)[:, None] * np.sign(np.einsum("ij,ij->i", outward, corners))[:, None]
    )
    reach = np.einsum("ij,ij->i", outward, corners)
    way = np.array([[np.cos(np.pi * side / 3), np.sin(np.pi * side / 3)] for side in sixths])
    off = (np.array([scenery.x[at], scenery.y[at]]) - middle) / (1.0, TILT)
    assert ((foot - middle) @ outward.T <= reach * (1 - 2 * ASPHALT_HALF) + 1).all()
    assert off @ way.sum(axis=0) > 0


def test_a_building_with_no_room_clear_of_the_track_is_drawn_under_it(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((10, 4), BuildingKind.HOSPITAL))
    for ends in [(0, 6), (2, 8), (4, 10)]:
        constructions.build(Track((10, 4), ends))
    hospital = sheet.index(BUILDING_SPRITES[BuildingKind.HOSPITAL])

    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    at = int(np.flatnonzero(world.scenery.sprite == hospital)[0])
    x, y = int(world.scenery.x[at]), int(world.scenery.y[at])
    chunk_x, chunk_y = x // CHUNK, y // CHUNK
    left, top = chunk_x * CHUNK, chunk_y * CHUNK
    drawn = world.render(chunk_x, chunk_y)
    track = world.track.layer(constructions.track(), left, top, CHUNK, CHUNK, 1)
    ax, ay = sheet.anchors[hospital]
    rows, columns = np.nonzero(sheet.pixels[hospital][..., 3] > 0.5)
    rows, columns = rows + y - ay - top, columns + x - ax - left
    solid = track[rows, columns, 3] == 1
    shown = np.rint(track[rows, columns, :3][solid] * 255)

    assert world.scenery.under_track[at]
    assert world.scenery.under_track.sum() == 1
    assert solid.sum() > 0
    assert np.abs(drawn[rows, columns, :3][solid] - shown).max() <= 1


@pytest.mark.parametrize(
    ("kind", "cell"),
    [
        (BuildingKind.SKYSCRAPER, (11, 9)),
        (BuildingKind.MEGA_CLOCK_MAKER, (11, 4)),
        (BuildingKind.MEGA_STEEL_MILL, (11, 4)),
    ],
    ids=["the tallest skyscraper", "a mega works", "a mega works that could slide off the track"],
)
def test_a_building_too_tall_to_clear_the_track_behind_it_keeps_its_place_and_hides_it(
    sheet: SpriteSheet, kind: BuildingKind, cell: Cell
) -> None:
    constructions = Constructions(make_tile_map())
    constructions.build(Building(cell, kind))
    look = PLAIN_LOOKS[HexGrid]
    alone = PixelWorld(constructions.tile_map, constructions, sheet, *look)
    row, middle = cell
    for col in (middle - 1, middle, middle + 1):
        constructions.build(Track((row - 1, col), (0, 6)))

    world = PixelWorld(constructions.tile_map, constructions, sheet, *look)

    own = pictures_of(sheet, kind)
    (at,), (before,) = (
        np.flatnonzero(np.isin(each.scenery.sprite, own)) for each in (world, alone)
    )
    assert world.scenery.x[at] == alone.scenery.x[before]
    assert world.scenery.y[at] == alone.scenery.y[before]
    assert track_hidden(world, sheet, int(at)) > 0
    assert not world.scenery.under_track[at]


def test_homes_with_little_room_beside_track_never_stand_on_one_spot(sheet: SpriteSheet) -> None:
    constructions = Constructions(make_tile_map())
    constructions.build(Track((10, 4), (6, 10), TrackWidth.QUADRUPLE))
    for _ in range(2):
        constructions.build(Building((10, 4), BuildingKind.TENEMENT))

    scenery = PixelWorld(
        constructions.tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid]
    ).scenery

    homes = np.flatnonzero(np.isin(scenery.sprite, sheet.variants("tenement")))
    apart = np.hypot(np.diff(scenery.x[homes]), np.diff(scenery.y[homes]))
    assert len(homes) == 2
    assert apart[0] >= sheet.sizes[scenery.sprite[homes], 0].max() / 2


def test_a_tower_before_a_bridge_stands_before_it(sheet: SpriteSheet) -> None:
    land = make_tile_map()
    terrain = land.terrain.copy()
    terrain[10, 5] = Terrain.RIVER
    constructions = Constructions(replace(land, terrain=terrain))
    for col in (3, 4, 6):
        constructions.build(Track((10, col), (0, 6)))
    constructions.build(Track((10, 5), (0, 6), bed=TrackBed.BRIDGE, bridge=Bridge.STONE))
    constructions.build(Building((11, 5), BuildingKind.SKYSCRAPER))

    world = PixelWorld(constructions.tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    (tower,) = np.flatnonzero(np.isin(world.scenery.sprite, sheet.variants("skyscraper")))
    assert not world.scenery.under_track[tower]


def test_the_ground_of_a_town_cell_lies_under_the_track_through_it(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((10, 4), BuildingKind.HOUSE))
    for cell in tile_map.grid.neighbours(10, 4):
        constructions.build(Building(cell, BuildingKind.TENEMENT))
    constructions.build(Track((10, 4), (0, 6)))

    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    assert world.scenery.flat.any()
    assert world.scenery.under_track[world.scenery.flat].all()


def through(
    constructions: Constructions, cell: Cell, ends: tuple[int, int], width: TrackWidth
) -> None:
    """Lays track this wide through a cell and on into the cells beyond either end of it."""
    grid = constructions.tile_map.grid
    constructions.build(Track(cell, ends, width))
    for point in ends:
        beyond, entry = grid.track_exit(cell, point)
        count = len(grid.track_points())
        constructions.build(Track(beyond, (entry, (entry + count // 2) % count), width))


def corners_along(grid: Grid, cell: Cell, point: int) -> list[tuple[int, ...]]:
    """The places among the corners of each cell beside track running out of `cell` by the corner
    `point` and on along the edge between them, of the two corners that edge runs between."""
    beyond, entry = grid.track_exit(cell, point)
    ends = [np.add(grid.center(*cell), grid.track_points()[point])]
    ends.append(np.add(grid.center(*beyond), grid.track_points()[entry]))
    return [
        tuple(
            min(range(CELL_SPACE), key=lambda at: math.dist(grid.corners(*beside)[at], end))
            for end in ends
        )
        for beside in grid.track_flanks(cell, point)
    ]


def by_side(
    world: PixelWorld,
    sheet: SpriteSheet,
    kinds: tuple[str, ...],
    anchors: dict[int, tuple[int, int]],
) -> dict[Cell, dict[int, bool]]:
    """Whether each of the things standing along a side of a cell, of these `kinds` of sprite
    named after that side and anchored on it, is drawn under the track, by cell and side."""
    scenery, grid = world.scenery, world.tile_map.grid
    found: dict[Cell, dict[int, bool]] = {}
    for at, sprite in enumerate(scenery.sprite.tolist()):
        name = sheet.names[sprite]
        if name.startswith(kinds) and not scenery.flat[at]:
            side = int(name.split("_")[2])
            ax, ay = anchors[side]
            x, y = world.projection.to_plane(scenery.x[at] - ax, scenery.y[at] - ay)
            row, col = grid.cell_at(x, y)
            found.setdefault((int(row), int(col)), {})[side] = bool(scenery.under_track[at])
    return found


@pytest.mark.parametrize("width", [TrackWidth.SINGLE, TrackWidth.DOUBLE])
def test_the_fences_meeting_where_track_leaves_a_cell_by_a_corner_lie_under_it(
    sheet: SpriteSheet, width: TrackWidth
) -> None:
    constructions = Constructions(make_tile_map())
    for _ in range(CELL_SPACE - width):
        constructions.build(Building((10, 4), BuildingKind.HOUSE))
    through(constructions, (10, 4), (3, 9), width)

    world = PixelWorld(constructions.tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    fences = by_side(world, sheet, ("fence_",), FENCE_ANCHORS)[(10, 4)]
    assert len(fences) == CELL_SPACE - width
    assert fences == {side: side in (1, 2, 4, 5) for side in fences}


@pytest.mark.parametrize(
    ("width", "reaching"), [(TrackWidth.SINGLE, False), (TrackWidth.QUADRUPLE, True)]
)
def test_the_fences_beside_track_running_up_an_edge_lie_under_it_where_it_reaches_them(
    sheet: SpriteSheet, width: TrackWidth, reaching: bool
) -> None:
    constructions = Constructions(make_tile_map())
    grid = constructions.tile_map.grid
    through(constructions, (10, 4), (3, 9), width)
    beside = grid.track_flanks((10, 4), 9)
    for cell in beside:
        for _ in range(CELL_SPACE):
            constructions.build(Building(cell, BuildingKind.HOUSE))

    world = PixelWorld(constructions.tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    fences = by_side(world, sheet, ("fence_",), FENCE_ANCHORS)
    for cell, on in zip(beside, corners_along(grid, (10, 4), 9), strict=True):
        lying = {
            side: reaching and bool({side, (side + 1) % CELL_SPACE} & set(on)) for side in range(6)
        }
        assert fences[cell] == lying


def test_a_garden_beside_quadruple_track_running_up_its_edge_lies_under_it_there(
    sheet: SpriteSheet,
) -> None:
    constructions = Constructions(make_tile_map())
    grid = constructions.tile_map.grid
    through(constructions, (10, 4), (3, 9), TrackWidth.QUADRUPLE)
    cell = grid.track_flanks((10, 4), 9)[0]
    constructions.build(Building(cell, BuildingKind.HOUSE))
    on = set(corners_along(grid, (10, 4), 9)[0])

    world = PixelWorld(constructions.tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    plots = world.plots
    lying = {
        side: under
        for layout, side, under in zip(
            plots.layout.tolist(), plots.side.tolist(), plots.under.tolist(), strict=True
        )
        if layout >= len(LAYOUTS)
    }
    assert len(lying) == CELL_SPACE - 1
    assert lying == {side: bool({side, (side + 1) % CELL_SPACE} & on) for side in lying}


@pytest.mark.parametrize("ends", [(0, 6), (2, 8), (4, 10)])
def test_no_lamp_stands_on_track_crossing_its_street(
    sheet: SpriteSheet, ends: tuple[int, int]
) -> None:
    constructions = Constructions(make_tile_map())
    grid = constructions.tile_map.grid
    through(constructions, (10, 4), ends, TrackWidth.SINGLE)
    corners = grid.corners(10, 4)
    streets = np.array(
        [
            (*start, *end, STREET)
            for start, end in zip(corners, corners[1:] + corners[:1], strict=True)
        ]
    )
    projection = PixelProjection.of(grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(
        constructions.tile_map, constructions, projection, sheet, {}, None, streets
    )

    assert np.count_nonzero(scenery.sprite == sheet.index("street_lamp")) == CELL_SPACE - 2


def test_track_that_nothing_joins_leaves_the_lamps_of_the_street_it_ends_short_of(
    sheet: SpriteSheet,
) -> None:
    constructions = Constructions(make_tile_map())
    grid = constructions.tile_map.grid
    constructions.build(Track((10, 4), (0, 6), TrackWidth.QUADRUPLE))
    corners = grid.corners(10, 4)
    streets = np.array(
        [
            (*start, *end, STREET)
            for start, end in zip(corners, corners[1:] + corners[:1], strict=True)
        ]
    )
    projection = PixelProjection.of(grid, *PLAIN_LOOKS[HexGrid])

    scenery = Scenery.of(
        constructions.tile_map, constructions, projection, sheet, {}, None, streets
    )

    assert np.count_nonzero(scenery.sprite == sheet.index("street_lamp")) == CELL_SPACE


def test_buildings_beside_a_bridge_never_stand_on_the_track_climbing_to_it(
    sheet: SpriteSheet,
) -> None:
    land = make_tile_map()
    terrain = land.terrain.copy()
    terrain[10, 5] = Terrain.RIVER
    tile_map = replace(land, terrain=terrain)
    constructions = Constructions(tile_map)
    for _ in range(4):
        constructions.build(Building((10, 4), BuildingKind.TENEMENT))
    for col in (3, 4, 6):
        constructions.build(Track((10, col), (0, 6), TrackWidth.DOUBLE))
    constructions.build(
        Track((10, 5), (0, 6), TrackWidth.DOUBLE, TrackBed.BRIDGE, bridge=Bridge.STONE)
    )

    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    homes = np.flatnonzero(np.isin(world.scenery.sprite, sheet.variants("tenement")))
    over_track = [
        track_hidden(world, sheet, int(i), behind=False) > 0 and not world.scenery.under_track[i]
        for i in homes
    ]
    assert len(homes) == 4
    assert over_track == [False] * 4


def test_laying_track_through_a_town_moves_its_buildings_off_it(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    for _ in range(4):
        constructions.build(Building((10, 4), BuildingKind.HOUSE))
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    constructions.build(Track((10, 4), (2, 8)))

    world.buildings_changed([(10, 4)])

    houses = np.flatnonzero(np.isin(world.scenery.sprite, sheet.variants("house")))
    assert [track_hidden(world, sheet, int(i)) for i in houses] == [0] * 4


@pytest.mark.parametrize("kind", [BuildingKind.BAKERY, BuildingKind.DAIRY])
def test_bakeries_and_dairies_stand_bigger_than_a_house(
    sheet: SpriteSheet, kind: BuildingKind
) -> None:
    house = sheet.sizes[sheet.variants("house")].max(axis=0)

    size = sheet.sizes[sheet.index(BUILDING_SPRITES[kind])]

    assert (size > house).all()


def test_chunks_are_drawn_the_same_every_time(sheet: SpriteSheet) -> None:
    world = make_world(sheet)

    first, again = world.render(0, 1), world.render(0, 1)

    assert first.shape == (CHUNK, CHUNK, 4)
    assert (first == again).all()


def test_beyond_the_map_chunks_are_clear(sheet: SpriteSheet) -> None:
    world = make_world(sheet)
    across, down = world.projection.chunks

    pixels = world.render(across, down)

    assert (pixels[..., 3] == 0).all()


def test_sea_is_blue_and_land_is_green(sheet: SpriteSheet) -> None:
    world = make_world(sheet)
    grid = world.tile_map.grid
    sea = np.round(world.projection.to_pixels(*grid.center(8, 0))).astype(int)
    land = np.round(world.projection.to_pixels(*grid.center(14, 9))).astype(int)

    def color(point: np.ndarray) -> np.ndarray:
        chunk = world.render(point[0] // CHUNK, point[1] // CHUNK)
        return chunk[point[1] % CHUNK, point[0] % CHUNK, :3].astype(int)

    r, g, b = color(sea)
    lr, lg, lb = color(land)
    assert b > g > r
    assert lg > lr and lg > lb


def test_buildings_show_in_the_chunk_they_stand_in(sheet: SpriteSheet) -> None:
    with_houses, without = make_world(sheet, houses=6), make_world(sheet, houses=0)
    px, py = with_houses.projection.to_pixels(*with_houses.tile_map.grid.center(10, 4))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)

    changed = with_houses.render(*chunk) != without.render(*chunk)

    assert changed.any(axis=-1).sum() > 100


def test_placement_covers_the_view_with_whole_pixel_chunks() -> None:
    projection = PixelProjection.of(SquareGrid(rows=200, cols=200, km_per_cell=2.0), 0.0, 1.0)
    clip = ((0.0, 0.0), (1280.0, 800.0))

    placement = ChunkPlacement.of(projection, (3000.3, 2000.7), 2, (640.0, 400.0), clip)

    rects = [placement.screen_rect(chunk) for chunk in placement.chunks]
    assert placement.origin == (round(640 - 6000.6), round(400 - 4001.4))
    assert min(left for (left, _), _ in rects) <= 0
    assert max(right for _, (right, _) in rects) >= 1280
    assert min(top for (_, top), _ in rects) <= 0
    assert max(bottom for _, (_, bottom) in rects) >= 800
    assert all(right - left == 2 * CHUNK for (left, _), (right, _) in rects)


def test_placement_leaves_out_chunks_past_the_picture() -> None:
    projection = PixelProjection.of(SquareGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)

    placement = ChunkPlacement.of(projection, (0.0, 0.0), 1, (640.0, 400.0), ((0, 0), (1280, 800)))

    assert placement.chunks == [(0, 0), (1, 0)]


def make_hilly_world(sheet: SpriteSheet, rise_per_col: float = 0.0) -> PixelWorld:
    tile_map = make_tile_map(hills_from_col=6, rise_per_col=rise_per_col)
    return PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])


def test_mountains_have_no_sprites_and_no_loose_rocks(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map(hills_from_col=4, mountains_from_col=8)
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])
    scenery = world.scenery

    x, y = world.projection.to_plane(scenery.x, scenery.y)
    rows, cols = tile_map.grid.cell_at(x, y)
    relief = tile_map.relief[rows, cols]
    rocks = scenery.sprite == sheet.index("rocks")
    assert sheet.variants("hill") == [] and sheet.variants("mountain") == []
    assert not (rocks & (relief == Relief.MOUNTAINS)).any()


def test_slopes_facing_the_light_are_lighter_than_slopes_facing_away(sheet: SpriteSheet) -> None:
    rising_east, rising_west = make_hilly_world(sheet, 120.0), make_hilly_world(sheet, -120.0)

    facing_light = rising_east.ground._relief_light[
        rising_east.ground._relief_light.shape[0] // 2, 20:30
    ]
    facing_away = rising_west.ground._relief_light[
        rising_west.ground._relief_light.shape[0] // 2, 20:30
    ]

    assert facing_light.mean() > 0.3
    assert facing_away.mean() < -0.3


def test_new_buildings_put_up_the_scenery_again_and_name_the_chunks_to_redraw(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet)
    cell = (6, 3)
    world.constructions.build(Building(cell, BuildingKind.FLATS))
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(*cell))

    chunks = world.buildings_changed([cell])

    assert (int(px // CHUNK), int(py // CHUNK)) in chunks
    assert np.isin(world.scenery.sprite, sheet.variants("flats")).sum() == 1


def track_chunk(
    sheet: SpriteSheet,
    pieces: list[Track],
    stations: tuple[Station, ...] = (),
    at: Cell = (10, 3),
    resolution: int = 1,
) -> tuple[PixelWorld, np.ndarray]:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    for piece in pieces:
        constructions.build(piece)
    for station in stations:
        constructions.build(station)
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    px, py = world.projection.to_pixels(*tile_map.grid.center(*at))
    return world, world.render(int(px // CHUNK), int(py // CHUNK), resolution)


def track_drawn(chunk: np.ndarray, bare: np.ndarray) -> np.ndarray:
    """Where track is drawn over the chunk `bare` without it: the pixels it changed that are not the
    green of the grass the bushes it cleared away stood on."""
    rgb = chunk[..., :3].astype(int)
    green = rgb[..., 1] > np.maximum(rgb[..., 0], rgb[..., 2]) + 8
    return (chunk != bare).any(axis=-1) & ~green


def rails(chunk: np.ndarray) -> np.ndarray:
    """The pixels lit mostly by a rail: on grass and dark track, only rails are this light."""
    return chunk[..., :3].min(axis=-1) > 140


def rails_along(chunk: np.ndarray, row: int) -> int:
    """How many rails a row of the chunk crosses."""
    return rails_across(chunk.transpose(1, 0, 2), row)


def rails_across(chunk: np.ndarray, column: int, rows: slice = slice(None)) -> int:
    """How many rails a column of the chunk crosses, within `rows`: how often it turns light
    and dark again."""
    light = chunk[rows, column, :3].min(axis=-1).astype(int)
    peaks = (light[1:-1] > light[:-2]) & (light[1:-1] >= light[2:]) & (light[1:-1] > 115)
    return int(peaks.sum())


def at_cell(world: PixelWorld, cell: Cell, dx: float = 0.0, resolution: int = 1) -> tuple[int, int]:
    """Where a point `dx` cells right of a cell's centre lies in its chunk drawn at `resolution`,
    as a column and row."""
    x, y = world.tile_map.grid.center(*cell)
    px, py = world.projection.to_pixels(x + dx, y)
    return int(px % CHUNK * resolution), int(py % CHUNK * resolution)


def test_track_crossing_in_a_cell_keeps_the_rails_of_both(sheet: SpriteSheet) -> None:
    across = Track((10, 3), (0, 6))
    alone = rails(track_chunk(sheet, [across])[1])

    crossed = rails(track_chunk(sheet, [across, Track((10, 3), (3, 9))])[1])

    assert (crossed | ~alone).all()
    assert crossed.sum() > alone.sum()


def test_double_track_lays_two_tracks_side_by_side(sheet: SpriteSheet) -> None:
    world, single = track_chunk(sheet, [Track((10, 3), (3, 9))], resolution=FINEST)

    _, double = track_chunk(sheet, [Track((10, 3), (3, 9), TrackWidth.DOUBLE)], resolution=FINEST)

    _, row = at_cell(world, (10, 3), resolution=FINEST)
    assert rails_along(single, row) == 2
    assert rails_along(double, row) == 4


def test_track_running_across_the_picture_lies_half_as_wide_as_track_running_up_it(
    sheet: SpriteSheet,
) -> None:
    world, across = track_chunk(sheet, [Track((10, 3), (0, 6))], resolution=FINEST)
    _, upright = track_chunk(sheet, [Track((10, 3), (3, 9))], resolution=FINEST)
    _, bare = track_chunk(sheet, [], resolution=FINEST)

    column, row = at_cell(world, (10, 3), resolution=FINEST)

    changed = (np.abs(across.astype(int) - bare) > 8).any(axis=-1)
    widened = (np.abs(upright.astype(int) - bare) > 8).any(axis=-1)
    tall = np.flatnonzero(changed[:, column])
    wide = np.flatnonzero(widened[row])
    assert (tall.max() - tall.min()) < 0.75 * (wide.max() - wide.min())


def reach(sheet: SpriteSheet, piece: Track) -> float:
    """How far from the middle of its cell, in art pixels, the farthest pixel the piece changes
    lies."""
    bare = track_chunk(sheet, [])[1].astype(int)
    world, laid = track_chunk(sheet, [piece])
    column, row = at_cell(world, piece.cell)
    rows, columns = np.nonzero((np.abs(laid.astype(int) - bare) > 8).any(axis=-1))
    return float(np.hypot(columns - column, rows - row).max())


@pytest.mark.parametrize("ends", [(0, 4), (0, 8), (2, 6), (2, 10), (4, 8), (4, 10), (6, 10)])
def test_double_track_round_a_bend_reaches_at_most_a_pixel_further_than_straight_track(
    sheet: SpriteSheet, ends: tuple[int, int]
) -> None:
    straight = reach(sheet, Track((10, 3), (0, 6), TrackWidth.DOUBLE))

    bent = reach(sheet, Track((10, 3), ends, TrackWidth.DOUBLE))

    assert bent <= straight + 1


def test_electric_track_hangs_wires_over_it(sheet: SpriteSheet) -> None:
    plain = track_chunk(sheet, [Track((10, 3), (0, 6))], resolution=FINEST)[1]

    electric = track_chunk(sheet, [Track((10, 3), (0, 6), electric=True)], resolution=FINEST)[1]

    wired = (electric != plain).any(axis=-1)
    bare = track_chunk(sheet, [], resolution=FINEST)[1]
    track_rows = np.flatnonzero(track_drawn(plain, bare).any(axis=1))
    assert wired.any(axis=1)[: track_rows.min()].any()


def test_a_guideway_on_its_own_is_a_beam_without_rails(sheet: SpriteSheet) -> None:
    bare = track_chunk(sheet, [], resolution=FINEST)[1]
    plain = track_chunk(sheet, [Track((10, 3), (0, 6))], resolution=FINEST)[1]

    alone = Track((10, 3), (0, 6), maglev=True, rails=False)
    guideway = track_chunk(sheet, [alone], resolution=FINEST)[1]
    over_rails = track_chunk(sheet, [Track((10, 3), (0, 6), maglev=True)], resolution=FINEST)[1]

    assert (guideway != bare).any()
    assert _rail_coloured(guideway) * 4 < _rail_coloured(plain)
    assert _rail_coloured(over_rails) * 2 > _rail_coloured(plain)
    assert _concrete(guideway) > 2 * _concrete(plain)


def _rail_coloured(chunk: np.ndarray) -> int:
    return int((np.abs(chunk[..., :3].astype(int) - FLAT_SHINE).max(axis=-1) < 12).sum())


def _concrete(chunk: np.ndarray) -> int:
    rgb = chunk[..., :3].astype(int)
    grey = rgb.max(axis=-1) - rgb.min(axis=-1) < 16
    return int((grey & (rgb.min(axis=-1) > 150) & (rgb.max(axis=-1) < 220)).sum())


def test_track_running_across_the_picture_shows_narrower_than_running_up_it(
    sheet: SpriteSheet,
) -> None:
    bare = track_chunk(sheet, [])[1]

    across = track_chunk(sheet, [Track((10, 3), (0, 6))])[1]
    upright = track_chunk(sheet, [Track((10, 3), (3, 9))])[1]

    across_width = track_drawn(across, bare).any(axis=1).sum()
    upright_width = track_drawn(upright, bare).any(axis=0).sum()
    assert across_width < upright_width


@pytest.mark.parametrize(
    ("kinds", "maglev"),
    [((True, True), True), ((True, None), True), ((True, False), True), ((None, None), False)],
)
def test_a_station_shows_a_guideway_where_a_guideway_comes_in(
    sheet: SpriteSheet, kinds: tuple[bool | None, bool | None], maglev: bool
) -> None:
    sides = ((10, 3), (10, 5))
    line = [
        Track(cell, (0, 6), maglev=kind)
        for cell, kind in zip(sides, kinds, strict=True)
        if kind is not None
    ]
    world, _ = track_chunk(sheet, line, stations=(Station((10, 4), (0, 6)),))

    piece = world.track.station_piece((10, 4))

    assert piece.maglev == maglev
    assert not (piece.maglev and piece.electric)


def test_track_into_a_station_runs_on_through_it_past_its_platform(sheet: SpriteSheet) -> None:
    line = [Track((10, c), (0, 6)) for c in (2, 3, 5)]
    world, chunk = track_chunk(sheet, line, stations=(Station((10, 4), (0, 6)),), resolution=FINEST)
    _, bare = track_chunk(sheet, line, resolution=FINEST)

    column, row = at_cell(world, (10, 4), 0.4, FINEST)
    platform, _ = at_cell(world, (10, 4), 0.1, FINEST)

    track = slice(row - 3, row + 4)
    beside = slice(row - 12, row - 5)
    assert rails_across(chunk, column, track) > 0
    assert rails_across(bare, column, track) == 0
    assert (chunk[beside, platform] != bare[beside, platform]).any(axis=-1).all()


def test_planned_track_shows_as_the_real_track_faded_to_a_see_through_grey() -> None:
    pixels = np.array([[[0.33, 0.24, 0.16, 1.0], [0.7, 0.7, 0.68, 1.0], [0.0, 0.0, 0.0, 0.0]]])

    faded = ghost(pixels).astype(int)

    spread = faded[0, :2, :3].max(axis=1) - faded[0, :2, :3].min(axis=1)
    assert (spread < 20).all()
    assert faded[0, 1, 0] > faded[0, 0, 0] + 60
    assert 0 < faded[0, 0, 3] < 255
    assert faded[0, 2, 3] == 0


@pytest.fixture(scope="module")
def fine_sheet(drawn_sheets: DrawnSheets) -> SpriteSheet:
    return SpriteSheet.from_image(*drawn_sheets[FINE])


def test_the_fine_sheet_holds_the_same_sprites_twice_as_big_on_the_same_spots(
    sheet: SpriteSheet, fine_sheet: SpriteSheet
) -> None:
    shipped = SpriteSheet.load_fine()

    assert shipped.names == fine_sheet.names == sheet.names
    assert np.abs(fine_sheet.sizes - FINE * sheet.sizes).max() <= 2
    assert np.abs(fine_sheet.anchors - FINE * sheet.anchors).max() <= 2


def test_the_finest_sheet_holds_the_same_sprites_twice_as_big_as_the_fine_one(
    sheet: SpriteSheet,
) -> None:
    fine = SpriteSheet.load_fine()

    finest = SpriteSheet.load_finest()

    times = FINEST // FINE
    assert finest.names == sheet.names
    assert np.abs(finest.sizes - times * fine.sizes).max() <= 6
    assert np.abs(finest.anchors - times * fine.anchors).max() <= 6


def test_the_closest_view_draws_what_stands_on_the_ground_from_the_finest_sheet(
    sheet: SpriteSheet, fine_sheet: SpriteSheet
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    for _ in range(6):
        constructions.build(Building((10, 4), BuildingKind.HOUSE))
    look = PLAIN_LOOKS[HexGrid]
    fine_only = PixelWorld(tile_map, constructions, sheet, *look, fine=fine_sheet)
    finest = PixelWorld(
        tile_map, constructions, sheet, *look, fine=fine_sheet, finest=SpriteSheet.load_finest()
    )
    px, py = finest.projection.to_pixels(*tile_map.grid.center(10, 4))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)

    blown_up, sharp = fine_only.render(*chunk, CLOSE), finest.render(*chunk, CLOSE)

    assert finest.resolutions == (1, FINE)
    assert sharp.shape == blown_up.shape
    assert (sharp != blown_up).any()
    assert (finest.render(*chunk, FINE) == fine_only.render(*chunk, FINE)).all()


def test_a_copy_of_the_world_carries_the_finest_sheet_as_bytes(
    sheet: SpriteSheet, fine_sheet: SpriteSheet
) -> None:
    tile_map = make_tile_map()
    world = PixelWorld(
        tile_map,
        Constructions(tile_map),
        sheet,
        *PLAIN_LOOKS[HexGrid],
        fine=fine_sheet,
        finest=SpriteSheet.load_finest(),
    )
    world.render(0, 1, CLOSE)

    copy = pickle.loads(pickle.dumps(world))

    assert (copy.render(0, 1, CLOSE) == world.render(0, 1, CLOSE)).all()


def test_a_fine_chunk_keeps_the_grounds_colours_textured_and_draws_what_stands_on_it_finer(
    sheet: SpriteSheet, fine_sheet: SpriteSheet
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid], fine=fine_sheet)
    bare = world.render(0, 1)
    for _ in range(6):
        constructions.build(Building((10, 4), BuildingKind.HOUSE))
    world.buildings_changed([(10, 4)])
    px, py = world.projection.to_pixels(*tile_map.grid.center(10, 4))
    chunk = (int(px) // CHUNK, int(py) // CHUNK)

    coarse, fine = world.render(*chunk), world.render(*chunk, FINE)
    blown_up = coarse.repeat(FINE, axis=0).repeat(FINE, axis=1)
    fine_bare = world.render(0, 1, FINE).astype(float)
    bare_blown = bare.repeat(FINE, axis=0).repeat(FINE, axis=1).astype(float)

    assert world.resolutions == (1, FINE)
    assert fine.shape == (CHUNK * FINE, CHUNK * FINE, 4)
    assert abs(fine_bare[..., :3].mean() - bare_blown[..., :3].mean()) < 0.08 * 255
    assert (fine_bare != bare_blown).any()
    assert (fine != blown_up).any(axis=-1).sum() > 100


def test_fine_track_keeps_one_pixel_rails_over_twice_the_pixels(sheet: SpriteSheet) -> None:
    line = [Track((10, c), (0, 6)) for c in (2, 3, 4)]
    world, _ = track_chunk(sheet, line)
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(10, 3))
    left, top = int(px) - 32, int(py) - 32

    coarse = world.track.layer(line[1:2], left, top, 64, 64)
    fine = world.track.layer(line[1:2], left, top, 64, 64, FINE)

    rails = [
        np.all(np.abs(layer[..., :3] - np.array(FLAT_SHINE) / 255) < 0.01, axis=-1)
        for layer in (coarse, fine)
    ]
    assert fine.shape == (128, 128, 4)
    assert rails[0].sum() < rails[1].sum() < 5 * rails[0].sum()


@pytest.mark.parametrize(("screen", "resolution"), [(1, 1), (2, 2), (3, 1), (4, 2), (8, 2)])
def test_chunks_are_drawn_fine_where_they_blow_up_evenly(screen: int, resolution: int) -> None:
    chosen = resolution_for(screen, (1, FINE))

    assert chosen == resolution


def test_meadow_grass_is_shaded_smoothly_rather_than_in_a_few_steps(sheet: SpriteSheet) -> None:
    world = make_world(sheet, houses=0)
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(12, 4))
    left, top = int(px) - 40, int(py) - 20

    rgb, _ = world.ground.render(left, top, 40)

    shades = np.unique(rgb[:, :80].round().astype(int).reshape(-1, 3), axis=0)
    assert len(shades) > 40


def test_a_chunk_drawn_over_ground_laid_on_its_ground_matches_the_whole_chunk(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet)
    rgb, alpha = world.ground.render(0, 0, CHUNK)

    whole = world.render(0, 0)
    over = world.render(0, 0, over_ground=True)

    cover = over[..., 3:] / 255
    laid = np.rint((over[..., :3] / 255 * cover + rgb / 255 * (1 - cover)) * 255)
    difference = np.abs(laid - whole[..., :3])[alpha > 0]
    assert (over[..., 3] < 255).any()
    assert difference.max() <= 1


def woods_sampled_at_every_pixel(
    world: PixelWorld, left: int, top: int, width: int, rows: int
) -> np.ndarray:
    grid = world.tile_map.grid
    iy, ix = np.mgrid[top : top + rows, left : left + width]
    x, y = world.projection.to_plane(ix + 0.5, iy + 0.5)
    r, c = grid.cell_at(x, y)
    r, c = np.clip(r, 0, grid.rows - 1), np.clip(c, 0, grid.cols - 1)
    share = np.zeros(x.shape, dtype=np.float32)
    for dx, dy in AROUND:
        sr, sc = grid.cell_at(x + dx, y + dy)
        sr, sc = np.clip(sr, 0, grid.rows - 1), np.clip(sc, 0, grid.cols - 1)
        share += world.ground._woods[sr, sc]
    share /= len(AROUND)
    edge = sum(deep * (noise(x, y, size, seed) - 0.5) for size, deep, seed in EDGE_WANDERS)
    land = world.tile_map.terrain[r, c] == Terrain.LAND
    return land & np.where((share > 0) & (share < 1), share + edge > 0.5, share >= 1)


@pytest.mark.parametrize("grid_type", [HexGrid, SquareGrid], ids=["hex", "square"])
def test_woods_cover_what_the_cells_round_each_pixel_say_without_looking_at_all(
    sheet: SpriteSheet, grid_type: type[Grid]
) -> None:
    world = make_world(sheet, grid_type)
    grid = world.tile_map.grid

    for cell in ((4, 6), (0, 11)):
        px, py = world.projection.to_pixels(*grid.center(*cell))
        left, top, cols, rows = int(px) - 110, int(py) - 100, 220, 200
        points = Lattice(world.projection, left, top, cols, rows, grid=grid)
        r, c, _ = points.cells(left, top, cols, rows)

        woods = world.ground._forested(*points.plane(left, top, cols, rows), r, c)

        expected = woods_sampled_at_every_pixel(world, left, top, cols, rows)
        assert expected.any()
        assert np.array_equal(woods, expected)


def test_the_floor_of_the_woods_drawn_finer_is_worked_out_at_every_pixel_not_every_art_pixel(
    sheet: SpriteSheet,
) -> None:
    world = make_world(sheet, houses=0)
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(3, 9))
    left, top = int(px) - 32, int(py) - 32
    canvas = np.zeros((64 * FINE, 64 * FINE, 4))
    canvas[..., 3] = 1.0

    world.ground.woods_floor(canvas, left, top, FINE)

    blocks = canvas.reshape(64, FINE, 64, FINE, 4)
    uneven = (blocks != blocks[:, :1, :, :1]).any(axis=(1, 3, 4))
    assert uneven.sum() > 64 * 64 // 4


def desert_beside_grassland() -> TileMap:
    grid = HexGrid(rows=12, cols=12, km_per_cell=2.0)
    temperature = np.full(grid.shape, Temperature.NORMAL, dtype=np.uint8)
    vegetation = np.full(grid.shape, Vegetation.GRASS, dtype=np.uint8)
    temperature[:, 6:] = Temperature.HOT
    vegetation[:, 6:] = Vegetation.BARREN
    return flat_map(grid=grid, temperature=temperature, vegetation=vegetation)


def test_biomes_meet_along_a_winding_line_not_along_the_cells_edges(sheet: SpriteSheet) -> None:
    tile_map = desert_beside_grassland()
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])
    x, y = world.projection.to_plane(
        np.arange(CHUNK)[None, :] + 0.5, np.arange(CHUNK)[:, None] + 0.5
    )
    _, cols = tile_map.grid.cell_on_map(x, y)
    on_map = tile_map.grid.contains(*tile_map.grid.cell_at(x, y))

    rgb, _ = world.ground.render(0, 0, CHUNK)

    sandy = rgb[..., 0] > rgb[..., 1]
    grassland = on_map & (cols < 6)
    assert world.ground.biomes[0, 0] != world.ground.biomes[0, 11]
    assert (sandy & grassland & (cols == 5)).sum() > 50
    assert (~sandy & on_map & (cols == 6)).sum() > 50
    assert sandy[grassland & (cols < 4)].mean() < 0.01


def test_land_near_water_is_greener_than_land_far_from_it(sheet: SpriteSheet) -> None:
    tile_map = make_tile_map()
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])
    x, y = world.projection.to_plane(
        np.arange(CHUNK)[None, :] + 0.5, np.arange(CHUNK)[:, None] + 0.5
    )
    rows, cols = tile_map.grid.cell_on_map(x, y)
    on_map = tile_map.grid.contains(*tile_map.grid.cell_at(x, y))

    rgb, _ = world.ground.render(0, 0, CHUNK)

    green = rgb[..., 1] / np.maximum(rgb[..., 0], 1)
    by_the_sea = on_map & (cols == 1) & (rows >= 8)
    inland = on_map & (cols == 4) & (rows >= 8)
    assert np.median(green[by_the_sea]) > 1.05 * np.median(green[inland])


def test_a_chunk_showing_ground_lifted_as_far_as_ground_goes_is_drawn(
    sheet: SpriteSheet, fine_sheet: SpriteSheet
) -> None:
    grid = HexGrid(rows=16, cols=12, km_per_cell=1.0)
    relief = np.full(grid.shape, Relief.FLAT, dtype=np.uint8)
    relief[:, 6:] = Relief.MOUNTAINS
    heights = np.broadcast_to(np.where(np.arange(grid.cols) >= 6, 1500, 0), grid.shape)
    tile_map = flat_map(grid=grid, height_m=heights.astype(np.int16), relief=relief)
    constructions = Constructions(tile_map)
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid], fine=fine_sheet)
    raised = world.elevation.area(0, 0, CHUNK, CHUNK + MOST_LIFT)

    pictures = [world.render(0, 0, k) for k in (1, FINE)]

    assert raised is not None and raycast(raised.lift, CHUNK, CHUNK).max() == MOST_LIFT
    assert [picture.shape[0] for picture in pictures] == [CHUNK, FINE * CHUNK]
    assert all((picture[..., 3] == 255).any() for picture in pictures)


def test_track_drawn_again_after_its_neighbour_changes_matches_track_drawn_fresh(
    sheet: SpriteSheet,
) -> None:
    double = Track((10, 3), (0, 6), TrackWidth.DOUBLE)
    single = Track((10, 4), (0, 6))
    world, before = track_chunk(sheet, [double, single])
    widened = Track((10, 4), (0, 6), TrackWidth.DOUBLE)

    world.constructions.remove(single)
    world.constructions.build(widened)
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(10, 3))
    again = world.render(int(px // CHUNK), int(py // CHUNK))

    _, fresh = track_chunk(sheet, [double, widened])
    assert not np.array_equal(before, fresh)
    assert np.array_equal(again, fresh)


@pytest.mark.parametrize("k", [1, 2])
def test_the_points_of_a_patch_of_fields_are_those_of_a_box_round_it_cut_to_it(
    sheet: SpriteSheet, k: int
) -> None:
    ground = make_world(sheet).ground
    left, top = 30, 50
    around = ground._patch_points((0, 48 * k, 0, 90 * k), left, top, k, None)

    alone = ground._patch_points((10 * k, 34 * k, 20 * k, 60 * k), left, top, k, None)

    place = (slice(10 * k, 34 * k), slice(20 * k, 60 * k))
    for values, cut in zip(alone, around, strict=True):
        assert np.array_equal(values, cut[place])


def test_track_is_drawn_the_same_when_fewer_pieces_are_kept_than_are_drawn(
    sheet: SpriteSheet, monkeypatch: pytest.MonkeyPatch
) -> None:
    pieces = [Track((10, col), (0, 6)) for col in range(2, 7)]
    _, all_kept = track_chunk(sheet, pieces)
    monkeypatch.setattr(track_art, "PIECES_KEPT", 2)

    world, few_kept = track_chunk(sheet, pieces)

    assert 0 < len(world.track._laid_pieces) <= 2
    assert np.array_equal(few_kept, all_kept)


def depths_by_rolling(field: np.ndarray, most: int) -> np.ndarray:
    depth = np.zeros(field.shape, dtype=np.int16)
    inside = field.copy()
    for step in range(1, most + 1):
        inside = inside & np.roll(inside, 1, 0) & np.roll(inside, -1, 0)
        inside = inside & np.roll(inside, 1, 1) & np.roll(inside, -1, 1)
        depth[inside] = step
    return depth[field]


@pytest.mark.parametrize("shape", [(1, 1), (2, 7), (24, 40), (48, 80)])
def test_depths_into_a_field_are_those_of_shrinking_it_with_wrapping_edges(
    shape: tuple[int, int],
) -> None:
    rng = np.random.default_rng(sum(shape))
    rows, cols = np.mgrid[0 : shape[0], 0 : shape[1]]

    for _ in range(40):
        cy, cx = rng.uniform(-3, shape[0] + 3), rng.uniform(-3, shape[1] + 3)
        reach = rng.uniform(0.5, max(shape))
        field = (rows - cy) ** 2 + ((cols - cx) / 1.7) ** 2 < reach**2
        field &= rng.random(shape) < 0.97
        if not field.any():
            continue

        depths = _depths(field, 4)

        assert np.array_equal(depths, depths_by_rolling(field, 4))


def test_the_floor_of_a_grove_fades_into_the_ground_at_its_edge_instead_of_lying_on_it(
    sheet: SpriteSheet,
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((12, 3), BuildingKind.ORCHARD))
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    px, py = world.projection.to_pixels(*tile_map.grid.center(12, 3))
    left, top = int(px) - 32, int(py) - 32
    canvas = np.zeros((64, 64, 4))
    shown = np.ones((64, 64), dtype=bool)

    world.ground.grove_floors(canvas, left, top, 1, shown=shown)

    cover = canvas[..., 3] / GROVE_FLOOR
    assert (cover > 0.99).sum() > 50
    assert ((cover > 0.05) & (cover < 0.95)).sum() > 20


def test_water_is_lighter_by_the_shore_than_far_out(sheet: SpriteSheet) -> None:
    grid = HexGrid(rows=12, cols=16, km_per_cell=2.0)
    terrain = np.full(grid.shape, Terrain.LAND, dtype=np.uint8)
    terrain[:, :10] = Terrain.SEA
    tile_map = flat_map(grid=grid, terrain=terrain)
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])
    x, y = world.projection.to_plane(
        np.arange(CHUNK * 2)[None, :] + 0.5, np.arange(CHUNK)[:, None] + 0.5
    )
    _, cols = tile_map.grid.cell_on_map(x, y)

    rgb = np.concatenate([world.ground.render(left, 0, CHUNK)[0] for left in (0, CHUNK)], axis=1)

    brightness = rgb.sum(axis=-1)
    assert brightness[cols == 9].mean() > 1.2 * brightness[(cols >= 3) & (cols <= 5)].mean()


def test_a_raised_chunk_drawn_over_ground_leaves_its_ground_and_lifts_what_lies_on_it(
    sheet: SpriteSheet,
) -> None:
    tile_map = make_tile_map(hills_from_col=4, rise_per_col=150.0, mountains_from_col=8)
    constructions = Constructions(tile_map)
    constructions.build(Building((12, 6), BuildingKind.FARM))
    world = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])
    rises = world.rises(0, 0)

    whole = world.render(0, 0)
    over = world.render(0, 0, over_ground=True)
    drawn = over[..., 3] == 255
    difference = np.abs(over[..., :3].astype(int) - whole[..., :3])[drawn]

    assert rises
    assert (over[..., 3] == 0).mean() > 0.5
    assert drawn.any()
    assert np.percentile(difference, 99) <= 2


def test_only_the_ground_of_plots_ports_and_stations_and_the_kerbs_between_plots_lie_flat(
    sheet: SpriteSheet,
) -> None:
    names = sheet.names

    flat = {name for name, lying in zip(names, lies_flat(sheet), strict=True) if lying}

    assert flat == PLOT_GROUNDS.keys() | PORT_GROUNDS.keys() | STATION_GROUNDS.keys()


def plot_chunk(world: PixelWorld) -> tuple[int, int]:
    """The corner of the chunk the first house stands in."""
    houses = np.isin(world.scenery.sprite, world.sheet.variants("house"))
    at = int(np.flatnonzero(houses)[0])
    return int(world.scenery.x[at]) // CHUNK * CHUNK, int(world.scenery.y[at]) // CHUNK * CHUNK


def test_only_what_stands_where_a_mountain_stands_in_front_of_it_is_behind_peaks(
    sheet: SpriteSheet,
) -> None:
    plain = make_world(sheet)
    tile_map = make_tile_map(mountains_from_col=6)
    constructions = Constructions(tile_map)
    for _ in range(3):
        constructions.build(Building((10, 4), BuildingKind.HOUSE))

    below = PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])

    house = np.isin(below.scenery.sprite, sheet.variants("house"))
    assert not plain.scenery.behind_peaks.any()
    assert below.scenery.behind_peaks[house].any()


# Where lone_sprite stands its sprite, in art pixels of the first chunk.
LONE_AT = (64, 128)


def lone_sprite(
    sheet: SpriteSheet, name: str, behind_peaks: bool = True, wild: bool = False
) -> PixelWorld:
    """A world whose only sprite is `name`, on level open tundra at LONE_AT, where no bush grows."""
    cold = flat_map()
    tile_map = flat_map(temperature=np.full(cold.grid.shape, Temperature.COLD, dtype=np.uint8))
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])
    world.scenery = Scenery(
        x=np.array([LONE_AT[0]]),
        y=np.array([LONE_AT[1]]),
        sprite=np.array([sheet.index(name)]),
        lift=np.array([0]),
        depth=np.array([float(LONE_AT[1])]),
        under_track=np.array([False]),
        flat=lies_flat(sheet)[[sheet.index(name)]],
        behind_peaks=np.array([behind_peaks]),
        wild=np.array([wild]),
        before_guideways=np.array([False]),
    )
    return world


def stood(world: PixelWorld, seen: np.ndarray | None = None) -> np.ndarray:
    canvas = np.zeros((CHUNK, CHUNK, 4))
    world._stand_scenery(canvas, 0, 0, 1, seen=seen)
    return canvas


@pytest.mark.parametrize(("seen", "shown"), [(HIDDEN_BEYOND, True), (HIDDEN_BEYOND + 1, False)])
def test_what_lies_flat_behind_peaks_is_misted_where_ground_further_down_than_it_shows(
    sheet: SpriteSheet, seen: float, shown: bool
) -> None:
    world = lone_sprite(sheet, "plot_lawn_0")
    whole = stood(world)

    canvas = stood(world, np.full((CHUNK, CHUNK), seen))

    assert whole.any()
    assert np.array_equal(canvas, whole) == shown
    np.testing.assert_allclose(canvas[..., 3], whole[..., 3] * (1 if shown else MIST_SHOWS))


@pytest.mark.parametrize("name", ["house_0", "fence_picket_1", "plot_shed_0_0"])
def test_what_stands_behind_peaks_is_misted_where_ground_further_down_than_its_foot_shows(
    sheet: SpriteSheet, name: str
) -> None:
    world = lone_sprite(sheet, name)
    whole = stood(world)
    rises = 6
    foot = LONE_AT[1]
    cut = foot - rises + 1

    canvas = stood(world, np.full((CHUNK, CHUNK), HIDDEN_BEYOND + rises))

    np.testing.assert_array_equal(canvas[:cut], whole[:cut])
    np.testing.assert_allclose(canvas[cut:, ..., 3], whole[cut:, ..., 3] * MIST_SHOWS)
    assert whole[cut:].any()


def test_a_tree_or_rocks_behind_peaks_are_hidden_where_they_rise_rather_than_misted(
    sheet: SpriteSheet,
) -> None:
    world = lone_sprite(sheet, "leafy_0", wild=True)
    whole = stood(world)
    rises = 6
    cut = LONE_AT[1] - rises + 1

    canvas = stood(world, np.full((CHUNK, CHUNK), HIDDEN_BEYOND + rises))

    np.testing.assert_array_equal(canvas[:cut], whole[:cut])
    assert whole[cut:].any()
    assert not canvas[cut:].any()


def test_raised_ground_mists_nothing_not_behind_peaks(sheet: SpriteSheet) -> None:
    world = lone_sprite(sheet, "house_0", behind_peaks=False)
    whole = stood(world)

    canvas = stood(world, np.full((CHUNK, CHUNK), float(MOST_LIFT)))

    np.testing.assert_array_equal(canvas, whole)


def town_behind_a_ridge(sheet: SpriteSheet) -> PixelWorld:
    """A house in a cell behind a ridge of mountains, which rises over its plot."""
    grid = HexGrid(rows=9, cols=9, km_per_cell=2.0)
    relief = np.full(grid.shape, Relief.FLAT, dtype=np.uint8)
    heights = np.zeros(grid.shape, dtype=np.int16)
    relief[4:7, 2:7] = Relief.MOUNTAINS
    heights[4:7, 2:7] = 600
    tile_map = flat_map(grid=grid, height_m=heights, relief=relief)
    constructions = Constructions(tile_map)
    constructions.build(Building((2, 3), BuildingKind.HOUSE))
    return PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])


def covered_by(world: PixelWorld, kind: str, left: int, top: int) -> np.ndarray:
    """Which pixels of a chunk from (`left`, `top`) the standing sprites of `kind` in the
    world's scenery cover, drawn one pixel to an art pixel."""
    scenery, sheet = world.scenery, world.sheet
    covered = np.zeros((CHUNK, CHUNK), dtype=bool)
    of_kind = np.char.startswith(np.array(sheet.names)[scenery.sprite], kind)
    for at in np.flatnonzero(of_kind & ~scenery.flat):
        sprite = int(scenery.sprite[at])
        x0 = int(scenery.x[at]) - left - int(sheet.anchors[sprite, 0])
        y0 = int(scenery.y[at] - scenery.lift[at]) - top - int(sheet.anchors[sprite, 1])
        w, h = (int(v) for v in sheet.sizes[sprite])
        covered[max(y0, 0) : max(y0 + h, 0), max(x0, 0) : max(x0 + w, 0)] = True
    return covered


@pytest.mark.parametrize("kind", ["house_", "fence_"])
def test_a_ridge_in_front_of_a_town_cell_mists_its_plot_and_what_stands_on_it_where_it_rises(
    sheet: SpriteSheet, kind: str
) -> None:
    world = town_behind_a_ridge(sheet)
    unhidden = town_behind_a_ridge(sheet)
    unhidden.scenery = replace(
        unhidden.scenery, behind_peaks=np.zeros_like(unhidden.scenery.behind_peaks)
    )
    left, top = plot_chunk(world)
    raised = world.elevation.area(left, top, CHUNK, CHUNK + MOST_LIFT)
    assert raised is not None
    seen = raycast(raised.lift, CHUNK, CHUNK)
    lift = int(world.scenery.lift[world.scenery.behind_peaks].min())

    drawn = world.render(left // CHUNK, top // CHUNK)

    changed = (drawn != unhidden.render(left // CHUNK, top // CHUNK)).any(axis=-1)
    assert seen[changed].min() > lift + HIDDEN_BEYOND
    assert changed[covered_by(world, kind, left, top)].sum() > 3


def sprite_pixels(world: PixelWorld, at: int) -> list[tuple[float, float]]:
    """The middle of every art pixel the standing sprite `at` of the world's scenery covers."""
    scenery, sheet = world.scenery, world.sheet
    sprite = int(scenery.sprite[at])
    left = int(scenery.x[at]) - int(sheet.anchors[sprite, 0])
    top = int(scenery.y[at] - scenery.lift[at]) - int(sheet.anchors[sprite, 1])
    w, h = (int(v) for v in sheet.sizes[sprite])
    return [(left + x + 0.5, top + y + 0.5) for y in range(h) for x in range(w)]


def test_the_mouse_reaches_a_house_misted_behind_a_ridge(sheet: SpriteSheet) -> None:
    world = town_behind_a_ridge(sheet)
    names = np.array(world.sheet.names)[world.scenery.sprite]
    house = int(np.flatnonzero(np.char.startswith(names, "house_"))[0])

    points = [world.through_mist(px, py) for px, py in sprite_pixels(world, house)]

    reached = {tuple(int(v) for v in world.tile_map.grid.cell_at(*p)) for p in points if p}
    assert reached == {(2, 3)}


@pytest.mark.parametrize("aside", [0.0, 0.3, 0.5, 0.8])
def test_the_mouse_at_the_edge_of_what_stands_in_the_mist_between_pixels_is_fine(
    sheet: SpriteSheet, aside: float
) -> None:
    world = town_behind_a_ridge(sheet)
    scenery = world.scenery
    world.scenery = replace(scenery, x=scenery.x + aside, y=scenery.y + aside)
    names = np.array(world.sheet.names)[scenery.sprite]
    house = int(np.flatnonzero(np.char.startswith(names, "house_"))[0])
    around = {
        (px + x, py + y)
        for px, py in sprite_pixels(world, house)
        for x in (-1, 0, 1)
        for y in (-1, 0, 1)
    }

    points = [world.through_mist(px, py) for px, py in sorted(around)]

    assert any(points)


def test_nothing_shows_through_mist_where_no_ground_rises_in_front(sheet: SpriteSheet) -> None:
    world = lone_sprite(sheet, "house_0")

    points = [world.through_mist(px, py) for px, py in sprite_pixels(world, 0)]

    assert points == [None] * len(points)


@pytest.mark.parametrize("resolution", [FINEST])
def test_both_rails_of_straight_track_show_as_full_bright_lines(
    sheet: SpriteSheet, resolution: int
) -> None:
    tile_map = make_tile_map()
    world = PixelWorld(tile_map, Constructions(tile_map), sheet, *PLAIN_LOOKS[HexGrid])
    piece = Track((10, 3), (3, 9))
    px, py = world.projection.to_pixels(*tile_map.grid.center(10, 3))
    left, top = int(px) - 32, int(py) - 32

    layer = world.track.layer([piece], left, top, 64, 64, resolution)

    row = layer[layer.shape[0] // 2, :, :3].min(axis=-1)
    bright = np.flatnonzero(row > min(FLAT_SHINE) / 255 - 0.05)
    assert len(bright) == 2
    assert bright[1] - bright[0] > 1


def track_shapes_of(world: PixelWorld, cell: Cell, scale: int) -> TrackShapes:
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(*cell))
    return TrackShapes.unpacked(world.track_shapes(int(px // CHUNK), int(py // CHUNK), scale))


def test_track_shapes_come_back_as_they_were_packed() -> None:
    triangles = np.arange(3 * TRIANGLE_FLOATS, dtype=np.float32).reshape(3, TRIANGLE_FLOATS)
    lifts = np.arange(9, dtype=np.float32).reshape(3, 3)
    near = triangles[::-1] + 0.5

    shapes = TrackShapes.unpacked(TrackShapes(triangles, lifts, near, 8, 2, 1).packed())

    np.testing.assert_array_equal(shapes.triangles, triangles)
    np.testing.assert_array_equal(shapes.lifts, lifts)
    np.testing.assert_array_equal(shapes.near, near)
    assert (shapes.scale, shapes.quality, shapes.guideways) == (8, 2, 1)


def test_a_chunk_far_from_track_has_none_to_lay_out(sheet: SpriteSheet) -> None:
    world, _ = track_chunk(sheet, [Track((10, 3), (0, 6))])
    far = world.projection.to_pixels(*world.tile_map.grid.center(1, 14))
    chunk = (int(far[0] // CHUNK), int(far[1] // CHUNK))

    shapes = TrackShapes.unpacked(world.track_shapes(*chunk, 4))

    assert not world.track_near(*chunk)
    assert len(shapes.triangles) == 0


def test_a_station_shows_its_track_before_any_is_laid_on_the_map(sheet: SpriteSheet) -> None:
    station = (10, 3)
    world, _ = track_chunk(sheet, [], stations=(Station(station, (0, 6)),))

    shapes = track_shapes_of(world, station, TRACK_FINEST)

    assert world.track_near(*chunk_of(world, station))
    assert len(shapes.triangles) > 0


def test_track_shapes_cover_where_the_cpu_draws_the_track(sheet: SpriteSheet) -> None:
    world, _ = track_chunk(sheet, [Track((10, 3), (0, 6))])
    drawn = np.argwhere(
        world.track.layer(world._track_pieces(), *offset_of(world), CHUNK, CHUNK)[..., 3] > 0
    )

    shapes = track_shapes_of(world, (10, 3), 1)

    corners = shapes.triangles[:, :2] / shapes.quality
    assert world.track_near(*chunk_of(world, (10, 3)))
    assert abs(corners[:, 0].min() - drawn[:, 1].min()) <= 1.5
    assert abs(corners[:, 0].max() - drawn[:, 1].max() - 1) <= 1.5
    assert abs(corners[:, 1].min() - drawn[:, 0].min()) <= 1.5
    assert abs(corners[:, 1].max() - drawn[:, 0].max() - 1) <= 1.5


def chunk_of(world: PixelWorld, cell: Cell) -> tuple[int, int]:
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(*cell))
    return int(px // CHUNK), int(py // CHUNK)


def offset_of(world: PixelWorld, cell: Cell = (10, 3)) -> tuple[int, int]:
    chunk = chunk_of(world, cell)
    return chunk[0] * CHUNK, chunk[1] * CHUNK


def test_the_graphics_card_gets_the_rails_of_a_track_as_one_strip_over_both_of_them(
    sheet: SpriteSheet,
) -> None:
    world, _ = track_chunk(sheet, [Track((10, 3), (0, 6))])

    shapes = track_shapes_of(world, (10, 3), TRACK_FINEST)

    across = shapes.triangles[shapes.triangles[:, -1] == RAILS, 3]
    assert across.min() == pytest.approx(-RAILS_REACH)
    assert across.max() == pytest.approx(RAILS_REACH)
    assert RAILS_REACH > (SHAPE.gauge + SHAPE.rail_foot) / 2


def test_track_shown_closer_than_its_finest_is_drawn_as_finely_and_averaged_to_its_finest(
    sheet: SpriteSheet,
) -> None:
    world, _ = track_chunk(sheet, [Track((10, 3), (0, 6))])

    shapes = track_shapes_of(world, (10, 3), 24)

    assert shapes.scale == TRACK_FINEST
    assert shapes.scale * shapes.quality == 24 * FINER_TRACK


def test_a_strip_is_filled_as_the_quads_between_its_two_sides() -> None:
    strip = _raised_strip([(0.0, 0.0), (0.0, 10.0), (0.0, 20.0)], [0.0, 0.0, 0.0], 2.0)

    corners = _triangles(strip)

    assert len(corners) == 12
    assert {x for x, _ in corners} == {-2.0, 2.0}


def test_a_works_beside_track_running_up_and_down_its_cell_is_drawn_standing_along_it(
    sheet: SpriteSheet,
) -> None:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((10, 4), BuildingKind.HOSPITAL))
    constructions.build(Track((10, 4), (3, 9)))
    projection = PixelProjection.of(tile_map.grid, *GAME_LOOK)

    scenery = Scenery.of(tile_map, constructions, projection, sheet)

    drawn = scenery.sprite.tolist()
    assert sheet.index("hospital_standing") in drawn
    assert sheet.index("hospital") not in drawn
