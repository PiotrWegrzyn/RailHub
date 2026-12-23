"""What each station holds, what went through it and what the buildings around want of it; the goods
of ports, the books of buildings and what the player may do with their shares of them."""

import numpy as np

from railroads.saves import SavedGame
from railroads.sim.demand import StationDemand
from railroads.sim.growth import Growth
from railroads.sim.station_goods import StationGoods


def part(saved: SavedGame) -> object:
    growth, railway = saved.game.growth, saved.game.railway
    return {
        "stores": [
            [cell, store(railway.goods[cell])]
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


def pilgrims(growth: Growth) -> dict[str, object]:
    told = growth.happenings
    if told is None:
        return {"town": 0, "months": 0, "pay": 1.0}
    return {"town": told.pilgrim_town, "months": told.pilgrim_months, "pay": told.pilgrim_pay}


def ports(growth: Growth) -> list[dict[str, object]]:
    growth.ports.sync()
    return [
        {
            "cell": cell,
            "slots": port.slots,
            "ships": port.ships,
            "store": port.store,
            "landed": port.landed,
        }
        for cell, port in growth.ports.at.items()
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
                    for month, mood, seen in zip(
                        books.recent, books.moods, books.seen, strict=True
                    )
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


def store(goods: StationGoods) -> dict[str, object]:
    return {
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
