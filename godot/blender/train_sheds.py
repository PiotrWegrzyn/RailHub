"""The halls of iron and glass over the tracks of the trial's biggest stations, in metres: an arched roof on ribs, sheet metal along
its eaves and glass above, a louvred lantern on its ridge for the smoke and a fan of glass in each end."""

import math
import random
from itertools import pairwise
from typing import NamedTuple

from building_kit import Paint, cuts
from masonry_kit import FLOOR, Masonry
from mathutils import Vector


class Shed(NamedTuple):
    iron: Paint
    trim: Paint
    """The glazing bars, the boards at both ends and the lantern."""
    sheet: Paint
    glass: Paint
    """In the finish "window", so that the trains inside are seen through it."""


GLAZED = (0.17, 0.64)
"""From where to where the roof is of glass on each side, as shares of the way from its crown down to its springing."""
RIM = 0.5
"""How far down the side turned away from the viewer has raised bars: lower they would stand out past its edge as dots."""


def train_shed(
    b: Masonry,
    x: tuple[float, float],
    y: tuple[float, float],
    spring: float,
    rise: float,
    look: Shed,
    seed: int,
    bay: float = 5.0,
) -> None:
    """A hall from x to x over the tracks, on columns along y and y, its arch springing at `spring` and rising `rise`."""
    (x0, x1), (y0, y1) = x, y
    half, middle = (y1 - y0) / 2, (y0 + y1) / 2
    r = (half**2 + rise**2) / (2 * rise)
    lean, axis = math.asin(min(1.0, half / r)), spring + rise - r

    def at(u: float, share: float, out: float = 0.0) -> Vector:
        """A spot of the roof: how far along, from one springing (-1) to the other (1), and how far outside."""
        turn = lean * share
        return Vector((u, middle + (r + out) * math.sin(turn), axis + (r + out) * math.cos(turn)))

    bays = max(1, round((x1 - x0) / bay))
    ribs = [x0 + (x1 - x0) * k / bays for k in range(bays + 1)]
    _ribs(b, at, ribs, look, spring, y)
    _skin(b, at, x, ribs, look, seed, lean * r)
    _lantern(b, at, x, r, lean, look, seed)
    for end, way in ((x0, -1), (x1, 1)):
        _fan(b, r, axis, end, way, y, spring, rise, look)
    for row, inside in ((y0, 1), (y1, -1)):
        _columns(b, ribs, row, inside, spring, look)


def _ribs(b, at, ribs, look, spring, y) -> None:
    shares = [-1 + 2 * k / 12 for k in range(13)]
    for u in ribs:
        for s, t in pairwise(shares):
            for side in (-1, 1):
                v = u + side * 0.06
                corners = [at(v, s, -0.03), at(v, t, -0.03), at(v, t, -0.38), at(v, s, -0.38)]
                b.face(corners, look.iron, (side, 0, 0))
            under = [at(u - 0.11, s, -0.38), at(u + 0.11, s, -0.38)]
            under += [at(u + 0.11, t, -0.38), at(u - 0.11, t, -0.38)]
            b.face(under, look.iron.shaded(1.15), at(u, 0, -9) - at(u, (s + t) / 2, 0))
            top = [at(u - 0.11, s, 0.035), at(u + 0.11, s, 0.035)]
            top += [at(u + 0.11, t, 0.035), at(u - 0.11, t, 0.035)]
            b.face(top, look.iron.shaded(1.1), at(u, (s + t) / 2, 1) - at(u, (s + t) / 2, 0))
        with b.fine():
            tie = spring + 0.35
            b.tube((u, y[0] + 0.1, tie), (u, y[1] - 0.1, tie), 0.028, look.iron, 6)
            for share in (-0.5, 0.0, 0.5):
                crown = at(u, share, -0.38)
                b.tube((u, crown.y, tie), crown, 0.02, look.iron, 5)


def _skin(b, at, x, ribs, look, seed, long) -> None:
    rng = random.Random(seed)
    low, high = GLAZED
    metal = [high + (1.08 - high) * k / 3 for k in range(4)]
    glass = [low + (high - low) * k / 3 for k in range(4)]
    for side in (-1, 1):
        for a, c in pairwise(cuts(*x, 0.8)):
            tone = 1 + rng.gauss(0, 0.045)
            for k, (s, t) in enumerate(pairwise(metal)):
                corners = [at(a, side * t), at(c, side * t), at(c, side * s), at(a, side * s)]
                paint = look.sheet.shaded(tone * (0.97 + 0.03 * k) * (1 + rng.gauss(0, 0.012)))
                out = at(a, side * (s + t) / 2, 1) - at(a, side * (s + t) / 2)
                b.face(corners, paint, out)
                if side > 0:
                    continue
                with b.fine():
                    fold = [at(a - 0.02, side * t, 0.03), at(a + 0.02, side * t, 0.03)]
                    fold += [at(a + 0.02, side * s, 0.03), at(a - 0.02, side * s, 0.03)]
                    b.face(fold, look.sheet.shaded(1.2), out)
                    shade = [at(a + 0.02, side * t, 0.004), at(a + 0.09, side * t, 0.004)]
                    shade += [at(a + 0.09, side * s, 0.004), at(a + 0.02, side * s, 0.004)]
                    b.face(shade, look.sheet.shaded(0.72), out)
        panes = cuts(*x, 1.25)
        for a, c in pairwise(panes):
            for s, t in pairwise(glass):
                corners = [at(a, side * t), at(c, side * t), at(c, side * s), at(a, side * s)]
                out = at(a, side * (s + t) / 2, 1) - at(a, side * (s + t) / 2)
                b.face(corners, look.glass.shaded(1 + rng.gauss(0, 0.07)), out)
        for number, u in enumerate(cuts(*x, 0.625)):
            wide = 0.042 if number % 2 == 0 else 0.026
            for s, t in pairwise(glass):
                if side > 0 and t > RIM:
                    continue
                strip = [at(u - wide, side * t, 0.03), at(u + wide, side * t, 0.03)]
                strip += [at(u + wide, side * s, 0.03), at(u - wide, side * s, 0.03)]
                out = at(u, side * (s + t) / 2, 1) - at(u, side * (s + t) / 2)
                with b.slight():
                    b.face(strip, look.trim, out)
        for share, wide in ((low, 0.09), (glass[1], 0.05), (glass[2], 0.05), (high, 0.1)):
            if side > 0 and share > RIM - 0.05:
                continue
            band = [at(x[0], side * (share + wide / long), 0.045)]
            band += [at(x[1], side * (share + wide / long), 0.045)]
            band += [at(x[1], side * (share - wide / long), 0.045)]
            band += [at(x[0], side * (share - wide / long), 0.045)]
            with b.slight():
                b.face(band, look.trim, at(0, side * share, 1) - at(0, side * share))
        for share in (0.42, 0.82):
            purlin = [at(u, side * share, -0.12) for u in x]
            b.bar(purlin, 0.12, 0.18, look.iron, at(0, side * share, 1) - at(0, side * share))


def _lantern(b, at, x, r, lean, look, seed) -> None:
    wide, tall = 1.15, 0.8
    share = math.asin(wide / r) / lean
    x0, x1 = x[0] + 1.0, x[1] - 1.0
    foot = at(x0, share)
    middle, base = at(x0, 0).y, foot.z - 0.05
    top = base + tall
    for way in (-1, 1):
        y = middle + way * wide
        wall = [(x0, y, base), (x1, y, base), (x1, y, top), (x0, y, top)]
        b.face(wall, look.iron.shaded(0.62), (0, way, 0))
        for low, high in ((base, base + 0.16), (top - 0.14, top)):
            b.box((x0, x1), sorted((y, y + way * 0.05)), (low, high), look.trim)
        for u in cuts(x0, x1, 2.5):
            b.box((u - 0.05, u + 0.05), sorted((y, y + way * 0.05)), (base, top), look.trim)
        with b.fine():
            for k in range(4):
                z = base + 0.2 + 0.12 * k
                blade = [(x0, y + way * 0.035, z), (x1, y + way * 0.035, z)]
                blade += [(x1, y + way * 0.004, z + 0.08), (x0, y + way * 0.004, z + 0.08)]
                b.face(blade, look.trim.shaded(0.8), (0, way, 0.6))
    pitch, over = 0.36, 0.35
    reach = wide + over
    low, peak = top - over * pitch + 0.05, top + wide * pitch + 0.05
    long = reach * math.hypot(1.0, pitch)
    shape = [(0.0, 0.0), (x1 - x0 + 0.6, 0.0), (x1 - x0 + 0.6, long), (0.0, long)]
    for facing, corner in (
        (0, (x0 - 0.3, middle - reach, low)),
        (180, (x1 + 0.3, middle + reach, low)),
    ):
        with b.on_slope(corner, facing, pitch):
            b.seamed(shape, look.sheet, seed + facing, 1.2)
        way = -1 if facing == 0 else 1
        edge = [(x0 - 0.3, middle + way * reach, low), (x1 + 0.3, middle + way * reach, low)]
        b.board(edge if way < 0 else edge[::-1], 0.14, look.trim, (0, way, 0), 0.05)
    b.tube((x0 - 0.35, middle, peak), (x1 + 0.35, middle, peak), 0.08, look.sheet.shaded(0.9), 6)
    for u, way in ((x0, -1), (x1, 1)):
        end = [
            (middle - wide, base),
            (middle + wide, base),
            (middle + wide, top),
            (middle, peak - 0.05),
        ]
        end.append((middle - wide, top))
        b.face([(u, v, w) for v, w in end], look.trim.shaded(0.94), (way, 0, 0))
        b.finial((u + way * 0.3, middle, peak), 0.8, look.trim, 0.045)


def _fan(b, r, axis, end, way, y, spring, rise, look) -> None:
    """The glass that closes an end of the hall down to a flatter arch, its bars upright, a sawn board along its foot."""
    half, middle = (y[1] - y[0]) / 2 - 0.12, (y[0] + y[1]) / 2
    n = 16
    u = end + way * 0.02
    drop = 0.42 * rise

    def upper(share: float) -> Vector:
        v = half * share
        return Vector((u, middle + v, axis + math.sqrt((r - 0.1) ** 2 - v**2)))

    def lower(share: float) -> Vector:
        flat = (rise - drop) * (1 - abs(share) ** 2.3)
        return Vector((u, middle + half * share, spring - 0.1 + flat))

    shares = [-1 + 2 * k / n for k in range(n + 1)]
    ups, downs = [upper(s) for s in shares], [lower(s) for s in shares]
    out = (way, 0, 0)
    for k in range(n):
        a, c, d, e = downs[k], downs[k + 1], ups[k + 1], ups[k]
        b.face([a, c, d, e], look.glass.shaded(1.0 if k % 3 else 1.12), out)
    with b.slight():
        for k in range(1, n):
            thick = 0.045 if k % 4 else 0.07
            b.box(
                (u - 0.03, u + 0.03),
                (ups[k].y - thick, ups[k].y + thick),
                (downs[k].z, ups[k].z),
                look.trim,
            )
        for k in range(n):
            for line, wide, paint in ((downs, 0.13, look.trim), (ups, 0.1, look.iron)):
                strip = [
                    p + Vector((way * 0.05, 0, dz))
                    for p, dz in (
                        (line[k], -wide),
                        (line[k + 1], -wide),
                        (line[k + 1], wide),
                        (line[k], wide),
                    )
                ]
                b.face(strip, paint, out)
                b.face([p - Vector((way * 0.1, 0, 0)) for p in strip], paint, (-way, 0, 0))
            under = [
                downs[k] + Vector((way * 0.05, 0, -0.13)),
                downs[k + 1] + Vector((way * 0.05, 0, -0.13)),
            ]
            under += [p - Vector((way * 0.1, 0, 0)) for p in under[::-1]]
            b.face(under, look.trim.shaded(0.75), (0, 0, -1))
        teeth = 3
        for k in range(n):
            for j in range(teeth):
                p, q = (downs[k].lerp(downs[k + 1], (j + i) / teeth) for i in (0.08, 0.92))
                p, q = p + Vector((way * 0.03, 0, -0.12)), q + Vector((way * 0.03, 0, -0.12))
                tip = (p + q) / 2 + Vector((0, 0, -0.26))
                with b.fine():
                    b.face([p, q, tip], look.trim, out)


def _columns(b, ribs, row, inside, spring, look) -> None:
    """Cast-iron columns along one side under a girder, a ring in each of the brackets that spring from them."""
    foot, top = FLOOR, spring - 0.3
    b.box(
        (ribs[0] - 0.2, ribs[-1] + 0.2),
        (row - 0.09, row + 0.09),
        (top - 0.1, spring + 0.12),
        look.iron,
    )
    for z in (top - 0.14, spring + 0.1):
        b.box(
            (ribs[0] - 0.22, ribs[-1] + 0.22),
            (row - 0.17, row + 0.17),
            (z, z + 0.07),
            look.iron.shaded(1.18),
        )
    way = -inside
    gutter = (
        (ribs[0] - 0.2, row + way * 0.32, spring + 0.02),
        (ribs[-1] + 0.2, row + way * 0.32, spring + 0.02),
    )
    b.gutter(*gutter, (0, way, 0), look.iron.shaded(0.8), 0.1)
    for number, u in enumerate(ribs):
        shaft = [(0.0, 0.2), (0.34, 0.2), (0.4, 0.14), (0.58, 0.105)]
        shaft += [(top - foot - 0.56, 0.09), (top - foot - 0.2, 0.17), (top - foot - 0.1, 0.17)]
        b.turned((u, row, foot), (u, row, 99), shaft, look.iron, 7, caps=False)
        b.box(
            (u - 0.27, u + 0.27),
            (row - 0.27, row + 0.27),
            (foot - 0.02, foot + 0.12),
            look.iron.shaded(0.85),
        )
        for side in (-1, 1):
            if not 0 <= number + side < len(ribs):
                continue
            turns = [math.pi / 2 * i / 5 for i in range(6)]
            reach, drop = 1.25, 1.15
            curve = [
                (
                    u + side * (reach - (reach - 0.1) * math.cos(t)),
                    row,
                    top - 0.1 - drop + drop * math.sin(t),
                )
                for t in turns
            ]
            b.bar(curve, 0.09, 0.1, look.iron, up=(0, 1, 0))
            with b.fine():
                spot = Vector((u + side * 0.36, 0, top - 0.42))
                loop = [
                    (spot.x + 0.2 * math.cos(t), row, spot.z + 0.2 * math.sin(t))
                    for t in [math.tau * i / 12 for i in range(12)]
                ]
                b.pipe(loop, 0.03, look.iron, 5, 0, closed=True)
