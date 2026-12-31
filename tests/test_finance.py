import pytest

from railroads.sim.constructions import Track, TrackWidth
from railroads.sim.finance import (
    ELECTRIC_TRACK_UPKEEP,
    ERA_PRICE_RISE,
    LEVEL_PRICES,
    PRICES_ERA,
    START_CASH,
    STATION_UPKEEP_SHARE,
    TRACK_PRICE,
    TRACK_WIDTH_FACTORS,
    WIRES_PRICE,
    Finances,
    level_price,
    station_upkeep,
    track_price,
    track_upkeep,
)
from railroads.sim.goods import Good
from railroads.sim.tilemap import Relief, Temperature, Terrain, Tile, Vegetation
from railroads.sim.track_rules import BRIDGES, Bridge, TrackBed
from railroads.words import dollars

DOUBLE = TRACK_WIDTH_FACTORS[TrackWidth.DOUBLE]
QUADRUPLE = TRACK_WIDTH_FACTORS[TrackWidth.QUADRUPLE]
FLAT = Tile(Terrain.LAND, Vegetation.GRASS, Temperature.NORMAL, 0, Relief.FLAT)
RIVER = Tile(Terrain.RIVER, Vegetation.GRASS, Temperature.NORMAL, 0, Relief.FLAT)


def test_the_books_keep_this_month_and_last_by_what_money_was_for() -> None:
    finances = Finances()
    finances.spend(15_000, "stations")
    finances.earn(200, "cargo")

    finances.close_month()
    finances.spend(100, "station upkeep")

    assert finances.cash == pytest.approx(START_CASH - 15_000 + 200 - 100)
    assert finances.last_month == {"stations": -15_000, "cargo": 200}
    assert finances.month == {"station upkeep": -100}


def test_the_books_add_up_the_goods_under_what_the_money_was_for() -> None:
    finances = Finances()
    finances.earn(200, "cargo", Good.COAL)
    finances.earn(50, "cargo", Good.WOOL)
    finances.spend(30, "coal")

    so_far = finances.so_far()
    finances.close_month(1901)

    assert so_far == {"cargo": 250, "coal": -30}
    assert finances.last_month == so_far


def test_a_good_earns_its_freight_fares_and_sales_in_the_year_they_came() -> None:
    finances = Finances()
    finances.close_month(1901)
    finances.earn(200, "cargo", Good.COAL)
    finances.earn(70, "owned buildings", Good.COAL)
    finances.earn(40, "passengers")
    finances.spend(30, "coal")
    finances.close_month(1902)
    finances.earn(5, "cargo", Good.COAL)

    earned = [finances.by_good(year) for year in (1901, 1902)]

    assert earned == [{Good.COAL: 270, Good.PASSENGERS: 40}, {Good.COAL: 5}]


def test_spending_past_the_cash_runs_into_debt_but_cannot_be_afforded() -> None:
    finances = Finances(cash=50)

    affordable = finances.can_afford(100)
    finances.spend(100, "station upkeep")

    assert not affordable
    assert finances.cash == -50


@pytest.mark.parametrize(("amount", "shown"), [(15000, "$15,000"), (-1200.4, "-$1,200"), (0, "$0")])
def test_money_shows_in_whole_dollars(amount: float, shown: str) -> None:
    assert dollars(amount) == shown


@pytest.mark.parametrize(
    ("piece", "tile", "price"),
    [
        (Track((0, 0), (0, 6)), FLAT, TRACK_PRICE),
        (Track((0, 0), (0, 6), TrackWidth.DOUBLE), FLAT, DOUBLE * TRACK_PRICE),
        (Track((0, 0), (0, 6), electric=True), FLAT, TRACK_PRICE + WIRES_PRICE),
        (
            Track((0, 0), (0, 6), TrackWidth.DOUBLE, electric=True),
            FLAT,
            DOUBLE * (TRACK_PRICE + WIRES_PRICE),
        ),
        (Track((0, 0), (0, 6), TrackWidth.QUADRUPLE), FLAT, QUADRUPLE * TRACK_PRICE),
        (
            Track((0, 0), (0, 6), TrackWidth.QUADRUPLE, electric=True),
            FLAT,
            QUADRUPLE * (TRACK_PRICE + WIRES_PRICE),
        ),
        (
            Track((0, 0), (0, 6), TrackWidth.DOUBLE, TrackBed.BRIDGE, bridge=Bridge.STONE),
            RIVER,
            DOUBLE * TRACK_PRICE * BRIDGES[Bridge.STONE].price_factor,
        ),
    ],
)
def test_double_track_costs_more_and_electric_track_more_again(
    piece: Track, tile: Tile, price: float
) -> None:
    assert track_price(piece, tile) == pytest.approx(price)


def test_each_cell_of_track_pays_upkeep_once_for_its_dearest_piece() -> None:
    pieces = [
        Track((0, 0), (0, 6)),
        Track((0, 1), (0, 6), TrackWidth.DOUBLE),
        Track((0, 1), (2, 8)),
        Track((0, 2), (0, 6), TrackWidth.DOUBLE, electric=True),
    ]

    upkeep = track_upkeep(pieces)

    assert upkeep == pytest.approx(2 + 4 + 2 * 2 + 2 * ELECTRIC_TRACK_UPKEEP)


def test_what_the_player_cant_pay_for_says_its_price_and_the_cash() -> None:
    finances = Finances(cash=1_000.0)

    short = finances.short_of(2_500.0, "This track")

    assert short == "This track costs $2,500; you have $1,000."


def test_nothing_is_short_of_what_the_cash_covers() -> None:
    finances = Finances(cash=1_000.0)

    short = finances.short_of(1_000.0, "This track")

    assert short is None


def test_a_station_keeps_for_a_share_of_its_last_level_at_this_era_price() -> None:
    later = PRICES_ERA + 2

    upkeep = station_upkeep(3, later)

    price = LEVEL_PRICES[1] * (1 + ERA_PRICE_RISE) ** 2
    assert level_price(3, later) == pytest.approx(price)
    assert upkeep * 12 == pytest.approx(STATION_UPKEEP_SHARE * price)
