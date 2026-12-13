import numpy as np
import pytest

from builders import make_game
from railroads.sim.constructions import Building, BuildingKind, Station, Track
from railroads.sim.demolition import BULLDOZE_FACTOR, BulldozeFilter
from railroads.sim.finance import STATION_PRICE
from railroads.sim.routes import plan_route, route_price
from railroads.sim.trains import Stop
from railroads.words import dollars


def test_a_station_costs_its_price_and_clearing_its_site() -> None:
    game = make_game()
    for _ in range(2):
        game.growth.build(Building((5, 5), BuildingKind.HOUSE))

    done = game.build_station((5, 5))

    assert done.ok
    assert (5, 5) in done.changed
    assert game.finances.cash == 1_000_000.0 - STATION_PRICE - 10_000
    assert done.message.startswith(f"Station built for {dollars(STATION_PRICE + 10_000)}.")


def test_a_station_is_built_turned_the_way_the_player_chose() -> None:
    game = make_game()

    done = game.build_station((5, 5), (3, 9))

    assert done.ok
    assert game.constructions.station_ends((5, 5)) == (3, 9)


def test_a_station_cannot_be_built_with_its_track_bent() -> None:
    game = make_game()

    done = game.build_station((5, 5), (0, 4))

    assert not done.ok
    assert game.constructions.station_at((5, 5)) is None


def test_nothing_is_built_or_paid_without_the_cash_for_it() -> None:
    game = make_game(cash=100.0)

    done = game.build_station((5, 5))

    assert not done.ok
    assert done.changed == set()
    assert game.finances.cash == 100.0
    assert game.railway.stations() == []


def test_track_costs_what_its_route_does_and_laying_it_again_is_free() -> None:
    game = make_game()
    route = plan_route(game.constructions, (6, 3), (6, 9))
    assert route is not None
    price = route_price(game.constructions, route)

    first = game.lay_track((6, 3), (6, 9))
    again = game.lay_track((6, 3), (6, 9))

    assert first.ok and again.ok
    assert again.message == "That track is laid already."
    assert game.finances.cash == pytest.approx(1_000_000.0 - price)


def test_a_track_quote_counts_only_the_cells_new_track_goes_into() -> None:
    game = make_game()
    for cell in ((6, 3), (6, 9)):
        game.build_station(cell)
    route = plan_route(game.constructions, (6, 3), (6, 9))
    assert route is not None

    quote = game.track_quote(route)
    game.lay_track((6, 3), (6, 9))
    again = game.track_quote(route)

    assert quote.cells == len(route.cells) - 2
    assert again.cells == 0


def test_the_bulldozer_clears_a_cell_for_its_price() -> None:
    game = make_game()
    game.growth.build(Building((5, 5), BuildingKind.MINE))

    done = game.bulldoze((5, 5))
    nothing = game.bulldoze((5, 5))

    assert done.ok
    assert game.finances.cash == 1_000_000.0 - BULLDOZE_FACTOR * 20_000
    assert not nothing.ok
    assert nothing.message == "Nothing here can be cleared."


def test_tracks_only_charges_its_quote_and_raises_no_anger_over_the_building_left() -> None:
    game = make_game()
    game.growth.build(Building((5, 5), BuildingKind.HOUSE))
    game.constructions.build(Track((5, 5), (0, 6)))
    quote = game.clearing_quote((5, 5), BulldozeFilter.TRACKS)

    done = game.bulldoze((5, 5), BulldozeFilter.TRACKS)

    assert done.ok
    assert (quote.moved, quote.angering) == (0, 0)
    assert quote.price is not None
    assert game.finances.cash == 1_000_000.0 - quote.price
    assert game.anger.value == 0
    assert game.constructions.buildings_at((5, 5))


def test_tracks_only_says_there_is_no_track_and_that_a_station_keeps_its_own() -> None:
    game = make_game()
    game.growth.build(Building((5, 5), BuildingKind.HOUSE))
    game.build_station((5, 12))
    cash = game.finances.cash

    house = game.bulldoze((5, 5), BulldozeFilter.TRACKS)
    station = game.bulldoze((5, 12), BulldozeFilter.TRACKS)

    assert not house.ok and not station.ok
    assert house.message == "No track to take up here."
    assert station.message == "No track to take up here: the station keeps its own."
    assert game.finances.cash == cash


def test_a_moved_station_takes_its_trains_and_costs_a_new_one() -> None:
    game = make_game()
    for cell in ((6, 3), (6, 20)):
        game.build_station(cell)
    game.lay_track((6, 3), (6, 20))
    train = game.railway.buy()
    assert train is not None
    train.stops = [Stop((6, 3)), Stop((6, 20))]
    cash = game.finances.cash

    done = game.move_station((6, 20), (8, 22))

    assert done.ok
    assert [stop.cell for stop in train.stops] == [(6, 3), (8, 22)]
    assert game.finances.cash == cash - STATION_PRICE


def test_a_month_grows_the_map_and_sums_up_what_changed_near_the_stations() -> None:
    game = make_game()
    game.build_station((6, 6))
    for cell in ((6, 7), (5, 6), (7, 6), (6, 5)):
        for _ in range(6):
            game.growth.build(Building(cell, BuildingKind.HOUSE))
    for row in range(3, 10):
        for col in (2, 3, 9, 10):
            game.growth.build(Building((row, col), BuildingKind.FARM))
    rng = np.random.default_rng(0)

    months = [game.month(rng, "Jan 1850") for _ in range(120)]

    assert any(month.changed for month in months)
    assert any(month.summary is not None for month in months)
    assert all(isinstance(x, Station) for x in game.constructions.at((6, 6)))


def test_a_station_costs_what_its_quote_says() -> None:
    game = make_game()
    quote = game.station_quote((5, 5))

    game.build_station((5, 5))

    assert quote.price is not None
    assert game.finances.cash == pytest.approx(1_000_000.0 - quote.price)


def test_a_station_quote_says_why_it_cant_go_where_a_station_stands() -> None:
    game = make_game()
    game.build_station((5, 5))

    quote = game.station_quote((5, 5))

    assert quote.price is None
    assert quote.problem


def test_an_empty_cell_has_nothing_to_clear() -> None:
    game = make_game()

    quote = game.clearing_quote((5, 5))

    assert quote.price is None
