import copy
from dataclasses import replace

import numpy as np

from builders import flat_map, joined_stations
from railroads.sim.constructions import Building, BuildingKind, Constructions, Facility, Track
from railroads.sim.routes import add_facility
from railroads.ui.pixel.town_fillers import cell_sixths, people_of, town_grids

WORKS = (5, 5)
STATION, SHED = (6, 3), (6, 2)


def _built(around: BuildingKind) -> Constructions:
    constructions = Constructions(flat_map())
    constructions.build(Building(WORKS, BuildingKind.REFINERY))
    for cell in constructions.tile_map.grid.neighbours(*WORKS)[:2]:
        constructions.build(Building(cell, around))
    return constructions


def test_a_works_among_homes_stands_on_setts() -> None:
    constructions = _built(BuildingKind.TENEMENT)

    ground = cell_sixths(constructions)[WORKS]

    assert set(ground) == {"setts"}


def test_a_works_among_fields_stands_on_the_land_s_own_grass() -> None:
    constructions = _built(BuildingKind.FARM)

    ground = cell_sixths(constructions).get(WORKS, [None] * 6)

    assert set(ground) <= {None}


def test_a_lone_house_has_gardens_in_every_empty_sixth() -> None:
    constructions = Constructions(flat_map())
    constructions.build(Building(WORKS, BuildingKind.HOUSE))

    sixths = cell_sixths(constructions)[WORKS]

    assert sixths.count(None) == 1
    assert set(sixths) - {None} <= {"garden", "vegetables"}


def _by_river(*sides: int) -> Constructions:
    """An empty map with a minor river running through WORKS by these of its edges."""
    tile_map = flat_map()
    stream = np.zeros(tile_map.grid.shape, dtype=np.uint8)
    stream[WORKS] = sum(1 << side for side in sides)
    return Constructions(replace(tile_map, stream=stream))


def test_gardens_leave_the_sixths_a_river_runs_through_to_its_banks() -> None:
    constructions = _by_river(0, 2)
    constructions.build(Building(WORKS, BuildingKind.HOUSE))

    sixths = cell_sixths(constructions)[WORKS]

    assert [side for side, ground in enumerate(sixths) if ground == "riverside"] == [0, 2]
    assert sixths.count(None) == 1


def test_a_town_s_squares_and_markets_are_paved_over_a_river_running_under_them() -> None:
    constructions = _by_river(0, 2)
    constructions.build(Building(WORKS, BuildingKind.HOUSE))
    for cell in constructions.tile_map.grid.neighbours(*WORKS):
        constructions.build(Building(cell, BuildingKind.TENEMENT))

    sixths = cell_sixths(constructions)[WORKS]

    assert "riverside" not in sixths


def test_each_busy_block_of_a_town_has_its_own_market() -> None:
    constructions = Constructions(flat_map())
    grid = constructions.tile_map.grid
    blocks = ((5, 4), (5, 20))
    for middle in blocks:
        for cell in (middle, *grid.neighbours(*middle)):
            constructions.build(Building(cell, BuildingKind.TENEMENT))
    for col in range(6, 19):
        constructions.build(Building((5, col), BuildingKind.HOUSE))

    sixths = cell_sixths(constructions)

    assert all("market" in sixths[middle] for middle in blocks)


def _town_round(middle: tuple[int, int]) -> Constructions:
    constructions = Constructions(flat_map())
    constructions.build(Building(middle, BuildingKind.HOUSE))
    for cell in constructions.tile_map.grid.neighbours(*middle):
        constructions.build(Building(cell, BuildingKind.TENEMENT))
    return constructions


def test_a_town_cell_with_track_through_it_is_paved_whole_with_nothing_standing_on_it() -> None:
    constructions = _town_round(WORKS)
    constructions.build(Track(WORKS, (0, 6)))

    sixths = cell_sixths(constructions)[WORKS]

    assert sixths == ["setts"] * 6


def test_a_town_cell_without_track_has_its_square_or_market_standing_in_it() -> None:
    constructions = _town_round(WORKS)

    sixths = cell_sixths(constructions)[WORKS]

    assert set(sixths) & {"square", "market"}


def _shed(around: BuildingKind | None) -> Constructions:
    growth, railway = joined_stations()
    railway.levels[STATION] = 3
    add_facility(growth, STATION, Facility.ENGINE_SHED, SHED, (0, 6))
    if around is not None:
        for cell in [(5, 1), (5, 2), (6, 1)]:
            growth.constructions.build(Building(cell, around))
    return growth.constructions


def test_an_engine_shed_in_a_town_stands_on_setts() -> None:
    constructions = _shed(BuildingKind.TENEMENT)

    ground = cell_sixths(constructions)[SHED]

    assert ground == ["setts"] * 6


def test_an_engine_shed_out_of_town_stands_on_the_land_s_own_grass() -> None:
    constructions = _shed(None)

    sixths = cell_sixths(constructions)

    assert SHED not in sixths


def test_a_business_counts_as_many_people_as_a_works_of_as_many_points() -> None:
    business, works = BuildingKind.TAVERN, BuildingKind.SAWMILL

    people = people_of(business), people_of(works)

    assert people[0] == people[1] > 0


def test_a_clay_pit_in_a_town_lies_on_the_town_s_setts() -> None:
    constructions = Constructions(flat_map())
    for cell in (WORKS, *constructions.tile_map.grid.neighbours(*WORKS)[:2]):
        constructions.build(Building(cell, BuildingKind.TENEMENT))
    constructions.build(Building(WORKS, BuildingKind.CLAY_PIT))

    ground = cell_sixths(constructions)[WORKS]

    taken = sum(one.space for one in constructions.at(WORKS))
    assert ground.count("setts") == taken


def test_a_clay_pit_on_its_own_keeps_the_land_s_own_ground() -> None:
    constructions = Constructions(flat_map())
    constructions.build(Building(WORKS, BuildingKind.CLAY_PIT))

    sixths = cell_sixths(constructions)

    assert WORKS not in sixths


def test_a_town_changed_bit_by_bit_is_laid_out_as_one_built_at_once() -> None:
    growth, _ = joined_stations()
    constructions = growth.constructions
    grid = constructions.tile_map.grid
    cells = [cell for cell in grid.within(WORKS, 2) if constructions.space_left(cell) == 6]
    kinds = (BuildingKind.TENEMENT, BuildingKind.FARM, BuildingKind.HOUSE, BuildingKind.REFINERY)
    for at, cell in enumerate(cells):
        constructions.build(Building(cell, kinds[at % len(kinds)]))
        cell_sixths(constructions)
    for cell in cells[::3]:
        constructions.remove(constructions.buildings_at(cell)[0])
        cell_sixths(constructions)
    fresh = copy.deepcopy(constructions)

    kept, anew = cell_sixths(constructions), cell_sixths(fresh)
    grids, grids_anew = town_grids(constructions), town_grids(fresh)

    assert list(kept.items()) == list(anew.items())
    for name in ("people", "townish", "used", "railway"):
        assert np.array_equal(getattr(grids, name), getattr(grids_anew, name))


def test_the_sixths_are_worked_out_once_until_something_is_built() -> None:
    constructions = _built(BuildingKind.TENEMENT)
    before = cell_sixths(constructions)

    again = cell_sixths(constructions)
    constructions.build(Building((8, 8), BuildingKind.HOUSE))
    after = cell_sixths(constructions)

    assert again is before
    assert (8, 8) in after and (8, 8) not in before
