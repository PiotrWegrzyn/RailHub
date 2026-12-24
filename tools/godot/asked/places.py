"""What stands on the map: a cell's details, where a good is made and wanted, the ports, what the
lenses and the lines from a building to those it trades with show, and what a month built near the
stations."""

from collections import Counter
from typing import Any

import numpy as np

from asked.base import Asked, cell, key
from railroads.sim.amounts import EPSILON
from railroads.sim.clock import MONTH_NAMES
from railroads.sim.constructions import PORT_KINDS, Building, BuildingKind
from railroads.sim.events import EVENTS, make_factor, rise_of
from railroads.sim.goods import MAKES, MIRACLES, RECIPES, Good, Need
from railroads.sim.goods_map import cell_good, good_map, goods_totals
from railroads.sim.happenings import changes_of
from railroads.sim.ladders import gives
from railroads.sim.points import Points
from railroads.sim.ports import SHIP_WAGONS, SHIPS, STORE_MONTHS
from railroads.sim.trade import Satisfaction, levels_of
from railroads.ui.building_spots import cell_spots
from railroads.ui.hex_rows import BuildingRow, Flow, Part, RecipeRow, describe, one_cell
from railroads.ui.map_overlays import cell_moods
from railroads.ui.supply_lines import supply_lines

LISTED = 5


def flow(told: Flow) -> dict[str, Any]:
    return {"good": told.good.value, "done": told.done, "wanted": told.wanted}


def part(
    asked: Asked, kind: BuildingKind, flat: int, told: Part, stands_for: Need | None
) -> dict[str, Any]:
    """An input or output of a recipe with this year's amount and all the works hold of it, not
    the first year's and only what its recipes name (BUGS.md)."""
    growth = asked.game.growth
    if isinstance(told.good, Good):
        times, held = make_factor(told.good, growth.year), 0.0
    else:
        times = rise_of(kind, stands_for or told.good, growth.year)
        stock = growth.economy.stock.get((kind, told.good))
        held = 0.0 if stock is None else float(stock[flat])
    return {
        "good": told.good.value,
        "amount": told.amount * times,
        "done": None if told.flow is None else told.flow.done,
        "wanted": None if told.flow is None else told.flow.wanted,
        "instead": told.instead,
        "unsold": told.unsold,
        "held": held,
    }


def recipe(asked: Asked, kind: BuildingKind, flat: int, told: RecipeRow) -> dict[str, Any]:
    inputs, named = [], None
    for one in told.inputs:
        named = named if one.instead else one.good
        inputs.append(part(asked, kind, flat, one, named))
    return {
        "inputs": inputs,
        "outputs": [part(asked, kind, flat, one, None) for one in told.outputs],
        "boosts": [part(asked, kind, flat, one, None) for one in told.boosts],
    }


def explained(asked: Asked, flat: int, row: BuildingRow) -> str:
    """How satisfied a building is in words, telling of a port or works with two recipes what
    the satisfaction counts, all it must get beside all it could make (BUGS.md)."""
    trade, kind = asked.game.growth.last_trade, row.kind
    if (
        trade is None
        or not row.explained
        or kind in MIRACLES
        or kind not in {*RECIPES, *MAKES, *PORT_KINDS}
    ):
        return row.explained
    alone = one_cell(trade, int(np.searchsorted(trade.cells, flat)), kind)
    must, could = float(alone.needed[kind][0]), float(alone.could_make[kind][0])
    if must + could <= 0:
        return "It neither needs nor makes anything now."
    if must <= 0:
        return row.explained
    met = (float(alone.got[kind][0]) + float(alone.gave[kind][0])) / (must + could)
    _, _, rest = row.explained.partition(" went to buyers.")
    return f"Of all it must get and could make, {met:.0%} came and went.{rest}"


def points(asked: Asked, at: tuple[int, int]) -> list[dict[str, Any]]:
    """Every kind of points in a cell and round it: all its buildings give, not only the first
    kind each gives (BUGS.md)."""
    growth = asked.game.growth
    here: Counter[Points] = Counter()
    for building in growth.constructions.buildings_at(at):
        for kind, value in gives(building.kind, growth.rule.points):
            here[kind] += value
    around = {kind: int(growth.nearby(kind)[at]) for kind in Points}
    return [
        {"name": k.value, "here": here[k], "nearby": near} for k, near in around.items() if near
    ]


def described(asked: Asked, at: tuple[int, int]) -> dict[str, Any]:
    growth = asked.game.growth
    told = describe(growth, at)
    flat = growth.grid.cols * at[0] + at[1]
    return {
        "cell": cell(at),
        "title": told.title,
        "land": told.land,
        "points": points(asked, at),
        "buildings": [
            {
                "kind": row.name,
                "count": row.count,
                "percent": row.percent,
                "mood": row.satisfaction,
                "unsatisfied": row.satisfaction == Satisfaction.UNSATISFIED.name.lower(),
                "miracle": row.kind in MIRACLES,
                "explained": explained(asked, flat, row),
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
                "recipes": [recipe(asked, row.kind, flat, one) for one in row.recipes],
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
    built = np.argwhere(sum(growth.count(kind) for kind in growth.rule.points) > 0).tolist()
    if asked.every_cell:
        return [tuple(at) for at in built]
    for at in built:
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
        if asked.every_cell:
            here = np.flatnonzero((shown.made > 0) | (shown.wanted > 0))
            answers[good.value] |= {
                "cells": [cell(divmod(int(at), grid.cols)) for at in here],
                "made": shown.made[here].tolist(),
                "left": shown.left[here].tolist(),
                "wanted": shown.wanted[here].tolist(),
                "short": shown.short[here].tolist(),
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


def previews(asked: Asked) -> dict[str, Any]:
    """A station's first month where one could be put: in the cells shown and those round stations."""
    growth, answers = asked.game.growth, {}
    around = {near for at in asked.railway.stations() for near in growth.grid.within(at, 1)}
    for at in sorted({*shown_cells(asked), *around}):
        if growth.constructions.station_at(at) is not None:
            continue
        told = growth.station_trade.preview(at)
        answers[key(at)] = {
            "counted": True,
            "gathers": [
                {"good": g.value, "amount": a} for g, a in told.gathers.items() if a > EPSILON
            ],
            "short": [{"good": n.value, "amount": a} for n, a in told.short.items() if a > EPSILON],
            "reached": [
                {"kind": kind.value, "count": many, "points": points.value, "each": each}
                for kind, many, points, each in told.reached
            ],
        }
    return answers


def satisfaction(asked: Asked) -> dict[str, Any]:
    growth = asked.game.growth
    cells, shares, starving = cell_moods(growth.last_trade)
    moods = [Satisfaction(level).name.lower() for level in levels_of(shares).tolist()]
    each = zip(cells.tolist(), shares.tolist(), moods, starving.tolist(), strict=True)
    return {
        "": [
            {
                "cell": cell(divmod(at, growth.grid.cols)),
                "share": share,
                "mood": mood,
                "starving": starves,
            }
            for at, share, mood, starves in each
        ]
    }


def towns(asked: Asked) -> dict[str, Any]:
    town, sending = asked.game.growth.towns.town, asked.game.growth.sending()
    town_cells: dict[int, list[tuple[int, int]]] = {}
    for row, col in np.argwhere((town > 0) & (sending > 0)).tolist():
        town_cells.setdefault(int(town[row, col]), []).append((row, col))
    return {
        "": [
            {
                "town": number,
                "cells": [cell(at) for at in cells],
                "passengers": sum(float(sending[at]) for at in cells),
            }
            for number, cells in sorted(town_cells.items())
        ]
    }


def lines(asked: Asked) -> dict[str, Any]:
    growth, answers = asked.game.growth, {}
    for at in shown_cells(asked):
        ends_at = {}

        def ends(place: Any, ends_at: Any = ends_at) -> Any:
            """Where buildings stand on the map; how high their roofs are is the drawing's own."""
            x, y, kinds, *_ = cell_spots(growth.constructions, place)
            found = [(kind, (*spot, 0.0)) for *spot, kind in zip(x, y, kinds, strict=True)]
            found = found or [(None, (*map(float, growth.grid.center(*place)), 0.0))]
            ends_at.update({spot: (place, kind) for kind, spot in found})
            return found

        def end(spot: Any, ends_at: Any = ends_at) -> dict[str, Any]:
            place, kind = ends_at[spot]
            return {"cell": cell(place), "x": spot[0], "y": spot[1], "kind": kind}

        answers[key(at)] = [
            {
                "brings": line.brings,
                "goods": [good.value for good in line.goods],
                "goods_at": line.goods_at,
                "from": end(line.start),
                "to": end(line.end),
            }
            for line in supply_lines(growth, at, ends)
        ]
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
    "station_preview": previews,
    "satisfaction": satisfaction,
    "towns": towns,
    "supply_lines": lines,
    "headlines": headlines,
    "month_changes": month_changes,
}
