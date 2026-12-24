"""What each station holds, what went through it and what the buildings around want of it; the goods
of ports, the books of buildings and what the player may do with their shares of them; what the
buildings hold, got and made, and where goods went last month."""

from functools import cache

import numpy as np
import numpy.typing as npt

from railroads.saves import SavedGame
from railroads.sim.amounts import EPSILON
from railroads.sim.constructions import PORT_KINDS, BuildingKind
from railroads.sim.demand import StationDemand
from railroads.sim.goods import GOODS, Good, Need
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.growth import Growth
from railroads.sim.station_goods import StationGoods
from railroads.sim.stock_sources import STOCKED_NEEDS, StockSources
from railroads.sim.trade import Sent
from railroads.sim.yearly import makes_of, needs_of


def part(saved: SavedGame) -> object:
    growth, railway = saved.game.growth, saved.game.railway
    return {
        "stores": [
            [cell, store(growth, cell, railway.goods[cell])]
            for cell in railway.stations()
            if cell in railway.goods
        ],
        "demand": [
            [cell, demand(railway.demand[cell])]
            for cell in railway.stations()
            if cell in railway.demand
        ],
        "ports": ports(growth),
        "ledger": ledger(growth),
        "owners": {
            "lots": [
                [kind, cell, sorted(lots)] for (kind, cell), lots in growth.owners._held.items()
            ],
            "reserved": list(growth.owners._reserved),
            "company": growth.owners.company,
        },
        "economy": economy(growth),
        "towns": {
            "next": growth.towns._next,
            "cells": [
                [cell, int(growth.towns.town[tuple(cell)])]
                for cell in np.argwhere(growth.towns.town > 0).tolist()
            ],
        },
        "towns_of": [
            [station, town, year]
            for station, (town, year) in railway._towns.items()
            if station in railway.stations()
        ],
        "pilgrims": pilgrims(growth),
    }


def economy(growth: Growth) -> dict[str, object]:
    held, trade = growth.economy, growth.last_trade
    wanted_in_all: dict[Need, FloatArray] = {}
    for (_, need), (_, wanted) in ({} if trade is None else trade.goods_got).items():
        wanted_in_all[need] = wanted_in_all.get(need, 0.0) + wanted
    went = None if trade is None else trade.hand_outs
    return {
        "kinds": {
            kind: buildings(growth, kind, cells, wanted_in_all)
            for kind, count in growth.counts.items()
            if kind in held.kinds
            and (cells := np.union1d(np.flatnonzero(count), gone_from(growth, kind))).size
        },
        "handed": [
            [need, good, left, reached, amount]
            for (need, good), came in (held.taken_from or {}).items()
            for (left, reached), amount in came.items()
        ],
        "sources": sources(held.stock_sources),
        "went": {
            "to_cells": {} if went is None else lines(went.to_cells),
            "to_stations": {} if went is None else lines(went.to_stations),
            "from_stations": {} if went is None else lines(went.from_stations),
            "in_stock": [] if went is None else sources(went.in_stock),
        },
    }


def gone_from(growth: Growth, kind: BuildingKind) -> npt.NDArray[np.intp]:
    """The flat cells a kind is gone from since the last month's trade, pulled down or moved aside: what it
    got, made and held there stays till the next."""
    trade, had = growth.last_trade, np.zeros(growth.counts[kind].size, dtype=bool)
    if trade is not None:
        for traded in (trade.goods_got, trade.goods_gave):
            for (one, _), (_, wanted) in traded.items():
                if one == kind:
                    had[trade.cells[wanted > 0]] = True
    for (one, _), stock in growth.economy.stock.items():
        if one == kind:
            had |= stock > 0
    return np.flatnonzero(had & (growth.counts[kind].ravel() == 0))


def buildings(
    growth: Growth, kind: BuildingKind, cells: npt.NDArray[np.intp], in_all: dict[Need, FloatArray]
) -> dict[str, object]:
    """What the buildings of a kind in these flat cells hold, and what last month brought them."""
    held, trade = growth.economy, growth.last_trade
    count = growth.counts[kind].ravel()[cells].astype(np.float64)
    if trade is None or not any(one == kind for one, _ in [*trade.goods_got, *trade.goods_gave]):
        traded, at = np.zeros(cells.size, dtype=bool), np.zeros(cells.size, dtype=np.intp)
    else:
        at = np.minimum(np.searchsorted(trade.cells, cells), trade.cells.size - 1)
        traded = trade.cells[at] == cells

    @cache
    def now(need: Need) -> FloatArray:
        each = needs_of(kind, growth.year, held.east).get(need, 0.0)
        by_port = growth.ports.wants(need, cells) if kind in PORT_KINDS else None
        return count * (each if by_port is None else each + by_port)

    def last(values: FloatArray) -> FloatArray:
        return np.where(traded, values[at], 0.0)

    got, local, more = {}, {}, {}
    for (one, need), (received, wanted) in ({} if trade is None else trade.goods_got).items():
        if one != kind or not traded.any():
            continue
        got[need] = last(received).astype(np.float32)
        share = np.divide(wanted, in_all[need], out=np.zeros(wanted.size), where=in_all[need] > 0)
        local[need] = last(trade.local.get(need, np.zeros(wanted.size)) * share)
        more[need] = np.where(traded, last(wanted) - now(need), 0.0)
        more[need][np.isclose(last(wanted), now(need), rtol=1e-12, atol=0.0)] = 0.0
    makes = makes_of(kind, growth.year)
    month = growth.ports.current()
    by_port = month.over(month.makes, cells) if kind in PORT_KINDS else {}
    could, offered, given = {}, {}, {}
    for (one, good), (gave, most) in ({} if trade is None else trade.goods_gave).items():
        if one == kind and traded.any():
            each = by_port.get(good, 0.0) + makes.get(good, 0.0)
            could[good] = np.where(traded, last(most) - count * each, 0.0).astype(np.float32)
            could[good][np.isclose(last(most), count * each, rtol=1e-12, atol=0.0)] = 0.0
            given[good] = last(gave).astype(np.float32)
            offered[good] = last(gave + trade.goods_left[(one, good)]).astype(np.float32)
    wanted, satisfied = np.zeros(cells.size), np.zeros(cells.size)
    if trade is not None and traded.any():
        wanted = last(trade.needed[kind] + trade.could_make[kind])
        satisfied = last(trade.share((kind,), empty=0.0))
    taken = {
        need: np.array([came.get(int(cell), 0.0) for cell in cells])
        for (one, need), came in (held.taken or {}).items()
        if one == kind
    }
    return {
        "cells": cells,
        "fresh": cells[~traded],
        "gone": cells[count == 0],
        "stock": where_any(
            {n: stock[cells] for (one, n), stock in held.stock.items() if one == kind}
        ),
        "taken": where_any(taken),
        "local": where_any(local),
        "wanted_more": where_any(more),
        "got": where_any(got),
        "could_more": where_any(could),
        "offered": where_any(offered),
        "given": where_any(given),
        "wanted": wanted.astype(np.float32),
        "satisfied": satisfied.astype(np.float32),
    }


def where_any[K](columns: dict[K, FloatArray]) -> dict[K, FloatArray]:
    return {name: column for name, column in columns.items() if column.any()}


def lines(went: dict[Good | Need, Sent]) -> dict[Good | Need, list[object]]:
    return {good: list(sent) for good, sent in went.items() if sent[0].size}


def sources(held: StockSources) -> list[list[object]]:
    return [
        [STOCKED_NEEDS[need], GOODS[good], left, reached, amount]
        for need, good, left, reached, amount in held.rows.tolist()
    ]


def pilgrims(growth: Growth) -> dict[str, object]:
    told = growth.happenings
    if told is None:
        return {"town": 0, "months": 0, "pay": 1.0}
    return {"town": told.pilgrim_town, "months": told.pilgrim_months, "pay": told.pilgrim_pay}


def ports(growth: Growth) -> list[dict[str, object]]:
    """Every port that has drawn its goods, with what it gives, takes and has room to store this month, as its
    trade began. One that came up since, as on land just bought, draws them as the next month begins."""
    month, cols = growth.ports.current(), growth.grid.cols

    def of_month(amounts: dict[Good | Need, FloatArray], cell: Cell) -> dict[Good | Need, float]:
        here = month.over(amounts, np.array([cell[0] * cols + cell[1]]))
        return {name: float(amount[0]) for name, amount in here.items() if amount[0] > EPSILON}

    return [
        {
            "cell": cell,
            "slots": port.slots,
            "ships": port.ships,
            "store": port.store,
            "landed": port.landed,
            "month": {
                "gives": of_month(month.makes, cell),
                "takes": of_month(month.takes, cell),
                "stores": of_month(month.stores, cell),
            },
        }
        for cell, port in growth.ports.at.items()
        if growth.ports.kind_at(cell) is not None
    ]


def ledger(growth: Growth) -> dict[str, object]:
    kept = growth.ledger
    return {
        "books": [
            [
                kind,
                divmod(int(flat), growth.grid.cols),
                books.year[:, at],
                books.last[:, at],
                [
                    [month[:, at], mood[at] if seen[at] else None]
                    for month, mood, seen in zip(books.recent, books.moods, books.seen, strict=True)
                ],
            ]
            for kind, books in kept._books.items()
            for at, flat in enumerate(books.cells)
        ],
        "year": kept._year,
        "months": kept._months,
        "last_months": kept._last_months,
        "recent_months": kept._recent_months,
    }


def store(growth: Growth, cell: Cell, goods: StationGoods) -> dict[str, object]:
    trade = growth.last_trade
    traded = trade is not None and cell in trade.gathered and bool(goods.months_got)
    return ({"traded": True} if traded else {}) | {
        "brought": some(goods.brought),
        "stockpile": some(goods.stockpile),
        "reserved": some(goods.reserved),
        "origins": {
            good: [[origin, amount] for origin, amount in parcels.items()]
            for good, parcels in goods.origins.items()
            if parcels
        },
        "months_got": [some(month) for month in goods.months_got],
        "moving": goods.moved,
        "months_moved": goods.months_moved,
    }


def demand(wanted: StationDemand) -> dict[str, object]:
    return {
        "capacity": some(wanted.capacity),
        "used": some(wanted.used),
        "months": [
            {need: [one.capacity, one.left] for need, one in month.items()}
            for month in wanted.months
        ],
        "backlog": [some(month) for month in wanted.backlog],
        "fresh": some(wanted.fresh),
        "year": wanted.year,
        "homes": some(wanted.homes),
    }


def some[K](amounts: dict[K, float]) -> dict[K, float]:
    return {name: amount for name, amount in amounts.items() if amount}
