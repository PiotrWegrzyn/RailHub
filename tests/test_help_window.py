import pytest

from railroads.catalogue import building_help, engine_help, good_help
from railroads.sim.clock import HISTORY_START
from railroads.sim.company import BOOK_SHARE
from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import FREIGHT_SHARE, WORKS_BONUSES, Good, Need, price_of
from railroads.sim.ladders import PASSENGERS_PER_POINT, POINTS
from railroads.sim.lots import Lots
from railroads.sim.ports import Tier
from railroads.sim.trains import ENGINES, Kind, car_size
from railroads.ui.engine_guide import FUELS_HELP, GUIDE, KINDS_HELP, STORIES
from railroads.ui.help_window import GOAL_HELP, GOODS_NOTE, MAP_HELP
from railroads.words import dollars


def row_of(kind: BuildingKind):
    return next(row for row in building_help() if row.kind == kind)


def test_the_help_lists_every_building_once() -> None:
    kinds = [row.kind for row in building_help()]

    assert sorted(kinds, key=lambda k: k.value) == sorted(BuildingKind, key=lambda k: k.value)


def test_the_help_gives_what_a_building_makes_and_wants_in_a_month() -> None:
    row = row_of(BuildingKind.WINERY)

    assert row.makes == ((Good.WINE, 1.8),)
    assert {need: amount for need, amount, _ in row.wants} == {
        Need.GRAPES: pytest.approx(14.4),
        Need.BARRELS: pytest.approx(3.6),
        Need.MATERIALS: pytest.approx(WORKS_BONUSES[BuildingKind.WINERY][Need.MATERIALS]),
    }


def test_the_help_says_when_a_need_begins() -> None:
    wants = {need: since for need, _, since in row_of(BuildingKind.HEADQUARTERS).wants}

    assert wants[Need.GUNS] == "era 2"
    assert wants[Need.TANKS] == "era 5"


@pytest.mark.parametrize(
    ("kind", "space", "since"),
    [
        (BuildingKind.HOUSE, 1, ""),
        (BuildingKind.ST_PETERS, 2, ""),
        (BuildingKind.FACTORY, 3, "1780"),
        (BuildingKind.AIRPORT, 6, "1920"),
        (BuildingKind.STEEL_MILL, 6, "era 2"),
    ],
)
def test_the_help_gives_travellers_space_and_when_it_opens(
    kind: BuildingKind, space: int, since: str
) -> None:
    points, value = POINTS[kind]

    row = row_of(kind)

    assert row.travellers == pytest.approx(PASSENGERS_PER_POINT[points] * value)
    assert (row.space, row.since) == (space, since)


def test_the_help_gives_the_market_price_and_freight_of_every_good() -> None:
    prices = {row.good: (row.price, row.freight) for row in good_help()}

    assert set(prices) == set(Good)
    assert prices[Good.INCENSE] == (
        pytest.approx(price_of(Good.INCENSE)),
        pytest.approx(price_of(Good.INCENSE) * FREIGHT_SHARE),
    )


def test_the_help_says_who_makes_and_wants_a_good() -> None:
    honey = next(row for row in good_help() if row.good == Good.HONEY)

    assert honey.made_by == ("beekeeper",)
    assert "house" in honey.wanted_by


def test_the_help_tables_are_worked_out_once() -> None:
    buildings, goods = building_help(), good_help()

    again = building_help(), good_help()

    assert again[0] is buildings
    assert again[1] is goods


def engine_row(name: str):
    return next(row for row in engine_help() if row.name == name)


def test_the_help_lists_every_engine_in_the_order_they_open() -> None:
    rows = engine_help()

    assert sorted(row.name for row in rows) == sorted(ENGINES)
    assert [row.engine.opens[1] for row in rows] == sorted(row.engine.opens[1] for row in rows)


def test_the_help_gives_the_supply_tile_level_that_opens_an_engine() -> None:
    row = engine_row("flying_scotsman")

    opened = row.opened_by

    assert opened == "coal supply level 21"


def test_the_help_says_which_demand_tile_level_opens_what_a_farm_takes() -> None:
    wants = {need: since for need, _, since in row_of(BuildingKind.FARM).wants}

    assert wants[Need.FUEL] == "oil and fuel demand 11"
    assert wants[Need.LIMESTONE] == "stone demand 3"


def test_the_map_help_names_the_prices_the_first_three_lots_cost() -> None:
    prices = [dollars(Lots(10.0, (0, 0), bought=bought).price()) for bought in range(3)]

    text = " ".join(MAP_HELP)

    assert all(price in text for price in prices)
    assert f"from the year {HISTORY_START}" in text


def test_the_goods_help_gives_freight_as_a_share_of_the_market_price_for_what_is_short() -> None:
    share = f"{FREIGHT_SHARE:.0%}"

    text = GOODS_NOTE

    assert f"{share} of its market price" in text
    assert "buildings take only what they are short of" in text


def test_the_goal_help_counts_stations_track_and_trains_at_the_book_share() -> None:
    share = f"{BOOK_SHARE:.0%}"

    text = GOAL_HELP[0]

    assert f"plus {share} of what your stations" in text


def test_the_help_gives_what_a_car_of_each_generation_holds_and_is_worth_full() -> None:
    coal = next(row for row in good_help() if row.good == Good.COAL)

    sizes, worths = coal.car_sizes, coal.full_cars

    assert sizes == tuple(car_size(Good.COAL, generation) for generation in range(1, 8))
    assert worths == tuple(pytest.approx(coal.price * size) for size in sizes)


def test_the_help_gives_no_car_of_cars_before_they_are_carried() -> None:
    cars = next(row for row in good_help() if row.good == Good.CARS)

    sizes = cars.car_sizes

    assert sizes[:3] == (0.0, 0.0, 0.0)
    assert sizes[3] > 0


@pytest.mark.parametrize(
    ("kind", "rarity"),
    [
        (BuildingKind.HOUSE, Tier.COMMON),
        (BuildingKind.TENEMENT, Tier.RARE),
        (BuildingKind.FLATS, Tier.EPIC),
        (BuildingKind.SKYSCRAPER, Tier.LEGENDARY),
        (BuildingKind.WINERY, Tier.RARE),
        (BuildingKind.JEWELLER, Tier.LEGENDARY),
    ],
)
def test_the_help_gives_the_rarity_of_a_building(kind: BuildingKind, rarity: Tier) -> None:
    row = row_of(kind)

    assert row.rarity == rarity


def test_every_engine_in_the_help_links_the_real_one_it_is() -> None:
    rows = engine_help()

    linked = {row.name for row in rows if row.origins}

    assert linked == set(ENGINES)


def test_every_engine_has_a_story_of_its_own_and_no_other_does() -> None:
    stories = set(STORIES.values())

    assert STORIES.keys() == ENGINES.keys()
    assert len(stories) == len(ENGINES)


@pytest.mark.parametrize("kind", Kind)
def test_the_help_says_what_every_kind_of_engine_is_for(kind: Kind) -> None:
    named = [name.lower() for name, _ in KINDS_HELP]

    assert kind.value in named


def test_the_help_says_what_running_on_every_fuel_is_like() -> None:
    fuels = {engine.fuel.value for engine in ENGINES.values()}

    named = " ".join(name.lower() for name, _ in FUELS_HELP)

    assert all(fuel in named for fuel in fuels)


def test_the_buy_screen_explains_in_short_every_kind_still_bought_after_the_pioneers() -> None:
    kinds = [kind.value.capitalize() for kind in Kind if kind != Kind.PIONEER]

    named = [name for name, _ in dict(GUIDE)["What each kind is for"]]

    assert named == kinds
