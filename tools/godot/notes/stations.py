"""What each station holds, its room, what went through it and what is wanted of it, its town
and how many times the usual fare passengers pay there."""

from parts.trade import demand, store

from railroads.saves import SavedGame
from railroads.sim.amounts import EPSILON
from railroads.sim.goods import Good


def note(saved: SavedGame) -> object:
    railway = saved.game.railway
    found = {}
    for cell in railway.stations():
        goods = railway.station_goods(cell)
        found[cell] = store(saved.game.growth, cell, goods) | {
            "room": {
                good: goods.room(good) for good in goods.freight() if goods.held(good) > EPSILON
            },
            "demand": demand(railway.station_demand(cell)),
            "town": railway.town_of(cell),
            "fare": railway.facility_pay(cell, Good.PASSENGERS),
        }
    return found
