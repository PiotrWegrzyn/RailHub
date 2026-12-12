import pytest

from builders import flat_map
from railroads.sim.constructions import Constructions, Track
from railroads.sim.growth import Growth
from railroads.sim.ladders import GrowthRule
from railroads.sim.routes import build_station
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import TrackArt
from railroads.ui.wires_lens import wires_of

ROW = 6


def railway(wired: str, station: int | None = None) -> Constructions:
    """Track along one row, a piece for each letter of `wired`: w with wires, p without, and
    none where there is a space."""
    constructions = Constructions(flat_map())
    if station is not None:
        build_station(Growth(constructions, GrowthRule(trades=False)), (ROW, station))
    for col, kind in enumerate(wired, start=3):
        if kind != " ":
            constructions.build(Track((ROW, col), (0, 6), electric=kind == "w"))
    return constructions


def gap_columns(constructions: Constructions) -> list[float]:
    """How many cells east of the middle of the first piece each sign stands."""
    return sorted(
        piece.cell[1] - 3 + (0.5 - share if piece.ends[0] == 0 else share - 0.5)
        for piece, share in wires_of(constructions).gaps
    )


@pytest.mark.parametrize(
    ("wired", "gaps"),
    [("www", []), ("ppp", []), ("wwpp", [1.5]), ("wppw", [0.5, 2.5])],
)
def test_wires_stop_where_wired_track_meets_track_without_them(
    wired: str, gaps: list[float]
) -> None:
    constructions = railway(wired)

    found = gap_columns(constructions)

    assert found == gaps


def test_wired_track_crossing_plain_track_is_no_gap() -> None:
    constructions = railway("ppp")
    constructions.build(Track((ROW, 4), (3, 9), electric=True))

    wires = wires_of(constructions)

    assert wires.gaps == []


def test_plain_track_branching_off_wired_track_has_its_sign_on_the_branch() -> None:
    constructions = railway("www")
    branch = Track((ROW, 4), (6, 10))
    constructions.build(branch)

    gaps = wires_of(constructions).gaps

    assert [piece for piece, _ in gaps] == [branch]
    assert 0.5 < gaps[0][1] < 1.0


def test_a_station_wires_come_into_carries_them_to_its_far_side() -> None:
    constructions = railway("w p", station=4)

    found = gap_columns(constructions)

    assert found == [1.5]


def test_a_line_ends_only_where_no_track_like_its_own_goes_on() -> None:
    constructions = railway("w" * 5 + "pp")

    lines = {line.wired: line for line in wires_of(constructions).lines}

    assert len(lines[True].pieces) == 5
    assert lines[True].ends == (True, True)
    assert lines[False].ends == (True, True)


def test_the_gaps_go_once_the_plain_track_is_wired() -> None:
    constructions = railway("wp")
    before = len(wires_of(constructions).gaps)

    constructions.remove(constructions.track_at((ROW, 4))[0])
    constructions.build(Track((ROW, 4), (0, 6), electric=True))

    assert (before, wires_of(constructions).gaps) == (1, [])


def art(constructions: Constructions) -> TrackArt:
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    return TrackArt(constructions.tile_map, constructions, projection)


@pytest.mark.parametrize(
    ("col", "stops"), [(3, (True, False)), (4, (False, False)), (5, (False, True))]
)
def test_wires_are_anchored_where_they_stop(col: int, stops: tuple[bool, bool]) -> None:
    constructions = railway("wwwp")
    piece = constructions.track_at((ROW, col))[0]
    east_first = piece.ends[0] == 0

    found = art(constructions).wire_stops(piece)

    assert found == (stops[::-1] if east_first else stops)


def test_wires_run_through_a_station_they_come_into_from_one_side() -> None:
    constructions = railway("w", station=4)
    track = art(constructions)

    station = track.station_piece((ROW, 4))

    assert station.electric
    assert sorted(track.wire_stops(station)) == [False, True]
