"""The boards of supply and demand: every tile's levels, the eras so far, the cards picked and every
year's boards, each a list by tile in their order."""

from railroads.saves import SavedGame
from railroads.sim.tiles import Tile


def part(saved: SavedGame) -> object:
    tiles = saved.game.railway.tiles
    years = {}
    for year, boards in tiles.years.items():
        there = [tile for tile in Tile if tile in boards.supply]
        years[year] = {"era": boards.era} | {
            name: [getattr(boards, name)[tile] for tile in there]
            for name in ("supply", "demand", "made", "wanted")
        }
    return {
        "supply": tiles.supply,
        "demand": tiles.demand,
        "supply_entry": tiles.supply_entry,
        "demand_entry": tiles.demand_entry,
        "era": tiles.era,
        "era_years": tiles.era_years,
        "markup": tiles.markup,
        "all_open": tiles.all_open,
        "picks": tiles.picks,
        "years": years,
    }
