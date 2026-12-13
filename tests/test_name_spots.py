import numpy as np
import pytest

from railroads.ui.name_spots import GAP, Box, Name, Spot, name_spots, note_spot

BOUNDS = (0.0, 0.0, 400.0, 300.0)
NO_LINES = np.zeros((0, 2))
MARK, SIZE = (6.0, 6.0), (80.0, 14.0)


def box_of(spot: Spot, size: tuple[float, float] = SIZE) -> Box:
    left, top = spot.corner
    return left, top, left + size[0], top + size[1]


def mark_at(x: float, y: float) -> Box:
    return x - MARK[0], y - MARK[1], x + MARK[0], y + MARK[1]


def overlap(one: Box, other: Box) -> bool:
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]


def test_a_name_with_all_the_room_stands_right_beside_its_mark() -> None:
    [spot] = name_spots(
        [Name((100.0, 100.0), MARK, SIZE)], [mark_at(100.0, 100.0)], NO_LINES, BOUNDS
    )

    assert spot is not None
    assert spot.corner == (100.0 + MARK[0] + GAP, 100.0 - SIZE[1] / 2)
    assert spot.tie is None


def test_names_of_marks_close_together_run_into_neither_each_other_nor_a_mark() -> None:
    places = [(150.0, 140.0), (172.0, 140.0), (190.0, 152.0), (160.0, 160.0)]
    marks = [mark_at(*place) for place in places]

    spots = name_spots([Name(at, MARK, SIZE, must=True) for at in places], marks, NO_LINES, BOUNDS)

    boxes = [box_of(spot) for spot in spots]
    pairs = [(a, b) for at, a in enumerate(boxes) for b in boxes[at + 1 :]]
    assert not any(overlap(*pair) for pair in pairs)
    assert not any(overlap(box, mark) for box in boxes for mark in marks)


def test_a_name_keeps_off_a_line_running_out_of_its_mark() -> None:
    line = np.array([(x, 100.0) for x in range(100, 220, 6)], dtype=float)

    [spot] = name_spots([Name((100.0, 100.0), MARK, SIZE)], [mark_at(100.0, 100.0)], line, BOUNDS)

    left, top, right, bottom = box_of(spot)
    assert not any(left < x < right and top < y < bottom for x, y in line)


def test_a_name_by_the_maps_edge_stays_on_the_map() -> None:
    [spot] = name_spots(
        [Name((385.0, 290.0), MARK, SIZE)], [mark_at(385.0, 290.0)], NO_LINES, BOUNDS
    )

    left, top, right, bottom = box_of(spot)
    assert left >= 0 and top >= 0 and right <= BOUNDS[2] and bottom <= BOUNDS[3]


def test_a_name_with_no_room_is_left_out_unless_it_must_show() -> None:
    everywhere = [BOUNDS]
    place = (200.0, 150.0)

    spots = name_spots(
        [Name(place, MARK, SIZE), Name(place, MARK, SIZE, must=True)], everywhere, NO_LINES, BOUNDS
    )

    assert spots[0] is None
    assert spots[1] is not None


def test_a_name_pushed_far_off_its_mark_is_tied_to_it_by_a_line_over_no_other_name() -> None:
    at = (200.0, 150.0)
    round_it = [(200.0 - 90, 150.0 - 22, 200.0 + 90, 150.0 - 8), (200.0 - 90, 142.0, 190.0, 172.0)]
    taken = [mark_at(*at), *round_it, (210.0, 142.0, 290.0, 172.0)]

    [spot] = name_spots([Name(at, MARK, SIZE, must=True)], taken, NO_LINES, BOUNDS)

    assert spot.tie is not None
    start, end = spot.tie
    assert np.hypot(start[0] - at[0], start[1] - at[1]) < 12.0
    steps = np.linspace(0.0, 1.0, 30)
    points = [
        (start[0] + (end[0] - start[0]) * s, start[1] + (end[1] - start[1]) * s) for s in steps
    ]
    assert not any(a < x < c and b < y < d for x, y in points for a, b, c, d in taken[1:])


@pytest.mark.parametrize("under", [True, False])
def test_a_note_goes_where_its_name_kept_room_for_it(under: bool) -> None:
    spot = Spot((100.0, 100.0), under=under)

    x, y = note_spot(spot, SIZE, (60.0, 19.0), [box_of(spot)], NO_LINES, BOUNDS)

    assert x == 100.0
    assert y > 100.0 + SIZE[1] if under else y + 19.0 < 100.0


def test_a_note_finds_another_side_of_its_name_once_its_room_is_taken() -> None:
    spot = Spot((100.0, 100.0))
    taken = [box_of(spot), (90.0, 115.0, 200.0, 140.0)]

    x, y = note_spot(spot, SIZE, (60.0, 19.0), taken, NO_LINES, BOUNDS)

    assert not any(overlap((x, y, x + 60.0, y + 19.0), box) for box in taken)


def test_a_spot_moved_takes_its_tie_along() -> None:
    spot = Spot((10.0, 20.0), ((1.0, 2.0), (3.0, 4.0)), under=False, along=0.5)

    moved = spot.moved(5.0, -5.0)

    assert moved == Spot((15.0, 15.0), ((6.0, -3.0), (8.0, -1.0)), under=False, along=0.5)
