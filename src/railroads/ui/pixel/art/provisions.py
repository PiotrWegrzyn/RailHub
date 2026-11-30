"""Dairies, small, big and mega: whitewashed with a blue roof and blue trim, milk churns out front
and cows in a fenced yard beside it."""

import math

from railroads.ui.pixel.art.grounds import lay
from railroads.ui.pixel.art.industry import (
    _door,
    _ring,
    _roof_rows,
    _window,
)
from railroads.ui.pixel.art.painter import (
    RGB,
    WHITEWASH,
    WINDOW,
    Painter,
    Point,
    Sprite,
    Top,
    shade,
)
from railroads.ui.pixel.art.parts import (
    BEAST,
    METRE,
    _cow,
    _fence,
    _on_wall,
    _paddock,
    _patch,
)

MILK: RGB = (246, 246, 240)
DAIRY_BLUE: RGB = (58, 104, 178)
CHURN: RGB = (204, 208, 216)
HIDE: RGB = (242, 240, 234)
PATCH: RGB = (40, 36, 36)


def _apron(p: Painter, outline: list[Point], surface: str) -> None:
    """`surface` laid where the trade works round a shop or dairy, over `outline` rounded off,
    its edge frayed into the grass; its corners behind the walls are hidden by them."""
    for _ in range(3):
        outline = [
            q
            for a, b in zip(outline, outline[1:] + outline[:1], strict=True)
            for q in (
                (0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]),
                (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]),
            )
        ]
    lay(p, outline, surface, fray=0.6, seed=7)


_ROUND = [2 * math.pi * k / 28 for k in range(28)]


def _silo(p: Painter, x: float, y: float, tall: float, wall: RGB, band: RGB) -> None:
    """A round silo or tank standing on (x, y) under a domed cap, banded in `band`."""
    p.rect(x - 2.5, y - tall, x + 2.5, y, wall)
    p.line([(x - 1.5, y - 0.5), (x - 1.5, y - tall + 0.5)], shade(wall, 1.1))
    p.line([(x + 1.5, y - 0.5), (x + 1.5, y - tall + 0.5)], shade(wall, 0.82))
    p.ellipse(x - 2.5, y - tall - 1.5, x + 2.5, y - tall + 1.2, shade(wall, 0.92))
    for k in (0.3, 0.7):
        _ring(p, x, y - tall * k, 2.5, band)


def _churns(p: Painter, x: float, y: float, count: int) -> None:
    """A row of milk churns standing on the ground from (x, y)."""
    for k in range(count):
        cx, cy = x + 2.2 * k, y + 0.6 * (k % 2)
        p.rect(cx - 1, cy - 3.2, cx + 1, cy, CHURN)
        p.rect(cx - 0.6, cy - 4.2, cx + 0.6, cy - 3.2, shade(CHURN, 0.9))
        p.line([(cx - 1, cy - 1.6), (cx + 1, cy - 1.6)], shade(CHURN, 0.7))
        p.point(cx - 0.4, cy - 2.6, shade(CHURN, 1.2))


def _cow_yard(p: Painter, x: float, y: float, half: float, cows: tuple[Point, ...]) -> None:
    """A fenced yard of trodden earth centred at (x, y), muddy round its middle, with
    black-and-white cows in it, one at each of `cows`, drawn twice their size (BEAST)."""
    left, back, right, near = _paddock(x, y, half - 0.6)
    lay(p, [left, back, right, near], "earth", fray=0.5, seed=3)
    lay(
        p,
        [(x + half * 0.5 * math.cos(a), y + half * 0.24 * math.sin(a)) for a in _ROUND],
        "mud",
        seed=4,
    )
    left, back, right, near = _paddock(x, y, half)
    _fence(p, left, back, METRE)
    _fence(p, back, right, METRE)
    for k, (cx, cy) in enumerate(sorted(cows, key=lambda cow: cow[1])):
        _cow(p, cx, cy, HIDE, PATCH, BEAST, 1 if k % 2 else -1)
    _fence(p, left, near, METRE)
    _fence(p, near, right, METRE)


def _dairy_trim(p: Painter, top: Top, height: float) -> None:
    """Blue trim round a whitewashed dairy: a band under its eaves and a blue plinth."""
    left, front, right, _ = top
    _patch(p, left, front, (0, 1), (0, 0.9), DAIRY_BLUE)
    _patch(p, front, right, (0, 1), (0, 0.9), shade(DAIRY_BLUE, 0.78))
    _patch(p, left, front, (0, 1), (height - 1, height), shade(DAIRY_BLUE, 0.9))
    _patch(p, front, right, (0, 1), (height - 1, height), shade(DAIRY_BLUE, 0.7))


def _milk_sign(p: Painter, a: Point, b: Point, t: float, drop: float, half: float = 0.1) -> None:
    """A blue board with a white drop of milk on it, on the wall under the edge from `a` to `b`,
    `half` of the way along it either side of `t`."""
    _patch(p, a, b, (t - half, t + half), (drop, drop + 2.6), DAIRY_BLUE)
    x, y = _on_wall(a, b, t, drop + 1.4)
    p.blob(x - 0.8, y - 0.6, x + 0.8, y + 0.9, MILK)
    p.point(x, y - 1, MILK)


def dairy() -> Sprite:
    """A whitewashed dairy under a blue roof with blue trim and door, a blue sign with a drop of
    milk, a row of milk churns by its door and two cows in a fenced yard beside it."""
    p = Painter(32, 28, (17, 19))
    _cow_yard(p, -9, 1, 6.5, ((-9, 0), (-6, 2.5)))
    _apron(
        p,
        [
            (-2.4, -1.0),
            (-3.0, 1.4),
            (-0.8, 3.6),
            (3.4, 5.6),
            (7.6, 6.6),
            (11.6, 5.6),
            (12.8, 3.2),
            (10.8, -0.6),
            (4.0, -2.0),
        ],
        "earth",
    )
    p.shadow(9, 2.5, 2)
    top = p.box(4, -1, 6, 6, WHITEWASH, None)
    left, front, right, _ = top
    _dairy_trim(p, top, 6)
    _milk_sign(p, left, front, 0.32, 1.8, 0.08)
    _door(p, left, front, (0.64, 0.86), 2, 6, DAIRY_BLUE)
    _window(p, front, right, (0.3, 0.65), 1.8, shade(WINDOW, 0.85))
    p.gable(top, 4, DAIRY_BLUE, WHITEWASH)
    _roof_rows(p, top, 4, DAIRY_BLUE)
    _churns(p, 6, 5, 3)
    return p.sprite()


def big_dairy() -> Sprite:
    """A long whitewashed dairy hall under a blue roof with blue trim and doors, a white milk tank
    banded in blue behind it, churns lined up out front and three cows in a fenced yard."""
    p = Painter(40, 40, (21, 26))
    _silo(p, 10, -6, 13, MILK, DAIRY_BLUE)
    _cow_yard(p, -11, 2, 8, ((-13, 1), (-9, -1), (-9, 4)))
    _apron(
        p,
        [
            (-6.8, -1.6),
            (-7.4, 1.0),
            (-4.4, 4.2),
            (0.8, 7.6),
            (4.6, 10.4),
            (10.2, 10.8),
            (14.6, 8.0),
            (17.0, 4.4),
            (15.4, 1.4),
            (4.0, -2.0),
        ],
        "gravel",
    )
    p.shadow(12, 3.5)
    top = p.hall(4, 0, 14, 7, 8, WHITEWASH, None)
    left, front, right, _ = top
    _dairy_trim(p, top, 8)
    for t in (0.12, 0.3):
        _window(p, left, front, (t - 0.05, t + 0.05), 2.4, shade(WINDOW, 1.1))
    _milk_sign(p, left, front, 0.52, 2)
    _door(p, left, front, (0.72, 0.9), 3, 8, DAIRY_BLUE)
    _door(p, front, right, (0.3, 0.7), 3, 8, DAIRY_BLUE)
    p.gable(top, 5, DAIRY_BLUE, WHITEWASH)
    _roof_rows(p, top, 5, DAIRY_BLUE)
    _churns(p, 4, 9, 4)
    return p.sprite()


def mega_dairy() -> Sprite:
    """A great creamery: a long whitewashed hall under a blue roof with rows of windows, a big blue
    sign with a drop of milk, three tall white milk tanks banded in blue, churns stacked on the
    loading ramp and cows in a fenced yard."""
    p = Painter(48, 50, (24, 34))
    for x, y in ((6, -11), (11, -9), (16, -6)):
        _silo(p, x, y, 20, MILK, DAIRY_BLUE)
    _cow_yard(p, -14, 4, 8, ((-16, 3), (-12, 1), (-12, 6)))
    _apron(
        p,
        [
            (-12.8, -2.6),
            (-5.0, 1.0),
            (-4.6, 5.8),
            (-1.6, 9.8),
            (3.8, 12.8),
            (9.6, 12.6),
            (14.6, 9.6),
            (19.0, 5.6),
            (17.6, 2.4),
            (4.0, -2.0),
        ],
        "gravel",
    )
    p.shadow(17, 4.5)
    top = p.hall(2, 0, 20, 9, 10, WHITEWASH, None)
    left, front, right, _ = top
    _dairy_trim(p, top, 10)
    for t in (0.08, 0.2, 0.62, 0.74, 0.88):
        _window(p, left, front, (t - 0.04, t + 0.04), 2, shade(WINDOW, 1.1))
        _window(p, left, front, (t - 0.04, t + 0.04), 5.6, shade(WINDOW, 1.1))
    _milk_sign(p, left, front, 0.41, 2.2)
    _patch(p, left, front, (0.32, 0.5), (5.4, 10), DAIRY_BLUE)
    _door(p, front, right, (0.25, 0.75), 4, 10, DAIRY_BLUE)
    p.gable(top, 5, DAIRY_BLUE, WHITEWASH)
    _roof_rows(p, top, 5, DAIRY_BLUE, (0.25, 0.5, 0.75))
    _churns(p, 0, 11, 5)
    return p.sprite()
