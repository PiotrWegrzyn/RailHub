"""Trains and schedules: every train and how it does, one train and its ride, every schedule, one
schedule's stops with what each can load and what the next wants, the engines on sale and the way a
schedule runs over the map."""

from collections import Counter
from collections.abc import Iterable
from typing import Any

from asked.base import Asked, cell
from asked.station import flow
from railroads.sim.finance import TRAIN_RESALE
from railroads.sim.goods import Good, Mix
from railroads.sim.schedules import Schedule
from railroads.sim.train_names import category
from railroads.sim.trains import ENGINES, Car, Cargo, Stop, Train
from railroads.ui.demand_view import needs_of
from railroads.ui.pixel.trains import engine_look, liveries_of
from railroads.ui.route_map import made_at, marks_at, schedule_runs, trains_shown
from railroads.ui.station_offers import only_goes_back
from railroads.ui.station_stock import Flow, demand_flows, supply_flows, with_travellers
from railroads.ui.train_table import heading_of, standing_text
from railroads.ui.train_texts import (
    brought_in,
    engines_by_kind,
    leg_warning,
    picker_good,
    train_warning,
)
from railroads.ui.trains_window import (
    TrainsWindow,
    _view,
    carries,
    speed_share,
    unit_pay,
    wanted_next,
)


def goods_of(cargo: Cargo) -> list[str]:
    return [good.value for good in (cargo.goods if isinstance(cargo, Mix) else (cargo,))]


def counted(cars: Iterable[tuple[Cargo, int]]) -> list[dict[str, Any]]:
    return [{"goods": goods_of(cargo), "cars": count} for cargo, count in cars]


def pulled(asked: Asked, train: Train) -> list[dict[str, Any]]:
    """The cars a train pulls now."""
    calls = asked.railway.calls
    gathering = calls.gathering(train)
    waited: list[Car] = []
    left: list[Car] = []
    if train.stops and not train.path:
        leaving = train.stops[(train.heading - 1) % len(train.stops)]
        waited = calls.waited_for(train, leaving)
        left = calls.left_behind(train, leaving) if waited else []
    return [
        {
            "good": "" if car.dining else car.good.value,
            "goods": [] if car.mix is None else goods_of(car.mix),
            "load": car.load,
            "capacity": car.capacity,
            "tonnes": car.tonnes,
            "dining": car.dining,
            "gathering": [
                [good.value, held, size] for good, held, size in gathering.get(number, [])
            ],
            "waited_for": any(car is each for each in waited),
            "stays": any(car is each for each in left),
        }
        for number, car in enumerate(train.cars)
    ]


def look_of(train: Train) -> int:
    """Which of its engine's looks a train wears, 0 for the engine's own (window_engines.py)."""
    worn = engine_look(train.engine, train.name)
    livery = worn[2] if len(worn) > 2 else None
    return [each for each, _ in liveries_of(train.engine)].index(livery)


def trains(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    titles, schedules = railway.titles(), railway.schedules
    told, newer = [], set()
    for train in railway.trains:
        schedule = schedules.of(train)
        upgrades = railway.engine_upgrades(train)
        newer |= set(upgrades)
        kind = category(train)
        told.append(
            {
                "id": train.name,
                "title": titles.get(train.name, train.name),
                "engine": train.engine,
                "look": look_of(train),
                "category": "" if kind is None else kind.value.lower(),
                "schedule": train.schedule,
                "schedule_title": "" if schedule is None else schedules.title(schedule),
                "doing": heading_of(railway, train, titles),
                "stuck": bool(train_warning(railway, train)),
                "cars": pulled(asked, train),
                "last_round": train.last_round,
                "tonnes": train.tonnes,
                "most_tonnes": railway.max_pull(train.engine),
                "calls_cells": [
                    cell(at) for at in dict.fromkeys(stop.cell for stop in train.stops)
                ],
                "resale": ENGINES[train.engine].price * TRAIN_RESALE,
                "upgrades": {name: railway.swap_price(train, name) for name in upgrades},
            }
        )
    alike = {}
    for name in newer:
        prices = [railway.swap_price(train, name) for train in railway.trains_to_upgrade(name)]
        alike[name] = {"trains": len(prices), "price": sum(prices), "least": min(prices)}
    return {"": {"trains": told, "upgrade_all": alike}}


def train(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    titles, schedules = railway.titles(), railway.schedules
    found = {}
    for one in railway.trains:
        schedule, onward = schedules.of(one), railway.destination(one)
        worths = railway.cargo_worth(one)
        ride = railway.ride(one, worths)
        stations, track = railway.network_upkeep()
        most = railway.max_pull(one.engine)
        current = -1
        if one.away <= 0 and one.stops:
            current = (one.heading if one.path else one.heading - 1) % len(one.stops)
        found[one.name] = {
            "id": one.name,
            "title": titles.get(one.name, one.name),
            "label": one.label,
            "engine": one.engine,
            "look": look_of(one),
            "category": "" if (kind := category(one)) is None else kind.value.lower(),
            "schedule": one.schedule,
            "schedule_title": "" if schedule is None else schedules.title(schedule),
            "status": standing_text(railway, one, titles),
            "warning": train_warning(railway, one),
            "running": bool(one.path),
            "first": one.first,
            "takes_up_later": schedule is not None
            and one.taken != (schedule.name, schedule.version)
            and one.away <= 0,
            "onward": "" if onward is None else railway.name_of(onward),
            "cars": [
                car | {"worth": worth}
                for car, worth in zip(pulled(asked, one), worths, strict=True)
            ],
            "tonnes": one.tonnes,
            "most_tonnes": most,
            "speed_share": railway.pull(one),
            "full_speed_share": speed_share(railway, one, most),
            "resale": ENGINES[one.engine].price * TRAIN_RESALE,
            "ride": None
            if ride is None
            else {
                "cells": ride.cells,
                "cargo": ride.cargo,
                "fuel": ride.fuel,
                "loaded": ride.loaded,
                "loaded_cars": ride.loaded_cars,
                "empty": ride.empty,
                "empty_cars": ride.empty_cars,
                "net": ride.net,
            },
            "upkeep": {"stations": stations, "track": track, "crews": railway.crew_wages()},
            "current_stop": current,
            "stops": [
                {
                    "cell": cell(stop.cell),
                    "name": railway.name_of(stop.cell),
                    "onward": railway.name_of(one.stops[one.onward(number)].cell),
                    "refuel_only": stop.refuel_only,
                    "cars": counted(Counter(stop.cars).items()),
                    "locked": sum(stop.car_waits()),
                }
                for number, stop in enumerate(one.stops)
            ],
        }
    return found | {"": next(iter(found.values()), None)}


def schedules(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    every = railway.schedules
    told = []
    for schedule in every.all:
        own = every.trains(schedule)
        rounds = [one.last_round for one in own if one.last_round is not None]
        told.append(
            {
                "id": schedule.name,
                "title": every.title(schedule),
                "problem": schedule.problem,
                "trains": len(own),
                "stops": len(schedule.own_stops()),
                "carries": counted(carries(schedule, most=6)),
                "last_rounds": sum(rounds) if rounds else None,
            }
        )
    return {"": told}


def car_told(
    asked: Asked, stop: Stop, number: int, cargo: Cargo, generation: int, engine: str
) -> dict[str, Any]:
    railway = asked.railway
    good = cargo.goods[0] if isinstance(cargo, Mix) else cargo
    return {
        "goods": goods_of(cargo),
        "generation": railway.car_generation(good, engine, generation),
        "capacity": 0.0
        if isinstance(cargo, Mix)
        else railway.car_capacity(cargo, engine, asked=generation),
        "tonnes": railway.car_tonnes(cargo, engine, generation),
        "waits": stop.waits_for(number),
    }


def stop_told(
    asked: Asked, window: TrainsWindow, schedule: Schedule, view: Train, number: int, asking: int
) -> dict[str, Any]:
    railway = asked.railway
    supplies = railway.station_trade.supplies
    stop = view.stops[number]
    following = view.stops[view.onward(number)]
    demand = railway.station_demand(following.cell)
    engine = window._fuel_engine(view)
    leg = dict(railway.long_legs(view, engine)).get(number)
    supply = window._supply_cards(railway, stop.cell)
    waiting = railway.station_goods(stop.cell)
    brought = brought_in(railway, view, number)
    offers = window._offers(railway, view, number, stop, supplies)
    taken = {
        rider.engine: railway.schedules.taken(rider, stop)
        for rider in railway.schedules.trains(schedule)
    }
    earned = schedule.rides.get(number) if schedule.rides_version == schedule.version else None
    goods = [offer.good for offer in offers]
    wants = demand_flows(railway.station_goods(following.cell), demand)
    needs = needs_of(demand, goods)
    return {
        "cell": cell(stop.cell),
        "name": railway.name_of(stop.cell),
        "onward": railway.name_of(following.cell),
        "before": railway.name_of(view.stops[view.before(number)].cell),
        "refuel_only": stop.refuel_only,
        "auto": stop.auto,
        "warning": "" if leg is None else leg_warning(railway, view, number, leg, engine),
        "cars": [
            car_told(asked, stop, place, cargo, generation, view.engine)
            for place, (cargo, generation) in enumerate(stop.asked())
        ],
        "tonnes": railway.stop_tonnes(view, stop),
        "taken": [{"engine": name, "cars": cars} for name, cars in taken.items()],
        "last_ride": earned,
        "supplies": [flow(card) for good, card in supply.items() if railway.can_carry(view, good)],
        "offers": [
            {
                "flow": flow(
                    supply.get(offer.good)
                    or Flow(offer.good, offer.waiting, 0.0, room=waiting.limit(offer.good))
                )
                | {"car": railway.car_capacity(offer.good, view.engine, None, asking)},
                "waiting": offer.waiting,
                "gathered": offer.gathered,
                "by_train": brought.get(offer.good, 0.0),
                "goes_back": offer.good not in brought
                and only_goes_back(waiting, offer, following.cell),
                "wanted": wanted_next(demand, offer.good),
                "monthly_want": demand.monthly_want(offer.good),
                "pay": unit_pay(railway, view, following.cell, offer.good),
                "tonnes": railway.car_tonnes(offer.good, view.engine, asking),
                "mixes": railway.can_carry(view, Mix((offer.good,))),
            }
            for offer in offers
        ],
        "wants": [
            {"flow": flow(each), "left": demand.record(need).left}
            for need in needs
            for each in wants
            if each.key == need
        ],
    }


def schedule(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    every = railway.schedules
    window = TrainsWindow()
    found = {}
    for one in every.all:
        own = every.trains(one)
        view = _view(one, every.biggest_engine(one))
        window._editing, window._riders = one, own
        engines = {rider.engine for rider in own} or {view.engine}
        problem = one.problem if own else window._none_on_sale(railway, one)
        found[one.name] = {
            "id": one.name,
            "title": every.title(one),
            "label": one.label,
            "problem": problem,
            "by_hand": one.manual,
            "tank": one.tank,
            "engine": view.engine,
            "trains": [rider.name for rider in own],
            "most_cars": window._most_cars(railway, view),
            "places": max(ENGINES[name].cars for name in engines),
            "generation": railway.newest_generation(picker_good(view), view.engine),
            "stops": [
                stop_told(asked, window, one, view, number, 0) for number in range(len(one.stops))
            ],
        }
    return found | {"": next(iter(found.values()), None)}


def engines(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    return {
        "": {
            "on_sale": railway.engines(),
            "newest": [
                {"kind": kind.value, "engines": names}
                for kind, names in engines_by_kind(railway.newest_engines())
            ],
            "wagon_era": railway.wagon_era(),
        }
    }


def would_stand(asked: Asked) -> dict[str, Any]:
    every = asked.railway.schedules
    return {
        f"{one.name} {name}": every.cannot_run(one, name)
        for one in every.all
        for name in asked.railway.engines()
    } | {"": ""}


def route(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    found = {}

    def told(view: Train, riders: list[Train]) -> dict[str, Any]:
        running, standing = trains_shown(railway, riders)
        return {
            "runs": [
                [part for point in run for part in point] for run in schedule_runs(railway, view)
            ],
            "running": [{"at": list(at), "facing": list(facing)} for at, facing in running],
            "standing": [{"cell": cell(at), "trains": count} for at, count in standing.items()],
        }

    for one in railway.schedules.all:
        view = _view(one, railway.schedules.biggest_engine(one))
        found[f"schedule {one.name}"] = told(view, railway.schedules.trains(one))
    for one in railway.trains:
        found[f"train {one.name}"] = told(one, [one])
    return found | {"": {"runs": [], "running": [], "standing": []}}


def marks(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    supplies = railway.station_trade.supplies
    return {
        good.value: [
            {"cell": cell(at), "wanted": mark.wanted, "comes": mark.comes}
            for at, mark in marks_at(railway, good, made_at(railway, good, supplies)).items()
        ]
        for good in Good
    } | {"": []}


def stations(asked: Asked) -> dict[str, Any]:
    railway = asked.railway
    grid = railway.constructions.tile_map.grid
    told = []
    for at in railway.stations():
        goods, demand = railway.station_goods(at), railway.station_demand(at)
        made = with_travellers(railway.station_trade.made_around(at), demand)
        told.append(
            {
                "cell": cell(at),
                "at": [float(part) for part in grid.center(*at)],
                "name": railway.name_of(at),
                "level": railway.level(at),
                "cars": goods.cars,
                "supply": [flow(each) for each in supply_flows(goods, made)],
                "demand": [flow(each) for each in demand_flows(goods, demand)],
            }
        )
    return {"": told}


QUESTIONS = {
    "trains": trains,
    "train": train,
    "schedules": schedules,
    "schedule": schedule,
    "engines": engines,
    "would_stand": would_stand,
    "route": route,
    "marks": marks,
    "stations": stations,
}
