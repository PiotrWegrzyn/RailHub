import math
from collections import Counter
from collections.abc import Iterable, Mapping

import numpy as np
import pytest

from builders import flat_map
from railroads.sim.constructions import Constructions, Station, Track, TrackWidth
from railroads.sim.grids import Cell
from railroads.sim.trains import ENGINES, Train
from railroads.ui.pixel import track_ends
from railroads.ui.pixel.ground_palette import ASPHALT_HALF, PAVEMENT
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import (
    BED_HEIGHT,
    GAUGE,
    RAIL_STOPS_FROM,
    ROAD_CLEAR,
    STOP_GAUGE,
    TRACK_SIZE,
    WIRE,
    TrackArt,
)
from railroads.ui.pixel.track_ribbons import BANK, BED, RAILS, SHAPE
from railroads.ui.pixel.train_layer import TrainLayer, _halves

MAP = flat_map(12, 14)
GRID = MAP.grid
CELL = (6, 6)
AXES = [(0, 6), (2, 8), (3, 9), (4, 10)]
SCALE = 8


def track_of(*built: Station | Track, levels: Mapping[Cell, int] | None = None) -> TrackArt:
    constructions = Constructions(MAP)
    for each in built:
        constructions.build(each)
    projection = PixelProjection.of(GRID, 0.0, 1.0)
    return TrackArt(MAP, constructions, projection, station_levels=levels)


def onward(point: int, width: TrackWidth = TrackWidth.SINGLE, **kind: bool) -> Track:
    """Straight track running on from CELL by a track point of it."""
    beyond, entry = GRID.track_exit(CELL, point)
    return Track(beyond, tuple(sorted((entry, (entry + 6) % 12))), width, **kind)


def way(point: int) -> np.ndarray:
    step = GRID.track_steps()[point]
    return step / np.hypot(*step)


def drawn(track: TrackArt, *pieces: Track, stations: bool = False) -> np.ndarray:
    """The corners of every shape of these pieces, and with `stations` of the track through
    stations, as the graphics card gets them."""
    shapes = track.shapes(
        list(pieces), 0, 0, *track.projection.size, SCALE, 1, lifted=False, stations=stations
    )
    assert shapes is not None
    return shapes.triangles


def on_map(track: TrackArt, corners: np.ndarray, lifted: float = 0.0) -> np.ndarray:
    """Where corners of shapes drawn so many art pixels over the ground lie from the middle of
    CELL, in cells."""
    x, y = track.projection.to_plane(corners[:, 0] / SCALE, corners[:, 1] / SCALE + lifted)
    return np.column_stack([x, y]) - GRID.center(*CELL)


def rails(track: TrackArt, *pieces: Track, stations: bool = False) -> np.ndarray:
    corners = drawn(track, *pieces, stations=stations)
    return on_map(track, corners[corners[:, -1] == RAILS], BED_HEIGHT)


@pytest.fixture
def stops(monkeypatch: pytest.MonkeyPatch) -> Counter[tuple[str, int]]:
    """How many stops of each kind a test draws at the end of track running each way, in degrees
    from the right of the picture."""
    found: Counter[tuple[str, int]] = Counter()
    stood = track_ends.stood

    def noted(kind: str, gx: float, gy: float) -> track_ends.Stood:
        found[kind, heading((gx, gy))] += 1
        return stood(kind, gx, gy)

    monkeypatch.setattr(track_ends, "stood", noted)
    return found


def heading(towards: Iterable[float]) -> int:
    x, y = towards
    return round(math.degrees(math.atan2(y, x))) % 360


@pytest.mark.parametrize("ends", AXES)
def test_a_station_no_track_joins_has_a_stop_at_both_its_ends(
    stops: Counter[tuple[str, int]], ends: tuple[int, int]
) -> None:
    track = track_of(Station(CELL, ends))

    drawn(track, stations=True)

    assert stops == {("sleepers", heading(way(point))): 1 for point in ends}


def test_the_stop_at_an_end_goes_once_track_joins_it(stops: Counter[tuple[str, int]]) -> None:
    track = track_of(Station(CELL, (0, 6)), onward(0))

    drawn(track, stations=True)

    assert stops == {("sleepers", heading(way(6))): 1}


@pytest.mark.parametrize("width", TrackWidth)
def test_every_track_of_plain_track_that_ends_has_a_stop_of_its_own(
    stops: Counter[tuple[str, int]], width: TrackWidth
) -> None:
    last = Track(CELL, (0, 6), width)
    track = track_of(last, onward(0, width))

    drawn(track, last)

    assert stops == {("sleepers", heading(way(6))): int(width)}


@pytest.mark.parametrize(
    ("level", "kind"), [(RAIL_STOPS_FROM - 1, "sleepers"), (RAIL_STOPS_FROM, "rails")]
)
def test_a_station_raised_high_has_stops_of_bent_rails_at_its_platforms_too(
    stops: Counter[tuple[str, int]], level: int, kind: str
) -> None:
    above, _ = GRID.track_exit(CELL, 4)
    track = track_of(Station(CELL, (0, 6)), Station(above, (0, 6), CELL), levels={CELL: level})

    drawn(track, stations=True)

    assert stops == {(kind, heading(way(0))): 2, (kind, heading(way(6))): 2}


def test_no_stop_stands_where_trains_cross_over_to_the_platform_beside(
    stops: Counter[tuple[str, int]],
) -> None:
    beside, _ = GRID.track_exit(CELL, 0)
    track = track_of(Station(CELL, (0, 6)), Station(beside, (2, 8), CELL))

    drawn(track, stations=True)

    assert stops == {("sleepers", heading(way(point))): 1 for point in (2, 6, 8)}


def test_track_running_into_the_side_of_a_station_ends_at_a_stop(
    stops: Counter[tuple[str, int]],
) -> None:
    beside, _ = GRID.track_exit(CELL, 0)
    last = Track(CELL, (0, 6))
    track = track_of(last, onward(6), Station(beside, (2, 8)))

    drawn(track, last)

    assert stops == {("sleepers", heading(way(0))): 1}


def test_rails_end_at_a_stop_where_only_a_guideway_runs_on_from_them(
    stops: Counter[tuple[str, int]],
) -> None:
    last = Track(CELL, (0, 6))
    track = track_of(last, onward(6), onward(0, maglev=True, rails=False))

    drawn(track, last)

    assert stops == {("sleepers", heading(way(0))): 1}


@pytest.mark.parametrize("ends", AXES)
def test_rails_run_to_the_edge_of_their_cell_where_track_joins_them_and_stop_short_where_none_does(
    ends: tuple[int, int],
) -> None:
    track = track_of(Station(CELL, ends), onward(ends[0]))
    edge = float(np.hypot(*GRID.track_steps()[ends[0]])) / 2

    found = rails(track, stations=True)

    joined, loose = ((found @ way(point)).max() for point in ends)
    assert joined == pytest.approx(edge, abs=0.01)
    assert loose < edge - ROAD_CLEAR


@pytest.mark.parametrize("half", [0.0, 0.05, 0.16])
@pytest.mark.parametrize("point", range(12))
def test_track_ends_just_clear_of_a_street_along_any_edge_of_its_cell(
    point: int, half: float
) -> None:
    out = way(point)
    edge = float(np.hypot(*GRID.track_steps()[point])) / 2

    short = track_of()._out_of_road(point, half)

    sides = [out * (edge - short) + np.array((-out[1], out[0])) * side for side in (-half, half)]
    clear = min(0.5 - float(side @ normal) for side in sides for normal in GRID.edge_normals())
    assert clear == pytest.approx(ROAD_CLEAR)


@pytest.mark.parametrize("width", TrackWidth)
@pytest.mark.parametrize("ends", AXES)
def test_no_rail_of_a_station_track_ends_at_lies_on_a_street(
    ends: tuple[int, int], width: TrackWidth
) -> None:
    track = track_of(Station(CELL, ends), onward(ends[0], width))

    found = rails(track, stations=True)

    loose = found[found @ way(ends[1]) > 0]
    assert (loose @ GRID.edge_normals().T).max() < 0.5 - ASPHALT_HALF - PAVEMENT


@pytest.mark.parametrize("station", [False, True])
@pytest.mark.parametrize("width", TrackWidth)
@pytest.mark.parametrize("ends", AXES)
def test_nothing_of_the_ballast_or_the_ground_strewn_round_it_lies_on_a_street_where_track_ends(
    ends: tuple[int, int], width: TrackWidth, station: bool
) -> None:
    last = Station(CELL, ends) if station else Track(CELL, ends, width)
    track = track_of(last, onward(ends[0], width))

    corners = drawn(track, *([] if station else [last]), stations=station)

    ballast = corners[corners[:, -1] >= BED]
    strewn = (ballast[:, -1] == BANK) & (np.abs(ballast[:, 3]) >= SHAPE.bank_foot)
    found = np.concatenate(
        [on_map(track, ballast[strewn]), on_map(track, ballast[~strewn], BED_HEIGHT)]
    )
    loose = found[found @ way(ends[1]) > 0]
    assert (loose @ GRID.edge_normals().T).max() <= 0.5 - ROAD_CLEAR + 1e-6


def test_the_tracks_of_a_station_on_quadruple_track_keep_as_far_apart_up_to_their_stops() -> None:
    track = track_of(Station(CELL, (0, 6)), onward(0, TrackWidth.QUADRUPLE))

    along, across = rails(track, stations=True).T

    by_platforms, at_stops = np.abs(along) < 0.1, along < along.min() + 0.01
    assert np.ptp(across[at_stops]) == pytest.approx(np.ptp(across[by_platforms]), abs=0.005)


def longest_half() -> float:
    """Half the length of the longest engine, tender or section of one."""
    bodies = (TrainLayer._parts(Train("Test", engine=engine)) for engine in ENGINES)
    return max(half for parts in bodies for half in _halves([middle for _, middle in parts]))


@pytest.mark.parametrize("width", TrackWidth)
@pytest.mark.parametrize("ends", AXES)
def test_the_longest_engine_coming_out_of_a_station_stands_clear_of_its_stops(
    ends: tuple[int, int], width: TrackWidth
) -> None:
    track = track_of(Station(CELL, ends), onward(ends[0], width))
    metre = GAUGE * TRACK_SIZE / STOP_GAUGE

    found = rails(track, stations=True)

    front = (found @ way(ends[1])).max() - track_ends.LONGEST * metre
    assert front > longest_half()


def test_the_wires_over_track_that_ends_come_no_further_than_its_rails() -> None:
    last = Track(CELL, (0, 6), electric=True)
    track = track_of(last, onward(0, electric=True))

    corners = drawn(track, last)

    wires = np.isclose(corners[:, 2:5] * 255, WIRE).all(axis=1)
    hung, laid = (on_map(track, corners[of])[:, 0] for of in (wires, corners[:, -1] == RAILS))
    assert hung.max() == pytest.approx(0.5, abs=0.01)
    assert hung.min() > laid.min()


@pytest.mark.parametrize("kind", track_ends.STOPS)
def test_a_stop_stands_on_the_rails_before_their_end_no_bigger_than_is_allowed_for(
    kind: str,
) -> None:
    along, _, up = track_ends._model(kind).corners.T

    assert -track_ends.LONGEST <= along.min() < along.max() <= 0.0
    assert -0.05 <= up.min() < up.max() <= track_ends.TALLEST


def covered(ring: np.ndarray, spots: np.ndarray) -> np.ndarray:
    """Which of the spots lie inside a convex outline."""
    sides = np.roll(ring, -1, axis=0) - ring
    across, down = (spots[:, None] - ring).transpose(2, 0, 1)
    turns = sides[:, 0] * down - sides[:, 1] * across
    return (turns > 1e-9).all(axis=1) | (turns < -1e-9).all(axis=1)


def spots_over(corners: np.ndarray) -> np.ndarray:
    (left, top), (right, bottom) = corners.min(axis=0), corners.max(axis=0)
    spots = np.meshgrid(np.linspace(left, right, 60), np.linspace(top, bottom, 60))
    return np.stack(spots, axis=-1).reshape(-1, 2)


@pytest.mark.parametrize("turn", range(0, 360, 45))
@pytest.mark.parametrize("kind", track_ends.STOPS)
def test_what_is_nearer_of_a_stop_is_painted_over_what_stands_behind_it(
    kind: str, turn: int
) -> None:
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    model = track_ends._model(kind)
    near = model.corners @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ track_ends.TO_VIEWER

    stop = track_ends.stood(kind, c, s)

    spots = spots_over(stop.corners[: len(near), :2])
    painted, nearest = np.full((2, len(spots)), -np.inf)
    for face in stop.faces:
        if face.paint != track_ends.OUTLINE:
            places = list(face.corners)
            ring = stop.corners[places, :2]
            inside = covered(ring, spots)
            plane = np.linalg.lstsq(np.column_stack([ring, np.ones(len(ring))]), near[places])[0]
            painted[inside] = spots[inside] @ plane[:2] + plane[2]
            nearest = np.maximum(nearest, np.where(inside, painted, -np.inf))
    shown = np.isfinite(painted)
    behind = nearest[shown] - painted[shown] > 0.05
    assert shown.sum() > 500
    assert behind.mean() < 0.05


@pytest.mark.parametrize("turn", range(0, 360, 45))
@pytest.mark.parametrize("kind", track_ends.STOPS)
def test_no_part_of_the_shadow_of_a_stop_falls_on_another(kind: str, turn: int) -> None:
    stop = track_ends.stood(kind, math.cos(math.radians(turn)), math.sin(math.radians(turn)))
    strips = [stop.corners[list(strip), :2] for strip in stop.shadow]

    spots = spots_over(np.concatenate(strips))
    times = sum(covered(strip, spots).astype(int) for strip in strips)

    assert times.max() == 1
