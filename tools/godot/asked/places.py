"""What stands on the map: a cell's details, where a good is made and wanted, the ports, and what a month
built near the stations."""

from typing import Any

import numpy as np

from asked.base import Asked, cell, key
from railroads.sim.clock import MONTH_NAMES
from railroads.sim.constructions import Building
from railroads.sim.events import EVENTS
from railroads.sim.goods import MIRACLES
from railroads.sim.goods_map import cell_good, good_map, goods_totals
from railroads.sim.happenings import changes_of
from railroads.sim.ports import SHIP_WAGONS, SHIPS, STORE_MONTHS
from railroads.sim.trade import Satisfaction
from railroads.ui.hex_rows import Flow, Part, describe

LISTED = 5


def flow(told: Flow) -> dict[str, Any]:
    return {"good": told.good.value, "done": told.done, "wanted": told.wanted}


def part(told: Part) -> dict[str, Any]:
    return {
        "good": told.good.value,
        "amount": told.amount,
        "done": None if told.flow is None else told.flow.done,
        "wanted": None if told.flow is None else told.flow.wanted,
        "instead": told.instead,
        "unsold": told.unsold,
        "held": told.held,
    }


def described(asked: Asked, at: tuple[int, int]) -> dict[str, Any]:
    growth = asked.game.growth
    told = describe(growth, at)
    return {
        "cell": cell(at),
        "title": told.title,
        "land": told.land,
        "points": [{"name": n, "here": h, "nearby": near} for n, h, near in told.points],
        "buildings": [
            {
                "kind": row.name,
                "count": row.count,
                "percent": row.percent,
                "mood": row.satisfaction,
                "unsatisfied": row.satisfaction == Satisfaction.UNSATISFIED.name.lower(),
                "miracle": row.kind in MIRACLES,
                "explained": row.explained,
                "got": [
                    flow(f) | {"weight": row.weights.get(f.good)}  # type: ignore[call-overload]
                    for f in row.got
                ],
                "gave": [flow(f) for f in row.gave],
                "bonus": [flow(f) for f in row.bonus_got],
                "stock": [{"good": need.value, "amount": amount} for need, amount in row.stock],
                "work": None if row.work is None else flow(row.work),
                "makes": [good.value for good, _ in row.makes],
                "needs": [{"good": need.value, "amount": amount} for need, amount in row.needs],
                "recipes": [
                    {
                        "inputs": [part(p) for p in recipe.inputs],
                        "outputs": [part(p) for p in recipe.outputs],
                        "boosts": [part(p) for p in recipe.boosts],
                    }
                    for recipe in row.recipes
                ],
                "formulas": [
                    [
                        {
                            "inputs": [[amount, good.value] for amount, good in formula.inputs],
                            "outputs": [[amount, good.value] for amount, good in formula.outputs],
                            "note": formula.note,
                            "coming": formula.coming,
                        }
                        for formula in formulas
                    ]
                    for formulas in row.formulas
                ],
            }
            for row in told.buildings
        ],
        "others": told.others,
        "handed": [{"good": g.value, "to": to, "amount": a} for g, to, a in told.handed],
    }


def shown_cells(asked: Asked) -> list[tuple[int, int]]:
    """A cell of every kind of building, the one with most kinds beside it, and the ports."""
    growth, best = asked.game.growth, {}
    standing = growth.constructions
    for at in np.argwhere(sum(growth.count(kind) for kind in growth.rule.points) > 0).tolist():
        kinds = {b.kind for b in standing.buildings_at(tuple(at)) if isinstance(b, Building)}
        for kind in kinds:
            if kind not in best or len(kinds) > best[kind][0]:
                best[kind] = (len(kinds), tuple(at))
    return sorted({at for _, at in best.values()} | set(growth.ports.cells()))


def cells(asked: Asked) -> dict[str, Any]:
    return {key(at): described(asked, at) for at in shown_cells(asked)}


def goods_map(asked: Asked) -> dict[str, Any]:
    trade = asked.game.growth.last_trade
    totals = {} if trade is None else goods_totals(trade)
    return {
        "": [
            {
                "good": good.value,
                "made": t.made,
                "left": t.left,
                "wanted": t.wanted,
                "short": t.short,
            }
            for good, t in sorted(totals.items(), key=lambda each: each[0].value)
        ]
    }


def one_good(asked: Asked) -> dict[str, Any]:
    growth = asked.game.growth
    trade, grid = growth.last_trade, growth.grid
    answers = {}
    for good in () if trade is None else goods_totals(trade):
        shown = good_map(trade, grid.rows * grid.cols, grid.cols, good)

        def spots(found: Any) -> list[dict[str, Any]]:
            return [
                {
                    "cell": cell(spot.cell),
                    "kind": spot.kind.value,
                    "need": None if spot.need is None else spot.need.value,
                    "amount": spot.amount,
                }
                for spot in found[:LISTED]
            ]

        answers[good.value] = {
            "most_made": spots(shown.most_made),
            "most_left": spots(shown.most_left),
            "most_wanted": spots(shown.most_wanted),
            "most_short": spots(shown.most_short),
            "tops": {
                "made": float(shown.made.max(initial=0.0)),
                "left": float(shown.left.max(initial=0.0)),
                "wanted": float(shown.wanted.max(initial=0.0)),
                "short": float(shown.short.max(initial=0.0)),
            },
        }
    return answers


def good_in_cell(asked: Asked) -> dict[str, Any]:
    growth = asked.game.growth
    trade, answers = growth.last_trade, {}
    for at in () if trade is None else shown_cells(asked):
        for good in ("coal", "wheat", "planks"):
            told = cell_good(trade, at[0] * growth.grid.cols + at[1], _good(good))
            answers[f"{key(at)} {good}"] = {
                "makers": [
                    {"kind": k.value, "made": m, "left": left} for k, m, left in told.makers
                ],
                "buyers": [
                    {"kind": k.value, "need": need.value, "wanted": wanted, "got": got}
                    for k, need, wanted, got in told.buyers
                ],
                "nearby": [
                    {"need": need.value, "got": got, "nearby": nearby}
                    for need, got, nearby in told.nearby
                ],
            }
    return answers


def _good(name: str) -> Any:
    from railroads.sim.goods import Good

    return Good(name)


def ports(asked: Asked) -> dict[str, Any]:
    growth = asked.game.growth
    every, answers = growth.ports, {}
    controlled = every.controlled()
    for at in every.cells():
        port, kind = every.port(at), every.kind_at(at)
        if port is None or kind is None:
            continue

        def slot(one: Any, at: Any = at) -> dict[str, Any]:
            return {
                "good": one.good.value,
                "tier": one.tier.value,
                "picked": one.picked,
                "amount": every.amount(one),
                "last": every.last_month(at, one),
            }

        answers[key(at)] = {
            "cell": cell(at),
            "kind": kind.value,
            "gives": [slot(one) for one in port.gives],
            "takes": [slot(one) for one in port.takes],
            "landed": {good.value: amount for good, amount in port.landed.items() if amount > 0},
            "ships": [
                {
                    "good": good.value,
                    "to_cell": cell(to),
                    "held": port.store.get(good, 0.0),
                    "room": STORE_MONTHS * every.load(good),
                }
                for good, to in port.ships.items()
            ],
            "most_ships": SHIPS[kind],
            "ship_wagons": SHIP_WAGONS,
            "controlled": at in controlled,
            "can_pick": every.can_pick(at),
            "pick_choices": [
                {"good": good.value, "tier": tier.value} for good, tier in every.pick_choices()
            ],
            "ship_choices": [good.value for good in every.ship_choices()],
            "target_cells": [cell(other) for other in controlled if other != at],
        }
    return answers


def month_changes(asked: Asked) -> dict[str, Any]:
    """Told last, as finding it out plays the game on until a month builds something."""
    game, clock = asked.game, asked.clock
    dice = np.random.default_rng(7)
    for _ in range(12):
        month = game.month(dice, clock.date)
        if month.summary is None:
            continue
        return {
            "": {
                "date": month.summary.date,
                "stations": [
                    {
                        "station": cell(one.station),
                        "name": game.railway.name_of(one.station),
                        "changes": {kind.value: count for kind, count in one.changes.items()},
                        "cells": [cell(at) for at in one.cells],
                    }
                    for one in month.summary.stations
                ],
            }
        }
    return {"": None}


def headlines(asked: Asked) -> dict[str, Any]:
    """The newest pieces of history up to the game's year."""
    past = [event for event in EVENTS if event.year <= asked.game.growth.year]
    return {
        "": [
            {
                "date": f"{MONTH_NAMES[event.month]} {event.year}",
                "title": event.title,
                "story": event.story,
                "changes": list(changes_of(event)),
                "big": False,
            }
            for event in sorted(past, key=lambda each: -each.year)[:3]
        ]
    }


QUESTIONS = {
    "cell": cells,
    "goods_map": goods_map,
    "good_map": one_good,
    "good_in_cell": good_in_cell,
    "port": ports,
    "headlines": headlines,
    "month_changes": month_changes,
}
