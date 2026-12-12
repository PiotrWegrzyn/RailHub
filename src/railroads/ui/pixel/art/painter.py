"""The Painter every sprite is drawn with, the Sprite it makes, and the colours they share."""

import math
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art.layouts import HEX_TURN
from railroads.ui.pixel.projection import RGB, Point

# The four corners of a box's top: left, front, right and back (Painter.box).
type Top = tuple[Point, Point, Point, Point]

SHADOW = (0, 0, 0, 72)

TRUNK: RGB = (88, 60, 38)

PINES: list[tuple[RGB, RGB, RGB]] = [
    ((34, 58, 38), (52, 84, 54), (76, 110, 70)),
    ((36, 62, 36), (56, 88, 50), (82, 116, 66)),
    ((32, 56, 44), (48, 80, 62), (70, 104, 82)),
]

LEAVES: list[tuple[RGB, RGB, RGB]] = [
    ((37, 69, 34), (56, 97, 47), (86, 127, 65)),
    ((45, 78, 33), (70, 108, 47), (103, 140, 66)),
    ((63, 83, 35), (91, 113, 49), (128, 146, 72)),
]

WALLS: list[RGB] = [
    (228, 216, 190),
    (164, 82, 60),
    (238, 232, 216),
    (226, 190, 116),
    (224, 222, 212),
    (150, 56, 44),
    (198, 190, 172),
    (228, 172, 144),
    (214, 184, 130),
    (236, 230, 216),
    (192, 206, 174),
    (140, 70, 52),
    (232, 200, 184),
    (160, 78, 58),
    (226, 214, 186),
    (172, 166, 152),
    (168, 190, 204),
    (240, 236, 226),
]

# Each tier of homes has roofs of its own colour, so a glance tells them apart: houses grey slate,
# a few green, tenements navy, blocks of flats a muted plum, and skyscrapers picked out in gold.
ROOFS: list[RGB] = [
    (96, 104, 116),
    (78, 84, 94),
    (64, 70, 84),
    (86, 120, 92),
    (88, 96, 110),
    (120, 124, 130),
    (58, 62, 70),
    (92, 132, 112),
    (72, 78, 96),
    (74, 104, 76),
    (92, 98, 120),
    (52, 56, 66),
    (90, 96, 108),
    (82, 114, 88),
    (70, 76, 88),
    (60, 66, 78),
    (100, 108, 118),
    (80, 112, 90),
]

TENEMENT_WALLS: list[RGB] = [
    (230, 190, 110),
    (150, 72, 54),
    (234, 222, 194),
    (170, 204, 178),
    (178, 204, 220),
    (236, 230, 212),
    (176, 76, 56),
    (236, 230, 212),
    (226, 186, 170),
    (140, 66, 50),
    (214, 200, 160),
    (206, 180, 120),
]

TENEMENT_ROOFS: list[RGB] = [
    (38, 56, 104),
    (44, 62, 114),
    (34, 50, 96),
    (48, 66, 120),
    (40, 58, 108),
    (48, 50, 112),
    (36, 52, 98),
    (42, 60, 112),
    (46, 64, 116),
    (38, 54, 100),
    (50, 68, 122),
    (40, 56, 102),
]

FLAT_WALLS: list[RGB] = [(234, 230, 218), (150, 74, 56), (190, 186, 174)]

FLAT_ROOF: RGB = (118, 98, 126)

WINDOW: RGB = (58, 70, 92)

BRICK: RGB = (168, 86, 60)

METAL: RGB = (150, 152, 160)

TIMBER: RGB = (150, 112, 74)

STONE: RGB = (154, 150, 140)

ROCK: RGB = (124, 120, 114)

GLASS: RGB = (96, 136, 168)

FRUIT: list[RGB] = [(212, 52, 44), (236, 196, 60), (226, 112, 40)]

MILITARY_FLAG: RGB = (190, 50, 46)

CHURCH_WALL: RGB = (216, 208, 190)

CHURCH_ROOF: RGB = (112, 84, 78)

CROSS: RGB = (244, 214, 110)

LEAD: RGB = (104, 124, 140)

BARREL: RGB = (150, 100, 56)

HIVE: RGB = (226, 180, 78)


CAR_COLOURS: list[RGB] = [
    (222, 64, 92),
    (60, 110, 200),
    (240, 200, 70),
    (236, 236, 230),
    (60, 160, 100),
]

COPPER: RGB = (204, 124, 66)

THATCH: RGB = (186, 154, 88)

WHITEWASH: RGB = (238, 236, 228)


NAME_BOARD: RGB = (40, 74, 156)

STAINED: RGB = (62, 78, 132)

DOORWAY: RGB = (54, 46, 48)

SLATE: RGB = (78, 84, 98)

VERDIGRIS: RGB = (98, 150, 132)


# How tall chimneys and stacks stand against the height they are drawn for, so they hide less of
# the buildings behind them on the map.
CHIMNEY_SHARE = 0.6


def chimney_top(foot: float, top: float) -> float:
    """Where a chimney drawn from `foot` up to `top` ends, lowered by CHIMNEY_SHARE."""
    return foot - (foot - top) * CHIMNEY_SHARE


def shade(color: RGB, factor: float) -> RGB:
    r, g, b = color
    return (min(255, round(r * factor)), min(255, round(g * factor)), min(255, round(b * factor)))


@dataclass(frozen=True)
class Sprite:
    image: Image.Image
    anchor: tuple[int, int]


# How many pixels the Painter draws for every unit sprites are laid out in (drawn_at).
_fineness = 1.0


@contextmanager
def drawn_at(fineness: float) -> Iterator[None]:
    """Sprites drawn inside take `fineness` pixels for every unit of their layout, so they come
    out that much bigger with outlines and lines still one pixel wide: finer, not blown up."""
    global _fineness
    before, _fineness = _fineness, fineness
    try:
        yield
    finally:
        _fineness = before


def fineness() -> float:
    """How many pixels sprites drawn now take for every unit of their layout (drawn_at)."""
    return _fineness


# How far the models drawn now are turned on the ground about their sprite's anchor, in degrees
# the way the hands of a clock go (turned_on_ground).
_ground_turn = 0.0


@contextmanager
def turned_on_ground(degrees: float) -> Iterator[None]:
    """Models drawn inside, in metres (railroads.ui.pixel.art.homes.Frame), stand turned on the
    ground about their sprite's anchor by `degrees`, as a building taking half its cell is drawn
    to lie along its half (railroads.ui.pixel.art.layouts)."""
    global _ground_turn
    before, _ground_turn = _ground_turn, degrees
    try:
        yield
    finally:
        _ground_turn = before


def ground_turn() -> float:
    """How far the models drawn now are turned on the ground (turned_on_ground), in degrees."""
    return _ground_turn


def turned_about(x: float, y: float, dx: float, dy: float) -> Point:
    """The point `dx`, `dy` units from (x, y) on the screen of a model drawn flat on the ground,
    turned on the ground about (x, y) as the models drawn now are (turned_on_ground)."""
    if not _ground_turn:
        return x + dx, y + dy
    turn = math.radians(_ground_turn)
    cos, sin = math.cos(turn), math.sin(turn)
    return x + dx * cos - 2 * dy * sin, y + (dx * sin + 2 * dy * cos) / 2


def turned_back[N: (float, npt.NDArray[np.float32])](u: N, v: N) -> tuple[N, N]:
    """Where (u, v) in metres round its anchor lies on a model drawn now, turned on the ground
    (turned_on_ground), given where it would lie on the model unturned: the way back from the
    ground to the model."""
    if not _ground_turn:
        return u, v
    turn = math.radians(_ground_turn)
    cos, sin = math.cos(turn), math.sin(turn)
    a, b = (u + v) * cos + (u - v) * sin, (u - v) * cos - (u + v) * sin
    return (a + b) / 2, (a - b) / 2


def along_hex(
    corners: Iterable[tuple[float, float]], middle: tuple[float, float] = (0.0, 0.0)
) -> list[tuple[float, float]]:
    """The corners (u, v) in metres of ground laid along the edges of its hex round `middle`, the
    middle of the cell, as they lie on a model drawn turned on the ground (turned_on_ground):
    what stands on the ground turns and the ground itself stays in line with the hex."""
    spots = [turned_back(u - middle[0], v - middle[1]) for u, v in corners]
    return [(middle[0] + u, middle[1] + v) for u, v in spots]


# How much room a canvas gets round it, as a share of its width and height on every side, while
# models are drawn turned on the ground (turned_on_ground): a model turned reaches further out
# than the canvas it was laid out on.
TURNED_ROOM = 0.5


class Painter:
    """Draws on one sprite's canvas, with the anchor at (0, 0), at the fineness of drawn_at."""

    def __init__(self, width: float, height: float, anchor: tuple[float, float]) -> None:
        k = self._k = _fineness
        if _ground_turn:
            room_x, room_y = width * TURNED_ROOM, height * TURNED_ROOM
            width, height = width + 2 * room_x, height + 2 * room_y
            anchor = (anchor[0] + room_x, anchor[1] + room_y)
        self.image = Image.new("RGBA", (round(width * k), round(height * k)), (0, 0, 0, 0))
        self.anchor = (round(anchor[0] * k), round(anchor[1] * k))
        self._draw = ImageDraw.Draw(self.image)

    def layer(self) -> Painter:
        """A blank canvas the size of this one with its anchor in the same place, to draw on
        apart and lay over this one."""
        other = Painter.__new__(Painter)
        other._k = self._k
        other.image = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        other.anchor = self.anchor
        other._draw = ImageDraw.Draw(other.image)
        return other

    def _at(self, points: list[Point]) -> list[Point]:
        ax, ay = self.anchor
        k = self._k
        return [(ax + x * k, ay + y * k) for x, y in points]

    def polygon(self, points: list[Point], fill: RGB, outline: RGB | None = None) -> None:
        self._draw.polygon(self._at(points), fill=fill, outline=outline)

    def line(self, points: list[Point], fill: RGB) -> None:
        self._draw.line(self._at(points), fill=fill, width=max(1, round(self._k / 2)))

    def _box(self, left: float, top: float, right: float, bottom: float) -> tuple[float, ...]:
        """The box between two corners in pixels, whichever way round they are given: corners
        taken from a model swap places as it turns (turned_on_ground)."""
        (x0, y0), (x1, y1) = self._at([(left, top), (right, bottom)])
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    def rect(self, left: float, top: float, right: float, bottom: float, fill: RGB) -> None:
        self._draw.rectangle(
            self._box(left, top, right, bottom), fill=fill, outline=shade(fill, 0.6)
        )

    def ellipse(self, left: float, top: float, right: float, bottom: float, fill: RGB) -> None:
        self._draw.ellipse(
            self._box(left, top, right, bottom), fill=fill, outline=shade(fill, 0.65)
        )

    def blob(
        self, left: float, top: float, right: float, bottom: float, fill: RGB, alpha: int = 255
    ) -> None:
        """A filled ellipse with no outline; with `alpha` below 255 it replaces what is under it
        with that much cover, so the ground shows through it on the map."""
        self._draw.ellipse(self._box(left, top, right, bottom), fill=(*fill, alpha))

    def point(self, x: float, y: float, fill: RGB) -> None:
        if self._k == 1:
            self._draw.point(self._at([(x, y)]), fill=fill)
            return
        (x0, y0), (x1, y1) = self._at([(x, y), (x + 1, y + 1)])
        self._draw.rectangle((x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)), fill=fill)

    def glaze(self, points: list[Point], fill: RGB, alpha: float) -> None:
        """A see-through polygon of `fill` laid `alpha` opaque over what is drawn, such as the
        shadow eaves cast on a wall: what is under it still shows through."""
        overlay = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).polygon(self._at(points), fill=(*fill, round(255 * alpha)))
        self.image.alpha_composite(overlay)

    def shadow(self, half_width: float, half_height: float, reach: float = 3) -> None:
        """The soft oval a building throws on the ground round its anchor, reaching `reach` further
        on the side away from the light. It turns with a building standing beside track
        (turned_on_ground); it is round enough to lie the same under the small HEX_TURN."""
        overlay = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        left, right = -half_width + 1, half_width + reach
        top, bottom = -half_height, half_height + 1
        draw = ImageDraw.Draw(overlay)
        if abs(_ground_turn) > abs(HEX_TURN):
            middle_x, middle_y = (left + right) / 2, (top + bottom) / 2
            turns = [2 * math.pi * k / 72 for k in range(72)]
            rim = [
                turned_about(
                    middle_x,
                    middle_y,
                    (right - left) / 2 * math.cos(t),
                    (bottom - top) / 2 * math.sin(t),
                )
                for t in turns
            ]
            draw.polygon(self._at(rim), fill=SHADOW)
        else:
            (x0, y0), (x1, y1) = self._at([(left, top), (right, bottom)])
            draw.ellipse((x0, y0, x1, y1), fill=SHADOW)
        self.image.alpha_composite(overlay)

    def soft(
        self,
        blobs: list[tuple[float, float, float, float]],
        fill: RGB,
        alpha: float,
        blur: float,
    ) -> None:
        """Patches of `fill` over the ellipses `blobs` (left, top, right, bottom), `alpha` opaque
        and softened `blur` units at their rims, so the ground under the sprite shows through them
        and they melt into it."""
        mask = Image.new("L", self.image.size, 0)
        draw = ImageDraw.Draw(mask)
        for left, top, right, bottom in blobs:
            draw.ellipse(self._box(left, top, right, bottom), fill=round(255 * alpha))
        overlay = Image.new("RGBA", self.image.size, fill)
        overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(blur * self._k)))
        self.image.alpha_composite(overlay)

    def box(
        self, x: float, y: float, half_width: float, height: float, wall: RGB, roof: RGB | None
    ) -> Top:
        """A block standing on a 2:1 diamond centred at (x, y): walls lit on the left, shaded on
        the right, and a flat top in the roof colour if one is given. Returns the top corners:
        left, front, right and back."""
        s = half_width
        return self.prism(
            turned_about(x, y, -s, 0),
            turned_about(x, y, 0, s / 2),
            turned_about(x, y, s, 0),
            turned_about(x, y, 0, -s / 2),
            height,
            wall,
            roof,
        )

    def hall(
        self,
        x: float,
        y: float,
        length: float,
        depth: float,
        height: float,
        wall: RGB,
        roof: RGB | None,
    ) -> Top:
        """Like `box`, but on an oblong footprint centred at (x, y): its lit wall spans `length`
        pixels across and its shaded wall `depth`."""
        front = ((length - depth) / 2, (length + depth) / 4)
        left = (front[0] - length, front[1] - length / 2)
        right = (front[0] + depth, front[1] - depth / 2)
        back = (left[0] + depth, left[1] - depth / 2)
        corners = [turned_about(x, y, *corner) for corner in (left, front, right, back)]
        return self.prism(*corners, height, wall, roof)

    def prism(
        self,
        left: Point,
        front: Point,
        right: Point,
        back: Point,
        h: float,
        wall: RGB,
        roof: RGB | None,
    ) -> Top:
        def up(p: Point) -> Point:
            return p[0], p[1] - h

        self.polygon([up(left), up(front), front, left], wall, shade(wall, 0.55))
        dark = shade(wall, 0.78)
        self.polygon([up(front), up(right), right, front], dark, shade(wall, 0.5))
        if roof is not None:
            self.polygon([up(left), up(front), up(right), up(back)], roof, shade(roof, 0.6))
        return up(left), up(front), up(right), up(back)

    def gable(
        self, top: tuple[Point, Point, Point, Point], rise: float, roof: RGB, wall: RGB
    ) -> None:
        """A pitched roof on a box's top, its ridge running from back-left to front-right."""
        left, front, right, back = top
        ridge_back = ((left[0] + back[0]) / 2, (left[1] + back[1]) / 2 - rise)
        ridge_front = ((front[0] + right[0]) / 2, (front[1] + right[1]) / 2 - rise)
        self.polygon([back, right, ridge_front, ridge_back], shade(roof, 0.7), shade(roof, 0.45))
        self.polygon([left, front, ridge_front, ridge_back], roof, shade(roof, 0.55))
        self.polygon([front, ridge_front, right], shade(wall, 0.78), shade(wall, 0.5))
        self.line([ridge_back, ridge_front], shade(roof, 1.25))

    def sprite(self) -> Sprite:
        return Sprite(self.image, self.anchor)


DIGITS = {
    1: ("010", "110", "010", "010", "111"),
    2: ("111", "001", "111", "100", "111"),
    3: ("111", "001", "111", "001", "111"),
}
