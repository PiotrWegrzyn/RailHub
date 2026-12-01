"""The clock maker, the mirror maker and the builder's yard, built like models on a layout and
measured in metres by the house (parts.METRE).

The clock maker is a watchmaker's workshop with a slender clock tower at its end: a two-storey
house of honey stone with a top shop of walnut boards over it, lit by one long row of windows for
the fine work, its shop window glinting with brass and a round clock hung out on an iron bracket
as its sign; the tower's dials are set into its walls in gilt bezels, over them an open belfry and
a green copper spire. A longcase clock stands strapped on a handcart at its door. The shared clock
pieces here (dials, ashlar, arched windows, spires) also build the big and mega clock makers
(railroads.ui.pixel.art.showpieces).

The mirror maker is a little palace of glass: a cream hall with gilt pilasters, tall windows
glazed with mirror glass shining with the sky and a glazed dome on its ridge; panes of mirror lean
in racks before it, a gilt-framed mirror flashes the sun, and two men carry a big pane across it.
Its pieces (mirror glass, racks, crates, carriers) also dress the big and mega mirror makers.

The builder's yard is a contractor's yard on trodden earth: a two-storey brick office with the
builder's name on a board across its front, a lean-to of cement sacks and lime casks, a steam
shovel digging a foundation, a drum concrete mixer by heaps of sand and gravel, cubes of red
bricks on pallets, stacks of planks and scaffold poles on trestles, with labourers at the mixer,
the barrow and the hod."""

import math
import random
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise

from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _clip,
    _cylinder,
    _dot,
    _face,
    _normal,
    _straight,
    _tone,
    _towards,
    _turned3,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _caps,
    _casement,
    _gutter,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _steps,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type Ground = tuple[float, float, float, float]
type Vec = tuple[float, float, float]
# Points on a wall: `s` along it and `z` up it, in metres.
type Plane = list[tuple[float, float]]

CY_SKIN: RGB = (226, 184, 152)
CY_SPARK: RGB = (255, 255, 255)


def _cy_frame(u: float, v: float) -> Frame:
    """The frame whose ground point (u, v) falls on the sprite's anchor."""
    return Frame(-(u + v) * M, -(u - v) * M / 2)


def _cy_oval(u: float, v: float, ru: float, rv: float) -> list[tuple[float, float]]:
    """An oval on the ground round (u, v), `ru` along u and `rv` along v."""
    return [
        (u + ru * math.cos(k * math.pi / 12), v + rv * math.sin(k * math.pi / 12))
        for k in range(24)
    ]


def _cy_shadow(p: Painter, f: Frame, ground: Ground, reach: float, k: float = 0.3) -> None:
    """The shadow a block on `ground` (u0, u1, v0, v1) casts `reach` metres over the ground
    beyond its shaded wall, the light coming from the top left."""
    u0, u1, v0, v1 = ground
    corners = [
        (u0, v0),
        (u1, v0),
        (u1 + reach, v0 + reach * 0.5),
        (u1 + reach, v1 + reach * 0.5),
        (u0 + reach, v1 + reach * 0.5),
        (u0, v1),
    ]
    p.glaze([f.at(u, v) for u, v in corners], (20, 18, 30), k)


def _cy_gable(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rise: float,
    roof: RGB,
    wall: RGB,
    rng: random.Random,
    *,
    cover: str = "slate",
    eave: float = 0.4,
    verge: float = 0.3,
    dress: Callable[[Wall], None] | None = None,
    barge: RGB | None = None,
) -> tuple[Slope, Slope]:
    """A roof over `ground` (u0, u1, v0, v1) whose ridge runs along u, `rise` over its eaves
    `high` up, closing a gable over the shaded end wall, which `dress` faces; returns its front
    and back planes."""
    u0, u1, v0, v1 = ground
    half = (v1 - v0) / 2
    k = rise / half
    ze = high - eave * k
    run = (u1 - u0) + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    front = Slope((u0 - verge, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((u1 + verge, v1 + eave, ze), (-1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, back, shade(roof, 0.62), cover, rng)
    side = Face(f, u1, v0, False)
    p.polygon(
        [side.at(0, high - 0.05), side.at(v1 - v0, high - 0.05), side.at(half, high + rise)],
        side.tone(wall),
    )
    if dress is not None:
        dress(Wall(side, v1 - v0, high, high + rise))
    a = side.at
    p.glaze(
        [
            a(-0.1, high),
            a(half, high + rise),
            a(v1 - v0 + 0.1, high),
            a(v1 - v0 - 0.5, high),
            a(half, high + rise - 0.5),
            a(0.5, high),
        ],
        (20, 18, 30),
        0.22,
    )
    _roof_plane(p, f, front, roof, cover, rng)
    _caps(p, f, front, roof)
    for b0, b1 in (
        ((-eave, ze), (half, high + rise + 0.1)),
        ((half, high + rise + 0.1), (v1 - v0 + eave, ze)),
    ):
        _bar(
            p,
            side.at(b0[0], b0[1], verge),
            side.at(b1[0], b1[1], verge),
            0.16 * M,
            barge or shade(roof, 0.66),
        )
    _gutter(p, f, front, shade(roof, 0.8), 1)
    return front, back


def _cy_cut_box(
    p: Painter, f: Frame, ground: Ground, top: float, colour: RGB, roof: Roof, cap: RGB | None
) -> tuple[Face, Face]:
    """A box standing up through a roof on `ground` (u0, u1, v0, v1) to `top`, its foot cut by
    the roof's planes; returns its lit and shaded faces."""
    u0, u1, v0, v1 = ground
    lit = [f.at(u0, v0, top), f.at(u1, v0, top)]
    lit += [f.at(u, v0, roof.height(u, v0)) for u in (u1, (u0 + u1) / 2, u0)]
    p.polygon(lit, colour, shade(colour, 0.6))
    steps = 8
    side = [f.at(u1, v0, top), f.at(u1, v1, top)]
    for k in range(steps + 1):
        v = v1 - (v1 - v0) * k / steps
        side.append(f.at(u1, v, roof.height(u1, v)))
    p.polygon(side, shade(colour, 0.78), shade(colour, 0.5))
    if cap is not None:
        p.polygon([f.at(u, v, top) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], cap)
    return Face(f, u0, v0, True), Face(f, u1, v0, False)


def _cy_glazing(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    glass: RGB,
    frame: RGB,
    cols: int,
    rows: int,
    bar: float = 0.06,
) -> None:
    """A glazed light on a wall from `s0` to `s1` along it and `z0` to `z1` up: its frame, the
    glass with the sky shining in its upper corner, and glazing bars, `cols` panes across and
    `rows` up."""
    _pane(p, face, s0, s1, z0, z1, frame)
    i0, i1, j0, j1 = s0 + bar, s1 - bar, z0 + bar, z1 - bar
    _pane(p, face, i0, i1, j0, j1, glass)
    a = face.at
    w, h = i1 - i0, j1 - j0
    p.polygon([a(i0, j1), a(i0 + w * 0.6, j1), a(i0, j1 - h * 0.55)], face.tone(shade(glass, 1.4)))
    p.polygon(
        [a(i0 + w * 0.7, j1), a(i0 + w * 0.84, j1), a(i0 + w * 0.2, j0), a(i0 + w * 0.06, j0)],
        face.tone(shade(glass, 1.16)),
    )
    for c in range(1, cols):
        s = s0 + (s1 - s0) * c / cols
        _rod(p, face, (s, z0), (s, z1), bar * 0.8, frame)
    for r in range(1, rows):
        z = z0 + (z1 - z0) * r / rows
        _rod(p, face, (s0, z), (s1, z), bar * 0.7, frame)


def _cy_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    *,
    legs: RGB = (66, 60, 58),
    sleeves: RGB | None = None,
    hat: str = "cap",
    hat_colour: RGB = (84, 74, 62),
    apron: RGB | None = None,
    skirt: RGB | None = None,
    hands: tuple[tuple[float, float], tuple[float, float]] = ((-0.28, 0.86), (0.28, 0.86)),
    z: float = 0.0,
    facing: int = 1,
) -> None:
    """Someone 1.75 m tall standing at (u, v, z): legs or a long skirt, a coat, waistcoat or
    bodice lit on the left, an apron if given, arms reaching to `hands` (across and up from their
    feet, in metres), a head and a flat cap, a bowler, a bonnet or bare hair, the peak of the cap
    turned the way they face."""
    x, y = f.at(u, v, z)

    def pt(a: float, b: float) -> Point:
        return x + a * M, y - b * M

    p.blob(x - 0.3 * M, y - 0.08 * M, x + 0.42 * M, y + 0.1 * M, (40, 40, 40), 90)
    if skirt is None:
        for side, tone in ((-1, 1.0), (1, 0.72)):
            _bar(p, pt(side * 0.09, 0.04), pt(side * 0.09, 0.84), 0.15 * M, shade(legs, tone))
            bx, by = pt(side * 0.09 + facing * 0.04, 0.02)
            p.blob(bx - 0.1 * M, by - 0.06 * M, bx + 0.1 * M, by + 0.04 * M, (40, 34, 30))
    else:
        hem = [pt(-0.36, 0.02), pt(0.36, 0.02), pt(0.2, 0.86), pt(-0.2, 0.86)]
        p.polygon(hem, skirt)
        p.polygon(
            [pt(0.06, 0.02), pt(0.36, 0.02), pt(0.2, 0.86), pt(0.04, 0.86)], shade(skirt, 0.74)
        )
        _bar(p, pt(-0.36, 0.06), pt(0.36, 0.06), 0.06 * M, shade(skirt, 0.6))
    body = [pt(-0.22, 0.8), pt(0.22, 0.8), pt(0.25, 1.44), pt(-0.25, 1.44)]
    p.polygon(body, coat)
    p.polygon([pt(0.05, 0.8), pt(0.22, 0.8), pt(0.25, 1.44), pt(0.06, 1.44)], shade(coat, 0.76))
    if apron is not None:
        p.polygon([pt(-0.18, 0.42), pt(0.18, 0.42), pt(0.16, 1.28), pt(-0.16, 1.28)], apron)
        p.polygon(
            [pt(0.04, 0.42), pt(0.18, 0.42), pt(0.16, 1.28), pt(0.05, 1.28)], shade(apron, 0.82)
        )
    sleeve = sleeves or coat
    for (hx, hz), side in zip(hands, (-1, 1), strict=True):
        shoulder = pt(side * 0.22, 1.38)
        hand = pt(hx, hz)
        _bar(p, shoulder, hand, 0.12 * M, shade(sleeve, 1.0 if side < 0 else 0.8))
        p.blob(
            hand[0] - 0.06 * M, hand[1] - 0.06 * M, hand[0] + 0.06 * M, hand[1] + 0.06 * M, CY_SKIN
        )
    _bar(p, pt(0, 1.42), pt(0, 1.5), 0.1 * M, shade(CY_SKIN, 0.85))
    p.blob(*pt(-0.12, 1.75), *pt(0.12, 1.47), CY_SKIN)
    p.blob(*pt(0.0, 1.7), *pt(0.12, 1.5), shade(CY_SKIN, 0.85))
    if hat == "cap":
        p.blob(*pt(-0.14, 1.8), *pt(0.14, 1.64), hat_colour)
        p.blob(
            *pt(facing * 0.06 - 0.1, 1.7), *pt(facing * 0.06 + 0.12, 1.64), shade(hat_colour, 0.7)
        )
    elif hat == "bowler":
        p.blob(*pt(-0.2, 1.72), *pt(0.2, 1.64), hat_colour)
        p.blob(*pt(-0.12, 1.9), *pt(0.12, 1.66), hat_colour)
        p.blob(*pt(-0.08, 1.87), *pt(0.0, 1.78), shade(hat_colour, 1.6))
    elif hat == "bonnet":
        p.blob(*pt(-0.17, 1.84), *pt(0.15, 1.56), hat_colour)
        p.blob(*pt(-0.05 + facing * 0.04, 1.72), *pt(0.07 + facing * 0.04, 1.52), CY_SKIN)
        _bar(p, pt(-0.1, 1.55), pt(0.12, 1.5), 0.05 * M, (180, 60, 70))
    else:
        p.blob(*pt(-0.13, 1.78), *pt(0.13, 1.62), hat_colour)


def _cy_wheel(
    p: Painter, f: Frame, u: float, v: float, r: float, colour: RGB, spokes: int = 8
) -> None:
    """A spoked cart wheel `r` metres round standing on the ground at (u, v), turned along u."""
    face = Face(f, u, v, True)
    rim = [
        face.at(r * math.cos(t), r + r * math.sin(t))
        for t in [2 * math.pi * k / 20 for k in range(20)]
    ]
    p.polygon(rim, shade(colour, 0.7))
    inner = [
        face.at(0.8 * r * math.cos(t), r + 0.8 * r * math.sin(t))
        for t in [2 * math.pi * k / 20 for k in range(20)]
    ]
    p.polygon(inner, (60, 56, 50))
    for k in range(spokes):
        t = math.pi * k / spokes * 2
        _rod(p, face, (0, r), (0.8 * r * math.cos(t), r + 0.8 * r * math.sin(t)), 0.05, colour)
    hub = face.at(0, r)
    p.blob(
        hub[0] - 0.08 * M,
        hub[1] - 0.08 * M,
        hub[0] + 0.08 * M,
        hub[1] + 0.08 * M,
        shade(colour, 0.8),
    )


# The clock maker.

CLOCK_STONE: RGB = (220, 190, 136)
CLOCK_DRESSED: RGB = (232, 210, 166)
CLOCK_PLINTH: RGB = (168, 140, 100)
CLOCK_WALNUT: RGB = (108, 72, 46)
CLOCK_DARK_WALNUT: RGB = (78, 50, 34)
CLOCK_BRASS: RGB = (218, 176, 82)
CLOCK_GILT: RGB = (224, 178, 72)
CLOCK_GILT_LIGHT: RGB = (252, 228, 146)
CLOCK_GILT_DARK: RGB = (148, 104, 38)
CLOCK_BRONZE: RGB = (176, 130, 62)
CLOCK_DIAL: RGB = (248, 246, 236)
CLOCK_HANDS: RGB = (30, 28, 30)
CLOCK_SHINE: RGB = (255, 255, 255)
CLOCK_IRON: RGB = (52, 50, 54)
CLOCK_DARK: RGB = (44, 38, 40)
CLOCK_SLATE: RGB = (80, 86, 100)
CLOCK_COPPER: RGB = (98, 150, 132)
CLOCK_GLASS: RGB = (92, 120, 146)
CLOCK_SASH: RGB = (236, 228, 204)
CLOCK_GREEN: RGB = (40, 90, 60)
CLOCK_FLOWERS: tuple[RGB, ...] = ((218, 44, 52), (240, 176, 48), (232, 128, 184), (246, 244, 236))

# The workshop's ground (u0, u1, v0, v1), its walls' height, the roof's rise and where the upper
# floor begins, and the ground of the clock tower at its end.
CLOCK_SHOP: Ground = (2.4, 12.4, 3.8, 9.8)
CLOCK_HIGH, CLOCK_RISE, CLOCK_FLOOR = 6.6, 2.9, 3.15
CLOCK_TOWER: Ground = (12.0, 14.9, 2.9, 5.8)


def _clock_ring(s: float, z: float, r: float, n: int = 32) -> Plane:
    """A circle `r` round (s, z) on a wall, `n` points on it."""
    return [
        (s + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n))
        for k in range(n)
    ]


def _clock_arc(s: float, z: float, r0: float, r1: float, a0: float, a1: float) -> Plane:
    """The band between circles `r0` and `r1` round (s, z), from `a0` to `a1` degrees."""
    steps = max(2, round(abs(a1 - a0) / 10))
    ts = [math.radians(a0 + (a1 - a0) * k / steps) for k in range(steps + 1)]
    outer = [(s + r1 * math.cos(t), z + r1 * math.sin(t)) for t in ts]
    inner = [(s + r0 * math.cos(t), z + r0 * math.sin(t)) for t in reversed(ts)]
    return outer + inner


@dataclass(frozen=True)
class Facet:
    """An upright wall of a turned or many-sided body in metres: `s` along it from (u, v) the way
    (du, dv), `z` up and `o` out of it, toned `k` times by the light."""

    frame: Frame
    u: float
    v: float
    du: float
    dv: float
    k: float
    lit: bool = True

    def at(self, s: float, z: float, o: float = 0) -> Point:
        return self.frame.at(
            self.u + s * self.du + o * self.dv, self.v + s * self.dv - o * self.du, z
        )

    def tone(self, colour: RGB, k: float = 1) -> RGB:
        return shade(colour, self.k * k)


# A wall to draw on: one along the lit or the shaded side, or turned any way.
type Side = Face | Facet


def _clock_on(face: Side, points: Plane, o: float = 0.0) -> list[Point]:
    """Points (s, z) on a wall `o` out of it, on the screen."""
    return [face.at(s, z, o) for s, z in points]


def _clock_arch(s0: float, s1: float, z0: float, z1: float, pointed: bool) -> Plane:
    """The outline of an opening from `s0` to `s1` along a wall and from `z0` up to its crown at
    `z1`: a pointed arch drawn from two centres, or a round one."""
    w = s1 - s0
    if pointed:
        spring = z1 - w * math.sqrt(3) / 2
        left = [
            (s1 + w * math.cos(math.radians(a)), spring + w * math.sin(math.radians(a)))
            for a in (180, 170, 160, 150, 140, 130, 120)
        ]
        right = [
            (s0 + w * math.cos(math.radians(a)), spring + w * math.sin(math.radians(a)))
            for a in (60, 50, 40, 30, 20, 10, 0)
        ]
        return [(s0, z0), *left, *right[1:], (s1, z0)]
    spring = z1 - w / 2
    top = [
        (
            (s0 + s1) / 2 + w / 2 * math.cos(math.radians(a)),
            spring + w / 2 * math.sin(math.radians(a)),
        )
        for a in range(180, -1, -15)
    ]
    return [(s0, z0), *top, (s1, z0)]


def _clock_dial(
    p: Painter,
    face: Side,
    s: float,
    z: float,
    r: float,
    o: float = 0.03,
    *,
    time: tuple[int, int] = (10, 10),
    frame: RGB | None = None,
) -> None:
    """A clock dial `r` metres round set into a wall at (s, z), in the wall's own light: a soft
    shadow round it, a gilt bezel bright along its upper left and dark along its lower right, a
    cream dial, a black chapter ring, twelve hour marks heavier at the quarters, black hands
    showing `time` with a gilt boss, and the sky shining on its glass. With `frame` it sits in a
    square gilt frame whose corners are filled in `frame`, each with a gilt boss."""
    bezel = r * 0.13 + 0.04
    if frame is not None:
        half = r + bezel + r * 0.16
        square = [
            (s - half, z - half),
            (s + half, z - half),
            (s + half, z + half),
            (s - half, z + half),
        ]
        p.glaze(_clock_on(face, [(a + 0.12, b - 0.14) for a, b in square], o), (20, 18, 30), 0.35)
        p.polygon(_clock_on(face, square, o), face.tone(CLOCK_GILT), face.tone(CLOCK_GILT_DARK))
        inner = half - r * 0.07
        corners = [(s - inner, z - inner), (s + inner, z - inner), (s + inner, z + inner)]
        corners.append((s - inner, z + inner))
        p.polygon(_clock_on(face, corners, o + 0.01), face.tone(frame))
        for ds, dz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            cs, cz = s + ds * (inner - r * 0.18), z + dz * (inner - r * 0.18)
            p.polygon(
                _clock_on(face, _clock_ring(cs, cz, r * 0.09, 10), o + 0.02), face.tone(CLOCK_GILT)
            )
        p.polygon(
            _clock_on(
                face,
                [
                    (s - half, z + half),
                    (s + half, z + half),
                    (s + inner, z + inner),
                    (s - inner, z + inner),
                ],
                o + 0.01,
            ),
            face.tone(CLOCK_GILT_LIGHT),
        )
        p.polygon(
            _clock_on(
                face,
                [
                    (s - half, z - half),
                    (s - half, z + half),
                    (s - inner, z + inner),
                    (s - inner, z - inner),
                ],
                o + 0.01,
            ),
            face.tone(shade(CLOCK_GILT, 1.12)),
        )
    else:
        p.glaze(
            _clock_on(face, _clock_ring(s + 0.1, z - 0.12, r + bezel + 0.05), o), (20, 18, 30), 0.35
        )
    p.polygon(_clock_on(face, _clock_ring(s, z, r + bezel), o), face.tone(CLOCK_GILT))
    p.polygon(
        _clock_on(face, _clock_arc(s, z, r, r + bezel, 70, 210), o + 0.005),
        face.tone(CLOCK_GILT_LIGHT),
    )
    p.polygon(
        _clock_on(face, _clock_arc(s, z, r, r + bezel, 250, 390), o + 0.005),
        face.tone(CLOCK_GILT_DARK),
    )
    p.polygon(_clock_on(face, _clock_ring(s, z, r), o + 0.01), face.tone(CLOCK_DIAL))
    fine = r >= 0.9
    if fine:
        ring = max(0.025, r * 0.035)
        p.polygon(
            _clock_on(face, _clock_arc(s, z, r * 0.9 - ring, r * 0.9, 0, 360), o + 0.015),
            face.tone((70, 64, 62)),
        )
    for k in range(12) if fine else range(0, 12, 3):
        t = math.radians(90 - 30 * k)
        heavy = k % 3 == 0
        inner = r * (0.62 if heavy else 0.7) if fine else r * 0.72
        _rod(
            p,
            face,
            (s + inner * math.cos(t), z + inner * math.sin(t)),
            (s + r * 0.88 * math.cos(t), z + r * 0.88 * math.sin(t)),
            max(0.03, r * (0.1 if heavy else 0.055)) if fine else 0.03,
            CLOCK_HANDS,
            o + 0.02,
        )
    hours, minutes = time
    for angle, reach, wide in (
        (90 - 30 * (hours + minutes / 60), 0.52, 0.1),
        (90 - 6 * minutes, 0.8, 0.065),
    ):
        t = math.radians(angle)
        _rod(
            p,
            face,
            (s - r * 0.12 * math.cos(t), z - r * 0.12 * math.sin(t)),
            (s + r * reach * math.cos(t), z + r * reach * math.sin(t)),
            max(0.035, r * wide) if fine else 0.035,
            CLOCK_HANDS,
            o + 0.03,
        )
    p.polygon(
        _clock_on(face, _clock_ring(s, z, max(0.04, r * 0.08), 10), o + 0.04), face.tone(CLOCK_GILT)
    )
    p.glaze(
        _clock_on(face, _clock_arc(s, z, r * 0.6, r * 0.86, 105, 165), o + 0.04),
        CLOCK_SHINE,
        0.55,
    )
    p.glaze(
        _clock_on(face, _clock_arc(s, z, r * 0.5, r * 0.95, 95, 185), o + 0.04),
        CLOCK_SHINE,
        0.18,
    )


def _clock_ashlar(
    p: Painter,
    face: Side,
    width: float,
    z0: float,
    z1: float,
    rng: random.Random,
    stone: RGB = CLOCK_STONE,
    *,
    course: float = 0.36,
    quoins: RGB | None = CLOCK_DRESSED,
) -> None:
    """Courses of ashlar `course` high on a wall from `z0` to `z1`: each stone a touch lighter or
    darker than the next, the joints scored in, and quoins of paler dressed stone up both ends."""
    z, row = z0, 0
    joint = shade(stone, 0.84)
    while z + course * 0.9 <= z1:
        top = min(z + course, z1)
        s = -(course * 1.2 if row % 2 else 0.0)
        while s < width:
            piece = rng.uniform(1.9, 3.0) * course
            a, b = max(s, 0) + 0.03, min(s + piece, width) - 0.03
            if b - a > 0.1 and rng.random() < 0.6:
                _pane(p, face, a, b, z + 0.03, top - 0.03, stone, k=rng.choice((0.93, 0.97, 1.04)))
            if 0 < s + piece < width:
                _rod(p, face, (s + piece, z + 0.03), (s + piece, top - 0.03), 0.03, joint)
            s += piece
        _rod(p, face, (0, top), (width, top), 0.03, joint)
        z, row = top, row + 1
    if quoins is None:
        return
    z, k = z0, 0
    while z + course * 0.9 <= z1:
        top = min(z + course, z1)
        wide = course * (1.4 if k % 2 == 0 else 0.85)
        _pane(p, face, 0, wide, z + 0.03, top - 0.03, quoins)
        _pane(p, face, width - wide, width, z + 0.03, top - 0.03, quoins)
        z, k = top, k + 1


def _clock_window(
    p: Painter,
    face: Side,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    *,
    pointed: bool = False,
    surround: RGB = CLOCK_DRESSED,
    glass: RGB = CLOCK_GLASS,
    frame: RGB = CLOCK_SASH,
    o: float = 0.0,
    lights: int = 1,
) -> None:
    """An arched window from `s0` to `s1` along a wall and `z0` up to its crown at `z1`, in a
    dressed stone surround with a keystone: its reveal in shadow, the glass catching the sky in
    its upper left, and `lights` lights side by side under the arch."""
    pad = 0.14
    outer = _clock_arch(s0 - pad, s1 + pad, z0 - 0.08, z1 + pad, pointed)
    p.polygon(_clock_on(face, outer, o), face.tone(surround))
    opening = _clock_arch(s0, s1, z0, z1, pointed)
    p.polygon(_clock_on(face, opening, o), face.tone(shade(surround, 0.42)))
    inset = 0.07
    glazed = _clock_arch(s0 + inset, s1 - inset * 0.3, z0 + 0.04, z1 - inset, pointed)
    p.polygon(_clock_on(face, glazed, o), face.tone(glass))
    w, h = s1 - s0, z1 - z0
    p.polygon(
        _clock_on(
            face,
            [
                (s0 + inset, z1 - h * 0.2),
                (s0 + w * 0.55, z1 - h * 0.12),
                (s0 + inset, z1 - h * 0.62),
            ],
            o,
        ),
        face.tone(shade(glass, 1.5)),
    )
    for k in range(1, lights):
        sk = s0 + w * k / lights
        _rod(p, face, (sk, z0), (sk, z1 - h * 0.22), max(0.05, w * 0.06), frame, o)
    _rod(p, face, (s0, z0 + h * 0.45), (s1, z0 + h * 0.45), max(0.04, w * 0.05), frame, o)
    _ledge(p, face, s0 - pad - 0.06, s1 + pad + 0.06, z0 - 0.04, 0.14, 0.1, surround)
    if not pointed:
        _pane(
            p,
            face,
            (s0 + s1) / 2 - 0.12,
            (s0 + s1) / 2 + 0.12,
            z1 - 0.1,
            z1 + pad + 0.06,
            surround,
            o + 0.02,
            1.08,
        )


def _clock_opening(
    p: Painter,
    face: Side,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    pointed: bool,
    o: float = 0.0,
    sill: RGB = CLOCK_DRESSED,
) -> None:
    """An open arch through a belfry from `s0` to `s1` along its wall and `z0` up to its crown at
    `z1`: dark inside, with the daylight of the arch on the far wall showing through, and a sill
    of dressed stone at its foot."""
    p.polygon(_clock_on(face, _clock_arch(s0, s1, z0, z1, pointed), o), face.tone(CLOCK_DARK))
    w, h = s1 - s0, z1 - z0
    far = _clock_arch(s0 + w * 0.42, s1 + w * 0.05, z0 + h * 0.08, z1 - h * 0.04, pointed)
    clipped = [(min(a, s1 - w * 0.06), b) for a, b in far]
    p.polygon(_clock_on(face, clipped, o), face.tone((150, 170, 186)))
    _ledge(p, face, s0 - 0.08, s1 + 0.08, z0 + 0.04, 0.16, 0.12, sill)


def _clock_spire(
    p: Painter,
    f: Frame,
    uc: float,
    vc: float,
    half: float,
    z0: float,
    z1: float,
    colour: RGB,
    *,
    sides: int = 8,
    ribs: RGB | None = None,
) -> list[tuple[Vec, Vec]]:
    """A spire over (uc, vc) from `z0` to its point at `z1`: a pyramid of `sides` faces whose
    flats stand `half` metres from its axis at the foot, each face turned to the viewer toned by
    the light, its hips picked out in `ribs` if given. Returns the hips seen, foot and point."""
    apex = (uc, vc, z1)
    reach = half / math.cos(math.pi / sides)
    base = [
        (
            uc + reach * math.cos(2 * math.pi * (k + 0.5) / sides),
            vc + reach * math.sin(2 * math.pi * (k + 0.5) / sides),
            z0,
        )
        for k in range(sides)
    ]
    seen: list[tuple[Vec, Vec]] = []
    for k in range(sides):
        a, b = base[k], base[(k + 1) % sides]
        points = [a, b, apex]
        n = _normal(points)
        out = ((a[0] + b[0]) / 2 - uc, (a[1] + b[1]) / 2 - vc, 0.0)
        if _dot(n, out) < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 0:
            continue
        _face(p, f, points, colour)
        seen += [(a, apex), (b, apex)]
    if ribs is not None:
        for foot, point in seen:
            _bar(p, f.at(*foot), f.at(*point), 0.07 * M, ribs)
    return seen


def _clock_prism(
    p: Painter,
    f: Frame,
    uc: float,
    vc: float,
    half: float,
    z0: float,
    z1: float,
    colour: RGB,
    sides: int = 8,
    dress: Callable[[Facet, float], None] | None = None,
) -> None:
    """An upright body of `sides` walls round (uc, vc), each flat `half` metres from its axis,
    from `z0` up to `z1`: the walls turned to the viewer toned by the light and dressed by
    `dress(facet, width)` if given."""
    reach = half / math.cos(math.pi / sides)
    corners = [
        (
            uc + reach * math.cos(2 * math.pi * (k + 0.5) / sides),
            vc + reach * math.sin(2 * math.pi * (k + 0.5) / sides),
        )
        for k in range(sides)
    ]
    width = 2 * half * math.tan(math.pi / sides)
    for k in range(sides):
        (a0, b0), (a1, b1) = corners[k], corners[(k + 1) % sides]
        du, dv = (a1 - a0) / width, (b1 - b0) / width
        n = (dv, -du, 0.0)
        if _dot(n, _towards()) <= 1e-6:
            continue
        facet = Facet(f, a0, b0, du, dv, _tone(n), n[0] < 0.5)
        p.polygon(
            [facet.at(0, z0), facet.at(width, z0), facet.at(width, z1), facet.at(0, z1)],
            facet.tone(colour),
        )
        if dress is not None:
            dress(facet, width)


def _clock_dome(
    p: Painter,
    f: Frame,
    uc: float,
    vc: float,
    z0: float,
    r: float,
    rise: float,
    colour: RGB,
    ribs: int = 8,
    rib: RGB | None = None,
) -> None:
    """A dome over (uc, vc) springing `z0` up, `r` round and `rise` high, turned smooth with the
    light catching it, and `ribs` ribs down it."""
    steps = 7
    profile = [
        (rise * math.sin(math.pi / 2 * k / steps), max(0.02, r * math.cos(math.pi / 2 * k / steps)))
        for k in range(steps + 1)
    ]
    _turned3(p, f, (uc, vc, z0), profile, colour)
    for k in range(ribs):
        phi = 2 * math.pi * k / ribs + math.pi / ribs
        if math.cos(phi) - math.sin(phi) <= 0.2:
            continue
        line = [f.at(uc + rr * math.cos(phi), vc + rr * math.sin(phi), z0 + h) for h, rr in profile]
        for a, b in pairwise(line):
            _bar(p, a, b, 0.07 * M, rib or shade(colour, 0.72))


def _clock_vane(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A gilt ball on the point of a spire at (u, v, z) and over it an iron weathervane, its
    arrow and feathered tail turned across the wind."""
    tip = f.at(u, v, z + 0.15)
    r = 0.16 * M
    p.blob(tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r, CLOCK_GILT)
    p.blob(
        tip[0] - r * 0.7, tip[1] - r * 0.75, tip[0] - r * 0.05, tip[1] - r * 0.1, CLOCK_GILT_LIGHT
    )
    vane = f.at(u, v, z + 1.1)
    _bar(p, tip, (vane[0], vane[1] - 0.3 * M), 0.05 * M, CLOCK_IRON)
    arms = f.at(u, v, z + 0.65)
    for du, dv in ((0.4, 0.0), (0.0, 0.4)):
        _bar(
            p, f.at(u - du, v - dv, z + 0.65), f.at(u + du, v + dv, z + 0.65), 0.04 * M, CLOCK_IRON
        )
    p.blob(
        arms[0] - 0.06 * M, arms[1] - 0.06 * M, arms[0] + 0.06 * M, arms[1] + 0.06 * M, CLOCK_GILT
    )
    _bar(
        p,
        (vane[0] - 0.6 * M, vane[1] + 0.3 * M),
        (vane[0] + 0.6 * M, vane[1] - 0.3 * M),
        0.06 * M,
        CLOCK_IRON,
    )
    head = (vane[0] + 0.6 * M, vane[1] - 0.3 * M)
    p.polygon(
        [head, (head[0] - 0.26 * M, head[1] - 0.04 * M), (head[0] - 0.14 * M, head[1] + 0.16 * M)],
        CLOCK_IRON,
    )
    tail = (vane[0] - 0.6 * M, vane[1] + 0.3 * M)
    p.polygon(
        [
            tail,
            (tail[0] + 0.12 * M, tail[1] - 0.3 * M),
            (tail[0] + 0.3 * M, tail[1] - 0.22 * M),
            (tail[0] + 0.18 * M, tail[1] + 0.06 * M),
        ],
        CLOCK_GILT,
    )


def _clock_bracket(
    p: Painter, f: Frame, u: float, v: float, z: float, reach: float, r: float
) -> None:
    """The watchmaker's sign: a round clock with a dial on both its faces hung square off the
    lit wall at (u, v) from a scrolled iron bracket `z` up, `reach` out, its dial `r` round."""
    out = Face(f, u, v - reach, False)
    arm0, arm1 = f.at(u, v, z), f.at(u, v - reach - r * 0.3, z)
    _bar(p, arm0, arm1, 0.09 * M, CLOCK_IRON)
    stay = f.at(u, v, z - 0.9)
    _bar(p, stay, f.at(u, v - reach * 0.75, z), 0.06 * M, CLOCK_IRON)
    for k in range(6):
        t = math.pi * k / 5
        x, y = f.at(u, v - reach * 0.45 + 0.18 * math.cos(t), z - 0.3 + 0.18 * math.sin(t))
        p.blob(x - 0.03 * M, y - 0.03 * M, x + 0.03 * M, y + 0.03 * M, CLOCK_IRON)
    cz = z - 0.18 - r - 0.12
    _bar(p, f.at(u, v - reach, z), f.at(u, v - reach, cz + r + 0.1), 0.05 * M, CLOCK_IRON)
    case = _clock_ring(0, cz, r + r * 0.24, 24)
    p.polygon([out.at(s, zz, -0.16) for s, zz in case], shade(CLOCK_DARK_WALNUT, 0.9))
    for k in range(len(case)):
        s, zz = case[k]
        s2, z2 = case[(k + 1) % len(case)]
        if math.atan2(zz - cz, s) < 0.3:
            p.polygon(
                [out.at(s, zz, -0.16), out.at(s2, z2, -0.16), out.at(s2, z2, 0), out.at(s, zz, 0)],
                CLOCK_DARK_WALNUT,
            )
    p.polygon([out.at(s, zz) for s, zz in case], out.tone(CLOCK_WALNUT))
    _clock_dial(p, out, 0, cz, r, 0.01)
    x, y = out.at(0, cz + r + r * 0.24 + 0.05)
    p.blob(x - 0.07 * M, y - 0.12 * M, x + 0.07 * M, y + 0.02 * M, CLOCK_GILT)


def _clock_walls(p: Painter, f: Frame, rng: random.Random) -> tuple[Face, Face]:
    """The workshop's walls: a ground floor of honey ashlar on a plinth with a string course over
    it, and a top shop of upright walnut boards over that."""
    u0, u1, v0, v1 = CLOCK_SHOP
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, CLOCK_SHOP, 0, CLOCK_HIGH, CLOCK_STONE, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.42, CLOCK_PLINTH)
        _clock_ashlar(p, face, width, 0.42, CLOCK_FLOOR, rng)
        _pane(p, face, 0, width, CLOCK_FLOOR, CLOCK_HIGH, CLOCK_WALNUT)
        s = 0.16
        while s < width - 0.05:
            _rod(
                p,
                face,
                (s, CLOCK_FLOOR + 0.05),
                (s, CLOCK_HIGH - 0.05),
                0.035,
                shade(CLOCK_WALNUT, 0.72),
            )
            if rng.random() < 0.35:
                _pane(
                    p,
                    face,
                    s + 0.02,
                    min(s + 0.2, width),
                    CLOCK_FLOOR + 0.1,
                    CLOCK_HIGH - 0.1,
                    CLOCK_WALNUT,
                    k=rng.choice((0.92, 1.07)),
                )
            s += 0.22
        _ledge(p, face, -0.04, width + 0.04, CLOCK_FLOOR + 0.06, 0.12, 0.14, CLOCK_DRESSED)
    _shadow(p, lit, 0, long, CLOCK_HIGH - 0.45, CLOCK_HIGH, 0.3)
    _shadow(p, side, 0, deep, CLOCK_HIGH - 0.3, CLOCK_HIGH, 0.2)
    return lit, side


def _clock_ribbon(p: Painter, face: Face, s0: float, s1: float, lights: int) -> None:
    """The top shop's long row of windows from `s0` to `s1` along a wall: `lights` cream-framed
    casements of small panes side by side between walnut mullions, a sill under them all and a
    walnut head over them, the benches for the fine work behind."""
    z0, z1 = CLOCK_FLOOR + 0.5, CLOCK_HIGH - 0.6
    _pane(p, face, s0 - 0.12, s1 + 0.12, z0 - 0.08, z1 + 0.14, CLOCK_DARK_WALNUT)
    step = (s1 - s0) / lights
    for k in range(lights):
        a, b = s0 + k * step + 0.05, s0 + (k + 1) * step - 0.05
        _cy_glazing(p, face, a, b, z0, z1, CLOCK_GLASS, CLOCK_SASH, 2, 3, 0.07)
    _ledge(p, face, s0 - 0.2, s1 + 0.2, z0 - 0.02, 0.16, 0.1, CLOCK_SASH)
    _ledge(p, face, s0 - 0.2, s1 + 0.2, z1 + 0.22, 0.1, 0.1, CLOCK_DARK_WALNUT)


def _clock_shopfront(p: Painter, face: Face, s0: float, s1: float, rng: random.Random) -> None:
    """A walnut shopfront from `s0` to `s1` along the wall: a fascia and cornice over a window of
    small panes on a panelled stallriser, clocks and watches glinting brass behind the glass."""
    _pane(p, face, s0 - 0.15, s1 + 0.15, 0.05, 2.75, CLOCK_DARK_WALNUT, 0.06)
    _pane(p, face, s0, s1, 0.18, 0.7, CLOCK_WALNUT, 0.06)
    for k in range(4):
        a = s0 + (s1 - s0) * k / 4 + 0.1
        _pane(p, face, a, a + (s1 - s0) / 4 - 0.2, 0.26, 0.62, CLOCK_WALNUT, 0.06, k=0.84)
    _pane(p, face, s0, s1, 0.78, 2.2, (52, 46, 42), 0.06)
    for z in (0.92, 1.36, 1.8):
        _rod(p, face, (s0 + 0.05, z), (s1 - 0.05, z), 0.05, shade(CLOCK_WALNUT, 1.3), 0.06)
        s = s0 + 0.25
        while s < s1 - 0.2:
            x, y = face.at(s, z + 0.16, 0.06)
            r = rng.uniform(0.09, 0.14) * M
            p.blob(x - r, y - r, x + r, y + r, rng.choice((CLOCK_BRASS, shade(CLOCK_BRASS, 0.85))))
            if rng.random() < 0.4:
                p.blob(x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5, shade(CLOCK_DIAL, 0.9))
            s += rng.uniform(0.32, 0.5)
    a = face.at
    i0, i1, j0, j1 = s0 + 0.06, s1 - 0.06, 0.84, 2.14
    p.glaze(
        [a(i0, j1, 0.07), a(i0 + (i1 - i0) * 0.45, j1, 0.07), a(i0, j0 + (j1 - j0) * 0.3, 0.07)],
        (200, 220, 236),
        0.35,
    )
    p.glaze(
        [
            a(i0 + (i1 - i0) * 0.55, j1, 0.07),
            a(i0 + (i1 - i0) * 0.66, j1, 0.07),
            a(i0 + (i1 - i0) * 0.3, j0, 0.07),
            a(i0 + (i1 - i0) * 0.19, j0, 0.07),
        ],
        (200, 220, 236),
        0.22,
    )
    for c in range(5):
        s = s0 + (s1 - s0) * c / 4
        _rod(p, face, (s, 0.78), (s, 2.2), 0.07, CLOCK_SASH, 0.07)
    for z in (0.8, 1.5, 2.18):
        _rod(p, face, (s0, z), (s1, z), 0.06, CLOCK_SASH, 0.07)
    _ledge(p, face, s0 - 0.2, s1 + 0.2, 0.78, 0.18, 0.08, CLOCK_WALNUT)
    _pane(p, face, s0 - 0.15, s1 + 0.15, 2.28, 2.62, CLOCK_DARK_WALNUT, 0.1)
    _rod(p, face, (s0 - 0.1, 2.45), (s1 + 0.1, 2.45), 0.05, CLOCK_BRASS, 0.12)
    _ledge(p, face, s0 - 0.3, s1 + 0.3, 2.74, 0.28, 0.14, CLOCK_WALNUT)


def _clock_tower(p: Painter, f: Frame, rng: random.Random) -> None:
    """The slender clock tower at the workshop's end: a shaft of honey ashlar on a plinth, quoined
    in paler stone, with the shop door at its foot under a fanlight and narrow arched stair
    lights up it; a clock stage jutting a little with a gilt-rimmed dial on both its faces; an
    open belfry of round arches with a bronze bell; and a slender octagonal spire of green copper
    with gilt ribs, a gilt ball and a weathervane."""
    u0, u1, v0, v1 = CLOCK_TOWER
    wide = u1 - u0
    shaft, stage, cornice = 10.8, 13.8, 14.1
    lit, side = _hall(p, f, CLOCK_TOWER, 0, shaft, CLOCK_STONE, None)
    for face in (lit, side):
        _pane(p, face, 0, wide, 0, 0.5, CLOCK_PLINTH)
        _clock_ashlar(p, face, wide, 0.5, shaft, rng)
        _ledge(p, face, -0.05, wide + 0.05, CLOCK_FLOOR + 0.06, 0.12, 0.14, CLOCK_DRESSED)
        _ledge(p, face, -0.05, wide + 0.05, 0.55, 0.1, 0.12, CLOCK_DRESSED)
    door = wide / 2
    _clock_window(p, lit, door - 0.55, door + 0.55, 0.0, 2.95, glass=CLOCK_GLASS)
    _pane(p, lit, door - 0.5, door + 0.5, 0.0, 2.3, CLOCK_GREEN, 0.01)
    for z0, z1 in ((0.15, 1.0), (1.15, 2.15)):
        _pane(p, lit, door - 0.42, door - 0.05, z0, z1, CLOCK_GREEN, 0.02, 0.82)
        _pane(p, lit, door + 0.05, door + 0.42, z0, z1, CLOCK_GREEN, 0.02, 0.82)
    _rod(p, lit, (door, 0.0), (door, 2.3), 0.04, shade(CLOCK_GREEN, 0.7), 0.02)
    x, y = lit.at(door + 0.32, 1.1, 0.03)
    p.blob(x - 0.06 * M, y - 0.06 * M, x + 0.06 * M, y + 0.06 * M, CLOCK_BRASS)
    for face, s, z0 in ((lit, door, 4.3), (lit, door, 7.4), (side, wide / 2, 5.8)):
        _clock_window(p, face, s - 0.32, s + 0.32, z0, z0 + 1.45)
    _shadow(p, lit, 0, wide, shaft - 0.3, shaft, 0.25)
    j = 0.15
    ground = (u0 - j, u1 + j, v0 - j, v1 + j)
    lit, side = _hall(p, f, ground, shaft, stage, CLOCK_STONE, None)
    for face in (lit, side):
        _clock_ashlar(p, face, wide + 2 * j, shaft, stage, rng, course=0.4)
        _ledge(p, face, -0.08, wide + 2 * j + 0.08, shaft + 0.24, 0.16, 0.24, CLOCK_DRESSED)
        _clock_dial(p, face, wide / 2 + j, (shaft + stage) / 2 + 0.1, 1.0, 0.04)
    _ledge(p, lit, -0.25, wide + 2 * j + 0.25, cornice, 0.32, 0.3, CLOCK_DRESSED)
    _ledge(p, side, -0.25, wide + 2 * j + 0.25, cornice, 0.32, 0.3, CLOCK_DRESSED)
    _hall(
        p,
        f,
        (u0 - j - 0.25, u1 + j + 0.25, v0 - j - 0.25, v1 + j + 0.25),
        stage,
        cornice,
        CLOCK_DRESSED,
        None,
    )
    belfry = cornice + 2.0
    lit, side = _hall(p, f, ground, cornice, belfry, CLOCK_STONE, shade(CLOCK_DRESSED, 1.05))
    for face in (lit, side):
        _pane(p, face, 0, wide + 2 * j, cornice, belfry, CLOCK_DRESSED)
        _clock_opening(p, face, 0.5, wide + 2 * j - 0.5, cornice + 0.3, belfry - 0.25, False)
    lit = Face(f, u0 - j, v0 - j, True)
    bx, by = lit.at(wide / 2 + j, cornice + 1.5, -0.6)
    bell = [
        (bx - 0.12 * M, by),
        (bx + 0.12 * M, by),
        (bx + 0.26 * M, by + 0.4 * M),
        (bx + 0.36 * M, by + 0.7 * M),
        (bx - 0.36 * M, by + 0.7 * M),
        (bx - 0.26 * M, by + 0.4 * M),
    ]
    p.polygon(bell, CLOCK_BRONZE)
    p.blob(bx - 0.22 * M, by + 0.15 * M, bx - 0.08 * M, by + 0.6 * M, shade(CLOCK_BRONZE, 1.3))
    cap = (u0 - j - 0.22, u1 + j + 0.22, v0 - j - 0.22, v1 + j + 0.22)
    _hall(p, f, cap, belfry, belfry + 0.28, CLOCK_DRESSED, shade(CLOCK_DRESSED, 1.08))
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    for du, dv in ((-1, -1), (1, 1), (1, -1)):
        pu, pv = uc + du * (wide / 2 + 0.05), vc + dv * (wide / 2 + 0.05)
        _block(
            p,
            f,
            _straight(pu, pv, belfry + 0.28),
            (-0.2, 0.2),
            (-0.2, 0.2),
            (0, 0.5),
            CLOCK_DRESSED,
            shade(CLOCK_DRESSED, 1.08),
        )
        x, y = f.at(pu, pv, belfry + 0.95)
        p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, CLOCK_GILT)
        p.blob(x - 0.14 * M, y - 0.15 * M, x - 0.02 * M, y - 0.03 * M, CLOCK_GILT_LIGHT)
    top = belfry + 0.28 + 7.2
    _clock_spire(p, f, uc, vc, 1.25, belfry + 0.28, top, CLOCK_COPPER, ribs=shade(CLOCK_GILT, 0.95))
    _clock_vane(p, f, uc, vc, top)


def _clock_gable(p: Painter, wall: Wall) -> None:
    """The walnut boards of the workshop's gable and a little round window in it."""
    face = wall.face
    s = 0.16
    while s < wall.width - 0.05:
        top = wall.top(s) - 0.08
        if top > wall.base + 0.05:
            _rod(p, face, (s, wall.base), (s, top), 0.035, shade(CLOCK_WALNUT, 0.72))
        s += 0.22
    cs, cz = wall.width / 2, wall.base + (wall.apex - wall.base) * 0.3
    _cy_glazing(
        p, face, cs - 0.4, cs + 0.4, cz - 0.35, cz + 0.4, CLOCK_GLASS, CLOCK_SASH, 2, 2, 0.06
    )


def _clock_cart(p: Painter, f: Frame, u: float, v: float) -> None:
    """A two-wheeled handcart at (u, v), its bed running along u, with a walnut longcase clock
    stood on it and roped to its rail: a brass-rimmed dial in its hood and the brass pendulum
    showing through the glass of its trunk."""
    bed_z = 0.62
    wood = (150, 112, 74)
    _cy_wheel(p, f, u + 0.2, v + 0.55, 0.48, shade(wood, 0.9))
    _block(
        p, f, _straight(u, v, bed_z), (-0.8, 0.8), (-0.5, 0.5), (0, 0.12), wood, shade(wood, 1.1)
    )
    for side in (-0.42, 0.42):
        _bar(
            p,
            f.at(u - 0.8, v - side, bed_z + 0.06),
            f.at(u - 2.1, v - side * 1.1, 0.75),
            0.07 * M,
            shade(wood, 0.85),
        )
    _bar(
        p,
        f.at(u + 0.75, v - 0.5, bed_z + 0.12),
        f.at(u + 0.75, v - 0.5, bed_z + 0.8),
        0.06 * M,
        wood,
    )
    case = _straight(u - 0.1, v, bed_z + 0.12)
    _block(p, f, case, (-0.22, 0.22), (-0.16, 0.16), (0, 0.4), CLOCK_DARK_WALNUT, CLOCK_WALNUT)
    _block(p, f, case, (-0.17, 0.17), (-0.12, 0.12), (0.4, 1.45), CLOCK_WALNUT, CLOCK_WALNUT)
    _block(p, f, case, (-0.22, 0.22), (-0.16, 0.16), (1.45, 1.95), CLOCK_WALNUT, CLOCK_WALNUT)
    front = Face(f, u - 0.1 - 0.17, v - 0.12, True)
    _pane(p, front, 0.06, 0.28, bed_z + 0.62, bed_z + 1.42, (60, 52, 44), 0.01)
    _rod(p, front, (0.17, bed_z + 1.4), (0.17, bed_z + 0.85), 0.03, CLOCK_BRASS, 0.02)
    x, y = front.at(0.17, bed_z + 0.82, 0.02)
    p.blob(x - 0.07 * M, y - 0.07 * M, x + 0.07 * M, y + 0.07 * M, CLOCK_BRASS)
    hood = Face(f, u - 0.1 - 0.22, v - 0.16, True)
    _clock_dial(p, hood, 0.22, bed_z + 1.72, 0.15, 0.02)
    _block(p, f, case, (-0.24, 0.24), (-0.18, 0.18), (1.95, 2.04), CLOCK_DARK_WALNUT, CLOCK_WALNUT)
    _bar(
        p,
        f.at(u - 0.4, v - 0.24, bed_z + 1.1),
        f.at(u + 0.75, v - 0.5, bed_z + 0.75),
        0.04 * M,
        (196, 172, 128),
    )
    _cy_wheel(p, f, u + 0.2, v - 0.55, 0.48, wood)


def _clock_rooflight(p: Painter, f: Frame, slope: Slope, a: float, b: float) -> None:
    """A cast-iron roof light set in the slates over the top shop, `a` along the eave and `b`
    up the slope from it, its glass catching the sky."""

    def q(x: float, y: float, lift: float) -> Point:
        u, v, z = slope.spot(x, y)
        return f.at(u, v, z + lift)

    iron = (50, 52, 58)
    p.polygon(
        [
            q(a - 0.45, b - 0.6, 0),
            q(a + 0.45, b - 0.6, 0),
            q(a + 0.45, b - 0.6, 0.14),
            q(a - 0.45, b - 0.6, 0.14),
        ],
        shade(iron, 0.8),
    )
    p.polygon(
        [
            q(a - 0.45, b - 0.6, 0.14),
            q(a + 0.45, b - 0.6, 0.14),
            q(a + 0.45, b + 0.6, 0.14),
            q(a - 0.45, b + 0.6, 0.14),
        ],
        iron,
    )
    glass = (120, 156, 186)
    p.polygon(
        [
            q(a - 0.36, b - 0.5, 0.16),
            q(a + 0.36, b - 0.5, 0.16),
            q(a + 0.36, b + 0.5, 0.16),
            q(a - 0.36, b + 0.5, 0.16),
        ],
        glass,
    )
    p.polygon(
        [q(a - 0.36, b + 0.5, 0.17), q(a + 0.1, b + 0.5, 0.17), q(a - 0.36, b - 0.1, 0.17)],
        shade(glass, 1.35),
    )
    _bar(p, q(a - 0.36, b, 0.18), q(a + 0.36, b, 0.18), 0.05 * M, iron)


def _clock_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gas lamp on a green iron post with a glazed lantern."""
    iron = (46, 70, 56)
    x, y = f.at(u, v)
    p.blob(x - 0.2 * M, y - 0.08 * M, x + 0.3 * M, y + 0.1 * M, (40, 40, 40), 80)
    _bar(p, (x, y), (x, y - 0.4 * M), 0.2 * M, iron)
    _bar(p, (x, y), (x, y - 2.9 * M), 0.1 * M, iron)
    _bar(p, (x - 0.25 * M, y - 2.75 * M), (x + 0.25 * M, y - 2.75 * M), 0.05 * M, iron)
    p.polygon(
        [
            (x - 0.2 * M, y - 2.95 * M),
            (x + 0.2 * M, y - 2.95 * M),
            (x + 0.26 * M, y - 3.45 * M),
            (x - 0.26 * M, y - 3.45 * M),
        ],
        (238, 224, 170),
    )
    p.polygon(
        [
            (x + 0.02 * M, y - 2.95 * M),
            (x + 0.2 * M, y - 2.95 * M),
            (x + 0.26 * M, y - 3.45 * M),
            (x + 0.03 * M, y - 3.45 * M),
        ],
        (214, 196, 140),
    )
    p.polygon([(x - 0.32 * M, y - 3.45 * M), (x + 0.32 * M, y - 3.45 * M), (x, y - 3.7 * M)], iron)


def _clock_tub(p: Painter, f: Frame, u: float, v: float, flower: RGB, rng: random.Random) -> None:
    """A terracotta tub of flowers on the ground at (u, v)."""
    x, y = f.at(u, v)
    pot = (186, 100, 62)
    p.polygon(
        [
            (x - 0.3 * M, y - 0.5 * M),
            (x + 0.3 * M, y - 0.5 * M),
            (x + 0.22 * M, y),
            (x - 0.22 * M, y),
        ],
        pot,
    )
    p.polygon(
        [
            (x + 0.06 * M, y - 0.5 * M),
            (x + 0.3 * M, y - 0.5 * M),
            (x + 0.22 * M, y),
            (x + 0.05 * M, y),
        ],
        shade(pot, 0.78),
    )
    p.blob(x - 0.34 * M, y - 0.85 * M, x + 0.34 * M, y - 0.4 * M, (62, 108, 50))
    for _ in range(5):
        fx, fy = x + rng.uniform(-0.25, 0.25) * M, y - rng.uniform(0.5, 0.8) * M
        p.blob(fx - 0.07 * M, fy - 0.07 * M, fx + 0.07 * M, fy + 0.07 * M, flower)


def _clock_chimney(p: Painter, f: Frame, roof: Roof) -> None:
    """A stack of honey stone on the ridge near the workshop's back end, two clay pots on it and
    a wisp of smoke from the stove that warms the benches."""
    u0, _, v0, v1 = CLOCK_SHOP
    uc, vc = u0 + 1.4, (v0 + v1) / 2 + 0.3
    top = CLOCK_HIGH + CLOCK_RISE + 1.1
    ground = (uc - 0.4, uc + 0.4, vc - 0.3, vc + 0.3)
    lit, side = _cy_cut_box(p, f, ground, top, CLOCK_STONE, roof, None)
    for face, width in ((lit, 0.8), (side, 0.6)):
        z = top - 0.35
        while z > CLOCK_HIGH + CLOCK_RISE - 0.6:
            _rod(p, face, (0, z), (width, z), 0.03, shade(CLOCK_STONE, 0.8))
            z -= 0.32
    _hall(
        p,
        f,
        (uc - 0.48, uc + 0.48, vc - 0.38, vc + 0.38),
        top - 0.16,
        top,
        CLOCK_DRESSED,
        shade(CLOCK_DRESSED, 1.05),
    )
    for du in (-0.18, 0.18):
        _hall(
            p,
            f,
            (uc + du - 0.1, uc + du + 0.1, vc - 0.1, vc + 0.1),
            top,
            top + 0.36,
            (186, 100, 62),
            (52, 40, 36),
        )
    x, y = f.at(uc + 0.18, vc, top + 0.5)
    p.soft(
        [
            (x - 0.3 * M, y - 0.5 * M, x + 0.4 * M, y + 0.2 * M),
            (x + 0.1 * M, y - 1.3 * M, x + 1.0 * M, y - 0.4 * M),
            (x + 0.6 * M, y - 2.1 * M, x + 1.6 * M, y - 1.2 * M),
        ],
        (236, 236, 238),
        0.7,
        0.25,
    )


def clock_maker() -> Sprite:
    """A watchmaker's workshop 10 by 6 m with a slender clock tower at its end: a ground floor of
    honey ashlar with a walnut shopfront glinting with brass clocks, a top shop of walnut boards
    lit along its length for the fine work, slates with roof lights over it, and a round clock
    hung out on an iron bracket as the sign; the tower's dials, bell and green copper spire over
    the street. A lady looking in at the window, the watchmaker wheeling out a longcase clock on a
    handcart, a gas lamp and tubs of flowers by the door."""
    rng = random.Random(1731)
    p = Painter(26, 36, (12.5, 28))
    U, V = 16.4, 10.0
    f = _cy_frame(U / 2, V / 2)
    u0, _, v0, v1 = CLOCK_SHOP
    tu0, tu1, tv0, tv1 = CLOCK_TOWER
    lay_ground(
        p,
        f,
        [(u0 - 0.2, 0.6), (tu1 + 0.6, 0.6), (tu1 + 0.6, tv1 + 0.4), (u0 - 0.2, v0)],
        "gravel",
        seed=2,
    )
    door = (tu0 + tu1) / 2
    lay_ground(
        p,
        f,
        [(door - 0.9, 0.4), (door + 0.9, 0.4), (door + 0.9, tv0), (door - 0.9, tv0)],
        "flagstones",
        kerb=True,
        seed=3,
    )
    _cy_shadow(p, f, CLOCK_SHOP, 2.4)
    _cy_shadow(p, f, CLOCK_TOWER, 4.0, 0.25)
    lit, side = _clock_walls(p, f, rng)
    _clock_ribbon(p, lit, 0.45, tu0 - u0 - 0.35, 10)
    _clock_shopfront(p, lit, 0.9, 5.6, rng)
    _casement(p, lit, 7.9, 0.95, 2.5, 1.15, CLOCK_STONE, CLOCK_SASH, glass=CLOCK_GLASS, bars="sash")
    _clock_ribbon(p, side, tv1 - v0 + 0.5, v1 - v0 - 0.5, 2)
    front, back = _cy_gable(
        p,
        f,
        CLOCK_SHOP,
        CLOCK_HIGH,
        CLOCK_RISE,
        CLOCK_SLATE,
        CLOCK_WALNUT,
        rng,
        dress=lambda wall: _clock_gable(p, wall),
        barge=CLOCK_DARK_WALNUT,
    )
    roof = Roof((front, back))
    for a in (2.4, 4.7, 7.0):
        _clock_rooflight(p, f, front, a, 1.75)
    _clock_chimney(p, f, roof)
    _clock_bracket(p, f, u0 + 6.75, v0, 4.9, 1.25, 0.7)
    _clock_tower(p, f, rng)
    for du, flower in ((-1.15, CLOCK_FLOWERS[0]), (1.15, CLOCK_FLOWERS[1])):
        _clock_tub(p, f, door + du, tv0 - 0.4, flower, rng)
    _cy_person(
        p,
        f,
        3.9,
        2.5,
        (128, 52, 64),
        skirt=(70, 84, 120),
        hat="bonnet",
        hat_colour=(226, 214, 180),
        hands=((-0.2, 1.0), (0.24, 1.05)),
        facing=-1,
    )
    _clock_lamp(p, f, u0 - 0.6, 1.2)
    _clock_cart(p, f, 10.2, 1.3)
    _cy_person(
        p,
        f,
        7.7,
        1.5,
        (54, 52, 60),
        sleeves=(236, 232, 220),
        apron=(128, 90, 58),
        hands=((0.36, 0.92), (0.5, 0.95)),
        facing=1,
    )
    return p.sprite()


# The mirror maker.

MIRROR_CREAM: RGB = (240, 232, 212)
MIRROR_DRESSED: RGB = (248, 242, 226)
MIRROR_STONE: RGB = (178, 170, 154)
MIRROR_SLATE: RGB = (82, 88, 104)
MIRROR_DOME: RGB = (178, 214, 236)
MIRROR_DOOR: RGB = (66, 48, 40)
MIRROR_SKY_TOP: RGB = (128, 182, 234)
MIRROR_SKY_LOW: RGB = (228, 240, 250)
MIRROR_EDGE: RGB = (112, 150, 148)
MIRROR_TIMBER: RGB = (150, 116, 80)
MIRROR_STRAW: RGB = (232, 212, 146)

# The hall's ground (u0, u1, v0, v1), its walls' height and its roof's rise, and which of the five
# bays of its front the door stands in.
MIRROR_SHOP: Ground = (2.6, 14.6, 4.2, 10.2)
MIRROR_HIGH, MIRROR_RISE = 6.2, 2.6
MIRROR_DOOR_BAY = 2


def _mirror_mix(a: RGB, b: RGB, t: float) -> RGB:
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


def _mirror_pane(
    p: Painter,
    f: Frame,
    at: Callable[[float, float, float], tuple[float, float, float]],
    a0: float,
    a1: float,
    foot: float,
    high: float,
    top: float = 0.1,
    tint: float = 1.0,
) -> None:
    """A pane of mirror glass from `a0` to `a1` along local metres `at`, its foot `foot` out on
    the ground and its top edge leant back to `top` out, `high` up: the sky shining in it from
    pale at its foot to blue at its top, two bright streaks of glare across it and the green edge
    of the glass round it."""

    def q(a: float, t: float) -> Point:
        return f.at(*at(a, foot + (top - foot) * t, high * t))

    p.polygon([q(a0, 0), q(a1, 0), q(a1, 1), q(a0, 1)], MIRROR_EDGE)
    e = 0.03
    bands = 7
    for k in range(bands):
        t0, t1 = k / bands, (k + 1) / bands
        colour = shade(_mirror_mix(MIRROR_SKY_LOW, MIRROR_SKY_TOP, (t0 + t1) / 2), tint)
        p.polygon(
            [
                q(a0 + e, max(t0, 0.02)),
                q(a1 - e, max(t0, 0.02)),
                q(a1 - e, min(t1, 0.98)),
                q(a0 + e, min(t1, 0.98)),
            ],
            colour,
        )
    w = a1 - a0
    p.polygon(
        [
            q(a0 + 0.12 * w, 0.04),
            q(a0 + 0.3 * w, 0.04),
            q(a0 + 0.78 * w, 0.96),
            q(a0 + 0.6 * w, 0.96),
        ],
        CY_SPARK,
    )
    p.polygon(
        [
            q(a0 + 0.42 * w, 0.04),
            q(a0 + 0.48 * w, 0.04),
            q(a0 + 0.92 * w, 0.88),
            q(a0 + 0.86 * w, 0.88),
        ],
        shade(MIRROR_SKY_LOW, 1.04),
    )
    _bar(p, q(a0, 1), q(a1, 1), 0.05 * M, CY_SPARK)


def _mirror_rack(
    p: Painter,
    f: Frame,
    at: Callable[[float, float, float], tuple[float, float, float]],
    long: float,
    panes: list[tuple[float, float, float]],
    tint: float = 1.0,
) -> None:
    """An A-frame rack of timber `long` metres along local metres `at`, its rail 2 m up, and the
    panes of mirror leant on its near side, one for each (start, width, height)."""
    wood = MIRROR_TIMBER
    rail = 2.25
    for a in (0.15, long - 0.15):
        for s in (-0.75, 0.75):
            _bar(
                p,
                f.at(*at(a, s, 0)),
                f.at(*at(a, 0, rail + 0.1)),
                0.1 * M,
                shade(wood, 0.8 if s < 0 else 1.0),
            )
    _bar(p, f.at(*at(0.0, 0, rail)), f.at(*at(long, 0, rail)), 0.12 * M, wood)
    for s in (-0.7, 0.7):
        _bar(
            p,
            f.at(*at(0.0, s, 0.12)),
            f.at(*at(long, s, 0.12)),
            0.12 * M,
            shade(wood, 0.85 if s < 0 else 1.0),
        )
    for start, wide, high in panes:
        _mirror_pane(p, f, at, start, start + wide, 0.62, high, 0.1, tint)


def _mirror_crate(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A tall flat crate of pine for carrying panes, slatted, with straw sticking out of its top
    and the edges of the glass packed in it glinting between the slats."""
    wood = (204, 170, 114)
    at = _straight(u, v, 0)
    _block(p, f, at, (-0.75, 0.75), (-0.22, 0.22), (0, 1.35), shade(wood, 0.7), shade(wood, 0.6))
    face = Face(f, u - 0.75, v - 0.22, True)
    for z in (0.15, 0.6, 1.05):
        _pane(p, face, 0, 1.5, z, z + 0.22, wood)
    for s in (0.06, 0.75, 1.44):
        _rod(p, face, (s, 0), (s, 1.35), 0.12, shade(wood, 0.9), 0.02)
    _rod(p, face, (0.06, 0.1), (1.44, 1.3), 0.1, shade(wood, 0.95), 0.03)
    for k in range(5):
        x, y = f.at(u - 0.6 + 0.3 * k, v, 1.36)
        _bar(
            p, (x - 0.12 * M, y + 0.06 * M), (x + 0.12 * M, y - 0.06 * M), 0.05 * M, (228, 240, 246)
        )
    for _ in range(14):
        x, y = f.at(u + rng.uniform(-0.7, 0.7), v + rng.uniform(-0.18, 0.18), 1.35)
        _bar(
            p,
            (x, y),
            (x + rng.uniform(-0.12, 0.12) * M, y - rng.uniform(0.08, 0.18) * M),
            0.03 * M,
            MIRROR_STRAW,
        )


def _mirror_carried(p: Painter, f: Frame, u: float, v: float) -> None:
    """Two men in aprons carrying a big pane of mirror upright between them along u at (u, v),
    the sky glinting in it."""
    coats = ((70, 74, 86), (88, 70, 58))
    _cy_person(
        p,
        f,
        u - 0.15,
        v,
        coats[0],
        sleeves=(232, 230, 222),
        apron=(236, 234, 226),
        hands=((0.25, 1.15), (0.34, 0.95)),
        facing=1,
    )
    face = Face(f, u + 0.2, v - 0.05, True)
    s1 = 2.3
    p.polygon(
        [face.at(0, 0.45), face.at(s1, 0.45), face.at(s1, 1.95), face.at(0, 1.95)], MIRROR_EDGE
    )
    bands = 6
    for k in range(bands):
        z0, z1 = 0.5 + 1.4 * k / bands, 0.5 + 1.4 * (k + 1) / bands
        colour = _mirror_mix(MIRROR_SKY_LOW, MIRROR_SKY_TOP, (k + 0.5) / bands)
        p.polygon(
            [face.at(0.04, z0), face.at(s1 - 0.04, z0), face.at(s1 - 0.04, z1), face.at(0.04, z1)],
            colour,
        )
    p.polygon(
        [face.at(0.3, 0.5), face.at(0.7, 0.5), face.at(1.5, 1.9), face.at(1.1, 1.9)], CY_SPARK
    )
    p.polygon(
        [face.at(1.0, 0.5), face.at(1.12, 0.5), face.at(1.9, 1.9), face.at(1.78, 1.9)],
        shade(MIRROR_SKY_LOW, 1.04),
    )
    _bar(p, face.at(0, 1.95), face.at(s1, 1.95), 0.05 * M, CY_SPARK)
    _cy_person(
        p,
        f,
        u + 2.75,
        v,
        coats[1],
        sleeves=(232, 230, 222),
        apron=(236, 234, 226),
        hands=((-0.36, 1.0), (-0.28, 1.2)),
        facing=-1,
    )


def _mirror_flash(p: Painter, x: float, y: float, r: float) -> None:
    """The sun flashing off a mirror at (x, y): a soft glow and a four-pointed star of light `r`
    across."""
    p.soft([(x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5)], CY_SPARK, 0.7, r * 0.25)
    for a, b in ((r, r * 0.11), (r * 0.42, r * 0.07)):
        p.polygon([(x - a, y), (x, y - b), (x + a, y), (x, y + b)], CY_SPARK)
        p.polygon([(x, y - a * 1.2), (x + b, y), (x, y + a * 1.2), (x - b, y)], CY_SPARK)


def _mirror_glass(
    p: Painter, face: Side, outline: Plane, o: float = 0.0, flash: float = 0.0
) -> None:
    """Mirror glass filling `outline` on a wall, a convex shape of points (s, z): the sky shining
    in it from deep blue at its head to pale at its foot, a streak of glare across it, and with
    `flash` the sun flashing off it in a star that big."""
    window = _clock_on(face, outline, o)
    s0, s1 = min(s for s, _ in outline), max(s for s, _ in outline)
    z0, z1 = min(z for _, z in outline), max(z for _, z in outline)
    bands = 7
    for k in range(bands):
        a, b = z0 + (z1 - z0) * k / bands, z0 + (z1 - z0) * (k + 1.1) / bands
        colour = face.tone(_mirror_mix(MIRROR_SKY_LOW, MIRROR_SKY_TOP, (k + 0.5) / bands))
        band = _clip(_clock_on(face, [(s0, a), (s1, a), (s1, b), (s0, b)], o), window)
        if len(band) > 2:
            p.polygon(band, colour)
    w = s1 - s0
    for t0, t1, alpha in ((0.1, 0.32, 0.6), (0.42, 0.5, 0.35)):
        streak = [(s0 + w * t0, z0), (s0 + w * t1, z0), (s0 + w * (t1 + 0.55), z1)]
        streak.append((s0 + w * (t0 + 0.55), z1))
        piece = _clip(_clock_on(face, streak, o), window)
        if len(piece) > 2:
            p.glaze(piece, CY_SPARK, alpha)
    if flash:
        _mirror_flash(p, *face.at(s0 + w * 0.3, z1 - (z1 - z0) * 0.22, o + 0.02), flash * M)


def _mirror_window(p: Painter, face: Side, s: float, wide: float, z0: float, z1: float) -> None:
    """A tall round-headed window glazed with mirror glass in a gilt frame, gilt glazing bars and
    a keystone over it."""
    s0, s1 = s - wide / 2, s + wide / 2
    p.polygon(
        _clock_on(face, _clock_arch(s0 - 0.12, s1 + 0.12, z0 - 0.1, z1 + 0.12, False)),
        face.tone(CLOCK_GILT),
        face.tone(CLOCK_GILT_DARK),
    )
    outline = _clock_arch(s0, s1, z0, z1, False)
    _mirror_glass(p, face, outline, 0.01)
    spring = z1 - wide / 2
    _rod(p, face, (s, z0), (s, z1), 0.05, CLOCK_GILT, 0.02)
    for z in (z0 + (spring - z0) * 0.5, spring):
        _rod(p, face, (s0, z), (s1, z), 0.05, CLOCK_GILT, 0.02)
    _pane(p, face, s - 0.14, s + 0.14, z1 - 0.06, z1 + 0.3, MIRROR_DRESSED, 0.04)
    _ledge(p, face, s0 - 0.18, s1 + 0.18, z0 + 0.02, 0.14, 0.1, MIRROR_DRESSED)


def _mirror_pilaster(p: Painter, face: Side, s: float, z0: float, z1: float) -> None:
    """A gilt pilaster on a wall at `s` from `z0` up to `z1`: a moulded base, a fluted shaft lit
    down its left edge and a capital."""
    half = 0.2
    _pane(p, face, s - half, s + half, z0, z1, CLOCK_GILT, 0.08)
    _rod(
        p,
        face,
        (s - half + 0.04, z0 + 0.3),
        (s - half + 0.04, z1 - 0.3),
        0.06,
        CLOCK_GILT_LIGHT,
        0.09,
    )
    _rod(
        p,
        face,
        (s + half - 0.03, z0 + 0.3),
        (s + half - 0.03, z1 - 0.3),
        0.05,
        CLOCK_GILT_DARK,
        0.09,
    )
    _rod(p, face, (s, z0 + 0.4), (s, z1 - 0.4), 0.03, CLOCK_GILT_DARK, 0.09)
    _ledge(p, face, s - half - 0.08, s + half + 0.08, z0 + 0.3, 0.16, 0.3, CLOCK_GILT)
    _ledge(p, face, s - half - 0.1, s + half + 0.1, z1, 0.2, 0.32, CLOCK_GILT)


def _mirror_walls(p: Painter, f: Frame) -> tuple[Face, Face]:
    """The hall's walls: cream render on a stone plinth, a gilt pilaster between every two bays,
    a tall mirror-glazed window in each bay, and a frieze with a gilt band under a cornice."""
    u0, u1, v0, v1 = MIRROR_SHOP
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, MIRROR_SHOP, 0, MIRROR_HIGH, MIRROR_CREAM, None)
    top = MIRROR_HIGH - 0.9
    for face, width, bays in ((lit, long, 5), (side, deep, 3)):
        _pane(p, face, 0, width, 0, 0.55, MIRROR_STONE)
        _ledge(p, face, -0.04, width + 0.04, 0.55, 0.1, 0.1, MIRROR_DRESSED)
        z = 0.95
        while z < top:
            _rod(p, face, (0, z), (width, z), 0.025, shade(MIRROR_CREAM, 0.9))
            z += 0.4
        step = width / bays
        for k in range(bays):
            s = step * (k + 0.5)
            if face.lit and k == MIRROR_DOOR_BAY:
                continue
            _mirror_window(p, face, s, min(1.2, step - 0.8), 1.1, top - 0.45)
        for k in range(bays + 1):
            _mirror_pilaster(p, face, min(max(step * k, 0.2), width - 0.2), 0.55, top)
        _pane(p, face, 0, width, top, MIRROR_HIGH, MIRROR_DRESSED)
        _rod(p, face, (0, top + 0.28), (width, top + 0.28), 0.14, CLOCK_GILT, 0.02)
        _ledge(p, face, -0.18, width + 0.18, MIRROR_HIGH + 0.05, 0.3, 0.22, MIRROR_DRESSED)
    _shadow(p, lit, 0, long, MIRROR_HIGH - 0.4, MIRROR_HIGH, 0.25)
    return lit, side


def _mirror_door(p: Painter, f: Frame, face: Face, s: float) -> None:
    """The showroom door in the middle bay: gilt-panelled double doors of dark wood under a
    mirror-glazed fanlight in a gilt arch, and stone steps up to it."""
    wide, tall = 1.4, 2.7
    s0, s1 = s - wide / 2, s + wide / 2
    p.polygon(
        _clock_on(
            face, _clock_arch(s0 - 0.16, s1 + 0.16, 0.5, tall + 0.5 + wide / 2 + 0.16, False)
        ),
        face.tone(CLOCK_GILT),
    )
    _mirror_glass(p, face, _clock_arch(s0, s1, tall + 0.55, tall + 0.55 + wide / 2, False), 0.01)
    _pane(p, face, s0, s1, 0.5, tall + 0.5, MIRROR_DOOR, 0.01)
    for a, b in ((s0 + 0.1, s - 0.05), (s + 0.05, s1 - 0.1)):
        for z0, z1 in ((0.7, 1.7), (1.9, tall + 0.35)):
            _pane(p, face, a, b, z0, z1, MIRROR_DOOR, 0.02, 1.25)
            _rod(p, face, (a, z1), (b, z1), 0.04, CLOCK_GILT, 0.03)
    _rod(p, face, (s, 0.5), (s, tall + 0.5), 0.05, CLOCK_GILT, 0.03)
    _steps(p, f, face, s0 - 0.3, s1 + 0.3, 0.5, 0.9, MIRROR_DRESSED)


def _mirror_pediment(p: Painter, wall: Wall) -> None:
    """The gable as a pediment: a gilt line along its raking cornice and a round window of mirror
    glass in a gilt ring flashing the sun."""
    face = wall.face
    cs, cz = wall.width / 2, wall.base + (wall.apex - wall.base) * 0.4
    _rod(
        p,
        face,
        (0.25, wall.base + 0.12),
        (wall.width - 0.25, wall.base + 0.12),
        0.12,
        CLOCK_GILT,
        0.02,
    )
    p.polygon(_clock_on(face, _clock_ring(cs, cz, 0.78), 0.02), face.tone(CLOCK_GILT))
    _mirror_glass(p, face, _clock_ring(cs, cz, 0.62, 20), 0.03, flash=1.3)


def _mirror_dome(p: Painter, f: Frame, roof: Roof) -> None:
    """The glazed dome astride the ridge over the middle of the hall: a curb of slates cut by the
    roof, an octagonal drum of mirror-glazed lights between gilt posts, a dome of glass ribbed in
    gilt with the sky shining in it, and a gilt finial."""
    u0, u1, v0, v1 = MIRROR_SHOP
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    ridge = MIRROR_HIGH + MIRROR_RISE
    base = ridge + 0.05
    _cy_cut_box(
        p,
        f,
        (uc - 1.2, uc + 1.2, vc - 1.2, vc + 1.2),
        base,
        shade(MIRROR_SLATE, 1.1),
        roof,
        shade(MIRROR_DRESSED, 1.05),
    )

    def drum(facet: Facet, width: float) -> None:
        _mirror_glass(
            p,
            facet,
            [
                (0.12, base + 0.15),
                (width - 0.12, base + 0.15),
                (width - 0.12, base + 1.05),
                (0.12, base + 1.05),
            ],
            0.01,
        )
        _rod(p, facet, (0.04, base), (0.04, base + 1.2), 0.08, CLOCK_GILT, 0.02)

    _clock_prism(p, f, uc, vc, 1.1, base, base + 1.2, MIRROR_DRESSED, 8, drum)
    _clock_prism(p, f, uc, vc, 1.22, base + 1.2, base + 1.4, CLOCK_GILT, 8)
    _clock_dome(p, f, uc, vc, base + 1.4, 1.15, 1.35, MIRROR_DOME, rib=CLOCK_GILT)
    x, y = f.at(uc - 0.45, vc - 0.45, base + 2.3)
    p.glaze(
        [
            (x - 0.1 * M, y - 0.3 * M),
            (x + 0.05 * M, y - 0.32 * M),
            (x + 0.2 * M, y + 0.4 * M),
            (x + 0.05 * M, y + 0.42 * M),
        ],
        CY_SPARK,
        0.7,
    )
    tip = f.at(uc, vc, base + 2.75)
    _bar(p, tip, (tip[0], tip[1] - 0.9 * M), 0.08 * M, CLOCK_GILT)
    r = 0.16 * M
    p.blob(tip[0] - r, tip[1] - 1.0 * M - r, tip[0] + r, tip[1] - 1.0 * M + r, CLOCK_GILT_LIGHT)


def _mirror_framed(p: Painter, f: Frame, u: float, v: float, wide: float, high: float) -> None:
    """A tall mirror in a carved gilt frame leant against a trestle at (u, v), its glass flashing
    the sun."""
    face = Face(f, u - wide / 2, v, True)
    lean = 0.25
    frame = [face.at(0, 0), face.at(wide, 0), face.at(wide, high, -lean), face.at(0, high, -lean)]
    p.polygon(frame, CLOCK_GILT, CLOCK_GILT_DARK)
    _bar(p, face.at(0.04, 0.1), face.at(0.04, high - 0.1, -lean), 0.06 * M, CLOCK_GILT_LIGHT)
    head = [
        face.at(wide * 0.2, high, -lean),
        face.at(wide / 2, high + 0.3, -lean),
        face.at(wide * 0.8, high, -lean),
    ]
    p.polygon(head, CLOCK_GILT)
    inner = [(0.12, 0.14), (wide - 0.12, 0.14), (wide - 0.12, high - 0.14), (0.12, high - 0.14)]
    leant = Face(f, u - wide / 2, v, True)
    window = [leant.at(a, b, -lean * b / high) for a, b in inner]
    bands = 6
    for k in range(bands):
        b0, b1 = 0.14 + (high - 0.28) * k / bands, 0.14 + (high - 0.28) * (k + 1.1) / bands
        band = [leant.at(0.12, b0, -lean * b0 / high), leant.at(wide - 0.12, b0, -lean * b0 / high)]
        band += [
            leant.at(wide - 0.12, b1, -lean * b1 / high),
            leant.at(0.12, b1, -lean * b1 / high),
        ]
        piece = _clip(band, window)
        if len(piece) > 2:
            p.polygon(piece, _mirror_mix(MIRROR_SKY_LOW, MIRROR_SKY_TOP, (k + 0.5) / bands))
    p.glaze(
        [
            leant.at(0.2, 0.3),
            leant.at(0.45, 0.3),
            leant.at(wide - 0.2, high - 0.5, -lean),
            leant.at(wide - 0.45, high - 0.5, -lean),
        ],
        CY_SPARK,
        0.55,
    )
    _mirror_flash(p, *leant.at(wide * 0.35, high * 0.7, -lean * 0.7), 1.6 * M)


def mirror_maker() -> Sprite:
    """A mirror works 12 by 6 m built as a little palace of glass: a cream hall on a stone plinth
    with a gilt pilaster between every two bays, tall round-headed windows glazed with mirror
    glass that shine with the sky, a frieze with a gilt band, a slate roof with a glazed dome on an
    octagonal drum astride its ridge, and a pediment with a round mirror window flashing the sun.
    Before it a flagstone forecourt with gilt-panelled doors up steps, a gilt-framed mirror leant
    by them flashing too, a rack of plain panes catching the sky, slatted crates packed in straw,
    and two men in white aprons carrying a big pane between them."""
    rng = random.Random(2203)
    p = Painter(26, 28, (13, 18))
    U, V = 17.2, 11.0
    f = _cy_frame(U / 2, V / 2)
    u0, u1, v0, v1 = MIRROR_SHOP
    door = (MIRROR_DOOR_BAY + 0.5) * (u1 - u0) / 5
    yard = [
        (u0 - 1.6, 0.5),
        (u1 + 1.4, 0.5),
        (u1 + 1.4, v0 + 1.2),
        (u1, v0),
        (u0, v0),
        (u0 - 1.6, v0 - 0.6),
    ]
    lay_ground(p, f, yard, "flagstones", kerb=True, seed=4)
    _mirror_rack(
        p,
        f,
        lambda a, s, h: (u1 + 1.6 + s, v1 - 0.4 - a, h),
        4.4,
        [(0.25, 1.2, 2.0), (1.5, 1.3, 2.2), (2.9, 1.2, 1.9)],
        0.96,
    )
    _cy_shadow(p, f, MIRROR_SHOP, 2.4)
    lit, _ = _mirror_walls(p, f)
    _mirror_door(p, f, lit, door)
    front, back = _cy_gable(
        p,
        f,
        MIRROR_SHOP,
        MIRROR_HIGH + 0.05,
        MIRROR_RISE,
        MIRROR_SLATE,
        MIRROR_CREAM,
        rng,
        dress=lambda wall: _mirror_pediment(p, wall),
        barge=MIRROR_DRESSED,
        eave=0.3,
        verge=0.25,
    )
    _mirror_dome(p, f, Roof((front, back)))
    _mirror_framed(p, f, u0 + door + 1.7, v0 - 1.0, 1.0, 2.2)
    _mirror_crate(p, f, u1 - 0.6, v0 - 1.3, rng)
    _mirror_crate(p, f, u1 + 0.2, v0 - 0.7, rng)
    _mirror_rack(
        p,
        f,
        lambda a, s, h: (0.6 + a, 2.6 - s, h),
        3.6,
        [(0.2, 1.2, 2.0), (1.45, 1.3, 2.25)],
    )
    _mirror_carried(p, f, u0 + door - 1.6, 1.6)
    return p.sprite()


# The builder's yard.

YARD_SAND: RGB = (220, 192, 126)
YARD_BRICK: RGB = (178, 78, 56)
YARD_PINE: RGB = (204, 168, 112)
YARD_CREOSOTE: RGB = (96, 72, 52)
YARD_BOARDS: RGB = (150, 116, 80)
YARD_IRON: RGB = (150, 156, 160)
YARD_CEMENT: RGB = (208, 206, 198)
YARD_LIME: RGB = (236, 234, 226)
YARD_DOOR: RGB = (56, 92, 66)
YARD_SASH: RGB = (236, 230, 212)
# The office's ground (u0, u1, v0, v1) and the lean-to's.
YARD_OFFICE: Ground = (18.4, 25.4, 11.8, 16.6)
YARD_LEAN_TO: Ground = (1.2, 12.2, 14.8, 17.3)


def _yard_ladder(
    p: Painter,
    f: Frame,
    foot: tuple[float, float, float],
    head: tuple[float, float, float],
    spread: tuple[float, float],
    colour: RGB = YARD_PINE,
) -> None:
    """A wooden ladder from `foot` to `head` (u, v, z), its two stiles `spread` (u, v) apart, a
    rung every 0.3 m."""
    du, dv = spread[0] / 2, spread[1] / 2
    length = math.dist(foot, head)
    rungs = int(length / 0.3)
    for k in range(1, rungs):
        t = k / rungs
        mid = tuple(a + (b - a) * t for a, b in zip(foot, head, strict=True))
        _bar(
            p,
            f.at(mid[0] - du, mid[1] - dv, mid[2]),
            f.at(mid[0] + du, mid[1] + dv, mid[2]),
            0.05 * M,
            shade(colour, 0.9),
        )
    for sign, tone in ((-1, 1.0), (1, 0.82)):
        a = f.at(foot[0] + sign * du, foot[1] + sign * dv, foot[2])
        b = f.at(head[0] + sign * du, head[1] + sign * dv, head[2])
        _bar(p, a, b, 0.08 * M, shade(colour, tone))


def _yard_sack(
    p: Painter, f: Frame, u: float, v: float, z: float, colour: RGB, along: bool = True
) -> None:
    """A filled sack lying on (u, v, z), 0.75 by 0.45 m, plump and lit on top."""
    lu, lv = (0.75, 0.45) if along else (0.45, 0.75)
    _block(
        p,
        f,
        _straight(u, v, z),
        (-lu / 2, lu / 2),
        (-lv / 2, lv / 2),
        (0, 0.2),
        colour,
        shade(colour, 1.06),
        0.8,
    )
    x, y = f.at(u, v, z + 0.22)
    p.blob(x - lu * 0.4 * M, y - 0.08 * M, x + lu * 0.3 * M, y + 0.08 * M, shade(colour, 1.1))
    end = f.at(u + lu / 2, v, z + 0.1)
    p.blob(
        end[0] - 0.06 * M,
        end[1] - 0.12 * M,
        end[0] + 0.1 * M,
        end[1] + 0.08 * M,
        shade(colour, 0.8),
    )


def _yard_barrel(
    p: Painter, f: Frame, u: float, v: float, wood: RGB = (150, 104, 62), head: RGB = YARD_LIME
) -> None:
    """A cask of lime standing on (u, v), bound with iron hoops, its head white with lime."""
    _cylinder(p, f, (u, v, 0), (u, v, 0.45), 0.3, wood, r1=0.34, cap=wood, steps=14, gloss=0.12)
    _cylinder(p, f, (u, v, 0.45), (u, v, 0.9), 0.34, wood, r1=0.3, cap=head, steps=14, gloss=0.12)
    for z, r in ((0.12, 0.31), (0.78, 0.31)):
        pts = [
            f.at(u + r * math.cos(t), v + r * math.sin(t), z)
            for t in [math.pi * (-0.25 + k / 8) for k in range(9)]
        ]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.05 * M, (60, 56, 54))


def _yard_bricks(p: Painter, f: Frame, u: float, v: float, high: float, rng: random.Random) -> None:
    """A stack of red bricks 1.2 by 1 m and `high` tall on a timber pallet at (u, v): its courses
    and joints showing, each brick its own shade."""
    _block(
        p,
        f,
        _straight(u, v, 0),
        (-0.66, 0.66),
        (-0.55, 0.55),
        (0, 0.15),
        YARD_PINE,
        shade(YARD_PINE, 1.05),
    )
    for a in (-0.5, 0.0, 0.5):
        x, y = f.at(u + a, v - 0.55, 0.05)
        p.blob(x - 0.1 * M, y - 0.05 * M, x + 0.1 * M, y + 0.04 * M, (60, 50, 40))
    ground = (u - 0.6, u + 0.6, v - 0.5, v + 0.5)
    lit, side = _hall(p, f, ground, 0.15, 0.15 + high, YARD_BRICK, shade(YARD_BRICK, 1.12))
    for face, width in ((lit, 1.2), (side, 1.0)):
        z, row = 0.15, 0
        while z + 0.15 <= 0.15 + high + 1e-6:
            s = 0.0 if row % 2 else 0.12
            while s < width - 0.05:
                if rng.random() < 0.45:
                    _pane(
                        p,
                        face,
                        s + 0.02,
                        min(s + 0.22, width),
                        z + 0.02,
                        z + 0.13,
                        YARD_BRICK,
                        k=rng.choice((0.86, 0.92, 1.08, 1.14)),
                    )
                _rod(p, face, (s, z), (s, z + 0.15), 0.025, shade(YARD_BRICK, 0.72))
                s += 0.24
            _rod(p, face, (0, z + 0.15), (width, z + 0.15), 0.03, shade(YARD_BRICK, 0.7))
            z, row = z + 0.15, row + 1
    top = 0.15 + high
    for k in range(1, 5):
        uu = u - 0.6 + 0.24 * k
        _bar(p, f.at(uu, v - 0.5, top), f.at(uu, v + 0.5, top), 0.025 * M, shade(YARD_BRICK, 0.9))


def _yard_heap(
    p: Painter, f: Frame, u: float, v: float, r: float, high: float, colour: RGB, rng: random.Random
) -> None:
    """A heap of sand `r` metres round and `high` tall on (u, v), lit on its left, grains of it
    scattered round its foot."""
    x, y = f.at(u, v)
    p.blob(
        x - r * M * 1.15, y - r * M * 0.5, x + r * M * 1.25, y + r * M * 0.62, shade(colour, 0.8)
    )
    peak = (x - 0.1 * r * M, y - high * M)
    rim = [
        (x + r * M * math.cos(t), y + r * M * 0.5 * math.sin(t))
        for t in [math.pi * k / 10 for k in range(11)]
    ]
    p.polygon([rim[0], *rim, peak], shade(colour, 0.86))
    lit = [pt for pt in rim if pt[0] <= x + 0.2 * r * M]
    p.polygon([*lit, peak], colour)
    p.polygon(
        [(x - r * M * 0.7, y + r * M * 0.1), peak, (x - r * M * 0.1, y + r * M * 0.2)],
        shade(colour, 1.08),
    )
    for _ in range(14):
        gx = x + rng.uniform(-1.3, 1.4) * r * M
        gy = y + rng.uniform(-0.2, 0.7) * r * M
        p.blob(
            gx - 0.05 * M,
            gy - 0.03 * M,
            gx + 0.05 * M,
            gy + 0.03 * M,
            shade(colour, rng.choice((0.85, 1.05))),
        )


def _yard_shovel(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A shovel stuck in a heap at (u, v, z), its handle leaning back."""
    blade = f.at(u, v, z)
    grip = f.at(u - 0.3, v + 0.25, z + 1.1)
    _bar(p, blade, grip, 0.06 * M, (150, 112, 72))
    _bar(p, (grip[0] - 0.1 * M, grip[1]), (grip[0] + 0.1 * M, grip[1]), 0.06 * M, (120, 90, 60))
    p.polygon(
        [
            (blade[0] - 0.12 * M, blade[1]),
            (blade[0] + 0.12 * M, blade[1]),
            (blade[0] + 0.1 * M, blade[1] + 0.25 * M),
            (blade[0] - 0.1 * M, blade[1] + 0.25 * M),
        ],
        (92, 96, 100),
    )


def _yard_office(p: Painter, f: Frame, rng: random.Random) -> None:
    """The builder's office: a two-storey house of red brick on a blue-brick plinth under slates,
    a long sign board across its front between its floors, sash windows with stone sills, a green
    door under a fanlight up a step, a chimney smoking at its end and a ladder leant against it."""
    u0, u1, v0, v1 = YARD_OFFICE
    long, deep = u1 - u0, v1 - v0
    high, rise = 5.6, 2.2
    _cy_shadow(p, f, YARD_OFFICE, 3.0)
    lit, side = _hall(p, f, YARD_OFFICE, 0, high, YARD_BRICK, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.45, (70, 72, 84))
        z = 0.45
        while z < high - 0.1:
            _rod(p, face, (0, z), (width, z), 0.025, shade(YARD_BRICK, 0.8))
            z += 0.3
        _ledge(p, face, -0.04, width + 0.04, 2.9, 0.1, 0.16, YARD_LIME)
    _shadow(p, lit, 0, long, high - 0.4, high, 0.3)
    glass = (80, 104, 126)
    for s in (1.2, 5.8):
        _casement(p, lit, s, 0.9, 2.3, 1.1, YARD_BRICK, YARD_SASH, glass=glass, bars="sash")
    for s in (1.2, 3.5, 5.8):
        _casement(p, lit, s, 3.7, 5.1, 1.0, YARD_BRICK, YARD_SASH, glass=glass, bars="sash")
    for z0, z1 in ((0.9, 2.3), (3.7, 5.1)):
        _casement(p, side, deep / 2, z0, z1, 1.0, YARD_BRICK, YARD_SASH, glass=glass, bars="sash")
    door = 3.5
    _pane(p, lit, door - 0.6, door + 0.6, 0.0, 2.75, YARD_LIME)
    _pane(p, lit, door - 0.5, door + 0.5, 0.0, 2.2, YARD_DOOR)
    _cy_glazing(p, lit, door - 0.5, door + 0.5, 2.25, 2.65, glass, YARD_SASH, 3, 1, 0.05)
    for z0, z1 in ((0.2, 1.0), (1.15, 2.0)):
        _pane(p, lit, door - 0.38, door + 0.38, z0, z1, YARD_DOOR, 0.01, 0.82)
    _hall(p, f, (u0 + door - 0.7, u0 + door + 0.7, v0 - 0.5, v0), 0, 0.22, YARD_LIME, YARD_LIME)
    _yard_sign(p, lit, 0.3, long - 0.3, 3.0, 3.62)
    front, back = _cy_gable(
        p, f, YARD_OFFICE, high, rise, (78, 84, 98), YARD_BRICK, rng, eave=0.35, verge=0.25
    )
    roof = Roof((front, back))
    stack = (u0 + 0.6, u0 + 1.4, v0 + deep / 2 - 0.4, v0 + deep / 2 + 0.4)
    _cy_cut_box(p, f, stack, high + rise + 0.9, YARD_BRICK, roof, shade(YARD_BRICK, 0.7))
    for du in (0.2, 0.55):
        _cylinder(
            p,
            f,
            (stack[0] + du, stack[2] + 0.4, high + rise + 0.9),
            (stack[0] + du, stack[2] + 0.4, high + rise + 1.3),
            0.11,
            (186, 100, 62),
            cap=(52, 40, 36),
            steps=10,
        )
    x, y = f.at(stack[0] + 0.55, stack[2] + 0.4, high + rise + 1.5)
    p.soft(
        [
            (x - 0.3 * M, y - 0.4 * M, x + 0.4 * M, y + 0.2 * M),
            (x + 0.2 * M, y - 1.3 * M, x + 1.2 * M, y - 0.4 * M),
            (x + 0.9 * M, y - 2.2 * M, x + 2.1 * M, y - 1.2 * M),
        ],
        (232, 232, 234),
        0.7,
        0.25,
    )
    _yard_ladder(p, f, (u1 + 1.3, v0 + 3.2, 0), (u1 + 0.08, v0 + 3.35, high + 0.3), (0, 0.45))


def _yard_lean_to(p: Painter, f: Frame, rng: random.Random) -> None:
    """A lean-to of boards against the back fence under a pent roof of corrugated iron on posts,
    sheltering cement in sacks stacked on pallets, casks of lime and sawn planks, its end boarded
    up and a ladder hung along its front."""
    u0, u1, v0, v1 = YARD_LEAN_TO
    back_high, front_high = 3.3, 2.75
    back = Face(f, u0, v1, True)
    _pane(p, back, 0, u1 - u0, 0, back_high, shade(YARD_CREOSOTE, 1.1))
    s = 0.0
    while s < u1 - u0:
        _rod(p, back, (s, 0), (s, back_high), 0.03, shade(YARD_CREOSOTE, 0.75))
        s += 0.2
    _shadow(p, back, 0, u1 - u0, 0, back_high, 0.45)
    for k in range(3):
        for j in range(4 - k):
            _yard_sack(p, f, u0 + 1.0 + 0.78 * j + 0.39 * k, v1 - 0.6, 0.15 + 0.22 * k, YARD_CEMENT)
    _block(p, f, _straight(u0 + 2.6, v1 - 1.6, 0), (-1.7, 1.7), (-0.45, 0.45), (0, 0.15), YARD_PINE)
    for k in range(3):
        for j in range(4 - k):
            _yard_sack(
                p,
                f,
                u0 + 1.4 + 0.78 * j + 0.39 * k,
                v1 - 1.6,
                0.15 + 0.22 * k,
                shade(YARD_CEMENT, 0.96 + 0.03 * (j % 2)),
            )
    for k in range(4):
        _yard_barrel(p, f, u0 + 5.6 + 0.75 * k, v1 - 0.6 - 0.5 * (k % 2))
    for k in range(5):
        _block(
            p,
            f,
            _straight(u0 + 9.2, v1 - 1.0, 0.12 * k),
            (-1.4, 1.4),
            (-0.6, 0.6),
            (0, 0.12),
            shade(YARD_PINE, 1 - 0.04 * (k % 2)),
            shade(YARD_PINE, 1.08),
            0.75,
        )
    k = (back_high - front_high) / (v1 - v0)
    for su in (u0 + 0.15, u0 + 3.8, u0 + 7.4, u1 - 0.15):
        _block(
            p,
            f,
            _straight(su, v0 + 0.12, 0),
            (-0.1, 0.1),
            (-0.1, 0.1),
            (0, front_high),
            YARD_BOARDS,
            None,
            0.7,
        )
    end = Face(f, u1, v0, False)
    p.polygon(
        [end.at(0, 0), end.at(v1 - v0, 0), end.at(v1 - v0, back_high), end.at(0, front_high)],
        end.tone(YARD_CREOSOTE),
    )
    s = 0.2
    while s < v1 - v0:
        _rod(p, end, (s, 0), (s, front_high + k * s - 0.04), 0.03, shade(YARD_CREOSOTE, 0.75))
        s += 0.2
    _rod(
        p,
        Face(f, u0, v0, True),
        (0, front_high - 0.1),
        (u1 - u0, front_high - 0.1),
        0.2,
        YARD_BOARDS,
    )
    eave = 0.35
    roof = Slope(
        (u0 - 0.15, v0 - eave, front_high - eave * k),
        (1, 0),
        (0, 1),
        k,
        u1 - u0 + 0.3,
        ((0, v1 - v0 + eave), (u1 - u0 + 0.3, v1 - v0 + eave)),
    )
    _roof_plane(p, f, roof, YARD_IRON, "seam", rng)
    a = roof.spot
    s = 0.1
    while s < u1 - u0 + 0.3:
        _bar(
            p,
            f.spot(a(s, 0.02)),
            f.spot(a(s, v1 - v0 + eave - 0.02)),
            0.03 * M,
            shade(YARD_IRON, 1.12),
        )
        s += 0.26
    _bar(p, f.spot(a(0, 0)), f.spot(a(u1 - u0 + 0.3, 0)), 0.1 * M, shade(YARD_IRON, 0.7))
    for patch in ((2.0, 3.4), (7.4, 8.2)):
        corners = [(patch[0], 0.1), (patch[1], 0.1), (patch[1], v1 - v0), (patch[0], v1 - v0)]
        p.glaze([f.spot(a(*c)) for c in corners], (150, 86, 50), 0.25)
    for z in (0.95, 1.5):
        _yard_hung_ladder(p, f, u0 + 4.1, u0 + 7.2, v0 + 0.02, z)


def _yard_hung_ladder(p: Painter, f: Frame, u0: float, u1: float, v: float, z: float) -> None:
    """A ladder hung flat along a wall from `u0` to `u1` at v, its lower stile `z` up and its
    rungs running up to its upper stile 0.45 m over it."""
    face = Face(f, u0, v, True)
    long = u1 - u0
    for zz, tone in ((z, 1.0), (z + 0.45, 0.92)):
        _rod(p, face, (0, zz), (long, zz), 0.08, shade(YARD_PINE, tone), 0.12)
    s = 0.15
    while s < long:
        _rod(p, face, (s, z), (s, z + 0.45), 0.05, shade(YARD_PINE, 0.85), 0.12)
        s += 0.3


def _yard_barrow(p: Painter, f: Frame, u: float, v: float, load: RGB) -> None:
    """A wooden wheelbarrow at (u, v), its wheel to the front along u, heaped with `load`."""
    wood = (142, 102, 64)
    _cy_wheel(p, f, u + 0.75, v, 0.26, shade(wood, 0.9), 6)
    for side in (-0.28, 0.28):
        _bar(
            p,
            f.at(u + 0.75, v + side * 0.4, 0.26),
            f.at(u - 0.95, v + side, 0.62),
            0.07 * M,
            shade(wood, 0.85 if side > 0 else 1.0),
        )
        _bar(
            p,
            f.at(u - 0.3, v + side, 0.0),
            f.at(u - 0.3, v + side, 0.4),
            0.06 * M,
            shade(wood, 0.7),
        )
    near = [
        (u + 0.55, v - 0.3, 0.32),
        (u - 0.45, v - 0.36, 0.38),
        (u - 0.45, v - 0.36, 0.72),
        (u + 0.62, v - 0.3, 0.68),
    ]
    p.polygon([f.at(*q) for q in near], wood)
    tray = [
        (u - 0.45, v - 0.36, 0.72),
        (u + 0.62, v - 0.3, 0.68),
        (u + 0.62, v + 0.3, 0.68),
        (u - 0.45, v + 0.36, 0.72),
    ]
    p.polygon([f.at(*q) for q in tray], shade(wood, 0.6))
    for k in range(5):
        bu = u - 0.3 + 0.2 * k
        _block(
            p,
            f,
            _straight(bu, v - 0.12 + 0.24 * (k % 2), 0.66 + 0.05 * (k % 2)),
            (-0.11, 0.11),
            (-0.06, 0.06),
            (0, 0.07),
            load,
            shade(load, 1.1),
            0.75,
        )
    for k in range(3):
        bu = u - 0.1 + 0.22 * k
        _block(
            p,
            f,
            _straight(bu, v + 0.06, 0.78),
            (-0.11, 0.11),
            (-0.06, 0.06),
            (0, 0.07),
            shade(load, 0.94),
            shade(load, 1.1),
            0.75,
        )


def _yard_hod(p: Painter, f: Frame, u: float, v: float) -> None:
    """A labourer carrying a hod of bricks on his shoulder at (u, v)."""
    _cy_person(
        p,
        f,
        u,
        v,
        (118, 108, 92),
        sleeves=(226, 220, 204),
        legs=(84, 72, 60),
        hands=((0.22, 1.5), (-0.3, 0.86)),
        facing=1,
    )
    x, y = f.at(u, v)
    pole_foot = (x + 0.5 * M, y - 0.6 * M)
    shoulder = (x + 0.15 * M, y - 1.5 * M)
    _bar(p, pole_foot, shoulder, 0.06 * M, (150, 112, 72))
    hod = [
        (x - 0.25 * M, y - 1.45 * M),
        (x + 0.35 * M, y - 1.75 * M),
        (x + 0.45 * M, y - 1.55 * M),
        (x - 0.1 * M, y - 1.3 * M),
    ]
    p.polygon(hod, (130, 96, 64))
    for k in range(3):
        bx, by = x - 0.15 * M + 0.18 * k * M, y - 1.58 * M - 0.09 * k * M
        p.polygon(
            [
                (bx, by),
                (bx + 0.16 * M, by - 0.08 * M),
                (bx + 0.16 * M, by - 0.17 * M),
                (bx, by - 0.09 * M),
            ],
            YARD_BRICK,
        )


def _yard_mortar(p: Painter, f: Frame, u: float, v: float) -> None:
    """A mortar box of boards on (u, v) with grey mortar in it and a larry leant across it."""
    wood = (130, 98, 66)
    _block(p, f, _straight(u, v, 0), (-0.8, 0.8), (-0.45, 0.45), (0, 0.32), wood, None, 0.75)
    p.polygon(
        [
            f.at(u - 0.72, v - 0.37, 0.28),
            f.at(u + 0.72, v - 0.37, 0.28),
            f.at(u + 0.72, v + 0.37, 0.28),
            f.at(u - 0.72, v + 0.37, 0.28),
        ],
        (150, 150, 146),
    )
    p.blob(*f.at(u - 0.4, v + 0.1, 0.36), *f.at(u + 0.3, v - 0.2, 0.26), (172, 172, 166))
    _bar(p, f.at(u + 0.2, v, 0.3), f.at(u + 1.3, v - 0.5, 1.2), 0.06 * M, (150, 112, 72))


def _yard_slates(p: Painter, f: Frame, u: float, v: float) -> None:
    """Roofing slates stacked on edge in rows on a pallet at (u, v), blue-grey."""
    slate = (84, 92, 108)
    _block(
        p,
        f,
        _straight(u, v, 0),
        (-0.65, 0.65),
        (-0.5, 0.5),
        (0, 0.14),
        YARD_PINE,
        shade(YARD_PINE, 1.05),
    )
    for k in range(4):
        _block(
            p,
            f,
            _straight(u, v + 0.36 - 0.24 * k, 0.14),
            (-0.6, 0.6),
            (-0.1, 0.1),
            (0, 0.62),
            shade(slate, 1 + 0.05 * (k % 2)),
            shade(slate, 1.25),
            0.7,
        )


def _yard_sign(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """The builder's name board across a wall from `s0` to `s1`: dark green boards in a moulded
    cream frame and the name painted on it in cream capitals, which read from afar as two words."""
    _pane(p, face, s0 - 0.1, s1 + 0.1, z0 - 0.08, z1 + 0.1, YARD_SASH, 0.06)
    _pane(p, face, s0, s1, z0, z1, (34, 76, 54), 0.08)
    letters = random.Random(31)
    h0, h1 = z0 + (z1 - z0) * 0.24, z1 - (z1 - z0) * 0.24
    mid = (h0 + h1) / 2
    wide, gap = 0.22, 0.1
    words = (6, 3, 4)
    span = sum(words) * (wide + gap) + (len(words) - 1) * 0.25
    s = (s0 + s1 - span) / 2
    for count in words:
        for _ in range(count):
            _pane(p, face, s, s + wide, h0, h1, YARD_SASH, 0.1)
            notch = letters.choice(
                ((h0, mid - 0.03), (mid + 0.03, h1), None, (mid - 0.04, mid + 0.04))
            )
            if notch is not None:
                side = letters.choice((0.0, wide * 0.45))
                _pane(p, face, s + side, s + side + wide * 0.55, *notch, (34, 76, 54), 0.11)
            s += wide + gap
        s += 0.25


def _yard_planks(p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random) -> None:
    """A stack of sawn planks `long` metres along v at (u, v) on bearers, laid in layers with
    sticks between them to dry, their ends pale and fresh-cut."""
    pine = YARD_PINE
    for side in (0.2, long - 0.2):
        _block(
            p, f, _straight(u, v + side, 0), (-0.75, 0.75), (-0.08, 0.08), (0, 0.18), YARD_CREOSOTE
        )
    z = 0.18
    for layer in range(6):
        for k in range(5):
            a = -0.7 + 0.28 * k
            tone = rng.choice((0.92, 1.0, 1.06))
            _block(
                p,
                f,
                _straight(u + a + 0.14, v, z),
                (-0.13, 0.13),
                (-long, 0),
                (0, 0.06),
                shade(pine, tone),
                shade(pine, tone * 1.1),
                0.8,
            )
        z += 0.06
        if layer < 5:
            for side in (0.3, long / 2, long - 0.3):
                _block(
                    p,
                    f,
                    _straight(u, v + side, z),
                    (-0.75, 0.75),
                    (-0.03, 0.03),
                    (0, 0.04),
                    shade(pine, 0.7),
                )
            z += 0.04


def _yard_mixer(p: Painter, f: Frame, u: float, v: float) -> None:
    """A concrete mixer of about 1910 at (u, v), along u: an iron chassis on four spoked wheels, a
    little engine under a hood at its back, a tilted drum painted red with a band of blades round
    its waist and its mouth open to the front, a chute under it and a skip on its frame."""
    iron = (52, 60, 56)
    red = (190, 70, 42)
    _cy_wheel(p, f, u - 1.1, v + 0.7, 0.42, shade(iron, 0.9), 8)
    _cy_wheel(p, f, u + 1.1, v + 0.7, 0.42, shade(iron, 0.9), 8)
    _block(p, f, _straight(u, v, 0.45), (-1.6, 1.6), (-0.6, 0.6), (0, 0.16), iron, shade(iron, 1.2))
    _block(
        p,
        f,
        _straight(u + 1.1, v, 0.61),
        (-0.55, 0.55),
        (-0.5, 0.5),
        (0, 0.9),
        (54, 92, 66),
        (70, 112, 82),
    )
    _cylinder(p, f, (u + 1.25, v + 0.2, 1.5), (u + 1.25, v + 0.2, 2.1), 0.07, (40, 40, 44), steps=8)
    for side in (-0.45, 0.45):
        _bar(p, f.at(u - 0.4, v - side, 0.61), f.at(u - 0.4, v - side, 1.55), 0.12 * M, iron)
    _cylinder(
        p, f, (u + 0.2, v, 1.75), (u - 0.45, v, 1.85), 0.65, red, r1=0.78, steps=16, gloss=0.18
    )
    _cylinder(
        p,
        f,
        (u - 0.45, v, 1.85),
        (u - 1.2, v, 2.15),
        0.78,
        red,
        r1=0.38,
        cap=(40, 34, 30),
        steps=16,
        gloss=0.18,
    )
    _cylinder(p, f, (u - 0.4, v, 1.84), (u - 0.52, v, 1.87), 0.82, (140, 140, 132), steps=16)
    _bar(p, f.at(u - 1.3, v - 0.1, 1.5), f.at(u - 2.0, v - 0.4, 0.75), 0.3 * M, shade(iron, 1.3))
    _block(
        p,
        f,
        _straight(u + 0.5, v - 0.9, 0.61),
        (-0.5, 0.5),
        (-0.3, 0.3),
        (0, 0.5),
        shade(iron, 1.2),
        YARD_SAND,
    )
    _cy_wheel(p, f, u - 1.1, v - 0.7, 0.42, iron, 8)
    _cy_wheel(p, f, u + 1.1, v - 0.7, 0.42, iron, 8)


def _yard_steam_shovel(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A steam shovel at work at (u, v), its boom reaching out along -u: two crawler tracks, a
    turntable, a house of green-painted iron with a curved roof, its boiler stack smoking at the
    back, an A-frame, a riveted boom of red iron with a sheave at its head, the dipper stick
    running down from it to a toothed bucket biting into the ground, and the hoist rope."""
    iron = (40, 40, 44)
    green = (52, 86, 64)
    rust = (150, 62, 40)
    for side in (-1.1, 1.1):
        at = _straight(u, v + side, 0)
        _block(p, f, at, (-2.6, 2.6), (-0.45, 0.45), (0, 0.95), iron, shade(iron, 1.3))
        if side < 0:
            face = Face(f, u - 2.6, v + side - 0.45, True)
            for k in range(14):
                s = 0.2 + 0.37 * k
                _rod(p, face, (s, 0.08), (s, 0.87), 0.12, shade(iron, 1.5))
            for s in (0.55, 2.6, 4.65):
                x, y = face.at(s, 0.48)
                p.blob(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, shade(iron, 1.8))
    _cylinder(p, f, (u + 0.3, v, 0.95), (u + 0.3, v, 1.35), 1.5, shade(iron, 1.4), steps=16)
    house = _straight(u + 0.6, v, 1.35)
    _block(p, f, house, (-1.6, 2.6), (-1.4, 1.4), (0, 3.0), green, shade(green, 1.15))
    side = Face(f, u - 1.0, v - 1.4, True)
    for s, w in ((0.5, 0.9), (2.0, 1.1)):
        _pane(p, side, s, s + w, 2.6, 3.7, (30, 32, 36))
        _pane(p, side, s + 0.08, s + w - 0.08, 2.68, 3.62, (84, 110, 132), 0.01)
    _pane(p, side, 0.0, 4.2, 1.35, 1.6, rust, 0.01)
    _rod(p, side, (0.0, 4.32), (4.2, 4.32), 0.1, (30, 30, 34), 0.02)
    roof = [
        (u - 1.15, v - 1.55, 4.35),
        (u + 3.35, v - 1.55, 4.35),
        (u + 3.35, v, 4.9),
        (u - 1.15, v, 4.9),
    ]
    p.polygon([f.at(*q) for q in roof], shade(green, 0.75))
    back = [
        (u - 1.15, v, 4.9),
        (u + 3.35, v, 4.9),
        (u + 3.35, v + 1.55, 4.35),
        (u - 1.15, v + 1.55, 4.35),
    ]
    p.polygon([f.at(*q) for q in back], shade(green, 0.6))
    _cylinder(
        p, f, (u + 2.4, v + 0.2, 4.6), (u + 2.4, v + 0.2, 7.0), 0.28, iron, steps=12, gloss=0.2
    )
    _cylinder(
        p,
        f,
        (u + 2.4, v + 0.2, 7.0),
        (u + 2.4, v + 0.2, 7.25),
        0.38,
        iron,
        r1=0.3,
        cap=(20, 20, 22),
        steps=12,
    )
    x, y = f.at(u + 2.4, v + 0.2, 7.6)
    p.soft(
        [
            (x - 0.5 * M, y - 0.7 * M, x + 0.6 * M, y + 0.3 * M),
            (x + 0.2 * M, y - 2.0 * M, x + 1.6 * M, y - 0.6 * M),
            (x + 1.0 * M, y - 3.4 * M, x + 2.8 * M, y - 1.8 * M),
        ],
        (238, 238, 240),
        0.8,
        0.3,
    )
    foot = (u - 1.0, v, 2.2)
    head = (u - 8.0, v, 8.4)
    for dv, tone in ((0.3, 0.7), (-0.3, 1.0)):
        a = (foot[0], foot[1] + dv, foot[2])
        b = (head[0], head[1] + dv * 0.6, head[2])
        _bar(p, f.at(*a), f.at(*b), 0.45 * M, shade(rust, tone))
    for k in range(1, 9):
        t = k / 9
        q = (foot[0] + (head[0] - foot[0]) * t, foot[1] - 0.3, foot[2] + (head[2] - foot[2]) * t)
        x, y = f.at(*q)
        p.blob(x - 0.06 * M, y - 0.06 * M, x + 0.06 * M, y + 0.06 * M, shade(rust, 1.35))
    frame_top = (u + 0.6, v, 6.6)
    _bar(p, f.at(u - 0.6, v - 1.2, 4.3), f.at(*frame_top), 0.12 * M, iron)
    _bar(p, f.at(u + 1.8, v - 1.2, 4.3), f.at(*frame_top), 0.12 * M, iron)
    _bar(p, f.at(*frame_top), f.at(*head), 0.06 * M, (70, 66, 60))
    _bar(p, f.at(*frame_top), f.at(head[0] + 0.4, head[1], head[2] - 0.2), 0.06 * M, (70, 66, 60))
    x, y = f.at(*head)
    p.blob(x - 0.4 * M, y - 0.4 * M, x + 0.4 * M, y + 0.4 * M, shade(iron, 1.3))
    pivot = (u - 4.6, v - 0.45, 5.4)
    bucket = (u - 6.6, v - 0.45, 0.9)
    _bar(p, f.at(*pivot), f.at(*bucket), 0.34 * M, shade(iron, 1.6))
    _bar(p, f.at(*head), f.at(bucket[0] - 0.3, bucket[1], bucket[2] + 0.9), 0.06 * M, (70, 66, 60))
    _block(
        p,
        f,
        _straight(bucket[0] - 0.4, bucket[1], bucket[2] - 0.8),
        (-0.75, 0.75),
        (-0.7, 0.7),
        (0, 1.3),
        shade(iron, 1.5),
        (110, 90, 66),
    )
    edge = Face(f, bucket[0] - 1.15, bucket[1] - 0.7, True)
    for k in range(5):
        s = 0.15 + 0.3 * k
        p.polygon(
            [edge.at(s, 0.1), edge.at(s + 0.18, 0.1), edge.at(s + 0.09, -0.15)], (190, 190, 186)
        )
    for _ in range(6):
        du, dv = rng.uniform(-1.6, 0.8), rng.uniform(-1.0, 1.0)
        x, y = f.at(bucket[0] + du, bucket[1] + dv, 0.05)
        p.blob(x - 0.2 * M, y - 0.12 * M, x + 0.2 * M, y + 0.12 * M, (104, 84, 60))


def _yard_poles(p: Painter, f: Frame, rng: random.Random) -> None:
    """Scaffold poles stood in a row against the lean-to's boarded end, a few ropes and putlogs
    hung on them, and a bundle more lying at their feet."""
    _, u1, v0, v1 = YARD_LEAN_TO
    pole = (176, 140, 96)
    for k in range(7):
        v = v0 + 0.25 + (v1 - v0 - 0.5) * k / 6
        top = 5.6 + rng.uniform(-0.5, 0.5)
        tone = rng.choice((0.9, 1.0, 1.08))
        _bar(p, f.at(u1 + 1.0, v, 0), f.at(u1 + 0.15, v + 0.1, top), 0.16 * M, shade(pole, tone))
    for k in range(5):
        a = u1 + 1.6 + 0.18 * k
        _bar(
            p, f.at(a, v0 - 0.4, 0.1), f.at(a, v1 + 0.4, 0.1), 0.15 * M, shade(pole, 0.9 + 0.04 * k)
        )
    _bar(
        p, f.at(u1 + 0.6, v0 + 0.6, 2.4), f.at(u1 + 0.55, v0 + 1.6, 2.6), 0.08 * M, (176, 150, 106)
    )


def builders_yard() -> Sprite:
    """A builder's yard 27 by 18 m: a two-storey office of red brick with the builder's name on a
    long board across its front and the foreman at its door; a lean-to of corrugated iron on posts
    over cement in sacks, casks of lime and planks; a steam shovel digging out a foundation, its
    stack smoking and its bucket biting into the earth beside a heap of spoil; a red drum concrete
    mixer by heaps of sand and gravel, a labourer shovelling sand into it; neat cubes of red
    bricks stacked on pallets in rows, a pallet of slates, stacks of sawn planks and scaffold poles
    stood against the lean-to; a labourer wheeling a barrow of bricks and another carrying a hod,
    all on trodden earth and gravel."""
    rng = random.Random(907)
    p = Painter(44, 38, (22, 24))
    U, V = 27.0, 18.0
    f = _cy_frame(U / 2, V / 2)
    lay_ground(
        p,
        f,
        [(0.8, 0.8), (U - 0.8, 0.6), (U - 0.4, 5.0), (U - 1.0, V - 2.4), (U - 5.0, V - 0.6)]
        + [(8.0, V - 0.8), (0.8, V - 1.4), (0.4, 8.0)],
        "earth",
        fray=1.2,
        seed=5,
    )
    lay_ground(
        p, f, [(16.8, 10.2), (U - 0.6, 10.0), (U - 1.2, V - 0.8), (16.6, V - 0.6)], "gravel", seed=6
    )
    lay_ground(p, f, _cy_oval(7.4, 8.0, 3.4, 2.6), "mud", seed=8)
    lay_ground(p, f, _cy_oval(23.0, 4.0, 3.2, 3.0), "sand", seed=7)
    _yard_lean_to(p, f, rng)
    _yard_poles(p, f, rng)
    _yard_office(p, f, rng)
    _cy_person(
        p,
        f,
        YARD_OFFICE[0] + 4.6,
        YARD_OFFICE[2] - 0.9,
        (52, 54, 62),
        legs=(52, 54, 62),
        hat="bowler",
        hat_colour=(40, 38, 40),
        hands=((-0.3, 0.86), (0.2, 1.0)),
        facing=1,
    )
    for k, pu in enumerate((1.4, 3.0)):
        _yard_planks(p, f, pu, 8.6 + 0.5 * k, 5.4, rng)
    _yard_heap(p, f, 5.4, 12.0, 1.8, 1.3, (118, 96, 70), rng)
    _yard_steam_shovel(p, f, 13.6, 8.6, rng)
    _yard_heap(p, f, 24.0, 7.4, 1.9, 1.5, (150, 146, 136), rng)
    _yard_heap(p, f, 23.8, 3.2, 2.2, 1.7, YARD_SAND, rng)
    _yard_shovel(p, f, 22.6, 3.4, 1.0)
    for k in range(3):
        for j in range(3 - k):
            _yard_sack(p, f, 17.4 + 0.78 * j + 0.39 * k, 6.2, 0.15 + 0.22 * k, YARD_CEMENT)
    _block(p, f, _straight(18.2, 6.2, 0), (-1.3, 1.3), (-0.45, 0.45), (0, 0.15), YARD_PINE)
    _yard_mixer(p, f, 19.4, 3.0)
    _cy_person(
        p,
        f,
        21.8,
        1.8,
        (110, 96, 78),
        sleeves=(230, 224, 210),
        legs=(70, 62, 56),
        hands=((0.4, 0.5), (0.6, 0.9)),
        facing=-1,
    )
    for bu in (1.8, 3.4, 5.0, 6.6):
        for bv in (1.8, 3.4):
            _yard_bricks(p, f, bu, bv, 1.05 if (bu + bv) % 3 else 0.8, rng)
    _yard_slates(p, f, 8.4, 2.2)
    _yard_barrow(p, f, 11.2, 2.6, YARD_BRICK)
    _cy_person(
        p,
        f,
        9.9,
        2.6,
        (110, 96, 78),
        sleeves=(230, 224, 210),
        legs=(70, 62, 56),
        hands=((0.32, 0.72), (0.42, 0.68)),
        facing=1,
    )
    _yard_hod(p, f, 13.4, 3.6)
    _yard_mortar(p, f, 15.4, 2.2)
    return p.sprite()
