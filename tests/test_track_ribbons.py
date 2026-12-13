import numpy as np
import pytest

from builders import flat_map
from railroads.sim.constructions import Constructions, Track
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import TrackArt
from railroads.ui.pixel.track_ribbons import (
    BED,
    METRE,
    ROUNDED_PAST,
    SHAPE,
    SLEEPERS_BY,
    Lane,
    lane,
    rounded,
    sleeper_count,
)

MAP = flat_map(12, 14)
CELL = (6, 6)
PIXELS_A_METRE = METRE * PIXEL_CELL_WIDTH


def straight() -> Lane:
    flat = np.zeros(3)
    points = np.array([[0.0, 0.0], [10.0, 0.0], [20.0, 0.0]])
    return lane(points, flat, flat, PIXELS_A_METRE, np.array([0.0, 8.0, 16.0]), 0.5)


def track_of(*pieces: Track) -> TrackArt:
    constructions = Constructions(MAP)
    for piece in pieces:
        constructions.build(piece)
    return TrackArt(MAP, constructions, PixelProjection.of(MAP.grid, 0.0, 1.0))


def angle_between(one: np.ndarray, other: np.ndarray) -> float:
    return float(np.degrees(np.arccos(np.clip(abs(one @ other), 0.0, 1.0))))


@pytest.mark.parametrize("metres", [3.0, 10.0, 26.6, 53.2, 80.0])
def test_a_piece_of_track_has_its_sleepers_in_whole_fours(metres: float) -> None:
    count = sleeper_count(metres)

    assert count % SLEEPERS_BY == 0
    assert count >= SLEEPERS_BY


def test_sleepers_lie_as_far_apart_as_real_ones() -> None:
    count = sleeper_count(1 / METRE)

    assert 0.5 < 1 / METRE / count < 0.9


@pytest.mark.parametrize("forward", [False, True])
def test_the_rounded_end_of_the_ballast_is_as_wide_as_its_sides(forward: bool) -> None:
    each = straight()
    end = -1 if forward else 0

    _, strewn, _ = rounded(each, forward)

    sides = [each.at(out * SHAPE.apron, each.ground)[end, 1] for out in (-1.0, 1.0)]
    assert strewn[:, 1].min() == pytest.approx(min(sides))
    assert strewn[:, 1].max() == pytest.approx(max(sides))


def test_the_ground_strewn_past_the_end_of_the_ballast_reaches_as_far_as_rounded_past() -> None:
    each = straight()

    _, strewn, _ = rounded(each, True)

    reach = strewn[:, 0].max() - each.points[-1, 0]
    assert reach == pytest.approx(ROUNDED_PAST * PIXELS_A_METRE)


def test_track_turning_out_of_other_track_lies_its_sleepers_as_that_ones_where_they_part() -> None:
    main, branch = Track(CELL, (0, 6)), Track(CELL, (2, 6))
    track = track_of(main, branch)

    [(_, _, _, _, main_ways)] = track._sleeper_frames(track._laid(main))
    [(_, _, _, _, branch_ways)] = track._sleeper_frames(track._laid(branch))

    assert angle_between(branch_ways[-1], main_ways[-1]) < 1.0
    assert angle_between(branch_ways[0], main_ways[-1]) > 20.0


def test_track_crossing_other_track_leaves_out_its_sleepers_over_the_others() -> None:
    first, second = Track(CELL, (0, 6)), Track(CELL, (2, 8))
    track = track_of(first, second)

    [whole] = track._sleeper_plan(track._laid(first))
    [crossing] = track._sleeper_plan(track._laid(second))

    assert len(whole.kept) == 1
    assert len(crossing.kept) == 2


@pytest.mark.parametrize("ends", [(0, 6), (3, 9), (2, 8), (0, 4)])
def test_track_on_flat_land_is_told_to_lie_level(ends: tuple[int, int]) -> None:
    piece = Track(CELL, ends)
    track = track_of(piece)

    shapes = track.shapes([piece], 0, 0, *track.projection.size, 2, 1, lifted=False)

    assert shapes is not None
    ribbons = shapes.triangles[shapes.triangles[:, -1] >= BED]
    assert set(ribbons[:, 4].tolist()) == {1.0}
