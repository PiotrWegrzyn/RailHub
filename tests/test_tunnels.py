import math

import numpy as np
import pytest
from screens import DrawnSheets

from builders import flat_map
from railroads.sim.constructions import Constructions, Station, Track
from railroads.sim.grids import HexGrid
from railroads.sim.tilemap import Relief
from railroads.sim.track_rules import TrackBed
from railroads.ui.pixel import track_ribbons
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.train_layer import OFF_SCREEN, _dusk
from railroads.ui.pixel.tunnel_portals import (
    ARCHES,
    TURNED,
    Guided,
    facing,
    plane,
    room,
    shows_until,
    stood,
)
from railroads.ui.pixel.tunnels import Mouth
from railroads.ui.pixel.world import PixelWorld

GREY = (128, 128, 128)
BEAM = Guided((0.0,), 10.0, 2.0, 1.4, 0.4, 0.2, (GREY, GREY, GREY, GREY))


@pytest.fixture(scope="module")
def sheet(drawn_sheets: DrawnSheets) -> SpriteSheet:
    return SpriteSheet.from_image(*drawn_sheets[1])


def under_a_ridge(sheet: SpriteSheet, way_in: Track | Station) -> PixelWorld:
    """Track under mountains in rows 4 to 6 of a plain, from the cell south of them, `way_in`, to
    the one north of them: in the middle it runs along the edge between two cells."""
    grid = HexGrid(rows=14, cols=14, km_per_cell=2.0)
    relief = np.full(grid.shape, Relief.FLAT, dtype=np.uint8)
    relief[4:7] = Relief.MOUNTAINS
    tile_map = flat_map(grid=grid, relief=relief)
    constructions = Constructions(tile_map)
    for piece in (
        way_in,
        Track((6, 6), (4, 9), bed=TrackBed.TUNNEL),
        Track((4, 6), (3, 10), bed=TrackBed.TUNNEL),
        Track((3, 6), (4, 10)),
    ):
        constructions.build(piece)
    world = PixelWorld(tile_map, constructions, sheet, 0.0, 1.0)
    world._grade()
    return world


@pytest.fixture(scope="module")
def world(sheet: SpriteSheet) -> PixelWorld:
    return under_a_ridge(sheet, Track((7, 5), (4, 10)))


def mouths_of(world: PixelWorld) -> list[Mouth]:
    """Its mouths, the southern one first."""
    found = [mouth for mouths in world.tunnels.mouths.values() for mouth in mouths]
    return sorted(found, key=lambda mouth: -mouth.y)


def into(mouth: Mouth, *cells: float) -> tuple[list[float], list[float]]:
    """Points on the track of a mouth, so many cells into the rock from it."""
    dx, dy = mouth.way
    return [mouth.x + dx * at for at in cells], [mouth.y + dy * at for at in cells]


def test_a_tunnel_opens_only_where_its_track_leaves_the_mountains(world: PixelWorld) -> None:
    mouths = mouths_of(world)

    assert [mouth.cell for mouth in mouths] == [(6, 6), (4, 6)]
    assert [mouth.from_behind for mouth in mouths] == [False, True]


@pytest.mark.parametrize("way_in", [Track((7, 5), (4, 10)), Station((7, 5), (4, 10))])
def test_the_rock_rises_over_the_portal_right_behind_the_mouth_of_a_tunnel(
    sheet: SpriteSheet, way_in: Track | Station
) -> None:
    world = under_a_ridge(sheet, way_in)
    mouth = mouths_of(world)[0]
    portal = ARCHES[1][0][0].crown * track_ribbons.METRE * 32

    before, behind = world.elevation.lift(*map(np.array, into(mouth, -0.05, 0.2)))

    assert behind - before > portal


def test_track_runs_into_a_tunnel_level(world: PixelWorld) -> None:
    for mouth in mouths_of(world):
        points = into(mouth, *np.linspace(-0.45, 0.0, 10).tolist())

        lifts = world.elevation.lift(*map(np.array, points))

        assert np.ptp(lifts) < 0.3


def test_trains_stay_out_of_sight_from_one_mouth_of_a_tunnel_to_the_other(
    world: PixelWorld,
) -> None:
    south, north = mouths_of(world)
    xs, ys = (
        np.linspace(a, b, 40)[1:-1].tolist() for a, b in zip(south[1:3], north[1:3], strict=True)
    )
    outside = [into(mouth, -0.1) for mouth in (south, north)]

    within = world.underground_all(xs, ys)

    assert all(within)
    assert not any(world.underground(x[0], y[0]) for x, y in outside)


def test_the_rails_in_a_tunnel_lie_as_high_as_at_its_mouth(world: PixelWorld) -> None:
    mouth = mouths_of(world)[0]

    lifts = world.rail_lifts(*into(mouth, 0.1, 0.3))

    assert lifts == pytest.approx(world.elevation.lift_at(mouth.x, mouth.y))


def test_a_car_half_in_a_tunnel_meets_its_mouth_at_the_front_of_the_portal(
    world: PixelWorld,
) -> None:
    mouth = mouths_of(world)[0]
    xs, ys = into(mouth, 0.1, -0.1)
    nose, tail = zip(xs, ys, strict=True)

    meeting = world.tunnels.meeting(mouth.cell, nose, tail)

    assert meeting is not None
    assert meeting.nose_in
    assert mouth.depth(*meeting.at) == pytest.approx(0.0, abs=1e-6)
    assert mouth.depth(*meeting.outside) < 0


def test_a_car_clear_of_a_mouth_facing_the_viewer_does_not_meet_it(world: PixelWorld) -> None:
    mouth = mouths_of(world)[0]
    xs, ys = into(mouth, -0.1, -0.3)
    nose, tail = zip(xs, ys, strict=True)

    assert world.tunnels.meeting(mouth.cell, nose, tail) is None


def test_the_dark_closes_in_on_a_car_towards_the_side_it_is_cut_off_at() -> None:
    clip = (-OFF_SCREEN, -OFF_SCREEN), (500.0, OFF_SCREEN)

    strips = _dusk(clip, 40.0)

    lefts, rights, lights = zip(*strips, strict=True)
    assert lefts[0] == -OFF_SCREEN
    assert rights[-1] == OFF_SCREEN
    assert lefts[1:] == rights[:-1]
    assert lights[0] == 1.0
    assert list(lights) == sorted(lights, reverse=True)


def test_only_portals_on_track_straight_across_the_picture_turn_to_the_viewer() -> None:
    slanting = math.cos(math.radians(60)), -math.sin(math.radians(60))

    sideways = facing(1.0, 0.0)

    assert facing(*slanting) == slanting
    assert math.degrees(math.atan2(-sideways[1], sideways[0])) == pytest.approx(TURNED)


@pytest.mark.parametrize("tracks", [1, 2, 4])
def test_a_train_on_the_outermost_track_fits_through_the_arch(tracks: int) -> None:
    half_a_train = 1.6

    assert room(tracks) > half_a_train


def test_the_track_runs_on_into_a_tunnel_as_the_same_strips_it_is_laid_of_outside() -> None:
    portal = stood((-2.5, 2.5), 0.5, -math.sqrt(0.75))

    made = {shape.material for shape in portal.track.shapes}

    strips = {
        track_ribbons.BED,
        track_ribbons.SLEEPERS,
        track_ribbons.RAIL_SHADE,
        track_ribbons.RAILS,
    }
    assert strips <= made


def test_a_guideway_runs_into_a_hood_of_its_own_over_the_portal_of_the_rails() -> None:
    alone = stood((), 0.5, -math.sqrt(0.75), BEAM)
    over_rails = stood((0.0,), 0.5, -math.sqrt(0.75), BEAM)

    assert not alone.track.shapes
    assert alone.hood.shapes
    assert over_rails.track.shapes
    assert over_rails.hood.shapes


def test_only_a_portal_seen_from_behind_hides_the_trains_running_into_it() -> None:
    towards, away = (stood((0.0,), 0.5, way * math.sqrt(0.75)) for way in (1, -1))

    assert towards.hiding
    assert not away.hiding


def test_a_wire_runs_up_to_the_front_of_a_portal_and_ends_behind_one_seen_from_behind() -> None:
    facing_us, away = (0.5, -math.sqrt(0.75)), (0.5, math.sqrt(0.75))

    to_the_front, over_the_wall = (shows_until(0.0, 5.3, 1, way) for way in (facing_us, away))

    assert to_the_front == plane(*facing_us).along(0.0)
    assert over_the_wall < to_the_front - 3.0
