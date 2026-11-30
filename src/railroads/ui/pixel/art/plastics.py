"""The plastics works, small, big and mega, modelled in metres like the homes (parts.METRE): a
polymer works of the 1950s and 60s that makes plastics from oil and chemicals. Its reactors are
stainless vessels standing in open steelwork painted a muted teal, with grating floors, handrails
and stairs; its pellets go up pipes into tall aluminium silos on teal skirts; its moulding and
extrusion shop is a long hall of brown brick panels in a pale concrete frame, steel ribbon windows
and a shallow sheeted roof with a glazed clerestory along its ridge.

What tells it from every other works is the product at its true size by the loading dock:
octabins of cardboard on pallets, each open at the top on a heap of bright pellets, red, yellow,
blue, green and white, and stacks of moulded crates and buckets in the same colours.

The small one is a moulding shop with one reactor frame and two silos behind it. The big one is a
works with a reactor tower, a row of silos, an office of the fifties and a tank wagon of feedstock
at its siding. The mega one is a great polymer works: a tall loop-reactor tower and a reactor
cascade joined by pipe bridges, a flare on its lattice mast, a long battery of silos, the long
moulding hall and a modernist office block."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art.arms_and_rails import (
    TOWARDS,
    _across,
    _block,
    _cylinder,
    _dot,
    _face,
    _flat,
    _line3,
    _minus,
    _rails,
    _rod3,
    _round,
    _straight,
    _tone,
    _unit,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import Face, Frame, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]

M = METRE

PL_TEAL: RGB = (62, 122, 118)
PL_STAINLESS: RGB = (212, 218, 224)
PL_ALUMINIUM: RGB = (180, 186, 192)
PL_PIPE: RGB = (166, 172, 178)
PL_CONCRETE: RGB = (204, 200, 190)
PL_CONCRETE_DARK: RGB = (164, 160, 150)
PL_BRICK: RGB = (146, 84, 64)
PL_SHEETING: RGB = (162, 164, 158)
PL_ROOFLIGHT: RGB = (200, 214, 210)
PL_GLASS: RGB = (58, 74, 94)
PL_SASH: RGB = (226, 228, 222)
PL_SHUTTER: RGB = (172, 178, 182)
PL_DARK: RGB = (34, 34, 38)
PL_RENDER: RGB = (236, 234, 226)
PL_CHIPPINGS: RGB = (150, 148, 140)
PL_GRATING: RGB = (30, 40, 40)
PL_MOTOR: RGB = (84, 98, 96)
PL_CARD: RGB = (182, 146, 100)
PL_PALLET: RGB = (172, 138, 92)
PL_SACK: RGB = (234, 230, 216)
PL_RED: RGB = (206, 50, 44)
PL_YELLOW: RGB = (240, 194, 44)
PL_BLUE: RGB = (44, 98, 188)
PL_GREEN: RGB = (46, 148, 84)
PL_WHITE: RGB = (242, 242, 238)
PL_CAB: RGB = (52, 86, 66)
PL_FORKLIFT: RGB = (198, 148, 58)
PL_TANK: RGB = (218, 218, 212)
PL_TANK_BAND: RGB = (214, 112, 46)
PL_RUBBER: RGB = (32, 32, 34)
PL_OVERALLS: RGB = (66, 90, 132)
PL_COAT: RGB = (228, 228, 220)
PL_SKIN: RGB = (226, 184, 152)
PL_SHADOW: RGB = (20, 18, 30)
PL_STEAM: RGB = (238, 238, 240)
PL_FLAME: RGB = (252, 176, 64)

# Which way the light catches a polished round body (its brightest streak) and which way it shows
# the dark ground, as angles of the body's facets round its axis on the ground.
PL_GLINT_TURN = -1.95
PL_GROUND_TURN = -0.3


# Drawing in metres.


def _pl_frame(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` and the frame of metres on it with `centre` (u, v) on its
    anchor."""
    p = Painter(width, height, anchor)
    cu, cv = centre
    return p, Frame(-(cu + cv) * M, -(cu - cv) * M / 2)


def _pl_shade(p: Painter, f: Frame, corners: list[tuple[float, float]], alpha: float) -> None:
    """A soft shadow over the ground inside `corners` (u, v), `alpha` deep, its edge blurred."""
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(p._at([f.at(u, v) for u, v in corners]), fill=round(255 * alpha))
    overlay = Image.new("RGBA", p.image.size, PL_SHADOW)
    overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(0.7 * M * p._k)))
    p.image.alpha_composite(overlay)


def _pl_box(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.72,
) -> None:
    """A box over `u` and `v` from `z[0]` up to `z[1]`, its sides toned by the light."""
    _block(p, f, _straight(0.0, 0.0), u, (-v[1], -v[0]), z, colour, top, edge)


def _pl_post(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, w: float, colour: RGB
) -> None:
    """An upright of square section `w` across standing at (u, v) from `z0` to `z1`."""
    _pl_box(p, f, (u - w / 2, u + w / 2), (v - w / 2, v + w / 2), (z0, z1), colour, colour, None)


def _pl_glint(turn: float) -> float:
    """How much brighter a polished facet turned `turn` round its axis shows than a matte one."""

    def near(a: float, b: float, wide: float) -> float:
        d = math.atan2(math.sin(a - b), math.cos(a - b))
        return math.exp(-((d / wide) ** 2))

    return near(turn, PL_GLINT_TURN, 0.32) - 0.55 * near(turn, PL_GROUND_TURN, 0.4)


def _pl_revolve(
    p: Painter,
    f: Frame,
    foot: Vec,
    profile: list[tuple[float, float]],
    colour: RGB,
    steps: int = 20,
    sheen: float = 0.0,
) -> None:
    """A round body on an upright axis standing on `foot`, `profile` giving its radius at each
    height up from it: its facets turned to the viewer, toned by the light, the polished ones
    `sheen` glinting."""
    u, v, z = foot
    turns = np.linspace(0, 2 * math.pi, steps + 1)
    for (h0, r0), (h1, r1) in pairwise(profile):
        dh, dr = h1 - h0, r1 - r0
        if abs(dh) + abs(dr) < 1e-9 or r0 + r1 < 1e-9:
            continue
        for k in range(steps):
            t0, t1 = turns[k], turns[k + 1]
            tm = (t0 + t1) / 2
            n = _unit((math.cos(tm) * dh, math.sin(tm) * dh, -dr))
            if _dot(n, TOWARDS) <= 0:
                continue
            tone = _tone(n) + sheen * _pl_glint(tm) * (1 - abs(n[2]))
            quad = [
                (u + r0 * math.cos(t0), v + r0 * math.sin(t0), z + h0),
                (u + r0 * math.cos(t1), v + r0 * math.sin(t1), z + h0),
                (u + r1 * math.cos(t1), v + r1 * math.sin(t1), z + h1),
                (u + r1 * math.cos(t0), v + r1 * math.sin(t0), z + h1),
            ]
            p.polygon([f.at(*q) for q in quad], shade(colour, tone))


def _pl_hoop(p: Painter, f: Frame, centre: Vec, r: float, colour: RGB, wide: float = 0.08) -> None:
    """A band round an upright body `r` round, on the side facing the viewer."""
    u, v, z = centre
    turns = np.linspace(math.radians(-135), math.radians(45), 14)
    _line3(p, f, [(u + r * math.cos(t), v + r * math.sin(t), z) for t in turns], wide, colour)


def _pl_pipe(
    p: Painter, f: Frame, points: list[Vec], r: float, colour: RGB, lagged: bool = False
) -> None:
    """A pipe `r` round along `points`, shaded under and lit along its top, lagged in aluminium
    cladding with bands round it if `lagged`."""
    _line3(p, f, points, 2 * r, shade(colour, 0.7))
    _line3(p, f, [(u, v, z + r * 0.35) for u, v, z in points], r * 1.1, shade(colour, 0.92))
    _line3(p, f, [(u, v, z + r * 0.7) for u, v, z in points], r * 0.45, shade(colour, 1.12))
    if not lagged:
        return
    for a, b in pairwise(points):
        length = math.dist(a, b)
        for k in range(1, int(length / 1.0)):
            t = k / length
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length, (b[2] - a[2]) / length)
            side = _unit((-d[1], d[0], 0.0)) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
            _rod3(
                p,
                f,
                (q[0] - side[0] * r, q[1] - side[1] * r, q[2] - r * 0.2),
                (q[0] + side[0] * r, q[1] + side[1] * r, q[2] + r * 0.2),
                0.05,
                shade(colour, 0.66),
            )


def _pl_rail(p: Painter, f: Frame, a: Vec, b: Vec, colour: RGB, post: float = 1.5) -> None:
    """A handrail on the deck from `a` to `b`: posts, a top rail 1.05 m up, a knee rail and a toe
    board."""
    length = math.dist(a, b)
    count = max(1, round(length / post))
    for k in range(count + 1):
        t = k / count
        q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
        _rod3(p, f, q, (q[0], q[1], q[2] + 1.05), 0.06, colour)
    for h, wide in ((1.05, 0.07), (0.55, 0.05), (0.08, 0.1)):
        _rod3(p, f, (a[0], a[1], a[2] + h), (b[0], b[1], b[2] + h), wide, colour)


def _pl_deck(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], z: float
) -> None:
    """A see-through floor of steel grating over `u` and `v`, `z` up, darkening what is under
    it."""
    (u0, u1), (v0, v1) = u, v
    p.glaze([f.at(u0, v0, z), f.at(u1, v0, z), f.at(u1, v1, z), f.at(u0, v1, z)], PL_GRATING, 0.38)
    for vv in np.arange(v0 + 0.45, v1 - 0.1, 0.55):
        _rod3(p, f, (u0, vv, z), (u1, vv, z), 0.05, shade(PL_TEAL, 0.62))


# Steelwork, vessels and silos.


class PlVessel:
    """A stainless vessel standing at (u, v), `r` round, its shell from `z0` to `z1` under a
    dished head, with an agitator's motor on it if `motor`."""

    def __init__(
        self,
        u: float,
        v: float,
        r: float,
        z0: float,
        z1: float,
        motor: bool = True,
        jacket: bool = True,
        colour: RGB = PL_STAINLESS,
    ) -> None:
        self.u, self.v, self.r, self.z0, self.z1 = u, v, r, z0, z1
        self.motor, self.jacket, self.colour = motor, jacket, colour

    def slice(self, p: Painter, f: Frame, za: float, zb: float) -> None:
        """The part of the vessel from `za` up to `zb`, its head and motor if `zb` is past it."""
        u, v, r, c = self.u, self.v, self.r, self.colour
        lo, hi = max(za, self.z0), min(zb, self.z1)
        if za <= self.z0 < zb:
            _pl_revolve(
                p, f, (u, v, self.z0 - 0.5 * r), [(0, 0.15), (0.2 * r, 0.7 * r), (0.5 * r, r)], c
            )
            for t in (-2.4, -0.8, 0.8):
                leg = (u + 0.8 * r * math.cos(t), v + 0.8 * r * math.sin(t))
                _rod3(p, f, (*leg, max(0.0, za)), (*leg, self.z0 + 0.3), 0.14, shade(c, 0.6))
        if hi > lo:
            _pl_revolve(p, f, (u, v, lo), [(0, r), (hi - lo, r)], c, sheen=0.3)
            jacket_top = self.z0 + (self.z1 - self.z0) * 0.62
            z = self.z0 + 1.2
            while z < self.z1 - 0.3:
                if lo <= z <= hi:
                    _pl_hoop(p, f, (u, v, z), r * 1.01, shade(c, 0.8), 0.06)
                z += 1.6
            if self.jacket and lo <= jacket_top <= hi:
                _pl_hoop(p, f, (u, v, jacket_top), r * 1.03, shade(c, 0.66), 0.12)
        if za < self.z1 <= zb:
            head = 0.45 * r
            _pl_revolve(
                p,
                f,
                (u, v, self.z1),
                [
                    (0, r),
                    (0.4 * head, 0.93 * r),
                    (0.75 * head, 0.72 * r),
                    (head, 0.35 * r),
                    (head, 0),
                ],
                c,
                sheen=0.2,
            )
            _pl_revolve(
                p,
                f,
                (u - 0.45 * r, v - 0.2 * r, self.z1 + 0.25 * head),
                [(0, 0.22), (0.5, 0.22), (0.5, 0.3), (0.6, 0.3), (0.6, 0)],
                c,
                steps=10,
            )
            if self.motor:
                top = self.z1 + head
                _pl_box(p, f, (u - 0.4, u + 0.4), (v - 0.4, v + 0.4), (top, top + 0.5), PL_MOTOR)
                _pl_revolve(
                    p,
                    f,
                    (u, v, top + 0.5),
                    [(0, 0.3), (0.85, 0.3), (0.85, 0.24), (0.95, 0.24), (0.95, 0)],
                    PL_MOTOR,
                    steps=12,
                    sheen=0.1,
                )


def _pl_rig(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    levels: tuple[float, ...],
    inside: Callable[[float, float], None],
    stair: str | None = None,
) -> None:
    """An open frame of teal steelwork over `u` and `v` with grating floors at `levels` (the
    first the ground), braced across its back and side, handrails round its floors, and a stair
    climbing its lit or shaded side if `stair` names it; `inside(za, zb)` draws what stands in it
    between two floors, bottom up, so each floor covers what is under it."""
    (u0, u1), (v0, v1) = u, v
    col, w = PL_TEAL, 0.3
    dim = shade(col, 0.72)
    top = levels[-1]
    for cu, cv in ((u0, v1), (u0, v0), (u1, v1)):
        _pl_post(p, f, cu, cv, 0, top, w, col)
    for za, zb in pairwise(levels):
        _rod3(p, f, (u0, v1, za), (u1, v1, zb), 0.12, dim)
        _rod3(p, f, (u1, v1, za), (u0, v1, zb), 0.12, dim)
        _rod3(p, f, (u0, v0, za), (u0, v1, zb), 0.12, shade(col, 0.8))
    bounds = [*levels, math.inf]
    for k, z in enumerate(levels):
        if z > 0:
            _pl_deck(p, f, u, v, z)
            _pl_box(p, f, (u0, u1), (v1 - 0.12, v1 + 0.12), (z - 0.4, z), col, col, None)
            _pl_box(p, f, (u0 - 0.12, u0 + 0.12), (v0, v1), (z - 0.4, z), col, col, None)
            if z == top:
                _pl_rail(p, f, (u0, v1, z), (u1, v1, z), col)
                _pl_rail(p, f, (u0, v0, z), (u0, v1, z), col)
        inside(z, bounds[k + 1])
    _pl_post(p, f, u1, v0, 0, top, w, col)
    for za, zb in pairwise(levels):
        _rod3(p, f, (u1, v0, za), (u1, v1, zb), 0.12, shade(col, 0.85))
    for z in levels[1:]:
        _pl_box(p, f, (u0, u1), (v0 - 0.12, v0 + 0.12), (z - 0.4, z), col, col, None)
        _pl_box(p, f, (u1 - 0.12, u1 + 0.12), (v0, v1), (z - 0.4, z), col, col, None)
        _pl_rail(p, f, (u0, v0, z), (u1, v0, z), shade(col, 1.15))
        _pl_rail(p, f, (u1, v0, z), (u1, v1, z), shade(col, 1.15))
    if stair == "lit":
        _pl_stair(p, f, lambda a, s, h: (a, v0 - s, h), (u0 + 0.6, u1 - 0.6), levels)
    elif stair == "side":
        _pl_stair(p, f, lambda a, s, h: (u1 + s, v1 - a + v0, h), (v0 + 0.6, v1 - 0.6), levels)


def _pl_stair(
    p: Painter, f: Frame, at: Local, span: tuple[float, float], levels: tuple[float, ...]
) -> None:
    """A steel stair outside a frame, local metres `at` (`a` along the side, `s` out of it, `h`
    up), climbing to each of `levels` in flights turning back at landings."""
    col = PL_TEAL
    a0, a1 = span
    ends = (a0, a1)
    for k, (za, zb) in enumerate(pairwise(levels)):
        start, end = ends[k % 2], ends[(k + 1) % 2]
        steps = max(2, round((zb - za) / 0.45))
        for i in range(steps):
            t = (i + 0.5) / steps
            a, h = start + (end - start) * t, za + (zb - za) * t
            _rod3(p, f, at(a, 0.2, h), at(a, 1.0, h), 0.09, shade(col, 0.9))
        for s in (0.2, 1.0):
            _rod3(p, f, at(start, s, za), at(end, s, zb), 0.1, col)
        _rod3(p, f, at(start, 1.05, za + 1.0), at(end, 1.05, zb + 1.0), 0.06, shade(col, 1.15))
        land = (end - 0.7, end + 0.7)
        p.polygon(
            [
                f.at(*at(land[0], 0.1, zb)),
                f.at(*at(land[1], 0.1, zb)),
                f.at(*at(land[1], 1.1, zb)),
                f.at(*at(land[0], 1.1, zb)),
            ],
            shade(PL_GRATING, 1.6),
        )
        for a in (start, end):
            _rod3(p, f, at(a, 1.05, 0.0 if k == 0 else za), at(a, 1.05, zb + 1.0), 0.07, col)


def _pl_silo(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    skirt: float,
    tall: float,
    ladder: bool = False,
    weathered: float = 1.0,
) -> None:
    """A pellet silo of aluminium standing at (u, v), `r` round and `tall` high on a teal skirt of
    four legs `skirt` high, its cone hopper under it, stiffener rings round it, a low cone roof
    with a filter on it, and a caged ladder up its lit side if `ladder`; `weathered` a touch
    darker or lighter than new metal."""
    col, alu = PL_TEAL, shade(PL_ALUMINIUM, weathered)
    hop = min(2.8, skirt - 0.8)
    legs = [
        (t, (u + 0.82 * r * math.cos(t), v + 0.82 * r * math.sin(t)))
        for t in (math.radians(45), math.radians(135), math.radians(-135), math.radians(-45))
    ]
    for _, (lu, lv) in legs[:2]:
        _pl_post(p, f, lu, lv, 0, skirt, 0.26, shade(col, 0.85))
    _rod3(p, f, (*legs[0][1], 0.3), (*legs[1][1], skirt - 0.3), 0.08, shade(col, 0.7))
    _pl_revolve(p, f, (u, v, 0.9), [(0, 0.2), (skirt - hop - 0.9, 0.2)], shade(alu, 0.8), 8)
    _pl_box(p, f, (u - 0.3, u + 0.3), (v - 0.3, v + 0.3), (1.3, 1.7), PL_MOTOR)
    _pl_revolve(p, f, (u, v, skirt - hop), [(0, 0.3), (hop, r)], alu, sheen=0.15)
    for _, (lu, lv) in legs[2:]:
        _pl_post(p, f, lu, lv, 0, skirt, 0.26, col)
    _rod3(p, f, (*legs[2][1], 0.3), (*legs[3][1], skirt - 0.3), 0.08, shade(col, 0.9))
    _rod3(p, f, (*legs[3][1], 0.3), (*legs[2][1], skirt - 0.3), 0.08, shade(col, 0.9))
    _pl_hoop(p, f, (u, v, skirt), r * 1.02, shade(col, 0.9), 0.3)
    _pl_revolve(p, f, (u, v, skirt), [(0, r), (tall, r)], alu, sheen=0.22)
    _pl_revolve(
        p, f, (u, v, skirt), [(0, r * 1.005), (0.9, r * 1.005)], shade(alu, 0.86), sheen=0.1
    )
    _pl_revolve(
        p,
        f,
        (u, v, skirt + tall - 0.5),
        [(0, r * 1.005), (0.5, r * 1.005)],
        shade(alu, 0.93),
        sheen=0.1,
    )
    z = skirt + 2.2
    while z < skirt + tall - 0.5:
        _pl_hoop(p, f, (u, v, z), r * 1.015, shade(alu, 0.84), 0.07)
        z += 2.2
    roof = skirt + tall
    _pl_revolve(
        p,
        f,
        (u, v, roof),
        [(0, r * 1.02), (0.12, r * 1.02), (0.12 + 0.36 * r, 0.25), (0.12 + 0.36 * r, 0)],
        alu,
        sheen=0.1,
    )
    fu, fv = u - 0.35 * r, v + 0.15 * r
    _pl_box(
        p,
        f,
        (fu - 0.35, fu + 0.35),
        (fv - 0.35, fv + 0.35),
        (roof + 0.3, roof + 1.0),
        shade(alu, 0.95),
    )
    if ladder:
        t = math.radians(-112)
        lu, lv = u + (r + 0.25) * math.cos(t), v + (r + 0.25) * math.sin(t)
        for off in (-0.22, 0.22):
            _rod3(p, f, (lu + off, lv, skirt), (lu + off, lv, roof + 0.9), 0.05, shade(col, 1.1))
        for h in np.arange(skirt + 2.5, roof + 0.8, 0.9):
            _line3(
                p,
                f,
                [
                    (lu - 0.35, lv, h),
                    (lu - 0.3, lv - 0.45, h),
                    (lu + 0.3, lv - 0.45, h),
                    (lu + 0.35, lv, h),
                ],
                0.04,
                shade(col, 1.05),
            )


def _pl_catwalk(p: Painter, f: Frame, u: tuple[float, float], v: float, z: float) -> None:
    """A catwalk of grating 0.9 m wide along the tops of a row of silos, railed both sides."""
    u0, u1 = u
    _pl_rail(p, f, (u0, v + 0.45, z), (u1, v + 0.45, z), PL_TEAL)
    p.polygon(
        [
            f.at(u0, v - 0.45, z),
            f.at(u1, v - 0.45, z),
            f.at(u1, v + 0.45, z),
            f.at(u0, v + 0.45, z),
        ],
        shade(PL_GRATING, 1.5),
    )
    _pl_box(p, f, (u0, u1), (v - 0.5, v - 0.4), (z - 0.3, z), PL_TEAL, PL_TEAL, None)
    _pl_rail(p, f, (u0, v - 0.45, z), (u1, v - 0.45, z), shade(PL_TEAL, 1.15))


# The moulding shop.


def _pl_brick_panel(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A panel of brown brick between the concrete posts, its courses picked out."""
    _pane(p, face, s0, s1, z0, z1, PL_BRICK)
    z = z0 + 0.22
    k = 0
    while z < z1 - 0.05:
        _rod(p, face, (s0, z), (s1, z), 0.035, shade(PL_BRICK, 0.84 if k % 2 else 0.9))
        z += 0.22
        k += 1


def _pl_ribbon(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, rng: random.Random
) -> None:
    """A ribbon of steel windows painted white: small panes, a transom, the sky in the upper
    panes and here and there a hopper tilted open."""
    _pane(p, face, s0, s1, z0, z1, PL_SASH)
    _pane(p, face, s0 + 0.08, s1 - 0.08, z0 + 0.08, z1 - 0.08, PL_GLASS)
    a = face.at
    sky = shade(PL_GLASS, 1.6)
    span = s1 - s0
    for k in range(int(span / 2.4) + 1):
        c0 = s0 + 0.1 + k * 2.4
        c1 = min(s1 - 0.1, c0 + 1.5)
        if c1 > c0 + 0.3:
            p.polygon(
                [a(c0, z1 - 0.1), a(c1, z1 - 0.1), a(c0, z1 - 0.1 - (z1 - z0) * 0.6)],
                face.tone(sky),
            )
    transom = z0 + (z1 - z0) * 0.62
    _rod(p, face, (s0, transom), (s1, transom), 0.07, PL_SASH)
    s = s0 + 0.55
    while s < s1 - 0.2:
        _rod(p, face, (s, z0), (s, z1), 0.05, PL_SASH)
        if rng.random() < 0.12:
            _pane(p, face, s + 0.04, s + 0.5, transom + 0.05, z1 - 0.1, shade(PL_GLASS, 0.6), 0.1)
        s += 0.55


def _pl_shutter(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, open_to: float | None = None
) -> None:
    """A steel roller shutter in a concrete surround, rolled up to `open_to` if given, the dark
    shop showing under it."""
    _pane(p, face, s0 - 0.2, s1 + 0.2, z0, z1 + 0.25, PL_CONCRETE_DARK)
    _pane(p, face, s0, s1, z0, z1, PL_SHUTTER)
    bottom = z0 if open_to is None else open_to
    if open_to is not None:
        _pane(p, face, s0, s1, z0, open_to, PL_DARK)
        _pane(p, face, s0 + 0.2, s1 - 0.2, z0, z0 + 0.9, (54, 58, 62))
    z = bottom + 0.16
    while z < z1:
        _rod(p, face, (s0, z), (s1, z), 0.04, shade(PL_SHUTTER, 0.78))
        z += 0.16
    _pane(p, face, s0 - 0.25, s1 + 0.25, z1, z1 + 0.5, shade(PL_SHUTTER, 0.8), 0.15)


def _pl_hall(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    eave: float,
    rng: random.Random,
    *,
    rise: float = 1.4,
    bay: float = 5.0,
    clerestory: tuple[float, float] | None = None,
    doors: tuple[tuple[float, float, float | None], ...] = (),
    gable_door: bool = True,
    fans: tuple[float, ...] = (),
    spans: int = 1,
) -> tuple[Face, Face]:
    """The moulding and extrusion shop over `u` and `v`: a pale concrete frame with posts every
    `bay` metres, panels of brown brick under ribbons of steel windows, a shallow roof of grey
    sheeting `rise` high with rows of rooflights and a glazed clerestory from `clerestory[0]` to
    `clerestory[1]` along its ridge, roller shutters on its long wall at `doors` (s0, s1, how far
    rolled up) and one in its gable, and extract fans on its roof at `fans` along it; with
    `spans` above one, so many such roofs side by side over valley gutters. Returns its lit and
    gable faces."""
    (u0, u1), (v0, v1) = u, v
    length, depth = u1 - u0, v1 - v0
    edges = [v0 + k * depth / spans for k in range(spans + 1)]
    lit, gable = Face(f, u0, v0, True), Face(f, u1, v0, False)
    _face(p, f, [(u0, v0, 0), (u1, v0, 0), (u1, v0, eave), (u0, v0, eave)], PL_CONCRETE, 0.7)
    outline = [(u1, v0, 0.0), (u1, v1, 0.0)]
    for va, vb in reversed(list(pairwise(edges))):
        outline += [(u1, vb, eave), (u1, (va + vb) / 2, eave + rise)]
    _face(p, f, [*outline, (u1, v0, eave)], PL_CONCRETE, 0.7)
    posts = [u0 + k * length / round(length / bay) for k in range(round(length / bay) + 1)]
    for s0, s1 in pairwise([q - u0 for q in posts]):
        _pl_brick_panel(p, lit, s0 + 0.2, s1 - 0.2, 0.35, 2.6)
        _pl_ribbon(p, lit, s0 + 0.25, s1 - 0.25, 2.8, eave - 1.0, rng)
    gposts = [k * depth / round(depth / bay) for k in range(round(depth / bay) + 1)]
    for s0, s1 in pairwise(gposts):
        _pl_brick_panel(p, gable, s0 + 0.2, s1 - 0.2, 0.35, eave - 1.0)
    _pane(p, lit, 0, length, 0, 0.35, PL_CONCRETE_DARK)
    _pane(p, gable, 0, depth, 0, 0.35, PL_CONCRETE_DARK)
    for s in (q - u0 for q in posts):
        _pane(p, lit, max(0, s - 0.22), min(length, s + 0.22), 0, eave, PL_CONCRETE, 0.08, 1.04)
        _rod(
            p,
            lit,
            (min(length, s + 0.22), 0.3),
            (min(length, s + 0.22), eave),
            0.05,
            shade(PL_CONCRETE, 0.7),
            0.08,
        )
    for s in gposts:
        _pane(p, gable, max(0, s - 0.22), min(depth, s + 0.22), 0, eave, PL_CONCRETE, 0.08, 1.02)
    for k, (va, vb) in enumerate(pairwise(edges)):
        mid = (va + vb) / 2 - v0
        if gable_door and (k == 0 or spans > 1):
            _pl_shutter(p, gable, mid - 1.9, mid + 1.9, 0, 4.2, 1.6 if k == 0 else None)
            _ledge(p, gable, mid - 2.6, mid + 2.6, 4.95, 1.6, 0.22, PL_CONCRETE)
        louvre = [
            (mid - 0.9, eave + 0.2),
            (mid + 0.9, eave + 0.2),
            (mid + 0.9, eave + 0.6),
            (mid - 0.9, eave + 0.6),
        ]
        p.polygon([gable.at(s, z) for s, z in louvre], gable.tone(shade(PL_CONCRETE, 0.6)))
    for s0, s1, rolled in doors:
        _pl_shutter(p, lit, s0, s1, 1.2, 4.6, rolled)
    for s in (q - u0 for q in posts[1:-1:2]):
        _rod(p, lit, (s + 0.35, 0.2), (s + 0.35, eave - 0.1), 0.1, (120, 124, 126), 0.12)
    for k in reversed(range(spans)):
        eaves = (0.4 if k == 0 else 0.0, 0.4 if k == spans - 1 else 0.0)
        _pl_roof(
            p,
            f,
            u,
            (edges[k], edges[k + 1]),
            eave,
            rise,
            clerestory,
            fans if k == 0 else (),
            rng,
            eaves,
        )
    return lit, gable


def _pl_roof(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    eave: float,
    rise: float,
    clerestory: tuple[float, float] | None,
    fans: tuple[float, ...],
    rng: random.Random,
    eaves: tuple[float, float] = (0.4, 0.4),
) -> None:
    """The shallow roof of the shop: corrugated sheeting with rooflights, overhanging its front
    and back walls `eaves` metres on a thin fascia (none where it meets the next span in a valley
    gutter), a glazed clerestory along its ridge and mushroom fans on it."""
    (u0, u1), (v0, v1) = u, v
    vm = (v0 + v1) / 2
    top = eave + rise
    over, over_back = eaves
    drop, drop_back = rise * over / (vm - v0), rise * over_back / (v1 - vm)
    e0, e1 = u0 - 0.3, u1 + 0.3
    back = [
        (e0, vm, top),
        (e1, vm, top),
        (e1, v1 + over_back, eave - drop_back),
        (e0, v1 + over_back, eave - drop_back),
    ]
    front = [
        (e0, v0 - over, eave - drop),
        (e1, v0 - over, eave - drop),
        (e1, vm, top),
        (e0, vm, top),
    ]
    _face(p, f, back, PL_SHEETING, 0.7)
    _face(p, f, front, PL_SHEETING, 0.7)

    def on_front(a: float, t: float) -> Vec:
        return (a, v0 - over + (vm - v0 + over) * t, eave - drop + (top - eave + drop) * t)

    def on_back(a: float, t: float) -> Vec:
        return (a, vm + (v1 + over_back - vm) * t, top - (top - eave + drop_back) * t)

    a = e0 + 0.3
    while a < e1:
        _rod3(p, f, on_front(a, 0.02), on_front(a, 0.98), 0.05, shade(PL_SHEETING, 0.84))
        _rod3(p, f, on_back(a, 0.02), on_back(a, 0.98), 0.05, shade(PL_SHEETING, 0.9))
        a += 0.55
    a = u0 + 2.0
    while a < u1 - 2.5:
        light = [
            on_front(a, 0.2),
            on_front(a + 1.1, 0.2),
            on_front(a + 1.1, 0.62),
            on_front(a, 0.62),
        ]
        p.polygon([f.at(*q) for q in light], shade(PL_ROOFLIGHT, 0.98 + rng.uniform(-0.04, 0.04)))
        a += 5.0
    _face(
        p,
        f,
        [
            (e1, v0 - over, eave - drop),
            (e1, vm, top),
            (e1, v1 + over_back, eave - drop_back),
            (e1, v1 + over_back, eave - drop_back - 0.25),
            (e1, vm, top - 0.25),
            (e1, v0 - over, eave - drop - 0.25),
        ],
        shade(PL_CONCRETE, 0.9),
    )
    if over > 0:
        _face(
            p,
            f,
            [
                (e0, v0 - over, eave - drop),
                (e1, v0 - over, eave - drop),
                (e1, v0 - over, eave - drop - 0.28),
                (e0, v0 - over, eave - drop - 0.28),
            ],
            PL_CONCRETE,
        )
    if clerestory is not None:
        c0, c1 = clerestory
        half, high = min(1.6, (vm - v0) * 0.3), 1.3
        foot = top - rise * half / (vm - v0)
        a_ = (c0, vm - half, foot)
        b_ = (c1, vm - half, foot)
        face = [a_, b_, (c1, vm - half, foot + high), (c0, vm - half, foot + high)]
        _face(p, f, face, PL_SASH, 0.6)
        glass = [
            (c0 + 0.1, vm - half, foot + 0.12),
            (c1 - 0.1, vm - half, foot + 0.12),
            (c1 - 0.1, vm - half, foot + high - 0.15),
            (c0 + 0.1, vm - half, foot + high - 0.15),
        ]
        _flat(p, f, glass, shade(PL_GLASS, 1.15))
        g = c0 + 0.6
        while g < c1 - 0.2:
            _rod3(p, f, (g, vm - half, foot), (g, vm - half, foot + high), 0.06, PL_SASH)
            g += 0.6
        _face(
            p,
            f,
            [
                (c1, vm - half, foot),
                (c1, vm, top),
                (c1, vm + half, foot),
                (c1, vm + half, foot + high),
                (c1, vm - half, foot + high),
            ],
            PL_SASH,
            0.6,
        )
        cap = foot + high
        _face(
            p,
            f,
            [
                (c0 - 0.2, vm - half - 0.3, cap),
                (c1 + 0.2, vm - half - 0.3, cap),
                (c1 + 0.2, vm + half + 0.3, cap),
                (c0 - 0.2, vm + half + 0.3, cap),
            ],
            shade(PL_SHEETING, 0.95),
            0.7,
        )
        _face(
            p,
            f,
            [
                (c0 - 0.2, vm - half - 0.3, cap),
                (c1 + 0.2, vm - half - 0.3, cap),
                (c1 + 0.2, vm - half - 0.3, cap - 0.2),
                (c0 - 0.2, vm - half - 0.3, cap - 0.2),
            ],
            PL_CONCRETE,
        )
    for a in fans:
        q = on_front(a, 0.45)
        _pl_revolve(
            p,
            f,
            q,
            [(0, 0.3), (0.6, 0.3), (0.6, 0.6), (0.75, 0.6), (0.95, 0.2), (0.95, 0)],
            PL_ALUMINIUM,
            steps=12,
            sheen=0.1,
        )


def _pl_dock(
    p: Painter, f: Frame, u: tuple[float, float], v0: float, out: float, high: float = 1.2
) -> None:
    """A loading dock of concrete along the lit wall at `v0` from `u[0]` to `u[1]`, `out` metres
    out and `high` up, with rubber bumpers on its face and steps at its end."""
    u0, u1 = u
    _pl_box(p, f, (u0, u1), (v0 - out, v0), (0, high), PL_CONCRETE, shade(PL_CONCRETE, 1.04))
    _rod3(
        p,
        f,
        (u0, v0 - out, high - 0.05),
        (u1, v0 - out, high - 0.05),
        0.12,
        shade(PL_CONCRETE, 0.7),
    )
    a = u0 + 1.0
    while a < u1 - 0.5:
        _pl_box(p, f, (a - 0.2, a + 0.2), (v0 - out - 0.15, v0 - out), (0.35, 1.0), PL_RUBBER)
        a += 2.5
    for k in range(4):
        h = high * (k + 1) / 4
        _pl_box(
            p,
            f,
            (u1, u1 + 1.2 - k * 0.3),
            (v0 - out + 0.3, v0 - out + 1.4),
            (0, h),
            PL_CONCRETE_DARK,
            shade(PL_CONCRETE, 0.98),
            0.7,
        )


# The modernist office.


def _pl_office(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    floors: int,
    rng: random.Random,
    *,
    entrance: float = 0.5,
    stair: bool = False,
) -> None:
    """An office of the fifties over `u` and `v`, `floors` storeys of white render under a thin
    flat roof slab: ribbon windows on every floor over teal spandrels, a glazed entrance under a
    thin canopy `entrance` of the way along its lit wall, a plant room on its roof and, if
    `stair`, a stair tower glazed full height standing out from its far end."""
    (u0, u1), (v0, v1) = u, v
    storey = 3.3
    high = floors * storey + 0.5
    if stair:
        sv0, out = v0 + 1.2, 2.8
        _pl_box(p, f, (u0 - out, u0), (sv0, sv0 + 3.0), (0, high + 1.2), PL_RENDER, None, 0.7)
        front = Face(f, u0 - out, sv0, True)
        _pane(p, front, 0.4, 2.4, 0.6, high + 0.6, PL_SASH, 0.02)
        _pane(p, front, 0.52, 2.28, 0.7, high + 0.5, shade(PL_GLASS, 1.25), 0.02)
        z = 1.2
        while z < high:
            _rod(p, front, (0.52, z), (2.28, z), 0.05, PL_SASH, 0.03)
            z += 0.55
        _pl_box(
            p,
            f,
            (u0 - out - 0.2, u0 + 0.2),
            (sv0 - 0.2, sv0 + 3.2),
            (high + 1.2, high + 1.45),
            PL_CONCRETE,
            PL_CHIPPINGS,
            0.7,
        )
    _pl_box(p, f, u, v, (0, high), PL_RENDER, None, 0.7)
    lit, side = Face(f, u0, v0, True), Face(f, u1, v0, False)
    length, depth = u1 - u0, v1 - v0
    _pane(p, lit, 0, length, 0, 0.45, PL_CONCRETE_DARK)
    _pane(p, side, 0, depth, 0, 0.45, PL_CONCRETE_DARK)
    for k in range(floors):
        z = 0.5 + k * storey
        for face, span in ((lit, length), (side, depth)):
            _pane(p, face, 0.5, span - 0.5, z + 0.15, z + 0.95, PL_TEAL, 0.02, 0.96)
            _pl_ribbon(p, face, 0.5, span - 0.5, z + 1.0, z + 2.75, rng)
            _ledge(p, face, 0.3, span - 0.3, z + 1.0, 0.12, 0.08, PL_CONCRETE)
    door = entrance * length
    _pane(p, lit, door - 1.4, door + 1.4, 0.0, 2.6, PL_SASH, 0.02)
    _pane(p, lit, door - 1.25, door + 1.25, 0.1, 2.45, shade(PL_GLASS, 1.15), 0.02)
    _rod(p, lit, (door, 0.1), (door, 2.45), 0.08, PL_SASH, 0.03)
    _pl_box(
        p,
        f,
        (u0 + door - 2.2, u0 + door + 2.2),
        (v0 - 2.4, v0),
        (3.0, 3.25),
        PL_CONCRETE,
        shade(PL_CONCRETE, 1.05),
        0.7,
    )
    for a in (u0 + door - 1.9, u0 + door + 1.9):
        _rod3(p, f, (a, v0 - 2.1, 0), (a, v0 - 2.1, 3.0), 0.12, PL_SASH)
    _pl_box(
        p,
        f,
        (u0 if stair else u0 - 0.4, u1 + 0.4),
        (v0 - 0.4, v1 + 0.4),
        (high, high + 0.3),
        PL_CONCRETE,
        PL_CHIPPINGS,
        0.7,
    )
    _pl_box(
        p,
        f,
        (u0 + length * 0.55, u0 + length * 0.8),
        (v0 + depth * 0.4, v1 - 0.8),
        (high + 0.3, high + 2.1),
        PL_RENDER,
        PL_CONCRETE_DARK,
        0.7,
    )


def _pl_door(p: Painter, face: Face, s: float) -> None:
    """A glazed door of the fifties `s` along a wall, in a white frame."""
    _pane(p, face, s - 0.55, s + 0.55, 0.0, 2.3, PL_SASH, 0.02)
    _pane(p, face, s - 0.45, s + 0.45, 0.05, 2.2, shade(PL_GLASS, 1.1), 0.02)
    _rod(p, face, (s - 0.4, 1.0), (s + 0.4, 1.0), 0.06, PL_SASH, 0.03)


# Goods: the product at its true size.


def _pl_pallet(p: Painter, f: Frame, u: float, v: float, z: float = 0.0) -> None:
    """A wooden pallet 1.2 by 1.0 m on the ground at (u, v)."""
    _pl_box(
        p,
        f,
        (u - 0.6, u + 0.6),
        (v - 0.5, v + 0.5),
        (z, z + 0.15),
        PL_PALLET,
        shade(PL_PALLET, 1.08),
        0.7,
    )


def _pl_octabin(p: Painter, f: Frame, u: float, v: float, pellets: RGB, z: float = 0.0) -> None:
    """An octabin of cardboard on a pallet at (u, v), a metre high, open at the top on a heap of
    `pellets`."""
    _pl_pallet(p, f, u, v, z)
    _pl_revolve(p, f, (u, v, z + 0.15), [(0, 0.58), (1.0, 0.58)], PL_CARD, steps=8)
    _pl_hoop(p, f, (u, v, z + 0.6), 0.59, shade(PL_CARD, 0.82), 0.05)
    _pl_revolve(p, f, (u, v, z + 1.13), [(0, 0.56), (0.0, 0.56), (0.14, 0.0)], pellets, steps=8)


def _pl_sacks(p: Painter, f: Frame, u: float, v: float, band: RGB, layers: int = 5) -> None:
    """Sacks of pellets stacked `layers` high on a pallet at (u, v), white paper printed with a
    band of `band`."""
    _pl_pallet(p, f, u, v)
    top = 0.15 + 0.2 * layers
    _pl_box(
        p,
        f,
        (u - 0.58, u + 0.58),
        (v - 0.48, v + 0.48),
        (0.15, top),
        PL_SACK,
        shade(PL_SACK, 1.03),
        0.78,
    )
    for k in range(layers):
        z = 0.15 + 0.2 * k
        _rod3(p, f, (u - 0.58, v - 0.49, z), (u + 0.58, v - 0.49, z), 0.04, shade(PL_SACK, 0.8))
        _rod3(p, f, (u + 0.59, v - 0.48, z), (u + 0.59, v + 0.48, z), 0.04, shade(PL_SACK, 0.7))
        _rod3(p, f, (u - 0.3, v - 0.5, z + 0.1), (u + 0.3, v - 0.5, z + 0.1), 0.06, band)


def _pl_crates(
    p: Painter, f: Frame, u: float, v: float, colour: RGB, high: int = 5, z: float = 0.0
) -> None:
    """A stack of moulded crates `high` deep in `colour` at (u, v), 0.6 by 0.4 m each."""
    for k in range(high):
        h = z + 0.3 * k
        _pl_box(
            p,
            f,
            (u - 0.3, u + 0.3),
            (v - 0.2, v + 0.2),
            (h, h + 0.29),
            colour,
            shade(colour, 1.1),
            0.75,
        )
        _rod3(
            p,
            f,
            (u - 0.12, v - 0.21, h + 0.2),
            (u + 0.12, v - 0.21, h + 0.2),
            0.05,
            shade(colour, 0.55),
        )


def _pl_buckets(p: Painter, f: Frame, u: float, v: float, colour: RGB, high: float = 1.3) -> None:
    """A tall stack of buckets of `colour` nested one in the next at (u, v)."""
    _pl_revolve(
        p,
        f,
        (u, v, 0),
        [(0, 0.15), (high - 0.3, 0.17), (high - 0.3, 0.17), (high, 0.2), (high, 0)],
        colour,
        steps=10,
        sheen=0.1,
    )
    for h in np.arange(0.15, high - 0.25, 0.12):
        _pl_hoop(p, f, (u, v, h), 0.16 + 0.02 * h / high, shade(colour, 0.78), 0.03)


def _pl_goods(
    p: Painter, f: Frame, spots: list[tuple[float, float, str, int]], rng: random.Random
) -> None:
    """The product set out on the ground, back to front: at each (u, v) an octabin, sacks, a
    stack of crates or buckets ("bin", "sack", "crate", "bucket") of the `k`th product colour."""
    colours = (PL_RED, PL_YELLOW, PL_BLUE, PL_GREEN, PL_WHITE)
    for u, v, kind, k in sorted(spots, key=lambda s: s[0] - s[1]):
        colour = colours[k % len(colours)]
        if kind == "bin":
            _pl_octabin(p, f, u, v, colour)
        elif kind == "sack":
            _pl_sacks(p, f, u, v, colour, rng.choice((4, 5, 6)))
        elif kind == "crate":
            _pl_crates(p, f, u, v, colour, rng.choice((4, 5, 6)))
        else:
            _pl_buckets(p, f, u, v, colour)


# People and machines.


def _pl_worker(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    legs: RGB | None = None,
    cap: RGB | None = None,
    z: float = 0.0,
) -> None:
    """Someone 1.75 m tall standing at (u, v), `z` up, in a works coat or overalls."""
    x, y = f.at(u, v, z)
    legs = legs or shade(coat, 0.8)
    p.blob(x - 0.35 * M, y - 0.1 * M, x + 0.45 * M, y + 0.12 * M, PL_SHADOW, 80)
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.85 * M), 0.17 * M, shade(legs, 0.85))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.85 * M), 0.17 * M, shade(legs, 0.7))
    body = [(-0.25, 0.78), (0.25, 0.78), (0.22, 1.46), (-0.22, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], coat)
    dark = [(0.06, 0.78), (0.25, 0.78), (0.22, 1.46), (0.06, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(coat, 0.78))
    p.blob(x - 0.13 * M, y - 1.74 * M, x + 0.13 * M, y - 1.44 * M, PL_SKIN)
    hat = cap or (70, 52, 40)
    p.blob(x - 0.14 * M, y - 1.78 * M, x + 0.14 * M, y - 1.62 * M, hat)


def _pl_wheel(p: Painter, f: Frame, at: Local, a: float, s: float, r: float, hub: RGB) -> None:
    """A road wheel `r` round on its side `s` across: a black tyre and a painted hub."""
    ea = _unit(_minus(at(1, s, 0), at(0, s, 0)))
    c = at(a, s, r)
    _flat(p, f, _round(c, ea, (0.0, 0.0, 1.0), r, 16), PL_RUBBER, 0.8)
    _flat(p, f, _round(c, ea, (0.0, 0.0, 1.0), r * 0.55, 12), hub)
    _flat(p, f, _round(c, ea, (0.0, 0.0, 1.0), r * 0.2, 8), shade(hub, 0.6))


def _pl_lorry(p: Painter, f: Frame, at: Local, load: Callable[[Local], None]) -> None:
    """A flatbed lorry of the fifties heading `a` along local metres `at`, its near side turned to
    the viewer: a bonneted cab in deep green with a cream roof, a timber bed with low dropsides
    and `load` on it."""
    cab, cream = PL_CAB, (226, 216, 190)
    for a in (-2.0, -1.2, 2.3):
        _pl_wheel(p, f, at, a, -1.0, 0.46, shade(cab, 0.6))
    _block(p, f, at, (-3.6, 3.2), (-0.5, 0.5), (0.45, 0.8), PL_DARK, None, 0.7)
    _block(p, f, at, (-3.8, 0.9), (-1.15, 1.15), (0.8, 1.05), (150, 116, 80), (176, 140, 98), 0.7)
    for s in (-1.12, 1.12):
        _block(
            p,
            f,
            at,
            (-3.8, 0.9),
            (s - 0.04, s + 0.04),
            (1.05, 1.4),
            (120, 92, 64),
            (140, 108, 74),
            0.7,
        )
    load(at)
    _block(p, f, at, (1.0, 2.45), (-1.1, 1.1), (0.8, 2.5), cab, cream, 0.7)
    _flat(
        p,
        f,
        [at(2.46, -0.95, 1.75), at(2.46, 0.95, 1.75), at(2.46, 0.95, 2.35), at(2.46, -0.95, 2.35)],
        (120, 150, 172),
    )
    _flat(
        p,
        f,
        [at(1.2, 1.11, 1.75), at(2.2, 1.11, 1.75), at(2.2, 1.11, 2.35), at(1.2, 1.11, 2.35)],
        (100, 128, 150),
    )
    _block(p, f, at, (2.45, 3.7), (-0.65, 0.65), (0.8, 1.85), cab, shade(cab, 1.12), 0.7)
    _flat(
        p,
        f,
        [at(3.71, -0.45, 1.0), at(3.71, 0.45, 1.0), at(3.71, 0.45, 1.75), at(3.71, -0.45, 1.75)],
        (200, 204, 206),
    )
    for s in (-0.9, 0.9):
        _block(
            p,
            f,
            at,
            (1.95, 2.9),
            (s - 0.28, s + 0.28),
            (0.95, 1.3),
            shade(cab, 0.85),
            shade(cab, 1.05),
            0.7,
        )
    _rod3(p, f, at(3.72, 0.62, 1.55), at(3.72, 0.62, 1.56), 0.18, (246, 238, 200))
    for a in (-2.0, -1.2, 2.3):
        _pl_wheel(p, f, at, a, 1.16, 0.46, shade(cab, 0.9))


def _pl_car(p: Painter, f: Frame, at: Local, paint: RGB) -> None:
    """A saloon car of the fifties parked heading `a` along local metres `at`: a body in `paint`
    under a cream roof, windows all round and chrome bumpers."""
    cream, glass = (232, 224, 200), (96, 120, 140)
    for a in (-1.35, 1.35):
        _pl_wheel(p, f, at, a, -0.8, 0.32, (200, 200, 196))
    _block(p, f, at, (-2.1, 2.1), (-0.82, 0.82), (0.3, 0.86), paint, shade(paint, 1.12), 0.7)
    _block(p, f, at, (-1.0, 0.8), (-0.72, 0.72), (0.86, 1.4), paint, cream, 0.7)
    for a0, a1 in ((-0.92, -0.08), (0.0, 0.72)):
        _flat(
            p,
            f,
            [at(a0, 0.73, 0.94), at(a1, 0.73, 0.94), at(a1, 0.73, 1.32), at(a0, 0.73, 1.32)],
            glass,
        )
    _flat(
        p,
        f,
        [at(0.81, -0.62, 0.92), at(0.81, 0.62, 0.92), at(0.81, 0.62, 1.34), at(0.81, -0.62, 1.34)],
        shade(glass, 1.2),
    )
    for a in (-2.14, 2.14):
        _rod3(p, f, at(a, -0.8, 0.42), at(a, 0.8, 0.42), 0.1, (214, 216, 218))
    for a in (-1.35, 1.35):
        _pl_wheel(p, f, at, a, 0.83, 0.32, (200, 200, 196))


def _pl_forklift(p: Painter, f: Frame, at: Local, pellets: RGB | None) -> None:
    """A fork-lift truck heading `a` along local metres `at`: an ochre body and counterweight, a
    seated driver under an overhead guard, its mast and forks raised a little with an octabin of
    `pellets` on them if given."""
    body = PL_FORKLIFT
    _pl_wheel(p, f, at, -0.7, -0.5, 0.3, PL_DARK)
    _pl_wheel(p, f, at, 0.7, -0.5, 0.33, PL_DARK)
    _block(p, f, at, (-1.1, 0.9), (-0.55, 0.55), (0.2, 1.05), body, shade(body, 1.1), 0.7)
    _block(
        p, f, at, (-1.3, -0.8), (-0.55, 0.55), (0.3, 1.25), shade(body, 0.8), shade(body, 0.95), 0.7
    )
    x, y = f.at(*at(-0.25, 0.0, 1.05))
    p.polygon(
        [
            (x - 0.22 * M, y),
            (x + 0.22 * M, y),
            (x + 0.2 * M, y - 0.6 * M),
            (x - 0.2 * M, y - 0.6 * M),
        ],
        PL_OVERALLS,
    )
    p.blob(x - 0.13 * M, y - 0.9 * M, x + 0.13 * M, y - 0.6 * M, PL_SKIN)
    p.blob(x - 0.14 * M, y - 0.95 * M, x + 0.14 * M, y - 0.8 * M, (60, 60, 64))
    for s in (-0.5, 0.5):
        _rod3(p, f, at(-0.9, s, 1.05), at(-0.9, s, 2.1), 0.07, PL_DARK)
        _rod3(p, f, at(0.55, s, 1.05), at(0.55, s, 2.1), 0.07, PL_DARK)
    _block(p, f, at, (-0.95, 0.6), (-0.55, 0.55), (2.1, 2.16), PL_DARK, PL_DARK, None)
    lift = 0.45
    for s in (-0.3, 0.3):
        _rod3(p, f, at(1.0, s, 0.1), at(1.0, s, 2.4), 0.1, shade(PL_DARK, 1.5))
        _rod3(p, f, at(1.0, s, lift), at(2.1, s, lift), 0.08, shade(PL_DARK, 1.8))
    if pellets is not None:
        c = at(1.65, 0.0, lift + 0.02)
        _pl_octabin(p, f, c[0], c[1], pellets, c[2])
    _pl_wheel(p, f, at, -0.7, 0.56, 0.3, PL_DARK)
    _pl_wheel(p, f, at, 0.7, 0.56, 0.33, shade(body, 0.8))


# Big pieces: loop reactors, flares, pipe bridges and tank wagons.


class PlLeg:
    """One upright leg of a loop reactor, a jacketed stainless pipe `r` round at (u, v) from `z0`
    to `z1`, turning over at its top into the next leg `over` metres along u, and under at its
    foot into the one `under` metres along, with the loop's pump under it if `pump`."""

    def __init__(
        self,
        u: float,
        v: float,
        r: float,
        z0: float,
        z1: float,
        over: float,
        under: float,
        pump: bool = False,
    ) -> None:
        self.u, self.v, self.r, self.z0, self.z1 = u, v, r, z0, z1
        self.over, self.under, self.pump = over, under, pump

    def slice(self, p: Painter, f: Frame, za: float, zb: float) -> None:
        u, v, r = self.u, self.v, self.r
        lo, hi = max(za, self.z0), min(zb, self.z1)
        if za <= self.z0 < zb:
            if self.under:
                half = self.under / 2
                bend = [
                    (u + half - half * math.cos(t), v, self.z0 - half * math.sin(t))
                    for t in np.linspace(0, math.pi, 9)
                ]
                _pl_pipe(p, f, bend, r, PL_STAINLESS)
            if self.pump:
                _pl_box(p, f, (u - 0.6, u + 0.6), (v - 0.5, v + 0.5), (0, 0.6), PL_CONCRETE_DARK)
                _pl_revolve(
                    p,
                    f,
                    (u, v, 0.6),
                    [(0, 0.45), (0.9, 0.45), (0.9, 0.2), (1.5, 0.2)],
                    PL_MOTOR,
                    steps=12,
                    sheen=0.1,
                )
        if hi > lo:
            _pl_revolve(
                p, f, (u, v, lo), [(0, r), (hi - lo, r)], PL_STAINLESS, steps=12, sheen=0.35
            )
            z = self.z0 + 1.5
            while z < self.z1:
                if lo <= z <= hi:
                    _pl_hoop(p, f, (u, v, z), r * 1.12, shade(PL_STAINLESS, 0.72), 0.1)
                z += 3.0
        if za < self.z1 <= zb and self.over:
            half = self.over / 2
            bend = [
                (u + half - half * math.cos(t), v, self.z1 + half * math.sin(t))
                for t in np.linspace(0, math.pi, 11)
            ]
            _pl_pipe(p, f, bend, r, PL_STAINLESS)


def _pl_flare(p: Painter, f: Frame, u: float, v: float, tall: float) -> None:
    """A flare stack on a lattice mast of teal steel tapering from 3.2 m to 1.2 m across, a
    platform at its head and a small flame burning off the gas at its tip."""
    col = PL_TEAL
    rings = np.linspace(0, tall, int(tall / 3.2) + 1)

    def corner(k: int, z: float) -> Vec:
        half = 1.6 - 1.0 * z / tall
        du, dv = ((-1, 1), (1, 1), (-1, -1), (1, -1))[k]
        return (u + du * half, v + dv * half, z)

    for k in (0, 1, 2):
        _rod3(p, f, corner(k, 0), corner(k, tall), 0.16, shade(col, 0.85))
    for za, zb in pairwise(rings):
        _rod3(p, f, corner(0, za), corner(1, zb), 0.07, shade(col, 0.7))
        _rod3(p, f, corner(0, za), corner(2, zb), 0.07, shade(col, 0.78))
    _pl_revolve(p, f, (u, v, 0), [(0, 0.35), (tall + 2.2, 0.3)], (70, 70, 74), steps=10, sheen=0.1)
    _pl_revolve(p, f, (u, v, tall + 2.2), [(0, 0.42), (0.6, 0.42), (0.6, 0.0)], (54, 50, 50), 10)
    _rod3(p, f, corner(3, 0), corner(3, tall), 0.16, col)
    for za, zb in pairwise(rings):
        _rod3(p, f, corner(2, za), corner(3, zb), 0.07, col)
        _rod3(p, f, corner(1, za), corner(3, zb), 0.07, shade(col, 0.9))
        for a, b in ((2, 3), (3, 1)):
            _rod3(p, f, corner(a, zb), corner(b, zb), 0.09, col)
    top = tall
    _pl_deck(p, f, (u - 1.3, u + 1.3), (v - 1.3, v + 1.3), top)
    _pl_rail(p, f, (u - 1.3, v - 1.3, top), (u + 1.3, v - 1.3, top), shade(col, 1.15), 0.9)
    _pl_rail(p, f, (u + 1.3, v - 1.3, top), (u + 1.3, v + 1.3, top), shade(col, 1.15), 0.9)
    x, y = f.at(u, v, tall + 2.9)
    p.soft([(x - 0.7 * M, y - 2.6 * M, x + 0.9 * M, y + 0.2 * M)], PL_FLAME, 0.9, 0.25)
    p.soft([(x - 0.35 * M, y - 1.5 * M, x + 0.45 * M, y + 0.1 * M)], (255, 236, 150), 0.95, 0.15)
    p.soft([(x - 0.4 * M, y - 4.6 * M, x + 1.6 * M, y - 2.4 * M)], (190, 186, 184), 0.25, 0.4)


def _pl_bridge(
    p: Painter,
    f: Frame,
    path: list[tuple[float, float]],
    z: float,
    pipes: tuple[tuple[float, RGB, bool], ...],
    span: float = 6.0,
) -> None:
    """A pipe bridge of teal portal frames every `span` metres along `path` (u, v) on the ground,
    `z` high, carrying `pipes` side by side (radius, colour, lagged), the back ones first."""
    col = PL_TEAL
    width = sum(2 * r + 0.25 for r, _, _ in pipes) + 0.3
    frames: list[tuple[Vec, Vec]] = []
    for (ua, va), (ub, vb) in pairwise(path):
        length = math.hypot(ub - ua, vb - va)
        du, dv = (ub - ua) / length, (vb - va) / length
        nu, nv = -dv, du
        for k in range(int(length / span) + 1):
            t = min(length, k * span)
            cu, cv = ua + du * t, va + dv * t
            frames.append(
                (
                    (cu + nu * width / 2, cv + nv * width / 2, 0),
                    (cu - nu * width / 2, cv - nv * width / 2, 0),
                )
            )
    for a, b in frames:
        far, near = (a, b) if a[0] - a[1] < b[0] - b[1] else (b, a)
        _pl_post(p, f, far[0], far[1], 0, z, 0.26, shade(col, 0.88))
        _pl_box(
            p,
            f,
            (min(a[0], b[0]) - 0.13, max(a[0], b[0]) + 0.13),
            (min(a[1], b[1]) - 0.13, max(a[1], b[1]) + 0.13),
            (z - 0.35, z),
            col,
            col,
            None,
        )
    (ua, va), (ub, vb) = path[0], path[1]
    length = math.hypot(ub - ua, vb - va)
    nu, nv = -(vb - va) / length, (ub - ua) / length
    offset = width / 2 - 0.15
    order = []
    for r, colour, lagged in pipes:
        offset -= r
        order.append((offset, r, colour, lagged))
        offset -= r + 0.25
    order.sort(key=lambda o: -(o[0] * nu - o[0] * nv))
    for o, r, colour, lagged in order:
        _pl_pipe(p, f, [(u + nu * o, v + nv * o, z + r) for u, v in path], r, colour, lagged)
    for a, b in frames:
        far, near = (a, b) if a[0] - a[1] < b[0] - b[1] else (b, a)
        _pl_post(p, f, near[0], near[1], 0, z, 0.26, col)


def _pl_tank_wagon(p: Painter, f: Frame, at: Local) -> None:
    """A tank wagon of feedstock 8.4 m over its buffers on local metres `at` along its road: a
    pale grey tank with an orange band along it, a dome and a ladder on a black underframe, four
    spoked wheels and buffers."""
    for a in (2.2, 6.2):
        _pl_wheel(p, f, at, a, -0.75, 0.48, (60, 58, 58))
    _block(p, f, at, (0.3, 8.1), (-1.0, 1.0), (0.8, 1.1), PL_DARK, (52, 50, 50), 0.7)
    for s in (-0.8, 0.8):
        for a0, a1 in ((-0.15, 0.3), (8.1, 8.55)):
            _block(p, f, at, (a0, a1), (s - 0.14, s + 0.14), (0.88, 1.08), (90, 90, 94), None, 0.7)
    _cylinder(
        p, f, at(0.7, 0, 2.3), at(7.7, 0, 2.3), 1.2, PL_TANK, cap=PL_TANK, steps=18, gloss=0.1
    )
    _rod3(p, f, at(0.75, 1.08, 2.45), at(7.65, 1.08, 2.45), 0.32, PL_TANK_BAND)
    for a in (1.6, 6.8):
        _rod3(p, f, at(a, 1.2, 1.1), at(a, 1.2, 2.3), 0.08, PL_DARK)
    _pl_revolve(p, f, at(4.2, 0, 3.35), [(0, 0.5), (0.45, 0.5), (0.45, 0.0)], PL_TANK, 12, 0.1)
    for s in (0.3, 0.6):
        _rod3(p, f, at(4.9, s + 0.7, 1.1), at(4.9, s + 0.7, 3.4), 0.05, PL_DARK)
    for a in (2.2, 6.2):
        _pl_wheel(p, f, at, a, 0.76, 0.48, (90, 86, 84))


def _pl_unloader(p: Painter, f: Frame, u: float, v: float) -> None:
    """An unloading gantry of teal steel on the far side of a siding at (u, v): a platform 3.8 m
    up on four posts with a handrail and a ladder, its pipe going down into the ground at a valve."""
    col = PL_TEAL
    for du, dv in ((-0.9, 0.5), (0.9, 0.5), (-0.9, -0.5)):
        _pl_post(p, f, u + du, v + dv, 0, 3.8, 0.2, shade(col, 0.9))
    _pl_pipe(
        p,
        f,
        [
            (u + 0.3, v + 0.2, 3.7),
            (u + 0.3, v + 0.2, 0.5),
            (u + 1.6, v + 0.2, 0.5),
            (u + 1.6, v + 0.2, 0.0),
        ],
        0.14,
        PL_PIPE,
    )
    _pl_box(p, f, (u + 1.3, u + 1.9), (v - 0.1, v + 0.5), (0, 0.4), PL_CONCRETE_DARK)
    _rod3(p, f, (u + 1.6, v - 0.12, 0.75), (u + 1.6, v - 0.12, 0.76), 0.3, PL_RED)
    _pl_box(
        p, f, (u - 1.1, u + 1.1), (v - 0.7, v + 0.7), (3.6, 3.8), col, shade(PL_GRATING, 1.8), 0.7
    )
    _pl_post(p, f, u + 0.9, v - 0.5, 0, 3.8, 0.2, col)
    _pl_rail(p, f, (u - 1.1, v + 0.7, 3.8), (u + 1.1, v + 0.7, 3.8), col, 1.1)
    _pl_rail(p, f, (u + 1.1, v - 0.7, 3.8), (u + 1.1, v + 0.7, 3.8), shade(col, 1.15), 1.4)
    for side in (-0.25, 0.25):
        _rod3(p, f, (u + 1.25, v + side, 0), (u + 1.25, v + side, 3.8), 0.05, col)
    for h in np.arange(0.4, 3.7, 0.4):
        _rod3(p, f, (u + 1.25, v - 0.25, h), (u + 1.25, v + 0.25, h), 0.04, col)


def _pl_unloader_arm(p: Painter, f: Frame, u: float, v: float, dome: tuple[float, float]) -> None:
    """The hinged arm of an unloading gantry at (u, v) swung over a tank wagon's dome at `dome`."""
    du, dv = dome
    _pl_pipe(
        p,
        f,
        [(u - 0.4, v, 3.9), (u - 0.4, v, 4.7), (du, dv + 0.3, 4.7), (du, dv, 4.3), (du, dv, 3.85)],
        0.12,
        PL_PIPE,
    )
    _pl_rail(p, f, (u - 1.1, v - 0.7, 3.8), (u + 1.1, v - 0.7, 3.8), shade(PL_TEAL, 1.15), 1.1)


def _pl_cooling_tower(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], cells: int
) -> None:
    """A forced-draught cooling tower of the sixties over `u` and `v`, `cells` fans in a row back
    along v: a concrete pond, a casing of grey sheeting with louvred air inlets round its foot, a
    fan deck railed in teal with a flared fan stack on each cell, warm steam rising from them."""
    (u0, u1), (v0, v1) = u, v
    casing, high = (166, 170, 164), 7.2
    _pl_box(
        p,
        f,
        (u0 - 0.4, u1 + 0.4),
        (v0 - 0.4, v1 + 0.4),
        (0, 0.8),
        PL_CONCRETE,
        shade(PL_CONCRETE, 0.9),
        0.7,
    )
    _pl_box(p, f, u, v, (0.8, high), casing, shade(casing, 0.9), 0.7)
    lit, side = Face(f, u0, v0, True), Face(f, u1, v0, False)
    for face, span in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0.25, span - 0.25, 1.0, 3.4, shade(casing, 0.42))
        z = 1.1
        while z < 3.3:
            _rod(p, face, (0.25, z), (span - 0.25, z + 0.12), 0.09, shade(casing, 1.08))
            z += 0.26
        s = 0.3
        while s < span - 0.1:
            _rod(p, face, (s, 3.6), (s, high - 0.1), 0.05, shade(casing, 0.86))
            s += 0.45
        _rod(p, face, (0.0, 3.5), (span, 3.5), 0.14, shade(casing, 0.7))
    cell = (v1 - v0) / cells
    r = min(u1 - u0, cell) / 2 - 0.35
    stacks = [((u0 + u1) / 2, v1 - cell * (k + 0.5)) for k in range(cells)]
    for cu, cv in stacks:
        _pl_revolve(p, f, (cu, cv, high), [(0, r), (2.0, r), (2.5, r * 1.12)], casing, 18, 0.05)
        _flat(
            p,
            f,
            _round((cu, cv, high + 2.5), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), r * 1.05, 18),
            (40, 42, 44),
        )
        _rod3(
            p, f, (cu - r * 0.8, cv, high + 2.2), (cu + r * 0.8, cv, high + 2.2), 0.12, (90, 90, 94)
        )
    _pl_rail(p, f, (u0, v0, high), (u1, v0, high), shade(PL_TEAL, 1.15))
    _pl_rail(p, f, (u1, v0, high), (u1, v1, high), shade(PL_TEAL, 1.15))
    for cu, cv in stacks:
        x, y = f.at(cu, cv, high + 2.6)
        p.soft(
            [
                (x - 1.4 * M, y - 2.4 * M, x + 1.6 * M, y + 0.2 * M),
                (x - 0.6 * M, y - 5.0 * M, x + 3.4 * M, y - 1.6 * M),
                (x + 0.6 * M, y - 7.6 * M, x + 5.0 * M, y - 4.2 * M),
            ],
            PL_STEAM,
            0.7,
            0.35,
        )


def _pl_bullet(p: Painter, f: Frame, u: float, v: tuple[float, float], r: float) -> None:
    """A bullet tank of liquefied gas lying back along v at `u` on two concrete saddles: a white
    shell with domed ends, a relief valve on its top."""
    v0, v1 = v
    z = r + 1.0
    for vv in (v0 + 1.1, v1 - 1.1):
        _pl_box(
            p,
            f,
            (u - r * 0.85, u + r * 0.85),
            (vv - 0.35, vv + 0.35),
            (0, z - r * 0.4),
            PL_CONCRETE,
            shade(PL_CONCRETE, 1.04),
            0.7,
        )
    head = r * 0.6
    shape = [(0.0, 1.0), (0.4, 0.93), (0.7, 0.76), (0.9, 0.5), (1.0, 0.05)]
    for (t0, k0), (t1, k1) in pairwise(shape):
        _cylinder(
            p,
            f,
            (u, v1 + t0 * head, z),
            (u, v1 + t1 * head, z),
            r * k0,
            PL_TANK,
            r1=r * k1,
            steps=18,
            gloss=0.15,
        )
    _cylinder(p, f, (u, v1, z), (u, v0, z), r, PL_TANK, steps=18, gloss=0.22)
    for vv in (v0 + 0.6, v1 - 0.6):
        _line3(
            p,
            f,
            [
                (u + r * math.cos(t), vv, z + r * math.sin(t))
                for t in np.linspace(-0.6, math.pi * 0.95, 10)
            ],
            0.06,
            shade(PL_TANK, 0.78),
        )
    for (t0, k0), (t1, k1) in pairwise(shape):
        _cylinder(
            p,
            f,
            (u, v0 - t0 * head, z),
            (u, v0 - t1 * head, z),
            r * k0,
            PL_TANK,
            r1=r * k1,
            steps=18,
            gloss=0.15,
        )
    _pl_revolve(
        p,
        f,
        (u, (v0 + v1) / 2 + 1.0, z + r - 0.05),
        [(0, 0.16), (0.55, 0.16), (0.55, 0.24), (0.7, 0.24), (0.7, 0)],
        PL_RED,
        8,
    )


# The works.


def plastics_works() -> Sprite:
    """A moulding shop of the fifties: a hall of brown brick panels in a pale concrete frame, 24
    by 11 m, with ribbons of steel windows, a shallow sheeted roof with rooflights and a glazed
    clerestory, roller shutters over a loading dock; behind it a reactor frame of teal steelwork
    with a stainless reactor and its agitator, and two aluminium pellet silos on teal skirts fed
    by a pipe from it; and on the dock and the concrete before it octabins of bright pellets,
    sacks and crates, a fork-lift taking an octabin out and a man in a works coat."""
    rng = random.Random(1951)
    p, f = _pl_frame(64, 72, (32, 50), (16.0, 10.0))
    lay_ground(
        p,
        f,
        [
            (3.0, -3.5),
            (21.5, -3.5),
            (25.5, -1.0),
            (27.5, 3.0),
            (27.5, 10.0),
            (24.0, 10.0),
            (24.0, 3.0),
            (3.0, 3.0),
        ],
        "concrete",
        kerb=True,
        seed=4,
    )
    lay_ground(p, f, [(20.0, 13.5), (27.5, 13.5), (27.5, 20.5), (20.0, 20.5)], "concrete", seed=6)
    _pl_shade(p, f, [(24.0, 3.0), (26.5, 4.0), (26.5, 15.0), (24.0, 14.0)], 0.3)
    _pl_shade(p, f, [(26.0, 14.5), (28.5, 15.5), (28.5, 21.0), (26.0, 20.0)], 0.25)
    for k, su in enumerate((5.5, 9.0)):
        _pl_silo(p, f, su, 18.0, 1.55, 4.2, 11.0, ladder=k == 1, weathered=(0.96, 1.0)[k])
    _pl_catwalk(p, f, (4.5, 10.0), 18.0, 15.6)
    reactor = PlVessel(23.0, 17.6, 1.35, 1.5, 12.0)
    pot = PlVessel(25.0, 15.6, 0.6, 4.6, 7.6, motor=False, jacket=False)

    def inside(za: float, zb: float) -> None:
        reactor.slice(p, f, za, zb)
        pot.slice(p, f, za, zb)
        if za == 8.2:
            _pl_worker(p, f, 25.2, 17.8, PL_OVERALLS, cap=(60, 64, 70), z=8.2)

    _pl_rig(p, f, (20.5, 26.0), (14.5, 20.0), (0.0, 4.2, 8.2, 11.4), inside, stair="side")
    _pl_pipe(
        p,
        f,
        [(22.4, 18.0, 13.5), (22.4, 18.0, 16.6), (10.2, 18.0, 16.6), (9.4, 18.0, 15.8)],
        0.13,
        PL_PIPE,
    )
    _pl_pipe(p, f, [(5.5, 17.2, 15.9), (5.5, 12.4, 15.9), (5.5, 10.4, 7.4)], 0.12, PL_PIPE)
    _pl_hall(
        p,
        f,
        (0.0, 24.0),
        (3.0, 14.0),
        5.8,
        rng,
        rise=1.3,
        bay=4.8,
        clerestory=(3.0, 21.0),
        doors=((14.6, 17.4, 2.8), (18.6, 21.4, None)),
        fans=(7.0, 12.0),
    )
    _pl_dock(p, f, (13.5, 22.5), 3.0, 3.2)
    for u, v, k in ((16.0, 1.6, 0), (17.4, 1.6, 1), (16.7, 0.3, 2)):
        _pl_octabin(p, f, u, v, (PL_RED, PL_YELLOW, PL_BLUE)[k], 1.2)
    _pl_sacks(p, f, 20.0, 1.6, PL_GREEN)
    _pl_goods(
        p,
        f,
        [
            (5.0, 1.6, "crate", 0),
            (5.7, 1.6, "crate", 2),
            (6.4, 1.6, "crate", 1),
            (5.3, 0.9, "crate", 1),
            (6.0, 0.9, "crate", 3),
            (8.0, 1.5, "bucket", 0),
            (8.5, 1.4, "bucket", 1),
            (8.25, 0.9, "bucket", 2),
            (10.0, 1.4, "bin", 4),
            (11.4, 1.4, "bin", 0),
        ],
        rng,
    )
    _pl_forklift(p, f, _straight(11.5, -1.6), PL_BLUE)
    _pl_worker(p, f, 14.6, -2.2, PL_COAT, (70, 74, 82))
    _pl_worker(p, f, 19.0, -0.6, PL_OVERALLS, cap=(60, 64, 70))
    return p.sprite()


def _pl_bins_load(
    p: Painter, f: Frame, spots: list[tuple[float, float, int]]
) -> Callable[[Local], None]:
    """Octabins of pellets on a lorry's bed, at each (a, s) along and across it the `k`th colour."""

    def load(at: Local) -> None:
        colours = (PL_RED, PL_YELLOW, PL_BLUE, PL_GREEN, PL_WHITE)
        for a, s, k in sorted(spots, key=lambda q: _dot(at(q[0], q[1], 0), TOWARDS)):
            u, v, z = at(a, s, 1.05)
            _pl_octabin(p, f, u, v, colours[k], z)

    return load


def big_plastics_works() -> Sprite:
    """A plastics works of the fifties: a long moulding shop of brown brick panels in a concrete
    frame with ribbon windows and a glazed clerestory, a loading dock where a fork-lift loads a
    green lorry with octabins of bright pellets; a reactor tower of teal steelwork five floors
    high with two stainless reactors and a heat exchanger, a row of four aluminium pellet silos
    on teal skirts with a catwalk along their tops fed by a pipe from the tower; a two-storey
    office of white render with ribbon windows over teal spandrels; and a tank wagon of feedstock
    at its unloading stand on the siding, its pipe climbing over the shop to the tower."""
    rng = random.Random(1957)
    p, f = _pl_frame(80, 84, (40, 58), (18.0, 11.0))
    lay_ground(
        p,
        f,
        [
            (-9.5, -1.0),
            (-1.0, -1.0),
            (-1.0, -6.0),
            (33.0, -6.0),
            (37.5, -2.0),
            (37.5, 15.0),
            (34.0, 15.0),
            (34.0, 4.0),
            (0.0, 4.0),
            (0.0, 10.5),
            (-9.5, 10.5),
        ],
        "concrete",
        kerb=True,
        seed=8,
    )
    lay_ground(p, f, [(20.0, 18.5), (31.5, 18.5), (31.5, 28.0), (20.0, 28.0)], "concrete", seed=9)
    _pl_shade(p, f, [(34.0, 4.0), (36.5, 5.0), (36.5, 18.0), (34.0, 17.0)], 0.3)
    for k, su in enumerate((4.0, 7.6, 11.2, 14.8)):
        _pl_silo(
            p, f, su, 21.5, 1.6, 4.6, 13.0, ladder=k == 3, weathered=(0.97, 1.0, 0.94, 1.02)[k]
        )
    _pl_catwalk(p, f, (2.4, 16.4), 21.5, 18.1)
    reactors = [PlVessel(24.0, 25.0, 1.4, 1.6, 16.7), PlVessel(28.0, 25.0, 1.2, 6.6, 16.5)]
    exchanger = (23.0, 30.0, 21.6, 11.2)

    def inside(za: float, zb: float) -> None:
        for r in reactors:
            r.slice(p, f, za, zb)
        if zb == math.inf:
            _pl_worker(p, f, 26.2, 21.4, PL_COAT, (70, 74, 82), z=16.0)
        if za <= exchanger[3] < zb:
            u0, u1, v, z = exchanger
            _cylinder(
                p,
                f,
                (u0, v, z),
                (u1, v, z),
                0.55,
                PL_STAINLESS,
                cap=PL_STAINLESS,
                steps=14,
                gloss=0.2,
            )
            for a in (u0 + 0.6, u1 - 0.6):
                _pl_hoop(p, f, (a, v, z), 0.6, shade(PL_STAINLESS, 0.7))

    _pl_rig(p, f, (21.5, 30.5), (20.0, 28.0), (0.0, 5.4, 10.6, 16.0), inside, stair="side")
    _pl_pipe(
        p,
        f,
        [(23.5, 25.0, 18.2), (23.5, 22.6, 19.4), (17.0, 21.5, 19.4), (15.6, 21.5, 18.4)],
        0.15,
        PL_PIPE,
    )
    _pl_pipe(p, f, [(4.0, 20.7, 18.4), (4.0, 15.0, 18.4), (4.0, 12.4, 8.5)], 0.13, PL_PIPE)
    _pl_office(p, f, (-9.2, -1.0), (1.0, 9.6), 2, rng, entrance=0.45)
    _pl_hall(
        p,
        f,
        (0.0, 34.0),
        (4.0, 17.0),
        6.6,
        rng,
        rise=1.5,
        bay=4.9,
        clerestory=(3.0, 31.0),
        doors=((19.8, 22.8, 3.2), (24.6, 27.6, None), (29.4, 32.4, 2.6)),
        fans=(6.0, 11.0, 16.0),
    )
    _rails(p, f, _straight(-1.0, -4.2), 0.0, 16.0)
    _pl_box(p, f, (-1.2, -0.4), (-5.2, -3.2), (0, 1.1), (90, 70, 52), (110, 86, 64), 0.7)
    _pl_unloader(p, f, 5.2, -1.9)
    _pl_tank_wagon(p, f, _straight(1.0, -4.2))
    _pl_unloader_arm(p, f, 5.2, -1.9, (5.2, -4.2))
    _pl_dock(p, f, (18.6, 33.0), 4.0, 3.2)
    for u, v, k in ((25.4, 2.6, 0), (26.8, 2.6, 3), (28.6, 2.6, 1), (30.0, 2.6, 4), (26.1, 1.4, 2)):
        _pl_octabin(p, f, u, v, (PL_RED, PL_YELLOW, PL_BLUE, PL_GREEN, PL_WHITE)[k], 1.2)
    for u, k in ((20.0, 0), (21.4, 2)):
        x0 = u
        _pl_crates(p, f, x0, 2.6, (PL_RED, PL_YELLOW, PL_BLUE)[k], 5, 1.2)
        _pl_crates(p, f, x0 + 0.65, 2.6, (PL_RED, PL_YELLOW, PL_BLUE)[(k + 1) % 3], 4, 1.2)
    _pl_lorry(
        p,
        f,
        _straight(25.0, -1.2),
        _pl_bins_load(p, f, [(-3.0, -0.5, 0), (-3.0, 0.55, 2), (-1.7, -0.5, 1), (-1.7, 0.55, 3)]),
    )
    _pl_forklift(p, f, _across(23.4, 1.6, 1.2), PL_YELLOW)
    _pl_goods(
        p,
        f,
        [
            (35.2, 9.6, "sack", 0),
            (35.2, 11.0, "sack", 2),
            (36.4, 10.2, "sack", 4),
            (36.2, 7.6, "bucket", 0),
            (36.7, 7.2, "bucket", 1),
            (36.4, 6.6, "bucket", 2),
        ],
        rng,
    )
    _pl_worker(p, f, 17.6, 0.4, PL_COAT, (70, 74, 82))
    _pl_worker(p, f, 21.6, -3.0, PL_OVERALLS, cap=(60, 64, 70))
    _pl_worker(p, f, 7.0, -1.6, PL_OVERALLS, cap=(60, 64, 70))
    _pl_worker(p, f, -5.0, -0.4, (64, 64, 72), (50, 50, 56))
    return p.sprite()


def mega_plastics_works() -> Sprite:
    """A great polymer works of the sixties filling its whole cell. In front, the long moulding
    and extrusion hall of two spans with their glazed clerestories, its loading dock where two
    lorries take on octabins of bright pellets, and a modernist office block of four storeys with
    a glazed stair tower and two cars before it; on the left the siding with two tank wagons at
    their unloading gantry, three white bullet tanks of feedstock and a cooling tower steaming.
    Behind, a battery of eight aluminium pellet silos with a catwalk along their tops, a loop-reactor
    tower of teal steelwork six floors high with its stainless legs climbing through it and a
    lifting beam on its roof, a cascade of three reactors on a steel table, pipe bridges joining
    them all, and a flare burning on its lattice mast. Laid concrete only where the work is done,
    with grass between."""
    rng = random.Random(1963)
    p, f = _pl_frame(84, 76, (42, 50), (0.0, 0.0))
    lay_ground(
        p,
        f,
        [
            (-0.6, -6.0),
            (18.2, -6.0),
            (18.2, -11.4),
            (26.2, -11.4),
            (24.4, -18.8),
            (17.4, -18.8),
            (17.4, -16.4),
            (-0.6, -16.4),
        ],
        "concrete",
        kerb=True,
        seed=12,
    )
    lay_ground(
        p,
        f,
        [(-21.6, -16.6), (-9.8, -16.6), (-9.8, -7.0), (-21.6, -7.0)],
        "concrete",
        kerb=True,
        seed=15,
    )
    lay_ground(
        p,
        f,
        [(20.2, -3.6), (23.6, -3.6), (23.6, 3.0), (28.4, 3.0), (28.4, 12.2), (20.2, 12.2)],
        "concrete",
        seed=13,
    )
    lay_ground(
        p, f, [(-10.4, -24.0), (-6.0, -24.0), (-6.0, -21.2), (-10.4, -21.2)], "concrete", seed=19
    )
    lay_ground(p, f, [(9.2, 12.6), (19.8, 12.6), (19.8, 21.0), (9.2, 21.0)], "concrete", seed=16)
    lay_ground(p, f, [(-21.8, 13.8), (7.4, 13.8), (7.4, 18.2), (-21.8, 18.2)], "gravel", seed=17)
    lay_ground(p, f, [(-8.4, 23.2), (-3.6, 23.2), (-3.6, 27.8), (-8.4, 27.8)], "gravel", seed=14)
    lay_ground(
        p, f, [(-29.8, -10.6), (-23.0, -10.6), (-23.0, -1.4), (-29.6, -1.4)], "concrete", seed=18
    )
    _pl_shade(p, f, [(20.0, -6.0), (22.5, -5.0), (22.5, 11.0), (20.0, 10.0)], 0.28)
    _pl_flare(p, f, -6.0, 25.5, 31.0)
    for k in range(8):
        _pl_silo(
            p,
            f,
            -19.8 + 3.6 * k,
            16.0,
            1.6,
            4.8,
            15.0,
            ladder=k == 7,
            weathered=(1.0, 0.95, 1.02, 0.97, 0.93, 1.01, 0.96, 0.99)[k],
        )
    _pl_catwalk(p, f, (-21.6, 7.2), 16.0, 20.4)
    legs = []
    for row, v in ((0, 18.6), (1, 15.4)):
        for k in range(4):
            legs.append(
                PlLeg(
                    11.4 + 1.7 * k + 0.4 * row,
                    v,
                    0.42,
                    2.4,
                    31.4,
                    1.7 if k % 2 == 0 else 0.0,
                    1.7 if k == 1 else 0.0,
                    pump=k == 0,
                )
            )

    def loop_inside(za: float, zb: float) -> None:
        for leg in legs:
            leg.slice(p, f, za, zb)
        if zb == math.inf:
            for a in (10.4, 18.6):
                _pl_post(p, f, a, 17.0, 33.0, 36.2, 0.24, PL_TEAL)
            _pl_box(p, f, (10.0, 19.0), (16.8, 17.2), (36.0, 36.5), PL_TEAL, PL_TEAL, None)
            _pl_box(p, f, (14.6, 15.4), (16.6, 17.4), (35.4, 36.0), PL_MOTOR)
            _rod3(p, f, (15.0, 17.0, 35.4), (15.0, 17.0, 34.2), 0.05, PL_DARK)
            _pl_worker(p, f, 12.0, 14.4, PL_OVERALLS, cap=(60, 64, 70), z=33.0)

    _pl_rig(
        p,
        f,
        (10.0, 19.4),
        (13.4, 20.4),
        (0.0, 6.6, 13.2, 19.8, 26.4, 33.0),
        loop_inside,
        stair="lit",
    )
    _pl_pipe(p, f, [(7.0, 15.6, 20.8), (10.2, 15.6, 20.8)], 0.18, PL_PIPE)
    _pl_pipe(p, f, [(7.0, 16.4, 20.9), (10.2, 16.4, 20.9)], 0.24, PL_ALUMINIUM, lagged=True)
    _pl_pipe(p, f, [(11.0, 16.4, 33.0), (11.0, 16.0, 22.0)], 0.16, PL_PIPE)
    _pl_cooling_tower(p, f, (-29.2, -23.6), (-10.0, -1.8), 2)
    _pl_bridge(
        p,
        f,
        [(-21.7, -11.6), (-21.7, 12.4), (9.6, 12.4)],
        6.2,
        ((0.2, PL_ALUMINIUM, True), (0.14, PL_PIPE, False), (0.11, (150, 60, 50), False)),
    )
    _pl_hall(
        p,
        f,
        (-20.0, 20.0),
        (-6.0, 10.0),
        7.4,
        rng,
        rise=1.3,
        bay=5.0,
        clerestory=(-17.0, 17.0),
        doors=((21.0, 24.0, 3.2), (26.0, 29.0, None), (31.0, 34.0, 2.6), (36.0, 39.0, None)),
        fans=(-15.0, -10.0, -5.0, 0.0),
        spans=2,
    )
    cascade = [
        PlVessel(22.8, 9.4, 1.25, 1.2, 11.4),
        PlVessel(26.0, 9.4, 1.25, 1.2, 11.4),
        PlVessel(24.4, 6.4, 1.1, 1.8, 10.6),
    ]

    def cascade_inside(za: float, zb: float) -> None:
        for vessel in cascade:
            vessel.slice(p, f, za, zb)
        if zb == math.inf:
            _pl_pipe(
                p,
                f,
                [(23.2, 9.2, 12.4), (23.2, 9.2, 13.4), (25.6, 9.2, 13.4), (25.6, 9.2, 12.4)],
                0.12,
                PL_PIPE,
            )
            _pl_pipe(p, f, [(25.8, 9.0, 12.2), (25.8, 6.6, 12.2), (24.6, 6.4, 11.4)], 0.12, PL_PIPE)
            _pl_worker(p, f, 21.8, 4.8, PL_COAT, (70, 74, 82), z=5.4)

    _pl_bridge(
        p,
        f,
        [(24.4, 11.6), (24.4, 14.6), (19.6, 14.6)],
        9.0,
        ((0.2, PL_ALUMINIUM, True), (0.14, PL_PIPE, False)),
        3.0,
    )
    _pl_rig(p, f, (21.0, 27.6), (4.4, 11.2), (0.0, 5.4), cascade_inside, stair="lit")
    for u in (-18.8, -15.1, -11.4):
        _pl_bullet(p, f, u, (-14.4, -8.6), 1.45)
    _pl_catwalk(p, f, (-20.0, -10.4), -11.5, 3.95)
    _pl_pipe(
        p,
        f,
        [(-11.4, -11.5, 4.9), (-11.4, -11.5, 5.6), (-21.7, -11.5, 5.6), (-21.7, -11.5, 6.4)],
        0.13,
        PL_PIPE,
    )
    _pl_pipe(p, f, [(-9.2, -22.4, 0.6), (-9.2, -16.0, 0.6), (-18.8, -16.0, 0.6)], 0.13, PL_PIPE)
    for u in (-18.8, -15.1, -11.4):
        _pl_pipe(p, f, [(u, -16.0, 0.6), (u, -15.5, 1.4)], 0.1, PL_PIPE)
    _rails(p, f, _straight(-13.0, -25.6), 0.0, 21.8)
    _pl_box(p, f, (-13.2, -12.4), (-26.6, -24.6), (0, 1.1), (90, 70, 52), (110, 86, 64), 0.7)
    _pl_unloader(p, f, -8.2, -23.3)
    _pl_tank_wagon(p, f, _straight(-12.4, -25.6))
    _pl_tank_wagon(p, f, _straight(-3.7, -25.6))
    _pl_unloader_arm(p, f, -8.2, -23.3, (-8.2, -25.6))
    _pl_worker(p, f, -7.6, -23.0, PL_OVERALLS, cap=(60, 64, 70), z=3.8)
    _pl_dock(p, f, (0.6, 17.6), -6.0, 4.0)
    for u, v, k in (
        (3.0, -7.4, 0),
        (4.4, -7.4, 3),
        (6.2, -7.4, 1),
        (7.6, -7.4, 4),
        (3.7, -8.6, 2),
        (12.4, -7.4, 2),
        (13.8, -7.4, 0),
        (13.1, -8.6, 3),
    ):
        _pl_octabin(p, f, u, v, (PL_RED, PL_YELLOW, PL_BLUE, PL_GREEN, PL_WHITE)[k], 1.2)
    for u, k in ((1.2, 0), (15.4, 1)):
        _pl_crates(p, f, u, -7.0, (PL_RED, PL_YELLOW, PL_BLUE)[k], 5, 1.2)
        _pl_crates(p, f, u + 0.65, -7.0, (PL_RED, PL_YELLOW, PL_BLUE)[(k + 1) % 3], 4, 1.2)
        _pl_crates(p, f, u + 0.3, -7.6, (PL_RED, PL_YELLOW, PL_BLUE)[(k + 2) % 3], 3, 1.2)
    _pl_forklift(p, f, _across(10.2, -7.6, 1.2), PL_GREEN)
    _pl_lorry(
        p,
        f,
        _straight(5.6, -11.4),
        _pl_bins_load(p, f, [(-3.0, -0.5, 0), (-3.0, 0.55, 2), (-1.7, -0.5, 1), (-1.7, 0.55, 3)]),
    )
    _pl_lorry(
        p,
        f,
        _straight(14.6, -11.4),
        _pl_bins_load(p, f, [(-3.0, -0.5, 4), (-1.7, -0.5, 2), (-3.0, 0.55, 1)]),
    )
    _pl_goods(
        p,
        f,
        [
            (21.2, -0.4, "sack", 0),
            (21.2, 1.0, "sack", 2),
            (22.6, 0.4, "sack", 4),
            (22.4, -1.8, "bucket", 0),
            (22.9, -2.2, "bucket", 1),
            (22.6, -2.8, "bucket", 2),
        ],
        rng,
    )
    _pl_office(p, f, (21.0, 26.2), (-11.0, -4.0), 4, rng, entrance=0.5, stair=True)
    _pl_car(p, f, _across(19.2, -16.0), (120, 46, 44))
    _pl_car(p, f, _across(21.4, -16.2), (70, 96, 120))
    _pl_car(p, f, _across(23.6, -16.0), (214, 206, 178))
    _pl_worker(p, f, -0.4, -9.6, PL_COAT, (70, 74, 82))
    _pl_worker(p, f, 10.4, -14.0, PL_OVERALLS, cap=(60, 64, 70))
    _pl_worker(p, f, 23.0, -13.8, (64, 64, 72), (50, 50, 56))
    _pl_worker(p, f, 24.0, -13.6, PL_COAT, (70, 74, 82))
    _pl_worker(p, f, -23.2, -12.4, PL_OVERALLS, cap=(60, 64, 70))
    return p.sprite()
