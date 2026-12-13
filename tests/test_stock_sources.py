import numpy as np

from railroads.sim.goods import Good, Need
from railroads.sim.grids import HexGrid
from railroads.sim.move import Move
from railroads.sim.stock_sources import (
    NO_SOURCES,
    STOCKED_AT,
    STOCKED_NEEDS,
    Rows,
    StockSources,
    rows_of,
)
from railroads.sim.trade import sent_between

WORKS, NEAR, FAR = 5, 2, 9
CELLS = 12


def sent(left: int, amount: float, good: Good = Good.WHEAT, need: Need = Need.WHEAT) -> Rows:
    return rows_of(
        need, good, sent_between(np.array([left]), np.array([WORKS]), np.array([amount]))
    )


def after(sources: StockSources, *came: Rows, **held: float) -> StockSources:
    stock = np.zeros((len(STOCKED_NEEDS), CELLS))
    for need, amount in held.items():
        stock[STOCKED_AT[Need[need]], WORKS] = amount
    return sources.after_month(came, stock, np.arange(CELLS))


def places(sources: StockSources) -> list[int]:
    return [place for _, _, place in sources.into_cell(WORKS)]


def test_a_place_is_known_while_any_of_what_came_from_it_is_left() -> None:
    first = after(NO_SOURCES, sent(FAR, 10.0), WHEAT=7.0)

    then = after(first, sent(NEAR, 4.0), WHEAT=5.0)

    assert then.into_cell(WORKS) == [
        (Need.WHEAT, Good.WHEAT, NEAR),
        (Need.WHEAT, Good.WHEAT, FAR),
    ]


def test_what_came_first_is_used_up_first() -> None:
    first = after(NO_SOURCES, sent(FAR, 10.0), WHEAT=7.0)

    then = after(first, sent(NEAR, 4.0), WHEAT=4.0)

    assert places(then) == [NEAR]


def test_a_place_goods_come_from_every_month_is_known_once_with_all_that_is_left_of_them() -> None:
    first = after(NO_SOURCES, sent(NEAR, 4.0), WHEAT=4.0)

    then = after(first, sent(NEAR, 4.0), WHEAT=6.0)

    assert places(then) == [NEAR]
    assert then.rows["amount"].tolist() == [6.0]


def test_what_is_used_up_says_nothing_of_where_it_came_from() -> None:
    first = after(NO_SOURCES, sent(FAR, 10.0), WHEAT=7.0)

    then = after(first)

    assert places(then) == []


def test_a_place_rounding_leaves_a_crumb_of_is_forgotten() -> None:
    first = after(NO_SOURCES, sent(FAR, 10.0), WHEAT=7.0)

    then = after(first, sent(NEAR, 4.0), WHEAT=4.0 + 1e-6)

    assert places(then) == [NEAR]


def test_each_need_has_a_stock_of_its_own() -> None:
    logs = sent(FAR, 3.0, Good.LOGS, Need.LOGS)

    sources = after(NO_SOURCES, sent(NEAR, 4.0), logs, WHEAT=4.0, LOGS=3.0)

    assert sorted(places(sources)) == [NEAR, FAR]


def test_goods_meeting_the_same_need_share_its_stock() -> None:
    wool = sent(FAR, 5.0, Good.WOOL, Need.FIBRE)
    first = after(NO_SOURCES, wool, FIBRE=5.0)

    then = after(first, sent(NEAR, 5.0, Good.COTTON, Need.FIBRE), FIBRE=5.0)

    assert then.into_cell(WORKS) == [(Need.FIBRE, Good.COTTON, NEAR)]


def test_stock_in_a_cell_nothing_trades_in_any_more_is_forgotten() -> None:
    sources = after(NO_SOURCES, sent(NEAR, 4.0), WHEAT=4.0)
    stock = np.full((len(STOCKED_NEEDS), 1), 4.0)
    position = np.full(CELLS, -1)
    position[FAR] = 0

    then = sources.after_month([], stock, position)

    assert then.rows.size == 0


def test_where_stock_came_from_moves_with_the_map() -> None:
    move = Move(HexGrid(2, 6, 2.0), HexGrid(6, 9, 2.0), rows=2, cols=3)
    sources = after(NO_SOURCES, sent(FAR, 4.0), WHEAT=4.0)

    moved = sources.moved(move)

    assert moved.into_cell(move.flat(WORKS)) == [(Need.WHEAT, Good.WHEAT, move.flat(FAR))]
    assert places(sources) == [FAR]
