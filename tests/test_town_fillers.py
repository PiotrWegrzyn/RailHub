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
