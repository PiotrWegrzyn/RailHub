from collections.abc import Callable, Iterator

import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, gui_context, plain_land

from builders import joined_stations
from railroads.catalogue import engine_figures
from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Mix, Need
from railroads.sim.railway import Railway, Ride
from railroads.sim.trains import ENGINES, OPENED_BY, Car, Stop, Train
from railroads.ui import buy_train, help_window, kit, trains_window
from railroads.ui.station_offers import Offer
from railroads.ui.train_table import Row, TrainTable, row_pitch
from railroads.ui.train_texts import (
    brought_in,
    carried_in,
    ride_rows,
    train_warning,
)
from railroads.ui.trains_window import (
    SCHEDULES,
    TRAINS,
    TrainsWindow,
    all_engines,
    engines_by_kind,
    sort_offers,
    wanted_next,
)
from railroads.words import tonnes_text


def train_calling_at(*stops: Stop) -> Train:
    return Train("Test", list(stops))


def test_a_stop_offers_the_cars_the_train_brings_in_from_the_stop_before() -> None:
    train = train_calling_at(
        Stop((1, 1), [Good.CATTLE, Good.CATTLE, Good.COAL]), Stop((5, 5)), Stop((9, 9))
    )

    carried = carried_in(train, 1)

    assert carried == [Good.CATTLE, Good.COAL]


def test_a_stop_offers_every_good_of_the_mixed_cars_the_train_brings_in() -> None:
    mixes = [Mix((Good.WHEAT, Good.APPLES)), Mix((Good.MAIZE, Good.WHEAT))]
    train = train_calling_at(Stop((1, 1), [*mixes]), Stop((5, 5)), Stop((9, 9)))

    carried = carried_in(train, 1)

    assert carried == [Good.WHEAT, Good.APPLES, Good.MAIZE]


@pytest.mark.parametrize(
    ("carried", "to", "order"), [(0, 2, [1, 2, 0]), (2, 0, [2, 0, 1]), (1, 2, [0, 2, 1])]
)
def test_a_stop_dropped_on_another_takes_its_place_and_the_rest_keep_their_order(
    carried: int, to: int, order: list[int]
) -> None:
    _, railway = joined_stations()
    stops = [Stop((1, 1), [Good.WHEAT]), Stop((5, 5)), Stop((9, 9), [Good.COAL])]
    train = train_calling_at(*stops)

    TrainsWindow()._carry_stop(railway, train, carried, to)

    assert train.stops == [stops[index] for index in order]


def test_the_first_stop_offers_what_the_train_brings_back_from_the_last() -> None:
    train = train_calling_at(Stop((1, 1)), Stop((5, 5)), Stop((9, 9), [Good.WHEAT]))

    carried = carried_in(train, 0)

    assert carried == [Good.WHEAT]


def test_goods_are_never_offered_for_the_ride_right_back_to_where_the_train_took_them_on() -> None:
    there_and_back = train_calling_at(
        Stop((1, 1), [Good.CHICKENS, Good.MILK]), Stop((3, 3), refuel_only=True), Stop((5, 5))
    )

    carried = carried_in(there_and_back, 2)

    assert carried == []


def test_a_stop_offers_up_to_what_the_trains_cars_bring_from_the_one_before() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop((6, 3), [Good.APPLES, Good.APPLES]), Stop((6, 20)), Stop((6, 27))]
    car = railway.car_capacity(Good.APPLES, train.engine)

    brought = [brought_in(railway, train, index) for index in (0, 1)]

    assert brought == [{}, {Good.APPLES: 2 * car}]


def test_the_list_draws_a_twenty_five_car_train_led_by_a_dining_car(gui: None) -> None:
    _, railway = joined_stations()
    railway.finances.cash = 1e9
    railway.buy()
    train = railway.trains[0]
    train.cars = [Car(Good.PASSENGERS, dining=True)]
    train.cars += [Car(Good.COAL, load=5.0) for _ in range(24)]
    window = TrainsWindow(open=True)

    draw_frames(window, railway)

    assert window.chosen == train.name


@pytest.fixture
def gui(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with gui_context():
        monkeypatch.setattr(
            hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture()
        )
        yield


def test_the_buy_button_stays_at_the_top_while_a_long_list_of_trains_scrolls(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    railway.finances.cash = 1e9
    for _ in range(60):
        railway.buy()
    window = TrainsWindow(open=True)
    land = plain_land(railway)
    scrolls: list[float] = []
    button = imgui.button

    def watched(label: str, size: tuple[float, float] = (0, 0)) -> bool:
        if "Buy a train" in label:
            scrolls.append(imgui.get_scroll_max_y())
        return button(label, size)

    monkeypatch.setattr(imgui, "button", watched)

    for _ in range(3):
        imgui.new_frame()
        window.draw(railway, lambda _: {}, land, picture)
        imgui.end_frame()

    assert scrolls[-1] == 0.0


def picture(
    _: str, __: int, ___: str | None = None
) -> tuple[imgui.ImTextureRef, tuple[float, float]]:
    return imgui.ImTextureRef(1), (40.0, 20.0)


def draw_frames(window: TrainsWindow, railway: Railway, count: int = 2) -> None:
    land = plain_land(railway)
    for _ in range(count):
        imgui.new_frame()
        window.draw(railway, lambda _: {}, land, picture)
        imgui.end_frame()


def pressing(monkeypatch: pytest.MonkeyPatch, wanted: str) -> None:
    button = imgui.button

    def pressed(label: str, size: tuple[float, float] = (0, 0)) -> bool:
        return button(label, size) or wanted in label

    monkeypatch.setattr(imgui, "button", pressed)


def test_a_train_bought_for_a_schedule_runs_it_and_the_buy_screen_closes(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    first = railway.buy()
    assert first is not None
    routed(railway, first, [Stop((6, 3)), Stop((6, 20))])
    schedule = railway.schedules.of(first)
    window = TrainsWindow(open=True)
    window.buy.open_for(schedule)
    pressing(monkeypatch, "Buy for")

    draw_frames(window, railway, 1)
    train = railway.trains[-1]

    assert len(railway.trains) == 2
    assert train.schedule == first.schedule
    assert window.chosen == train.name
    assert not window.buy.open


def test_a_train_bought_for_a_schedule_without_stops_shows_that_schedule_to_give_it_stops(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    schedule = railway.schedules.new()
    window = TrainsWindow(open=True)
    window.buy.open_for(schedule)
    pressing(monkeypatch, "Buy for")

    draw_frames(window, railway, 3)

    assert [train.schedule for train in railway.trains] == [schedule.name]
    assert window.chosen_schedule == schedule.name
    assert window.tab == SCHEDULES


def test_the_buy_screen_opens_on_the_first_engine_that_can_run_the_schedule(gui: None) -> None:
    _, railway = joined_stations()
    railway.year = 1852
    schedule = railway.schedules.new()
    schedule.stops = [Stop((6, 3)), Stop((6, 20))]
    railway.schedules.settle(schedule)
    window = TrainsWindow(open=True)
    window.buy.open_for(schedule)

    draw_frames(window, railway)

    first = next(name for _, group in engines_by_kind(railway.newest_engines()) for name in group)
    assert railway.schedules.cannot_run(schedule, first)
    assert window.buy.engine is not None
    assert not railway.schedules.cannot_run(schedule, window.buy.engine)


def test_selling_a_train_shows_no_other_so_a_second_click_sells_nothing(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    railway.finances.cash = 1e9
    for _ in range(3):
        railway.buy()
    window = TrainsWindow(open=True)
    pressing(monkeypatch, trains_window.SELL_LABEL)

    draw_frames(window, railway, 3)

    assert len(railway.trains) == 2
    assert window.chosen == ""


def test_without_a_schedule_open_no_train_can_be_bought(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    window = TrainsWindow(open=True)
    pressing(monkeypatch, "Buy a train")

    draw_frames(window, railway, 3)

    assert not window.buy.open
    assert railway.trains == []


def test_a_train_running_another_schedule_is_added_from_the_list_of_trains(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    railway.finances.cash = 1e9
    first, second = railway.buy(), railway.buy()
    assert first is not None and second is not None
    window = showing_schedule(first)
    draw_frames(window, railway, 1)
    begin_combo, end_combo = imgui.begin_combo, imgui.end_combo
    opened: list[bool] = []

    def open_add_train(label: str, preview: str, flags: int = 0) -> bool:
        opened.append(label == "##add train")
        return opened[-1] or begin_combo(label, preview, flags)

    def close_add_train() -> None:
        if not opened.pop():
            end_combo()

    monkeypatch.setattr(imgui, "begin_combo", open_add_train)
    monkeypatch.setattr(imgui, "end_combo", close_add_train)
    monkeypatch.setattr(imgui, "selectable", picking_selectable(second.name))

    draw_frames(window, railway, 1)

    assert second.schedule == first.schedule


def picking_selectable(name: str) -> Callable[..., tuple[bool, bool]]:
    selectable = imgui.selectable

    def picked(label: str, selected: bool, *args: object) -> tuple[bool, bool]:
        clicked, on = selectable(label, selected, *args)
        return clicked or label.endswith(f"##{name}"), on

    return picked


def test_every_engine_is_listed_in_the_order_it_comes_on_sale(gui: None) -> None:
    groups = all_engines()

    names = [name for _, group in groups for name in group]
    assert sorted(names) == sorted(ENGINES)
    for _, group in groups:
        assert [ENGINES[name].opens[1] for name in group] == sorted(
            ENGINES[name].opens[1] for name in group
        )


def test_clicking_a_train_in_a_schedules_table_opens_that_train(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    window = showing_schedule(train)
    draw_frames(window, railway, 2)
    monkeypatch.setattr(window.schedule_table, "draw", lambda *args, **kwargs: (train.name, False))

    draw_frames(window, railway, 3)

    assert window.chosen == train.name
    assert window.tab == TRAINS


def test_closing_the_trains_window_closes_the_buy_screen_too(gui: None) -> None:
    _, railway = joined_stations()
    window = TrainsWindow(open=False)
    window.buy.open_for(railway.schedules.new())

    draw_frames(window, railway, 1)

    assert not window.buy.open


def test_an_express_shows_its_dining_car_and_dearer_fares_among_its_figures() -> None:
    figures = dict(engine_figures(ENGINES["shinkansen"]))

    pulls, fares = figures["Pulls up to"], figures["Fares"]

    assert pulls.endswith("coaches and a dining car")
    assert fares == "2 times, no goods"


def test_an_engines_figures_show_what_it_costs_to_run_and_how_far_it_runs_between_stops() -> None:
    engine = ENGINES["planet"]

    figures = dict(engine_figures(engine))

    assert figures["Costs to run"] == "$13.40 a cell, crew of 3"
    assert figures["Range"] == "21 cells"


def test_an_engines_figures_say_which_supply_level_put_it_on_sale_and_when_it_was_first_built() -> (
    None
):
    figures = dict(engine_figures(ENGINES["dx_goods"], opened=OPENED_BY["dx_goods"]))

    assert figures["On sale from"] == "Coal supply 12"
    assert figures["First built"] == str(ENGINES["dx_goods"].year)


def test_a_train_whose_way_between_two_stops_is_longer_than_its_fuel_is_warned_of() -> None:
    _, railway = joined_stations()
    train = Train("Test", [Stop((6, 3)), Stop((6, 20))], engine="penydarren")

    warning = train_warning(railway, train)

    assert warning.startswith(f"From {railway.name_of((6, 3))} to {railway.name_of((6, 20))} is ")
    assert warning.endswith("Add a stop between them to refuel at.")


def test_stop_cards_warn_of_the_fuel_of_the_schedules_weakest_train_not_the_engine_standing_in() -> (
    None
):
    window = TrainsWindow()
    window._riders = [Train("A", engine="f7"), Train("B", engine="flying_scotsman")]

    engine = window._fuel_engine(Train("Schedule", engine="big_boy"))

    assert engine == "flying_scotsman"


def test_stop_cards_of_a_schedule_run_by_electric_trains_warn_of_no_fuel() -> None:
    window = TrainsWindow()
    window._riders = [Train("A", engine="ae36")]

    engine = window._fuel_engine(Train("Schedule", engine="big_boy"))

    assert not ENGINES[engine].tank


def test_stop_cards_of_a_schedule_with_no_trains_warn_of_the_engine_standing_in() -> None:
    window = TrainsWindow()

    engine = window._fuel_engine(Train("Schedule", engine="big_boy"))

    assert engine == "big_boy"


def routed(railway: Railway, train: Train, stops: list[Stop]) -> list[Stop]:
    schedule = railway.schedules.of(train)
    assert schedule is not None
    schedule.stops = stops
    railway.schedules.settle(schedule)
    return schedule.stops


def showing_schedule(train: Train) -> TrainsWindow:
    window = TrainsWindow(open=True, chosen_schedule=train.schedule)
    window._pick_tab = SCHEDULES
    return window


def test_stop_cards_scrolled_out_of_sight_are_not_drawn(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    routed(railway, train, [Stop((6, 3) if index % 2 else (6, 20)) for index in range(12)])
    window = showing_schedule(train)
    draw_frames(window, railway, 4)
    drawn: list[int] = []
    card = TrainsWindow._draw_stop

    def counted(self: TrainsWindow, *args: object) -> bool:
        drawn.append(1)
        return card(self, *args)

    monkeypatch.setattr(TrainsWindow, "_draw_stop", counted)

    draw_frames(window, railway, 1)

    assert 0 < len(drawn) < len(train.stops)


@pytest.mark.parametrize("ridden", [False, True])
def test_every_stop_of_a_schedule_can_be_removed(
    gui: None, monkeypatch: pytest.MonkeyPatch, ridden: bool
) -> None:
    _, railway = joined_stations()
    stops = [Stop((6, 3), [Good.PASSENGERS]), Stop((6, 20), [Good.COAL])]
    schedule = railway.schedules.new()
    schedule.stops = stops
    if ridden:
        train = railway.buy()
        assert train is not None
        routed(railway, train, stops)
        schedule = railway.schedules.of(train)
    window = TrainsWindow(open=True, chosen_schedule=schedule.name)
    window._pick_tab = SCHEDULES
    draw_frames(window, railway)
    button = kit.round_button

    def pressed(icon: str, key: str, *args: object, **named: object) -> bool:
        return button(icon, key, *args, **named) or key == "##remove stop"

    monkeypatch.setattr(kit, "round_button", pressed)

    draw_frames(window, railway, 4)
    window._pick_tab = TRAINS
    draw_frames(window, railway)

    assert schedule.stops == []


def test_the_cargo_line_says_goods_earn_freight_for_what_buildings_take() -> None:
    ride = Ride(
        cells=10.0, cargo=120.0, fuel=5.0, loaded_cars=3.0, empty_cars=0.0, loaded=1, empty=0
    )

    label, amount, tip = ride_rows(ride)[0]

    assert (label, amount) == ("Cargo", 120.0)
    assert "what the buildings around would take at once" in tip
    assert "the rest waits at the station" in tip


def test_a_schedules_only_stop_shows_what_its_station_has_to_send_on(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    railway.station_goods((6, 3)).stockpile = {Good.COAL: 200.0, Good.WHEAT: 50.0}
    schedule = railway.schedules.new()
    schedule.stops.append(Stop((6, 3)))
    window = TrainsWindow(open=True, chosen_schedule=schedule.name)
    window._pick_tab = SCHEDULES
    shown: list[list[object]] = []
    monkeypatch.setattr(
        trains_window, "draw_flows", lambda flows, *_, **__: shown.append([f.key for f in flows])
    )

    draw_frames(window, railway)

    assert shown[-1] == [Good.COAL, Good.WHEAT]


def test_a_stop_card_stays_open_when_its_first_car_is_added(gui: None) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    stops = routed(railway, train, [Stop((6, 3)), Stop((6, 20))])
    window = showing_schedule(train)
    draw_frames(window, railway)
    stops[1].add_car(Good.COAL)

    draw_frames(window, railway)

    assert window._folded[(train.schedule, 1)]


def test_moving_a_stop_later_swaps_it_with_the_next_keeping_its_cars_and_folding(
    gui: None,
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop((6, 3), [Good.COAL]), Stop((6, 20)), Stop((6, 3), [Good.WHEAT])]
    train.heading = 2
    window = TrainsWindow(open=True, chosen=train.name)
    window._folded = {(train.name, 0): False, (train.name, 1): True}

    window._move_stop(train, 0, 1)

    assert [stop.cars for stop in train.stops] == [[], [Good.COAL], [Good.WHEAT]]
    assert window._folded == {(train.name, 0): True, (train.name, 1): False}
    assert train.heading == 1


def test_a_schedules_trains_are_held_from_a_change_of_its_cars_until_done(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    stops = routed(railway, train, [Stop((6, 3), [Good.COAL]), Stop((6, 20))])
    window = showing_schedule(train)
    held: list[bool] = []

    def look() -> None:
        draw_frames(window, railway, 3)
        held.append(railway.schedules.holds(train))

    look()
    stops[0].add_car(Good.WHEAT)
    look()
    with monkeypatch.context() as done:
        pressing(done, "  Done")
        draw_frames(window, railway)
    look()
    stops[0].add_car(Good.WHEAT)
    look()
    window.open = False
    look()

    assert held == [False, True, False, True, False]


def test_a_schedule_without_cars_holds_its_trains_as_soon_as_it_is_opened(gui: None) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    routed(railway, train, [Stop((6, 3)), Stop((6, 20))])

    draw_frames(showing_schedule(train), railway, 3)

    assert railway.schedules.holds(train)


def test_a_good_dropped_on_an_empty_place_makes_a_car_of_it(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    stops = routed(railway, train, [Stop((6, 3)), Stop((6, 20))])
    window = showing_schedule(train)
    window._folded = {(train.schedule, 0): True, (train.schedule, 1): False}
    dropped = iter([Good.COAL])
    monkeypatch.setattr(trains_window, "_good_dropped", lambda: next(dropped, None))

    draw_frames(window, railway)

    assert stops[0].cars == [Good.COAL]


def test_the_plus_over_a_car_adds_another_like_it(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    mix = Mix((Good.COAL, Good.WHEAT))
    stops = routed(railway, train, [Stop((6, 3), [mix, Good.MAIL], [True, False]), Stop((6, 20))])
    window = showing_schedule(train)
    clicked = iter([True])
    monkeypatch.setattr(trains_window, "_copy_over", lambda: next(clicked, False))

    draw_frames(window, railway)

    assert stops[0].cars == [mix, mix, Good.MAIL]
    assert stops[0].car_waits() == [True, True, False]


def test_what_follows_a_stops_cars_stays_put_when_its_first_car_is_added(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    stops = routed(railway, train, [Stop((6, 3)), Stop((6, 20))])
    window = showing_schedule(train)
    window._folded = {(train.schedule, 0): True, (train.schedule, 1): False}
    below: list[float] = []
    cars = TrainsWindow._draw_cars

    def measured(self: TrainsWindow, *args: object) -> None:
        cars(self, *args)
        below.append(imgui.get_cursor_pos_y())

    monkeypatch.setattr(TrainsWindow, "_draw_cars", measured)
    draw_frames(window, railway)
    empty = below[-1]
    stops[0].add_car(Good.COAL)

    draw_frames(window, railway)

    assert below[-1] == empty


def test_the_buy_button_stays_in_sight_under_the_engines_figures(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(buy_train, "PICTURE_HEIGHT", 600.0)
    _, railway = joined_stations()
    first = railway.buy()
    assert first is not None
    routed(railway, first, [Stop((6, 3)), Stop((6, 20))])
    window = TrainsWindow(open=True)
    window.buy.open_for(railway.schedules.of(first))
    land = plain_land(railway)
    places: list[tuple[float, float]] = []
    button = imgui.button

    def watched(label: str, size: tuple[float, float] = (0, 0)) -> bool:
        clicked = button(label, size)
        if "Buy for" in label:
            shown = imgui.internal.get_current_window().inner_clip_rect.max.y
            places.append((imgui.get_item_rect_max().y, shown))
        return clicked

    def tall_picture(_: str, __: int) -> tuple[imgui.ImTextureRef, tuple[float, float]]:
        return imgui.ImTextureRef(1), (40.0, 70.0)

    monkeypatch.setattr(imgui, "button", watched)

    for _ in range(3):
        imgui.new_frame()
        window.draw(railway, lambda _: {}, land, tall_picture)
        imgui.end_frame()

    bottom, edge = places[-1]
    assert bottom <= edge


@pytest.mark.parametrize(
    ("tonnes", "text"), [(12.5, "12.5"), (24.48, "24.5"), (12.0, "12"), (1234.0, "1,234")]
)
def test_tonnes_show_to_a_tenth_so_two_half_tonne_cars_do_not_look_as_if_they_fit(
    tonnes: float, text: str
) -> None:
    shown = tonnes_text(tonnes)

    assert shown == text


@pytest.mark.parametrize("engine", ["planet", "stirling", "novelty", "dx_goods"])
def test_the_table_draws_a_train_of_every_category_with_its_framed_engine(
    gui: None, engine: str
) -> None:
    _, railway = joined_stations()
    railway.finances.cash = 1e9
    railway.buy()
    train = railway.trains[0]
    train.engine = engine
    train.stops = [Stop(cell, [Good.PASSENGERS]) for cell in railway.stations()]
    window = TrainsWindow(open=True)

    draw_frames(window, railway)

    assert window.chosen == train.name


def test_goods_to_load_come_by_what_the_next_stop_wants_most_or_by_what_waits_most() -> None:
    demand = StationDemand(capacity={Need.FOOD: 40.0, Need(Good.PASSENGERS.value): 300.0})
    offers = [
        Offer(Good.COAL, 500.0, 0.0),
        Offer(Good.WHEAT, 80.0, 0.0),
        Offer(Good.PASSENGERS, 20.0, 0.0),
    ]

    wanted = [o.good for o in sort_offers(offers, demand, by_wanted=True)]
    waiting = [o.good for o in sort_offers(offers, demand, by_wanted=False)]

    assert wanted == [Good.PASSENGERS, Good.WHEAT, Good.COAL]
    assert waiting == [Good.COAL, Good.WHEAT, Good.PASSENGERS]


@pytest.mark.parametrize("one_town", [True, False])
def test_passengers_show_as_wanted_only_at_a_station_of_another_town(
    gui: None, monkeypatch: pytest.MonkeyPatch, one_town: bool
) -> None:
    _, railway = joined_stations()
    monkeypatch.setattr(railway, "same_town", lambda *_: one_town)
    railway.station_goods((6, 3)).stockpile[Good.PASSENGERS] = 40.0
    railway.station_demand((6, 20)).capacity = {Need.PASSENGERS: 60.0}
    schedule = railway.schedules.new()
    schedule.stops = [Stop((6, 3), [Good.PASSENGERS]), Stop((6, 20))]
    window = TrainsWindow(open=True, chosen_schedule=schedule.name)
    window._pick_tab = SCHEDULES
    offered: list[tuple[object, bool]] = []
    monkeypatch.setattr(
        trains_window,
        "_offer_card",
        lambda goods, wanted: offered.append((goods.key, wanted)) or imgui.button("card"),
    )

    draw_frames(window, railway)

    assert set(offered) == {(Good.PASSENGERS, not one_town)}


def test_the_schedules_tab_shows_the_first_schedule_with_its_trains_and_stops(gui: None) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    routed(railway, train, [Stop((6, 3), [Good.COAL]), Stop((6, 20))])
    window = TrainsWindow(open=True)
    window._pick_tab = SCHEDULES

    draw_frames(window, railway)

    assert window.tab == SCHEDULES
    assert window.chosen_schedule == train.schedule


def test_a_schedules_stops_hold_cars_for_the_biggest_engine_on_sale_not_only_its_trains() -> None:
    _, railway = joined_stations()
    railway.year = 1850
    train = railway.buy("novelty")
    assert train is not None

    schedule = railway.schedules.of(train)
    assert schedule is not None

    engine = railway.schedules.biggest_engine(schedule)

    assert ENGINES[engine].cars > ENGINES["novelty"].cars


def test_a_schedules_stop_says_how_many_of_its_cars_its_trains_take(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    routed(railway, train, [Stop((6, 3), [Good.MAIL] * 5), Stop((6, 20))])
    window = showing_schedule(train)
    window._folded = {(train.schedule, 0): True}
    notes: list[str] = []
    monkeypatch.setattr("railroads.ui.trains_window.colored", lambda _, text: notes.append(text))

    draw_frames(window, railway, 3)

    assert any(note.endswith("take the first 3") for note in notes)


def test_a_trains_view_shows_its_stops_without_cards_to_change_them(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    routed(railway, train, [Stop((6, 3), [Good.COAL]), Stop((6, 20))])
    window = TrainsWindow(open=True, chosen=train.name)
    cards: list[int] = []
    monkeypatch.setattr(TrainsWindow, "_draw_stop", lambda *_: cards.append(1))

    draw_frames(window, railway, 3)

    assert cards == []
    assert len(train.stops) == 2


@pytest.mark.parametrize(("on_sale", "said"), [(["novelty"], True), (["novelty", "planet"], False)])
def test_a_schedule_with_no_trains_says_when_no_engine_on_sale_could_run_it(
    gui: None, monkeypatch: pytest.MonkeyPatch, on_sale: list[str], said: bool
) -> None:
    _, railway = joined_stations()
    railway.year = 1850
    schedule = railway.schedules.new()
    schedule.stops = [Stop((6, 3)), Stop((6, 20))]
    monkeypatch.setattr(railway, "engines", lambda: on_sale)
    window = TrainsWindow(open=True, chosen_schedule=schedule.name)
    window._pick_tab = SCHEDULES
    notes: list[str] = []
    monkeypatch.setattr("railroads.ui.trains_window.colored", lambda _, text: notes.append(text))

    draw_frames(window, railway, 3)

    assert any("No engine on sale could run it" in note for note in notes) == said


def test_a_locked_car_waiting_empty_is_drawn_with_the_good_nearest_to_filling_it(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    mix = Mix((Good.WHEAT, Good.APPLES))
    train.stops = [Stop((6, 3), [mix], waits=[True]), Stop((6, 20))]
    size = railway.car_capacity(Good.APPLES, train.engine, mix)
    railway.station_goods((6, 3)).stockpile[Good.APPLES] = size / 2
    railway.run(0.1)
    drawn = []
    chip = trains_window.car_chip
    monkeypatch.setattr(
        trains_window,
        "car_chip",
        lambda key, good, load=None, *rest, **named: (
            drawn.append((key, good, load)) or chip(key, good, load, *rest, **named)
        ),
    )

    draw_frames(TrainsWindow(open=True, chosen=train.name), railway)

    assert ("pulled0", Good.APPLES, size / 2) in drawn


def test_hovering_a_car_on_a_trains_stops_shows_on_its_map_where_that_good_is_wanted(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    routed(railway, train, [Stop((6, 3), [Good.COAL]), Stop((6, 20))])
    window = TrainsWindow(open=True, chosen=train.name)
    monkeypatch.setattr(imgui, "is_item_hovered", lambda *_: True)

    draw_frames(window, railway, 2)

    assert window.map.good == Good.COAL


def test_a_long_table_scrolls_far_enough_to_show_its_last_train(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = [Row(Train(f"Train {number:02}"), f"Train {number:02}") for number in range(60)]
    table = TrainTable()
    reach: list[float] = []
    draw_row = TrainTable._draw_row

    def measured(self: TrainTable, *args: object) -> bool:
        reach.append(imgui.get_scroll_max_y() + imgui.get_window_height())
        return draw_row(self, *args)

    monkeypatch.setattr(TrainTable, "_draw_row", measured)

    for _ in range(3):
        imgui.new_frame()
        imgui.set_next_window_size((900.0, 400.0))
        imgui.begin("table")
        table.draw(rows, None, picture)
        imgui.end()
        imgui.end_frame()

    assert reach[-1] >= len(rows) * row_pitch()


@pytest.mark.parametrize(("used", "wanted"), [(0.0, True), (40.0, False)])
def test_a_good_is_outlined_as_wanted_only_while_the_next_stop_is_short_of_what_it_meets(
    used: float, wanted: bool
) -> None:
    demand = StationDemand(capacity={Need.FOOD: 40.0}, used={Need.FOOD: used})

    shown = wanted_next(demand, Good.WHEAT)

    assert shown == wanted


def test_clicking_a_good_of_a_car_of_several_takes_it_off_the_car(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    railway.year = 1880
    stops = routed(railway, train, [Stop((6, 3), [Mix((Good.WHEAT, Good.APPLES))]), Stop((6, 20))])
    window = showing_schedule(train)
    monkeypatch.setattr(trains_window, "mixed_chip", lambda *_, **__: Good.APPLES)

    draw_frames(window, railway, 2)

    assert stops[0].cars == [Good.WHEAT]


def test_a_car_given_its_own_good_again_is_still_a_car_of_it_that_a_click_takes_off(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    railway.year = 1880
    stops = routed(railway, train, [Stop((6, 3), [Good.APPLES]), Stop((6, 20))])
    window = showing_schedule(train)
    taken = railway.take_too(train, stops[0], 0, Good.APPLES)
    monkeypatch.setattr(trains_window, "car_chip", lambda *_, **__: True)

    draw_frames(window, railway, 2)

    assert not taken
    assert stops[0].cars == []


def test_an_engine_off_sale_says_what_opens_it() -> None:
    text = buy_train.off_sale("gtel")

    assert "On sale from Oil and fuel supply 26" in text


def test_a_frame_draws_one_new_small_picture_once_its_time_is_up(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(buy_train, "THUMB_SECONDS", -1.0)
    _, railway = joined_stations()
    schedule = railway.schedules.new()
    screen = buy_train.BuyScreen()
    screen.open_for(schedule)
    every = all_engines()
    drawn: list[str] = []

    def picture(name: str, _: int) -> tuple[imgui.ImTextureRef, tuple[float, float]]:
        drawn.append(name)
        return imgui.ImTextureRef(1), (40.0, 20.0)

    def frame() -> None:
        imgui.new_frame()
        screen.draw(railway, every, every, lambda *_: "", picture)
        imgui.end_frame()

    frame()
    first = set(drawn)
    frame()

    assert first == {every[0][1][0]}
    assert len(set(drawn)) == 2


def test_the_help_draws_the_same_rules_of_loading_cars_as_the_mark_over_the_stops(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    heads: list[str] = []
    monkeypatch.setattr(help_window, "section", heads.append)
    imgui.new_frame()
    imgui.begin("help")

    help_window._draw_guide(trains_window.LOADING_GUIDE)

    imgui.end()
    imgui.end_frame()
    assert heads == ["Kinds of cars", "Lock open", "Lock shut", "The train"]
