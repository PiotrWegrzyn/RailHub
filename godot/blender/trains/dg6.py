"""Newag's 6Dg of 2010, the SM42 shunter rebuilt at Nowy Sacz, as PKP Cargo's SM42-1258, 14.24 m over its buffers.

Drawn anew after photographs of her sisters: 1244 from the front (the lime and blue end, the lamps in their lime console, the rails,
the black beam), 1211 and 1242 from both sides (the boxy hoods with their slatted columns and the big sign, the cab leaning in at its
windows under a roof with a peak at either end, the pierced exhaust) and a picture of the desk of 1244. The old game's `Newag6Dg` had
rounder hoods; its colours, its number and the short hood leading stay. x is forward, y to its left and z up from the rails.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    GEAR,
    IRON,
    LENS,
    RUBBER,
    Hull,
    bogie,
    each_side,
    finish,
    horn,
    louvre,
    plate_buffer,
    rail,
    room,
    small_print,
    truck_frame,
    wiper,
)
from train_kit import REST, STEEL, WHITE, Outline, Paint, Train, curved, rect, rounded
from train_parts import screw_coupling
from train_people import DARK_HAIR, Look, person

BLUE = Paint((30, 78, 172), "gloss")
LIME = Paint((150, 214, 44), "gloss")
FRAME = Paint((52, 54, 56))
DECKING = Paint((84, 86, 88), "matte")
BLACK = Paint((32, 33, 36), "gloss")
DIODES = Paint((236, 232, 206), "matte")
WALLS = Paint((198, 192, 176), "matte")
DESK = Paint((132, 136, 142), "matte")
SEAT = Paint((112, 124, 140), "matte")
FLOOR = Paint((70, 68, 66), "matte")
DECK, HOOD, FACET = 1.42, 0.95, 0.46
LONG, SHORT = (-5.64, 2.29), (4.26, 5.87)
"""From where to where the two hoods run; between them stands the cab."""
TALL, LOW = 3.33, 3.19
"""How high the long hood and the short one are."""
CAB, SHOULDER, EAVE = 1.46, 2.7, 3.7
LEAN = 0.17
FACE, EDGE = 6.5, 6.86
PANES = ((2.52, 3.0), (3.05, 3.55), (3.64, 4.1))


def hood(t: Train, x: tuple[float, float], way: int, top: float) -> None:
    """A hood of flat sheets: its long edges cut off in lime, its end in three facets, lime, blue and lime, sloped back at its top."""
    h = Hull(t)
    near, far = (x[0], x[1]) if way > 0 else (x[1], x[0])
    back = far - way * 0.24
    shape = [(HOOD, DECK), (HOOD, top - 0.13), (HOOD - 0.13, top), (0.0, top)]
    n = max(1, round(abs(back - near) / 1.4))
    h.body([near + (back - near) * k / n for k in range(n + 1)], shape, BLUE)
    lid = top - 0.2
    h.cap([(far, -FACET, DECK), (far, FACET, DECK), (far, FACET, lid), (far, -FACET, lid)], BLUE, (way, 0, 0))  # fmt: skip
    h.cap([(far, -FACET, lid), (far, FACET, lid), (back, FACET + 0.12, top), (back, -FACET - 0.12, top)], BLUE.shaded(0.8), (way, 0, 1))  # fmt: skip
    for s in (-1, 1):
        a, b = (far, s * FACET), (back, s * HOOD)
        h.cap([(*a, DECK), (*b, DECK), (*b, top - 0.13), (*a, lid)], LIME, (way, s, 0))
        h.cap([(*a, lid), (*b, top - 0.13), (back, s * (HOOD - 0.13), top)], LIME, (way, s, 1))
        h.cap([(*a, lid), (back, s * (HOOD - 0.13), top), (back, s * (FACET + 0.12), top)], BLUE.shaded(0.8), (way, s, 1))  # fmt: skip
    edge = [(min(near, back), top - 0.131), (max(near, back), top - 0.131)]
    h.mark("side", [*edge, (edge[1][0], top + 0.01), (edge[0][0], top + 0.01)], LIME)
    seams = (-5.3, -4.5, -3.5, -2.92, -2.2, -1.62, -1.12, -0.55, 0.05, 0.62, 1.5, 2.2) if way < 0 else (4.4, 4.98, 5.55)  # fmt: skip
    for u in seams:
        h.seam("side", [(u, DECK + 0.05), (u, top - 0.18)], wide=0.012, paint=BLUE.shaded(0.4))
        if way < 0:
            h.seam("top", [(u, -0.8), (u, 0.8)], wide=0.014, paint=BLUE.shaded(0.6))
    h.seam("side", [(min(x) + 0.3 * (way < 0), top - 0.18), (max(x) - 0.3 * (way > 0), top - 0.18)], wide=0.01, paint=BLUE.shaded(0.4))  # fmt: skip
    if way < 0:
        sign(h, -3.9, 2.42, 0.94, 0.6)
    h.close()
    with t.fine(), each_side(t):
        for u in seams:
            t.box((u - 0.12, u - 0.06), (HOOD, HOOD + 0.025), (2.12, 2.2), BLACK, 0.008)
            for z in (1.62, top - 0.34):
                t.box((u + 0.01, u + 0.05), (HOOD, HOOD + 0.014), (z - 0.045, z + 0.045), BLUE.shaded(0.75), 0.004)  # fmt: skip
    lamp(t, far, way, top)


def sign(h: Hull, x: float, z: float, wide: float, high: float) -> None:
    """The railway's sign: two wings round a diamond, the same way round for whoever looks at either side."""
    wing = [(-0.42, 1.0), (0.22, 1.0), (0.42, 0.93), (0.58, 0.78), (0.78, 0.42), (1.0, 0.02), (0.7, -0.47), (-0.1, -0.47), (0.42, 0.02), (0.08, 0.48), (-0.12, 0.76)]  # fmt: skip
    gem = [(-0.29, 0.0), (0.0, 0.43), (0.29, 0.0), (0.0, -0.43)]
    for s in (1, -1):
        for turn in (1, -1):
            h.mark("side", [(x - s * turn * u * wide, z + turn * v * high) for u, v in wing], WHITE, s)  # fmt: skip
        h.mark("side", [(x - s * u * wide, z + v * high) for u, v in gem], WHITE, s)


def small_sign(t: Train, face: str, at: float, u: float, v: float, wide: float) -> None:
    """The same sign on a flat wall."""
    wing = [(-0.42, 1.0), (0.22, 1.0), (0.42, 0.93), (0.58, 0.78), (0.78, 0.42), (1.0, 0.02), (0.7, -0.47), (-0.1, -0.47), (0.42, 0.02), (0.08, 0.48), (-0.12, 0.76)]  # fmt: skip
    gem = [(-0.29, 0.0), (0.0, 0.43), (0.29, 0.0), (0.0, -0.43)]
    plane = "side" if face in ("left", "right") else "front"
    turn = 1 if face in ("right", "front") else -1
    out = 1 if face in ("left", "front") else -1
    lay = sorted((at, at + out * 0.003))
    high = wide * 0.62
    with t.fine():
        for k in (1, -1):
            t.sheet(plane, [(u + turn * k * a * wide, v + k * b * high) for a, b in wing], lay, WHITE)  # fmt: skip
        t.sheet(plane, [(u + turn * a * wide, v + b * high) for a, b in gem], lay, WHITE)


def lamp(t: Train, far: float, way: int, top: float) -> None:
    """The headlamp in a black trapeze that stands over the hood's end."""
    box = [(-0.19, top - 0.34), (0.19, top - 0.34), (0.13, top + 0.03), (-0.13, top + 0.03)]
    frame = [(-0.21, top - 0.36), (0.21, top - 0.36), (0.15, top + 0.055), (-0.15, top + 0.055)]
    t.sheet("front", frame, sorted((far - way * 0.3, far + way * 0.012)), BLUE, bevel=0.006)
    t.sheet("front", box, sorted((far + way * 0.01, far + way * 0.022)), BLACK)
    at = (far + way * 0.022, 0.0, top - 0.14)
    t.turned(at, (at[0] + way, 0, at[2]), [(0.0, 0.105), (0.01, 0.1), (0.008, 0.085)], CHROME, 24, caps=False)  # fmt: skip
    t.turned(at, (at[0] + way, 0, at[2]), [(0.008, 0.087), (0.002, 0.05), (0.003, 0.0)], LENS, 22, caps=False)  # fmt: skip


def slats(t: Train) -> None:
    """The columns of slats in the hoods' doors."""
    for s, face in ((1, "left"), (-1, "right")):
        for a, b, low, high in (
            (-2.82, -2.54, 1.52, 3.0),
            (-2.0, -1.72, 1.52, 2.6),
            (-1.52, -1.25, 1.52, 2.6),
            (-1.01, -0.73, 1.52, 3.0),
            (-0.44, -0.14, 1.52, 3.0),
            (0.21, 0.49, 1.52, 3.0),
            (1.15, 1.39, 1.52, 3.0),
            (4.66, 4.9, 1.52, 2.9),
            (5.1, 5.42, 2.56, 2.86),
            (-5.17, -4.66, 1.62, 2.12),
        ):
            louvre(t, face, s * HOOD, (a, b), (low, high), BLUE.shaded(0.72), round((high - low) / 0.058), share=0.5, deep=0.02)  # fmt: skip


def cab_shape(z: float) -> float:
    return CAB - LEAN * max(0.0, (z - SHOULDER) / (EAVE - SHOULDER))


def cab(t: Train) -> None:
    """The cab: straight walls that lean in from the windows up, three panes a side in one dark frame, a windscreen over each hood
    that comes down beside it, and doors to the walkways."""
    h = Hull(t)
    a, b = LONG[1], SHORT[0]
    shape = [(CAB, DECK), (CAB, SHOULDER), (CAB - LEAN, EAVE), (0.0, EAVE + 0.02)]
    h.body([a, (a + b) / 2, b], shape, BLUE, ends=(True, True))
    h.mark("side", rect(PANES[0][0] - 0.07, PANES[2][1] + 0.06, 2.84, 3.62, 0.04, 3), BLACK)
    for u, v in PANES:
        h.glaze(rect(u, v, 2.9, 3.56, 0.04, 3), frame=None, deep=0.05)
    for way, low in ((-1, TALL + 0.04), (1, LOW + 0.04)):
        h.glaze(windscreen(low), way, "front", wide=0.04, deep=0.05)
    for s in (-1, 1):
        door = rect(*sorted((s * 1.0, s * 1.41)), DECK + 0.05, 2.8, 0.03, 3)
        h.seam("front", door, 1, 0.012, closed=True)
        h.glaze(rect(*sorted((s * 1.05, s * 1.36)), 2.0, 2.68, 0.05, 3), 1, "front", wide=0.03)
    h.seam("side", [(a, 1.98), (b, 1.98)], wide=0.012, paint=BLUE.shaded(0.4))
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        u = 3.28
        small_sign(t, face, s * CAB, u - s * -0.62, 2.5, 0.2)
        t.lettering("PKPCARGO", face, s * CAB, (u + s * -0.18, 2.5), 0.15, WHITE, "gill", length=1.0, depth=0.003, bold=0.02)  # fmt: skip
        t.lettering("SM42-1258 6Dg", face, s * CAB, (u, 2.22), 0.13, WHITE, "narrow", length=0.84, depth=0.003)  # fmt: skip
        with t.fine():
            t.sheet("side", rect(u - s * 0.62 - 0.17, u - s * 0.62 + 0.17, 2.02, 2.14), sorted((s * CAB, s * (CAB + 0.005))), Paint((230, 230, 224)))  # fmt: skip
            for v0, v1 in ((2.5, 2.86), (3.0, 3.36), (3.6, 3.84)):
                for k in range(4):
                    z = 1.72 + 0.03 * k
                    t.box((v0, v1), sorted((s * CAB, s * (CAB + 0.006))), (z, z + 0.012), BLUE.shaded(0.35))  # fmt: skip
        small_print(t, "Zakład w Nowym Sączu", face, s * (CAB + 0.005), (u - s * 0.62, 2.08), 0.04, BLACK, "gill", length=0.3, depth=0.002)  # fmt: skip
        for words, z, high, wide in (
            ("92 51 3", 2.06, 0.12, 0.4),
            ("620 111-5", 1.89, 0.12, 0.52),
            ("PL-PKPC", 1.74, 0.08, 0.38),
        ):
            small_print(t, words, face, s * HOOD, (0.82, z), high, WHITE, "narrow", length=wide, depth=0.003)  # fmt: skip
    with t.fine(), each_side(t):
        t.box((PANES[0][1] + 0.012, PANES[1][0] - 0.012), (1.3, 1.47), (2.9, 2.92), BLACK)
        t.pipe([(b, 1.24, 2.44), (b + 0.07, 1.24, 2.46), (b + 0.07, 1.24, 2.96), (b, 1.24, 2.98)], 0.014, STEEL, 8, 0.03)  # fmt: skip
        t.box((b, b + 0.05), (1.05, 1.15), (1.88, 1.92), STEEL, 0.008)
        t.box((a + 0.02, a + 0.06), (CAB - 0.02, CAB + 0.16), (3.0, 3.28), BLACK, 0.02)
    roof(t)
    inside(t)


def windscreen(low: float) -> Outline:
    wide = lambda z: cab_shape(z) - 0.09
    return rounded(
        [
            (-1.02, 2.88),
            (-1.02, low),
            (1.02, low),
            (1.02, 2.88),
            (wide(2.88), 2.88),
            (wide(3.6), 3.6),
            (-wide(3.6), 3.6),
            (-wide(2.88), 2.88),
        ],
        0.03,
        2,
    )


def roof(t: Train) -> None:
    """The roof: a flat top and two slopes in blue that reach out over both hoods, edged in lime."""
    a, b = LONG[1] - 0.46, SHORT[0] + 0.5
    line = [(-1.5, 3.68), (-1.5, 3.76), (-0.98, 4.27), (0.98, 4.27), (1.5, 3.76), (1.5, 3.68), (1.43, 3.68), (0.94, 4.2), (-0.94, 4.2), (-1.43, 3.68)]  # fmt: skip
    t.loft([[(x, y, z) for y, z in line] for x in (a, b)], BLUE)
    with each_side(t):
        t.box((a, b), (1.485, 1.52), (3.66, 3.77), LIME, 0.006)
    for x, way in ((a, -1), (b, 1)):
        edge = [(x + way * 0.012, y * 1.004, z + 0.004) for y, z in line]
        t.loft([[(u - way * 0.05, v, w) for u, v, w in edge], edge], LIME)
        for y in (-0.72, 0.72):
            horn(t, (x - way * 0.34, y, 4.1), (way, 0, 0), 0.4, 0.075, BLACK)
        for s in (-1, 1):
            end = LONG[1] if way < 0 else SHORT[0]
            wiper(t, (end, s * 0.5, 3.66), (end, s * 0.3, 3.4), (way, 0, 0))
    t.box((2.9, 3.7), (-0.42, 0.42), (4.26, 4.42), Paint((206, 208, 206), "matte"), 0.05)
    with t.fine():
        for k in range(7):
            t.box((3.0 + 0.09 * k, 3.04 + 0.09 * k), (-0.3, 0.3), (4.42, 4.426), DARK)
        for x in (2.4, 3.95):
            for y in (-0.7, 0.7):
                t.box((x - 0.06, x + 0.06), (y - 0.03, y + 0.03), (4.27, 4.29), BLACK, 0.006)


def inside(t: Train) -> None:
    """The driver's room as in 1244: a grey pulpit with its screens and dials, two seats, and the driver."""
    a, b = LONG[1] + 0.05, SHORT[0] - 0.05
    grow = lambda line, by: [(u * by, v) for u, v in line]
    holes = [rect(u - 0.01, v + 0.01, 2.88, 3.58) for u, v in PANES]
    doors = [rect(*sorted((s * 1.03, s * 1.33)), 1.98, 2.7) for s in (-1, 1)]
    room(
        t,
        [(a, -1.27), (b, -1.27), (b, 1.27), (a, 1.27)],
        (1.72, 3.66),
        WALLS,
        FLOOR,
        holes,
        [grow(windscreen(LOW + 0.02), 0.94), *doors],
        [grow(windscreen(TALL + 0.02), 0.94)],
    )
    for way, x in ((1, 3.86), (-1, 2.7)):
        y = -0.42 * way
        t.box(sorted((x, x + way * 0.32)), (y - 0.62, y + 0.62), (1.72, 2.76), DESK, 0.03)
        t.box(sorted((x - way * 0.22, x + way * 0.1)), (y - 0.62, y + 0.62), (2.52, 2.6), DESK.shaded(1.15), 0.03)  # fmt: skip
        with t.fine():
            face = x - way * 0.004
            for u in (-0.3, 0.02):
                t.box(sorted((face, face - way * 0.02)), (y + u - 0.12, y + u + 0.12), (2.63, 2.74), Paint((60, 96, 88), "glass"), 0.006)  # fmt: skip
            t.tube(
                (x - way * 0.1, y + 0.34, 2.6), (x - way * 0.13, y + 0.34, 2.78), 0.014, STEEL, 7
            )
            t.ball((x - way * 0.13, y + 0.34, 2.79), 0.028, BLACK, 8)
        seat = x - way * 0.62
        t.box((seat - 0.22, seat + 0.22), (y - 0.22, y + 0.22), (2.14, 2.25), SEAT, 0.03)
        t.box(sorted((seat - way * 0.24, seat - way * 0.15)), (y - 0.22, y + 0.22), (2.25, 2.86), SEAT, 0.04)  # fmt: skip
        t.tube((seat, y, 1.72), (seat, y, 2.14), 0.05, IRON, 10)
    look = Look(Paint((232, 122, 40), "matte"), hair=DARK_HAIR)
    with t.moved(3.22, -0.42, 2.25):
        person(t, look, hands=((0.42, -0.1, 0.36), (0.42, 0.26, 0.4)), gaze=-8)


def console(t: Train) -> None:
    """The lime console on the front platform: two blocks with a pair of lamps each and a lower piece with the maker's name between."""
    x0, x1 = EDGE - 0.42, EDGE - 0.02
    for s in (-1, 1):
        outer = [(s * 1.08, DECK), (s * 1.08, DECK + 0.4), (s * 0.96, DECK + 0.52), (s * 0.55, DECK + 0.45), (s * 0.44, DECK + 0.36), (s * 0.44, DECK)]  # fmt: skip
        t.sheet("front", outer, (x0, x1), LIME, bevel=0.012)
        panel = [(s * 0.95, DECK + 0.15), (s * 0.95, DECK + 0.36), (s * 0.88, DECK + 0.46), (s * 0.56, DECK + 0.4), (s * 0.5, DECK + 0.32), (s * 0.5, DECK + 0.15)]  # fmt: skip
        t.sheet("front", panel, (x1 - 0.01, x1 + 0.008), BLACK)
        for y, bright in ((0.83, True), (0.63, False)):
            at = (x1 + 0.008, s * y, DECK + 0.275)
            to = (99, s * y, DECK + 0.275)
            t.turned(at, to, [(0.0, 0.092), (0.012, 0.088), (0.01, 0.078)], CHROME, 24, caps=False)
            t.turned(at, to, [(0.01, 0.08), (0.004, 0.05), (0.005, 0.0)], LENS if bright else DIODES, 22, caps=False)  # fmt: skip
        with t.fine():
            t.box((x1, x1 + 0.014), sorted((s * 1.0, s * 1.05)), (DECK + 0.22, DECK + 0.29), Paint((226, 86, 40), "glass"), 0.003)  # fmt: skip
    t.box((x0 + 0.06, x1 - 0.02), (-0.45, 0.45), (DECK + 0.05, DECK + 0.36), LIME, 0.012)
    with t.fine():
        t.box((x1 - 0.02, x1 - 0.012), (-0.13, 0.13), (DECK + 0.17, DECK + 0.25), STEEL, 0.004)
        t.lettering("NEWAG", "front", x1 - 0.012, (0, DECK + 0.21), 0.05, BLACK, "block", length=0.2, depth=0.002)  # fmt: skip


def end(t: Train) -> None:
    """The front platform from its rails down: the chequered edge, the black beam with its cheeks, buffers, hook, hoses and ploughs."""
    t.box((EDGE - 0.02, EDGE), (-1.5, 1.5), (DECK - 0.07, DECK + 0.004), DECKING.shaded(1.2), 0.004)
    beam = [(-1.48, DECK - 0.06), (1.48, DECK - 0.06), (1.48, 0.66), (1.14, 0.66), (1.14, 0.96), (-1.14, 0.96), (-1.14, 0.66), (-1.48, 0.66)]  # fmt: skip
    t.sheet("front", beam, (FACE - 0.03, FACE), FRAME.shaded(0.8), bevel=0.005)
    pocket = [(-0.3, 1.0), (0.3, 1.0), (0.3, 1.34), (-0.3, 1.34)]
    t.sheet("front", rounded(pocket, 0.05, 3), (FACE, FACE + 0.04), IRON, bevel=0.008)
    screw_coupling(t, FACE + 0.04, 1.1, 1)
    red, yellow = Paint((198, 40, 40), "gloss"), Paint((224, 184, 40), "gloss")
    for s in (-1, 1):
        plate_buffer(t, FACE, s * 0.875, 1.06, 1, BLACK.as_("paint"), 0.62, (0.27, 0.2))
        with t.fine():
            for y, cock in ((0.44, red), (0.58, yellow)):
                t.box((FACE - 0.02, FACE + 0.1), (s * y - 0.035, s * y + 0.035), (0.86, 0.95), cock, 0.01)  # fmt: skip
                line = [(FACE + 0.08, s * y, 0.9), (FACE + 0.2, s * y, 0.76), (FACE + 0.12, s * (y - 0.03), 0.48), (FACE - 0.02, s * (y - 0.06), 0.5)]  # fmt: skip
                t.pipe(curved(line, 5), 0.027, RUBBER, 8, 0.0)
        rail(t, [(FACE - 0.02, s * 1.12, 0.94), (FACE + 0.12, s * 1.12, 0.78), (FACE + 0.12, s * 0.66, 0.78), (FACE - 0.02, s * 0.66, 0.94)], WHITE, r=0.013, bend=0.04)  # fmt: skip
        blade = []
        for y, back, low in ((0.34, 0.0, 0.18), (0.8, -0.03, 0.18), (1.24, -0.16, 0.32)):
            line = [(0.12, low), (0.02, low + 0.14), (-0.01, low + 0.3), (0.04, 0.68)]
            blade.append([(FACE + back + x, s * y, z) for x, z in line] + [(FACE - 0.025 + back + x, s * y, z) for x, z in line[::-1]])  # fmt: skip
        t.loft(blade, BLACK.as_("paint"))
        for y in (0.46, 0.98):
            t.box((FACE - 0.16, FACE - 0.03), sorted((s * y, s * (y + 0.07))), (0.45, 0.98), DARK)
    x = EDGE - 0.06
    top = [(x - 0.5, -1.44, DECK), (x - 0.42, -1.4, 2.3), (x - 0.06, -1.3, 2.5), (x, 0, 2.52), (x - 0.06, 1.3, 2.5), (x - 0.42, 1.4, 2.3), (x - 0.5, 1.44, DECK)]  # fmt: skip
    rail(t, top, LIME, r=0.02, bend=0.1)
    rail(t, [(x - 0.02, -1.18, 2.06), (x, -0.36, 1.94), (x, 0.36, 1.94), (x - 0.02, 1.18, 2.06)], LIME, r=0.016, bend=0.05)  # fmt: skip
    for y in (-1.18, -0.36, 0.36, 1.18):
        foot = DECK + (0.36 if abs(y) < 0.5 else 0.0)
        rail(t, [(x - 0.06 * (abs(y) < 0.5), y, foot), (x, y, 2.5)], LIME, r=0.017)
    console(t)


def signs(t: Train, way: int) -> None:
    """The words on the ends: on the hood's blue facet, and small ones on the beam."""
    name, far, top = ("front", SHORT[1], LOW) if way > 0 else ("back", LONG[0], TALL)
    t.lettering("SM42-1258 6Dg", name, far, (0, top - 0.52), 0.12, WHITE, "narrow", length=0.86, depth=0.003)  # fmt: skip
    small_sign(t, name, far, 0.0, top - 0.86, 0.19)
    t.lettering("PKPCARGO", name, far, (0, top - 1.12), 0.1, WHITE, "gill", length=0.74, depth=0.003, bold=0.02)  # fmt: skip
    x = way * FACE
    for words, z in (("SM42", 1.27), ("1258 6Dg", 1.16)):
        small_print(t, words, name, x, (-way * 0.46, z), 0.085, WHITE, "narrow", length=0.2 if z > 1.2 else 0.28, depth=0.003)  # fmt: skip
    small_print(t, "850kN", name, x, (way * 0.47, 1.2), 0.06, WHITE, "narrow", length=0.18, depth=0.003)  # fmt: skip


def frame(t: Train) -> None:
    """The deck and the sills of the old SM42, painted black, with their small white signs, and the rails along the walkways."""
    t.box((-EDGE, EDGE), (-1.49, 1.49), (DECK - 0.035, DECK), DECKING)
    t.box((-FACE, FACE), (-1.3, 1.3), (0.94, DECK - 0.03), DARK)
    with t.both_sides():
        sill = [(-FACE, 1.385), (FACE, 1.385), (FACE, 0.66), (FACE - 0.34, 0.66), (FACE - 0.52, 0.93), (1.9, 0.93), (1.75, 0.72), (-1.6, 0.72), (-1.75, 0.93), (-FACE + 0.52, 0.93), (-FACE + 0.34, 0.66), (-FACE, 0.66)]  # fmt: skip
        t.sheet("side", sill, (1.44, 1.47), FRAME, bevel=0.004)
        with t.fine():
            for x in (-4.6, -2.1, 0.4, 2.9, 5.0):
                t.box((x, x + 0.012), (1.47, 1.476), (0.95, 1.38), DARK)
            t.sheet("side", rect(1.3, 1.52, 0.8, 0.94, 0.03, 3), (1.44, 1.474), DARK)
            t.tube((1.0, 1.46, 1.14), (1.0, 1.53, 1.14), 0.06, Paint((150, 44, 38), "gloss"), 14)
    for face, s in (("left", 1), ("right", -1)):
        for words, x, wide in (
            ("Newag S.A. Nowy Sącz", -5.3, 0.62),
            ("|-14,24 m-|", -3.6, 0.42),
            ("Masa służbowa 70,0 t", -1.2, 0.7),
            ("-7,50 m-", 0.6, 0.32),
        ):
            small_print(t, words, face, s * 1.47, (x, 1.18), 0.06, WHITE.shaded(0.9), "gill", length=wide, depth=0.002)  # fmt: skip
    with each_side(t):
        for a, b, posts in (
            (-5.9, 2.06, (-4.55, -3.2, -1.85, -0.5, 0.85)),
            (4.5, 5.75, ()),
        ):
            y = 1.42
            line = [(a, y, DECK), (a, y, 2.3), (a + 0.16, y, 2.48), (b - 0.12, y, 2.48), (b, y, 2.34), (b, y, 2.1), (b - 0.14, y, 1.9), (b - 0.14, y, DECK)]  # fmt: skip
            rail(t, line, LIME if b < 3 else STEEL, r=0.018, bend=0.05)
            for z in (1.98, 1.52):
                rail(t, [(a, y, z), (b - 0.1, y, z)], LIME if b < 3 else STEEL, r=0.014)
            for x in posts:
                rail(t, [(x + 0.05, y, DECK), (x, y, 2.48)], LIME, r=0.016)


def on_the_hood(t: Train) -> None:
    """What stands on the long hood: the exhaust in its pierced jacket beside the cab, two domes, the radiators' slats and eyes."""
    x, y = 1.62, 0.52
    t.turned((x, y, TALL - 0.02), (x, y, 99), [(0, 0.13), (1.0, 0.13), (1.0, 0.1), (0.7, 0.1), (0.7, 0.0)], STEEL, 22, caps=False)  # fmt: skip
    with t.fine():
        for k in range(16):
            for n in range(11):
                turn = math.tau * (n + 0.5 * (k % 2)) / 11
                spot = (x + 0.1305 * math.cos(turn), y + 0.1305 * math.sin(turn), TALL + 0.08 + 0.056 * k)  # fmt: skip
                way = (spot[0] + math.cos(turn), spot[1] + math.sin(turn), spot[2])
                t.turned(spot, way, [(0.0, 0.016), (0.0015, 0.0)], DARK, 5, caps=False)
    for at in (-0.5, -1.65):
        t.turned((at, 0, TALL), (at, 0, 99), [(0, 0.21), (0.07, 0.21), (0.14, 0.17), (0.18, 0.09), (0.19, 0.0)], BLACK, 22, caps=False)  # fmt: skip
    louvre(t, "top", TALL + 0.004, (-5.0, -3.7), (-0.66, 0.66), FRAME.shaded(1.3), 16, upright=True, share=0.55, deep=0.03)  # fmt: skip
    with t.fine():
        for u in (-5.2, -3.0, 0.4, 1.9, 4.6, 5.45):
            top = TALL if u < 3 else LOW
            for v in (-0.74, 0.74):
                t.pipe([(u - 0.05, v, top - 0.02), (u - 0.05, v, top + 0.07), (u + 0.05, v, top + 0.07), (u + 0.05, v, top - 0.02)], 0.012, BLUE.shaded(0.8), 6, 0.02)  # fmt: skip
        for v in (-0.3, 0.3):
            t.turned((5.1, v, LOW), (5.1, v, 99), [(0, 0.05), (0.12, 0.045), (0.16, 0.0)], Paint((200, 200, 196)), 12, caps=False)  # fmt: skip


def under(t: Train) -> None:
    side = truck_frame((-1.3, 1.3), 1.0, 0.74, 0.5, 0.5, 0.16)
    for x in (3.75, -3.75):
        bogie(t, x, (-1.3, 1.3), 0.55, side, GEAR.shaded(1.2), y=1.0, thick=0.12, box=0.17,
              coils=[(a + u, 0.44, 0.9, 0.085) for a in (-1.3, 1.3) for u in (-0.34, 0.34)],
              cylinders=[(1.72, 0.66, 1), (-1.72, 0.66, -1)])  # fmt: skip
        with each_side(t):
            t.tube((x - 1.7, 1.2, 0.36), (x + 1.7, 1.2, 0.36), 0.028, GEAR.shaded(1.3), 8)
            with t.fine():
                for u in (-0.5, 0.5):
                    t.bar([(x + u, 1.18, 0.78), (x + u * 1.15, 1.2, 0.36)], 0.03, 0.02, GEAR.shaded(1.2))  # fmt: skip
                t.tube((x - 0.2, 1.16, 0.94), (x + 0.3, 1.16, 0.62), 0.05, GEAR.shaded(1.5), 10)
    t.box((-1.6, 1.7), (-1.3, 1.3), (0.4, 0.94), GEAR.shaded(1.1), 0.05)
    with t.fine(), each_side(t):
        for x in (-1.0, 0.0, 1.0):
            t.box((x, x + 0.05), (1.3, 1.312), (0.42, 0.72), GEAR.shaded(1.4))


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t, LONG, -1, TALL)
    hood(t, SHORT, 1, LOW)
    slats(t)
    on_the_hood(t)
    cab(t)
    end(t)
    with t.moved(turn=180):
        end(t)
    for way in (-1, 1):
        signs(t, way)
    under(t)
    return finish(t, "quick" in REST)


engine().save("eng_dg6")
