"""Berlin's S-Bahn, the Reichsbahn's ET 167 of 1938: a motor car (`eng_et167`), trailers EB 167 (`unit_et167_0`) and at the other end
a motor car again (`tail_et167`); two of each are a half train of 71 m. The motor cars carry the pantograph those had that Poland ran under the wires
at Gdynia as its EW91. 17.73 m long. After the old game's `SBahn`: its paint, doors, windows, lamps and pantograph.
"""

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    GEAR,
    IRON,
    Hull,
    bogie,
    diamond_pan,
    finish,
    grab,
    hoses,
    lamp,
    rail,
    save_all,
    section,
    tank,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, WHITE, Paint, Train, rect

RED = Paint((180, 46, 46))
OCHRE = Paint((250, 212, 118))
LINE = Paint((26, 26, 30))
SILVER = Paint((184, 188, 186))
BOARD = Paint((74, 66, 56), "matte")
SHOE = Paint((176, 44, 38))
BAR = Paint((212, 204, 182))
BACK, FRONT, HALF = -8.62, 8.5, 1.5
DOORS = (6.35, 1.72, -2.91, -7.54)


def livery(h: Hull) -> None:
    h.layer(1.86, 1.93, LINE)
    h.layer(1.93, 2.97, OCHRE)
    h.layer(3.07, 3.11, LINE)
    h.layer(3.11, 9.0, SILVER)


def openings(t: Train, h: Hull, doors: tuple[float, ...]) -> None:
    """The doors with their big handles, a pair of windows between each two and the sign of the class beside them."""
    for middle in doors:
        h.door((middle - 0.6, middle + 0.6), (1.0, 2.97), leaves=2, handle=None, wide=0.018)
        for way in (-1, 1):
            a, b = sorted((middle + way * 0.14, middle + way * 0.45))
            h.window(rect(a, b, 2.02, 2.88, 0.05, 3), wide=0.02)
            for y in (-1, 1):
                rail(
                    t,
                    [(middle + way * 0.07, y * HALF, z) for z in (1.5, 1.5)][:1]
                    + [
                        (middle + way * 0.07, y * (HALF + 0.05), 1.5),
                        (middle + way * 0.07, y * (HALF + 0.05), 1.82),
                        (middle + way * 0.07, y * HALF, 1.82),
                    ],
                    STEEL,
                    r=0.016,
                    bend=0.03,
                )
    for front, back in itertools.pairwise(doors):
        a, b = back + 0.76, front - 0.76
        for k in range(2):
            u = a + k * ((b - a + 0.12) / 2)
            pane = (u, u + (b - a - 0.12) / 2)
            h.window(rect(*pane, 2.0, 2.9, 0.06, 3), wide=0.035)
            for y in (-1, 1):
                with t.fine():
                    t.box(pane, sorted((y * (HALF - 0.018), y * (HALF - 0.004))), (2.58, 2.61), BAR)
    for middle in doors:
        u = middle + (0.68 if middle != max(doors) else -0.68)
        h.lay("side", rect(u - 0.0, u + 0.13, 2.7, 2.84), WHITE)


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, 1.0, 3.1, 3.68, 2.3)
    h.body([BACK, *(BACK + k * 1.4 for k in range(1, 12)), 8.1], half, RED, ends=(True, False))
    lean = through(
        [
            (1.0, FRONT),
            (2.0, FRONT),
            (2.95, FRONT - 0.06),
            (3.25, FRONT - 0.16),
            (3.55, FRONT - 0.42),
            (3.68, 8.1),
        ]
    )
    h.nose(8.1, half, lean, RED, 2.6, 24)
    livery(h)
    openings(t, h, DOORS)
    h.window(rect(7.3, 7.85, 2.05, 2.88, 0.05, 3), wide=0.03)
    h.seam("side", rect(7.1, 7.98, 1.0, 2.97, 0.05, 2), wide=0.014, closed=True)
    for a, b in ((-1.2, -0.5), (-0.42, 0.42), (0.5, 1.2)):
        h.window(rect(a, b, 2.02, 2.86, 0.06, 3), 1, "front", wide=0.035)
    h.mark("front", rect(-0.5, 0.5, 2.96, 3.14, 0.03, 2), LINE, 1)
    h.mark(
        "front",
        [(-0.42, 1.0), (0.42, 1.0), (0.42, 1.18), (0.3, 1.3), (-0.3, 1.3), (-0.42, 1.18)],
        DARK,
        1,
        0.25,
        DARK,
    )
    for k in range(9):
        h.seam(
            "top",
            [(BACK + 1.0 + k * 1.75, -1.3), (BACK + 1.0 + k * 1.75, 1.3)],
            wide=0.02,
            paint=SILVER.shaded(0.72),
        )
    h.close()


def ends(t: Train) -> None:
    for y in (-0.86, 0.86):
        lamp(t, (FRONT - 0.035, y, 1.42), (1, y * 0.12, 0), 0.13, CHROME)
        lamp(
            t, (FRONT + 0.0, y * 0.62, 1.42), (1, 0, 0), 0.055, LINE, Paint((150, 26, 24), "glass")
        )
        grab(t, 8.0, y / 0.86 * 1.5, (1.25, 2.05), STEEL)
        wiper(t, (FRONT - 0.02, y * 0.9, 2.0), (FRONT - 0.05, y * 0.65, 2.45), (1, 0, 0))
    with t.fine():
        t.lettering("GDYNIA", "front", FRONT - 0.075, (0, 3.05), 0.1, WHITE, "narrow", 0.62)
    t.box((8.1, 8.62), (-0.09, 0.09), (0.98, 1.1), IRON, 0.01)
    t.box((8.6, 8.84), (-0.17, 0.17), (0.9, 1.2), GEAR, 0.03)
    t.turned((8.84, 0.03, 1.04), (9, 0.03, 1.04), [(0, 0.09), (0.02, 0.06), (0.02, 0)], STEEL, 14)
    hoses(t, 8.45, 0.98, 1, (-0.55, 0.55), 0.3)
    t.box((BACK - 0.2, BACK + 0.2), (-0.12, 0.12), (0.92, 1.12), IRON, 0.02)
    hoses(t, BACK, 1.0, -1, (-0.6, 0.6), 0.3)


def gear(t: Train) -> None:
    t.box((BACK + 0.1, 8.0), (-1.3, 1.3), (0.82, 1.02), DARK)
    with t.both_sides():
        t.box((BACK + 0.1, 7.95), (1.44, 1.6), (0.84, 0.9), BOARD, 0.01)
        with t.fine():
            for k in range(13):
                t.box(
                    (BACK + 0.5 + k * 1.25, BACK + 0.55 + k * 1.25), (1.3, 1.5), (0.78, 0.84), IRON
                )
        t.box((-1.9, 0.6), (0.75, 1.3), (0.42, 0.84), GEAR.shaded(1.25), 0.02)
        t.box((-3.1, -2.1), (0.8, 1.25), (0.5, 0.84), GEAR, 0.02)
        with t.fine():
            for k in range(12):
                t.box((-1.75 + 0.19 * k, -1.67 + 0.19 * k), (1.3, 1.32), (0.48, 0.78), DARK)
        t.turned(
            (1.0, 0.95, 0.62),
            (2.0, 0.95, 0.62),
            [(0, 0.05), (0.03, 0.17), (1.35, 0.17), (1.38, 0.05)],
            GEAR.shaded(1.5),
            16,
        )
        t.box((2.6, 3.5), (0.85, 1.25), (0.5, 0.84), GEAR.shaded(1.1), 0.02)
    frame = truck_frame((-1.25, 1.25), 0.86, 0.5, 0.36, 0.42)
    for x in (5.75, -5.9):
        bogie(
            t,
            x,
            (-1.25, 1.25),
            0.45,
            frame,
            GEAR,
            coils=[(-0.22, 0.42, 0.78, 0.1), (0.22, 0.42, 0.78, 0.1)],
            cylinders=[(0.62, 0.78, 1)],
        )
        with t.both_sides():
            t.box((x - 0.3, x + 0.3), (1.16, 1.42), (0.3, 0.36), SHOE, 0.01)
            for at in (-0.2, 0.2):
                t.box((x + at - 0.04, x + at + 0.04), (1.1, 1.2), (0.36, 0.56), SHOE, 0.01)
    tank(t, (3.7, 4.2), 0.6, (0.45, 0.84), GEAR, 0.08, 0)


def ventilators(t: Train) -> None:
    for k in range(7):
        x = -7.4 + k * 1.75
        for y in (-0.62, 0.62):
            t.turned(
                (x - 0.13, y, 3.63),
                (x + 1, y, 3.63),
                [(0, 0.03), (0.03, 0.08), (0.23, 0.08), (0.26, 0.03)],
                SILVER.shaded(0.85),
                10,
            )


def motor_car() -> Train:
    t = Train()
    shell(t)
    ends(t)
    gear(t)
    diamond_pan(t, 5.5, 3.66, 1.7, Paint((52, 54, 60), "iron"), 0.6, 0.85)
    ventilators(t)
    return t


def trailer() -> Train:
    t = Train()
    h = Hull(t)
    end = -BACK
    h.body(
        [-end + 2 * end * k / 12 for k in range(13)],
        section(HALF, 1.0, 3.1, 3.68, 2.3),
        RED,
        ends=(True, True),
    )
    livery(h)
    openings(t, h, (6.945, 2.315, -2.315, -6.945))
    for k in range(9):
        x = -end + 1.6 + k * 1.75
        h.seam("top", [(x, -1.3), (x, 1.3)], wide=0.02, paint=SILVER.shaded(0.72))
    h.close()
    t.box((-end + 0.1, end - 0.1), (-1.3, 1.3), (0.82, 1.02), DARK)
    with t.both_sides():
        t.box((-end + 0.1, end - 0.1), (1.44, 1.6), (0.84, 0.9), BOARD, 0.01)
        t.box((-3.4, -1.9), (0.75, 1.3), (0.46, 0.84), GEAR, 0.02)
        t.box((-1.6, -0.9), (0.8, 1.25), (0.5, 0.84), GEAR.shaded(1.2), 0.02)
        t.turned(
            (-0.5, 0.95, 0.6),
            (9, 0.95, 0.6),
            [(0, 0.05), (0.03, 0.18), (1.5, 0.18), (1.53, 0.05)],
            GEAR.shaded(1.5),
            16,
        )
        t.box((1.5, 3.2), (0.75, 1.3), (0.42, 0.84), GEAR.shaded(1.25), 0.02)
        with t.fine():
            for k in range(13):
                t.box(
                    (-end + 0.5 + k * 1.35, -end + 0.55 + k * 1.35), (1.3, 1.5), (0.78, 0.84), IRON
                )
            for x in (1.9, 2.35, 2.8):
                t.box((x, x + 0.014), (1.3, 1.306), (0.46, 0.8), DARK)
    frame = truck_frame((-1.25, 1.25), 0.86, 0.5, 0.36, 0.42)
    for x in (5.85, -5.85):
        bogie(
            t,
            x,
            (-1.25, 1.25),
            0.45,
            frame,
            GEAR,
            coils=[(-0.22, 0.42, 0.78, 0.1), (0.22, 0.42, 0.78, 0.1)],
            cylinders=[(0.62, 0.78, 1)],
        )
    for way in (-1, 1):
        t.box(
            sorted((way * (end - 0.2), way * (end + 0.2))), (-0.12, 0.12), (0.92, 1.12), IRON, 0.02
        )
        hoses(t, way * end, 1.0, way, (-0.6, 0.6), 0.3)
    ventilators(t)
    return t


save_all(
    {
        "eng_et167": lambda: finish(motor_car(), "quick" in REST),
        "unit_et167_0": lambda: finish(trailer(), "quick" in REST),
        "tail_et167": lambda: finish(trailing(motor_car()), "quick" in REST),
    }
)
