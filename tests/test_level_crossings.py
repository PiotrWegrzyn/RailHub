from collections.abc import Callable

import numpy as np
import pytest
from screens import PLAIN_LOOKS

from builders import flat_map
from railroads.sim.constructions import (
    Annex,
    Building,
    BuildingKind,
    Constructions,
    Facility,
    Station,
    Track,
    TrackWidth,
)
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.ui.pixel.art.level_crossings import HUTS, SIDES
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Scene
from railroads.ui.pixel.crossings import CLOSED_AT, CROSSED_FROM, LOOKS, Closure, Crossing
from railroads.ui.pixel.road_paint import KIND
from railroads.ui.pixel.road_surfaces import AGES_FROM, DIRT, Streets
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.world import PixelWorld

AT = (6, 6)
ACROSS, FALLING, UPRIGHT, RISING = (0, 6), (2, 8), (3, 9), (4, 10)
CLOSING = min(LOOKS)
AGES = range(len(AGES_FROM))


def line(
    constructions: Constructions, ends: tuple[int, int], width: TrackWidth = TrackWidth.SINGLE
) -> None:
    """Straight track through AT, a cell on past it each way and ending there."""
    constructions.build(Track(AT, ends, width))
    for point in ends:
        beyond, entry = constructions.tile_map.grid.track_exit(AT, point)
        constructions.build(Track(beyond, tuple(sorted((entry, (entry + 6) % 12))), width))


def fill(constructions: Constructions, cells: list[Cell], kind: BuildingKind, each: int) -> None:
    for cell in cells:
        for _ in range(each):
            building = Building(cell, kind)
            if constructions.why_not(building) is None:
                constructions.build(building)


def world_of(constructions: Constructions, age: int = CLOSING) -> PixelWorld:
    return PixelWorld(
        constructions.tile_map,
        constructions,
        SpriteSheet.load(),
        *PLAIN_LOOKS[HexGrid],
        streets=Streets(age >= 4, age),
    )


def town(
    ends: tuple[int, int] = ACROSS,
    width: TrackWidth = TrackWidth.SINGLE,
    kind: BuildingKind = BuildingKind.TENEMENT,
    each: int = 3,
) -> Constructions:
    """A town on AT and the cells round it, with track through its middle."""
    constructions = Constructions(flat_map(14, 14))
    line(constructions, ends, width)
    fill(constructions, [AT, *constructions.tile_map.grid.neighbours(*AT)], kind, each)
    return constructions


def edge_between(constructions: Constructions, one: Cell, other: Cell) -> tuple[float, float]:
    grid = constructions.tile_map.grid
    (ax, ay), (bx, by) = grid.center(*one), grid.center(*other)
    return (float(ax) + float(bx)) / 2, (float(ay) + float(by)) / 2


def found_at(world: PixelWorld, at: tuple[float, float]) -> list[Crossing]:
    return [one for one in world.crossings.all if np.allclose((one.x, one.y), at)]


def off_track(crossing: Crossing, closure: Closure) -> float:
    """How far across the track from its middle something stands, in metres."""
    dx, dy = closure.x - crossing.x, closure.y - crossing.y
    return (dy * crossing.ux - dx * crossing.uy) * CELL_METRES


@pytest.mark.parametrize("width", [TrackWidth.SINGLE, TrackWidth.DOUBLE, TrackWidth.QUADRUPLE])
@pytest.mark.parametrize("ends", [ACROSS, FALLING, RISING])
def test_a_street_is_closed_on_both_sides_of_the_track_crossing_it(
    ends: tuple[int, int], width: TrackWidth
) -> None:
    constructions = town(ends, width)
    world = world_of(constructions)
    beyond = [constructions.tile_map.grid.track_exit(AT, point)[0] for point in ends]

    closures = [one for one in world.crossings.closures() if not one.hut]

    for cell in beyond:
        [crossing] = found_at(world, edge_between(constructions, AT, cell))
        offs = [
            off_track(crossing, one)
            for one in closures
            if np.hypot(one.x - crossing.x, one.y - crossing.y) < 0.4
        ]
        outer = crossing.spread * CELL_METRES
        assert crossing.surface != DIRT
        assert sorted(offs) == pytest.approx([-outer - CLOSED_AT, outer + CLOSED_AT])


@pytest.mark.parametrize("ends", [ACROSS, FALLING, RISING])
def test_what_lies_between_the_rails_meets_in_the_middle_of_the_road(
    ends: tuple[int, int],
) -> None:
    world = world_of(town(ends))
    grid = world.tile_map.grid

    for point in ends:
        here, there = world.track.paved[AT, point], world.track.paved[grid.track_exit(AT, point)]

        assert here == there
        assert here.back[0] == 0.0 < here.back[1]


@pytest.mark.parametrize("age", [age for age in AGES if age < CLOSING])
def test_the_streets_of_the_first_ages_stay_open(age: int) -> None:
    world = world_of(town(), age)

    assert world.crossings.all == ()
    assert world.track.paved == {}


@pytest.mark.parametrize("kind", [BuildingKind.TENEMENT, BuildingKind.HOUSE])
@pytest.mark.parametrize("age", AGES)
def test_what_stands_at_a_crossing_is_drawn_in_every_age(age: int, kind: BuildingKind) -> None:
    world = world_of(town(kind=kind, each=3 if kind is BuildingKind.TENEMENT else 1), age)

    named = {one.sprite for one in world.crossings.closures()}

    assert named <= set(world.sheet.names)
    assert bool(named) == (age >= (CLOSING if kind is BuildingKind.TENEMENT else CROSSED_FROM))


def test_a_dirt_track_gets_crosses_and_stays_open() -> None:
    world = world_of(town(kind=BuildingKind.HOUSE, each=1), CROSSED_FROM)
    roads = world.ground.road_table

    closures = world.crossings.closures()

    assert set(roads[:, KIND].tolist()) == {DIRT}
    assert closures and all("cross_" in one.sprite for one in closures)
    assert world.crossings.closed(len(roads)) is None


def test_track_along_a_street_lies_in_it_with_nothing_to_close() -> None:
    constructions = Constructions(flat_map(14, 14))
    grid = constructions.tile_map.grid
    line(constructions, UPRIGHT)
    (beyond, _), step = grid.track_exit(AT, UPRIGHT[0]), grid.track_steps()[UPRIGHT[0]] / 2
    beside = sorted(set(grid.neighbours(*AT)) & set(grid.neighbours(*beyond)))
    fill(constructions, beside, BuildingKind.TENEMENT, 6)
    world = world_of(constructions)
    x, y = grid.center(*AT)

    [crossing] = found_at(world, (float(x + step[0]), float(y + step[1])))

    assert crossing.along
    assert (AT, UPRIGHT[0]) in world.track.paved
    assert not [
        one
        for one in world.crossings.closures()
        if np.hypot(one.x - crossing.x, one.y - crossing.y) < 0.2
    ]


def ending_at_the_street() -> Constructions:
    constructions = Constructions(flat_map(14, 14))
    constructions.build(Track(AT, ACROSS))
    return constructions


def climbing_to_a_flyover() -> Constructions:
    constructions = Constructions(flat_map(14, 14))
    over = (AT[0], AT[1] + 1)
    constructions.build(Track(AT, ACROSS))
    constructions.build(Track(over, FALLING))
    constructions.build(Track(over, ACROSS, bed=TrackBed.BRIDGE, bridge=Bridge.STEEL))
    constructions.build(Track((AT[0], AT[1] + 2), ACROSS))
    return constructions


def running_into_an_engine_shed() -> Constructions:
    constructions = Constructions(flat_map(14, 14))
    shed, station = (AT[0], AT[1] + 1), (AT[0], AT[1] + 2)
    constructions.build(Station(station, ACROSS))
    constructions.build(Annex(shed, Facility.ENGINE_SHED, station, ACROSS))
    constructions.build(Track(AT, ACROSS))
    return constructions


@pytest.mark.parametrize(
    "laid", [ending_at_the_street, climbing_to_a_flyover, running_into_an_engine_shed]
)
def test_a_street_stays_open_where_track_does_not_cross_it_on_the_level(
    laid: Callable[[], Constructions],
) -> None:
    constructions = laid()
    before = (AT[0], AT[1] - 1)
    constructions.build(Track(before, ACROSS))
    fill(constructions, [AT], BuildingKind.HOUSE, 1)
    world = world_of(constructions)

    closed, open_ = (
        found_at(world, edge_between(constructions, AT, (AT[0], AT[1] + by))) for by in (-1, 1)
    )

    assert closed and not open_


def test_track_laid_later_closes_the_street_it_crosses() -> None:
    constructions = Constructions(flat_map(14, 14))
    beyond = (AT[0], AT[1] + 1)
    fill(constructions, [AT, beyond], BuildingKind.HOUSE, 1)
    constructions.build(Track(AT, ACROSS))
    world = world_of(constructions)
    before = world.crossings.all

    constructions.build(Track(beyond, ACROSS))
    world.buildings_changed([beyond])

    assert before == ()
    assert found_at(world, edge_between(constructions, AT, beyond))
    assert (AT, 0) in world.track.paved


@pytest.mark.parametrize("look", SIDES)
def test_what_closes_a_road_stands_on_the_ground_and_clear_of_the_track(look: str) -> None:
    scene = Scene()

    SIDES[look](scene)

    away, _, up = np.array(scene.corners).T
    assert abs(up.min()) < 0.05
    assert CLOSED_AT + away.min() > 2.2


@pytest.mark.parametrize("look", HUTS)
def test_every_hut_stands_on_the_ground(look: str) -> None:
    scene = Scene()

    HUTS[look](scene)

    assert abs(np.array(scene.corners)[:, 2].min()) < 0.05
