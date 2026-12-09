import numpy as np
import pytest
from screens import COLS, ROWS, mountain_map, world_over_mountains

from builders import flat_map, layer
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.game import Game
from railroads.sim.tilemap import Relief, TileMap
from railroads.ui.iso_camera import IsoCamera
from railroads.ui.map_view import LOOKS, MapView, OnGround
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.relief import (
    MOST_LIFT,
    SNOW_LIT,
    Elevation,
    Raised,
    raise_picture,
    raycast,
)
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.world import PixelWorld


def elevation_of(tile_map: TileMap) -> Elevation:
    grid = tile_map.grid
    angle, units = LOOKS[grid.kind].angle_deg, LOOKS[grid.kind].cell_units
    return Elevation(tile_map, PixelProjection.of(grid, angle, units))


def test_mountains_rise_hills_roll_and_plains_stay_flat() -> None:
    tile_map = mountain_map()
    elevation = elevation_of(tile_map)
    grid = tile_map.grid

    mountain, hill, plain = (grid.center(10, c) for c in (25, 11, 4))
    lifts = [float(elevation.lift(*point)) for point in (mountain, hill, plain)]

    assert lifts[0] > 8
    assert 0 <= lifts[1] < lifts[0]
    assert lifts[2] == 0


def test_each_pixel_shows_the_nearest_ground_raised_up_to_it() -> None:
    lift = np.zeros((10, 1), dtype=np.float32)
    lift[6] = 4

    offset = raycast(lift, 6, 1)

    assert offset[:, 0].tolist() == [0, 0, 4, 3, 2, 1]


def test_a_raised_picture_takes_each_pixel_from_the_ground_below_it() -> None:
    picture = np.arange(8, dtype=np.float64).reshape(8, 1, 1).repeat(2, axis=1)
    offset = np.array([[2], [0]])

    raised = raise_picture(picture, offset, 2)

    assert raised[:, 0, 0].tolist() == [4, 5, 2, 3]


def test_the_point_under_the_mouse_on_a_mountain_lies_further_down_the_map() -> None:
    tile_map = mountain_map()
    elevation = elevation_of(tile_map)
    x, y = tile_map.grid.center(10, 25)
    px, py = elevation.projection.to_pixels(x, y)
    lift = float(elevation.lift(x, y))

    seen = elevation.ground_at(float(px), float(py) - lift)

    assert seen[1] > y - 0.3
    assert abs(seen[0] - x) < 1e-6


def test_snow_lies_high_on_mountains_and_not_on_hills() -> None:
    elevation = elevation_of(mountain_map())
    ones = np.ones((1, 2), dtype=np.float32)
    raised = Raised(
        lift=ones * 20,
        rise=np.array([[1800, 120]], dtype=np.float32),
        mountains=np.array([[1, 0]], dtype=np.float32),
        hills=np.array([[0, 1]], dtype=np.float32),
        shade=ones * 0.8,
        steep=ones * 0.05,
        terraced=ones * 0.0,
    )
    rgb = np.full((1, 2, 3), 100, dtype=np.float32)

    elevation.colour(rgb, raised, ones * 1.0, ones * 1.0, np.array([[True, False]]))

    assert np.abs(rgb[0, 0] - SNOW_LIT).max() < 40
    assert rgb[0, 1, 1] < 160


def ring_around(tile_map: TileMap, cell: tuple[int, int]) -> tuple[np.ndarray, np.ndarray]:
    """The middle of a cell and six points round it, a third of the way to its edges."""
    x, y = tile_map.grid.center(*cell)
    turns = np.linspace(0, 2 * np.pi, 7)[:-1]
    return (
        np.concatenate([[x], x + 0.3 * np.cos(turns)]),
        np.concatenate([[y], y + 0.3 * np.sin(turns)]),
    )


def test_a_building_in_the_mountains_stands_on_a_level_terrace_as_high_as_its_ground() -> None:
    tile_map = mountain_map()
    elevation = elevation_of(tile_map)
    x, y = ring_around(tile_map, (10, 25))
    natural = elevation.lift(x, y)
    cells = np.zeros(tile_map.grid.shape, dtype=bool)
    cells[10, 25] = True

    changed = elevation.terrace(cells)

    levelled = elevation.lift(x, y)
    assert changed
    assert np.ptp(natural) > 1
    assert np.ptp(levelled) < 0.5
    assert natural.min() < levelled.mean() < natural.max()


def test_a_building_off_the_mountains_gets_no_terrace() -> None:
    tile_map = mountain_map()
    elevation = elevation_of(tile_map)
    cells = np.zeros(tile_map.grid.shape, dtype=bool)
    cells[10, 4] = True

    changed = elevation.terrace(cells)

    assert not changed
    assert (elevation.terraces < 0).all()


def test_buildings_on_mountains_stand_on_the_raised_ground() -> None:
    tile_map = mountain_map()
    constructions = Constructions(tile_map)
    constructions.build(Building((10, 25), BuildingKind.MINE))
    constructions.build(Building((10, 4), BuildingKind.HOUSE))
    sheet = SpriteSheet.load()

    look = LOOKS[tile_map.grid.kind]

    world = PixelWorld(tile_map, constructions, sheet, look.angle_deg, look.cell_units)

    mine = world.scenery.sprite == sheet.index("mine")
    houses = np.isin(world.scenery.sprite, sheet.variants("house"))
    assert world.scenery.lift[mine].min() > 8
    assert (world.scenery.lift[houses] == 0).all()


def test_marks_on_the_map_follow_the_raised_ground() -> None:
    tile_map = mountain_map()
    elevation = elevation_of(tile_map)
    camera = IsoCamera(15.0, 8.0, 0.0, 1.0, zoom_level=5)
    x, y = tile_map.grid.center(10, 25)

    flat = camera.to_screen(x, y, (0.0, 0.0))
    raised = OnGround(camera, elevation).to_screen(x, y, (0.0, 0.0))

    assert raised[0] == flat[0]
    assert flat[1] - raised[1] == float(elevation.lift(x, y)) * camera.pixel_scale
    assert 0 < flat[1] - raised[1] <= MOST_LIFT * camera.pixel_scale


def test_fine_relief_draws_raised_ground_finely_and_flat_ground_as_before() -> None:
    world, mountains, plains = world_over_mountains()

    fast, fine = world.render(*mountains, 2), world.render(*mountains, 2, fine_relief=True)

    assert fine.shape == fast.shape
    assert (fine != fast).any(axis=-1).mean() > 0.05
    assert world.rises(*mountains)
    assert not world.rises(*plains)
    assert np.array_equal(world.render(*plains, 2, True), world.render(*plains, 2))


def test_a_lone_mountain_cell_rises_to_a_peak_of_its_own() -> None:
    relief = layer(ROWS, COLS, Relief.FLAT)
    relief[10, 15] = Relief.MOUNTAINS
    heights = np.where(relief == Relief.MOUNTAINS, 1300, 150).astype(np.int16)
    elevation = elevation_of(flat_map(ROWS, COLS, relief=relief, height_m=heights))
    x, y = flat_map(ROWS, COLS).grid.center(10, 15)

    assert float(elevation.lift(x, y)) > 20
    assert float(elevation.lift(x + 1.0, y)) < 5


def test_a_remembered_lift_is_the_same_as_working_it_out() -> None:
    elevation = elevation_of(mountain_map())
    points = [(16 + x * 0.7, 4 + y * 0.9) for x in range(12) for y in range(12)]

    first = [elevation.lift_at(x, y) for x, y in points]
    again = [elevation.lift_at(x, y) for x, y in points]

    assert first == again == [float(elevation.lift(x, y)) for x, y in points]
    assert any(lift > 0 for lift in first)


def test_the_ground_under_a_resting_mouse_is_looked_up_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    view = MapView(Game(Constructions(mountain_map())))
    view.camera.zoom_level = 4
    view.look_at((10, 25))
    looked: list[tuple[float, float]] = []
    plain = Elevation.ground_at

    def counted(elevation: Elevation, px: float, py: float) -> tuple[float, float]:
        looked.append((px, py))
        return plain(elevation, px, py)

    monkeypatch.setattr(Elevation, "ground_at", counted)

    first = view.ground_under(600.0, 380.0, (640.0, 400.0))
    again = view.ground_under(600.0, 380.0, (640.0, 400.0))
    moved = view.ground_under(610.0, 380.0, (640.0, 400.0))

    assert again == first
    assert moved != first
    assert len(looked) == 2
