from collections.abc import Iterator

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, gui_context, plain_land

from builders import joined_stations
from railroads.sim.clock import QUARTER
from railroads.sim.goods import Good, Need
from railroads.sim.grids import Cell
from railroads.sim.railway import Railway
from railroads.sim.routes import build_station
from railroads.sim.trains import Stop, Train
from railroads.ui import palette
from railroads.ui.minimap import MapFrame, Panel
from railroads.ui.pixel.paper_shader import RUN
from railroads.ui.route_map import (
    EDGE_INSET,
    GLIDE_SECONDS,
    LEAST_MADE,
    LEAST_SHOWN,
    LEAST_WANTED,
    MOST_ZOOM,
    TOOLTIP_DELAY,
    Marks,
    RouteMap,
    add_stop,
    can_stop_at,
    edge_spot,
    free_spot,
    made_at,
    marks_at,
    railway_lines,
    rest_on,
    rounded,
    side_of,
    side_spot,
    station_at,
    track_lines,
    trains_shown,
    view_of,
)
from railroads.ui.station_offers import Offer

PANEL = Panel(100.0, 50.0, 400.0, 300.0)
MAP_SIZE = (40.0, 20.0)


def test_a_click_picks_the_station_drawn_nearest_it() -> None:
    spots = {(1, 1): (10.0, 10.0), (1, 2): (16.0, 10.0)}

    picked = station_at(spots, 14.0, 11.0, 9.0)

    assert picked == (1, 2)


def test_a_click_away_from_every_station_picks_none() -> None:
    spots = {(1, 1): (10.0, 10.0)}

    picked = station_at(spots, 30.0, 10.0, 9.0)

    assert picked is None


def test_a_station_off_the_map_is_pointed_at_from_the_edge_on_its_side() -> None:
    middle_y = PANEL.top + PANEL.height / 2

    spot = edge_spot(PANEL, PANEL.right + 200.0, middle_y, 10.0)

    assert spot == pytest.approx((PANEL.right - 10.0, middle_y))


def test_a_station_off_a_corner_is_pointed_at_from_inside_the_map() -> None:
    spot = edge_spot(PANEL, PANEL.left - 500.0, PANEL.top - 500.0, 10.0)

    assert PANEL.contains(*spot)
    assert spot[0] == pytest.approx(PANEL.left + 10.0) or spot[1] == pytest.approx(PANEL.top + 10.0)


def test_wheat_wanted_by_homes_for_food_and_by_a_bakery_is_marked_with_what_both_want() -> None:
    _, railway = joined_stations()
    demand = railway.station_demand((6, 3))
    demand.capacity = {Need.FOOD: 100.0, Need.WHEAT: 300.0, Need.COAL: 80.0}
    demand.homes = {Need.FOOD: 1.0, Need.COAL: 0.5}

    marks = marks_at(railway, Good.WHEAT, {})

    assert marks == {(6, 3): Marks(wanted=400.0)}


def test_a_station_is_marked_with_what_it_was_left_wanting_a_month_on_average() -> None:
    _, railway = joined_stations()
    demand = railway.station_demand((6, 3))
    demand.capacity = {Need.COAL: 300.0}
    for met in (300.0, 180.0, 60.0):
        demand.use(Need.COAL, met)
        demand.turn_month({Need.COAL: 300.0})

    marks = marks_at(railway, Good.COAL, {})

    assert marks == {(6, 3): Marks(wanted=pytest.approx(120.0))}


def test_mail_wanted_and_sent_at_a_station_is_marked_as_wanted_and_coming_there() -> None:
    _, railway = joined_stations()
    demand = railway.station_demand((6, 3))
    demand.capacity = {Need.MAIL: 30.0}
    demand.homes = {Need.MAIL: 0.8}
    made = {(6, 3): Offer(Good.MAIL, 0.0, LEAST_MADE + 5)}

    marks = marks_at(railway, Good.MAIL, made)

    assert marks == {
        (6, 3): Marks(wanted=pytest.approx(30.0), comes=pytest.approx((LEAST_MADE + 5) / QUARTER))
    }


def test_a_station_shows_what_comes_in_blue_and_what_is_wanted_in_brown_from_a_unit_a_month() -> (
    None
):
    mark = Marks(wanted=1_400.0, comes=12.0)
    little = Marks(wanted=LEAST_WANTED / 2, comes=12.0)

    parts, only_coming = mark.parts(), little.parts()

    assert parts == [("+12", palette.MADE_FILL), ("1.4k", palette.BRONZE_DARK)]
    assert only_coming == [("+12", palette.MADE_FILL)]


def test_a_good_comes_to_a_station_only_above_the_least_made() -> None:
    _, railway = joined_stations()
    made = {
        (6, 3): Offer(Good.COAL, 0.0, LEAST_MADE + 1),
        (6, 20): Offer(Good.COAL, 200.0, LEAST_MADE - 1),
    }

    marks = marks_at(railway, Good.COAL, made)

    assert marks == {(6, 3): Marks(comes=pytest.approx((LEAST_MADE + 1) / QUARTER))}


def test_a_good_wanted_and_made_nowhere_marks_no_station() -> None:
    _, railway = joined_stations()
    railway.station_demand((6, 3)).capacity = {Need.FOOD: 30.0}

    marks = marks_at(railway, Good.DIAMONDS, {})

    assert marks == {}


@pytest.mark.parametrize(
    ("x", "y", "side"),
    [
        (PANEL.right + 300.0, PANEL.top + 10.0, "right"),
        (PANEL.left - 50.0, PANEL.bottom + 400.0, "bottom"),
        (PANEL.left - 400.0, PANEL.top - 50.0, "left"),
    ],
)
def test_a_station_off_the_map_is_summed_up_at_the_side_it_lies_beyond(
    x: float, y: float, side: str
) -> None:
    found = side_of(PANEL, x, y)

    assert found == side


def test_a_good_is_made_where_buildings_around_make_it_or_where_it_waits() -> None:
    _, railway = joined_stations()
    railway.station_goods((6, 20)).stockpile[Good.COAL] = 12.0
    made = {(6, 3): {Good.COAL: 30.0}, (6, 20): {}}

    found = made_at(railway, Good.COAL, made.__getitem__)

    assert {station: (o.gathered, o.waiting) for station, o in found.items()} == {
        (6, 3): (30.0, 0.0),
        (6, 20): (0.0, 12.0),
    }


def test_a_good_made_and_waiting_nowhere_is_made_at_no_station() -> None:
    _, railway = joined_stations()

    found = made_at(railway, Good.IRON, lambda _: {Good.COAL: 30.0})

    assert found == {}


def test_a_station_can_be_added_unless_the_train_already_ends_there() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    assert train is not None
    train.stops.append(Stop((6, 3)))

    add_stop(train, (6, 20))

    assert [stop.cell for stop in train.stops] == [(6, 3), (6, 20)]
    assert not can_stop_at(train, (6, 20))
    assert can_stop_at(train, (6, 3))


def test_the_whole_map_fits_the_panel_and_turns_points_into_spots_and_back() -> None:
    frame = MapFrame.of(PANEL, MAP_SIZE, 1.0)

    spot = frame.to_screen(30.0, 5.0)
    back = frame.to_map(*spot)

    assert PANEL.contains(*frame.to_screen(0.0, 10.0))
    assert PANEL.contains(*frame.to_screen(39.9, 10.0))
    assert back == pytest.approx((30.0, 5.0))


def test_zoomed_in_the_map_stays_on_the_map_near_its_edge() -> None:
    frame = MapFrame.of(PANEL, MAP_SIZE, 4.0, (0.0, 0.0))

    corner = frame.to_map(PANEL.left, PANEL.top)

    assert corner == pytest.approx((0.0, 0.0))
    assert frame.scale == pytest.approx(4 * PANEL.width / MAP_SIZE[0])


def test_zooming_keeps_the_map_point_under_the_mouse_in_place() -> None:
    route_map = RouteMap()
    frame = MapFrame.of(PANEL, MAP_SIZE, route_map.zoom)
    mouse = (PANEL.left + 240.0, PANEL.top + 160.0)
    under = frame.to_map(*mouse)

    route_map.zoom_at(frame, MAP_SIZE, *mouse, 3)

    zoomed = MapFrame.of(PANEL, MAP_SIZE, route_map.zoom, route_map.focus)
    assert route_map.zoom > 1.0
    assert zoomed.to_map(*mouse) == pytest.approx(under)


def test_zoom_stays_between_the_whole_map_and_the_closest_view() -> None:
    route_map = RouteMap()
    frame = MapFrame.of(PANEL, MAP_SIZE, route_map.zoom)

    route_map.zoom_at(frame, MAP_SIZE, PANEL.left, PANEL.top, -5)
    widest = route_map.zoom
    route_map.zoom_at(frame, MAP_SIZE, PANEL.left, PANEL.top, 100)

    assert widest == 1.0
    assert route_map.zoom == MOST_ZOOM


@pytest.fixture
def context(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with gui_context((800, 600)):
        monkeypatch.setattr(
            hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture()
        )
        imgui.new_frame()
        imgui.begin("map", None)
        yield
        imgui.end()
        imgui.render()


def test_track_pieces_end_to_end_are_drawn_as_one_line_in_order() -> None:
    pieces = np.array([[[1.0, 0.0], [1.5, 0.0], [2.0, 0.0]], [[0.0, 0.0], [0.5, 0.0], [1.0, 0.0]]])

    lines = track_lines(pieces, [False, False])
    points, double = lines[0]

    assert len(lines) == 1
    assert points[:, 0].tolist() == [0.0, 0.5, 1.0, 1.5, 2.0]
    assert not double


def test_track_splits_into_lines_where_three_pieces_meet_or_its_width_changes() -> None:
    meeting = np.array(
        [
            [[0.0, 0.0], [0.5, 0.0], [1.0, 0.0]],
            [[1.0, 0.0], [1.5, 0.0], [2.0, 0.0]],
            [[1.0, 0.0], [1.0, 0.5], [1.0, 1.0]],
            [[2.0, 0.0], [2.5, 0.0], [3.0, 0.0]],
        ]
    )

    lines = track_lines(meeting, [False, False, False, True])

    assert len(lines) == 4
    assert [double for _, double in lines].count(True) == 1


def test_the_sides_of_a_triangle_of_track_at_a_station_stay_joined_to_it_once_cut_round() -> None:
    tip = [1.0, 1.0]
    pieces = np.array(
        [
            [[0.0, 3.0], [0.5, 2.0], tip],
            [tip, [1.5, 2.0], [2.0, 3.0]],
            [[1.0, 0.0], [1.0, 0.5], tip],
        ]
    )

    lines = [rounded(points) for points, _ in track_lines(pieces, [True, True, False])]

    assert len(lines) == 3
    assert all(tip in (line[0].tolist(), line[-1].tolist()) for line in lines)


def test_the_zoom_buttons_zoom_on_the_middle_of_the_trains_stops() -> None:
    _, railway = joined_stations()
    grid = railway.constructions.tile_map.grid
    map_size = grid.size()
    train = railway.buy()
    assert train is not None
    train.stops = [Stop((6, 3)), Stop((6, 20))]
    route_map = RouteMap()
    frame = MapFrame.of(PANEL, map_size, route_map.zoom)

    route_map.zoom_on_stops(railway, train, frame, map_size, 6)

    zoomed = MapFrame.of(PANEL, map_size, route_map.zoom, route_map.focus)
    middle = (
        (grid.center(6, 3)[0] + grid.center(6, 20)[0]) / 2,
        (grid.center(6, 3)[1] + grid.center(6, 20)[1]) / 2,
    )
    left, top = zoomed.to_screen(*middle)
    assert route_map.zoom > 1.0
    assert PANEL.left < left < PANEL.right
    assert PANEL.top < top < PANEL.bottom


def test_a_stations_summary_waits_until_the_mouse_has_rested_on_it() -> None:
    hover, early = rest_on(None, (3, 4), 10.0)

    hover, still_early = rest_on(hover, (3, 4), 10.0 + TOOLTIP_DELAY / 2)
    _, rested = rest_on(hover, (3, 4), 10.0 + TOOLTIP_DELAY)

    assert (early, still_early, rested) == (False, False, True)


def test_moving_to_another_station_starts_the_wait_again() -> None:
    hover, _ = rest_on(None, (3, 4), 10.0)

    moved, shown = rest_on(hover, (5, 5), 10.0 + TOOLTIP_DELAY)

    assert moved == ((5, 5), 10.0 + TOOLTIP_DELAY)
    assert not shown


def test_the_tag_for_the_stations_off_a_side_stands_across_from_them(context: None) -> None:
    beyond = [(PANEL.left - 100.0, PANEL.top + 100.0), (PANEL.left - 300.0, PANEL.top + 200.0)]

    spot = side_spot(PANEL, "left", 80.0, beyond)

    assert spot == (PANEL.left + EDGE_INSET, pytest.approx(PANEL.top + 150.0))


def test_a_side_tag_slides_along_its_side_to_the_nearest_place_clear_of_the_others() -> None:
    start = (PANEL.left + 6.0, PANEL.top + 150.0)
    taken = [(PANEL.left, PANEL.top + 140.0, PANEL.left + 200.0, PANEL.top + 170.0)]

    at = free_spot(start, (80.0, 20.0), True, PANEL, taken)

    assert at[0] == start[0]
    assert at[1] - 10.0 >= PANEL.top + 170.0 or at[1] + 10.0 <= PANEL.top + 140.0
    assert abs(at[1] - start[1]) <= 32.0


def test_a_side_tag_with_no_place_clear_stays_where_it_was() -> None:
    start = (PANEL.left + 6.0, PANEL.top + 150.0)
    taken = [(PANEL.left, PANEL.top, PANEL.right, PANEL.bottom)]

    at = free_spot(start, (80.0, 20.0), True, PANEL, taken)

    assert at == start


def calling_at(railway: Railway, *stops: Cell) -> Train:
    train = railway.buy()
    assert train is not None
    train.stops = [Stop(cell) for cell in stops]
    return train


def spot_of(railway: Railway, cell: Cell) -> tuple[float, float]:
    x, y = railway.constructions.tile_map.grid.center(*cell)
    return float(x), float(y)


def test_a_train_loading_at_a_station_is_counted_there() -> None:
    _, railway = joined_stations()
    train = railway.buy()
    train.stops = [Stop((6, 3), [Good.WHEAT], waits=[True]), Stop((6, 20))]
    railway.run(0.1)

    running, standing = trains_shown(railway, [train])

    assert running == []
    assert standing == {(6, 3): 1}


def test_a_train_on_its_way_is_shown_where_it_runs_facing_the_way_it_goes() -> None:
    _, railway = joined_stations()
    train = calling_at(railway, (6, 3), (6, 20))
    railway.run(0.3)

    running, standing = trains_shown(railway, [train])

    assert running == [railway.position(train)]
    assert not standing


def test_a_train_off_the_map_on_its_way_to_another_schedule_is_not_shown() -> None:
    _, railway = joined_stations()
    train = calling_at(railway, (6, 3), (6, 20))
    train.away = 1.0

    running, standing = trains_shown(railway, [train])

    assert running == []
    assert not standing


def test_where_the_schedule_runs_is_one_line_there_and_back_and_no_track_is_drawn_under_it() -> (
    None
):
    _, railway = joined_stations()
    train = calling_at(railway, (6, 3), (6, 20))

    lines = railway_lines(railway, train)

    runs = [line for line in lines if line.kind == RUN]
    assert len(runs) == 1
    ends = {tuple(runs[0].points[0].tolist()), tuple(runs[0].points[-1].tolist())}
    assert ends == {spot_of(railway, (6, 3)), spot_of(railway, (6, 20))}
    assert all(np.ptp(line.points, axis=0).max() <= 0.5 for line in lines if line.kind != RUN)


def test_track_no_schedule_runs_on_is_drawn_through_to_the_stations_middles() -> None:
    _, railway = joined_stations()
    train = calling_at(railway)

    lines = railway_lines(railway, train)

    assert [line.kind for line in lines].count(RUN) == 0
    xs = [x for line in lines for x in line.points[:, 0].tolist()]
    assert min(xs) == pytest.approx(spot_of(railway, (6, 3))[0])
    assert max(xs) == pytest.approx(spot_of(railway, (6, 20))[0])


def test_a_schedule_between_stations_no_track_joins_runs_nowhere() -> None:
    growth, railway = joined_stations()
    build_station(growth, (10, 12))
    train = calling_at(railway, (6, 3), (10, 12))

    lines = railway_lines(railway, train)

    assert all(line.kind != RUN for line in lines)


def test_a_straight_line_keeps_only_its_ends_and_a_bend_is_cut_round() -> None:
    straight = rounded([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (5.0, 0.0)])
    bent = rounded([(0.0, 0.0), (4.0, 0.0), (4.0, 4.0)])

    steps = np.diff(bent, axis=0)
    turns = np.abs(np.diff(np.unwrap(np.arctan2(steps[:, 1], steps[:, 0]))))
    assert straight.tolist() == [[0.0, 0.0], [5.0, 0.0]]
    assert bent[0].tolist() == [0.0, 0.0] and bent[-1].tolist() == [4.0, 4.0]
    assert turns.max() < np.pi / 4
    assert not (bent == (4.0, 0.0)).all(axis=1).any()


def test_the_map_shows_all_the_stops_with_room_for_their_names() -> None:
    stops = [(10.0, 8.0), (31.0, 12.0)]

    zoom, focus = view_of(stops, PANEL, MAP_SIZE)

    frame = MapFrame.of(PANEL, MAP_SIZE, zoom, focus)
    spots = [frame.to_screen(*stop) for stop in stops]
    assert all(PANEL.left + 40 < x < PANEL.right - 40 for x, _ in spots)
    assert all(PANEL.top + 20 < y < PANEL.bottom - 20 for _, y in spots)


def test_one_stop_still_shows_much_of_the_map_round_it() -> None:
    zoom, focus = view_of([(20.0, 10.0)], PANEL, MAP_SIZE)

    frame = MapFrame.of(PANEL, MAP_SIZE, zoom, focus)
    assert PANEL.width / frame.scale == pytest.approx(LEAST_SHOWN)


def test_a_map_with_no_station_shows_all_the_land() -> None:
    assert view_of([], PANEL, MAP_SIZE) == (1.0, None)


def draw(
    route_map: RouteMap, railway: Railway, train: Train, mouse: tuple[float, float] = (-1.0, -1.0)
) -> None:
    """A frame with nothing in it but the map, filling the window."""
    imgui.get_io().add_mouse_pos_event(*mouse)
    imgui.new_frame()
    imgui.set_next_window_pos((0.0, 0.0))
    imgui.set_next_window_size((600.0, 500.0))
    imgui.begin("map", None, imgui.WindowFlags_.no_decoration.value)
    route_map.draw(railway, train, plain_land(railway), lambda _: {Good.COAL: 60.0})
    imgui.end()
    imgui.render()


@pytest.fixture
def screen(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with gui_context((600, 500)):
        monkeypatch.setattr(
            hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture()
        )
        monkeypatch.setattr(hello_imgui, "request_refresh", lambda: None)
        yield


def seen_at(
    monkeypatch: pytest.MonkeyPatch,
) -> dict[Cell, tuple[float, float]]:
    """Where the stations stood on the screen in the frame drawn last."""
    spots: dict[Cell, tuple[float, float]] = {}
    found = RouteMap._station_spots

    def watched(railway: Railway, frame: MapFrame) -> dict[Cell, tuple[float, float]]:
        spots.clear()
        spots.update(found(railway, frame))
        return dict(spots)

    monkeypatch.setattr(RouteMap, "_station_spots", staticmethod(watched))
    return spots


def test_clicking_stations_one_after_another_makes_them_the_stops(
    screen: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = calling_at(railway)
    route_map = RouteMap()
    spots = seen_at(monkeypatch)
    draw(route_map, railway, train)

    for station in ((6, 3), (6, 20)):
        at = spots[station]
        draw(route_map, railway, train, at)
        for down in (True, False):
            imgui.get_io().add_mouse_button_event(0, down)
            draw(route_map, railway, train, at)

    assert [stop.cell for stop in train.stops] == [(6, 3), (6, 20)]


def test_dragging_the_map_from_a_station_moves_it_and_adds_no_stop(
    screen: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = calling_at(railway)
    route_map = RouteMap()
    spots = seen_at(monkeypatch)
    draw(route_map, railway, train)
    route_map.zoom, route_map.focus = 4.0, spot_of(railway, (6, 20))
    draw(route_map, railway, train)
    x, y = before = spots[(6, 20)]

    draw(route_map, railway, train, (x, y))
    imgui.get_io().add_mouse_button_event(0, True)
    draw(route_map, railway, train, (x, y))
    for step in range(1, 4):
        draw(route_map, railway, train, (x + 20.0 * step, y))
    imgui.get_io().add_mouse_button_event(0, False)
    draw(route_map, railway, train, (x + 60.0, y))

    assert not train.stops
    assert spots[(6, 20)][0] > before[0] + 30.0


def test_another_schedule_is_framed_at_once_and_a_stop_off_the_map_is_glided_to(
    screen: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = calling_at(railway, (6, 3))
    route_map = RouteMap()
    spots = seen_at(monkeypatch)
    now = [100.0]
    monkeypatch.setattr("railroads.ui.route_map.time.monotonic", lambda: now[0])
    draw(route_map, railway, train)
    route_map.zoom, route_map.focus = MOST_ZOOM, spot_of(railway, (6, 3))
    draw(route_map, railway, train)
    train.stops.append(Stop((6, 20)))

    draw(route_map, railway, train)
    setting_off = spots[(6, 20)][0]
    now[0] += GLIDE_SECONDS / 2
    draw(route_map, railway, train)
    on_its_way = spots[(6, 20)][0]
    now[0] += GLIDE_SECONDS
    draw(route_map, railway, train)

    assert setting_off > 600.0
    assert setting_off > on_its_way > spots[(6, 20)][0]
    assert 0.0 < spots[(6, 3)][0] < spots[(6, 20)][0] < 600.0


def test_every_stop_has_its_name_and_a_hovered_good_its_numbers_by_the_station(
    screen: None,
) -> None:
    _, railway = joined_stations()
    railway.station_demand((6, 3)).capacity = {Need.COAL: 40.0}
    train = calling_at(railway, (6, 3), (6, 20))
    route_map = RouteMap()
    route_map.good = Good.COAL

    draw(route_map, railway, train)

    names = {label.name for label in route_map._labels.values()}
    assert names == {railway.name_of((6, 3)), railway.name_of((6, 20))}
    assert all(label.pill is not None for label in route_map._labels.values())


def test_names_keep_their_places_while_the_map_is_dragged_and_find_new_ones_after(
    screen: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    train = calling_at(railway, (6, 3), (6, 20))
    route_map = RouteMap()
    spots = seen_at(monkeypatch)
    draw(route_map, railway, train)
    laid = dict(route_map._labels)
    x, y = 300.0, 400.0

    draw(route_map, railway, train, (x, y))
    imgui.get_io().add_mouse_button_event(0, True)
    draw(route_map, railway, train, (x, y))
    route_map.zoom = 3.0
    draw(route_map, railway, train, (x - 30.0, y))
    draw(route_map, railway, train, (x - 60.0, y))
    dragged = route_map._labels
    imgui.get_io().add_mouse_button_event(0, False)
    draw(route_map, railway, train, (x - 60.0, y))
    draw(route_map, railway, train, (x - 60.0, y))

    assert dragged == laid
    assert route_map._labels is not dragged
    assert spots
