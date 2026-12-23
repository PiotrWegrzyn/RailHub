"""Pafawag's EN57 of 1961, as EN57-1075 of the ridged series, which ran from Nowy Sacz, 64.97 m in three cars: the driving car ra
(`eng_en57`), the motor car s under both pantographs (`unit_en57_0`) and the driving car rb (`tail_en57`). After the old game's
`EN57Cab` and `EN57Motor` for their paint, doors, windows and lamps.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    GEAR,
    IRON,
    RUBBER,
    Hull,
    bogie,
    diamond_pan,
    finish,
    flutes,
    gangway,
    grab,
    horn,
    hoses,
    insulators,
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
from train_kit import REST, STEEL, WHITE, Paint, Train, rect

BLUE = Paint((48, 66, 134))
CREAM = Paint((255, 236, 148))
ROOF = Paint((142, 120, 100))
PLOUGH = Paint((66, 60, 56))
HALF, LOW, BACK, END = 1.43, 1.02, -10.55, 10.4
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


def openings(h: Hull, windows: tuple, doors: tuple[float, ...]) -> None:
    """The passengers' windows, their top lights that tilt, and the doors of two leaves."""
    for a, b in windows:
        h.window(rect(a, b, 2.3, 3.04, 0.07, 3), wide=0.035)
        h.seam("side", [(a, 2.76), (b, 2.76)], wide=0.022, paint=STEEL)
        h.seam("side", [((a + b) / 2, 2.76), ((a + b) / 2, 3.03)], wide=0.022, paint=STEEL)
    for middle in doors:
        h.mark("side", rect(middle - 0.67, middle + 0.67, 1.1, 3.2), CREAM.shaded(0.97))
        h.door((middle - 0.67, middle + 0.67), (1.1, 3.2), leaves=2, handle=None, wide=0.02)
        for a in (-0.5, 0.2):
            h.window(rect(middle + a, middle + a + 0.3, 2.2, 3.04, 0.1, 4), wide=0.025)


def shell(t: Train, number: str) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.26, 3.78, 2.6, lean=0.03)
    front = through(
        [
            (LOW, END),
            (2.2, END),
            (3.1, END - 0.1),
            (3.35, END - 0.16),
            (3.6, END - 0.34),
            (3.72, END - 0.58),
            (3.78, END - 1.0),
        ]
    )
    x0 = END - 1.0
    h.body([BACK + (x0 - BACK) * k / 11 for k in range(12)], half, BLUE, ends=(True, False))
    h.nose(x0, half, front, BLUE, 4.6, 26)
    h.layer(2.17, 3.24, CREAM)
    h.layer(3.24, 9.0, ROOF)
    openings(h, WINDOWS, DOORS)
    h.door((7.6, 8.62), (1.1, 3.16), leaves=2, out=HALF)
    for a in (7.76, 8.24):
        h.window(rect(a, a + 0.22, 2.3, 3.04, 0.05, 3), wide=0.022)
    h.window(rect(9.02, 9.7, 2.29, 3.04, 0.07, 3), wide=0.035)
    for a, b in ((-1.2, -0.44), (-0.28, 0.28), (0.44, 1.2)):
        h.window(rect(a, b, 2.27, 3.04, 0.07, 3), 1, "front", wide=0.04)
    h.mark("front", rect(-0.62, 0.62, 3.1, 3.27, 0.03, 2), RUBBER, 1)
    h.letter("NOWY SACZ", "front", (0, 3.185), 0.1, WHITE, "narrow", 0.86)
    h.letter(number, "front", (0, 1.92), 0.12, CREAM, "gill", 0.8)
    h.mark("front", rect(-0.5, 0.5, 1.12, 3.16), DARK, -1, 0.08)
    for face in ("left", "right"):
        turn = 1 if face == "right" else -1
        for x in (-3.68, 2.98, 4.88):
            h.letter("2", face, (x, 2.72), 0.2, BLUE, "gill", 0.13)
        h.letter("PKP", face, (4.98 + 0.0 * turn, 3.0), 0.08, BLUE, "gill", 0.2)
    for x in (-8.6, -6.2, -3.8, -1.4, 1.0, 3.4, 5.8, 8.2):
        h.seam("top", [(x, -1.3), (x, 1.3)], wide=0.016, paint=ROOF.shaded(0.72))
    for y in (-0.88, 0.88):
        spot, _ = h.spot("front", y, 1.56, 1)
        lamp(t, spot, (1, 0, 0), 0.13, CREAM, deep=0.22, proud=0.12)
        spot, _ = h.spot("front", y * 0.62, 1.56, 1)
        lamp(t, spot, (1, 0, 0), 0.07, BLUE, Paint((176, 26, 24), "glass"), deep=0.1, proud=0.05)
        wiper(t, (END - 0.02, y, 2.24), (END - 0.06, y * 0.85, 2.65), (1, 0, 0.1))
    h.close()
    spans = (
        (BACK + 0.05, DOORS[0] - 0.75),
        (DOORS[0] + 0.75, DOORS[1] - 0.75),
        (DOORS[1] + 0.75, 7.55),
        (8.68, 9.3),
    )
    for s in (-1, 1):
        flutes(t, s, HALF, spans, (1.12, 2.1), 9, BLUE.shaded(1.12), 0.012)
        for x in (DOORS[0] - 0.74, DOORS[0] + 0.74, DOORS[1] - 0.74, DOORS[1] + 0.74, 7.52, 8.7):
            grab(t, x, s * HALF, (1.3, 2.1), CREAM)


def under(t: Train) -> None:
    t.box((BACK + 0.05, 9.9), (-1.2, 1.2), (0.86, LOW + 0.02), DARK)
    with t.both_sides():
        for a, b, low, tone in (
            (-4.8, -3.6, 0.5, 1.0),
            (-2.76, -1.68, 0.42, 1.2),
            (-0.84, 0.24, 0.36, 1.5),
            (0.48, 2.28, 0.44, 1.1),
            (2.6, 4.2, 0.5, 1.3),
        ):
            t.box((a, b), (0.7, 1.24), (low, 0.9), GEAR.shaded(tone), 0.03)
        for middle in DOORS:
            steps(t, middle, 1.42, (0.55, 0.85), GEAR.shaded(1.3), 1.4, 0.22, 1.04)
        steps(t, 9.35, 1.42, (0.5, 0.8), GEAR.shaded(1.3), 0.5, 0.2, 1.04)
    tank(t, (-5.6, -5.0), 0.8, (0.42, 0.88), GEAR, 0.12, 1)
    side = truck_frame((-1.35, 1.35), 0.96, 0.6, 0.36, 0.46)
    for x in (7.4, -7.7):
        bogie(t, x, (-1.35, 1.35), 0.47, side, GEAR, y=1.0, thick=0.12, box=0.15, coils=[(u, 0.44, 0.78, 0.1) for u in (-0.34, -0.1, 0.1, 0.34)],
              cylinders=[(0.74, 0.96, 1), (-0.74, 0.96, -1)])  # fmt: skip
    t.box((9.9, 10.85), (-0.1, 0.1), (0.94, 1.12), IRON, 0.02)
    t.box((10.8, 11.05), (-0.2, 0.2), (0.86, 1.22), IRON.shaded(1.3), 0.04)
    t.turned(
        (11.05, -0.05, 1.04), (12, -0.05, 1.04), [(0, 0.1), (0.03, 0.07), (0.03, 0)], STEEL, 14
    )
    hoses(t, END, 1.0, 1, (-0.6, 0.6), 0.36)
    plough = Hull(t)
    plough.grid(
        [
            [(END - 0.12, -1.3, v), (END + 0.05 + reach, 0, v), (END - 0.12, 1.3, v)]
            for v, reach in ((0.2, 0.3), (0.45, 0.16), (0.86, 0.0))
        ],
        PLOUGH,
        (8, 0, 0.5),
    )
    plough.close()
    gangway(t, BACK, -1, 0.72, (1.05, 3.3), RUBBER, 0.5, 5)


def roof(t: Train) -> None:
    t.box((BACK + 0.05, 8.2), (-0.2, 0.2), (3.76, 3.83), ROOF.shaded(0.6), 0.01)
    for k in range(10):
        x = -9.6 + 1.95 * k
        for y in (-0.72, 0.72):
            roof_box(
                t, (x - 0.2, x + 0.2), (y - 0.12, y + 0.12), (3.66, 3.8), ROOF.shaded(0.9), 0.04
            )
    lamp(t, (9.62, 0, 3.82), (1, 0, 0), 0.15, ROOF.shaded(1.2), deep=0.35, proud=0.04)
    for y, long in ((-0.42, 0.5), (0.42, 0.42)):
        horn(t, (9.05, y, 3.86), (1, 0, 0), long, 0.075, CHROME)
        t.box((9.0, 9.1), (y - 0.04, y + 0.04), (3.68, 3.86), IRON)


def driving_car(number: str) -> Train:
    t = Train()
    shell(t, number)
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
    h.layer(2.17, 3.24, CREAM)
    h.layer(3.24, 9.0, ROOF)
    openings(h, MOTOR_WINDOWS + tuple((-b, -a) for a, b in MOTOR_WINDOWS), MOTOR_DOORS)
    for face in ("left", "right"):
        for x in (-4.88, -2.92, 2.92, 4.88):
            h.letter("2", face, (x, 2.72), 0.2, BLUE, "gill", 0.13)
        h.letter("EN57-1075s", face, (0.0, 1.62), 0.16, CREAM, "gill", 1.2, 0.017)
    for k in range(9):
        x = -8.8 + 2.2 * k
        h.seam("top", [(x, -1.3), (x, 1.3)], wide=0.016, paint=ROOF.shaded(0.72))
    h.close()
    spans = ((-end + 0.05, -4.66), (-3.18, 3.18), (4.66, end - 0.05))
    for s in (-1, 1):
        flutes(t, s, HALF, spans, (1.12, 2.1), 9, BLUE.shaded(1.12), 0.012)
        for x in (-4.66, -3.18, 3.18, 4.66):
            grab(t, x, s * HALF, (1.3, 2.1), CREAM)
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
        for middle in MOTOR_DOORS:
            steps(t, middle, s * 1.42, (0.55, 0.85), GEAR.shaded(1.3), 1.4, 0.22, 1.04)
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
        "eng_en57": lambda: finish(driving_car("EN57-1075ra"), "quick" in REST),
        "unit_en57_0": lambda: finish(motor_car(), "quick" in REST),
        "tail_en57": lambda: finish(trailing(driving_car("EN57-1075rb")), "quick" in REST),
    }
)
