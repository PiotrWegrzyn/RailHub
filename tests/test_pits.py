import numpy as np
import pytest
from growing import only

from builders import flat_map, layer
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.growth import Growth
from railroads.sim.ladder_types import Ladder
from railroads.sim.ladders import CLAY_PITS, SAND_PITS, GrowthRule
from railroads.sim.tilemap import Terrain

PIT = (8, 12)


@pytest.mark.parametrize("ladder", [CLAY_PITS, SAND_PITS])
def test_a_pit_filling_its_cell_brings_another_in_a_cell_beside_it(ladder: Ladder) -> None:
    terrain = layer(16, 24, Terrain.LAND)
    terrain[:, 4] = Terrain.RIVER
    constructions = Constructions(flat_map(rows=16, cols=24, terrain=terrain))
    kind = ladder.kinds[0]
    constructions.build(Building(PIT, kind))
    growth = Growth(constructions, only(ladder))

    changed = growth._turn(PIT, ladder, np.random.default_rng(1))

    assert len(changed) == 1
    assert changed <= set(growth.grid.neighbours(*PIT))
    assert growth.count(kind).sum() == 2


def test_only_satisfied_pits_of_its_own_kind_breed_a_pit() -> None:
    constructions = Constructions(flat_map(rows=16, cols=24))
    constructions.build(Building(PIT, BuildingKind.CLAY_PIT))
    constructions.build(Building((8, 14), BuildingKind.IRON_MINE))
    growth = Growth(constructions, GrowthRule(ladders=(CLAY_PITS,)))
    growth.assumed_shares = np.ones(growth.grid.rows * growth.grid.cols)

    growth.trade_goods()

    chances = growth.chances(CLAY_PITS)
    assert chances[PIT] > 100 * chances[8, 14] > 0
