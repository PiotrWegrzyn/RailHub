import itertools
import math

import pytest

from builders import flat_map
from railroads.sim.constructions import Constructions, Track, TrackWidth
from railroads.sim.growth import Growth
from railroads.sim.ladders import GrowthRule
from railroads.sim.railway import Railway
from railroads.sim.routes import build_station, lay_route, plan_route
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import DOUBLE_SPACING, GUIDEWAY, PILLAR_SHADED, TrackArt
from railroads.ui.pixel.train_layer import COVER_SLACK, Lanes, in_front, legs_in_front

ROW = 6
WEST, EAST = (ROW, 3), (ROW, 14)


def guideway() -> tuple[TrackArt, Track]:
    constructions = Constructions(flat_map())
    for col in range(3, 13):
        constructions.build(Track((ROW, col), (0, 6), TrackWidth.DOUBLE, maglev=True))
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)
    return track, constructions.track_at((ROW, 8))[0]


def part_at(track: TrackArt, cell: tuple[int, int]) -> tuple[tuple[float, float], float]:
    x, y = track.projection.to_pixels(*track.tile_map.grid.center(*cell))
    return (float(x) - 8.0, float(x) + 8.0), float(y)


def test_a_guideway_is_drawn_again_as_its_concrete_beams_over_the_ground_it_stands_on() -> None:
    track, piece = guideway()

    cover = track.guideway_cover(piece, 1.0)

    assert GUIDEWAY in {colour for _, colour in cover.strips}
    assert len(cover.grooves) == 2
    middle = part_at(track, (ROW, 8))[1]
    assert all(abs(y - middle) < 1.0 for _, y in cover.ground)


def test_a_guideway_stands_in_front_of_a_train_on_the_ground_under_it() -> None:
    track, piece = guideway()
    cover = track.guideway_cover(piece, 1.0)
    across, ground = part_at(track, (ROW, 8))

    covered = in_front(cover.ground, across, ground, COVER_SLACK)

    assert covered


def test_a_guideway_stands_behind_a_train_further_down_the_map() -> None:
    track, piece = guideway()
    cover = track.guideway_cover(piece, 1.0)
    across, ground = part_at(track, (ROW + 1, 8))

    covered = in_front(cover.ground, across, ground, COVER_SLACK)

    assert not covered


def test_a_guideway_stands_in_front_of_a_train_further_up_the_map() -> None:
    track, piece = guideway()
    cover = track.guideway_cover(piece, 1.0)
    across, ground = part_at(track, (ROW - 1, 8))

    covered = in_front(cover.ground, across, ground, COVER_SLACK)

    assert covered


def over_rails(rails: TrackWidth, guideway: TrackWidth) -> tuple[Railway, TrackArt]:
    constructions = Constructions(flat_map())
    growth = Growth(constructions, GrowthRule(trades=False))
    for cell in (WEST, EAST):
        build_station(growth, cell)
    for width, maglev in ((rails, False), (guideway, True)):
        route = plan_route(constructions, WEST, EAST, width, maglev=maglev)
        assert route is not None
        lay_route(growth, route)
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    return Railway(constructions), TrackArt(constructions.tile_map, constructions, projection)


@pytest.mark.parametrize(
    ("rails", "guideway", "beams"),
    [
        (TrackWidth.QUADRUPLE, TrackWidth.DOUBLE, 2),
        (TrackWidth.QUADRUPLE, TrackWidth.SINGLE, 1),
        (TrackWidth.DOUBLE, TrackWidth.SINGLE, 1),
        (TrackWidth.SINGLE, TrackWidth.DOUBLE, 2),
    ],
)
def test_a_guideway_has_its_own_beams_whatever_the_rails_under_it(
    rails: TrackWidth, guideway: TrackWidth, beams: int
) -> None:
    _, track = over_rails(rails, guideway)

    cover = track.guideway_cover(track.constructions.track_at((ROW, 8))[0], 1.0)

    assert len(cover.grooves) == beams


@pytest.mark.parametrize("lane", [0, 1])
def test_a_maglev_over_quadruple_track_rides_a_beam_of_its_guideway(lane: int) -> None:
    railway, track = over_rails(TrackWidth.QUADRUPLE, TrackWidth.DOUBLE)
    way = railway.route(WEST, EAST, maglev=True)
    assert way is not None
    path = way[0]
    halfway = sum(math.dist(a, b) for a, b in itertools.pairwise(path)) / 2

    shift = Lanes(track.guideways()).sideways(path, halfway, {None: lane})

    assert math.hypot(*shift) == pytest.approx(DOUBLE_SPACING / 2 * PIXEL_CELL_WIDTH * TILT)


def test_of_a_guideway_over_rails_only_the_legs_on_the_near_side_stand_in_front_of_a_train() -> (
    None
):
    constructions = Constructions(flat_map(24, 30))
    growth = Growth(constructions, GrowthRule(trades=False))
    north, south = (4, 14), (16, 8)
    for cell in (north, south):
        build_station(growth, cell)
    for maglev in (False, True):
        route = plan_route(constructions, north, south, TrackWidth.DOUBLE, maglev=maglev)
        assert route is not None
        lay_route(growth, route)
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)
    cover = track.guideway_cover(constructions.track_at((10, 11))[0], 1.0)
    across, ground = part_at(track, (10, 11))
    across = (across[0] - PIXEL_CELL_WIDTH, across[1] + PIXEL_CELL_WIDTH)

    in_front_of_it = legs_in_front(cover.legs, across, ground)

    assert in_front_of_it
    assert len(in_front_of_it) < len(cover.legs)
    assert all(max(y for _, y in shape) > ground for shape, _ in in_front_of_it)


def test_a_guideway_over_rails_is_drawn_again_with_the_crossheads_of_its_piers() -> None:
    _, track = over_rails(TrackWidth.DOUBLE, TrackWidth.DOUBLE)

    cover = track.guideway_cover(track.constructions.track_at((ROW, 8))[0], 1.0)

    assert PILLAR_SHADED in {colour for _, colour in cover.strips}
