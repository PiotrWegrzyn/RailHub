import numpy as np

from builders import flat_map, joined_stations
from railroads.sim.constructions import Building, BuildingKind, Constructions, Facility
from railroads.sim.routes import add_facility
from railroads.sim.tilemap import Relief
from railroads.ui.pixel.town_fillers import cell_sixths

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


def test_a_house_up_in_the_mountains_gets_no_gardens() -> None:
    relief = np.full((12, 30), Relief.FLAT, dtype=np.uint8)
    relief[WORKS] = Relief.MOUNTAINS
    constructions = Constructions(flat_map(relief=relief))
    constructions.build(Building(WORKS, BuildingKind.HOUSE))

    sixths = cell_sixths(constructions)

    assert WORKS not in sixths
