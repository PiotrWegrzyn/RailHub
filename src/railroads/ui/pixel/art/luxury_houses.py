"""The piano factory, the fashion house and the chocolate factory, built like models on a layout
and measured in metres by the house (parts.METRE).

The piano factory is a grand piano works of the nineteenth century: four storeys of red brick
dressed in ivory stone, round-arched windows in mahogany frames, a clock tower over its door with
a belfry and a slate spire under a gilt lyre, a timber yard of planks seasoning in stacks beside
it, and before it a glazed showroom of black cast iron where a black lacquered grand piano stands
with its lid raised."""

import math
import random
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _cylinder,
    _face,
    _flat,
    _flat_on,
    _on_face,
    _rod3,
    _seen_through,
    _straight,
    _turned3,
)
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Slope,
    Wall,
    _brickwork,
    _caps,
    _casement,
    _hall,
    _ledge,
    _pane,
    _quoins,
    _rod,
    _roof_plane,
    _shadow,
    _striped,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

PIANO_BRICK: RGB = (156, 70, 52)
PIANO_STONE: RGB = (230, 216, 186)
PIANO_PLINTH: RGB = (168, 158, 140)
PIANO_SLATE: RGB = (62, 66, 80)
PIANO_MAHOGANY: RGB = (118, 52, 34)
PIANO_LACQUER: RGB = (18, 17, 20)
PIANO_IVORY: RGB = (248, 242, 224)
PIANO_BRASS: RGB = (226, 184, 86)
PIANO_GLASS: RGB = (46, 56, 72)
PIANO_GLOW: RGB = (250, 210, 140)
PIANO_IRON: RGB = (34, 34, 38)
PIANO_PANE: RGB = (196, 222, 232)
PIANO_MARBLE: RGB = (242, 238, 226)
PIANO_CARPET: RGB = (150, 34, 42)
PIANO_PAVING: RGB = (176, 168, 152)
PIANO_SAWDUST: RGB = (196, 170, 124)
PIANO_SPRUCE: RGB = (224, 196, 140)
PIANO_MAPLE: RGB = (232, 214, 172)
PIANO_REDWOOD: RGB = (136, 82, 56)
PIANO_PALM: RGB = (58, 104, 54)

# The piano works in metres: the main block (u0, u1, v0, v1), its eaves and the rise of its roof,
# the clock tower standing out of its front, and the glazed showroom before it.
PIANO_BLOCK = (0.0, 26.0, 0.0, 12.0)
PIANO_EAVES = 15.0
PIANO_RISE = 4.2
PIANO_TOWER = (9.75, 16.25, -1.2, 5.3)
PIANO_SHAFT = 21.0
PIANO_SHOWROOM = (0.4, 9.0, -6.4, -0.4)
PIANO_FLOORS = (0.8, 4.4, 8.0, 11.6)


def _piano_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    rise: float,
    glow: float = 0.0,
) -> None:
    """A tall window `wide` across about `s` along a brick wall, from its sill `z0` up to the
    crown of its head `z1`, round when `rise` is half its width and segmental when less: an
    arch of ivory stone with a keystone, the reveal, a mahogany frame with glazing bars, and the
    workshop lamps warming its lower panes `glow` of the way up."""
    r = wide / 2
    spring = z1 - rise
    _flat_on(p, face, _arched(s - r - 0.24, s + r + 0.24, spring, spring, rise + 0.26), PIANO_STONE)
    _flat_on(p, face, _arched(s - r, s + r, z0, spring, rise), shade(PIANO_BRICK, 0.42))
    f0, f1 = (s - r + 0.1, s + r) if face.lit else (s - r, s + r - 0.1)
    frame = _arched(f0, f1, z0, spring, rise * (f1 - f0) / wide)
    _flat_on(p, face, frame, PIANO_MAHOGANY)
    g0, g1 = f0 + 0.09, f1 - 0.09
    glass = _arched(g0, g1, z0 + 0.08, spring, rise * (g1 - g0) / wide - 0.06)
    _flat_on(p, face, glass, PIANO_GLASS)
    if glow > 0:
        top = z0 + (z1 - z0) * glow
        _pane(p, face, g0, g1, z0 + 0.08, top, (122, 84, 56))
        _pane(p, face, g0, g1, z0 + 0.08, z0 + 0.08 + (top - z0) * 0.45, (170, 110, 62))
    sky = shade(PIANO_GLASS, 1.6)
    p.polygon(
        [face.at(g0, spring), face.at(g0 + (g1 - g0) * 0.6, spring), face.at(g0, spring - 0.9)],
        face.tone(sky),
    )
    mid = (g0 + g1) / 2
    _rod(p, face, (mid, z0 + 0.08), (mid, spring + rise * 0.8), 0.07, PIANO_MAHOGANY)
    z = z0 + 0.7
    while z < spring:
        _rod(p, face, (g0, z), (g1, z), 0.06, PIANO_MAHOGANY)
        z += 0.7
    _rod(p, face, (g0, spring), (g1, spring), 0.08, PIANO_MAHOGANY)
    _pane(p, face, s - 0.17, s + 0.17, z1 - 0.06, z1 + 0.42, shade(PIANO_STONE, 1.04))
    _ledge(p, face, s - r - 0.2, s + r + 0.2, z0, 0.16, 0.16, PIANO_STONE)


def _piano_pilasters(
    p: Painter, face: Face, spots: list[float], z0: float, z1: float, wide: float = 0.6
) -> None:
    """Brick pilasters standing out of a wall at each of `spots` along it from `z0` up to `z1`,
    the shadow each casts on the wall beside it."""
    for s in spots:
        a, b = s - wide / 2, s + wide / 2
        _pane(p, face, a, b, z0, z1, PIANO_BRICK, o=0.16, k=1.06)
        end = b if face.lit else a
        p.polygon(
            [face.at(end, z0), face.at(end, z0, 0.16), face.at(end, z1, 0.16), face.at(end, z1)],
            shade(PIANO_BRICK, 0.7 if face.lit else 0.9),
        )
        if face.lit:
            _shadow(p, face, b, b + 0.25, z0, z1, 0.14)


def _piano_dentils(p: Painter, f: Frame, face: Face, s0: float, s1: float, z: float) -> None:
    """A stone cornice along a wall from `s0` to `s1` at `z`: a frieze, a row of dentils and the
    moulded crown jutting over them, the shadow it casts under it."""
    _pane(p, face, s0, s1, z - 0.9, z - 0.55, PIANO_STONE, k=0.94)
    s = s0 + 0.15
    while s < s1 - 0.1:
        _hall(p, f, face.jut(s, s + 0.14, 0.22), z - 0.42, z - 0.26, PIANO_STONE, PIANO_STONE)
        s += 0.32
    _ledge(p, face, s0, s1, z, 0.45, 0.26, PIANO_STONE)
    _shadow(p, face, s0, s1, z - 1.2, z - 0.3, 0.16)


def _piano_storeys(
    p: Painter,
    f: Frame,
    face: Face,
    bays: list[float],
    width: float,
    rng: random.Random,
    s0: float = 0.0,
    s1: float | None = None,
) -> None:
    """The four storeys of the works along a wall from `s0` to `s1`, with a window centred on each
    of `bays`: brickwork over a stone plinth, a stone band at every floor, tall round-headed
    windows on the ground floor and the top floor and segmental ones between, pilasters between
    the bays, and ivory quoins up its corners."""
    s1 = width if s1 is None else s1
    high = PIANO_EAVES
    _pane(p, face, s0, s1, 0, PIANO_FLOORS[0], PIANO_PLINTH)
    _ledge(p, face, s0, s1, PIANO_FLOORS[0], 0.12, 0.14, shade(PIANO_PLINTH, 1.1))
    gaps = [b + (c - b) / 2 for b, c in pairwise(bays)]
    _piano_pilasters(
        p, face, [g for g in gaps if s0 + 0.4 < g < s1 - 0.4], PIANO_FLOORS[0], high - 1
    )
    for k, s in enumerate(bays):
        if not s0 < s < s1:
            continue
        lit = (k * 7 + 3) % 5
        _piano_window(p, face, s, 1.5, 4.0, 1.7, 0.85, 0.35 if lit < 2 else 0.0)
        _piano_window(p, face, s, 5.0, 7.4, 1.6, 0.35, 0.3 if lit == 2 else 0.0)
        _piano_window(p, face, s, 8.6, 11.0, 1.6, 0.35, 0.3 if lit == 4 else 0.0)
        _piano_window(p, face, s, 12.2, 14.4, 1.5, 0.75)
    for z in PIANO_FLOORS[1:]:
        _ledge(p, face, s0, s1, z, 0.14, 0.2, PIANO_STONE)
    if s0 <= 0:
        _quoins(p, face, 0.0 + 0.6, PIANO_FLOORS[0], high - 0.9, PIANO_STONE)
    if s1 >= width:
        z, n = PIANO_FLOORS[0], 0
        while z + 0.42 <= high - 0.9:
            wide = 0.6 if n % 2 == 0 else 0.36
            _pane(p, face, width - wide, width, z + 0.03, z + 0.4, PIANO_STONE)
            z, n = z + 0.44, n + 1


def _piano_roof(p: Painter, f: Frame, u0: float, u1: float, part: str, rng: random.Random) -> None:
    """The slate roof of the works from `u0` to `u1` along it: its back slope, or its front slope
    with skylights let into it."""
    _, _, v0, v1 = PIANO_BLOCK
    deep = v1 - v0
    e = 0.45
    k = PIANO_RISE / (deep / 2)
    ze = PIANO_EAVES - e * k
    long = u1 - u0
    top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
    if part == "back":
        back = Slope((u1, v1 + e, ze), (-1, 0), (0, -1), k, long, top)
        _roof_plane(p, f, back, shade(PIANO_SLATE, 0.62), "slate", rng)
        return
    front = Slope((u0, v0 - e, ze), (1, 0), (0, 1), k, long, top)
    _roof_plane(p, f, front, PIANO_SLATE, "slate", rng)
    _caps(p, f, front, PIANO_SLATE)
    for a in np.arange(1.6, long - 1.5, 3.25):
        corners = [(a, 2.2), (a + 1.6, 2.2), (a + 1.6, 4.6), (a, 4.6)]
        p.polygon([f.spot(front.spot(*c)) for c in corners], shade(PIANO_IRON, 1.6))
        inner = [(a + 0.12, 2.3), (a + 1.48, 2.3), (a + 1.48, 4.45), (a + 0.12, 4.45)]
        p.polygon([f.spot(front.spot(*c)) for c in inner], (120, 150, 172))
        for b in (3.0, 3.75):
            _bar(
                p,
                f.spot(front.spot(a + 0.12, b)),
                f.spot(front.spot(a + 1.48, b)),
                0.05 * METRE,
                PIANO_IRON,
            )
        _bar(
            p,
            f.spot(front.spot(a + 0.12, 4.45)),
            f.spot(front.spot(a + 0.8, 4.45)),
            0.08 * METRE,
            (214, 232, 240),
        )


def _piano_gable(p: Painter, f: Frame, rng: random.Random) -> None:
    """The gable over the works' shaded end: brick under a coping of ivory stone with a ball on
    its apex and a round window of mahogany in a stone ring."""
    _, u1, v0, v1 = PIANO_BLOCK
    deep = v1 - v0
    m = METRE
    high, ridge = PIANO_EAVES, PIANO_EAVES + PIANO_RISE
    side = Face(f, u1, v0, False)
    p.polygon(
        [side.at(-0.1, high), side.at(deep + 0.1, high), side.at(deep / 2, ridge + 0.5)],
        side.tone(PIANO_BRICK),
    )
    _brickwork(p, Wall(side, deep, high, ridge + 0.4), high, ridge + 0.4, PIANO_BRICK, rng)
    for a, b in (
        (side.at(-0.25, high), side.at(deep / 2, ridge + 0.65)),
        (side.at(deep / 2, ridge + 0.65), side.at(deep + 0.25, high)),
    ):
        _bar(p, a, b, 0.4 * m, shade(PIANO_STONE, 0.86))
    _bar(
        p,
        side.at(-0.25, high + 0.15),
        side.at(deep / 2, ridge + 0.8),
        0.12 * m,
        shade(PIANO_STONE, 1.0),
    )
    bx, by = side.at(deep / 2, ridge + 1.3)
    q = 0.42 * m
    p.ellipse(bx - q, by - q, bx + q, by + q, PIANO_STONE)
    ox, oy = side.at(deep / 2, high + PIANO_RISE * 0.42)
    q = 0.8 * m
    p.ellipse(ox - q * 1.35, oy - q * 1.35, ox + q * 1.35, oy + q * 1.35, side.tone(PIANO_STONE))
    p.ellipse(ox - q, oy - q, ox + q, oy + q, side.tone(PIANO_MAHOGANY))
    p.ellipse(ox - q * 0.8, oy - q * 0.8, ox + q * 0.8, oy + q * 0.8, side.tone(PIANO_GLASS))
    for t in range(4):
        a = math.pi * t / 4
        _bar(
            p,
            (ox - q * 0.8 * math.cos(a), oy - q * 0.8 * math.sin(a)),
            (ox + q * 0.8 * math.cos(a), oy + q * 0.8 * math.sin(a)),
            0.06 * m,
            side.tone(PIANO_MAHOGANY),
        )


def _piano_clock(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """A clock face `r` round on a wall: an ivory dial with black hour marks and hands at ten to
    two in a ring of brass, on a stone roundel."""
    for rr, colour, o in (
        (r * 1.32, PIANO_STONE, 0.02),
        (r * 1.12, PIANO_BRASS, 0.05),
        (r, PIANO_IVORY, 0.07),
    ):
        ring = [
            (s + rr * math.cos(t), z + rr * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 25)[:-1]
        ]
        _flat_on(p, face, ring, colour, o)
    for h in range(12):
        t = math.pi * h / 6
        _rod(
            p,
            face,
            (s + r * 0.78 * math.cos(t), z + r * 0.78 * math.sin(t)),
            (s + r * 0.92 * math.cos(t), z + r * 0.92 * math.sin(t)),
            0.08,
            PIANO_IRON,
            0.08,
        )
    _rod(p, face, (s, z), (s - r * 0.5, z + r * 0.3), 0.12, PIANO_IRON, 0.09)
    _rod(p, face, (s, z), (s + r * 0.36, z + r * 0.68), 0.09, PIANO_IRON, 0.09)


def _piano_door(p: Painter, f: Frame, face: Face, s: float, wide: float, tall: float) -> None:
    """The grand door of the works at the foot of its tower: a round arch of ivory stone with a
    keystone over double doors of polished mahogany, a fanlight lit warm over them, and steps of
    stone before it."""
    r = wide / 2
    spring = tall - r
    _flat_on(p, face, _arched(s - r - 0.45, s + r + 0.45, 0.4, spring, r + 0.45), PIANO_STONE)
    _flat_on(p, face, _arched(s - r, s + r, 0.4, spring, r), shade(PIANO_MAHOGANY, 0.45))
    _flat_on(
        p, face, _arched(s - r + 0.12, s + r - 0.12, spring - 0.1, spring, r - 0.12), PIANO_GLOW
    )
    for k in (-1, 0, 1):
        _rod(p, face, (s, spring), (s + k * r * 0.6, spring + r * 0.75), 0.05, PIANO_MAHOGANY)
    _pane(p, face, s - r + 0.12, s + r - 0.12, 0.4, spring - 0.1, PIANO_MAHOGANY)
    for a, b in ((s - r + 0.25, s - 0.08), (s + 0.08, s + r - 0.25)):
        _pane(p, face, a, b, 0.7, spring * 0.5, PIANO_MAHOGANY, k=0.82)
        _pane(p, face, a, b, spring * 0.55, spring - 0.3, PIANO_MAHOGANY, k=0.82)
    _rod(p, face, (s, 0.4), (s, spring - 0.1), 0.06, shade(PIANO_MAHOGANY, 0.6))
    for d in (-0.18, 0.18):
        x, y = face.at(s + d, spring * 0.52)
        q = 0.07 * METRE
        p.blob(x - q, y - q, x + q, y + q, PIANO_BRASS)
    _pane(p, face, s - 0.2, s + 0.2, tall + 0.3, tall + 0.85, shade(PIANO_STONE, 1.05), 0.03)
    for k, (rise, out) in enumerate(((0.4, 0.5), (0.27, 1.0), (0.14, 1.5))):
        _hall(
            p,
            f,
            face.jut(s - r - 0.6 - 0.3 * k, s + r + 0.6 + 0.3 * k, out),
            0,
            rise,
            PIANO_STONE,
            shade(PIANO_STONE, 1.06),
        )


def _piano_belfry(p: Painter, f: Frame) -> None:
    """The top of the clock tower: a stone belfry with two arched openings to a side, a brass bell
    hanging in its gloom, a cornice and a slate spire flared at its foot under a gilt ball and a
    gilt lyre for a vane."""
    u0, u1, v0, v1 = PIANO_TOWER
    z0 = PIANO_SHAFT
    inset = 0.45
    bu0, bu1, bv0, bv1 = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    z1 = z0 + 3.4
    lit, side = _hall(p, f, (bu0, bu1, bv0, bv1), z0, z1, PIANO_STONE)
    for face, long in ((lit, bu1 - bu0), (side, bv1 - bv0)):
        for s in (long * 0.3, long * 0.7):
            _flat_on(p, face, _arched(s - 0.8, s + 0.8, z0 + 0.6, z1 - 1.4, 0.8), (28, 24, 26))
            _flat_on(
                p, face, _arched(s - 0.8, s + 0.8, z0 + 0.6, z0 + 1.0, 0.0), PIANO_STONE, k=0.9
            )
            bx, by = face.at(s, z1 - 1.45, -0.6)
            q = 0.42 * METRE
            p.polygon(
                [
                    (bx - q * 0.5, by - q * 1.2),
                    (bx + q * 0.5, by - q * 1.2),
                    (bx + q, by + q * 0.2),
                    (bx - q, by + q * 0.2),
                ],
                face.tone(PIANO_BRASS, 0.8),
            )
            _rod(p, face, (s - 0.1, z0 + 0.6), (s + 0.1, z0 + 0.6), 0.1, PIANO_STONE)
        for s in (0.0, long):
            _pane(p, face, s - 0.3 if s else 0, s if s else 0.3, z0, z1, PIANO_STONE, k=1.05)
    for face, long in ((lit, bu1 - bu0), (side, bv1 - bv0)):
        _ledge(p, face, -0.2, long + 0.2, z1 + 0.25, 0.3, 0.35, PIANO_STONE)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    base = z1 + 0.25
    flare = 0.5
    e0, e1, w0, w1 = bu0 - flare, bu1 + flare, bv0 - flare, bv1 + flare
    kick = 0.7
    i0, i1, j0, j1 = bu0 + 0.25, bu1 - 0.25, bv0 + 0.25, bv1 - 0.25
    apex = (cu, cv, base + 6.0)
    _face(
        p,
        f,
        [(e0, w0, base), (e1, w0, base), (i1, j0, base + kick), (i0, j0, base + kick)],
        PIANO_SLATE,
        0.6,
    )
    _face(
        p,
        f,
        [(e1, w0, base), (e1, w1, base), (i1, j1, base + kick), (i1, j0, base + kick)],
        PIANO_SLATE,
        0.6,
    )
    _face(p, f, [(i0, j0, base + kick), (i1, j0, base + kick), apex], PIANO_SLATE, 0.6)
    _face(p, f, [(i1, j0, base + kick), (i1, j1, base + kick), apex], PIANO_SLATE, 0.6)
    for k in range(1, 9):
        t = k / 9
        za = base + kick + (apex[2] - base - kick) * t
        a = (i0 + (cu - i0) * t, j0 + (cv - j0) * t, za)
        b = (i1 + (cu - i1) * t, j0 + (cv - j0) * t, za)
        c = (i1 + (cu - i1) * t, j1 + (cv - j1) * t, za)
        _rod3(p, f, a, b, 0.04, shade(PIANO_SLATE, 0.75))
        _rod3(p, f, b, c, 0.04, shade(PIANO_SLATE, 0.6))
    _rod3(p, f, (i1, j0, base + kick), apex, 0.14, shade(PIANO_SLATE, 1.25))
    _turned3(p, f, apex, [(0.0, 0.0), (0.2, 0.32), (0.5, 0.32), (0.7, 0.0)], PIANO_BRASS)
    _piano_lyre(p, f, (cu, cv, apex[2] + 0.7))


def _piano_lyre(p: Painter, f: Frame, foot: tuple[float, float, float]) -> None:
    """A gilt lyre standing on its rod at `foot` for a weather vane, turned to face the viewer: its
    two horns curling up and out, the yoke across them and its strings."""
    u, v, z = foot
    _rod3(p, f, foot, (u, v, z + 0.6), 0.1, PIANO_IRON)

    def at(x: float, h: float) -> tuple[float, float, float]:
        return u + x * 0.7071, v + x * 0.7071, z + 0.6 + h

    left = [at(-0.2 - 0.75 * math.sin(math.pi * t), 2.4 * t) for t in np.linspace(0, 1, 11)]
    right = [at(0.2 + 0.75 * math.sin(math.pi * t), 2.4 * t) for t in np.linspace(0, 1, 11)]
    left += [at(-0.05, 2.6), at(-0.25, 2.75)]
    right += [at(0.05, 2.6), at(0.25, 2.75)]
    for horn in (left, right):
        for a, b in pairwise(horn):
            _rod3(p, f, a, b, 0.26, PIANO_BRASS)
    _rod3(p, f, at(-0.7, 2.0), at(0.7, 2.0), 0.2, PIANO_BRASS)
    _rod3(p, f, at(-0.3, 0.0), at(0.3, 0.0), 0.26, PIANO_BRASS)
    for x in (-0.18, 0.0, 0.18):
        _rod3(p, f, at(x, 0.1), at(x, 1.95), 0.05, shade(PIANO_BRASS, 1.25))


def _piano_tower(p: Painter, f: Frame, rng: random.Random) -> None:
    """The clock tower standing out of the works' front: brick with ivory quoins and bands, the
    grand door at its foot, a tall window on each floor, clock faces on its two sides under a
    cornice, and the belfry and spire over them."""
    u0, u1, v0, v1 = PIANO_TOWER
    high = PIANO_SHAFT
    lit, side = _hall(p, f, (u0, u1, v0, v1), 0, high, PIANO_BRICK)
    wide, deep = u1 - u0, v1 - v0
    for face, long in ((lit, wide), (side, deep)):
        _brickwork(p, Wall(face, long, high), PIANO_FLOORS[0], high, PIANO_BRICK, rng)
        _pane(p, face, 0, long, 0, PIANO_FLOORS[0], PIANO_PLINTH)
        _ledge(p, face, 0, long, PIANO_FLOORS[0], 0.12, 0.14, shade(PIANO_PLINTH, 1.1))
        z, n = PIANO_FLOORS[0], 0
        while z + 0.42 <= high - 1.0:
            w = 0.66 if n % 2 == 0 else 0.4
            _pane(p, face, 0, w, z + 0.03, z + 0.4, PIANO_STONE)
            _pane(p, face, long - w, long, z + 0.03, z + 0.4, PIANO_STONE)
            z, n = z + 0.44, n + 1
        for z in PIANO_FLOORS[1:] + (PIANO_EAVES,):
            _ledge(p, face, 0, long, z, 0.16, 0.22, PIANO_STONE)
    _piano_door(p, f, lit, wide / 2, 2.6, 4.1)
    _piano_window(p, lit, wide / 2, 5.0, 7.6, 1.9, 0.95, 0.4)
    for s in (wide / 2 - 0.95, wide / 2 + 0.95):
        _piano_window(p, lit, s, 8.6, 11.0, 1.2, 0.6)
    _piano_window(p, lit, wide / 2, 12.2, 14.6, 1.7, 0.85)
    _piano_window(p, side, deep * 0.18 + 0.5, 12.2, 14.4, 1.2, 0.6)
    for face, long in ((lit, wide), (side, deep)):
        s = long / 2 if face.lit else long * 0.42
        _piano_window(p, face, s, 15.8, 17.0, 1.0, 0.5)
        _piano_clock(p, face, s, 19.0, 1.35)
        _piano_dentils(p, f, face, 0, long, high)
    _piano_belfry(p, f)


def _piano_works(p: Painter, f: Frame, rng: random.Random, part: str) -> None:
    """The main block of the works, its `part` left of the tower or right of it, drawn either
    side of the tower so each stands in front of what it hides."""
    u0, u1, v0, v1 = PIANO_BLOCK
    t0, t1, *_ = PIANO_TOWER
    long, deep = u1 - u0, v1 - v0
    lit = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    bays = [1.85 + 3.25 * k for k in range(8)]
    if part == "left":
        _piano_roof(p, f, u0, u1, "back", rng)
        _hall(p, f, (u0, t1, v0, v1), 0, PIANO_EAVES, PIANO_BRICK)
        _brickwork(p, Wall(lit, t1, PIANO_EAVES), PIANO_FLOORS[0], PIANO_EAVES, PIANO_BRICK, rng)
        _piano_storeys(p, f, lit, bays, long, rng, 0, t0)
        _piano_dentils(p, f, lit, 0, t0 + 0.3, PIANO_EAVES)
        _piano_roof(p, f, u0 - 0.45, t1, "front", rng)
        return
    _hall(p, f, (t1, u1, v0, v1), 0, PIANO_EAVES, PIANO_BRICK)
    right = Face(f, t1, v0, True)
    _brickwork(p, Wall(right, u1 - t1, PIANO_EAVES), PIANO_FLOORS[0], PIANO_EAVES, PIANO_BRICK, rng)
    _brickwork(p, Wall(side, deep, PIANO_EAVES), PIANO_FLOORS[0], PIANO_EAVES, PIANO_BRICK, rng)
    _piano_storeys(p, f, lit, bays, long, rng, t1, long)
    _piano_storeys(p, f, side, [2.2, 6.0, 9.8], deep, rng)
    _piano_dentils(p, f, lit, t1 - 0.2, long, PIANO_EAVES)
    _piano_dentils(p, f, side, 0, deep, PIANO_EAVES)
    _piano_roof(p, f, t1, u1, "front", rng)
    _piano_gable(p, f, rng)


def _piano_case() -> list[tuple[float, float]]:
    """The outline of a grand piano's case seen from above, (along, across) in metres from the
    bass corner of its keyboard: the straight spine, the tail and the curved bentside."""
    return [
        (0.0, 0.0),
        (2.72, 0.0),
        (2.78, 0.12),
        (2.72, 0.28),
        (2.55, 0.42),
        (2.3, 0.55),
        (2.0, 0.72),
        (1.7, 0.95),
        (1.4, 1.22),
        (1.1, 1.42),
        (0.8, 1.5),
        (0.0, 1.5),
    ]


def _piano_grand(
    p: Painter,
    f: Frame,
    origin: tuple[float, float, float],
    along: tuple[float, float],
    lid: float = 0.8,
    size: float = 1.0,
) -> None:
    """A black lacquered concert grand 2.8 m long, `size` times that, standing on three legs with
    the bass end of its keyboard at `origin` and its tail running `along` (u, v) from there: the
    curved case with a gloss on it, the gilt iron frame and the strings in it, the keys of ivory
    and ebony, and the lid raised `lid` radians on its stick."""
    ou, ov, oz = origin
    au, av = along
    bu, bv = av, -au
    k = size

    def at(a: float, b: float, z: float) -> tuple[float, float, float]:
        return ou + (a * au + b * bu) * k, ov + (a * av + b * bv) * k, oz + z * k

    rim = _piano_case()
    low, high = 0.62, 1.0
    for a, b in ((0.18, 0.18), (0.18, 1.32), (2.4, 0.3)):
        _rod3(p, f, at(a, b, 0.0), at(a, b, low), 0.13 * k, PIANO_LACQUER)
        _rod3(p, f, at(a, b, 0.0), at(a, b, 0.06), 0.16 * k, PIANO_BRASS)
    for d in (-0.08, 0.08):
        _rod3(p, f, at(0.25, 0.75 + d, 0.08), at(0.25, 0.75 + d, low), 0.04 * k, PIANO_LACQUER)
    _rod3(p, f, at(0.25, 0.62, 0.06), at(0.25, 0.88, 0.06), 0.06 * k, PIANO_BRASS)
    for (a0, b0), (a1, b1) in pairwise(rim + rim[:1]):
        quad = [at(a0, b0, low), at(a1, b1, low), at(a1, b1, high), at(a0, b0, high)]
        _face(p, f, quad, PIANO_LACQUER, None, 1.25)
    shine = [at(a, b, high - 0.08) for a, b in rim[1:5]]
    for q0, q1 in pairwise(shine):
        _rod3(p, f, q0, q1, 0.035 * k, (120, 118, 126))
    _flat(p, f, [at(a, b, high) for a, b in rim], (60, 40, 30))
    inner = [(min(max(a, 0.1), 2.66), b * 0.92 + 0.06) for a, b in rim]
    _flat(p, f, [at(a, b, high - 0.05) for a, b in inner], (214, 172, 84))
    for n in range(9):
        b = 0.15 + n * 0.14
        _rod3(
            p,
            f,
            at(0.25, b, high - 0.02),
            at(2.3 - 0.9 * (b / 1.5) ** 1.5, b * 0.7 + 0.05, high - 0.02),
            0.02 * k,
            (240, 226, 180),
        )
    for n in range(3):
        a = 0.6 + n * 0.6
        _flat(
            p,
            f,
            [
                at(a, 0.12, high - 0.04),
                at(a + 0.12, 0.12, high - 0.04),
                at(a + 0.12, 1.3 - a * 0.3, high - 0.04),
                at(a, 1.3 - a * 0.3, high - 0.04),
            ],
            (176, 134, 60),
        )
    _face(
        p,
        f,
        [at(-0.34, 0.0, 0.66), at(-0.34, 1.5, 0.66), at(-0.34, 1.5, 0.78), at(-0.34, 0.0, 0.78)],
        PIANO_LACQUER,
        None,
        1.3,
    )
    _flat(
        p,
        f,
        [at(-0.32, 0.06, 0.78), at(0.0, 0.06, 0.78), at(0.0, 1.44, 0.78), at(-0.32, 1.44, 0.78)],
        PIANO_IVORY,
    )
    for n in range(18):
        b = 0.1 + n * 0.075
        if n % 7 in (2, 6):
            continue
        _flat(
            p,
            f,
            [at(-0.14, b, 0.8), at(0.0, b, 0.8), at(0.0, b + 0.04, 0.8), at(-0.14, b + 0.04, 0.8)],
            PIANO_LACQUER,
        )
    for b in (0.0, 1.46):
        _flat(
            p,
            f,
            [at(-0.34, b, 0.66), at(0.0, b, 0.66), at(0.0, b, high), at(-0.34, b, 0.82)],
            PIANO_LACQUER,
        )
    _flat(
        p,
        f,
        [at(0.0, 0.06, 0.82), at(0.0, 1.44, 0.82), at(0.05, 1.44, 1.05), at(0.05, 0.06, 1.05)],
        PIANO_LACQUER,
    )

    def lifted(a: float, b: float) -> tuple[float, float, float]:
        return at(a, b * math.cos(lid), high + 0.03 + b * math.sin(lid))

    _rod3(p, f, at(1.2, 1.3, high), lifted(1.2, 1.05), 0.05 * k, PIANO_LACQUER)
    _face(p, f, [lifted(a, b) for a, b in rim], PIANO_LACQUER, None, 1.4)
    gloss = [lifted(a, b) for a, b in ((0.35, 0.25), (2.0, 0.25), (1.5, 0.55), (0.35, 0.62))]
    p.glaze([f.at(*q) for q in gloss], (255, 255, 255), 0.14)
    for a0, alpha in ((0.45, 0.42), (1.05, 0.26)):
        streak = [
            lifted(a, b)
            for a, b in ((a0, 1.1), (a0 + 0.35, 1.1), (a0 + 0.95, 0.2), (a0 + 0.6, 0.2))
        ]
        p.glaze([f.at(*q) for q in streak], (255, 255, 255), alpha)
    edge = [lifted(a, b) for a, b in rim[:6]]
    for q0, q1 in pairwise(edge):
        _rod3(p, f, q0, q1, 0.04 * k, (110, 108, 118))


def _piano_stool(p: Painter, f: Frame, u: float, v: float, size: float = 1.0) -> None:
    """A piano stool of black lacquer with a seat of red velvet, `size` times life size, standing
    on the showroom floor at (u, v)."""
    k = size
    z = 0.5
    for du, dv in ((-0.2, -0.15), (0.2, -0.15), (0.2, 0.15), (-0.2, 0.15)):
        a = (u + du * k, v + dv * k, z)
        _rod3(p, f, a, (a[0], a[1], z + 0.45 * k), 0.06 * k, PIANO_LACQUER)
    _block(
        p,
        f,
        _straight(u - 0.28 * k, v + 0.2 * k, z),
        (0, 0.56 * k),
        (0, 0.4 * k),
        (0.45 * k, 0.55 * k),
        PIANO_CARPET,
        shade(PIANO_CARPET, 1.15),
        0.7,
    )


def _piano_palm(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, z: float = 0.5
) -> None:
    """A potted palm 2 m tall in a brass jardiniere standing `z` up at (u, v), its fronds arching
    out and down."""
    _turned3(p, f, (u, v, z), [(0.0, 0.22), (0.45, 0.3), (0.55, 0.26)], PIANO_BRASS)
    m = METRE
    x, y = f.at(u, v, z + 0.55)
    _bar(p, (x, y), (x, y - 1.2 * m), 0.1 * m, (110, 84, 52))
    top = (x, y - 1.25 * m)
    for n in range(9):
        t = math.pi * n / 8
        reach = rng.uniform(0.7, 1.0) * m
        tip = (x - math.cos(t) * reach, top[1] + (0.5 + 0.3 * math.sin(t)) * m)
        mid = (x - math.cos(t) * reach * 0.55, top[1] - 0.25 * m * math.sin(t) - 0.1 * m)
        tone = shade(PIANO_PALM, 0.85 + 0.25 * math.sin(t))
        _bar(p, top, mid, 0.16 * m, tone)
        _bar(p, mid, tip, 0.12 * m, tone)


def _piano_glazing_bar(
    p: Painter,
    f: Frame,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    wide: float,
    colour: RGB,
    alpha: float,
) -> None:
    """A thin glazing bar of a glass roof from `a` to `b`, `wide` metres across, seen through
    the glass as `alpha` of its colour so what stands under the roof still shows."""
    (ax, ay), (bx, by) = f.at(*a), f.at(*b)
    length = math.hypot(bx - ax, by - ay) or 1.0
    h = wide * METRE / 2
    nx, ny = -(by - ay) / length * h, (bx - ax) / length * h
    p.glaze(
        [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)],
        colour,
        alpha,
    )


def _piano_showroom(p: Painter, f: Frame, rng: random.Random) -> None:
    """The glazed showroom before the works: a pavilion of black cast iron and plate glass on an
    ivory plinth, a gilt line along its frieze and a gilt cresting on its glass roof; through
    its glass a floor of pale marble, a red carpet and palms in brass pots, and on the carpet the
    black grand piano with its lid raised and its stool, drawn bigger than life (BEAST) so it
    reads from afar as the animals of a farm do."""
    u0, u1, v0, v1 = PIANO_SHOWROOM
    plinth, eave = 0.5, 5.0
    _hall(p, f, (u0 - 0.2, u1 + 0.2, v0 - 0.2, v1), 0, plinth, PIANO_STONE, PIANO_MARBLE)
    floor = [(u0, v0, plinth), (u1, v0, plinth), (u1, v1, plinth), (u0, v1, plinth)]
    _flat(p, f, floor, PIANO_MARBLE)
    for n in range(1, 8):
        u = u0 + (u1 - u0) * n / 8
        _rod3(p, f, (u, v0, plinth), (u, v1, plinth), 0.03, shade(PIANO_MARBLE, 0.9))
    for n in range(1, 6):
        v = v0 + (v1 - v0) * n / 6
        _rod3(p, f, (u0, v, plinth), (u1, v, plinth), 0.03, shade(PIANO_MARBLE, 0.9))
    rug = (u1 - 2.3, u1 - 0.5, v0 + 1.9, v0 + 4.0)
    ru0, ru1, rv0, rv1 = rug
    _flat(
        p,
        f,
        [(ru0, rv0, plinth), (ru1, rv0, plinth), (ru1, rv1, plinth), (ru0, rv1, plinth)],
        PIANO_CARPET,
    )
    for s in np.linspace(v0, v1, 4):
        _rod3(p, f, (u0, s, plinth), (u0, s, eave), 0.07, PIANO_IRON)
    _rod3(p, f, (u0, v0, eave), (u0, v1, eave), 0.2, PIANO_IRON)
    _rod3(p, f, (u0, v1, eave), (u1, v1, eave), 0.2, PIANO_IRON)
    _piano_palm(p, f, u0 + 0.8, v1 - 0.8, rng)
    _piano_palm(p, f, u1 - 0.8, v1 - 0.8, rng)
    big = 1.8
    _piano_grand(p, f, (u1 - 2.4, v0 + 1.6, plinth), (-1.0, 0.0), 0.8, big)
    _piano_stool(p, f, u1 - 1.5, v0 + 2.9, big)
    _piano_palm(p, f, u0 + 0.8, v0 + 0.8, rng)
    front = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, plinth, plinth + 0.7, PIANO_STONE)
        _ledge(p, face, -0.05, long + 0.05, plinth + 0.78, 0.12, 0.1, shade(PIANO_STONE, 1.04))
        p.glaze(
            [
                face.at(0, plinth + 0.8),
                face.at(long, plinth + 0.8),
                face.at(long, eave),
                face.at(0, eave),
            ],
            PIANO_PANE,
            0.07,
        )
        count = round(long / 2.1)
        for n in range(count):
            a = long * (n + 0.35) / count
            p.glaze(
                [
                    face.at(a, eave - 0.3),
                    face.at(a + 0.18, eave - 0.3),
                    face.at(a - 0.5, plinth + 1.6),
                    face.at(a - 0.68, plinth + 1.6),
                ],
                (255, 255, 255),
                0.1,
            )
        for n in range(count + 1):
            s = long * n / count
            corner = n in (0, count)
            _rod(p, face, (s, plinth + 0.8), (s, eave), 0.2 if corner else 0.07, PIANO_IRON)
            if not corner:
                _rod(p, face, (s - 0.12, eave - 0.5), (s + 0.12, eave - 0.5), 0.05, PIANO_BRASS)
        _rod(p, face, (0, eave - 0.7), (long, eave - 0.7), 0.05, PIANO_IRON)
        _pane(p, face, 0, long, eave, eave + 0.4, PIANO_IRON)
        _rod(p, face, (0, eave + 0.2), (long, eave + 0.2), 0.08, PIANO_BRASS)
        _ledge(p, face, -0.1, long + 0.1, eave + 0.5, 0.14, 0.1, PIANO_IRON)
    cv = (v0 + v1) / 2
    rise = 1.8
    ze = eave + 0.5
    ridge = ((u0 + (v1 - v0) / 2, cv, ze + rise), (u1 - (v1 - v0) / 2, cv, ze + rise))
    corner_l, corner_r, back_r = (u0, v0, ze), (u1, v0, ze), (u1, v1, ze)
    p.glaze([f.at(*q) for q in (corner_l, corner_r, ridge[1], ridge[0])], PIANO_PANE, 0.1)
    p.glaze([f.at(*q) for q in (corner_r, back_r, ridge[1])], PIANO_PANE, 0.08)
    for t in np.linspace(0, 1, 6)[1:-1]:
        foot = (u0 + (u1 - u0) * t, v0, ze)
        top = (ridge[0][0] + (ridge[1][0] - ridge[0][0]) * t, cv, ridge[0][2])
        _piano_glazing_bar(p, f, foot, top, 0.06, PIANO_BRASS, 0.55)
    _piano_glazing_bar(p, f, (u1, (v0 + v1) / 2, ze), ridge[1], 0.06, PIANO_BRASS, 0.55)
    for q in (corner_l, corner_r):
        _rod3(p, f, q, ridge[0] if q is corner_l else ridge[1], 0.1, PIANO_IRON)
    _rod3(p, f, ridge[0], ridge[1], 0.14, PIANO_IRON)
    for t in np.linspace(0, 1, 11):
        x = ridge[0][0] + (ridge[1][0] - ridge[0][0]) * t
        _rod3(p, f, (x, cv, ridge[0][2]), (x, cv, ridge[0][2] + 0.45), 0.06, PIANO_BRASS)
    _rod3(
        p,
        f,
        (ridge[0][0], cv, ridge[0][2] + 0.32),
        (ridge[1][0], cv, ridge[0][2] + 0.32),
        0.06,
        PIANO_BRASS,
    )
    for end in ridge:
        _turned3(p, f, end, [(0.0, 0.08), (0.5, 0.08), (0.65, 0.2), (0.9, 0.0)], PIANO_BRASS)


def _piano_plank_stack(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    long: float,
    wide: float,
    layers: int,
    wood: RGB,
    roofed: bool,
    rng: random.Random,
) -> None:
    """A stack of planks seasoning in the open on bearers: `layers` courses of boards `long`
    along u, each laid on stickers so the air passes between them, the ends of the boards
    showing, and a pent of old boards on top to keep the rain off if `roofed`."""
    lit = Face(f, u, v, True)
    side = Face(f, u + long, v, False)
    for s in (0.3, long - 0.3):
        _hall(p, f, (u + s - 0.15, u + s + 0.15, v, v + wide), 0, 0.3, (96, 84, 70), (110, 96, 80))
    course, gap = 0.12, 0.07
    z = 0.3
    for k in range(layers):
        tone = shade(wood, rng.uniform(0.93, 1.05))
        _hall(p, f, (u, u + long, v, v + wide), z, z + course, tone, shade(tone, 1.08))
        for s in np.linspace(0.05, wide - 0.05, 6)[1:-1]:
            _rod(p, side, (s, z + 0.01), (s, z + course - 0.01), 0.02, shade(tone, 0.65))
        z += course
        if k < layers - 1:
            for s in (0.25, long / 2, long - 0.25):
                _hall(
                    p,
                    f,
                    (u + s - 0.05, u + s + 0.05, v, v + wide),
                    z,
                    z + gap,
                    shade(tone, 0.8),
                    None,
                )
            _pane(p, lit, 0.0, long, z, z + gap, (54, 44, 36))
            _pane(p, side, 0.0, wide, z, z + gap, (54, 44, 36))
            for s in (0.25, long / 2, long - 0.25):
                _pane(p, lit, s - 0.05, s + 0.05, z, z + gap, shade(tone, 0.8))
            z += gap
    if roofed:
        o = 0.25
        a = (u - o, v - o, z + 0.1)
        b = (u + long + o, v - o, z + 0.1)
        c = (u + long + o, v + wide + o, z + 0.4)
        d = (u - o, v + wide + o, z + 0.4)
        boards = (156, 150, 138)
        _face(p, f, [a, b, c, d], boards, 0.7)
        for t in np.linspace(0.12, 0.88, 7):
            _rod3(
                p,
                f,
                (a[0] + (b[0] - a[0]) * t, a[1], a[2]),
                (d[0] + (c[0] - d[0]) * t, d[1], d[2]),
                0.03,
                shade(boards, 0.75),
            )
        _face(p, f, [a, b, (b[0], b[1], b[2] - 0.08), (a[0], a[1], a[2] - 0.08)], boards, 0.7)


def _piano_timber_yard(p: Painter, f: Frame, rng: random.Random) -> None:
    """The timber yard beside the works: planks of spruce for soundboards, maple and mahogany
    stacked to season for years in rows on a ground of trodden sawdust, with alleys between."""
    u0, u1, v0, v1 = 26.6, 36.4, -0.8, 12.4
    _flat(p, f, [(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], PIANO_SAWDUST)
    for _ in range(14):
        u, v = 27 + rng.uniform(0, 9), rng.uniform(-0.5, 12)
        _rod3(p, f, (u, v, 0), (u + rng.uniform(0.8, 1.6), v, 0), 0.08, shade(PIANO_SAWDUST, 0.88))
    rows = ((27.5, 8.4), (32.3, 8.4), (27.5, 4.3), (32.3, 4.3), (27.5, 0.2), (32.3, 0.2))
    woods = (PIANO_SPRUCE, PIANO_MAPLE, PIANO_REDWOOD, PIANO_SPRUCE, PIANO_MAPLE, PIANO_REDWOOD)
    for k, ((u, v), wood) in enumerate(zip(rows, woods, strict=True)):
        layers = 8 + (k * 5) % 4
        _piano_plank_stack(p, f, u, v, 3.6, 2.2, layers, wood, k in (0, 1, 3), rng)


def _piano_ground(p: Painter, f: Frame) -> None:
    """The forecourt of the works paved in grey setts, worn paler where the drays turn in."""
    edge = shade(PIANO_PAVING, 0.7)
    _flat(p, f, [(-0.6, -7.0, 0), (26.6, -7.0, 0), (26.6, 12.4, 0), (-0.6, 12.4, 0)], edge)
    _flat(p, f, [(-0.4, -6.8, 0), (26.6, -6.8, 0), (26.6, 12.4, 0), (-0.4, 12.4, 0)], PIANO_PAVING)
    for k in range(1, 12):
        v = -6.8 + k * 0.56
        _rod3(p, f, (-0.4, v, 0), (26.6, v, 0), 0.03, shade(PIANO_PAVING, 0.88))
    for k in range(1, 48):
        u = -0.4 + k * 0.56
        _rod3(p, f, (u, -6.8, 0), (u, -0.2, 0), 0.02, shade(PIANO_PAVING, 0.93))


def _lux_lamp(p: Painter, f: Frame, u: float, v: float, glass: RGB = PIANO_GLOW) -> None:
    """A cast-iron street lamp 4 m tall on a fluted foot, its glass lantern lit."""
    _rod3(p, f, (u, v, 0), (u, v, 0.6), 0.32, PIANO_IRON)
    _rod3(p, f, (u, v, 0.6), (u, v, 3.5), 0.14, PIANO_IRON)
    _rod3(p, f, (u - 0.25, v + 0.25, 3.3), (u + 0.25, v - 0.25, 3.3), 0.08, PIANO_IRON)
    x, y = f.at(u, v, 3.5)
    m = METRE
    p.polygon(
        [
            (x - 0.22 * m, y),
            (x + 0.22 * m, y),
            (x + 0.32 * m, y - 0.7 * m),
            (x - 0.32 * m, y - 0.7 * m),
        ],
        glass,
    )
    _bar(p, (x, y), (x, y - 0.7 * m), 0.05 * m, PIANO_IRON)
    p.polygon(
        [(x - 0.42 * m, y - 0.7 * m), (x + 0.42 * m, y - 0.7 * m), (x, y - 1.05 * m)], PIANO_IRON
    )


def _lux_ellipse(
    p: Painter,
    f: Frame,
    at,
    a: float,
    h: float,
    ra: float,
    rh: float,
    colour: RGB,
    tilt: float = 0.0,
    s: float = 0.0,
) -> None:
    """An ellipse `ra` by `rh` round (a, h) in the upright plane of a local frame `at`, `s` out of
    it towards the viewer, turned `tilt` radians: a horse's barrel or head seen from the side."""
    c, d = math.cos(tilt), math.sin(tilt)
    points = []
    for t in np.linspace(0, 2 * math.pi, 19)[:-1]:
        x, y = ra * math.cos(t), rh * math.sin(t)
        points.append(f.at(*at(a + x * c - y * d, s, h + x * d + y * c)))
    p.polygon(points, colour)


def _lux_horse(p: Painter, f: Frame, at, coat: RGB, mane: RGB) -> None:
    """A draught horse at its true size standing in a local frame `at`, its head towards +a: a
    barrel of a body on four legs with dark hooves and feathered fetlocks, an arched neck under a
    dark mane, a long head with its ears pricked, a dark tail, and its collar and harness."""
    far, near = shade(coat, 0.72), coat
    for a, s in ((-0.5, -0.22), (0.62, -0.22)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 1.0), 0.16, far)
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.12), 0.2, (40, 36, 34))
    _rod3(p, f, at(-0.85, 0, 1.45), at(-1.02, 0, 0.75), 0.18, mane)
    _lux_ellipse(p, f, at, 0.0, 1.25, 0.82, 0.36, near)
    _lux_ellipse(p, f, at, -0.55, 1.32, 0.38, 0.38, shade(near, 1.04))
    _lux_ellipse(p, f, at, 0.55, 1.3, 0.36, 0.36, near)
    _lux_ellipse(p, f, at, -0.05, 1.42, 0.62, 0.12, shade(near, 1.16))
    neck = [at(0.45, 0, 1.45), at(0.85, 0, 2.05), at(1.08, 0, 2.02), at(0.95, 0, 1.25)]
    p.polygon([f.at(*q) for q in neck], near)
    _rod3(p, f, at(0.5, 0, 1.62), at(0.9, 0, 2.12), 0.14, mane)
    _lux_ellipse(p, f, at, 1.22, 1.88, 0.34, 0.13, near, tilt=-0.75)
    _lux_ellipse(p, f, at, 1.4, 1.68, 0.09, 0.09, shade(near, 0.7))
    _rod3(p, f, at(0.98, 0, 2.08), at(0.96, 0, 2.3), 0.07, near)
    for a, s in ((-0.62, 0.22), (0.5, 0.22)):
        _rod3(p, f, at(a, s, 0.0), at(a, s, 1.05), 0.17, near)
        _rod3(p, f, at(a, s, 0.0), at(a, s, 0.14), 0.22, (40, 36, 34))
        _rod3(p, f, at(a, s, 0.12), at(a, s, 0.26), 0.2, (232, 226, 214))
    _rod3(p, f, at(0.62, 0.05, 1.05), at(0.78, 0.05, 1.9), 0.2, (46, 34, 28))
    _rod3(p, f, at(0.7, 0.05, 1.45), at(-0.4, 0.05, 1.45), 0.07, (46, 34, 28))
    _rod3(p, f, at(-0.1, 0.05, 1.62), at(-0.1, 0.05, 0.92), 0.12, (46, 34, 28))
    _rod3(p, f, at(0.72, 0.06, 1.25), at(0.86, 0.06, 1.95), 0.06, PIANO_BRASS)


def _lux_wheel(p: Painter, f: Frame, at, a: float, s: float, r: float, colour: RGB) -> None:
    """A spoked wheel `r` round standing at `a` along a local frame `at`, `s` out towards the
    viewer: a rim, twelve spokes and a hub."""
    rim = [at(a + r * math.cos(t), s, r + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]
    for q0, q1 in pairwise(rim):
        _rod3(p, f, q0, q1, 0.09, shade(colour, 0.7))
    for n in range(12):
        t = math.pi * n / 6
        _rod3(
            p,
            f,
            at(a, s, r),
            at(a + r * 0.9 * math.cos(t), s, r + r * 0.9 * math.sin(t)),
            0.04,
            colour,
        )
    _turned_hub = [
        at(a + 0.1 * math.cos(t), s + 0.02, r + 0.1 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1]
    ]
    p.polygon([f.at(*q) for q in _turned_hub], shade(colour, 0.6))


def _piano_dray(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A dray of the works standing along the forecourt at (u, v), a big crate of pale pine on it
    holding a grand piano for the station, and a bay horse in its shafts."""
    at = _straight(u, v)
    body = (40, 52, 44)
    for a in (0.7, 2.7):
        _lux_wheel(p, f, at, a, -0.75, 0.5 if a < 1 else 0.42, body)
    _block(p, f, at, (0.0, 3.4), (-0.72, 0.72), (0.9, 1.08), body, shade(body, 1.2), 0.7)
    _block(
        p, f, at, (0.1, 3.3), (-0.6, 0.6), (1.08, 1.12), shade(body, 1.3), shade(body, 1.3), None
    )
    crate = (214, 184, 132)
    _block(p, f, at, (0.2, 3.2), (-0.45, 0.45), (1.12, 2.7), crate, shade(crate, 1.08), 0.75)
    for a in (0.25, 1.7, 3.15):
        _rod3(p, f, at(a, 0.46, 1.12), at(a, 0.46, 2.7), 0.12, shade(crate, 0.86))
    for z in (1.2, 2.62):
        _rod3(p, f, at(0.2, 0.46, z), at(3.2, 0.46, z), 0.12, shade(crate, 0.86))
    _rod3(p, f, at(0.25, 0.46, 1.2), at(1.7, 0.46, 2.62), 0.1, shade(crate, 0.86))
    _rod3(p, f, at(1.7, 0.46, 1.2), at(3.15, 0.46, 2.62), 0.1, shade(crate, 0.86))
    _rod3(p, f, at(3.21, 0.45, 1.9), at(3.21, -0.45, 1.9), 0.1, shade(crate, 0.8))
    for side in (-0.45, 0.45):
        _rod3(p, f, at(3.3, side, 1.0), at(5.6, side * 0.85, 1.2), 0.07, (70, 56, 44))
    _lux_horse(p, f, _straight(u + 4.9, v), (128, 78, 48), (44, 34, 30))
    for a in (0.7, 2.7):
        _lux_wheel(p, f, at, a, 0.75, 0.5 if a < 1 else 0.42, body)


def _piano_frame() -> tuple[Painter, Frame]:
    p = Painter(48, 50, (24, 38))
    u, v = 17.5, 2.5
    return p, Frame(-(u + v) * METRE, -(u - v) * METRE / 2)


def piano_factory() -> Sprite:
    """A grand piano works of the nineteenth century: four storeys of red brick dressed in ivory
    stone with round-arched windows in mahogany frames, a clock tower over its door with a stone
    belfry and a slate spire under a gilt lyre, a timber yard of spruce, maple and mahogany
    seasoning in stacks beside it, and before it a glazed showroom of black cast iron with a gilt
    cresting where a black lacquered grand piano stands with its lid raised among palms."""
    rng = random.Random(1853)
    p, f = _piano_frame()
    _piano_ground(p, f)
    _piano_works(p, f, rng, "left")
    _piano_showroom(p, f, rng)
    _piano_tower(p, f, rng)
    _piano_works(p, f, rng, "right")
    _piano_timber_yard(p, f, rng)
    tu0, tu1, tv0, _ = PIANO_TOWER
    for u in (tu0 + 1.4, tu1 - 1.4):
        _lux_lamp(p, f, u, tv0 - 2.2)
    _piano_dray(p, f, 17.2, -4.2, rng)
    return p.sprite()


FASHION_STONE: RGB = (238, 228, 208)
FASHION_DRESSING: RGB = (246, 238, 222)
FASHION_ZINC: RGB = (70, 76, 92)
FASHION_SLATE: RGB = (50, 52, 64)
FASHION_BLACK: RGB = (26, 24, 30)
FASHION_GOLD: RGB = (234, 192, 88)
FASHION_BLUSH: RGB = (226, 150, 164)
FASHION_GLOW: RGB = (252, 238, 212)
FASHION_GLASS: RGB = (52, 62, 80)
FASHION_SKYLIGHT: RGB = (178, 204, 220)
FASHION_PAVEMENT: RGB = (204, 196, 180)
FASHION_SETTS: RGB = (132, 128, 124)
FASHION_VELVET: RGB = (176, 60, 86)
FASHION_SKIN: RGB = (240, 218, 200)
# The silks of the gowns in the windows: blush, ivory, champagne, lilac, powder blue and rose.
FASHION_SILKS: tuple[RGB, ...] = (
    (244, 190, 200),
    (250, 246, 234),
    (238, 214, 170),
    (200, 176, 220),
    (180, 204, 230),
    (220, 112, 138),
)

# The fashion house in metres: its footprint, the corner cut off it facing the street, the tops
# of its floors and its cornice, and the dome over its corner.
FASHION_U, FASHION_V = 24.0, 15.0
FASHION_CUT = 4.0
FASHION_FLOORS = (5.6, 9.2, 12.4, 15.4)
FASHION_CORNICE = 15.8
FASHION_BREAK = 18.8
FASHION_DOME = (19.9, 4.1, 2.8)


@dataclass(frozen=True)
class FashionSide:
    """A wall of the fashion house in metres, running any way on the ground: `s` along it from
    its start (u, v) in the direction (du, dv), `z` up and `o` out of it towards the street; lit
    and toned `k` as bright as a lit wall, so it serves wherever a homes.Face does."""

    frame: Frame
    u: float
    v: float
    du: float
    dv: float
    lit: bool
    k: float

    def at(self, s: float, z: float, o: float = 0.0) -> Point:
        return self.frame.at(
            self.u + s * self.du + o * self.dv, self.v + s * self.dv - o * self.du, z
        )

    def ground(self, s: float, o: float = 0.0) -> tuple[float, float]:
        return self.u + s * self.du + o * self.dv, self.v + s * self.dv - o * self.du

    def tone(self, colour: RGB, k: float = 1) -> RGB:
        return shade(colour, k * self.k)


def _fashion_sides(f: Frame) -> tuple[FashionSide, FashionSide, FashionSide]:
    """The three street walls of the fashion house: its long front, the cut corner and its side,
    and how long each is."""
    c = FASHION_CUT
    r = math.sqrt(0.5)
    return (
        FashionSide(f, 0.0, 0.0, 1.0, 0.0, True, 1.0),
        FashionSide(f, FASHION_U - c, 0.0, r, r, True, 0.89),
        FashionSide(f, FASHION_U, c, 0.0, 1.0, False, SHADED),
    )


def _fashion_lengths() -> tuple[float, float, float]:
    c = FASHION_CUT
    return FASHION_U - c, c * math.sqrt(2), FASHION_V - c


def _fashion_gown(
    p: Painter,
    side: FashionSide,
    s: float,
    z: float,
    silk: RGB,
    o: float = -0.25,
    size: float = 1.35,
) -> None:
    """A gown of the Belle Epoque on a mannequin standing `z` up at `s` along a wall, set `o`
    back in its window, `size` times life size so it reads from afar: a full skirt sweeping out
    to a train, a tight waist, a bodice with puffed sleeves, a pale head and a wide hat with a
    plume."""
    k = size
    m = METRE * k

    def g(ds: float, dz: float) -> Point:
        return side.at(s + ds * k, z + dz * k, o)

    skirt = [g(-0.5, 0), g(0.62, 0), g(0.34, 0.45), g(0.12, 0.95), g(-0.12, 0.95), g(-0.32, 0.45)]
    p.polygon(skirt, side.tone(silk))
    p.polygon([g(0.15, 0), g(0.62, 0), g(0.34, 0.45), g(0.06, 0.95)], side.tone(silk, 0.84))
    p.polygon(
        [g(-0.36, 0.05), g(-0.18, 0.05), g(-0.06, 0.85), g(-0.14, 0.85)], side.tone(silk, 1.1)
    )
    p.polygon(
        [g(-0.13, 0.92), g(0.13, 0.92), g(0.13, 1.0), g(-0.13, 1.0)], side.tone(shade(silk, 0.7))
    )
    p.polygon([g(-0.12, 0.98), g(0.12, 0.98), g(0.2, 1.32), g(-0.2, 1.32)], side.tone(silk))
    for d in (-0.24, 0.24):
        x, y = g(d, 1.27)
        q = 0.1 * m
        p.blob(x - q, y - q, x + q, y + q, side.tone(silk, 1.05))
    _bar(p, g(0, 1.32), g(0, 1.42), 0.08 * m, side.tone(FASHION_SKIN))
    x, y = g(0, 1.5)
    q = 0.1 * m
    p.blob(x - q, y - q * 1.1, x + q, y + q, side.tone(FASHION_SKIN))
    hat = shade(silk, 0.62)
    p.blob(x - 0.3 * m, y - 0.16 * m, x + 0.3 * m, y - 0.02 * m, side.tone(hat))
    p.blob(x - 0.13 * m, y - 0.24 * m, x + 0.13 * m, y - 0.08 * m, side.tone(hat, 0.9))
    _bar(
        p,
        (x + 0.05 * m, y - 0.2 * m),
        (x + 0.28 * m, y - 0.38 * m),
        0.06 * m,
        side.tone((250, 248, 244)),
    )


def _fashion_vitrine(
    p: Painter, side: FashionSide, s0: float, s1: float, silks: tuple[RGB, ...]
) -> None:
    """A tall shop window of the couture house from `s0` to `s1` along a wall under a round arch:
    a frame of black lacquer beaded in gold, plate glass on a lit salon with curtains of blush
    velvet drawn back, and gowns on mannequins standing on its low stage."""
    z0, z1 = 0.7, 5.0
    mid, half = (s0 + s1) / 2, (s1 - s0) / 2
    spring = z1 - half
    _flat_on(p, side, _arched(s0 - 0.22, s1 + 0.22, z0 - 0.3, spring, half + 0.22), FASHION_BLACK)
    _flat_on(p, side, _arched(s0, s1, z0, spring, half), FASHION_GLOW)
    _flat_on(
        p,
        side,
        _arched(s0 + 0.08, s1 - 0.08, z0 + 2.9, spring, half - 0.08),
        shade(FASHION_GLOW, 0.92),
    )
    _pane(p, side, s0, s1, z0, z0 + 0.35, shade(FASHION_GLOW, 0.8))
    for edge, inner in ((s0, s0 + 0.45), (s1, s1 - 0.45)):
        p.polygon(
            [
                side.at(edge, spring + 0.6),
                side.at(inner, spring + 0.4),
                side.at(edge + (inner - edge) * 0.5, z0 + 0.35),
                side.at(edge, z0 + 0.35),
            ],
            side.tone(FASHION_VELVET),
        )
    count = len(silks)
    for k, silk in enumerate(silks):
        s = s0 + (s1 - s0) * (k + 0.5) / count
        _fashion_gown(p, side, s, z0 + 0.35, silk)
    p.glaze(
        [
            side.at(s0 + 0.15, spring + 0.4),
            side.at(s0 + 0.45, spring + 0.4),
            side.at(s0 + 0.95, z0 + 0.5),
            side.at(s0 + 0.65, z0 + 0.5),
        ],
        (255, 255, 255),
        0.22,
    )
    arch = _arched(s0 - 0.1, s1 + 0.1, spring, spring, half + 0.1)
    for q0, q1 in pairwise(arch[1:-1]):
        _rod(p, side, q0, q1, 0.06, FASHION_GOLD)
    for s in (s0 - 0.1, s1 + 0.1):
        _rod(p, side, (s, z0 - 0.3), (s, spring), 0.06, FASHION_GOLD)
    _rod(p, side, (s0, spring), (s1, spring), 0.09, FASHION_BLACK)
    for s in np.linspace(s0, s1, 4)[1:-1]:
        _rod(
            p,
            side,
            (s, spring),
            (s, spring + math.sqrt(max(0.0, half * half - (s - mid) ** 2))),
            0.05,
            FASHION_BLACK,
        )
    _pane(p, side, mid - 0.2, mid + 0.2, z1 - 0.05, z1 + 0.45, FASHION_GOLD, 0.03)
    _ledge(p, side, s0 - 0.25, s1 + 0.25, z0 - 0.25, 0.14, 0.12, FASHION_BLACK)


def _fashion_door(p: Painter, f: Frame, side: FashionSide, s: float) -> None:
    """The door of the couture house in its cut corner: double doors of black lacquer with long
    panes of bevelled glass and gilt handles under a lit fanlight, in a stone arch, up two steps,
    under a marquise of glass and gilt iron."""
    wide, tall = 2.2, 3.6
    r = wide / 2
    _flat_on(
        p, side, _arched(s - r - 0.4, s + r + 0.4, 0.0, tall, r + 0.4), FASHION_DRESSING, k=1.04
    )
    _flat_on(p, side, _arched(s - r, s + r, 0.3, tall, r), FASHION_BLACK)
    _flat_on(p, side, _arched(s - r + 0.12, s + r - 0.12, tall, tall, r - 0.12), FASHION_GLOW)
    for t in (0.25, 0.5, 0.75):
        a = math.pi * t
        _rod(
            p,
            side,
            (s, tall),
            (s + (r - 0.12) * math.cos(a), tall + (r - 0.12) * math.sin(a)),
            0.05,
            FASHION_GOLD,
        )
    for a, b in ((s - r + 0.18, s - 0.1), (s + 0.1, s + r - 0.18)):
        _pane(p, side, a, b, 1.4, tall - 0.2, shade(FASHION_GLOW, 0.86))
        _pane(p, side, a, b, 0.5, 1.2, FASHION_BLACK, k=1.3)
    _rod(p, side, (s, 0.3), (s, tall), 0.08, FASHION_GOLD)
    for d in (-0.2, 0.2):
        _rod(p, side, (s + d, 1.6), (s + d, 2.4), 0.07, FASHION_GOLD, 0.05)
    for k, (z, out) in enumerate(((0.3, 0.6), (0.15, 1.1))):
        s0, s1 = s - r - 0.5 - 0.3 * k, s + r + 0.5 + 0.3 * k
        top = [side.at(s0, z, 0), side.at(s1, z, 0), side.at(s1, z, out), side.at(s0, z, out)]
        p.polygon(top, shade(FASHION_DRESSING, 1.02))
        p.polygon(
            [
                side.at(s0, z, out),
                side.at(s1, z, out),
                side.at(s1, z - 0.15, out),
                side.at(s0, z - 0.15, out),
            ],
            side.tone(FASHION_DRESSING, 0.85),
        )


def _fashion_marquise(
    p: Painter, side: FashionSide, s: float, z: float, wide: float, reach: float
) -> None:
    """A marquise over a door: a fan of glass on gilt iron brackets sloping out from the wall
    `z` up, scalloped along its edge."""
    a = side.at
    s0, s1 = s - wide / 2, s + wide / 2
    drop = 0.5
    p.polygon([a(s0, z), a(s1, z), a(s1, z - drop, reach), a(s0, z - drop, reach)], (196, 214, 222))
    p.glaze(
        [a(s0, z), a(s1, z), a(s1, z - drop, reach), a(s0, z - drop, reach)], FASHION_SKYLIGHT, 0.4
    )
    for t in np.linspace(s0, s1, 6):
        _bar(p, a(t, z), a(t, z - drop, reach), 0.05 * METRE, FASHION_BLACK)
    _bar(p, a(s0, z - drop, reach), a(s1, z - drop, reach), 0.12 * METRE, FASHION_BLACK)
    for t in np.linspace(s0, s1, 9)[:-1]:
        mid = t + (s1 - s0) / 16
        p.polygon(
            [
                a(t, z - drop, reach),
                a(t + (s1 - s0) / 8, z - drop, reach),
                a(mid, z - drop - 0.2, reach),
            ],
            FASHION_GOLD,
        )
    for t in (s0 + 0.2, s1 - 0.2):
        _bar(p, a(t, z - 1.3), a(t, z - drop, reach * 0.8), 0.06 * METRE, FASHION_BLACK)


def _fashion_rails(
    p: Painter, side: FashionSide, s0: float, s1: float, z: float, out: float
) -> None:
    """A balcony of stone on consoles along a wall from `s0` to `s1`, `z` up and `out` from it,
    with a railing of black wrought iron curled into scrolls and a gilt rail."""
    a = side.at
    for s in np.arange(s0 + 0.4, s1 - 0.2, 1.4):
        p.polygon(
            [
                a(s - 0.08, z - 0.15, out - 0.05),
                a(s + 0.08, z - 0.15, out - 0.05),
                a(s + 0.08, z - 0.6),
                a(s - 0.08, z - 0.6),
            ],
            side.tone(FASHION_DRESSING, 0.86),
        )
    p.polygon([a(s0, z), a(s1, z), a(s1, z, out), a(s0, z, out)], shade(FASHION_DRESSING, 1.06))
    p.polygon(
        [a(s0, z, out), a(s1, z, out), a(s1, z - 0.16, out), a(s0, z - 0.16, out)],
        side.tone(FASHION_DRESSING, 0.9),
    )
    rail = z + 0.95
    o = out - 0.06
    for zz in (z + 0.08, rail):
        _rod(p, side, (s0, zz), (s1, zz), 0.05, FASHION_BLACK, o)
    s = s0 + 0.1
    while s < s1 - 0.05:
        _rod(p, side, (s, z + 0.08), (s, rail), 0.03, FASHION_BLACK, o)
        s += 0.5
    s = s0 + 0.35
    while s < s1 - 0.3:
        loop = [
            (s + 0.14 * math.cos(t), z + 0.62 + 0.2 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 9)
        ]
        for q0, q1 in pairwise(loop):
            _rod(p, side, q0, q1, 0.03, FASHION_BLACK, o)
        s += 0.5
    _rod(p, side, (s0, rail + 0.02), (s1, rail + 0.02), 0.05, FASHION_GOLD, o)


def _fashion_window(
    p: Painter, side: FashionSide, s: float, z0: float, z1: float, head: str, lit: bool
) -> None:
    """A tall French window of the upper floors in a stone surround, its casements of glass to the
    floor, the salon lit warm behind if `lit`, under a `head`: a pediment, a cornice or a
    carved keystone."""
    wide = 1.15
    glass = shade(FASHION_GLOW, 0.82) if lit else FASHION_GLASS
    _pane(
        p, side, s - wide / 2 - 0.16, s + wide / 2 + 0.16, z0, z1 + 0.16, FASHION_DRESSING, k=1.02
    )
    _casement(
        p,
        side,
        s,
        z0,
        z1,
        wide,
        FASHION_STONE,
        (240, 236, 228),
        glass=glass,
        bars="transom",
        sill=None,
        curtain=(236, 206, 210) if lit else None,
    )
    top = z1 + 0.18
    if head == "pediment":
        _ledge(
            p,
            side,
            s - wide / 2 - 0.3,
            s + wide / 2 + 0.3,
            top + 0.12,
            0.14,
            0.12,
            FASHION_DRESSING,
        )
        a = side.at
        p.polygon(
            [
                a(s - wide / 2 - 0.3, top + 0.12, 0.06),
                a(s + wide / 2 + 0.3, top + 0.12, 0.06),
                a(s, top + 0.68, 0.06),
            ],
            side.tone(FASHION_DRESSING),
        )
        p.polygon(
            [
                a(s - wide / 2, top + 0.2, 0.08),
                a(s + wide / 2, top + 0.2, 0.08),
                a(s, top + 0.52, 0.08),
            ],
            side.tone(FASHION_DRESSING, 0.88),
        )
    elif head == "cornice":
        _ledge(
            p,
            side,
            s - wide / 2 - 0.25,
            s + wide / 2 + 0.25,
            top + 0.24,
            0.16,
            0.14,
            FASHION_DRESSING,
        )
    else:
        _pane(p, side, s - 0.14, s + 0.14, top - 0.2, top + 0.2, FASHION_DRESSING, 0.04, 1.06)


def _fashion_facade(p: Painter, f: Frame, side: FashionSide, long: float, plan: str) -> None:
    """One street wall of the couture house: banded cream stone on the ground floor with its shop
    windows of gowns under striped awnings (or the door), and three floors of tall windows over
    it, with balconies of wrought iron along the first floor and the top floor, string courses
    and a deep cornice."""
    _pane(p, side, 0, long, 0, FASHION_FLOORS[-1] + 0.4, FASHION_STONE)
    _pane(p, side, 0, long, 0, 0.4, (176, 168, 156))
    z = 0.85
    while z < FASHION_FLOORS[0] - 0.2:
        _rod(p, side, (0, z), (long, z), 0.05, shade(FASHION_STONE, 0.82))
        z += 0.48
    if plan == "door":
        _fashion_door(p, f, side, long / 2)
    else:
        bays = max(1, round(long / 4.0))
        for k in range(bays):
            mid = long * (k + 0.5) / bays
            silks = tuple(
                FASHION_SILKS[(k * 2 + j + len(plan)) % len(FASHION_SILKS)] for j in range(2)
            )
            _fashion_vitrine(p, side, mid - 1.35, mid + 1.35, silks)
    _ledge(p, side, -0.05, long + 0.05, FASHION_FLOORS[0], 0.22, 0.3, FASHION_DRESSING)
    if plan == "door":
        axes = [long / 2]
    else:
        bays = max(1, round(long / 2.0))
        axes = [long * (k + 0.5) / bays for k in range(bays)]
    for k, s in enumerate(axes):
        lit = (k * 5 + len(plan)) % 3 == 0
        _fashion_window(
            p, side, s, FASHION_FLOORS[0] + 0.15, FASHION_FLOORS[1] - 0.75, "pediment", lit
        )
        _fashion_window(
            p,
            side,
            s,
            FASHION_FLOORS[1] + 0.35,
            FASHION_FLOORS[2] - 0.6,
            "cornice",
            (k + 1) % 4 == 0,
        )
        _fashion_window(
            p, side, s, FASHION_FLOORS[2] + 0.3, FASHION_FLOORS[3] - 0.55, "keystone", False
        )
    _ledge(p, side, -0.02, long + 0.02, FASHION_FLOORS[1], 0.12, 0.14, FASHION_DRESSING)
    _ledge(p, side, -0.02, long + 0.02, FASHION_FLOORS[2], 0.12, 0.14, FASHION_DRESSING)
    _fashion_rails(p, side, 0.05, long - 0.05, FASHION_FLOORS[0] + 0.12, 0.7)
    _fashion_rails(p, side, 0.05, long - 0.05, FASHION_FLOORS[2] + 0.12, 0.5)
    if plan != "door":
        bays = max(1, round(long / 4.0))
        for k in range(bays):
            mid = long * (k + 0.5) / bays
            _striped(p, side, mid - 1.55, mid + 1.55, FASHION_FLOORS[0] - 0.25, 1.2, FASHION_BLUSH)
    else:
        _fashion_marquise(p, side, long / 2, FASHION_FLOORS[0] - 0.3, 3.4, 1.8)
    z = FASHION_CORNICE
    _pane(p, side, 0, long, z - 0.8, z - 0.45, FASHION_DRESSING, k=0.95)
    s = 0.2
    while s < long - 0.1:
        _pane(p, side, s, s + 0.14, z - 0.42, z - 0.2, FASHION_DRESSING, 0.18, 1.06)
        s += 0.34
    _ledge(p, side, -0.2, long + 0.2, z, 0.5, 0.3, FASHION_DRESSING)
    p.glaze(
        [side.at(0, z - 0.3), side.at(long, z - 0.3), side.at(long, z - 1.0), side.at(0, z - 1.0)],
        (20, 18, 30),
        0.14 * side.k,
    )


def _fashion_inset(d: float) -> list[tuple[float, float]]:
    """The corners of the fashion house's footprint, moved `d` in from its walls: the left of its
    front, either end of its cut corner and the back of its side."""
    c = FASHION_CUT
    return [
        (d, d),
        (FASHION_U - c - d * (math.sqrt(2) - 1), d),
        (FASHION_U - d, c + d * (math.sqrt(2) - 1)),
        (FASHION_U - d, FASHION_V - d),
    ]


def _fashion_mansard(p: Painter, f: Frame) -> None:
    """The mansard over the cornice: steep slopes of dark slate on every street side, broken by a
    roll of zinc into the low zinc roof over them with its seams, and stacks of stone along the
    party walls crowded with clay chimney pots, as on every roof of Paris."""
    low = _fashion_inset(-0.15)
    high = _fashion_inset(1.2)
    z0, z1 = FASHION_CORNICE, FASHION_BREAK
    zinc = (118, 126, 140)
    top = [(u, v, z1) for u, v in high] + [(high[0][0], FASHION_V - 1.2, z1)]
    _flat(p, f, top, zinc)
    for u in np.arange(high[0][0] + 0.6, high[3][0], 0.6):
        v_end = high[1][1] if u <= high[1][0] else high[1][1] + (u - high[1][0])
        _rod3(
            p,
            f,
            (u, min(v_end, FASHION_V - 1.2), z1),
            (u, FASHION_V - 1.2, z1),
            0.04,
            shade(zinc, 0.85),
        )
    for u, v in (
        (3.0, FASHION_V - 2.2),
        (9.5, FASHION_V - 2.2),
        (FASHION_U - 3.2, FASHION_V - 2.2),
    ):
        _hall(
            p,
            f,
            (u - 0.9, u + 0.9, v - 0.4, v + 0.4),
            z1,
            z1 + 1.6,
            FASHION_DRESSING,
            shade(FASHION_DRESSING, 1.04),
        )
        _hall(
            p,
            f,
            (u - 1.0, u + 1.0, v - 0.5, v + 0.5),
            z1 + 1.6,
            z1 + 1.75,
            shade(FASHION_DRESSING, 0.9),
            FASHION_DRESSING,
        )
        for k in range(4):
            uu = u - 0.7 + k * 0.46
            _turned3(
                p, f, (uu, v, z1 + 1.75), [(0.0, 0.13), (0.45, 0.11), (0.5, 0.14)], (186, 100, 62)
            )
    for (a0, b0), (a1, b1) in pairwise(list(zip(low, high, strict=True))):
        quad = [(a0[0], a0[1], z0), (a1[0], a1[1], z0), (b1[0], b1[1], z1), (b0[0], b0[1], z1)]
        _face(p, f, quad, FASHION_SLATE, 0.6)
        for t in np.linspace(0.1, 0.9, 10):
            za = z0 + (z1 - z0) * t
            pa = (a0[0] + (b0[0] - a0[0]) * t, a0[1] + (b0[1] - a0[1]) * t, za)
            pb = (a1[0] + (b1[0] - a1[0]) * t, a1[1] + (b1[1] - a1[1]) * t, za)
            _rod3(p, f, pa, pb, 0.04, shade(FASHION_SLATE, 0.7))
        _rod3(p, f, (b0[0], b0[1], z1), (b1[0], b1[1], z1), 0.16, shade(zinc, 1.15))
    for a0, a1 in zip(low, high, strict=True):
        _rod3(p, f, (a0[0], a0[1], z0), (a1[0], a1[1], z1), 0.12, shade(zinc, 0.95))


def _fashion_dormer(p: Painter, side: FashionSide, s: float, lit: bool) -> None:
    """A dormer of the mansard, its stone front standing back from the cornice: a round-headed
    window in a gilt frame under a curved pediment."""
    o = -0.55
    z0, z1 = FASHION_CORNICE + 0.3, FASHION_CORNICE + 2.4
    w = 0.65
    a = side.at
    p.polygon(
        [
            a(s + w, z0, o),
            a(s + w, z1 - 0.3, o),
            a(s + w, z1 - 0.3, o - 0.6),
            a(s + w, z0, o - 0.9),
        ],
        side.tone(FASHION_DRESSING, 0.8),
    )
    _flat_on(p, side, _arched(s - w, s + w, z0, z1 - w, w), FASHION_DRESSING, o)
    _flat_on(
        p, side, _arched(s - 0.38, s + 0.38, z0 + 0.25, z1 - w - 0.05, 0.38), FASHION_GOLD, o + 0.02
    )
    _flat_on(
        p,
        side,
        _arched(s - 0.3, s + 0.3, z0 + 0.3, z1 - w - 0.05, 0.3),
        shade(FASHION_GLOW, 0.85) if lit else FASHION_GLASS,
        o + 0.03,
    )
    _rod(p, side, (s, z0 + 0.3), (s, z1 - w + 0.2), 0.04, FASHION_GOLD, o + 0.04)
    hood = [
        a(s + (w + 0.15) * math.cos(t), z1 - w + 0.05 + (w + 0.15) * math.sin(t), o + 0.05)
        for t in np.linspace(0, math.pi, 10)
    ]
    for q0, q1 in pairwise(hood):
        _bar(p, q0, q1, 0.16 * METRE, side.tone(FASHION_ZINC, 1.2))


def _fashion_atelier(p: Painter, f: Frame) -> None:
    """The atelier on the roof: a long glasshouse of black iron where the seamstresses sew by
    daylight, its glass walls and pitched glass roof showing dress forms and cutting tables in it."""
    u0, u1, v0, v1 = 2.0, 15.6, 2.4, 7.8
    z0, z1, ridge = FASHION_BREAK, FASHION_BREAK + 2.1, FASHION_BREAK + 3.2
    vm = (v0 + v1) / 2
    _flat(p, f, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (206, 196, 176))
    for u in np.arange(u0 + 1.2, u1 - 0.5, 2.2):
        _block(
            p,
            f,
            _straight(u - 0.8, vm + 0.6, z0),
            (0, 1.6),
            (0, 0.9),
            (0.0, 0.8),
            (150, 110, 74),
            (196, 160, 118),
            0.7,
        )
        _turned3(
            p,
            f,
            (u + 0.3, vm - 1.2, z0),
            [(0.0, 0.06), (0.9, 0.06), (0.95, 0.22), (1.3, 0.16), (1.5, 0.2), (1.65, 0.08)],
            FASHION_SILKS[int(u) % 6],
        )
    front = FashionSide(f, u0, v0, 1.0, 0.0, True, 1.0)
    side = FashionSide(f, u1, v0, 0.0, 1.0, False, SHADED)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0 + z0, z0 + 0.5, FASHION_BLACK)
        p.glaze(
            [face.at(0, z0 + 0.5), face.at(long, z0 + 0.5), face.at(long, z1), face.at(0, z1)],
            FASHION_SKYLIGHT,
            0.45,
        )
        count = round(long / 0.9)
        for k in range(count + 1):
            s = long * k / count
            _rod(p, face, (s, z0 + 0.5), (s, z1), 0.06 if 0 < k < count else 0.12, FASHION_BLACK)
        _rod(p, face, (0, z1), (long, z1), 0.1, FASHION_BLACK)
        _rod(p, face, (0, z0 + 1.5), (long, z0 + 1.5), 0.05, FASHION_BLACK)
    front_roof = [(u0, v0, z1), (u1, v0, z1), (u1, vm, ridge), (u0, vm, ridge)]
    end_roof = [(u1, v0, z1), (u1, v1, z1), (u1, vm, ridge)]
    p.polygon([f.at(*q) for q in end_roof], shade(FASHION_SKYLIGHT, 0.7))
    _flat(p, f, front_roof, shade(FASHION_SKYLIGHT, 0.95))
    for u in np.linspace(u0, u1, round((u1 - u0) / 0.9) + 1):
        _rod3(p, f, (u, v0, z1), (u, vm, ridge), 0.06, FASHION_BLACK)
    _rod3(p, f, (u0, vm, ridge), (u1, vm, ridge), 0.12, FASHION_BLACK)
    for u in np.linspace(u0, u1, 6):
        x, y = f.at(u + 0.35, (v0 + vm) / 2, (z1 + ridge) / 2)
        p.glaze(
            [(x - 0.3, y - 0.3), (x + 0.1, y - 0.5), (x + 0.3, y + 0.0), (x - 0.1, y + 0.2)],
            (255, 255, 255),
            0.3,
        )
    for u in np.linspace(u0, u1, 23):
        _rod3(p, f, (u, vm, ridge), (u, vm, ridge + 0.3), 0.04, FASHION_GOLD)


def _fashion_dome(p: Painter, f: Frame) -> None:
    """The dome over the corner: a drum of cream stone with round windows in gilt wreaths, an
    imperial dome of black slate swelling and narrowing to a lantern, ribbed in gold with gilt
    garlands at its foot, and for a finial a gilt hat box tied with a bow."""
    cu, cv, r = FASHION_DOME
    z0 = FASHION_CORNICE - 0.2
    foot = (cu, cv, z0)
    _turned3(
        p,
        f,
        foot,
        [(0.0, r + 0.25), (0.6, r + 0.25), (0.6, r), (4.0, r), (4.15, r + 0.3), (4.4, r + 0.3)],
        FASHION_DRESSING,
    )
    for t in np.linspace(math.radians(160), math.radians(380), 10):
        if math.cos(t) - math.sin(t) > -0.5:
            a = (cu + (r + 0.05) * math.cos(t), cv + (r + 0.05) * math.sin(t), z0 + 0.6)
            _rod3(p, f, a, (a[0], a[1], z0 + 4.0), 0.22, shade(FASHION_DRESSING, 1.04))
    for t in (math.radians(195), math.radians(255), math.radians(315), math.radians(370)):
        x, y = f.at(cu + (r + 0.02) * math.cos(t), cv + (r + 0.02) * math.sin(t), z0 + 3.0)
        q = 0.6 * METRE
        p.ellipse(x - q, y - q * 1.15, x + q, y + q * 1.15, FASHION_GOLD)
        q = 0.44 * METRE
        p.ellipse(x - q, y - q * 1.15, x + q, y + q * 1.15, FASHION_GLASS)
        p.blob(x - q * 0.6, y - q * 0.9, x, y - q * 0.2, shade(FASHION_GLASS, 1.6))
    _turned3(p, f, (cu, cv, z0 + 4.15), [(0.0, r + 0.32), (0.12, r + 0.32)], FASHION_GOLD)
    base = z0 + 4.4
    profile = [
        (0.0, r + 0.12),
        (1.0, r + 0.12),
        (2.1, r - 0.15),
        (3.1, r - 0.75),
        (3.9, r - 1.6),
        (4.6, 0.8),
        (5.2, 0.6),
        (5.5, 0.58),
    ]
    _turned3(p, f, (cu, cv, base), profile, FASHION_SLATE)
    for t in np.linspace(math.radians(150), math.radians(390), 7):
        rib = [(cu + w * math.cos(t), cv + w * math.sin(t), base + h) for h, w in profile[:-1]]
        visible = math.cos(t) - math.sin(t) > -0.6
        if visible:
            for q0, q1 in pairwise(rib):
                _rod3(p, f, q0, q1, 0.1, FASHION_GOLD)
    for t in np.linspace(math.radians(140), math.radians(400), 16):
        x, y = f.at(cu + (r + 0.15) * math.cos(t), cv + (r + 0.15) * math.sin(t), base + 0.25)
        if math.cos(t) - math.sin(t) > -0.4:
            q = 0.18 * METRE
            p.ellipse(x - q, y - q, x + q, y + q, FASHION_GOLD)
    top = base + 5.5
    _turned3(
        p, f, (cu, cv, top), [(0.0, 0.5), (0.9, 0.5), (0.95, 0.62), (1.05, 0.62)], FASHION_DRESSING
    )
    for t in (math.radians(225), math.radians(300)):
        x, y = f.at(cu + 0.5 * math.cos(t), cv + 0.5 * math.sin(t), top + 0.45)
        p.rect(x - 0.1 * METRE, y - 0.3 * METRE, x + 0.1 * METRE, y + 0.2 * METRE, FASHION_GLASS)
    box = top + 1.05
    _turned3(p, f, (cu, cv, box), [(0.0, 0.5), (0.55, 0.5)], FASHION_GOLD)
    _turned3(p, f, (cu, cv, box + 0.5), [(0.0, 0.58), (0.18, 0.58)], shade(FASHION_GOLD, 1.08))
    bow = (cu, cv, box + 0.7)
    for d in (-1, 1):
        loop = [
            (
                cu + d * 0.45 * math.sin(t) * 0.7071,
                cv + d * 0.45 * math.sin(t) * 0.7071,
                box + 0.7 + 0.3 * (1 - math.cos(t)),
            )
            for t in np.linspace(0, math.pi, 7)
        ]
        for q0, q1 in pairwise(loop):
            _rod3(p, f, q0, q1, 0.12, FASHION_GOLD)
    _rod3(p, f, (cu, cv, box + 0.05), (cu, cv, box + 0.68), 0.1, shade(FASHION_GOLD, 0.8))
    _turned3(p, f, bow, [(0.0, 0.1), (0.15, 0.1)], FASHION_GOLD)


def _fashion_carriage(p: Painter, f: Frame, u: float, v: float) -> None:
    """A brougham waiting at the door: a closed body of black lacquer lined in gold with its glass
    window and a lamp, on four yellow-spoked wheels, a coachman in a top hat on its box and a
    black horse in its shafts."""
    at = _straight(u, v)
    wheel = (198, 160, 60)
    for a, r in ((0.5, 0.55), (2.5, 0.42)):
        _lux_wheel(p, f, at, a, -0.65, r, wheel)
    body = FASHION_BLACK
    _block(p, f, at, (0.0, 1.9), (-0.62, 0.62), (0.75, 2.05), body, shade(body, 1.5), 0.6)
    _block(p, f, at, (1.9, 2.9), (-0.6, 0.6), (0.85, 1.25), body, shade(body, 1.5), 0.6)
    _block(p, f, at, (1.9, 2.4), (-0.55, 0.55), (1.25, 1.75), body, shade(body, 1.4), 0.6)
    _flat(
        p,
        f,
        [at(0.25, 0.63, 1.25), at(1.2, 0.63, 1.25), at(1.2, 0.63, 1.85), at(0.25, 0.63, 1.85)],
        (70, 86, 104),
    )
    for z in (0.95, 1.95):
        _rod3(p, f, at(0.05, 0.63, z), at(1.85, 0.63, z), 0.04, FASHION_GOLD)
    _rod3(p, f, at(1.35, 0.63, 0.85), at(1.35, 0.63, 1.95), 0.04, FASHION_GOLD)
    _block(p, f, at, (1.95, 2.35), (-0.25, 0.25), (1.75, 2.35), (40, 40, 48), (60, 60, 70), 0.7)
    _block(p, f, at, (2.0, 2.3), (-0.18, 0.18), (2.35, 2.75), (30, 30, 34), (44, 44, 50), 0.7)
    _turned3(p, f, at(2.15, 0.0, 2.8), [(0.0, 0.14), (0.3, 0.14)], (24, 24, 28))
    _turned3(p, f, at(2.15, 0.0, 2.8), [(0.0, 0.25), (0.04, 0.25)], (24, 24, 28))
    x, y = f.at(*at(1.95, 0.66, 1.9))
    p.rect(x - 0.1 * METRE, y - 0.25 * METRE, x + 0.1 * METRE, y, (250, 226, 150))
    for side in (-0.4, 0.4):
        _rod3(p, f, at(2.8, side, 0.95), at(4.7, side * 0.9, 1.25), 0.07, body)
    _lux_horse(p, f, _straight(u + 4.1, v), (34, 30, 32), (16, 14, 16))
    for a, r in ((0.5, 0.55), (2.5, 0.42)):
        _lux_wheel(p, f, at, a, 0.65, r, wheel)


def fashion_house() -> Sprite:
    """A Parisian couture house of the Belle Epoque on a street corner: five storeys of cream
    stone under a mansard of dark slate, its cut corner crowned by an imperial dome ribbed in
    gold with a gilt hat box tied in a bow for a finial; tall arched windows of lit salons along
    its ground floor where gowns of blush, ivory, champagne, lilac and powder blue stand on
    mannequins under awnings striped blush and cream, a marquise of glass over its black and gold
    door, balconies of wrought iron, a glasshouse atelier on its roof, and a black brougham with
    a coachman waiting at the kerb."""
    p = Painter(40, 48, (19, 35))
    cu, cv = FASHION_U / 2, FASHION_V / 2 - 2.5
    f = Frame(-(cu + cv) * METRE, -(cu - cv) * METRE / 2)
    lit, cut, side = _fashion_sides(f)
    long, corner, deep = _fashion_lengths()
    edge = [
        (-0.5, -5.2),
        (FASHION_U + 0.5 + FASHION_CUT * 0.0, -5.2),
        (FASHION_U + 3.6, -1.1),
        (FASHION_U + 3.6, FASHION_V + 0.5),
        (-0.5, FASHION_V + 0.5),
    ]
    _flat(p, f, [(u, v, 0) for u, v in edge], FASHION_SETTS)
    walk = [
        (-0.3, -2.6),
        (FASHION_U - FASHION_CUT + 1.1, -2.6),
        (FASHION_U + 2.6, FASHION_CUT - 1.1),
        (FASHION_U + 2.6, FASHION_V + 0.3),
        (-0.3, FASHION_V + 0.3),
    ]
    _flat(p, f, [(u, v, 0.15) for u, v in walk], FASHION_PAVEMENT)
    for (a0, b0), (a1, b1) in pairwise(walk[:4]):
        _face(
            p,
            f,
            [(a0, b0, 0.0), (a1, b1, 0.0), (a1, b1, 0.15), (a0, b0, 0.15)],
            shade(FASHION_PAVEMENT, 0.9),
            0.7,
        )
    for k in range(1, 20):
        u = -0.3 + k * 1.0
        if u < FASHION_U - FASHION_CUT:
            _rod3(p, f, (u, -2.6, 0.16), (u, 0.0, 0.16), 0.03, shade(FASHION_PAVEMENT, 0.9))
    for k in range(-5, 0):
        _rod3(
            p,
            f,
            (-0.5, k + 0.3, 0.01),
            (FASHION_U, k + 0.3, 0.01),
            0.03,
            shade(FASHION_SETTS, 0.85),
        )
    _flat(
        p,
        f,
        [
            (0.0, 0.0, 0.16),
            (FASHION_U - FASHION_CUT, 0.0, 0.16),
            (FASHION_U, FASHION_CUT, 0.16),
            (FASHION_U, FASHION_V, 0.16),
            (0.0, FASHION_V, 0.16),
        ],
        FASHION_STONE,
    )
    for face, length, plan in ((lit, long, "front"), (cut, corner, "door"), (side, deep, "side")):
        _fashion_facade(p, f, face, length, plan)
    _fashion_mansard(p, f)
    _fashion_atelier(p, f)
    for face, length in ((lit, long), (side, deep)):
        bays = max(1, round(length / 2.0))
        for k in range(bays):
            s = length * (k + 0.5) / bays
            if face is lit and s > length - 2.6:
                continue
            if face is side and s < 2.6:
                continue
            _fashion_dormer(p, face, s, (k + len(str(length))) % 3 == 0)
    _fashion_dome(p, f)
    for u in (2.0, 9.0, 16.0):
        _lux_lamp(p, f, u, -2.2, (252, 236, 190))
    _lux_lamp(p, f, FASHION_U + 2.2, 10.0, (252, 236, 190))
    _fashion_carriage(p, f, 10.6, -3.9)
    return p.sprite()


CHOC_BRICK: RGB = (104, 58, 40)
CHOC_DARK: RGB = (70, 40, 30)
CHOC_CREAM: RGB = (240, 226, 196)
CHOC_GOLD: RGB = (230, 186, 76)
CHOC_RED: RGB = (178, 42, 40)
CHOC_TILE: RGB = (84, 74, 78)
CHOC_GLASS: RGB = (50, 56, 66)
CHOC_GLOW: RGB = (246, 196, 120)
CHOC_HAZE: RGB = (168, 122, 86)
CHOC_JUTE: RGB = (190, 160, 112)
CHOC_YARD: RGB = (172, 160, 140)
CHOC_COPPER: RGB = (196, 112, 62)
# The boxes of chocolates in the shop window: gold foil, red, cream, brown and rose.
CHOC_BOXES: tuple[RGB, ...] = (
    (232, 190, 76),
    (186, 40, 44),
    (244, 232, 206),
    (96, 54, 36),
    (222, 130, 150),
)

# The chocolate works in metres: the main block (u0, u1, v0, v1), its eaves and the rise of its
# roof; the roasting house beside it and the roaster's stack rising out of it.
CHOC_BLOCK = (0.0, 18.0, 0.0, 10.0)
CHOC_EAVES = 11.0
CHOC_RISE = 3.6
CHOC_ROASTER = (18.0, 25.0, 0.0, 7.0)
CHOC_ROASTER_EAVES = 7.6
CHOC_STACK = (21.2, 23.4, 4.4, 6.6)
CHOC_FLOORS = (0.6, 3.9, 7.4)


def _choc_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, glow: bool
) -> None:
    """A window of the chocolate works `wide` across about `s` along a wall from `z0` to `z1`:
    a segmental arch of cream stone with a keystone, a cream frame with glazing bars, the panes
    dark or warm with the lamps of the moulding rooms, and a cream sill."""
    r = wide / 2
    rise = 0.3
    spring = z1 - rise
    _flat_on(
        p, face, _arched(s - r - 0.2, s + r + 0.2, spring - 0.05, spring, rise + 0.24), CHOC_CREAM
    )
    _flat_on(p, face, _arched(s - r, s + r, z0, spring, rise), shade(CHOC_BRICK, 0.45))
    f0, f1 = (s - r + 0.08, s + r) if face.lit else (s - r, s + r - 0.08)
    _flat_on(p, face, _arched(f0, f1, z0, spring, rise * 0.95), CHOC_CREAM)
    g0, g1 = f0 + 0.08, f1 - 0.08
    glass = CHOC_GLOW if glow else CHOC_GLASS
    _flat_on(p, face, _arched(g0, g1, z0 + 0.08, spring, rise * 0.8), glass)
    if not glow:
        p.polygon(
            [face.at(g0, spring), face.at(g0 + (g1 - g0) * 0.6, spring), face.at(g0, spring - 0.7)],
            face.tone(shade(CHOC_GLASS, 1.6)),
        )
    mid = (g0 + g1) / 2
    _rod(p, face, (mid, z0 + 0.08), (mid, spring + rise * 0.7), 0.06, CHOC_CREAM)
    for z in np.arange(z0 + 0.55, spring, 0.55):
        _rod(p, face, (g0, z), (g1, z), 0.05, CHOC_CREAM)
    _pane(p, face, s - 0.14, s + 0.14, z1 - 0.04, z1 + 0.3, CHOC_GOLD, 0.03)
    _ledge(p, face, s - r - 0.15, s + r + 0.15, z0, 0.14, 0.12, CHOC_CREAM)


def _choc_frieze(p: Painter, face: Face, s0: float, s1: float, z: float) -> None:
    """The cream frieze under the eaves of the chocolate works, a row of gold lozenges along it
    like the foil on a bar, between two bands of brown, under a cream cornice."""
    lo, hi = z - 1.4, z - 0.42
    mid = (lo + hi) / 2
    _pane(p, face, s0, s1, lo, hi, CHOC_CREAM)
    _rod(p, face, (s0, lo + 0.06), (s1, lo + 0.06), 0.1, CHOC_DARK)
    _rod(p, face, (s0, hi - 0.06), (s1, hi - 0.06), 0.08, CHOC_DARK)
    s = s0 + 0.35
    while s < s1 - 0.3:
        p.polygon(
            [
                face.at(s, mid + 0.3),
                face.at(s + 0.24, mid),
                face.at(s, mid - 0.3),
                face.at(s - 0.24, mid),
            ],
            face.tone(CHOC_GOLD),
        )
        p.polygon(
            [
                face.at(s - 0.06, mid + 0.18),
                face.at(s + 0.02, mid + 0.1),
                face.at(s - 0.08, mid + 0.02),
            ],
            face.tone((255, 240, 180)),
        )
        s += 0.7
    _ledge(p, face, s0 - 0.1, s1 + 0.1, z, 0.3, 0.3, CHOC_CREAM)
    _ledge(p, face, s0 - 0.05, s1 + 0.05, hi + 0.05, 0.12, 0.08, CHOC_CREAM)


def _choc_walls(
    p: Painter,
    f: Frame,
    face: Face,
    long: float,
    high: float,
    floors: tuple[float, ...],
    bays: list[float],
    skip: tuple[float, float] | None,
    rng: random.Random,
) -> None:
    """A wall of chocolate-brown brick: a dark plinth, cream bands at every floor, windows on
    every floor over each of `bays` save those over `skip`, cream quoins up its corners."""
    _brickwork(p, Wall(face, long, high), floors[0], high, CHOC_BRICK, rng)
    _pane(p, face, 0, long, 0, floors[0], CHOC_DARK)
    _ledge(p, face, 0, long, floors[0], 0.1, 0.12, shade(CHOC_DARK, 1.3))
    for z in floors[1:]:
        _ledge(p, face, 0, long, z, 0.12, 0.18, CHOC_CREAM)
    for a, b in pairwise(bays):
        g = (a + b) / 2
        if skip is not None and skip[0] < g < skip[1]:
            _pane(p, face, g - 0.18, g + 0.18, floors[1], high - 1.25, CHOC_CREAM, k=0.96)
        else:
            _pane(p, face, g - 0.18, g + 0.18, floors[0], high - 1.25, CHOC_CREAM, k=0.96)
    for k, s in enumerate(bays):
        for n, z in enumerate(floors):
            top = floors[n + 1] if n + 1 < len(floors) else high - 1.3
            if skip is not None and skip[0] < s < skip[1] and n == 0:
                continue
            glow = (k * 3 + n * 5) % 7 < 2
            _choc_window(p, face, s, z + 0.6, top - 0.45, 1.3, glow)
    for s0 in (0.0, long - 0.5):
        z, n = floors[0], 0
        while z + 0.42 <= high - 1.0:
            w = 0.5 if n % 2 == 0 else 0.3
            a = s0 if s0 == 0 else long - w
            _pane(p, face, a, a + w, z + 0.03, z + 0.4, CHOC_CREAM)
            z, n = z + 0.44, n + 1


def _choc_roof(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eaves: float,
    rise: float,
    part: str,
    rng: random.Random,
) -> Slope:
    """The tiled roof of a block of the works, its back slope or its front slope."""
    u0, u1, v0, v1 = block
    deep = v1 - v0
    e = 0.22
    k = rise / (deep / 2)
    ze = eaves - e * k
    long = u1 - u0
    top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
    if part == "back":
        back = Slope((u1, v1 + e, ze), (-1, 0), (0, -1), k, long, top)
        _roof_plane(p, f, back, shade(CHOC_TILE, 0.62), "slate", rng)
        return back
    front = Slope((u0, v0 - e, ze), (1, 0), (0, 1), k, long, top)
    _roof_plane(p, f, front, CHOC_TILE, "slate", rng)
    _caps(p, f, front, CHOC_TILE)
    return front


def _choc_gable(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eaves: float,
    rise: float,
    rng: random.Random,
    low: float = 0.0,
) -> Face:
    """The gable over the shaded end of a block of the works, brick under cream bargeboards, from
    `low` up."""
    _, u1, v0, v1 = block
    deep = v1 - v0
    side = Face(f, u1, v0, False)
    ridge = eaves + rise
    p.polygon(
        [side.at(-0.1, eaves), side.at(deep + 0.1, eaves), side.at(deep / 2, ridge + 0.35)],
        side.tone(CHOC_BRICK),
    )
    _brickwork(
        p, Wall(side, deep, eaves, ridge + 0.3), max(low, eaves), ridge + 0.3, CHOC_BRICK, rng
    )
    for a, b in (
        (side.at(-0.4, eaves - 0.15), side.at(deep / 2, ridge + 0.4)),
        (side.at(deep / 2, ridge + 0.4), side.at(deep + 0.4, eaves - 0.15)),
    ):
        _bar(p, a, b, 0.3 * METRE, side.tone(CHOC_CREAM))
    return side


def _choc_shop(p: Painter, f: Frame, face: Face, s0: float, s1: float, rng: random.Random) -> None:
    """The factory shop at the end of the works' front: a front of cream-painted wood with two
    windows stacked with boxes of chocolates in gold foil, red, cream and brown tied with
    ribbons, a glazed door between them, a brown fascia lined in gold and an awning striped red
    and cream."""
    mid = (s0 + s1) / 2
    _pane(p, face, s0 - 0.2, s1 + 0.2, 0, 3.6, CHOC_CREAM, 0.05)
    _pane(p, face, s0 - 0.2, s1 + 0.2, 3.0, 3.6, CHOC_DARK, 0.08)
    _rod(p, face, (s0 - 0.2, 3.08), (s1 + 0.2, 3.08), 0.05, CHOC_GOLD, 0.09)
    _rod(p, face, (s0 - 0.2, 3.52), (s1 + 0.2, 3.52), 0.05, CHOC_GOLD, 0.09)
    _ledge(p, face, s0 - 0.3, s1 + 0.3, 3.7, 0.18, 0.12, CHOC_CREAM)
    for a, b in ((s0, mid - 0.65), (mid + 0.65, s1)):
        _pane(p, face, a, b, 0.25, 0.75, CHOC_CREAM, 0.06, 0.88)
        _pane(p, face, a + 0.08, b - 0.08, 0.8, 2.85, (250, 232, 196), 0.06)
        for z in (0.85, 1.45, 2.05):
            _pane(p, face, a + 0.1, b - 0.1, z - 0.04, z, (200, 180, 150), 0.07)
            s = a + 0.14
            n = 0
            while s < b - 0.3:
                box = CHOC_BOXES[(n + round(z * 7) + round(a * 3)) % len(CHOC_BOXES)]
                wide = rng.uniform(0.22, 0.34)
                tall = rng.uniform(0.18, 0.34)
                _pane(p, face, s, s + wide, z, z + tall, box, 0.07)
                ribbon = CHOC_GOLD if box != CHOC_BOXES[0] else CHOC_RED
                _rod(p, face, (s + wide / 2, z), (s + wide / 2, z + tall), 0.04, ribbon, 0.075)
                s += wide + 0.06
                n += 1
        p.polygon(
            [
                face.at(a + 0.1, 2.8, 0.08),
                face.at(a + (b - a) * 0.4, 2.8, 0.08),
                face.at(a + 0.1, 1.9, 0.08),
            ],
            face.tone((255, 250, 240)),
        )
        _rod(p, face, (a + 0.08, 2.4), (b - 0.08, 2.4), 0.05, CHOC_CREAM, 0.08)
    _pane(p, face, mid - 0.55, mid + 0.55, 0.0, 2.85, CHOC_RED, 0.06)
    _pane(p, face, mid - 0.4, mid + 0.4, 1.2, 2.65, (250, 232, 196), 0.07)
    x, y = face.at(mid + 0.3, 1.15, 0.08)
    p.blob(x - 0.06 * METRE, y - 0.06 * METRE, x + 0.06 * METRE, y + 0.06 * METRE, CHOC_GOLD)
    _striped(p, face, s0 - 0.2, s1 + 0.2, 3.0, 1.2, CHOC_RED)


def _choc_crate(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A crate of chocolates for the shops, of pale deal with a red band and a gold label."""
    wood = (220, 196, 150)
    _block(p, f, _straight(u, v, z), (0, 0.9), (0, 0.6), (0, 0.55), wood, shade(wood, 1.08), 0.72)
    _rod3(p, f, (u, v - 0.6, z + 0.28), (u + 0.9, v - 0.6, z + 0.28), 0.1, CHOC_RED)
    _rod3(p, f, (u + 0.9, v - 0.6, z + 0.28), (u + 0.9, v, z + 0.28), 0.1, shade(CHOC_RED, 0.8))
    x, y = f.at(u + 0.45, v - 0.6, z + 0.36)
    p.rect(x - 0.12 * METRE, y - 0.08 * METRE, x + 0.12 * METRE, y + 0.06 * METRE, CHOC_GOLD)


def _choc_dock(p: Painter, f: Frame, face: Face, s0: float, s1: float) -> None:
    """The loading bay of the works: a great door open on the packing room, a platform of
    brick before it under a canopy on iron brackets with a cream valance, crates of chocolates
    stacked on it."""
    _pane(p, face, s0 + 0.6, s1 - 0.6, 1.2, 4.0, CHOC_CREAM)
    _pane(p, face, s0 + 0.8, s1 - 0.8, 1.2, 3.8, (40, 28, 24))
    _pane(p, face, s0 + 0.8, s1 - 0.8, 1.2, 1.8, (80, 56, 42))
    for a in (s0 + 0.15, s1 - 0.95):
        _pane(p, face, a, a + 0.75, 1.2, 3.8, CHOC_RED, 0.08)
        _rod(p, face, (a + 0.05, 1.3), (a + 0.7, 3.7), 0.06, shade(CHOC_RED, 0.7), 0.09)
    _block(
        p,
        f,
        _straight(face.u + s0 - 0.4, face.v),
        (0, s1 - s0 + 0.8),
        (0, 1.8),
        (0, 1.2),
        CHOC_BRICK,
        (150, 140, 126),
        0.7,
    )
    a = face.at
    p.polygon(
        [a(s0 - 0.6, 4.6), a(s1 + 0.6, 4.6), a(s1 + 0.6, 4.1, 2.0), a(s0 - 0.6, 4.1, 2.0)],
        shade(CHOC_DARK, 1.1),
    )
    p.polygon(
        [
            a(s0 - 0.6, 4.1, 2.0),
            a(s1 + 0.6, 4.1, 2.0),
            a(s1 + 0.6, 3.75, 2.0),
            a(s0 - 0.6, 3.75, 2.0),
        ],
        face.tone(CHOC_CREAM),
    )
    for t in np.linspace(s0 - 0.6, s1 + 0.6, 12)[:-1]:
        w = (s1 - s0 + 1.2) / 11
        p.polygon(
            [a(t, 3.75, 2.0), a(t + w, 3.75, 2.0), a(t + w / 2, 3.6, 2.0)], face.tone(CHOC_CREAM)
        )
    for t in (s0 - 0.3, s1 + 0.3):
        _bar(p, a(t, 3.0), a(t, 4.05, 1.9), 0.08 * METRE, CHOC_DARK)
    for du, dv, dz in (
        (0.2, -0.3, 1.2),
        (1.2, -0.3, 1.2),
        (0.7, -0.3, 1.75),
        (s1 - s0 - 1.0, -0.25, 1.2),
    ):
        _choc_crate(p, f, face.u + s0 + du, face.v + dv - 0.6, dz)


def _choc_pod(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A gilt cocoa pod 2.8 m long for a weather vane on a ridge at (u, v, z): a rod rising to it
    with the arms of the four winds, the pod lying across it, plump and furrowed lengthwise,
    rounded at its stalk and drawn to a point turned up at its tip, lit gold on top and deep
    gold under it."""
    _rod3(p, f, (u, v, z), (u, v, z + 1.7), 0.1, CHOC_DARK)
    for d in (-1, 1):
        _rod3(p, f, (u, v, z + 0.7), (u + d * 0.6, v - d * 0.6, z + 0.7), 0.06, CHOC_DARK)
        _rod3(p, f, (u, v, z + 0.7), (u + d * 0.6, v + d * 0.6, z + 0.7), 0.06, CHOC_DARK)
    cz = z + 2.35
    half, fat = 1.45, 0.72
    ts = np.linspace(-1, 1, 25)

    def at(t: float, w: float) -> Point:
        lift = 0.35 * max(0.0, t) ** 2.5
        return f.at(u + 0.7071 * half * t, v + 0.7071 * half * t, cz + lift + w)

    def width(t: float) -> float:
        return fat * (1 - abs(t) ** 2.2) ** 0.55 * (1.08 if t < 0 else 1.0)

    top = [at(t, width(t)) for t in ts]
    bottom = [at(t, -width(t) * 0.9) for t in ts]
    p.polygon(top + bottom[::-1], shade(CHOC_GOLD, 0.62))
    p.polygon(top + [at(t, -width(t) * 0.35) for t in ts][::-1], CHOC_GOLD)
    p.polygon(top + [at(t, width(t) * 0.45) for t in ts][::-1], shade(CHOC_GOLD, 1.14))
    for k in (-0.62, -0.2, 0.2, 0.62):
        furrow = [at(t, k * width(t)) for t in ts[2:-2]]
        for q0, q1 in pairwise(furrow):
            _bar(p, q0, q1, 0.06 * METRE, shade(CHOC_GOLD, 0.66 if k < 0.5 else 0.82))
    shine = [at(t, width(t) * 0.72) for t in np.linspace(-0.55, 0.3, 6)]
    for q0, q1 in pairwise(shine):
        _bar(p, q0, q1, 0.1 * METRE, (255, 244, 200))
    _bar(p, at(-1.0, 0.0), at(-1.18, 0.12), 0.18 * METRE, shade(CHOC_GOLD, 0.7))


def _choc_stack(p: Painter, f: Frame, roof: Slope, rng: random.Random) -> None:
    """The roaster's stack: a square shaft of chocolate brick banded in cream rising out of the
    roasting house's roof, a louvred lantern of cream boards on its top under a pyramid cap and a
    gilt ball, and the warm brown haze of roasting beans drifting from it."""
    u0, u1, v0, v1 = CHOC_STACK
    foot = roof.height(u0, v1) - 0.5
    top = 16.0
    lit = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    _hall(p, f, (u0, u1, v0, v1), foot, top, CHOC_BRICK)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _brickwork(p, Wall(face, long, top), foot, top, CHOC_BRICK, rng)
        for z in (top - 3.5, top - 0.6):
            _ledge(p, face, -0.05, long + 0.05, z, 0.12, 0.25, CHOC_CREAM)
    lantern = top + 1.6
    _hall(p, f, (u0 + 0.15, u1 - 0.15, v0 + 0.15, v1 - 0.15), top, lantern, CHOC_CREAM)
    for face, long in (
        (Face(f, u0 + 0.15, v0 + 0.15, True), u1 - u0 - 0.3),
        (Face(f, u1 - 0.15, v0 + 0.15, False), v1 - v0 - 0.3),
    ):
        for z in np.arange(top + 0.2, lantern - 0.1, 0.25):
            _rod(p, face, (0.15, z), (long - 0.15, z - 0.1), 0.08, shade(CHOC_DARK, 1.2))
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    e = 0.35
    apex = (cu, cv, lantern + 1.6)
    _face(p, f, [(u0 - e, v0 - e, lantern), (u1 + e, v0 - e, lantern), apex], CHOC_TILE, 0.6)
    _face(p, f, [(u1 + e, v0 - e, lantern), (u1 + e, v1 + e, lantern), apex], CHOC_TILE, 0.6)
    _turned3(p, f, apex, [(0.0, 0.0), (0.15, 0.22), (0.4, 0.22), (0.55, 0.0)], CHOC_GOLD)
    x, y = f.at(cu, cv, lantern + 0.5)
    m = METRE
    blobs = []
    for k in range(5):
        cx, cy, r = x + 1.5 * k * m, y - 0.7 * k * m - 0.4 * m, (0.8 + 0.42 * k) * m
        blobs.append((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8))
    p.soft(blobs, CHOC_HAZE, 0.6, 0.45)
    p.soft(blobs[:3], shade(CHOC_HAZE, 0.86), 0.3, 0.4)
    p.soft(blobs[2:], shade(CHOC_HAZE, 1.2), 0.3, 0.8)


def _choc_roaster(p: Painter, f: Frame, rng: random.Random) -> None:
    """The roasting house beside the works: two storeys of the same brown brick under a tiled
    roof, a great arched door open on a roasting drum of copper turning over its glowing fire,
    the roaster's stack rising out of its roof, and a hoist door in its gable where the sacks
    come up."""
    u0, u1, v0, v1 = CHOC_ROASTER
    high = CHOC_ROASTER_EAVES
    rise = 2.8
    _choc_roof(p, f, CHOC_ROASTER, high, rise, "back", rng)
    _hall(p, f, (u0, u1, v0, v1), 0, high, CHOC_BRICK)
    lit = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    floors = (0.6, 4.0)
    _choc_walls(p, f, lit, u1 - u0, high, floors, [1.4, 5.6], (0.0, 7.0), rng)
    _choc_walls(p, f, side, v1 - v0, high, floors, [1.4, 5.6], (0.0, 7.0), rng)
    s, wide, tall = 3.5, 2.8, 3.4
    r = wide / 2
    _flat_on(p, lit, _arched(s - r - 0.3, s + r + 0.3, 0.0, tall - r, r + 0.3), CHOC_CREAM)
    door = _on_face(lit, _arched(s - r, s + r, 0.0, tall - r, r))
    p.polygon(door, (34, 24, 22))
    with _seen_through(p, door):
        floor = [
            (u0 + s - r, v0, 0.0),
            (u0 + s + r, v0, 0.0),
            (u0 + s + r, v0 + 3, 0.0),
            (u0 + s - r, v0 + 3, 0.0),
        ]
        _flat(p, f, floor, (70, 46, 36))
        du, dv = u0 + s, v0 + 1.6
        _block(
            p,
            f,
            _straight(du - 1.0, dv + 0.6),
            (0, 2.0),
            (0, 1.2),
            (0.0, 0.9),
            (60, 52, 50),
            (80, 70, 66),
            0.7,
        )
        _flat_on(
            p,
            Face(f, du - 1.0, dv - 0.6, True),
            [(0.3, 0.15), (1.7, 0.15), (1.7, 0.65), (0.3, 0.65)],
            (252, 150, 50),
        )
        _flat_on(
            p,
            Face(f, du - 1.0, dv - 0.6, True),
            [(0.5, 0.2), (1.5, 0.2), (1.5, 0.45), (0.5, 0.45)],
            (255, 222, 130),
        )
        _cylinder(p, f, (du - 1.0, dv, 1.75), (du + 1.0, dv, 1.75), 0.8, CHOC_COPPER, gloss=0.25)
        for t in (-0.5, 0.0, 0.5):
            _rod3(
                p,
                f,
                (du + t, dv - 0.79, 1.2),
                (du + t, dv - 0.79, 2.3),
                0.06,
                shade(CHOC_COPPER, 0.7),
            )
        _rod3(p, f, (du + 1.0, dv, 1.75), (du + 1.6, dv, 1.75), 0.2, (60, 56, 56))
    p.glaze(door, (255, 160, 70), 0.08)
    _pane(p, side, 2.9, 4.1, 4.4, 6.6, CHOC_CREAM)
    _pane(p, side, 3.0, 4.0, 4.5, 6.5, (40, 28, 24))
    _choc_frieze(p, lit, 0, u1 - u0, high)
    _choc_frieze(p, side, 0, v1 - v0, high)
    _choc_stack(
        p,
        f,
        Slope(
            (u1, v1 + 0.4, high - 0.4 * rise / ((v1 - v0) / 2)),
            (-1, 0),
            (0, -1),
            rise / ((v1 - v0) / 2),
            u1 - u0,
            ((0.0, (v1 - v0) / 2 + 0.4), (u1 - u0, (v1 - v0) / 2 + 0.4)),
        ),
        rng,
    )
    _choc_roof(p, f, CHOC_ROASTER, high, rise, "front", rng)
    gable = _choc_gable(p, f, CHOC_ROASTER, high, rise, rng)
    _rod(
        p,
        gable,
        ((v1 - v0) / 2, high + rise - 0.2),
        ((v1 - v0) / 2, high + rise + 0.2),
        0.1,
        CHOC_DARK,
    )
    _bar(
        p,
        gable.at((v1 - v0) / 2 - 0.2, high + 1.5),
        gable.at((v1 - v0) / 2 - 0.2, high + 1.5, 1.4),
        0.2 * METRE,
        CHOC_DARK,
    )


def _choc_conveyor(
    p: Painter,
    f: Frame,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    rng: random.Random,
) -> None:
    """A sloping belt conveyor from `a` up to `b` on a lattice frame of iron with legs to the
    ground, jute sacks of cocoa beans riding up it."""
    ua, va, za = a
    ub, vb, zb = b
    w = 0.45
    iron = (60, 58, 60)
    for t in np.linspace(0.15, 0.85, 3):
        u, v, z = ua + (ub - ua) * t, va + (vb - va) * t, za + (zb - za) * t
        for d in (-w, w):
            _rod3(p, f, (u, v + d, 0), (u, v + d, z - 0.2), 0.1, iron)
    _flat(
        p, f, [(ua, va - w, za), (ub, vb - w, zb), (ub, vb + w, zb), (ua, va + w, za)], (52, 48, 46)
    )
    for t in np.linspace(0.08, 0.92, 7):
        u, v, z = ua + (ub - ua) * t, va + (vb - va) * t, za + (zb - za) * t
        sack = shade(CHOC_JUTE, rng.uniform(0.9, 1.06))
        _block(
            p,
            f,
            _straight(u - 0.35, v + 0.3, z),
            (0, 0.7),
            (0, 0.6),
            (0.02, 0.35),
            sack,
            shade(sack, 1.1),
            0.7,
        )
    for d in (-w, w):
        rail = [(ua, va + d, za), (ub, vb + d, zb)]
        lower = [(ua, va + d, za - 0.4), (ub, vb + d, zb - 0.4)]
        _rod3(p, f, rail[0], rail[1], 0.1, iron)
        _rod3(p, f, lower[0], lower[1], 0.08, iron)
        for t in np.linspace(0, 1, 8)[:-1]:
            t1 = t + 1 / 7
            q0 = (ua + (ub - ua) * t, va + d + (vb - va) * t, za + (zb - za) * t)
            q1 = (ua + (ub - ua) * t1, va + d + (vb - va) * t1, za + (zb - za) * t1 - 0.4)
            _rod3(p, f, q0, q1, 0.05, iron)


def _choc_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A cart of jute sacks of cocoa beans from the docks with a bay horse in its shafts, drawn up
    at the foot of the conveyor along v."""
    body = (120, 84, 56)
    _block(
        p,
        f,
        _straight(u - 0.8, v + 3.0),
        (0, 1.6),
        (0, 3.0),
        (0.8, 1.0),
        body,
        shade(body, 1.15),
        0.7,
    )
    for du, dv, dz in (
        (-0.6, 0.3, 1.0),
        (0.0, 0.3, 1.0),
        (-0.6, 1.2, 1.0),
        (0.0, 1.2, 1.0),
        (-0.6, 2.1, 1.0),
        (0.0, 2.1, 1.0),
        (-0.3, 0.75, 1.4),
        (-0.3, 1.65, 1.4),
    ):
        sack = shade(CHOC_JUTE, rng.uniform(0.88, 1.05))
        _block(
            p,
            f,
            _straight(u + du, v + dv + 0.8),
            (0, 0.6),
            (0, 0.8),
            (dz, dz + 0.42),
            sack,
            shade(sack, 1.1),
            0.7,
        )
    for side in (u + 0.85,):
        rim = [
            (side, v + 1.5 + 0.62 * math.cos(t), 0.62 + 0.62 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 21)
        ]
        for q0, q1 in pairwise(rim):
            _rod3(p, f, q0, q1, 0.09, shade(body, 0.6))
        for n in range(10):
            t = math.pi * n / 5
            _rod3(
                p,
                f,
                (side, v + 1.5, 0.62),
                (side, v + 1.5 + 0.56 * math.cos(t), 0.62 + 0.56 * math.sin(t)),
                0.04,
                body,
            )
    for d in (-0.5, 0.5):
        _rod3(p, f, (u + d, v, 0.9), (u + d * 0.9, v - 2.0, 1.15), 0.07, shade(body, 0.7))

    def horse_at(a: float, s: float, h: float) -> tuple[float, float, float]:
        return u - s, v - 1.6 - a, h

    _lux_horse(p, f, horse_at, (140, 88, 54), (60, 42, 32))


def chocolate_factory() -> Sprite:
    """A chocolate works of the nineteenth century, dressed like a bar in its wrapper: three
    storeys of chocolate-brown brick banded in cream under a red-tiled roof, a cream frieze of
    gold lozenges under its eaves and a gilt cocoa pod turning on its ridge for a vane; the
    roasting house beside it with a copper roasting drum glowing through its door and its square
    stack breathing a warm brown haze from a louvred lantern; a cart of cocoa sacks at the foot of
    a conveyor carrying them up into its gable, a loading bay stacked with crates of chocolates,
    and at the end of its front the factory shop, its windows full of boxes in gold, red and
    cream under a red and cream awning."""
    rng = random.Random(1830)
    p = Painter(40, 40, (19, 28))
    cu, cv = 14.0, 3.0
    f = Frame(-(cu + cv) * METRE, -(cu - cv) * METRE / 2)
    yard = [(-0.6, -4.0, 0), (31.0, -4.0, 0), (31.0, 10.4, 0), (-0.6, 10.4, 0)]
    _flat(p, f, yard, shade(CHOC_YARD, 0.8))
    _flat(p, f, [(-0.4, -3.8, 0), (30.8, -3.8, 0), (30.8, 10.4, 0), (-0.4, 10.4, 0)], CHOC_YARD)
    for k in range(1, 7):
        _rod3(
            p,
            f,
            (-0.4, -3.8 + k * 0.56, 0),
            (30.8, -3.8 + k * 0.56, 0),
            0.03,
            shade(CHOC_YARD, 0.9),
        )
    u0, u1, v0, v1 = CHOC_BLOCK
    high = CHOC_EAVES
    _choc_roof(p, f, CHOC_BLOCK, high, CHOC_RISE, "back", rng)
    _hall(p, f, CHOC_BLOCK, 0, high, CHOC_BRICK)
    lit = Face(f, u0, v0, True)
    _choc_walls(
        p, f, lit, u1 - u0, high, CHOC_FLOORS, [1.5 + 2.5 * k for k in range(7)], (0.0, 6.9), rng
    )
    _choc_walls(
        p, f, Face(f, u1, v0, False), v1 - v0, high, CHOC_FLOORS, [1.6, 5.0, 8.4], None, rng
    )
    _choc_frieze(p, Face(f, u1, v0, False), 0, v1 - v0, high)
    _choc_shop(p, f, lit, 0.8, 5.6, rng)
    _choc_dock(p, f, lit, 12.3, 16.7)
    _choc_frieze(p, lit, 0, u1 - u0, high)
    _choc_roof(p, f, CHOC_BLOCK, high, CHOC_RISE, "front", rng)
    _choc_gable(p, f, CHOC_BLOCK, high, CHOC_RISE, rng)
    _choc_pod(p, f, 8.0, 5.0, high + CHOC_RISE + 0.2)
    _choc_roaster(p, f, rng)
    _choc_conveyor(p, f, (28.6, 3.5, 1.5), (25.2, 3.5, 5.0), rng)
    _choc_cart(p, f, 29.2, 1.0, rng)
    _lux_lamp(p, f, 7.2, -2.4)
    return p.sprite()
