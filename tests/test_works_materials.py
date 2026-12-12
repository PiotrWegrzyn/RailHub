import pytest
from trading import STATION, counts, holding, position
from trading import make_map as trade_map

from railroads.sim.constructions import BuildingKind
from railroads.sim.economy import Economy
from railroads.sim.goods import FITS, MAKES, RECIPES, WORKS_BONUSES, Good, Need
from railroads.sim.trade import BONUS_PER_GOOD

BREWERY = (8, 8)


def brewed(**held: float) -> tuple[float, float]:
    tile_map = trade_map()
    economy = Economy(tile_map)
    placed = counts(tile_map, (BREWERY, BuildingKind.BREWERY, 1))
    trade = economy.trade(placed, holding(100.0, HOPS=100.0, **held))
    here = position(trade, economy, BREWERY)
    return trade.gathered[STATION][Good.BEER], trade.share((BuildingKind.BREWERY,))[here]


def test_every_works_but_the_makers_of_building_materials_takes_them_as_a_bonus() -> None:
    takers = {kind for kind, bonuses in WORKS_BONUSES.items() if Need.MATERIALS in bonuses}

    makers = {kind for kind in RECIPES if not MAKES[kind].keys().isdisjoint(FITS[Need.MATERIALS])}
    assert takers == set(RECIPES) - makers
    assert {
        BuildingKind.SAWMILL,
        BuildingKind.BRICKWORKS,
        BuildingKind.CEMENT_WORKS,
        BuildingKind.GLASSWORKS,
    } <= makers


@pytest.mark.parametrize("material", FITS[Need.MATERIALS])
def test_building_materials_make_a_works_more_satisfied_but_not_make_more_goods(
    material: Good,
) -> None:
    made, satisfied = brewed()

    built_with, more_satisfied = brewed(**{material.name: 100.0})

    assert built_with == pytest.approx(made)
    assert more_satisfied == pytest.approx(satisfied * (1 + BONUS_PER_GOOD))
