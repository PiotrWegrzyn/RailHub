"""What motor cars, buses and lorries (railroads.ui.pixel.art.motor_cars, early_motors, buses,
lorries) are put together from, as lit models in metres: bodies pressed out of steel with their
glass, wheels in their arches, mudguards, bumpers, lamps and number plates."""

import bisect
import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import (
    Coat,
    across,
    cross,
    limb,
    loft,
    panel,
    sheen,
    tyred,
    unit,
)

CHROME = Paint((206, 210, 214))
DARK = Paint((40, 40, 44))
RUBBER = Paint((46, 45, 46))
GLASS: RGB = (70, 84, 98)
LAMP = Paint((246, 240, 214))
TAIL = Paint((196, 36, 32))
AMBER = Paint((232, 142, 40))
WHITE: RGB = (236, 234, 226)


@dataclass(frozen=True)
class Body:
    """A car's pressed body, as lines along its length from its tail to its nose: for each place
    along it how high its sill, its shoulder and the middle of its bonnet or boot lie and how far
    out its side reaches."""

    # (u, sill, shoulder, crown, half width)
    stations: tuple[tuple[float, float, float, float, float], ...]
    # Its glasshouse: where the rear and front screens start at the shoulder and end at the roof,
    # how high each is, and how far out the glass stands at the shoulder and at the roof.
    glass: tuple[float, float, float, float]
    roof: float
    waist: float
    out: Flat
    # Where the pillars between its side windows stand, as shares of the way along them.
    pillars: tuple[float, ...]
    wheels: tuple[float, float, float]
    tyre: float = 0.165
    # How much of the top of each wheel, rear and front, the arch covers.
    covered: Flat = (0.12, 0.0)
    crown: float = 0.09
    doors: tuple[float, ...] = ()


@dataclass(frozen=True)
class Finish:
    """How a car is painted and what is fixed to it."""

    paint: RGB
    roof: RGB | None = None
    lower: RGB | None = None
    shine: float = 0.62
    rims: RGB = (214, 214, 210)
    whitewalls: bool = False
    strip: float | None = None
    chrome: bool = True
    extras: tuple[str, ...] = field(default=())


def _section(station: tuple[float, float, float, float, float]) -> list[Vec]:
    """The outline of a body at one place along it, from its left sill over the top to its right
    and back under it."""
    u, sill, shoulder, crown, wide = station
    tall = shoulder - sill
    half = [
        (wide * 0.80, sill),
        (wide * 0.95, sill + tall * 0.10),
        (wide * 0.995, sill + tall * 0.38),
        (wide, sill + tall * 0.62),
        (wide * 0.985, sill + tall * 0.86),
        (wide * 0.93, shoulder),
        (wide * 0.74, shoulder + (crown - shoulder) * 0.52),
        (wide * 0.40, shoulder + (crown - shoulder) * 0.88),
    ]
    right = [(u, v, z) for v, z in half]
    left = [(u, -v, z) for v, z in reversed(half)]
    return [*right, (u, 0.0, crown), *left]


class Side:
    """The side of a body, to fix things to: how far out it stands anywhere along it and up it."""

    def __init__(self, body: Body) -> None:
        self.stations = body.stations

    def at(self, u: float, z: float) -> float:
        for one, two in zip(self.stations, self.stations[1:], strict=False):
            if one[0] <= u <= two[0]:
                t = (u - one[0]) / ((two[0] - one[0]) or 1.0)
                mixed = tuple(a + (b - a) * t for a, b in zip(one, two, strict=True))
                return self._out(mixed, z)  # type: ignore[arg-type]
        return self._out(self.stations[0] if u < self.stations[0][0] else self.stations[-1], z)

    @staticmethod
    def _out(station: tuple[float, float, float, float, float], z: float) -> float:
        half = _section(station)[:8]
        for (_, v0, z0), (_, v1, z1) in itertools.pairwise(half):
            if z0 <= z <= z1:
                return v0 + (v1 - v0) * (z - z0) / ((z1 - z0) or 1.0)
        return half[0][1] if z < half[0][2] else half[-1][1]

    def line(self, points: Sequence[Flat], off: float = 0.006, steps: int = 5) -> list[Vec]:
        """A line over the side through (along, up) `points`, `off` metres out from it."""
        path: list[Vec] = []
        for (u0, z0), (u1, z1) in itertools.pairwise(points):
            for k in range(steps + 1):
                t = k / steps
                u, z = u0 + (u1 - u0) * t, z0 + (z1 - z0) * t
                path.append((u, self.at(u, z) + off, z))
        return path


def _along(
    s: Scene, path: Sequence[Vec], side: float, wide: float, paint: Paint, high: float
) -> None:
    """A strip laid along a line on one side."""
    with s.thin():
        for (u0, v0, z0), (u1, v1, z1) in itertools.pairwise(path):
            if math.dist((u0, z0), (u1, z1)) > 1e-4:
                s.bar((u0, side * v0, z0), (u1, side * v1, z1), wide, paint, high)


def shell(s: Scene, body: Body, finish: Finish) -> Side:
    """A car's body with its wheels, arches and seams."""
    side = Side(body)
    upper = sheen(s, finish.paint, finish.shine)
    lower = sheen(s, finish.lower or finish.paint, finish.shine)

    def coat(i: int, j: int, normal: Vec) -> Paint:
        return lower(i, j, normal) if j <= 2 or j >= 13 else upper(i, j, normal)

    sections = [_section(one) for one in body.stations]
    s.thing()
    loft(s, sections, coat)
    for section, way in ((sections[0], (-1.0, 0.0, 0.0)), (sections[-1], (1.0, 0.0, 0.0))):
        panel(s, section, upper(0, 0, way), way)
    rear, front, radius = body.wheels
    seam = Paint(finish.paint).toned(0.55)
    for at, cover in ((rear, body.covered[0]), (front, body.covered[1])):
        for way in (-1.0, 1.0):
            out = side.at(at, radius * 1.3)
            arch = [
                (
                    at + radius * 1.13 * math.cos(math.pi * k / 12),
                    way * (out + 0.004),
                    radius + radius * 1.13 * math.sin(math.pi * k / 12),
                )
                for k in range(13)
            ]
            floor = body.stations[len(body.stations) // 2][1] + 0.03
            arch = [spot for spot in arch if spot[2] >= floor]
            arch = [(arch[0][0], arch[0][1], floor), *arch, (arch[-1][0], arch[-1][1], floor)]
            panel(s, arch, DARK.toned(0.7), (0, way, 0))
            tyred(
                s,
                (at, way * (out - body.tyre / 2 + 0.012), radius),
                radius,
                body.tyre,
                Paint(finish.rims),
                CHROME,
                tyre=RUBBER,
                wall=Paint((232, 228, 218)) if finish.whitewalls else None,
            )
            if cover:
                top = radius * 2 * (1 - cover)
                brow = [(u, way * (out + 0.024), z) for u, _, z in arch[1:-1] if z >= top]
                if len(brow) > 2:
                    paint = (lower if finish.lower else upper)(0, 3, (0.0, way, 0.0))
                    panel(s, brow, paint, (0, way, 0))
    for way in (-1.0, 1.0):
        for u in body.doors:
            station = min(body.stations, key=lambda one: abs(one[0] - u))
            _along(
                s,
                side.line([(u, station[1] + 0.06), (u, station[2] - 0.01)]),
                way,
                0.014,
                seam,
                0.014,
            )
        if body.doors:
            low = body.stations[len(body.stations) // 2][1] + 0.06
            _along(
                s, side.line([(body.doors[0], low), (body.doors[-1], low)]), way, 0.014, seam, 0.014
            )
            for u in body.doors[1:]:
                handle = body.waist - 0.10
                spot = side.at(u - 0.12, handle)
                s.box(
                    (u - 0.21, u - 0.07),
                    (way * spot - 0.012, way * spot + 0.022 * way + 0.012),
                    (handle - 0.012, handle + 0.014),
                    CHROME,
                )
        if finish.strip is not None:
            ends = body.stations[1][0], body.stations[-2][0]
            _along(
                s,
                side.line([(ends[0], finish.strip), (ends[1], finish.strip)], 0.008, 12),
                way,
                0.02,
                CHROME,
                0.026,
            )
    return side


def glasshouse(s: Scene, body: Body, finish: Finish, tint: RGB = GLASS) -> None:
    """The windows of a car with their pillars, and its roof."""
    rear0, rear1, front1, front0 = body.glass
    low, high = body.waist - 0.03, body.roof - body.crown * 0.55
    wide, narrow = body.out
    paint = sheen(s, finish.roof or finish.paint, finish.shine)
    frame = Paint(finish.roof or finish.paint)
    s.thing()
    for way in (-1.0, 1.0):
        outline = [
            (rear0, way * wide, low),
            (front0, way * wide, low),
            (front1, way * narrow, high),
            (rear1, way * narrow, high),
        ]
        normal = (0.0, way, (wide - narrow) / (high - low))
        panel(s, outline, paint(0, 0, unit(normal)), normal)

        def spot(share: float, up: float, off: float, way: float = way) -> Vec:
            a = rear0 + (rear1 - rear0) * up
            b = front0 + (front1 - front0) * up
            return (
                a + (b - a) * share,
                way * (wide + (narrow - wide) * up + off),
                low + (high - low) * up,
            )

        bounds = [0.0, *body.pillars, 1.0]
        for k, (a, b) in enumerate(itertools.pairwise(bounds)):
            long = front0 - rear0
            gap = 0.035 / long
            left, right = a + (gap * 1.7 if k == 0 else gap), b - (gap * 1.5 if b == 1.0 else gap)
            pane = [
                spot(left, 0.13, 0.006),
                spot(right, 0.13, 0.006),
                spot(right, 0.90, 0.006),
                spot(left, 0.90, 0.006),
            ]
            panel(s, pane, _pane(tint, way, 0.0), (0, way, 0.2))
            middle = left + (right - left) * 0.42
            shine = [
                spot(middle, 0.13, 0.009),
                spot(middle + (right - left) * 0.22, 0.13, 0.009),
                spot(middle + (right - left) * 0.42, 0.90, 0.009),
                spot(middle + (right - left) * 0.20, 0.90, 0.009),
            ]
            panel(s, shine, _pane(tint, way, 0.0).toned(1.34), (0, way, 0.2))
            if finish.chrome:
                with s.thin():
                    s.bar(spot(left, 0.11, 0.012), spot(right, 0.11, 0.012), 0.016, CHROME)
    for u0, u1, way in ((rear0, rear1, -1.0), (front0, front1, 1.0)):
        outline = [(u0, -wide, low), (u0, wide, low), (u1, narrow, high), (u1, -narrow, high)]
        tilt = unit((way * (high - low), 0.0, abs(u0 - u1)))
        panel(s, outline, frame.toned(0.95), tilt)

        def glass(
            across: float, up: float, off: float, u0: float = u0, u1: float = u1, tilt: Vec = tilt
        ) -> Vec:
            half = wide + (narrow - wide) * up
            return (
                u0 + (u1 - u0) * up + tilt[0] * off,
                across * half,
                low + (high - low) * up + tilt[2] * off,
            )

        screen = [
            glass(-0.91, 0.13, 0.006),
            glass(0.91, 0.13, 0.006),
            glass(0.89, 0.91, 0.006),
            glass(-0.89, 0.91, 0.006),
        ]
        panel(s, screen, _pane(tint, way, 1.0), tilt)
        gleam = [
            glass(-0.45, 0.13, 0.009),
            glass(-0.05, 0.13, 0.009),
            glass(0.30, 0.91, 0.009),
            glass(-0.12, 0.91, 0.009),
        ]
        panel(s, gleam, _pane(tint, way, 1.0).toned(1.28), tilt)
        if way > 0:
            with s.thin():
                for across in (-0.55, 0.12):
                    s.bar(glass(across, 0.10, 0.02), glass(across + 0.34, 0.42, 0.02), 0.014, DARK)
    rings = []
    for share, drop in (
        (0.0, 0.55),
        (0.07, 0.22),
        (0.25, 0.03),
        (0.55, 0.0),
        (0.82, 0.10),
        (0.95, 0.34),
        (1.0, 0.62),
    ):
        u = rear1 + (front1 - rear1) * share
        top = body.roof - body.crown * 0.9 * drop
        rings.append(
            [
                (u, v * narrow * 1.02, z)
                for v, z in (
                    (1.0, high - 0.02),
                    (0.99, high + (top - high) * 0.35),
                    (0.88, high + (top - high) * 0.78),
                    (0.5, high + (top - high) * 0.97),
                    (0.0, top),
                    (-0.5, high + (top - high) * 0.97),
                    (-0.88, high + (top - high) * 0.78),
                    (-0.99, high + (top - high) * 0.35),
                    (-1.0, high - 0.02),
                )
            ]
        )
    loft(
        s, rings, paint, (paint(0, 0, (-0.8, 0.0, 0.6)), paint(0, 0, (0.8, 0.0, 0.6))), closed=False
    )


def _pane(tint: RGB, way: float, screen: float) -> Paint:
    return Paint(tint).toned(1.12 if screen else 1.0)


def disc(
    s: Scene,
    at: Vec,
    radius: float,
    way: float,
    paint: Paint,
    rim: Paint | None = CHROME,
    high: float = 1.0,
) -> None:
    """A round lamp on the nose (`way` 1) or the tail of something, in its rim."""
    u, v, z = at
    for far, out, colour in ((1.0, 0.0, rim), (0.76, 0.012, paint)):
        if colour is None:
            continue
        s.face(
            [
                (
                    u + way * out,
                    v + radius * far * math.cos(a),
                    z + radius * far * high * math.sin(a),
                )
                for a in (2 * math.pi * k / 12 for k in range(12))
            ],
            colour,
            (way, 0, 0),
        )


def bumper(
    s: Scene,
    u: float,
    half: float,
    z: float,
    way: float,
    paint: Paint = CHROME,
    thick: float = 0.055,
    wrap: float = 0.28,
) -> None:
    """A bumper across the nose or the tail, wrapped round its corners, with overriders."""
    path = [
        (u - way * wrap, -half, z),
        (u - way * 0.06, -half * 0.97, z),
        (u, -half * 0.80, z),
        (u + way * 0.02, 0.0, z),
    ]
    path += [(a, -b, c) for a, b, c in reversed(path[:-1])]
    limb(s, path, [thick] * len(path), paint, 6, ends=True)
    for side in (-0.42, 0.42):
        s.box(
            (u - 0.03, u + 0.05 * way + 0.03),
            (half * side - 0.035, half * side + 0.035),
            (z - 0.08, z + 0.10),
            paint,
        )


def plate(s: Scene, u: float, z: float, way: float, paint: RGB = (240, 238, 226)) -> None:
    s.face(
        [(u, -0.24, z - 0.055), (u, 0.24, z - 0.055), (u, 0.24, z + 0.055), (u, -0.24, z + 0.055)],
        Paint(paint),
        (way, 0, 0),
    )
    s.face(
        [
            (u + way * 0.004, -0.19, z - 0.022),
            (u + way * 0.004, 0.19, z - 0.022),
            (u + way * 0.004, 0.19, z + 0.022),
            (u + way * 0.004, -0.19, z + 0.022),
        ],
        DARK,
        (way, 0, 0),
    )


# Bodies of one skin.


def _along_line(points: Sequence[Flat], u: float) -> float:
    """How high, or how far out, a line through `points` runs at u."""
    if u <= points[0][0]:
        return points[0][1]
    for (u0, z0), (u1, z1) in itertools.pairwise(points):
        if u <= u1:
            return z0 + (z1 - z0) * (u - u0) / ((u1 - u0) or 1.0)
    return points[-1][1]


@dataclass(frozen=True)
class Shape:
    """A body pressed as one skin, by lines along it from its tail to its nose, each through points
    (how far along, how high or how far out): how high its top runs, over the boot, the rear
    screen, the roof, the windscreen and the bonnet, how high its shoulder and its sill, how far
    out its sides stand at the shoulder, and how far out its top reaches before it turns down."""

    top: tuple[Flat, ...]
    waist: tuple[Flat, ...]
    sill: tuple[Flat, ...]
    side: tuple[Flat, ...]
    roof: tuple[Flat, ...]
    # How far under its top the edge of the roof lies.
    edge: float = 0.07
    # How far its sides are drawn in at the sill.
    tucked: float = 0.10

    def stations(self) -> list[float]:
        """Where its cross sections lie: at every point of every line."""
        lines = (self.top, self.waist, self.sill, self.side, self.roof)
        found = sorted({round(u, 4) for line in lines for u, _ in line})
        return [u for k, u in enumerate(found) if k == 0 or u - found[k - 1] > 0.004]

    def half(self, u: float) -> list[Vec]:
        """The right half of the cross section at u, from its sill to the middle of its top."""
        top, waist, sill = (_along_line(line, u) for line in (self.top, self.waist, self.sill))
        wide, roof = _along_line(self.side, u), _along_line(self.roof, u)
        edge = min(self.edge, max(0.0, top - waist) * 0.5)
        tall = waist - sill
        return [
            (u, wide * (1 - self.tucked), sill),
            (u, wide * (1 - self.tucked * 0.2), sill + tall * 0.16),
            (u, wide, sill + tall * 0.58),
            (u, wide * 0.975, waist),
            (u, roof, top - edge),
            (u, roof * 0.64, top - edge * 0.22),
            (u, 0.0, top),
        ]


# The strips of a Shape's skin from its sill to the middle of its top: its lower and its upper
# side, its glass, and its roof or its bonnet in two.
LOW, SIDE, FLANK, GLAZED, BROW, CROWN = range(6)


class Skin:
    """The skin of a Shape, to lay windows, lamps and lines flush on it. Where it lies is told by
    how far along the car and how far up its strips: the strip and what share of the way up it."""

    def __init__(self, shape: Shape) -> None:
        self.shape = shape
        self.us = shape.stations()
        self.halves = [shape.half(u) for u in self.us]

    def _piece(self, cell: int, strip: int, upper: bool, side: float) -> _Piece:
        """One of the two flat triangles loft makes of a strip between two cross sections, on one
        side of the car."""
        one, two = self.halves[cell], self.halves[cell + 1]
        a, b, c, d = one[strip], two[strip], two[strip + 1], one[strip + 1]
        corner, along, up = (a, (a, b), (b, c)) if not upper else (a, (d, c), (a, d))
        if side < 0:
            corner, along, up = (a, (a, b), (a, d)) if not upper else (b, (d, c), (b, c))
            if upper:
                corner = (b[0] + d[0] - c[0], b[1] + d[1] - c[1], b[2] + d[2] - c[2])
        start, step, rise = (
            (corner[0], corner[1] * side, corner[2]),
            (
                along[1][0] - along[0][0],
                (along[1][1] - along[0][1]) * side,
                along[1][2] - along[0][2],
            ),
            (up[1][0] - up[0][0], (up[1][1] - up[0][1]) * side, up[1][2] - up[0][2]),
        )
        way = cross(step, rise) if side < 0 else cross(rise, step)
        return _Piece(
            start, step, rise, unit(way) if max(map(abs, way)) > 1e-9 else (0.0, side, 0.0)
        )

    def at(self, u: float, strip: float, off: float = 0.0, side: float = 1.0) -> Vec:
        """Where the skin lies, `off` metres out."""
        cell = max(0, min(len(self.us) - 2, bisect.bisect_right(self.us, u) - 1))
        k = min(int(strip), CROWN)
        p = (u - self.us[cell]) / (self.us[cell + 1] - self.us[cell])
        q = strip - k
        upper = q > p if side > 0 else p + q > 1
        return self._piece(cell, k, upper, side).at(p, q, off)

    def patch(
        self,
        s: Scene,
        u: Flat,
        strip: Flat,
        paint: Coat,
        off: float = 0.005,
        sides: Sequence[float] = (-1.0, 1.0),
        lean: Flat = (0.0, 0.0),
    ) -> None:
        """Part of the skin in a paint of its own: from u[0] to u[1], and between two heights of
        its strips, its upper corners moved along by `lean`."""
        outline = [
            (u[0], strip[0]),
            (u[1], strip[0]),
            (u[1] + lean[1], strip[1]),
            (u[0] + lean[0], strip[1]),
        ]
        with s.thin():
            for cell, (a, b) in enumerate(itertools.pairwise(self.us)):
                if b <= min(x for x, _ in outline) or a >= max(x for x, _ in outline):
                    continue
                for k in range(math.floor(strip[0]), math.ceil(strip[1])):
                    here = [((x - a) / (b - a), y - k) for x, y in outline]
                    for edge in (
                        (1.0, 0.0, 0.0),
                        (-1.0, 0.0, 1.0),
                        (0.0, 1.0, 0.0),
                        (0.0, -1.0, 1.0),
                    ):
                        here = _clipped(here, *edge)
                    for side, upper in itertools.product(sides, (False, True)):
                        cut = (1.0, -1.0, 0.0) if side > 0 else (-1.0, -1.0, 1.0)
                        if upper:
                            cut = (-cut[0], -cut[1], -cut[2])
                        part = _clipped(here, *cut)
                        if len(part) < 3:
                            continue
                        piece = self._piece(cell, k, upper, side)
                        colour = paint if isinstance(paint, Paint) else paint(0, 0, piece.way)
                        s.face([piece.at(p, q, off) for p, q in part], colour, piece.way)

    def line(self, s: Scene, points: Sequence[Flat], wide: float, paint: Paint) -> None:
        """A line over both sides through (how far along, how high up its strips) `points`."""
        with s.thin():
            for a, b in itertools.pairwise(points):
                steps = max(1, round(abs(b[0] - a[0]) / 0.4))
                for side in (-1.0, 1.0):
                    spots = [
                        self.at(
                            a[0] + (b[0] - a[0]) * k / steps,
                            a[1] + (b[1] - a[1]) * k / steps,
                            0.006,
                            side,
                        )
                        for k in range(steps + 1)
                    ]
                    for p, q in itertools.pairwise(spots):
                        s.bar(p, q, wide, paint)


@dataclass(frozen=True)
class _Piece:
    """A flat triangle of a skin: from where it starts, how it runs from one cross section to the
    next and up its strip, and which way it looks."""

    start: Vec
    along: Vec
    up: Vec
    way: Vec

    def at(self, p: float, q: float, off: float) -> Vec:
        u, v, z = (
            a + b * p + c * q + d * off
            for a, b, c, d in zip(self.start, self.along, self.up, self.way, strict=True)
        )
        return u, v, z


def _clipped(outline: Sequence[Flat], a: float, b: float, c: float) -> list[Flat]:
    """The part of a convex outline where a * x + b * y + c is not below nothing."""
    kept: list[Flat] = []
    for (x0, y0), (x1, y1) in zip(outline, [*outline[1:], *outline[:1]], strict=True):
        one, two = a * x0 + b * y0 + c, a * x1 + b * y1 + c
        if one >= 0:
            kept.append((x0, y0))
        if one * two < 0:
            t = one / (one - two)
            kept.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return kept


def pressed(s: Scene, shape: Shape, coat: Coat, lower: Coat | None = None) -> Skin:
    """The skin of a Shape, its lowest strip in a paint of its own if given."""
    skin = Skin(shape)
    sections = []
    for u in skin.us:
        right = shape.half(u)
        sections.append([*right, *((x, -v, z) for x, v, z in reversed(right[:-1]))])

    def painted(i: int, j: int, way: Vec) -> Paint:
        one = lower if lower is not None and j in (0, 1, 10, 11) else coat
        return one if isinstance(one, Paint) else one(i, j, way)

    s.thing()
    loft(s, sections, painted)
    for section, way in ((sections[0], (-1.0, 0.0, 0.0)), (sections[-1], (1.0, 0.0, 0.0))):
        panel(s, section, painted(0, 3, way), way)
    return skin


def glazed(
    s: Scene,
    skin: Skin,
    side: Sequence[Flat],
    front: Flat | None = None,
    rear: Flat | None = None,
    tint: RGB = GLASS,
    share: Flat = (0.10, 0.90),
    lean: Sequence[Flat] = (),
) -> None:
    """A car's windows: those along its sides, each from and to how far along, its windscreen and
    its rear screen, a gleam of the sky slanting over each."""
    pane, gleam = Paint(tint), Paint(tint).toned(1.34)
    for n, (a, b) in enumerate(side):
        skew = lean[n] if n < len(lean) else (0.0, 0.0)
        skin.patch(s, (a, b), (GLAZED + share[0], GLAZED + share[1]), pane, lean=skew)
        m, long = a + (b - a) * 0.34, b - a
        streak = (m, m + long * 0.20)
        skin.patch(
            s, streak, (GLAZED + share[0], GLAZED + share[1]), gleam, 0.009, lean=(long * 0.16,) * 2
        )
    for screen, tone in ((front, 1.14), (rear, 1.06)):
        if screen is None:
            continue
        skin.patch(s, screen, (BROW + 0.06, CROWN + 1.0), pane.toned(tone))
        skin.patch(s, screen, (BROW + 0.30, BROW + 0.94), gleam, 0.009, (1.0,))


def on_wheels(
    s: Scene,
    shape: Shape,
    axles: Sequence[float],
    radius: float,
    rim: Paint,
    wide: float = 0.17,
    cap: Paint | None = None,
    share: float = 0.62,
    arch: float = 1.14,
    wall: Paint | None = None,
    lip: Paint | None = None,
) -> None:
    """The wheels of a Shape in dark arches cut out of its sides, with a `lip` round each if
    given."""
    for at, side in itertools.product(axles, (-1.0, 1.0)):
        out = _along_line(shape.side, at)
        floor = _along_line(shape.sill, at) - 0.01
        turns = [math.pi * k / 14 for k in range(15)]
        bow = [
            (at + radius * arch * math.cos(a), radius + radius * arch * math.sin(a)) for a in turns
        ]
        bow = [spot for spot in bow if spot[1] >= floor]
        outline = [(bow[0][0], floor), *bow, (bow[-1][0], floor)]
        panel(s, [(u, side * (out + 0.005), z) for u, z in outline], DARK.toned(0.7), (0, side, 0))
        if lip is not None:
            with s.thin():
                for (u0, z0), (u1, z1) in itertools.pairwise(bow):
                    s.bar((u0, side * (out + 0.01), z0), (u1, side * (out + 0.01), z1), 0.05, lip)
        tyred(
            s,
            (at, side * (out - wide / 2 + 0.012), radius),
            radius,
            wide,
            rim,
            cap or rim.toned(1.1),
            share,
            RUBBER,
            wall,
        )


def girdle(
    s: Scene, shape: Shape, way: float, z: Flat, paint: Paint, off: float = 0.05, reach: float = 0.5
) -> None:
    """A bumper moulded round the nose (`way` 1) or the tail of a Shape, `off` metres out from it
    and back along its sides by `reach`."""
    end = shape.stations()[-1 if way > 0 else 0]
    inside = [u for u in shape.stations() if 0.02 < (end - u) * way < reach]
    marks = [end - way * reach, *sorted(inside, key=lambda u: u * way)]
    path = [(u, _along_line(shape.side, u) + off * 0.6) for u in marks]
    path.append((end + way * off, _along_line(shape.side, end) * 0.96 + off * 0.2))
    low, high = z
    s.thing()
    ring = [*path, *((u, -v) for u, v in reversed(path))]
    for (u0, v0), (u1, v1) in itertools.pairwise(ring):
        middle = ((u0 + u1) / 2 - (end - way * reach), (v0 + v1) / 2)
        normal = (v1 - v0, u0 - u1, 0.0)
        if normal[0] * middle[0] + normal[1] * middle[1] < 0:
            normal = (-normal[0], -normal[1], 0.0)
        panel(s, [(u0, v0, low), (u1, v1, low), (u1, v1, high), (u0, v0, high)], paint, normal)
        inner = [(u0, v0 * 0.9, high), (u1, v1 * 0.9, high)]
        panel(s, [(u0, v0, high), (u1, v1, high), inner[1], inner[0]], paint.toned(1.1), (0, 0, 1))
    panel(s, [(u, v, high) for u, v in ring], paint.toned(1.08), (0, 0, 1))


def mudguard(
    s: Scene,
    line: Sequence[Flat],
    v: Flat,
    coat: Coat,
    crown: float = 0.06,
    skirt: float = 0.0,
) -> None:
    """A wing over a wheel: pressed along `line`, along the car and up, from `v[0]` by the body to
    `v[1]` at its outer edge, rounded up by `crown` between them, its outer side hanging down
    `skirt` metres. Both sides of the car get one."""
    for side in (-1.0, 1.0):
        ribs = []
        for k, (u, z) in enumerate(line):
            before, after = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
            du, dz = after[0] - before[0], after[1] - before[1]
            long = math.hypot(du, dz) or 1.0
            up = (-dz / long, du / long)
            if up[1] < 0 and abs(up[1]) > 0.2:
                up = (-up[0], -up[1])
            rib = []
            for t in (0.0, 0.22, 0.5, 0.78, 1.0):
                rise = crown * math.sin(math.pi * t) ** 0.8
                rib.append((u + up[0] * rise, side * (v[0] + (v[1] - v[0]) * t), z + up[1] * rise))
            if skirt:
                rib.append((u, side * v[1], z - skirt))
            ribs.append(rib)
        for one, two in itertools.pairwise(ribs):
            for j in range(len(one) - 1):
                corners = [one[j], two[j], two[j + 1], one[j + 1]]
                out = (
                    (one[j][0] + two[j][0]) / 2 - _middle(line)[0],
                    side * (0.4 if j >= 2 else -0.1),
                    (one[j][2] + two[j][2]) / 2 - _middle(line)[1] + 0.25,
                )
                for three in (corners[:3], [corners[0], *corners[2:]]):
                    normal = across(three)
                    if max(abs(x) for x in normal) < 1e-9:
                        continue
                    if sum(p * q for p, q in zip(normal, out, strict=True)) < 0:
                        normal = (-normal[0], -normal[1], -normal[2])
                    under = (-normal[0], -normal[1], -normal[2])
                    paint = coat if isinstance(coat, Paint) else coat(0, 0, unit(normal))
                    s.face(three, paint, normal)
                    s.face(three, paint.toned(0.5), under)


def _middle(line: Sequence[Flat]) -> Flat:
    """The point a line curves round: between its ends, as low as the lower of them."""
    return (line[0][0] + line[-1][0]) / 2, min(z for _, z in line)


def arch_over(at: float, radius: float, first: float, last: float, steps: int = 8) -> list[Flat]:
    """The line of a mudguard over a wheel at `at`, `radius` metres from its middle, from one
    angle round it to another, counted from straight ahead over the top."""
    turns = [math.radians(first + (last - first) * k / steps) for k in range(steps + 1)]
    return [(at + radius * math.cos(a), radius * 0.86 + radius * math.sin(a)) for a in turns]


def drum_lamp(s: Scene, at: Vec, radius: float, shell: Coat, rim: Paint = CHROME) -> None:
    """A headlamp in a shell of its own, looking ahead."""
    u, v, z = at
    rings = [
        [(u + far, v + radius * out * math.cos(a), z + radius * out * math.sin(a)) for a in _ROUND]
        for far, out in (
            (-radius * 1.5, 0.15),
            (-radius * 1.1, 0.62),
            (-radius * 0.4, 0.95),
            (0.0, 1.0),
        )
    ]
    loft(s, rings, shell)
    disc(s, (u + 0.004, v, z), radius, 1.0, LAMP, rim)


_ROUND = [2 * math.pi * k / 10 for k in range(10)]


def square_lamp(s: Scene, u: float, v: Flat, z: Flat, way: float, paint: Paint) -> None:
    """A lamp of flat glass on the nose (`way` 1) or the tail of something, from v[0] to v[1] out
    on both sides."""
    for side in (-1.0, 1.0):
        a, b = side * v[0], side * v[1]
        s.face([(u, a, z[0]), (u, b, z[0]), (u, b, z[1]), (u, a, z[1])], paint, (way, 0, 0))


def grille(
    s: Scene, u: float, half: float, z: Flat, bars: int, bar: Paint, back: Paint = DARK
) -> None:
    """A radiator grille across the nose: dark, with `bars` along it."""
    low, high = z
    s.face([(u, -half, low), (u, half, low), (u, half, high), (u, -half, high)], back, (1, 0, 0))
    with s.thin():
        for k in range(bars):
            at = low + (high - low) * (k + 0.5) / bars
            s.bar(
                (u + 0.008, -half, at),
                (u + 0.008, half, at),
                min(0.03, (high - low) / bars * 0.45),
                bar,
            )


def wheels_at(
    s: Scene,
    axles: Sequence[float],
    out: float,
    radius: float,
    rim: Paint,
    wide: float = 0.15,
    share: float = 0.62,
    cap: Paint | None = None,
    wall: Paint | None = None,
    spokes: int = 0,
) -> None:
    """Pairs of wheels standing clear under mudguards, their outer sides `out` metres from the
    middle, with as many wooden or wire `spokes` as given or discs."""
    for at, side in itertools.product(axles, (-1.0, 1.0)):
        middle: Vec = (at, side * (out - wide / 2), radius)
        tyred(s, middle, radius, wide, rim, cap or CHROME, share, RUBBER, wall)
        if spokes:
            spoke_gaps(s, middle, radius, wide, spokes, (0.26, share * 0.93))


def spoke_gaps(
    s: Scene, at: Vec, radius: float, wide: float, count: int, far: Flat, fill: float = 0.62
) -> None:
    """The dark gaps between the spokes of a wheel, from one share of its radius to another,
    filling `fill` of the way from each spoke to the next."""
    u, v, z = at
    out = v + math.copysign(wide / 2 + 0.018, v)
    half = math.pi / count * fill
    with s.thin():
        for k in range(count):
            a = 2 * math.pi * (k + 0.5) / count
            gap = [
                (u + radius * r * math.cos(a + turn), out, z + radius * r * math.sin(a + turn))
                for r, turn in (
                    (far[0], -half * 0.5),
                    (far[1], -half),
                    (far[1], half),
                    (far[0], half * 0.5),
                )
            ]
            s.face(gap, Paint((46, 45, 48)), (0, math.copysign(1.0, v), 0))


def old_bonnet(
    s: Scene,
    stations: Sequence[tuple[float, float, float, float]],
    coat: Coat,
    louvres: Flat | None = None,
) -> None:
    """A bonnet with upright sides and an arched top through (how far along, how far out, how low
    and how high), with louvres along its sides from one place to another."""
    rings = []
    for u, half, low, top in stations:
        right = [
            (u, half, low),
            (u, half, top - 0.16),
            (u, half * 0.78, top - 0.05),
            (u, half * 0.38, top - 0.008),
        ]
        rings.append([*right, (u, 0.0, top), *((u, -v, z) for _, v, z in reversed(right))])
    loft(s, rings, coat, closed=False)
    front = rings[-1]
    panel(s, front, DARK, (1, 0, 0))
    if louvres is not None:
        with s.thin():
            for k in range(6):
                u = louvres[0] + (louvres[1] - louvres[0]) * k / 5
                half, low, top = (
                    _along_line([(one[0], one[n]) for one in stations], u) for n in (1, 2, 3)
                )
                for side in (-1.0, 1.0):
                    s.bar(
                        (u, side * (half + 0.006), low + 0.10),
                        (u, side * (half + 0.006), top - 0.22),
                        0.022,
                        DARK,
                    )


def radiator(s: Scene, u: float, half: float, z: Flat, shell: Paint, core: Paint = DARK) -> None:
    """An upright radiator in its shell, with its cap."""
    low, high = z
    outline = [
        (-half, low),
        (half, low),
        (half, high - 0.08),
        (half * 0.6, high),
        (-half * 0.6, high),
        (-half, high - 0.08),
    ]
    s.thing()
    for (v0, z0), (v1, z1) in itertools.pairwise([*outline, outline[0]]):
        corners = [(u - 0.09, v0, z0), (u, v0, z0), (u, v1, z1), (u - 0.09, v1, z1)]
        panel(s, corners, shell, (0.0, (v0 + v1) / 2, (z0 + z1) / 2 - (low + high) / 2))
    panel(s, [(u, v, z) for v, z in outline], shell, (1, 0, 0))
    middle = (low + high) / 2
    panel(
        s,
        [(u + 0.006, v * 0.84, middle + (z - middle) * 0.84) for v, z in outline],
        core,
        (1, 0, 0),
    )
    with s.thin():
        for k in range(5):
            v = half * 0.84 * (k - 2) / 2.5
            s.bar((u + 0.012, v, low + 0.06), (u + 0.012, v, high - 0.10), 0.012, shell)
    s.lathe([(high, 0.035), (high + 0.07, 0.03)], shell, shell, (u - 0.05, 0.0), 7)


def steering(
    s: Scene, u: float, v: float, z: float, radius: float = 0.19, lean: float = 0.4
) -> None:
    """A steering wheel on its column, its middle at (u, v, z)."""
    rim = [
        (u + radius * math.sin(a) * lean, v + radius * math.cos(a), z + radius * math.sin(a) * 0.9)
        for a in (2 * math.pi * k / 12 for k in range(13))
    ]
    with s.thin():
        limb(s, rim, [0.016] * 13, DARK, 5)
        limb(s, ((u, v, z), (u + 0.34, v, z - 0.34)), (0.02, 0.02), DARK, 5)


def winding_stair(
    s: Scene, at: Flat, out: Flat, z: Flat, tin: Coat, tread: Paint, side: float = 1.0
) -> None:
    """The stair of an omnibus winding up from its platform round a quarter turn, from behind its
    body at `at` out to `out`, along and to its `side`, between two heights."""
    plain = tin if isinstance(tin, Paint) else tin(0, 0, (-1.0, 0.0, 0.0))
    (u, v), (long, wide), (low, high) = at, out, z
    turns = [math.radians(4 + 88 * n / 8) for n in range(9)]
    edge = [
        (u - long * math.sin(a), side * (v + wide * math.cos(a)), low + (high - low) * n / 8)
        for n, a in enumerate(turns)
    ]
    for (u0, v0, z0), (u1, v1, z1) in itertools.pairwise(edge):
        way = ((u0 + u1) / 2 - u, (v0 + v1) / 2 - side * v, 0.0)
        riser = [(u0, v0, z0 - 0.16), (u1, v1, z1 - 0.16), (u1, v1, z1 + 0.62), (u0, v0, z0 + 0.62)]
        panel(s, riser, plain, way)
        panel(s, riser, plain.toned(0.8), (-way[0], -way[1], 0.0))
        panel(s, [(u0, v0, z1), (u1, v1, z1), (u - 0.04, side * v, z1)], tread, (0, 0, 1))
