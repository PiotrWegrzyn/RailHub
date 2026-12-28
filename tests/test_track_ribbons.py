import numpy as np
import pytest

from builders import flat_map
from railroads.sim.constructions import Constructions, Track
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.crossings import Paving
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import TrackArt
from railroads.ui.pixel.track_ribbons import (
    APART,
    BED,
    METRE,
    PAVED,
    PAVED_REACH,
    PLANKS,
    RAILS,
    ROADWAY,
    ROUNDED_PAST,
    RUBBER,
    SHAPE,
    SLABS,
    SLEEPERS,
    SLEEPERS_BY,
    Lane,
    Sleepered,
    crossing,
    lane,
    made_of,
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


@pytest.mark.parametrize("made", [PLANKS, SLABS, RUBBER])
@pytest.mark.parametrize("forward", [False, True])
def test_what_lies_between_the_rails_reaches_as_far_back_from_the_end_of_the_track_as_told(
    forward: bool, made: int
) -> None:
    metres = np.linspace(0.0, 30.0, 7)
    points = np.stack([metres * PIXELS_A_METRE, np.zeros(7)], axis=-1)
    along = metres / APART
    each = lane(points, np.zeros(7), np.zeros(7), PIXELS_A_METRE, along, 0.5)
    plan = Sleepered(along, along, along, ((0.0, float(along[-1])),))

    _, [between] = crossing([each], [plan], forward, (2.0, 6.15), made)

    from_end = abs(between[:, 0] / PIXELS_A_METRE - (30.0 if forward else 0.0))
    across = between[:, 3]
    assert (from_end.min(), from_end.max()) == pytest.approx((2.0, 6.15))
    assert (across.min(), across.max()) == pytest.approx((-PAVED_REACH, PAVED_REACH))
    assert made_of(between) == made


def test_a_road_lies_between_two_tracks_that_bend_at_other_places() -> None:
    lanes, plans = [], []
    for across, metres in ((0.0, [0.0, 1.0, 10.0, 30.0]), (-5.0, [0.0, 3.0, 5.0, 10.0, 30.0])):
        flat = np.zeros(len(metres))
        points = np.stack([np.array(metres), flat + across], axis=-1) * PIXELS_A_METRE
        along = np.array(metres) / APART
        lanes.append(lane(points, flat, flat, PIXELS_A_METRE, along, 0.5))
        plans.append(Sleepered(along, along, along, ((0.0, float(along[-1])),)))

    roads, _ = crossing(lanes, plans, False, (0.0, 6.15), PLANKS)

    middle = roads[-1][:, 0] / PIXELS_A_METRE
    assert (middle.min(), middle.max()) == pytest.approx((0.0, 6.15))


def test_a_road_crossing_track_lies_over_its_sleepers_and_under_its_rails() -> None:
    piece = Track(CELL, (0, 6))
    track = track_of(piece)
    track.paved = {(CELL, 0): Paving(SLABS, (0.0, 6.15))}

    shapes = track.shapes([piece], 0, 0, *track.projection.size, 2, 1, lifted=False)

    assert shapes is not None
    laid = shapes.triangles[:, -1].astype(int).tolist()
    order = [laid.index(material) for material in (SLEEPERS, ROADWAY, PAVED, RAILS)]
    assert order == sorted(order)


def test_a_road_gone_from_over_track_goes_from_its_drawing_too() -> None:
    piece = Track(CELL, (0, 6))
    track = track_of(piece)
    area = (0, 0, *track.projection.size, 2, 1)
    materials = []

    for paved in ({}, {(CELL, 0): Paving(PLANKS, (0.0, 4.0))}, {}):
        track.paved = paved
        shapes = track.shapes([piece], *area, lifted=False)
        assert shapes is not None
        materials.append(PAVED in shapes.triangles[:, -1])

    assert materials == [False, True, False]
