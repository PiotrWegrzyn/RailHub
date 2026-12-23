"""Parts the bigger steam engines share up close, on top of `engine_parts.py`: lined bands round a boiler, a clad cylinder with
its covers, steam pipes, washout plugs, a smokebox door's bright straps, buffers and lamps. In metres, x forward, y to the
left and z up from the rails, as in the kit.
"""

import math
from collections.abc import Callable, Sequence
from itertools import pairwise

from engine_parts import FORGED, axlebox
from mathutils import Vector
from train_kit import BLACK, STEEL, Outline, Paint, Point, Train, around, rounded, spaced
from train_parts import heads, leaf_spring, nut

LINE = Paint((226, 226, 214))
GLASS = Paint((250, 240, 208), "glass")


def lined_band(
    t: Train,
    x: float,
    r: float,
    z: float,
    black: Paint,
    white: Paint | None = LINE,
    wide: float = 0.05,
    edge: float = 0.009,
    foot: float | None = None,
) -> None:
    """A band round a boiler with a fine line along either edge of it. Over a firebox it comes down straight to `foot`."""
    half = wide / 2
    rows = [(-half, half, 0.004, black)]
    if white:
        rows += [(-half - edge, -half, 0.0045, white), (half, half + edge, 0.0045, white)]
    around_ = {} if foot is None else {"start": -90.0, "sweep": 180.0}
    with t.fine():
        for a, b, up, paint in rows:
            line = [(a, r - 0.004), (a, r + up), (b, r + up), (b, r - 0.004)]
            t.turned((x, 0, z), (x + 1, 0, z), line, paint, 64, caps=False, **around_)
            if foot is not None:
                for s in (-1, 1):
                    t.box(
                        (x + a, x + b),
                        tuple(sorted((s * (r - 0.004), s * (r + up)))),
                        (foot, z),
                        paint,
                    )
    far = max(0.072, wide + 2 * edge)
    line = [
        (-far / 2, r - 0.004),
        (-far / 2, r + 0.002),
        (far / 2, r + 0.002),
        (far / 2, r - 0.004),
    ]
    t.turned(
        (x, 0, z),
        (x + 1, 0, z),
        line,
        black.towards(white or black, 0.22),
        48,
        caps=False,
        **around_,
    )
    if foot is not None:
        for s in (-1, 1):
            t.box(
                (x - far / 2, x + far / 2),
                tuple(sorted((s * (r - 0.004), s * (r + 0.002)))),
                (foot, z),
                black.towards(white or black, 0.22),
            )


def plug(t: Train, at: Point, way: Point, r: float = 0.04, paint: Paint = BLACK) -> None:
    """A washout plug in a boiler's cladding: a ring round a hole and the square of the plug in it."""
    p, out = Vector(at), Vector(way).normalized()
    with t.fine():
        t.turned(
            p,
            p + out,
            [(0.0, 1.35 * r), (0.006, 1.3 * r), (0.006, r), (-0.012, r), (-0.012, 0.0)],
            paint,
            18,
            caps=False,
        )
        t.nut(p - out * 0.012, p + out * 0.012, 0.45 * r, STEEL)


def clad_cylinder(
    t: Train,
    x: tuple[float, float],
    shape: Outline,
    bore: tuple[float, float, float],
    chest: tuple[float, float, float] | None,
    paint: Paint,
    cover: Paint = STEEL,
    studs: int = 14,
) -> None:
    """A cylinder on the left in its sheet iron casing, whose section is `shape` (y, z), with the covers of the cylinder at `bore` (y,
    z, r) and of the valve over it at `chest`."""
    a, b = x
    t.sheet("front", shape, (a, b), paint, bevel=0.012)
    for (y, z, r), deep in ((bore, 0.075), *(((chest, 0.11),) if chest else ())):
        front = [
            (0.0, r + 0.035),
            (0.03, r + 0.035),
            (0.034, r + 0.02),
            (0.045, r),
            (deep, 0.9 * r),
            (deep + 0.03, 0.62 * r),
            (deep + 0.042, 0.3 * r),
            (deep + 0.044, 0.0),
        ]
        t.turned((b, y, z), (b + 1, y, z), front, cover, 40, caps=False)
        with t.fine():
            for p in around((b + 0.032, y, z), (1, 0, 0), r + 0.012, studs):
                nut(t, p, (1, 0, 0), cover.shaded(0.8), 0.014)
        back = [
            (0.0, r + 0.03),
            (0.028, r + 0.03),
            (0.034, r),
            (0.05, 0.45 * r),
            (0.13, 0.4 * r),
            (0.15, 0.24 * r),
            (0.15, 0.0),
        ]
        t.turned((a, y, z), (a - 1, y, z), back, cover.shaded(0.8), 32, caps=False)


def jacket(
    bore: tuple[float, float, float], chest: tuple[float, float, float], more: float = 0.0
) -> Outline:
    """The outline of the sheet iron round a cylinder at `bore` (y, z, r) and the valve over it at `chest`, for `clad_cylinder`."""
    (y0, z0, r0), (y1, z1, r1) = bore, chest
    r0, r1 = r0 + more, r1 + more
    far = math.hypot(y1 - y0, z1 - z0)
    way = math.atan2(z1 - z0, y1 - y0)
    open_ = math.acos((r0 - r1) / far)
    low = [way + open_ + (math.tau - 2 * open_) * k / 26 for k in range(27)]
    high = [way - open_ + 2 * open_ * k / 16 for k in range(17)]
    line = [(y0 + r0 * math.cos(a), z0 + r0 * math.sin(a)) for a in low]
    return line + [(y1 + r1 * math.cos(a), z1 + r1 * math.sin(a)) for a in high]


def boxpok(
    t: Train,
    r: float,
    at: float,
    paint: Paint,
    n: int = 12,
    big: tuple[float, float] = (0.095, 0.062),
    small: tuple[float, float] | None = None,
    y: tuple[float, float] = (0.05, 0.112),
) -> None:
    """The face of a cast disc wheel with oval holes round it, for `dress` of `Train.wheels`: `r` is how far out it goes, `at` how
    far out the holes lie, `big` and `small` how long and wide every other one is, half of each."""
    holes = []
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        long, wide = big if k % 2 or small is None else small
        c, s = math.cos(a), math.sin(a)
        oval = [
            (long * math.cos(b), wide * math.sin(b)) for b in [math.tau * m / 12 for m in range(12)]
        ]
        holes.append([(at * c + u * c - v * s, at * s + u * s + v * c) for u, v in oval])
    ring = [(r * math.cos(a), r * math.sin(a)) for a in [math.tau * m / 48 for m in range(48)]]
    t.sheet("side", ring, y, paint, holes)


def flute(
    t: Train, p: Vector, q: Vector, y: float, clear: float, high: float, paint: Paint
) -> None:
    """The painted bottom of a rod's flute between two pins (x, z), on the left at `y`, ending `clear` short of either."""
    way = (q - p).normalized()
    a, b, n = p + way * clear, q - way * clear, Vector((-way.y, way.x)) * high / 2
    corners = [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)]
    t.sheet("side", corners, (y - 0.02, y + 0.0015), paint)


def steam_pipe(t: Train, foot: Point, top: Point, r: float, paint: Paint) -> None:
    """A thick pipe from a smokebox's side down to a cylinder, between two bolted flanges."""
    a, b = Vector(foot), Vector(top)
    way = (b - a).normalized()
    long = (b - a).length
    line = [
        (-0.06, r * 1.1),
        (0.0, r * 1.08),
        (0.06, r),
        (long - 0.06, r),
        (long, r * 1.12),
        (long + 0.08, r * 1.2),
    ]
    t.turned(a, b, line, paint, 32, caps=False)
    t.turned(
        a, b, [(-0.02, 1.38 * r), (0.018, 1.38 * r), (0.018, r)], paint.shaded(1.15), 32, caps=False
    )
    with t.fine():
        for p in around(a + way * 0.018, way, 1.24 * r, 8):
            nut(t, p, tuple(way), paint.shaded(1.4), 0.018)


def door_straps(
    t: Train,
    x: float,
    z: float,
    r: float,
    deep: float,
    heights: Sequence[float],
    hinge: int,
    paint: Paint = STEEL,
    wide: float = 0.062,
) -> None:
    """The bright straps a dished smokebox door hangs by, over those `smokebox_door` draws."""
    out = lambda q: deep * math.sqrt(max(0.0, 1 - (q / r) ** 2 * 0.94)) + 0.012
    for h in heights:
        half = math.sqrt(max(0.0, r * r - h * h))
        ys = [hinge * (r + 0.05 - (r + 0.05 + 0.7 * half) * k / 10) for k in range(11)]
        path = [(x + out(min(r, math.hypot(q, h))) + 0.016, q, z + h) for q in ys]
        t.bar(path, 0.016, wide, paint, (0, 0, 1))
        with t.fine():
            for k in (2, 5, 9):
                nut(
                    t,
                    (path[k][0] + 0.008, path[k][1], path[k][2]),
                    (1, 0, 0),
                    paint.shaded(0.8),
                    0.015,
                )


def buffer(
    t: Train,
    x: float,
    y: float,
    z: float,
    way: int,
    stock: Paint,
    steel: Paint = STEEL,
    reach: float = 0.5,
    r: float = 0.2,
    base: float = 0.19,
) -> None:
    """A round sprung buffer in a stepped stock on its base plate, with a head slightly domed."""
    line = [
        (0.0, base), (0.03, base), (0.036, 0.72 * base), (0.06, 0.66 * base), (0.52 * reach, 0.56 * base), (0.52 * reach, 0.66 * base),
        (0.58 * reach, 0.66 * base), (0.58 * reach, 0.4 * base),
    ]  # fmt: skip
    t.turned((x, y, z), (x + way, y, z), line, stock, 28, caps=False)
    ram = [
        (0.56 * reach, 0.4 * base),
        (reach - 0.05, 0.38 * base),
        (reach - 0.035, 0.8 * r),
        (reach - 0.03, r),
        (reach - 0.008, r),
        (reach, 0.94 * r),
        (reach + 0.012, 0.5 * r),
        (reach + 0.015, 0.0),
    ]
    t.turned((x, y, z), (x + way, y, z), ram, steel, 32, caps=False)
    with t.fine():
        for p in around((x + way * 0.03, y, z), (1, 0, 0), 0.86 * base, 4, 45.0):
            nut(t, p, (way, 0, 0), stock.shaded(1.3), 0.02)


def head_lamp(
    t: Train,
    x: float,
    y: float,
    z: float,
    way: int,
    paint: Paint,
    lens: Paint = GLASS,
    high: float = 0.3,
) -> None:
    """A British engine's oil lamp on its iron: a square body with a round top and a chimney, a bail over it and a big lens."""
    w = 0.085
    t.box((x - 0.075, x + 0.075), (y - w, y + w), (z, z + 0.62 * high), paint, 0.012)
    t.turned(
        (x, y, z + 0.6 * high),
        (x, y, 9),
        [
            (0.0, 0.075),
            (0.035, 0.07),
            (0.05, 0.045),
            (0.09, 0.042),
            (0.095, 0.056),
            (0.115, 0.05),
            (0.12, 0.0),
        ],
        paint,
        16,
        caps=False,
    )
    at = Vector((x + way * 0.075, y, z + 0.3 * high))
    t.turned(
        at,
        at + Vector((way, 0, 0)),
        [(0.0, 0.062), (0.03, 0.062), (0.034, 0.05), (0.012, 0.048)],
        FORGED,
        18,
        caps=False,
    )
    t.turned(
        at,
        at + Vector((way, 0, 0)),
        [(0.012, 0.048), (0.026, 0.028), (0.03, 0.0)],
        lens,
        16,
        caps=False,
    )
    with t.fine():
        bail = [
            (x, y - w, z + 0.45 * high),
            (x, y - w - 0.012, z + 0.95 * high),
            (x, y, z + 1.18 * high),
            (x, y + w + 0.012, z + 0.95 * high),
            (x, y + w, z + 0.45 * high),
        ]
        t.pipe(bail, 0.007, FORGED, 6, 0.04)
        for s in (-1, 1):
            t.turned(
                (x, y + s * w, z + 0.3 * high),
                (x, y + s * 9, z + 0.3 * high),
                [(0.0, 0.04), (0.012, 0.038), (0.014, 0.0)],
                lens,
                12,
                caps=False,
            )
    t.box((x - 0.018, x + 0.018), (y - 0.04, y + 0.04), (z - 0.1, z), FORGED)


def ring_rivets(
    t: Train,
    x: float,
    z: float,
    r: float,
    paint: Paint,
    step: float = 0.1,
    size: float = 0.012,
    low: float = 0.0,
) -> None:
    """A row of rivets round a barrel, those over `low` alone."""
    spots = [p for p in around((x, 0, z), (1, 0, 0), r, round(math.tau * r / step)) if p.z > low]
    for p in spots:
        heads(t, [p], (0, p.y, p.z - z), paint, size)


def gresley_frame(
    t: Train, wheels: Sequence[float], ends: tuple[float, float], frame: Paint, top: float = 1.22
) -> None:
    """The deep plates outside the wheels of the LNER's eight-wheeled tenders, cut out between the axles, with their boxes,
    springs and brake rods. `wheels` go from the front back, `ends` are where the plates begin and end."""
    back, front = ends
    holes = [
        rounded([(x - 0.42, 0.84), (x + 0.42, 0.84), (x + 0.36, 1.12), (x - 0.36, 1.12)], 0.09, 4)
        for x in ((a + b) / 2 for a, b in pairwise(wheels))
    ]
    foot = [(back, 0.98), (min(back + 0.28, wheels[-1] - 0.4), 0.78)]
    for x in reversed(wheels):
        foot += [
            (x - 0.36, 0.76), (x - 0.24, 0.42), (x - 0.2, 0.42), (x - 0.2, 0.9),
            (x + 0.2, 0.9), (x + 0.2, 0.42), (x + 0.24, 0.42), (x + 0.36, 0.76),
        ]  # fmt: skip
    foot += [(max(front - 0.35, wheels[0] + 0.4), 0.78), (front, 0.98), (front, top), (back, top)]
    with t.both_sides():
        t.sheet("side", foot, (1.2, 1.232), frame, holes, bevel=0.004)
        with t.fine():
            row = spaced((back + 0.08, 1.232, top - 0.04), (front - 0.07, 1.232, top - 0.04), 0.16)
            heads(t, row, (0, 1, 0), frame.shaded(1.4), 0.012)
        for x in wheels:
            axlebox(t, x, 0.61, (1.19, 1.39), 0.34, 0.36, frame)
            leaf_spring(t, x, (1.26, 1.345), 1.02, 0.5, (0.76, 0.99), frame, leaves=9)
            for u in (-0.5, 0.5):
                t.box((x + u - 0.02, x + u + 0.02), (1.23, 1.36), (0.98, 1.1), frame, 0.005)
        t.tube((back + 0.18, 1.12, 0.3), (front - 0.55, 1.12, 0.3), 0.02, FORGED, 8)


def radius_of(line: Sequence[tuple[float, float]]) -> Callable[[float], float]:
    """How big round a barrel is at a place along it, by its outline."""

    def at(x: float) -> float:
        for (a, p), (b, q) in pairwise(line):
            if a <= x <= b:
                return p + (q - p) * (x - a) / (b - a)
        return line[0][1] if x < line[0][0] else line[-1][1]

    return at


def recoloured(
    old: tuple[int, int, int], new: Paint, spread: float = 0.09
) -> Callable[[tuple[int, int, int], Paint], Paint]:
    """A `paint` for `Old.draw` that gives everything of one hue in the old drawing, lighter or darker, a new paint of that depth."""
    whole = sum(old)

    def paint(rgb: tuple[int, int, int], look: Paint) -> Paint:
        share = sum(rgb) / whole
        if share > 0.2 and all(
            abs(c - o * share) <= spread * 255 * share for c, o in zip(rgb, old, strict=True)
        ):
            return Paint(tuple(min(255, c * share) for c in new.rgb), look.finish)
        return look

    return paint
