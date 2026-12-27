from collections.abc import Iterator

import pytest
from screens import gui_context

from builders import flat_map
from railroads.sim import routes
from railroads.sim.constructions import (
    Building,
    BuildingKind,
    Constructions,
    Facility,
    Track,
)
from railroads.sim.demolition import BulldozeFilter
from railroads.sim.game import Game
from railroads.sim.summaries import MonthSummary, StationSummary
from railroads.sim.trains import Stop
from railroads.ui import map_tools
from railroads.ui.build_menu import Tool
from railroads.ui.map_view import MapView


@pytest.fixture
def context() -> Iterator[None]:
    with gui_context(textures=False):
        yield


def laying_track() -> MapView:
    game = Game(Constructions(flat_map(rows=16, cols=30)))
    game.finances.cash = 1_000_000.0
    game.build_station((8, 4))
    view = MapView(game)
    view.build.choose(Tool.TRACK)
    view.tools.click((8, 4))
    return view


def plans_counted(monkeypatch: pytest.MonkeyPatch, step_s: float = 10.0) -> list[object]:
    planned: list[object] = []
    plain = routes._Planner.plan
    monkeypatch.setattr(map_tools, "PREVIEW_REST_S", 0.0)
    monkeypatch.setattr(map_tools, "PREVIEW_STEP_S", step_s)
    monkeypatch.setattr(routes._Planner, "plan", lambda self: planned.append(1) or plain(self))
    return planned


def test_clicking_where_the_previewed_track_ends_lays_it_without_planning_again(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = laying_track()
    planned = plans_counted(monkeypatch)
    view.tools.update_preview((8, 20))
    previewed = view.build.preview

    view.tools.click((8, 20))

    assert previewed is not None
    assert len(planned) == 1
    assert all(piece in view.constructions.at(piece.cell) for piece in previewed.pieces)


def test_laying_track_redraws_the_map_around_it(context: None) -> None:
    view = laying_track()
    world = view.pixel_layer().world
    before = world.buildings_version

    view.tools.click((8, 20))

    assert world.buildings_version == before + 1


def test_track_is_planned_again_if_anything_was_built_since_the_preview(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = laying_track()
    planned = plans_counted(monkeypatch)
    view.tools.update_preview((8, 20))
    view.growth.build(Building((2, 2), BuildingKind.HOUSE))

    view.tools.click((8, 20))

    assert len(planned) == 2


def test_a_long_route_is_planned_over_several_frames_and_then_shown(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = laying_track()
    planned = plans_counted(monkeypatch, step_s=0.0)
    monkeypatch.setattr(routes, "PLAN_STEP", 4)

    frames = 1
    view.tools.update_preview((8, 26))
    while view.build.preview_to != (8, 26):
        view.tools.update_preview((8, 26))
        frames += 1

    assert frames > 1
    assert len(planned) == 1
    assert view.build.preview is not None
    assert (
        view.build.preview.pieces == routes.plan_route(view.constructions, (8, 4), (8, 26)).pieces
    )


def test_clicking_while_the_route_is_being_planned_lays_it_once_it_is_done(
    context: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = laying_track()
    planned = plans_counted(monkeypatch, step_s=0.0)
    monkeypatch.setattr(routes, "PLAN_STEP", 4)
    view.tools.update_preview((8, 26))

    view.tools.click((8, 26))

    assert view.build.preview_to is None
    assert len(planned) == 1
    assert view.constructions.track_at((8, 26))


def test_turning_a_station_back_undoes_turning_it_on(context: None) -> None:
    view = MapView(Game(Constructions(flat_map(rows=16, cols=30))))
    view.build.choose(Tool.STATION)
    first = view.tools.station_ends((8, 10))

    view.tools.turn_station((8, 10), 2)
    view.tools.turn_station((8, 10), -2)

    assert view.tools.station_ends((8, 10)) == first


def test_a_station_turned_once_back_runs_the_last_way_before_its_own(context: None) -> None:
    view = MapView(Game(Constructions(flat_map(rows=16, cols=30))))
    view.build.choose(Tool.STATION)
    ways = view.tools.station_ways()
    first = view.tools.station_ends((8, 10))

    view.tools.turn_station((8, 10), -1)

    assert view.tools.station_ends((8, 10)) == ways[ways.index(first) - 1]


def test_an_engine_shed_being_put_up_turns_like_a_station_and_cattle_pens_do_not(
    context: None,
) -> None:
    view = MapView(Game(Constructions(flat_map(rows=16, cols=30))))

    view.tools.start_adding_facility((8, 10), Facility.ENGINE_SHED)
    shed = view.build.placing_track
    view.tools.start_adding_facility((8, 10), Facility.CATTLE_PENS)
    pens = view.build.placing_track

    assert (shed, pens) == (True, False)


def test_the_bulldozer_notes_and_takes_only_the_track_when_set_to_tracks_only(
    context: None,
) -> None:
    view = laying_track()
    view.tools.click((8, 20))
    view.growth.build(Building((8, 12), BuildingKind.HOUSE))
    view.build.choose(Tool.BULLDOZE)
    view.build.bulldoze_only = BulldozeFilter.TRACKS

    view.tools.update_hover_note((8, 12))
    before = view.build.hover_note
    view.tools.click((8, 12))
    view.tools.update_hover_note((8, 12))

    assert before.startswith("Taking up the track $")
    assert "taken down" not in before
    assert view.build.hover_note == "No track to take up here."
    assert view.constructions.buildings_at((8, 12))


def test_a_stations_window_is_away_while_the_player_picks_where_it_moves(context: None) -> None:
    game = Game(Constructions(flat_map(rows=16, cols=30)))
    game.finances.cash = 1_000_000.0
    game.build_station((8, 4))
    view = MapView(game)
    view.open_station((8, 4))

    view.tools.start_moving((8, 4))
    picking = view.station_window_shown
    view.tools.click((8, 7))

    assert not picking
    assert view.station_window_shown
    assert view.station_window.station == (8, 7)


def test_a_stations_window_is_back_when_moving_it_is_given_up(context: None) -> None:
    game = Game(Constructions(flat_map(rows=16, cols=30)))
    game.build_station((8, 4))
    view = MapView(game)
    view.open_station((8, 4))
    view.tools.start_moving((8, 4))

    view.build.choose(Tool.NONE)

    assert view.station_window_shown


def test_moving_a_station_takes_the_notices_of_what_was_built_there_along(context: None) -> None:
    game = Game(Constructions(flat_map(rows=16, cols=30)))
    game.finances.cash = 1_000_000.0
    game.build_station((8, 4))
    view = MapView(game)
    near = StationSummary((8, 4), {BuildingKind.HOUSE: 1}, ((8, 5),))
    view.summaries.add(MonthSummary("March 1850", (near,)))
    view.build.choose(Tool.MOVE_STATION)
    view.build.moving = (8, 4)

    view.tools.click((8, 7))

    assert view.constructions.main_station((8, 7)) == (8, 7)
    assert view.summaries.notes[0].summary.stations[0].station == (8, 7)


def with_trains_calling() -> MapView:
    view = laying_track()
    view.game.build_station((8, 20))
    view.tools.click((8, 20))
    schedule = view.railway.schedules.new()
    schedule.stops = [Stop((8, 4)), Stop((8, 20))]
    view.railway.schedules.settle(schedule)
    view.railway.buy(schedule=schedule)
    view.railway.levels[(8, 4)] = 2
    return view


def test_the_bulldozer_says_what_goes_with_a_station_and_asks_before_taking_one_trains_call_at(
    context: None,
) -> None:
    view = with_trains_calling()
    name = view.railway.name_of((8, 4))
    view.build.choose(Tool.BULLDOZE)

    view.tools.update_hover_note((8, 4))
    warning = view.build.hover_warning
    view.tools.click((8, 4))

    assert warning == f"Takes down {name}: one train calls there. Its level 2 goes too."
    assert view.tools.asked == (8, 4)
    assert view.constructions.station_at((8, 4)) is not None


def test_a_station_no_train_calls_at_goes_at_a_click(context: None) -> None:
    view = laying_track()
    view.build.choose(Tool.BULLDOZE)

    view.tools.click((8, 4))

    assert view.tools.asked is None
    assert view.constructions.station_at((8, 4)) is None


def test_moving_a_station_says_what_was_spent_on_it_stays_behind(context: None) -> None:
    view = with_trains_calling()
    view.railway.station_goods((8, 4)).storage = 2
    view.tools.start_moving((8, 4))

    view.tools.update_hover_note((12, 10))

    assert view.build.hover_warning.endswith("its level 2 and two storage upgrades don't.")


@pytest.mark.parametrize(("ends", "cuts"), [((0, 6), False), ((0, 4), True)])
def test_a_station_put_on_a_bend_says_it_cuts_the_track(
    context: None, ends: tuple[int, int], cuts: bool
) -> None:
    view = laying_track()
    view.build.choose(Tool.STATION)
    grid = view.tile_map.grid
    view.constructions.build(Track((12, 10), ends))
    for point in ends:
        beyond, entry = grid.track_exit((12, 10), point)
        view.constructions.build(Track(beyond, (entry, (entry + 6) % 12)))

    view.tools.update_hover_note((12, 10))

    assert (view.build.hover_warning == map_tools.CUTS_TRACK) == cuts
