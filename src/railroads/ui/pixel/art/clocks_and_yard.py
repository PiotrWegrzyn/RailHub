"""The clock maker, the mirror maker and the builder's yard, built like models on a layout and
measured in metres by the house (parts.METRE).

The clock maker is a watchmaker's workshop: a narrow two-storey house of honey stone with a top
shop of walnut boards over it, lit by one long row of windows for the fine work, its shop window
glinting with brass, and on its gable a little wooden bell-cote with a turret clock under a green
copper cap. A longcase clock stands strapped on a handcart at its door.

The mirror maker is a silvering workshop rendered in silver grey under a zinc roof, a louvred
vent on its ridge and tall windows framed in pale blue; panes of mirror glass lean in racks in its
yard, catching the sky in bright cool reflections, and two men carry a big pane across it.

The builder's yard is a contractor's yard behind a board fence: a weatherboarded office, a lean-to
of cement sacks and lime barrels, stacks of red bricks on pallets, crates of glass, scaffold poles
standing and lying on trestles, ladders, a sand heap, a handcart and a timber derrick hoisting a
pallet of bricks, with workmen at the winch, the barrow and the hod."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

from railroads.ui.pixel.art.arms_and_rails import _block, _cylinder, _face, _straight
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _boarding,
    _caps,
    _casement,
    _fence,
    _gutter,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type Ground = tuple[float, float, float, float]

CY_SKIN: RGB = (226, 184, 152)
CY_SPARK: RGB = (255, 255, 255)


def _cy_frame(u: float, v: float) -> Frame:
    """The frame whose ground point (u, v) falls on the sprite's anchor."""
    return Frame(-(u + v) * M, -(u - v) * M / 2)


def _cy_ground(p: Painter, f: Frame, corners: list[tuple[float, float]], colour: RGB) -> None:
    """A flat patch of ground through `corners` (u, v)."""
    p.polygon([f.at(u, v) for u, v in corners], colour)


def _cy_soft(
    p: Painter, f: Frame, spots: list[tuple[float, float, float]], colour: RGB, alpha: float
) -> None:
    """Soft patches of `colour` over the ground, one round each (u, v, reach)."""
    blobs = []
    for u, v, r in spots:
        x, y = f.at(u, v)
        blobs.append((x - r * M, y - r * M / 2, x + r * M, y + r * M / 2))
    p.soft(blobs, colour, alpha, 0.5 * M)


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
CLOCK_WALNUT: RGB = (108, 72, 46)
CLOCK_DARK_WALNUT: RGB = (78, 50, 34)
CLOCK_BRASS: RGB = (218, 176, 82)
CLOCK_DIAL: RGB = (248, 246, 236)
CLOCK_HANDS: RGB = (30, 28, 30)
CLOCK_SLATE: RGB = (80, 86, 100)
CLOCK_COPPER: RGB = (98, 150, 132)
CLOCK_GLASS: RGB = (92, 120, 146)
CLOCK_SASH: RGB = (236, 228, 204)
CLOCK_GREEN: RGB = (40, 90, 60)
CLOCK_FLOWERS: tuple[RGB, ...] = ((218, 44, 52), (240, 176, 48), (232, 128, 184), (246, 244, 236))

# The workshop's ground (u0, u1, v0, v1), its walls' height, the roof's rise and where the upper
# floor begins.
CLOCK_SHOP: Ground = (3.2, 15.8, 4.0, 10.0)
CLOCK_HIGH, CLOCK_RISE, CLOCK_FLOOR = 6.6, 2.9, 3.15


def _clock_dial(p: Painter, face: Face, s: float, z: float, r: float, o: float = 0.02) -> None:
    """A white clock dial `r` round centred `s` along a wall and `z` up it, in a brass bezel, with
    hour marks and its black hands at ten past ten."""

    def ring(radius: float, out: float) -> list[Point]:
        return [
            face.at(s + radius * math.cos(t), z + radius * math.sin(t), out)
            for t in [2 * math.pi * k / 24 for k in range(24)]
        ]

    p.polygon(ring(r + 0.11, o), face.tone(CLOCK_BRASS), face.tone(shade(CLOCK_BRASS, 0.6)))
    p.polygon(ring(r, o + 0.01), face.tone(CLOCK_DIAL))
    for k in range(12):
        t = 2 * math.pi * k / 12
        _rod(
            p,
            face,
            (s + r * 0.78 * math.cos(t), z + r * 0.78 * math.sin(t)),
            (s + r * 0.92 * math.cos(t), z + r * 0.92 * math.sin(t)),
            0.04,
            CLOCK_HANDS,
            o + 0.02,
        )
    for angle, reach, wide in ((150, 0.5, 0.07), (30, 0.78, 0.05)):
        t = math.radians(angle)
        _rod(
            p,
            face,
            (s, z),
            (s + r * reach * math.cos(t), z + r * reach * math.sin(t)),
            wide,
            CLOCK_HANDS,
            o + 0.03,
        )
    x, y = face.at(s, z, o + 0.03)
    p.blob(x - 0.04 * M, y - 0.04 * M, x + 0.04 * M, y + 0.04 * M, CLOCK_BRASS)


def _clock_walls(p: Painter, f: Frame, rng: random.Random) -> tuple[Face, Face]:
    """The workshop's walls: a ground floor of honey ashlar on a plinth with a string course over
    it, and a top shop of upright walnut boards over that."""
    u0, u1, v0, v1 = CLOCK_SHOP
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, CLOCK_SHOP, 0, CLOCK_HIGH, CLOCK_STONE, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.42, shade(CLOCK_STONE, 0.78))
        z, row = 0.42, 0
        while z + 0.36 <= CLOCK_FLOOR:
            s = -(0.4 if row % 2 else 0.0)
            while s < width:
                piece = rng.uniform(0.7, 1.1)
                a, b = max(s, 0) + 0.03, min(s + piece, width) - 0.03
                if b - a > 0.1 and rng.random() < 0.6:
                    _pane(
                        p,
                        face,
                        a,
                        b,
                        z + 0.03,
                        z + 0.33,
                        CLOCK_STONE,
                        k=rng.choice((0.93, 0.97, 1.04)),
                    )
                if 0 < s + piece < width:
                    _rod(
                        p,
                        face,
                        (s + piece, z + 0.03),
                        (s + piece, z + 0.33),
                        0.03,
                        shade(CLOCK_STONE, 0.84),
                    )
                s += piece
            _rod(p, face, (0, z + 0.36), (width, z + 0.36), 0.03, shade(CLOCK_STONE, 0.84))
            z, row = z + 0.36, row + 1
        z, k = 0.42, 0
        while z + 0.36 <= CLOCK_FLOOR:
            wide = 0.5 if k % 2 == 0 else 0.3
            _pane(p, face, 0, wide, z + 0.03, z + 0.33, CLOCK_DRESSED)
            _pane(p, face, width - wide, width, z + 0.03, z + 0.33, CLOCK_DRESSED)
            z, k = z + 0.36, k + 1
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


def _clock_door(p: Painter, face: Face, s: float) -> None:
    """A green panelled door with a glazed fanlight and a brass knob, in a stone surround."""
    wide, tall = 1.05, 2.25
    s0, s1 = s - wide / 2, s + wide / 2
    _pane(p, face, s0 - 0.18, s1 + 0.18, 0.0, tall + 0.62, CLOCK_DRESSED)
    _pane(p, face, s0, s1, 0.0, tall + 0.44, shade(CLOCK_STONE, 0.45))
    _pane(p, face, s0 + 0.06, s1, 0.0, tall, CLOCK_GREEN)
    for z0, z1 in ((0.18, 1.0), (1.18, 2.08)):
        _pane(p, face, s0 + 0.16, s - 0.04, z0, z1, CLOCK_GREEN, k=0.82)
        _pane(p, face, s + 0.06, s1 - 0.1, z0, z1, CLOCK_GREEN, k=0.82)
    _cy_glazing(
        p, face, s0 + 0.06, s1, tall + 0.06, tall + 0.42, CLOCK_GLASS, CLOCK_SASH, 3, 1, 0.05
    )
    x, y = face.at(s1 - 0.16, 1.1)
    p.blob(x - 0.06 * M, y - 0.06 * M, x + 0.06 * M, y + 0.06 * M, CLOCK_BRASS)
    _ledge(p, face, s0 - 0.25, s1 + 0.25, tall + 0.66, 0.16, 0.1, CLOCK_DRESSED)


def _clock_belfry(p: Painter, f: Frame, roof: Roof) -> None:
    """The bell-cote astride the ridge at the gable end: a walnut-boarded clock stage cut by the
    roof with a dial on both its faces, a cornice, an open belfry of four posts with a brass bell
    hung in it, and a green copper pyramid cap with a brass ball and a weathervane."""
    _, u1, v0, v1 = CLOCK_SHOP
    half = 1.1
    uc, vc = u1 - 1.3, (v0 + v1) / 2
    ground = (uc - half, uc + half, vc - half, vc + half)
    ridge = CLOCK_HIGH + CLOCK_RISE
    top = ridge + 2.45
    lit, side = _cy_cut_box(p, f, ground, top, CLOCK_WALNUT, roof, None)
    for face in (lit, side):
        s = 0.14
        while s < 2 * half - 0.05:
            _rod(
                p,
                face,
                (s, roof.height(uc, vc) - 1.2),
                (s, top - 0.05),
                0.03,
                shade(CLOCK_WALNUT, 0.74),
            )
            s += 0.2
    for face in (lit, side):
        for s in (0.0, 2 * half):
            _rod(p, face, (s, ridge - 0.9), (s, top), 0.09, CLOCK_DARK_WALNUT)
    for face in (lit, side):
        _clock_dial(p, face, half, ridge + 1.2, 0.82, 0.03)
    cornice = (uc - half - 0.14, uc + half + 0.14, vc - half - 0.14, vc + half + 0.14)
    _hall(p, f, cornice, top, top + 0.16, CLOCK_DARK_WALNUT, shade(CLOCK_WALNUT, 1.05))
    floor = top + 0.16
    roof_foot = floor + 1.3
    posts = [
        (uc - half + 0.1, vc + half - 0.1),
        (uc - half + 0.1, vc - half + 0.1),
        (uc + half - 0.1, vc + half - 0.1),
    ]
    for pu, pv in posts:
        _block(
            p,
            f,
            _straight(pu, pv, floor),
            (-0.08, 0.08),
            (-0.08, 0.08),
            (0, roof_foot - floor),
            CLOCK_WALNUT,
            None,
            0.7,
        )
    _bar(
        p,
        f.at(uc - half + 0.1, vc - 0.8, roof_foot - 0.3),
        f.at(uc + half - 0.1, vc - 0.8, roof_foot - 0.3),
        0.1 * M,
        CLOCK_DARK_WALNUT,
    )
    bx, by = f.at(uc - 0.25, vc - 0.8, roof_foot - 0.34)
    mouth, tall = 0.36, 0.68
    bell = [
        (bx - 0.12 * M, by),
        (bx + 0.12 * M, by),
        (bx + 0.24 * M, by + tall * 0.55 * M),
        (bx + mouth * M, by + tall * M),
        (bx - mouth * M, by + tall * M),
        (bx - 0.24 * M, by + tall * 0.55 * M),
    ]
    p.polygon(bell, CLOCK_BRASS, shade(CLOCK_BRASS, 0.6))
    p.polygon(
        [
            (bx + 0.05 * M, by),
            (bx + 0.12 * M, by),
            (bx + mouth * M, by + tall * M),
            (bx + 0.12 * M, by + tall * M),
        ],
        shade(CLOCK_BRASS, 0.74),
    )
    p.blob(bx - 0.24 * M, by + 0.2 * M, bx - 0.12 * M, by + 0.6 * M, shade(CLOCK_BRASS, 1.25))
    _block(
        p,
        f,
        _straight(uc + half - 0.1, vc - half + 0.1, floor),
        (-0.08, 0.08),
        (-0.08, 0.08),
        (0, roof_foot - floor),
        CLOCK_WALNUT,
        None,
        0.7,
    )
    for face_u, face_v, lit_face in (
        (uc - half - 0.05, vc - half - 0.05, True),
        (uc + half + 0.05, vc - half - 0.05, False),
    ):
        face = Face(f, face_u, face_v, lit_face)
        _rod(p, face, (0.1, floor + 0.42), (2 * half, floor + 0.42), 0.06, CLOCK_DARK_WALNUT)
    eave = (uc - half - 0.22, uc + half + 0.22, vc - half - 0.22, vc + half + 0.22)
    _hall(p, f, eave, roof_foot, roof_foot + 0.12, CLOCK_DARK_WALNUT, CLOCK_DARK_WALNUT)
    a0, a1, b0, b1 = eave
    z = roof_foot + 0.12
    apex = (uc, vc, z + 1.8)
    corners = [(a0, b1, z), (a1, b1, z), (a1, b0, z), (a0, b0, z)]
    for k in range(4):
        _face(p, f, [corners[k], corners[(k + 1) % 4], apex], CLOCK_COPPER, 0.7)
    _bar(p, f.at(a0, b0, z), f.at(*apex), 0.05 * M, shade(CLOCK_COPPER, 1.25))
    _bar(p, f.at(a1, b0, z), f.at(*apex), 0.05 * M, shade(CLOCK_COPPER, 0.8))
    tip = f.at(uc, vc, apex[2] + 0.2)
    p.blob(tip[0] - 0.14 * M, tip[1] - 0.14 * M, tip[0] + 0.14 * M, tip[1] + 0.14 * M, CLOCK_BRASS)
    p.blob(
        tip[0] - 0.09 * M,
        tip[1] - 0.1 * M,
        tip[0] - 0.01 * M,
        tip[1] - 0.02 * M,
        shade(CLOCK_BRASS, 1.3),
    )
    vane = f.at(uc, vc, apex[2] + 1.0)
    _bar(p, tip, vane, 0.05 * M, (50, 46, 42))
    _bar(
        p,
        (vane[0] - 0.5 * M, vane[1] + 0.25 * M),
        (vane[0] + 0.5 * M, vane[1] - 0.25 * M),
        0.06 * M,
        (50, 46, 42),
    )
    p.polygon(
        [
            (vane[0] + 0.5 * M, vane[1] - 0.25 * M),
            (vane[0] + 0.28 * M, vane[1] - 0.3 * M),
            (vane[0] + 0.36 * M, vane[1] - 0.1 * M),
        ],
        (50, 46, 42),
    )
    p.polygon(
        [
            (vane[0] - 0.5 * M, vane[1] + 0.25 * M),
            (vane[0] - 0.36 * M, vane[1] + 0.02 * M),
            (vane[0] - 0.26 * M, vane[1] + 0.2 * M),
        ],
        (50, 46, 42),
    )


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


def _clock_garden(p: Painter, f: Frame, rng: random.Random) -> None:
    """A little garden at the workshop's end: a bed of flowers along the wall in the grass."""
    u0, _, v0, v1 = CLOCK_SHOP
    _cy_ground(
        p,
        f,
        [(0.6, v0 + 0.4), (u0 - 0.4, v0 + 0.4), (u0 - 0.4, v1 - 0.3), (0.6, v1 - 0.3)],
        (92, 76, 56),
    )
    for _ in range(50):
        u, v = rng.uniform(0.8, u0 - 0.6), rng.uniform(v0 + 0.6, v1 - 0.5)
        x, y = f.at(u, v, 0.15)
        p.blob(x - 0.2 * M, y - 0.14 * M, x + 0.2 * M, y + 0.12 * M, (58, 104, 48))
    for _ in range(46):
        u, v = rng.uniform(0.8, u0 - 0.6), rng.uniform(v0 + 0.6, v1 - 0.5)
        x, y = f.at(u, v, 0.32)
        r = 0.08 * M
        p.blob(x - r, y - r, x + r, y + r, rng.choice(CLOCK_FLOWERS))
    for u, v in ((1.4, 2.2), (2.2, 1.4)):
        x, y = f.at(u, v)
        p.blob(x - 0.5 * M, y - 1.1 * M, x + 0.5 * M, y + 0.1 * M, (70, 112, 52))
        p.blob(x - 0.36 * M, y - 1.0 * M, x + 0.1 * M, y - 0.6 * M, (92, 136, 64))
        for _ in range(5):
            fx, fy = x + rng.uniform(-0.35, 0.35) * M, y - rng.uniform(0.2, 0.9) * M
            p.blob(fx - 0.07 * M, fy - 0.07 * M, fx + 0.07 * M, fy + 0.07 * M, CLOCK_FLOWERS[2])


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
    """A watchmaker's workshop 12.6 by 6 m: a narrow two-storey house with a ground floor of
    honey ashlar quoined in paler stone, a walnut shopfront glinting with brass clocks and a green
    door, and over it a top shop of upright walnut boards lit along its whole length by one row of
    eleven cream-framed windows of small panes for the fine work; slates over it, a stone stack
    smoking at its back end, and on its gable a wooden bell-cote astride the ridge with a turret
    clock on both its faces, a brass bell in its open belfry and a green copper cap with a
    weathervane. Before it a gravel forecourt behind a white picket fence, with tubs of flowers by
    the door, a gas lamp, a lady looking in at the shop window and the watchmaker in his leather
    apron wheeling out a longcase clock on a handcart, and a flower garden at its end."""
    rng = random.Random(1731)
    p = Painter(26, 22, (12.5, 14.5))
    U, V = 17.6, 10.2
    f = _cy_frame(U / 2, V / 2)
    u0, u1, v0, v1 = CLOCK_SHOP
    door = u0 + 6.8
    lay_ground(
        p,
        f,
        [(u0 - 0.3, 0.3), (U - 0.3, 0.3), (U - 0.3, 7.6), (U - 1.6, v1), (u0 - 0.3, v1)],
        "gravel",
        seed=2,
    )
    lay_ground(
        p, f, [(u0, 1.4), (U - 1.2, 1.4), (U - 1.2, v1), (u0, v1)], "gravel", fray=1.2, seed=8
    )
    lay_ground(
        p,
        f,
        [(door - 0.8, 0.3), (door + 0.8, 0.3), (door + 0.8, v0), (door - 0.8, v0)],
        "flagstones",
        kerb=True,
        seed=3,
    )
    _clock_garden(p, f, rng)
    _fence(p, f, (0.3, v1 - 0.1), (0.3, 0.3))
    _cy_shadow(p, f, CLOCK_SHOP, 2.4)
    lit, side = _clock_walls(p, f, rng)
    _clock_ribbon(p, lit, 0.45, u1 - u0 - 0.45, 11)
    _clock_shopfront(p, lit, 1.2, 5.3, rng)
    _clock_door(p, lit, 6.8)
    for s in (9.3, 11.3):
        _casement(
            p, lit, s, 0.95, 2.5, 1.15, CLOCK_STONE, CLOCK_SASH, glass=CLOCK_GLASS, bars="sash"
        )
    _casement(
        p,
        side,
        (v1 - v0) / 2,
        0.95,
        2.45,
        1.15,
        CLOCK_STONE,
        CLOCK_SASH,
        glass=CLOCK_GLASS,
        bars="sash",
    )
    _clock_ribbon(p, side, 1.1, v1 - v0 - 1.1, 3)
    _hall(
        p,
        f,
        (door - 0.8, door + 0.8, v0 - 0.5, v0),
        0,
        0.16,
        CLOCK_DRESSED,
        shade(CLOCK_DRESSED, 1.06),
    )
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
    for a in (4.6, 6.9, 9.2):
        _clock_rooflight(p, f, front, a, 1.75)
    _clock_chimney(p, f, roof)
    _clock_belfry(p, f, roof)
    for du, flower in ((-1.1, CLOCK_FLOWERS[0]), (1.1, CLOCK_FLOWERS[1])):
        _clock_tub(p, f, door + du, v0 - 0.45, flower, rng)
    _cy_person(
        p,
        f,
        5.6,
        2.8,
        (128, 52, 64),
        skirt=(70, 84, 120),
        hat="bonnet",
        hat_colour=(226, 214, 180),
        hands=((-0.2, 1.0), (0.24, 1.05)),
        facing=-1,
    )
    _clock_cart(p, f, 13.6, 2.0)
    _cy_person(
        p,
        f,
        11.2,
        2.3,
        (54, 52, 60),
        sleeves=(236, 232, 220),
        apron=(128, 90, 58),
        hands=((0.36, 0.92), (0.5, 0.95)),
        facing=1,
    )
    _clock_lamp(p, f, u0 - 0.9, 0.9)
    _fence(p, f, (0.3, 0.3), (U - 0.3, 0.3), (door - 0.65 - 0.3, door + 0.65 - 0.3))
    return p.sprite()


# The mirror maker.

MIRROR_RENDER: RGB = (178, 186, 196)
MIRROR_DRESSING: RGB = (214, 220, 226)
MIRROR_PLINTH: RGB = (118, 126, 138)
MIRROR_TRIM: RGB = (150, 186, 212)
MIRROR_ZINC: RGB = (146, 156, 168)
MIRROR_GLASS: RGB = (84, 108, 132)
MIRROR_SKY_TOP: RGB = (128, 182, 234)
MIRROR_SKY_LOW: RGB = (228, 240, 250)
MIRROR_EDGE: RGB = (112, 150, 148)
MIRROR_TIMBER: RGB = (150, 116, 80)
MIRROR_STRAW: RGB = (232, 212, 146)

# The workshop's ground (u0, u1, v0, v1), its walls' height and its roof's rise.
MIRROR_SHOP: Ground = (3.2, 14.2, 5.6, 12.0)
MIRROR_HIGH, MIRROR_RISE = 5.8, 2.5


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


def _mirror_walls(p: Painter, f: Frame) -> tuple[Face, Face]:
    """The workshop's walls rendered in silver grey and ruled like ashlar on a darker plinth,
    with pale quoins and a band under the eaves."""
    u0, u1, v0, v1 = MIRROR_SHOP
    lit, side = _hall(p, f, MIRROR_SHOP, 0, MIRROR_HIGH, MIRROR_RENDER, None)
    for face, width in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, width, 0, 0.5, MIRROR_PLINTH)
        _ledge(p, face, -0.02, width + 0.02, 0.52, 0.06, 0.08, MIRROR_DRESSING)
        z, row = 0.52, 0
        while z + 0.45 < MIRROR_HIGH - 0.4:
            z += 0.45
            _rod(p, face, (0.05, z), (width - 0.05, z), 0.025, shade(MIRROR_RENDER, 0.88))
            s = 0.6 if row % 2 else 1.2
            while s < width - 0.2:
                _rod(p, face, (s, z - 0.45), (s, z), 0.025, shade(MIRROR_RENDER, 0.9))
                s += 1.2
            row += 1
        z, k = 0.52, 0
        while z + 0.45 <= MIRROR_HIGH - 0.4:
            wide = 0.5 if k % 2 == 0 else 0.3
            _pane(p, face, 0, wide, z + 0.03, z + 0.42, MIRROR_DRESSING)
            _pane(p, face, width - wide, width, z + 0.03, z + 0.42, MIRROR_DRESSING)
            z, k = z + 0.45, k + 1
        _pane(p, face, 0, width, MIRROR_HIGH - 0.4, MIRROR_HIGH, MIRROR_TRIM)
        _ledge(p, face, -0.05, width + 0.05, MIRROR_HIGH - 0.38, 0.1, 0.08, MIRROR_DRESSING)
    _shadow(p, lit, 0, u1 - u0, MIRROR_HIGH - 0.45, MIRROR_HIGH, 0.3)
    return lit, side


def _mirror_window(p: Painter, face: Face, s: float, wide: float, z0: float, z1: float) -> None:
    """A tall window of small panes in a pale blue frame, a dressed lintel and sill, and the
    silvering tables glinting inside."""
    s0, s1 = s - wide / 2, s + wide / 2
    _pane(p, face, s0 - 0.12, s1 + 0.12, z1, z1 + 0.32, MIRROR_DRESSING)
    _pane(p, face, s0, s1, z0, z1, shade(MIRROR_RENDER, 0.55))
    _cy_glazing(p, face, s0 + 0.06, s1, z0, z1 - 0.02, MIRROR_GLASS, MIRROR_TRIM, 2, 5, 0.07)
    _ledge(p, face, s0 - 0.14, s1 + 0.14, z0 + 0.02, 0.16, 0.1, MIRROR_DRESSING)


def _mirror_doors(
    p: Painter, face: Face, s: float, wide: float, tall: float, fanlight: bool
) -> None:
    """Pale blue double doors of upright boards in a dressed surround, with a fanlight over them
    if `fanlight`."""
    s0, s1 = s - wide / 2, s + wide / 2
    top = tall + (0.5 if fanlight else 0)
    _pane(p, face, s0 - 0.16, s1 + 0.16, 0, top + 0.16, MIRROR_DRESSING)
    _pane(p, face, s0, s1, 0, top, shade(MIRROR_RENDER, 0.5))
    _pane(p, face, s0 + 0.06, s1, 0, tall, MIRROR_TRIM)
    k = 1
    while s0 + 0.18 * k < s1 - 0.05:
        _rod(
            p,
            face,
            (s0 + 0.18 * k, 0.05),
            (s0 + 0.18 * k, tall - 0.05),
            0.025,
            shade(MIRROR_TRIM, 0.78),
        )
        k += 1
    _rod(p, face, (s, 0), (s, tall), 0.06, shade(MIRROR_TRIM, 0.6))
    for z in (0.5, tall - 0.5):
        _rod(p, face, (s0 + 0.08, z), (s1 - 0.04, z), 0.09, shade(MIRROR_TRIM, 0.86))
    if fanlight:
        _cy_glazing(p, face, s0 + 0.06, s1, tall + 0.06, top, MIRROR_GLASS, MIRROR_TRIM, 4, 1, 0.05)


def _mirror_vent(p: Painter, f: Frame, roof: Roof) -> None:
    """A louvred vent astride the ridge to carry off the fumes of the silvering: a box of pale
    blue louvres cut by the roof under a little zinc gable."""
    u0, u1, v0, v1 = MIRROR_SHOP
    uc, vc = (u0 + u1) / 2 - 0.6, (v0 + v1) / 2
    ridge = MIRROR_HIGH + MIRROR_RISE
    ground = (uc - 1.1, uc + 1.1, vc - 0.6, vc + 0.6)
    top = ridge + 0.85
    lit, side = _cy_cut_box(p, f, ground, top, shade(MIRROR_TRIM, 0.9), roof, None)
    for face, width in ((lit, 2.2), (side, 1.2)):
        z = top - 0.16
        while z > ridge - 0.5:
            _rod(p, face, (0.05, z), (width - 0.05, z), 0.07, shade(MIRROR_TRIM, 0.55))
            _rod(
                p, face, (0.05, z - 0.06), (width - 0.05, z - 0.06), 0.03, shade(MIRROR_TRIM, 1.15)
            )
            z -= 0.17
        for s in (0.05, width - 0.05):
            _rod(p, face, (s, ridge - 0.6), (s, top), 0.08, MIRROR_DRESSING)
    cap = (uc - 1.3, uc + 1.3, vc - 0.8, vc + 0.8)
    _cy_gable(
        p,
        f,
        cap,
        top,
        0.55,
        MIRROR_ZINC,
        MIRROR_TRIM,
        random.Random(3),
        cover="seam",
        eave=0.0,
        verge=0.0,
    )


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


def mirror_maker() -> Sprite:
    """A silvering workshop 11 by 6.4 m rendered in silver grey and ruled like ashlar on a dark
    plinth, under a zinc roof with a louvred vent astride its ridge for the fumes: tall windows of
    small panes framed in pale blue down its side, pale blue double doors and a loading door in
    its gable, a pale blue band under its eaves. In its paved yard panes of mirror glass lean in
    two timber racks, catching the sky in bright cool reflections, two men in white aprons carry
    a big pane across it, and slatted crates packed with straw stand by the door."""
    rng = random.Random(2203)
    p = Painter(27, 20, (13, 12))
    U, V = 19.2, 12.4
    f = _cy_frame(U / 2, V / 2)
    u0, u1, v0, v1 = MIRROR_SHOP
    yard = [
        (0.8, 0.3),
        (U - 0.8, 0.3),
        (U - 0.3, 1.2),
        (U - 0.3, v1 - 0.4),
        (U - 1.6, v1 + 0.4),
        (u1, v1 + 0.4),
        (u0 - 0.6, v0 - 0.2),
        (1.2, v0 - 0.4),
        (0.3, 3.6),
        (0.3, 1.0),
    ]
    lay_ground(p, f, yard, "flagstones", kerb=True, seed=4)
    _mirror_rack(
        p,
        f,
        lambda a, s, h: (U - 1.7 + s, v1 - 0.2 - a, h),
        6.0,
        [(0.3, 1.3, 2.1), (1.45, 1.1, 1.85), (2.45, 1.4, 2.2), (3.7, 1.2, 1.95), (4.75, 1.0, 1.7)],
        0.96,
    )
    _cy_shadow(p, f, MIRROR_SHOP, 2.2)
    lit, side = _mirror_walls(p, f)
    for s in (1.4, 3.5, 5.6, 9.8):
        _mirror_window(p, lit, s, 1.3, 0.95, 4.75)
    _mirror_doors(p, lit, 7.7, 1.7, 2.8, True)
    _mirror_doors(p, side, (v1 - v0) / 2, 2.4, 3.0, False)
    front, back = _cy_gable(
        p,
        f,
        MIRROR_SHOP,
        MIRROR_HIGH,
        MIRROR_RISE,
        MIRROR_ZINC,
        MIRROR_RENDER,
        rng,
        cover="seam",
        dress=lambda wall: _mirror_lunette(p, wall),
        barge=shade(MIRROR_TRIM, 0.8),
    )
    _mirror_vent(p, f, Roof((front, back)))
    _mirror_crate(p, f, u0 + 10.0, v0 - 0.6, rng)
    _mirror_crate(p, f, u0 + 9.7, v0 - 1.2, rng)
    _mirror_rack(
        p,
        f,
        lambda a, s, h: (0.8 + a, 3.0 - s, h),
        6.4,
        [
            (0.25, 1.2, 2.0),
            (1.35, 1.4, 2.25),
            (2.65, 1.05, 1.85),
            (3.6, 1.4, 2.2),
            (4.9, 1.2, 1.95),
        ],
    )
    _mirror_carried(p, f, 9.4, 2.0)
    return p.sprite()


def _mirror_lunette(p: Painter, wall: Wall) -> None:
    """A half-round window of small panes framed in pale blue in the gable."""
    face = wall.face
    cs, cz, r = wall.width / 2, wall.base + 0.25, 0.85
    arc = [
        face.at(cs + (r + 0.14) * math.cos(t), cz + (r + 0.14) * math.sin(t))
        for t in [math.pi * k / 12 for k in range(13)]
    ]
    p.polygon(arc, face.tone(MIRROR_DRESSING))
    glass = [
        face.at(cs + r * math.cos(t), cz + r * math.sin(t))
        for t in [math.pi * k / 12 for k in range(13)]
    ]
    p.polygon(glass, face.tone(MIRROR_GLASS))
    for t in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        _rod(p, face, (cs, cz), (cs + r * math.cos(t), cz + r * math.sin(t)), 0.06, MIRROR_TRIM)
    _rod(p, face, (cs - r, cz), (cs + r, cz), 0.08, MIRROR_TRIM)


# The builder's yard.

YARD_SAND: RGB = (220, 192, 126)
YARD_BRICK: RGB = (178, 78, 56)
YARD_PINE: RGB = (204, 168, 112)
YARD_CREOSOTE: RGB = (96, 72, 52)
YARD_BOARDS: RGB = (150, 116, 80)
YARD_FELT: RGB = (72, 76, 84)
YARD_IRON: RGB = (150, 156, 160)
YARD_CEMENT: RGB = (208, 206, 198)
YARD_LIME: RGB = (236, 234, 226)
YARD_GLASS: RGB = (170, 210, 220)
YARD_ROPE: RGB = (176, 150, 106)
YARD_DOOR: RGB = (56, 92, 66)
YARD_SASH: RGB = (236, 230, 212)
YARD_WINCH: RGB = (54, 76, 60)

# The office's ground (u0, u1, v0, v1) and the lean-to's.
YARD_OFFICE: Ground = (1.2, 6.2, 8.9, 12.9)
YARD_LEAN_TO: Ground = (8.0, 19.0, 11.3, 13.8)


def _yard_board_fence(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    high: float,
    rng: random.Random,
) -> None:
    """A close board fence `high` metres tall from `start` to `end` (u, v), seen from inside the
    yard: upright creosoted boards, two rails and a post every 2.4 m."""
    (u0, v0), (u1, v1) = start, end
    lit = abs(u1 - u0) > abs(v1 - v0)
    face = Face(f, u0, v0, True) if lit else Face(f, u0, v0, False)
    long = abs(u1 - u0) if lit else abs(v1 - v0)
    _pane(p, face, 0, long, 0, high, YARD_CREOSOTE)
    s = 0.0
    while s < long - 0.05:
        if rng.random() < 0.4:
            _pane(
                p,
                face,
                s + 0.02,
                min(s + 0.16, long),
                0.02,
                high - rng.uniform(0, 0.08),
                YARD_CREOSOTE,
                k=rng.choice((0.88, 1.1, 1.16)),
            )
        _rod(p, face, (s, 0), (s, high), 0.025, shade(YARD_CREOSOTE, 0.7))
        s += 0.18
    for z in (0.35, high - 0.35):
        _rod(p, face, (0, z), (long, z), 0.12, shade(YARD_CREOSOTE, 1.18), 0.06)
    s = 0.0
    while s <= long + 0.01:
        _rod(p, face, (s, 0), (s, high + 0.1), 0.16, shade(YARD_CREOSOTE, 0.85), 0.1)
        s += 2.4


def _yard_rail_fence(
    p: Painter, f: Frame, start: tuple[float, float], end: tuple[float, float]
) -> None:
    """A post-and-rail fence of weathered timber 1.2 m high from `start` to `end` (u, v)."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    posts = max(2, round(long / 2.2) + 1)
    post, rail = (112, 88, 62), (176, 150, 112)
    lit = abs(u1 - u0) > abs(v1 - v0)
    tone = 1.0 if lit else 0.8
    for k in range(posts):
        t = k / (posts - 1)
        u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
        _bar(p, f.at(u, v), f.at(u, v, 1.25), 0.15 * M, shade(post, tone))
    for z in (0.5, 1.05):
        _bar(p, f.at(u0, v0, z), f.at(u1, v1, z), 0.09 * M, shade(rail, tone))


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
    """The contractor's office: a weatherboarded hut on a brick footing under a felt roof, a sash
    window and a green plank door up a step on its long side, a window in its end, a stovepipe
    smoking, and a ladder leant against it."""
    u0, u1, v0, v1 = YARD_OFFICE
    high, rise = 2.9, 1.7
    _cy_shadow(p, f, YARD_OFFICE, 1.6)
    lit, side = _hall(p, f, YARD_OFFICE, 0, high, YARD_BOARDS, None)
    for face, width in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, width, 0, 0.35, YARD_BRICK, k=0.85)
        _boarding(p, Wall(face, width, high), 0.35, high, YARD_BOARDS, rng)
        for s in (0.06, width - 0.06):
            _rod(p, face, (s, 0.35), (s, high), 0.12, shade(YARD_BOARDS, 1.1))
    _shadow(p, lit, 0, u1 - u0, high - 0.35, high, 0.3)
    _casement(p, lit, 1.5, 1.0, 2.2, 1.3, YARD_BOARDS, YARD_SASH, glass=(80, 104, 126), bars="sash")
    _casement(
        p,
        side,
        (v1 - v0) / 2,
        1.1,
        2.1,
        1.0,
        YARD_BOARDS,
        YARD_SASH,
        glass=(80, 104, 126),
        bars="cross",
    )
    door = 3.7
    _pane(p, lit, door - 0.55, door + 0.55, 0.35, 2.4, YARD_SASH)
    _pane(p, lit, door - 0.45, door + 0.45, 0.35, 2.32, YARD_DOOR)
    for k in range(1, 5):
        s = door - 0.45 + 0.9 * k / 5
        _rod(p, lit, (s, 0.38), (s, 2.3), 0.025, shade(YARD_DOOR, 0.7))
    _rod(p, lit, (door - 0.42, 0.6), (door + 0.42, 2.1), 0.07, shade(YARD_DOOR, 0.86))
    x, y = lit.at(door + 0.3, 1.35)
    p.blob(x - 0.05 * M, y - 0.05 * M, x + 0.05 * M, y + 0.05 * M, (200, 170, 90))
    _hall(
        p,
        f,
        (u0 + door - 0.6, u0 + door + 0.6, v0 - 0.55, v0),
        0,
        0.32,
        YARD_BRICK,
        shade(YARD_BRICK, 1.08),
    )
    _cy_gable(
        p,
        f,
        YARD_OFFICE,
        high,
        rise,
        YARD_FELT,
        YARD_BOARDS,
        rng,
        cover="seam",
        eave=0.35,
        verge=0.25,
        barge=YARD_SASH,
    )
    px, py = u0 + 1.0, v0 + 2.8
    zb = high + rise * 0.55
    _cylinder(p, f, (px, py, zb - 0.6), (px, py, zb + 1.3), 0.1, (52, 52, 56), steps=10, gloss=0.2)
    _cylinder(p, f, (px, py, zb + 1.3), (px, py, zb + 1.5), 0.2, (52, 52, 56), r1=0.05, steps=10)
    x, y = f.at(px, py, zb + 1.7)
    p.soft(
        [
            (x - 0.3 * M, y - 0.4 * M, x + 0.4 * M, y + 0.2 * M),
            (x + 0.2 * M, y - 1.2 * M, x + 1.1 * M, y - 0.4 * M),
            (x + 0.8 * M, y - 2.0 * M, x + 1.9 * M, y - 1.1 * M),
        ],
        (232, 232, 234),
        0.7,
        0.25,
    )
    _yard_ladder(p, f, (u0 + 0.6, v0 - 1.0, 0), (u0 + 0.75, v0 - 0.08, high + 0.3), (0.45, 0))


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


def _yard_glass_crates(p: Painter, f: Frame, u: float, v: float) -> None:
    """Two open crates of pine holding panes of window glass on edge, their edges glinting green
    and the sky catching on them, by the office."""
    for k, (du, dv) in enumerate(((0.0, 0.6), (0.5, -0.5))):
        cu, cv = u + du, v + dv
        _block(
            p,
            f,
            _straight(cu, cv, 0),
            (-0.8, 0.8),
            (-0.35, 0.35),
            (0, 0.12),
            YARD_PINE,
            shade(YARD_PINE, 1.05),
        )
        for j in range(5):
            pv = cv + 0.25 - 0.12 * j
            face = Face(f, cu - 0.72, pv, True)
            top = 1.1 - 0.04 * ((j + k) % 2)
            _pane(p, face, 0.0, 1.44, 0.12, top, YARD_GLASS, k=0.9 + 0.03 * j)
            _rod(p, face, (0, top), (1.44, top), 0.04, (240, 250, 252))
            _rod(p, face, (1.44, 0.12), (1.44, top), 0.03, (120, 170, 160))
        front = Face(f, cu - 0.8, cv - 0.35, True)
        for s in (0.05, 0.8, 1.55):
            _rod(p, front, (s, 0.12), (s, 1.2), 0.1, YARD_PINE, 0.01)
        for z in (0.35, 0.9):
            _rod(p, front, (0, z), (1.6, z), 0.12, shade(YARD_PINE, 0.95), 0.02)
        _rod(p, front, (0.05, 0.35), (1.55, 0.9), 0.07, shade(YARD_PINE, 0.9), 0.03)
        x, y = front.at(0.4, 0.62, 0.0)
        _bar(p, (x, y), (x + 0.35 * M, y - 0.2 * M), 0.05 * M, CY_SPARK)


def _yard_poles(p: Painter, f: Frame, rng: random.Random) -> None:
    """Scaffold poles: a row of them standing leant against the board fence at the yard's end,
    and more lying on two trestles with scaffold boards stacked on them."""
    for k in range(11):
        v = 2.2 + 0.42 * k
        top = 5.8 + rng.uniform(-0.6, 0.5)
        tone = rng.choice((0.9, 1.0, 1.08))
        _bar(p, f.at(1.05, v, 0), f.at(0.55, v + 0.1, top), 0.15 * M, shade((176, 140, 96), tone))
    for k in range(4):
        v = 2.4 + 1.3 * k
        _bar(p, f.at(0.5, v, 1.3), f.at(0.5, v + 0.12, 1.42), 0.08 * M, YARD_ROPE)


def _yard_trestled(
    p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random
) -> None:
    """Poles and boards lying along u from `u0` to `u1` on two trestles at v."""
    legs = (118, 90, 62)
    for tu in (u0 + 1.0, u1 - 1.0):
        for side in (-0.4, 0.4):
            _bar(p, f.at(tu - 0.35, v + side, 0), f.at(tu, v + side * 0.6, 0.75), 0.1 * M, legs)
            _bar(
                p,
                f.at(tu + 0.35, v + side, 0),
                f.at(tu, v + side * 0.6, 0.75),
                0.1 * M,
                shade(legs, 0.85),
            )
        _bar(p, f.at(tu, v + 0.45, 0.78), f.at(tu, v - 0.45, 0.78), 0.12 * M, legs)
    for k in range(6):
        dv = 0.36 - 0.14 * k
        z = 0.88 + 0.12 * (k % 2)
        _bar(
            p,
            f.at(u0 + 0.1 * (k % 3), v + dv, z),
            f.at(u1 - 0.1 * (k % 2), v + dv, z),
            0.14 * M,
            shade((176, 140, 96), rng.choice((0.92, 1.0, 1.06))),
        )
    for k in range(3):
        _block(
            p,
            f,
            _straight((u0 + u1) / 2 - 0.4, v, 1.02 + 0.06 * k),
            (-1.9, 1.9),
            (-0.12, 0.12),
            (0, 0.05),
            YARD_PINE,
            shade(YARD_PINE, 1.1),
            0.75,
        )


def _yard_derrick(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random
) -> tuple[float, float]:
    """A timber derrick at (u, v): a mast guyed to stakes, a boom swung out over the yard on a
    topping rope, a green hand winch at the mast's foot, and a pallet of bricks hoisted on the
    hook; returns where on the ground the load hangs over."""
    mast = (u, v, 7.8)
    tip = (u - 3.8, v - 2.6, 6.0)
    for su, sv in ((u + 2.2, v + 4.2), (u - 3.2, v + 4.4), (u + 3.6, v - 0.6)):
        _bar(p, f.at(*mast), f.at(su, sv, 0.3), 0.04 * M, YARD_ROPE)
        _bar(p, f.at(su, sv, 0), f.at(su - 0.1, sv, 0.5), 0.1 * M, YARD_CREOSOTE)
    timber = (214, 180, 126)
    _block(
        p,
        f,
        _straight(u, v, 0),
        (-0.45, 0.45),
        (-0.45, 0.45),
        (0, 0.18),
        shade(timber, 0.8),
        timber,
    )
    _block(
        p,
        f,
        _straight(u, v, 0.18),
        (-0.21, 0.21),
        (-0.21, 0.21),
        (0, mast[2] - 0.18),
        timber,
        shade(timber, 1.1),
        0.62,
    )
    _bar(p, f.at(u, v, mast[2] + 0.1), f.at(u, v, mast[2] - 0.05), 0.4 * M, YARD_CREOSOTE)
    wx, wy = u + 0.15, v - 0.75
    for du in (-0.32, 0.32):
        _bar(p, f.at(wx + du, wy, 0), f.at(wx + du * 0.6, wy, 1.0), 0.09 * M, YARD_WINCH)
    _cylinder(
        p,
        f,
        (wx - 0.3, wy, 0.75),
        (wx + 0.3, wy, 0.75),
        0.18,
        (150, 120, 84),
        cap=YARD_WINCH,
        steps=12,
        gloss=0.15,
    )
    for k in range(4):
        t = k / 4 * 2 * math.pi
        _bar(
            p,
            f.at(wx - 0.28 + 0.07 * k, wy - 0.18 * math.cos(t), 0.75 + 0.18 * math.sin(t)),
            f.at(wx - 0.24 + 0.07 * k, wy - 0.18 * math.cos(t + 1), 0.75 + 0.18 * math.sin(t + 1)),
            0.03 * M,
            YARD_ROPE,
        )
    _cylinder(
        p,
        f,
        (wx + 0.3, wy, 0.75),
        (wx + 0.42, wy, 0.75),
        0.36,
        YARD_WINCH,
        cap=shade(YARD_WINCH, 1.3),
        steps=14,
    )
    _bar(p, f.at(wx + 0.46, wy, 0.75), f.at(wx + 0.46, wy - 0.3, 1.15), 0.06 * M, (50, 50, 54))
    _bar(
        p,
        f.at(wx + 0.46, wy - 0.3, 1.15),
        f.at(wx + 0.75, wy - 0.3, 1.15),
        0.06 * M,
        (150, 112, 72),
    )
    _bar(p, f.at(wx, wy, 0.9), f.at(*tip), 0.03 * M, (70, 66, 60))
    _bar(p, f.at(*mast), f.at(*tip), 0.035 * M, YARD_ROPE)
    _bar(
        p,
        f.at(mast[0], mast[1], mast[2] - 0.1),
        f.at(tip[0], tip[1], tip[2] + 0.05),
        0.035 * M,
        shade(YARD_ROPE, 0.85),
    )
    foot = (u - 0.25, v - 0.1, 0.7)
    _bar(p, f.at(*foot), f.at(*tip), 0.4 * M, shade(timber, 0.62))
    _bar(p, f.at(*foot), f.at(*tip), 0.3 * M, shade(timber, 0.9))
    _bar(
        p,
        f.at(foot[0], foot[1], foot[2] + 0.06),
        f.at(tip[0], tip[1], tip[2] + 0.06),
        0.09 * M,
        shade(timber, 1.1),
    )
    tx, ty = f.at(*tip)
    p.blob(tx - 0.18 * M, ty - 0.1 * M, tx + 0.18 * M, ty + 0.3 * M, (52, 52, 56))
    hook_z = 3.6
    hook = f.at(tip[0], tip[1], hook_z)
    _bar(p, (tx, ty + 0.2 * M), hook, 0.05 * M, (60, 58, 56))
    p.blob(
        hook[0] - 0.12 * M, hook[1] - 0.06 * M, hook[0] + 0.12 * M, hook[1] + 0.2 * M, (52, 52, 56)
    )
    lu, lv = tip[0], tip[1]
    load_z = 2.1
    for du, dv in ((-0.55, -0.45), (0.55, -0.45), (0.55, 0.45), (-0.55, 0.45)):
        _bar(
            p,
            f.at(lu + du, lv + dv, load_z + 0.95),
            f.at(lu, lv, hook_z - 0.1),
            0.035 * M,
            (60, 58, 56),
        )
    _block(
        p,
        f,
        _straight(lu, lv, load_z),
        (-0.6, 0.6),
        (-0.5, 0.5),
        (0, 0.13),
        YARD_PINE,
        shade(YARD_PINE, 1.05),
    )
    ground = (lu - 0.55, lu + 0.55, lv - 0.45, lv + 0.45)
    lit, side = _hall(
        p, f, ground, load_z + 0.13, load_z + 0.95, YARD_BRICK, shade(YARD_BRICK, 1.12)
    )
    for face, width in ((lit, 1.1), (side, 0.9)):
        z = load_z + 0.13
        while z < load_z + 0.9:
            _rod(p, face, (0, z + 0.15), (width, z + 0.15), 0.03, shade(YARD_BRICK, 0.7))
            z += 0.15
        s = 0.12
        while s < width:
            _pane(
                p,
                face,
                s,
                min(s + 0.2, width),
                load_z + 0.3,
                load_z + 0.42,
                YARD_BRICK,
                k=rng.choice((0.88, 1.1)),
            )
            s += 0.48
    for du, dv in ((-0.55, -0.45), (0.55, -0.45), (0.55, 0.45)):
        _bar(
            p,
            f.at(lu + du, lv + dv, load_z + 0.95),
            f.at(lu, lv, hook_z - 0.1),
            0.035 * M,
            (60, 58, 56),
        )
    return lu, lv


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


def _yard_handcart(p: Painter, f: Frame, u: float, v: float) -> None:
    """A two-wheeled handcart at (u, v) loaded with sacks of cement, its handles resting on the
    ground towards -u."""
    wood = (150, 112, 74)
    _cy_wheel(p, f, u + 0.2, v + 0.62, 0.5, shade(wood, 0.85))
    for side in (-0.48, 0.48):
        _bar(
            p,
            f.at(u + 0.9, v - side, 0.62),
            f.at(u - 2.0, v - side * 0.9, 0.05),
            0.08 * M,
            shade(wood, 0.85 if side < 0 else 1.0),
        )
    bed = [
        (u - 0.9, v - 0.5, 0.52),
        (u + 0.9, v - 0.5, 0.66),
        (u + 0.9, v + 0.5, 0.66),
        (u - 0.9, v + 0.5, 0.52),
    ]
    p.polygon([f.at(*q) for q in bed], shade(wood, 1.05))
    p.polygon(
        [
            f.at(u - 0.9, v - 0.5, 0.52),
            f.at(u + 0.9, v - 0.5, 0.66),
            f.at(u + 0.9, v - 0.5, 0.56),
            f.at(u - 0.9, v - 0.5, 0.42),
        ],
        shade(wood, 0.8),
    )
    for j, (du, dv, z) in enumerate(
        (
            (-0.4, 0.2, 0.62),
            (0.4, 0.2, 0.68),
            (-0.4, -0.25, 0.62),
            (0.4, -0.25, 0.68),
            (0.0, 0.0, 0.85),
        )
    ):
        _yard_sack(p, f, u + du, v + dv, z, shade(YARD_CEMENT, 0.97 + 0.03 * (j % 2)))
    _cy_wheel(p, f, u + 0.2, v - 0.62, 0.5, wood)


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


def _yard_pipes(p: Painter, f: Frame, u: float, v: float) -> None:
    """Salt-glazed drain pipes stacked in a pyramid along v at (u, v), their sockets to the
    viewer, brown and glossy."""
    glaze = (150, 92, 52)
    rows = ((0, 4), (1, 3), (2, 2))
    for row, count in rows:
        for k in range(count):
            cv = v - 0.33 * (count - 1) + 0.66 * k
            z = 0.3 + 0.56 * row
            _cylinder(
                p,
                f,
                (u - 0.9, cv, z),
                (u + 0.9, cv, z),
                0.3,
                glaze,
                cap=(70, 44, 30),
                steps=14,
                gloss=0.25,
            )
            x, y = f.at(u + 0.9, cv, z)
            p.ellipse(x - 0.2 * M, y - 0.27 * M, x + 0.2 * M, y + 0.27 * M, (58, 38, 28))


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


def builders_yard() -> Sprite:
    """A contractor's yard 21 by 14 m of trodden earth behind a creosoted board fence, open to the
    road through a post-and-rail fence with a wide gate: at its back a weatherboarded office on a
    brick footing with a felt roof and a smoking stovepipe, a ladder leant against it and the
    foreman in his bowler at its door, and a lean-to of corrugated iron sheltering cement sacks on
    pallets, casks of lime and planks, ladders hung along its front; scaffold poles stood against
    the fence and more lying on trestles with boards; crates of glass panes; stacks of red bricks
    and a pallet of slates; drain pipes; a heap of sand with a shovel in it and a mortar box; a
    handcart of cement sacks; and a pale timber derrick guyed to stakes hoisting a pallet of
    bricks from its hand winch, a workman at the crank and another steadying the load, a labourer
    wheeling a barrow of bricks and another carrying a hod."""
    rng = random.Random(907)
    p = Painter(29, 21, (14.5, 12.5))
    U, V = 21.0, 14.0
    f = _cy_frame(U / 2, V / 2)
    lay_ground(
        p,
        f,
        [(0.2, 0.2), (10.2, 0.2), (10.8, -1.4), (13.2, -1.4), (13.8, 0.2), (U - 0.2, 0.2)]
        + [(U - 0.2, V - 0.2), (0.2, V - 0.2)],
        "earth",
        fray=0.5,
        seed=5,
    )
    lay_ground(
        p,
        f,
        [(1.6, 1.6), (U - 1.6, 1.6), (U - 1.6, V - 1.6), (1.6, V - 1.6)],
        "earth",
        fray=2.0,
        seed=6,
    )
    lay_ground(p, f, _cy_oval(17.6, 3.6, 2.6, 1.9), "sand", seed=7)
    _cy_soft(p, f, [(4.0, 4.2, 2.4), (14.0, 5.6, 1.0)], (186, 112, 86), 0.3)
    _yard_board_fence(p, f, (0.2, V - 0.2), (U - 0.2, V - 0.2), 1.9, rng)
    _yard_board_fence(p, f, (0.2, 0.2), (0.2, V - 0.2), 1.9, rng)
    _yard_poles(p, f, rng)
    _yard_lean_to(p, f, rng)
    _yard_office(p, f, rng)
    _cy_person(
        p,
        f,
        YARD_OFFICE[0] + 3.7,
        YARD_OFFICE[2] - 0.9,
        (52, 54, 62),
        legs=(52, 54, 62),
        hat="bowler",
        hat_colour=(40, 38, 40),
        hands=((-0.3, 0.86), (0.2, 1.0)),
        facing=1,
    )
    _yard_glass_crates(p, f, 7.9, 9.9)
    _yard_pipes(p, f, U - 1.4, 9.6)
    lu, lv = _yard_derrick(p, f, 17.6, 8.0, rng)
    _cy_person(
        p,
        f,
        18.5,
        7.1,
        (96, 70, 52),
        sleeves=(230, 224, 210),
        hands=((0.4, 1.12), (0.3, 1.05)),
        facing=1,
    )
    _yard_trestled(p, f, 6.6, 12.6, 7.4, rng)
    _cy_person(
        p,
        f,
        lu + 0.9,
        lv - 0.9,
        (70, 80, 96),
        sleeves=(230, 224, 210),
        hands=((-0.4, 1.9), (-0.2, 1.7)),
        facing=-1,
    )
    for bu, bv, h in (
        (2.4, 5.6, 1.05),
        (3.9, 5.6, 0.9),
        (5.4, 5.6, 1.05),
        (2.4, 4.0, 0.9),
        (3.9, 4.0, 1.05),
        (5.4, 4.0, 0.6),
        (2.4, 2.4, 1.05),
        (3.9, 2.4, 0.75),
    ):
        _yard_bricks(p, f, bu, bv, h, rng)
    for _ in range(10):
        bu, bv = rng.uniform(5.0, 9.0), rng.uniform(1.2, 3.2)
        _block(
            p,
            f,
            _straight(bu, bv, 0),
            (-0.11, 0.11),
            (-0.06, 0.06),
            (0, 0.07),
            shade(YARD_BRICK, rng.choice((0.9, 1.0, 1.1))),
            None,
            0.75,
        )
    _yard_slates(p, f, 7.4, 3.6)
    _yard_hod(p, f, 7.8, 5.6)
    _yard_heap(p, f, 18.4, 3.6, 1.5, 1.3, YARD_SAND, rng)
    _yard_shovel(p, f, 18.0, 3.3, 0.9)
    _yard_mortar(p, f, 15.6, 2.6)
    _yard_handcart(p, f, 13.4, 3.4)
    _yard_barrow(p, f, 9.4, 2.4, YARD_BRICK)
    _cy_person(
        p,
        f,
        8.1,
        2.4,
        (110, 96, 78),
        sleeves=(230, 224, 210),
        legs=(70, 62, 56),
        hands=((0.32, 0.72), (0.42, 0.68)),
        facing=1,
    )
    _yard_rail_fence(p, f, (0.2, 0.2), (10.4, 0.2))
    _yard_rail_fence(p, f, (13.6, 0.2), (U - 0.2, 0.2))
    _yard_rail_fence(p, f, (U - 0.2, 0.2), (U - 0.2, V - 0.2))
    for gu in (10.4, 13.6):
        _block(
            p,
            f,
            _straight(gu, 0.2, 0),
            (-0.14, 0.14),
            (-0.14, 0.14),
            (0, 1.6),
            (112, 88, 62),
            (140, 112, 80),
            0.7,
        )
    return p.sprite()
