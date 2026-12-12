import itertools
import math

import numpy as np
import pytest

from builders import flat_map
from railroads.sim.constructions import Constructions, Track, TrackWidth
from railroads.sim.goods import Good
from railroads.sim.growth import Growth
from railroads.sim.ladders import GrowthRule
from railroads.sim.railway import Railway
from railroads.sim.routes import build_station, lay_route, plan_route
from railroads.sim.trains import Car, Stop, Train
from railroads.ui.pixel.lanes import BACK_IN_STOP, Lanes, Stand, lanes_of, stand
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import DOUBLE_SPACING, ISLAND_TRACKS, QUADRUPLE_OUTER, TrackArt
from railroads.ui.pixel.train_layer import TrainLayer, _halves
from railroads.ui.pixel.train_scale import COUPLING, SCALE

WEST, EAST = (6, 3), (6, 20)


def line(width: TrackWidth) -> tuple[Railway, TrackArt]:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    build_station(growth, WEST)
    build_station(growth, EAST)
    route = plan_route(constructions, WEST, EAST, width)
    assert route is not None
    lay_route(growth, route)
    railway = Railway(constructions)
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    return railway, TrackArt(constructions.tile_map, constructions, projection)


def path_of(railway: Railway, start, end) -> list:
    train = Train("Test", stops=[Stop(start), Stop(end)])
    way = railway.route(start, end)
    assert way is not None
    train.path = way[0]
    return train.path


def halfway(path: list) -> float:
    return sum(math.dist(a, b) for a, b in itertools.pairwise(path)) / 2


def ridden(
    track: TrackArt, path: list, along: float, held: dict | None = None
) -> tuple[float, float]:
    """Where on the map the front of a train `along` cells into its path rides."""
    train = Train("Test", path=path, along=along)
    into, _, xs, ys, _ = Lanes(track).line(train, held or {None: 0}).points
    return float(np.interp(along, into, xs)), float(np.interp(along, into, ys))


def test_a_train_on_double_track_rides_one_track_half_the_spacing_off_the_middle() -> None:
    railway, track = line(TrackWidth.DOUBLE)
    path = path_of(railway, WEST, EAST)

    _, y = ridden(track, path, halfway(path))

    assert abs(y - path[0][1]) == pytest.approx(DOUBLE_SPACING / 2)


def test_trains_going_opposite_ways_on_double_track_ride_different_tracks() -> None:
    railway, track = line(TrackWidth.DOUBLE)
    east, west = path_of(railway, WEST, EAST), path_of(railway, EAST, WEST)

    _, eastward = ridden(track, east, halfway(east))
    _, westward = ridden(track, west, halfway(west))

    assert eastward - east[0][1] == pytest.approx(west[0][1] - westward)


def test_a_train_stays_on_the_middle_of_single_track() -> None:
    railway, track = line(TrackWidth.SINGLE)
    path = path_of(railway, WEST, EAST)

    ways = [ridden(track, path, along / 10) for along in range(int(halfway(path) * 20))]

    assert all(y == pytest.approx(path[0][1]) for _, y in ways)


def test_the_track_a_train_rides_on_closes_in_where_double_track_runs_into_single() -> None:
    _railway, track = line(TrackWidth.DOUBLE)
    piece = track.constructions.track_at((6, 10))[0]
    track.constructions.remove(track.constructions.track_at((6, 11))[0])
    track.constructions.build(Track((6, 11), piece.ends))

    east_first = track.tile_map.grid.track_exit((6, 10), piece.ends[0])[0] == (6, 11)

    at_single_end = track.riding_side(piece, 0.0 if east_first else 1.0, True)
    on_the_way = track.riding_side(piece, 0.25 if east_first else 0.75, True)
    at_double_end = track.riding_side(piece, 1.0 if east_first else 0.0, True)

    assert at_single_end == pytest.approx(0.0)
    assert on_the_way == pytest.approx(DOUBLE_SPACING / 4)
    assert at_double_end == pytest.approx(DOUBLE_SPACING / 2)


def test_either_way_along_double_track_a_train_keeps_to_the_same_side_of_its_way() -> None:
    _railway, track = line(TrackWidth.DOUBLE)
    piece = track.constructions.track_at((6, 10))[0]

    forward = track.riding_side(piece, 0.5, True)
    backward = track.riding_side(piece, 0.5, False)

    assert forward == pytest.approx(DOUBLE_SPACING / 2)
    assert backward == pytest.approx(DOUBLE_SPACING / 2)


def single_branch(main: TrackWidth) -> tuple[TrackArt, Track, float]:
    railway, track = line(main)
    constructions = railway.constructions
    growth = Growth(constructions, GrowthRule(trades=False))
    build_station(growth, (11, 15))
    route = plan_route(constructions, (6, 11), (11, 15), TrackWidth.SINGLE)
    assert route is not None
    lay_route(growth, route)
    double = next(
        found
        for found in (constructions.track_at((6, col)) for col in range(4, 20))
        if {piece.width for piece in found} == {TrackWidth.SINGLE, main}
    )
    branch = next(piece for piece in double if piece.width == TrackWidth.SINGLE)
    shared = next(
        point for point in branch.ends if any(p.width == main and point in p.ends for p in double)
    )
    return track, branch, 0.0 if branch.ends[0] == shared else 1.0


@pytest.mark.parametrize(
    ("main", "leaves_from"),
    [(TrackWidth.DOUBLE, DOUBLE_SPACING / 2), (TrackWidth.QUADRUPLE, QUADRUPLE_OUTER)],
)
def test_single_track_branching_off_wider_track_leaves_from_the_outermost_track_it_can_turn_out_of(
    main: TrackWidth, leaves_from: float
) -> None:
    track, branch, share = single_branch(main)

    at_the_junction = track.riding_side(branch, share, True)
    far_end = track.riding_side(branch, 1.0 - share, True)

    assert abs(at_the_junction) == pytest.approx(leaves_from)
    assert far_end == pytest.approx(0.0, abs=1e-3)


def test_single_track_branching_off_quadruple_track_joins_all_four_of_its_tracks() -> None:
    track, branch, share = single_branch(TrackWidth.QUADRUPLE)

    drawn = track._sides_at(branch, [share], forks=True)

    half = DOUBLE_SPACING / 2
    assert sorted(abs(lane[0]) for lane in drawn) == pytest.approx(
        [half, half, QUADRUPLE_OUTER, QUADRUPLE_OUTER]
    )


@pytest.mark.parametrize(("lane", "off"), [(0, DOUBLE_SPACING / 2), (1, QUADRUPLE_OUTER)])
def test_a_train_on_quadruple_track_rides_the_inner_track_fast_and_the_outer_one_slow(
    lane: int, off: float
) -> None:
    railway, track = line(TrackWidth.QUADRUPLE)
    path = path_of(railway, WEST, EAST)
    middle = railway.network.cell_at(path[len(path) // 2])

    _, y = ridden(track, path, halfway(path), {middle: lane})

    assert abs(y - path[0][1]) == pytest.approx(off)


def test_quadruple_track_closes_its_outer_tracks_onto_the_inner_ones_where_it_meets_double() -> (
    None
):
    constructions = Constructions(flat_map())
    for col, width in (
        (5, TrackWidth.DOUBLE),
        (6, TrackWidth.QUADRUPLE),
        (7, TrackWidth.QUADRUPLE),
    ):
        constructions.build(Track((6, col), (0, 6), width))
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)
    piece = Track((6, 6), (0, 6), TrackWidth.QUADRUPLE)

    sides = track._sides_at(piece, [0.0, 0.5, 1.0])

    meeting_double, middle, onward = ([lane[k] for lane in sides] for k in range(3))
    assert sorted({round(abs(side), 4) for side in middle}) == pytest.approx(
        [DOUBLE_SPACING / 2, QUADRUPLE_OUTER]
    )
    half = DOUBLE_SPACING / 2
    assert sorted(meeting_double + onward) == pytest.approx(
        sorted([-half, -half, half, half] + [-QUADRUPLE_OUTER, -half, half, QUADRUPLE_OUTER])
    )


@pytest.mark.parametrize("width", [TrackWidth.DOUBLE, TrackWidth.QUADRUPLE])
def test_tracks_lie_further_apart_in_the_middle_of_a_bend_than_at_its_ends(
    width: TrackWidth,
) -> None:
    constructions = Constructions(flat_map())
    piece = Track((6, 6), (2, 6), width)
    constructions.build(piece)
    for end in piece.ends:
        cell, entry = constructions.tile_map.grid.track_exit(piece.cell, end)
        constructions.build(Track(cell, (entry, (entry + 6) % 12), width))
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)

    start, middle, end = np.array(track._sides_at(piece, [0.0, 0.5, 1.0])).T

    assert (np.diff(middle) > np.diff(start) * 1.1).all()
    assert (np.diff(middle) > np.diff(end) * 1.1).all()


def test_a_station_on_quadruple_track_opens_its_outer_tracks_round_two_island_platforms() -> None:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    build_station(growth, (6, 6))
    for col in (5, 7):
        constructions.build(Track((6, col), (0, 6), TrackWidth.QUADRUPLE))
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)
    piece = track.station_piece((6, 6))

    sides = sorted(lane[0] for lane in track._sides_at(piece, [0.5]))

    half = DOUBLE_SPACING / 2
    assert piece.width == TrackWidth.QUADRUPLE
    assert sides == pytest.approx([-(half + ISLAND_TRACKS), -half, half, half + ISLAND_TRACKS])


def test_track_branching_off_double_track_where_it_narrows_to_single_leaves_from_the_middle() -> (
    None
):
    constructions = Constructions(flat_map())
    grid = constructions.tile_map.grid
    cell = (6, 6)
    narrow, into_narrow = grid.track_exit(cell, 8)
    wide, into_wide = grid.track_exit(cell, 2)
    constructions.build(Track(narrow, (into_narrow, (into_narrow + 6) % 12)))
    constructions.build(Track(wide, (into_wide, (into_wide + 6) % 12), TrackWidth.DOUBLE))
    constructions.build(Track(cell, (2, 8), TrackWidth.DOUBLE))
    branch = Track(cell, (0, 8))
    constructions.build(branch)
    projection = PixelProjection.of(grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)

    drawn = track._sides_at(branch, [1.0], forks=True)

    assert [lane[0] for lane in drawn] == pytest.approx([0.0])


def test_a_train_is_drawn_on_the_track_of_quadruple_track_it_holds_through_the_junctions_between() -> (
    None
):
    four_lanes = {(5, 5), (5, 8)}
    point = (0.0, 0.0)
    train = Train("Test")
    train.claims = [
        ((5, 4), point, point, 0.0, 1.0, False, 0),
        ((5, 5), point, point, 1.0, 2.0, False, 1),
        ((5, 6), point, point, 2.0, 3.0, False, 0),
        ((5, 7), point, point, 3.0, 4.0, False, 0),
        ((5, 8), point, point, 4.0, 5.0, False, 0),
        ((5, 9), point, point, 5.0, 6.0, False, 0),
    ]

    lanes = lanes_of(train, four_lanes)

    assert [lanes[(5, col)] for col in range(4, 10)] == [1, 1, 1, 1, 0, 0]
    assert lanes[None] == 0


def test_a_junction_keeps_the_track_it_was_drawn_on_once_the_quadruple_track_behind_is_let_go() -> (
    None
):
    railway, track = line(TrackWidth.QUADRUPLE)
    four_lanes = {(5, 5), (5, 8)}
    point = (0.0, 0.0)
    train = Train("Test")
    train.path = path_of(railway, WEST, EAST)
    train.along = 4.5
    train.claims = [
        ((5, 5), point, point, 1.0, 2.0, False, 0),
        ((5, 6), point, point, 2.0, 3.0, False, 0),
        ((5, 7), point, point, 3.0, 4.0, False, 0),
        ((5, 8), point, point, 4.0, 5.0, False, 1),
    ]
    lanes = Lanes(track)
    lanes.of(train, four_lanes)
    train.claims = train.claims[1:]

    held = lanes.of(train, four_lanes)

    assert [held[(5, col)] for col in range(5, 9)] == [0, 0, 0, 1]


def test_a_train_on_the_outer_track_crosses_over_on_quadruple_track_into_double_at_a_junction() -> (
    None
):
    railway, track = line(TrackWidth.QUADRUPLE)
    constructions = track.constructions
    piece = constructions.track_at((6, 11))[0]
    constructions.remove(piece)
    constructions.build(Track((6, 11), piece.ends, TrackWidth.DOUBLE))
    constructions.build(Track((6, 11), (piece.ends[0], 4), TrackWidth.QUADRUPLE))
    path = path_of(railway, WEST, EAST)

    ways = [ridden(track, path, step / 50, {None: 1}) for step in range(int(halfway(path) * 100))]

    assert max(math.dist(a, b) for a, b in itertools.pairwise(ways)) < 0.06


def test_double_track_branching_off_quadruple_track_can_be_ridden_on_from_its_outer_track() -> None:
    _railway, track = line(TrackWidth.QUADRUPLE)
    constructions = track.constructions
    main = constructions.track_at((6, 11))[0]
    branch = Track((6, 11), (main.ends[0], 4), TrackWidth.DOUBLE)
    constructions.build(branch)
    end = 0.0 if branch.ends[0] == main.ends[0] else 1.0
    outer = track.riding_side(main, 0.0, True, 1)

    found = track.riding_choices(branch, end == 0.0, 1)

    assert found is not None
    assert found[0] == main.ends[0]
    assert any(at_end == pytest.approx(outer) for _, at_end in found[1])


def test_a_piece_ridden_before_the_track_it_branches_off_is_laid_is_ridden_as_a_branch_after() -> (
    None
):
    _railway, track = line(TrackWidth.DOUBLE)
    constructions = track.constructions
    main = constructions.track_at((6, 11))[0]
    constructions.remove(main)
    branch = Track((6, 11), (main.ends[0], 4), TrackWidth.SINGLE)
    constructions.build(branch)
    before = track.riding_choices(branch, True)

    constructions.build(main)
    after = track.riding_choices(branch, True)

    assert before is None
    assert after is not None
    assert after[0] == main.ends[0]


def test_double_track_closes_up_where_the_track_next_door_becomes_single() -> None:
    _railway, track = line(TrackWidth.DOUBLE)
    constructions = track.constructions
    here = constructions.track_at((6, 11))[0]
    beside = constructions.track_at((6, 12))[0]
    toward = 0.0 if here.ends[0] == 0 else 1.0
    before = track.riding_side(here, toward, True)

    constructions.remove(beside)
    constructions.build(Track((6, 12), beside.ends, TrackWidth.SINGLE))
    after = track.riding_side(here, toward, True)

    assert before == pytest.approx(DOUBLE_SPACING / 2)
    assert after == pytest.approx(0.0)


def curving_line() -> tuple[list, TrackArt]:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    start, end = (2, 3), (10, 14)
    build_station(growth, start)
    build_station(growth, end)
    route = plan_route(constructions, start, end, TrackWidth.SINGLE)
    assert route is not None
    lay_route(growth, route)
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    return path_of(Railway(constructions), start, end), TrackArt(
        constructions.tile_map, constructions, projection
    )


def pulling(path: list, cars: int = 6) -> Train:
    train = Train("Test", path=path, engine="f7")
    train.cars = [Car(Good.PASSENGERS) for _ in range(cars)]
    return train


def stood(track: TrackArt, train: Train) -> tuple[Stand, np.ndarray]:
    """Where the parts of a train stand on the rails, and half the length of each."""
    middles = [middle for _, middle in TrainLayer._parts(train)]
    halves = np.array(_halves(middles))
    ridden = Lanes(track).line(train, {None: 0})
    return stand([ridden], [train.along], [np.array(middles)], [halves]), halves


def along_the_way(train: Train, step: float = 0.1) -> list[float]:
    length = halfway(train.path) * 2
    return np.arange(train.length + 0.1, length, step).tolist()


def test_a_train_turns_smoothly_round_a_curve_instead_of_all_at_once_in_the_middle() -> None:
    path, track = curving_line()
    turns = [abs((a - b + 180) % 360 - 180) for a, b in itertools.pairwise(path_turns(path))]
    assert max(turns) >= 30
    train = pulling(path, cars=0)

    found = []
    for along in along_the_way(train, 0.02):
        train.along = along
        held, _ = stood(track, train)
        dx, dy = (held.ahead - held.behind)[:2, 0]
        found.append(math.degrees(math.atan2(dy, dx)))

    steps = [abs((b - a + 180) % 360 - 180) for a, b in itertools.pairwise(found)]
    assert max(steps) < 3


def path_turns(path: list) -> list[float]:
    return [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in itertools.pairwise(path)]


def test_both_bogies_of_every_car_ride_on_the_curve_its_track_is_drawn_along() -> None:
    path, track = curving_line()
    stations = [track.station_piece(cell) for cell in track.constructions.every_station_cell()]
    pieces = [*track.constructions.track(), *stations]
    rails = np.concatenate([np.array(track.centre_of(piece)) for piece in pieces])
    train = pulling(path)

    off = []
    for along in along_the_way(train):
        train.along = along
        held, _ = stood(track, train)
        x, y, _ = np.concatenate((held.ahead, held.behind), axis=1)[:, np.tile(held.out, 2)]
        off += np.hypot(x[:, None] - rails[:, 0], y[:, None] - rails[:, 1]).min(axis=1).tolist()

    assert max(off) < 0.05


def test_the_cars_of_a_train_keep_as_far_apart_round_a_bend_as_on_the_straight() -> None:
    path, track = curving_line()
    train = pulling(path)

    gaps = []
    for along in along_the_way(train):
        train.along = along
        held, halves = stood(track, train)
        middles = ((held.ahead + held.behind) / 2)[:2]
        ways = (held.ahead - held.behind)[:2]
        ways = ways / np.hypot(*ways) * halves
        back, front = middles - ways, middles + ways
        gaps += np.hypot(*(back[:, :-1] - front[:, 1:])).tolist()

    assert min(gaps) == pytest.approx(COUPLING * SCALE, abs=0.003)
    assert max(gaps) == pytest.approx(COUPLING * SCALE, abs=0.006)


def test_the_cars_behind_a_train_setting_off_are_still_inside_its_stop() -> None:
    railway, track = line(TrackWidth.SINGLE)
    train = pulling(path_of(railway, WEST, EAST))
    train.along = 0.6

    held, _ = stood(track, train)

    assert held.out[0]
    assert not held.out[-1]


def coming_out(track: TrackArt, railway: Railway, from_west: bool, cleared: float) -> Stand:
    """Where the parts of a train stand whose front is just out of its stop, its way on set so
    far, having come there from the west or from the east it goes back to."""
    path = path_of(railway, WEST, EAST)
    x, y = path[0]
    train = pulling(path)
    train.came_by = ([(x - 4.0 if from_west else x + 4.0, y), (x, y)], 4.0)
    train.along, train.cleared = 0.6, cleared
    return stood(track, train)[0]


def test_a_train_coming_out_of_a_stop_the_way_it_came_has_its_cars_on_the_way_it_came_by() -> None:
    railway, track = line(TrackWidth.SINGLE)

    held = coming_out(track, railway, from_west=True, cleared=10.0)

    assert held.out.all()
    assert held.ahead[0, -1] < track.tile_map.grid.center(*WEST)[0]


def test_a_train_turning_back_in_a_stop_keeps_its_cars_inside_it() -> None:
    railway, track = line(TrackWidth.SINGLE)

    held = coming_out(track, railway, from_west=False, cleared=10.0)

    assert held.out[0]
    assert not held.out[-1]


@pytest.mark.parametrize("engine", ["planet", "big_boy"])
def test_an_engine_coming_out_of_a_stop_shows_once_its_back_is_short_of_a_buffer_stop(
    engine: str,
) -> None:
    railway, track = line(TrackWidth.SINGLE)
    train = Train("Test", engine=engine, path=path_of(railway, WEST, EAST))
    [half, *_] = _halves([middle for _, middle in TrainLayer._parts(train)])
    shown = max(2 * half - BACK_IN_STOP, half)

    outs = []
    for train.along in (shown - 0.005, shown + 0.005):
        outs.append(bool(stood(track, train)[0].out[0]))

    assert outs == [False, True]


def test_a_train_waiting_for_its_way_out_of_a_stop_keeps_its_cars_inside_it() -> None:
    railway, track = line(TrackWidth.SINGLE)

    held = coming_out(track, railway, from_west=True, cleared=0.0)

    assert not held.out[-1]
