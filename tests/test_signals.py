from dataclasses import replace

import pytest

from builders import flat_map
from railroads.sim.clock import SECONDS_PER_MONTH
from railroads.sim.constructions import Constructions, TrackWidth
from railroads.sim.game import Game
from railroads.sim.goods import Good
from railroads.sim.railway import QUADRUPLE_ERA, Railway, gave_way_status
from railroads.sim.signals import (
    FAST_LANE,
    RING_WAIT,
    SAME,
    SLOW_LANE,
    Pass,
    Signals,
    _claim,
    blocks_of,
    cleared_signals,
    passes,
)
from railroads.sim.trains import Stop, Train

WEST, EAST, NORTH, SOUTH = (8, 3), (8, 20), (1, 11), (15, 12)
STEP = 1 / 6 / SECONDS_PER_MONTH


def game_with(*lines: tuple[tuple[int, int], tuple[int, int], TrackWidth]) -> Game:
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    for station in (WEST, EAST, NORTH, SOUTH):
        game.build_station(station)
    for start, end, width in lines:
        assert game.lay_track(start, end, width).ok
    return game


def shuttle(game: Game, start: tuple[int, int], end: tuple[int, int]) -> Train:
    train = game.railway.buy()
    assert train is not None
    train.stops = [Stop(start), Stop(end)]
    return train


def run_months(game: Game, months: float) -> None:
    for _ in range(int(months / STEP)):
        game.railway.run(STEP)


def test_trains_through_the_junctions_of_a_double_track_main_line_never_lock_each_other_up() -> (
    None
):
    game = game_with(
        (WEST, EAST, TrackWidth.DOUBLE),
        (NORTH, EAST, TrackWidth.SINGLE),
        (SOUTH, WEST, TrackWidth.SINGLE),
        (NORTH, WEST, TrackWidth.SINGLE),
    )
    pairs = [(WEST, EAST), (EAST, WEST), (NORTH, EAST), (EAST, NORTH), (NORTH, WEST)]
    pairs += [(WEST, NORTH), (SOUTH, WEST), (WEST, SOUTH)]
    trains = [shuttle(game, start, end) for start, end in pairs]

    run_months(game, 24)

    assert min(train.arrivals for train in trains) >= 3


def test_a_train_coming_down_a_single_line_leaves_the_junction_at_its_end_to_others_until_near() -> (
    None
):
    junction = (8, 15)
    game = game_with(
        (WEST, junction, TrackWidth.SINGLE),
        (junction, EAST, TrackWidth.DOUBLE),
        (NORTH, junction, TrackWidth.SINGLE),
    )
    coming = shuttle(game, NORTH, EAST)
    run_months(game, 0.01)
    leaving = shuttle(game, EAST, WEST)
    at_junction = next(p.start for p in passes(game.railway.network, coming) if p.cell == junction)
    coming_was = None

    for _ in range(int(1 / STEP)):
        game.railway.run(STEP)
        if junction in {claim[0] for claim in leaving.claims}:
            coming_was = coming.along
            break

    assert coming_was is not None
    assert coming_was < at_junction


def test_a_train_on_a_single_line_holds_only_its_line_while_a_train_from_a_branch_goes_ahead() -> (
    None
):
    junction = (8, 8)
    game = game_with(
        (EAST, junction, TrackWidth.SINGLE),
        (junction, WEST, TrackWidth.SINGLE),
        (SOUTH, junction, TrackWidth.SINGLE),
    )
    far = shuttle(game, EAST, WEST)
    run_months(game, 0.01)
    near = shuttle(game, SOUTH, WEST)
    at_junction = next(p.start for p in passes(game.railway.network, far) if p.cell == junction)
    far_was = None

    for _ in range(int(1 / STEP)):
        game.railway.run(STEP)
        if junction in {claim[0] for claim in near.claims}:
            far_was = far.along
            break

    assert far_was is not None
    assert far_was < at_junction


def test_a_plain_line_has_signals_only_where_it_leaves_each_station() -> None:
    game = game_with((WEST, EAST, TrackWidth.SINGLE))

    spots = blocks_of(game.constructions).spots

    assert len(spots) == 2


def test_signals_stand_before_a_junction_on_every_way_into_it() -> None:
    game = game_with((WEST, EAST, TrackWidth.DOUBLE), (NORTH, EAST, TrackWidth.SINGLE))
    blocks = blocks_of(game.constructions)
    junction = {cell for cell, block in blocks.block.items() if block[0] == "junction"}

    into = {spot.cell for spot in blocks.spots if spot.cell in junction}

    assert junction
    assert into == junction


@pytest.mark.parametrize(("width", "kept"), [(TrackWidth.DOUBLE, True), (TrackWidth.SINGLE, False)])
def test_a_short_double_line_between_junctions_keeps_its_own_signals_and_a_single_one_does_not(
    width: TrackWidth, kept: bool
) -> None:
    game = game_with((WEST, EAST, width))
    assert game.lay_track((8, 9), NORTH, TrackWidth.SINGLE).ok
    assert game.lay_track((8, 12), SOUTH, TrackWidth.SINGLE).ok
    between = {(8, 10), (8, 11)}

    blocks = blocks_of(game.constructions)

    signalled = {spot.cell for spot in blocks.spots} & between
    assert (signalled == between) == kept
    assert (blocks.block[(8, 10)][0] == "junction") != kept


def test_plain_line_beside_where_junction_track_runs_through_a_corner_belongs_to_the_junction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    one, two, three, four, bend = (5, 7), (9, 7), (5, 15), (4, 10), (8, 12)
    for station in (one, two, three, four):
        game.build_station(station)
    for start, end, width in (
        (one, two, TrackWidth.SINGLE),
        (one, three, TrackWidth.SINGLE),
        (three, four, TrackWidth.SINGLE),
        (two, four, TrackWidth.SINGLE),
        (two, bend, TrackWidth.QUADRUPLE),
        (bend, one, TrackWidth.QUADRUPLE),
    ):
        assert game.lay_track(start, end, width).ok

    blocks = blocks_of(game.constructions)

    junction = blocks.block[(7, 7)]
    assert blocks.block[(6, 8)] == junction
    assert blocks.block[(8, 8)] == junction


def test_a_signal_shows_clear_once_the_way_past_it_is_set_for_a_train_coming_to_it() -> None:
    game = game_with((WEST, EAST, TrackWidth.SINGLE))
    train = shuttle(game, WEST, EAST)
    before = cleared_signals(game.railway.trains)

    game.railway.run(STEP)

    first = passes(game.railway.network, train)[0]
    spots = {(spot.cell, spot.at) for spot in blocks_of(game.constructions).spots}
    assert (first.cell, first.entry) in spots
    assert (first.cell, first.entry) not in before
    assert (first.cell, first.entry) in cleared_signals(game.railway.trains)


@pytest.mark.parametrize("width", [TrackWidth.SINGLE, TrackWidth.DOUBLE])
def test_trains_never_hold_track_against_each_other_unless_they_pass_on_double_track(
    width: TrackWidth,
) -> None:
    game = game_with((WEST, EAST, width))
    trains = [shuttle(game, WEST, EAST), shuttle(game, EAST, WEST), shuttle(game, WEST, EAST)]
    against = []

    for _ in range(int(6 / STEP)):
        game.railway.run(STEP)
        held = [
            {cell: (entry, exit_) for cell, entry, exit_, *_ in train.claims} for train in trains
        ]
        for one, other in ((0, 1), (1, 2), (0, 2)):
            cells = held[one].keys() & held[other].keys()
            against += [cell for cell in cells if held[one][cell] != held[other][cell]]

    assert bool(against) is (width == TrackWidth.DOUBLE)


def quadruple_game(monkeypatch: pytest.MonkeyPatch) -> Game:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    for station in (WEST, EAST):
        game.build_station(station)
    for start, end, width in (
        (WEST, (8, 6), TrackWidth.DOUBLE),
        ((8, 6), (8, 17), TrackWidth.QUADRUPLE),
        ((8, 17), EAST, TrackWidth.DOUBLE),
    ):
        assert game.lay_track(start, end, width).ok
    return game


def test_an_express_takes_the_fast_track_and_a_goods_train_the_slow_one_side_by_side(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = quadruple_game(monkeypatch)
    express, goods = shuttle(game, WEST, EAST), shuttle(game, WEST, EAST)
    express.engine = "stirling"
    side_by_side = []

    for _ in range(int(2 / STEP)):
        game.railway.run(STEP)
        side_by_side += alongside(game, express, goods)

    assert (FAST_LANE, SLOW_LANE) in side_by_side


def alongside(game: Game, one: Train, other: Train) -> list[tuple[int, int]]:
    lanes = [{cell: lane for cell, *_, lane in train.claims} for train in (one, other)]
    return [
        (lanes[0][cell], lanes[1][cell])
        for cell in lanes[0].keys() & lanes[1].keys()
        if cell in blocks_of(game.constructions).four_lanes
    ]


def test_a_train_coming_onto_quadruple_track_behind_another_takes_its_other_track_that_way(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = quadruple_game(monkeypatch)
    ahead = shuttle(game, WEST, EAST)
    ahead.engine = "dx_goods"
    run_months(game, 0.4)
    behind = shuttle(game, WEST, EAST)
    behind.engine = "flying_scotsman"
    side_by_side = []

    for _ in range(int(1 / STEP)):
        game.railway.run(STEP)
        side_by_side += alongside(game, ahead, behind)

    assert (SLOW_LANE, FAST_LANE) in side_by_side


def test_a_quicker_train_passes_a_slower_one_ahead_on_the_other_track_of_quadruple_track(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = quadruple_game(monkeypatch)
    ahead = shuttle(game, WEST, EAST)
    ahead.engine = "lion"
    run_months(game, 0.5)
    behind = shuttle(game, WEST, EAST)
    behind.engine = "a4"

    for _ in range(int(6 / STEP)):
        game.railway.run(STEP)
        if ahead.arrivals or behind.arrivals:
            break

    assert behind.arrivals == 1
    assert ahead.arrivals == 0


def test_signals_stand_where_the_two_tracks_each_way_of_quadruple_track_come_together(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = quadruple_game(monkeypatch)
    blocks = blocks_of(game.constructions)

    ends = {spot.cell for spot in blocks.spots if spot.cell in blocks.four_lanes}

    assert {blocks.block[cell][0] for cell in blocks.four_lanes} == {"lanes"}
    assert len(ends) == 2


def test_quadruple_track_opens_with_its_era() -> None:
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    game.build_station(WEST)
    game.build_station(EAST)

    done = game.lay_track(WEST, EAST, TrackWidth.QUADRUPLE)

    assert not done.ok
    assert str(QUADRUPLE_ERA) in done.message


def test_trains_set_off_together_and_brought_level_behind_another_never_wait_for_each_other() -> (
    None
):
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    north, east, west, bend = (4, 15), (7, 16), (5, 6), (5, 12)
    for station in (north, east, west):
        game.build_station(station)
    for start, end, width in (
        (north, east, TrackWidth.SINGLE),
        (west, north, TrackWidth.SINGLE),
        (east, north, TrackWidth.DOUBLE),
        (west, bend, TrackWidth.DOUBLE),
        (bend, north, TrackWidth.SINGLE),
        (east, bend, TrackWidth.SINGLE),
        (bend, west, TrackWidth.SINGLE),
    ):
        assert game.lay_track(start, end, width).ok
    rounds = [
        ("novelty", [north, west, east]),
        ("planet", [east, north]),
        ("novelty", [east, north]),
        ("planet", [west, east]),
        ("planet", [west, north, east]),
        ("planet", [north, east]),
        ("planet", [north, west, east]),
        ("novelty", [east, west, north]),
    ]
    for engine, stops in rounds:
        train = game.railway.buy(engine)
        assert train is not None
        train.stops = [Stop(cell) for cell in stops]

    for _ in range(3 * 240):
        game.railway.run(1 / 240)

    following = {
        (train.name, train.status.removeprefix("Following "))
        for train in game.railway.trains
        if train.status.startswith("Following ")
    }
    assert not any((other, name) in following for name, other in following)


def test_a_quicker_train_let_on_behind_another_in_a_station_never_passes_it_there(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    home, east, north, south = (4, 6), (4, 11), (1, 12), (12, 4)
    for station in (home, north, east, south):
        game.build_station(station)
    for start, end, width in (
        (south, north, TrackWidth.DOUBLE),
        (home, north, TrackWidth.DOUBLE),
        (home, east, TrackWidth.QUADRUPLE),
        (east, north, TrackWidth.DOUBLE),
    ):
        assert game.lay_track(start, end, width).ok
    rounds = [
        ("novelty", [north, south, home, east]),
        ("planet", [home, east]),
        ("planet", [home, east, south, north]),
        ("planet", [east, south, home, north]),
        ("novelty", [east, south, north]),
        ("novelty", [home, north]),
        ("novelty", [home, east, south, north]),
        ("planet", [south, north, home]),
    ]
    trains = []
    for engine, stops in rounds:
        train = game.railway.buy(engine)
        assert train is not None
        train.stops = [Stop(cell) for cell in stops]
        trains.append(train)

    for _ in range(3 * 240):
        game.railway.run(1 / 240)

    assert trains[1].arrivals and trains[5].arrivals


def test_a_train_following_one_that_turns_back_in_a_short_station_leaves_it_the_way_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    west, north, south = (3, 8), (3, 16), (11, 16)
    for station in (west, north, south):
        game.build_station(station)
    for start, end, width in (
        (west, (4, 4), TrackWidth.QUADRUPLE),
        ((4, 4), north, TrackWidth.DOUBLE),
        (north, south, TrackWidth.DOUBLE),
        (south, west, TrackWidth.DOUBLE),
        (south, (10, 13), TrackWidth.SINGLE),
        ((10, 13), west, TrackWidth.QUADRUPLE),
    ):
        assert game.lay_track(start, end, width).ok
    rounds = [
        ("planet", [south, north, west]),
        ("planet", [south, north]),
        ("novelty", [south, north, west]),
        ("planet", [south, west]),
        ("planet", [west, north, south]),
        ("novelty", [north, south, west]),
        ("planet", [north, west]),
    ]
    trains = []
    for engine, stops in rounds:
        train = game.railway.buy(engine)
        assert train is not None
        for cell in stops:
            stop = Stop(cell)
            train.stops.append(stop)
            game.railway.add_car(train, stop, Good.PASSENGERS)
        trains.append(train)
    planets = [train for train in trains if train.engine == "planet"]
    for _ in range(8 * 240):
        game.railway.run(1 / 240)
    before = [train.arrivals for train in planets]

    for _ in range(3 * 240):
        game.railway.run(1 / 240)

    assert all(train.arrivals > old for train, old in zip(planets, before, strict=True))


def test_a_train_stands_at_the_end_of_a_single_line_only_while_the_way_on_is_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    east, south, middle, west = (1, 14), (8, 8), (7, 11), (1, 7)
    for station in (east, south, middle, west):
        game.build_station(station)
    for start, end, width in (
        (south, (7, 13), TrackWidth.DOUBLE),
        ((7, 13), middle, TrackWidth.QUADRUPLE),
        (south, east, TrackWidth.DOUBLE),
        (west, (3, 9), TrackWidth.DOUBLE),
        ((3, 9), middle, TrackWidth.SINGLE),
        (south, west, TrackWidth.QUADRUPLE),
        (south, (12, 13), TrackWidth.DOUBLE),
        ((12, 13), east, TrackWidth.DOUBLE),
        (east, middle, TrackWidth.QUADRUPLE),
        (middle, (9, 7), TrackWidth.SINGLE),
        ((9, 7), east, TrackWidth.DOUBLE),
    ):
        assert game.lay_track(start, end, width).ok
    rounds = [
        ("planet", [south, middle, east, west]),
        ("planet", [east, west, south]),
        ("planet", [south, middle, east, west]),
        ("planet", [east, south, west]),
        ("planet", [west, middle, east]),
        ("novelty", [middle, east]),
        ("planet", [middle, west]),
        ("planet", [west, middle]),
        ("novelty", [middle, east, south]),
        ("planet", [south, east, middle, west]),
    ]
    planets = []
    for engine, stops in rounds:
        train = game.railway.buy(engine)
        assert train is not None
        for cell in stops:
            stop = Stop(cell)
            train.stops.append(stop)
            game.railway.add_car(train, stop, Good.PASSENGERS)
        if engine == "planet":
            planets.append(train)
    for _ in range(4 * 240):
        game.railway.run(1 / 240)
    before = [train.arrivals for train in planets]

    for _ in range(3 * 240):
        game.railway.run(1 / 240)

    assert all(train.arrivals > old for train, old in zip(planets, before, strict=True))


def fleet(game: Game, rounds: list[tuple[str, list[tuple[int, int]]]]) -> list[Train]:
    trains = []
    for engine, stops in rounds:
        train = game.railway.buy(engine)
        assert train is not None
        for cell in stops:
            stop = Stop(cell)
            train.stops.append(stop)
            game.railway.add_car(train, stop, Good.PASSENGERS)
        trains.append(train)
    return trains


def test_no_train_stands_beside_track_through_a_corner_where_it_would_block_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    a, b, c, d, e, f = (4, 9), (12, 9), (10, 5), (1, 16), (9, 1), (4, 5)
    for station in (a, b, c, d, e, f):
        game.build_station(station)
    for start, end, width in (
        (e, b, TrackWidth.QUADRUPLE),
        (c, (2, 4), TrackWidth.DOUBLE),
        ((2, 4), f, TrackWidth.QUADRUPLE),
        (c, f, TrackWidth.QUADRUPLE),
        (f, d, TrackWidth.SINGLE),
        (f, (11, 12), TrackWidth.SINGLE),
        ((11, 12), b, TrackWidth.QUADRUPLE),
        (f, a, TrackWidth.SINGLE),
        (e, f, TrackWidth.SINGLE),
    ):
        assert game.lay_track(start, end, width).ok
    trains = fleet(
        game,
        [
            ("planet", [b, f, a, c]),
            ("novelty", [b, c]),
            ("planet", [e, f, a]),
            ("novelty", [f, e, b, a]),
            ("novelty", [c, a, b, e]),
            ("planet", [f, d, a, e]),
            ("planet", [e, d, b, c]),
            ("planet", [f, c, b, a]),
            ("novelty", [f, b, a]),
            ("novelty", [f, c]),
        ],
    )
    for _ in range(4 * 240):
        game.railway.run(1 / 240)
    earlier = [train.arrivals for train in trains]
    for _ in range(3 * 240):
        game.railway.run(1 / 240)
    before = [train.arrivals for train in trains]

    for _ in range(3 * 240):
        game.railway.run(1 / 240)

    running = [
        (train, old)
        for train, old, first in zip(trains, before, earlier, strict=True)
        if old > first
    ]
    assert running
    assert all(train.arrivals > old for train, old in running)


def test_no_train_stands_on_the_way_on_kept_by_a_train_at_the_end_of_a_single_line() -> None:
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    a, b, c, d = (8, 5), (10, 12), (1, 9), (4, 8)
    for station in (a, b, c, d):
        game.build_station(station)
    for start, end, width in (
        (c, a, TrackWidth.SINGLE),
        (a, d, TrackWidth.DOUBLE),
        (b, c, TrackWidth.DOUBLE),
        (b, d, TrackWidth.SINGLE),
        (a, c, TrackWidth.DOUBLE),
        (a, (4, 5), TrackWidth.DOUBLE),
        ((4, 5), c, TrackWidth.SINGLE),
    ):
        assert game.lay_track(start, end, width).ok
    trains = fleet(
        game,
        [
            ("novelty", [d, c]),
            ("novelty", [c, b]),
            ("novelty", [b, a, d, c]),
            ("planet", [c, a]),
            ("planet", [c, d, a]),
            ("planet", [a, d, b]),
            ("novelty", [b, d, a]),
            ("planet", [d, c, b]),
            ("novelty", [c, a, d]),
            ("novelty", [b, a]),
        ],
    )
    for _ in range(5 * 240):
        game.railway.run(1 / 240)
    before = [train.arrivals for train in trains]

    for _ in range(6 * 240):
        game.railway.run(1 / 240)

    assert all(train.arrivals > old for train, old in zip(trains, before, strict=True))


def test_of_two_trains_level_where_their_ways_come_together_the_one_bought_first_goes_ahead() -> (
    None
):
    game = Game(Constructions(flat_map(rows=14, cols=18)))
    game.finances.cash = 1e9
    town, branch, junction_side = (8, 5), (1, 9), (4, 8)
    for station in (town, branch, junction_side):
        game.build_station(station)
    assert game.lay_track(town, junction_side, TrackWidth.DOUBLE).ok
    assert game.lay_track(town, branch, TrackWidth.DOUBLE).ok
    network = game.railway.network
    first, second = shuttle(game, branch, town), shuttle(game, junction_side, town)
    for train in (first, second):
        train.path, train.speeds = game.railway.route(train.stops[0].cell, town)
    shared = {crossing.cell for crossing in passes(network, second)}
    junction = next(p.cell for p in passes(network, first) if p.cell in shared)
    for train in (first, second):
        way = passes(network, train)
        train.along = next(crossing.start for crossing in way if crossing.cell == junction)
        train.cleared = network.length(train)
        train.claims = [_claim(p) for p in way if p.end > train.along - train.length]
        train.claims_for = train.path
    signals = Signals(network, [first, second])

    (first_limit, first_ahead), (_, second_ahead) = signals.limit(first), signals.limit(second)

    assert first_ahead is None and first_limit > first.along
    assert second_ahead is first


def test_two_trains_coming_together_at_a_junction_of_quadruple_track_go_through_side_by_side(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = quadruple_game(monkeypatch)
    game.build_station(NORTH)
    assert game.lay_track((8, 14), (4, 15), TrackWidth.QUADRUPLE).ok
    assert game.lay_track((4, 15), NORTH, TrackWidth.DOUBLE).ok
    branch = shuttle(game, NORTH, WEST)
    for _ in range(120):
        game.railway.run(STEP)
    main = shuttle(game, EAST, WEST)
    together = waited = 0

    for _ in range(900):
        game.railway.run(STEP)
        held = [{claim[0] for claim in train.claims} for train in (main, branch)]
        together += (8, 14) in held[0] and (8, 14) in held[1]
        waited += any(train.status.startswith("Waiting") for train in (main, branch))

    assert together > 0
    assert waited == 0


def waiting_for_the_line(held_up: bool) -> tuple[Signals, Train, list[Pass]]:
    game = game_with((WEST, EAST, TrackWidth.SINGLE))
    network = game.railway.network
    waiting, ahead = shuttle(game, WEST, EAST), shuttle(game, WEST, EAST)
    for train in (waiting, ahead):
        train.path, train.speeds = game.railway.route(WEST, EAST)
    way = passes(network, waiting)
    signals = Signals(network, [])
    if held_up:
        signals._hold(ahead, _claim(way[-1]))
    signals._waiting.append((waiting, way))
    return signals, waiting, way


def test_track_is_kept_for_a_train_that_asked_first_and_could_go() -> None:
    signals, waiting, way = waiting_for_the_line(held_up=False)

    kept_for = signals._queued_before(Train("Later"), way[:3])

    assert kept_for is waiting


def test_track_is_not_kept_for_a_train_that_asked_first_but_a_third_train_holds_up() -> None:
    signals, _, way = waiting_for_the_line(held_up=True)

    kept_for = signals._queued_before(Train("Later"), way[:3])

    assert kept_for is None


def test_track_is_kept_from_a_train_that_would_follow_the_one_holding_up_the_first() -> None:
    signals, waiting, way = waiting_for_the_line(held_up=True)

    kept_for = signals._queued_before(Train("Later"), way)

    assert kept_for is waiting


def test_quadruple_track_running_into_a_station_keeps_two_tracks_each_way_up_to_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    for station in (WEST, EAST):
        game.build_station(station)
    assert game.lay_track(WEST, EAST, TrackWidth.QUADRUPLE).ok

    lanes = blocks_of(game.constructions).four_lanes

    track = {piece.cell for piece in game.constructions.track()}
    assert track and track <= lanes


def test_a_train_put_first_takes_a_single_line_from_a_train_already_on_it_and_sets_off() -> None:
    game = game_with((WEST, EAST, TrackWidth.SINGLE))
    holder = shuttle(game, WEST, EAST)
    run_months(game, 0.02)
    first = shuttle(game, EAST, WEST)
    run_months(game, 0.005)
    assert holder.cleared > 5 and first.along < 0.5
    first.first = True

    run_months(game, 0.2)

    assert first.along > 1.0
    assert holder.cleared < 1.0


def test_of_two_trains_turning_opposite_ways_at_a_double_junction_only_the_one_crossing_waits() -> (
    None
):
    game = game_with((WEST, EAST, TrackWidth.DOUBLE), (NORTH, EAST, TrackWidth.DOUBLE))
    blocks = blocks_of(game.constructions)
    turns = []
    for cell, ways in blocks.lanes.items():
        for one in ways:
            for other in ways - {one}:
                shared = one & other
                if len(shared) == 1:
                    (end,) = shared
                    (a,) = one - shared
                    (b,) = other - shared
                    turns.append((cell, (a, end), (end, b)))

    kept_apart = [blocks.apart(cell, coming, going) for cell, coming, going in turns]

    assert turns
    assert any(kept_apart) and not all(kept_apart)


@pytest.mark.parametrize("branch", [NORTH, SOUTH])
def test_a_train_runs_on_behind_one_turning_off_at_a_junction_without_stopping_at_its_signal(
    branch: tuple[int, int],
) -> None:
    game = game_with((WEST, EAST, TrackWidth.DOUBLE), (branch, WEST, TrackWidth.DOUBLE))
    shuttle(game, WEST, branch)
    for _ in range(40):
        game.railway.run(STEP)
    following = shuttle(game, WEST, EAST)
    waited = 0

    while following.arrivals == 0:
        game.railway.run(STEP)
        waited += following.status.startswith("Waiting at a signal")

    assert waited == 0


def test_a_train_follows_one_parting_from_it_once_that_one_has_its_way_past_the_junction() -> None:
    game = game_with((WEST, EAST, TrackWidth.SINGLE), (SOUTH, EAST, TrackWidth.SINGLE))
    leading = shuttle(game, EAST, WEST)
    while leading.cleared <= 1.0:
        game.railway.run(STEP)
    junction = leading.cleared
    following = shuttle(game, EAST, SOUTH)

    while following.cleared <= 1.0:
        game.railway.run(STEP)

    assert leading.cleared > junction
    assert leading.along < junction


MIDDLE = (8, 11)


def through_a_stop() -> Game:
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    for station in (WEST, MIDDLE, EAST):
        game.build_station(station)
    assert game.lay_track(WEST, MIDDLE, TrackWidth.SINGLE).ok
    assert game.lay_track(MIDDLE, EAST, TrackWidth.SINGLE).ok
    return game


def placed(
    game: Game,
    start: tuple[int, int],
    end: tuple[int, int],
    along: float | None = None,
    cleared: float | None = None,
    engine: str = "planet",
    lane: int = FAST_LANE,
) -> Train:
    network = game.railway.network
    train = shuttle(game, start, end)
    train.engine = engine
    train.path, train.speeds = game.railway.route(start, end)
    length = network.length(train)
    train.along = length - 2.0 if along is None else along
    train.cleared = length if cleared is None else cleared
    blocks = blocks_of(game.constructions)
    train.claims = [
        _claim(replace(p, lane=lane) if blocks.takes_lane(p.cell, p.entry, p.exit) else p)
        for p in passes(network, train)
        if p.end > train.along - train.length and p.start < train.cleared
    ]
    train.claims_for = train.path
    return train


def test_of_two_trains_level_where_one_sets_off_from_a_stop_the_other_runs_through_one_goes_first() -> (
    None
):
    game = through_a_stop()
    through = placed(game, WEST, EAST, along=0.0)
    setting_off = placed(game, MIDDLE, EAST, along=0.0)
    at_stop = game.railway.network.ends(through)[through.path.index(setting_off.path[0])]
    through.along = at_stop
    signals = Signals(game.railway.network, [through, setting_off])

    (limit, ahead), (_, behind) = signals.limit(through), signals.limit(setting_off)

    assert ahead is None and limit > through.along
    assert behind is through


def test_a_train_coming_into_a_stop_is_not_held_by_one_setting_off_behind_a_train_at_a_signal() -> (
    None
):
    game = through_a_stop()
    at_signal = placed(game, MIDDLE, EAST, along=1.35, cleared=1.5, engine="big_boy")
    setting_off = placed(game, MIDDLE, EAST, along=0.0, cleared=1.5, engine="big_boy")
    coming_in = placed(game, WEST, MIDDLE)
    signals = Signals(game.railway.network, [at_signal, setting_off, coming_in])

    limit, ahead = signals.limit(coming_in)

    assert ahead is not setting_off
    assert limit == game.railway.network.length(coming_in)


def test_two_trains_set_off_from_a_stop_onto_the_two_tracks_of_quadruple_track_side_by_side(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    for station in (WEST, EAST):
        game.build_station(station)
    assert game.lay_track(WEST, EAST, TrackWidth.QUADRUPLE).ok
    ahead = placed(game, WEST, EAST, along=0.6, lane=SLOW_LANE)
    beside = placed(game, WEST, EAST, along=0.0, lane=FAST_LANE)
    signals = Signals(game.railway.network, [ahead, beside])

    limit, held_by = signals.limit(beside)

    assert held_by is None and limit > beside.along


@pytest.mark.parametrize(
    ("track_in", "free"), [(SLOW_LANE, False), (FAST_LANE, True)], ids=["same", "other"]
)
def test_a_train_comes_into_a_stop_by_the_track_the_one_leaving_it_does_not_take(
    monkeypatch: pytest.MonkeyPatch, track_in: int, free: bool
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    for station in (WEST, MIDDLE, EAST):
        game.build_station(station)
    for start, end in ((WEST, MIDDLE), (MIDDLE, EAST)):
        assert game.lay_track(start, end, TrackWidth.QUADRUPLE).ok
    setting_off = placed(game, MIDDLE, EAST, along=0.1, engine="big_boy", lane=SLOW_LANE)
    coming_in = placed(game, WEST, MIDDLE, lane=track_in)
    coming_in.lane = track_in
    signals = Signals(game.railway.network, [setting_off, coming_in])

    limit, ahead = signals.limit(coming_in)

    assert (ahead is None) == free
    assert (limit == game.railway.network.length(coming_in)) == free


def test_a_train_coming_together_with_another_at_a_junction_of_quadruple_track_runs_beside_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = quadruple_game(monkeypatch)
    game.build_station(NORTH)
    assert game.lay_track((8, 14), (4, 15), TrackWidth.QUADRUPLE).ok
    assert game.lay_track((4, 15), NORTH, TrackWidth.DOUBLE).ok
    network, blocks = game.railway.network, blocks_of(game.constructions)
    ways = [placed(game, start, WEST, along=0.0) for start in (NORTH, EAST)]
    junction = next(
        one
        for one in passes(network, ways[0])
        for other in passes(network, ways[1])
        if one.cell == other.cell and one.exit == other.exit and one.entry != other.entry
    )
    other = next(p for p in passes(network, ways[1]) if p.cell == junction.cell)
    lanes = next(
        pair
        for pair in ((FAST_LANE, SLOW_LANE), (SLOW_LANE, FAST_LANE))
        if blocks.apart(
            junction.cell, (junction.entry, junction.exit), (other.entry, other.exit), pair
        )
    )
    game.railway.trains.clear()
    branch = placed(game, NORTH, WEST, along=junction.end, lane=lanes[0])
    main = placed(game, EAST, WEST, along=other.start, cleared=other.end + 3.0, lane=lanes[1])
    signals = Signals(network, [branch, main])

    _, ahead = signals.limit(main)

    assert ahead is not branch


def test_a_train_put_first_is_never_set_the_way_past_a_train_ahead_of_it_going_its_way() -> None:
    game = game_with((WEST, EAST, TrackWidth.DOUBLE))
    ahead = placed(game, WEST, EAST, along=3.0, cleared=4.5)
    first = placed(game, WEST, EAST, along=1.0, cleared=2.5)
    first.first = True
    signals = Signals(game.railway.network, [ahead, first])

    holder = signals.let_on(first, 1, first.along)

    assert holder is ahead
    assert first.cleared == 2.5


def test_a_train_setting_off_whose_track_on_is_taken_up_sets_off_again_the_other_way() -> None:
    game = through_a_stop()
    game.build_station(NORTH)
    assert game.lay_track(WEST, NORTH, TrackWidth.SINGLE).ok
    assert game.lay_track(NORTH, EAST, TrackWidth.SINGLE).ok
    train = shuttle(game, MIDDLE, EAST)
    for _ in range(4000):
        game.railway.run(STEP / 10)
        if train.path and train.along > 0.5:
            break
    ahead = next(p.cell for p in passes(game.railway.network, train) if p.end > train.along)
    assert game.bulldoze(ahead).ok

    for _ in range(int(3 / STEP)):
        game.railway.run(STEP)
        if train.arrivals:
            break

    assert train.arrivals == 1


def test_a_train_standing_in_a_station_on_its_way_leaves_the_line_behind_it_to_a_train_coming_in() -> (
    None
):
    game = through_a_stop()
    network = game.railway.network
    standing = placed(game, WEST, EAST, along=0.0, engine="big_boy")
    at_stop = network.ends(standing)[standing.path.index(game.railway.route(MIDDLE, EAST)[0][0])]
    standing.along = at_stop - 0.3
    standing.cleared = at_stop
    standing.claims = [
        _claim(p)
        for p in passes(network, standing)
        if p.end > standing.along - standing.length and p.start < standing.cleared
    ]
    coming = placed(game, WEST, MIDDLE, along=0.0, cleared=0.0)
    signals = Signals(network, [standing, coming])

    signals.leave(standing)
    holder = signals.let_on(coming, 1, coming.along)

    assert holder is None
    assert coming.cleared == network.length(coming)


def test_a_train_put_first_waits_for_a_train_standing_on_the_track_it_wants() -> None:
    game = game_with((WEST, EAST, TrackWidth.SINGLE))
    standing = placed(game, EAST, WEST, along=6.0, cleared=6.15)
    first = placed(game, WEST, EAST, along=0.0, cleared=0.0)
    first.first = True
    signals = Signals(game.railway.network, [standing, first])

    holder = signals.let_on(first, 1, first.along)

    assert holder is standing
    assert first.claims == []


def ring(game: Game, waited: tuple[float, float]) -> tuple[Train, Train]:
    one = placed(game, WEST, EAST, along=1.0, cleared=4.5)
    other = placed(game, EAST, WEST, along=1.0, cleared=4.5)
    one.giving_way, other.giving_way = other.name, one.name
    one.waited, other.waited = waited
    for train in (one, other):
        train.stood = RING_WAIT
        train.asked = 5
        train.first = True
    return one, other


def test_of_trains_waiting_on_each_other_in_a_ring_the_one_that_waited_least_gives_way() -> None:
    game = game_with((WEST, EAST, TrackWidth.DOUBLE))
    one, other = ring(game, waited=(0.5, 0.1))
    signals = Signals(game.railway.network, [one, other])

    gave = signals.untie()

    assert gave == [other]
    assert all(claim[3] <= other.along + SAME for claim in other.claims)
    assert other.cleared < 4.5 and other.asked == 0 and not other.first
    assert other.gave_way_to == (one.name,)
    assert one.cleared == 4.5 and one.first


def test_trains_waiting_on_each_other_only_a_moment_are_left_to_come_apart_by_themselves() -> None:
    game = game_with((WEST, EAST, TrackWidth.DOUBLE))
    one, other = ring(game, waited=(0.5, 0.1))
    other.stood = RING_WAIT / 2
    signals = Signals(game.railway.network, [one, other])

    gave = signals.untie()

    assert gave == []
    assert other.cleared == 4.5


def test_a_train_that_gave_way_names_the_trains_it_broke_the_deadlock_with() -> None:
    train = Train("Diesel 1", gave_way_to=("Diesel 2", "Diesel 3", "Steam engine 4"))

    status = gave_way_status(train)

    assert status == "Gave way to break a deadlock with Diesel 2, Diesel 3 and Steam engine 4"


def test_two_trains_going_round_corners_beside_a_cell_without_track_keep_running() -> None:
    game = game_with((WEST, EAST, TrackWidth.DOUBLE))
    parting = placed(game, WEST, EAST, along=1.0, cleared=4.5)
    other = placed(game, WEST, EAST, along=3.0, cleared=4.5)
    corner, entry, ways = (2, 2), (0.0, 0.0), ((1.0, 0.0), (0.0, 1.0))
    for train, exit_ in zip((parting, other), ways, strict=True):
        train.claims.append((corner, entry, exit_, 2.0, 2.0, False, FAST_LANE))
    signals = Signals(game.railway.network, [parting, other])

    limit, _ = signals.limit(parting)

    assert limit >= parting.along


@pytest.mark.parametrize(("track", "free"), [(SLOW_LANE, False), (FAST_LANE, True)])
def test_trains_run_side_by_side_through_the_corners_of_quadruple_track_into_a_stop(
    monkeypatch: pytest.MonkeyPatch, track: int, free: bool
) -> None:
    monkeypatch.setattr(Railway, "quadruple_open", property(lambda _: True))
    game = Game(Constructions(flat_map(rows=16, cols=24)))
    game.finances.cash = 1e9
    top, bottom = (3, 9), (11, 9)
    for station in (top, bottom):
        game.build_station(station)
    assert game.lay_track(top, bottom, TrackWidth.QUADRUPLE).ok
    ahead = placed(game, top, bottom, cleared=None, lane=SLOW_LANE)
    beside = placed(game, top, bottom, lane=track)
    beside.along = ahead.along - 1.5
    signals = Signals(game.railway.network, [ahead, beside])
    corners = [p for p in passes(game.railway.network, beside) if p.touch]

    _, held_by = signals.limit(beside)

    assert corners
    assert (held_by is None) == free


def test_a_train_under_way_keeps_its_speed_while_the_game_is_paused() -> None:
    game = game_with((WEST, EAST, TrackWidth.SINGLE))
    train = shuttle(game, WEST, EAST)
    run_months(game, 0.05)
    running = train.pace, train.status

    game.time_passed(0.0)

    assert running[0] > 0
    assert (train.pace, train.status) == running
