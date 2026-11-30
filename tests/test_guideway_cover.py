from builders import flat_map
from railroads.sim.constructions import Constructions, Track, TrackWidth
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import GUIDEWAY, TrackArt
from railroads.ui.pixel.train_layer import COVER_SLACK, in_front

ROW = 6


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
