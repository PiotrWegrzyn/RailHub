import numpy as np
import pytest

from builders import flat_map, joined_stations
from railroads.sim.constructions import Building, BuildingKind, Constructions, Facility
from railroads.sim.grids import Cell
from railroads.sim.routes import add_facility
from railroads.sim.tilemap import Terrain
from railroads.ui.pixel import town_roads as town_roads_module
from railroads.ui.pixel.town_roads import KeptRoads, Passable, Roads, corner_key, town_roads


def built(*placed: tuple[Cell, BuildingKind]) -> Constructions:
    constructions = Constructions(flat_map())
    for cell, kind in placed:
        constructions.build(Building(cell, kind))
    return constructions


def edges_of(roads: Roads) -> set[frozenset[tuple[int, int]]]:
    return {
        frozenset((corner_key(x0, y0), corner_key(x1, y1)))
        for x0, y0, x1, y1 in roads.segments.tolist()
    }


def edges_of_cell(constructions: Constructions, cell: Cell) -> set[frozenset[tuple[int, int]]]:
    corners = [corner_key(x, y) for x, y in constructions.tile_map.grid.corners(*cell)]
    return {frozenset((corners[i], corners[(i + 1) % 6])) for i in range(6)}


def pieces(roads: Roads) -> int:
    parent: dict[tuple[int, int], tuple[int, int]] = {}

    def find(corner: tuple[int, int]) -> tuple[int, int]:
        while parent.setdefault(corner, corner) != corner:
            corner = parent[corner]
        return corner

    for x0, y0, x1, y1 in roads.segments.tolist():
        parent[find(corner_key(x0, y0))] = find(corner_key(x1, y1))
    return len({find(corner) for corner in list(parent)})


def test_two_homes_side_by_side_share_a_road_along_their_common_edge() -> None:
    constructions = built(((4, 4), BuildingKind.HOUSE), ((4, 5), BuildingKind.HOUSE))

    roads = town_roads(constructions)

    shared = edges_of_cell(constructions, (4, 4)) & edges_of_cell(constructions, (4, 5))
    assert shared <= edges_of(roads)


def test_a_works_gets_a_road_all_round_its_cell() -> None:
    constructions = built(((4, 4), BuildingKind.FACTORY), ((4, 5), BuildingKind.HOUSE))

    roads = town_roads(constructions)

    assert edges_of_cell(constructions, (4, 4)) <= edges_of(roads)


def test_a_lone_house_gets_a_road_all_round_its_cell() -> None:
    constructions = built(((4, 4), BuildingKind.HOUSE))

    roads = town_roads(constructions)

    assert edges_of_cell(constructions, (4, 4)) <= edges_of(roads)


def test_no_road_runs_along_an_edge_against_water() -> None:
    terrain = np.full((12, 30), Terrain.LAND, dtype=np.uint8)
    terrain[4, 5] = Terrain.LAKE
    constructions = Constructions(flat_map(terrain=terrain))
    constructions.build(Building((4, 4), BuildingKind.HOUSE))

    roads = town_roads(constructions)

    shore = edges_of_cell(constructions, (4, 4)) & edges_of_cell(constructions, (4, 5))
    assert not shore & edges_of(roads)


def test_what_grows_from_the_land_gets_no_road() -> None:
    constructions = built(((4, 4), BuildingKind.MINE), ((4, 5), BuildingKind.MINE))

    roads = town_roads(constructions)

    assert len(roads.segments) == 0


def test_loose_pieces_of_road_join_round_the_cells(monkeypatch: pytest.MonkeyPatch) -> None:
    constructions = built(((4, 4), BuildingKind.HOUSE), ((4, 6), BuildingKind.HOUSE))
    monkeypatch.setattr(town_roads_module, "JOIN_STEPS", 0)
    apart = town_roads(constructions)
    monkeypatch.undo()

    joined = town_roads(constructions)

    assert pieces(apart) > 1
    assert pieces(joined) == 1


def test_roads_laid_with_what_an_earlier_laying_kept_match_roads_laid_afresh() -> None:
    constructions = built(((4, 4), BuildingKind.HOUSE), ((4, 7), BuildingKind.HOUSE))
    kept = KeptRoads()
    town_roads(constructions, kept)
    constructions.build(Building((6, 5), BuildingKind.FACTORY))

    roads = town_roads(constructions, kept)

    assert np.array_equal(roads.segments, town_roads(constructions).segments)


def test_kept_roads_follow_buildings_put_up_and_cleared_away_many_times() -> None:
    rng = np.random.default_rng(3)
    constructions = built()
    kept = KeptRoads()
    standing: list[Building] = []
    same = []
    for _ in range(30):
        for _ in range(int(rng.integers(1, 6))):
            if standing and rng.random() < 0.4:
                constructions.remove(standing.pop(int(rng.integers(len(standing)))))
            else:
                cell = (int(rng.integers(2, 14)), int(rng.integers(2, 14)))
                building = Building(cell, BuildingKind.HOUSE)
                if constructions.why_not(building) is None:
                    constructions.build(building)
                    standing.append(building)
        roads = town_roads(constructions, kept)
        same.append(np.array_equal(roads.segments, town_roads(constructions).segments))

    assert all(same)


def test_what_is_known_of_the_edges_is_forgotten_once_the_land_changes() -> None:
    grid = flat_map().grid
    land = np.ones(grid.shape, dtype=bool)
    passable = Passable()
    passable.of(grid, land)[((0, 0), (1, 1))] = True
    land[0, 0] = False

    known = passable.of(grid, land)

    assert known == {}


def test_an_engine_shed_gets_a_road_along_every_edge_of_its_cell() -> None:
    growth, railway = joined_stations()
    railway.levels[(6, 3)] = 3
    add_facility(growth, (6, 3), Facility.ENGINE_SHED, (6, 2), (0, 6))

    roads = town_roads(growth.constructions)

    assert edges_of_cell(growth.constructions, (6, 2)) <= edges_of(roads)
