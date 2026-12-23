"""Ready fittings for the trains of the Godot trial: taps, oil cups, gauges and their glasses, springs leaf by leaf, screw
couplings, hoses and what lies about on a footplate.

`train_kit.py` has the shapes and the joints, and these are made of them. Each takes the paints of the engine it stands on
and the way it faces, so one written for a Midland engine stands on a Great Northern one too.
"""

import math
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise

from mathutils import Vector
from train_kit import (
    BRASS,
    COPPER,
    IRON,
    PLANES,
    POLISHED_COPPER,
    STEEL,
    Outline,
    Paint,
    Point,
    Train,
    around,
    circle,
    curved,
    normal,
    rect,
    rounded,
)

WATER = Paint((104, 158, 158), "glass")
DIAL = Paint((244, 244, 238))
JET = Paint((20, 20, 23))
ASH = Paint((146, 112, 74), "matte")
WORN = Paint((120, 120, 124), "iron")
CANVAS = Paint((128, 124, 116), "matte")


@contextmanager
def side(t: Train, s: int) -> Iterator[None]:
    """What is drawn in here for the left side stands on side s, 1 the left and -1 the right."""
    start = len(t.faces)
    yield
    if s < 0:
        t.faces[start:] = [
            (
                [Vector((p.x, -p.y, p.z)) for p in reversed(points)],
                paint._replace(tints=paint.tints[::-1]),
                fine,
            )
            for points, paint, fine in t.faces[start:]
        ]


@contextmanager
def only_afar(t: Train, ground: Paint, share: float, over: float = 0.0012) -> Iterator[None]:
    """Bands that show only from afar, in place of a line or a rail too thin to be drawn there: `share` of their paint over
    that of the `ground` they lie on. Up close the ground's own paint covers them. They have to be wider than a pixel is
    there, about 7 cm, and `share` is how much of that the thin thing fills."""
    start = len(t.faces)
    yield
    bands = t.faces[start:]
    t.faces[start:] = [(points, ground.towards(paint, share), False) for points, paint, _ in bands]
    for points, _, _ in bands:
        up = normal(points) * over
        t.faces.append(([p + up for p in points], ground, True))


def ribbon_of(line: Sequence[tuple[float, float]], wide: float) -> Outline:
    """The outline of a bar as wide all along a line."""
    spots = [Vector(p) for p in line]
    one, other = [], []
    for i, p in enumerate(spots):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        across = Vector((-way.y, way.x)) * wide / 2
        one.append(tuple(p + across))
        other.append(tuple(p - across))
    return one + other[::-1]


def round_bar(
    centre: tuple[float, float], r: float, wide: float, start: float, end: float, n: int = 12
) -> Outline:
    """The outline of a flat bar bent on a circle, from one angle to another: the sector of a lever, a hoop."""
    u, v = centre
    turns = [math.radians(start + (end - start) * k / n) for k in range(n + 1)]
    out = [(u + (r + wide / 2) * math.cos(a), v + (r + wide / 2) * math.sin(a)) for a in turns]
    inside = [(u + (r - wide / 2) * math.cos(a), v + (r - wide / 2) * math.sin(a)) for a in turns]
    return out + inside[::-1]


def nut(t: Train, at: Point, way: Point, paint: Paint = IRON, r: float = 0.02) -> None:
    """A nut with the bolt's end standing out of it, a big one on its washer."""
    with t.fine():
        tip = Vector(at) + Vector(way)
        if r > 0.021:
            t.turned(at, tip, [(0.0, 1.35 * r), (0.2 * r, 1.35 * r)], paint, 10)
        t.turned(at, tip, [(0.2 * r, r), (1.15 * r, r)], paint, 6)
        t.turned(at, tip, [(1.15 * r, 0.5 * r), (1.55 * r, 0.5 * r)], paint, 4)


def heads(t: Train, points: Sequence[Point], way: Point, paint: Paint, r: float = 0.0125) -> None:
    """Rows of rivets, so many that each is only a low cone."""
    out = Vector(way).normalized()
    with t.fine():
        for p in points:
            t.turned(p, Vector(p) + out, [(0.0, r), (0.62 * r, 0.0)], paint, 6, caps=False)


def cup(t: Train, at: Point, big: float = 1.0, paint: Paint = BRASS) -> None:
    """A brass oil cup on its stem."""
    shape = [(0.0, 0.012), (0.012, 0.012), (0.014, 0.022), (0.05, 0.024), (0.055, 0.018)]
    shape += [(0.064, 0.018), (0.068, 0.008), (0.078, 0.009), (0.082, 0.0)]
    with t.fine():
        up = (at[0], at[1], at[2] + 1.0)
        t.turned(at, up, [(u * big, r * big) for u, r in shape], paint, 10, caps=False)


def joint(
    t: Train,
    a: Point,
    b: Point,
    r: float,
    paint: Paint,
    n: int = 8,
    thick: float = 0.045,
    sides: int = 28,
) -> None:
    """Two flanges bolted face to face where two lengths of a pipe about the line from a to b meet, the first at a."""
    start = Vector(a)
    way = (Vector(b) - start).normalized()
    rim = [(-thick / 2, r), (-0.003, r), (0.0, 0.94 * r), (0.003, r), (thick / 2, r)]
    t.turned(start, start + way, rim, paint, sides)
    for turn in (1, -1):
        spots = around(start + way * turn * thick / 2, way, 0.8 * r, n)
        t.bolts(spots, way * turn, paint, max(0.007, 0.1 * r))


def cock(t: Train, at: Point, way: Point, size: float = 1.0, paint: Paint = BRASS) -> None:
    """A small brass tap out of a plate, its key above it and its mouth turned down."""
    foot, out = Vector(at), Vector(way).normalized()
    up = Vector((0, 0, 1))
    body = [(0.0, 0.03), (0.01, 0.03), (0.012, 0.016), (0.09, 0.016), (0.095, 0.0)]
    with t.fine():
        t.turned(foot, foot + out, [(u * size, r * size) for u, r in body], paint, 12, caps=False)
        middle = foot + out * 0.055 * size
        plug = [(-0.03, 0.013), (-0.026, 0.02), (0.026, 0.024), (0.03, 0.013), (0.05, 0.009)]
        t.turned(middle, middle + up, [(u * size, r * size) for u, r in plug], paint, 10)
        across = out.cross(up)
        tip = middle + up * 0.048 * size
        ends = [tip - across * 0.03 * size, tip + across * 0.055 * size]
        t.bar(ends, 0.009 * size, 0.006 * size, paint)
        mouth = foot + out * 0.085 * size
        t.tube(mouth, mouth - up * 0.055 * size, 0.009 * size, paint, 8)


def valve(
    t: Train,
    at: Point,
    way: Point,
    wheel: float = 0.06,
    size: float = 1.0,
    paint: Paint = BRASS,
    iron: Paint = IRON,
) -> Vector:
    """A steam valve standing out of a plate, turned by a small wheel. Gives where a pipe leaves it."""
    foot, out = Vector(at), Vector(way).normalized()
    body = [(0, 0.045), (0.012, 0.045), (0.015, 0.028), (0.06, 0.028), (0.065, 0.038)]
    body += [(0.095, 0.038), (0.1, 0.022), (0.13, 0.016)]
    with t.fine():
        t.turned(foot, foot + out, [(u * size, r * size) for u, r in body], paint, 14)
        t.tube(foot + out * 0.12 * size, foot + out * 0.17 * size, 0.009 * size, STEEL, 8)
        t.handwheel(foot + out * 0.165 * size, out, wheel, iron, 5)
    return foot + out * 0.075 * size


def dial(
    t: Train,
    at: Point,
    way: Point,
    r: float = 0.085,
    case: Paint = BRASS,
    hand: float = 40.0,
    ticks: int = 13,
) -> None:
    """A steam gauge with the marks on its white face, `hand` degrees from straight up."""
    foot, out = Vector(at), Vector(way).normalized()
    up = Vector((0, 0, 1))
    across = up.cross(out)
    shell = [(0.0, 0.92 * r), (0.03, r), (0.055, r), (0.06, 0.88 * r)]
    t.turned(foot, foot + out, shell, case, 26)
    plate = foot + out * 0.0605
    t.turned(plate, plate + out, [(0, 0.88 * r), (0.0005, 0.88 * r)], DIAL, 26)
    with t.fine():
        face = foot + out * 0.0625
        for k in range(ticks):
            a = math.radians(-135 + 270 * k / (ticks - 1))
            to = across * math.sin(a) + up * math.cos(a)
            t.bar([face + to * 0.62 * r, face + to * 0.8 * r], 0.0035, 0.001, JET, out)
        a = math.radians(hand)
        to, proud = across * math.sin(a) + up * math.cos(a), face + out * 0.003
        t.bar([proud - to * 0.2 * r, proud + to * 0.7 * r], 0.005, 0.0015, JET, out)
        t.turned(face, face + out, [(0, 0.012), (0.006, 0.01), (0.006, 0)], case, 10)


def glass(
    t: Train,
    at: Point,
    s: int,
    high: float = 0.3,
    way: float = -1.0,
    drain: float | None = None,
    paint: Paint = BRASS,
) -> None:
    """A gauge glass between two brass cocks on a plate, the lower at `at`, its handles towards side s and, if `drain` says
    how high the floor is, a copper pipe down to it."""
    x, y, low = at
    with t.fine():
        for z in (low, low + high):
            stem = [(0.0, 0.034), (0.01, 0.034), (0.012, 0.019), (0.085, 0.019), (0.09, 0.012)]
            t.turned((x, y, z), (x + way, y, z), stem, paint, 12)
            up = 1 if z == low else -1
            box = [(0.0, 0.019), (0.05, 0.019), (0.052, 0.025), (0.072, 0.025), (0.075, 0.015)]
            q = x + way * 0.062
            t.turned((q, y, z - 0.03 * up), (q, y, z + up), box, paint, 10)
            t.tube((q, y + s * 0.02, z), (q, y + s * 0.07, z + 0.01), 0.0065, STEEL, 8)
            t.ball((q, y + s * 0.073, z + 0.01), 0.0115, STEEL, 8)
        t.tube((q, y, low + 0.03), (q, y, low + high - 0.03), 0.011, WATER, 10)
        if drain is not None:
            r = x + way * 0.03
            line = [(q, y, low - 0.02), (q, y, low - 0.09), (r, y + s * 0.1, low - 0.18)]
            t.pipe([*line, (r, y + s * 0.1, drain)], 0.0075, COPPER, 8, 0.05)


def oil_can(
    t: Train, at: Point, size: float = 1.0, paint: Paint = BRASS, turn: float = 0.0
) -> None:
    body = [(0.0, 0.0), (0.0, 0.045), (0.005, 0.047), (0.075, 0.044), (0.1, 0.03)]
    body += [(0.115, 0.012), (0.13, 0.013), (0.133, 0.0)]
    with t.moved(*at, turn):
        shape = [(a * size, r * size) for a, r in body]
        t.turned((0, 0, 0), (0, 0, 1), shape, paint, 14, caps=False)
        spout = [(0, -0.04, 0.05), (0, -0.09, 0.1), (0, -0.115, 0.165)]
        t.pipe([Vector(p) * size for p in spout], 0.0065 * size, paint, 6, 0.03)
        grip = [(0, 0.04, 0.02), (0, 0.085, 0.03), (0, 0.085, 0.09), (0, 0.035, 0.095)]
        t.pipe([Vector(p) * size for p in grip], 0.005 * size, paint, 6, 0.02)


def shovel(t: Train, at: Point, turn: float = 0.0, lean: float = 84.0) -> None:
    """A fireman's shovel stood on its blade, leaning back from the way it is turned."""
    with t.moved(*at, turn), t.moved(0, 0, 0, -lean, "Y"):
        blade = [(0.0, -0.12), (0.24, -0.13), (0.3, -0.08), (0.3, 0.08), (0.24, 0.13), (0.0, 0.12)]
        t.sheet("top", [(0.3 - u, v) for u, v in blade], (0.0, 0.006), WORN)
        t.tube((0.28, 0, 0.004), (0.4, 0, 0.02), 0.022, WORN, 8)
        t.pipe(curved([(0.36, 0, 0.02), (0.6, 0.0, 0.05), (0.98, 0.0, 0.04)], 4), 0.0155, ASH, 8, 0)
        t.tube((0.98, -0.055, 0.04), (0.98, 0.055, 0.04), 0.0155, ASH, 8)


def leaf_spring(
    t: Train,
    x: float,
    y: tuple[float, float],
    eye: float,
    reach: float,
    buckle: tuple[float, float],
    paint: Paint,
    line: Paint | None = None,
    leaves: int = 11,
    leaf: float = 0.0105,
    top: Paint | None = None,
    short: float = 0.36,
    eyes: bool = True,
    bends: int = 10,
) -> None:
    """A leaf spring on the left side, y between two places, that hangs by the ends of its longest leaf and carries its
    load in the middle, every leaf drawn.

    Its pins stand at `eye` high, `reach` out from the middle, and the buckle round its middle from one height to another.
    `short` is how long the lowest leaf is beside the longest. `line` edges the outer leaves and the buckle, as on a lined
    out engine, and `top` paints what faces up. Each leaf is made of so many straight `bends`.
    """
    y0, y1 = y
    low, high = buckle
    crown = high - 0.018
    run = reach - 0.035
    lift = (eye - 0.012 - crown) / run**2
    dark = paint.shaded(0.42)
    top = top or paint

    def sheet_of(a: float, z0: float, z1: float, n: int = bends) -> Outline:
        spots = [-a + 2 * a * k / n for k in range(n + 1)]
        under = [(x + u, z0 + lift * u * u) for u in spots]
        return under + [(x + u, z1 + lift * u * u) for u in spots[::-1]]

    core = []
    for way in (-1, 1):
        for k in range(leaves) if way < 0 else range(leaves - 1, -1, -1):
            a = run * (1.0 - (1.0 - short) * k / (leaves - 1))
            level = crown - leaf * (k + (0.0 if way < 0 else 1.0))
            core.append((x + way * a, level + lift * a * a - 0.002))
            core.append((x + way * a, level + (-leaf if way < 0 else leaf) + lift * a * a - 0.002))
    spots = [run - 2 * run * k / 14 for k in range(1, 14)]
    core += [(x + u, crown + lift * u * u - 0.002) for u in spots]
    t.sheet("side", core, (y0 + 0.004, y1 - 0.004), paint)
    with t.fine():
        t.sheet("side", core, (y0 + 0.002, y1 - 0.002), dark)
        for k in range(leaves):
            a = run * (1.0 - (1.0 - short) * k / (leaves - 1))
            z1 = crown - leaf * k
            shade = paint.shaded(1.0 if k % 2 else 0.93)
            t.sheet("side", sheet_of(a, z1 - leaf + 0.0017, z1), (y0, y1), shade)
            if line and k in (0, leaves - 1):
                edge = sheet_of(a, z1 - 0.0085, z1 - 0.001)
                t.sheet("side", edge, (y1, y1 + 0.0012), line)
    lid = [(-run + 2 * run * k / 12) for k in range(13)]
    for a, b in pairwise(lid):
        za, zb = (crown + 0.0015 + lift * u * u for u in (a, b))
        ring = [(x + a, y0, za), (x + b, y0, zb), (x + b, y1, zb), (x + a, y1, za)]
        t.face(ring, top, (0, 0, 1))
    half = 0.04
    t.box((x - half, x + half), (y0 - 0.012, y1 + 0.012), (low, high), top, 0.004)
    with t.fine():
        face = y1 + 0.012
        if line:
            t.box(
                (x - half + 0.004, x + half - 0.004),
                (face, face + 0.0014),
                (low + 0.004, high - 0.004),
                line,
            )
            inner = (x - half + 0.0165, x + half - 0.0165)
            t.box(inner, (face + 0.0014, face + 0.0026), (low + 0.0165, high - 0.0165), paint)
        t.turned(
            (x, y0 / 2 + y1 / 2, high),
            (x, y1, 9),
            [(0, 0.03), (0.012, 0.03), (0.016, 0.012)],
            top,
            12,
        )
    if not eyes:
        return
    for way in (-1, 1):
        at = x + way * reach
        t.tube((at, y0 - 0.002, eye), (at, y1 + 0.002, eye), 0.026, top, 14)


def hangers(
    t: Train,
    x: float,
    y: tuple[float, float],
    eye: float,
    reach: float,
    foot: float,
    paint: Paint,
    wide: float = 0.05,
    thick: float = 0.014,
    sides: int = 14,
) -> None:
    """The flat links, two to an end, that a spring of `leaf_spring` hangs from or stands on, down to a pin at `foot`."""
    y0, y1 = y
    for way in (-1, 1):
        at = x + way * reach
        for a in (y0 - 0.004 - thick, y1 + 0.004):
            t.box((at - wide / 2, at + wide / 2), (a, a + thick), (foot, eye), paint, 0.003)
        for z, big in ((eye, 0.034), (foot, 0.03)):
            for a, out in ((y0 - 0.004 - thick, -1), (y1 + 0.004 + thick, 1)):
                head = [(0.0, 0.0), (0.0, big), (0.016, big), (0.021, big * 0.8), (0.021, 0.0)]
                t.turned((at, a, z), (at, a + out, z), head, paint, sides, caps=False)
        t.tube((at, y0, foot), (at, y1, foot), 0.02, paint, 10)


def screw_coupling(
    t: Train,
    x: float,
    z: float,
    way: int,
    paint: Paint = IRON,
    steel: Paint = STEEL,
    hung: bool = False,
) -> None:
    """A drawhook out of a beam's face at x with the screw that couples her to a train, hanging down from it: two shackles
    and between them a screw turned by a weighted bar. `hung` has its lower shackle back on the hook."""
    shape = [
        (0.0, -0.04),
        (0.11, -0.04),
        (0.17, -0.09),
        (0.25, -0.075),
        (0.285, -0.005),
        (0.262, 0.07),
    ]
    shape += [
        (0.225, 0.085),
        (0.212, 0.06),
        (0.232, 0.01),
        (0.21, -0.025),
        (0.165, -0.01),
        (0.13, 0.04),
        (0.0, 0.04),
    ]
    outline = [(x + way * u, z + v) for u, v in rounded(shape, 0.018, 3)]
    t.sheet("side", outline, (-0.026, 0.026), paint, bevel=0.006)
    eye = Vector((x + way * 0.115, 0, z - 0.002))
    t.tube(eye - Vector((0, 0.075, 0)), eye + Vector((0, 0.075, 0)), 0.021, paint, 12)
    low = eye + Vector((way * 0.035, 0, -0.25))
    far = low + Vector((way * 0.02, 0, -0.27))
    with t.fine():
        for y in (-1, 1):
            t.ball(eye + Vector((0, y * 0.078, 0)), 0.03, paint, 10, 0.8)
            t.bar(
                [eye + Vector((0, y * 0.062, 0)), low + Vector((0, y * 0.062, 0))],
                0.022,
                0.04,
                paint,
                (way, 0, 0),
            )
        for at in (low, far):
            t.tube(at - Vector((0, 0.085, 0)), at + Vector((0, 0.085, 0)), 0.027, paint, 12)
            for y in (-1, 1):
                t.ball(at + Vector((0, y * 0.085, 0)), 0.031, paint, 10, 0.75)
        thread = []
        n, run = 26, (far - low).length + 0.1
        for k in range(n):
            thread += [(-0.05 + run * k / n, 0.0165), (-0.05 + run * (k + 0.5) / n, 0.021)]
        t.turned(low, far, thread, steel, 10)
        middle = low.lerp(far, 0.5)
        t.turned(middle - (far - low) * 0.09, far, [(0, 0.032), (0.045, 0.032)], paint, 12)
        swing = Vector((way * 0.05, 0.2, -0.085))
        t.tube(middle, middle + swing, 0.0105, paint, 8)
        t.ball(middle + swing * 1.12, 0.032, paint, 12)
        bow = [
            far + Vector((0, y, -h))
            for y, h in (
                (-0.085, 0),
                (-0.075, 0.12),
                (-0.04, 0.2),
                (0.04, 0.2),
                (0.075, 0.12),
                (0.085, 0),
            )
        ]
        t.pipe(curved(bow, 3), 0.017, paint, 8, 0)


def hose(
    t: Train,
    points: Sequence[Point],
    r: float,
    paint: Paint = CANVAS,
    ring: float = 0.026,
    band: Paint = IRON,
) -> None:
    """A ribbed brake hose through some points, clipped to a pipe at both ends."""
    line = [Vector(p) for p in points]
    steps = [0.0]
    for a, b in pairwise(line):
        steps.append(steps[-1] + (b - a).length)
    t.pipe(line, r * 0.97, paint, 14, 0)
    with t.fine():
        n = int(steps[-1] / ring)
        for k in range(n):
            far = steps[-1] * (k + 0.5) / n
            i = next(j for j in range(1, len(steps)) if steps[j] >= far)
            f = (far - steps[i - 1]) / (steps[i] - steps[i - 1])
            at, way = line[i - 1].lerp(line[i], f), (line[i] - line[i - 1]).normalized()
            w = ring * 0.34
            t.turned(
                at,
                at + way,
                [(-w, r * 0.96), (0.0, r * 1.09), (w, r * 0.96)],
                paint,
                12,
                caps=False,
            )
        for at, on in ((line[0], line[1]), (line[-1], line[-2])):
            way = (on - at).normalized()
            t.turned(
                at,
                at + way,
                [(0.01, r * 1.08), (0.012, r * 1.18), (0.04, r * 1.18), (0.042, r * 1.08)],
                band,
                14,
                caps=False,
            )
            across = way.orthogonal().normalized()
            lug = at + way * 0.026 + across * r * 1.2
            t.tube(lug - way.cross(across) * 0.025, lug + way.cross(across) * 0.03, 0.007, band, 6)


def lined(
    t: Train,
    name: str,
    at: float,
    ring: Callable[[float], Outline],
    lines: Sequence[tuple[float, float, Paint]],
    ground: Paint,
    lift: float = 0.0014,
    share: float | None = None,
) -> None:
    """Closed lines painted on a face ("left", "right", "front" or "back") that stands at `at`, all of one shape: `ring`
    gives it so far in from the outermost, and `lines` how far in each begins and ends and its paint. From afar they run
    together into one band a little like the `ground`. A last line in the ground's own paint, there to cover that band up
    close, slopes down to the ground so that its edge doesn't catch the light."""
    way = 1 if name in ("left", "front") else -1
    plane = "side" if name in ("left", "right") else "front"
    start, end = lines[0][0], lines[-1][1]
    wide = sum(b - a for a, b, _ in lines)
    mean = [sum(p.rgb[k] * (b - a) for a, b, p in lines) / wide for k in range(3)]
    far = ground.towards(Paint(tuple(mean), ground.finish), share if share is not None else 0.6)
    hair = 0.0006
    t.sheet(
        plane,
        ring(start + hair),
        tuple(sorted((at, at + way * lift * 0.5))),
        far,
        [ring(end - hair)],
    )
    with t.fine():
        for a, b, paint in lines:
            t.sheet(plane, ring(a), tuple(sorted((at, at + way * lift))), paint, [ring(b)])
        rim, foot = ring(end), ring(end + 0.012)
        if lines[-1][2].rgb == ground.rgb and len(rim) == len(foot):
            place = PLANES[plane]
            for i in range(len(rim)):
                j = (i + 1) % len(rim)
                high = [place(*p, at + way * lift) for p in (rim[i], rim[j])]
                low = [place(*p, at) for p in (foot[j], foot[i])]
                t.face([*high, *low], lines[-1][2], place(0, 0, way) - place(0, 0, 0))


def standpipe(
    t: Train,
    foot: Point,
    top: float,
    to: Point,
    r: float,
    paint: Paint,
    out: Point,
    n: int = 8,
) -> Vector:
    """The pipe of a vacuum brake up from `foot` to a height with a swan neck over towards `to`, for `hose` to hang from.
    Gives where the hose begins; `out` is the way it hangs there."""
    base, end = Vector(foot), Vector(to)
    across = Vector((end.x - base.x, end.y - base.y, 0))
    bow = across.length / 2
    middle = Vector((base.x, base.y, top - bow)) + across / 2
    side_ = across.normalized()
    arch = [
        middle
        - side_ * bow * math.cos(math.pi * k / n)
        + Vector((0, 0, bow * math.sin(math.pi * k / n)))
        for k in range(n)
    ]
    neck = middle + side_ * bow
    t.pipe([base, *arch, neck, neck + Vector(out).normalized() * 0.05], r, paint, 14, 0)
    collar = middle - side_ * bow - Vector((0, 0, 0.06))
    t.turned(
        collar,
        collar + Vector((0, 0, 1)),
        [
            (0, r),
            (0.0, 1.45 * r),
            (0.018, 1.5 * r),
            (0.022, 1.3 * r),
            (0.026, 1.5 * r),
            (0.044, 1.45 * r),
            (0.044, r),
        ],
        paint,
        16,
        caps=False,
    )
    return neck + Vector(out).normalized() * 0.03


def plate_oval(half: tuple[float, float], n: int = 36) -> Callable[[float], Outline]:
    """The rings of an oval maker's plate, each so far in from its edge, for `lined`."""

    def ring(inset: float) -> Outline:
        return [((half[0] - inset) * u, (half[1] - inset) * v) for u, v in circle(0, 0, 1.0, n)]

    return ring


def panel(
    u: tuple[float, float], v: tuple[float, float], corner: float, n: int = 6
) -> Callable[[float], Outline]:
    """The rings of an oblong panel with round corners, each so far in from its edge, for `lined`."""

    def ring(d: float) -> Outline:
        return rect(u[0] + d, u[1] - d, v[0] + d, v[1] - d, max(0.004, corner - d), n)

    return ring


def lubricator(t: Train, at: Point, size: float = 1.0, paint: Paint = BRASS) -> None:
    """A sight-feed lubricator on a wall to its left (+y): a fat brass oil pot, the glass its drops rise in and its taps."""
    x, y, z = at
    with t.fine(), t.moved(x, y, z):
        s = size
        pot = [
            (-0.12, 0.0),
            (-0.12, 0.02),
            (-0.095, 0.03),
            (-0.09, 0.047),
            (0.075, 0.047),
            (0.085, 0.036),
            (0.1, 0.03),
            (0.105, 0.04),
            (0.125, 0.04),
            (0.13, 0.016),
            (0.155, 0.016),
            (0.155, 0.0),
        ]
        t.turned((0, 0, 0), (0, 0, 1), [(u * s, r * s) for u, r in pot], paint, 16, caps=False)
        t.bar([(-0.04 * s, 0, 0.158 * s), (0.04 * s, 0, 0.158 * s)], 0.012 * s, 0.01 * s, paint)
        for h in (-0.06, 0.05):
            t.tube((-0.04 * s, 0, h * s), (-0.095 * s, 0, h * s), 0.012 * s, paint, 8)
            t.turned(
                (-0.095 * s, 0, (h - 0.028) * s),
                (-0.095 * s, 0, 9),
                [(0, 0.018 * s), (0.056 * s, 0.018 * s)],
                paint,
                10,
            )
        t.tube((-0.095 * s, 0, -0.04 * s), (-0.095 * s, 0, 0.03 * s), 0.0105 * s, WATER, 8)
        t.tube((0, 0.03 * s, 0), (0, 0.12 * s, 0), 0.018 * s, paint, 8)
        for h, wheel in ((-0.12, 0.022), (0.05, 0.02)):
            t.handwheel(
                (-0.095 * s, -0.045 * s, h * s if h > 0 else -0.06 * s),
                (0, -1, 0),
                wheel * s,
                IRON,
                4,
            )
        t.tube((0, 0, -0.12 * s), (0, 0, -0.165 * s), 0.012 * s, paint, 8)
        t.ball((0, 0, -0.17 * s), 0.016 * s, paint, 8)


def lamp_iron(
    t: Train, x: float, y: float, z: float, way: int, high: float = 0.18, paint: Paint = IRON
) -> None:
    """The upright iron a lamp is slid on, on a plate at z."""
    t.box((x - 0.006, x + 0.006), (y - 0.027, y + 0.027), (z, z + high), paint, 0.002)
    with t.fine():
        t.box(
            tuple(sorted((x, x - way * 0.07))), (y - 0.03, y + 0.03), (z, z + 0.012), paint, 0.002
        )
        nut(t, (x - way * 0.045, y, z + 0.012), (0, 0, 1), paint, 0.012)


__all__ = [
    "CANVAS",
    "POLISHED_COPPER",
    "WATER",
    "cock",
    "cup",
    "dial",
    "glass",
    "hangers",
    "heads",
    "hose",
    "joint",
    "lamp_iron",
    "leaf_spring",
    "lined",
    "lubricator",
    "nut",
    "oil_can",
    "panel",
    "plate_oval",
    "ribbon_of",
    "round_bar",
    "screw_coupling",
    "shovel",
    "side",
    "standpipe",
    "valve",
]
