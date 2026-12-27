import pytest
from imgui_bundle import imgui  # noqa: TID251
from screens import FakeTexture, gui_context

from railroads.sim.demand import StationDemand
from railroads.sim.goods import Good, Need
from railroads.sim.station_goods import StationGoods
from railroads.ui import glyphs, station_stock
from railroads.ui.glyphs import Glyph
from railroads.ui.palette import BONE, MADE_FILL
from railroads.ui.station_stock import (
    CARD_HEIGHT,
    HEAD_HEIGHT,
    LEAST_FILL,
    OTHERS,
    Flow,
    GoodsFilter,
    GoodsRow,
    Rest,
    category_of,
    demand_flows,
    draw_flow,
    fill_height,
    full_cars,
    short_amount,
    supply_flows,
    with_travellers,
)


def test_a_need_falls_in_the_category_of_the_goods_that_meet_it() -> None:
    categories = category_of(Need.FOOD), category_of(Good.IRON)

    assert categories == ("Food and drink", OTHERS)


def test_a_filter_for_goods_in_stock_leaves_out_what_the_station_does_not_hold() -> None:
    kept = GoodsFilter(in_stock=True)
    rows = [GoodsRow(Good.COAL, held=12.0), GoodsRow(Good.WHEAT, wanted=40.0)]

    shown = [row.key for row in rows if kept.keeps(row)]

    assert shown == [Good.COAL]


def test_a_search_finds_a_need_by_the_goods_that_meet_it() -> None:
    kept = GoodsFilter(search="  Bread ")

    found = kept.keeps(GoodsRow(Need.FOOD, wanted=40.0))

    assert found


def test_a_search_matching_a_stations_name_keeps_all_its_goods() -> None:
    kept = GoodsFilter(search="ash")
    rows = [GoodsRow(Good.COAL, held=12.0), GoodsRow(Good.WHEAT, wanted=40.0)]

    by_name, by_goods = kept.station_rows("Ashby", rows), kept.station_rows("Barton", rows)

    assert (by_name, by_goods) == (rows, None)


def test_a_stations_goods_are_counted_in_full_cars_rounded_down() -> None:
    counts = full_cars(23.0, 8.0), full_cars(0.3 * 3, 0.3), full_cars(5.0, 0.0)

    assert counts == (2, 3, 0)


def test_amounts_are_written_short_enough_for_a_card() -> None:
    written = [short_amount(amount) for amount in (12_400.0, 1_234.0, 1_000.0, 12.4, 0.5)]

    assert written == ["12k", "1.2k", "1k", "12", "0.5"]


def test_supply_shows_what_trains_brought_though_nothing_around_makes_it() -> None:
    goods = StationGoods(stockpile={Good.COAL: 10.0})
    goods.bring(Good.WHEAT, {(1, 1): 40.0})

    supply = [(flow.key, flow.amount, flow.most) for flow in supply_flows(goods, {})]

    assert supply == [(Good.WHEAT, 40.0, 0.0), (Good.COAL, 10.0, 0.0)]


def test_supply_shows_all_the_station_holds_with_last_months_the_average_and_the_most() -> None:
    goods = StationGoods(stockpile={Good.COAL: 80.0})
    goods.bring(Good.COAL, {(1, 1): 5.0})
    for came in (10.0, 20.0, 60.0):
        goods.count_month({Good.COAL: came})

    coal = supply_flows(goods, {Good.COAL: (60.0, 100.0)})[0]

    assert (coal.amount, coal.last, coal.average, coal.most) == (85.0, 60.0, 30.0, 100.0)


def test_a_little_still_shows_in_a_bar_and_nothing_leaves_it_empty() -> None:
    nothing, little, half = (fill_height(share) for share in (0.0, 0.01, 0.5))

    assert nothing == 0.0
    assert little == LEAST_FILL
    assert half == CARD_HEIGHT / 2


def test_a_full_half_of_a_goods_card_fills_it_to_the_top_of_its_head() -> None:
    tall = HEAD_HEIGHT + CARD_HEIGHT

    full, half = fill_height(1.0, tall), fill_height(0.5, tall)

    assert (full, half) == (tall, tall / 2)


@pytest.mark.parametrize(("held", "white"), [(0.0, 0.0), (50.0, 0.0), (100.0, 1.0)])
def test_the_warehouse_over_a_stockpile_is_white_once_the_filling_is_behind_it(
    monkeypatch: pytest.MonkeyPatch, held: float, white: float
) -> None:
    shares: dict[int, float] = {}

    def watched(
        draw: imgui.ImDrawList, _: Glyph, at: tuple[float, float], size: float, colour: int
    ) -> None:
        low, high = draw.get_clip_rect_min().y, draw.get_clip_rect_max().y
        shares[colour] = max(0.0, min(high, at[1] + size) - max(low, at[1])) / size

    monkeypatch.setattr(station_stock, "draw_glyph", watched)
    monkeypatch.setattr(station_stock, "draw_badged_icon", lambda *_: None)
    coal = Flow(Good.COAL, held, 100.0, room=100.0)

    with gui_context():
        imgui.new_frame()
        imgui.set_next_window_size((300.0, 300.0))
        imgui.begin("window")
        draw_flow(coal, MADE_FILL)
        bone = station_stock.color_u32(BONE)
        imgui.end()
        imgui.render()

    assert shares.pop(bone) == pytest.approx(white)
    assert list(shares.values()) == [pytest.approx(1.0 - white)]


def test_demand_fills_by_what_was_met_of_the_most_wanted() -> None:
    demand = StationDemand()
    demand.turn_month({Need.FOOD: 80.0})
    demand.use(Need.FOOD, 30.0)
    demand.turn_month({Need.FOOD: 80.0})
    demand.use(Need.FOOD, 60.0)

    food = demand_flows(StationGoods(), demand)[0]

    assert (food.amount, food.share, food.last, food.lately) == (20.0, 0.75, 50.0, 0.375)


def test_a_need_not_counted_yet_shows_nothing_met() -> None:
    demand = StationDemand(capacity={Need.FOOD: 80.0})

    food = demand_flows(StationGoods(), demand)[0]

    assert (food.last, food.average, food.lately, food.usual) == (80.0, 80.0, 0.0, 0.0)


def test_only_the_train_brings_a_good_the_station_neither_holds_nor_gathers() -> None:
    apples = Flow(Good.APPLES, 0.0, 0.0, by_train=34.0)
    made_here = Flow(Good.APPLES, 0.0, 12.0, by_train=34.0)
    not_brought = Flow(Good.APPLES, 0.0, 0.0)

    shown = [(flow.only_by_train, flow.tagged) for flow in (apples, made_here, not_brought)]

    assert shown == [(True, False), (False, True), (False, False)]


def test_a_card_unfolds_once_the_cursor_stayed_on_it_and_folds_as_it_leaves() -> None:
    rest = Rest()
    for now in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0):
        rest.see(1, True, now)

    waiting, half, whole = (rest.unfolded(1, now) for now in (1.9, 2.1, 3.0))
    rest.see(1, False, 3.0)

    assert (waiting, half, whole) == (0.0, pytest.approx(0.5), 1.0)
    assert rest.unfolded(1, 3.0) == 0.0


def test_a_break_makes_the_cursors_rest_start_over() -> None:
    rest = Rest()
    rest.see(1, True, 0.0)
    rest.see(1, True, 3.0)

    unfolded = rest.unfolded(1, 3.5)

    assert unfolded == 0.0


def test_an_unfolded_card_stands_the_ones_after_it_aside(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(station_stock, "draw_badged_icon", lambda *_: None)
    monkeypatch.setattr(glyphs, "_texture", lambda *_: FakeTexture())
    monkeypatch.setattr(station_stock, "REST_SECONDS", 0.0)
    monkeypatch.setattr(station_stock, "UNFOLD_SECONDS", 0.01)
    coal = Flow(Good.COAL, 40.0, 60.0, 10.0, average=20.0, last=30.0, room=100.0)
    food = Flow(Need.FOOD, 40.0, 60.0, average=20.0, last=30.0, met=True)
    starts: list[float] = []

    with gui_context():
        for _ in range(8):
            io = imgui.get_io()
            io.delta_time = 1 / 60
            io.add_mouse_pos_event(120.0, 120.0)
            imgui.new_frame()
            imgui.set_next_window_pos((100.0, 100.0))
            imgui.begin("cards")
            imgui.set_cursor_screen_pos((110.0, 110.0))
            draw_flow(coal, MADE_FILL, button="coal")
            imgui.same_line(0, 10)
            starts.append(imgui.get_cursor_screen_pos().x)
            draw_flow(food, MADE_FILL)
            room = station_stock.unfold_room(coal)
            imgui.end()
            imgui.render()

    assert starts[-1] - starts[0] == pytest.approx(room, abs=1.0)


@pytest.mark.parametrize(
    ("on_category", "said"),
    [(Need.FRUIT, ["Fruit"]), (None, ["Apples"])],
)
def test_a_cards_tooltip_tells_of_the_category_whose_icon_the_mouse_is_on(
    monkeypatch: pytest.MonkeyPatch, on_category: Need | None, said: list[str]
) -> None:
    texts: list[str] = []
    monkeypatch.setattr(imgui, "text", texts.append)
    monkeypatch.setattr(imgui, "is_item_hovered", lambda *_: True)
    monkeypatch.setattr(station_stock, "draw_badged_icon", lambda *_: on_category)
    monkeypatch.setattr(glyphs, "_texture", lambda *_: FakeTexture())

    with gui_context():
        imgui.new_frame()
        imgui.begin("cards")
        draw_flow(Flow(Good.APPLES, 5.0, 10.0), MADE_FILL, lambda: imgui.text("Apples"))
        imgui.end()
        imgui.end_frame()

    assert texts == said


def test_a_station_just_built_already_says_how_many_passengers_and_mail_are_sent_there() -> None:
    demand = StationDemand(capacity={Need.PASSENGERS: 77.0, Need.MAIL: 30.0, Need.FOOD: 40.0})

    around = with_travellers({Good.WHEAT: (5.0, 9.0)}, demand)

    assert around == {
        Good.WHEAT: (5.0, 9.0),
        Good.PASSENGERS: (77.0, 77.0),
        Good.MAIL: (30.0, 30.0),
    }
