"""The printing works, small, big and mega, built like models on a layout and measured in metres
by the house (parts.METRE).

A printing works prints newspapers from paper. The small one is a town printer's: a tall cream
office of four storeys on the street with a clock over its door and a lettered board on an iron
frame on its roof, and behind it a red-brick press hall under a north-light roof of glazed
ridges, its tall windows showing the presses; reels of paper stand in the yard by its store and
bundles of newspapers go out at its dispatch door onto a cart. The big one is grander: five
storeys and a porch, a longer north-light hall, a paper warehouse with a hoist and a dispatch
yard where vans load under a glazed canopy. The mega one is a newspaper palace of Fleet Street:
a stone front with a domed corner rotunda, a clock tower under a gilt Fame and a lit sign on its
roof, a rotary press hall showing its presses through tall windows, a reel store with a
travelling crane over a siding of paper wagons, and vans streaming out of its gate.

The tell is the newspapers themselves: white bundles tied with twine, stacked at the dispatch
door and heaped on the carts and vans."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _clip,
    _cylinder,
    _flat_on,
    _on_face,
    _rod3,
    _round,
    _seen_through,
    _straight,
    _turned3,
)
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _brickwork,
    _caps,
    _casement,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _stack,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]
type Block = tuple[float, float, float, float]

M = METRE

PRINT_STUCCO: RGB = (234, 224, 198)
PRINT_DRESSING: RGB = (244, 238, 222)
PRINT_PLINTH: RGB = (148, 144, 136)
PRINT_BRICK: RGB = (160, 76, 56)
PRINT_STONE: RGB = (220, 208, 180)
PRINT_SLATE: RGB = (72, 76, 90)
PRINT_ZINC: RGB = (120, 126, 132)
PRINT_INK: RGB = (30, 30, 36)
PRINT_IRON: RGB = (40, 42, 46)
PRINT_PAPER: RGB = (246, 244, 236)
PRINT_NEWSPRINT: RGB = (232, 228, 214)
PRINT_TYPE: RGB = (118, 118, 124)
PRINT_TWINE: RGB = (172, 134, 84)
PRINT_GILT: RGB = (228, 188, 84)
PRINT_GLASS: RGB = (50, 60, 76)
PRINT_GLOW: RGB = (244, 206, 136)
PRINT_CORE: RGB = (150, 112, 72)
PRINT_WHEEL: RGB = (172, 52, 40)
PRINT_SMOKE: RGB = (226, 226, 230)
PRINT_SKIN: RGB = (226, 184, 152)


# Canvas, roofs and walls ------------------------------------------------------------------------


def _print_canvas(
    u: tuple[float, float], v: tuple[float, float], top: float, centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A canvas holding everything over the ground from `u` and `v` (metres) up to `top`, with
    (u, v) `centre` at its anchor."""
    cu, cv = centre
    f = Frame(-(cu + cv) * M, -(cu - cv) * M / 2)
    corners = [f.at(a, b, z) for a in u for b in v for z in (0.0, top)]
    xs, ys = [x for x, _ in corners], [y for _, y in corners]
    left, right, up, down = min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 2
    return Painter(right - left, down - up, (-left, -up)), f


def _print_hip_roof(
    p: Painter,
    f: Frame,
    block: Block,
    eaves: float,
    rise: float,
    rng: random.Random,
    colour: RGB = PRINT_SLATE,
    eave: float = -0.25,
) -> Roof:
    """A hipped slate roof over a block longer along u than deep, its eaves `eave` out from its
    walls, or in behind a parapet when less than nothing."""
    u0, u1, v0, v1 = block
    deep = v1 - v0
    k = rise / (deep / 2)
    ze = eaves - eave * k
    h = deep / 2 + eave
    run, wide = u1 - u0 + 2 * eave, deep + 2 * eave
    hips = ((0.0, 0.0), (h, h), (run - h, h), (run, 0.0))
    ends = ((0.0, 0.0), (h, h), (wide, 0.0))
    front = Slope((u0 - eave, v0 - eave, ze), (1, 0), (0, 1), k, run, hips)
    back = Slope((u1 + eave, v1 + eave, ze), (-1, 0), (0, -1), k, run, hips)
    right = Slope((u1 + eave, v0 - eave, ze), (0, 1), (-1, 0), k, wide, ends)
    left = Slope((u0 - eave, v1 + eave, ze), (0, -1), (1, 0), k, wide, ends)
    for plane in (back, left):
        _roof_plane(p, f, plane, shade(colour, 0.62), "slate", rng)
    _roof_plane(p, f, right, shade(colour, 0.84), "slate", rng)
    _roof_plane(p, f, front, colour, "slate", rng)
    _caps(p, f, right, shade(colour, 0.84))
    _caps(p, f, front, colour)
    return Roof((front, back, right, left))


def _print_cornice(
    p: Painter, f: Frame, face: Face, s0: float, s1: float, z: float, colour: RGB = PRINT_DRESSING
) -> None:
    """A moulded cornice along a wall from `s0` to `s1` at `z`: a frieze, a row of small
    modillions and the crown jutting over them, with the shadow it casts under it."""
    _pane(p, face, s0, s1, z - 0.95, z - 0.6, colour, k=0.95)
    _ledge(p, face, s0, s1, z - 0.6, 0.06, 0.06, colour)
    s = s0 + 0.2
    while s < s1 - 0.1:
        _hall(p, f, face.jut(s, s + 0.12, 0.26), z - 0.42, z - 0.26, colour, shade(colour, 1.06))
        s += 0.36
    _ledge(
        p,
        face,
        s0 - (0.4 if not face.lit else 0),
        s1 + (0.4 if face.lit else 0),
        z,
        0.42,
        0.26,
        colour,
    )
    _shadow(p, face, s0, s1, z - 1.1, z - 0.26, 0.14)


def _print_rustication(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, wall: RGB
) -> None:
    """Banded rustication: grooves cut along the stucco of a ground floor."""
    z = z0 + 0.45
    while z < z1 - 0.1:
        _rod(p, face, (s0, z), (s1, z), 0.05, shade(wall, 0.8))
        z += 0.45


def _print_quoins(
    p: Painter, face: Face, long: float, z0: float, z1: float, colour: RGB, ends: str = "both"
) -> None:
    """Raised stucco quoins up a wall's corners, long and short in turn, each grooved under."""
    z, n = z0, 0
    while z + 0.5 <= z1:
        w = 0.7 if n % 2 == 0 else 0.42
        for a, b in ((0.0, w), (long - w, long)):
            if (a == 0.0 and ends == "right") or (a > 0 and ends == "left"):
                continue
            _pane(p, face, a, b, z + 0.04, z + 0.48, colour, 0.04)
            _rod(p, face, (a, z + 0.04), (b, z + 0.04), 0.03, shade(colour, 0.86), 0.04)
        z, n = z + 0.52, n + 1


def _print_sash(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    head: str = "",
    glass: RGB = PRINT_GLASS,
    wall: RGB = PRINT_STUCCO,
) -> None:
    """A sash window of the office in a stucco architrave, under a cornice on consoles when `head`
    is "cornice", a little pediment when "pediment", or nothing."""
    _casement(
        p,
        face,
        s,
        z0,
        z1,
        wide,
        wall,
        PRINT_PAPER,
        glass=glass,
        bars="sash",
        sill=PRINT_DRESSING,
        surround=PRINT_DRESSING,
    )
    r = wide / 2 + 0.2
    if head == "cornice":
        _ledge(p, face, s - r - 0.08, s + r + 0.08, z1 + 0.5, 0.2, 0.14, PRINT_DRESSING)
        _pane(p, face, s - r, s + r, z1 + 0.2, z1 + 0.36, PRINT_DRESSING, k=0.95)
        for c in (s - r, s + r - 0.12):
            _pane(p, face, c, c + 0.12, z1 - 0.2, z1 + 0.36, PRINT_DRESSING, 0.06, 1.02)
        _shadow(p, face, s - r, s + r, z1 + 0.16, z1 + 0.36, 0.12)
    elif head == "pediment":
        p.polygon(
            [
                face.at(s - r - 0.08, z1 + 0.22),
                face.at(s + r + 0.08, z1 + 0.22),
                face.at(s, z1 + 0.72),
            ],
            face.tone(PRINT_DRESSING, 1.02),
        )
        p.polygon(
            [
                face.at(s - r + 0.12, z1 + 0.3),
                face.at(s + r - 0.12, z1 + 0.3),
                face.at(s, z1 + 0.6),
            ],
            face.tone(PRINT_DRESSING, 0.9),
        )


def _print_arched_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    glow: float = 0.0,
    wall: RGB = PRINT_BRICK,
) -> None:
    """A tall round-headed window of the press hall `wide` across about `s` along a brick wall,
    from its sill `z0` up to the crown of its arch `z1`: a ring of stone voussoirs with a
    keystone, the reveal, a cast-iron frame of small panes and the press room's gaslight warming
    its lower panes `glow` of the way up."""
    r = wide / 2
    spring = z1 - r
    _flat_on(p, face, _arched(s - r - 0.22, s + r + 0.22, spring, spring, r + 0.22), PRINT_STONE)
    _flat_on(p, face, _arched(s - r, s + r, z0, spring, r), shade(wall, 0.4))
    f0, f1 = (s - r + 0.08, s + r) if face.lit else (s - r, s + r - 0.08)
    g0, g1 = f0 + 0.06, f1 - 0.06
    _flat_on(p, face, _arched(f0, f1, z0, spring, (f1 - f0) / 2), PRINT_IRON)
    _flat_on(p, face, _arched(g0, g1, z0 + 0.06, spring, (g1 - g0) / 2 - 0.04), PRINT_GLASS)
    if glow > 0:
        top = z0 + (spring - z0) * glow
        _pane(p, face, g0, g1, z0 + 0.06, top, (124, 96, 70))
        _pane(p, face, g0, g1, z0 + 0.06, z0 + 0.06 + (top - z0) * 0.5, (176, 130, 84))
    p.polygon(
        [
            face.at(g0, spring + 0.3),
            face.at(g0 + (g1 - g0) * 0.55, spring + 0.3),
            face.at(g0, spring - 1.0),
        ],
        face.tone(shade(PRINT_GLASS, 1.6)),
    )
    for k in range(1, 4):
        a = g0 + (g1 - g0) * k / 4
        _rod(
            p,
            face,
            (a, z0 + 0.06),
            (a, spring + r * math.sin(math.acos(abs(2 * k / 4 - 1)))),
            0.05,
            PRINT_IRON,
        )
    z = z0 + 0.5
    while z < spring + r * 0.6:
        lo, hi = g0, g1
        if z > spring:
            half = math.sqrt(max(0.0, (r - 0.1) ** 2 - (z - spring) ** 2))
            lo, hi = s - half, s + half
        _rod(p, face, (lo, z), (hi, z), 0.05, PRINT_IRON)
        z += 0.5
    _pane(p, face, s - 0.16, s + 0.16, z1 - 0.1, z1 + 0.26, shade(PRINT_STONE, 1.05), 0.03)
    _ledge(p, face, s - r - 0.15, s + r + 0.15, z0, 0.16, 0.14, PRINT_STONE)


def _print_corbels(p: Painter, f: Frame, face: Face, s0: float, s1: float, z: float) -> None:
    """A brick corbel table under the eaves of the press hall: a row of little brick brackets
    and a band jutting over them."""
    s = s0 + 0.25
    while s < s1 - 0.2:
        _hall(
            p,
            f,
            face.jut(s, s + 0.2, 0.14),
            z - 0.55,
            z - 0.3,
            PRINT_BRICK,
            shade(PRINT_BRICK, 1.1),
        )
        s += 0.5
    _ledge(p, face, s0, s1, z, 0.2, 0.3, shade(PRINT_BRICK, 1.04))
    _shadow(p, face, s0, s1, z - 0.7, z - 0.3, 0.12)


def _print_clock(p: Painter, face: Face, s: float, z: float, r: float, o: float = 0.03) -> None:
    """A clock face `r` round on a wall: a white dial in a gilt rim, black hour marks and black
    hands at ten past ten."""
    for rr, colour, out in ((r * 1.16, PRINT_GILT, o), (r, PRINT_PAPER, o + 0.02)):
        ring = [
            (s + rr * math.cos(t), z + rr * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 25)[:-1]
        ]
        _flat_on(p, face, ring, colour, out, 1.05)
    for h in range(0, 12, 3):
        t = math.pi * h / 6
        _rod(
            p,
            face,
            (s + r * 0.72 * math.cos(t), z + r * 0.72 * math.sin(t)),
            (s + r * 0.9 * math.cos(t), z + r * 0.9 * math.sin(t)),
            0.08 * r,
            PRINT_INK,
            o + 0.03,
        )
    _rod(p, face, (s, z), (s - r * 0.5, z + r * 0.3), 0.1 * r, PRINT_INK, o + 0.04)
    _rod(p, face, (s, z), (s + r * 0.6, z + r * 0.45), 0.07 * r, PRINT_INK, o + 0.04)


def _print_fame(p: Painter, f: Frame, u: float, v: float, z: float, tall: float) -> None:
    """A tiny gilt figure of Fame `tall` metres high on a ball at (u, v, z): a robed figure turned
    to the viewer with wings spread behind her and a long trumpet raised to her lips."""
    x, y = f.at(u, v, z)
    k = tall * M
    lit, deep = PRINT_GILT, shade(PRINT_GILT, 0.66)
    q = 0.09 * k
    p.ellipse(x - q, y - 2 * q, x + q, y, deep)
    for side, tone in ((-1, shade(PRINT_GILT, 0.8)), (1, deep)):
        p.polygon(
            [
                (x + side * 0.06 * k, y - 0.66 * k),
                (x + side * 0.42 * k, y - 0.98 * k),
                (x + side * 0.3 * k, y - 0.7 * k),
                (x + side * 0.22 * k, y - 0.5 * k),
            ],
            tone,
        )
    p.polygon(
        [
            (x - 0.14 * k, y - 0.15 * k),
            (x + 0.14 * k, y - 0.15 * k),
            (x + 0.07 * k, y - 0.74 * k),
            (x - 0.07 * k, y - 0.74 * k),
        ],
        lit,
    )
    p.polygon(
        [
            (x + 0.02 * k, y - 0.15 * k),
            (x + 0.14 * k, y - 0.15 * k),
            (x + 0.07 * k, y - 0.74 * k),
            (x + 0.02 * k, y - 0.74 * k),
        ],
        deep,
    )
    p.blob(x - 0.07 * k, y - 0.9 * k, x + 0.07 * k, y - 0.74 * k, lit)
    _bar(p, (x - 0.05 * k, y - 0.68 * k), (x - 0.22 * k, y - 0.98 * k), 0.06 * k, lit)
    _bar(p, (x, y - 0.84 * k), (x - 0.42 * k, y - 1.16 * k), 0.04 * k, shade(PRINT_GILT, 1.12))
    p.polygon(
        [(x - 0.42 * k, y - 1.16 * k), (x - 0.5 * k, y - 1.24 * k), (x - 0.36 * k, y - 1.2 * k)],
        shade(PRINT_GILT, 1.12),
    )


def _print_flue(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, smoke: bool = True
) -> None:
    """The iron flue of the press engine's boiler standing up through the roof at (u, v): a round
    black pipe banded at its joints and held by stays, under a conical rain cap, a wisp of
    smoke drifting from it."""
    r = 0.34
    _cylinder(p, f, (u, v, z0), (u, v, z1), r, PRINT_IRON, cap=(20, 20, 22), steps=12, gloss=0.18)
    z = z0 + 1.2
    while z < z1 - 0.3:
        _cylinder(p, f, (u, v, z), (u, v, z + 0.12), r + 0.05, shade(PRINT_IRON, 1.2), steps=12)
        z += 1.4
    for du, dv in ((-1.6, -1.0), (1.2, -1.4)):
        _rod3(p, f, (u, v, z1 - 1.4), (u + du, v + dv, z0 + 0.4), 0.03, (70, 70, 74))
    _cylinder(
        p, f, (u, v, z1 + 0.25), (u, v, z1 + 0.65), 0.62, PRINT_IRON, r1=0.08, steps=12, gloss=0.2
    )
    for du, dv in ((-0.3, 0.3), (0.3, -0.3)):
        _rod3(
            p,
            f,
            (u + du * 0.6, v + dv * 0.6, z1),
            (u + du * 0.6, v + dv * 0.6, z1 + 0.28),
            0.05,
            PRINT_IRON,
        )
    if smoke:
        x, y = f.at(u, v, z1 + 0.8)
        puffs = [(0.2, -0.4, 0.55), (0.9, -1.2, 0.7), (1.9, -1.8, 0.85), (3.1, -2.2, 0.9)]
        p.soft(
            [
                (
                    x + a * M - r_ * M,
                    y + b * M - r_ * M * 0.8,
                    x + a * M + r_ * M,
                    y + b * M + r_ * M * 0.8,
                )
                for a, b, r_ in puffs
            ],
            PRINT_SMOKE,
            0.6,
            0.25,
        )


def _print_hall_walls(
    p: Painter,
    f: Frame,
    block: Block,
    eaves: float,
    rng: random.Random,
    shown: float = 0.0,
) -> tuple[Face, Face]:
    """The brick walls of a press hall: a stone plinth, brickwork from `shown` along its lit wall,
    a stone band where its arches spring and a corbel table under its eaves."""
    u0, u1, v0, v1 = block
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, block, 0, eaves, PRINT_BRICK)
    seen = Face(f, u0 + shown, v0, True)
    _brickwork(p, Wall(seen, long - shown, eaves), 0.7, eaves, PRINT_BRICK, rng)
    _brickwork(p, Wall(side, deep, eaves), 0.7, eaves, PRINT_BRICK, rng)
    for face, length in ((lit, long), (side, deep)):
        _pane(p, face, 0, length, 0, 0.7, PRINT_PLINTH)
        _ledge(p, face, 0, length, 0.7, 0.1, 0.12, shade(PRINT_PLINTH, 1.12))
        _print_corbels(p, f, face, 0, length, eaves)
    return lit, side


def _print_open_door(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    tall: float,
    inside: Callable[[], None] | None = None,
    leaf: RGB = (46, 76, 60),
) -> None:
    """A round-headed doorway `wide` across about `s` along a brick wall, `tall` to its crown: a
    stone arch over a fanlight of iron bars, the gloom of the hall inside warmed by its gaslight,
    and its two leaves of painted planks swung open out of the wall."""
    r = wide / 2
    spring = tall - r
    _flat_on(p, face, _arched(s - r - 0.25, s + r + 0.25, spring, spring, r + 0.25), PRINT_STONE)
    _flat_on(p, face, _arched(s - r, s + r, 0, spring, r), (30, 26, 26))
    _pane(p, face, s - r * 0.5, s + r * 0.5, 1.2, spring - 0.3, (74, 56, 42))
    _pane(p, face, s - r * 0.3, s + r * 0.3, 1.6, spring - 0.6, (112, 84, 56))
    if inside is not None:
        inside()
    _flat_on(p, face, _arched(s - r, s + r, spring - 0.08, spring, r), PRINT_IRON)
    _flat_on(p, face, _arched(s - r + 0.1, s + r - 0.1, spring, spring, r - 0.12), PRINT_GLASS)
    for k in (-0.6, 0.0, 0.6):
        _rod(
            p,
            face,
            (s, spring),
            (s + r * 0.9 * math.sin(k), spring + r * 0.9 * math.cos(k)),
            0.05,
            PRINT_IRON,
        )
    hinges = [(s - r, -1), (s + r, 1)]
    if not face.lit:
        hinges.reverse()
    for hinge, way in hinges:
        w = r * 0.96
        free = hinge + way * 0.22 * w
        a = face.at
        panel = [
            a(hinge, 0.02, 0.04),
            a(free, 0.02, w),
            a(free, spring - 0.04, w),
            a(hinge, spring - 0.04, 0.04),
        ]
        tone = shade(leaf, SHADED * 0.95) if face.lit else leaf
        p.polygon(panel, tone)
        for k in range(1, 4):
            t = k / 4
            sk, ok = hinge + (free - hinge) * t, 0.04 + (w - 0.04) * t
            p.line([a(sk, 0.1, ok), a(sk, spring - 0.1, ok)], shade(tone, 1.3))
        for z in (0.6, spring - 0.6):
            _bar(p, a(hinge, z, 0.04), a(free, z, w), 0.08 * M, shade(tone, 1.25))
    _pane(p, face, s - 0.17, s + 0.17, tall - 0.12, tall + 0.3, shade(PRINT_STONE, 1.05), 0.03)


# Newspapers and paper -------------------------------------------------------------------------


def _print_bundle(p: Painter, f: Frame, u: float, v: float, z: float, turned: bool = False) -> None:
    """A bundle of folded newspapers 0.6 m by 0.42 m lying at (u, v, z), its longer side along u
    or along v if `turned`: the front page white on top with a grey column of print, the folded
    edges of the papers striping its sides faintly, and a cross of twine over it."""
    a_long, s_wide, high = 0.6, 0.42, 0.26
    if turned:

        def at(a: float, s: float, h: float) -> Vec:
            return u + s, v - a, z + h

    else:

        def at(a: float, s: float, h: float) -> Vec:
            return u + a, v - s, z + h

    _block(p, f, at, (0, a_long), (0, s_wide), (0, high), PRINT_NEWSPRINT, PRINT_PAPER, 0.86)
    _rod3(
        p,
        f,
        at(0.02, s_wide, 0.13),
        at(a_long - 0.02, s_wide, 0.13),
        0.02,
        shade(PRINT_NEWSPRINT, 0.9),
    )
    column = [
        at(0.08, 0.08, high),
        at(0.2, 0.08, high),
        at(0.2, s_wide - 0.08, high),
        at(0.08, s_wide - 0.08, high),
    ]
    p.polygon([f.at(*q) for q in column], shade(PRINT_PAPER, 0.84))
    _rod3(p, f, at(a_long * 0.55, 0, high), at(a_long * 0.55, s_wide, high), 0.03, PRINT_TWINE)
    _rod3(p, f, at(0.04, s_wide / 2, high), at(a_long - 0.04, s_wide / 2, high), 0.03, PRINT_TWINE)


def _print_bundles(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    layout: list[str],
    rng: random.Random,
    turned: bool = False,
) -> None:
    """Bundles of newspapers stacked from (u, v, z): `layout` gives a string for each layer from the
    bottom, a character for each place in it, rows from the back separated by '/', '#' a bundle
    and '.' none."""
    step_a, step_s = (0.62, 0.44)
    for n, layer in enumerate(layout):
        rows = layer.split("/")
        for r, row in enumerate(rows):
            for c, mark in enumerate(row):
                if mark != "#":
                    continue
                jitter = rng.uniform(-0.03, 0.03)
                if turned:
                    bu, bv = u + r * step_s + jitter, v - c * step_a
                else:
                    bu, bv = u + c * step_a + jitter, v - r * step_s
                _print_bundle(p, f, bu, bv, z + n * 0.26, turned)


def _print_reel(
    p: Painter, f: Frame, centre: Vec, axis: str, r: float = 0.48, long: float = 1.0
) -> None:
    """A reel of newsprint `r` round and `long` metres wide lying or standing at `centre` with
    its axis along `axis` (u, v or z): white paper wound round a brown core, its end ringed."""
    cu, cv, cz = centre
    d = {"u": (1.0, 0.0, 0.0), "v": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}[axis]
    a = (cu - d[0] * long / 2, cv - d[1] * long / 2, cz - d[2] * long / 2)
    b = (cu + d[0] * long / 2, cv + d[1] * long / 2, cz + d[2] * long / 2)
    paper = (238, 234, 220)
    _cylinder(p, f, a, b, r, paper, cap=paper, steps=16, gloss=0.08)
    end, e1, e2 = {
        "u": (b, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
        "v": (a, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        "z": (b, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    }[axis]
    tone = 0.9 if axis == "v" else (0.8 if axis == "u" else 1.0)
    for rr, colour in (
        (r * 0.72, shade(paper, 0.9 * tone)),
        (r * 0.62, shade(paper, 0.97 * tone)),
        (r * 0.24, PRINT_CORE),
        (r * 0.12, (60, 46, 36)),
    ):
        p.polygon([f.at(*q) for q in _round(end, e1, e2, rr, 16)], colour)


# Life: people, horses, carts and vans ---------------------------------------------------------


def _print_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    *,
    legs: RGB = (52, 52, 60),
    hat: RGB | None = (44, 42, 46),
    tall: float = 1.75,
    z: float = 0.0,
    load: str = "",
) -> None:
    """Someone standing at (u, v, z), `tall` metres: legs, a coat lit on the left, a face and a hat
    or cap, and if given a `load`: a bundle of papers on the shoulder ("bundle"), a paper held up
    to sell ("paper") or a satchel of papers at the hip ("bag")."""
    x, y = f.at(u, v, z)
    k = tall / 1.75 * M
    _bar(p, (x - 0.1 * k, y), (x - 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.9))
    _bar(p, (x + 0.1 * k, y), (x + 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.72))
    body = [(-0.25, 0.8), (0.25, 0.8), (0.22, 1.48), (-0.22, 1.48)]
    p.polygon([(x + a * k, y - b * k) for a, b in body], coat)
    p.polygon(
        [(x + a * k, y - b * k) for a, b in [(0.06, 0.8), (0.25, 0.8), (0.22, 1.48), (0.06, 1.48)]],
        shade(coat, 0.76),
    )
    p.blob(x - 0.13 * k, y - 1.76 * k, x + 0.13 * k, y - 1.46 * k, PRINT_SKIN)
    if hat is not None:
        p.blob(x - 0.2 * k, y - 1.8 * k, x + 0.2 * k, y - 1.68 * k, hat)
        p.blob(x - 0.13 * k, y - 1.9 * k, x + 0.13 * k, y - 1.7 * k, hat)
    if load == "bundle":
        top = [(-0.1, 1.95), (0.4, 1.75), (0.6, 1.85), (0.1, 2.05)]
        p.polygon([(x + a * k, y - b * k) for a, b in top], PRINT_PAPER)
        side = [(-0.1, 1.95), (0.4, 1.75), (0.4, 1.55), (-0.1, 1.75)]
        p.polygon([(x + a * k, y - b * k) for a, b in side], PRINT_NEWSPRINT)
        _bar(p, (x + 0.15 * k, y - 1.65 * k), (x + 0.15 * k, y - 1.86 * k), 0.04 * k, PRINT_TWINE)
        _bar(p, (x - 0.2 * k, y - 1.4 * k), (x - 0.05 * k, y - 1.85 * k), 0.1 * k, shade(coat, 0.9))
    elif load == "paper":
        _bar(p, (x - 0.2 * k, y - 1.4 * k), (x - 0.5 * k, y - 1.7 * k), 0.1 * k, shade(coat, 0.95))
        page = [(-0.78, 1.62), (-0.42, 1.68), (-0.42, 2.1), (-0.78, 2.04)]
        p.polygon([(x + a * k, y - b * k) for a, b in page], PRINT_PAPER)
        _bar(p, (x - 0.74 * k, y - 1.96 * k), (x - 0.46 * k, y - 2.01 * k), 0.06 * k, PRINT_INK)
        for h in (1.84, 1.74):
            _bar(
                p,
                (x - 0.74 * k, y - h * k),
                (x - 0.46 * k, y - (h + 0.05) * k),
                0.03 * k,
                PRINT_TYPE,
            )
    if load in ("bag", "paper"):
        p.polygon(
            [
                (x + a * k, y - b * k)
                for a, b in [(0.08, 0.86), (0.4, 0.92), (0.38, 1.24), (0.1, 1.2)]
            ],
            (214, 200, 168),
        )
        p.polygon(
            [
                (x + a * k, y - b * k)
                for a, b in [(0.12, 1.18), (0.38, 1.22), (0.36, 1.32), (0.12, 1.28)]
            ],
            PRINT_PAPER,
        )
        _bar(p, (x - 0.2 * k, y - 1.46 * k), (x + 0.36 * k, y - 1.2 * k), 0.05 * k, (150, 120, 84))


def _print_heading(u: float, v: float, way: str, z: float = 0.0) -> Local:
    """Local metres of a cart or van at (u, v, z) facing `way`, u or -v: `a` forward, `s` towards
    the viewer, `h` up."""
    if way == "u":
        return lambda a, s, h: (u + a, v - s, z + h)
    return lambda a, s, h: (u + s, v - a, z + h)


def _print_cart(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    way: str,
    rng: random.Random,
    coat: RGB = (128, 78, 48),
    mane: RGB = (44, 34, 30),
    heap: tuple[str, ...] = ("####/####/####", "####/####/.##.", ".##./.##."),
) -> None:
    """A light four-wheeled newspaper cart standing at (u, v), its horse in the shafts facing
    `way`: a black bed with red wheels and a low rail round it, heaped with bundles of
    newspapers."""
    at = _print_heading(u, v, way)
    body = (44, 42, 46)
    for a, r in ((0.55, 0.52), (2.35, 0.42)):
        _lux_wheel(p, f, at, a, -0.72, r, PRINT_WHEEL)
    _block(p, f, at, (0.0, 2.9), (-0.7, 0.7), (0.82, 1.0), body, shade(body, 1.3), 0.7)
    _rod3(p, f, at(2.9, -0.7, 1.0), at(2.9, 0.7, 1.0), 0.06, PRINT_GILT)
    for s in (-0.7,):
        for a in (0.1, 1.0, 1.9, 2.8):
            _rod3(p, f, at(a, s, 1.0), at(a, s, 1.3), 0.06, body)
        _rod3(p, f, at(0.05, s, 1.3), at(2.85, s, 1.3), 0.06, body)
    if way == "u":
        _print_bundles(p, f, u + 0.12, v + 0.62, 1.0, list(heap), rng)
    else:
        _print_bundles(p, f, u - 0.62, v - 0.12, 1.0, list(heap), rng, turned=True)
    for a in (0.1, 1.0, 1.9, 2.8):
        _rod3(p, f, at(a, 0.7, 1.0), at(a, 0.7, 1.3), 0.06, body)
    _rod3(p, f, at(0.05, 0.7, 1.3), at(2.85, 0.7, 1.3), 0.06, body)
    _rod3(p, f, at(0.05, 0.7, 1.0), at(2.85, 0.7, 1.0), 0.1, PRINT_GILT)
    for side in (-0.42, 0.42):
        _rod3(p, f, at(2.8, side, 0.95), at(4.9, side * 0.9, 1.2), 0.07, (60, 48, 40))
    _lux_horse(p, f, _print_heading(*_print_ahead(u, v, way, 4.25), way), coat, mane)
    for a, r in ((0.55, 0.52), (2.35, 0.42)):
        _lux_wheel(p, f, at, a, 0.72, r, PRINT_WHEEL)


def _print_ahead(u: float, v: float, way: str, d: float) -> tuple[float, float]:
    return (u + d, v) if way == "u" else (u, v - d)


def _print_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A cast-iron gas lamp 3.6 m tall on a fluted foot, its glass lantern lit."""
    _rod3(p, f, (u, v, 0), (u, v, 0.55), 0.3, PRINT_IRON)
    _rod3(p, f, (u, v, 0.55), (u, v, 3.2), 0.13, PRINT_IRON)
    _rod3(p, f, (u - 0.25, v + 0.25, 3.0), (u + 0.25, v - 0.25, 3.0), 0.07, PRINT_IRON)
    x, y = f.at(u, v, 3.2)
    m = M
    p.polygon(
        [
            (x - 0.2 * m, y),
            (x + 0.2 * m, y),
            (x + 0.3 * m, y - 0.62 * m),
            (x - 0.3 * m, y - 0.62 * m),
        ],
        (250, 222, 150),
    )
    _bar(p, (x, y), (x, y - 0.62 * m), 0.05 * m, PRINT_IRON)
    p.polygon(
        [(x - 0.4 * m, y - 0.62 * m), (x + 0.4 * m, y - 0.62 * m), (x, y - 0.95 * m)], PRINT_IRON
    )


# Signs, sawtooth halls, presses, railway and crane -------------------------------------------


def _print_sky_sign(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: float,
    feet: Callable[[float], float],
    board: tuple[float, float],
    rng: random.Random,
    lit: bool = False,
) -> None:
    """A sign on a roof: a board facing the street from `u[0]` to `u[1]` at `v`, from `board[0]`
    up to `board[1]`, on iron lattice posts standing on the roof at the heights `feet` gives, raked
    back by struts: black with a gilt rule round it and a row of tiny gilt letters, or when `lit`
    its letters glowing and a string of lamps along its top and foot."""
    u0, u1 = u
    z0, z1 = board
    frame = (70, 72, 78)
    for c in np.linspace(u0 + 0.4, u1 - 0.4, max(2, round((u1 - u0) / 3.2) + 1)):
        foot = feet(c)
        for dv in (0.0, 0.9):
            for side in (-0.15, 0.15):
                _rod3(p, f, (c + side, v + dv, foot), (c + side, v + dv, z0 + 0.1), 0.11, frame)
        z = foot
        n = 0
        while z < z0 - 0.3:
            step = min(0.6, z0 - z)
            side = 0.15 if n % 2 else -0.15
            _rod3(p, f, (c + side, v, z), (c - side, v, z + step), 0.06, frame)
            z, n = z + step, n + 1
        _rod3(p, f, (c, v, z0 - 0.2), (c, v + 1.6, feet(c) + 0.1), 0.08, frame)
    face = Face(f, u0, v, True)
    long = u1 - u0
    end = Face(f, u1, v, False)
    _pane(p, end, 0, 0.18, z0, z1, PRINT_INK, 0, 0.8)
    _pane(p, face, 0, long, z0, z1, PRINT_INK)
    _rod(p, face, (0.06, z0 + 0.07), (long - 0.06, z0 + 0.07), 0.05, PRINT_GILT, 0.01)
    _rod(p, face, (0.06, z1 - 0.07), (long - 0.06, z1 - 0.07), 0.05, PRINT_GILT, 0.01)
    for s in (0.06, long - 0.06):
        _rod(p, face, (s, z0 + 0.07), (s, z1 - 0.07), 0.05, PRINT_GILT, 0.01)
    letter = (255, 236, 176) if lit else shade(PRINT_GILT, 0.92)
    high = (z1 - z0) * (0.42 if lit else 0.3)
    mid = (z0 + z1) / 2
    s = long * 0.08
    while s < long * 0.92:
        wide = rng.uniform(0.12, 0.26) * (z1 - z0) / 1.4
        _pane(p, face, s, s + wide, mid - high / 2, mid + high / 2, letter, 0.02)
        s += wide + (0.42 if rng.random() < 0.15 else 0.1) * (z1 - z0) / 1.4
    if lit:
        x0, y0 = face.at(0, z1)
        x1, y1 = face.at(long, z0)
        p.soft(
            [(x0 - 0.6 * M, y0 - 0.5 * M, x1 + 0.6 * M, y1 + 0.5 * M)], (255, 226, 150), 0.18, 0.5
        )
        for z in (z0 - 0.08, z1 + 0.08):
            for t in np.linspace(0.15, long - 0.15, max(4, round(long / 0.45))):
                x, y = face.at(t, z, 0.03)
                q = 0.07 * M
                p.blob(x - q, y - q, x + q, y + q, (255, 244, 200))


def _print_sawtooth_roof(
    p: Painter,
    f: Frame,
    block: Block,
    eaves: float,
    teeth: int,
    rise: float,
    colour: RGB = PRINT_SLATE,
) -> None:
    """A north-light roof of `teeth` ridges running along u: each a steep face of glass in iron
    bars turned to the street and a slope of slates falling away behind it, drawn from the back."""
    u0, u1, v0, v1 = block
    w = (v1 - v0) / teeth
    lean = 0.55
    glass = (118, 140, 158)
    for k in reversed(range(teeth)):
        a = v0 + k * w
        b, top = a + w, eaves + rise
        slope = [
            (u0, a + lean, top),
            (u1 + 0.15, a + lean, top),
            (u1 + 0.15, b, eaves),
            (u0, b, eaves),
        ]
        p.polygon([f.at(*q) for q in slope], shade(colour, 0.78), shade(colour, 0.55))
        for t in np.linspace(0.25, 0.75, 3):
            z = top - (top - eaves) * t
            vv = a + lean + (b - a - lean) * t
            _rod3(p, f, (u0, vv, z), (u1 + 0.15, vv, z), 0.04, shade(colour, 0.66))
        pane = [(u0, a, eaves), (u1, a, eaves), (u1, a + lean, top), (u0, a + lean, top)]
        p.polygon([f.at(*q) for q in pane], glass)
        sheen = [
            (u0, a + 0.1, eaves + 0.4),
            (u0 + (u1 - u0) * 0.35, a + 0.1, eaves + 0.4),
            (u0 + (u1 - u0) * 0.2, a + lean - 0.1, top - 0.3),
            (u0, a + lean - 0.1, top - 0.3),
        ]
        p.polygon([f.at(*q) for q in sheen], shade(glass, 1.1))
        c = u0 + 0.45
        while c < u1:
            _rod3(p, f, (c, a, eaves), (c, a + lean, top), 0.05, PRINT_IRON)
            c += 0.9
        _rod3(
            p,
            f,
            (u0, a + lean * 0.5, eaves + rise * 0.5),
            (u1, a + lean * 0.5, eaves + rise * 0.5),
            0.05,
            PRINT_IRON,
        )
        _rod3(p, f, (u0, a + lean, top), (u1 + 0.15, a + lean, top), 0.16, shade(colour, 1.2))
        _rod3(p, f, (u0, a, eaves), (u1, a, eaves), 0.12, shade(PRINT_ZINC, 0.9))


def _print_sawtooth_end(
    p: Painter,
    f: Frame,
    block: Block,
    eaves: float,
    teeth: int,
    rise: float,
    wall: RGB = PRINT_BRICK,
) -> Face:
    """The end wall of a north-light hall under the zigzag of its roof: a brick gable for every
    ridge, coped in stone."""
    _, u1, v0, v1 = block
    w = (v1 - v0) / teeth
    lean = 0.55
    side = Face(f, u1, v0, False)
    for k in range(teeth):
        a = k * w
        p.polygon(
            [side.at(a, eaves), side.at(a + lean, eaves + rise), side.at(a + w, eaves)],
            side.tone(wall),
        )
        z = eaves + 0.3
        while z < eaves + rise - 0.2:
            t = (z - eaves) / rise
            _rod(
                p,
                side,
                (a + lean * t + 0.05, z),
                (a + w - (w - lean) * t - 0.05, z),
                0.03,
                shade(wall, 0.8),
            )
            z += 0.3
        _bar(
            p,
            side.at(a - 0.05, eaves - 0.05),
            side.at(a + lean, eaves + rise + 0.1),
            0.22 * M,
            side.tone(PRINT_STONE, 0.95),
        )
        _bar(
            p,
            side.at(a + lean, eaves + rise + 0.1),
            side.at(a + w + 0.05, eaves - 0.05),
            0.22 * M,
            side.tone(PRINT_STONE, 0.95),
        )
    return side


def _print_press(p: Painter, face: Face, c: float, z0: float, k: float = 1.0) -> None:
    """A rotary press seen through a window, `c` along the wall, `k` times its full size: black
    iron side frames holding its printing cylinders, a reel of paper feeding it and the white web
    running up over the cylinders to the folder, which drops a pile of papers."""
    iron, roller = (34, 34, 40), (92, 94, 102)
    o = -0.4
    _pane(p, face, c - 1.4 * k, c + 1.4 * k, z0, z0 + 0.3 * k, iron, o)
    for a in (c - 1.4 * k, c + 1.1 * k):
        _pane(p, face, a, a + 0.3 * k, z0, z0 + 2.7 * k, iron, o)
    _pane(p, face, c - 1.4 * k, c + 1.4 * k, z0 + 2.45 * k, z0 + 2.75 * k, iron, o)
    for cz in (0.85, 1.75):
        for cs in (-0.5, 0.5):
            x, y = face.at(c + cs * k, z0 + cz * k, o)
            q = 0.37 * M * k
            p.ellipse(x - q, y - q, x + q, y + q, face.tone(roller))
            p.blob(x - q * 0.6, y - q * 0.6, x, y - q * 0.1, face.tone(shade(roller, 1.5)))
    web = [
        (-2.0, 0.95),
        (-0.6, 1.22),
        (0.55, 1.38),
        (-0.45, 2.12),
        (0.7, 2.62),
        (1.75, 2.2),
        (1.75, 0.7),
    ]
    for (a0, h0), (a1, h1) in pairwise(web):
        _rod(
            p,
            face,
            (c + a0 * k, z0 + h0 * k),
            (c + a1 * k, z0 + h1 * k),
            0.1 * k,
            PRINT_PAPER,
            o + 0.05,
        )
    x, y = face.at(c - 2.0 * k, z0 + 0.5 * k, o)
    q = 0.5 * M * k
    p.ellipse(x - q, y - q, x + q, y + q, face.tone((236, 232, 218)))
    p.blob(x - q * 0.25, y - q * 0.25, x + q * 0.25, y + q * 0.25, face.tone(PRINT_CORE))
    for n in range(4):
        h = z0 + n * 0.12 * k
        _pane(
            p, face, c + 1.5 * k, c + 2.1 * k, h, h + 0.1 * k, PRINT_PAPER, o + 0.1, 0.95 - 0.04 * n
        )


def _print_press_bay(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    k: float = 0.8,
    offset: float = 0.0,
    wall: RGB = PRINT_BRICK,
) -> None:
    """A tall round-headed window of a press hall `wide` across about `s`, from `z0` to its crown
    `z1`: a ring of stone voussoirs, and through its iron glazing the press room in gaslight with
    a rotary press running, `offset` along from its middle."""
    r = wide / 2
    spring = z1 - r
    _flat_on(p, face, _arched(s - r - 0.24, s + r + 0.24, spring, spring, r + 0.24), PRINT_STONE)
    outline = _arched(s - r, s + r, z0, spring, r)
    _flat_on(p, face, outline, (56, 64, 78))
    with _seen_through(p, _on_face(face, outline)):
        _pane(p, face, s - r, s + r, z0, z0 + 3.4 * k + 1.0, (184, 142, 94))
        _pane(p, face, s - r, s + r, z0 + 3.4 * k + 0.4, z0 + 3.4 * k + 1.0, (150, 116, 80))
        _pane(p, face, s - r, s + r, z0, z0 + 0.7, (128, 96, 66))
        _print_press(p, face, s + offset, z0 + 0.1, k)
    p.polygon(
        [
            face.at(s - r + 0.1, spring + r * 0.8),
            face.at(s + r * 0.3, spring + r * 0.9),
            face.at(s - r + 0.1, z0 + 3.4 * k + 1.0),
        ],
        face.tone((122, 146, 166)),
    )
    for t in np.linspace(s - r, s + r, 5)[1:-1]:
        h = math.sqrt(max(0.0, r * r - (t - s) ** 2))
        _rod(p, face, (t, z0), (t, spring + h - 0.05), 0.06, PRINT_IRON)
    z = z0 + 3.4 * k + 1.0
    while z < spring + r * 0.8:
        h = r if z <= spring else math.sqrt(max(0.0, r * r - (z - spring) ** 2))
        _rod(p, face, (s - h, z), (s + h, z), 0.05, PRINT_IRON)
        z += 0.9
    _pane(p, face, s - 0.17, s + 0.17, z1 - 0.1, z1 + 0.28, shade(PRINT_STONE, 1.05), 0.03)
    _ledge(p, face, s - r - 0.15, s + r + 0.15, z0, 0.16, 0.14, PRINT_STONE)


def _print_siding(p: Painter, f: Frame, u: float, v0: float, v1: float) -> None:
    """A railway siding running along v at `u` from `v0` to `v1`: sleepers on cinder ballast and
    two steel rails."""
    grounds.lay_ground(
        p,
        f,
        [(u - 1.6, v0), (u + 1.6, v0), (u + 1.6, v1), (u - 1.6, v1)],
        "cinders",
        fray=0.5,
        seed=31,
    )
    v = v0 + 0.3
    while v < v1 - 0.2:
        _rod3(p, f, (u - 1.25, v, 0.02), (u + 1.25, v, 0.02), 0.22, (86, 66, 50))
        v += 0.65
    for du in (-0.72, 0.72):
        _rod3(p, f, (u + du, v0, 0.08), (u + du, v1, 0.08), 0.1, (78, 76, 78))
        _rod3(p, f, (u + du, v0, 0.14), (u + du, v1, 0.14), 0.06, (186, 188, 194))


def _print_paper_wagon(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """An open railway wagon on the siding at `u`, its end at `v`, running back along v: red-oxide
    plank sides on a black underframe with buffers, four reels of newsprint lying across it."""
    body = (126, 64, 48)
    frame = (36, 34, 36)
    long = 5.6

    def at(a: float, s: float, h: float) -> Vec:
        return u + s, v + a, h

    for a in (1.3, long - 1.3):
        rim = [
            at(a + 0.45 * math.cos(t), -0.8, 0.45 + 0.45 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 13)[:-1]
        ]
        p.polygon([f.at(*q) for q in rim], (30, 30, 32))
    _block(p, f, at, (0.0, long), (-1.2, 1.2), (0.65, 0.95), frame, frame, 0.8)
    _block(p, f, at, (0.05, long - 0.05), (-1.2, -1.1), (0.95, 2.0), body, body, 0.8)
    for a in np.linspace(0.8, long - 0.8, 4):
        _print_reel(p, f, (u, v + a, 1.45), "u", 0.5, 1.9)
    _block(p, f, at, (0.0, 0.12), (-1.2, 1.2), (0.95, 2.0), body, shade(body, 1.1), 0.8)
    _block(p, f, at, (0.05, long - 0.05), (1.1, 1.2), (0.95, 2.0), body, shade(body, 1.1), 0.8)
    for a in np.linspace(0.6, long - 0.6, 5):
        _rod3(p, f, at(a, 1.21, 0.95), at(a, 1.21, 2.0), 0.07, frame)
    _rod3(p, f, at(0.0, 1.21, 1.47), at(long, 1.21, 1.47), 0.04, shade(body, 0.8))
    for s in (-0.75, 0.75):
        _rod3(p, f, at(0.0, s, 0.82), at(-0.45, s, 0.82), 0.1, frame)
        x, y = f.at(*at(-0.48, s, 0.82))
        q = 0.16 * M
        p.ellipse(x - q, y - q, x + q, y + q, (60, 58, 60))
    for a in (1.3, long - 1.3):
        rim = [
            at(a + 0.45 * math.cos(t), 0.85, 0.45 + 0.45 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 13)[:-1]
        ]
        p.polygon([f.at(*q) for q in rim], (44, 42, 44))
        hub = [
            at(a + 0.15 * math.cos(t), 0.88, 0.45 + 0.15 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 9)[:-1]
        ]
        p.polygon([f.at(*q) for q in hub], (90, 88, 90))


def _print_gantry_leg(p: Painter, f: Frame, u: float, v: tuple[float, float], high: float) -> None:
    """One end of a travelling gantry crane at `u`: two iron legs on a rail bogie from `v[0]` to
    `v[1]`, braced across, up to the girders `high` up."""
    v0, v1 = v
    iron = (54, 58, 64)
    _block(
        p,
        f,
        _straight(u, 0.0),
        (-0.35, 0.35),
        (-v1 - 0.4, -v0 + 0.4),
        (0.0, 0.5),
        iron,
        shade(iron, 1.2),
        0.8,
    )
    for vv in (v0, v1):
        _rod3(p, f, (u, vv, 0.5), (u, vv, high), 0.3, iron)
        _rod3(p, f, (u + 0.12, vv, 0.5), (u + 0.12, vv, high), 0.06, shade(iron, 1.5))
    z = 0.8
    n = 0
    while z < high - 0.6:
        a, b = (v0, v1) if n % 2 else (v1, v0)
        _rod3(p, f, (u, a, z), (u, b, z + 1.2), 0.08, iron)
        z, n = z + 1.2, n + 1
    _rod3(p, f, (u, v0, high - 0.3), (u, v1, high - 0.3), 0.18, iron)


def _print_gantry_top(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], high: float, hook: Vec
) -> None:
    """The girders of a travelling gantry crane from `u[0]` to `u[1]` over its two legs, a trolley
    on them with its winding drum and the chain down to `hook`."""
    u0, u1 = u
    v0, v1 = v
    iron = (54, 58, 64)
    for vv in (v1, v0):
        _block(
            p,
            f,
            _straight(0.0, vv),
            (u0 - 0.3, u1 + 0.3),
            (-0.18, 0.18),
            (high, high + 0.7),
            iron,
            shade(iron, 1.2),
            0.8,
        )
        c = u0
        while c < u1:
            _rod3(
                p,
                f,
                (c, vv - 0.19, high + 0.05),
                (c + 0.5, vv - 0.19, high + 0.65),
                0.05,
                shade(iron, 1.5),
            )
            c += 0.5
    hu, hv, hz = hook
    _block(
        p,
        f,
        _straight(hu, 0.0),
        (-0.7, 0.7),
        (-v1 - 0.1, -v0 + 0.1),
        (high + 0.7, high + 1.5),
        (176, 52, 40),
        (196, 70, 54),
        0.75,
    )
    for dv in (-0.12, 0.12):
        _rod3(p, f, (hu + dv, hv, high + 0.7), (hu + dv, hv, hz + 0.5), 0.05, PRINT_IRON)
    _rod3(p, f, (hu - 0.4, hv, hz + 0.5), (hu + 0.4, hv, hz + 0.5), 0.14, PRINT_IRON)


# The small printing works ---------------------------------------------------------------------

PRINT_SMALL_OFFICE: Block = (0.0, 12.0, 0.0, 9.0)
PRINT_SMALL_FLOORS = (0.5, 3.9, 7.0, 10.0)
PRINT_SMALL_CORNICE = 13.2
PRINT_SMALL_PARAPET = 14.0
PRINT_SMALL_HALL: Block = (0.0, 21.0, 9.0, 19.0)
PRINT_SMALL_HALL_EAVES = 6.4
PRINT_SMALL_TEETH = 3
PRINT_SMALL_RISE = 1.9


def _print_office(
    p: Painter,
    f: Frame,
    block: Block,
    floors: tuple[float, ...],
    cornice: float,
    parapet: float,
    bays: list[float],
    side_bays: list[float],
    rng: random.Random,
    side_door: float | None = None,
    clock: float = 0.85,
    window: float = 1.0,
    stacks: tuple[tuple[float, float], ...] = (),
    clock_floor: int = 0,
) -> tuple[Face, Face, Roof]:
    """The tall stucco office on the street: a slate roof hipped behind a parapet, a rusticated
    ground floor with a door under a lit fanlight in its middle bay between tall office windows,
    storeys of tall sash windows over it, the first under cornices, a clock in a stucco frame over
    the door, quoins, the paper's name in tiny gilt letters on a black frieze under a moulded
    cornice, and stacks for the editors' fires. Returns its walls and its roof."""
    u0, u1, v0, v1 = block
    long, deep = u1 - u0, v1 - v0
    gutter = [f.at(u, v, cornice) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    p.polygon(gutter, shade(PRINT_SLATE, 0.5))
    roof = _print_hip_roof(p, f, block, cornice, 2.6, rng)
    for su, sv in stacks:
        _stack(
            p,
            f,
            roof,
            (su, su + 0.65, sv, sv + 1.1),
            cornice + 2.9,
            shade(PRINT_STUCCO, 0.96),
            pots=2,
            courses=False,
        )
    lit, side = _hall(p, f, block, 0, parapet, PRINT_STUCCO)
    middle = long / 2
    upper = floors[1:]
    for face, length, spots in ((lit, long, bays), (side, deep, side_bays)):
        _pane(p, face, 0, length, 0, floors[0], PRINT_PLINTH)
        _ledge(p, face, 0, length, floors[0], 0.08, 0.1, shade(PRINT_PLINTH, 1.15))
        _print_rustication(p, face, 0, length, floors[0], floors[1] - 0.1, PRINT_STUCCO)
        _ledge(p, face, 0, length, floors[1], 0.14, 0.2, PRINT_DRESSING)
        for z in floors[2:]:
            _ledge(p, face, 0, length, z, 0.1, 0.14, PRINT_DRESSING)
        _print_quoins(p, face, length, floors[1], cornice - 0.95, PRINT_DRESSING)
        for n, s in enumerate(spots):
            for k, z in enumerate(upper):
                top = (upper[k + 1] if k + 1 < len(upper) else cornice - 0.95) - 0.55
                if face.lit and abs(s - middle) < 0.5 and k == clock_floor:
                    _print_door_clock(p, face, s, (z + top) / 2 + 0.3, clock)
                    continue
                lamp = (n * 5 + k * 3 + (0 if face.lit else 2)) % 7 == 1
                head = "cornice" if k == 0 else ""
                glass = PRINT_GLOW if lamp else PRINT_GLASS
                _print_sash(p, face, s, z + 0.6, top, window, head, glass)
            if face.lit and abs(s - middle) < 0.5:
                continue
            if not face.lit and side_door is not None and abs(s - side_door) < 0.5:
                _print_side_door(p, f, face, s)
                continue
            _casement(
                p,
                face,
                s,
                floors[0] + 0.5,
                floors[1] - 0.75,
                1.4,
                PRINT_STUCCO,
                PRINT_PAPER,
                glass=PRINT_GLASS,
                bars="transom",
                sill=PRINT_DRESSING,
                surround=PRINT_DRESSING,
            )
            _ledge(p, face, s - 0.95, s + 0.95, floors[1] - 0.25, 0.18, 0.14, PRINT_DRESSING)
        _print_cornice(p, f, face, 0, length, cornice)
        _ledge(p, face, -0.05, length + 0.05, parapet, 0.12, 0.16, PRINT_DRESSING)
    _print_title(
        p,
        lit,
        middle - min(1.9, long * 0.2),
        middle + min(1.9, long * 0.2),
        cornice - 0.93,
        cornice - 0.62,
        rng,
    )
    _print_front_door(p, f, lit, middle, rng)
    return lit, side, roof


def _print_title(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, rng: random.Random
) -> None:
    """The newspaper's name in tiny gilt letters on a black band."""
    _pane(p, face, s0, s1, z0, z1, PRINT_INK, 0.03)
    s = s0 + 0.2
    while s < s1 - 0.25:
        wide = rng.uniform(0.07, 0.13)
        _pane(p, face, s, s + wide, z0 + 0.07, z1 - 0.07, PRINT_GILT, 0.04)
        s += wide + (0.2 if rng.random() < 0.16 else 0.05)


def _print_side_door(p: Painter, f: Frame, face: Face, s: float) -> None:
    """A plain door from the office out to the yard, black under a transom light and a stucco
    hood, a stone step before it."""
    _pane(p, face, s - 0.65, s + 0.65, 0.3, 3.05, PRINT_DRESSING, 0.03)
    _pane(p, face, s - 0.5, s + 0.5, 0.3, 2.9, (40, 36, 36), 0.04)
    _pane(p, face, s - 0.42, s + 0.42, 2.45, 2.82, PRINT_GLASS, 0.05)
    _pane(p, face, s - 0.42, s + 0.42, 0.3, 2.35, PRINT_INK, 0.05)
    _pane(p, face, s - 0.32, s + 0.32, 1.45, 2.2, PRINT_INK, 0.06, 1.6)
    _pane(p, face, s - 0.32, s + 0.32, 0.45, 1.3, PRINT_INK, 0.06, 1.6)
    _ledge(p, face, s - 0.8, s + 0.8, 3.25, 0.22, 0.14, PRINT_DRESSING)
    _hall(p, f, face.jut(s - 0.7, s + 0.7, 0.55), 0, 0.3, PRINT_STONE, shade(PRINT_STONE, 1.06))


def _print_front_door(p: Painter, f: Frame, face: Face, s: float, rng: random.Random) -> None:
    """The office's front door: black double doors with a gilt knob in a stucco doorcase under a
    lit fanlight, a hood on consoles over it and stone steps before it."""
    wide, tall = 1.5, 2.6
    a0, a1 = s - wide / 2, s + wide / 2
    _pane(p, face, a0 - 0.25, a1 + 0.25, 0.3, tall + 0.95, PRINT_DRESSING, 0.04)
    _pane(p, face, a0, a1, 0.3, tall + 0.7, (40, 36, 36), 0.05)
    _pane(p, face, a0 + 0.08, a1 - 0.08, tall + 0.1, tall + 0.62, PRINT_GLOW, 0.06)
    for k in range(1, 4):
        c = a0 + wide * k / 4
        _rod(p, face, (c, tall + 0.1), (c, tall + 0.62), 0.03, PRINT_INK, 0.07)
    _rod(p, face, (a0, tall + 0.06), (a1, tall + 0.06), 0.08, PRINT_DRESSING, 0.07)
    for a, b in ((a0 + 0.08, s - 0.03), (s + 0.03, a1 - 0.08)):
        _pane(p, face, a, b, 0.3, tall, PRINT_INK, 0.06)
        _pane(p, face, a + 0.1, b - 0.1, 0.5, 1.4, PRINT_INK, 0.07, 1.6)
        _pane(p, face, a + 0.1, b - 0.1, 1.6, tall - 0.2, PRINT_INK, 0.07, 1.6)
    x, y = face.at(s + 0.15, 1.45, 0.08)
    q = 0.05 * M
    p.blob(x - q, y - q, x + q, y + q, PRINT_GILT)
    _ledge(p, face, a0 - 0.45, a1 + 0.45, tall + 1.25, 0.35, 0.2, PRINT_DRESSING)
    _shadow(p, face, a0 - 0.25, a1 + 0.25, tall + 0.7, tall + 1.05, 0.2)
    for c in (a0 - 0.4, a1 + 0.2):
        _pane(p, face, c, c + 0.2, tall + 0.35, tall + 1.05, PRINT_DRESSING, 0.1, 1.05)
    for k, (rise, out) in enumerate(((0.3, 0.45), (0.15, 0.9))):
        _hall(
            p,
            f,
            face.jut(a0 - 0.4 - 0.2 * k, a1 + 0.4 + 0.2 * k, out),
            0,
            rise,
            PRINT_STONE,
            shade(PRINT_STONE, 1.06),
        )


def _print_door_clock(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """The office clock over the front door: a white dial in a gilt rim set in a stucco frame with
    a little cornice over it and a scrolled console under it."""
    w = r + 0.42
    _pane(p, face, s - w, s + w, z - r - 0.4, z + r + 0.35, PRINT_DRESSING, 0.06)
    _pane(p, face, s - w + 0.12, s + w - 0.12, z - r - 0.28, z + r + 0.23, PRINT_STUCCO, 0.07, 0.92)
    _ledge(p, face, s - w - 0.15, s + w + 0.15, z + r + 0.6, 0.26, 0.24, PRINT_DRESSING)
    _pane(p, face, s - 0.25, s + 0.25, z - r - 0.85, z - r - 0.4, PRINT_DRESSING, 0.1, 0.96)
    _shadow(p, face, s - w, s + w, z + r + 0.1, z + r + 0.36, 0.18)
    _print_clock(p, face, s, z, r, 0.1)


def _print_small_ground(p: Painter, f: Frame) -> None:
    """The flagged pavement before the office, the setts of the yard between it and the press
    hall's end, and trodden earth by the paper store's door where the reels stand."""
    grounds.lay_ground(
        p,
        f,
        [(-0.6, -2.6), (12.4, -2.6), (12.4, 0.2), (-0.6, 0.2)],
        "flagstones",
        kerb=True,
        seed=3,
    )
    grounds.lay_ground(
        p,
        f,
        [(12.2, -2.4), (19.5, -3.2), (21.8, 0.0), (22.0, 9.2), (12.2, 9.2)],
        "setts",
        fray=0.7,
        seed=4,
    )
    grounds.lay_ground(
        p, f, [(21.2, 8.6), (24.6, 9.2), (25.0, 15.0), (21.2, 16.0)], "earth", fray=0.9, seed=5
    )


def _print_inside_bundles(p: Painter, face: Face, s0: float, s1: float, layers: int) -> None:
    """Bundles of newspapers stacked in the gloom behind a doorway, seen as their white ends."""
    z = 0.0
    for n in range(layers):
        s = s0 + (0.15 if n % 2 else 0.0)
        while s + 0.4 <= s1 - (0.3 * n):
            _pane(p, face, s, s + 0.4, z, z + 0.24, shade(PRINT_PAPER, 0.86 - 0.04 * (n % 2)), -0.2)
            _rod(p, face, (s + 0.2, z), (s + 0.2, z + 0.24), 0.03, PRINT_TWINE, -0.19)
            s += 0.44
        z += 0.26


def _print_inside_reels(p: Painter, face: Face, s: float) -> None:
    """Reels of newsprint standing on end in the paper store behind a doorway."""
    for ds, h in ((-0.55, 1.0), (0.55, 1.0), (0.0, 1.0)):
        a0, a1 = s + ds - 0.45, s + ds + 0.45
        z0 = 0.0 if ds else 1.04
        _pane(p, face, a0, a1, z0, z0 + h, (214, 208, 190), -0.3)
        _pane(p, face, a0, a0 + 0.2, z0, z0 + h, (236, 232, 218), -0.3)
        _rod(p, face, (a0, z0 + h), (a1, z0 + h), 0.06, (240, 236, 224), -0.3)


def _print_small_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The press hall behind the office: red brick under a north-light roof of three glazed
    ridges, the iron flue of its boiler standing behind it, tall windows on the yard showing the
    presses running, the dispatch door open with bundles stacked inside it, and in its end wall
    the paper store's door with reels in the gloom."""
    _, u1, _, v1 = PRINT_SMALL_HALL
    eaves = PRINT_SMALL_HALL_EAVES
    teeth, rise = PRINT_SMALL_TEETH, PRINT_SMALL_RISE
    _print_flue(p, f, u1 - 1.4, v1 + 0.9, 0.0, 13.6)
    lit, side = _print_hall_walls(p, f, PRINT_SMALL_HALL, eaves, rng, shown=11.5)
    _print_press_bay(p, lit, 13.9, 1.2, 5.6, 2.0, 0.62, 0.2)
    _print_press_bay(p, lit, 19.6, 1.2, 5.6, 2.0, 0.62, -0.3)
    _print_open_door(p, lit, 16.7, 2.3, 3.8, lambda: _print_inside_bundles(p, lit, 15.6, 17.8, 4))
    _print_open_door(p, side, 3.2, 2.5, 3.9, lambda: _print_inside_reels(p, side, 3.2))
    for s in (6.6, 9.4):
        _print_arched_window(p, side, s, 1.3, 5.2, 1.3, 0.35)
    _print_sawtooth_roof(p, f, PRINT_SMALL_HALL, eaves, teeth, rise)
    _print_sawtooth_end(p, f, PRINT_SMALL_HALL, eaves, teeth, rise)


def printing_works() -> Sprite:
    """A town printer's: a tall cream office of four storeys on the street, rows of tall sash
    windows over a rusticated ground floor, a clock over its door, the paper's name in gilt on
    its frieze and a lettered board on an iron frame on its roof; behind it a red-brick press
    hall under a north-light roof of glazed ridges, its tall windows showing the presses running
    and its boiler flue smoking; reels of paper standing in the yard by the paper store's door,
    and at the dispatch door bundles of newspapers stacked and heaped on a waiting cart while a
    newsboy runs off with his satchel."""
    rng = random.Random(1855)
    p, f = _print_canvas((-3.0, 27.0), (-4.0, 21.0), 19.0, (12.0, 8.0))
    _print_small_ground(p, f)
    _print_small_hall(p, f, rng)
    for c in ((22.4, 13.6), (23.5, 14.1), (22.6, 14.7)):
        _print_reel(p, f, (c[0], c[1], 0.5), "z", 0.48, 1.0)
    _print_reel(p, f, (22.9, 13.9, 1.5), "z", 0.48, 1.0)
    _print_person(p, f, 22.3, 11.6, (88, 76, 64), hat=(60, 54, 48))
    _print_reel(p, f, (22.9, 9.8, 0.48), "u")
    _print_bundles(
        p,
        f,
        14.6,
        8.5,
        0.0,
        ["####/####/####", "####/####/####", "####/####/.###", ".###/.##./..#."],
        rng,
    )
    _print_bundles(
        p, f, 19.2, 8.3, 0.0, ["###/###", "###/###", "##./###", ".#./##."], rng, turned=True
    )
    _print_person(p, f, 19.8, 6.2, (70, 70, 84), load="bundle")
    _, _, roof = _print_office(
        p,
        f,
        PRINT_SMALL_OFFICE,
        PRINT_SMALL_FLOORS,
        PRINT_SMALL_CORNICE,
        PRINT_SMALL_PARAPET,
        [1.4, 3.7, 6.0, 8.3, 10.6],
        [1.8, 4.5, 7.2],
        rng,
        side_door=7.2,
        clock=0.8,
        window=0.95,
        stacks=((11.0, 3.6),),
    )
    _print_sky_sign(p, f, (2.6, 9.4), 4.6, lambda c: roof.height(c, 4.6), (17.0, 18.3), rng)
    _print_cart(p, f, 13.8, 5.2, "-v", rng)
    _print_lamp(p, f, 11.8, -1.8)
    _print_bundles(p, f, 12.6, -2.0, 0.0, ["##", "#."], rng, turned=True)
    _print_person(p, f, 13.6, -2.9, (96, 84, 70), hat=(80, 70, 58), tall=1.4, load="paper")
    _print_person(p, f, 3.2, -1.4, (60, 58, 70), legs=(70, 64, 60))
    return p.sprite()


# The big printing works ------------------------------------------------------------------------

PRINT_BIG_OFFICE: Block = (0.0, 15.0, 0.0, 10.0)
PRINT_BIG_FLOORS = (0.5, 4.2, 7.5, 10.6, 13.6)
PRINT_BIG_CORNICE = 17.0
PRINT_BIG_PARAPET = 17.8
PRINT_BIG_HALL: Block = (0.0, 34.0, 10.0, 22.0)
PRINT_BIG_HALL_EAVES = 8.4
PRINT_BIG_TEETH = 4
PRINT_BIG_RISE = 1.9
PRINT_BIG_STORE: Block = (34.0, 42.0, 10.0, 20.0)
PRINT_BIG_STORE_EAVES = 11.2
PRINT_BIG_STORE_RISE = 3.0
PRINT_BIG_DOCK = (16.5, 32.5, 7.6)


def _print_gable_roof_v(
    p: Painter,
    f: Frame,
    block: Block,
    eaves: float,
    rise: float,
    part: str,
    rng: random.Random,
    colour: RGB = PRINT_SLATE,
    eave: float = 0.3,
    verge: float = 0.15,
) -> Slope:
    """The slate roof of a block whose ridge runs back along v: its hidden slope or the slope
    turned to the viewer."""
    u0, u1, v0, v1 = block
    half = (u1 - u0) / 2
    k = rise / half
    ze = eaves - eave * k
    long = v1 - v0 + 2 * verge
    top = ((0.0, half + eave), (long, half + eave))
    if part == "back":
        back = Slope((u0 - eave, v1 + verge, ze), (0, -1), (1, 0), k, long, top)
        _roof_plane(p, f, back, shade(colour, 0.62), "slate", rng)
        return back
    front = Slope((u1 + eave, v0 - verge, ze), (0, 1), (-1, 0), k, long, top)
    _roof_plane(p, f, front, shade(colour, 0.86), "slate", rng)
    _caps(p, f, front, shade(colour, 0.86))
    return front


def _print_porch(
    p: Painter, f: Frame, face: Face, s: float, wide: float, out: float, high: float
) -> None:
    """A porch of two stucco columns before the office door carrying an entablature and a
    balustraded balcony, the gilt lamp of the night editor hung under it."""
    s0, s1 = s - wide / 2, s + wide / 2
    for c in (s0, s1):
        u, v = face.ground(c, out - 0.35)
        _cylinder(p, f, (u, v, 0.35), (u, v, high), 0.24, PRINT_DRESSING, steps=12, gloss=0.12)
        _block(
            p,
            f,
            _straight(u, v),
            (-0.32, 0.32),
            (-0.32, 0.32),
            (0.0, 0.35),
            PRINT_STONE,
            shade(PRINT_STONE, 1.06),
            0.8,
        )
        _block(
            p,
            f,
            _straight(u, v),
            (-0.3, 0.3),
            (-0.3, 0.3),
            (high, high + 0.18),
            PRINT_DRESSING,
            PRINT_DRESSING,
            0.85,
        )
    ground = face.jut(s0 - 0.45, s1 + 0.45, out + 0.1)
    front, end = _hall(
        p, f, ground, high + 0.18, high + 0.75, PRINT_DRESSING, shade(PRINT_DRESSING, 0.9)
    )
    for wall, long in ((front, ground[1] - ground[0]), (end, ground[3] - ground[2])):
        _pane(p, wall, 0, long, high + 0.18, high + 0.32, PRINT_DRESSING, 0.02, 0.86)
        _ledge(p, wall, -0.05, long + 0.05, high + 0.82, 0.1, 0.1, PRINT_DRESSING)
    _print_balustrade(p, front, 0.0, ground[1] - ground[0], high + 0.82, high + 1.6, PRINT_DRESSING)
    _print_balustrade(p, end, 0.0, ground[3] - ground[2], high + 0.82, high + 1.6, PRINT_DRESSING)
    x, y = face.at(s, high - 0.25, out * 0.6)
    q = 0.18 * M
    p.polygon(
        [(x - q, y), (x + q, y), (x + q * 0.7, y + 2.4 * q), (x - q * 0.7, y + 2.4 * q)],
        (250, 222, 150),
    )
    _bar(p, (x, y - q), (x, y), 0.04 * M, PRINT_IRON)


def _print_store(p: Painter, f: Frame, rng: random.Random) -> None:
    """The paper warehouse: three storeys of red brick under a slate roof running back, its gable
    to the street with a taking-in door on every floor under a timber cathead whose chain lifts a
    reel of paper, small segmental windows either side."""
    u0, u1, v0, v1 = PRINT_BIG_STORE
    eaves, rise = PRINT_BIG_STORE_EAVES, PRINT_BIG_STORE_RISE
    wide, deep = u1 - u0, v1 - v0
    _print_gable_roof_v(p, f, PRINT_BIG_STORE, eaves, rise, "back", rng)
    lit, side = _hall(p, f, PRINT_BIG_STORE, 0, eaves, PRINT_BRICK)
    for face, length in ((lit, wide), (side, deep)):
        _brickwork(p, Wall(face, length, eaves), 0.7, eaves, PRINT_BRICK, rng)
        _pane(p, face, 0, length, 0, 0.7, PRINT_PLINTH)
        _ledge(p, face, 0, length, 0.7, 0.1, 0.12, shade(PRINT_PLINTH, 1.12))
        for z in (3.9, 7.5):
            _ledge(p, face, 0, length, z, 0.1, 0.16, PRINT_STONE)
    ridge = eaves + rise
    p.polygon(
        [lit.at(0, eaves), lit.at(wide, eaves), lit.at(wide / 2, ridge + 0.3)],
        lit.tone(PRINT_BRICK),
    )
    _brickwork(p, Wall(lit, wide, eaves, ridge + 0.3), eaves, ridge + 0.3, PRINT_BRICK, rng)
    for z0 in (1.0, 4.6, 8.2):
        for s in (1.6, wide - 1.6):
            _print_segment_window(p, lit, s, z0 + 0.3, z0 + 2.2, 1.1)
    for s in (2.0, 5.0, 8.0):
        for z0 in (1.0, 4.6, 8.2):
            _print_segment_window(p, side, s, z0 + 0.3, z0 + 2.2, 1.1)
    mid = wide / 2
    for k, z0 in enumerate((0.0, 3.9, 7.5, eaves)):
        top = z0 + (3.0 if k < 3 else 2.2)
        _pane(p, lit, mid - 1.0, mid + 1.0, z0 + (0.4 if k else 0), top, PRINT_STONE, 0.02)
        _pane(
            p, lit, mid - 0.85, mid + 0.85, z0 + (0.4 if k else 0), top - 0.12, (34, 28, 28), 0.03
        )
        if k:
            _pane(p, lit, mid - 0.85, mid - 0.3, z0 + 0.4, top - 0.15, (46, 76, 60), 0.05, 0.9)
            _rod(p, lit, (mid - 1.0, z0 + 1.2), (mid + 1.0, z0 + 1.2), 0.08, PRINT_IRON, 0.06)
    _print_inside_reels(p, lit, mid)
    _print_gable_roof_v(p, f, PRINT_BIG_STORE, eaves, rise, "front", rng)
    for a, b in (
        (lit.at(-0.25, eaves - 0.05), lit.at(mid, ridge + 0.45)),
        (lit.at(mid, ridge + 0.45), lit.at(wide + 0.25, eaves - 0.05)),
    ):
        _bar(p, a, b, 0.34 * M, lit.tone(PRINT_STONE, 0.95))
    _block(
        p,
        f,
        _straight(u0 + mid, v0),
        (-0.18, 0.18),
        (0.0, 1.7),
        (ridge - 1.25, ridge - 0.85),
        (120, 92, 64),
        (146, 112, 78),
        0.7,
    )
    _block(
        p,
        f,
        _straight(u0 + mid, v0),
        (-0.22, 0.22),
        (0.0, 0.5),
        (ridge - 2.5, ridge - 1.25),
        (120, 92, 64),
        (146, 112, 78),
        0.7,
    )
    hook = (u0 + mid, v0 - 1.55, ridge - 1.25)
    reel_at = (u0 + mid, v0 - 1.55, 5.4)
    _rod3(p, f, hook, (reel_at[0], reel_at[1], reel_at[2] + 0.75), 0.05, PRINT_IRON)
    _rod3(
        p,
        f,
        (reel_at[0] - 0.4, reel_at[1], reel_at[2] + 0.45),
        (reel_at[0], reel_at[1], reel_at[2] + 0.75),
        0.04,
        PRINT_IRON,
    )
    _rod3(
        p,
        f,
        (reel_at[0] + 0.4, reel_at[1], reel_at[2] + 0.45),
        (reel_at[0], reel_at[1], reel_at[2] + 0.75),
        0.04,
        PRINT_IRON,
    )
    _print_reel(p, f, reel_at, "u", 0.46, 0.9)
    x, y = f.at(*hook)
    q = 0.16 * M
    p.ellipse(x - q, y - q, x + q, y + q, PRINT_IRON)


def _print_segment_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float
) -> None:
    """A small window under a segmental arch of brick, iron-framed in small panes."""
    r = wide / 2
    spring = z1 - 0.25
    _flat_on(
        p, face, _arched(s - r - 0.14, s + r + 0.14, spring, spring, 0.42), shade(PRINT_BRICK, 1.12)
    )
    _flat_on(p, face, _arched(s - r, s + r, z0, spring, 0.25), shade(PRINT_BRICK, 0.4))
    _flat_on(p, face, _arched(s - r + 0.08, s + r - 0.08, z0 + 0.06, spring, 0.2), PRINT_GLASS)
    _rod(p, face, (s, z0 + 0.06), (s, spring + 0.2), 0.05, PRINT_IRON)
    _rod(
        p,
        face,
        (s - r + 0.08, (z0 + spring) / 2),
        (s + r - 0.08, (z0 + spring) / 2),
        0.05,
        PRINT_IRON,
    )
    _ledge(p, face, s - r - 0.1, s + r + 0.1, z0, 0.12, 0.1, PRINT_STONE)


def _print_dock(p: Painter, f: Frame, rng: random.Random) -> None:
    """The dispatch dock along the press hall: a brick platform waist high with bundles of
    newspapers stacked along it ready for the vans, under a glazed canopy on cast-iron columns
    with a fretted valance."""
    u0, u1, v_front = PRINT_BIG_DOCK
    v_wall = PRINT_BIG_HALL[2]
    high = 1.1
    _block(
        p,
        f,
        lambda a, b, h: (a, v_wall - b, h),
        (u0, u1),
        (0.0, v_wall - v_front),
        (0.0, high),
        PRINT_BRICK,
        (176, 168, 152),
        0.7,
    )
    _rod3(p, f, (u0, v_front, high), (u1, v_front, high), 0.12, PRINT_STONE)
    for bu, rows in ((17.4, 3), (20.2, 3), (23.6, 2), (27.4, 3), (30.2, 2)):
        layers = ["####/####/####", "####/####/####", "####/####/.###", ".##./###./.#.."][
            : rows + 1
        ]
        _print_bundles(p, f, bu, v_wall - 0.4, high, layers, rng)
    _print_person(p, f, 25.6, v_front + 0.9, (70, 70, 84), z=high, load="bundle")
    _print_person(p, f, 22.4, v_front + 1.4, (230, 226, 214), z=high, hat=None)
    columns = np.linspace(u0 + 0.6, u1 - 0.6, 5)
    top = 4.6
    reach = v_wall - v_front + 0.4
    for c in columns:
        _rod3(p, f, (c, v_front + 0.3, high), (c, v_front + 0.3, top - 0.2), 0.16, PRINT_IRON)
        _rod3(p, f, (c, v_front + 0.3, top - 0.9), (c, v_wall, top + 0.4), 0.08, PRINT_IRON)
    glass = [
        (u0 - 0.3, v_wall, top + 0.7),
        (u1 + 0.3, v_wall, top + 0.7),
        (u1 + 0.3, v_wall - reach, top),
        (u0 - 0.3, v_wall - reach, top),
    ]
    p.polygon([f.at(*q) for q in glass], (150, 172, 186))
    for c in np.linspace(u0 - 0.3, u1 + 0.3, 17):
        _rod3(p, f, (c, v_wall, top + 0.7), (c, v_wall - reach, top), 0.06, PRINT_IRON)
    valance = [
        (u0 - 0.3, v_wall - reach, top),
        (u1 + 0.3, v_wall - reach, top),
        (u1 + 0.3, v_wall - reach, top - 0.4),
        (u0 - 0.3, v_wall - reach, top - 0.4),
    ]
    p.polygon([f.at(*q) for q in valance], (46, 76, 60))
    for c in np.arange(u0 - 0.3, u1 + 0.3, 0.3):
        p.polygon(
            [
                f.at(c, v_wall - reach, top - 0.4),
                f.at(c + 0.3, v_wall - reach, top - 0.4),
                f.at(c + 0.15, v_wall - reach, top - 0.58),
            ],
            (46, 76, 60),
        )
    end = Face(f, u1 + 0.3, v_wall - reach, False)
    p.polygon(
        [end.at(0, top), end.at(reach, top + 0.7), end.at(reach, top + 0.3), end.at(0, top - 0.4)],
        shade((46, 76, 60), SHADED),
    )


def _print_van(
    p: Painter, f: Frame, u: float, v: float, way: str, rng: random.Random, coat: RGB, mane: RGB
) -> None:
    """A newspaper van at (u, v) facing `way` with a horse in its shafts: a closed body of black
    lined in gilt on red wheels, its rear doors open to show the bundles inside, more bundles
    roped on its roof rail and its driver up on the box."""
    at = _print_heading(u, v, way)
    body = (36, 36, 42)
    for a, r in ((0.6, 0.55), (2.7, 0.45)):
        _lux_wheel(p, f, at, a, -0.78, r, PRINT_WHEEL)
    _block(p, f, at, (0.0, 3.3), (-0.82, 0.82), (0.95, 2.75), body, shade(body, 1.5), 0.75)
    side = [at(0.15, 0.82, 1.1), at(3.15, 0.82, 1.1), at(3.15, 0.82, 2.6), at(0.15, 0.82, 2.6)]
    p.polygon([f.at(*q) for q in side], shade(body, 1.18))
    for a0, a1 in ((0.25, 1.55), (1.75, 3.05)):
        for h0, h1 in ((1.2, 1.75), (1.9, 2.5)):
            panel = [at(a0, 0.83, h0), at(a1, 0.83, h0), at(a1, 0.83, h1), at(a0, 0.83, h1)]
            p.polygon([f.at(*q) for q in panel], shade(body, 1.0), shade(PRINT_GILT, 0.8))
    _rod3(p, f, at(0.0, 0.83, 2.72), at(3.3, 0.83, 2.72), 0.06, PRINT_GILT)
    _rod3(p, f, at(0.0, 0.83, 0.98), at(3.3, 0.83, 0.98), 0.06, PRINT_GILT)
    for a in (0.1, 1.1, 2.2, 3.2):
        _rod3(p, f, at(a, -0.8, 2.75), at(a, -0.8, 3.05), 0.05, PRINT_IRON)
    if way == "u":
        _print_bundles(p, f, u + 0.3, v + 0.55, 2.75, ["####/###.", ".##./.##."], rng)
    else:
        _print_bundles(p, f, u - 0.55, v - 0.3, 2.75, ["####/###.", ".##./.##."], rng, turned=True)
    for a in (0.1, 1.1, 2.2, 3.2):
        _rod3(p, f, at(a, 0.8, 2.75), at(a, 0.8, 3.05), 0.05, PRINT_IRON)
    _rod3(p, f, at(0.05, 0.8, 3.05), at(3.25, 0.8, 3.05), 0.05, PRINT_IRON)
    _block(p, f, at, (3.3, 3.9), (-0.7, 0.7), (1.9, 2.1), body, shade(body, 1.4), 0.75)
    _block(p, f, at, (3.6, 4.0), (-0.7, 0.7), (0.95, 1.1), body, shade(body, 1.4), 0.75)
    du, dv, _ = at(3.55, 0.0, 0.0)
    _print_person(p, f, du, dv, (60, 62, 58), z=1.55, legs=(36, 36, 40), tall=1.6)
    for side_s in (-0.42, 0.42):
        _rod3(p, f, at(3.8, side_s, 1.0), at(5.8, side_s * 0.9, 1.2), 0.07, (60, 48, 40))
    _lux_horse(p, f, _print_heading(*_print_ahead(u, v, way, 5.15), way), coat, mane)
    for a, r in ((0.6, 0.55), (2.7, 0.45)):
        _lux_wheel(p, f, at, a, 0.78, r, PRINT_WHEEL)


def _print_reel_dray(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A flat dray from the paper mill at (u, v) facing u, three reels of newsprint lying on it,
    a grey horse in its shafts."""
    at = _print_heading(u, v, "u")
    body = (112, 86, 60)
    for a, r in ((0.7, 0.55), (3.0, 0.48)):
        _lux_wheel(p, f, at, a, -0.8, r, (60, 52, 46))
    _block(p, f, at, (0.0, 3.8), (-0.8, 0.8), (0.9, 1.1), body, shade(body, 1.2), 0.7)
    for a in (0.7, 1.9, 3.1):
        _print_reel(p, f, (u + a, v, 1.58), "v", 0.47, 1.0)
    for side in (-0.45, 0.45):
        _rod3(p, f, at(3.7, side, 0.95), at(5.9, side * 0.9, 1.2), 0.07, (70, 56, 44))
    _lux_horse(p, f, _print_heading(u + 5.25, v, "u"), (196, 190, 182), (120, 116, 110))
    for a, r in ((0.7, 0.55), (3.0, 0.48)):
        _lux_wheel(p, f, at, a, 0.8, r, (60, 52, 46))


def _print_gate_pier(p: Painter, f: Frame, u: float, v: float) -> None:
    """A stucco gate pier with a ball on its cap and a lamp."""
    _block(
        p,
        f,
        _straight(u, v),
        (-0.4, 0.4),
        (-0.4, 0.4),
        (0.0, 2.6),
        PRINT_STUCCO,
        PRINT_DRESSING,
        0.8,
    )
    _block(
        p,
        f,
        _straight(u, v),
        (-0.5, 0.5),
        (-0.5, 0.5),
        (2.6, 2.8),
        PRINT_DRESSING,
        PRINT_DRESSING,
        0.85,
    )
    x, y = f.at(u, v, 3.2)
    q = 0.34 * M
    p.ellipse(x - q, y - q, x + q, y + q, PRINT_DRESSING)


def _print_big_ground(p: Painter, f: Frame) -> None:
    """Flags along the office front, setts over the dispatch yard where the vans stand and before
    the warehouse where the paper comes in."""
    grounds.lay_ground(
        p,
        f,
        [(-0.6, -3.0), (15.4, -3.0), (15.4, 0.2), (-0.6, 0.2)],
        "flagstones",
        kerb=True,
        seed=13,
    )
    grounds.lay_ground(
        p,
        f,
        [(15.2, -4.0), (34.5, -4.0), (43.5, 0.5), (43.5, 10.2), (15.2, 10.2)],
        "setts",
        fray=0.8,
        seed=14,
    )


def _print_big_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The long press hall: red brick under a north-light roof of four glazed ridges, the flue of
    its boiler standing behind it, tall arched windows glowing with gaslight along the dispatch
    yard and its dispatch door open on the bundles inside."""
    _, _, _, v1 = PRINT_BIG_HALL
    eaves = PRINT_BIG_HALL_EAVES
    _print_flue(p, f, 29.0, v1 + 1.0, 0.0, 17.6)
    lit, _ = _print_hall_walls(p, f, PRINT_BIG_HALL, eaves, rng, shown=14.0)
    for s in (16.2, 19.4, 22.2, 28.0, 31.2):
        _print_arched_window(p, lit, s, 2.6, 7.4, 1.8, 0.5)
    _print_open_door(p, lit, 25.1, 2.6, 4.6, lambda: _print_inside_bundles(p, lit, 23.9, 26.3, 5))
    _print_sawtooth_roof(p, f, PRINT_BIG_HALL, eaves, PRINT_BIG_TEETH, PRINT_BIG_RISE)
    _print_sawtooth_end(p, f, PRINT_BIG_HALL, eaves, PRINT_BIG_TEETH, PRINT_BIG_RISE)


def big_printing_works() -> Sprite:
    """A newspaper works: a five-storey cream office on the street with a columned porch under a
    balcony, a great clock over its door, the paper's name in gilt on its frieze and a long
    lettered board on an iron frame over its roof; behind it a long red-brick press hall under a
    north-light roof of four glazed ridges with its boiler's flue smoking; a three-storey paper
    warehouse at its end with a cathead hoisting a reel from a dray of the mill's paper; and a
    dispatch yard of setts where black newspaper vans stand loading at a platform stacked with
    bundles under a glazed canopy, newsboys running out of the gate."""
    rng = random.Random(1872)
    p, f = _print_canvas((-4.0, 46.0), (-5.0, 24.0), 24.0, (21.0, 9.0))
    _print_big_ground(p, f)
    _print_big_hall(p, f, rng)
    _print_store(p, f, rng)
    _, _, roof = _print_office(
        p,
        f,
        PRINT_BIG_OFFICE,
        PRINT_BIG_FLOORS,
        PRINT_BIG_CORNICE,
        PRINT_BIG_PARAPET,
        [1.5, 4.5, 7.5, 10.5, 13.5],
        [2.2, 5.0, 7.8],
        rng,
        side_door=7.8,
        clock=1.1,
        stacks=((14.0, 3.8), (0.4, 3.8)),
        clock_floor=1,
    )
    _print_sky_sign(p, f, (2.4, 12.6), 5.0, lambda c: roof.height(c, 5.0), (20.9, 22.6), rng)
    lit = Face(f, 0.0, 0.0, True)
    _print_porch(p, f, lit, 7.5, 2.8, 1.6, 3.9)
    _print_dock(p, f, rng)
    _print_reel_dray(p, f, 35.2, 5.4, rng)
    _print_person(p, f, 41.6, 7.4, (88, 76, 64), hat=(60, 54, 48))
    _print_van(p, f, 27.5, 7.3, "-v", rng, (128, 78, 48), (44, 34, 30))
    _print_van(p, f, 20.0, 7.3, "-v", rng, (52, 46, 44), (30, 28, 28))
    _print_person(p, f, 24.2, 2.0, (70, 70, 84), load="bundle")
    for u, v in ((16.2, -3.4), (23.4, -3.4)):
        _print_gate_pier(p, f, u, v)
    _print_lamp(p, f, 14.4, -2.2)
    _print_person(p, f, 18.4, -4.4, (96, 84, 70), hat=(80, 70, 58), tall=1.4, load="paper")
    _print_person(p, f, 20.0, -2.8, (84, 70, 60), hat=(70, 62, 52), tall=1.4, load="bag")
    _print_person(p, f, 4.0, -1.8, (60, 58, 70), legs=(70, 64, 60))
    _print_person(p, f, 10.4, -2.4, (120, 70, 74), legs=(90, 60, 64), hat=(100, 60, 64))
    return p.sprite()


# The mega printing works -----------------------------------------------------------------------

PRINT_PORTLAND: RGB = (230, 224, 206)
PRINT_GRANITE: RGB = (128, 126, 124)
PRINT_LEAD: RGB = (112, 120, 128)

PRINT_MEGA_CENTRE = (22.0, 22.0)
PRINT_MEGA_FRONT: Block = (3.5, 27.5, 3.0, 13.0)
PRINT_MEGA_FLOORS = (0.6, 5.4, 8.8, 12.0)
PRINT_MEGA_ENTABLATURE = 15.0
PRINT_MEGA_CORNICE = 19.0
PRINT_MEGA_BALUSTRADE = 20.1
PRINT_MEGA_TOWER: Block = (12.5, 18.5, 1.8, 7.8)
PRINT_MEGA_HALL: Block = (29.0, 42.0, 9.0, 39.0)
PRINT_MEGA_HALL_EAVES = 12.0
PRINT_MEGA_TEETH = 4
PRINT_MEGA_RISE = 2.0
PRINT_MEGA_BACK_HALL: Block = (4.0, 26.0, 15.0, 31.0)
PRINT_MEGA_WAREHOUSE: Block = (5.0, 25.0, 34.0, 43.0)
PRINT_MEGA_RAILS = 46.2
PRINT_MEGA_CRANE = (14.6, 18.4)
PRINT_MEGA_DISPATCH = (35.0, 38.6)


def _print_grand_storeys(
    p: Painter,
    f: Frame,
    face: Face,
    bays: list[float],
    s0: float,
    s1: float,
    rng: random.Random,
    pilasters: bool = True,
) -> None:
    """The storeys of the grand front along a wall from `s0` to `s1`, a bay over each of `bays`:
    a granite plinth, a rusticated ground floor of round-arched windows, three storeys of
    windows framed by giant pilasters, an entablature, an attic and the main cornice under a
    balustrade."""
    floors = PRINT_MEGA_FLOORS
    _pane(p, face, s0, s1, 0, floors[0], PRINT_GRANITE)
    _ledge(p, face, s0, s1, floors[0], 0.1, 0.12, shade(PRINT_GRANITE, 1.2))
    z = floors[0] + 0.55
    while z < floors[1] - 0.2:
        _rod(p, face, (s0, z), (s1, z), 0.07, shade(PRINT_PORTLAND, 0.74))
        z += 0.55
    _ledge(p, face, s0, s1, floors[1], 0.24, 0.32, PRINT_PORTLAND)
    for n, s in enumerate(bays):
        if not s0 < s < s1:
            continue
        r = 0.85
        _flat_on(
            p,
            face,
            _arched(s - r - 0.3, s + r + 0.3, 3.7, 3.7, r + 0.3),
            shade(PRINT_PORTLAND, 1.04),
        )
        _flat_on(p, face, _arched(s - r, s + r, 1.3, 3.7, r), shade(PRINT_PORTLAND, 0.45))
        _flat_on(
            p,
            face,
            _arched(s - r + 0.1, s + r - 0.1, 1.38, 3.7, r - 0.1),
            PRINT_GLOW if (n + (0 if face.lit else 2)) % 5 == 3 else PRINT_GLASS,
        )
        _rod(p, face, (s, 1.38), (s, 4.45), 0.06, PRINT_PAPER)
        _rod(p, face, (s - r + 0.1, 3.7), (s + r - 0.1, 3.7), 0.06, PRINT_PAPER)
        _pane(p, face, s - 0.2, s + 0.2, 4.4, 4.95, shade(PRINT_PORTLAND, 1.06), 0.04)
        _ledge(p, face, s - r - 0.2, s + r + 0.2, 1.3, 0.16, 0.14, PRINT_PORTLAND)
        lamp = (n * 3 + (0 if face.lit else 1)) % 5 == 2
        glass = PRINT_GLOW if lamp else PRINT_GLASS
        _print_sash(p, face, s, 6.1, 8.0, 1.2, "pediment", glass, PRINT_PORTLAND)
        _print_sash(p, face, s, 9.5, 11.3, 1.2, "cornice", PRINT_GLASS, PRINT_PORTLAND)
        _print_sash(
            p,
            face,
            s,
            12.6,
            14.2,
            1.2,
            "",
            PRINT_GLOW if (n + 1) % 4 == 0 else PRINT_GLASS,
            PRINT_PORTLAND,
        )
        _print_sash(p, face, s, 17.0, 18.1, 1.0, "", PRINT_GLASS, PRINT_PORTLAND)
        _ledge(p, face, s - 0.75, s + 0.75, 5.9, 0.12, 0.1, PRINT_PORTLAND)
    if pilasters:
        for b, c in pairwise([s0 + 0.01] + [x for x in bays if s0 < x < s1] + [s1 - 0.01]):
            g = (
                (b + c) / 2
                if b > s0 + 0.1 and c < s1 - 0.1
                else (s0 + 0.4 if b <= s0 + 0.1 else s1 - 0.4)
            )
            _pane(
                p,
                face,
                g - 0.36,
                g + 0.36,
                floors[1],
                PRINT_MEGA_ENTABLATURE,
                PRINT_PORTLAND,
                0.14,
                1.05,
            )
            edge = g + 0.36 if face.lit else g - 0.36
            p.polygon(
                [
                    face.at(edge, floors[1]),
                    face.at(edge, floors[1], 0.14),
                    face.at(edge, PRINT_MEGA_ENTABLATURE, 0.14),
                    face.at(edge, PRINT_MEGA_ENTABLATURE),
                ],
                shade(PRINT_PORTLAND, 0.72 if face.lit else 0.9),
            )
            _hall(
                p,
                f,
                face.jut(g - 0.5, g + 0.5, 0.3),
                PRINT_MEGA_ENTABLATURE - 0.55,
                PRINT_MEGA_ENTABLATURE - 0.05,
                PRINT_PORTLAND,
                shade(PRINT_PORTLAND, 1.06),
            )
            _hall(
                p,
                f,
                face.jut(g - 0.48, g + 0.48, 0.26),
                floors[1] + 0.02,
                floors[1] + 0.3,
                PRINT_PORTLAND,
                shade(PRINT_PORTLAND, 1.06),
            )
            if face.lit:
                _shadow(p, face, g + 0.36, g + 0.6, floors[1], PRINT_MEGA_ENTABLATURE, 0.12)
    e = PRINT_MEGA_ENTABLATURE
    _pane(p, face, s0, s1, e, e + 0.3, PRINT_PORTLAND, 0.05, 1.04)
    _pane(p, face, s0, s1, e + 0.3, e + 1.1, PRINT_PORTLAND, 0.02, 0.97)
    _ledge(p, face, s0 - 0.1, s1 + 0.1, e + 1.5, 0.34, 0.4, PRINT_PORTLAND)
    _shadow(p, face, s0, s1, e + 0.4, e + 1.1, 0.12)
    _print_cornice(p, f, face, s0, s1, PRINT_MEGA_CORNICE, PRINT_PORTLAND)
    _print_balustrade(p, face, s0, s1, PRINT_MEGA_CORNICE, PRINT_MEGA_BALUSTRADE)


def _print_balustrade(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    stone: RGB = PRINT_PORTLAND,
) -> None:
    """A stone balustrade along a wall's top from `z0` to `z1`: dark gaps between turned balusters
    under a coping, with a pedestal every few metres."""
    _pane(p, face, s0 + 0.1, s1 - 0.1, z0 + 0.25, z1 - 0.2, (60, 58, 60), 0.02)
    s = s0 + 0.28
    while s < s1 - 0.2:
        _rod(p, face, (s, z0 + 0.25), (s, z1 - 0.2), 0.13, stone, 0.03)
        _rod(p, face, (s, z0 + 0.45), (s, z0 + 0.55), 0.2, stone, 0.03)
        s += 0.3
    _pane(p, face, s0, s1, z0, z0 + 0.25, stone, 0.03)
    _ledge(p, face, s0 - 0.05, s1 + 0.05, z1, 0.14, 0.2, stone)
    for c in np.linspace(s0 + 0.35, s1 - 0.35, max(2, round((s1 - s0) / 3.4) + 1)):
        _pane(p, face, c - 0.35, c + 0.35, z0, z1, stone, 0.06, 1.02)


def _print_urn(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A stone urn on the balustrade."""
    _turned3(
        p,
        f,
        (u, v, z),
        [(0.0, 0.16), (0.15, 0.1), (0.35, 0.3), (0.6, 0.26), (0.72, 0.12), (0.85, 0.06)],
        PRINT_PORTLAND,
    )


def _print_mega_front(p: Painter, f: Frame, rng: random.Random) -> tuple:
    """The grand front of Portland stone on the street, either side of its tower, its domed
    rotunda on the corner. Returns the state of `rng` its roof was laid with, so the roof right
    of the tower can be laid again over the tower's foot (_print_mega_roof_east)."""
    u0, u1, v0, v1 = PRINT_MEGA_FRONT
    long, deep = u1 - u0, v1 - v0
    state = rng.getstate()
    roof = _print_hip_roof(p, f, PRINT_MEGA_FRONT, PRINT_MEGA_CORNICE, 3.4, rng, eave=-0.35)
    for su, sv in ((u0 + 4.0, v1 - 3.0), (u0 + 6.0, v0 + 3.4)):
        _stack(
            p,
            f,
            roof,
            (su, su + 0.6, sv, sv + 1.6),
            PRINT_MEGA_BALUSTRADE + 2.4,
            shade(PRINT_PORTLAND, 0.95),
            pots=3,
            courses=False,
        )
    lit, side = _hall(p, f, PRINT_MEGA_FRONT, 0, PRINT_MEGA_BALUSTRADE, PRINT_PORTLAND)
    _print_grand_storeys(p, f, lit, [1.8, 4.8, 7.6, 16.4, 19.3, 22.2], 0.0, long, rng)
    _print_grand_storeys(p, f, side, [1.8, 4.6, 7.4], 0.0, deep, rng)
    for s0, s1 in ((3.4, 8.0), (16.0, 20.6)):
        _print_title(
            p, lit, s0, s1, PRINT_MEGA_ENTABLATURE + 0.52, PRINT_MEGA_ENTABLATURE + 0.88, rng
        )
    uu, vv = lit.ground(8.8, 0.1)
    _print_urn(p, f, uu, vv, PRINT_MEGA_BALUSTRADE + 0.2)
    _print_rotunda(p, f, u0 + 1.3, v0 + 1.3, 2.3)
    return state


def _print_mega_roof_east(p: Painter, f: Frame, rng: random.Random, state: tuple) -> None:
    """The slates of the palace roof right of the tower laid again over the tower's foot, so the
    roof runs up against the tower's wall as it does in stone, with what stands on that roof:
    a chimney stack, the urns on the balustrade and the lit sign with the paper's name."""
    u0, u1, v0, v1 = PRINT_MEGA_FRONT
    eaves, rise, eave = PRINT_MEGA_CORNICE, 3.4, -0.35
    deep = v1 - v0
    k = rise / (deep / 2)
    ze = eaves - eave * k
    h = deep / 2 + eave
    run, wide = u1 - u0 + 2 * eave, deep + 2 * eave
    front = Slope((u0 - eave, v0 - eave, ze), (1, 0), (0, 1), k, run, ())
    right = Slope((u1 + eave, v0 - eave, ze), (0, 1), (-1, 0), k, wide, ())
    cut = PRINT_MEGA_TOWER[1] - (u0 - eave)
    low = 0.45
    windows = [
        (
            front,
            [(0.0, 0.0), (h, h), (run - h, h), (run, 0.0)],
            [(cut, low), (run + 1, low), (run + 1, h + 1), (cut, h + 1)],
        ),
        (
            right,
            [(0.0, 0.0), (h, h), (wide, 0.0)],
            [(-1.0, low), (wide + 1, low), (wide + 1, h + 1), (-1.0, h + 1)],
        ),
    ]
    for plane, outline, keep in windows:
        shown = _clip(outline, keep)
        if len(shown) < 3:
            continue
        with _seen_through(p, [f.spot(plane.spot(a, b)) for a, b in shown]):
            again = random.Random()
            again.setstate(state)
            _print_hip_roof(p, f, PRINT_MEGA_FRONT, eaves, rise, again, eave=eave)
    roof = Roof(
        (
            front,
            Slope((u1 + eave, v1 + eave, ze), (-1, 0), (0, -1), k, run, ()),
            right,
            Slope((u0 - eave, v1 + eave, ze), (0, -1), (1, 0), k, wide, ()),
        )
    )
    _stack(
        p,
        f,
        roof,
        (u1 - 3.6, u1 - 3.0, v1 - 2.6, v1 - 1.0),
        PRINT_MEGA_BALUSTRADE + 2.4,
        shade(PRINT_PORTLAND, 0.95),
        pots=3,
        courses=False,
    )
    lit = Face(f, u0, v0, True)
    for s in (15.2, u1 - u0 - 0.35):
        uu, vv = lit.ground(s, 0.1)
        _print_urn(p, f, uu, vv, PRINT_MEGA_BALUSTRADE + 0.2)
    sv = v0 + 2.6
    _print_sky_sign(
        p, f, (u0 + 15.4, u0 + 23.6), sv, lambda c: roof.height(c, sv), (22.0, 24.4), rng, lit=True
    )


def _print_mega_tower(p: Painter, f: Frame, rng: random.Random) -> None:
    """The clock tower over the grand door: a rusticated stone shaft with a round-arched portal
    and tall windows, a clock stage with a great dial on either face, an open belfry of arches,
    and a ribbed lead dome under a gilt Fame blowing her trumpet over the street."""
    u0, u1, v0, v1 = PRINT_MEGA_TOWER
    wide, deep = u1 - u0, v1 - v0
    shaft = 24.0
    lit, side = _hall(p, f, PRINT_MEGA_TOWER, 0, shaft, PRINT_PORTLAND)
    for face, long in ((lit, wide), (side, deep)):
        _print_grand_storeys(p, f, face, [long / 2], 0.0, long, rng, pilasters=False)
        _print_quoins(p, face, long, PRINT_MEGA_FLOORS[1], PRINT_MEGA_ENTABLATURE, PRINT_PORTLAND)
        _pane(
            p,
            face,
            0.8,
            long - 0.8,
            PRINT_MEGA_BALUSTRADE + 0.3,
            shaft - 0.5,
            PRINT_PORTLAND,
            -0.02,
            0.9,
        )
        _ledge(p, face, -0.1, long + 0.1, shaft, 0.3, 0.3, PRINT_PORTLAND)
    _print_portal(p, f, lit, wide / 2)
    c0, c1, w0, w1 = u0 + 0.4, u1 - 0.4, v0 + 0.4, v1 - 0.4
    top = 30.2
    lit, side = _hall(p, f, (c0, c1, w0, w1), shaft, top, PRINT_PORTLAND)
    for face, long in ((lit, c1 - c0), (side, w1 - w0)):
        for s in (0.0, long - 0.6):
            _pane(p, face, s, s + 0.6, shaft, top, PRINT_PORTLAND, 0.08, 1.06)
        _print_clock(p, face, long / 2, 27.2, 1.6, 0.05)
        _ledge(p, face, -0.2, long + 0.2, top, 0.4, 0.4, PRINT_PORTLAND)
        _shadow(p, face, 0, long, top - 0.9, top - 0.4, 0.16)
    b0, b1, x0, x1 = u0 + 0.95, u1 - 0.95, v0 + 0.95, v1 - 0.95
    belfry = 33.8
    lit, side = _hall(p, f, (b0, b1, x0, x1), top, belfry, PRINT_PORTLAND)
    for face, long in ((lit, b1 - b0), (side, x1 - x0)):
        for s in (long * 0.28, long * 0.72):
            _flat_on(p, face, _arched(s - 0.6, s + 0.6, top + 0.5, belfry - 1.4, 0.6), (34, 30, 30))
            x, y = face.at(s, belfry - 1.6, -0.5)
            q = 0.34 * M
            p.polygon(
                [
                    (x - q * 0.5, y - q),
                    (x + q * 0.5, y - q),
                    (x + q, y + q * 0.3),
                    (x - q, y + q * 0.3),
                ],
                face.tone(PRINT_GILT, 0.7),
            )
        _ledge(p, face, -0.15, long + 0.15, belfry, 0.3, 0.3, PRINT_PORTLAND)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    _turned3(p, f, (cu, cv, belfry), [(0.0, 2.0), (0.5, 2.0)], PRINT_PORTLAND)
    dome = [(0.0, 1.95), (0.6, 1.85), (1.3, 1.6), (2.0, 1.2), (2.6, 0.72), (3.0, 0.3), (3.15, 0.0)]
    _turned3(p, f, (cu, cv, belfry + 0.5), dome, PRINT_LEAD)
    for t in np.linspace(-1.9, 0.3, 6):
        rib = [(cu + r * math.cos(t), cv + r * math.sin(t), belfry + 0.5 + h) for h, r in dome]
        for q0, q1 in pairwise(rib):
            _rod3(p, f, q0, q1, 0.08, shade(PRINT_LEAD, 1.3))
    lantern = belfry + 0.5 + 3.1
    _turned3(
        p, f, (cu, cv, lantern), [(0.0, 0.42), (0.8, 0.42), (0.9, 0.55), (1.15, 0.0)], PRINT_LEAD
    )
    _turned3(p, f, (cu, cv, lantern + 1.15), [(0.0, 0.3), (0.3, 0.3), (0.55, 0.0)], PRINT_GILT)
    _print_fame(p, f, cu, cv, lantern + 1.6, 3.2)


def _print_portal(p: Painter, f: Frame, face: Face, s: float) -> None:
    """The grand door at the foot of the tower: a round arch of stone voussoirs under a carved
    keystone, black and gilt doors under a lit fanlight, a lamp each side and steps up to it."""
    r = 1.5
    spring = 3.8
    _flat_on(
        p,
        face,
        _arched(s - r - 0.55, s + r + 0.55, 0.6, spring, r + 0.55),
        shade(PRINT_PORTLAND, 1.05),
        0.03,
    )
    _flat_on(p, face, _arched(s - r, s + r, 0.6, spring, r), (30, 28, 30), 0.04)
    _flat_on(
        p, face, _arched(s - r + 0.15, s + r - 0.15, spring, spring, r - 0.15), PRINT_GLOW, 0.05
    )
    for k in (-0.9, -0.3, 0.3, 0.9):
        _rod(
            p,
            face,
            (s, spring),
            (s + (r - 0.15) * math.sin(k), spring + (r - 0.15) * math.cos(k)),
            0.05,
            PRINT_IRON,
            0.06,
        )
    _rod(p, face, (s - r, spring), (s + r, spring), 0.12, PRINT_GILT, 0.06)
    for a, b in ((s - r + 0.15, s - 0.05), (s + 0.05, s + r - 0.15)):
        _pane(p, face, a, b, 0.6, spring - 0.06, PRINT_INK, 0.06)
        for z0, z1 in ((0.9, 2.0), (2.2, spring - 0.3)):
            _pane(p, face, a + 0.12, b - 0.12, z0, z1, PRINT_INK, 0.07, 1.8)
            _rod(p, face, (a + 0.12, z1), (b - 0.12, z1), 0.04, PRINT_GILT, 0.08)
    _pane(
        p,
        face,
        s - 0.3,
        s + 0.3,
        spring + r - 0.2,
        spring + r + 0.55,
        shade(PRINT_PORTLAND, 1.1),
        0.08,
    )
    for c in (s - r - 1.05, s + r + 1.05):
        x, y = face.at(c, 3.4, 0.5)
        q = 0.2 * M
        p.polygon(
            [(x - q, y), (x + q, y), (x + q * 0.7, y + 2.6 * q), (x - q * 0.7, y + 2.6 * q)],
            (250, 222, 150),
        )
        p.polygon([(x - q * 1.2, y), (x + q * 1.2, y), (x, y - q * 1.1)], PRINT_IRON)
        _bar(p, face.at(c, 3.2), (x, y + 2.6 * q), 0.05 * M, face.tone(PRINT_IRON))
    for k, (rise, out) in enumerate(((0.6, 0.5), (0.4, 1.0), (0.2, 1.5))):
        _hall(
            p,
            f,
            face.jut(s - r - 0.7 - 0.3 * k, s + r + 0.7 + 0.3 * k, out),
            0,
            rise,
            PRINT_GRANITE,
            shade(PRINT_GRANITE, 1.25),
        )


def _print_rotunda(p: Painter, f: Frame, u: float, v: float, r: float) -> None:
    """A round tower of stone rising from the pavement at the corner of the front to a drum over
    its balustrade: a window on every floor in each bay of its curve, string courses round it at
    the floors of the front, a cornice, a ribbed lead dome and a gilt finial, built up from its
    foot so each course sits on the one under it."""
    top = PRINT_MEGA_BALUSTRADE + 3.2
    _cylinder(p, f, (u, v, 0.0), (u, v, PRINT_MEGA_FLOORS[0]), r + 0.12, PRINT_GRANITE, steps=20)
    rows = ((1.4, 4.4), (6.1, 8.0), (9.5, 11.3), (12.6, 14.2), (17.0, 18.1), (20.6, 22.4))
    courses = (
        (PRINT_MEGA_FLOORS[1], 0.18),
        (PRINT_MEGA_ENTABLATURE + 1.5, 0.3),
        (PRINT_MEGA_CORNICE, 0.4),
        (top, 0.4),
    )
    low = PRINT_MEGA_FLOORS[0]
    for high, out in courses:
        _cylinder(p, f, (u, v, low), (u, v, high - 0.3), r, PRINT_PORTLAND, steps=20, gloss=0.12)
        for t in np.linspace(-1.55, 0.0, 4):
            if math.cos(t) - math.sin(t) < 0.4:
                continue
            for h0, h1 in rows:
                if not low <= h0 < high:
                    continue
                pane = [
                    (u + r * math.cos(t - 0.15), v + r * math.sin(t - 0.15), h0),
                    (u + r * math.cos(t + 0.15), v + r * math.sin(t + 0.15), h0),
                    (u + r * math.cos(t + 0.15), v + r * math.sin(t + 0.15), h1),
                    (u + r * math.cos(t - 0.15), v + r * math.sin(t - 0.15), h1),
                ]
                p.polygon([f.at(*q) for q in pane], shade(PRINT_GLASS, 1.0 + 0.25 * math.cos(t)))
        _cylinder(
            p, f, (u, v, high - 0.3), (u, v, high), r + out, PRINT_PORTLAND, steps=20, gloss=0.14
        )
        low = high
    dome = [
        (0.0, r),
        (0.6, r * 0.96),
        (1.4, r * 0.82),
        (2.2, r * 0.56),
        (2.8, r * 0.26),
        (3.1, 0.0),
    ]
    _turned3(p, f, (u, v, top), dome, PRINT_LEAD)
    for t in np.linspace(-1.9, 0.3, 6):
        rib = [(u + rr * math.cos(t), v + rr * math.sin(t), top + h) for h, rr in dome]
        for q0, q1 in pairwise(rib):
            _rod3(p, f, q0, q1, 0.07, shade(PRINT_LEAD, 1.3))
    _turned3(
        p, f, (u, v, top + 3.0), [(0.0, 0.22), (0.3, 0.28), (0.8, 0.06), (1.7, 0.0)], PRINT_GILT
    )


def _print_sawtooth_roof_v(
    p: Painter,
    f: Frame,
    block: Block,
    eaves: float,
    teeth: int,
    rise: float,
    colour: RGB = PRINT_SLATE,
) -> None:
    """A north-light roof of `teeth` ridges running back along v: each a slope of slates rising
    from the left and a steep face of glass in iron bars dropping to the right, toward the
    viewer, drawn from the left."""
    u0, u1, v0, v1 = block
    w = (u1 - u0) / teeth
    lean = 0.55
    glass = (110, 132, 150)
    top = eaves + rise
    for k in range(teeth):
        a = u0 + k * w
        b = a + w
        slope = [
            (a, v0 - 0.15, eaves),
            (b - lean, v0 - 0.15, top),
            (b - lean, v1, top),
            (a, v1, eaves),
        ]
        p.polygon([f.at(*q) for q in slope], shade(colour, 0.84), shade(colour, 0.55))
        for t in np.linspace(0.25, 0.75, 3):
            z = eaves + rise * t
            uu = a + (b - lean - a) * t
            _rod3(p, f, (uu, v0 - 0.15, z), (uu, v1, z), 0.04, shade(colour, 0.7))
        pane = [(b - lean, v0, top), (b, v0, eaves), (b, v1, eaves), (b - lean, v1, top)]
        p.polygon([f.at(*q) for q in pane], glass)
        sheen = [
            (b - lean + 0.1, v0 + 0.4, top - 0.3),
            (b - 0.1, v0 + 0.4, eaves + 0.4),
            (b - 0.1, v0 + (v1 - v0) * 0.3, eaves + 0.4),
            (b - lean + 0.1, v0 + (v1 - v0) * 0.2, top - 0.3),
        ]
        p.polygon([f.at(*q) for q in sheen], shade(glass, 1.12))
        c = v0 + 0.45
        while c < v1:
            _rod3(p, f, (b, c, eaves), (b - lean, c, top), 0.05, PRINT_IRON)
            c += 0.9
        mid = (b - lean * 0.5, eaves + rise * 0.5)
        _rod3(p, f, (mid[0], v0, mid[1]), (mid[0], v1, mid[1]), 0.05, PRINT_IRON)
        _rod3(p, f, (b - lean, v0 - 0.15, top), (b - lean, v1, top), 0.16, shade(colour, 1.2))
        _rod3(p, f, (b, v0, eaves), (b, v1, eaves), 0.12, shade(PRINT_ZINC, 0.9))


def _print_sawtooth_front(
    p: Painter, f: Frame, block: Block, eaves: float, teeth: int, rise: float
) -> Face:
    """The gable end toward the street of a north-light hall whose ridges run back along v: a
    brick gable for every ridge, coped in stone."""
    u0, u1, v0, _ = block
    w = (u1 - u0) / teeth
    lean = 0.55
    lit = Face(f, u0, v0, True)
    for k in range(teeth):
        a = k * w
        p.polygon(
            [lit.at(a, eaves), lit.at(a + w - lean, eaves + rise), lit.at(a + w, eaves)],
            lit.tone(PRINT_BRICK),
        )
        z = eaves + 0.3
        while z < eaves + rise - 0.2:
            t = (z - eaves) / rise
            _rod(
                p,
                lit,
                (a + (w - lean) * t + 0.05, z),
                (a + w - lean * t - 0.05, z),
                0.03,
                shade(PRINT_BRICK, 0.8),
            )
            z += 0.3
        _bar(
            p,
            lit.at(a - 0.05, eaves - 0.05),
            lit.at(a + w - lean, eaves + rise + 0.1),
            0.22 * M,
            lit.tone(PRINT_STONE, 0.95),
        )
        _bar(
            p,
            lit.at(a + w - lean, eaves + rise + 0.1),
            lit.at(a + w + 0.05, eaves - 0.05),
            0.22 * M,
            lit.tone(PRINT_STONE, 0.95),
        )
    return lit


def _print_mega_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The rotary press hall running back beside the palace: tall red-brick walls under a
    north-light roof of four glazed ridges, its gable to the street with the dispatch door open
    on the bundles and tall windows showing the presses, and along its side to the siding a row
    of tall windows showing the rotary presses running with the white webs of paper through
    them, and the great door of the reel store."""
    u0, u1, _, _ = PRINT_MEGA_HALL
    eaves = PRINT_MEGA_HALL_EAVES
    teeth, rise = PRINT_MEGA_TEETH, PRINT_MEGA_RISE
    lit, side = _print_hall_walls(p, f, PRINT_MEGA_HALL, eaves, rng)
    _print_press_bay(p, lit, 1.9, 1.2, 10.4, 2.2, 0.85, -0.3)
    _print_press_bay(p, lit, 11.6, 1.2, 10.4, 2.2, 0.85, 0.3)
    for door in (d - u0 for d in PRINT_MEGA_DISPATCH):
        _print_open_door(
            p,
            lit,
            door,
            2.9,
            4.4,
            lambda door=door: _print_inside_bundles(p, lit, door - 1.2, door + 1.2, 6),
        )
        _print_arched_window(p, lit, door, 5.8, 10.4, 1.8, 0.5)
    _print_title(p, lit, 0.8, u1 - u0 - 0.8, eaves - 1.2, eaves - 0.75, rng)
    for k, s in enumerate((2.4, 5.8, 9.2, 12.6, 25.6, 28.8)):
        _print_press_bay(p, side, s, 1.2, 10.4, 2.4, 0.9, (0.3, -0.4, 0.2, -0.2, 0.4, -0.3)[k])
    _print_open_door(p, side, 19.2, 3.0, 4.6, lambda: _print_inside_reels(p, side, 19.2))
    _print_sawtooth_roof_v(p, f, PRINT_MEGA_HALL, eaves, teeth, rise)
    _print_sawtooth_front(p, f, PRINT_MEGA_HALL, eaves, teeth, rise)


def _print_back_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The older press hall behind the palace: red brick under four glazed north-light ridges
    over the palace's roofs, tall windows down its end."""
    eaves = 11.0
    _, side = _print_hall_walls(p, f, PRINT_MEGA_BACK_HALL, eaves, rng, shown=22.0)
    for s in (2.0, 6.0, 10.0, 14.0):
        _print_arched_window(p, side, s, 1.4, 9.6, 1.8, 0.5)
    _print_sawtooth_roof(p, f, PRINT_MEGA_BACK_HALL, eaves, 4, 2.0)
    _print_sawtooth_end(p, f, PRINT_MEGA_BACK_HALL, eaves, 4, 2.0)


def _print_warehouse(p: Painter, f: Frame, rng: random.Random) -> None:
    """The paper warehouse at the back of the cell: three storeys of red brick under a hipped
    slate roof, rows of small segmental windows and a loading door on every floor of its end."""
    block = PRINT_MEGA_WAREHOUSE
    eaves = 11.0
    _print_hip_roof(p, f, block, eaves, 3.0, rng, eave=0.3)
    lit, side = _hall(p, f, block, 0, eaves, PRINT_BRICK)
    for face, long in ((lit, block[1] - block[0]), (side, block[3] - block[2])):
        _brickwork(p, Wall(face, long, eaves), 0.7, eaves, PRINT_BRICK, rng)
        _pane(p, face, 0, long, 0, 0.7, PRINT_PLINTH)
        for z in (3.6, 7.2):
            _ledge(p, face, 0, long, z, 0.1, 0.14, PRINT_STONE)
        _print_corbels(p, f, face, 0, long, eaves)
    for z0 in (1.0, 4.4, 7.9):
        for s in (1.6, 7.4):
            _print_segment_window(p, side, s, z0 + 0.3, z0 + 2.1, 1.1)
        _pane(p, side, 3.6, 5.4, z0 + 0.2, z0 + 2.6, PRINT_STONE)
        _pane(p, side, 3.75, 5.25, z0 + 0.3, z0 + 2.5, (34, 28, 28))
        _pane(p, side, 3.75, 4.45, z0 + 0.3, z0 + 2.5, (46, 76, 60), 0.05, 0.9)


def _print_reel_shed(p: Painter, f: Frame, rng: random.Random) -> None:
    """The reel store against the press hall's side: a slate lean-to on iron columns sheltering
    reels of newsprint stood on end two high."""
    u_wall = PRINT_MEGA_HALL[1]
    v0, v1 = 25.2, 32.8
    out = 2.6
    for vv in np.arange(v1 - 0.8, v0, -1.05):
        for uu in (u_wall + 0.7, u_wall + 1.75):
            for h in (0.5, 1.52):
                _print_reel(p, f, (uu, vv, h), "z", 0.48, 1.0)
    high, low = 6.4, 5.0
    for vv in (v1, (v0 + v1) / 2, v0):
        _rod3(p, f, (u_wall + out - 0.2, vv, 0.0), (u_wall + out - 0.2, vv, low), 0.16, PRINT_IRON)
    roof = Slope(
        (u_wall + out + 0.2, v0 - 0.3, low - 0.1),
        (0, 1),
        (-1, 0),
        (high - low) / out,
        v1 - v0 + 0.6,
        ((0.0, out + 0.2), (v1 - v0 + 0.6, out + 0.2)),
    )
    _roof_plane(p, f, roof, shade(PRINT_SLATE, 0.9), "slate", rng)
    end = Face(f, u_wall, v0 - 0.3, True)
    p.polygon(
        [
            end.at(0, high),
            end.at(out + 0.2, low - 0.1),
            end.at(out + 0.2, low - 0.35),
            end.at(0, high - 0.25),
        ],
        end.tone(PRINT_IRON, 1.6),
    )


def _print_boiler_house(p: Painter, f: Frame, rng: random.Random) -> None:
    """The boiler house behind the press hall that raises steam for its presses: a low brick
    block under a parapet with arched windows and a door, its two iron flues smoking."""
    block = (30.0, 39.0, 40.4, 45.4)
    eaves = 6.2
    for fu in (32.6, 36.6):
        _print_flue(p, f, fu, 43.6, eaves, 20.4)
    lit, side = _hall(p, f, block, 0, eaves, PRINT_BRICK, shade(PRINT_SLATE, 0.9))
    for face, long in ((lit, block[1] - block[0]), (side, block[3] - block[2])):
        _brickwork(p, Wall(face, long, eaves), 0.6, eaves, PRINT_BRICK, rng)
        _pane(p, face, 0, long, 0, 0.6, PRINT_PLINTH)
        _ledge(p, face, -0.05, long + 0.05, eaves, 0.16, 0.3, PRINT_STONE)
    for s in (1.4, 3.6):
        _print_segment_window(p, side, s, 1.8, 4.6, 1.3)


def _print_hex(inset: float) -> list[tuple[float, float]]:
    """The corners of the cell's hexagon on the ground in metres of the mega works, `inset`
    metres in from its edges: back, right top, right bottom, front, left bottom and left top."""
    half, top = 32.6 - inset * M * 1.15, 32.6 * 0.577 - inset * M * 0.66
    cu, cv = PRINT_MEGA_CENTRE
    out = []
    for x, y in (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ):
        a, b = x / M, 2 * y / M
        out.append((cu + (a + b) / 2, cv + (a - b) / 2))
    return along_hex(out, PRINT_MEGA_CENTRE)


def _print_motor_wheel(p: Painter, f: Frame, at: Local, a: float, s: float, r: float) -> None:
    """A motor van's wheel `r` round: a black tyre on a red-painted artillery wheel with a hub."""
    tyre = [
        f.at(*at(a + r * math.cos(t), s, r + r * math.sin(t)))
        for t in np.linspace(0, 2 * math.pi, 20)[:-1]
    ]
    p.polygon(tyre, (26, 26, 28))
    rim = [
        f.at(*at(a + r * 0.72 * math.cos(t), s, r + r * 0.72 * math.sin(t)))
        for t in np.linspace(0, 2 * math.pi, 16)[:-1]
    ]
    p.polygon(rim, PRINT_WHEEL)
    for n in range(8):
        t = math.pi * n / 4
        _rod3(
            p,
            f,
            at(a, s, r),
            at(a + r * 0.7 * math.cos(t), s, r + r * 0.7 * math.sin(t)),
            0.05,
            shade(PRINT_WHEEL, 0.7),
        )
    hub = [
        f.at(*at(a + r * 0.2 * math.cos(t), s, r + r * 0.2 * math.sin(t)))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1]
    ]
    p.polygon(hub, (40, 38, 40))


def _print_motor_van(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, load: bool, way: str = "u"
) -> None:
    """A newspaper van of the motor age backed up to the dispatch platform at (u, v), facing u:
    a tall black box body lined in gilt under a white roof, a cab open at its sides, a black
    bonnet with a brass radiator and lamps, red-spoked wheels, and bundles roped on its roof."""
    at = _print_heading(u, v, way)
    body = (34, 34, 40)
    for a in (0.75, 3.7):
        _print_motor_wheel(p, f, at, a, -0.82, 0.42)
    _block(p, f, at, (0.0, 4.4), (-0.72, 0.72), (0.42, 0.62), (30, 30, 32), (30, 30, 32), 0.8)
    _block(p, f, at, (0.0, 2.75), (-0.9, 0.9), (0.62, 2.7), body, body, 0.75)
    _block(p, f, at, (2.75, 3.6), (-0.9, 0.9), (0.62, 1.5), body, shade(body, 1.3), 0.75)
    cab = [at(2.78, 0.9, 1.5), at(3.58, 0.9, 1.5), at(3.58, 0.9, 2.62), at(2.78, 0.9, 2.62)]
    p.polygon([f.at(*q) for q in cab], (24, 22, 24))
    _print_person(
        p,
        f,
        *at(3.15, 0.25, 0.0)[:2],
        (60, 62, 58),
        z=0.45,
        legs=(30, 30, 32),
        tall=1.7,
        hat=(36, 34, 36),
    )
    for sa in (-0.86, 0.86):
        _rod3(p, f, at(3.58, sa, 1.5), at(3.58, sa, 2.7), 0.08, body)
    screen = [at(3.6, -0.82, 1.6), at(3.6, 0.82, 1.6), at(3.6, 0.82, 2.55), at(3.6, -0.82, 2.55)]
    p.polygon([f.at(*q) for q in screen], (120, 146, 164))
    _rod3(p, f, at(3.6, 0.0, 1.6), at(3.6, 0.0, 2.55), 0.05, body)
    _block(
        p, f, at, (-0.05, 3.7), (-0.95, 0.95), (2.7, 2.84), (232, 228, 216), (240, 238, 230), 0.8
    )
    _block(p, f, at, (3.6, 4.42), (-0.5, 0.5), (0.72, 1.48), body, shade(body, 1.4), 0.75)
    for k in range(4):
        a = 3.75 + k * 0.17
        _rod3(p, f, at(a, 0.51, 0.95), at(a, 0.51, 1.3), 0.05, shade(body, 1.8))
    _block(p, f, at, (4.42, 4.5), (-0.44, 0.44), (0.76, 1.44), PRINT_GILT, PRINT_GILT, 0.7)
    for sa in (-0.62, 0.62):
        x, y = f.at(*at(4.5, sa, 1.32))
        q = 0.14 * M
        p.ellipse(x - q, y - q, x + q, y + q, PRINT_GILT)
    panel = [at(0.15, 0.91, 0.85), at(2.6, 0.91, 0.85), at(2.6, 0.91, 2.5), at(0.15, 0.91, 2.5)]
    p.polygon([f.at(*q) for q in panel], shade(body, 1.25), PRINT_GILT)
    title = [at(0.6, 0.92, 1.75), at(2.15, 0.92, 1.75), at(2.15, 0.92, 2.0), at(0.6, 0.92, 2.0)]
    p.polygon([f.at(*q) for q in title], shade(PRINT_GILT, 0.85))
    if load and way == "u":
        _print_bundles(p, f, u + 0.1, v + 0.62, 2.84, ["####/####/####", ".##./###./.#.."], rng)
    elif load:
        _print_bundles(
            p, f, u - 0.62, v - 0.1, 2.84, ["####/####/####", ".##./###./.#.."], rng, turned=True
        )
    if load:
        for a in (0.05, 3.65):
            _rod3(p, f, at(a, -0.95, 2.84), at(a, -0.95, 3.2), 0.05, PRINT_IRON)
            _rod3(p, f, at(a, 0.95, 2.84), at(a, 0.95, 3.2), 0.05, PRINT_IRON)
        _rod3(p, f, at(0.05, 0.95, 3.2), at(3.65, 0.95, 3.2), 0.05, PRINT_IRON)
    guard = [
        at(3.75 + 0.62 * math.cos(t), 0.86, 0.42 + 0.62 * math.sin(t))
        for t in np.linspace(0.1, math.pi - 0.2, 8)
    ]
    for q0, q1 in pairwise(guard):
        _rod3(p, f, q0, q1, 0.1, body)
    for a in (0.75, 3.7):
        _print_motor_wheel(p, f, at, a, 0.82, 0.42)


def _print_placard(p: Painter, f: Frame, u: float, v: float) -> None:
    """A newsvendor's placard on the pavement: a board in a black frame leaning on its stand,
    the day's news bill on it in big black type."""
    corners = [
        (u - 0.34, v, 0.05),
        (u + 0.34, v, 0.05),
        (u + 0.3, v + 0.25, 1.05),
        (u - 0.3, v + 0.25, 1.05),
    ]
    p.polygon([f.at(*q) for q in corners], PRINT_INK)
    inner = [
        (u - 0.28, v + 0.02, 0.12),
        (u + 0.28, v + 0.02, 0.12),
        (u + 0.25, v + 0.23, 0.98),
        (u - 0.25, v + 0.23, 0.98),
    ]
    p.polygon([f.at(*q) for q in inner], PRINT_PAPER)
    for h, w in ((0.85, 0.2), (0.62, 0.22), (0.42, 0.16), (0.24, 0.2)):
        lift = (h - 0.12) / 0.86 * 0.21
        _rod3(
            p,
            f,
            (u - w, v + 0.02 + lift, h),
            (u + w, v + 0.02 + lift, h),
            0.09 if h > 0.8 else 0.06,
            PRINT_INK,
        )


def _print_mega_ground(p: Painter, f: Frame) -> None:
    """A broad pavement of flags along the palace ending at a kerb; setts over the works yard,
    bounded by the cell's hexagon set a little in; and the siding laid on cinders."""
    u0, u1, v0, _ = PRINT_MEGA_FRONT
    grounds.lay_ground(
        p,
        f,
        [(u0 + 0.5, v0 - 3.6), (u1 + 0.6, v0 - 3.6), (u1 + 0.6, v0 + 0.2), (u0 + 0.5, v0 + 0.2)],
        "flagstones",
        kerb=True,
        seed=23,
    )
    hexagon = _print_hex(3.2)
    yard = _clip(hexagon, [(u1 + 0.8, -30.0), (80.0, -30.0), (80.0, 80.0), (u1 + 0.8, 80.0)])
    grounds.lay_ground(p, f, yard, "setts", fray=0.6, seed=24)
    _print_siding(p, f, PRINT_MEGA_RAILS, 7.4, 35.6)


def mega_printing_works() -> Sprite:
    """A great newspaper palace of Fleet Street filling its whole cell: a front of Portland stone,
    a rusticated ground floor of arches under storeys framed by giant pilasters, the paper's name
    in gilt along its entablature, a balustrade with urns, a domed rotunda on its corner and the
    paper's name lit up on a sign over its roof; over its door a clock tower with a great dial on
    either face, an open belfry and a ribbed lead dome under a gilt Fame. Behind it an older press
    hall, and beside it the long rotary press hall running back under a north-light roof of
    glazed ridges, its tall windows showing the presses running, its boiler house and flues
    behind; a reel store and a travelling crane lifting reels of newsprint off the wagons on the
    paper siding; black vans with bundles on their roofs streaming out of the dispatch yard, and
    newsvendors crying the news by their placards on the pavement."""
    rng = random.Random(1890)
    p, f = _print_canvas((-14.0, 58.0), (-14.0, 58.0), 46.0, PRINT_MEGA_CENTRE)
    _print_mega_ground(p, f)
    _print_boiler_house(p, f, rng)
    _print_warehouse(p, f, rng)
    _print_back_hall(p, f, rng)
    state = _print_mega_front(p, f, rng)
    _print_mega_tower(p, f, rng)
    _print_mega_roof_east(p, f, rng, state)
    _print_mega_hall(p, f, rng)
    _print_reel_shed(p, f, rng)
    rails = PRINT_MEGA_RAILS
    crane = PRINT_MEGA_CRANE
    wall = PRINT_MEGA_HALL[1]
    _print_gantry_leg(p, f, wall + 0.9, crane, 8.6)
    for vv in np.arange(crane[1] + 0.2, crane[0] - 0.6, -1.05):
        for uu in (wall + 1.7, wall + 2.75):
            _print_reel(p, f, (uu, vv, 0.5), "z", 0.48, 1.0)
            if vv > crane[0] + 1.0:
                _print_reel(p, f, (uu, vv, 1.52), "z", 0.48, 1.0)
    for wv in (28.8, 22.2, 15.6, 9.0):
        _print_paper_wagon(p, f, rails, wv, rng)
    mid = (crane[0] + crane[1]) / 2
    hook = (rails, mid, 5.6)
    _print_reel(p, f, (rails, mid, 5.0), "u", 0.5, 1.9)
    _print_gantry_leg(p, f, rails + 2.9, crane, 8.6)
    _print_gantry_top(p, f, (wall + 0.9, rails + 2.9), crane, 8.6, hook)
    _print_person(p, f, wall + 2.4, 12.4, (88, 76, 64), hat=(60, 54, 48))
    bay_a, bay_b = PRINT_MEGA_DISPATCH
    v_gable = PRINT_MEGA_HALL[2]
    _print_bundles(
        p, f, bay_a - 4.4, v_gable - 0.4, 0.0, ["###/###/###", "###/###/##.", ".#./##./.#."], rng
    )
    _print_motor_van(p, f, bay_b, v_gable - 0.2, rng, True, "-v")
    _print_motor_van(p, f, bay_a, v_gable - 0.2, rng, False, "-v")
    _print_bundles(p, f, bay_a + 1.2, v_gable - 4.6, 0.0, ["##/##", "#./##"], rng)
    _print_person(p, f, bay_a + 1.8, v_gable - 5.4, (70, 70, 84), load="bundle")
    _print_motor_van(p, f, bay_b, v_gable - 6.4, rng, True, "-v")
    _print_person(p, f, bay_b + 3.0, 1.6, (96, 84, 70), hat=(80, 70, 58), tall=1.4, load="paper")
    _print_person(p, f, 31.0, 1.2, (84, 70, 60), hat=(70, 62, 52), tall=1.4, load="bag")
    u0, v0 = PRINT_MEGA_FRONT[0], PRINT_MEGA_FRONT[2]
    for du in (1.0, 7.5, 16.5, 23.0):
        _print_lamp(p, f, u0 + du, v0 - 3.0)
    _print_placard(p, f, u0 + 5.2, v0 - 2.4)
    _print_person(p, f, u0 + 6.0, v0 - 2.8, (96, 84, 70), hat=(80, 70, 58), tall=1.4, load="paper")
    _print_placard(p, f, u0 + 19.4, v0 - 2.4)
    _print_person(p, f, u0 + 20.2, v0 - 2.9, (84, 70, 60), hat=(70, 62, 52), tall=1.4, load="bag")
    _print_person(p, f, u0 + 10.5, v0 - 2.6, (40, 40, 46), hat=(30, 30, 34))
    _print_person(p, f, u0 + 13.6, v0 - 3.0, (120, 70, 74), legs=(90, 60, 64), hat=(100, 60, 64))
    _print_person(p, f, u0 + 2.6, v0 - 2.2, (60, 58, 70), legs=(70, 64, 60))
    return p.sprite()
