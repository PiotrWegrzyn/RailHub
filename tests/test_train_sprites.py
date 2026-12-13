import itertools
import math
from collections.abc import Callable
from dataclasses import replace

import numpy as np
import numpy.typing as npt
import pytest
from PIL import Image

from railroads.sim.goods import Good
from railroads.sim.grids import HexGrid
from railroads.sim.trains import GENERATIONS
from railroads.ui.iso_camera import LOOKS, GridLook
from railroads.ui.pixel import trains
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.models import (
    SHADES,
    Face,
    Model,
    corner_counts,
    draw_model,
    shade,
    without_fine,
)
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.train_layer import MAX_TEXTURE
from railroads.ui.pixel.trains import (
    DETAIL,
    DRAWN_AT,
    HEADINGS,
    MODELS,
    PAINTED_FINER,
    SCALE,
    Drawings,
    GrownTrainSprites,
    Look,
    TrainSprites,
    _on_shade,
    fine_pictures,
    generation_of,
    train_sprites,
)
from railroads.ui.pixel.wagon_loads import LOADS

# Between them built of every kind of face: boxes, plates, cylinders lying and standing, slopes,
# noses, lofts and logs moved across their car. On the tank wagon some faces lie equally far back,
# so which is painted last hangs on their depths being summed exactly as draw_model sums them.
EVERY_KIND_OF_FACE = {
    "planet": (Look.ENGINE, "planet"),
    "lint": (Look.ENGINE, "lint"),
    "scotsman tender": (Look.TENDER, "flying_scotsman"),
    "logs": (Good.LOGS, True, 2),
    "oil": (Good.OIL, True, 4),
    "tank wagon": (Good.TANKS, True, 5),
    "compartment coach": (Good.PASSENGERS, True, 2),
    "maglev section": (Look.SECTION, Good.PASSENGERS, True),
}


def projection() -> PixelProjection:
    return PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)


def picture(
    sprites: TrainSprites | GrownTrainSprites, look: object, index: int
) -> npt.NDArray[np.uint8]:
    x, y, width, height, _, _ = sprites.places[(look, index)]
    return sprites.image[y : y + height, x : x + width]


def test_every_engine_and_car_is_drawn_for_every_heading() -> None:
    sprites = train_sprites(tuple(float(v) for v in projection().matrix.ravel()))

    looks = {look for look, _ in sprites.places}

    assert looks == set(MODELS)
    assert len(sprites.places) == len(MODELS) * HEADINGS


def test_a_car_running_east_is_longer_than_it_is_tall_and_outlined() -> None:
    sprites = train_sprites(tuple(float(v) for v in projection().matrix.ravel()))

    pixels = picture(sprites, (Good.GOODS, True, 4), 0)

    solid = pixels[..., 3] > 0
    rows, cols = np.nonzero(solid)
    assert np.ptp(cols) > np.ptp(rows)
    assert tuple(pixels[rows.min(), cols[rows == rows.min()][0], :3]) == (22, 18, 18)


@pytest.mark.parametrize("generation", range(1, GENERATIONS + 1))
def test_a_full_coal_car_shows_its_load(generation: int) -> None:
    sprites = train_sprites(tuple(float(v) for v in projection().matrix.ravel()))

    load = LOADS[Good.COAL].color
    coal = {shade(load, level) for level in SHADES}

    empty = Image.fromarray(picture(sprites, (Good.COAL, False, generation), 0))
    full = Image.fromarray(picture(sprites, (Good.COAL, True, generation), 0))

    assert coal & colours(full)
    assert not coal & colours(empty)


@pytest.mark.parametrize("grid_look", LOOKS.values(), ids=LOOKS.keys())
@pytest.mark.parametrize("look", EVERY_KIND_OF_FACE.values(), ids=EVERY_KIND_OF_FACE.keys())
def test_the_sheet_holds_the_pictures_draw_model_draws(look: object, grid_look: GridLook) -> None:
    grid = HexGrid(rows=10, cols=10, km_per_cell=2.0)
    matrix = PixelProjection.of(grid, grid_look.angle_deg, grid_look.cell_units).matrix
    drawn = [
        draw_model(MODELS[look](), 2 * math.pi * index / HEADINGS, matrix, DETAIL * SCALE)
        for index in range(HEADINGS)
    ]

    sprites = train_sprites(tuple(float(v) for v in matrix.ravel()))

    for index, (image, anchor) in enumerate(drawn):
        assert np.array_equal(picture(sprites, look, index), np.asarray(image))
        assert sprites.places[(look, index)][4:] == anchor


def test_the_nearest_heading_is_picked() -> None:
    sprites = train_sprites(tuple(float(v) for v in projection().matrix.ravel()))

    east = sprites.place((Look.ENGINE, "planet"), 0.01)
    almost_east = sprites.place((Look.ENGINE, "planet"), 2 * math.pi - 0.01)

    assert east == almost_east


def averaged(
    image: Image.Image, anchor: tuple[int, int], by: int
) -> tuple[npt.NDArray[np.float64], tuple[int, int]]:
    """A picture with every `by` by `by` pixels averaged, counted from its anchor, and where the
    anchor lands."""
    pixels = np.asarray(image, dtype=np.float64)
    left, top = -anchor[0] % by, -anchor[1] % by
    right, bottom = -(pixels.shape[1] + left) % by, -(pixels.shape[0] + top) % by
    padded = np.pad(pixels, ((top, bottom), (left, right), (0, 0)))
    blocks = padded.reshape(padded.shape[0] // by, by, padded.shape[1] // by, by, 4)
    return blocks.mean(axis=(1, 3)), ((anchor[0] + left) // by, (anchor[1] + top) // by)


@pytest.mark.parametrize("times", [3, 12])
@pytest.mark.parametrize("look", EVERY_KIND_OF_FACE.values(), ids=EVERY_KIND_OF_FACE.keys())
def test_a_close_up_picture_is_what_draw_model_draws_large_shrunk_by_averaging(
    look: object, times: int
) -> None:
    matrix = projection().matrix
    model = MODELS[look]()
    model.faces = [replace(face, finest=False) for face in model.faces]
    by = DRAWN_AT * PAINTED_FINER // times
    pixels = DETAIL * SCALE * times * by
    heading = 2 * math.pi * 5 / HEADINGS
    large, anchor = draw_model(model, heading, matrix, pixels, fine=True, outline=False)
    expected, (x, y) = averaged(large, anchor, by)
    rows, cols = np.nonzero(expected[..., 3] == 255)

    (drawn,) = fine_pictures(tuple(float(v) for v in matrix.ravel()), look, times, (5,))

    shown = np.asarray(drawn.image, dtype=np.float64)[
        rows + drawn.anchor[1] - y, cols + drawn.anchor[0] - x
    ]
    off = np.abs(shown - expected[rows, cols]).max(axis=1)
    assert len(rows) > 20
    assert np.quantile(off, 0.99) <= 2


def test_every_size_of_a_close_up_picture_is_shrunk_from_one_drawing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    drawn = []
    draw = trains._picture
    monkeypatch.setattr(trains, "DRAWINGS", Drawings())
    monkeypatch.setattr(trains, "_picture", lambda *given: drawn.append(given) or draw(*given))

    sizes = [
        fine_pictures(key, (Look.ENGINE, "planet"), times, (3,))[0].image.width
        for times in (2, 6, 9, 12, 24)
    ]

    assert len(drawn) == 1
    assert sizes == sorted(set(sizes))


@pytest.mark.parametrize("times", [5, 9, 18])
def test_a_close_up_picture_of_an_odd_size_stands_where_the_others_do(times: int) -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())

    reaches = []
    for size in (times, DRAWN_AT):
        (drawn,) = fine_pictures(key, (Look.ENGINE, "planet"), size, (3,))
        solid = drawn.image.getchannel("A").point(lambda alpha: 255 if alpha > 127 else 0)
        left, top, right, bottom = solid.getbbox()
        x, y = drawn.anchor
        reaches.append(np.array([left - x, top - y, right - x, bottom - y]) / size)

    odd, even = reaches
    assert np.abs(odd - even).max() < 2 / times


def test_a_line_thinner_than_a_pixel_fades_in_a_small_close_up_picture(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    stripe = ((-0.18, 0.18), (0.2, 0.204), 0.0806, (250, 0, 0))
    monkeypatch.setitem(MODELS, "striped", lambda: boxed(lambda model: model.panel(*stripe)))

    (small,), (big,) = (fine_pictures(key, "striped", times, (0,)) for times in (2, 24))

    assert reds(big.image)
    assert not reds(small.image)


def shade_round_a_block(times: int) -> tuple[np.ndarray, tuple[int, int]]:
    block = Image.new("RGBa", (20, 10), (200, 0, 0, 255))
    shown = _on_shade(Sprite(block, (0, 0)), times)
    return np.asarray(shown.image)[..., 3], shown.anchor


def test_from_afar_a_train_keeps_a_line_a_pixel_wide() -> None:
    alpha, (left, top) = shade_round_a_block(2)

    rows, cols = np.nonzero(alpha)

    assert (alpha[rows, cols] == 255).all()
    assert (cols.min(), cols.max()) == (left - 1, left + 20)
    assert (rows.min(), rows.max()) == (top - 1, top + 10)


def test_up_close_a_train_stands_on_a_soft_shade_darker_below_it() -> None:
    alpha, (left, top) = shade_round_a_block(12)

    above, below = alpha[top - 3, left + 10], alpha[top + 12, left + 10]

    assert 0 < below < 255
    assert above < below


def test_drawings_not_asked_for_lately_are_let_go_past_their_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    noise = np.random.default_rng(1).integers(0, 255, (4, 40, 40, 4), dtype=np.uint8)
    pictures = [Sprite(Image.fromarray(pixels, "RGBa"), (3, 4)) for pixels in noise]
    monkeypatch.setattr(trains, "DRAWINGS_BUDGET", int(3.5 * noise[0].size))
    drawings = Drawings()
    for name, drawing in zip("abca", (*pictures[:3], pictures[0]), strict=True):
        drawings.keep(name, drawing)

    drawings.keep("d", pictures[3])

    again = drawings.get("a")
    assert drawings.get("b") is None
    assert again is not None
    assert again.anchor == (3, 4)
    assert np.array_equal(np.asarray(again.image), noise[0])
    assert drawings.held <= trains.DRAWINGS_BUDGET


def test_fine_pictures_are_as_many_times_as_big_as_the_sheets() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    sprites = train_sprites(key)
    sheet = Image.fromarray(picture(sprites, (Good.COAL, True, 4), 0))
    left, top, right, bottom = sheet.getchannel("A").getbbox()

    (fine,) = fine_pictures(key, (Good.COAL, True, 4), 4, (0,))

    fine_left, fine_top, fine_right, fine_bottom = fine.image.getchannel("A").getbbox()
    assert 3 * (right - left - 2) < fine_right - fine_left < 4.5 * (right - left)
    assert 3 * (bottom - top - 2) < fine_bottom - fine_top < 4.5 * (bottom - top)


def boxed(detail: Callable[[Model], None]) -> Model:
    model = Model()
    model.box((-0.2, 0.2), (-0.08, 0.08), (0.0, 0.4), (90, 90, 90))
    detail(model)
    return model


def colours(image: Image.Image) -> set[tuple[int, ...]]:
    return {tuple(c) for c in np.asarray(image)[..., :3].reshape(-1, 3).tolist()}


def reds(image: Image.Image) -> set[tuple[int, ...]]:
    return {(r, g, b) for r, g, b in colours(image) if r > 2 * (g + b) + 40}


def low_plate(model: Model) -> None:
    with model.fine():
        model.panel((-0.18, 0.18), (0.01, 0.05), 0.0806, (250, 0, 0))


def test_a_fine_detail_is_drawn_only_when_the_model_is_drawn_fine() -> None:
    model = boxed(low_plate)

    far, _ = draw_model(model, 0.3, projection().matrix, 4.0)
    near, _ = draw_model(model, 0.3, projection().matrix, 4.0, fine=True)

    assert not reds(far)
    assert reds(near)


def test_a_fine_detail_low_on_a_tall_side_is_painted_over_that_side() -> None:
    model = boxed(low_plate)

    for heading in (0.3, 1.9, 3.4, 5.0):
        near, _ = draw_model(model, heading, projection().matrix, 4.0, fine=True)

        assert reds(near)


def test_a_coarse_face_stands_in_only_far_out() -> None:
    def stand_in(model: Model) -> None:
        with model.coarse():
            model.box((-0.1, 0.1), (-0.05, 0.05), (0.4, 0.5), (0, 0, 250))

    model = boxed(stand_in)
    blue = {shade((0, 0, 250), level) for level in SHADES}

    far, _ = draw_model(model, 0.3, projection().matrix, 4.0)
    near, _ = draw_model(model, 0.3, projection().matrix, 4.0, fine=True)

    assert blue & colours(far)
    assert not blue & colours(near)


@pytest.mark.parametrize(("down", "seen"), [(0, True), (45, True), (59, True), (61, False)])
def test_an_underside_shows_up_to_where_the_viewer_looks_down_from(down: int, seen: bool) -> None:
    lean = math.radians(down)
    out, up = 0.1 * math.sin(lean), 0.1 * math.cos(lean)
    corners = [(-0.2, -out, 0.3 - up), (0.2, -out, 0.3 - up), (0.2, out, 0.3 + up)]
    flank = Face([*corners, (-0.2, out, 0.3 + up)], (250, 0, 0), (0.0, up, -out))
    model = Model()
    model.box((0.4, 0.5), (0.0, 0.1), (0.0, 0.1), (90, 90, 90))
    model.faces.append(flank)

    image, _ = draw_model(model, 0.0, projection().matrix, 4.0)

    assert bool(reds(image)) == seen


def test_a_normal_leaning_from_the_viewer_to_shade_a_face_does_not_hide_it() -> None:
    corners = [(-0.2, -0.1, 0.3), (0.2, -0.1, 0.3), (0.2, 0.1, 0.3), (-0.2, 0.1, 0.3)]
    model = Model()
    model.box((0.4, 0.5), (0.0, 0.1), (0.0, 0.1), (90, 90, 90))
    model.faces.append(Face(corners, (250, 0, 0), (0.0, -0.9, 0.44)))

    image, _ = draw_model(model, 0.0, projection().matrix, 4.0)

    assert reds(image)


def test_corners_are_counted_in_the_whole_numbers_numpy_repeats_by_on_any_platform() -> None:
    model = boxed(low_plate)

    counts = corner_counts(model.faces)

    assert counts.dtype == np.intp
    assert counts.tolist() == [len(face.corners) for face in model.faces]


def test_a_model_built_without_fine_details_has_only_the_rest() -> None:
    make = MODELS[(Look.ENGINE, "flying_scotsman")]
    full = make()

    with without_fine():
        bare = make()

    assert not any(face.fine for face in bare.faces)
    assert bare.faces == [face for face in full.faces if not face.fine]


@pytest.mark.parametrize("good", list(Good), ids=[good.name for good in Good])
def test_every_full_car_carries_more_than_a_bare_frame(good: Good) -> None:
    frame = Model()
    frame.box((-0.24, 0.24), (-0.07, 0.07), (0.035, 0.06), (0, 0, 0))
    frame.wheels([0.17, -0.17], 0.035, (0, 0, 0), 0.075)

    cars = [MODELS[(good, True, generation)]() for generation in range(1, GENERATIONS + 1)]

    for full in cars:
        assert len([face for face in full.faces if not face.fine]) > len(
            [face for face in frame.faces if not face.fine]
        )


@pytest.mark.parametrize("look", [(Look.ENGINE, "flying_scotsman"), (Look.ENGINE, "f7")])
def test_the_finest_details_show_only_at_the_closest_zooms(look: tuple[Look, str]) -> None:
    model = MODELS[look]()

    finest = [face for face in model.faces if face.finest]

    assert finest
    assert all(face.fine and not face.drawn(True) for face in finest)
    assert all(face.drawn(True, finest=True) for face in finest)


def test_looks_drawn_as_they_are_wanted_are_the_sheets_pictures() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    sheet = train_sprites(key)
    looks = list(EVERY_KIND_OF_FACE.values())

    grown = GrownTrainSprites(key, looks)

    for look in looks:
        for index in range(HEADINGS):
            assert np.array_equal(picture(grown, look, index), picture(sheet, look, index))
            assert grown.places[(look, index)][4:] == sheet.places[(look, index)][4:]


def test_only_the_looks_given_are_drawn_up_front() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())

    grown = GrownTrainSprites(key, [(Look.ENGINE, "planet")])

    assert {look for look, _ in grown.places} == {(Look.ENGINE, "planet")}


def test_a_look_is_drawn_when_it_is_first_placed() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    grown = GrownTrainSprites(key)

    x, y, width, height, _, _ = grown.place((Good.COAL, True, 4), 0.0)

    assert grown.has((Good.COAL, True, 4))
    assert y + height <= grown.height
    assert grown.image[y : y + height, x : x + width, 3].any()


def test_looks_are_drawn_ahead_only_while_there_is_time() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    none_ahead = GrownTrainSprites(key)
    all_ahead = GrownTrainSprites(key)

    none_ahead.draw_ahead(0.0)
    all_ahead.draw_ahead(math.inf)

    assert not none_ahead.places
    assert {look for look, _ in all_ahead.places} == {
        look for look in MODELS if generation_of(look) is None
    }


@pytest.mark.parametrize("look", [(Look.UNIT, "kiha40", 3), (Look.UNIT, "kiha40", "cream", 3)])
def test_a_further_section_of_an_engine_is_of_no_generation_of_wagons(look: object) -> None:
    generation = generation_of(look)

    assert generation is None


def test_the_cars_of_a_generation_of_wagons_are_drawn_ahead_once_one_of_them_is_wanted() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    grown = GrownTrainSprites(key, [(Good.COAL, True, 3)])

    grown.draw_ahead(math.inf)

    looks = {look for look, _ in grown.places}
    assert {generation_of(look) for look in looks} == {None, 3}
    assert looks >= {look for look in MODELS if generation_of(look) == 3}


def test_every_look_drawn_ahead_fits_in_one_texture() -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    grown = GrownTrainSprites(key, [(Good.COAL, True, n) for n in range(1, GENERATIONS + 1)])

    grown.draw_ahead(math.inf)

    assert {look for look, _ in grown.places} == set(MODELS)
    assert grown.height <= MAX_TEXTURE


def test_a_look_half_drawn_ahead_is_finished_the_next_time_there_is_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = tuple(float(v) for v in projection().matrix.ravel())
    at_once, in_parts = GrownTrainSprites(key), GrownTrainSprites(key)
    now = itertools.count()
    monkeypatch.setattr(trains.time, "perf_counter", lambda: float(next(now)))

    at_once.draw_ahead(40.0)
    for until in range(45, 85, 5):
        in_parts.draw_ahead(float(until))

    look = next(look for look, _ in at_once.places)
    assert in_parts.has(look)
    assert np.array_equal(in_parts.image[: in_parts.height], at_once.image[: at_once.height])
