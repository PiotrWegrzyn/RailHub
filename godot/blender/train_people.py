"""People who ride the trial's trains: passengers at their windows, clerks and guards at work, in metres.

Each is drawn about the middle of the seat or of the floor it is on and looks forward, along x: `Train.moved` puts it in its
place. A grown one is 1.75 m tall on its feet. They are all fine, as nobody can be made out from afar.
"""

import math
from collections.abc import Sequence
from itertools import pairwise
from typing import NamedTuple

from mathutils import Vector
from train_kit import Paint, Point, Train

FAIR = Paint((232, 194, 160), "matte")
RUDDY = Paint((222, 172, 138), "matte")
TANNED = Paint((210, 160, 122), "matte")
DARK_HAIR = Paint((40, 32, 28), "matte")
BROWN_HAIR = Paint((96, 64, 40), "matte")
FAIR_HAIR = Paint((166, 132, 86), "matte")
GREY_HAIR = Paint((150, 146, 140), "matte")
LINEN = Paint((236, 232, 222), "matte")
SILK_HAT = Paint((34, 33, 36), "gloss")
STRAW = Paint((222, 192, 122), "matte")
GOLD_LACE = Paint((226, 182, 88))

type Rows = Sequence[tuple[float, float, float, float]]
"""Upright ovals one over another: how high each lies, where its middle is along x, half its depth and half its width."""

HEAD: Rows = (
    (0.0, 0.042, 0.03, 0.034),
    (0.022, 0.029, 0.06, 0.05),
    (0.065, 0.014, 0.083, 0.064),
    (0.115, 0.002, 0.096, 0.072),
    (0.16, -0.004, 0.097, 0.075),
    (0.205, -0.01, 0.078, 0.062),
    (0.232, -0.012, 0.04, 0.034),
)
"""From the chin up."""
HAIR: Rows = (
    (0.07, -0.022, 0.08, 0.069),
    (0.13, -0.023, 0.098, 0.0785),
    (0.18, -0.023, 0.097, 0.079),
    (0.222, -0.022, 0.077, 0.065),
    (0.247, -0.02, 0.036, 0.032),
)
BEARD: Rows = (
    (-0.03, 0.045, 0.026, 0.03),
    (0.006, 0.032, 0.067, 0.055),
    (0.05, 0.012, 0.088, 0.0675),
)
BODY: Rows = (
    (0.0, 0.02, 0.125, 0.175),
    (0.1, 0.015, 0.125, 0.172),
    (0.25, 0.0, 0.108, 0.155),
    (0.38, 0.005, 0.118, 0.185),
    (0.47, 0.0, 0.108, 0.2),
    (0.53, -0.01, 0.085, 0.162),
    (0.566, -0.015, 0.058, 0.088),
    (0.59, -0.015, 0.045, 0.054),
)
"""From the seat, or the hips, up."""
SHAWL: Rows = (
    (0.27, 0.0, 0.142, 0.215),
    (0.42, 0.002, 0.135, 0.222),
    (0.52, -0.008, 0.098, 0.182),
    (0.592, -0.015, 0.056, 0.068),
)
SKIRT: Rows = (
    (-0.86, 0.0, 0.44, 0.46),
    (-0.55, 0.0, 0.38, 0.4),
    (-0.2, 0.0, 0.29, 0.31),
    (0.05, 0.0, 0.18, 0.21),
    (0.22, 0.0, 0.112, 0.158),
)
NECK = 0.635
LEG = 0.88


class Look(NamedTuple):
    """What somebody wears. `hat` is "top", "bonnet", "cap", "straw" or none."""

    coat: Paint
    hat: str = ""
    hat_paint: Paint = SILK_HAT
    trim: Paint = LINEN
    skin: Paint = FAIR
    hair: Paint = BROWN_HAIR
    beard: bool = False
    lady: bool = False
    legs: Paint = Paint((70, 66, 64), "matte")
    shawl: Paint | None = None
    laced: bool = False


def _ovals(t: Train, rows: Rows, paint: Paint, n: int = 8) -> None:
    turns = [math.tau * i / n for i in range(n)]
    t.loft(
        [[(x + a * math.cos(w), b * math.sin(w), z) for w in turns] for z, x, a, b in rows], paint
    )


def _front(rows: Rows, z: float, y: float, lift: float = 0.002) -> Vector:
    """A point on the front of some ovals, a hair out of them."""
    low, high = next((p for p in pairwise(rows) if p[0][0] <= z <= p[1][0]), (rows[-2], rows[-1]))
    share = (z - low[0]) / (high[0] - low[0])
    x, a, b = (p + (q - p) * share for p, q in zip(low[1:], high[1:], strict=True))
    return Vector((x + a * math.sqrt(max(0.0, 1.0 - (y / b) ** 2)) + lift, y, z))


def _patch(t: Train, rows: Rows, corners: Sequence[tuple[float, float]], paint: Paint) -> None:
    """Something flat on the front of some ovals, its corners (y, z)."""
    t.face([_front(rows, z, y) for y, z in corners], paint, (1, 0, 0))


def _arm(t: Train, side: int, hand: Point | None, look: Look) -> None:
    """An arm from the shoulder to a hand, bent down and a little out at its elbow as far as that takes, or down to the elbow
    where the hand lies out of sight in the lap."""
    shoulder = Vector((-0.005, side * 0.182, 0.482))
    if hand is None:
        t.tube(shoulder, (0.03, side * 0.205, 0.21), 0.048, look.coat, 6)
        return
    end = Vector(hand)
    way = end - shoulder
    reach, bone = way.length, 0.275
    hint = Vector((-0.25, 0.16 * side, -1.0))
    aside = (hint - way * hint.dot(way) / reach**2).normalized()
    elbow = (shoulder + end) / 2 + aside * math.sqrt(max(0.0, bone**2 - reach**2 / 4))
    t.pipe([shoulder, elbow, end], 0.046, look.coat, 6, 0)
    out = (end - elbow).normalized()
    t.tube(end - out * 0.004, end + out * 0.014, 0.036, look.trim, 6)
    t.ball(end + out * 0.043, 0.034, look.skin, 5, 1.1)


def _hat(t: Train, look: Look) -> None:
    if look.hat == "top":
        crown = [(0.0, 0.146), (0.01, 0.144), (0.013, 0.093), (0.07, 0.088), (0.134, 0.096)]
        t.turned(
            (-0.012, 0, 0.172), (-0.04, 0, 1.0), [*crown, (0.138, 0.0)], look.hat_paint, 12
        )
        band = GOLD_LACE if look.laced else look.hat_paint.shaded(0.45)
        t.turned(
            (-0.0125, 0, 0.185), (-0.04, 0, 1.0), [(0.0, 0.096), (0.024, 0.0935)], band, 12,
            caps=False,
        )  # fmt: skip
    elif look.hat == "bonnet":
        brim = [(0.0, 0.128), (0.03, 0.118), (0.1, 0.109), (0.16, 0.093), (0.2, 0.06), (0.212, 0)]
        face, back = (0.1, 0, 0.118), (-1.0, 0, 0.3)
        t.turned(face, back, brim, look.hat_paint, 11, caps=False, start=-142, sweep=284)
        t.turned(
            face, back, [(-0.003, 0.13), (0.006, 0.1)], look.trim, 11, caps=False, start=-142,
            sweep=284,
        )  # fmt: skip
        for side in (-1, 1):
            t.bar(
                [(0.045, side * 0.08, 0.04), (0.062, side * 0.03, -0.018)], 0.022, 0.004, look.trim
            )
        t.box((0.056, 0.08), (-0.04, 0.04), (-0.036, -0.014), look.trim)
    elif look.hat == "cap":
        t.turned(
            (-0.012, 0, 0.168), (0.02, 0, 1.0),
            [(0.0, 0.1), (0.028, 0.099), (0.05, 0.116), (0.066, 0.108), (0.076, 0.0)],
            look.hat_paint, 12,
        )  # fmt: skip
        peak = [(0.07, 0.07, 0.17), (0.07, -0.07, 0.17), (0.132, -0.04, 0.154)]
        t.face([*peak, (0.132, 0.04, 0.154)], look.hat_paint.shaded(0.6), (0, 0, 1))
        if look.laced:
            band = [(0.0, 0.1025), (0.018, 0.1015)]
            t.turned(
                (-0.012, 0, 0.17), (0.02, 0, 1.0), band, GOLD_LACE, 12, caps=False
            )
    elif look.hat == "straw":
        crown = [(0.0, 0.158), (0.008, 0.156), (0.011, 0.092), (0.06, 0.086), (0.068, 0.0)]
        t.turned((-0.015, 0, 0.17), (-0.12, 0, 1.0), crown, look.hat_paint, 12)
        t.turned(
            (-0.0165, 0, 0.182), (-0.12, 0, 1.0), [(0.0, 0.0935), (0.024, 0.0915)], look.trim, 12,
            caps=False,
        )  # fmt: skip


def _head(t: Train, look: Look) -> None:
    _ovals(t, HEAD, look.skin)
    dark = look.hair.shaded(0.6)
    for side in (-1, 1):
        eye = [(side * 0.03 + a, 0.122 + b) for a, b in ((-0.01, 0), (0, -0.005), (0.01, 0))]
        _patch(t, HEAD, [*eye, (side * 0.03, 0.128)], Paint((40, 34, 32), "matte"))
        _patch(
            t, HEAD, [(side * 0.016, 0.14), (side * 0.044, 0.138), (side * 0.03, 0.147)], dark
        )
        t.face(
            [(0.093, 0, 0.13), (0.088, side * 0.015, 0.082), (0.121, 0, 0.088)],
            look.skin.shaded(1.03),
            (1, side, 0.4),
        )
        ear = [(-0.012, 0.112), (0.012, 0.128), (0.012, 0.098), (0.0, 0.088)]
        t.face([(x, side * 0.0775, z) for x, z in ear], look.skin.shaded(0.94), (0, side, 0))
    t.face([(0.088, 0.015, 0.082), (0.088, -0.015, 0.082), (0.121, 0, 0.088)], look.skin.shaded(0.8))
    if look.beard:
        _ovals(t, BEARD, look.hair)
    else:
        mouth = [(-0.02, 0.05), (0.02, 0.05), (0.013, 0.045), (-0.013, 0.045)]
        _patch(t, HEAD, mouth, Paint((170, 92, 80), "matte"))
    if look.hat != "bonnet":
        _ovals(t, HAIR, look.hair)
    if look.lady:
        if look.hat != "bonnet":
            t.ball((-0.115, 0, 0.11), 0.045, look.hair, 6)
        for side in (-1, 1):
            t.ball((0.02, side * 0.07, 0.1), 0.034, look.hair, 5, 1.5)
    _hat(t, look)


def _upper(
    t: Train, look: Look, hands: tuple[Point, Point] | None, gaze: float, nod: float
) -> None:
    """All from the hips up, or from the waist where the hands are out of sight."""
    _ovals(t, BODY if hands else BODY[2:], look.coat)
    t.tube((-0.015, 0, 0.57), (-0.005, 0, NECK + 0.03), 0.046, look.skin, 7)
    if look.lady:
        t.turned((-0.014, 0, 0.583), (-0.012, 0, 1), [(0.0, 0.066), (0.02, 0.058)], look.trim, 8)
        if look.shawl:
            _ovals(t, SHAWL, look.shawl)
            edge = [(z - 0.004, x, a + 0.003, b + 0.003) for z, x, a, b in SHAWL[:1]]
            _ovals(t, [*edge, (0.3, 0.0, 0.144, 0.2185)], look.shawl.shaded(1.5))
    else:
        t.turned((-0.014, 0, 0.58), (-0.008, 0, 1), [(0.0, 0.057), (0.045, 0.054)], LINEN, 8)
        for low, high in (((0.47, 0.024), (0.53, 0.036)), ((0.53, 0.036), (0.565, 0.034))):
            z0, w0, z1, w1 = *low, *high
            _patch(t, BODY, [(-w0, z0), (w0, z0), (w1, z1), (-w1, z1)], LINEN)
        _patch(t, BODY, [(0.024, 0.47), (-0.024, 0.47), (0.0, 0.4)], LINEN)
        t.box((0.032, 0.052), (-0.034, 0.034), (0.572, 0.594), look.legs.shaded(0.5))
        if look.laced:
            for z in (0.15, 0.22, 0.29, 0.36):
                for side in (-1, 1):
                    y = side * 0.045
                    spot = [(y - 0.009, z), (y, z - 0.009), (y + 0.009, z), (y, z + 0.009)]
                    _patch(t, BODY, spot, GOLD_LACE)
    for side, hand in zip((-1, 1), hands or (None, None), strict=True):
        _arm(t, side, hand, look)
    with t.moved(0, 0, NECK, gaze), t.moved(0, 0, 0, nod, "Y"):
        _head(t, look)


def person(
    t: Train,
    look: Look,
    standing: bool = False,
    hands: tuple[Point, Point] | None = None,
    gaze: float = 0.0,
    nod: float = 0.0,
    size: float = 1.0,
) -> None:
    """Somebody on a seat, or on their feet, looking forward.

    A seated one is drawn from the seat up, for a window or a side to hide the rest. `hands` are where the right and the left
    hand are, from the hips, or nothing where they lie out of sight in the lap; the head turns by `gaze`, to the left over
    nothing, and bows by `nod`; `size` under 1 makes a child.
    """
    with t.fine(), t.bent(lambda p: p * size):
        with t.moved(z=LEG if standing else 0.0):
            _upper(t, look, hands, gaze, nod)
            if standing and look.lady:
                _ovals(t, SKIRT, look.coat, 14)
        if standing and not look.lady:
            for side in (-1, 1):
                y = side * 0.085
                t.pipe([(0.0, y, LEG + 0.05), (0.02, y, 0.46), (-0.01, y, 0.06)], 0.07, look.legs, 8)
                t.box((-0.09, 0.17), (y - 0.045, y + 0.045), (0.0, 0.08), SILK_HAT, 0.02)


def newspaper(t: Train, seed: int = 0) -> None:
    """A paper held open before somebody who sits, as `person` stands: hands at (0.34, -0.17, 0.34) and (0.34, 0.17, 0.34)."""
    ink = Paint((92, 90, 88), "matte")
    with t.fine():
        for side in (-1, 1):

            def at(across: float, up: float, lift: float = 0.0, side: int = side) -> Vector:
                return Vector(
                    (0.405 - 0.16 * across + 0.25 * up + lift, side * across, 0.2 + 0.94 * up)
                )

            page = [at(0.0, 0.0), at(0.235, 0.0), at(0.235, 0.32), at(0.0, 0.32)]
            t.face(page, LINEN, (1, 0, 0.3))
            for lift, out in ((0.0015, 1), (-0.0015, -1)):
                head = [at(0.02, 0.28, lift), at(0.215, 0.28, lift)]
                t.face([*head, at(0.215, 0.302, lift), at(0.02, 0.302, lift)], ink, (out, 0, 0))
                for column in range(4):
                    a = 0.02 + 0.051 * column
                    for row in range(4):
                        low = 0.02 + 0.064 * row + 0.006 * ((column + row + seed) % 3)
                        spots = [(a, low), (a + 0.042, low), (a + 0.042, low + 0.048)]
                        t.face(
                            [at(*p, lift) for p in (*spots, (a, low + 0.048))],
                            ink.shaded(1.75),
                            (out, 0, 0),
                        )
