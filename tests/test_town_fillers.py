from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.ui.pixel.town_fillers import cell_sixths

WORKS = (5, 5)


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
