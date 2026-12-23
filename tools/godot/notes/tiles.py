"""The boards of the year: levels, era, what every tile makes and is wanted, what each good sells for,
and what is open."""

from railroads.saves import SavedGame
from railroads.sim.goods import Good


def note(saved: SavedGame) -> object:
    railway = saved.game.railway
    boards = railway.tiles.of_year(railway.year)
    return {
        "supply": boards.supply,
        "demand": boards.demand,
        "made": boards.made,
        "wanted": boards.wanted,
        "era": boards.era,
        "prices": {good: railway.market_price(good) for good in Good},
        "engines": railway.engines(),
        "bridges": list(railway.bridges_open),
        "electric": railway.electric_open,
        "maglev": railway.maglev_open,
        "quadruple": railway.quadruple_open,
    }
