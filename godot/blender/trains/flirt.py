"""An end car of Stadler's FLIRT as Koleje Mazowieckie run it round Warsaw, their ER75 of 2008, 20.4 m long. After the old game's `Flirt`:
white with a green band that comes down round the cab, yellow along its foot and on its doors, a white mask between long lamp clusters.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    BELLOWS,
    CHROME,
    DARK,
    GEAR,
    IRON,
    LENS,
    RUBBER,
    Hull,
    arm_pan,
    bogie,
    finish,
    gangway,
    louvre,
    roof_box,
    section,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, circle, rect, rounded

BODY = Paint((250, 250, 248), "gloss")
GREEN = Paint((112, 206, 66), "gloss")
YELLOW = Paint((255, 198, 44), "gloss")
PALE = Paint((196, 200, 206), "gloss")
ROOF = Paint((196, 200, 206))
SLASH = Paint((142, 146, 152))
RED = Paint((206, 40, 44))
HALF, LOW, BACK = 1.44, 0.56, -9.9
WINDOWS = (
    (-9.44, -7.84),
    (-7.54, -5.94),
    (-5.64, -4.05),
    (-2.25, -0.87),
    (-0.57, 0.8),
    (2.6, 3.81),
    (4.11, 5.31),
)
DOORS = (-3.15, 1.7)


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.0, 3.76, 2.5, hip=1.36, low=1.0, lean=0.05, n=12)
    x0 = 6.6
    h.body([BACK + (x0 - BACK) * k / 10 for k in range(11)], half, BODY, ends=(True, False))
    line = through(
        [
            (LOW, 9.5),
            (0.9, 9.72),
            (1.3, 9.82),
            (1.8, 9.78),
            (2.2, 9.62),
            (2.9, 9.2),
            (3.3, 8.82),
            (3.55, 8.36),
            (3.7, 7.7),
            (3.76, x0),
        ],
        4,
    )
    h.nose(x0, half, line, BODY, 2.9, 32, 0.07)
    h.layer(3.3, 9.0, ROOF, (-99, 7.9))
    h.layer(LOW, 1.12, YELLOW)
    h.layer(2.5, 3.24, GREEN, (-99, 7.0))
    h.mark(
        "side",
        [
            (6.9, 3.24),
            (6.9, 2.5),
            (7.05, 1.95),
            (7.5, 1.5),
            (8.6, 1.32),
            (9.9, 1.3),
            (9.9, 1.12),
            (10.2, 1.12),
            (10.2, 1.62),
            (9.2, 1.9),
            (8.75, 3.1),
            (8.4, 3.24),
        ],
        GREEN,
    )
    h.mark("front", rect(-1.5, 1.5, 1.12, 1.4), GREEN, 1)
    for s in (-1, 1):
        h.mark(
            "front",
            [(s * 0.62, 1.4), (s * 1.3, 1.4), (s * 1.3, 1.9), (s * 1.12, 2.3), (s * 0.8, 2.0)],
            PALE,
            1,
        )
    h.mark(
        "front",
        rounded(
            [(-1.12, 2.0), (1.12, 2.0), (1.06, 3.2), (0.88, 3.72), (-0.88, 3.72), (-1.06, 3.2)],
            0.14,
            4,
        ),
        PALE,
        1,
    )
    h.window(
        rounded(
            [(-0.98, 2.06), (0.98, 2.06), (0.98, 2.7), (0.86, 3.22), (-0.86, 3.22), (-0.98, 2.7)],
            0.16,
            4,
        ),
        1,
        "front",
        wide=0.05,
    )
    h.mark(
        "front",
        rounded([(-0.72, 3.3), (0.72, 3.3), (0.66, 3.56), (-0.66, 3.56)], 0.06, 3),
        RUBBER,
        1,
        0.01,
    )
    h.letter("WARSZAWA", "front", (0, 3.42), 0.15, Paint((255, 176, 40)), "narrow", 1.05, 0.016)
    for s in (-1, 1):
        lights = rounded(
            [(s * 0.62, 1.5), (s * 1.3, 1.58), (s * 1.26, 1.8), (s * 0.7, 1.72)], 0.05, 3
        )
        h.mark("front", lights, RUBBER, 1, 0.01)
        for u, lens in ((0.78, LENS), (0.98, LENS), (1.16, Paint((190, 26, 24), "glass"))):
            h.mark("front", circle(s * u, 1.655, 0.065, 12), CHROME, 1)
            h.mark("front", circle(s * u, 1.655, 0.05, 12), lens, 1)
        wiper(t, (9.68, s * 0.3, 2.04), (9.38, s * 0.55, 2.5), (0.9, 0, 0.4))
    h.letter("ER75-004", "front", (0, 1.7), 0.09, SLASH, "gill", 0.5)
    for a, b in WINDOWS:
        h.window(rect(a, b, 2.06, 2.98, 0.08, 4), wide=0.04)
    h.window(rect(6.98, 7.42, 1.92, 2.94, 0.08, 3), wide=0.035)
    h.window(rounded([(7.56, 1.98), (8.84, 1.98), (8.5, 2.88), (7.56, 2.9)], 0.08, 3), wide=0.04)
    for middle in DOORS:
        h.mark("side", rect(middle - 0.66, middle + 0.66, LOW + 0.06, 3.14, 0.05, 3), YELLOW)
        h.door((middle - 0.66, middle + 0.66), (LOW + 0.06, 3.14), leaves=2, handle=None, wide=0.02)
        for a in (-0.46, 0.14):
            h.window(rect(middle + a, middle + a + 0.32, 1.44, 2.96, 0.07, 3), wide=0.03)
    h.mark("side", [(-9.0, 1.12), (-8.4, 1.12), (-7.7, 2.02), (-8.3, 2.02)], SLASH, -1)
    h.mark("side", [(-9.0, 1.12), (-8.4, 1.12), (-7.7, 2.02), (-8.3, 2.02)], SLASH, 1)
    for face, s in (("left", 1), ("right", -1)):
        u, v = -9.2, 1.42
        h.lay(
            "side",
            [
                (u + 0.3 * math.cos(math.radians(a)), v + 0.3 * math.sin(math.radians(a)))
                for a in range(0, 181, 15)
            ],
            YELLOW,
            s,
            0.003,
        )
        for a in range(10, 171, 20):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            h.lay(
                "side",
                [
                    (u + 0.36 * c - 0.03 * d, v + 0.36 * d + 0.03 * c),
                    (u + 0.36 * c + 0.03 * d, v + 0.36 * d - 0.03 * c),
                    (u + 0.5 * c, v + 0.5 * d),
                ],
                YELLOW,
                s,
                0.003,
            )
        h.letter("KOLEJE MAZOWIECKIE", face, (0.1, 1.6), 0.16, Paint((60, 120, 60)), "gill", 1.7)
        shield = [(6.12, 2.98), (6.5, 2.98), (6.5, 2.66), (6.31, 2.46), (6.12, 2.66)]
        h.lay("side", shield, WHITE, s, 0.003)
        h.lay(
            "side",
            [(6.31 + (a - 6.31) * 0.86, 2.74 + (b - 2.74) * 0.86) for a, b in shield],
            RED,
            s,
            0.005,
        )
        h.lay(
            "side",
            [
                (6.31, 2.9),
                (6.4, 2.84),
                (6.44, 2.72),
                (6.34, 2.7),
                (6.31, 2.6),
                (6.28, 2.7),
                (6.18, 2.72),
                (6.22, 2.84),
            ],
            WHITE,
            s,
            0.007,
        )
    h.mark("side", rect(-9.75, -8.4, LOW - 0.1, 1.06), None)
    h.mark("side", rect(5.1, 7.9, LOW - 0.1, 1.06), None)
    h.mark(
        "front",
        rounded([(-0.55, 0.64), (0.55, 0.64), (0.55, 1.08), (-0.55, 1.08)], 0.06, 3),
        DARK,
        1,
        0.16,
    )
    h.mark("front", rect(-0.7, 0.7, 0.66, 3.1), BELLOWS, -1, 0.1)
    h.close()


def roof(t: Train) -> None:
    for a, b in ((1.5, 5.4), (-4.2, -1.3)):
        rows = []
        for x, k in ((a - 0.5, 0.0), (a, 1.0), (b, 1.0), (b + 0.6, 0.0)):
            rows.append(
                [
                    (x, y, 3.6 + (z - 3.6) * k)
                    for y, z in (
                        (-1.02, 3.5),
                        (-0.86, 4.0),
                        (-0.72, 4.1),
                        (0.72, 4.1),
                        (0.86, 4.0),
                        (1.02, 3.5),
                    )
                ]
            )
        t.loft(rows, ROOF)
        n = 3 if b - a > 3 else 2
        for k in range(n):
            x = a + 0.3 + k * (b - a - 0.3) / n
            for y in (-0.36, 0.36):
                louvre(
                    t,
                    "top",
                    4.102,
                    (x, x + 0.9),
                    (y - 0.3, y + 0.3),
                    SLASH,
                    7,
                    upright=True,
                    share=0.65,
                    deep=0.02,
                )
    roof_box(t, (-9.2, -5.6), (-0.92, 0.92), (3.66, 3.9), SLASH, 0.12)
    arm_pan(t, -7.9, 3.88, 1.6, 1, Paint((60, 60, 66), "iron"), 1.45, 0.88)


def under(t: Train) -> None:
    t.box((BACK + 0.05, 8.2), (-1.15, 1.15), (0.42, 1.08), DARK)
    side = truck_frame((-1.35, 1.35), 0.82, 0.5, 0.34, 0.36)
    bogie(
        t,
        6.5,
        (-1.35, 1.35),
        0.43,
        side,
        GEAR.shaded(1.3),
        y=1.0,
        thick=0.11,
        box=0.14,
        coils=[(u, 0.4, 0.76, 0.13) for u in (-0.28, 0.28)],
    )
    side = truck_frame((-1.0, 1.0), 0.8, 0.48, 0.32, 0.36)
    bogie(
        t,
        -9.1,
        (-1.0, 1.0),
        0.38,
        side,
        GEAR.shaded(1.3),
        y=1.0,
        thick=0.11,
        box=0.13,
        coils=[(u, 0.4, 0.74, 0.12) for u in (-0.26, 0.26)],
    )
    t.box((9.3, 10.0), (-0.08, 0.08), (0.82, 0.98), IRON, 0.02)
    t.box((9.95, 10.18), (-0.17, 0.17), (0.74, 1.06), GEAR.shaded(1.4), 0.04)
    for y in (-0.875, 0.875):
        t.buffer(9.55, y, 1.0, 1, RUBBER, 0.62, 0.2)
    gangway(t, BACK, -1, 1.22, (0.64, 3.5), BELLOWS, 0.42, 6)


def engine() -> Train:
    t = Train()
    shell(t)
    roof(t)
    under(t)
    return finish(t, "quick" in REST)


engine().save("eng_flirt")
