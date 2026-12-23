"""British Rail's InterCity 125 of 1976: a power car, the Class 43 of 17.79 m (`eng_hst`), Mark 3 coaches of 23 m (`unit_hst_0`, seven or
eight in each train) and a power car again (`tail_hst`). After the old game's `PowerCar` and a photograph of coach 42087: dark grey over a white
line over yellow, a yellow nose round the dark windscreen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    BELLOWS,
    CHROME,
    DARK,
    GEAR,
    IRON,
    Hull,
    bogie,
    fan,
    finish,
    gangway,
    grab,
    horn,
    lamp,
    louvre,
    roof_box,
    save_all,
    section,
    steps,
    tank,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect, rounded

YELLOW = Paint((236, 196, 36))
GREY = Paint((64, 66, 72))
SKIRT = Paint((56, 56, 58))
PALE = Paint((206, 204, 196))
HALF, LOW, BACK = 1.37, 0.88, -8.72


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.12, 3.8, 2.7, hip=1.3, low=1.35, lean=0.03, n=12)
    x0 = 4.3
    h.body([BACK + (x0 - BACK) * k / 9 for k in range(10)], half, YELLOW, ends=(True, False))
    line = through(
        [
            (LOW, 8.72),
            (1.4, 8.86),
            (1.72, 8.76),
            (1.95, 8.35),
            (2.15, 7.75),
            (2.36, 7.1),
            (2.46, 6.8),
            (2.9, 6.3),
            (3.35, 5.72),
            (3.6, 5.32),
            (3.74, 4.9),
            (3.8, x0),
        ],
        4,
    )
    h.nose(
        x0, half, line, YELLOW, lambda z: 2.7 + 1.1 * max(0.0, min(1.0, (z - 1.9) / 1.2)), 30, 0.06
    )
    h.layer(LOW, 1.36, SKIRT, (BACK - 1, 4.7))
    h.layer(2.86, 2.93, WHITE, (BACK - 1, 4.7))
    h.layer(2.93, 9.0, GREY, (BACK - 1, 4.55))
    h.mark("side", rect(BACK - 0.1, BACK + 0.22, LOW, 4.0), PALE)
    h.mark("top", rect(BACK - 0.1, BACK + 0.22, -1.4, 1.4), PALE)
    glass = [
        (1.24, 2.5),
        (1.2, 3.0),
        (1.08, 3.46),
        (0.92, 3.62),
        (-0.92, 3.62),
        (-1.08, 3.46),
        (-1.2, 3.0),
        (-1.24, 2.5),
    ]
    h.mark(
        "front",
        [(u * 1.06, v + (0.06 if v > 3 else -0.05)) for u, v in glass],
        Paint((30, 30, 32)),
        1,
    )
    h.mark(
        "side",
        [(5.0, 2.45), (6.9, 2.45), (6.3, 2.95), (5.7, 3.42), (5.3, 3.62), (5.0, 3.62)],
        Paint((30, 30, 32)),
    )
    h.window(rounded(glass, 0.1, 3), 1, "front", frame=None, sink=0.01)
    h.window(
        rounded([(5.12, 2.54), (6.15, 2.54), (5.95, 2.98), (5.5, 3.34), (5.12, 3.36)], 0.06, 3),
        frame=None,
        sink=0.01,
    )
    h.window(rect(3.55, 3.86, 2.5, 3.2, 0.06, 3), wide=0.03)
    h.door((3.4, 4.02), (1.0, 3.35), out=HALF)
    h.mark("front", rect(-0.86, 0.86, 1.3, 1.62, 0.06, 3), DARK, 1, 0.05)
    h.mark("front", rect(-0.5, 0.5, 1.2, 3.2), BELLOWS, -1, 0.08)
    for y in (-0.68, 0.68):
        spot, _ = h.spot("front", y, 1.46, 1)
        for u, lens in ((0.0, None), (-0.24, Paint((186, 26, 24), "glass"))):
            lamp(
                t,
                (spot.x + 0.02, y * (1 + u), 1.46),
                (1, y * 0.2, 0),
                0.1,
                CHROME,
                lens or Paint((250, 244, 218), "glass"),
                deep=0.03,
                proud=0.02,
            )
        wiper(t, (6.85, y * 0.5, 2.5), (6.35, y * 0.55, 2.86), (0.7, 0, 0.7))
    h.seam("front", rect(-0.42, 0.42, 1.68, 1.98, 0.05, 3), 1, 0.014, closed=True)
    for face in ("left", "right"):
        h.letter("INTERCITY 125", face, (1.55, 3.12), 0.2, WHITE, "gill", 1.9, 0.004, False)
        h.letter("43 002", face, (4.6, 2.05), 0.16, Paint((40, 40, 44)), "gill", 0.55)
    for x in (-5.6, -2.9, -0.6, 2.4):
        h.seam("side", [(x, 1.36), (x, 2.86)], wide=0.012, paint=YELLOW.shaded(0.55))
        h.seam("top", [(x, -1.2), (x, 1.2)], wide=0.014, paint=GREY.shaded(0.55))
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        louvre(
            t,
            face,
            s * HALF,
            (-8.35, -5.75),
            (1.5, 2.72),
            SKIRT.shaded(1.25),
            26,
            upright=True,
            share=0.55,
            deep=0.02,
        )
        for k in range(6):
            a = -5.4 + 0.82 * k
            louvre(
                t,
                face,
                s * (HALF - 0.004),
                (a, a + 0.7),
                (2.97, 3.13),
                GREY,
                9,
                upright=True,
                share=0.4,
                deep=0.02,
            )
        for x in (3.3, 4.12):
            grab(t, x, s * HALF, (1.2, 2.3), CHROME)
        steps(t, 3.71, s * 1.33, (0.45, 0.72), GEAR, 0.6, 0.18, LOW)


def under(t: Train) -> None:
    t.box((BACK + 0.05, 7.4), (-1.15, 1.15), (0.7, LOW + 0.02), DARK)
    h = Hull(t)
    h.nose(
        5.9,
        [(1.2, 0.34), (1.27, 0.6), (1.31, 0.9)],
        through([(0.34, 8.3), (0.6, 8.55), (0.9, 8.74)], 0),
        YELLOW,
        2.7,
        26,
    )
    h.mark("front", rect(-0.26, 0.26, 0.56, 0.86, 0.05, 3), DARK, 1, 0.08)
    h.close()
    tank(t, (-1.9, 1.9), 1.22, (0.3, 0.86), SKIRT.shaded(0.9), 0.14, 4)
    with t.both_sides():
        t.box((2.1, 2.9), (0.7, 1.2), (0.36, 0.86), GEAR, 0.03)
        t.box((-2.9, -2.1), (0.7, 1.2), (0.36, 0.86), GEAR, 0.03)
    side = truck_frame((-1.3, 1.3), 0.94, 0.58, 0.36, 0.5)
    for x in (5.15, -5.15):
        bogie(
            t,
            x,
            (-1.3, 1.3),
            0.51,
            side,
            GEAR,
            y=1.0,
            thick=0.12,
            box=0.16,
            coils=[(u, 0.42, 0.84, 0.13) for u in (-0.36, 0.0, 0.36)],
            cylinders=[(0.86, 0.96, 1), (-0.86, 0.96, -1)],
        )
    gangway(t, BACK, -1, 0.5, (1.1, 3.3), BELLOWS, 0.3, 4)
    for y in (-0.87, 0.87):
        t.buffer(BACK, y, 1.06, -1, IRON, 0.32, 0.2)


def roof(t: Train) -> None:
    roof_box(t, (-8.3, -5.3), (-0.92, 0.92), (3.72, 3.88), GREY.shaded(1.12), 0.06)
    fan(t, -6.8, 0, 3.87, 0.72, GREY.shaded(0.75), 0.1, 10, 5)
    roof_box(t, (-4.7, -0.9), (-0.7, 0.7), (3.74, 3.84), GREY.shaded(1.05), 0.05)
    for y in (-0.22, 0.22):
        t.turned(
            (-2.1, y, 3.8),
            (-2.1, y, 9),
            [(0, 0.13), (0.16, 0.13), (0.16, 0.09), (0.03, 0.09), (0.03, 0)],
            IRON,
            16,
            caps=False,
        )
    for y, way in ((-0.3, 1), (0.3, 1)):
        horn(t, (2.9, y, 3.9), (way, 0, 0), 0.4, 0.07, IRON)
        t.box((2.86, 2.94), (y - 0.04, y + 0.04), (3.76, 3.9), IRON)


def power_car() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return t


RED = Paint((190, 34, 44))


def coach() -> Train:
    t = Train()
    h = Hull(t)
    end = 11.27
    half = section(HALF, 0.98, 3.12, 3.82, 2.7, hip=1.31, low=1.4, lean=0.03, n=12)
    h.body([-end + 2 * end * k / 12 for k in range(13)], half, GREY, ends=(True, True))
    h.layer(0.98, 1.24, SKIRT)
    h.layer(1.24, 1.86, PALE)
    h.layer(1.86, 1.93, WHITE)
    h.layer(1.93, 2.0, RED)
    for k in range(8):
        middle = -8.0 + 2.12 * k
        h.window(rect(middle - 0.76, middle + 0.76, 2.1, 2.78, 0.1, 4), wide=0.035)
    h.window(
        rect(8.42, 8.86, 2.14, 2.74, 0.08, 3), wide=0.03, glass=Paint((150, 158, 162), "glass")
    )
    for s in (-1, 1):
        a, b = sorted((s * 10.0, s * 10.68))
        h.door((a, b), (1.02, 3.0), out=HALF)
        h.window(rect(a + 0.12, b - 0.12, 2.08, 2.78, 0.07, 3), wide=0.03)
        h.mark("front", rect(-0.5, 0.5, 1.2, 3.2), BELLOWS, s, 0.08)
        h.mark("side", rect(*sorted((s * (end - 0.14), s * (end + 0.1))), 0.9, 4.0), SKIRT)
    for k in range(9):
        y = -0.8 + 0.2 * k
        h.seam("top", [(-11.0, y), (11.0, y)], wide=0.022, paint=GREY.shaded(0.72))
    for face in ("left", "right"):
        h.letter("42087", face, (-9.4, 1.55), 0.13, SKIRT, "gill", 0.5)
        h.letter("2", face, (9.55, 2.4), 0.2, WHITE, "gill", 0.12)
    h.close()
    t.box((-end + 0.05, end - 0.05), (-1.15, 1.15), (0.78, 1.02), DARK)
    ring = [(1.2, 0.98), (1.24, 0.6), (1.1, 0.34), (-1.1, 0.34), (-1.24, 0.6), (-1.2, 0.98)]
    t.loft([[(x, y, z) for y, z in ring] for x in (-5.9, 5.9)], SKIRT.shaded(1.15))
    with t.both_sides(), t.fine():
        for k in range(8):
            x = -5.2 + 1.48 * k
            t.box((x, x + 0.018), (1.2, 1.246), (0.42, 0.96), DARK)
        for x in (-4.4, -1.4, 3.1):
            t.box((x, x + 0.5), (1.22, 1.25), (0.6, 0.72), IRON)
    side = truck_frame((-1.3, 1.3), 0.86, 0.52, 0.34, 0.52)
    for x in (8.0, -8.0):
        bogie(
            t,
            x,
            (-1.3, 1.3),
            0.457,
            side,
            GEAR.shaded(1.3),
            y=1.0,
            thick=0.13,
            box=0.15,
            coils=[(u, 0.4, 0.78, 0.13) for u in (-0.3, 0.3)],
            plates=[[(-0.8, 0.86), (0.8, 0.86), (0.62, 0.66), (-0.62, 0.66)]],
        )
    for s in (-1, 1):
        gangway(t, s * end, s, 0.5, (1.1, 3.3), BELLOWS, 0.23, 4)
        for y in (-1, 1):
            steps(t, s * 10.34, y * 1.33, (0.45, 0.72), GEAR, 0.6, 0.18, 1.0)
            with t.fine():
                grab(t, s * 9.9, y * HALF, (1.3, 2.3), CHROME)
    return t


save_all(
    {
        "eng_hst": lambda: finish(power_car(), "quick" in REST),
        "unit_hst_0": lambda: finish(coach(), "quick" in REST),
        "tail_hst": lambda: finish(trailing(power_car()), "quick" in REST),
    }
)
