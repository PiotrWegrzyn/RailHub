"""A driving car of Pafawag's EN57 of 1961, as EN57-1075 of the ridged series, which ran from Nowy Sacz: a third of its 64.97 m. After the
old game's `EN57Cab` for its paint, doors, windows and lamps.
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
    finish,
    flutes,
    gangway,
    grab,
    horn,
    hoses,
    lamp,
    roof_box,
    section,
    steps,
    tank,
    through,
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


def shell(t: Train) -> None:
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
    for a, b in WINDOWS:
        h.window(rect(a, b, 2.3, 3.04, 0.07, 3), wide=0.035)
        h.seam("side", [(a, 2.76), (b, 2.76)], wide=0.022, paint=STEEL)
        h.seam("side", [((a + b) / 2, 2.76), ((a + b) / 2, 3.03)], wide=0.022, paint=STEEL)
    for middle in DOORS:
        h.mark("side", rect(middle - 0.67, middle + 0.67, 1.1, 3.2), CREAM.shaded(0.97))
        h.door((middle - 0.67, middle + 0.67), (1.1, 3.2), leaves=2, handle=None, wide=0.02)
        for a in (-0.5, 0.2):
            h.window(rect(middle + a, middle + a + 0.3, 2.2, 3.04, 0.1, 4), wide=0.025)
    h.door((7.6, 8.62), (1.1, 3.16), leaves=2, out=HALF)
    for a in (7.76, 8.24):
        h.window(rect(a, a + 0.22, 2.3, 3.04, 0.05, 3), wide=0.022)
    h.window(rect(9.02, 9.7, 2.29, 3.04, 0.07, 3), wide=0.035)
    for a, b in ((-1.2, -0.44), (-0.28, 0.28), (0.44, 1.2)):
        h.window(rect(a, b, 2.27, 3.04, 0.07, 3), 1, "front", wide=0.04)
    h.mark("front", rect(-0.62, 0.62, 3.1, 3.27, 0.03, 2), RUBBER, 1)
    h.letter("NOWY SACZ", "front", (0, 3.185), 0.1, WHITE, "narrow", 0.86)
    h.letter("EN57-1075", "front", (0, 1.92), 0.12, CREAM, "gill", 0.72)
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


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_en57")
