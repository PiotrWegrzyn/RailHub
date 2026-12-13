import numpy as np
import pytest

from railroads.sim.grids import FloatArray, HexGrid
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.street_life import PASSERS
from railroads.ui.pixel.crossings import CLOSED_AT
from railroads.ui.pixel.kerbside import (
    DRIVING,
    LANE,
    ROOMS,
    STOPS_SHORT,
    WAITING,
    WALKING,
    Stands,
    along_roads,
)
from railroads.ui.pixel.road_surfaces import AGES_FROM, ASPHALT, DIRT, SETTS, STREET, Streets
from railroads.ui.pixel.sheet import SpriteSheet

AGES = range(len(AGES_FROM))
HORSE_DRAWN = {"carriages", "carts"}
MOTORS = {"early_motors", "motor_cars", "lorries", "buses"}


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    return SpriteSheet.load()


def honeycomb(surface: int, rows: int = 14, cols: int = 14) -> FloatArray:
    """The edges of many cells as roads of one surface, each once."""
    grid = HexGrid(rows=rows, cols=cols, km_per_cell=2.0)
    edges = {}
    for row, col in np.ndindex(rows, cols):
        corners = grid.corners(row, col)
        for start, end in zip(corners, corners[1:] + corners[:1], strict=True):
            both = sorted((tuple(np.round(start, 3)), tuple(np.round(end, 3))))
            edges.setdefault(tuple(both), (*start, *end, surface))
    return np.array(list(edges.values()))


def looks_along(stands: Stands, sheet: SpriteSheet) -> list[str]:
    """The kind and look of everything there but the lamps."""
    names = [sheet.names[sprite] for sprite in stands.sprite]
    others = [name for name in names if not name.startswith("street_light_")]
    return [
        name.removeprefix("street_").rsplit("_", 2)[0] for name in others if name != "street_lamp"
    ]


def modules_along(roads: FloatArray, age: int, sheet: SpriteSheet) -> set[str]:
    """Where what goes along the roads in an age is built."""
    stands = along_roads(roads, Streets(False, age), sheet)
    kinds = {look.rsplit("_", 1)[0] for look in looks_along(stands, sheet)}
    return {PASSERS[kind].build.partition(".")[0] for kind in kinds}


@pytest.mark.parametrize("surface", [DIRT, SETTS, STREET])
def test_horses_draw_everything_in_1850_and_nothing_today(sheet: SpriteSheet, surface: int) -> None:
    roads = honeycomb(surface)

    first, last = (modules_along(roads, age, sheet) for age in (AGES[0], AGES[-1]))

    assert first & HORSE_DRAWN and not first & MOTORS
    assert last & MOTORS and not last & HORSE_DRAWN


def test_everything_drawn_for_the_streets_comes_along_some_road() -> None:
    coming = {one.kind for table in (DRIVING, WAITING, WALKING) for one in table}

    assert coming == PASSERS.keys()


@pytest.mark.parametrize("age", AGES)
def test_the_rooms_along_the_kerbs_are_long_enough_for_what_waits_there(age: int) -> None:
    waiting = [PASSERS[one.kind] for one in WAITING if one.ages[0] <= age <= one.ages[1]]

    longest = max(2 * one.ahead for one in waiting)

    assert longest <= ROOMS[age]


@pytest.mark.parametrize(("surface", "age"), [(DIRT, 0), (SETTS, 1), (STREET, 2), (ASPHALT, 6)])
def test_nothing_comes_twice_along_one_road(sheet: SpriteSheet, surface: int, age: int) -> None:
    roads = honeycomb(surface)

    along = [
        looks_along(along_roads(roads[n : n + 1], Streets(True, age), sheet), sheet)
        for n in range(len(roads))
    ]

    assert all(len(looks) == len(set(looks)) for looks in along)
    assert max(map(len, along)) > 2


@pytest.mark.parametrize(("surface", "age"), [(SETTS, 2), (STREET, 3), (ASPHALT, 4), (ASPHALT, 6)])
def test_nothing_comes_twice_along_a_road_closed_for_a_train(
    sheet: SpriteSheet, surface: int, age: int
) -> None:
    roads, closed = honeycomb(surface), np.array([CLOSED_AT])

    along = [
        looks_along(along_roads(roads[n : n + 1], Streets(age >= 4, age), sheet, closed), sheet)
        for n in range(len(roads))
    ]

    assert all(len(looks) == len(set(looks)) for looks in along)
    assert max(map(len, along)) > 4


def from_the_middle(
    roads: FloatArray, stands: Stands, road: int
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """How far along a road from its middle, and how far to the right of it, everything there
    stands, and how far each reaches either way, in metres."""
    x0, y0, x1, y1 = roads[road, :4]
    ux, uy = np.array([x1 - x0, y1 - y0]) / np.hypot(x1 - x0, y1 - y0)
    dx, dy = stands.x - (x0 + x1) / 2, stands.y - (y0 + y1) / 2
    along, aside = (dx * ux + dy * uy) * CELL_METRES, (dy * ux - dx * uy) * CELL_METRES
    return along, aside, stands.long * CELL_METRES


@pytest.mark.parametrize(("surface", "age"), [(SETTS, 2), (STREET, 3), (ASPHALT, 4), (ASPHALT, 6)])
def test_vehicles_queue_before_a_road_closed_for_a_train_and_none_stands_where_it_is(
    sheet: SpriteSheet, surface: int, age: int
) -> None:
    roads, closed = honeycomb(surface), np.array([CLOSED_AT])
    nearest, gaps, stopped = [], [], 0

    for n in range(len(roads)):
        stands = along_roads(roads[n : n + 1], Streets(age >= 4, age), sheet, closed)
        along, aside, long = from_the_middle(roads, stands, n)
        nearest.append((np.abs(along) - long)[long > 0].min(initial=np.inf))
        for side in (-1, 1):
            coming = (along * side > 0) & np.isclose(aside * side, -LANE[surface])
            order = np.argsort(np.abs(along[coming]))
            spots, reach = np.abs(along[coming])[order], long[coming][order]
            gaps += list(np.diff(spots) - reach[1:] - reach[:-1])
            stopped += bool(np.isclose(spots - reach, CLOSED_AT + STOPS_SHORT).any())

    assert min(nearest) > CLOSED_AT
    assert len(gaps) > 20 and min(gaps) > 0
    assert stopped > len(roads)


def test_roads_left_open_keep_all_they_have_when_another_is_closed(sheet: SpriteSheet) -> None:
    roads = honeycomb(STREET)
    closed = np.zeros(len(roads))
    closed[0] = CLOSED_AT
    here = (roads[0, :2] + roads[0, 2:4]) / 2

    before, after = (
        {
            spot
            for spot in zip(one.x.tolist(), one.y.tolist(), one.sprite.tolist(), strict=True)
            if np.hypot(*(here - spot[:2])) > 0.6
        }
        for one in (
            along_roads(roads, Streets(False, 3), sheet),
            along_roads(roads, Streets(False, 3), sheet, closed),
        )
    )

    assert before
    assert before == after


@pytest.mark.parametrize(("surface", "age"), [(STREET, 0), (STREET, 2), (ASPHALT, 4), (ASPHALT, 6)])
def test_what_waits_at_the_kerbs_stands_clear_of_what_drives_past_and_waits_beside_it(
    sheet: SpriteSheet, surface: int, age: int
) -> None:
    gaps = []

    for road in honeycomb(surface):
        stands = along_roads(road[None], Streets(True, age), sheet)
        (x0, y0, x1, y1), vehicles = road[:4], stands.long > 0
        ux, uy = np.array([x1 - x0, y1 - y0]) / np.hypot(x1 - x0, y1 - y0)
        dx, dy = stands.x[vehicles] - x0, stands.y[vehicles] - y0
        along, side = dx * ux + dy * uy, np.sign(dy * ux - dx * uy)
        for way in (-1, 1):
            order = np.argsort(along[side == way])
            spots, long = along[side == way][order], stands.long[vehicles][side == way][order]
            gaps += list(np.diff(spots) - long[1:] - long[:-1])

    assert len(gaps) > 20
    assert min(gaps) * CELL_METRES > -0.01


def test_a_road_keeps_what_goes_along_it_while_the_town_round_it_grows(
    sheet: SpriteSheet,
) -> None:
    roads = honeycomb(STREET)
    few, many = (along_roads(part, Streets(False, 1), sheet) for part in (roads[:60], roads))

    before, after = (
        set(zip(np.round(one.x, 6), np.round(one.y, 6), one.sprite, strict=True))
        for one in (few, many)
    )

    assert before
    assert before <= after


@pytest.mark.parametrize("age", AGES)
def test_a_lamp_stands_along_every_street_and_none_along_a_dirt_track(
    sheet: SpriteSheet, age: int
) -> None:
    lamps = {}

    for surface in (STREET, DIRT):
        stands = along_roads(honeycomb(surface), Streets(False, age), sheet)
        lamps[surface] = len(stands.sprite) - len(looks_along(stands, sheet))

    assert lamps == {STREET: len(honeycomb(STREET)), DIRT: 0}
