"""A station: what it holds, gathers and hands out, how its goods go through it, who calls there and
its facilities, and the list of the stations."""

from typing import Any

from asked.base import Asked, key
from railroads.sim.facilities import USES
from railroads.sim.goods import FREIGHT_SHARE, WIRED, Good
from railroads.sim.grids import Cell
from railroads.sim.railway import MAX_LEVEL
from railroads.ui.station_stock import Flow, demand_flows, supply_flows, with_travellers
from railroads.ui.station_traffic import Went, traffic_of


def flow(told: Flow) -> dict[str, Any]:
    return {
        "good": told.key.value,
        "amount": told.amount,
        "most": told.most,
        "car": told.car,
        "average": told.average,
        "last": told.last,
        "room": told.room,
        "met": told.met,
    }


def went(way: Went) -> list[float]:
    return [way.last, way.usual]


def about(asked: Asked, station: Cell) -> dict[str, Any]:
    railway = asked.railway
    goods, demand = railway.station_goods(station), railway.station_demand(station)
    made = with_travellers(railway.station_trade.made_around(station), demand)
    level, reach = railway.level(station), railway.reach(station)
    town = railway.town_of(station)
    platforms = tuple(railway.constructions.platforms(station))
    preview = railway.station_trade.preview(station, *reach, platforms)
    built = railway.facilities_at(station)
    shed = railway.constructions.shed_of(station)
    titles = railway.titles()
    return {
        "name": railway.name_of(station),
        "level": level,
        "most_level": MAX_LEVEL,
        "joined": railway.joined(station),
        "town": town,
        "town_shared_with": [
            railway.name_of(other)
            for other in railway.stations()
            if other != station and railway.town_of(other) == town
        ],
        "gives": reach[0],
        "gathers": reach[1],
        "cars": goods.cars,
        "storage_adds": goods.next_storage,
        "storage_price": railway.storage_price(station),
        "upgrade_price": railway.upgrade_price(station),
        "move_price": railway.station_price(),
        "platforms_left": railway.platforms_left(station),
        "upkeep": railway.station_upkeep(station),
        "trains": [
            {"id": train.name, "name": titles.get(train.name, train.name)}
            for train in railway.trains
            if any(stop.cell == station for stop in train.stops)
        ],
        "hands_to": [
            {"kind": kind.value, "count": many, "points": points.value, "each": value}
            for kind, many, points, value in preview.reached
        ],
        "facilities": {
            facility.value: {
                "built": facility in built,
                "price": railway.facility_price(facility),
                "cost": railway.facility_cost(station, facility),
            }
            for facility in USES
        },
        "shed": None
        if shed is None
        else {"level": railway.shed_level(shed), "price": railway.shed_upgrade_price(shed)},
        "supply": [flow(each) for each in supply_flows(goods, made)],
        "demand": [flow(each) for each in demand_flows(goods, demand)],
        "traffic": [
            {
                "good": each.good.value,
                "supply": flow(each.supply),
                "needs": [{"need": flow(need), "took": went(took)} for need, took in each.needs],
                "came": went(each.came),
                "unloaded": went(each.unloaded),
                "stored": went(each.stored),
                "at_once": went(each.at_once),
                "handed": went(each.handed),
                "loaded": went(each.loaded),
            }
            for each in traffic_of(goods, demand, made)
        ],
    }


def station(asked: Asked) -> dict[str, Any]:
    stations = {key(cell): about(asked, cell) for cell in asked.railway.stations()}
    return stations | {"": stations[key(asked.railway.stations()[0])]}


def prices(asked: Asked) -> dict[str, Any]:
    return {
        "": {
            good.value: {
                "price": asked.railway.market_price(good),
                "freight": 0.0
                if good in WIRED
                else FREIGHT_SHARE * asked.railway.market_price(good),
            }
            for good in Good
        }
    }


QUESTIONS = {"station": station, "prices": prices}
