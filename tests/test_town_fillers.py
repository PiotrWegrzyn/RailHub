from builders import flat_map, joined_stations
from railroads.sim.constructions import Building, BuildingKind, Constructions, Facility
from railroads.sim.routes import add_facility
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


def test_a_works_among_fields_stands_on_a_lawn() -> None:
    constructions = _built(BuildingKind.FARM)

    ground = cell_sixths(constructions)[WORKS]

    assert set(ground) == {"lawn"}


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


def test_an_engine_shed_out_of_town_stands_on_a_lawn() -> None:
    constructions = _shed(None)

    ground = cell_sixths(constructions)[SHED]

    assert ground == ["lawn"] * 6
