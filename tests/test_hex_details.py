from dataclasses import replace

import numpy as np
import pytest

from builders import boards_with, flat_map
from railroads.sim.constructions import Building, BuildingKind, Constructions, Station
from railroads.sim.game import Game
from railroads.sim.goods import HOME_MUSTS, RECIPES, WORK_MADE, Good, Need
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.growth import Growth
from railroads.sim.ladders import GrowthRule
from railroads.sim.ledger import Takings
from railroads.sim.ownership import HOLD_MONTHS
from railroads.sim.points import Points
from railroads.sim.ports import Port, Slot, Tier
from railroads.sim.tilemap import Terrain, TileMap
from railroads.sim.tiles import Tile, activate
from railroads.sim.trade import Satisfaction
from railroads.sim.yearly import bonus_of
from railroads.ui import hex_rows
from railroads.ui.biomes import biome_of
from railroads.ui.hex_details import recipe_notes
from railroads.ui.hex_rows import (
    ROUND_BATCH,
    BuildingRow,
    Flow,
    HexDetails,
    Part,
    batch_of,
    describe,
    mood_text,
    recently_described,
    recipe_formulas,
    recipe_rows,
    result_lines,
    satisfied_text,
    sell_lots,
    share_lines,
)


def make_map() -> TileMap:
    grid = HexGrid(rows=10, cols=10, km_per_cell=2.0)
    terrain = np.full(grid.shape, Terrain.LAND, dtype=np.uint8)
    terrain[:, 0] = Terrain.SEA
    return flat_map(grid=grid, terrain=terrain)


def test_details_list_each_kind_of_building_with_what_it_makes_needs_and_traded() -> None:
    constructions = Constructions(make_map())
    for _ in range(3):
        constructions.build(Building((5, 5), BuildingKind.HOUSE))
    constructions.build(Building((5, 4), BuildingKind.FARM))
    constructions.build(Station((5, 6)))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))

    details = describe(growth, (5, 5))
    farm = describe(growth, (5, 4)).buildings[0]
    (house,) = details.buildings
    got = {flow.good: (flow.done, flow.wanted) for flow in house.got}
    bonus_got = {flow.good: (flow.done, flow.wanted) for flow in house.bonus_got}

    assert house.name == "house"
    assert house.count == 3
    assert house.needs == [
        (need, pytest.approx(3 * amount)) for need, amount in HOME_MUSTS[BuildingKind.HOUSE].items()
    ]
    assert dict(house.bonus) == {
        need: pytest.approx(3 * amount)
        for need, amount in {
            **HOME_MUSTS[BuildingKind.HOUSE],
            **bonus_of(BuildingKind.HOUSE, 1850),
        }.items()
    }
    food = 3 * HOME_MUSTS[BuildingKind.HOUSE][Need.FOOD]
    heating = 3 * HOME_MUSTS[BuildingKind.HOUSE][Need.HEATING]
    assert got[Need.FOOD] == (pytest.approx(10 * 13 / 21), food)
    assert bonus_got[Need.FOOD] == (0.0, food)
    assert got[Need.HEATING] == (0.0, heating)
    assert bonus_got[Need.ALCOHOL] == (
        0.0,
        pytest.approx(3 * bonus_of(BuildingKind.HOUSE, 1850)[Need.ALCOHOL]),
    )
    assert house.satisfaction == "short"
    assert farm.makes == [(Good.WHEAT, 10)]
    assert [(flow.good, flow.done, flow.wanted) for flow in farm.gave] == [
        (Good.WHEAT, pytest.approx(10 * 13 / 21), 10.0)
    ]
    assert ("population", 3, 3) in details.points
    assert ("food", 0, 1) in details.points


def test_details_of_an_empty_cell_show_its_land_and_nearby_points() -> None:
    constructions = Constructions(make_map())
    constructions.build(Station((5, 6)))
    growth = Growth(constructions)

    details = describe(growth, (5, 6))

    assert details.buildings == []
    assert details.others == ["station"]
    assert details.satisfaction == "nothing trades here"
    assert details.title == biome_of(constructions.tile_map.tile((5, 6))).name.capitalize()
    assert details.cell == (5, 6)


def test_a_tenement_must_have_half_of_each_need_a_home_must_meet_and_takes_the_rest_as_bonus() -> (
    None
):
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.TENEMENT))
    growth = Growth(constructions)

    details = describe(growth, (5, 5))

    tenement = details.buildings[0]
    musts = HOME_MUSTS[BuildingKind.TENEMENT]
    assert tenement.needs == list(musts.items())
    assert dict(tenement.bonus) == {**musts, **bonus_of(BuildingKind.TENEMENT, 1850)}
    assert {flow.good for flow in tenement.got} == set(musts)
    assert {flow.good for flow in tenement.bonus_got} == {
        *musts,
        *bonus_of(BuildingKind.TENEMENT, 1850),
    }
    assert all(flow.done == 0.0 for flow in [*tenement.got, *tenement.bonus_got])


def test_a_factory_without_planks_makes_none_of_the_most_it_could() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.FACTORY))
    growth = Growth(constructions)

    details = describe(growth, (5, 5))

    assert details.buildings[0].gave == [Flow(Good.GOODS, 0.0, 10.0)]


def test_a_building_shows_how_satisfied_it_is_as_a_percentage() -> None:
    row = BuildingRow("house", 1, [], [], [], [], [], [], "thriving", percent=1.22)
    quiet = BuildingRow("house", 1, [], [], [], [], [], [], "-")

    text, none = mood_text(row), mood_text(quiet)

    assert text == "122%"
    assert none == "-"


def test_a_building_told_of_without_a_bar_says_what_its_share_is_of() -> None:
    row = BuildingRow("hotel", 1, [], [], [], [], [], [], "short", percent=0.05)
    quiet = BuildingRow("hotel", 1, [], [], [], [], [], [], "-")

    texts = [satisfied_text(row), satisfied_text(quiet)]

    assert texts == ["5% satisfied", "-"]


def traded_growth() -> Growth:
    game = Game(Constructions(make_map()))
    game.finances.cash = 1_000_000.0
    for _ in range(3):
        game.growth.build(Building((5, 5), BuildingKind.HOUSE))
    game.growth.build(Building((5, 5), BuildingKind.BAKERY))
    game.growth.build(Building((5, 4), BuildingKind.FARM))
    game.growth.build(Building((4, 6), BuildingKind.FARM))
    game.build_station((5, 6))
    game.build_station((5, 2))
    game.lay_track((5, 6), (5, 2))
    rng = np.random.default_rng(3)
    for _ in range(3):
        game.month(rng)
    return game.growth


def test_a_cell_alone_is_described_as_the_whole_map_has_it() -> None:
    growth = traded_growth()
    cells = [(row, col) for row in range(10) for col in range(10)]

    described = {cell: describe(growth, cell, growth.satisfaction()) for cell in cells}

    trade = growth.last_trade
    assert trade is not None
    rated = 0
    for cell, details in described.items():
        assert details == describe(growth, cell)
        whole_map = [
            (kind.value, int(growth.points(kind)[cell]), int(growth.nearby(kind)[cell]))
            for kind in Points
            if growth.nearby(kind)[cell]
        ]
        assert details.points == whole_map
        position = int(np.searchsorted(trade.cells, cell[0] * 10 + cell[1]))
        for row in details.buildings:
            if row.percent is None:
                continue
            rated += 1
            assert row.kind is not None
            assert row.percent == float(trade.share((row.kind,))[position])
            level = Satisfaction(int(trade.levels((row.kind,))[position]))
            assert row.satisfaction == level.name.lower()
    assert rated >= 3


def test_cells_described_by_turns_are_each_worked_out_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    growth = traded_growth()
    worked: list[Cell] = []
    plain = hex_rows.describe

    def counted(growth: Growth, cell: Cell, satisfaction: object = None) -> HexDetails:
        worked.append(cell)
        return plain(growth, cell)

    monkeypatch.setattr(hex_rows, "describe", counted)

    for _ in range(3):
        recently_described(growth, (5, 5))
        recently_described(growth, (5, 4))

    assert worked == [(5, 5), (5, 4)]


def test_a_bakery_must_get_wheat_and_shows_refined_sugar_cocoa_and_building_materials_as_bonuses() -> (
    None
):
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.BAKERY))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))

    (bakery,) = describe(growth, (5, 5)).buildings

    assert [flow.good for flow in bakery.got] == [Need.WHEAT]
    assert {flow.good for flow in bakery.bonus_got} == {
        Need.REFINED_SUGAR,
        Need.COCOA,
        Need.MATERIALS,
    }


def test_details_say_what_the_player_owns_without_a_gold_dollar_below_control() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 4), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))
    growth.owners.own((5, 4), BuildingKind.FARM, 300)

    others = describe(growth, (5, 4)).others

    assert others == ["The Trains Corp owns here: 300 shares of the farms."]


def test_details_say_a_gold_dollar_marks_a_building_the_player_controls() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 4), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))
    growth.owners.own((5, 4), BuildingKind.FARM, 600)

    others = describe(growth, (5, 4)).others

    assert others == [
        (
            "The Trains Corp owns here: 600 shares of the farms, which you control. "
            "A gold dollar hangs over what it controls."
        )
    ]


def test_a_controlled_farms_card_shows_its_goods_reserved_for_the_players_trains() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 4), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))
    growth.owners.own((5, 4), BuildingKind.FARM)
    growth.owners.reserve((5, 4), BuildingKind.FARM, True)

    (farm,) = describe(growth, (5, 4)).buildings

    assert farm.reserved


def farms_row(**fields: object) -> BuildingRow:
    row = BuildingRow("farm", 3, [], [], [], [], [], [], "content", BuildingKind.FARM)
    return replace(row, **fields)


def test_the_shares_window_shows_every_share_the_players_and_those_they_may_sell_now() -> None:
    row = farms_row(owned=300, price=4320.0, sellable=100, sell_from=1862, total=3000)

    lines = {label: value for label, value, _ in share_lines(row)}

    assert lines["In all (3 x 1,000)"] == "3,000"
    assert lines["Yours"] == "300 (10% of what they make)"
    assert lines["Can sell now"] == "100"
    assert lines["Sellable from 1862"] == "200"
    assert lines["Price of 100"] == "$4,320"


def test_results_show_last_year_and_the_forecast_and_a_dash_before_a_whole_year() -> None:
    row = farms_row(total=3000, forecast=Takings(4300.0, 430.0, 80.0))

    lines = {label: (last, forecast) for label, last, forecast, _ in result_lines(row)}

    assert lines["All 3 farms: sold"] == ("-", "$4,300")
    assert lines["Yours: sold to stations"] == ("-", "$430")
    assert lines["Yours in all"] == ("-", "$510")


def test_the_shares_window_says_how_many_years_shares_are_held_before_they_can_be_sold() -> None:
    row = farms_row(owned=100, total=3000)

    tips = {label: tip for label, _, tip in share_lines(row)}

    assert tips["Can sell now"] == f"Shares bought can be sold {HOLD_MONTHS // 12} years later"


@pytest.mark.parametrize(
    ("sellable", "lots"), [(0, [0]), (50, [50]), (300, [100, 200]), (700, [100, 200, 600])]
)
def test_the_sell_buttons_offer_each_lot_the_player_may_sell_or_just_what_they_may(
    sellable: int, lots: list[int]
) -> None:
    offered = sell_lots(sellable)

    assert offered == lots


@pytest.mark.parametrize(("owned", "control"), [(500, "from 600 shares"), (600, "yours")])
def test_the_shares_window_says_from_how_many_shares_the_player_controls_the_buildings(
    owned: int, control: str
) -> None:
    row = farms_row(owned=owned, price=4320.0, total=1000)

    lines = {label: value for label, value, _ in share_lines(row)}

    assert lines["Control"] == control


def test_a_port_shows_only_the_goods_it_gives_itself() -> None:
    constructions = Constructions(make_map())
    for cell in ((2, 1), (7, 1)):
        constructions.build(Building(cell, BuildingKind.PORT))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))

    (port,) = describe(growth, (2, 1)).buildings

    assert {flow.good for flow in port.gave} == set(growth.ports.gives_at((2, 1)))


def test_a_farm_says_whom_it_handed_its_wheat_to() -> None:
    constructions = Constructions(make_map())
    for _ in range(3):
        constructions.build(Building((5, 5), BuildingKind.HOUSE))
    constructions.build(Building((5, 4), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))

    handed = describe(growth, (5, 4)).handed

    assert handed[0] == (Good.WHEAT, "house x3 at 5, 5", pytest.approx(10 * 13 / 21))


def test_a_building_shows_the_work_it_made_by_how_satisfied_it_is_and_a_home_none() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.HOUSE))
    constructions.build(Building((5, 4), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))

    [farm] = describe(growth, (5, 4)).buildings
    [house] = describe(growth, (5, 5)).buildings

    assert farm.work is not None and farm.percent is not None
    assert 0 < farm.percent < 1
    assert farm.work.wanted == WORK_MADE[BuildingKind.FARM]
    assert farm.work.done == pytest.approx(farm.percent * farm.work.wanted)
    assert house.work is None


def test_a_farm_says_it_handed_wheat_to_a_port_taking_it() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 1), BuildingKind.PORT))
    constructions.build(Building((5, 2), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=False, ladders=()))
    growth.ports.at[(5, 1)] = Port([Slot(Good.WHEAT, Tier.COMMON, False)])
    growth.trade_goods()

    handed = describe(growth, (5, 2)).handed

    assert [(good, to) for good, to, _ in handed] == [(Good.WHEAT, "port at 5, 1")]


def test_a_works_card_pairs_each_recipes_inputs_with_what_they_make_the_one_made_first_on_top() -> (
    None
):
    recipe = RECIPES[BuildingKind.TEXTILE_MILL]
    assert recipe.other is not None

    rows = recipe_rows(BuildingKind.TEXTILE_MILL, 1850, 1, [], [])

    pairs = [([part.good for part in row.inputs], row.outputs[0].good) for row in rows]
    assert pairs == [
        (list(recipe.other.per_unit), recipe.other.makes),
        (list(recipe.per_unit), recipe.makes),
    ]


def test_a_recipe_takes_what_it_got_and_held_and_says_what_it_made_that_nobody_took() -> None:
    got = [Flow(Need.WHEAT, 2.0, 10.0)]
    gave = [Flow(Good.BREAD, 0.0, 30.0)]

    row = recipe_rows(
        BuildingKind.BAKERY, 1850, 1, got, gave, unsold={Good.BREAD: 6.0}, stock={Need.WHEAT: 4.0}
    )[0]

    wheat, bread = row.inputs[0], row.outputs[0]
    assert (wheat.flow, wheat.held) == (got[0], 4.0)
    assert (bread.flow, bread.made) == (gave[0], 6.0)
    assert recipe_notes(row.inputs, row.outputs) == [
        "Nobody near took its bread last month: it made 6, none was taken."
    ]


def test_a_recipe_names_every_input_it_got_none_of_when_it_made_nothing() -> None:
    inputs = [
        Part(Need.IRON, 150.0, Flow(Need.IRON, 0.0, 150.0)),
        Part(Need.COAL, 300.0, Flow(Need.COAL, 0.0, 300.0)),
    ]
    outputs = [Part(Good.STEEL, 120.0, Flow(Good.STEEL, 0.0, 120.0))]

    notes = recipe_notes(inputs, outputs)

    assert notes == ["No iron ore or coal came last month, so it made no steel."]


def test_written_out_recipes_take_whole_amounts_where_few_units_allow_or_count_ten() -> None:
    thirds, quarters, awkward = batch_of([1 / 3]), batch_of([1.25, 2.5]), batch_of([0.41])

    assert (thirds, quarters, awkward) == (3, 4, ROUND_BATCH)


def test_each_bonus_good_makes_its_share_more_and_all_of_them_together_the_most_more() -> None:
    recipe = RECIPES[BuildingKind.BAKERY]
    bonuses = len(recipe.boosts)

    formulas = recipe_formulas(BuildingKind.BAKERY, 1900)[0]

    base, *each, every = (formula.outputs[0][0] for formula in formulas)
    assert len(each) == bonuses
    assert each == pytest.approx([base * (1 + recipe.boost_most / bonuses)] * bonuses)
    assert every == pytest.approx(base * (1 + recipe.boost_most))
    assert all(formula.inputs[0] == formulas[0].inputs[0] for formula in formulas)


@pytest.mark.parametrize(("year", "coming"), [(1900, True), (2000, False)])
def test_a_steel_mills_gas_recipe_shows_greyed_with_what_opens_it_until_it_opens(
    year: int, coming: bool
) -> None:
    activate(None)

    formulas = recipe_formulas(BuildingKind.STEEL_MILL, year)[0]

    (gas,) = [formula for formula in formulas if Need.GAS in (need for _, need in formula.inputs)]

    assert gas.coming == coming
    assert ("from oil and fuel demand 13" in gas.note) == coming


def test_a_homes_card_weighs_each_need_it_must_have_and_says_how_its_satisfaction_came_about() -> (
    None
):
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.HOUSE))
    constructions.build(Building((5, 4), BuildingKind.FARM))
    constructions.build(Station((5, 6)))
    growth = Growth(constructions, GrowthRule(trades=True, ladders=()))

    (house,) = describe(growth, (5, 5)).buildings

    assert sum(house.weights.values()) == pytest.approx(1.0)
    assert max(house.weights, key=house.weights.__getitem__) == Need.FOOD
    assert all(f"{need.value} " in house.explained for need in house.weights)
    assert house.explained.endswith(f"Satisfied {house.percent:.0%}.")


def test_st_peters_card_says_it_is_always_satisfied_by_a_miracle() -> None:
    row = BuildingRow(
        "St. Peter's Basilica", 1, [], [], [], [], [], [], "content", BuildingKind.ST_PETERS
    )

    assert mood_text(row) == hex_rows.MIRACLE_MOOD


def test_a_cells_points_count_every_kind_its_buildings_give() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.REFINERY))
    growth = Growth(constructions, GrowthRule(trades=False, ladders=()))

    points = {name: (here, nearby) for name, here, nearby in describe(growth, (5, 5)).points}

    assert points[Points.HEAVY.value][0] == points[Points.HEAVY.value][1] > 0


def test_a_building_just_moved_beside_another_says_nothing_of_a_month_it_was_not_there() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.HOUSE))
    constructions.build(Building((2, 2), BuildingKind.BAKERY))
    growth = Growth(constructions, GrowthRule(trades=False, ladders=()))
    growth.trade_goods()

    growth.build(Building((5, 5), BuildingKind.BAKERY))
    bakery = next(row for row in describe(growth, (5, 5)).buildings if row.name == "bakery")

    assert (bakery.percent, bakery.explained) == (None, "")


def test_homes_moved_in_beside_another_leave_what_it_got_and_wanted_as_it_was() -> None:
    constructions = Constructions(make_map())
    constructions.build(Building((5, 5), BuildingKind.HOUSE))
    constructions.build(Building((5, 4), BuildingKind.FARM))
    growth = Growth(constructions, GrowthRule(trades=False, ladders=()))
    growth.trade_goods()
    (alone,) = describe(growth, (5, 5)).buildings

    growth.build(Building((5, 5), BuildingKind.HOUSE))
    (joined,) = describe(growth, (5, 5)).buildings

    assert joined.got == alone.got
    assert joined.explained == alone.explained


def test_a_recipes_amounts_before_any_trade_are_what_the_works_then_wants_and_makes() -> None:
    growth = Growth(Constructions(make_map()), GrowthRule(trades=False, ladders=()), 1950)
    activate(boards_with(made={Tile.OIL: 3.0}, wanted={Tile.OIL: 2.0}))
    growth.build(Building((5, 5), BuildingKind.REFINERY))
    (before,) = describe(growth, (5, 5)).buildings

    growth.trade_goods()
    (after,) = describe(growth, (5, 5)).buildings

    told = [part.amount for part in [*before.recipes[0].inputs, *before.recipes[0].outputs]]
    traded = [part.flow for part in [*after.recipes[0].inputs, *after.recipes[0].outputs]]
    assert told == pytest.approx([flow.wanted for flow in traded if flow is not None])
