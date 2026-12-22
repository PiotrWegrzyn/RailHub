import itertools
import math

import numpy as np
import pytest

from builders import flat_map, layer, open_boards
from railroads.sim.constructions import Constructions, Station, Track, TrackWidth
from railroads.sim.game import Game
from railroads.sim.routes import Bridging, plan_route
from railroads.sim.tilemap import Terrain
from railroads.sim.tiles import activate
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.sim.trains import Stop, Train
from railroads.ui.pixel.lanes import Lanes
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import (
    BED_HEIGHT,
    BRIDGE_RISE,
    FLYOVER_HOLD,
    FLYOVER_RISE,
    RAIL_TOP,
    TrackArt,
)

WEST, EAST = (7, 2), (7, 16)
RIVER = 9
NORTH, SOUTH = (1, 9), (13, 9)
CROSSING = (7, 9)


def bridged(bridge: Bridge = Bridge.WOOD) -> tuple[Game, TrackArt]:
    terrain = layer(14, 20, Terrain.LAND)
    terrain[:, RIVER] = Terrain.RIVER
    game = Game(Constructions(flat_map(14, 20, terrain=terrain)))
    game.finances.cash = 100_000_000.0
    game.build_station(WEST)
    game.build_station(EAST)
    activate(open_boards())
    game.railway.year = 1950
    assert game.lay_track(WEST, EAST, bridge=bridge).ok
    constructions = game.constructions
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    return game, TrackArt(constructions.tile_map, constructions, projection)


def flown_over() -> tuple[Game, TrackArt]:
    game = Game(Constructions(flat_map(14, 20)))
    game.finances.cash = 100_000_000.0
    assert game.lay_track(WEST, EAST, TrackWidth.DOUBLE).ok
    route = plan_route(
        game.constructions, NORTH, SOUTH, TrackWidth.DOUBLE, bridging=Bridging(Bridge.STEEL)
    )
    activate(open_boards())
    game.railway.year = 1950
    assert game.lay_track(NORTH, SOUTH, TrackWidth.DOUBLE, planned=route, bridge=Bridge.STEEL).ok
    constructions = game.constructions
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    return game, TrackArt(constructions.tile_map, constructions, projection)


def ramps_of(game: Game) -> list[tuple[Track, int]]:
    """Each piece of track running onto the flyover at CROSSING and which of its ends does."""
    constructions = game.constructions
    grid = game.tile_map.grid
    flyover = next(p for p in constructions.track_at(CROSSING) if constructions.is_flyover(p))
    ramps = []
    for point in flyover.ends:
        beyond, entry = grid.track_exit(CROSSING, point)
        for piece in constructions.track_at(beyond):
            if entry in piece.ends:
                ramps.append((piece, piece.ends.index(entry)))
    return ramps


def piece_in(game: Game, column: int) -> Track:
    return next(piece for piece in game.constructions.track() if piece.cell[1] == column)


def test_a_bridge_carries_its_track_high_over_the_river() -> None:
    game, track = bridged()
    bridge = piece_in(game, RIVER)

    rises = [track.rise_at(bridge, share) for share in (0.0, 0.5, 1.0)]

    assert bridge.bed == TrackBed.BRIDGE
    assert rises == [BRIDGE_RISE] * 3


def test_a_bridge_nothing_joins_at_its_far_end_stays_level_up_to_it() -> None:
    game, track = bridged()
    game.constructions.remove(piece_in(game, RIVER + 1))
    bridge = piece_in(game, RIVER)

    rises = [track.rise_at(bridge, share) for share in (0.0, 0.5, 1.0)]

    assert rises == [BRIDGE_RISE] * 3


def test_a_bridge_between_two_stations_lies_level_with_them_and_is_drawn() -> None:
    terrain = layer(14, 20, Terrain.LAND)
    terrain[:, RIVER] = Terrain.RIVER
    constructions = Constructions(flat_map(14, 20, terrain=terrain))
    constructions.build(Station((7, RIVER - 1)))
    bridge = Track((7, RIVER), (0, 6), bed=TrackBed.BRIDGE, bridge=Bridge.STEEL)
    constructions.build(bridge)
    constructions.build(Station((7, RIVER + 1)))
    projection = PixelProjection.of(constructions.tile_map.grid, 0.0, 1.0)
    track = TrackArt(constructions.tile_map, constructions, projection)

    shapes = track.shapes([bridge], 0, 0, *projection.size, 2, 1, lifted=False)

    assert [track.rise_at(bridge, share) for share in (0.0, 0.5, 1.0)] == [0.0] * 3
    assert shapes is not None


def test_track_beside_a_bridge_climbs_from_the_ground_to_its_deck() -> None:
    game, track = bridged()
    beside = piece_in(game, RIVER + 1)

    ends = sorted(track.rise_at(beside, share) for share in (0.0, 1.0))

    assert ends == [0.0, BRIDGE_RISE]


def test_a_flyover_runs_on_at_its_full_height_over_part_of_the_track_beside_it() -> None:
    game, track = flown_over()
    ramps = ramps_of(game)
    held = [FLYOVER_HOLD * 0.9 if end == 0 else 1 - FLYOVER_HOLD * 0.9 for _, end in ramps]

    rises = [track.rise_at(ramp, share) for (ramp, _), share in zip(ramps, held, strict=True)]

    assert len(ramps) == 2
    assert rises == [FLYOVER_RISE] * 2


def test_track_beside_a_flyover_comes_down_to_the_ground_at_its_far_end() -> None:
    game, track = flown_over()
    ramps = ramps_of(game)

    rises = [track.rise_at(ramp, 1.0 if end == 0 else 0.0) for ramp, end in ramps]

    assert rises == [0.0] * 2


def test_track_away_from_a_bridge_lies_on_the_ground() -> None:
    game, track = bridged()
    away = piece_in(game, RIVER + 3)

    rises = [track.rise_at(away, share) for share in (0.0, 0.5, 1.0)]

    assert rises == [0.0] * 3


def test_a_train_crossing_a_bridge_rides_on_the_rails_on_its_deck() -> None:
    game, track = bridged()
    train = Train("Test", stops=[Stop(WEST), Stop(EAST)])
    way = game.railway.route(WEST, EAST)
    assert way is not None
    train.path = way[0]
    train.along = sum(math.dist(a, b) for a, b in itertools.pairwise(train.path)) / 2

    into, *_, rises = Lanes(track).line(train, {None: 0}).points

    assert np.interp(train.along, into, rises) == pytest.approx(BRIDGE_RISE + RAIL_TOP)


def test_a_bridge_is_drawn_standing_up_over_the_river() -> None:
    game, track = bridged()
    bridge = piece_in(game, RIVER)
    grid = game.tile_map.grid
    x, y = (int(v) for v in track.projection.to_pixels(*grid.center(*bridge.cell)))
    left, top = x - 32, y - 32

    picture = track.layer([bridge], left, top, 64, 64)

    deck = picture[32 - round(BRIDGE_RISE), 32, 3]
    assert deck > 0.5


def test_what_a_flyover_draws_over_trains_under_it_stands_clear_over_the_ground() -> None:
    game, track = flown_over()
    constructions = game.constructions
    flyover = next(p for p in constructions.track_at(CROSSING) if constructions.is_flyover(p))

    cover = track.bridge_cover(flyover, 1.0)

    lowest = cover.shapes[..., 1].max()
    assert len(cover.shapes)
    assert lowest < max(y for _, y in cover.ground) - BRIDGE_RISE / 2


def test_the_ground_a_flyover_covers_trains_over_reaches_onto_the_track_beside_it() -> None:
    game, track = flown_over()
    constructions = game.constructions
    flyover = next(p for p in constructions.track_at(CROSSING) if constructions.is_flyover(p))
    own = track.centre_of(flyover)

    cover = track.bridge_cover(flyover, 1.0)

    assert len(cover.ground) > len(own)


def near_sides_in(track: TrackArt, piece: Track) -> np.ndarray:
    """The corners of the near sides round a piece's cell, from the middle of it."""
    x, y = (int(v) for v in track.projection.to_pixels(*track.tile_map.grid.center(*piece.cell)))
    shapes = track.shapes([piece], x - 32, y - 32, 64, 64, 1, 1, lifted=False)
    assert shapes is not None
    return shapes.near[:, :2] - 32


@pytest.mark.parametrize("bridge", list(Bridge))
def test_the_near_side_of_a_bridge_stands_up_from_its_deck_apart_from_the_track(
    bridge: Bridge,
) -> None:
    game, track = bridged(bridge)

    near = near_sides_in(track, piece_in(game, RIVER))

    assert len(near)
    assert near[:, 1].max() < -BRIDGE_RISE / 3


def test_track_on_the_ground_has_no_near_side() -> None:
    game, track = bridged()

    near = near_sides_in(track, piece_in(game, RIVER + 3))

    assert not len(near)


def test_track_climbs_to_a_bridge_on_a_deck_and_lies_on_ballast_only_at_its_foot() -> None:
    game, track = bridged()
    ramp = piece_in(game, RIVER + 1)
    up = track.rise_at(ramp, 0.0) > 0
    shares = (0.5, 0.99) if up else (0.5, 0.01)

    high, low = (track.bed_at(ramp, share) for share in shares)

    assert high == pytest.approx(RAIL_TOP)
    assert low == pytest.approx(RAIL_TOP + BED_HEIGHT)


def test_a_bridge_and_its_ramps_hide_the_ground_behind_them_and_not_that_before_them() -> None:
    game, track = bridged()
    bridge = piece_in(game, RIVER)
    x, y = (float(v) for v in track.projection.to_pixels(*game.tile_map.grid.center(*bridge.cell)))

    boxes = track.raised_boxes([bridge], int(x) - 64, int(y) - 64, 128, 128)

    def hidden(down: float) -> bool:
        left, top, right, bottom = boxes.T
        return bool(((left < x) & (x < right) & (top < y + down) & (y + down < bottom)).any())

    assert [hidden(down) for down in (-30.0, -BRIDGE_RISE, 4.0)] == [False, True, False]


def test_a_flyover_covers_trains_over_the_whole_width_of_its_deck() -> None:
    game, track = flown_over()
    constructions = game.constructions
    flyover = next(p for p in constructions.track_at(CROSSING) if constructions.is_flyover(p))
    middle = float(track.projection.to_pixels(*game.tile_map.grid.center(*CROSSING))[0])

    cover = track.bridge_cover(flyover, 1.0)

    x = cover.shapes[..., 0]
    assert (middle - x.min(), x.max() - middle) == pytest.approx((cover.half, cover.half), abs=0.5)
