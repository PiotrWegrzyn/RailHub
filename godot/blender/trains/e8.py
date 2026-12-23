"""EMD's E8 of 1949 in the Santa Fe's Warbonnet, 21.4 m long. After the old game's `E8` for its paint and lettering, with every place
from EMD's own drawing.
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
    bulldog,
    fan,
    finish,
    gangway,
    grab,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    roof_box,
    section,
    stack,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, WHITE, Paint, Train, circle, rect, rounded

SIDE = Paint((172, 186, 200), "metal")
ROOF = Paint((132, 138, 146))
RED = Paint((196, 32, 34))
GOLD = Paint((242, 190, 66))
LINE = Paint((26, 26, 30))
TRUCK = Paint((128, 126, 124))
HALF, LOW, BACK = 1.51, 1.24, -10.19


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.7, 4.22, 2.4)
    h.body([BACK, *(BACK + 1.85 * k for k in range(1, 10)), 7.9], half, SIDE, ends=(True, False))
    brow = through(
        [
            (LOW, 8.8),
            (3.4, 8.95),
            (3.63, 9.02),
            (3.99, 8.84),
            (4.1, 8.72),
            (4.17, 8.5),
            (4.22, 7.9),
        ],
        3,
    )
    h.nose(7.9, half, brow, RED, 3.4, 26)
    bulldog(h, 10.56, RED, HALF, LOW)
    h.layer(3.86, 9.0, ROOF, (-99, 7.9))
    sweep = [(4.6, 3.0), (4.35, 3.3), (3.9, 3.6), (3.4, 3.86), (3.4, 4.3), (12, 4.3), (12, 3.0)]
    for grow, paint in ((0.09, GOLD), (0.045, LINE), (0.0, RED)):
        h.mark(
            "side",
            rounded(
                [
                    (2.35 - grow, 1.78 - grow),
                    (12, 1.78 - grow),
                    (12, 3.0 + grow),
                    (2.35 - grow, 3.0 + grow),
                ],
                (0.6, 0, 0, 0.6),
                8,
            ),
            paint,
        )
        h.mark("side", [(u - grow, v) for u, v in sweep], paint)
        curve = [
            (3.4 - grow, -1.6),
            (3.4 - grow, -1.2),
            (2.9 - grow, -0.7),
            (2.75 - grow, 0),
            (2.9 - grow, 0.7),
            (3.4 - grow, 1.2),
            (3.4 - grow, 1.6),
        ]
        h.mark("top", [*curve, (9.0, 1.6), (9.0, -1.6)], paint)
    h.layer(LOW, 1.66, RED)
    h.layer(1.66, 1.73, GOLD, (-99, 9.2))
    h.mark("side", rect(-9.95, 4.45, 2.98, 3.62), STEEL.shaded(0.62))
    for x in (6.08, 1.69, -1.73, -6.07):
        h.mark("side", circle(x, 2.5, 0.27, 20), STEEL)
        h.mark("side", circle(x, 2.5, 0.2, 20), Paint((50, 64, 80), "glass"), 0, 0.03, LINE)
    h.window([(7.58, 3.12), (8.1, 3.12), (8.1, 3.64), (7.58, 3.64)], wide=0.035)
    h.window([(8.18, 3.12), (8.55, 3.12), (8.34, 3.64), (8.18, 3.64)], wide=0.035)
    h.window(rect(6.72, 7.19, 3.09, 3.54, 0.05, 3), wide=0.03)
    h.door((6.6, 7.31), (LOW + 0.02, 3.68), out=HALF)
    h.door((-0.37, 0.33), (1.3, 2.94), out=HALF)
    for s in (-1, 1):
        a, b = sorted((s * 0.06, s * 1.22))
        glass = (
            [(a, 3.54), (b, 3.42), (b, 3.94), (a, 4.02)]
            if s > 0
            else [(a, 3.42), (b, 3.54), (b, 4.02), (a, 3.94)]
        )
        h.window(glass, 1, "front", wide=0.04, only=0)
    h.mark("top", [(8.9, -0.09), (10.7, -0.07), (10.7, 0.07), (8.9, 0.09)], GOLD)
    h.mark("front", rect(-0.09, 0.09, 2.9, 3.6), GOLD, 1)
    band = [(1.05 * c, 2.12 + 0.2 * s) for c, s in circle(0, 0, 1, 28)]
    h.mark("front", [(1.06 * u, 2.12 + (v - 2.12) * 1.28) for u, v in band], LINE, 1)
    h.mark("front", band, GOLD, 1)
    h.letter("SANTA FE", "front", (0, 2.12), 0.17, LINE, "block", 1.1)
    for x in (5.17, 4.5, 2.38, -2.43, -4.5, -6.55, -8.06):
        h.seam("side", [(x, LOW), (x, 2.96)], wide=0.012)
    h.seam("side", [(BACK, 2.07), (1.6, 2.07)], wide=0.01, paint=STEEL.shaded(0.6))
    h.letter("SANTA FE", "right", (0.98, 2.28), 0.2, LINE, "block", 1.15)
    h.letter("SANTA FE", "left", (0.98, 2.28), 0.2, LINE, "block", 1.15)
    for y in (-1, 1):
        h.board("side", (9.8, 2.5), y, (0.62, 0.32), "83", WHITE, LINE)
    for z, r in ((3.13, 0.2), (2.5, 0.14)):
        spot, _ = h.spot("front", 0.0, z, 1)
        lamp(t, spot + type(spot)((-0.03, 0, 0)), (1, 0, 0.03), r, CHROME, deep=0.2, proud=0.09)
    h.mark("front", rect(-0.62, 0.62, 1.35, 3.0), LINE, -1, 0.1)
    for x in (9.05, -9.3):
        h.seam("top", [(x - 0.6, -1.0), (x - 0.6, 1.0)], wide=0.012)
    h.close()
    for y in (-1, 1):
        face = "left" if y > 0 else "right"
        louvre(t, face, y * HALF, (-9.92, 4.42), (3.0, 3.6), STEEL, 5, share=0.62, deep=0.025)
        with t.fine():
            for k in range(12):
                x = -9.92 + k * 1.303
                t.box((x, x + 0.04), sorted((y * HALF, y * (HALF + 0.03))), (2.98, 3.62), STEEL)
        for x in (6.52, 7.39):
            grab(t, x, y * HALF, (1.45, 2.9), STEEL)
        for x in (-0.46, 0.42):
            grab(t, x, y * HALF, (1.45, 2.6), STEEL)
        steps(t, 6.96, y * 1.5, (0.55, 0.83, 1.1), GEAR, 0.62, 0.16, 1.25)
        steps(t, -9.8, y * 1.5, (0.52, 0.83, 1.1), GEAR, 0.5, 0.16, 1.25)
        wiper(t, (8.98, y * 0.55, 3.55), (8.9, y * 0.75, 3.85), (1, 0, 0.3))


def under(t: Train) -> None:
    t.box((BACK, 9.6), (-1.36, 1.36), (1.0, LOW + 0.02), DARK)
    h = Hull(t)
    apron = [(1.44, z) for z in (0.16, 0.5, 0.8, 1.05, 1.24)]
    h.nose(
        9.1,
        apron,
        through([(0.16, 11.0), (0.7, 10.93), (1.24, 10.72)], 0),
        Paint((150, 156, 162)),
        2.6,
        22,
    )
    h.mark("front", rect(-0.42, 0.42, 0.62, 1.12, 0.06, 3), DARK, 1, 0.12)
    h.close()
    t.box((10.3, 10.88), (-0.42, 0.42), (1.2, 1.3), Paint((150, 156, 162)), 0.02)
    knuckle(t, 10.6, 0.87, 1)
    hoses(t, 10.85, 0.6, 1, (-0.62, 0.62), 0.3)
    knuckle(t, BACK - 0.1, 0.87, -1)
    hoses(t, BACK - 0.1, 0.9, -1, (-0.5, 0.5, 0.65), 0.4)
    gangway(t, BACK, -1, 0.55, (1.2, 3.75), RUBBER, 0.42, 4)
    tank(t, (-2.5, 2.46), 1.4, (0.29, 1.02), GEAR.shaded(1.3), 0.16, 3)
    with t.both_sides():
        for x in (2.68, -2.7):
            t.turned(
                (x - 0.17, 1.15, 0.72),
                (x + 1, 1.15, 0.72),
                [(0, 0.05), (0.03, 0.2), (0.31, 0.2), (0.34, 0.05)],
                GEAR.shaded(1.5),
                14,
            )
    side = truck_frame((-2.15, 0, 2.15), 1.0, 0.6, 0.34, 0.86, 0.24)
    for x in (6.57, -6.57):
        bogie(t, x, (-2.15, 0.0, 2.15), 0.457, side, TRUCK, y=1.0, thick=0.14, box=0.17,
              coils=[(u, 0.34, 0.78, 0.13) for u in (-1.24, -0.92, 0.92, 1.24)],
              plates=[[(-1.75, 0.94), (1.75, 0.94), (1.6, 0.8), (-1.6, 0.8)]],
              cylinders=[(2.55, 0.98, 1), (-2.55, 0.98, -1), (0.55, 1.02, 1)])  # fmt: skip


def roof(t: Train) -> None:
    for a, b in ((6.43, 3.45), (-3.49, -6.44)):
        roof_box(
            t, (min(a, b), max(a, b)), (-0.62, 0.62), (4.14, 4.36), RED if a > 0 else ROOF, 0.1
        )
    roof_box(t, (-3.45, 3.4), (-0.75, 0.75), (4.1, 4.27), ROOF, 0.08)
    for x in (2.75, 1.85, 0.0, -1.9, -2.85):
        fan(t, x, 0, 4.26, 0.42, ROOF, 0.1)
    for x in (0.95, -0.95):
        stack(t, x, 0, 4.24, 0.2, 0.16, GEAR, 0.36)
    roof_box(t, (-9.48, -7.27), (-0.7, 0.7), (4.12, 4.3), ROOF, 0.1)
    stack(t, -9.07, 0.0, 4.28, 0.16, 0.13, GEAR)
    for y, way, long in ((-0.55, 1, 0.5), (-0.38, 1, 0.42), (0.5, 1, 0.5), (0.34, -1, 0.42)):
        horn(t, (7.3, y, 4.32), (way, 0, 0), long, 0.075)
        t.box((7.28, 7.36), (y - 0.03, y + 0.03), (4.15, 4.32), IRON)


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_e8")
