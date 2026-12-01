from builders import QUIET, flat_map
from railroads.sim.constructions import HALVES, Building, BuildingKind, Constructions, Track
from railroads.sim.growth import Growth
from railroads.sim.routes import in_the_way, lay_route, plan_route
from railroads.ui.building_spots import laid_out

CELL = (6, 6)
LYING = set(HALVES["lying"])
STANDING = set(HALVES["standing"])


def built(*items: BuildingKind | tuple[int, int]) -> Constructions:
    constructions = Constructions(flat_map())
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
