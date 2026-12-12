"""What the goods look like on an open wagon (railroads.ui.pixel.wagons): sheaves of wheat, baskets
of apples, barrels of wine, hives and jars of honey, each after the good's icon, so a wagon tells
what it carries at a glance.

Each load stands on a Bed, the floor the wagon gives it, and is built of small turned, rolled and
boxed things, all fine details: far out a load is a block in its colours (LOADS). Nothing reaches
below the bed, so a load never hides the wagon's side it stands behind, and everything but metal
and glass is matte, as painted models are.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_shapes import (
    MATTE,
    SATIN,
    Bed,
    add,
    block,
    brace,
    circle,
    dome,
    flat,
    heap,
    on_end,
    on_side,
    pick,
    pieces,
    pillow,
    roll,
    rolled,
    skin,
    turned,
    way_out,
)

JUTE: RGB = (190, 158, 108)
PALE_JUTE: RGB = (214, 188, 140)
STRAW: RGB = (222, 190, 104)
WICKER: RGB = (176, 128, 70)
CRATE: RGB = (196, 154, 98)
OLD_CRATE: RGB = (158, 118, 74)
DARK_WOOD: RGB = (110, 74, 46)
OAK: RGB = (164, 112, 62)
PALE_OAK: RGB = (204, 160, 100)
HOOP: RGB = (72, 68, 68)
ROPE: RGB = (216, 190, 138)
IRON: RGB = (84, 84, 90)
TIN: RGB = (206, 210, 212)
BRASS: RGB = (214, 168, 70)
LEAF: RGB = (84, 138, 52)
DARK_LEAF: RGB = (56, 104, 44)
ICE: RGB = (226, 238, 244)

# Things goods are packed in -------------------------------------------------------------------


def sack(
    m: Model, at: Vec3, color: RGB, inside: Sequence[RGB], seed: int, size: float = 1.0
) -> None:
    """A sack standing open, its rolled rim round a heap of what it holds."""
    s = size
    turned(
        m,
        at,
        (
            (0.021 * s, 0.0),
            (0.0275 * s, 0.012 * s),
            (0.0265 * s, 0.032 * s),
            (0.023 * s, 0.04 * s),
            (0.0255 * s, 0.043 * s),
            (0.0245 * s, 0.048 * s),
        ),
        (shade(color, 0.86), color, shade(color, 0.94), shade(color, 0.8), shade(color, 1.1)),
        tints=(1.0, 0.94, 1.03),
    )
    dome(m, (at[0], at[1], at[2] + 0.044 * s), 0.0235 * s, 0.016 * s, inside, seed)


def sacks(m: Model, bed: Bed, color: RGB, inside: Sequence[RGB]) -> None:
    """Rows of open sacks."""
    for i, j, u, v in bed.spots(0.054, 0.058):
        nudge = 0.004 * (roll(i, j, 3) - 0.5)
        sack(m, (u + nudge, v, bed.z), shade(color, 0.95 + 0.1 * roll(i, j)), inside, i * 7 + j)


def keg(
    m: Model,
    at: Vec3,
    color: RGB,
    head: RGB,
    hoop: RGB = HOOP,
    radius: float = 0.031,
    high: float = 0.058,
    label: RGB | None = None,
    polish: float = MATTE,
) -> None:
    """A barrel standing on its end, hooped twice, its head `head`, and a `label` on its sides."""
    r, h = radius, high
    turned(
        m,
        at,
        ((r * 0.86, 0.0), (r * 0.92, h * 0.15), (r * 0.95, h * 0.27), (r, h * 0.5),
         (r * 0.95, h * 0.73), (r * 0.92, h * 0.85), (r * 0.86, h)),
        (color, hoop, color, color, hoop, color),
        sides=10,
        top=shade(color, 0.8),
        tints=(1.0, 0.92, 1.04),
        polish=polish,
        label=None if label is None else (label, (2, 3)),
    )  # fmt: skip
    u, v, z = at
    ring, _ = circle(10)
    disc: list[Vec3] = [(u + r * 0.7 * c, v + r * 0.7 * s, z + h + 0.0006) for c, s in ring[:-1]]
    add(m, disc, head, (0, 0, 1), polish)


def cask(
    m: Model,
    at: Vec3,
    color: RGB,
    head: RGB,
    hoop: RGB = HOOP,
    radius: float = 0.03,
    half: float = 0.056,
    covered: bool = False,
) -> None:
    """A barrel lying on its side across the wagon, its axis through `at`, its two heads painted
    `head`; only its heads where others `covered` it."""
    r, h = radius, half
    profile = (
        (r * 0.84, -h), (r * 0.88, -h * 0.84), (r * 0.94, -h * 0.58), (r * 0.96, -h * 0.44), (r, 0.0),
        (r * 0.96, h * 0.44), (r * 0.94, h * 0.58), (r * 0.88, h * 0.84), (r * 0.84, h),
    )  # fmt: skip
    if not covered:
        bands = (hoop, color, hoop, color, color, hoop, color, hoop)
        rolled(m, at, profile, bands, sides=9, ends=shade(color, 1.1), tints=(1.0, 0.9, 1.05))
    u, v, z = at
    ring, _ = circle(9)
    for out in (1.0, -1.0):
        rings = ((0.84, shade(color, 1.1)), (0.66, head)) if covered else ((0.66, head),)
        for share, tint in rings:
            far = out * (h + 0.0006 * (2 - share))
            add(
                m,
                [(u + r * share * c, v + far, z + r * share * s) for c, s in ring[:-1]],
                tint,
                (0, out, 0),
            )


def stacked(bed: Bed, radius: float, rows: int) -> Iterator[tuple[int, int, float, float, bool]]:
    """Where round things of a `radius` lying across the wagon go, `rows` of them high, each row
    in the dips of the one under it: the row, which one, the middle's u and z, and whether those
    over it leave only its ends to see."""
    count = max(2, int(2 * bed.half / (2 * radius) + 1e-6))
    step = 2 * bed.half / count
    rows = min(rows, count)
    for row in range(rows):
        for k in range(count - row):
            u = bed.u - bed.half + step * (k + 0.5 + row * 0.5)
            covered = row < rows - 1 and 0 < k < count - row - 1
            yield row, k, u, bed.z + radius + row * radius * 1.72, covered


def casks(
    m: Model, bed: Bed, color: RGB, head: RGB, hoop: RGB = HOOP, radius: float = 0.03, rows: int = 2
) -> None:
    """Barrels lying across the wagon in a pyramid, their heads to both sides."""
    for row, k, u, z, covered in stacked(bed, radius, rows):
        tint = shade(color, 0.92 + 0.14 * roll(row, k))
        cask(m, (u, 0.0, z), tint, head, hoop, radius, bed.wide * 0.92, covered)


def crate(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    color: RGB = CRATE,
    boards: int = 2,
    lid: RGB | None = None,
) -> None:
    """A box of boards, the gaps between them and the battens at its corners showing."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    block(m, u, v, z, color, lid or shade(color, 1.06), tile=0.03)
    seam, batten = shade(color, 0.62), shade(color, 1.2)
    for side, out in ((v1, 1.0), (v0, -1.0)):
        for k in range(1, boards):
            at = z0 + (z1 - z0) * k / boards
            on_side(m, u, (at - 0.0012, at + 0.0012), side + out * 0.0005, out, seam)
        for a, b in ((u0, u0 + 0.005), (u1 - 0.005, u1)):
            on_side(m, (a, b), z, side + out * 0.001, out, batten)
    for end, out in ((u1, 1.0), (u0, -1.0)):
        for k in range(1, boards):
            at = z0 + (z1 - z0) * k / boards
            on_end(m, end + out * 0.0005, v, (at - 0.0012, at + 0.0012), out, seam)


def basket(
    m: Model,
    at: Vec3,
    radius: float,
    high: float,
    inside: Sequence[RGB],
    seed: int,
    color: RGB = WICKER,
    rise: float = 0.016,
) -> None:
    """A round wicker basket heaped with what it holds."""
    r, h = radius, high
    turned(
        m,
        at,
        ((r * 0.78, 0.0), (r * 0.86, h * 0.36), (r * 0.93, h * 0.7), (r, h * 0.82), (r, h)),
        (color, shade(color, 0.84), color, shade(color, 1.16)),
        tints=(1.0, 0.84),
        sides=10,
    )
    dome(m, (at[0], at[1], at[2] + h * 0.9), r * 0.95, rise, inside, seed, sides=8)


def baskets(
    m: Model,
    bed: Bed,
    inside: Sequence[RGB],
    color: RGB = WICKER,
    radius: float = 0.027,
    high: float = 0.026,
    rise: float = 0.018,
) -> None:
    """Two rows of baskets and a few stood on top of them."""
    for i, j, u, v in bed.spots(radius * 2.1, radius * 2.1, 2):
        basket(m, (u, v, bed.z), radius, high, inside, i * 5 + j, color, rise)
    above = bed.part(0.3, 0.75).up(high + rise * 0.35)
    for i, _, u, v in above.spots(radius * 2.1, radius * 2.1, 1):
        basket(m, (u, v, above.z), radius, high, inside, 40 + i, shade(color, 1.06), rise)


def bale(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    band: RGB,
    bands: int = 2,
    ends: RGB | None = None,
) -> None:
    """A pressed bale, its edges rounded, tied round with `bands` of them."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    e = min(0.007, (z1 - z0) * 0.2)

    def section(at: float, less: float) -> tuple[float, list[tuple[float, float]]]:
        return (
            at,
            [
                (v0 + less, z0),
                (v0 + less, z1 - e),
                (v0 + e + less, z1 - less),
                (v1 - e - less, z1 - less),
                (v1 - less, z1 - e),
                (v1 - less, z0),
            ],
        )

    cuts = [(u0, e * 0.7), (u0 + e, 0.0)]
    tied = []
    for k in range(bands):
        at = u0 + (u1 - u0) * (k + 1) / (bands + 1)
        cuts += [(at - 0.0028, 0.0), (at + 0.0028, 0.0)]
        tied.append(len(cuts) - 2)
    cuts += [(u1 - e, 0.0), (u1, e * 0.7)]
    edge = ends or shade(color, 0.92)
    last = len(cuts) - 2
    skin(
        m,
        [section(at, less) for at, less in cuts],
        lambda i, j: band if i in tied else edge if i in (0, last) else color,
    )


def straw_bed(m: Model, bed: Bed, rise: float = 0.012, color: RGB = STRAW) -> Bed:
    """Straw spread over the bed for what would break; the bed on top of it."""
    colors = [shade(color, t) for t in (0.84, 1.0, 1.12)]
    heap(m, bed, rise, colors, 0.024, 0.5, 11)
    return bed.up(rise * 0.4)


# The loads ------------------------------------------------------------------------------------


def ball(m: Model, at: Vec3, radius: float, color: RGB, sides: int = 5) -> None:
    """A small round thing: an apple, an egg."""
    r = radius
    turned(m, at, ((r, 0.0), (r * 0.82, r * 1.3)), (color,), sides=sides, top=shade(color, 1.14))


def pile(m: Model, at: Vec3, reach: float, radius: float, colors: Sequence[RGB], seed: int) -> None:
    """Balls heaped in a round mouth `reach` wide: a ring of them and one on top."""
    u, v, z = at
    around = max(4, int(2 * math.pi * (reach - radius * 0.8) / (1.9 * radius)))
    for k in range(around):
        angle = 2 * math.pi * (k + 0.5 * roll(seed)) / around
        far = reach - radius * 0.8
        ball(
            m,
            (u + far * math.cos(angle), v + far * math.sin(angle), z),
            radius,
            pick(colors, seed, k),
        )
    ball(m, (u, v, z + radius * 0.9), radius * 1.1, pick(colors, seed, 99))


def fruit_baskets(
    m: Model, bed: Bed, colors: Sequence[RGB], radius: float = 0.0098, color: RGB = WICKER
) -> None:
    """Two rows of baskets heaped with fruit and a few stood on top of them."""
    reach, high = 0.029, 0.024
    above = bed.part(0.26, 0.74).up(high + radius * 1.2)
    spots = [(bed.z, u, v) for _, _, u, v in bed.spots(0.0605, 0.06, 2)]
    spots += [(above.z, u, v) for _, _, u, v in above.spots(0.0605, 0.06, 1)]
    for k, (z, u, v) in enumerate(spots):
        turned(
            m,
            (u, v, z),
            ((reach * 0.8, 0.0), (reach * 0.92, high * 0.66), (reach, high)),
            (color, shade(color, 1.18)),
            sides=9,
            top=shade(color, 0.5),
            tints=(1.0, 0.84, 0.94),
        )
        pile(m, (u, v, z + high - radius * 0.7), reach * 0.94, radius, colors, k)


def sheet(
    m: Model, bed: Bed, color: RGB, high: float, seed: int = 0, rope: RGB | None = None
) -> None:
    """A tarpaulin over what stands on the bed, in folds, roped down across it."""
    u0, u1 = bed.span
    count = max(3, round((u1 - u0) / 0.034))
    cuts: list[tuple[float, float, bool]] = [(u0, 0.4, False)]
    for k in range(1, count):
        at = u0 + (u1 - u0) * k / count
        if k % 2 == 1:
            cuts += [(at - 0.0026, 1.0, False), (at + 0.0026, 1.0, True)]
        else:
            cuts.append((at, 1.0, False))
    cuts.append((u1, 0.6, False))
    sections = []
    for i, (u, full, _) in enumerate(cuts):
        w = bed.wide
        top = high * full * (0.9 + 0.2 * roll(seed, i // 2))
        sag = [1 + 0.22 * (roll(seed, i, j) - 0.5) for j in range(4)]
        sections.append(
            (
                u,
                [
                    (-w, bed.z), (-w * 0.97, bed.z + top * 0.5), (-w * 0.74, bed.z + top * 0.88 * sag[0]),
                    (-w * 0.24, bed.z + top * sag[1]), (w * 0.24, bed.z + top * sag[2]),
                    (w * 0.74, bed.z + top * 0.88 * sag[3]), (w * 0.97, bed.z + top * 0.5), (w, bed.z),
                ],
            )
        )  # fmt: skip
    folds = [shade(color, t) for t in (0.84, 1.0, 1.14, 0.94)]
    cord = rope or shade(color, 0.5)
    skin(m, sections, lambda i, j: cord if cuts[i + 1][2] else pick(folds, seed, i, j))


def cloth_stack(
    m: Model, at: Vec3, size: tuple[float, float], colors: Sequence[RGB], layers: int, thick: float
) -> None:
    """Flat things folded and stacked, each layer in a colour of its own."""
    u, v, z = at
    for k in range(layers):
        less = 0.0016 * (k % 2)
        block(
            m,
            (u - size[0] / 2 + less, u + size[0] / 2 - less),
            (v - size[1] / 2 + less, v + size[1] / 2 - less),
            (z + thick * k, z + thick * (k + 1)),
            colors[k % len(colors)],
        )


def wheel(
    m: Model, u: float, v: float, z: float, radius: float, color: RGB, spokes: int = 4,
    inside: RGB = (40, 36, 34), thick: float = 0.006,
) -> None:  # fmt: skip
    """An upright wheel `thick` either side of `v`, its axle `z` high: a rim, spokes and a hub."""
    rolled(m, (u, v, z), ((radius, -thick), (radius, thick)), (color,), sides=12)
    for out in (1.0, -1.0):
        face = v + out * thick
        ring, _ = circle(12)
        add(m, [(u + radius * c, face, z + radius * s) for c, s in ring[:-1]], color, (0, out, 0))
        near = face + out * 0.0004
        far = radius * 0.72
        add(m, [(u + far * c, near, z + far * s) for c, s in ring[:-1]], inside, (0, out, 0))
        for k in range(spokes):
            turn = math.pi * (k + 0.5) / spokes
            du, dz = math.cos(turn) * far, math.sin(turn) * far
            brace(m, (u - du, z - dz), (u + du, z + dz), 0.0048, near + out * 0.0004, out, color)
        hub = radius * 0.24
        add(m, [(u + hub * c, near + out * 0.0008, z + hub * s) for c, s in ring[:-1:2]],
            shade(color, 1.2), (0, out, 0))  # fmt: skip


def wheat(m: Model, bed: Bed) -> None:
    """Sheaves of wheat stood close together, tied with red twine, their ears over the sides."""
    stalk, ear = (214, 172, 84), (236, 190, 84)
    for i, j, u, v in bed.spots(0.043, 0.042):
        high = 0.94 + 0.16 * roll(i, j)
        lean = 0.003 * (roll(i, j, 1) - 0.5)
        turned(
            m,
            (u + lean, v, bed.z),
            ((0.0195, 0.0), (0.0165, 0.018), (0.0165, 0.024), (0.0228, 0.044 * high),
             (0.0225, 0.056 * high), (0.01, 0.068 * high)),
            (shade(stalk, 0.86), (166, 58, 40), stalk, ear, shade(ear, 1.08)),
            sides=8,
            top=shade(ear, 0.9),
            tints=(1.0, 0.84, 1.1, 0.92),
        )  # fmt: skip


def flax(m: Model, bed: Bed) -> None:
    """Sheaves of flax in flower, green stalks under blue heads."""
    stalk, flower = (150, 156, 88), (108, 130, 214)
    for i, j, u, v in bed.spots(0.043, 0.042):
        high = 0.94 + 0.16 * roll(i, j)
        turned(
            m,
            (u, v, bed.z),
            ((0.0185, 0.0), (0.0155, 0.018), (0.0155, 0.024), (0.0215, 0.046 * high),
             (0.0228, 0.058 * high), (0.012, 0.067 * high)),
            (shade(stalk, 0.86), (186, 140, 78), stalk, flower, shade(flower, 1.1)),
            sides=8,
            top=pick(((214, 220, 246), (140, 158, 230)), i, j),
            tints=(1.0, 0.82, 1.12, 0.94),
        )  # fmt: skip


def apples(m: Model, bed: Bed) -> None:
    fruit_baskets(
        m, bed, ((204, 40, 38), (214, 52, 44), (178, 30, 32), (218, 96, 56), (204, 40, 38))
    )


def dates(m: Model, bed: Bed) -> None:
    fruit_baskets(
        m, bed, ((116, 62, 34), (90, 44, 26), (146, 82, 44), (104, 54, 30)), 0.0088, (212, 182, 118)
    )


def oranges(m: Model, bed: Bed) -> None:
    """Open crates of oranges in two rows, and half as many again on top of them."""
    fruit = ((238, 134, 28), (244, 152, 44), (226, 116, 24), (238, 134, 28))
    above = bed.part(0.26, 0.74).up(0.031)
    boxes = [(bed.z, u, v) for _, _, u, v in bed.spots(0.074, 0.06, 2)]
    boxes += [(above.z, u, v) for _, _, u, v in above.spots(0.074, 0.06, 2)]
    for k, (z, u, v) in enumerate(boxes):
        a, b, c, d = u - 0.035, u + 0.035, v - 0.029, v + 0.029
        crate(
            m,
            (a, b),
            (c, d),
            (z, z + 0.02),
            shade(CRATE, 0.96 + 0.1 * roll(k)),
            2,
            shade(CRATE, 0.5),
        )
        under = k < len(boxes) and z == bed.z and abs(u - above.u) < above.half - 0.03
        for i in range(0 if under else 4):
            for j in range(3):
                at = (a + (b - a) * (i + 0.5) / 4, c + (d - c) * (j + 0.5) / 3, z + 0.015)
                ball(m, at, 0.0094, pick(fruit, k, i, j))


def bananas(m: Model, bed: Bed) -> None:
    """Hands of bananas laid on straw, yellow with green and brown tips."""
    on = straw_bed(m, bed, 0.014)
    for row, part in enumerate((on, on.part(0.14, 0.86).up(0.014))):
        for i, j, u, v in part.spots(0.054, 0.046, 3 if row == 0 else 2):
            _hand(m, (u, v, part.z + 0.002), roll(row, i, j), row * 40 + i * 4 + j)


def _hand(m: Model, at: Vec3, turn: float, seed: int) -> None:
    """A hand of bananas: fingers bent up and over side by side from one stem."""
    u, v, z = at
    flip = 1.0 if turn < 0.5 else -1.0
    for k in range(4):
        side = v + (k - 1.5) * 0.0112
        color = pick(((244, 206, 54), (250, 218, 76), (226, 184, 44), (208, 194, 62)), seed, k)
        bend = ((-0.023, 0.003, 0.0026), (-0.009, 0.014, 0.0058), (0.009, 0.0145, 0.0058),
                (0.023, 0.004, 0.003))  # fmt: skip
        for n, ((a, za, ra), (b, zb, rb)) in enumerate(itertools.pairwise(bend)):
            ua, ub = u + flip * a, u + flip * b
            corners = [(ua, side - ra, z + za + ra), (ub, side - rb, z + zb + rb),
                       (ub, side + rb, z + zb + rb), (ua, side + ra, z + za + ra)]  # fmt: skip
            tint = color if n < 2 else shade(color, 0.86)
            add(m, corners, tint, way_out(corners, (u, side, z - 0.05)))
            for edge in (-1.0, 1.0):
                low = [(ua, side + edge * ra, z + za - ra), (ub, side + edge * rb, z + zb - rb),
                       (ub, side + edge * rb, z + zb + rb), (ua, side + edge * ra, z + za + ra)]  # fmt: skip
                add(m, low, shade(color, 0.74), (0.0, edge, 0.0))
    stem = tuple(sorted((u - flip * 0.027, u - flip * 0.02)))
    block(m, stem, (v - 0.016, v + 0.016), (z + 0.001, z + 0.009), (108, 118, 48))


def grapes(m: Model, bed: Bed) -> None:
    """Wooden tubs heaped with purple grapes and a few vine leaves."""
    purple = ((98, 50, 118), (120, 66, 142), (72, 36, 92), (108, 56, 128))
    for i, j, u, v in bed.spots(0.0605, 0.06, 2):
        r, h = 0.0285, 0.036
        turned(
            m, (u, v, bed.z),
            ((r * 0.9, 0.0), (r * 0.94, h * 0.3), (r * 0.96, h * 0.44), (r, h)),
            (OAK, HOOP, PALE_OAK), sides=10, top=shade(OAK, 0.5), tints=(1.0, 0.9),
        )  # fmt: skip
        pile(m, (u, v, bed.z + h - 0.006), r * 0.95, 0.009, purple, i * 3 + j)
        for k in range(2):
            turn = 2 * math.pi * roll(i, j, k)
            du, dv = 0.017 * math.cos(turn), 0.017 * math.sin(turn)
            high = bed.z + h + 0.014
            leaf = [(u + du - 0.008, v + dv, high), (u + du, v + dv - 0.009, high + 0.002),
                    (u + du + 0.008, v + dv, high), (u + du, v + dv + 0.009, high + 0.002)]  # fmt: skip
            add(m, leaf, pick((LEAF, DARK_LEAF), i, j, k), (0, 0, 1))


def sugar(m: Model, bed: Bed) -> None:
    """Bundles of sugar cane, green and yellow stalks tied up with their leaves on."""
    greens = ((156, 178, 78), (204, 200, 104), (126, 156, 64), (222, 212, 128))
    u0, u1 = bed.span
    back, front = u0 + 0.004, u1 - 0.05
    r = 0.0158
    for row in range(3):
        count = 4 - row
        for k in range(count):
            v, z = (k - (count - 1) / 2) * bed.wide * 0.5, bed.z + r + r * 1.72 * row
            color = pick(greens, row, k)
            nudge = 0.008 * (roll(row, k, 2) - 0.5)
            for s in range(4):
                a, b = (back + nudge + (front - back) * n / 4 for n in (s, s + 1))
                rolled(
                    m, (0.0, v, z), ((r, a), (r, b - 0.005), (r, b)),
                    (shade(color, 0.94 + 0.12 * roll(row, k, s)), (180, 112, 56) if s in (0, 2) else (92, 112, 50)),
                    sides=7, across=False, tints=(1.0, 0.76, 1.14),
                )  # fmt: skip
            ring, _ = circle(7)
            end: list[Vec3] = [(back + nudge, v + r * c, z + r * s) for c, s in ring[:-1]]
            add(m, end, (240, 232, 184), (-1, 0, 0))
            for n in range(5):
                angle = math.pi * (n + 0.5) / 5
                dv, dz = math.cos(angle), math.sin(angle)
                tip = 0.034 + 0.022 * roll(row, k, n)
                start = front + nudge - 0.006
                blade: list[Vec3] = [
                    (start, v + dv * 0.01 - dz * 0.009, z + dz * 0.01 + dv * 0.009),
                    (start, v + dv * 0.01 + dz * 0.009, z + dz * 0.01 - dv * 0.009),
                    (start + tip, max(-bed.wide, min(bed.wide, v + dv * 0.03)), z + dz * 0.03),
                ]
                green = pick(((110, 176, 64), (82, 146, 52), (150, 200, 84)), row, k, n)
                normal = way_out(blade, (start + 0.02, v, z - 0.03))
                add(m, blade, green, normal)
                add(m, blade[::-1], shade(green, 0.8), (-normal[0], -normal[1], -normal[2]))


def honey(m: Model, bed: Bed) -> None:
    """Straw hives at the front, and trays of honey jars under red and white lids behind them."""
    hives = bed.part(0.58, 1.0)
    gold = (226, 178, 76)
    for _, _, u, v in hives.spots(0.062, 0.06, 2):
        turned(
            m, (u, v, hives.z),
            ((0.026, 0.0), (0.029, 0.01), (0.0285, 0.021), (0.025, 0.032), (0.018, 0.042),
             (0.007, 0.049)),
            [shade(gold, t) for t in (0.8, 1.08, 0.82, 1.1, 0.9)],
            sides=10, top=shade(gold, 1.1),
        )  # fmt: skip
        for out in (1.0, -1.0):
            door = (u - 0.006, u + 0.006), (hives.z + 0.001, hives.z + 0.011)
            on_side(m, *door, v + out * 0.0292, out, (64, 40, 22))  # fmt: skip
    for layer, (start, end) in enumerate(((0.0, 0.56), (0.07, 0.49))):
        on = bed.part(start, end).up(0.036 * layer)
        crate(m, on.span, (-on.wide, on.wide), (on.z, on.z + 0.009), CRATE, 1)
        for _, j, u, v in on.up(0.009).spots(0.028, 0.03, 4):
            if layer == 0 and j in (1, 2) and abs(u - on.u) < on.half * 0.7:
                continue
            turned(
                m, (u, v, on.z + 0.009),
                ((0.0118, 0.0), (0.0126, 0.017), (0.0132, 0.017), (0.0122, 0.026)),
                ((230, 150, 30), (230, 150, 30), (204, 56, 46)), sides=7, top=(236, 226, 212),
                tints=(1.0, 0.88, 1.08),
            )  # fmt: skip


def wax(m: Model, bed: Bed) -> None:
    """Blocks of beeswax stacked crosswise, and boxes of candles."""
    cream = (240, 220, 148)
    blocks = bed.part(0.0, 0.56)
    for layer in range(4):
        along = layer % 2 == 0
        on = blocks.part(0.0 if layer < 3 else 0.16, 1.0 if layer < 3 else 0.84).up(0.0145 * layer)
        for i, j, u, v in on.spots(0.05 if along else 0.032, 0.03 if along else 0.062):
            du, dv = (0.023, 0.0135) if along else (0.0145, 0.0285)
            color = shade(cream, 0.88 + 0.18 * roll(layer, i, j))
            block(m, (u - du, u + du), (v - dv, v + dv), (on.z, on.z + 0.0135), color)
    for _, j, u, v in bed.part(0.58, 1.0).spots(0.07, 0.062, 2):
        crate(m, (u - 0.033, u + 0.033), (v - 0.029, v + 0.029), (bed.z, bed.z + 0.02), CRATE, 2,
              shade(CRATE, 0.5))  # fmt: skip
        for a in range(4):
            for b in range(3):
                cu, cv = u - 0.024 + 0.016 * a, v - 0.019 + 0.019 * b
                high = 0.028 + 0.018 * roll(a, b, j)
                color = pick(((255, 250, 234), (248, 236, 200)), a, b, j)
                turned(m, (cu, cv, bed.z + 0.012), ((0.0062, 0.0), (0.0062, high)), (color,), sides=6,
                       top=(255, 252, 240))  # fmt: skip
                if roll(a, b, j, 5) < 0.5:
                    tip = bed.z + 0.012 + high
                    block(m, (cu - 0.0015, cu + 0.0015), (cv - 0.0015, cv + 0.0015), (tip, tip + 0.006),
                          (70, 54, 44))  # fmt: skip


def fish(m: Model, bed: Bed) -> None:
    """Trays of big blue and silver fish on ice, the upper ones stood on the lower."""
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.2, 0.8))):
        on = bed.part(start, end).up(0.029 * layer)
        for i, j, u, v in on.spots(0.09, 0.062, 2):
            a, b, c, d = u - 0.043, u + 0.043, v - 0.03, v + 0.03
            top = on.z + 0.016
            crate(m, (a, b), (c, d), (on.z, top), shade(CRATE, 0.86), 1, ICE)
            for k in range(3):
                _whole_fish(
                    m, (u, c + (d - c) * (k + 0.5) / 3, top), layer * 30 + i * 6 + j * 3 + k
                )


def _whole_fish(m: Model, at: Vec3, seed: int) -> None:
    """A fish lying along the wagon, blue above and silver below, its tail up."""
    u, v, z = at
    flip = 1.0 if roll(seed) < 0.5 else -1.0
    blue = pick(((88, 134, 168), (104, 148, 180), (72, 116, 152)), seed)
    silver = (214, 224, 230)
    profile = (
        (-0.036, 0.0018),
        (-0.026, 0.0062),
        (-0.008, 0.0086),
        (0.012, 0.0066),
        (0.026, 0.0024),
    )
    for n, ((a, ra), (b, rb)) in enumerate(itertools.pairwise(profile)):
        ua, ub = u + flip * a, u + flip * b
        back = shade(blue, 0.82) if n == 0 else blue
        for edge in (-1.0, 1.0):
            over = [(ua, v, z + ra * 1.5), (ub, v, z + rb * 1.5), (ub, v + edge * rb * 0.8, z + rb),
                    (ua, v + edge * ra * 0.8, z + ra)]  # fmt: skip
            add(m, over, back, way_out(over, (u, v, z - 0.02)), SATIN)
            belly = [(ua, v + edge * ra * 0.8, z + ra), (ub, v + edge * rb * 0.8, z + rb),
                     (ub, v + edge * rb, z), (ua, v + edge * ra, z)]  # fmt: skip
            add(m, belly, silver, way_out(belly, (u, v, z - 0.02)), SATIN)
    tail = u + flip * 0.026
    fin: list[Vec3] = [(tail, v, z + 0.003), (tail + flip * 0.01, v - 0.008, z + 0.006),
                       (tail + flip * 0.01, v + 0.008, z + 0.006)]  # fmt: skip
    add(m, fin, shade(blue, 0.74), (0, 0, 1))


def dried_fish(m: Model, bed: Bed) -> None:
    """Golden split fish, dried flat, laid over one another in roped stacks."""
    gold = ((232, 186, 106), (214, 162, 86), (244, 206, 138))
    for i, j, u, v in bed.spots(0.094, 0.062, 2):
        for layer in range(5):
            color = pick(gold, i, j, layer)
            flip = 1.0 if (i + j + layer) % 2 else -1.0
            z0, z1 = bed.z + 0.0095 * layer, bed.z + 0.0095 * (layer + 1)
            outline = (
                (-0.036, 0.004),
                (-0.022, 0.019),
                (0.0, 0.026),
                (0.02, 0.015),
                (0.029, 0.005),
                (0.043, 0.018),
            )
            pairs = list(itertools.pairwise(outline))
            for n, ((a, wa), (b, wb)) in enumerate(pairs):
                ua, ub = u + flip * a, u + flip * b
                tint = shade(color, 0.82) if n == len(pairs) - 1 else color
                top: list[Vec3] = [
                    (ua, v - wa, z1),
                    (ub, v - wb, z1),
                    (ub, v + wb, z1),
                    (ua, v + wa, z1),
                ]
                add(m, top, tint, (0, 0, 1))
                for out in (1.0, -1.0):
                    edge: list[Vec3] = [(ua, v + out * wa, z0), (ub, v + out * wb, z0),
                                        (ub, v + out * wb, z1), (ua, v + out * wa, z1)]  # fmt: skip
                    add(m, edge, shade(tint, 0.9), way_out(edge, (u, v, z0)))
            if layer == 4:
                c, d = sorted((u + flip * -0.026, u + flip * 0.026))
                flat(m, (c, d), (v - 0.002, v + 0.002), z1 + 0.0005, shade(color, 0.6))
                for at in (-0.014, 0.014):
                    flat(
                        m,
                        (u + at - 0.002, u + at + 0.002),
                        (v - 0.018, v + 0.018),
                        z1 + 0.0009,
                        (150, 70, 48),
                    )


def cans(m: Model, bed: Bed) -> None:
    """Tins striped orange and white, stacked."""
    orange, white = (246, 140, 50), (250, 244, 232)
    size, high = 0.0405, 0.034
    for layer, (share, rows) in enumerate(((0.0, 3), (0.12, 2))):
        half = bed.part(share, 1 - share).half
        on = Bed(half, size * rows / 2, bed.z + high * layer, bed.u)
        for _, _, u, v in on.spots(size, size, rows):
            turned(
                m, (u, v, on.z),
                ((0.0188, 0.0), (0.0188, 0.0105), (0.0188, 0.0225), (0.0188, high - 0.001)),
                (orange, white, orange), sides=9, top=(150, 154, 160), tints=(1.0, 0.92, 1.0),
            )  # fmt: skip
            ring, _ = circle(8)
            lid = on.z + high - 0.0004
            add(
                m,
                [(u + 0.0145 * c, v + 0.0145 * s, lid) for c, s in ring[:-1]],
                (204, 208, 212),
                (0, 0, 1),
            )


def bread(m: Model, bed: Bed) -> None:
    """Loaves in long baskets."""
    crust = ((196, 124, 56), (214, 146, 70), (178, 106, 46))
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.2, 0.8))):
        on = bed.part(start, end).up(0.027 * layer)
        for i, j, u, v in on.spots(0.088, 0.06, 2):
            a, b = u - 0.042, u + 0.042
            crate(m, (a, b), (v - 0.029, v + 0.029), (on.z, on.z + 0.014), WICKER, 2,
                  shade(WICKER, 0.5))  # fmt: skip
            for k in range(3):
                at = a + (b - a) * (k + 0.5) / 3
                color = pick(crust, layer, i, j, k)
                dome(m, (at, v, on.z + 0.011), 0.0138, 0.016,
                     (color, color, shade(color, 1.12)), k, sides=8, squash=2.0)  # fmt: skip
                for cut in (-0.011, 0.0, 0.011):
                    flat(m, (at - 0.0055, at + 0.0055), (v + cut - 0.0025, v + cut + 0.0025),
                         on.z + 0.0278, (240, 206, 146))  # fmt: skip


def potatoes(m: Model, bed: Bed) -> None:
    """A heap of potatoes between two rows of full sacks at its ends."""
    earth = ((204, 164, 104), (184, 142, 86), (220, 184, 126), (168, 126, 76))
    middle = bed.part(0.15, 0.85)
    heap(m, middle, 0.026, [shade(c, 0.7) for c in earth], 0.022, 0.2, 5)
    for k, (u, v, far) in enumerate(_scattered(middle.part(0.03, 0.97), 0.0265, 5, 0.0125)):
        z = middle.z + 0.026 * (1 - far**2) ** 0.6 - 0.004
        ball(m, (u, v, z), 0.0112 + 0.0035 * roll(k, 2), pick(earth, k, 4), 6)
    for start in (0.0, 0.86):
        for _, j, u, v in bed.part(start, start + 0.14).spots(0.05, 0.045, 3):
            sack(m, (u, v, bed.z), PALE_JUTE, earth, j, 0.82)


def rice(m: Model, bed: Bed) -> None:
    """Rice in straw bales roped round, as it goes in the East, piled crosswise."""
    straw, rope = (224, 204, 148), (164, 124, 70)
    for row, k, u, z, covered in stacked(bed, 0.0255, 3):
        r, h = 0.025, bed.wide * 0.94
        color = shade(straw, 0.94 + 0.12 * roll(row, k))
        if not covered:
            rolled(
                m, (u, 0.0, z),
                ((r * 0.9, -h), (r, -h * 0.82), (r, -h * 0.54), (r, -h * 0.4), (r, h * 0.4), (r, h * 0.54),
                 (r, h * 0.82), (r * 0.9, h)),
                (color, color, rope, color, rope, color, color), sides=9, tints=(1.0, 0.88, 1.06),
            )  # fmt: skip
        ring, _ = circle(9)
        for out in (1.0, -1.0):
            for share, tint in ((0.9, (236, 222, 178)), (0.4, rope)):
                far = out * (h + 0.0005 * (1 - share))
                add(
                    m,
                    [(u + r * share * c, far, z + r * share * s) for c, s in ring[:-1]],
                    tint,
                    (0, out, 0),
                )


def soybeans(m: Model, bed: Bed) -> None:
    sacks(
        m, bed, (196, 172, 124), ((214, 202, 112), (196, 184, 92), (226, 216, 134), (150, 168, 78))
    )


def maize(m: Model, bed: Bed) -> None:
    """Cobs of maize heaped, yellow with their green husks here and there."""
    gold = ((240, 188, 48), (228, 168, 36), (248, 206, 74))
    heap(m, bed, 0.034, gold, 0.022, 0.12, 2)
    for i, j, u, v in bed.part(0.05, 0.95).spots(0.034, 0.027):
        z = bed.z + 0.034 * (1 - (v / bed.wide) ** 2) ** 0.62 - 0.002
        long, r = 0.017, 0.0072
        along = roll(i, j, 9) < 0.6 or abs(v) > bed.wide - long
        at = (u, v, max(bed.z + r, z + 0.003))
        color = pick(gold, i, j)
        if along:
            rolled(m, at, ((r * 0.5, -long), (r, -long * 0.5), (r * 0.9, long * 0.6), (r * 0.4, long)),
                   (color, shade(color, 1.06), color), sides=6, across=False, tints=(1.0, 0.86))  # fmt: skip
        else:
            rolled(m, at, ((r * 0.5, -long), (r, -long * 0.4), (r * 0.5, long)),
                   (color, shade(color, 1.06)), sides=6, tints=(1.0, 0.86))  # fmt: skip
        if roll(i, j, 4) < 0.4:
            husk = (u - long if along else u, v if along else v - long * 0.6, z + 0.006)
            flat(m, (husk[0] - 0.006, husk[0] + 0.007), (husk[1] - 0.008, husk[1] + 0.008), husk[2],
                 pick((LEAF, (142, 170, 84)), i, j))  # fmt: skip


def coffee(m: Model, bed: Bed) -> None:
    sacks(m, bed, (206, 176, 124), ((82, 48, 28), (104, 64, 38), (62, 36, 22), (82, 48, 28)))


def cocoa(m: Model, bed: Bed) -> None:
    """Baskets of cocoa pods, orange and red over the dark beans."""
    fruit_baskets(
        m,
        bed,
        ((206, 104, 42), (186, 78, 36), (224, 136, 56), (108, 62, 38)),
        0.0112,
        (122, 84, 52),
    )


def tea(m: Model, bed: Bed) -> None:
    """Tea chests edged in tin with green labels, some standing open on the leaves."""
    ply = (214, 186, 138)
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.16, 0.84))):
        on = bed.part(start, end).up(0.037 * layer)
        for i, j, u, v in on.spots(0.064, 0.062, 2):
            a, b, c, d = u - 0.0295, u + 0.0295, v - 0.029, v + 0.029
            z = (on.z, on.z + 0.036)
            open_ = layer == 1 or roll(i, j, 6) < 0.3
            block(
                m, (a, b), (c, d), z, shade(ply, 0.94 + 0.1 * roll(i, j, layer)), shade(ply, 1.05)
            )
            for side, out in ((d, 1.0), (c, -1.0)):
                for e, f in ((a, a + 0.005), (b - 0.005, b)):
                    on_side(m, (e, f), z, side + out * 0.0006, out, (168, 172, 170))
                on_side(m, (a, b), (z[1] - 0.005, z[1]), side + out * 0.0009, out, (168, 172, 170))
                on_side(m, (u - 0.013, u + 0.013), (z[0] + 0.007, z[0] + 0.024), side + out * 0.0006, out, (62, 124, 62))  # fmt: skip
                on_side(m, (u - 0.007, u + 0.007), (z[0] + 0.013, z[0] + 0.0185), side + out * 0.001, out, (232, 214, 150))  # fmt: skip
            if open_:
                flat(m, (a + 0.004, b - 0.004), (c + 0.004, d - 0.004), z[1] + 0.0006, (52, 78, 36))
                dome(m, (u, v, z[1]), 0.0235, 0.013, ((90, 140, 56), (70, 116, 44), (116, 164, 74)),
                     i * 9 + j)  # fmt: skip


def salt(m: Model, bed: Bed) -> None:
    """White salt heaped up, half of it under a grey sheet."""
    sheet(m, bed.part(0.0, 0.36), (98, 108, 122), 0.05, 4)
    white = ((240, 243, 248), (226, 231, 240), (248, 250, 253))
    heap(m, bed.part(0.36, 1.0), 0.048, white, 0.016, 0.08, 1)
    _shovel(m, bed.part(0.62, 0.9).up(0.03))


# How high a heap may lie for men to unload it with shovels.
SHOVELLED = 0.24


def _shovel(m: Model, bed: Bed) -> None:
    """A shovel stuck in a heap, its handle up, where the wagon's sides are low enough to shovel
    over."""
    if bed.z > SHOVELLED:
        return
    u, z = bed.u, bed.z
    shaft: list[Vec3] = [(u - 0.002, 0.012, z), (u + 0.003, 0.012, z), (u + 0.021, 0.014, z + 0.048),
                         (u + 0.016, 0.014, z + 0.048)]  # fmt: skip
    for way in (1.0, -1.0):
        add(m, shaft if way > 0 else shaft[::-1], (142, 98, 56), (0, way, 0))
    block(m, (u + 0.013, u + 0.025), (0.01, 0.018), (z + 0.047, z + 0.051), (142, 98, 56))


def clay(m: Model, bed: Bed) -> None:
    """Wet clay in big lumps with a spade stuck in it."""
    heap(
        m,
        bed,
        0.048,
        ((196, 110, 68), (180, 96, 58), (212, 128, 84), (164, 84, 52)),
        0.028,
        0.14,
        3,
    )
    _shovel(m, bed.part(0.3, 0.6).up(0.032))


def limestone(m: Model, bed: Bed) -> None:
    """Blocks of pale stone, broken as they came off the face."""
    _rocks(
        m, bed, ((226, 222, 206), (204, 198, 180), (240, 237, 226), (186, 180, 164)), 0.029, 0.03
    )


def _rocks(m: Model, bed: Bed, colors: Sequence[RGB], size: float, rise: float) -> None:
    """Rough lumps about `size` big piled over a low heap `rise` high."""
    heap(m, bed, rise, [shade(c, 0.8) for c in colors], size * 0.8, 0.18, 7)
    for k, (u, v, far) in enumerate(_scattered(bed.part(0.02, 0.98), size, 3, size * 0.66)):
        z = bed.z + rise * (1 - far**2) ** 0.62 - size * 0.2
        _rock(m, (u, v, max(bed.z, z)), size * (0.44 + 0.24 * roll(k, 1)), colors, k * 7)


def _scattered(
    bed: Bed, size: float, seed: int, within: float
) -> Iterator[tuple[float, float, float]]:
    """Places about `size` apart all over the bed in no straight rows, `within` its sides: where
    each is, and how far out to the side from 0 to 1."""
    reach = bed.wide - within
    count = max(2, round(2 * bed.half / size))
    step = 2 * bed.half / count
    rows = max(2, round(2 * bed.wide / size))
    for i in range(count):
        for j in range(rows - i % 2):
            v = -bed.wide + 2 * bed.wide * (j + 0.5 + 0.5 * (i % 2)) / rows
            u = bed.u - bed.half + step * (i + 0.5 + 0.7 * (roll(seed, i, j) - 0.5))
            v += size * 0.4 * (roll(seed, i, j, 1) - 0.5)
            v = max(-reach, min(reach, v))
            yield u, v, abs(v) / bed.wide


def _rock(m: Model, at: Vec3, r: float, colors: Sequence[RGB], seed: int) -> None:
    """One lump, five sided and flat on top, no two sides alike."""
    u, v, z = at
    ring, ways = circle(5)
    low = [(u + r * (0.9 + 0.3 * roll(seed, k)) * c, v + r * (0.9 + 0.3 * roll(seed, k)) * s, z)
           for k, (c, s) in enumerate(ring[:-1])]  # fmt: skip
    high = [(u + r * (0.5 + 0.3 * roll(seed, k, 1)) * c, v + r * (0.5 + 0.3 * roll(seed, k, 1)) * s,
             z + r * (1.0 + 0.3 * roll(seed))) for k, (c, s) in enumerate(ring[:-1])]  # fmt: skip
    color = pick(colors, seed)
    for k in range(5):
        n = (k + 1) % 5
        c, s = ways[k]
        add(m, [low[k], low[n], high[n], high[k]], shade(color, 0.86 + 0.16 * roll(seed, k, 3)),
            (c * 0.9, s * 0.9, 0.43))  # fmt: skip
    add(m, high, shade(color, 1.1), (0, 0, 1))


def sand(m: Model, bed: Bed) -> None:
    """Smooth sand heaped up."""
    heap(m, bed, 0.046, ((240, 218, 150), (232, 208, 138), (246, 226, 164)), 0.02, 0.03, 2)
    _shovel(m, bed.part(0.34, 0.66).up(0.034))


def coal(m: Model, bed: Bed) -> None:
    """Coal in big black lumps, a few of them catching the light."""
    _rocks(
        m, bed, ((34, 34, 38), (26, 26, 30), (50, 50, 56), (40, 40, 45), (84, 86, 96)), 0.024, 0.036
    )


def iron(m: Model, bed: Bed) -> None:
    """Red iron ore in heavy lumps."""
    _rocks(m, bed, ((146, 78, 56), (124, 62, 44), (168, 96, 68), (108, 58, 46)), 0.025, 0.032)


def copper(m: Model, bed: Bed) -> None:
    """Copper ore, orange with green patches."""
    _rocks(m, bed, ((196, 116, 68), (172, 94, 52), (214, 138, 88), (104, 150, 120)), 0.025, 0.032)


def wood_chips(m: Model, bed: Bed) -> None:
    """Pale wood chips heaped high."""
    chips = ((226, 190, 128), (206, 164, 102), (240, 210, 154), (190, 146, 86))
    heap(m, bed, 0.054, chips, 0.013, 0.1, 6)


def wool(m: Model, bed: Bed) -> None:
    """Fleeces rolled up into great soft balls."""
    cream = ((250, 244, 226), (240, 232, 208), (255, 251, 238))
    for layer, (start, end, rows) in enumerate(((0.0, 1.0, 2), (0.15, 0.85, 1))):
        on = bed.part(start, end).up(0.034 * layer)
        for i, j, u, v in on.spots(0.073, 0.062, rows):
            r = 0.0335 + 0.003 * roll(layer, i, j)
            seed = layer * 30 + i * 4 + j
            rings = ((0.8, 0.0), (1.0, 0.42), (0.94, 0.8), (0.62, 1.14), (0.0, 1.26))
            ring, ways = circle(9)
            for band, ((r0, z0), (r1, z1)) in enumerate(itertools.pairwise(rings)):
                up = (0.1, 0.4, 0.75, 0.95)[band]
                out = math.sqrt(1 - up**2)
                for k in range(9):
                    (c0, s0), (c1, s1), (cm, sm) = ring[k], ring[k + 1], ways[k]
                    corners = [(u + r * r0 * c0, v + r * r0 * s0 * 0.92, on.z + r * z0),
                               (u + r * r0 * c1, v + r * r0 * s1 * 0.92, on.z + r * z0)]  # fmt: skip
                    if r1:
                        corners.append((u + r * r1 * c1, v + r * r1 * s1 * 0.92, on.z + r * z1))
                    corners.append((u + r * r1 * c0, v + r * r1 * s0 * 0.92, on.z + r * z1))
                    add(m, corners, pick(cream, seed, band, k), (cm * out, sm * out, up))


def cotton(m: Model, bed: Bed) -> None:
    """White bales of cotton held by iron bands, burst open at their ends."""
    white, iron = (246, 244, 236), (110, 92, 76)
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.13, 0.87))):
        on = bed.part(start, end).up(0.0375 * layer)
        for i, j, u, v in on.spots(0.088, 0.062, 2):
            bale(m, (u - 0.042, u + 0.042), (v - 0.0295, v + 0.0295), (on.z, on.z + 0.037),
                 shade(white, 0.96 + 0.05 * roll(layer, i, j)), iron, 3, (206, 186, 148))  # fmt: skip


def silk(m: Model, bed: Bed) -> None:
    """Rolls of silk, ivory with a few in colour."""
    shades = ((246, 236, 212), (240, 226, 196), (236, 222, 194), (222, 158, 166), (246, 236, 212),
              (230, 198, 116), (158, 186, 212), (240, 228, 200))  # fmt: skip
    for row, k, u, z, covered in stacked(bed, 0.0195, 3):
        color = shades[(row * 3 + k * 5) % len(shades)]
        r, h = 0.019, bed.wide * 0.95
        if not covered:
            rolled(
                m,
                (u, 0.0, z),
                ((r, -h), (r, h)),
                (color,),
                sides=9,
                tints=(1.0, 0.93, 1.05),
                polish=-0.7,
            )
        ring, _ = circle(7)
        for out in (1.0, -1.0):
            for share, tint in (
                (1.0, shade(color, 1.04)),
                (0.62, shade(color, 0.78)),
                (0.34, (186, 142, 96)),
            ):
                near = out * (h + 0.0005 * (1 - share))
                add(m, [(u + r * share * c, near, z + r * share * s) for c, s in ring[:-1]], tint,
                    (0, out, 0))  # fmt: skip


def furs(m: Model, bed: Bed) -> None:
    """Pelts thrown one over another, their tails hanging over the sides."""
    pelts = (
        (168, 100, 54),
        (126, 112, 98),
        (92, 64, 46),
        (196, 144, 92),
        (74, 56, 46),
        (150, 84, 46),
    )
    u0, u1 = bed.span
    count = max(5, round((u1 - u0) / 0.036))
    step = (u1 - u0) / count
    for k in range(count):
        a, b = u0 + step * k, u0 + step * (k + 1)
        color = pelts[k % len(pelts)]
        high = 0.034 + 0.016 * roll(k)
        w = bed.wide
        arch = ((-w, 0.0), (-w * 0.94, 0.5), (-w * 0.5, 0.94), (0.0, 1.06), (w * 0.5, 0.94),
                (w * 0.94, 0.5), (w, 0.0))  # fmt: skip
        sections = [
            (u, [(v, bed.z + high * f * z * (0.9 + 0.2 * roll(k, n, j))) for j, (v, z) in enumerate(arch)])
            for n, (u, f) in enumerate(((a - 0.003, 0.8), (a + step * 0.35, 1.0), (b - step * 0.2, 1.0),
                                        (b + 0.003, 0.84)))
        ]  # fmt: skip
        hair = [shade(color, t) for t in (0.82, 1.0, 1.16)]
        skin(m, sections, lambda i, j, hair=hair, k=k: pick(hair, k, i, j))


def leather(m: Model, bed: Bed) -> None:
    """Tanned hides rolled and tied, over a stack of flat ones."""
    tans = ((160, 100, 56), (138, 82, 44), (182, 122, 72), (122, 72, 40))
    for k in range(2):
        on = bed.part(0.01 * k, 1 - 0.01 * k).up(0.009 * k)
        for a, b in pieces(on.span, 0.07):
            for out in (1.0, -1.0):
                on_side(m, (a, b), (on.z, on.z + 0.009), out * on.wide, out, tans[k])
            flat(m, (a, b), (-on.wide, on.wide), on.z + 0.009, shade(tans[k], 1.06))
    for row, k, u, z, covered in stacked(bed.up(0.018), 0.0215, 2):
        color = pick(tans, row, k)
        r, h = 0.021, bed.wide * 0.95
        if not covered:
            profile = ((r * 0.96, -h), (r, -h * 0.42), (r * 0.94, -h * 0.28), (r * 0.94, h * 0.28), (r, h * 0.42),
                       (r * 0.96, h))  # fmt: skip
            rolled(
                m,
                (u, 0.0, z),
                profile,
                (color, ROPE, color, ROPE, color),
                sides=8,
                tints=(1.0, 0.92, 1.06),
            )
        ring, _ = circle(7)
        for out in (1.0, -1.0):
            for share, tint in ((0.96, shade(color, 0.8)), (0.5, shade(color, 1.24))):
                near = out * (h + 0.0005 * (1 - share))
                add(
                    m,
                    [(u + r * share * c, near, z + r * share * s) for c, s in ring[:-1]],
                    tint,
                    (0, out, 0),
                )


def rubber(m: Model, bed: Bed) -> None:
    """Dark balls and slabs of raw rubber."""
    black = ((58, 56, 52), (44, 43, 42), (72, 68, 62), (92, 74, 54))
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.12, 0.88))):
        on = bed.part(start, end).up(0.025 * layer)
        for i, j, u, v in on.spots(0.038, 0.04, 3 - layer):
            ball(m, (u, v, on.z), 0.0185, pick(black, layer, i, j), 8)


def incense(m: Model, bed: Bed) -> None:
    """Lilac chests with gilt edges, bundles of incense sticks and sacks of amber resin."""
    lilac = (176, 134, 200)
    chests = bed.part(0.0, 0.6)
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.18, 0.82))):
        on = chests.part(start, end).up(0.033 * layer)
        for i, j, u, v in on.spots(0.066, 0.062, 2):
            _chest(
                m, (u, v, on.z), (0.06, 0.056, 0.032), shade(lilac, 0.92 + 0.14 * roll(i, j, layer))
            )
    for i, j, u, v in bed.part(0.62, 1.0).spots(0.05, 0.058, 2):
        if (i + j) % 2:
            sack(
                m,
                (u, v, bed.z),
                (190, 150, 196),
                ((222, 150, 52), (240, 182, 84), (198, 120, 40)),
                j,
            )
            continue
        turned(m, (u, v, bed.z), ((0.021, 0.0), (0.0235, 0.02), (0.0235, 0.026)),
               ((176, 126, 52), BRASS), sides=10, top=(120, 92, 70))  # fmt: skip
        for k in range(7):
            turn = 2 * math.pi * k / 7
            su, sv = u + 0.013 * math.cos(turn), v + 0.013 * math.sin(turn)
            block(m, (su - 0.0024, su + 0.0024), (sv - 0.0024, sv + 0.0024),
                  (bed.z + 0.024, bed.z + 0.05 + 0.006 * roll(i, k)), (112, 62, 48), (196, 90, 60))  # fmt: skip


def _chest(
    m: Model, at: Vec3, size: tuple[float, float, float], color: RGB, trim: RGB = BRASS
) -> None:
    """A chest with metal edges, a lock on both long sides and a strap over its lid."""
    u, v, z = at
    a, b, c, d = u - size[0] / 2, u + size[0] / 2, v - size[1] / 2, v + size[1] / 2
    top = z + size[2]
    block(m, (a, b), (c, d), (z, top), color, shade(color, 1.1))
    for side, out in ((d, 1.0), (c, -1.0)):
        for e, f in ((a, a + 0.005), (b - 0.005, b)):
            on_side(m, (e, f), (z, top), side + out * 0.0006, out, trim)
        seam = z + size[2] * 0.66
        on_side(
            m, (a, b), (seam - 0.002, seam + 0.002), side + out * 0.0009, out, shade(color, 0.6)
        )
        on_side(
            m,
            (u - 0.0045, u + 0.0045),
            (seam - 0.009, seam + 0.003),
            side + out * 0.0012,
            out,
            trim,
        )
    for e, f in ((a, a + 0.005), (b - 0.005, b)):
        flat(m, (e, f), (c, d), top + 0.0005, trim)


def gold(m: Model, bed: Bed) -> None:
    _bullion(m, bed, (242, 190, 56))


def silver(m: Model, bed: Bed) -> None:
    _bullion(m, bed, (206, 212, 222))


def _bullion(m: Model, bed: Bed, metal: RGB) -> None:
    """Ingots stacked crosswise on boards."""
    for layer in range(4):
        along = layer % 2 == 0
        on = bed.part(0.07 * layer, 1 - 0.07 * layer).up(0.0135 * layer)
        for i, j, u, v in on.spots(0.052 if along else 0.026, 0.026 if along else 0.05):
            du, dv = (0.0235, 0.0105) if along else (0.0105, 0.0225)
            color = shade(metal, 0.92 + 0.14 * roll(layer, i, j))
            z0, z1 = on.z, on.z + 0.0125
            lip = 0.003
            low = [
                (u - du, v - dv, z0),
                (u + du, v - dv, z0),
                (u + du, v + dv, z0),
                (u - du, v + dv, z0),
            ]
            high = [(u - du + lip, v - dv + lip, z1), (u + du - lip, v - dv + lip, z1),
                    (u + du - lip, v + dv - lip, z1), (u - du + lip, v + dv - lip, z1)]  # fmt: skip
            for k, way in enumerate(((0, -1, 0.2), (1, 0, 0.2), (0, 1, 0.2), (-1, 0, 0.2))):
                n = (k + 1) % 4
                add(m, [low[k], low[n], high[n], high[k]], shade(color, 0.96), way, -0.6)
            add(m, high, shade(color, 1.04), (0, 0, 1), -0.6)


def diamonds(m: Model, bed: Bed) -> None:
    """Strongboxes standing open on glittering stones."""
    for i, j, u, v in bed.spots(0.08, 0.062, 2):
        _chest(m, (u, v, bed.z), (0.07, 0.056, 0.036), (74, 82, 104), (176, 182, 194))
        flat(m, (u - 0.029, u + 0.029), (v - 0.022, v + 0.022), bed.z + 0.037, (36, 40, 56))
        for k in range(5):
            cu, cv = u - 0.018 + 0.018 * (k % 3) + 0.009 * (k // 3), v - 0.009 + 0.02 * (k // 3)
            color = pick(((176, 226, 250), (210, 240, 252), (146, 206, 240)), i, j, k)
            turned(m, (cu, cv, bed.z + 0.036), ((0.0075, 0.0), (0.0115, 0.009), (0.0062, 0.0155)),
                   (shade(color, 0.7), color), sides=6, top=(250, 254, 255), polish=SATIN,
                   tints=(1.0, 0.78, 1.14))  # fmt: skip


def logs(m: Model, bed: Bed) -> None:
    """Trunks with their bark on piled the length of the wagon, their cut ends pale."""
    bark = ((158, 108, 66), (126, 88, 56), (176, 126, 80), (142, 104, 72), (112, 80, 54))
    radius = 0.0205
    u0, u1 = bed.span
    count = max(2, round(2 * bed.wide / (2 * radius)))
    pieces = max(4, round((u1 - u0) / 0.055))
    for row in range(min(3, count)):
        many = count - row
        for k in range(many):
            v = (k - (many - 1) / 2) * 2 * radius
            z = bed.z + radius * (1.04 + 1.72 * row)
            nudge = 0.008 * (roll(row, k) - 0.5)
            color = bark[(row * 2 + k * 3) % len(bark)]
            r = radius * (0.9 + 0.14 * roll(row, k, 1))
            cuts = [u0 + nudge + (u1 - u0 - 0.004) * n / pieces for n in range(pieces + 1)]
            rolled(
                m, (0.0, v, z), [(r, c) for c in cuts],
                [shade(color, 0.95 + 0.1 * roll(row, k, n)) for n in range(pieces)],
                sides=9, across=False, tints=(1.0, 0.84, 1.1), ends=(226, 186, 126),
            )  # fmt: skip
            ring, _ = circle(7)
            for end, out in ((cuts[0], -1.0), (cuts[-1], 1.0)):
                for share, tint in ((0.62, (198, 150, 94)), (0.3, (168, 118, 68))):
                    near = end + out * 0.0008 * (2 - share)
                    add(m, [(near, v + r * share * c, z + r * share * s) for c, s in ring[:-1]], tint,
                        (out, 0, 0))  # fmt: skip


def planks(m: Model, bed: Bed) -> None:
    """Sawn boards in two stacks with laths between the layers."""
    pine = ((222, 180, 116), (206, 162, 98), (234, 196, 136))
    u0, u1 = bed.span
    stacks = max(1, round((u1 - u0) / 0.2))
    long = (u1 - u0) / stacks
    for s in range(stacks):
        a, b = u0 + long * s + 0.003, u0 + long * (s + 1) - 0.003
        for layer in range(5):
            z = bed.z + 0.0125 * layer
            inset = 0.004 * roll(s, layer)
            for side in (-1.0, 1.0):
                v0, v1 = sorted((side * 0.003, side * bed.wide * 0.94))
                color = pick(pine, s, layer, int(side) + 1)
                for n in range(4):
                    c = a + inset + (b - a - 2 * inset) * n / 4
                    d = a + inset + (b - a - 2 * inset) * (n + 1) / 4
                    block(m, (c, d), (v0, v1), (z + 0.002, z + 0.0115), color, shade(color, 1.05))
                    if layer == 4:
                        middle = (v0 + v1) / 2
                        flat(
                            m,
                            (c, d),
                            (middle - 0.0022, middle + 0.0022),
                            z + 0.0119,
                            shade(color, 0.7),
                        )
                for at in (a + 0.02, b - 0.02):
                    on_side(m, (at - 0.004, at + 0.004), (z, z + 0.002), side * bed.wide * 0.94, side, (110, 76, 46))  # fmt: skip


def barrels(m: Model, bed: Bed) -> None:
    """New barrels, pale and hooped in iron, stood on end and laid on top."""
    for i, j, u, v in bed.spots(0.063, 0.062, 2):
        keg(m, (u, v, bed.z), shade((206, 158, 96), 0.94 + 0.1 * roll(i, j)), (226, 184, 122), HOOP,
            0.0305, 0.046)  # fmt: skip
    above = bed.part(0.2, 0.8).up(0.046)
    for k, (_, _, u, _) in enumerate(above.spots(0.063, 0.2, 1)):
        color = shade((206, 158, 96), 0.96 + 0.1 * roll(k))
        cask(m, (u, 0.0, above.z + 0.028), color, (226, 184, 122), HOOP, 0.028, 0.05)


def wine(m: Model, bed: Bed) -> None:
    """Casks of dark oak, their heads stained with wine."""
    casks(m, bed, (134, 84, 50), (126, 28, 54), (64, 56, 56), 0.0325)


def beer(m: Model, bed: Bed) -> None:
    """Barrels of amber wood hooped in brass, foam white on their heads."""
    amber, brass = (212, 138, 48), (240, 206, 118)
    casks(m, bed.part(0.0, 0.62), amber, (255, 208, 104), brass, 0.0325)
    for i, j, u, v in bed.part(0.64, 1.0).spots(0.06, 0.062, 2):
        keg(
            m,
            (u, v, bed.z),
            shade(amber, 0.96 + 0.1 * roll(i, j)),
            (248, 236, 206),
            brass,
            0.03,
            0.05,
        )


def soy_sauce(m: Model, bed: Bed) -> None:
    """Dark tubs bound with bamboo, a red label on each."""
    for layer, (start, end, rows) in enumerate(((0.0, 1.0, 2), (0.2, 0.8, 1))):
        on = bed.part(start, end).up(0.044 * layer)
        for _, _, u, v in on.spots(0.063, 0.062, rows):
            keg(
                m,
                (u, v, on.z),
                (98, 60, 42),
                (74, 44, 32),
                (214, 172, 100),
                0.0305,
                0.044,
                (214, 58, 46),
            )


def sake(m: Model, bed: Bed) -> None:
    """Casks wrapped in white straw and roped, a red sun painted on each."""
    white, rope = (238, 230, 208), (186, 142, 82)
    for layer, (start, end, rows) in enumerate(((0.0, 1.0, 2), (0.2, 0.8, 1))):
        on = bed.part(start, end).up(0.046 * layer)
        for i, j, u, v in on.spots(0.063, 0.062, rows):
            keg(m, (u, v, on.z), shade(white, 0.96 + 0.06 * roll(i, j)), (226, 204, 156), rope, 0.0305,
                0.046, (214, 46, 44))  # fmt: skip


def juice(m: Model, bed: Bed) -> None:
    """Barrels with orange heads, and oranges in a crate."""
    casks(m, bed.part(0.0, 0.64), (208, 156, 92), (240, 136, 30), HOOP, 0.0325)
    oranges(m, bed.part(0.66, 1.0))


def _bottles(
    m: Model,
    bed: Bed,
    glass: RGB,
    label: RGB,
    cap: RGB,
    crate_color: RGB,
    stripe: RGB | None = None,
) -> None:
    """Crates of bottles standing up in rows, a second layer on the middle ones."""
    above = bed.part(0.2, 0.8).up(0.035)
    for on in (bed, above):
        for _, _, u, v in on.spots(0.075, 0.062, 2):
            a, b, c, d = u - 0.0355, u + 0.0355, v - 0.029, v + 0.029
            crate(m, (a, b), (c, d), (on.z, on.z + 0.013), crate_color, 1, shade(crate_color, 0.45))
            if stripe is not None:
                for side, out in ((d, 1.0), (c, -1.0)):
                    on_side(m, (a + 0.006, b - 0.006), (on.z + 0.0035, on.z + 0.0095), side + out * 0.0012,
                            out, stripe)  # fmt: skip
            if on is bed and abs(u - above.u) < above.half - 0.03:
                for side, out in ((d, 1.0), (c, -1.0)):
                    face = side - out * 0.004
                    on_side(
                        m,
                        (a + 0.003, b - 0.003),
                        (on.z + 0.013, on.z + 0.034),
                        face,
                        out,
                        shade(glass, 0.9),
                    )
                    for i in range(3):
                        at = a + (b - a) * (i + 0.5) / 3
                        on_side(
                            m,
                            (at - 0.008, at + 0.008),
                            (on.z + 0.014, on.z + 0.024),
                            face + out * 0.0004,
                            out,
                            label,
                        )
                continue
            for i in range(3):
                for j in range(2):
                    at = (a + (b - a) * (i + 0.5) / 3, c + (d - c) * (j + 0.5) / 2, on.z + 0.008)
                    turned(
                        m, at, ((0.0102, 0.0), (0.0102, 0.016), (0.0046, 0.026), (0.0046, 0.031)),
                        (label, glass, cap), sides=6, top=cap, tints=(1.0, 0.88, 1.08), polish=SATIN,
                    )  # fmt: skip


def vodka(m: Model, bed: Bed) -> None:
    _bottles(
        m, bed, (196, 222, 238), (240, 246, 250), (204, 46, 48), (206, 176, 128), (200, 44, 46)
    )


def cola(m: Model, bed: Bed) -> None:
    _bottles(m, bed, (86, 46, 34), (214, 36, 40), (236, 232, 226), (188, 34, 38), (244, 238, 228))


def milk(m: Model, bed: Bed) -> None:
    """Tall churns of tinned steel with lids on, banded in blue."""
    for i, j, u, v in bed.spots(0.0425, 0.042, 3):
        white = shade((242, 244, 242), 0.97 + 0.05 * roll(i, j))
        turned(
            m, (u, v, bed.z),
            ((0.0195, 0.0), (0.0188, 0.024), (0.0184, 0.034), (0.0115, 0.048), (0.0148, 0.055), (0.0142, 0.061)),
            (white, (92, 140, 198), shade(white, 0.92), shade(white, 0.8), (196, 202, 208)),
            sides=8, top=(220, 224, 228), tints=(1.0, 0.93, 1.02),
        )  # fmt: skip


def dairy(m: Model, bed: Bed) -> None:
    """Wheels of yellow cheese stacked up, one in red wax, one cut open, and tubs of butter."""
    rinds = ((234, 184, 72), (244, 202, 98), (222, 166, 58), (196, 62, 46))
    for i, j, u, v in bed.part(0.0, 0.76).spots(0.06, 0.06, 2):
        count = 3 + int(1.99 * roll(i, j))
        for k in range(count):
            color = pick(rinds, i, j, k)
            z = bed.z + 0.0155 * k
            turned(m, (u, v, z), ((0.0265, 0.0), (0.0285, 0.004), (0.0285, 0.011), (0.0265, 0.015)),
                   (shade(color, 0.86), color, color), sides=11, top=shade(color, 1.05))  # fmt: skip
        if roll(i, j, 8) < 0.5:
            top = bed.z + 0.0155 * count + 0.0006
            slice_: list[Vec3] = [
                (u, v, top),
                (u + 0.027, v + 0.004, top),
                (u + 0.02, v + 0.018, top),
            ]
            add(m, slice_, (252, 232, 160), (0, 0, 1))
    for _, _, u, v in bed.part(0.78, 1.0).spots(0.06, 0.06, 2):
        keg(m, (u, v, bed.z), (226, 206, 168), (250, 234, 160), (176, 140, 92), 0.027, 0.034)


def eggs(m: Model, bed: Bed) -> None:
    """Straw baskets heaped with white and brown eggs."""
    shells = ((255, 244, 224), (232, 190, 140), (255, 250, 238), (220, 172, 122), (250, 232, 204))
    fruit_baskets(m, bed, shells, 0.0092, (222, 178, 88))


def meat(m: Model, bed: Bed) -> None:
    """Hams and sides of meat hung on two rails, the back of them under a white cloth."""
    _hung(m, bed, _ham, 0.031)


def sausages(m: Model, bed: Bed) -> None:
    """Strings of sausages hung on two rails, the back of them under a white cloth."""
    _hung(m, bed, _string, 0.0225)


def _hung(m: Model, bed: Bed, thing: Callable[[Model, Vec3, int], None], every: float) -> None:
    sheet(m, bed.part(0.0, 0.26), (240, 236, 224), 0.064, 3, (176, 170, 156))
    open_ = bed.part(0.28, 1.0)
    u0, u1 = open_.span
    post, high = (150, 112, 72), 0.066
    count = int((u1 - u0 - 0.012) / every)
    for side in (1.0, -1.0):
        v = side * bed.wide * 0.52
        for u in (u0 + 0.003, u1 - 0.003):
            block(m, (u - 0.003, u + 0.003), (v - 0.003, v + 0.003), (bed.z, bed.z + high), post)
        for k in range(count):
            u = u0 + 0.006 + (u1 - u0 - 0.012) * (k + 0.5) / count
            thing(m, (u, v, bed.z + high - 0.003), k + (40 if side > 0 else 0))
            c, d = u - (u1 - u0) / count / 2, u + (u1 - u0) / count / 2
            block(
                m,
                (c, d),
                (v - 0.0022, v + 0.0022),
                (bed.z + high - 0.003, bed.z + high + 0.0015),
                IRON,
            )


def _ham(m: Model, at: Vec3, seed: int) -> None:
    u, v, z = at
    red = pick(((232, 88, 76), (242, 116, 98), (212, 68, 62)), seed)
    fat = (255, 240, 214)
    turned(m, (u, v, z - 0.056),
           ((0.0085, 0.0), (0.0148, 0.011), (0.0142, 0.026), (0.0066, 0.042), (0.0036, 0.054)),
           (red, red, fat, (236, 228, 210)), sides=8, tints=(1.0, 0.84, 1.12, 0.94),
           label=(fat, (1,)) if seed % 3 == 0 else None)  # fmt: skip


def _string(m: Model, at: Vec3, seed: int) -> None:
    u, v, z = at
    for k in range(4):
        color = pick(((222, 94, 62), (236, 118, 74), (196, 74, 52)), seed, k)
        low = z - 0.0145 * (k + 1)
        turned(m, (u + 0.003 * (roll(seed, k, 1) - 0.5), v, low),
               ((0.0042, 0.0), (0.0082, 0.0065), (0.0036, 0.014)), (shade(color, 0.86), shade(color, 1.12)), sides=5,
               tints=(1.0, 0.88, 1.1))  # fmt: skip


def refined_sugar(m: Model, bed: Bed) -> None:
    """Sugar loaves, white cones standing in their blue paper."""
    for i, j, u, v in bed.spots(0.046, 0.0435, 3):
        high = 0.94 + 0.1 * roll(i, j)
        turned(
            m, (u, v, bed.z),
            ((0.0215, 0.0), (0.0208, 0.013), (0.0178, 0.0135), (0.0128, 0.032 * high), (0.0062, 0.046 * high)),
            ((92, 124, 196), (150, 174, 226), (255, 248, 246), (255, 252, 250)), sides=9,
            top=(255, 255, 255), tints=(1.0, 0.95, 1.0),
        )  # fmt: skip


def tofu(m: Model, bed: Bed) -> None:
    """Trays of white tofu cut in blocks, stacked up."""
    tray, water = (206, 172, 122), (128, 168, 204)
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.14, 0.86), (0.3, 0.7))):
        on = bed.part(start, end).up(0.024 * layer)
        for _, _, u, v in on.spots(0.078, 0.062, 2):
            a, b, c, d = u - 0.037, u + 0.037, v - 0.03, v + 0.03
            crate(m, (a, b), (c, d), (on.z, on.z + 0.012), tray, 1, water)
            for i in range(3):
                for j in range(2):
                    cu, cv = a + (b - a) * (i + 0.5) / 3, c + (d - c) * (j + 0.5) / 2
                    white = (255, 254, 248) if (i + j) % 2 else (238, 237, 228)
                    block(m, (cu - 0.0082, cu + 0.0082), (cv - 0.0105, cv + 0.0105),
                          (on.z + 0.008, on.z + 0.0215), shade(white, 0.98), white)  # fmt: skip


def miso(m: Model, bed: Bed) -> None:
    """Wide cedar tubs bound with bamboo, heaped with brown paste."""
    for i, j, u, v in bed.spots(0.0655, 0.062, 2):
        wood = shade((222, 182, 122), 0.95 + 0.08 * roll(i, j))
        r, h = 0.0305, 0.04
        turned(
            m, (u, v, bed.z),
            ((r * 0.92, 0.0), (r * 0.94, h * 0.2), (r * 0.955, h * 0.36), (r * 0.975, h * 0.64),
             (r * 0.985, h * 0.8), (r, h)),
            (wood, (150, 112, 62), wood, (150, 112, 62), shade(wood, 1.05)), sides=11,
            top=shade(wood, 0.6), tints=(1.0, 0.93),
        )  # fmt: skip
        dome(m, (u, v, bed.z + h - 0.003), r * 0.88, 0.014,
             ((150, 92, 46), (170, 108, 56), (134, 80, 40)), i * 3 + j, sides=9)  # fmt: skip


def furniture(m: Model, bed: Bed) -> None:
    """A wardrobe, chairs stacked, a table on its back with its legs up, and a rolled carpet."""
    oak, pale = (146, 88, 44), (188, 128, 72)
    u0, _ = bed.span
    a, b = u0 + 0.004, u0 + 0.08
    z = bed.z
    for low, high in pieces((z, z + 0.074), 0.026):
        block(m, (a, b), (-0.046, 0.046), (low, high), oak, shade(oak, 1.1))
    block(
        m,
        (a - 0.003, b + 0.003),
        (-0.05, 0.05),
        (z + 0.074, z + 0.08),
        shade(oak, 0.8),
        shade(oak, 1.2),
    )
    for out in (1.0, -1.0):
        on_side(m, (a, b), (z, z + 0.074), out * 0.0461, out, oak)
        for c, d in ((a + 0.005, (a + b) / 2 - 0.002), ((a + b) / 2 + 0.002, b - 0.005)):
            on_side(m, (c, d), (z + 0.008, z + 0.069), out * 0.0466, out, shade(oak, 1.28))
            on_side(
                m,
                (c + 0.005, d - 0.005),
                (z + 0.014, z + 0.063),
                out * 0.047,
                out,
                shade(oak, 0.94),
            )
        on_side(
            m,
            ((a + b) / 2 - 0.007, (a + b) / 2 + 0.007),
            (z + 0.034, z + 0.039),
            out * 0.0476,
            out,
            BRASS,
        )
    table = bed.part(0.27, 0.6)
    c, d = table.span
    for e, f in pieces((c, d), 0.04):
        block(m, (e, f), (-0.05, 0.05), (z, z + 0.008), pale, shade(pale, 0.9), tile=0.035)
    for u in (c + 0.006, d - 0.006):
        for v in (-0.043, 0.043):
            block(
                m, (u - 0.0036, u + 0.0036), (v - 0.0036, v + 0.0036), (z + 0.008, z + 0.046), pale
            )
    rolled(m, (0.0, 0.0, z + 0.025), ((0.0165, c + 0.012), (0.0165, c + 0.034), (0.0165, d - 0.034), (0.0165, d - 0.012)),
           ((170, 44, 46), (222, 178, 96), (170, 44, 46)), sides=9, across=False, ends=(120, 40, 40))  # fmt: skip
    chairs = bed.part(0.62, 1.0)
    for i, j, u, v in chairs.spots(0.044, 0.056, 2):
        _chair(m, (u, v, z), pick((oak, (164, 98, 48), (126, 74, 40)), i, j), 1.0 if j else -1.0)


def _chair(m: Model, at: Vec3, color: RGB, facing: float) -> None:
    u, v, z = at
    half, leg = 0.0155, 0.0026
    for du in (-half + leg, half - leg):
        for dv in (-half + leg, half - leg):
            block(
                m, (u + du - leg, u + du + leg), (v + dv - leg, v + dv + leg), (z, z + 0.024), color
            )
    block(m, (u - half, u + half), (v - half, v + half), (z + 0.024, z + 0.0285), shade(color, 1.1),
          (206, 158, 92))  # fmt: skip
    back = v - facing * (half - leg)
    for du in (-half + leg, half - leg):
        block(
            m,
            (u + du - leg, u + du + leg),
            (back - leg, back + leg),
            (z + 0.0285, z + 0.062),
            color,
        )
    for low in (0.038, 0.052):
        block(m, (u - half + 2 * leg, u + half - 2 * leg), (back - 0.0016, back + 0.0016),
              (z + low, z + low + 0.0065), shade(color, 1.16))  # fmt: skip


def clothes(m: Model, bed: Bed) -> None:
    """Folded clothes stacked in open boxes, pink and blue and white."""
    cloth = ((222, 118, 172), (240, 234, 226), (96, 130, 190), (236, 150, 190), (204, 62, 70),
             (246, 214, 226))  # fmt: skip
    for i, j, u, v in bed.spots(0.062, 0.062, 2):
        a, b, c, d = u - 0.029, u + 0.029, v - 0.029, v + 0.029
        crate(m, (a, b), (c, d), (bed.z, bed.z + 0.014), CRATE, 1, shade(CRATE, 0.5))
        start = int(6 * roll(i, j))
        colors = [cloth[(start + 2 * k + k // 3) % len(cloth)] for k in range(6)]
        layers = 4 + int(2.99 * roll(i, j, 1))
        cloth_stack(m, (u, v, bed.z + 0.006), (0.05, 0.05), colors, layers, 0.0084)
        top = bed.z + 0.006 + 0.0084 * layers + 0.0006
        flat(
            m,
            (u - 0.006, u + 0.006),
            (v - 0.025, v + 0.004),
            top,
            shade(colors[(layers - 1) % 6], 0.76),
        )


def shoes(m: Model, bed: Bed) -> None:
    """Boxes of shoes with lids on, and pairs of boots stood along the top of them."""
    hides = ((142, 82, 48), (104, 62, 42), (176, 110, 62))
    papers = ((238, 222, 186), (224, 198, 152), (232, 190, 168))
    ridge = Bed(bed.half * 0.94, 0.027, bed.z + 0.022, bed.u)
    for on, rows in ((bed, 2), (ridge, 1)):
        for i, j, u, v in on.spots(0.05, 0.062, rows):
            w = min(0.0285, on.wide)
            a, b, c, d = u - 0.0235, u + 0.0235, v - w, v + w
            color = pick(papers, i, j, rows)
            block(m, (a, b), (c, d), (on.z, on.z + 0.021), color, shade(color, 1.05))
            for out, side in ((1.0, d), (-1.0, c)):
                on_side(
                    m,
                    (a, b),
                    (on.z + 0.0135, on.z + 0.021),
                    side + out * 0.0006,
                    out,
                    shade(color, 0.76),
                )
    for i, _, u, _ in ridge.up(0.0215).spots(0.05, 0.1, 1):
        for dv in (-0.0125, 0.0125):
            _boot(m, (u - 0.005, dv, ridge.z + 0.0215), hides[i % len(hides)])


def _boot(m: Model, at: Vec3, color: RGB) -> None:
    u, v, z = at
    sole = (52, 36, 30)
    block(m, (u - 0.0095, u + 0.0205), (v - 0.0078, v + 0.0078), (z, z + 0.004), sole)
    block(
        m,
        (u + 0.004, u + 0.0195),
        (v - 0.0072, v + 0.0072),
        (z + 0.004, z + 0.0145),
        shade(color, 1.16),
    )
    block(m, (u - 0.009, u + 0.004), (v - 0.0072, v + 0.0072), (z + 0.004, z + 0.036), color, sole)
    for out in (1.0, -1.0):
        on_side(
            m,
            (u - 0.009, u + 0.004),
            (z + 0.03, z + 0.036),
            v + out * 0.0077,
            out,
            shade(color, 1.5),
        )


def paper(m: Model, bed: Bed) -> None:
    """Reams of white paper wrapped round with brown bands."""
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.0, 1.0), (0.16, 0.84))):
        on = bed.part(start, end).up(0.0185 * layer)
        for i, j, u, v in on.spots(0.062, 0.062, 2):
            white = shade((244, 240, 226), 0.96 + 0.05 * roll(layer, i, j))
            a, b, c, d = u - 0.0285, u + 0.0285, v - 0.0285, v + 0.0285
            z = (on.z, on.z + 0.0175)
            block(m, (a, b), (c, d), z, white, shade(white, 1.03))
            for out, side in ((1.0, d), (-1.0, c)):
                on_side(m, (u - 0.008, u + 0.008), z, side + out * 0.0006, out, (178, 126, 74))
                on_side(
                    m,
                    (a, b),
                    (z[0] + 0.008, z[0] + 0.0095),
                    side + out * 0.0003,
                    out,
                    shade(white, 0.84),
                )
            for out, end_ in ((1.0, b), (-1.0, a)):
                on_end(m, end_ + out * 0.0003, (c, d), (z[0] + 0.008, z[0] + 0.0095), out, shade(white, 0.84))  # fmt: skip
            flat(m, (u - 0.008, u + 0.008), (c, d), z[1] + 0.0005, (196, 146, 90))


def newspapers(m: Model, bed: Bed) -> None:
    """Bundles of newspapers tied with string, the front page showing on the top sheets."""
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.14, 0.86))):
        on = bed.part(start, end).up(0.03 * layer)
        for i, j, u, v in on.spots(0.064, 0.062, 2):
            page = shade((238, 235, 224), 0.95 + 0.07 * roll(layer, i, j))
            a, b, c, d = u - 0.0285, u + 0.0285, v - 0.0285, v + 0.0285
            top = on.z + 0.0285
            block(m, (a, b), (c, d), (on.z, top), shade(page, 0.96), page)
            for out, side in ((1.0, d), (-1.0, c)):
                for k in range(1, 3):
                    z = on.z + 0.0095 * k
                    on_side(m, (a, b), (z, z + 0.0008), side + out * 0.0004, out, shade(page, 0.7))
                on_side(
                    m,
                    (u - 0.0024, u + 0.0024),
                    (on.z, top),
                    side + out * 0.0008,
                    out,
                    (172, 112, 58),
                )
            for out, side in ((1.0, b), (-1.0, a)):
                for k in range(1, 3):
                    z = on.z + 0.0095 * k
                    on_end(m, side + out * 0.0004, (c, d), (z, z + 0.0008), out, shade(page, 0.7))
            flat(m, (a + 0.005, b - 0.005), (c + 0.005, c + 0.014), top + 0.0005, (58, 56, 58))
            flat(m, (a + 0.005, u - 0.003), (v - 0.006, d - 0.006), top + 0.0005, (128, 126, 124))
            for n in range(2):
                low = v - 0.004 + 0.018 * n
                flat(m, (u + 0.004, b - 0.005), (low, low + 0.0085), top + 0.0005, (170, 168, 160))


def porcelain(m: Model, bed: Bed) -> None:
    """Blue and white vases standing in straw."""
    on = straw_bed(m, bed, 0.016)
    white, blue = (255, 255, 255), (72, 106, 204)
    for i, j, u, v in on.spots(0.043, 0.0425, 3):
        tall = 0.9 + 0.3 * roll(i, j)
        turned(
            m, (u, v, on.z - 0.002),
            ((0.0165, 0.0), (0.0188, 0.02 * tall), (0.0165, 0.031 * tall), (0.0078, 0.04 * tall), (0.0108, 0.048 * tall)),
            (blue, white, shade(blue, 1.16), white), sides=8, top=(70, 80, 120),
            tints=(1.0, 1.0, 0.92),
        )  # fmt: skip


def pots(m: Model, bed: Bed) -> None:
    """Round clay pots with lids, in straw."""
    on = straw_bed(m, bed, 0.014)
    for i, j, u, v in on.spots(0.055, 0.06, 2):
        clay_ = pick(((190, 104, 66), (172, 90, 56), (206, 124, 82)), i, j)
        turned(
            m, (u, v, on.z - 0.002),
            ((0.0155, 0.0), (0.0255, 0.013), (0.0265, 0.021), (0.0215, 0.031), (0.0235, 0.033),
             (0.0205, 0.0375), (0.006, 0.044), (0.0065, 0.049)),
            (shade(clay_, 0.8), clay_, clay_, shade(clay_, 0.66), shade(clay_, 1.14), clay_,
             shade(clay_, 1.14)),
            sides=10, top=shade(clay_, 1.1), tints=(1.0, 0.93, 1.05),
        )  # fmt: skip


def stove_tiles(m: Model, bed: Bed) -> None:
    """Blue stove tiles stood on edge along both sides, their pattern out."""
    frame, blue, pale = (206, 150, 104), (72, 124, 178), (190, 214, 232)
    size = 0.034
    count = int(2 * bed.half / (size + 0.003))
    step = 2 * bed.half / count
    for row in range(2):
        z = bed.z + (size + 0.0015) * row
        for k in range(count):
            if row and not 0.5 < k < count - 1.5:
                continue
            u = bed.u - bed.half + step * (k + 0.5)
            a, b = u - size / 2, u + size / 2
            block(
                m,
                (a, b),
                (-bed.wide * 0.92, bed.wide * 0.92),
                (z, z + size),
                shade(frame, 0.94),
                frame,
            )
            for out in (1.0, -1.0):
                v = out * (bed.wide * 0.92 + 0.0006)
                on_side(m, (a + 0.004, b - 0.004), (z + 0.004, z + size - 0.004), v, out, blue)
                on_side(
                    m, (u - 0.003, u + 0.003), (z + 0.007, z + size - 0.007), v * 1.008, out, pale
                )
                on_side(m, (a + 0.0075, b - 0.0075), (z + size / 2 - 0.003, z + size / 2 + 0.003), v * 1.008, out, pale)  # fmt: skip
            for n in range(3):
                at = -bed.wide * 0.6 + bed.wide * 0.6 * n
                flat(m, (a, b), (at - 0.003, at + 0.003), z + size + 0.0005, shade(frame, 0.66))


def bricks(m: Model, bed: Bed) -> None:
    """Bricks stacked in courses, each a red of its own, pale in the joints."""
    reds = ((206, 88, 62), (186, 72, 52), (222, 108, 78), (168, 64, 48))
    joint = (126, 62, 50)
    stacks = max(2, round(2 * bed.half / 0.092))
    high = 0.0165
    for s in range(stacks):
        on = bed.part(s / stacks + 0.008, (s + 1) / stacks - 0.008)
        (u0, u1), w = on.span, on.wide * 0.94
        for layer in range(4):
            z = on.z + high * layer
            block(m, (u0, u1), (-w, w), (z, z + high), joint)
            shift = 0.0 if layer % 2 == 0 else 0.5
            for k in range(4 if shift else 3):
                a = u0 + (u1 - u0) * max(0.0, (k - shift) / 3)
                b = u0 + (u1 - u0) * min(1.0, (k + 1 - shift) / 3)
                for out in (1.0, -1.0):
                    on_side(m, (a + 0.0026, b - 0.0026), (z + 0.005, z + high), out * (w + 0.0005), out,
                            pick(reds, s, layer, k))  # fmt: skip
                for n in range(4 if layer == 3 else 0):
                    c, d = -w + w * n / 2, -w + w * (n + 1) / 2
                    flat(
                        m,
                        (a + 0.0026, b - 0.0026),
                        (c + 0.005, d - 0.003),
                        z + high + 0.0004,
                        pick(reds, s, n, k, 7),
                    )
            for out, end in ((1.0, u1), (-1.0, u0)):
                for n in range(3):
                    c, d = -w + 2 * w * n / 3, -w + 2 * w * (n + 1) / 3
                    on_end(m, end + out * 0.0005, (c + 0.003, d - 0.003), (z + 0.005, z + high), out,
                           pick(reds, s, layer, n, 3))  # fmt: skip


def glass(m: Model, bed: Bed) -> None:
    """Panes of glass leant on wooden frames along both sides."""
    pane, glint, wood = (170, 222, 236), (232, 248, 252), (178, 130, 80)
    count = max(2, round(2 * bed.half / 0.09))
    step = 2 * bed.half / count
    foot, head, high = bed.wide * 0.9, 0.012, 0.066
    for k in range(count):
        u = bed.u - bed.half + step * (k + 0.5)
        a, b = u - step * 0.43, u + step * 0.43
        patches = [(a, b, 0.0, 1.0, 0.0, pane, -0.4), (a + 0.006, a + 0.018, 0.5, 0.94, 0.0012, glint, -0.4),
                   (a + 0.024, a + 0.03, 0.62, 0.94, 0.0012, glint, -0.4)]  # fmt: skip
        patches += [(e, e + 0.005, 0.0, 1.06, 0.002, wood, MATTE) for e in (a - 0.002, b - 0.003)]
        for out in (1.0, -1.0):
            for c, d, low, top, lift, color, polish in patches:
                (v0, z0), (v1, z1) = (
                    (out * (foot + (head - foot) * t + lift), bed.z + 0.004 + high * t + lift * 0.6)
                    for t in (low, top)
                )
                corners = [(c, v0, z0), (d, v0, z0), (d, v1, z1), (c, v1, z1)]
                add(m, corners, color, way_out(corners, (u, 0.0, bed.z)), polish)
        ridge = (bed.z + high + 0.002, bed.z + high + 0.008)
        block(m, (a - 0.002, b + 0.002), (-head, head), ridge, wood)
    for side in (1.0, -1.0):
        v0, v1 = sorted((side * foot * 0.96, side * bed.wide))
        for n in range(count * 2):
            c = bed.u - bed.half + step / 2 * n
            straw = shade(STRAW, 0.86 + 0.2 * roll(n))
            block(m, (c, c + step / 2), (v0, v1), (bed.z, bed.z + 0.007), straw)


def goods(m: Model, bed: Bed) -> None:
    """Blue crates braced with boards, big and small, the last of them under a sheet."""
    blue = (76, 112, 200)
    sheet(m, bed.part(0.0, 0.3), (74, 84, 78), 0.058, 2)
    sizes = ((0.3, 0.55, -1.0, 1.0, 0.0, 0.054), (0.56, 0.78, -1.0, 0.0, 0.0, 0.034),
             (0.56, 0.78, 0.04, 1.0, 0.0, 0.042), (0.79, 1.0, -1.0, 1.0, 0.0, 0.036),
             (0.58, 0.76, -0.86, -0.1, 0.035, 0.062), (0.83, 0.97, -0.5, 0.5, 0.037, 0.06))  # fmt: skip
    for k, (a, b, c, d, z0, z1) in enumerate(sizes):
        u0, u1 = bed.part(a, b).span
        v0, v1 = c * bed.wide * 0.96, d * bed.wide * 0.96
        color = (176, 130, 80) if k == 4 else shade(blue, 0.9 + 0.2 * roll(k))
        _braced(m, (u0 + 0.001, u1 - 0.001), (v0, v1), (bed.z + z0, bed.z + z1), color)


def _braced(
    m: Model, u: tuple[float, float], v: tuple[float, float], z: tuple[float, float], color: RGB
) -> None:
    """A packing case with a frame of battens and a brace across each side."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    pale, dark = shade(color, 1.26), shade(color, 0.72)
    block(m, u, v, z, color, shade(color, 1.06))
    rim = min(0.007, (u1 - u0) * 0.16)
    for side, out in ((v1, 1.0), (v0, -1.0)):
        near = side + out * 0.0006
        brace(m, (u0 + rim, z0 + rim), (u1 - rim, z1 - rim), 0.006, near, out, dark)
        for e, f, g, h in ((u0, u1, z0, z0 + rim), (u0, u1, z1 - rim, z1), (u0, u0 + rim, z0, z1),
                           (u1 - rim, u1, z0, z1)):  # fmt: skip
            on_side(m, (e, f), (g, h), near + out * 0.0005, out, pale)
    for end, out in ((u1, 1.0), (u0, -1.0)):
        near = end + out * 0.0006
        for e, f, g, h in ((v0, v1, z0, z0 + rim), (v0, v1, z1 - rim, z1), (v0, v0 + rim, z0, z1),
                           (v1 - rim, v1, z0, z1)):  # fmt: skip
            on_end(m, near, (e, f), (g, h), out, pale)
    for e, f, g, h in ((u0, u1, v0, v0 + rim * 1.4), (u0, u1, v1 - rim * 1.4, v1), (u0, u0 + rim, v0, v1),
                       (u1 - rim, u1, v0, v1)):  # fmt: skip
        flat(m, (e, f), (g, h), z1 + 0.0005, pale)


def luxuries(m: Model, bed: Bed) -> None:
    """Purple trunks with gilt corners, striped hat boxes and a casket open on pearls."""
    purple = (112, 56, 130)
    for i, j, u, v in bed.part(0.0, 0.56).spots(0.094, 0.062, 2):
        _chest(m, (u, v, bed.z), (0.086, 0.056, 0.036), shade(purple, 0.94 + 0.16 * roll(i, j)))
    above = bed.part(0.1, 0.46).up(0.037)
    for _, _, u, v in above.spots(0.08, 0.08, 1):
        _chest(m, (u, v, above.z), (0.074, 0.06, 0.028), shade(purple, 1.24))
        flat(m, (u - 0.03, u + 0.03), (v - 0.024, v + 0.024), above.z + 0.0292, (64, 30, 76))
        for k in range(8):
            ball(m, (u - 0.0225 + 0.015 * (k % 4), v - 0.011 + 0.022 * (k // 4), above.z + 0.027), 0.0072,
                 pick(((250, 244, 236), (244, 204, 96)), k, 2), 5)  # fmt: skip
    for i, j, u, v in bed.part(0.58, 1.0).spots(0.062, 0.062, 2):
        a, b = pick((((206, 150, 206), (244, 232, 240)), ((226, 176, 74), (112, 56, 130))), i, j)
        high = 0.032 + 0.012 * roll(i, j, 2)
        turned(m, (u, v, bed.z), ((0.0275, 0.0), (0.0275, high), (0.029, high), (0.029, high + 0.008)),
               (a, b, b), sides=12, top=shade(b, 1.04), tints=(1.0, 0.8))  # fmt: skip


def castings(m: Model, bed: Bed) -> None:
    """Iron castings: a stove, wheels, pipes and pans."""
    iron_ = (102, 102, 110)
    u0, _ = bed.span
    z = bed.z
    a, b = u0 + 0.008, u0 + 0.064
    block(m, (a, b), (-0.036, 0.036), (z + 0.007, z + 0.05), iron_, shade(iron_, 1.12))
    for u in (a + 0.005, b - 0.005):
        block(m, (u - 0.004, u + 0.004), (-0.034, 0.034), (z, z + 0.007), shade(iron_, 0.7))
    for out in (1.0, -1.0):
        on_side(
            m, (a + 0.008, b - 0.008), (z + 0.016, z + 0.038), out * 0.0366, out, shade(iron_, 0.6)
        )
        on_side(m, (a + 0.014, b - 0.014), (z + 0.021, z + 0.031), out * 0.037, out, (236, 130, 50))
    turned(m, ((a + b) / 2, 0.0, z + 0.05), ((0.0085, 0.0), (0.0085, 0.024), (0.0115, 0.024), (0.0115, 0.029)),
           (iron_, iron_, shade(iron_, 1.2)), sides=8, top=(36, 36, 40))  # fmt: skip
    wheels = bed.part(0.24, 0.62)
    for i, _, u, _ in wheels.spots(0.07, 0.2, 1):
        for k, v in enumerate((-0.042, 0.0, 0.042)):
            wheel(
                m, u, v, z + 0.0335, 0.033, shade(iron_, 0.94 + 0.24 * roll(i, k)), 3, thick=0.004
            )
    pipes = bed.part(0.64, 1.0)
    c, d = pipes.span
    for row in range(3):
        for k in range(4 - row):
            v = (k - (3 - row) / 2) * 0.03
            at = z + 0.0145 + 0.025 * row
            tint = shade(iron_, 0.94 + 0.2 * roll(row, k))
            rolled(m, (0.0, v, at), ((0.0142, c), (0.0142, (c + d) / 2), (0.0142, d)), (tint, tint),
                   sides=8, across=False, ends=shade(iron_, 1.2), tints=(1.0, 0.88, 1.08))  # fmt: skip
            ring, _ = circle(8)
            for end, out in ((c, -1.0), (d, 1.0)):
                add(m, [(end + out * 0.0005, v + 0.0092 * p, at + 0.0092 * q) for p, q in ring[:-1]],
                    (30, 30, 34), (out, 0, 0))  # fmt: skip


def oil(m: Model, bed: Bed) -> None:
    """Drums of oil, black and ribbed, with blue lids."""
    for layer, (start, end, rows) in enumerate(((0.0, 1.0, 2), (0.2, 0.8, 1))):
        on = bed.part(start, end).up(0.046 * layer)
        for _, _, u, v in on.spots(0.06, 0.06, rows):
            keg(
                m,
                (u, v, on.z),
                (58, 56, 64),
                (46, 44, 52),
                (96, 94, 104),
                0.0285,
                0.046,
                polish=SATIN,
            )


def fuel(m: Model, bed: Bed) -> None:
    """Yellow cans of fuel with a cross pressed in their sides, and two drums."""
    yellow = (222, 184, 52)
    for layer, (start, end) in enumerate(((0.0, 0.72), (0.08, 0.64))):
        on = bed.part(start, end).up(0.035 * layer)
        for i, j, u, v in on.spots(0.031, 0.031, 4):
            if layer == 0 and j in (1, 2) and 0.2 < (i + 0.5) * 0.031 / (2 * on.half) < 0.8:
                continue
            color = shade(yellow, 0.92 + 0.14 * roll(layer, i, j))
            a, b, c, d = u - 0.0136, u + 0.0136, v - 0.0136, v + 0.0136
            block(m, (a, b), (c, d), (on.z, on.z + 0.029), color, shade(color, 1.06))
            for out, side in ((1.0, d), (-1.0, c)):
                if abs(side) < on.wide * 0.7:
                    continue
                near = side + out * 0.0005
                for p, q in (((a + 0.004, on.z + 0.005), (b - 0.004, on.z + 0.024)),
                             ((a + 0.004, on.z + 0.024), (b - 0.004, on.z + 0.005))):  # fmt: skip
                    brace(m, p, q, 0.0046, near, out, shade(color, 0.72))
            block(m, (u - 0.008, u + 0.004), (v - 0.0026, v + 0.0026), (on.z + 0.029, on.z + 0.0335),
                  shade(color, 0.7))  # fmt: skip
    for _, _, u, v in bed.part(0.74, 1.0).spots(0.06, 0.06, 2):
        keg(m, (u, v, bed.z), yellow, (196, 150, 40), (176, 136, 38), 0.0275, 0.05)


def gas(m: Model, bed: Bed) -> None:
    """Blue bottles of gas stood in rows, brass valves on top."""
    blue = (96, 156, 214)
    for i, j, u, v in bed.spots(0.0345, 0.0325, 4):
        color = shade(blue, 0.94 + 0.12 * roll(i, j))
        outer = j in (0, 3)
        profile = ((0.015, 0.0), (0.015, 0.032), (0.015, 0.039), (0.0052, 0.052), (0.0052, 0.06))
        bands = (color, (236, 240, 244) if outer else color, shade(color, 1.1), BRASS)
        turned(m, (u, v, bed.z), profile, bands, sides=6, top=BRASS, tints=(1.0, 0.9, 1.06))


def steel(m: Model, bed: Bed) -> None:
    """Girders laid side by side, their ends showing the letter I."""
    grey = (146, 160, 180)
    u0, u1 = bed.span
    half, web, flange, high = 0.0185, 0.0045, 0.0055, 0.0235
    for row in range(3):
        many = 3 - row
        for k in range(many):
            v = (k - (many - 1) / 2) * bed.wide * 0.64
            z = bed.z + 0.0245 * row
            color = shade(grey, 0.92 + 0.14 * roll(row, k))
            shift = 0.006 * (roll(row, k, 1) - 0.5)
            ends = (u0 + shift, u1 + shift)
            for a, b in pieces(ends, 0.075):
                for out in (1.0, -1.0):
                    on_side(m, (a, b), (z, z + flange), v + out * half, out, shade(color, 0.8))
                    on_side(
                        m,
                        (a, b),
                        (z + flange, z + high - flange),
                        v + out * web,
                        out,
                        shade(color, 0.5),
                    )
                    on_side(m, (a, b), (z + high - flange, z + high), v + out * half, out, color)
                    flat(m, (a, b), tuple(sorted((v, v + out * half))), z + high, shade(color, 1.1))
                    flat(
                        m,
                        (a, b),
                        tuple(sorted((v + out * web, v + out * half))),
                        z + flange,
                        shade(color, 0.7),
                    )
            for end, out in zip(ends, (-1.0, 1.0), strict=True):
                on_end(m, end, (v - half, v + half), (z, z + high), out, shade(color, 0.4))
                for c, d, e, f in (
                    (-half, half, 0.0, flange),
                    (-half, half, high - flange, high),
                    (-web, web, 0.0, high),
                ):
                    on_end(
                        m,
                        end + out * 0.0005,
                        (v + c, v + d),
                        (z + e, z + f),
                        out,
                        shade(color, 1.14),
                    )


def guns(m: Model, bed: Bed) -> None:
    """A field gun lashed down on its wheels between olive cases of rifles."""
    olive, bronze = (104, 112, 68), (176, 130, 66)
    z = bed.z
    for start, end in ((0.0, 0.3), (0.72, 1.0)):
        a, b = bed.part(start, end).span
        for layer in range(2):
            low = z + 0.019 * layer
            for c, d in ((-bed.wide * 0.96, -0.003), (0.003, bed.wide * 0.96)):
                color = shade(olive, 0.94 + 0.16 * roll(layer, int(c * 100), int(start * 9)))
                crate(
                    m,
                    (a + 0.002, b - 0.002),
                    (c, d),
                    (low, low + 0.0175),
                    color,
                    1,
                    shade(color, 1.1),
                )
        for v in (-0.034, -0.014, 0.014, 0.034):
            c, d = a + 0.01, b - 0.01
            block(
                m,
                (c, c + (d - c) * 0.42),
                (v - 0.0042, v + 0.0042),
                (z + 0.038, z + 0.044),
                (150, 92, 48),
            )
            block(
                m,
                (c + (d - c) * 0.42, d),
                (v - 0.0022, v + 0.0022),
                (z + 0.039, z + 0.0435),
                (60, 62, 70),
            )
    u = bed.u + 0.004
    for v in (-0.037, 0.037):
        wheel(m, u, v, z + 0.0265, 0.026, (150, 100, 58), 4)
    axis = z + 0.036
    rolled(
        m, (u, 0.0, axis),
        ((0.006, -0.056), (0.0115, -0.05), (0.0145, -0.044), (0.0135, -0.012), (0.0145, -0.008),
         (0.0105, 0.046), (0.0135, 0.052), (0.0135, 0.058)),
        (bronze, bronze, bronze, shade(bronze, 1.2), bronze, bronze, shade(bronze, 1.2)), sides=9,
        across=False, ends=(44, 36, 32), polish=0.15,
    )  # fmt: skip
    trail = [(u - 0.07, 0.012, z + 0.004), (u - 0.07, -0.012, z + 0.004), (u, -0.012, z + 0.03),
             (u, 0.012, z + 0.03)]  # fmt: skip
    add(m, trail, (128, 86, 50), way_out(trail, (u, 0.0, z - 0.05)))


def fertiliser(m: Model, bed: Bed) -> None:
    """Pale sacks of fertiliser laid up in courses, a green leaf printed on each."""
    _laid_sacks(m, bed, (222, 202, 156), (88, 150, 70))


def cement(m: Model, bed: Bed) -> None:
    """Grey sacks of cement laid up in courses."""
    _laid_sacks(m, bed, (176, 176, 170), (112, 114, 118))


def _laid_sacks(m: Model, bed: Bed, color: RGB, mark: RGB) -> None:
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.03, 0.97), (0.14, 0.86))):
        on = bed.part(start, end).up(0.0205 * layer)
        for i, j, u, v in on.spots(0.074, 0.062, 2):
            tint = shade(color, 0.93 + 0.12 * roll(layer, i, j))
            pillow(m, (u, v, on.z), (0.072, 0.06, 0.0235), tint)
            flat(m, (u - 0.011, u + 0.011), (v - 0.009, v + 0.009), on.z + 0.0242, mark)


def tools(m: Model, bed: Bed) -> None:
    """Crates of tools, handles of spades, hammers and saws standing out of them."""
    for i, j, u, v in bed.spots(0.074, 0.062, 2):
        a, b, c, d = u - 0.035, u + 0.035, v - 0.029, v + 0.029
        crate(m, (a, b), (c, d), (bed.z, bed.z + 0.026), (120, 134, 158), 2, (52, 56, 66))
        for k in range(5):
            cu, cv = a + 0.009 + 0.013 * k, v + 0.016 * (roll(i, j, k) - 0.5) * 2
            high = 0.044 + 0.018 * roll(i, j, k, 1)
            block(m, (cu - 0.0026, cu + 0.0026), (cv - 0.0026, cv + 0.0026), (bed.z + 0.02, bed.z + high),
                  (196, 146, 84))  # fmt: skip
            if k % 2 == 0:
                block(m, (cu - 0.0075, cu + 0.0075), (cv - 0.004, cv + 0.004),
                      (bed.z + high, bed.z + high + 0.008), (150, 158, 172), (196, 204, 214))  # fmt: skip
            else:
                block(m, (cu - 0.006, cu + 0.006), (cv - 0.0026, cv + 0.0026),
                      (bed.z + high, bed.z + high + 0.005), (196, 146, 84))  # fmt: skip


def chemicals(m: Model, bed: Bed) -> None:
    """Glass balloons of green acid in wicker."""
    for i, j, u, v in bed.spots(0.0605, 0.06, 2):
        turned(m, (u, v, bed.z), ((0.0235, 0.0), (0.028, 0.012), (0.027, 0.022), (0.0285, 0.025)),
               (WICKER, shade(WICKER, 0.82), shade(WICKER, 1.2)), sides=10, tints=(1.0, 0.86))  # fmt: skip
        green = pick(((122, 200, 92), (142, 214, 112)), i, j)
        turned(m, (u, v, bed.z + 0.02), ((0.0255, 0.0), (0.0245, 0.011), (0.0135, 0.022), (0.0062, 0.026), (0.0062, 0.034)),
               (green, shade(green, 1.14), shade(green, 0.92), (226, 206, 160)), sides=9, top=(150, 104, 62),
               tints=(1.0, 0.9, 1.1), polish=SATIN)  # fmt: skip


def machinery(m: Model, bed: Bed) -> None:
    """A steam engine's flywheel and cylinder, and great gear wheels, half under a sheet."""
    sheet(m, bed.part(0.0, 0.34), (70, 86, 70), 0.064, 6)
    grey, green = (112, 118, 130), (66, 104, 84)
    a, b = bed.part(0.36, 0.72).span
    z = bed.z
    for c, d in pieces((a, b), 0.045):
        block(m, (c, d), (-0.048, 0.048), (z, z + 0.018), green, shade(green, 1.14), tile=0.05)
    block(
        m,
        (a + 0.006, a + 0.05),
        (-0.026, 0.026),
        (z + 0.018, z + 0.05),
        shade(green, 1.1),
        shade(green, 1.26),
    )
    turned(m, (a + 0.028, 0.0, z + 0.05), ((0.0115, 0.0), (0.0115, 0.018)), (BRASS,), sides=8,
           top=shade(BRASS, 1.1))  # fmt: skip
    for v in (-0.04, 0.04):
        wheel(m, b - 0.03, v, z + 0.039, 0.033, (176, 62, 48), 3)
    gears = bed.part(0.75, 1.0)
    for _, _, u, _ in gears.spots(0.06, 0.2, 1):
        for k, v in enumerate((-0.04, -0.013, 0.014, 0.041)):
            wheel(
                m, u, v, z + 0.0315, 0.031, shade(grey, 0.9 + 0.1 * k), 2, shade(grey, 0.6), 0.009
            )


def plastics(m: Model, bed: Bed) -> None:
    """Tubs of pellets, red and blue and yellow."""
    for i, j, u, v in bed.spots(0.06, 0.06, 2):
        color = pick(((226, 70, 84), (64, 112, 204), (240, 196, 60), (240, 240, 244)), i, j)
        turned(m, (u, v, bed.z), ((0.024, 0.0), (0.0275, 0.04), (0.0295, 0.04), (0.0295, 0.045)),
               (color, shade(color, 1.1), shade(color, 1.16)), sides=10, top=shade(color, 0.6),
               tints=(1.0, 0.94))  # fmt: skip
        dome(m, (u, v, bed.z + 0.044), 0.0255, 0.012,
             ((238, 90, 96), (250, 214, 92), (110, 170, 232), (250, 250, 250)), i * 5 + j)  # fmt: skip


def electronics(m: Model, bed: Bed) -> None:
    """Dark cases with bright screens and dials."""
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.16, 0.84))):
        on = bed.part(start, end).up(0.034 * layer)
        for _, _, u, v in on.spots(0.064, 0.062, 2):
            block(m, (u - 0.03, u + 0.03), (v - 0.029, v + 0.029), (on.z, on.z + 0.033), (52, 68, 92),
                  (78, 98, 126))  # fmt: skip
            for out in (1.0, -1.0):
                face = v + out * 0.0296
                on_side(
                    m,
                    (u - 0.022, u + 0.008),
                    (on.z + 0.008, on.z + 0.026),
                    face,
                    out,
                    (84, 212, 220),
                )
                on_side(
                    m,
                    (u + 0.013, u + 0.022),
                    (on.z + 0.018, on.z + 0.026),
                    face,
                    out,
                    (240, 196, 90),
                )


def appliances(m: Model, bed: Bed) -> None:
    """White refrigerators and stoves on pallets."""
    for i, j, u, v in bed.spots(0.05, 0.062, 2):
        tall = 0.062 if roll(i, j) < 0.6 else 0.036
        white = (228, 232, 236)
        block(m, (u - 0.0225, u + 0.0225), (v - 0.028, v + 0.028), (bed.z + 0.005, bed.z + tall), white,
              (240, 243, 246))  # fmt: skip
        for out in (1.0, -1.0):
            face = v + out * 0.0286
            seam = bed.z + tall * 0.64
            on_side(
                m,
                (u - 0.0225, u + 0.0225),
                (seam - 0.0014, seam + 0.0014),
                face,
                out,
                (150, 158, 168),
            )
            on_side(m, (u + 0.011, u + 0.015), (bed.z + tall * 0.36, bed.z + tall * 0.58), face, out, (112, 120, 132))  # fmt: skip
        block(m, (u - 0.024, u + 0.024), (v - 0.029, v + 0.029), (bed.z, bed.z + 0.005), OLD_CRATE)


def hops(m: Model, bed: Bed) -> None:
    """Long pockets of hops and baskets of the green cones."""
    green = ((150, 192, 84), (126, 172, 66), (176, 212, 108))
    for row, k, u, z, covered in stacked(bed.part(0.0, 0.5), 0.0285, 2):
        r, h = 0.028, bed.wide * 0.94
        color = shade((206, 190, 136), 0.95 + 0.1 * roll(row, k))
        profile = (
            (r * 0.8, -h),
            (r, -h * 0.84),
            (r, -h * 0.3),
            (r, h * 0.3),
            (r, h * 0.84),
            (r * 0.8, h),
        )
        bands = (color, color, (112, 156, 66), color, color)
        if covered:
            profile, bands = ((r * 0.8, -h), (r * 0.8, h)), (color,)
        rolled(
            m,
            (u, 0.0, z),
            profile,
            bands,
            sides=9,
            ends=shade(color, 1.06),
            tints=(1.0, 0.93, 1.05),
        )
    for i, j, u, v in bed.part(0.52, 1.0).spots(0.0605, 0.06, 2):
        turned(m, (u, v, bed.z), ((0.023, 0.0), (0.026, 0.014), (0.029, 0.026)),
               (WICKER, shade(WICKER, 1.16)), sides=10, top=shade(WICKER, 0.5), tints=(1.0, 0.86))  # fmt: skip
        pile(m, (u, v, bed.z + 0.02), 0.0275, 0.01, green, i * 3 + j)


# How each good looks up close on an open wagon, and far out: the colour of the block it is then,
# how high it stands and the colour of its top.
@dataclass(frozen=True)
class Load:
    build: Callable[[Model, Bed], None]
    color: RGB
    rise: float = 0.05
    top: RGB | None = None


LOADS: dict[Good, Load] = {
    Good.WHEAT: Load(wheat, (222, 178, 84), 0.058),
    Good.APPLES: Load(apples, (176, 60, 44), 0.042, (204, 44, 40)),
    Good.BANANAS: Load(bananas, (236, 200, 60), 0.038),
    Good.DATES: Load(dates, (150, 104, 62), 0.042, (110, 60, 34)),
    Good.ORANGES: Load(oranges, (206, 138, 62), 0.045, (240, 140, 36)),
    Good.SUGAR: Load(sugar, (150, 168, 76), 0.06),
    Good.HONEY: Load(honey, (226, 160, 50), 0.048),
    Good.FISH: Load(fish, (150, 170, 182), 0.038, (128, 166, 190)),
    Good.CANS: Load(cans, (238, 160, 92), 0.056, (206, 190, 176)),
    Good.BREAD: Load(bread, (190, 128, 66), 0.04, (206, 140, 70)),
    Good.LOGS: Load(logs, (122, 82, 50), 0.07),
    Good.PLANKS: Load(planks, (216, 174, 110), 0.06),
    Good.WOOD_CHIPS: Load(wood_chips, (220, 184, 122), 0.048),
    Good.COAL: Load(coal, (30, 30, 33), 0.045),
    Good.IRON: Load(iron, (146, 80, 58), 0.042),
    Good.COPPER: Load(copper, (194, 118, 70), 0.042),
    Good.GOLD: Load(gold, (236, 184, 56), 0.05),
    Good.DIAMONDS: Load(diamonds, (90, 100, 124), 0.042, (196, 234, 250)),
    Good.SILVER: Load(silver, (200, 206, 216), 0.05),
    Good.OIL: Load(oil, (58, 56, 64), 0.07),
    Good.SALT: Load(salt, (238, 241, 246), 0.046),
    Good.WOOL: Load(wool, (234, 226, 202), 0.066),
    Good.COTTON: Load(cotton, (244, 241, 232), 0.068),
    Good.GRAPES: Load(grapes, (164, 112, 68), 0.046, (100, 52, 120)),
    Good.COFFEE: Load(coffee, (200, 168, 116), 0.048, (84, 50, 30)),
    Good.RUBBER: Load(rubber, (58, 56, 52), 0.05),
    Good.WAX: Load(wax, (236, 218, 152), 0.052),
    Good.FERTILISER: Load(fertiliser, (220, 200, 156), 0.056, (206, 196, 146)),
    Good.INCENSE: Load(incense, (176, 136, 198), 0.056),
    Good.FURS: Load(furs, (134, 94, 62), 0.044),
    Good.SILK: Load(silk, (236, 224, 198), 0.06),
    Good.COCOA: Load(cocoa, (146, 96, 58), 0.044, (196, 100, 44)),
    Good.STEEL: Load(steel, (142, 156, 176), 0.066),
    Good.TOOLS: Load(tools, (124, 134, 154), 0.04, (186, 148, 100)),
    Good.FUEL: Load(fuel, (218, 180, 54), 0.06),
    Good.GAS: Load(gas, (100, 158, 214), 0.052),
    Good.CHEMICALS: Load(chemicals, (168, 130, 78), 0.046, (130, 204, 100)),
    Good.FURNITURE: Load(furniture, (152, 94, 50), 0.06),
    Good.CLOTHES: Load(clothes, (226, 150, 188), 0.05),
    Good.BARRELS: Load(barrels, (204, 158, 98), 0.07),
    Good.WINE: Load(wine, (130, 72, 52), 0.076),
    Good.ELECTRONICS: Load(electronics, (60, 88, 112), 0.064),
    Good.GUNS: Load(guns, (108, 112, 70), 0.046),
    Good.GOODS: Load(goods, (80, 114, 196), 0.052),
    Good.CLAY: Load(clay, (192, 108, 66), 0.044),
    Good.LIMESTONE: Load(limestone, (222, 217, 200), 0.04),
    Good.SAND: Load(sand, (238, 216, 148), 0.042),
    Good.POTATOES: Load(potatoes, (182, 144, 90), 0.044),
    Good.RICE: Load(rice, (224, 204, 150), 0.07),
    Good.SOYBEANS: Load(soybeans, (194, 170, 122), 0.048, (208, 196, 110)),
    Good.MAIZE: Load(maize, (238, 186, 50), 0.042),
    Good.SOY_SAUCE: Load(soy_sauce, (88, 52, 38), 0.066),
    Good.TOFU: Load(tofu, (150, 176, 198), 0.05, (246, 244, 234)),
    Good.MISO: Load(miso, (216, 176, 118), 0.046, (152, 96, 50)),
    Good.TEA: Load(tea, (206, 184, 136), 0.066, (92, 138, 58)),
    Good.DRIED_FISH: Load(dried_fish, (200, 156, 90), 0.06),
    Good.EGGS: Load(eggs, (200, 162, 92), 0.042, (244, 234, 212)),
    Good.FLAX: Load(flax, (150, 156, 92), 0.056, (120, 140, 216)),
    Good.HOPS: Load(hops, (176, 186, 108), 0.054),
    Good.MACHINERY: Load(machinery, (92, 106, 100), 0.056),
    Good.BRICKS: Load(bricks, (176, 76, 54), 0.06),
    Good.CEMENT: Load(cement, (174, 174, 168), 0.056),
    Good.GLASS: Load(glass, (150, 206, 222), 0.058),
    Good.BEER: Load(beer, (214, 146, 56), 0.074),
    Good.VODKA: Load(vodka, (206, 190, 160), 0.058, (210, 226, 234)),
    Good.SAKE: Load(sake, (236, 226, 204), 0.066),
    Good.LEATHER: Load(leather, (152, 94, 52), 0.056),
    Good.SHOES: Load(shoes, (200, 172, 130), 0.044, (98, 60, 40)),
    Good.PLASTICS: Load(plastics, (214, 90, 100), 0.05),
    Good.APPLIANCES: Load(appliances, (228, 232, 236), 0.056),
    Good.PAPER: Load(paper, (242, 237, 222), 0.054),
    Good.NEWSPAPERS: Load(newspapers, (206, 203, 192), 0.056),
    Good.REFINED_SUGAR: Load(refined_sugar, (112, 136, 196), 0.05, (250, 244, 244)),
    Good.PORCELAIN: Load(porcelain, (214, 222, 240), 0.048),
    Good.MEAT: Load(meat, (200, 92, 78), 0.066, (236, 226, 214)),
    Good.MILK: Load(milk, (232, 234, 232), 0.056),
    Good.DAIRY: Load(dairy, (234, 188, 82), 0.052),
    Good.POTS: Load(pots, (190, 108, 70), 0.044),
    Good.STOVE_TILES: Load(stove_tiles, (96, 138, 182), 0.064, (206, 150, 104)),
    Good.CASTINGS: Load(castings, (90, 90, 98), 0.06),
    Good.SAUSAGES: Load(sausages, (172, 76, 54), 0.066, (236, 226, 214)),
    Good.JUICE: Load(juice, (212, 152, 80), 0.07),
    Good.COLA: Load(cola, (190, 38, 42), 0.056, (110, 46, 40)),
    Good.LUXURIES: Load(luxuries, (124, 68, 142), 0.054),
}


# Animals --------------------------------------------------------------------------------------


def _facing(*key: int) -> float:
    return 1.0 if roll(*key) < 0.5 else -1.0


def cattle(m: Model, bed: Bed) -> None:
    """Cows standing along the wagon, brown with white faces and black and white, their heads up."""
    coats = (
        ((158, 92, 52), None, (240, 232, 218)), ((242, 238, 230), (46, 44, 46), (46, 44, 46)),
        ((186, 120, 72), None, (200, 136, 86)), ((46, 44, 46), (242, 238, 230), (242, 238, 230)),
    )  # fmt: skip
    for i, j, u, v in bed.spots(0.1, 0.056, 2):
        flip = 1.0 if (i + j) % 2 else -1.0
        main, patch, face = coats[(i * 3 + j) % len(coats)]
        u += 0.008 * (roll(i, j, 1) - 0.5)
        z = bed.z
        for a, b, w, low, high in ((-0.04, -0.012, 0.0185, 0.017, 0.044), (-0.012, 0.014, 0.0185, 0.014, 0.0435),
                                   (0.014, 0.029, 0.0165, 0.016, 0.045)):  # fmt: skip
            c, d = sorted((u + flip * a, u + flip * b))
            block(
                m, (c, d), (v - w, v + w), (z + low, z + high), shade(main, 1.04), shade(main, 1.1)
            )
            if patch is not None and a == -0.012:
                flat(m, (c, d - 0.006), (v - w, v + w * 0.4), z + high + 0.0005, patch)
                for out in (1.0, -1.0):
                    on_side(
                        m,
                        (c, d - 0.006),
                        (z + low + 0.006, z + high),
                        v + out * (w + 0.0005),
                        out,
                        patch,
                    )
        for a in (-0.035, 0.022):
            c = u + flip * a
            for dv in (-0.012, 0.012):
                block(
                    m,
                    (c - 0.0035, c + 0.0035),
                    (v + dv - 0.0035, v + dv + 0.0035),
                    (z, z + 0.017),
                    main,
                )
        c, d = sorted((u + flip * 0.027, u + flip * 0.0475))
        block(m, (c, d), (v - 0.0095, v + 0.0095), (z + 0.035, z + 0.053), face, shade(face, 1.06))
        c, d = sorted((u + flip * 0.0475, u + flip * 0.0515))
        block(m, (c, d), (v - 0.0075, v + 0.0075), (z + 0.035, z + 0.045), (226, 180, 162))
        horn = u + flip * 0.032
        block(
            m,
            (horn - 0.0025, horn + 0.0025),
            (v - 0.016, v + 0.016),
            (z + 0.053, z + 0.057),
            (244, 232, 200),
        )


def pigs(m: Model, bed: Bed) -> None:
    """Pink pigs crowded together."""
    pinks = ((232, 160, 148), (240, 176, 164), (218, 142, 130), (226, 168, 150))
    for i, j, u, v in bed.spots(0.0605, 0.037, 3):
        flip = _facing(i, j, 4)
        color = pick(pinks, i, j)
        u += 0.01 * (roll(i, j, 1) - 0.5)
        z = bed.z
        for a, b, w, low, high in ((-0.025, 0.004, 0.0125, 0.006, 0.0285), (0.004, 0.017, 0.0115, 0.007, 0.0275),
                                   (0.017, 0.0245, 0.006, 0.009, 0.0195)):  # fmt: skip
            c, d = sorted((u + flip * a, u + flip * b))
            tint = color if w > 0.007 else shade(color, 0.86)
            block(m, (c, d), (v - w, v + w), (z + low, z + high), tint, shade(tint, 1.08))
        ear = u + flip * 0.009
        block(m, (ear - 0.0025, ear + 0.0025), (v - 0.0115, v + 0.0115), (z + 0.0275, z + 0.032),
              shade(color, 0.84))  # fmt: skip
        for a in (-0.019, 0.011):
            c = u + flip * a
            block(
                m, (c - 0.003, c + 0.003), (v - 0.009, v + 0.009), (z, z + 0.007), shade(color, 0.8)
            )


def _two_decks(m: Model, bed: Bed, high: float) -> tuple[Bed, Bed]:
    """A second deck of boards `high` over the bed."""
    for k, (a, b) in enumerate(pieces(bed.span, 0.04)):
        color = shade((150, 122, 90), 0.92 + 0.14 * roll(k))
        for c, d in pieces((-bed.wide, bed.wide), 0.042):
            block(m, (a, b), (c, d), (bed.z + high - 0.004, bed.z + high), (126, 98, 70), color)
    return bed, bed.up(high)


def sheep(m: Model, bed: Bed) -> None:
    """White sheep with black faces on two decks."""
    wool_ = ((250, 246, 232), (236, 230, 212), (255, 252, 242))
    for level, on in enumerate(_two_decks(m, bed, 0.045)):
        for i, j, u, v in on.spots(0.0475, 0.037, 3):
            if level == 0 and j == 1:
                continue
            flip = _facing(level, i, j)
            u += 0.008 * (roll(level, i, j, 1) - 0.5)
            dome(
                m,
                (u - flip * 0.003, v, on.z + 0.004),
                0.0185,
                0.027,
                wool_,
                level * 40 + i * 3 + j,
                7,
                0.74,
            )
            c, d = sorted((u + flip * 0.0125, u + flip * 0.0235))
            block(
                m,
                (c, d),
                (v - 0.005, v + 0.005),
                (on.z + 0.015, on.z + 0.027),
                (58, 52, 50),
                (72, 66, 64),
            )


def chickens(m: Model, bed: Bed) -> None:
    """White and brown hens with red combs on two decks."""
    for level, on in enumerate(_two_decks(m, bed, 0.045)):
        for i, j, u, v in on.spots(0.034, 0.037, 3):
            if level == 0 and j == 1:
                continue
            flip = _facing(level, i, j, 7)
            color = pick(
                ((252, 248, 238), (252, 248, 238), (206, 134, 78), (240, 232, 214)), level, i, j
            )
            u += 0.006 * (roll(level, i, j) - 0.5)
            z = on.z
            dome(
                m,
                (u - flip * 0.002, v, z),
                0.0135,
                0.018,
                (color, shade(color, 0.9), shade(color, 1.06)),
                i * 5 + j,
                6,
                0.8,
            )
            c, d = sorted((u + flip * 0.006, u + flip * 0.0125))
            block(
                m,
                (c, d),
                (v - 0.0032, v + 0.0032),
                (z + 0.01, z + 0.0245),
                color,
                shade(color, 1.06),
            )
            for out in (1.0, -1.0):
                on_side(m, (c, d), (z + 0.0245, z + 0.0295), v + out * 0.0014, out, (206, 48, 42))


# What each animal's wagon looks like: the herd, and far out a block in its colour.
HERDS: dict[Good, Load] = {
    Good.CATTLE: Load(cattle, (150, 112, 82), 0.046),
    Good.PIGS: Load(pigs, (232, 164, 152), 0.034),
    Good.SHEEP: Load(sheep, (236, 230, 214), 0.08),
    Good.CHICKENS: Load(chickens, (240, 230, 208), 0.08),
}


def loaded(m: Model, good: Good, bed: Bed) -> None:
    """Puts a good's load on the bed: far out a block in its colours with a narrower one on top,
    up close the things themselves."""
    load = LOADS[good]
    u0, u1 = bed.span
    w, z = bed.wide, bed.z
    with m.coarse():
        m.box((u0, u1), (-w, w), (z, z + load.rise * 0.6), load.color)
        m.box((u0 + 0.03, u1 - 0.03), (-w * 0.62, w * 0.62), (z + load.rise * 0.6, z + load.rise),
              load.top or load.color)  # fmt: skip
    if keeping_fine():
        load.build(m, bed)
