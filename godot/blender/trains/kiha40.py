"""The Japanese National Railways' KiHa 40 of 1977 in "tarako" vermilion, a railcar 21.3 m long with a cab at each end. After the old
game's `KiHa40`; its other paints there, cream and ribbons, are for later.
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
    RUBBER,
    Hull,
    bogie,
    finish,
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
from train_kit import REST, WHITE, Paint, Train, circle, rect

RED = Paint((250, 112, 80))
ROOF = Paint((118, 118, 118))
ALLOY = Paint((226, 230, 234))
HALF, LOW, END = 1.45, 1.0, 10.2
WINDOWS = (
    (-6.24, -5.32),
    (-4.84, -3.91),
    (-2.45, -1.52),
    (-1.04, -0.11),
    (0.37, 1.29),
    (1.77, 2.7),
    (3.18, 4.11),
    (4.59, 5.51),
)
SMALL = ((-3.43, -2.93), (5.99, 6.5))


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.28, 3.82, 2.7)
    x0 = END - 0.75
    h.body([-x0 + 2 * x0 * k / 11 for k in range(12)], half, RED)
    front = through(
        [
            (LOW, END),
            (3.2, END),
            (3.45, END - 0.04),
            (3.62, END - 0.14),
            (3.74, END - 0.32),
            (3.82, END - 0.75),
        ]
    )
    for way in (1, -1):
        h.nose(way * x0, half, lambda z, way=way: way * front(z), RED, 5.0, 28)
    h.mark("top", rect(-9.1, 9.1, -1.2, 1.2), ROOF)
    for a, b in WINDOWS + SMALL:
        h.mark("side", rect(a - 0.05, b + 0.05, 2.14, 3.16, 0.06, 3), ALLOY)
        h.mark(
            "side", rect(a, b, 2.19, 3.11, 0.04, 2), Paint((50, 64, 80), "glass"), 0, 0.02, RUBBER
        )
        h.seam("side", [(a, 2.68), (b, 2.68)], wide=0.03, paint=ALLOY)
    for way in (-1, 1):
        a, b = sorted((way * 7.27, way * 8.23))
        h.door((a, b), (0.92, 3.22), out=HALF, wide=0.018)
        h.window(rect(a + 0.22, b - 0.22, 2.41, 3.1, 0.06, 3), wide=0.028)
        a, b = sorted((way * 8.42, way * 8.86))
        h.door((a, b), (0.92, 3.22), out=HALF)
        h.window(rect(a + 0.09, b - 0.09, 2.44, 3.1, 0.05, 3), wide=0.024)
        a, b = sorted((way * 9.08, way * 9.5))
        h.window(rect(a, b, 2.4, 3.11, 0.06, 3), wide=0.03)
        h.mark("side", rect(*sorted((way * 7.1, way * 9.6)), 0.88, LOW + 0.02), RED)
        h.seam("front", rect(-0.4, 0.4, LOW + 0.02, 3.2, 0.04, 2), way, 0.018, closed=True)
        h.window(rect(-0.22, 0.22, 2.5, 3.08, 0.06, 3), way, "front", wide=0.03)
        for s in (-1, 1):
            a, b = sorted((s * 0.52, s * 1.42))
            h.mark("front", rect(a - 0.05, b + 0.05, 2.4, 3.16, 0.08, 3), ALLOY, way)
            h.window(rect(a, b, 2.45, 3.11, 0.06, 3), way, "front", frame=None)
            spot, _ = h.spot("front", s * 0.6, 3.42, way)
            lamp(t, spot, (way, 0, 0), 0.115, CHROME, deep=0.06, proud=0.03)
            spot, _ = h.spot("front", s * 1.05, 1.95, way)
            lamp(t, spot, (way, 0, 0), 0.075, CHROME, Paint((190, 26, 24), "glass"), deep=0.05)
            wiper(t, (way * END, s * 0.95, 2.4), (way * END, s * 0.8, 2.8), (way, 0, 0))
        t.box(
            sorted((way * (END - 0.12), way * (END + 0.02))), (-0.38, 0.38), (3.3, 3.58), RED, 0.03
        )
        with t.fine():
            face = "front" if way > 0 else "back"
            t.box(
                sorted((way * (END + 0.02), way * (END + 0.03))), (-0.33, 0.33), (3.34, 3.54), WHITE
            )
            t.lettering(
                "KARASUYAMA",
                face,
                way * (END + 0.032),
                (0, 3.44),
                0.08,
                Paint((40, 60, 120)),
                "narrow",
                0.56,
            )
        t.box(
            sorted((way * (END - 0.02), way * (END + 0.16))),
            (-0.5, 0.5),
            (1.02, 3.18),
            BELLOWS,
            0.05,
        )
        t.box(
            sorted((way * (END + 0.1), way * (END + 0.17))),
            (-0.36, 0.36),
            (1.12, 3.05),
            RED.shaded(0.9),
            0.02,
        )
    h.seam("side", [(-9.9, 1.55), (9.9, 1.55)], wide=0.01, paint=RED.shaded(0.6))
    for x in (-9.0, -6.7, -1.28, 3.0, 6.75):
        h.seam("side", [(x, LOW), (x, 2.1)], wide=0.01, paint=RED.shaded(0.6))
    for face in ("left", "right"):
        h.letter("KIHA 40 1008", face, (0.1, 1.85), 0.13, WHITE, "gill", 0.98)
        s = 1 if face == "left" else -1
        h.lay("side", circle(6.86, 2.6, 0.13, 18), WHITE, s, 0.003)
        h.lay("side", [(6.77, 2.52), (6.95, 2.52), (6.86, 2.7)], Paint((56, 110, 190)), s, 0.005)
    h.close()
    for s in (-1, 1):
        for x in (-8.32, -7.18, 7.18, 8.32, 8.94, -8.94):
            grab(t, x, s * HALF, (1.2, 2.2), CHROME)


def under(t: Train) -> None:
    t.box((-9.9, 9.9), (-1.25, 1.25), (0.84, LOW + 0.02), DARK)
    with t.both_sides():
        for a, b, low, tone in (
            (-4.4, -3.2, 0.46, 1.1),
            (-3.0, -0.9, 0.36, 1.5),
            (-0.6, 1.0, 0.32, 0.9),
            (1.3, 2.4, 0.44, 1.3),
            (2.6, 4.3, 0.5, 1.1),
        ):
            t.box((a, b), (0.6, 1.28), (low, 0.9), GEAR.shaded(tone), 0.03)
        louvre(
            t,
            "left",
            1.28,
            (-2.8, -1.1),
            (0.42, 0.84),
            GEAR.shaded(1.9),
            14,
            upright=True,
            share=0.4,
        )
        for way in (-1, 1):
            steps(t, way * 7.75, HALF - 0.02, (0.62,), GEAR.shaded(1.3), 0.9, 0.24, 0.9)
            steps(t, way * 8.64, HALF - 0.02, (0.5, 0.74), GEAR.shaded(1.3), 0.4, 0.2, 0.9)
    tank(t, (4.5, 5.0), 0.8, (0.4, 0.88), GEAR, 0.14, 1)
    side = truck_frame((-1.05, 1.05), 0.88, 0.56, 0.34, 0.42)
    for x in (7.2, -7.2):
        bogie(
            t,
            x,
            (-1.05, 1.05),
            0.43,
            side,
            GEAR.shaded(1.2),
            y=0.98,
            thick=0.11,
            box=0.14,
            coils=[(u, 0.4, 0.72, 0.1) for u in (-0.3, 0.3)],
        )
    for way in (-1, 1):
        knuckle(t, way * (END - 0.02), 0.88, way)
        hoses(t, way * (END - 0.02), 0.96, way, (-0.72, -0.58, 0.55, 0.7), 0.34)
        for y in (-1, 1):
            t.sheet(
                "front",
                [(y * 0.5, 0.95), (y * 1.1, 0.95), (y * 1.05, 0.18), (y * 0.66, 0.18)],
                sorted((way * 9.9, way * 9.86)),
                GEAR.shaded(1.2),
            )


def roof(t: Train) -> None:
    for k in range(6):
        x = -3.3 + 1.95 * k
        t.loft(
            [
                [
                    (x - 0.34, -0.42, 3.78),
                    (x + 0.34, -0.42, 3.78),
                    (x + 0.34, 0.42, 3.78),
                    (x - 0.34, 0.42, 3.78),
                ],
                [
                    (x - 0.42, -0.46, 3.94),
                    (x + 0.42, -0.46, 3.94),
                    (x + 0.42, 0.46, 3.94),
                    (x - 0.42, 0.46, 3.94),
                ],
                [
                    (x - 0.38, -0.42, 3.99),
                    (x + 0.38, -0.42, 3.99),
                    (x + 0.38, 0.42, 3.99),
                    (x - 0.38, 0.42, 3.99),
                ],
            ],
            ROOF.shaded(1.12),
        )
    roof_box(t, (-6.65, -4.45), (-0.66, 0.66), (3.76, 4.2), ROOF.shaded(1.22), 0.14)
    stack(t, 7.6, 0.55, 3.72, 0.22, 0.08, IRON)
    for way in (-1, 1):
        horn(t, (way * 8.5, -0.35, 3.9), (way, 0, 0), 0.36, 0.06, ROOF.shaded(1.3))
        t.box((way * 8.5 - 0.04, way * 8.5 + 0.04), (-0.4, -0.3), (3.78, 3.92), IRON)
        t.turned(
            (way * 8.9, 0.4, 3.76),
            (way * 8.9, 0.4, 9),
            [(0, 0.05), (0.05, 0.02), (0.5, 0.012), (0.5, 0)],
            WHITE,
            8,
        )


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_kiha40")
