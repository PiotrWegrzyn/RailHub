import pickle
import re
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from imgui_bundle import imgui
from test_app_frame import context, frame, shell_frame

from railroads.land import buy_lot_steps
from railroads.saves import SavedGame, Saves
from railroads.sim.clock import END_YEAR
from railroads.sim.company import BANKRUPT_MONTHS
from railroads.sim.constructions import Building, BuildingKind, TrackWidth
from railroads.sim.demolition import DEMOLITION_PER_POINT
from railroads.sim.finance import START_CASH, TRACK_PRICE
from railroads.sim.game import Game
from railroads.sim.goods import FREIGHT_SHARE, MIX_MOST, Good, Mix, freight_of
from railroads.sim.ownership import CONTROL, HOLD_MONTHS
from railroads.sim.points import Points
from railroads.sim.reach import LOCAL_REACH
from railroads.sim.schedules import Schedule
from railroads.sim.steps import finish
from railroads.sim.tilemap import LAYERS
from railroads.sim.tiles import Board, activate
from railroads.sim.trade import BONUS_PER_GOOD
from railroads.sim.trains import ENGINES, FIRST_ENGINE, Cargo, Stop, Train
from railroads.tutorial.game import make_tutorial
from railroads.tutorial.place import (
    ASHFORD,
    ASHFORD_STATION,
    BREWERY,
    BROOKBY_STATION,
    BUILDINGS,
    COALBROOK_STATION,
    ELMWOOD_STATION,
    FURNITURE_WORKS,
    MAP_COLS,
    MAP_ROWS,
    SAWMILLS,
    SHOWN_FARM,
    SHOWN_ORCHARD,
)
from railroads.tutorial.steps import (
    CHAPTERS,
    CONTROL_LOT,
    DONE_SECONDS,
    SCHEDULES_TAB,
    SHORT_ENGINE,
    STEPS,
    SUGGESTED,
    Seen,
    Step,
    Tutorial,
    here,
)
from railroads.ui import spotlight
from railroads.ui.app import App, Shell
from railroads.ui.build_menu import Tool
from railroads.ui.main_menu import TutorialChoice
from railroads.ui.map_view import FLIGHT_MOST, Lens
from railroads.words import dollars

__all__ = ["context"]

NOTHING_SEEN = Seen()
# How many moves the trains' running is taken in a month.
TRAIN_STEPS = 50


def step(title: str) -> Step:
    return next(step for step in STEPS if step.title == title)


def built(saved: SavedGame) -> list[tuple[tuple[int, int], str]]:
    return sorted(
        (building.cell, building.kind.value)
        for building in saved.game.constructions
        if isinstance(building, Building)
    )


def with_stations() -> Game:
    game = make_tutorial().game
    game.build_station(ASHFORD_STATION)
    game.build_station(BROOKBY_STATION)
    return game


def with_line() -> Game:
    game = with_stations()
    game.lay_track(ASHFORD_STATION, BROOKBY_STATION)
    return game


def with_schedule(cars: list[Cargo] | None = None, back: list[Cargo] | None = None) -> Game:
    """A line with a schedule: without stops, or between the towns with these cars."""
    game = with_line()
    schedule = game.railway.schedules.new()
    if cars is not None:
        schedule.stops[:] = [
            Stop(ASHFORD_STATION, list(cars)),
            Stop(BROOKBY_STATION, list(back or [])),
        ]
        game.railway.schedules.settle(schedule, replan=True)
    return game


def with_train(cars: list[Cargo], back: list[Cargo] | None = None) -> Game:
    game = with_line()
    train = game.railway.buy()
    assert train is not None
    routed(
        game, train, [Stop(ASHFORD_STATION, list(cars)), Stop(BROOKBY_STATION, list(back or []))]
    )
    return game


def routed(game: Game, train: Train, stops: list[Stop]) -> Schedule:
    schedules = game.railway.schedules
    schedule = schedules.of(train)
    assert schedule is not None
    schedule.stops[:] = stops
    schedules.settle(schedule, replan=True)
    return schedule


def lay_coal_line(game: Game) -> None:
    game.build_station(COALBROOK_STATION)
    game.lay_track(COALBROOK_STATION, BROOKBY_STATION)


def coal_train(game: Game) -> None:
    schedules = game.railway.schedules
    schedule = schedules.new()
    schedule.stops[:] = [Stop(COALBROOK_STATION, [Good.COAL] * 2), Stop(BROOKBY_STATION)]
    schedules.settle(schedule, replan=True)
    game.railway.buy(schedule=schedule)


def with_coal_line() -> SavedGame:
    """The Trains chapter with the mines' station joined to Brookby's."""
    saved = make_tutorial(2)
    saved.game.finances.cash = 1_000_000.0
    lay_coal_line(saved.game)
    return saved


def with_coal_train() -> SavedGame:
    saved = with_coal_line()
    coal_train(saved.game)
    return saved


def lay_forest_line(game: Game) -> None:
    game.build_station(ELMWOOD_STATION)
    game.lay_track(ELMWOOD_STATION, BROOKBY_STATION)


def planks_train(game: Game) -> None:
    schedules = game.railway.schedules
    schedule = schedules.new()
    schedule.stops[:] = [Stop(ELMWOOD_STATION, [Good.PLANKS]), Stop(ASHFORD_STATION)]
    schedule.stops[0].wait_for_load = True
    schedules.settle(schedule, replan=True)
    game.railway.buy(schedule=schedule)


def furniture_car(game: Game) -> None:
    schedules = game.railway.schedules
    schedule = schedules.all[0]
    schedule.stops[0].cars.append(Good.FURNITURE)
    schedules.settle(schedule, replan=True)


def with_forest_line() -> SavedGame:
    """The Works chapter with the station by the sawmills joined to Brookby's."""
    saved = make_tutorial(3)
    saved.game.finances.cash = 1_000_000.0
    lay_forest_line(saved.game)
    return saved


def with_planks_train() -> SavedGame:
    saved = with_forest_line()
    planks_train(saved.game)
    return saved


def run_until(saved: SavedGame, done, months: int = 8) -> float:
    """Runs the trains until this is so, at most for so many months, and returns how many it
    took."""
    moves = 300
    for move in range(months * moves):
        if done():
            return move / moves
        saved.game.time_passed(1 / moves)
        if move % moves == moves - 1:
            saved.game.month(saved.rng)
    raise AssertionError(f"Not within {months} months")


def test_the_tutorial_starts_with_the_same_land_and_buildings_every_time() -> None:
    first = make_tutorial()

    second = make_tutorial()
    differing = [
        layer
        for layer in LAYERS
        if not np.array_equal(
            getattr(first.game.tile_map, layer), getattr(second.game.tile_map, layer)
        )
    ]

    assert built(first) == built(second)
    assert differing == []
    assert first.game.finances.cash == second.game.finances.cash
    assert first.game.lots is not None and second.game.lots is not None
    assert first.game.lots.offers == second.game.lots.offers


def test_the_tutorial_starts_with_the_buildings_drawn_for_it_and_nothing_grown() -> None:
    drawn = sorted((cell, kind.value) for cell, kinds in BUILDINGS.items() for kind in kinds)

    saved = make_tutorial()

    assert built(saved) == drawn
    assert saved.game.tile_map.grid.shape == (MAP_ROWS, MAP_COLS)
    assert saved.game.growth.year == 1850


def test_the_tutorial_plays_its_first_year_the_same_every_time() -> None:
    first, second = make_tutorial(), make_tutorial()

    for saved in (first, second):
        activate(saved.game.railway.tiles)
        for _ in range(12):
            saved.game.month(saved.rng)

    assert built(first) == built(second)


def test_the_line_between_the_towns_crosses_only_flat_open_land() -> None:
    game = with_stations()
    cash = game.finances.cash
    laid = BROOKBY_STATION[1] - ASHFORD_STATION[1] - 1

    done = game.lay_track(ASHFORD_STATION, BROOKBY_STATION)

    assert done.ok
    assert cash - game.finances.cash == pytest.approx(laid * TRACK_PRICE)


def test_the_tutorial_names_its_stations_after_its_own_towns() -> None:
    game = with_stations()

    names = [game.railway.name_of(station) for station in game.railway.stations()]

    assert sorted(names) == ["Ashford", "Brookby"]


def test_the_tutorial_starts_on_its_first_step_looking_at_ashford() -> None:
    saved = make_tutorial()

    assert saved.tutorial == Tutorial()
    assert saved.camera is not None
    assert (saved.camera[0], saved.camera[1]) == pytest.approx(
        saved.game.tile_map.grid.center(*ASHFORD)
    )


@pytest.mark.parametrize(
    ("title", "game"),
    [
        ("A station", lambda: make_tutorial().game),
        ("A second station", lambda: make_tutorial().game),
        ("Track", with_stations),
        ("Time", with_line),
        ("A schedule", with_line),
        ("Its stops", with_schedule),
        ("Cars", lambda: with_train([Good.WHEAT])),
        ("Cars", lambda: with_train([Good.PASSENGERS, Good.MAIL])),
        ("The way back", lambda: with_train([Good.WHEAT], [Good.PASSENGERS])),
        ("A train", with_line),
        ("The first delivery", lambda: with_train([Good.WHEAT])),
        ("One car, two goods", lambda: with_train([Good.WHEAT, Good.APPLES])),
        ("A third good", lambda: with_train([Mix((Good.WHEAT, Good.APPLES))])),
        ("What will it take?", lambda: with_train([Mix((Good.WHEAT, Good.APPLES))])),
        ("Making and using goods", lambda: make_tutorial().game),
        ("Satisfaction", lambda: make_tutorial().game),
        ("Coal in the hills", lambda: make_tutorial(2).game),
        ("A coal train", lambda: with_coal_line().game),
        ("Red signals", lambda: with_coal_train().game),
        ("A second track", lambda: with_coal_train().game),
        ("What a ride earns", lambda: with_coal_train().game),
        ("Wait for a full load", lambda: with_coal_train().game),
        ("A train that pays", lambda: with_coal_train().game),
        ("A station in the woods", lambda: make_tutorial(3).game),
        ("A train for the planks", lambda: with_forest_line().game),
        ("The first furniture", lambda: with_planks_train().game),
        ("The last stage", lambda: with_planks_train().game),
        ("What a chain earns", lambda: with_planks_train().game),
        ("Passengers and towns", lambda: make_tutorial().game),
        ("What it all costs", lambda: make_tutorial().game),
        ("Shares", lambda: make_tutorial().game),
        ("The goal, and debt", lambda: make_tutorial().game),
        ("What a good is worth", lambda: make_tutorial().game),
        ("A new year", lambda: make_tutorial().game),
        ("Supply cards", lambda: make_tutorial().game),
        ("A demand card", lambda: make_tutorial().game),
        ("More land", lambda: make_tutorial().game),
    ],
)
def test_a_step_is_not_done_before_its_task(title: str, game) -> None:
    played = game()

    done = step(title).done

    assert done is not None
    assert not done(played, NOTHING_SEEN)


def at_step(saved: SavedGame, title: str) -> App:
    """The game on the screen with the tutorial at a step."""
    app = App.from_saved(replace(saved, tutorial=Tutorial(step=STEPS.index(step(title)))))
    frame(app)
    frame(app)
    return app


@pytest.mark.parametrize(
    ("title", "chapter", "cell"),
    [
        ("A station", 0, ASHFORD_STATION),
        ("A second station", 0, BROOKBY_STATION),
        ("Coal in the hills", 2, COALBROOK_STATION),
        ("A station in the woods", 3, ELMWOOD_STATION),
    ],
)
def test_a_step_wanting_a_station_lets_it_be_built_only_in_the_marked_cell(
    context: None, title: str, chapter: int, cell: tuple[int, int]
) -> None:
    app = at_step(make_tutorial(chapter), title)
    game = app.game
    game.finances.cash = 1_000_000.0
    standing = game.railway.stations()
    app.view.build.choose(Tool.STATION)

    app.view.tools.click((cell[0] + 1, cell[1]))
    refused = game.railway.stations()
    app.view.tools.click(cell)

    assert refused == standing
    assert set(game.railway.stations()) - set(standing) == {cell}


def test_a_click_past_the_marked_cell_takes_the_view_back_to_it(context: None) -> None:
    app = at_step(make_tutorial(), "A station")
    app.view.build.choose(Tool.STATION)
    app.view.look_at((30, 34))
    lost = app.view.in_sight(ASHFORD_STATION)

    app.view.tools.click((30, 34))

    assert not lost
    assert app.view.in_sight(ASHFORD_STATION)


def test_a_station_goes_anywhere_once_no_step_wants_one(context: None) -> None:
    app = at_step(replace(make_tutorial(), game=with_stations()), "Track")
    app.view.build.choose(Tool.STATION)

    app.view.tools.click((26, 16))

    assert (26, 16) in app.game.railway.stations()


def test_the_cell_to_build_in_carries_the_name_of_its_town(context: None) -> None:
    app = at_step(make_tutorial(), "A second station")

    marked = app.view.spotlit

    assert marked == {BROOKBY_STATION: "Brookby"}


@pytest.fixture(autouse=True)
def unlocked_after() -> Iterator[None]:
    yield
    spotlight.lock_but(None)


BUTTONS = ("tool:Station", "tool:Track", "tool:Bulldoze", "trains", "stations", "reports", "boards")


@pytest.mark.parametrize(
    ("title", "working"),
    [
        ("Welcome to RailHub", []),
        ("A station", ["tool:Station"]),
        ("Track", ["tool:Station"]),
        ("The first delivery", ["tool:Station"]),
        ("What it all costs", ["reports"]),
        ("What a good is worth", ["boards"]),
        ("Your own game", list(BUTTONS)),
    ],
)
def test_only_what_a_step_asks_for_works(context: None, title: str, working: list[str]) -> None:
    at_step(make_tutorial(), title)

    found = [name for name in BUTTONS if not spotlight.locked(name)]

    assert found == working


def test_the_end_of_the_tutorial_unlocks_everything(context: None) -> None:
    app = at_step(make_tutorial(), "A station")
    assert app.tutorial is not None

    app.tutorial.closed = True
    frame(app)

    assert not spotlight.locked("trains") and app.view.opens(ASHFORD)


def test_a_game_after_the_tutorial_is_not_locked(context: None) -> None:
    at_step(make_tutorial(), "A station")
    app = App.from_saved(replace(make_tutorial(), tutorial=None))

    frame(app)

    assert not spotlight.locked("trains")


def test_a_step_opens_only_the_cell_it_marks(context: None) -> None:
    app = at_step(make_tutorial(1), "Out of reach")
    app.view.tools.click(SHOWN_FARM)
    other = app.view.selected

    app.view.tools.click(BREWERY)

    assert other is None
    assert app.view.selected == BREWERY


def test_track_starts_and_ends_only_in_the_marked_cells(context: None) -> None:
    app = at_step(replace(make_tutorial(), game=with_stations()), "Track")
    build = app.view.build
    build.choose(Tool.TRACK)
    app.view.tools.click((26, 16))
    elsewhere = build.track_from

    app.view.tools.click(ASHFORD_STATION)
    app.view.tools.click((26, 16))
    app.view.tools.click(BROOKBY_STATION)

    assert elsewhere is None
    assert step("Track").done(app.game, NOTHING_SEEN)
    assert not list(app.view.constructions.track_at((26, 16)))


def flown_to_brookby() -> App:
    """The tutorial just gone on from the first station to the second."""
    app = at_step(make_tutorial(), "A station")
    app.game.build_station(ASHFORD_STATION)
    frame(app)
    assert app.tutorial is not None
    app.tutorial.next()
    frame(app)
    return app


def test_the_view_flies_to_the_next_step(context: None) -> None:
    app = flown_to_brookby()
    camera, grid = app.view.camera, app.view.tile_map.grid
    start, end = grid.center(*ASHFORD_STATION)[0], grid.center(*BROOKBY_STATION)[0]
    passed = []

    for _ in range(int(60 * FLIGHT_MOST) + 2):
        passed.append(camera.center_x)
        frame(app)

    assert start <= passed[0] < start + 3
    assert passed == sorted(passed)
    assert any(start + 3 < x < end - 3 for x in passed)
    assert camera.center_x >= end
    assert app.view.in_sight(BROOKBY_STATION)


def test_moving_the_map_ends_the_flight(context: None) -> None:
    app = flown_to_brookby()
    for _ in range(10):
        frame(app)

    app.view.look_at(ASHFORD)
    for _ in range(10):
        frame(app)

    assert (app.view.camera.center_x, app.view.camera.center_y) == pytest.approx(
        app.view.tile_map.grid.center(*ASHFORD)
    )


def test_wheat_brought_by_a_train_since_left_without_cars_is_no_delivery() -> None:
    saved = make_tutorial()
    game = with_train([Good.WHEAT, Good.PASSENGERS])
    activate(game.railway.tiles)
    saved = replace(saved, game=game)
    game.month(saved.rng)
    schedule = game.railway.schedules.all[0]
    run_until(saved, lambda: game.railway.trains[0].load.get(Good.WHEAT, 0.0) > 1)
    tutorial = Tutorial(step=STEPS.index(step("The first delivery")))
    schedule.stops[0].clear_cars()
    game.railway.schedules.settle(schedule)
    run_until(saved, lambda: game.railway.station_goods(BROOKBY_STATION).brought)

    tutorial.update(game, NOTHING_SEEN)
    counted, asked = tutorial.done, tutorial.asked
    framed = asked.spots(game, Seen(trains_tab=SCHEDULES_TAB)) if asked else ()
    schedule.stops[0].cars.append(Good.WHEAT)
    tutorial.update(game, NOTHING_SEEN)

    assert not counted
    assert asked is step("Cars") and framed == ("cargo:0:wheat",)
    assert tutorial.done and tutorial.asked is step("The first delivery")


def test_a_train_standing_for_its_schedule_is_let_go_first() -> None:
    game = with_train([Good.WHEAT, Good.PASSENGERS])
    schedules = game.railway.schedules
    tutorial = Tutorial(step=STEPS.index(step("The first delivery")))
    open_tab = Seen(trains_tab=SCHEDULES_TAB)
    schedules.held = schedules.all[0].name
    tutorial.update(game, open_tab)
    held = tutorial.standing, tutorial.spots(game, open_tab)

    schedules.held = ""
    tutorial.update(game, open_tab)

    assert held == (True, ("schedule_done",))
    assert not tutorial.standing
    assert tutorial.spots(game, open_tab) == ("speed:6",)


def test_a_train_bought_with_its_schedule_open_leaves_as_the_next_step_begins(
    context: None,
) -> None:
    saved = make_tutorial()
    game = with_schedule([Good.WHEAT, Good.PASSENGERS], [])
    app = at_step(replace(saved, game=game), "A train")
    schedule = game.railway.schedules.all[0]
    trains = app.view.build.trains
    trains.open, trains._pick_tab, trains.chosen_schedule = True, SCHEDULES_TAB, schedule.name
    frame(app)
    frame(app)
    schedule.stops[0].cars.append(Good.WHEAT)
    game.railway.buy(schedule=schedule)
    frame(app)
    frame(app)
    held = game.railway.schedules.held

    assert app.tutorial is not None
    app.tutorial.next()
    frame(app)
    frame(app)

    assert held == schedule.name
    assert not trains.open
    assert game.railway.schedules.held == ""


def test_passengers_alone_are_no_first_delivery() -> None:
    game = with_train([Good.WHEAT, Good.PASSENGERS])
    game.railway.station_goods(BROOKBY_STATION).moved.unloaded[Good.PASSENGERS] = 30.0
    riders = step("The first delivery").done(game, NOTHING_SEEN)

    game.railway.station_goods(BROOKBY_STATION).moved.unloaded[Good.WHEAT] = 9.0

    assert not riders
    assert step("The first delivery").done(game, NOTHING_SEEN)


@pytest.mark.parametrize(
    ("title", "saved", "gone"),
    [
        ("A train that pays", with_coal_train, "A coal train"),
        ("What a ride earns", with_coal_train, "A coal train"),
        ("The first furniture", with_planks_train, "A train for the planks"),
        ("From hops to beer", lambda: make_tutorial(1), "A wider station"),
    ],
)
def test_a_step_asks_again_for_what_it_stands_on(title: str, saved, gone: str) -> None:
    game = saved().game
    for schedule in game.railway.schedules.all[1:]:
        schedule.stops[0].clear_cars()
    tutorial = Tutorial(step=STEPS.index(step(title)))

    tutorial.update(game, NOTHING_SEEN)

    assert not tutorial.done
    assert tutorial.asked is step(gone)


def test_the_steps_a_step_stands_on_come_before_it() -> None:
    titles = [each.title for each in STEPS]

    wrong = [
        (each.title, need)
        for index, each in enumerate(STEPS)
        for need in each.needs
        if need not in titles[:index]
    ]

    assert len(set(titles)) == len(titles)
    assert wrong == []


def test_the_year_turns_without_its_cards_outside_their_lesson(context: None) -> None:
    app = at_step(make_tutorial(1), "Satisfaction")
    while app.clock.date != "December 1850":
        months_turn(app)

    months_turn(app)

    assert not app.tiles.choosing
    assert app.clock.date == "January 1851"


def test_the_cards_come_once_the_tutorial_is_over(context: None) -> None:
    app = at_step(make_tutorial(1), "Satisfaction")
    assert app.tutorial is not None
    app.tutorial.closed = True

    for _ in range(9):
        months_turn(app)

    assert app.tiles.choosing == 1851


@pytest.mark.parametrize("title", ["What a good is worth", "A new year"])
def test_the_cards_take_their_lesson_to_the_step_on_them(context: None, title: str) -> None:
    lesson = next(index for index, chapter in enumerate(CHAPTERS) if step(title) in chapter.steps)
    app = at_step(make_tutorial(lesson), title)
    app.tiles.open = True

    while not app.tiles.choosing:
        months_turn(app)

    assert app.tutorial is not None
    assert app.tutorial.current is step("Supply cards")
    assert app.tutorial.asked is step("Supply cards")
    assert not app.tiles.open


def test_the_supply_cards_are_asked_for_only_once_the_year_turns() -> None:
    game = make_tutorial().game
    tutorial = Tutorial(step=STEPS.index(step("Supply cards")))

    tutorial.update(game, NOTHING_SEEN)
    waiting = tutorial.asked
    tutorial.update(game, Seen(cards="supply"))

    assert waiting is step("A new year")
    assert tutorial.asked is step("Supply cards")


def test_the_cards_still_to_pick_are_framed_and_then_confirm() -> None:
    game = make_tutorial().game
    tiles = game.railway.tiles
    seen = Seen(cards="supply")
    first, second = SUGGESTED[Board.SUPPLY]
    framed = [step("Supply cards").spots(game, seen)]
    tiles.pick(Board.SUPPLY, first)
    framed.append(step("Supply cards").spots(game, seen))

    tiles.pick(Board.SUPPLY, second)
    framed.append(step("Supply cards").spots(game, seen))

    assert [len(names) for names in framed] == [2, 1, 1]
    assert framed[2] == ("confirm_cards",)


def test_the_demand_card_tells_what_the_new_year_did_to_prices() -> None:
    saved = make_tutorial()
    game = saved.game
    tiles = game.railway.tiles
    for board in Board:
        for tile in SUGGESTED[board]:
            tiles.pick(board, tile)
    was = freight_of(Good.WHEAT) * tiles.of_year(1850).price(Good.WHEAT)

    tiles.turn(1851)
    told = step("A demand card").told(game)

    will = freight_of(Good.WHEAT) * tiles.of_year(1851).price(Good.WHEAT)
    assert will > was
    assert f"wheat earns ${will:,.2f} instead of ${was:,.2f}" in told
    assert "New engine for sale" in told


def test_building_a_station_at_ashford_does_the_first_step() -> None:
    game = make_tutorial().game

    game.build_station(ASHFORD_STATION)

    assert step("A station").done(game, NOTHING_SEEN)
    assert not step("A second station").done(game, NOTHING_SEEN)


def test_building_a_station_at_brookby_does_the_second_station_step() -> None:
    game = make_tutorial().game

    game.build_station(BROOKBY_STATION)

    assert step("A second station").done(game, NOTHING_SEEN)


@pytest.mark.parametrize(
    "cars",
    [
        [Good.WHEAT, Good.PASSENGERS],
        [Good.MAIL, Good.APPLES],
        [Good.WHEAT, Good.WHEAT],
        [Mix((Good.WHEAT, Good.BREAD)), Good.MAIL],
    ],
)
def test_any_two_cars_with_goods_in_one_do_the_cars_step(cars: list[Cargo]) -> None:
    game = with_train(cars)

    done = step("Cars").done(game, NOTHING_SEEN)

    assert done


def test_a_schedule_the_other_way_round_counts() -> None:
    game = with_line()
    game.railway.schedules.new().stops[:] = [
        Stop(BROOKBY_STATION, [Good.PASSENGERS, Good.MAIL]),
        Stop(ASHFORD_STATION, [Good.WHEAT, Good.PASSENGERS]),
    ]

    done = [step(title).done(game, NOTHING_SEEN) for title in ("Its stops", "Cars", "The way back")]

    assert done == [True, True, True]


def test_a_train_that_cannot_reach_brookby_does_not_do_the_train_step() -> None:
    game = with_schedule([Good.WHEAT], [])
    schedule = game.railway.schedules.all[0]
    train_step = step("A train")
    game.railway.buy(SHORT_ENGINE, schedule=schedule)
    short = train_step.done(game, NOTHING_SEEN)

    game.railway.buy(schedule=schedule)

    assert not short
    assert train_step.done(game, NOTHING_SEEN)


def test_only_the_button_to_click_next_is_framed_on_the_way_to_a_train() -> None:
    game = with_schedule([Good.WHEAT], [])
    open_tab = Seen(trains_tab="Schedules")
    looks = [
        NOTHING_SEEN,
        Seen(trains_tab="Trains"),
        open_tab,
        replace(open_tab, buying_train=True, engine=SHORT_ENGINE),
        replace(open_tab, buying_train=True, engine=FIRST_ENGINE),
    ]

    framed = [step("A train").spots(game, seen) for seen in looks]

    assert framed == [
        ("trains",),
        ("tab:Schedules",),
        ("buy_train",),
        (f"engine:{FIRST_ENGINE}",),
        ("buy_engine",),
    ]


def test_the_good_and_the_car_to_drop_it_on_are_framed_together() -> None:
    game = with_schedule([Good.PASSENGERS, Good.WHEAT], [])

    framed = step("One car, two goods").spots(game, Seen(trains_tab="Schedules"))

    assert framed == ("cargo:0:apples", "car:0:1")


def test_the_first_delivery_tells_what_came_and_what_it_earned() -> None:
    saved = make_tutorial()
    game = saved.game
    activate(game.railway.tiles)
    game.build_station(ASHFORD_STATION)
    game.build_station(BROOKBY_STATION)
    game.lay_track(ASHFORD_STATION, BROOKBY_STATION)
    game.month(saved.rng)
    train = game.railway.buy()
    assert train is not None
    routed(game, train, [Stop(ASHFORD_STATION, [Good.WHEAT]), Stop(BROOKBY_STATION)])
    tutorial = Tutorial(step=STEPS.index(step("The first delivery")))

    before = game.finances.cash
    for _ in range(300):
        before = game.finances.cash
        game.time_passed(1 / 150)
        tutorial.update(game, NOTHING_SEEN)
        if tutorial.done:
            break

    earned = game.finances.cash - before
    assert earned > 0
    assert tutorial.told[tutorial.step].endswith(f"wheat. You earned {dollars(earned)}.")


def test_the_satisfaction_step_is_not_done_by_the_towns_lens() -> None:
    game = make_tutorial().game

    done = step("Satisfaction").done

    assert done is not None and not done(game, Seen(lens=Lens.TOWNS.value))


def test_the_shares_step_gives_the_money_for_control_and_tells_what_it_brings() -> None:
    game = make_tutorial(3).game
    cash = game.finances.cash
    tutorial = Tutorial(step=STEPS.index(step("Shares")))
    tutorial.update(game, NOTHING_SEEN)

    said = game.growth.owners.buy(SHOWN_ORCHARD, BuildingKind.ORCHARD, CONTROL_LOT)
    tutorial.update(game, NOTHING_SEEN)

    assert said is None
    assert game.growth.owners.controls(SHOWN_ORCHARD, BuildingKind.ORCHARD)
    assert game.finances.cash == pytest.approx(cash)
    assert "You control it now" in tutorial.told[tutorial.step]


def test_a_few_shares_of_any_building_do_the_shares_step() -> None:
    game = make_tutorial().game
    tutorial = Tutorial(step=STEPS.index(step("Shares")))

    said = game.growth.owners.buy(SHOWN_FARM, BuildingKind.FARM)
    tutorial.update(game, NOTHING_SEEN)

    assert said is None
    assert tutorial.done
    assert "control" not in tutorial.told[tutorial.step]


def test_the_costs_step_tells_last_months_upkeep() -> None:
    game = make_tutorial(3).game
    tutorial = Tutorial(step=STEPS.index(step("What it all costs")))

    tutorial.update(game, Seen(reports_open=True))

    stations = -game.finances.last_month["station upkeep"]
    assert stations > 0
    assert f"stations cost {dollars(stations)}" in tutorial.told[tutorial.step]


def test_the_land_step_gives_the_money_for_a_lot_and_buying_one_does_it() -> None:
    saved = make_tutorial()
    game = saved.game
    assert game.lots is not None
    cash = game.finances.cash
    land = step("More land")
    tutorial = Tutorial(step=STEPS.index(land))
    tutorial.update(game, NOTHING_SEEN)
    saved = replace(saved, tutorial=tutorial)
    lot = game.lots.offers[0]

    bought = finish(buy_lot_steps(saved, lot, report=lambda text: None))

    assert bought.game.finances.cash == pytest.approx(cash)
    assert bought.tutorial == saved.tutorial
    assert land.done(bought.game, NOTHING_SEEN)


@pytest.mark.parametrize("title", ["A wider station", "Shares", "More land"])
def test_the_money_a_step_gave_is_taken_back_if_it_is_skipped(title: str) -> None:
    game = make_tutorial(1).game
    cash = game.finances.cash
    tutorial = Tutorial(step=STEPS.index(step(title)))
    tutorial.update(game, NOTHING_SEEN)
    given = game.finances.cash - cash

    tutorial.skip()
    tutorial.update(game, NOTHING_SEEN)

    assert given > 0
    assert game.finances.cash == pytest.approx(cash + tutorial.given.get(tutorial.step, 0.0))


def test_raising_the_station_does_the_wider_station_step_and_tells_how_far_it_reaches() -> None:
    game = make_tutorial(1).game
    tutorial = Tutorial(step=STEPS.index(step("A wider station")))
    tutorial.update(game, NOTHING_SEEN)
    waited = tutorial.done

    game.railway.upgrade(BROOKBY_STATION)
    tutorial.update(game, NOTHING_SEEN)

    assert not waited and tutorial.done
    delivery, collection = game.railway.reach(BROOKBY_STATION)
    assert (
        f"out {delivery} cells away and gathers them from {collection}"
        in tutorial.told[tutorial.step]
    )


@pytest.mark.parametrize(("level", "brews"), [(1, False), (2, True)])
def test_hops_reach_the_brewery_only_once_the_station_is_raised(level: int, brews: bool) -> None:
    saved = make_tutorial(1)
    game = saved.game
    game.finances.cash = 1_000_000.0
    if level > 1:
        game.railway.upgrade(BROOKBY_STATION)
    schedules = game.railway.schedules
    schedules.all[0].stops[0].cars.append(Good.HOPS)
    schedules.settle(schedules.all[0], replan=True)

    for _ in range(4):
        for _ in range(TRAIN_STEPS):
            game.time_passed(1 / TRAIN_STEPS)
        game.month(saved.rng)

    assert step("Hops for the brewery").done(game, NOTHING_SEEN)
    assert step("From hops to beer").done(game, NOTHING_SEEN) == brews


def test_the_coal_line_costs_no_more_than_the_tutorial_gives_for_it() -> None:
    game = make_tutorial(2).game
    cash = game.finances.cash
    tutorial = Tutorial(step=STEPS.index(step("Coal in the hills")))
    tutorial.update(game, NOTHING_SEEN)

    game.build_station(COALBROOK_STATION)
    game.lay_track(COALBROOK_STATION, BROOKBY_STATION)
    game.railway.buy()
    tutorial.update(game, NOTHING_SEEN)

    assert tutorial.done
    assert game.finances.cash >= cash


def test_the_second_track_costs_what_the_tutorial_gives_for_it() -> None:
    game = with_coal_train().game
    cash = game.finances.cash
    tutorial = Tutorial(step=STEPS.index(step("A second track")))
    tutorial.update(game, NOTHING_SEEN)

    game.lay_track(ASHFORD_STATION, BROOKBY_STATION, TrackWidth.DOUBLE)
    tutorial.update(game, NOTHING_SEEN)

    assert tutorial.done
    assert game.finances.cash == pytest.approx(cash)


def test_only_the_button_to_click_next_is_framed_on_the_way_to_a_coal_train() -> None:
    saved = with_coal_line()
    schedules = saved.game.railway.schedules
    train_step = step("A coal train")
    open_tab = Seen(trains_tab="Schedules", schedule=schedules.all[0].name)
    framed = [train_step.spots(saved.game, NOTHING_SEEN), train_step.spots(saved.game, open_tab)]
    new = schedules.new()
    shown = replace(open_tab, schedule=new.name)

    for stops in (
        [],
        [Stop(COALBROOK_STATION)],
        [Stop(COALBROOK_STATION), Stop(BROOKBY_STATION)],
        [Stop(COALBROOK_STATION, [Good.COAL, Good.COAL]), Stop(BROOKBY_STATION)],
    ):
        new.stops[:] = stops
        framed.append(train_step.spots(saved.game, shown))
    framed.append(train_step.spots(saved.game, open_tab))

    assert framed == [
        ("trains",),
        ("new_schedule",),
        ("add_stop", "stop:Coalbrook"),
        ("add_stop", "stop:Brookby"),
        ("cargo:0:coal",),
        ("buy_train",),
        (f"schedule:{new.name}",),
    ]


def test_a_train_waits_for_the_other_at_a_signal_on_the_single_track() -> None:
    saved = with_coal_train()
    game = saved.game
    tutorial = Tutorial(step=STEPS.index(step("Red signals")))

    run_until(saved, lambda: tutorial.update(game, NOTHING_SEEN) or tutorial.done, months=2)

    assert " is waiting for " in tutorial.told[tutorial.step]


def test_the_first_ride_of_the_coal_train_tells_what_it_lost() -> None:
    saved = with_coal_train()
    game = saved.game
    tutorial = Tutorial(step=STEPS.index(step("What a ride earns")))

    run_until(saved, lambda: tutorial.update(game, NOTHING_SEEN) or tutorial.done)

    made = game.railway.schedules.all[-1].rides[0]
    assert made < 0
    assert f"lost {dollars(-made)}" in tutorial.told[tutorial.step]


def test_a_coal_train_waiting_for_full_cars_pays() -> None:
    saved = with_coal_train()
    game = saved.game
    schedules = game.railway.schedules
    schedule = schedules.all[-1]
    full_load = step("Wait for a full load")
    tutorial = Tutorial(step=STEPS.index(step("A train that pays")))
    run_until(saved, lambda: step("What a ride earns").done(game, NOTHING_SEEN))
    first = schedule.rides[0]
    framed = full_load.spots(game, Seen(trains_tab="Schedules", schedule=schedule.name))

    schedule.stops[0].wait_for_load = True
    schedules.settle(schedule)
    run_until(saved, lambda: tutorial.update(game, NOTHING_SEEN) or tutorial.done)

    assert framed == ("locks:0",)
    assert full_load.done(game, NOTHING_SEEN)
    assert tutorial.told[tutorial.step].startswith("The train brought 178 coal and you earned $")
    assert schedule.rides[0] > 0 > first


def test_the_forest_line_costs_no_more_than_the_tutorial_gives_for_it() -> None:
    game = make_tutorial(3).game
    tutorial = Tutorial(step=STEPS.index(step("A station in the woods")))
    cash = game.finances.cash
    tutorial.update(game, NOTHING_SEEN)

    lay_forest_line(game)
    planks_train(game)
    tutorial.update(game, NOTHING_SEEN)

    assert tutorial.done
    assert game.finances.cash >= cash


def test_only_the_button_to_click_next_is_framed_on_the_way_to_a_planks_train() -> None:
    saved = with_forest_line()
    game = saved.game
    train_step = step("A train for the planks")
    schedules = game.railway.schedules
    open_tab = Seen(trains_tab=SCHEDULES_TAB)
    framed = [train_step.spots(game, NOTHING_SEEN), train_step.spots(game, open_tab)]
    schedule = schedules.new()
    open_schedule = replace(open_tab, schedule=schedule.name)
    framed.append(train_step.spots(game, open_schedule))
    schedule.stops[:] = [Stop(ELMWOOD_STATION)]
    framed.append(train_step.spots(game, open_schedule))
    schedule.stops.append(Stop(ASHFORD_STATION))
    framed.append(train_step.spots(game, open_schedule))
    schedule.stops[0].cars.append(Good.PLANKS)
    framed.append(train_step.spots(game, open_schedule))
    schedule.stops[0].wait_for_load = True

    framed.append(train_step.spots(game, open_schedule))

    assert framed == [
        ("trains",),
        ("new_schedule",),
        ("add_stop", "stop:Elmwood"),
        ("add_stop", "stop:Ashford"),
        ("cargo:0:planks",),
        ("locks:0",),
        ("buy_train",),
    ]


def test_a_planks_train_that_does_not_wait_for_a_full_car_is_not_enough() -> None:
    saved = with_planks_train()
    game = saved.game
    planks = step("A train for the planks")
    assert planks.done is not None
    waits = planks.done(game, NOTHING_SEEN)

    game.railway.schedules.all[1].stops[0].wait_for_load = False

    assert waits
    assert not planks.done(game, NOTHING_SEEN)


def test_the_planks_train_takes_on_fuel_at_brookby_on_its_way_to_ashford() -> None:
    saved = with_planks_train()
    train = saved.game.railway.trains[-1]

    run_until(saved, lambda: any(car.load > 0 for car in train.cars))
    run_until(saved, lambda: train.status == "Taking on fuel at Brookby")

    assert any(car.load > 0 for car in train.cars)


def test_the_furniture_goes_on_the_train_to_brookby_not_on_the_one_with_the_planks() -> None:
    saved = with_planks_train()
    game = saved.game
    first, planks = game.railway.schedules.all
    open_planks = Seen(trains_tab=SCHEDULES_TAB, schedule=planks.name)

    framed = step("The last stage").spots(game, open_planks)

    assert BROOKBY_STATION in [stop.cell for stop in planks.stops]
    assert framed == (f"schedule:{first.name}",)


def test_a_car_for_furniture_the_train_leaves_behind_asks_for_room_on_it_first() -> None:
    saved = with_planks_train()
    game = saved.game
    first = game.railway.schedules.all[0]
    first.stops[0].cars[:] = [Good.WHEAT, Good.PASSENGERS, Good.HOPS, Good.FURNITURE]
    asked = step("The last stage")
    seen = Seen(trains_tab=SCHEDULES_TAB, schedule=first.name)

    behind = asked.done(game, seen)
    framed = asked.spots(game, seen)
    first.stops[0].remove_car(2)

    assert not behind
    assert framed == ("car:0:2",)
    assert asked.done(game, seen)


def test_furniture_made_of_the_planks_earns_far_more_than_they_did() -> None:
    saved = with_planks_train()
    game = saved.game
    tutorial = Tutorial(step=STEPS.index(step("The first furniture")))
    run_until(saved, lambda: tutorial.update(game, NOTHING_SEEN) or tutorial.done)
    made = tutorial.told[tutorial.step]
    furniture_car(game)
    tutorial.step = STEPS.index(step("What a chain earns"))

    run_until(saved, lambda: tutorial.update(game, NOTHING_SEEN) or tutorial.done)

    assert made.startswith("The train brought 55 planks and you earned $")
    assert re.fullmatch(
        r"8 furniture earned you \$\d,\d{3}\. The 9 planks in it earned \$\d{3}, and as logs they "
        r"would have earned \$\d{3}\.",
        tutorial.told[tutorial.step],
    )


def test_every_step_is_in_one_chapter_and_a_chapter_starts_at_its_first_step() -> None:
    starts = [make_tutorial(index).tutorial for index in range(len(CHAPTERS))]

    assert sum(len(chapter.steps) for chapter in CHAPTERS) == len(STEPS)
    assert [None if start is None else start.current for start in starts] == [
        chapter.steps[0] for chapter in CHAPTERS
    ]


@pytest.mark.parametrize("chapter", range(1, len(CHAPTERS)))
def test_a_later_chapter_starts_with_what_the_first_teaches_built(chapter: int) -> None:
    saved = make_tutorial(chapter)

    basics = [each for each in CHAPTERS[0].steps if each.done is not None]
    undone = [each.title for each in basics if not each.done(saved.game, NOTHING_SEEN)]

    assert set(undone) <= {"What will it take?"}
    assert saved.game.finances.cash > 0
    assert saved.clock.months == saved.game.growth.months


def test_the_land_step_marks_the_middle_of_every_lot_for_sale() -> None:
    game = make_tutorial().game
    assert game.lots is not None

    cells = step("More land").cells(game)

    assert len(cells) == len(game.lots.offers)
    assert all(
        not game.tile_map.grid.contains(*cell) or game.tile_map.is_locked(cell) for cell in cells
    )


@pytest.mark.parametrize("lot", [(-2, 0), (0, -2), (2, 0)])
def test_the_tutorial_marks_the_same_places_once_land_was_bought(lot: tuple[int, int]) -> None:
    saved = make_tutorial(1)
    saved.game.finances.cash = 1e9

    game = finish(buy_lot_steps(saved, lot, report=lambda text: None)).game

    assert BuildingKind.BREWERY in kinds_at(game, here(game, BREWERY))
    assert BuildingKind.ORCHARD in kinds_at(game, here(game, SHOWN_ORCHARD))
    assert game.railway.stations() == [here(game, ASHFORD_STATION), here(game, BROOKBY_STATION)]


def kinds_at(game: Game, cell: tuple[int, int]) -> set[BuildingKind]:
    return {building.kind for building in game.constructions.buildings_at(cell)}


def test_a_step_that_only_explains_is_done_at_once() -> None:
    tutorial = Tutorial()

    tutorial.next()

    assert tutorial.step == 1


def test_next_waits_for_the_task_and_skip_does_not() -> None:
    tutorial = Tutorial(step=1)
    game = make_tutorial().game
    tutorial.update(game, NOTHING_SEEN)

    tutorial.next()
    waited = tutorial.step
    tutorial.skip()

    assert waited == 1
    assert tutorial.step == 2


def test_a_step_done_goes_on_by_itself_soon_after() -> None:
    tutorial = Tutorial(step=1)
    game = make_tutorial().game
    tutorial.update(game, NOTHING_SEEN)
    game.build_station(ASHFORD_STATION)
    tutorial.update(game, NOTHING_SEEN)

    tutorial.update(game, NOTHING_SEEN, DONE_SECONDS / 2)
    halfway = tutorial.step
    tutorial.update(game, NOTHING_SEEN, DONE_SECONDS / 2)

    assert halfway == 1
    assert tutorial.step == 2


def test_a_step_done_before_it_began_stays_long_enough_to_read() -> None:
    tutorial = Tutorial(step=1)
    game = make_tutorial().game
    game.build_station(ASHFORD_STATION)
    tutorial.update(game, NOTHING_SEEN)

    tutorial.update(game, NOTHING_SEEN, DONE_SECONDS)
    unread = tutorial.step
    tutorial.update(game, NOTHING_SEEN, 60.0)

    assert unread == 1
    assert tutorial.step == 2


def test_a_step_not_done_never_goes_on_by_itself() -> None:
    tutorial = Tutorial(step=1)
    game = make_tutorial().game

    for _ in range(3):
        tutorial.update(game, NOTHING_SEEN, 60.0)

    assert tutorial.step == 1


def test_the_mouse_on_the_window_keeps_a_step_done_there() -> None:
    tutorial = Tutorial(step=1, held=True)
    game = make_tutorial().game
    game.build_station(ASHFORD_STATION)

    for _ in range(3):
        tutorial.update(game, NOTHING_SEEN, 60.0)

    assert tutorial.step == 1


def test_a_step_to_look_at_something_goes_on_once_that_is_closed() -> None:
    reports = STEPS.index(step("What it all costs"))
    tutorial = Tutorial(step=reports)
    game = make_tutorial().game
    for _ in range(3):
        tutorial.update(game, Seen(reports_open=True), 60.0)
    looking = tutorial.step

    tutorial.update(game, NOTHING_SEEN)
    tutorial.update(game, NOTHING_SEEN, DONE_SECONDS)

    assert looking == reports
    assert tutorial.step == reports + 1


def test_the_end_of_a_chapter_waits_for_the_player() -> None:
    last = CHAPTERS[1].first - 1
    tutorial = Tutorial(step=last, finished={last}, begun=last)
    game = make_tutorial(1).game

    for _ in range(3):
        tutorial.update(game, NOTHING_SEEN, 60.0)

    assert tutorial.step == last


def test_a_step_gone_back_to_stays_until_next() -> None:
    tutorial = Tutorial(step=1)
    game = make_tutorial().game
    game.build_station(ASHFORD_STATION)
    tutorial.update(game, NOTHING_SEEN)
    tutorial.next()
    tutorial.update(game, NOTHING_SEEN)

    tutorial.back()
    for _ in range(3):
        tutorial.update(game, NOTHING_SEEN, 60.0)
    back = tutorial.step
    tutorial.next()

    assert back == 1
    assert tutorial.step == 2


def test_the_way_back_ends_where_the_game_started() -> None:
    tutorial = make_tutorial(1).tutorial
    assert tutorial is not None

    tutorial.back()

    assert tutorial.step == CHAPTERS[1].first


def test_going_back_and_on_again_gives_a_steps_money_once() -> None:
    land = STEPS.index(step("More land"))
    tutorial = Tutorial(step=land, finished={land - 1})
    game = make_tutorial().game
    tutorial.update(game, NOTHING_SEEN)
    given = game.finances.cash

    tutorial.back()
    tutorial.update(game, NOTHING_SEEN)
    tutorial.next()
    tutorial.update(game, NOTHING_SEEN)

    assert game.finances.cash == given


def test_the_track_step_goes_on_with_the_tool_ready_for_more_track(context: None) -> None:
    track = STEPS.index(step("Track"))
    app = App.from_saved(replace(make_tutorial(1), tutorial=Tutorial(step=track, begun=track)))
    app.view.build.tool = Tool.TRACK
    app.view.build.track_from = BROOKBY_STATION
    assert app.tutorial is not None

    for _ in range(100):
        frame(app)

    assert app.tutorial.step == track + 1
    assert app.view.build.tool == Tool.NONE


def test_a_step_come_by_itself_leaves_the_tool_it_wants_in_hand(context: None) -> None:
    saved = make_tutorial()
    saved.game.build_station(ASHFORD_STATION)
    app = App.from_saved(replace(saved, tutorial=Tutorial(step=1)))
    frame(app)
    frame(app)
    app.view.build.tool = Tool.STATION
    assert app.tutorial is not None

    app.tutorial.update(app.game, NOTHING_SEEN, 60.0)
    frame(app)

    assert app.tutorial.step == 2
    assert app.view.build.tool == Tool.STATION


def test_a_task_done_once_stays_done_when_undone() -> None:
    tutorial = Tutorial(step=STEPS.index(step("What a good is worth")))
    game = make_tutorial().game
    tutorial.update(game, Seen(boards_open=True))

    tutorial.update(game, NOTHING_SEEN)
    tutorial.next()

    assert tutorial.step == STEPS.index(step("A new year"))


def test_a_step_begins_only_once() -> None:
    tutorial = Tutorial(step=STEPS.index(step("More land")))
    game = make_tutorial().game
    tutorial.update(game, NOTHING_SEEN)
    game.finances.spend(1_000.0, "track")

    tutorial.update(game, NOTHING_SEEN)

    assert game.lots is not None
    assert game.finances.cash == START_CASH + game.lots.price() - 1_000.0


def test_the_tutorial_goes_on_where_it_was_after_saving_and_loading(tmp_path: Path) -> None:
    saved = make_tutorial()
    saved = replace(saved, tutorial=Tutorial(step=5, finished={1, 2}, begun=5))
    saves = Saves(tmp_path)

    saves.save("tutorial", saved)
    loaded = saves.load("tutorial")

    assert loaded.tutorial == saved.tutorial


def test_an_app_keeps_the_tutorial_in_what_it_saves() -> None:
    saved = make_tutorial()

    app = App.from_saved(saved)

    assert app.saved().tutorial is saved.tutorial
    assert pickle.loads(pickle.dumps(app.saved().tutorial)) == saved.tutorial


@pytest.mark.parametrize("index", range(len(STEPS)))
def test_every_step_draws_with_what_it_points_at(context: None, index: int) -> None:
    saved = make_tutorial()
    saved = replace(saved, tutorial=Tutorial(step=index))
    app = App.from_saved(saved)
    app.view.build.trains.open = True

    for _ in range(3):
        frame(app)

    assert app.tutorial is not None and app.tutorial.begun == index


def test_a_step_takes_the_view_to_the_cells_it_marks(context: None) -> None:
    saved = make_tutorial()
    saved = replace(saved, tutorial=Tutorial(step=2))
    app = App.from_saved(saved)

    frame(app)
    frame(app)

    assert app.view.in_sight(BROOKBY_STATION)
    assert not app.view.in_sight(ASHFORD_STATION)


def test_the_view_is_left_where_the_player_moved_it_within_a_step(context: None) -> None:
    saved = make_tutorial()
    saved = replace(saved, tutorial=Tutorial(step=2))
    app = App.from_saved(saved)
    frame(app)
    frame(app)
    app.view.look_at(ASHFORD)

    frame(app)

    camera = app.view.camera
    assert (camera.center_x, camera.center_y) == pytest.approx(
        saved.game.tile_map.grid.center(*ASHFORD)
    )


def test_next_puts_the_tool_away_and_clears_the_map(context: None) -> None:
    saved = make_tutorial()
    saved.game.build_station(ASHFORD_STATION)
    app = App.from_saved(replace(saved, tutorial=Tutorial(step=1)))
    frame(app)
    frame(app)
    app.view.build.tool = Tool.STATION
    app.view.selected = ASHFORD
    assert app.tutorial is not None

    app.tutorial.next()
    frame(app)

    assert app.view.build.tool == Tool.NONE
    assert app.view.selected is None


def test_the_trains_window_stays_open_for_the_steps_in_it(context: None) -> None:
    game = with_schedule()
    saved = replace(
        make_tutorial(), game=game, tutorial=Tutorial(step=STEPS.index(step("A schedule")))
    )
    app = App.from_saved(saved)
    frame(app)
    app.view.build.trains.open = True
    assert app.tutorial is not None

    app.tutorial.next()
    frame(app)

    assert app.view.build.trains.open


@pytest.mark.parametrize("chapter", range(len(CHAPTERS)))
def test_a_chapter_chosen_in_the_menu_opens_on_its_first_step(
    context: None, tmp_path: Path, chapter: int
) -> None:
    shell = Shell(Saves(tmp_path))

    shell._choose(TutorialChoice(chapter))
    assert shell._task is not None
    shell._task.result()
    shell_frame(shell)

    assert shell.app is not None
    assert shell.app.tutorial is not None
    assert shell.app.tutorial.current is CHAPTERS[chapter].steps[0]
    assert shell.app.game.lots is not None
    assert shell.app.view.land.wanted is None


def months_turn(app: App) -> None:
    """Ends the month, as far as the cards of a new year if the game waits for them."""
    app.clock.seconds = app.clock.seconds_per_month - 0.001
    frame(app)
    while app._turning is not None:
        frame(app)


def months_pass(app: App, months: int) -> None:
    """Lets months pass on the app's frames as they would in play, the trains running through
    each, picking the lowest tiles a player could on each 1 January the game waits on."""
    for _ in range(months):
        for _ in range(TRAIN_STEPS):
            app.view.time_passed(1 / TRAIN_STEPS)
        app.clock.seconds = app.clock.seconds_per_month - 0.001
        frame(app)
        while app._turning is not None or app.tiles.choosing:
            if app.tiles.choosing and app._turning is None:
                tiles = app.game.railway.tiles
                board = app.tiles.board
                while tiles.picks_left(board):
                    tiles.pick(
                        board, next(t for t in tiles.levels(board) if tiles.can_pick(board, t))
                    )
                app.tiles.confirm()
            frame(app)


def test_the_tutorial_plays_through_to_the_end_with_the_year_going_by(context: None) -> None:
    app = App.from_saved(make_tutorial())
    game = app.game
    view = app.view
    shown: list[str] = []

    def do_next(action=lambda: None, months: int = 0) -> None:
        assert app.tutorial is not None and app.tutorial.current is not None
        shown.append(app.tutorial.current.title)
        action()
        frame(app)
        months_pass(app, months)
        assert app.tutorial.done, app.tutorial.current.title
        app.tutorial.next()
        frame(app)

    schedules = game.railway.schedules

    def stops() -> None:
        schedules.all[0].stops[:] = [Stop(ASHFORD_STATION), Stop(BROOKBY_STATION)]

    def cars(index: int, *cargo: Cargo) -> None:
        schedule = schedules.all[0]
        schedule.stops[index].cars[:] = cargo
        schedules.settle(schedule, replan=True)

    def wait_for_cards() -> None:
        while not app.tiles.choosing:
            months_turn(app)

    def choose(board: Board) -> None:
        for tile in SUGGESTED[board]:
            game.railway.tiles.pick(board, tile)
        app.tiles.confirm()
        while not app.tiles.choosing and (app._waiting or app._turning is not None):
            frame(app)

    wheat_or_apples = Mix((Good.WHEAT, Good.APPLES))
    three = Mix((Good.WHEAT, Good.APPLES, Good.CHICKENS))
    frame(app)
    do_next()
    do_next(lambda: game.build_station(ASHFORD_STATION))
    do_next(lambda: game.build_station(BROOKBY_STATION))
    do_next(lambda: game.lay_track(ASHFORD_STATION, BROOKBY_STATION))
    do_next(months=1)
    do_next(schedules.new)
    do_next(stops)
    do_next(lambda: cars(0, Good.WHEAT, Good.PASSENGERS))
    do_next(lambda: cars(1, Good.PASSENGERS, Good.MAIL))
    do_next(lambda: game.railway.buy(schedule=schedules.all[0]))
    with_a_train = game.finances.cash
    do_next(months=2)
    do_next(lambda: cars(0, wheat_or_apples, Good.PASSENGERS))
    do_next(lambda: cars(0, three, Good.PASSENGERS))
    do_next(months=4)
    earned = game.finances.cash - with_a_train
    do_next(lambda: setattr(view, "selected", SHOWN_FARM))
    do_next(lambda: setattr(view, "lens", Lens.SATISFACTION))
    do_next(lambda: setattr(view, "selected", BREWERY))
    do_next(lambda: game.railway.upgrade(BROOKBY_STATION))
    do_next(lambda: cars(0, three, Good.PASSENGERS, Good.HOPS))
    do_next(months=4)
    do_next(lambda: setattr(view, "selected", BREWERY))
    do_next(lambda: lay_coal_line(game))
    do_next(lambda: coal_train(game))
    do_next(months=4)
    do_next(lambda: game.lay_track(ASHFORD_STATION, BROOKBY_STATION, TrackWidth.DOUBLE))
    do_next()
    do_next(lambda: setattr(schedules.all[1].stops[0], "wait_for_load", True))
    do_next(months=7)
    do_next(lambda: setattr(view, "selected", FURNITURE_WORKS))
    do_next(lambda: setattr(view, "selected", SAWMILLS))
    do_next(lambda: lay_forest_line(game))
    do_next(lambda: planks_train(game))
    do_next(months=4)
    do_next(lambda: cars(0, Good.WHEAT, Good.PASSENGERS, Good.FURNITURE))
    do_next(months=4)
    do_next(lambda: setattr(view, "selected", FURNITURE_WORKS))
    do_next(lambda: setattr(app.tiles, "open", True))
    shown.append("A new year")
    wait_for_cards()
    do_next(lambda: choose(Board.SUPPLY))
    do_next(lambda: choose(Board.DEMAND))
    do_next(lambda: setattr(view, "lens", Lens.TOWNS))
    do_next(lambda: setattr(app.reports, "open", True))
    do_next(lambda: game.growth.owners.buy(SHOWN_ORCHARD, BuildingKind.ORCHARD, CONTROL_LOT))
    assert game.lots is not None
    saved = finish(buy_lot_steps(app.saved(), game.lots.offers[0], report=lambda text: None))
    app = App.from_saved(saved)
    frame(app)
    do_next()
    tutorial = app.tutorial
    assert tutorial is not None
    do_next(lambda: tutorial.update(app.game, Seen(worth_shown=True)))
    assert tutorial.current is not None
    tutorial.closed = True
    frame(app)

    assert shown == [step.title for step in STEPS[:-1]]
    assert earned > 0
    assert app.clock.months == 36
    assert tutorial.current is None
    assert tutorial.finished == set(range(1, len(STEPS) - 1))


def test_the_tutorial_window_comes_back_onto_a_screen_that_shrank(context: None) -> None:
    app = App.from_saved(make_tutorial())
    frame(app)
    io = imgui.get_io()
    io.display_size = imgui.ImVec2(900, 600)

    frame(app)
    window = imgui.internal.find_window_by_name("###tutorial right")

    assert window is not None
    assert window.pos.x + window.size.x <= 900
    assert window.pos.y + window.size.y <= 600


def test_the_tutorial_gives_the_numbers_the_game_has() -> None:
    numbers = [
        f"{FREIGHT_SHARE:.0%} of the good's market price",
        f"whichever of up to {MIX_MOST} goods",
        f"{CONTROL:.0%} gives control",
        f"Begin {BANKRUPT_MONTHS} months in a row in debt",
        f"worth on 1 January {END_YEAR}",
        f"add {BONUS_PER_GOOD:.0%} each",
        f"sold {HOLD_MONTHS // 12} years after",
        f"up to {LOCAL_REACH} cells away",
        f"from {dollars(DEMOLITION_PER_POINT[Points.POPULATION])} each",
        f"goes {ENGINES[SHORT_ENGINE].tank:.0f} and Brookby is 13 away",
    ]

    text = " ".join(" ".join(step.text) for step in STEPS)

    assert [number for number in numbers if number not in text] == []
