"""Oil refineries, small, big and mega: dark dense pipework round distillation columns, big
domed crude tanks, product tanks banded amber and flares, standing in the grass on working
ground only. There is no yard plate: the process units stand on kerbed concrete, the crude tanks
in low concrete bunds floored with gravel, the siding on its ballast and the flares on gravel,
and a tarmac road comes in up the side past the product tanks."""

import math
from dataclasses import dataclass

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.industry import (
    OIL,
    OIL_ALUMINIUM,
    OIL_AMBER,
    OIL_BLACK,
    OIL_CRUDE,
    OIL_KEROSENE,
    OIL_PIPES,
    OIL_RAIL,
    OIL_RUST,
    OIL_SLEEPER,
    OIL_STEEL,
    OIL_WAGON,
    OIL_WEATHERED,
    _oil_band,
    _oil_column,
    _oil_cracker,
    _oil_dome,
    _oil_flare,
    _oil_frame,
    _oil_furnace,
    _oil_link,
    _oil_loading_rack,
    _oil_product_tank,
    _oil_rack,
    _oil_sphere,
    _oil_wagon,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _iso, _turned

type Ground = list[tuple[float, float]]

# How far out from its middle a refinery's ground may reach, in units of the sprite: half the
# width of the cell's hexagon a little inside the fence the scenery puts up round a whole-cell
# works, about 32.2 units out.
REF_HEX_HALF = 31.0

REF_BUND: RGB = (178, 174, 164)
REF_BUND_HIGH = 1.2
REF_BUND_THICK = 0.4


def _ref_clip(shape: Ground, edge: Ground) -> Ground:
    """`shape` cut to the convex outline `edge`."""
    ring = list(zip(edge, edge[1:] + edge[:1], strict=True))
    turn = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in ring) > 0 else -1

    def side(pt: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return turn * ((b[0] - a[0]) * (pt[1] - a[1]) - (b[1] - a[1]) * (pt[0] - a[0]))

    out = list(shape)
    for a, b in ring:
        given, out = out, []
        for p, q in zip(given, given[1:] + given[:1], strict=True):
            sp, sq = side(p, a, b), side(q, a, b)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            if sq >= 0:
                out.append(q)
    return out


def _ref_box(u0: float, v0: float, u1: float, v1: float) -> Ground:
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def _ref_round(cu: float, cv: float, radius: float, count: int = 24) -> Ground:
    turns = np.linspace(0, math.tau, count, endpoint=False)
    return [(cu + radius * math.cos(t), cv + radius * math.sin(t)) for t in turns]


def _ref_stain(p: Painter, x: float, y: float, r: float) -> None:
    """A dark stain of spilt oil `r` units across soaked into the ground at (x, y), the ground
    showing through it."""
    turns = np.linspace(0, math.tau, 20, endpoint=False)
    p.glaze([(x + r * math.cos(t), y + r / 2 * math.sin(t)) for t in turns], OIL, 0.5)


@dataclass(frozen=True)
class _RefSite:
    """A refinery's site on painter `p`, laid out in metres (u along the lit walls, v along the
    shaded ones) round its middle `centre`, the middle of the cell."""

    p: Painter
    centre: tuple[float, float]

    def at(self, u: float, v: float) -> Point:
        return _iso(0, 0, (u - self.centre[0]) * METRE, (v - self.centre[1]) * METRE)

    def hexagon(self) -> Ground:
        """The cell's hexagon REF_HEX_HALF out, as corners (u, v)."""
        half, top = REF_HEX_HALF, REF_HEX_HALF / math.sqrt(3)
        corners = ((0, -top), (half, -top / 2), (half, top / 2), (0, top))
        out = []
        for x, y in (*corners, (-half, top / 2), (-half, -top / 2)):
            a, b = x / METRE, 2 * y / METRE
            out.append(((a + b) / 2 + self.centre[0], (a - b) / 2 + self.centre[1]))
        return along_hex(out, self.centre)

    def lay(
        self,
        shape: Ground,
        surface: str,
        *,
        kerb: bool = False,
        fray: float = grounds.FRAY,
        seed: int = 0,
    ) -> None:
        """`surface` laid over `shape`, cut to the cell's hexagon."""
        cut = _ref_clip(shape, self.hexagon())
        if len(cut) >= 3:
            points = [self.at(u, v) for u, v in cut]
            grounds.lay(self.p, points, surface, kerb=kerb, fray=fray, seed=seed)

    def stain(self, u: float, v: float, r: float) -> None:
        """A dark stain of spilt oil `r` metres across soaked into the ground at (u, v)."""
        _ref_stain(self.p, *self.at(u, v), r * METRE)

    def wall(self, a: tuple[float, float], b: tuple[float, float]) -> None:
        """A low concrete bund wall from `a` to `b`, along u or along v."""
        m, t = METRE, REF_BUND_THICK
        (u0, v0), (u1, v1) = a, b
        long, deep = max(abs(u1 - u0), t), max(abs(v1 - v0), t)
        x, y = self.at((u0 + u1) / 2, (v0 + v1) / 2)
        self.p.hall(x, y, long * m, deep * m, REF_BUND_HIGH * m, REF_BUND, shade(REF_BUND, 1.14))

    def bund_back(self, box: tuple[float, float, float, float], seed: int = 7) -> None:
        """The gravel floor of a bund over `box` (u0, v0, u1, v1) and its two far walls, drawn
        before what stands in it."""
        u0, v0, u1, v1 = box
        self.lay(_ref_box(u0, v0, u1, v1), "gravel", fray=0.2, seed=seed)
        self.wall((u0, v1), (u1, v1))
        self.wall((u0, v0), (u0, v1))

    def bund_front(self, box: tuple[float, float, float, float]) -> None:
        """The two near walls of a bund over `box`, drawn after what stands in it."""
        u0, v0, u1, v1 = box
        self.wall((u1, v0), (u1, v1))
        self.wall((u0, v0), (u1, v0))

    def ballast(self, start: tuple[float, float], length: float) -> None:
        """The gravel ballast of a siding `length` metres along u from `start`."""
        u0, v0 = start
        self.lay(_ref_box(u0, v0 - 1.8, u0 + length, v0 + 1.8), "gravel", fray=0.3, seed=5)

    def siding(self, start: tuple[float, float], length: float) -> None:
        """The track of a siding on its ballast `length` metres along u from `start`, standard
        gauge, with sleepers every metre and a buffer stop at its end."""
        m = METRE
        a = self.at(*start)

        def on(s: float, k: float, z: float = 0) -> Point:
            px, py = _iso(a[0], a[1], s * m, k * m)
            return px, py - z * m

        p = self.p
        for s in np.arange(0.5, length, 0.9):
            _bar(p, on(s, -1.3), on(s, 1.3), 0.28 * m, OIL_SLEEPER)
        for k in (-0.72, 0.72):
            _bar(p, on(0, k), on(length, k), 0.14 * m, OIL_RAIL)
            _bar(p, on(length - 0.2, k), on(length - 0.2, k, 1.1), 0.25 * m, (52, 50, 52))
        _bar(p, on(length - 0.2, -1, 0.9), on(length - 0.2, 1, 0.9), 0.45 * m, (196, 60, 48))


def _ref_crude_tank(p: Painter, x: float, y: float, wide: float, tall: float) -> None:
    """A big squat crude tank `wide` metres across and `tall` high standing on (x, y): black steel
    courses lit down the left with a sheen, rust running from its rim, a shallow domed roof lit on
    its crown with a handrail round its edge and a vent at its top, and a stair winding up its
    front from the right to the roof on its left."""
    m = METRE
    r = wide * m / math.sqrt(2)
    h = tall * m
    _ref_stain(p, x - r * 0.6, y + r * 0.4, 1.4 * m)
    _turned(p, x, y, [(0, r), (h, r)], OIL_CRUDE)
    for z in np.arange(1.9 * m, h - 0.5 * m, 1.9 * m):
        _oil_band(p, x, y - z, r, 0.1 * m, shade(OIL_CRUDE, 0.7))
    sheen = [(x - 0.62 * r, 0.9 * m, 1.35), (x - 0.5 * r, 0.3 * m, 1.75)]
    for sx, wide_bar, tone in sheen:
        _bar(p, (sx, y + 0.39 * r), (sx, y + 0.39 * r - h), wide_bar, shade(OIL_CRUDE, tone))
    for a, reach in ((0.15, 0.5), (0.33, 0.35), (0.5, 0.6), (0.62, 0.3), (0.86, 0.45)):
        sx = x + r * math.cos(a * math.pi)
        sy = y + r / 2 * math.sin(a * math.pi) - h
        _bar(p, (sx, sy), (sx, sy + reach * h), 0.35 * m, shade(OIL_RUST, 0.85))
    roof = (112, 106, 102)
    _oil_band(p, x, y - h + 0.3 * m, r, 0.5 * m, shade(OIL_CRUDE, 0.5))
    _oil_dome(p, x, y - h, r, 0.16 * wide * m, roof)
    _oil_band(p, x, y - h - 1 * m, r * 0.98, 0.1 * m, (196, 194, 184))
    for a in (0.1, 0.35, 0.6, 0.9):
        px = x + 0.98 * r * math.cos(a * math.pi)
        py = y + 0.98 * r / 2 * math.sin(a * math.pi) - h
        _bar(p, (px, py), (px, py - 1 * m), 0.1 * m, (196, 194, 184))
    vent = y - h - 0.16 * wide * m
    _turned(
        p,
        x,
        vent + 0.2 * m,
        [(0, 0.7 * m), (0.9 * m, 0.7 * m), (1.2 * m, 0.9 * m)],
        shade(roof, 0.7),
        shade(roof, 0.5),
    )
    stair = (192, 188, 176)
    a0, a1 = 0.18 * math.pi, 0.97 * math.pi
    turns = np.linspace(a0, a1, 24)
    rise = np.linspace(0, h, 24)
    out = r + 1.2 * m

    def at(a: float, z: float, half: float) -> Point:
        return x + half * math.cos(a), y + half / 2 * math.sin(a) - z

    p.polygon(
        [at(a, z, r) for a, z in zip(turns, rise, strict=True)]
        + [at(a, z, out) for a, z in zip(turns[::-1], rise[::-1], strict=True)],
        shade(stair, 0.62),
    )
    p.polygon(
        [at(a, z + 0.3 * m, out) for a, z in zip(turns, rise, strict=True)]
        + [at(a, z, out) for a, z in zip(turns[::-1], rise[::-1], strict=True)],
        stair,
    )
    p.line([at(a, z + 1.1 * m, out) for a, z in zip(turns, rise, strict=True)], stair)
    for a, z in list(zip(turns, rise, strict=True))[::3]:
        _bar(p, at(a, z, out), at(a, z + 1.1 * m, out), 0.1 * m, stair)


def refinery() -> Sprite:
    """An oil refinery, 31 by 27 m: a dense tangle of five distillation columns of dark steel and
    rust from 20 to 34 m tall, ringed with catwalks, climbed by ladders and laced with pipes and
    pipe racks round an open steel structure of heat exchangers, on kerbed concrete; a brick
    furnace with fire doors glowing and its slim steel stack; one big black crude tank under a
    shallow dome with a stair winding up it inside its concrete bund; two product tanks banded
    amber; a loading rack with its amber lamp over two of three tank wagons on its siding; a
    tarmac road coming in up the side; and a modest flare burning at the back."""
    m = METRE
    p = Painter(56, 76, (28, 56))
    site = _RefSite(p, (15.5, 13.5))
    at = site.at
    bund = (-4.5, 6.9, 12.8, 21.3)
    site.lay(
        [(33.6, -16), (36.6, -16), (36.6, 25), (28.4, 25), (28.4, 22), (33.6, 22)],
        "asphalt",
        kerb=True,
        seed=3,
    )
    site.lay(_ref_round(2, 27, 2.6, 12), "gravel", seed=9)
    site.ballast((0, 2), 31)
    site.lay(_ref_box(15.6, 5.8, 32, 12.6), "concrete", kerb=True, seed=1)
    block = [(13.4, 13.8), (18, 13.2), (25.6, 13.2), (26.6, 16.6), (28.8, 22.6), (28.8, 26.6)]
    block += [(21, 27.2), (13.6, 26.2)]
    site.lay(block, "concrete", kerb=True, seed=2)
    site.lay(_ref_round(29, 17.5, 3.9), "concrete", kerb=True, seed=4)
    for u, v, r in ((17, 7.5, 1.6), (22, 25.5, 1.2), (14.5, 17.5, 1.3)):
        site.stain(u, v, r)
    _oil_flare(p, *at(2, 27), 30)
    site.bund_back(bund)
    _ref_crude_tank(p, *at(6, 14.5), 12, 8)
    site.bund_front(bund)
    a, b, c, d, e = at(14.5, 23), at(19.5, 24.5), at(27.5, 25), at(24, 22.5), at(25, 18.5)
    _oil_column(p, *a, 4.2, 24)
    _oil_link(p, a, b, (2.1, 1.7), 11, OIL_BLACK)
    _oil_column(p, *b, 3.4, 34)
    _oil_column(p, *c, 2.4, 22)
    _oil_link(p, b, d, (1.7, 1.5), 14, OIL_RUST)
    _oil_link(p, b, d, (1.7, 1.5), 18)
    _oil_column(p, *d, 3, 29, OIL_WEATHERED)
    _oil_link(p, d, c, (1.5, 1.2), 12)
    _oil_rack(p, at(14, 19.5), at(23, 19.5), _iso(0, 0, 0, 1.6 * m), 7, OIL_PIPES)
    _oil_rack(
        p, at(15, 7.5), at(15, 25), _iso(0, 0, 1.4 * m, 0), 5.5, (OIL_BLACK, OIL_AMBER, OIL_RUST)
    )
    _oil_link(p, d, e, (1.5, 1.3), 6)
    _oil_column(p, *e, 2.6, 20, OIL_WEATHERED)
    _oil_frame(p, *at(21.5, 15), 7, 5)
    _oil_product_tank(p, *at(29, 17.5), 6.5, 8, OIL_AMBER)
    _oil_furnace(p, *at(21, 8.5))
    _oil_product_tank(p, *at(28.5, 10), 5.5, 6.5, OIL_KEROSENE)
    _oil_loading_rack(p, at(3.5, 5), 14.5, (3.5, 12.5))
    site.siding((0, 2), 31)
    for u in (7, 16, 25.5):
        _oil_wagon(p, *at(u, 2), OIL_WAGON)
    return p.sprite()


def big_refinery() -> Sprite:
    """A bigger oil refinery, 39 by 34 m: a skyline of six distillation columns of dark steel and
    rust up to 40 m tall, ringed with catwalks, bridged by walkways and laced with pipes and pipe
    racks, an open structure of heat exchangers and a catalytic cracker with its regenerator,
    reactor and stack, on kerbed concrete; a long brick furnace with its fire doors glowing; two
    black crude tanks under shallow domes with stairs winding up them inside their concrete
    bund; three product tanks banded amber; a loading rack with its amber lamp over three of four
    tank wagons on its siding; a tarmac road coming in up the side; and a flare burning at the
    back."""
    m = METRE
    p = Painter(64, 88, (32, 64))
    site = _RefSite(p, (19.5, 17))
    at = site.at
    bund = (-3.5, 5.5, 15.2, 34.5)
    road = [(40.4, -16), (43.4, -16), (43.4, 30.8), (38, 30.8), (38, 27.8), (40.4, 27.8)]
    site.lay(road, "asphalt", kerb=True, seed=3)
    site.lay(_ref_round(3.5, 38.5, 2.8, 12), "gravel", seed=9)
    site.ballast((0, 2), 39)
    site.lay(_ref_box(18, 6, 31, 12), "concrete", kerb=True, seed=1)
    block = [(18.8, 14.6), (39.6, 14.6), (39.6, 21.6), (38.2, 22.4), (38.2, 33.6), (18.8, 33.6)]
    site.lay(block, "concrete", kerb=True, seed=2)
    for u, v, r in ((35.5, 10.5, 3.7), (36.5, 4.5, 2.9)):
        site.lay(_ref_round(u, v, r), "concrete", kerb=True, seed=4)
    for u, v, r in ((20, 7.5, 1.6), (33, 26.5, 1.2), (27, 15.5, 1.1)):
        site.stain(u, v, r)
    _oil_flare(p, *at(3.5, 38.5), 36)
    site.bund_back(bund)
    _ref_crude_tank(p, *at(7.5, 27), 11, 8)
    site.wall((-3.5, 20.8), (15.2, 20.8))
    _ref_crude_tank(p, *at(7.5, 13), 14, 9)
    site.bund_front(bund)
    a, b, c, d = at(21, 30.5), at(26.5, 31.5), at(31.5, 30), at(36, 31.5)
    e, f = at(24, 23), at(35, 23.5)
    _oil_column(p, *a, 4.6, 27)
    _oil_link(p, a, b, (2.3, 1.8), 12)
    _oil_link(p, a, b, (2.3, 1.8), 20, OIL_RUST)
    _oil_column(p, *b, 3.6, 40)
    _oil_column(p, *d, 2.4, 23)
    _oil_link(p, b, c, (1.8, 1.4), 18)
    _oil_link(p, b, c, (1.8, 1.4), 9, OIL_BLACK)
    _oil_column(p, *c, 2.8, 31, OIL_WEATHERED)
    _oil_link(p, c, d, (1.4, 1.2), 12)
    _oil_rack(p, at(19, 25.5), at(37, 25.5), _iso(0, 0, 0, 1.6 * m), 7.5, OIL_PIPES)
    _oil_rack(p, at(17, 7), at(17, 32), _iso(0, 0, 1.4 * m, 0), 6, (OIL_BLACK, OIL_AMBER, OIL_RUST))
    _oil_link(p, b, e, (1.8, 1.6), 24)
    _oil_column(p, *e, 3.2, 34, OIL_WEATHERED)
    _oil_link(p, c, f, (1.4, 1.5), 16)
    _oil_column(p, *f, 3, 27)
    _oil_frame(p, *at(22.5, 17), 6, 5)
    _oil_cracker(p, *at(30.5, 18))
    _oil_product_tank(p, *at(36.5, 17.5), 5, 7, OIL_KEROSENE)
    _oil_furnace(p, *at(24.5, 9), 12)
    for u, v, wide, tall in ((35.5, 10.5, 6, 7.5), (36.5, 4.5, 4.5, 5.5)):
        _oil_product_tank(p, *at(u, v), wide, tall, OIL_AMBER)
    _oil_loading_rack(p, at(3, 5), 23.5, (3.5, 12.5, 21.5))
    site.siding((0, 2), 39)
    for u in (6.5, 15.5, 24.5, 33.5):
        _oil_wagon(p, *at(u, 2), OIL_WAGON)
    return p.sprite()


def mega_refinery() -> Sprite:
    """A great oil refinery, the showpiece of the map, 43 by 38 m: a wall of five distillation
    columns of dark steel and rust up to 54 m tall bridged by walkways at three levels, a fat
    vacuum column and three more columns before them, all ringed with catwalks and laced with
    pipes and pipe racks; an open structure of heat exchangers and a catalytic cracker with its
    regenerator, reactor and stack, on kerbed concrete; a long brick furnace with its fire doors
    glowing and its stack; two big black crude tanks under shallow domes with stairs winding up
    them inside their concrete bund; two ball tanks of gas and two product tanks banded amber; a
    loading rack with its amber lamp over three of four tank wagons on its siding; a tarmac road
    coming in up the side; and two flares burning at the back."""
    m = METRE
    p = Painter(70, 104, (35, 78))
    site = _RefSite(p, (21.5, 19))
    at = site.at
    bund = (-3, 5.6, 16.2, 37.2)
    for u, v in ((2.5, 41), (12, 41.5)):
        site.lay(_ref_round(u, v, 2.6, 12), "gravel", seed=9)
    site.ballast((0, 2), 37.5)
    site.lay(_ref_box(16.5, 5.9, 31.6, 12.1), "concrete", kerb=True, seed=1)
    yard = [(32.2, 4.4), (39.8, 4.4), (42.8, 7.6), (42.8, 24.2), (36.4, 24.2), (36.4, 12.2)]
    site.lay([*yard, (32.2, 11.6)], "concrete", kerb=True, seed=5)
    block = [(19.8, 15.8), (36, 15.8), (36, 24.8), (42.8, 24.8), (42.8, 37.8), (19.8, 37.8)]
    site.lay(block, "concrete", kerb=True, seed=2)
    site.lay(_ref_box(42.4, -16, 45.2, 29), "asphalt", kerb=True, seed=3)
    site.lay(_ref_round(30, 13.5, 2.6), "concrete", kerb=True, seed=4)
    for u, v, r in ((21, 7.5, 1.6), (36, 29, 1.3), (26.5, 16.8, 1.2), (34, 6.5, 1.1)):
        site.stain(u, v, r)
    _oil_flare(p, *at(2.5, 41), 44)
    _oil_flare(p, *at(12, 41.5), 34)
    site.bund_back(bund)
    _ref_crude_tank(p, *at(8.5, 29.5), 13, 9)
    site.wall((-3, 22.5), (16.2, 22.5))
    _ref_crude_tank(p, *at(7.6, 14), 16, 10)
    site.bund_front(bund)
    wall = [at(u, v) for u, v in ((21.5, 34.5), (26.5, 35.5), (31.5, 34.5), (36.5, 35.5), (41, 34))]
    sizes = (
        (3.4, 36, OIL_STEEL),
        (4, 54, OIL_STEEL),
        (3, 44, OIL_WEATHERED),
        (3.4, 38, OIL_STEEL),
        (2.4, 28, OIL_WEATHERED),
    )
    for k, (foot, (wide, tall, metal)) in enumerate(zip(wall, sizes, strict=True)):
        _oil_column(p, *foot, wide, tall, metal)
        if k:
            gap = (sizes[k - 1][0] / 2, wide / 2)
            for z in (10, 22, 32)[: 1 + (tall > 30) + (tall > 40)]:
                _oil_link(p, wall[k - 1], foot, gap, z)
            _oil_link(p, wall[k - 1], foot, gap, 16, OIL_BLACK if k % 2 else OIL_RUST)
    _oil_rack(p, at(19.5, 30), at(42, 30), _iso(0, 0, 0, 1.6 * m), 8, OIL_PIPES)
    _oil_rack(
        p, at(18, 7), at(18, 37), _iso(0, 0, 1.4 * m, 0), 6.5, (OIL_BLACK, OIL_AMBER, OIL_RUST)
    )
    vac, g, h, i = at(23.5, 25.5), at(29.5, 26.5), at(34, 26), at(39, 25.5)
    _oil_link(p, wall[1], g, (2, 1.5), 26)
    _oil_column(p, *g, 3, 40, OIL_WEATHERED)
    _oil_link(p, g, h, (1.5, 1.4), 14)
    _oil_column(p, *h, 2.8, 32)
    _oil_link(p, h, i, (1.4, 1.5), 11, OIL_ALUMINIUM)
    _oil_column(p, *i, 3, 26, OIL_WEATHERED)
    _oil_link(p, vac, g, (3.3, 1.5), 20)
    _oil_column(p, *vac, 6.5, 30)
    _oil_frame(p, *at(24.5, 18.5), 7, 5)
    _oil_cracker(p, *at(33, 19.5))
    _oil_sphere(p, *at(40, 20.5), 6)
    _oil_product_tank(p, *at(30, 13.5), 4, 6, OIL_KEROSENE)
    _oil_sphere(p, *at(40, 13), 6)
    _oil_furnace(p, *at(23.5, 9), 14)
    _oil_product_tank(p, *at(36, 8), 6, 7.5, OIL_AMBER)
    _oil_loading_rack(p, at(2.5, 5), 25.5, (3, 12, 21))
    site.siding((0, 2), 37.5)
    for u in (5.5, 14.5, 23.5, 32.5):
        _oil_wagon(p, *at(u, 2), OIL_WAGON)
    return p.sprite()
