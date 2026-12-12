import subprocess
import sys

import numpy as np
from screens import world_over_mountains

from railroads.sim.constructions import Building, BuildingKind, Track, TrackWidth
from railroads.sim.tilemap import Vegetation
from railroads.sim.track_rules import TrackBed
from railroads.ui.pixel.copies import (
    GROUND,
    TRACK,
    ChunkJob,
    Seen,
    WorldCopy,
    update_message,
    world_message,
)
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.world import PixelWorld


def loads_imgui(module: str) -> bool:
    script = f"import sys, {module}; print(any(m.startswith('imgui_bundle') for m in sys.modules))"
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )
    return result.stdout.strip() == "True"


def test_the_pixel_world_paints_without_imgui() -> None:
    loaded = loads_imgui("railroads.ui.pixel.world")

    assert not loaded


def test_a_copy_of_the_world_loads_without_imgui() -> None:
    loaded = loads_imgui("railroads.ui.pixel.copies")

    assert not loaded


def copied(world: PixelWorld, number: int = 1) -> WorldCopy:
    copy = WorldCopy()
    copy.start(number, world_message(world))
    return copy


def chunk_of(world: PixelWorld, cell: tuple[int, int]) -> tuple[int, int]:
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(*cell))
    return int(px // CHUNK), int(py // CHUNK)


def test_a_copy_paints_the_very_pixels_its_world_paints() -> None:
    world, mountains, plains = world_over_mountains()
    jobs = [
        ChunkJob(world, *chunk, resolution, fine, over)
        for chunk in (mountains, plains)
        for resolution, fine, over in ((1, False, False), (2, False, True), (2, True, False))
    ]

    copy = copied(world)

    for job in jobs:
        np.testing.assert_array_equal(copy.paint(1, job.drawing), job())


def test_a_copy_lays_out_the_very_track_and_ground_its_world_does() -> None:
    world, mountains, _ = world_over_mountains()
    for col in range(14, 26):
        bed = TrackBed.TUNNEL if col > 17 else TrackBed.GROUND
        world.constructions.build(Track((10, col), (0, 6), TrackWidth.SINGLE, bed))
    world.buildings_changed([(10, 17)])
    jobs = [
        ChunkJob(world, *chunk_of(world, (10, 17)), 8, what=TRACK),
        ChunkJob(world, *mountains, 2, fine_relief=True, what=GROUND),
    ]

    copy = copied(world)

    for job in jobs:
        np.testing.assert_array_equal(copy.paint(1, job.drawing), job())
    assert len(jobs[0]()) > 1


def test_a_copy_keeps_up_with_buildings_track_and_forests() -> None:
    world, _, plains = world_over_mountains()
    copy = copied(world)
    seen = Seen.now(world)
    world.constructions.build(Building((10, 4), BuildingKind.HOUSE))
    world.constructions.build(Track((10, 3), (0, 6)))
    forest = np.ravel_multi_index(([9, 9, 11], [3, 4, 5]), world.tile_map.grid.shape)
    world.tile_map.set_vegetation(forest, Vegetation.FOREST)
    before = world.render(*plains, 2)
    changed = world.buildings_changed([(10, 4), (10, 3), (9, 3), (9, 4), (11, 5)])

    copy.update(1, update_message(world, seen))
    behind = [
        chunk
        for chunk in changed
        if not np.array_equal(copy.paint(1, (*chunk, 2, False, False)), world.render(*chunk, 2))
    ]

    assert chunk_of(world, (10, 4)) in changed
    assert behind == []
    assert not np.array_equal(world.render(*plains, 2), before)


def test_nothing_is_sent_while_the_world_stays_as_it_was() -> None:
    world, _, _ = world_over_mountains()
    seen = Seen.now(world)

    message = update_message(world, seen)

    assert message is None


def test_a_copy_leaves_out_what_belongs_to_a_world_it_no_longer_has() -> None:
    world, _, plains = world_over_mountains()
    copy = copied(world, number=1)
    seen = Seen.now(world)
    old = copy.world
    world.constructions.build(Building((10, 4), BuildingKind.HOUSE))
    world.buildings_changed([(10, 4)])

    copy.start(2, world_message(world))
    copy.update(1, update_message(world, seen))
    painted = copy.paint(1, (*plains, 2, False, False))

    assert copy.world is not old
    assert painted is None
    assert update_message(world, seen) is not None
    assert np.array_equal(copy.paint(2, (*plains, 2, False, False)), world.render(*plains, 2))


def test_a_world_with_a_chunk_half_worked_out_can_be_copied() -> None:
    world, _, plains = world_over_mountains()
    begun = world.scenery_ready(plains, 0.0)

    copy = copied(world)

    assert not begun
    assert copy.world is not None
    np.testing.assert_array_equal(
        copy.world.scenery_in(*plains).sprite, world.scenery_in(*plains).sprite
    )


def test_a_copy_levels_the_ground_among_hills_as_its_world_does() -> None:
    world, _, _ = world_over_mountains()
    copy, seen, before = copied(world), Seen.now(world), world.elevation.hills
    world.constructions.build(Building((10, 11), BuildingKind.HOUSE))
    world.buildings_changed([(10, 11)])

    copy.update(1, update_message(world, seen))

    assert copy.world is not None
    assert not np.array_equal(world.elevation.hills, before)
    np.testing.assert_array_equal(copy.world.elevation.hills, world.elevation.hills)
