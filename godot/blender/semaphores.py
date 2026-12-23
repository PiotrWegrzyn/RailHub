"""The semaphore beside the trial's track, in metres, after the game's own (railroads.ui.pixel.art.signals): a mast banded
red and white under a crown, on a black lattice foot, with a ladder up its back and the rod that pulls its arm.

It is two models, so that the arm can rise: `semaphore`, the mast with its lantern, standing on the ground at the origin, and
`semaphore_arm`, the arm with its two glasses, its pivot at the origin and `ARM_AT` up the mast. Trains come to it running
towards +x with the mast on their right, so both face -x and the arm reaches to -y. It rises by turning about x.

The mast has the size of a real one. The arm and its glasses are drawn bigger than they are, as in the game, since they are
what is read from afar.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from building_kit import Paint
from masonry_kit import Masonry
from mathutils import Vector, noise
from train_kit import arc

RED = Paint((206, 26, 20), "matte")
WHITE = Paint((255, 248, 232), "matte")
CREAM = Paint((255, 226, 160), "matte")
IRON = Paint((38, 41, 50), "matte")
STEEL = Paint((112, 114, 116), "matte")
CHROME = Paint((222, 224, 226), "matte")
CONCRETE = Paint((172, 162, 144), "matte")
RED_GLASS = Paint((120, 14, 12), "glass")
GREEN_GLASS = Paint((8, 96, 54), "glass")
LENS = Paint((255, 232, 170), "glass")

ARM_AT = 6.6
"""How high the arm turns, and from there up to where the mast ends under its crown."""
OVER_ARM = 0.74
FOOT = 2.35
BANDS = 0.97
POST = 0.15
BEFORE = 0.4
"""How far before the middle of the mast the arm turns."""
BEHIND, REACH, BLADE = 0.65, 2.41, 0.27
END, END_ROUND = 2.78, 0.54
GLASSES, GLASS = 1.33, 0.34
RED_AT, GREEN_AT = -47.0, -92.0
"""Where the glasses hang while the arm lies level, in degrees up from the way it reaches: the red one before the lantern."""


def spot(turn: float, out: float = GLASSES) -> tuple[float, float]:
    """Along the arm's reach and up from its pivot, in a direction."""
    return out * math.cos(math.radians(turn)), out * math.sin(math.radians(turn))


def weathered(seed: float):
    """Paint that rain has streaked and rust stained a little under every joint."""
    move = Vector((seed * 3.1, seed * 1.7, seed * 0.9))

    def tint(p: Vector) -> float:
        streak = noise.noise(Vector((p.x * 9, p.y * 9, p.z * 0.7)) + move)
        cloud = noise.noise(p * 1.4 + move)
        return 1.0 + 0.05 * streak + 0.04 * cloud

    return tint


def semaphore() -> None:
    """The mast, drawn as its driver sees it, the arm to the right, and turned to face -x."""
    b = Masonry()
    with b.moved(0, 0, 0, -90):
        footing(b)
        lattice(b)
        pole(b)
        crown(b, ARM_AT + OVER_ARM)
        ladder(b)
        works(b)
        lantern(b)
    b.save("semaphore")


def semaphore_arm() -> None:
    b = Masonry()
    with b.moved(0, 0, 0, -90), b.slight():
        blade(b)
        spectacles(b)
    b.save("semaphore_arm")


def footing(b: Masonry) -> None:
    """A block of concrete set into the ground, and the shoes of the lattice bolted down on it."""
    with b.tinted(weathered(3)):
        b.box((-0.6, 0.6), (-0.6, 0.6), (-0.3, 0.14), CONCRETE, 0.04, CONCRETE.shaded(1.06))
        b.box((-0.5, 0.5), (-0.5, 0.5), (0.14, 0.24), CONCRETE.shaded(0.97), 0.03, CONCRETE)
    for x in (-0.38, 0.38):
        for y in (-0.38, 0.38):
            b.box((x - 0.1, x + 0.1), (y - 0.1, y + 0.1), (0.24, 0.265), IRON)
            with b.fine():
                for u, v in ((-0.065, -0.065), (0.065, -0.065), (0.065, 0.065), (-0.065, 0.065)):
                    b.nut((x + u, y + v, 0.265), (x + u, y + v, 0.3), 0.017, STEEL.shaded(0.8))


def lattice(b: Masonry) -> None:
    """Four legs of angle iron leaning in, laced crosswise, with a plate at every joint."""
    low, high, half = 0.26, FOOT, (0.38, 0.19)

    def out(z: float) -> float:
        return half[0] + (half[1] - half[0]) * (z - low) / (high - low)

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for a, c in corners:
        leg = [(a * out(z), c * out(z), z) for z in (low, high)]
        b.bar(leg, 0.075, 0.075, IRON, (0, 1, 0))
    levels = [low + (high - low) * k / 3 for k in range(4)]
    for (a, c), (d, e) in zip(corners, (*corners[1:], corners[0]), strict=True):
        across = Vector((d - a, e - c, 0)).normalized()
        facing = Vector(((a + d) / 2, (c + e) / 2, 0))
        for k in range(3):
            for one, two in ((levels[k], levels[k + 1]), (levels[k + 1], levels[k])):
                ends = [
                    Vector((a * out(one), c * out(one), one)),
                    Vector((d * out(two), e * out(two), two)),
                ]
                b.bar([p + facing * 0.03 for p in ends], 0.018, 0.06, IRON, tuple(across))
        for k in range(4):
            z = levels[k] + (0.04 if k == 0 else -0.04 if k == 3 else 0)
            run = [(a * out(z), c * out(z), z), (d * out(z), e * out(z), z)]
            b.bar(run, 0.05, 0.05, IRON)
        with b.fine():
            for k in range(3):
                middle = (levels[k] + levels[k + 1]) / 2
                at = facing * (out(middle) + 0.045)
                b.nut(at + Vector((0, 0, middle)), at * 1.1 + Vector((0, 0, middle)), 0.022, IRON)
            for k in range(4):
                for u, v in ((a, c), (d, e)):
                    here = Vector((u, v, 0)) * out(levels[k])
                    z = min(max(levels[k], low + 0.08), high - 0.08)
                    at = here * 0.94 + facing * 0.055 + Vector((0, 0, z))
                    b.nut(at, at + facing * 0.02, 0.018, STEEL.shaded(0.5))
    b.box((-0.27, 0.27), (-0.27, 0.27), (FOOT, FOOT + 0.05), IRON, 0.012, IRON.shaded(1.5))
    collar = [(0.05, 0.23), (0.14, 0.23), (0.18, 0.185), (0.24, 0.175)]
    b.turned((0, 0, FOOT), (0, 0, 9), collar, IRON, 14)
    with b.fine():
        for k in range(8):
            x, y = 0.205 * math.cos(math.tau * k / 8), 0.205 * math.sin(math.tau * k / 8)
            b.nut((x, y, FOOT + 0.14), (x, y, FOOT + 0.17), 0.014, STEEL.shaded(0.8))


def pole(b: Masonry) -> None:
    """The mast itself, a tube in bands of white and red, clasped where the ladder and the lantern hang on it."""
    top, low, red = ARM_AT + OVER_ARM, FOOT + 0.14, False
    with b.tinted(weathered(8)):
        while low < top - 1e-6:
            high = low + BANDS if low + 1.4 * BANDS < top else top
            paint = RED if red else WHITE
            steps = [(0.0, POST), ((high - low) / 2, POST), (high - low, POST)]
            b.turned((0, 0, low), (0, 0, high), steps, paint, 16, caps=False)
            low, red = high, not red
    with b.fine():
        for z in (3.2, 4.7, 5.75, 6.18):
            strap = [(-0.03, POST), (-0.03, POST + 0.02), (0.03, POST + 0.02), (0.03, POST)]
            b.turned((0, 0, z), (0, 0, 9), strap, IRON.shaded(1.3), 16, caps=False)
            for x in (-1, 1):
                b.box((x * 0.19 - 0.04, x * 0.19 + 0.04), (-0.02, 0.02), (z - 0.03, z + 0.03), IRON)
                b.nut((x * 0.2, -0.02, z), (x * 0.2, -0.045, z), 0.014, STEEL)


def crown(b: Masonry, top: float) -> None:
    """The crown on top, cast like an open flower on a red ring."""
    ring = [(0.0, POST), (0.0, 0.2), (0.05, 0.225), (0.11, 0.225), (0.16, 0.2), (0.16, 0.1)]
    b.turned((0, 0, top), (0, 0, 99), ring, RED, 14, caps=False)
    cup = [(0.14, 0.1), (0.3, 0.1), (0.4, 0.15), (0.5, 0.26), (0.58, 0.28), (0.62, 0.2)]
    b.turned((0, 0, top), (0, 0, 99), cup, CREAM, 14)
    for k in range(6):
        turn = math.tau * k / 6 + math.pi / 6
        at = (0.185 * math.cos(turn), 0.185 * math.sin(turn))
        petal = [
            (0.43, 0.02),
            (0.47, 0.075),
            (0.54, 0.118),
            (0.63, 0.138),
            (0.72, 0.125),
            (0.79, 0.085),
            (0.83, 0.04),
            (0.84, 0.0),
        ]
        paint = CREAM.shaded(1.0 if k % 2 else 0.96)
        b.turned((*at, top), (*at, 99), petal, paint, 12, caps=False)
        with b.fine():
            tip = [(0.6, 0.138), (0.62, 0.146), (0.65, 0.146), (0.67, 0.136)]
            b.turned((*at, top), (*at, 99), tip, RED, 12, caps=False)
    heart = [(0.55, 0.1), (0.7, 0.135), (0.8, 0.14), (0.9, 0.115), (1.0, 0.06), (1.07, 0.0)]
    b.turned((0, 0, top), (0, 0, 99), heart, CREAM, 14, caps=False)


def ladder(b: Masonry) -> None:
    """A ladder up the back of the mast, on the side the arm does not reach to."""
    near, far, back, low, high = -0.27, -0.66, 0.12, 0.24, ARM_AT - 0.45
    for x in (near, far):
        b.box((x - 0.0325, x + 0.0325), (back - 0.018, back + 0.018), (low, high), IRON)
    with b.fine():
        for k in range(round((high - low) / 0.3)):
            z = low + 0.22 + 0.3 * k
            b.tube((far, back, z), (near, back, z), 0.0135, IRON.shaded(1.4), 5)
    for z in (3.2, 4.7, 5.75):
        b.box((near, -0.1), (back - 0.03, back + 0.01), (z - 0.03, z + 0.03), IRON)


def works(b: Masonry) -> None:
    """What moves the arm: the wire's pulley at the foot, a lever with its weight, and a rod up the front of the mast."""
    front, low, out = -0.235, 1.5, -0.27
    b.box(
        (out - 0.024, out + 0.024), (front - 0.02, front + 0.02), (low + 0.02, ARM_AT - 0.5), IRON
    )
    b.bar(
        [(0.16, front, low - 0.06), (out, front, low), (-0.96, front, low + 0.12)], 0.05, 0.08, IRON
    )
    weight = [(0.0, 0.17), (0.02, 0.2), (0.13, 0.2), (0.15, 0.17)]
    b.turned((-0.98, front + 0.075, low + 0.12), (-0.98, -9, low + 0.12), weight, IRON, 14)
    b.bar(
        [(out, front, ARM_AT - 0.5), (out - 0.08, front - 0.1, ARM_AT - 0.3)],
        0.045,
        0.045,
        IRON,
        (1, 0, 0),
    )
    b.box((-0.3, -0.12), (front + 0.02, -0.08), (ARM_AT - 0.62, ARM_AT - 0.42), IRON)
    with b.fine():
        b.nut((out, front - 0.03, low), (out, front - 0.07, low), 0.035, STEEL)
        b.nut((0.16, front - 0.03, low - 0.06), (0.16, front - 0.06, low - 0.06), 0.03, STEEL)
        for z in (2.9, 3.9, 4.9):
            b.box(
                (out - 0.045, out + 0.045),
                (front - 0.03, front + 0.03),
                (z - 0.02, z + 0.02),
                IRON.shaded(1.5),
            )
            b.box((out, -0.1), (front - 0.012, front + 0.012), (z - 0.015, z + 0.015), IRON)
    wheel = [(-0.03, 0.2), (-0.012, 0.18), (0.012, 0.18), (0.03, 0.2)]
    b.turned((-0.1, front - 0.05, 0.62), (-0.1, -9, 0.62), wheel, IRON, 14)
    b.box((-0.16, -0.04), (front - 0.02, -0.3 + 0.12), (0.24, 0.66), IRON)
    with b.fine():
        for x in (-0.28, 0.08):
            b.tube(
                (x, front - 0.05, 0.62),
                (out + 0.02 if x < 0 else 0.14, front - 0.02, low),
                0.008,
                STEEL,
                4,
            )


def lantern(b: Masonry) -> None:
    """The lantern behind the glasses on its bracket: a black case under a vented roof, a lens before and a peephole behind."""
    x, z = spot(RED_AT)
    z += ARM_AT
    b.box((0.1, x + 0.2), (-0.035, 0.035), (z - 0.42, z - 0.35), IRON)
    b.bar([(0.12, 0, z - 0.85), (x - 0.15, 0, z - 0.42)], 0.05, 0.05, IRON, (0, 1, 0))
    b.box((x - 0.25, x + 0.25), (-0.23, 0.23), (z - 0.35, z + 0.26), IRON, 0.02, IRON.shaded(1.5))
    roof = [(0.0, 0.36), (0.05, 0.36), (0.19, 0.13), (0.19, 0.1)]
    with b.moved(x, 0, z + 0.26, 45):
        b.turned((0, 0, 0), (0, 0, 9), roof, IRON.shaded(1.2), 4)
    vent = [(0.17, 0.085), (0.28, 0.085), (0.29, 0.12), (0.33, 0.12), (0.37, 0.05), (0.38, 0.0)]
    b.turned((x, 0, z + 0.26), (x, 0, 99), vent, IRON, 10)
    hood = [(0.0, 0.2), (0.09, 0.2), (0.09, 0.165), (0.03, 0.15)]
    b.turned((x, -0.23, z), (x, -9, z), hood, IRON.shaded(1.2), 16, caps=False)
    b.turned(
        (x, -0.23, z), (x, -9, z), [(0.03, 0.155), (0.06, 0.09), (0.07, 0.0)], LENS, 14, caps=False
    )
    b.turned(
        (x, 0.23, z),
        (x, 9, z),
        [(0.0, 0.1), (0.04, 0.1), (0.04, 0.07)],
        IRON.shaded(1.3),
        12,
        caps=False,
    )
    b.turned((x, 0.23, z), (x, 9, z), [(0.015, 0.07), (0.03, 0.0)], LENS, 10, caps=False)
    with b.fine():
        handle = [
            (x - 0.13, 0, z + 0.44),
            (x - 0.13, 0, z + 0.7),
            (x + 0.13, 0, z + 0.7),
            (x + 0.13, 0, z + 0.44),
        ]
        b.pipe(handle, 0.01, IRON, 5, 0.05)
        b.box((x + 0.25, x + 0.262), (-0.17, 0.17), (z - 0.28, z + 0.2), IRON.shaded(1.4))
        for v in (z - 0.18, z + 0.1):
            b.tube(
                (x + 0.262, -0.17, v - 0.04),
                (x + 0.262, -0.17, v + 0.04),
                0.014,
                STEEL.shaded(0.6),
                6,
            )


def outline(by: float = 0.0) -> list[tuple[float, float]]:
    """The blade with its round end, or its field `by` metres inside its edge."""
    half, r = BLADE - by, END_ROUND - by
    bite = math.degrees(math.asin(half / r))
    line = [(-BEHIND + by, -half)]
    line += arc(END, 0.0, r, 180 + bite, 540 - bite, 26)
    line.append((-BEHIND + by, half))
    return line


def blade(b: Masonry) -> None:
    """A plate of enamelled steel, white in a red rim, on both its faces as in the game, so that it reads from anywhere."""
    front, back = -BEFORE - 0.03, -BEFORE + 0.03
    whole, field = outline(), outline(0.13)
    with b.tinted(weathered(21)):
        for y, way in ((front, -1), (back, 1)):
            b.face([(u, y, v) for u, v in whole], RED, (0, way, 0))
            b.face([(u, y + way * 0.008, v) for u, v in field], WHITE, (0, way, 0))
        for (u, v), (s, t) in zip(whole, whole[1:] + whole[:1], strict=True):
            edge = [(u, front, v), (s, front, t), (s, back, t), (u, back, v)]
            b.face(edge, RED.shaded(0.9), (t - v, 0, u - s))
    with b.fine():
        lip(b, whole, front, -1, RED)
        lip(b, field, front, -1, RED)
        lip(b, whole, back, 1, RED)
        lip(b, field, back, 1, RED)
        for u in (-0.5, 0.35, 0.95, 1.55, 2.1):
            for v in (-BLADE + 0.065, BLADE - 0.065):
                b.nut((u, front, v), (u, front - 0.02, v), 0.016, RED.shaded(0.8))
        for u in (0.3, 1.2, 2.1):
            b.box((u - 0.025, u + 0.025), (back + 0.008, back + 0.045), (-BLADE, BLADE), IRON)
    b.turned((0, back + 0.02, 0), (0, -9, 0), [(0.0, 0.13), (0.1, 0.13), (0.13, 0.09)], IRON, 14)
    b.turned((0, back, 0), (0, 9, 0), [(0.0, 0.07), (0.24, 0.07)], IRON, 10)
    with b.fine():
        b.nut((0, front - 0.07, 0), (0, front - 0.12, 0), 0.05, STEEL)


def lip(b: Masonry, line: Sequence[tuple[float, float]], y: float, way: int, paint: Paint) -> None:
    """A thin raised edge along an outline of the blade."""
    path = [Vector((u, y + way * 0.012, v)) for u, v in line]
    for p, q in zip(path, path[1:] + path[:1], strict=True):
        b.bar([p, q], 0.02, 0.028, paint.shaded(1.05), (0, 1, 0))


def spectacles(b: Masonry) -> None:
    """The two glasses in an iron casting that swings with the arm, each in a bright ring."""
    y = -BEFORE + 0.02
    for turn, glass in ((GREEN_AT, GREEN_GLASS), (RED_AT, RED_GLASS)):
        u, v = spot(turn)
        near = spot(turn, 0.14)
        far = spot(turn, GLASSES - GLASS - 0.06)
        b.bar([(near[0], y, near[1]), (far[0], y, far[1])], 0.05, 0.12, IRON, (-far[1], 0, far[0]))
        ring = [(-0.045, GLASS), (-0.045, 0.47), (0.045, 0.47), (0.045, GLASS)]
        b.turned((u, y, v), (u, -9, v), ring, IRON, 20, closed=True)
        for way in (-1, 1):
            rim = [(0.045, 0.41), (0.075, 0.4), (0.075, 0.35), (0.045, 0.335)]
            b.turned((u, y, v), (u, way * 9, v), rim, CHROME, 20, caps=False)
            disc = [(0.012, GLASS), (0.03, 0.2), (0.035, 0.0)]
            b.turned((u, y, v), (u, way * 9, v), disc, glass, 16, caps=False)
    middle = Vector(spot((RED_AT + GREEN_AT) / 2, GLASSES + 0.12))
    ends = []
    for turn in (GREEN_AT, RED_AT):
        glass = Vector(spot(turn))
        ends.append(glass + (middle - glass).normalized() * 0.41)
    b.bar([(u, y, v) for u, v in (ends[0], middle, ends[1])], 0.05, 0.08, IRON, (0, 0, 1))


BUILDS = {"semaphore": semaphore, "semaphore_arm": semaphore_arm}
