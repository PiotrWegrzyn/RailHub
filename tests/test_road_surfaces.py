from builders import flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.ui.pixel.road_surfaces import ASPHALT, STREET, road_surfaces
from railroads.ui.pixel.town_roads import town_roads


def crowded_town() -> Constructions:
    constructions = Constructions(flat_map())
    middle = (5, 5)
    for cell in (middle, *constructions.tile_map.grid.neighbours(*middle)):
        constructions.build(Building(cell, BuildingKind.TENEMENT))
    return constructions


def test_the_busiest_streets_are_setts_with_pavements_until_homes_want_cars() -> None:
    constructions = crowded_town()
    roads = town_roads(constructions)

    kinds = set(road_surfaces(constructions, roads, motoring=False).kinds.tolist())

    assert STREET in kinds
    assert ASPHALT not in kinds


def test_the_busiest_streets_are_asphalt_once_homes_want_cars() -> None:
    constructions = crowded_town()
    roads = town_roads(constructions)

    kinds = set(road_surfaces(constructions, roads, motoring=True).kinds.tolist())

    assert ASPHALT in kinds
    assert STREET not in kinds
