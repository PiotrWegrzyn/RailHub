import math
from contextlib import nullcontext

import numpy as np
import pytest
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art import lit_scene
from railroads.ui.pixel.art.lit_scene import (
    CELL_METRES,
    COLOURS,
    GLYPHS,
    WORDS,
    Paint,
    Part,
    Scene,
    Stuff,
    drawn,
    few_colours,
    lit,
)
from railroads.ui.pixel.art.painter import Sprite, drawn_at

# How a letter looks on a board, its empty sides left off.
SHAPES = {
    letter: tuple(
        zip(*(column for column in zip(*rows, strict=True) if "#" in column), strict=True)
    )
    for letter, rows in GLYPHS.items()
}


def read(board: np.ndarray, letter_wide: float) -> str:
    """The word whose strokes are True on a picture of a board, its letters five strokes across
    `letter_wide` pixels."""
    rows = np.flatnonzero(board.any(axis=1))
    word, inked = "", board.any(axis=0)
    # Strokes meeting at their corners only leave a pixel between them.
    inked |= np.roll(inked, 1) & np.roll(inked, -1)
    starts = np.flatnonzero(inked & ~np.roll(inked, 1))
    ends = np.flatnonzero(inked & ~np.roll(inked, -1)) + 1
    for start, end in zip(starts, ends, strict=True):
        across = round((end - start) / letter_wide * 5)
        spots = start + (np.arange(across) + 0.5) * (end - start) / across
        down = rows[0] + (np.arange(7) + 0.5) * (rows[-1] + 1 - rows[0]) / 7
        seen = board[np.ix_(down.astype(int), spots.astype(int))]
        shape = tuple(tuple("#" if inked else "." for inked in row) for row in seen)
        word += next((letter for letter, like in SHAPES.items() if like == shape), "?")
    return word


@pytest.mark.parametrize("long", [2.6, 3.2, 4.9, 5.9])
def test_a_board_spells_a_real_word_in_latin_letters(long: float) -> None:
    scene = Scene()
    high = 0.7
    corners = [(0.0, 0.0, 0.0), (long, 0.0, 0.0), (long, 0.0, high), (0.0, 0.0, high)]
    with scene.shadeless():
        scene.face(corners, Paint((240, 238, 230), Stuff.LETTERS, 0.36), (0, 1, 0))

    with drawn_at(400):
        sprite = drawn(lit(scene, 0), Part.WHOLE)

    k = 400 * PIXEL_CELL_WIDTH / CELL_METRES
    pixels = np.asarray(sprite.image).astype(int)
    edge = round(0.12 * k)
    left, foot = sprite.anchor
    top = foot - round(high * math.sqrt(1 - TILT**2) * k)
    board = pixels[top + edge : foot - edge, left + edge : left + round(long * k) - edge]
    words = {
        read(board[..., :3].mean(axis=2) < 120, 0.8 * k * min((long - 0.3) / n, 1.7 * 0.36))
        for n in {len(word) for word in WORDS}
    }
    assert words & set(WORDS)


def test_smoke_kept_in_few_colours_fades_as_evenly_as_it_was_drawn() -> None:
    cover = np.linspace(0, 200, 160)
    pixels = np.zeros((120, 160, 4), dtype=np.uint8)
    pixels[:80] = (140, 136, 132, 0)
    pixels[:80, :, 3] = cover.round()
    grain = np.random.default_rng(3).integers(0, 256, (40, 160, 3))
    pixels[80:] = np.concatenate([grain, np.full((40, 160, 1), 255)], axis=2)

    few = np.asarray(few_colours(Sprite(Image.fromarray(pixels), (0, 0))).image)

    shown = few[:80, :, 3].mean(axis=0)
    assert np.abs(shown - cover).max() < 4
    assert len(np.unique(few.reshape(-1, 4), axis=0)) <= COLOURS + 1


def test_oil_keeps_more_of_its_own_colour_before_a_wall_than_water_does() -> None:
    def middle(own: float) -> np.ndarray:
        scene = Scene()
        pool = [(-3.0, 0.0, 0.2), (3.0, 0.0, 0.2), (3.0, 3.0, 0.2), (-3.0, 3.0, 0.2)]
        scene.face(pool, Paint((200, 120, 30), Stuff.POOL, own), (0, 0, 1))
        wall = [(-3.0, -0.5, 0.0), (3.0, -0.5, 0.0), (3.0, -0.5, 8.0), (-3.0, -0.5, 8.0)]
        scene.face(wall, Paint((40, 60, 200)), (0, 1, 0))
        with drawn_at(24):
            sprite = drawn(lit(scene, 0), Part.WHOLE)
        k = 24 * PIXEL_CELL_WIDTH / CELL_METRES
        down = sprite.anchor[1] + round((1.5 * TILT - 0.2 * math.sqrt(1 - TILT**2)) * k)
        return np.asarray(sprite.image)[down, sprite.anchor[0], :3].astype(float)

    water, oil = middle(0.0), middle(0.8)

    assert oil[0] - oil[2] > water[0] - water[2] + 60


CREAM, BLUE = Paint((220, 200, 150)), Paint((40, 60, 160))


def middle_of(scene: Scene) -> np.ndarray:
    """The pixel in the middle of what stands in a scene, seen along -v, or a clear one where
    nothing does."""
    with drawn_at(8):
        picture = np.asarray(drawn(lit(scene, 0), Part.WHOLE).image).astype(int)
    solid = np.argwhere(picture[..., 3] == 255)
    if not len(solid):
        return np.zeros(4, dtype=int)
    row, col = (solid.min(axis=0) + solid.max(axis=0)) // 2
    return picture[row, col]


def test_a_slope_turned_away_shows_its_underside_and_not_the_ground() -> None:
    scene = Scene()
    slope = [(-3.0, -2.0, 0.0), (3.0, -2.0, 0.0), (3.0, 0.0, 3.0), (-3.0, 0.0, 3.0)]
    with scene.shadeless():
        scene.face(slope, BLUE, (0, -3, 2))

    red, _, blue, cover = middle_of(scene)

    assert cover == 255
    assert blue > red


@pytest.mark.parametrize(("before", "back_shows"), [(0.2, False), (1.0, True)])
def test_the_back_of_a_face_shows_only_well_before_what_faces_the_viewer(
    before: float, back_shows: bool
) -> None:
    scene = Scene()
    with scene.shadeless():
        for v, paint, way in ((0.0, CREAM, 1), (before, BLUE, -1)):
            wall = [(-3.0, v, 0.0), (3.0, v, 0.0), (3.0, v, 4.0), (-3.0, v, 4.0)]
            scene.face(wall, paint, (0, way, 0))

    red, _, blue, _ = middle_of(scene)

    assert (blue > red) == back_shows


def test_what_stands_behind_clear_glass_shows_through_it_in_the_sun() -> None:
    def wall(glazed: bool) -> np.ndarray:
        scene = Scene()
        scene.face([(-3, -1, 0), (3, -1, 0), (3, -1, 6), (-3, -1, 6)], BLUE, (0, 1, 0))
        if glazed:
            pane = Paint((176, 198, 210), Stuff.PANE, 0.3)
            with scene.clear():
                scene.face([(-3, 0, 0), (3, 0, 0), (3, 0, 6), (-3, 0, 6)], pane, (0, 1, 0))
        return middle_of(scene)

    bare, behind_glass = wall(False), wall(True)

    assert behind_glass[2] > behind_glass[0]
    assert (behind_glass[:3] > bare[:3]).all()
    assert (behind_glass[:3] - bare[:3]).max() < 60


def test_lamplight_keeps_the_shade_from_dimming_what_stands_in_it() -> None:
    def shaded_wall(lamplit: bool) -> np.ndarray:
        scene = Scene()
        scene.box((-9.0, -5.0), (-2.0, 8.0), (0.0, 12.0), BLUE)
        with scene.lamplit() if lamplit else nullcontext():
            scene.face([(-2, 0, 0), (2, 0, 0), (2, 0, 4), (-2, 0, 4)], CREAM, (0, 1, 0))
        with drawn_at(8):
            sprite = drawn(lit(scene, 0), Part.WHOLE)
        k = 8 * PIXEL_CELL_WIDTH / CELL_METRES
        up = round(2.0 * math.sqrt(1 - TILT**2) * k)
        return np.asarray(sprite.image)[sprite.anchor[1] - up, sprite.anchor[0], :3].astype(int)

    dim, bright = shaded_wall(False), shaded_wall(True)

    assert bright.sum() > 1.15 * dim.sum()


def test_faces_found_all_at_once_make_the_same_picture_as_found_one_by_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def picture() -> Sprite:
        scene = Scene()
        for turn in (0, 35, 70):
            with scene.placed(turn / 40, turn / 60, turn=turn):
                scene.box((-0.4, 0.4), (-0.2, 0.2), (0.0, 0.9), Paint((180, 60, 50), Stuff.BRICK))
                scene.lathe([(0.9, 0.3), (1.4, 0.12), (1.5, 0.12)], Paint((70, 90, 130)), sides=14)
        with drawn_at(40):
            return drawn(lit(scene, 20), Part.WHOLE)

    at_once = picture()
    monkeypatch.setattr(lit_scene, "AT_ONCE", -1)
    one_by_one = picture()

    assert at_once.anchor == one_by_one.anchor
    np.testing.assert_array_equal(np.asarray(at_once.image), np.asarray(one_by_one.image))
