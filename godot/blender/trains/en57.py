"""Pafawag's EN57 of 1961, as EN57-1075 of the ribbed series, which ran from Nowy Sacz, 64.97 m in three cars: the driving car ra
(`eng_en57`), the motor car s under both pantographs (`unit_en57_0`) and the driving car rb (`tail_en57`). Doors, windows and the gear
under the floor stand where the old game's `EN57Cab` and `EN57Motor` have them. After photographs of 1075 at Nowy Sacz, of 949 at
Koszalin in 1995, in the yellow and blue these wear, and of the desk of 783: the front with its big lamps in drums, the film and the
horns, its rails, step plates, coupler and ploughs, three ribs to each panel, windows that slide down by half, doors of two leaves
set into the wall, seats, passengers and the driver.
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
    bench,
    bogie,
    diamond_pan,
    each_side,
    finish,
    gangway,
    horn,
    hoses,
    insulators,
    louvre,
    rail,
    roof_box,
    room,
    save_all,
    section,
    steps,
    tank,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, Paint, Train, circle, curved, rect
from train_people import BROWN_HAIR, DARK_HAIR, FAIR_HAIR, GREY_HAIR, RUDDY, Look, person

BLUE = Paint((42, 66, 132))
CREAM = Paint((238, 194, 92))
ROOF = Paint((112, 96, 84), "matte")
PLOUGH = Paint((66, 56, 50), "matte")
RUST = Paint((96, 70, 56), "matte")
WALLS = Paint((206, 188, 150), "matte")
FLOOR = Paint((104, 92, 82), "matte")
SEAT = Paint((126, 58, 44), "matte")
DESK = Paint((40, 40, 42), "matte")
INK = Paint((38, 34, 32))
ALLOY = Paint((186, 188, 190))
CURTAIN = Paint((120, 150, 196), "matte")
HALF, LOW, BACK, END = 1.43, 1.02, -10.55, 10.4
LEVEL = 1.14
WINDOWS = (
    (-10.07, -9.05),
    (-8.45, -7.39),
    (-6.69, -5.71),
    (-5.09, -4.34),
    (-1.29, -0.57),
    (-0.03, 1.02),
    (1.67, 2.37),
    (5.43, 6.09),
    (6.51, 7.19),
)
DOORS = (-2.73, 3.93)
CREW, LUGGAGE = (9.02, 9.7), (7.6, 8.62)
SCREEN = ((-1.22, -0.42), (-0.27, 0.27), (0.42, 1.22))
FOLK = (
    Look(Paint((58, 72, 108), "matte"), hair=DARK_HAIR),
    Look(Paint((168, 62, 58), "matte"), hair=FAIR_HAIR, lady=True),
    Look(Paint((92, 104, 78), "matte"), "cap", Paint((70, 66, 60), "matte"), skin=RUDDY, hair=GREY_HAIR),
    Look(Paint((206, 196, 176), "matte"), hair=BROWN_HAIR, lady=True),
    Look(Paint((72, 68, 74), "matte"), hair=BROWN_HAIR, beard=True),
    Look(Paint((128, 96, 140), "matte"), hair=GREY_HAIR, lady=True),
)  # fmt: skip


def pane_of(a: float, b: float) -> list[tuple[float, float]]:
    return rect(a, b, 2.3, 3.04, 0.07, 3)


def leaves_of(middle: float) -> list[list[tuple[float, float]]]:
    return [rect(middle + a, middle + a + 0.27, 2.02, 3.04, 0.09, 4) for a in (-0.47, 0.2)]


def openings(h: Hull, windows: tuple, doors: tuple[float, ...]) -> None:
    """The passengers' windows, whose upper halves slide down, and the doors of two leaves, set into the wall."""
    for a, b in windows:
        h.glaze(pane_of(a, b), frame=ALLOY, wide=0.028)
    for middle in doors:
        h.mark(
            "side",
            rect(middle - 0.67, middle + 0.67, LOW - 0.1, 3.2),
            CREAM.shaded(0.96),
            0,
            0.045,
            RUBBER,
        )
        for pane in leaves_of(middle):
            h.glaze(pane, wide=0.024, deep=0.03)
        h.seam("side", [(middle, 1.08), (middle, 3.18)], wide=0.05, paint=RUBBER)


def bars(t: Train, windows: tuple) -> None:
    with t.fine(), each_side(t):
        for a, b in windows:
            t.box((a, b), (HALF - 0.012, HALF + 0.008), (2.65, 2.685), ALLOY)


def ribs(t: Train, spans: tuple[tuple[float, float], ...]) -> None:
    """The three swages along each panel under the windows."""
    with t.fine(), each_side(t):
        for a, b in spans:
            for z in (1.36, 1.64, 1.92):
                lift = [(0.0, 0.034), (0.013, 0.026), (0.02, 0.008)]
                t.loft(
                    [[(x, HALF + out - 0.002, z + s * tall) for x, s in ((a + 0.1 + out, -1), (b - 0.1 - out, -1), (b - 0.1 - out, 1), (a + 0.1 + out, 1))]
                     for out, tall in lift],
                    BLUE.shaded(1.12),
                )  # fmt: skip


def at_the_doors(t: Train, doors: tuple[float, ...]) -> None:
    """The rails, the notices and the steps by each door."""
    with each_side(t):
        for middle in doors:
            for x in (middle - 0.76, middle + 0.76):
                line = [
                    (x, HALF, 1.24),
                    (x, HALF + 0.07, 1.26),
                    (x, HALF + 0.07, 2.42),
                    (x, HALF, 2.44),
                ]
                rail(t, line, CREAM, r=0.016, bend=0.04)
            with t.fine():
                for x in (middle - 1.02, middle + 0.9):
                    t.box((x, x + 0.13), (HALF, HALF + 0.003), (1.98, 2.24), Paint((232, 232, 226)))
                    t.box(
                        (x + 0.015, x + 0.115),
                        (HALF + 0.003, HALF + 0.005),
                        (2.15, 2.22),
                        Paint((190, 40, 36)),
                    )
                    for k in range(4):
                        t.box(
                            (x + 0.015, x + 0.1),
                            (HALF + 0.003, HALF + 0.005),
                            (2.01 + 0.03 * k, 2.018 + 0.03 * k),
                            INK,
                        )
            steps(t, middle, HALF + 0.02, (0.5, 0.84), GEAR.shaded(1.4), 1.3, 0.24, 1.04)


def inside(
    t: Train,
    plan: list[tuple[float, float]],
    windows: tuple,
    doors: tuple[float, ...],
    front: tuple = (),
    extra: tuple = (),
) -> None:
    """The room behind the windows: walls, a floor, partitions by the doors, seats face to face at every window, and who sits there."""
    holes = [rect(a - 0.02, b + 0.02, 2.28, 3.06) for a, b in windows]
    holes += [
        rect(middle + a, middle + a + 0.31, 2.0, 3.06) for middle in doors for a in (-0.49, 0.18)
    ]
    room(t, plan, (LEVEL, 3.2), WALLS, FLOOR, holes + list(extra), front)
    for middle in doors:
        for x in (middle - 0.86, middle + 0.86):
            for s in (-1, 1):
                t.box(
                    (x - 0.02, x + 0.02),
                    tuple(sorted((s * 0.42, s * 1.33))),
                    (LEVEL, 2.62),
                    WALLS.shaded(0.9),
                )
                with t.fine():
                    t.tube((x, s * 0.42, LEVEL), (x, s * 0.42, 3.38), 0.018, STEEL, 6)
    k = 0
    for i, (a, b) in enumerate(windows):
        c = (a + b) / 2
        for way in (-1, 1):
            x = c - way * 0.84
            if (
                any(abs(x - middle) < 0.8 for middle in doors)
                or not plan[0][0] < x < plan[0][0] + 18.2
            ):
                continue
            for y in ((-1.32, -0.3), (0.3, 1.32)):
                bench(t, x, way, y, LEVEL, SEAT)
            for s in (-1, 1):
                k += 1
                if (k * 7 + i) % 5 < 2:
                    with t.moved(x + way * 0.24, s * 1.02, LEVEL + 0.45, 0.0 if way > 0 else 180.0):
                        person(
                            t,
                            FOLK[(k * 5 + i) % len(FOLK)],
                            gaze=s * way * (18 + 12 * (k % 4)),
                            nod=4.0,
                        )


def shell(t: Train, number: str) -> Hull:
    h = Hull(t)
    half = section(HALF, LOW, 3.26, 3.78, 2.6, lean=0.03)
    front = through(
        [(LOW, END), (2.2, END), (3.1, END - 0.06), (3.27, END - 0.08), (3.45, END - 0.16), (3.6, END - 0.34), (3.72, END - 0.62), (3.78, END - 1.0)]
    )  # fmt: skip
    x0 = END - 1.0
    h.body([BACK + (x0 - BACK) * k / 11 for k in range(12)], half, BLUE, ends=(True, False))
    h.nose(x0, half, front, BLUE, 4.6, 30, 0.08)
    h.layer(2.19, 3.24, CREAM)
    h.layer(3.24, 9.0, ROOF)
    openings(h, WINDOWS, DOORS)
    h.door(LUGGAGE, (1.1, 3.16), leaves=2, out=HALF)
    for a in (7.79, 8.2):
        h.glaze(rect(a, a + 0.22, 2.22, 3.04, 0.05, 3), wide=0.024)
    h.glaze(rect(*CREW, 2.27, 3.06, 0.07, 3), wide=0.032)
    for a, b in SCREEN:
        h.glaze(rect(a, b, 2.27, 3.07, 0.07, 3), 1, "front", wide=0.035, deep=0.1)
    h.mark("front", rect(-0.52, 0.52, 3.35, 3.57, 0.06, 4), RUBBER, 1)
    h.mark("front", rect(-0.47, 0.47, 3.385, 3.535, 0.03, 3), Paint((226, 226, 218)), 1, 0.01)
    h.letter("NOWY SĄCZ", "front", (0, 3.46), 0.1, INK, "narrow", 0.74, 0.012)
    h.letter("EN57", "front", (-0.52, 3.165), 0.1, INK, "gill", 0.3)
    h.letter(number, "front", (0.54, 3.165), 0.1, INK, "gill", 0.42)
    h.mark("front", rect(-0.5, 0.5, 1.12, 3.16), DARK, -1, 0.08)
    for face in ("left", "right"):
        for x in (-3.76, 2.92, 4.94):
            h.letter("2", face, (x, 2.72), 0.22, INK, "narrow", 0.12)
        h.letter("PKP", face, (7.38, 2.78), 0.1, INK, "gill", 0.24)
        h.letter("BAGAZ", face, (7.38, 2.64), 0.05, INK, "gill", 0.24)
        h.letter(
            "EN57 - " + number + "   21,66 m",
            face,
            (0.45, 1.16),
            0.06,
            Paint((224, 224, 216)),
            "gill",
            0.9,
        )
    for x in (-8.6, -6.2, -3.8, -1.4, 1.0, 3.4, 5.8, 8.2):
        h.seam("top", [(x, -1.3), (x, 1.3)], wide=0.016, paint=ROOF.shaded(0.72))
    h.close()
    spans = (
        (BACK + 0.02, DOORS[0] - 0.8),
        (DOORS[0] + 0.8, DOORS[1] - 0.8),
        (DOORS[1] + 0.8, LUGGAGE[0] - 0.02),
        (LUGGAGE[1] + 0.02, 9.76),
    )
    ribs(t, spans)
    bars(t, WINDOWS)
    at_the_doors(t, DOORS)
    with t.fine(), each_side(t):
        t.box(
            (BACK + 0.02, 9.5), (HALF - 0.04, HALF + 0.012), (3.225, 3.25), ROOF.shaded(0.7), 0.004
        )
        for z in (1.5, 2.45, 2.95):
            for x in (LUGGAGE[0] - 0.02, LUGGAGE[1] - 0.02):
                t.box((x, x + 0.045), (HALF, HALF + 0.025), (z - 0.05, z + 0.05), INK, 0.006)
        t.box((8.06, 8.2), (HALF, HALF + 0.03), (1.98, 2.02), STEEL, 0.006)
        for x in (LUGGAGE[0] - 0.1, LUGGAGE[1] + 0.1):
            t.pipe(
                [(x, HALF, 1.3), (x, HALF + 0.06, 1.32), (x, HALF + 0.06, 2.12), (x, HALF, 2.14)],
                0.014,
                CREAM,
                8,
                0.03,
            )
    return h


def drum(t: Train, y: float) -> None:
    """One of the big lamps beside the coupler: a drum in the body's blue, a bright rim with its catches, the bowl, its bulb and the red
    lamp inside it."""
    at, z = END - 0.06, 1.66
    t.turned(
        (at, y, z),
        (99, y, z),
        [(-0.1, 0.27), (0.1, 0.265), (0.22, 0.24), (0.23, 0.215)],
        BLUE,
        28,
        caps=False,
    )
    t.turned(
        (at, y, z),
        (99, y, z),
        [(0.2, 0.215), (0.25, 0.212), (0.262, 0.2), (0.252, 0.176)],
        CREAM.shaded(1.02),
        28,
        caps=False,
    )
    t.turned(
        (at, y, z),
        (99, y, z),
        [(0.25, 0.178), (0.2, 0.15), (0.14, 0.09), (0.12, 0.0)],
        CHROME,
        24,
        caps=False,
    )
    t.ball((at + 0.19, y, z + 0.03), 0.035, LENS, 10)
    t.turned(
        (at + 0.17, y, z - 0.09),
        (99, y, z - 0.09),
        [(0.0, 0.05), (0.07, 0.05), (0.085, 0.03), (0.09, 0.0)],
        Paint((176, 26, 24), "glass"),
        14,
        caps=False,
    )
    with t.fine():
        for turn in (40, 140, 220, 320):
            u, v = 0.228 * math.cos(math.radians(turn)), 0.228 * math.sin(math.radians(turn))
            t.box(
                (at + 0.2, at + 0.262),
                (y + u - 0.012, y + u + 0.012),
                (z + v - 0.012, z + v + 0.012),
                IRON,
                0.003,
            )


def face(t: Train) -> None:
    """What is fixed to the front: its lamps, horns, wipers, rails, step plates, the coupler with its hoses and the ploughs."""
    for s in (-1, 1):
        drum(t, s * 0.88)
        wiper(t, (END - 0.05, s * 0.82, 3.1), (END - 0.02, s * 0.74, 2.62), (1, 0, 0.1))
        line = [
            (END, s * 0.345, 2.62), (END + 0.07, s * 0.345, 2.62), (END + 0.07, s * 0.345, 2.2), (END + 0.06, s * 1.0, 2.2), (END - 0.05, s * 1.27, 2.2),
            (END - 0.05, s * 1.29, 1.74), (END - 0.14, s * 1.25, 1.74),
        ]  # fmt: skip
        rail(t, line, CREAM, r=0.017, bend=0.05)
        horn(t, (END - 0.1, s * 0.11, 3.2), (1, 0, 0), 0.2, 0.062, IRON)
        t.box(
            (END - 0.14, END + 0.24), tuple(sorted((s * 0.34, s * 1.2))), (1.2, 1.23), RUST, 0.006
        )
        with t.fine():
            for y in (0.5, 1.0):
                t.box(
                    (END - 0.05, END + 0.18),
                    tuple(sorted((s * y, s * (y + 0.025)))),
                    (1.12, 1.2),
                    RUST,
                )
        blade = []
        for y, back in ((0.2, 0.0), (0.8, -0.05), (1.34, -0.2)):
            line = [(0.06, 0.16), (-0.02, 0.3), (-0.05, 0.46), (-0.02, 0.62)]
            shape = [(END + 0.06 + back + x, z) for x, z in line] + [
                (END + 0.035 + back + x, z) for x, z in line[::-1]
            ]
            blade.append([(x, s * y, z) for x, z in shape])
        t.loft(blade, PLOUGH)
        for y in (0.42, 1.05):
            t.box(
                (END - 0.2, END + 0.02), tuple(sorted((s * y, s * (y + 0.06)))), (0.4, 1.04), DARK
            )
    top = (3.87, 0.22)
    rings = [
        (END - 0.2, *top),
        (END - 0.45, 3.86, 0.215),
        (END - 0.75, 3.8, 0.17),
        (END - 1.05, 3.755, 0.1),
        (END - 1.2, 3.74, 0.05),
    ]
    t.loft(
        [
            [
                (x, r * math.cos(a), z + r * math.sin(a))
                for a in [math.tau * k / 24 for k in range(24)]
            ]
            for x, z, r in rings
        ],
        ROOF,
    )
    lamp = (END - 0.2, 0.0, top[0])
    t.turned(
        lamp,
        (99, 0, top[0]),
        [(0.0, 0.225), (0.03, 0.232), (0.05, 0.225), (0.045, 0.19)],
        ALLOY.shaded(0.9),
        28,
        caps=False,
    )
    t.turned(
        lamp,
        (99, 0, top[0]),
        [(0.04, 0.192), (0.0, 0.15), (-0.06, 0.08), (-0.07, 0.0)],
        CHROME,
        24,
        caps=False,
    )
    t.ball((END - 0.21, 0.0, top[0]), 0.04, LENS, 10)
    coupler(t)


def coupler(t: Train) -> None:
    """The Scharfenberg head on its shank: a plate with a cone and a socket, the hook between them, the roller over it and the hoses."""
    t.box((9.7, 10.75), (-0.09, 0.09), (0.94, 1.12), IRON, 0.02)
    t.box((10.62, 10.98), (-0.23, 0.23), (0.84, 1.24), IRON.shaded(1.25), 0.03)
    t.turned(
        (10.98, -0.1, 1.05),
        (99, -0.1, 1.05),
        [(0.0, 0.1), (0.03, 0.09), (0.1, 0.035), (0.1, 0.0)],
        IRON.shaded(1.6),
        18,
    )
    t.sheet(
        "front",
        circle(0.1, 1.05, 0.105, 20),
        (10.97, 10.992),
        IRON.shaded(1.6),
        [circle(0.1, 1.05, 0.08, 20)],
    )
    t.sheet("front", circle(0.1, 1.05, 0.08, 20), (10.9, 10.975), DARK)
    t.box((10.98, 11.05), (-0.03, 0.04), (0.98, 1.1), STEEL.shaded(0.8), 0.01)
    t.tube((10.72, -0.24, 1.34), (10.72, 0.24, 1.34), 0.06, RUBBER, 16)
    for s in (-1, 1):
        t.box((10.68, 10.8), tuple(sorted((s * 0.24, s * 0.275))), (0.96, 1.4), IRON, 0.01)
    with t.fine():
        for y, u in ((-0.3, -0.5), (0.3, 0.46)):
            t.pipe(
                curved(
                    [
                        (10.7, y, 1.1),
                        (10.82, y * 1.1, 0.8),
                        (10.72, y * 1.3, 0.56),
                        (10.48, u, 0.62),
                    ],
                    5,
                ),
                0.028,
                RUBBER,
                8,
                0.0,
            )
        for y in (-0.12, 0.12):
            t.pipe(
                curved(
                    [
                        (10.95, y, 0.86),
                        (11.02, y * 1.2, 0.7),
                        (10.9, y * 2.2, 0.55),
                        (10.6, y * 3.4, 0.6),
                    ],
                    5,
                ),
                0.022,
                RUBBER,
                8,
                0.0,
            )
    hoses(t, END, 0.96, 1, (-0.72, 0.72), 0.3)


def desk(t: Train, driven: bool) -> None:
    """The driver's room: the desk under the windows with its gauges and levers, a partition behind it, blue curtains, and the driver."""
    t.box((9.72, 10.16), (-1.24, 1.24), (1.94, 2.02), DESK, 0.02)
    t.box((9.8, 10.2), (-1.2, 1.2), (LEVEL, 1.94), WALLS.shaded(0.8))
    plate = [(9.66, 2.0), (9.7, 2.03), (10.06, 2.2), (10.06, 2.0)]
    t.sheet("side", plate, (-1.16, -0.2), DESK.shaded(1.2))
    with t.fine():
        for y in (-0.92, -0.74, -0.56):
            t.turned(
                (9.88, y, 2.115),
                (9.88 - 0.43, y, 2.115 + 0.9),
                [(0.0, 0.07), (0.012, 0.07), (0.014, 0.055)],
                CHROME,
                16,
                caps=False,
            )
            t.turned(
                (9.88, y, 2.115),
                (9.88 - 0.43, y, 2.115 + 0.9),
                [(0.004, 0.058), (0.005, 0.0)],
                Paint((20, 22, 24)),
                14,
                caps=False,
            )
        for k in range(8):
            t.box(
                (9.78 + 0.05 * (k % 2), 9.8 + 0.05 * (k % 2)),
                (-0.46 + 0.028 * k, -0.445 + 0.028 * k),
                (2.08, 2.14),
                Paint((214, 210, 196)),
            )
        t.tube((9.74, -0.36, 2.0), (9.7, -0.36, 2.2), 0.014, STEEL, 7)
        t.ball((9.7, -0.36, 2.21), 0.03, INK, 8)
        for a, b in SCREEN:
            for k in range(3):
                y0, y1 = a + (b - a) * k / 3, a + (b - a) * (k + 1) / 3
                drop = [
                    (y0, 3.12),
                    (y1, 3.12),
                    (y1, 2.98),
                    ((y0 + y1) / 2 + (y1 - y0) * 0.25, 2.9),
                    ((y0 + y1) / 2 - (y1 - y0) * 0.25, 2.9),
                    (y0, 2.98),
                ]
                t.sheet(
                    "front", drop, (END - 0.2, END - 0.195), CURTAIN.shaded(1.0 if k % 2 else 0.92)
                )
    t.box((8.8, 8.84), (-1.34, 1.34), (LEVEL, 3.38), WALLS.shaded(0.94))
    t.box((9.0, 9.4), (-0.98, -0.52), (1.56, 1.66), SEAT, 0.03)
    t.box((8.98, 9.08), (-0.98, -0.52), (1.66, 2.3), SEAT, 0.03)
    t.tube((9.2, -0.75, LEVEL), (9.2, -0.75, 1.56), 0.05, IRON, 10)
    if driven:
        with t.moved(9.22, -0.75, 1.67):
            person(
                t,
                Look(
                    Paint((52, 58, 78), "matte"),
                    "cap",
                    Paint((44, 50, 70), "matte"),
                    hair=BROWN_HAIR,
                ),
                hands=((0.44, -0.16, 0.42), (0.44, 0.2, 0.42)),
                gaze=-14,
            )


def under(t: Train) -> None:
    t.box((BACK + 0.05, 9.9), (-1.2, 1.2), (0.86, LOW + 0.02), DARK)
    with each_side(t):
        for a, b, low, tone in (
            (-4.8, -3.6, 0.5, 1.0),
            (-2.0, -1.68, 0.42, 1.2),
            (-0.84, 0.24, 0.36, 1.5),
            (0.48, 2.28, 0.44, 1.1),
            (2.6, 3.1, 0.5, 1.3),
        ):
            t.box((a, b), (0.7, 1.24), (low, 0.9), GEAR.shaded(tone), 0.03)
            with t.fine():
                for x in (a + 0.06, b - 0.1):
                    t.box((x, x + 0.04), (1.24, 1.255), (low + 0.06, 0.84), GEAR.shaded(tone * 0.8))
                t.box(
                    ((a + b) / 2 - 0.05, (a + b) / 2 + 0.05),
                    (1.24, 1.265),
                    (0.66, 0.69),
                    STEEL.shaded(0.7),
                    0.005,
                )
        steps(t, 9.35, HALF, (0.42, 0.68, 0.92), GEAR.shaded(1.4), 0.42, 0.2, 1.04)
        steps(t, 8.1, HALF, (0.5, 0.8), GEAR.shaded(1.4), 0.7, 0.22, 1.04)
        with t.fine():
            t.tube((-9.6, 1.28, 0.93), (9.2, 1.28, 0.93), 0.022, GEAR.shaded(1.3), 8)
            t.tube((-6.0, 1.2, 0.98), (6.0, 1.2, 0.98), 0.03, GEAR.shaded(0.8), 8)
    tank(t, (-5.6, -5.0), 0.8, (0.42, 0.88), GEAR, 0.12, 1)
    side = truck_frame((-1.35, 1.35), 0.96, 0.6, 0.36, 0.46)
    for x in (7.4, -7.7):
        bogie(t, x, (-1.35, 1.35), 0.47, side, GEAR.shaded(1.2), y=1.0, thick=0.12, box=0.15, coils=[(u, 0.44, 0.78, 0.1) for u in (-0.34, -0.1, 0.1, 0.34)],
              cylinders=[(0.74, 0.96, 1), (-0.74, 0.96, -1)])  # fmt: skip
        with each_side(t):
            for a in (-1.35, 1.35):
                for u in (-0.24, 0.24):
                    t.tube(
                        (x + a + u, 1.1, 0.5), (x + a + u, 1.1, 0.8), 0.055, GEAR.shaded(1.4), 10
                    )
                with t.fine():
                    t.box(
                        (x + a - 0.3, x + a + 0.3),
                        (1.06, 1.16),
                        (0.78, 0.82),
                        GEAR.shaded(1.3),
                        0.01,
                    )
    gangway(t, BACK, -1, 0.72, (1.05, 3.3), RUBBER, 0.5, 5)


def roof(t: Train) -> None:
    t.box((BACK + 0.05, 8.2), (-0.2, 0.2), (3.76, 3.83), ROOF.shaded(0.6), 0.01)
    for k in range(10):
        x = -9.6 + 1.95 * k
        for y in (-0.72, 0.72):
            roof_box(
                t, (x - 0.2, x + 0.2), (y - 0.12, y + 0.12), (3.66, 3.8), ROOF.shaded(0.9), 0.04
            )
    with t.fine():
        for x in (-9.0, -4.6, 0.2, 5.0):
            t.box((x, x + 0.5), (-0.24, 0.24), (3.82, 3.845), ROOF.shaded(0.75), 0.01)


def driving_car(number: str, driven: bool = False) -> Train:
    t = Train()
    shell(t, number)
    face(t)
    plan = [
        (BACK + 0.08, -1.325),
        (9.9, -1.325),
        (10.26, -1.0),
        (10.26, 1.0),
        (9.9, 1.325),
        (BACK + 0.08, 1.325),
    ]
    crew = [rect(CREW[0] - 0.02, CREW[1] + 0.02, 2.25, 3.08)] + [
        rect(a - 0.01, a + 0.23, 2.2, 3.06) for a in (7.79, 8.2)
    ]
    inside(t, plan, WINDOWS, DOORS, [rect(a - 0.02, b + 0.02, 2.25, 3.09) for a, b in SCREEN], crew)
    desk(t, driven)
    under(t)
    roof(t)
    return t


MOTOR_WINDOWS = ((0.29, 1.29), (1.85, 2.54), (5.26, 5.91), (6.5, 7.47), (8.04, 8.99))
MOTOR_DOORS = (-3.92, 3.92)


def motor_car() -> Train:
    t = Train()
    h = Hull(t)
    end = 9.75
    h.body(
        [-end + 2 * end * k / 12 for k in range(13)],
        section(HALF, LOW, 3.26, 3.78, 2.6, lean=0.03),
        BLUE,
        ends=(True, True),
    )
    h.layer(2.19, 3.24, CREAM)
    h.layer(3.24, 9.0, ROOF)
    openings(h, MOTOR_WINDOWS + tuple((-b, -a) for a, b in MOTOR_WINDOWS), MOTOR_DOORS)
    for face in ("left", "right"):
        for x in (-4.94, -2.9, 2.9, 4.94):
            h.letter("2", face, (x, 2.72), 0.22, INK, "narrow", 0.12)
        h.letter("EN57 - 1075s", face, (0.0, 1.16), 0.07, Paint((224, 224, 216)), "gill", 0.7)
    for k in range(9):
        x = -8.8 + 2.2 * k
        h.seam("top", [(x, -1.3), (x, 1.3)], wide=0.016, paint=ROOF.shaded(0.72))
    h.close()
    windows = MOTOR_WINDOWS + tuple((-b, -a) for a, b in MOTOR_WINDOWS)
    ribs(t, ((-end + 0.02, -4.72), (-3.12, 3.12), (4.72, end - 0.02)))
    bars(t, windows)
    at_the_doors(t, MOTOR_DOORS)
    with t.fine(), each_side(t):
        t.box(
            (-end + 0.02, end - 0.02),
            (HALF - 0.04, HALF + 0.012),
            (3.225, 3.25),
            ROOF.shaded(0.7),
            0.004,
        )
    inside(
        t,
        [(-end + 0.08, -1.325), (end - 0.08, -1.325), (end - 0.08, 1.325), (-end + 0.08, 1.325)],
        windows,
        MOTOR_DOORS,
    )
    t.box((-end + 0.05, end - 0.05), (-1.2, 1.2), (0.86, LOW + 0.02), DARK)
    t.box((-3.1, 3.1), (-1.18, 1.18), (0.36, 0.9), GEAR.shaded(1.3), 0.03)
    for s, face in ((1, "left"), (-1, "right")):
        for x in (-2.9, -1.4, 0.1, 1.6):
            louvre(
                t,
                face,
                s * 1.18,
                (x, x + 1.3),
                (0.44, 0.82),
                GEAR.shaded(1.7),
                13,
                upright=True,
                share=0.4,
                deep=0.02,
            )
    side = truck_frame((-1.45, 1.45), 1.0, 0.62, 0.38, 0.48)
    for x in (6.95, -6.95):
        bogie(
            t,
            x,
            (-1.45, 1.45),
            0.5,
            side,
            GEAR,
            y=1.0,
            thick=0.13,
            box=0.17,
            coils=[(u, 0.46, 0.84, 0.11) for u in (-0.38, -0.12, 0.12, 0.38)],
            cylinders=[(0.8, 1.0, 1), (-0.8, 1.0, -1)],
        )
    for way in (-1, 1):
        gangway(t, way * end, way, 0.72, (1.05, 3.3), RUBBER, 0.5, 5)
    on_the_motor(t, end)
    return t


def on_the_motor(t: Train, end: float) -> None:
    """The pantographs, one of them down, and what joins them along the roof."""
    red = Paint((196, 58, 46), "iron")
    diamond_pan(t, -6.95, 3.8, 1.55, red, 0.62, 0.95, 0.95)
    diamond_pan(t, 6.95, 3.8, 0.52, red, 0.62, 1.2, 0.95)
    t.box((-end + 0.05, end - 0.05), (-0.17, 0.17), (3.76, 3.81), ROOF.shaded(0.6), 0.01)
    with t.fine():
        for y in (-0.08, 0.0, 0.08):
            t.tube((-5.5, y, 3.93), (5.5, y, 3.93), 0.014, IRON.shaded(1.6), 6)
    insulators(
        t,
        [(x, 0.0) for x in (-5.2, -3.4, -1.6, 0.2, 2.0, 3.8, 5.3)],
        3.8,
        0.12,
        Paint((150, 58, 44), "gloss"),
    )
    for x in (1.1, 1.75):
        t.box((x, x + 0.42), (0.3, 0.72), (3.74, 3.98), red.as_("paint"), 0.03)
    for x in (-3.6, 3.6):
        for s in (-1, 1):
            t.loft(
                [
                    [
                        (x - 0.6, s * 0.56, 3.72),
                        (x + 0.6, s * 0.56, 3.72),
                        (x + 0.6, s * 0.98, 3.62),
                        (x - 0.6, s * 0.98, 3.62),
                    ],
                    [
                        (x - 0.6, s * 0.56, 3.78),
                        (x + 0.6, s * 0.56, 3.96),
                        (x + 0.6, s * 0.98, 3.92),
                        (x - 0.6, s * 0.98, 3.7),
                    ],
                ],
                ROOF.shaded(0.86),
            )
    for x in (-9.0, -2.0, -0.4, 2.8, 9.0):
        for y in (-0.72, 0.72):
            roof_box(
                t, (x - 0.2, x + 0.2), (y - 0.12, y + 0.12), (3.66, 3.8), ROOF.shaded(0.9), 0.04
            )


save_all(
    {
        "eng_en57": lambda: finish(driving_car("1075ra", True), "quick" in REST),
        "unit_en57_0": lambda: finish(motor_car(), "quick" in REST),
        "tail_en57": lambda: finish(trailing(driving_car("1075rb"), True), "quick" in REST),
    }
)
