from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from builders import joined_stations, played_game
from railroads.saves import Saves
from railroads.sim.constructions import Building, BuildingKind
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.growth import Growth
from railroads.sim.move import Move
from railroads.sim.stock_sources import StockSources, rows_of
from railroads.sim.trade import HandOuts, Trade, sent_between

STATION, HOUSE = (6, 20), (6, 21)


def traded(growth: Growth) -> tuple[Trade, HandOuts]:
    trade = growth.last_trade
    assert trade is not None and trade.hand_outs is not None
    return trade, trade.hand_outs


def flat(growth: Growth, cell: Cell) -> int:
    return cell[0] * growth.grid.cols + cell[1]


def got(trade: Trade, cell: int) -> float:
    [at] = np.flatnonzero(trade.cells == cell)
    return sum(float(came[at]) for came, _ in trade.goods_got.values())


@pytest.mark.parametrize("on_arrival", [True, False])
def test_what_a_station_hands_out_is_known_by_the_home_that_got_it(on_arrival: bool) -> None:
    growth, railway = joined_stations()
    growth.build(Building(HOUSE, BuildingKind.HOUSE))
    railway.station_goods(STATION).bring(Good.BREAD, {(6, 3): 50.0})
    if on_arrival:
        growth.station_trade.hand_out_now(STATION, Good.BREAD)

    growth.trade_goods()

    trade, hand_outs = traded(growth)
    eaten = got(trade, flat(growth, HOUSE))
    assert hand_outs.into_cell(flat(growth, HOUSE)) == [
        (Good.BREAD, flat(growth, STATION), True, pytest.approx(eaten))
    ]


def test_a_works_stock_filled_as_a_train_came_is_known_to_be_from_the_station() -> None:
    growth, railway = joined_stations()
    growth.build(Building(HOUSE, BuildingKind.BAKERY))
    railway.station_goods(STATION).bring(Good.WHEAT, {(6, 3): 10.0})
    growth.station_trade.hand_out_now(STATION, Good.WHEAT)
    stocked = float(growth.economy.stock[(BuildingKind.BAKERY, Need.WHEAT)][flat(growth, HOUSE)])

    growth.trade_goods()

    _, hand_outs = traded(growth)
    assert hand_outs.into_cell(flat(growth, HOUSE)) == [
        (Good.WHEAT, flat(growth, STATION), True, pytest.approx(stocked))
    ]


def test_stock_a_works_lives_off_is_known_to_be_from_the_station_that_filled_it() -> None:
    growth, railway = joined_stations()
    growth.build(Building(HOUSE, BuildingKind.BAKERY))
    railway.station_goods(STATION).bring(Good.WHEAT, {(6, 3): 50.0})
    growth.station_trade.hand_out_now(STATION, Good.WHEAT)
    growth.trade_goods()

    growth.trade_goods()

    trade, hand_outs = traded(growth)
    baked, _ = trade.goods_gave[(BuildingKind.BAKERY, Good.BREAD)]
    assert baked.sum() > 0
    assert hand_outs.into_cell(flat(growth, HOUSE)) == []
    assert hand_outs.in_stock.into_cell(flat(growth, HOUSE)) == [
        (Need.WHEAT, Good.WHEAT, flat(growth, STATION))
    ]


def test_goods_handed_out_one_month_are_not_counted_again_the_next() -> None:
    growth, railway = joined_stations()
    growth.build(Building(HOUSE, BuildingKind.HOUSE))
    railway.station_goods(STATION).bring(Good.BREAD, {(6, 3): 0.5})
    growth.station_trade.hand_out_now(STATION, Good.BREAD)
    growth.trade_goods()

    growth.trade_goods()

    _, hand_outs = traded(growth)
    assert hand_outs.into_cell(flat(growth, HOUSE)) == []


def test_where_goods_went_moves_with_the_map() -> None:
    old, new = HexGrid(4, 6, 2.0), HexGrid(8, 11, 2.0)
    move = Move(old, new, rows=2, cols=3)
    went = {Good.WHEAT: sent_between(np.array([7]), np.array([15]), np.array([4.0]))}

    in_stock = StockSources(rows_of(Need.WHEAT, Good.WHEAT, went[Good.WHEAT]))

    moved = HandOuts(went, {}, went, in_stock).moved(move)

    assert moved.from_cell(move.flat(7)) == [(Good.WHEAT, move.flat(15), False, 4.0)]
    assert moved.into_cell(move.flat(15))[0][1] == move.flat(7)
    assert moved.in_stock.into_cell(move.flat(15)) == [(Need.WHEAT, Good.WHEAT, move.flat(7))]


def test_a_loaded_game_still_knows_where_its_goods_went(tmp_path: Path) -> None:
    saved = played_game()
    _, kept = traded(saved.game.growth)
    saves = Saves(tmp_path)
    saves.save("Test", saved)

    loaded = saves.load("Test").game.growth

    _, hand_outs = traded(loaded)
    cells = range(loaded.grid.rows * loaded.grid.cols)
    assert [hand_outs.from_cell(cell) for cell in cells] == [kept.from_cell(cell) for cell in cells]
    assert [hand_outs.into_cell(cell) for cell in cells] == [kept.into_cell(cell) for cell in cells]


def test_a_trade_saved_before_it_was_kept_where_its_goods_went_says_nothing_of_it() -> None:
    growth, _ = joined_stations()
    growth.trade_goods()
    trade, _ = traded(growth)

    old = replace(trade, hand_outs=None)

    assert old.moved(Move(growth.grid, growth.grid, rows=0, cols=0)).hand_outs is None
