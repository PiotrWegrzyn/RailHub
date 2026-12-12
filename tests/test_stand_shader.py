from dataclasses import replace

import numpy as np
import pytest
from screens import DrawnSheets
from test_pixel_world import make_world

from railroads.ui.pixel import world as world_module
from railroads.ui.pixel.layer import part_boxes
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.sheet import DENSITIES, SpriteSheet
from railroads.ui.pixel.stand_shader import (
    BEHIND_FLAT,
    BEHIND_STANDING,
    BEHIND_WILD,
    PAGE,
    StandShader,
    around,
    common,
    lift_source,
    shape_source,
    sheet_for,
    sprite_source,
    standing,
    tiles,
    track_source,
)


def test_each_scale_stands_sprites_from_the_sheet_drawn_at_it_or_the_finest_that_blows_up_evenly() -> (
    None
):
    scales = [1, 2, 3, 4, 6, 8, 12, 9, 5]

    sheets = [sheet_for(scale) for scale in scales]

    assert sheets == [1, 2, 3, 4, 6, 8, 12, 3, 1]


def test_a_scale_whose_sheet_is_not_here_yet_stands_sprites_from_a_coarser_one_blown_up() -> None:
    scales = [3, 6, 8, 12, 24]

    sheets = [sheet_for(scale, (1, 2, 4)) for scale in scales]

    assert sheets == [1, 2, 4, 4, 4]


def test_every_sheet_holds_the_same_sprites_as_big_as_its_resolution_makes_them() -> None:
    plain = SpriteSheet.load()

    sheets = {density: SpriteSheet.load_bytes(density) for density in DENSITIES}

    for density, drawn in sheets.items():
        assert drawn.names == plain.names
        assert np.abs(drawn.sizes - density * plain.sizes).max() <= 3 * density


def test_a_zipped_sprite_unpacks_to_the_pixels_drawn_on_its_sheet(
    drawn_sheets: DrawnSheets,
) -> None:
    sheet, places = drawn_sheets[3]
    x, y, w, h, _, _ = places["pine_0"]

    zipped = SpriteSheet.load_bytes(3)

    sprite = zipped.pixels[zipped.names.index("pine_0")]
    np.testing.assert_array_equal(sprite, np.asarray(sheet.crop((x, y, x + w, y + h))))


def test_the_sprites_standing_in_a_chunk_are_those_the_cpu_stands_there_in_its_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sheet = SpriteSheet.load()
    world = make_world(sheet)
    chunk = (int(world.scenery.x[0]) // CHUNK, int(world.scenery.y[0]) // CHUNK)
    stood: list[tuple[int, int]] = []
    monkeypatch.setattr(world_module, "_blend", lambda canvas, pixels, x, y: stood.append((x, y)))
    canvas = np.zeros((CHUNK, CHUNK, 4))
    world._stand_scenery(canvas, chunk[0] * CHUNK, chunk[1] * CHUNK, 1, under_track=True)
    world._stand_scenery(canvas, chunk[0] * CHUNK, chunk[1] * CHUNK, 1)

    found = standing(world.scenery_in(*chunk), sheet.sizes, sheet.anchors, chunk, 1, 1)

    assert [tuple(corner) for corner in found.corner.tolist()] == stood
    assert len(stood) > 3


def test_the_sprites_standing_in_a_chunk_tell_how_peaks_in_front_may_hide_each() -> None:
    sheet = SpriteSheet.load()
    world = make_world(sheet)
    count = len(world.scenery)
    numbered = replace(
        world.scenery,
        lift=np.arange(count),
        behind_peaks=np.arange(count) % 3 > 0,
        wild=np.arange(count) % 5 == 0,
        flat=np.arange(count) % 7 == 0,
    )
    at = int(np.flatnonzero(numbered.flat)[0])
    chunk = (int(numbered.x[at]) // CHUNK, int(numbered.y[at] - at) // CHUNK)

    found = standing(numbered, sheet.sizes, sheet.anchors, chunk, 1, 1)

    np.testing.assert_array_equal(found.sprite, numbered.sprite[found.lift])
    np.testing.assert_array_equal(found.foot, np.floor(numbered.y[found.lift]) - found.lift)
    flat, behind, wild = (
        values[found.lift] for values in (numbered.flat, numbered.behind_peaks, numbered.wild)
    )
    np.testing.assert_array_equal(found.behind == 0, ~behind)
    np.testing.assert_array_equal(found.behind == BEHIND_FLAT, behind & flat)
    np.testing.assert_array_equal(found.behind == BEHIND_WILD, behind & ~flat & wild)
    assert set(found.behind.tolist()) == {0, BEHIND_FLAT, BEHIND_STANDING, BEHIND_WILD}


def test_sprites_blown_up_cover_as_many_pixels_more_from_the_same_corner_scaled() -> None:
    world = make_world(SpriteSheet.load())
    drawn, scenery = world.sheet, world.scenery
    on_pixels = replace(scenery, x=np.rint(scenery.x), y=np.rint(scenery.y))
    chunk = (int(scenery.x[0]) // CHUNK, int(scenery.y[0]) // CHUNK)
    plain = standing(on_pixels, drawn.sizes, drawn.anchors, chunk, 1, 1)

    tripled = standing(on_pixels, drawn.sizes, drawn.anchors, chunk, 3, 3)

    np.testing.assert_array_equal(tripled.corner, plain.corner * 3)
    np.testing.assert_array_equal(tripled.size, plain.size * 3)


def test_track_is_drawn_finely_only_in_the_parts_of_a_chunk_it_crosses() -> None:
    span, step = CHUNK * 12, PAGE // 2

    crossed = tiles(span, step, (10.0, 10.0, step + 10.0, 20.0))
    every = tiles(span, step, (0.0, 0.0, float(span), float(span)))

    assert crossed == [(0, 0, step, step), (step, 0, step, step)]
    assert len(every) == 9
    assert sum(width * height for _, _, width, height in every) == span * span


def test_the_parts_of_a_chunk_wanted_are_drawn_in_the_smallest_region_round_them() -> None:
    span = CHUNK * 24
    boxes = part_boxes(span)

    one = around((boxes[4],), span)
    side_by_side = around((boxes[0], boxes[1]), span)

    assert one == boxes[4]
    assert side_by_side == (0, 0, boxes[1][0] + boxes[1][2], boxes[0][3])


def test_a_chunk_wanted_whole_or_in_all_its_parts_is_drawn_without_a_region() -> None:
    span = CHUNK * 24

    whole = around((), span)
    every_part = around(part_boxes(span), span)

    assert whole is None
    assert every_part is None


def test_the_shaders_hiding_behind_raised_ground_have_every_number_of_the_cpu_relief_written_in() -> (
    None
):
    sources = [track_source(), lift_source(), sprite_source()]

    assert all("@" not in source for source in sources)


def test_the_shader_drawing_track_has_every_number_of_the_track_model_written_in() -> None:
    source = shape_source()

    assert "@" not in source


def test_without_a_ground_shader_nothing_stands_on_the_graphics_card() -> None:
    stand = StandShader.make(None, SpriteSheet.load_bytes)

    assert stand is None


def test_two_boxes_share_the_pixels_both_hold() -> None:
    shared = common((0, 0, 10, 10), (6, 4, 10, 10))
    apart = common((0, 0, 10, 10), (10, 0, 5, 5))

    assert shared == (6, 4, 4, 6)
    assert apart is None
