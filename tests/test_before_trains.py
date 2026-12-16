from collections.abc import Iterator

import pytest
from screens import PLAIN_LOOKS
from test_station_art import ENDS, look_at_level

from builders import flat_map
from railroads.sim.constructions import (
    Building,
    BuildingKind,
    Constructions,
    Station,
    Track,
    TrackWidth,
)
from railroads.sim.grids import Cell, HexGrid
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel import before_trains
from railroads.ui.pixel.before_trains import HIGH, BeforeTrains, Place
from railroads.ui.pixel.road_surfaces import NO_STREETS, Streets
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.world import PixelWorld

ROW = 6


class DrawList:
    def __init__(self) -> None:
        self.images: list[tuple] = []

    def push_clip_rect(self, *_: object) -> None:
        pass

    def pop_clip_rect(self) -> None:
        pass

    def add_image(self, *image: object) -> None:
        self.images.append(image)


class Texture:
    def texture_id(self) -> int:
        return 1


@pytest.fixture(autouse=True)
def textures(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(
        before_trains.hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: Texture()
    )
    yield


def world_of(
    constructions: Constructions,
    levels: dict[Cell, int] | None = None,
    streets: Streets = NO_STREETS,
) -> PixelWorld:
    return PixelWorld(
        constructions.tile_map,
        constructions,
        SpriteSheet.load(),
        *PLAIN_LOOKS[HexGrid],
        station_levels=levels,
        streets=streets,
    )


def drawn_over_part(
    world: PixelWorld, cell: Cell, off: tuple[float, float] = (0.0, 0.0), rise: float = 0.0
) -> int:
    """How many things are drawn again over a part of a train `off` the middle of a cell on the
    picture, its track `rise` art pixels over the ground."""
    x, y = (float(v) for v in world.projection.to_pixels(*world.tile_map.grid.center(*cell)))
    place = Place(cell, x + off[0], y + off[1], rise)
    box = (place.x - 4, place.y - rise - 3, place.x + 4, place.y - rise + 1)
    draw_list = DrawList()
    BeforeTrains(world).draw_over(draw_list, box, place, (0, 0), 1.0, 1)  # type: ignore[arg-type]
    return len(draw_list.images)


def line(row: int, end: int = 12) -> Constructions:
    constructions = Constructions(flat_map(14, 14))
    for col in range(1, end):
        constructions.build(Track((row, col), ENDS["across"]))
    return constructions


def test_a_tower_hides_a_train_on_the_track_behind_it_and_not_one_before_it() -> None:
    constructions = line(ROW)
    for col in range(1, 12):
        constructions.build(Track((ROW + 2, col), ENDS["across"]))
    tower = (ROW + 1, 4)
    constructions.build(Building(tower, BuildingKind.SKYSCRAPER))
    world = world_of(constructions)
    sprites = world.sheet.variants("skyscraper")
    at = next(i for i, sprite in enumerate(world.scenery.sprite.tolist()) if sprite in sprites)
    middle = float(world.projection.to_pixels(*world.tile_map.grid.center(ROW, 4))[0])
    aside = float(world.scenery.x[at]) - middle

    behind = drawn_over_part(world, (ROW, 4), (aside, 0.0))
    before = drawn_over_part(world, (ROW + 2, 4), (aside, 0.0))
    beside = drawn_over_part(world, (ROW, 8))

    assert not world.scenery.under_track[at]
    assert (behind, before, beside) == (1, 0, 0)


@pytest.mark.parametrize("way", list(ENDS))
def test_a_station_hides_no_train_at_its_own_platform(way: str) -> None:
    constructions = Constructions(flat_map(14, 14))
    halt = (ROW, 5)
    constructions.build(Station(halt, ENDS[way]))
    for point in ENDS[way]:
        beyond, entry = constructions.tile_map.grid.track_exit(halt, point)
        constructions.build(Track(beyond, tuple(sorted((entry, (entry + 6) % 12)))))
    world = world_of(constructions, {halt: 5})
    (ax, ay), (bx, by) = (
        world.projection.matrix @ constructions.tile_map.grid.track_steps()[point] / 2
        for point in ENDS[way]
    )

    over = [
        drawn_over_part(world, halt, (ax + (bx - ax) * share, ay + (by - ay) * share))
        for share in (0.1, 0.3, 0.5, 0.7, 0.9)
    ]

    assert over == [0] * 5


def test_a_grand_station_hides_a_train_on_the_track_behind_it() -> None:
    constructions = line(ROW)
    halt = (ROW + 1, 5)
    constructions.build(Station(halt, ENDS["across"]))
    world = world_of(constructions, {halt: 5})

    over = [drawn_over_part(world, (ROW, halt[1]), (aside, 0.0)) for aside in range(-24, 25, 4)]

    assert max(over) == 1


def test_a_footbridge_is_drawn_again_only_over_what_passes_under_it() -> None:
    cell = look_at_level(2, "spired")
    constructions = Constructions(flat_map(grid=HexGrid(rows=44, cols=44, km_per_cell=2.0)))
    constructions.build(Station(cell, ENDS["across"]))
    world = world_of(constructions, {cell: 2})

    under = drawn_over_part(world, cell, (-5.0, 0.0))
    away = drawn_over_part(world, cell, (16.0, 0.0))
    over = drawn_over_part(world, cell, (-5.0, 0.0), HIGH)

    assert (under, away, over) == (1, 0, 0)


def test_works_taking_their_whole_cell_hide_a_train_behind_them() -> None:
    constructions = Constructions(flat_map(14, 14))
    for col in range(1, 12):
        constructions.build(Track((ROW, col), ENDS["across"], TrackWidth.DOUBLE))
    constructions.build(Building((ROW + 1, 4), BuildingKind.MEGA_CLOCK_MAKER))
    world = world_of(constructions)

    over = [drawn_over_part(world, (ROW, 4), (aside, 0.0)) for aside in range(-24, 25, 4)]

    assert max(over) == 1


def test_what_closes_a_road_this_side_of_the_track_stands_before_a_train_and_the_far_side_behind() -> (
    None
):
    constructions = line(ROW)
    for col in (5, 6):
        for _ in range(3):
            constructions.build(Building((ROW, col), BuildingKind.TENEMENT))
    world = world_of(constructions, streets=Streets(False, 3))
    edge = (PIXEL_CELL_WIDTH / 2, 0.0)

    crossed = drawn_over_part(world, (ROW, 5), edge)
    beyond = drawn_over_part(world, (ROW, 7), edge)

    assert len([one for one in world.crossings.closures() if not one.hut]) == 6
    assert (crossed, beyond) == (1, 0)
