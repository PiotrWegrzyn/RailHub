from dataclasses import replace

import numpy as np

from builders import QUIET, flat_map
from railroads.sim.constructions import HALVES, Building, BuildingKind, Constructions, Track
from railroads.sim.growth import Growth
from railroads.sim.routes import in_the_way, lay_route, plan_route
from railroads.ui.building_spots import laid_out

CELL = (6, 6)
LYING = set(HALVES["lying"])
STANDING = set(HALVES["standing"])


def built(*items: BuildingKind | tuple[int, int], river: tuple[int, ...] = ()) -> Constructions:
    """What stands in CELL, with a minor river running through it by the edges `river` names."""
    tile_map = flat_map()
    stream = np.zeros(tile_map.grid.shape, dtype=np.uint8)
    stream[CELL] = sum(1 << side for side in river)
    constructions = Constructions(replace(tile_map, stream=stream))
    for item in items:
        one = Track(CELL, item) if isinstance(item, tuple) else Building(CELL, item)
        constructions.build(one)
    return constructions


def test_a_building_taking_half_a_cell_cannot_go_up_where_track_runs_into_every_half() -> None:
    constructions = built((0, 6))

    problem = constructions.why_not(Building(CELL, BuildingKind.HOSPITAL))

    assert problem is not None and "track runs into every half" in problem


def test_a_building_taking_half_a_cell_goes_up_beside_track_running_up_and_down_its_cell() -> None:
    constructions = built((3, 9))

    problem = constructions.why_not(Building(CELL, BuildingKind.HOSPITAL))

    assert problem is None


def test_a_works_taking_half_a_cell_lies_on_its_upper_or_lower_half_and_homes_take_the_rest() -> (
    None
):
    constructions = built(
        BuildingKind.HOSPITAL, BuildingKind.HOUSE, BuildingKind.TENEMENT, BuildingKind.FLATS
    )

    (half, layout), *homes = laid_out(constructions, CELL)

    assert layout == "lying" and half in LYING
    assert sorted(side for sides, _ in homes for side in sides) == sorted(set(range(6)) - set(half))


def test_a_works_taking_half_a_cell_stands_up_only_where_track_leaves_it_no_half_to_lie_on() -> (
    None
):
    constructions = built(BuildingKind.HOSPITAL, (3, 9), BuildingKind.HOUSE)

    (half, layout), track, house = laid_out(constructions, CELL)

    assert layout == "standing" and half in STANDING
    assert track == ((), None)
    assert set(house[0]).isdisjoint(half)


def test_two_works_taking_half_a_cell_lie_on_its_upper_and_lower_halves() -> None:
    constructions = built(BuildingKind.HOSPITAL, BuildingKind.TEXTILE_MILL)

    laid = laid_out(constructions, CELL)

    assert {half for half, _ in laid} == LYING
    assert {layout for _, layout in laid} == {"lying"}


def test_laying_track_through_every_half_of_a_cell_moves_its_half_taking_works_aside() -> None:
    growth = Growth(Constructions(flat_map()), QUIET)
    growth.build(Building(CELL, BuildingKind.HOSPITAL))
    route = plan_route(growth.constructions, (6, 2), (6, 10))
    assert route is not None and CELL in route.cells

    moved = in_the_way(growth.constructions, route)
    lay_route(growth, route)

    assert moved == [Building(CELL, BuildingKind.HOSPITAL)]
    assert growth.constructions.buildings_at(CELL) == []


def test_homes_take_the_sixths_a_river_runs_through_only_once_the_dry_ones_are_taken() -> None:
    constructions = built(*[BuildingKind.HOUSE] * 5, river=(0, 3))

    homes = [side for (side,), _ in laid_out(constructions, CELL)]

    assert set(homes[:4]) == {1, 2, 4, 5}
    assert homes[4] in (0, 3)


def test_a_works_lies_on_the_half_of_its_cell_no_river_runs_through() -> None:
    upper, lower = HALVES["lying"]
    by_upper = built(BuildingKind.HOSPITAL, river=upper[:2])
    by_lower = built(BuildingKind.HOSPITAL, river=lower[:2])

    laid = [laid_out(constructions, CELL)[0] for constructions in (by_upper, by_lower)]

    assert laid == [(lower, "lying"), (upper, "lying")]


def test_a_works_stands_up_where_a_river_runs_through_both_halves_it_could_lie_on() -> None:
    constructions = built(BuildingKind.HOSPITAL, river=(0, 1))

    [(half, layout)] = laid_out(constructions, CELL)

    assert layout == "standing"
    assert not {0, 1} & set(half)


def test_a_works_standing_where_no_river_runs_still_lies_down() -> None:
    constructions = built(BuildingKind.HOSPITAL)

    [(half, layout)] = laid_out(constructions, CELL)

    assert layout == "lying" and half in LYING
