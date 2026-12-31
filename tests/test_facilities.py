import pytest

from builders import joined_stations, make_game
from railroads.sim.constructions import Building, BuildingKind
from railroads.sim.demolition import bulldoze
from railroads.sim.facilities import (
    DELIVERED_SHARE,
    PRICE_MONTHS,
    USES,
    Facility,
    monthly_cost,
)
from railroads.sim.game import Game
from railroads.sim.goods import Good, Need
from railroads.sim.growth import Growth
from railroads.sim.railway import Railway
from railroads.sim.routes import add_facility

STATION = (6, 3)
BESIDE = (5, 3)
ON_THE_LINE = (6, 4)
COAL = USES[Facility.ENGINE_SHED][1]


def _with_shed() -> tuple[Growth, Railway]:
    growth, railway = joined_stations()
    add_facility(growth, STATION, Facility.ENGINE_SHED, BESIDE)
    return growth, railway


def _raised_game() -> Game:
    game = make_game(10_000_000.0)
    game.build_station(STATION)
    game.railway.upgrade(STATION)
    game.railway.upgrade(STATION)
    return game


@pytest.mark.parametrize("held", [0.0, 20.0, COAL, COAL + 30.0])
def test_what_the_station_holds_costs_the_delivered_share(held: float) -> None:
    taken = min(held, COAL)

    cost = monthly_cost(Facility.ENGINE_SHED, held, 10.0)

    assert cost == pytest.approx((taken * DELIVERED_SHARE + COAL - taken) * 10.0)


def test_a_facility_takes_what_the_station_holds_and_pays_less_for_it() -> None:
    _, railway = _with_shed()
    railway.station_goods(STATION).stockpile[Good.COAL] = 10.0

    railway.turn_month({})

    spent = -railway.finances.month["station facilities"]
    price = railway.market_price(Good.COAL)
    assert spent == pytest.approx((10.0 * DELIVERED_SHARE + COAL - 10.0) * price)
    assert railway.station_goods(STATION).held(Good.COAL) == pytest.approx(0.0)


def test_an_engine_shed_fills_its_cell_taking_the_buildings_there_down() -> None:
    growth, railway = joined_stations()
    growth.build(Building(BESIDE, BuildingKind.HOUSE))

    add_facility(growth, STATION, Facility.ENGINE_SHED, BESIDE)

    assert growth.constructions.buildings_at(BESIDE) == []
    assert growth.constructions.space_left(BESIDE) == 0
    assert railway.facilities_at(STATION) == {Facility.ENGINE_SHED}


def test_an_engine_shed_needs_the_station_raised_to_level_3() -> None:
    game = make_game(10_000_000.0)
    game.build_station(STATION)
    early = game.add_facility(STATION, Facility.ENGINE_SHED, BESIDE)
    game.railway.upgrade(STATION)
    game.railway.upgrade(STATION)

    late = game.add_facility(STATION, Facility.ENGINE_SHED, BESIDE)

    assert (early.ok, late.ok) == (False, True)


@pytest.mark.parametrize(
    ("cell", "ok"), [(BESIDE, True), ((4, 3), True), ((3, 3), False), (STATION, False)]
)
def test_an_engine_shed_stands_up_to_two_cells_from_its_station(
    cell: tuple[int, int], ok: bool
) -> None:
    game = _raised_game()

    done = game.add_facility(STATION, Facility.ENGINE_SHED, cell)

    assert done.ok is ok


def test_a_station_has_one_facility_of_each_kind() -> None:
    game = _raised_game()
    game.add_facility(STATION, Facility.ENGINE_SHED, BESIDE)

    again = game.add_facility(STATION, Facility.ENGINE_SHED, (7, 3))

    assert again.ok is False


@pytest.mark.parametrize("facility", [Facility.POST_OFFICE, Facility.CATTLE_PENS])
def test_the_other_facilities_go_in_the_station_itself_and_not_on_the_map(
    facility: Facility,
) -> None:
    game = _raised_game()

    placed = game.add_facility(STATION, facility, BESIDE)
    put_up = game.railway.put_up(STATION, facility)

    assert (placed.ok, put_up) == (False, True)
    assert game.constructions.at(BESIDE) == ()
    assert game.railway.facilities_at(STATION) == {facility}


def test_putting_a_facility_up_costs_a_year_of_what_it_uses_at_the_market_price() -> None:
    _, railway = joined_stations()
    cash = railway.finances.cash
    good, amount = USES[Facility.POST_OFFICE]

    railway.put_up(STATION, Facility.POST_OFFICE)

    assert cash - railway.finances.cash == pytest.approx(
        PRICE_MONTHS * amount * railway.market_price(good)
    )


def test_a_facility_is_not_put_up_without_the_cash_for_it() -> None:
    _, railway = joined_stations()
    railway.finances.cash = railway.facility_price(Facility.POST_OFFICE) - 1.0

    put_up = railway.put_up(STATION, Facility.POST_OFFICE)

    assert put_up is False
    assert railway.facilities_at(STATION) == set()


def test_closing_a_facility_in_the_station_stops_its_cost() -> None:
    _, railway = joined_stations()
    railway.put_up(STATION, Facility.POST_OFFICE)

    railway.close_facility(STATION, Facility.POST_OFFICE)
    railway.turn_month({})

    assert railway.finances.month["station facilities"] == 0.0


def test_bulldozing_a_station_takes_its_facilities_down() -> None:
    growth, railway = _with_shed()

    bulldoze(growth, STATION)

    assert growth.constructions.annex_at(BESIDE) is None
    assert railway.facilities_at(STATION) == set()


def test_a_station_wants_what_its_facilities_will_use_beyond_what_it_holds() -> None:
    growth, railway = _with_shed()
    growth.trade_goods()
    railway.station_goods(STATION).stockpile[Good.COAL] = 10.0

    short = growth.station_trade.short_of(STATION)

    assert short[Need.COAL] == pytest.approx(COAL - 10.0)


def test_a_post_office_makes_mail_delivered_there_pay_half_as_much_again() -> None:
    _, railway = joined_stations()
    railway.put_up(STATION, Facility.POST_OFFICE)

    factors = (railway.facility_pay(STATION, Good.MAIL), railway.facility_pay(STATION, Good.COAL))

    assert factors == (pytest.approx(1.5), 1.0)


def test_no_station_or_platform_goes_up_on_an_engine_shed() -> None:
    game = _raised_game()
    for _ in range(2):
        game.railway.upgrade(STATION)
    assert game.add_facility(STATION, Facility.ENGINE_SHED, BESIDE).ok

    quote = game.station_quote(BESIDE)
    platform = game.platform_quote(BESIDE)
    station = game.build_station(BESIDE)
    added = game.add_platform(STATION, BESIDE)

    assert quote.price is None
    assert platform.price is None
    assert not station.ok
    assert not added.ok


def test_a_facility_pays_in_full_for_what_is_kept_for_the_players_trains() -> None:
    _, railway = _with_shed()
    railway.station_goods(STATION).reserve(Good.COAL, COAL)

    railway.turn_month({})

    spent = -railway.finances.month["station facilities"]
    assert spent == pytest.approx(COAL * railway.market_price(Good.COAL))
    assert railway.station_goods(STATION).held(Good.COAL) == pytest.approx(COAL)


def test_a_station_built_where_one_was_bulldozed_starts_from_level_1() -> None:
    game = _raised_game()
    game.railway.add_storage(STATION)
    game.bulldoze(STATION)

    game.build_station(STATION)

    assert game.railway.level(STATION) == 1
    assert game.railway.station_goods(STATION).storage == 0
