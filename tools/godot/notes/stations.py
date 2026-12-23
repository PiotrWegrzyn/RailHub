"""What each station holds, its room, what went through it and what is wanted of it."""

from parts.trade import demand, store

from railroads.saves import SavedGame


def note(saved: SavedGame) -> object:
    railway = saved.game.railway
    found = {}
    for cell in railway.stations():
        goods = railway.station_goods(cell)
        found[cell] = store(goods) | {
            "room": {good: goods.room(good) for good in goods.freight()},
            "demand": demand(railway.station_demand(cell)),
        }
    return found
