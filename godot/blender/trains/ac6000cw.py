"""General Electric's AC6000CW of 1995 as CSX's 5015, 23.16 m over its couplers and 4.88 m high. After the old game's `Ac6000`: grey over
a blue band, the cab blue, the eight-sided nose, the sill and the back yellow.
"""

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
    finish,
    grab,
    hood_doors,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    pilot,
    railing,
    roof_box,
    section,
    steps,
    tank,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect

GREY = Paint((182, 190, 194))
BLUE = Paint((46, 80, 146))
YELLOW = Paint((248, 200, 44))
ROOF = Paint((128, 134, 138))
BLACK = Paint((32, 32, 35))
DECK, HOOD, WIDE, TOP = 1.6, 1.12, 1.55, 4.66
AXLES = (-1.95, -0.05, 1.95)


def frame(t: Train) -> None:
    t.box((-11.0, 11.0), (-WIDE, WIDE), (DECK - 0.28, DECK), YELLOW, 0.015)
    t.box((-10.95, 10.95), (-WIDE + 0.04, WIDE - 0.04), (DECK, DECK + 0.01), GEAR.shaded(1.2))
    t.box((-10.6, 10.6), (-1.0, 1.0), (1.0, DECK - 0.25), DARK)
    for way in (-1, 1):
        x = way * 11.06
        pilot(t, x, way, WIDE, (0.74, DECK + 0.02), BLACK)
        with t.fine():
            face = "front" if way > 0 else "back"
            for s in (-1, 1):
                for k in range(3):
                    t.sheet(
                        "front",
                        [
                            (s * (0.5 + 0.34 * k), 0.8),
                            (s * (0.62 + 0.34 * k), 0.8),
                            (s * (0.78 + 0.34 * k), 1.5),
                            (s * (0.66 + 0.34 * k), 1.5),
                        ],
                        sorted((x, x + way * 0.004)),
                        YELLOW,
                    )
            t.lettering("CSX 5015", face, x + way * 0.005, (0, 1.42), 0.12, YELLOW, "gill", 0.7)
        knuckle(t, x, 0.88, way)
        hoses(t, x, 0.94, way, (-0.8, -0.64, 0.64, 0.8), 0.34)
        for y in (-1, 1):
            steps(t, way * 10.7, y * WIDE, (0.44, 0.76, 1.08, 1.36), YELLOW, 0.62, 0.22, DECK)
            railing(t, [(way * 10.98, y * 1.46), (way * 10.98, y * 0.45)], DECK, 1.05, BLACK, 0.7)
    for s in (-1, 1):
        railing(t, [(-10.6, s * 1.48), (6.6, s * 1.48)], DECK, 1.05, BLACK, 1.7)


def hood(t: Train) -> None:
    h = Hull(t)
    half = section(HOOD, DECK, 4.4, TOP, 4.0)
    h.body([-9.9 + 1.85 * k for k in range(10)], half, GREY, ends=(True, False))
    h.layer(DECK, 2.3, BLUE)
    h.layer(4.5, 9.0, ROOF)
    h.mark("front", rect(-1.2, 1.2, DECK, 4.5), YELLOW, -1)
    for face in ("left", "right"):
        h.letter("CSX", face, (1.65, 3.3), 1.3, BLUE, "narrow", 3.75, 0.004, False, bold=0.075)
        h.letter("CSX", face, (1.65, 3.3), 1.2, YELLOW, "narrow", 3.6, 0.01, False)
    h.letter("CSX", "back", (0, 2.7), 0.42, BLUE, "narrow", 0.9, 0.006, False)
    h.board("front", (0.62, 4.2), -1, (0.5, 0.22), "5015", WHITE)
    for y in (-0.14, 0.14):
        spot, _ = h.spot("front", y, 4.18, -1)
        lamp(t, spot, (-1, 0, 0), 0.1, CHROME, deep=0.04, proud=0.05)
    hood_doors(h, HOOD, [-9.7 + 0.8 * k for k in range(9)], (DECK + 0.08, 3.3), IRON)
    hood_doors(h, HOOD, [-2.8 + 0.82 * k for k in range(12)], (DECK + 0.08, 4.36), IRON)
    h.close()
    ring = [
        (-HOOD, 3.4),
        (-WIDE + 0.04, 4.36),
        (-WIDE + 0.04, 4.66),
        (-1.36, 4.84),
        (1.36, 4.84),
        (WIDE - 0.04, 4.66),
        (WIDE - 0.04, 4.36),
        (HOOD, 3.4),
    ]
    t.loft([[(x, y, z) for y, z in ring] for x in (-9.95, -2.9)], GREY)
    t.box((-9.85, -3.0), (-1.33, 1.33), (4.83, 4.86), ROOF, 0.01)
    for k in range(5):
        a = -9.6 + 1.31 * k
        louvre(
            t,
            "top",
            4.862,
            (a, a + 1.12),
            (-1.24, 1.24),
            ROOF.shaded(0.75),
            10,
            upright=True,
            share=0.45,
            deep=0.03,
        )
    for s in (-1, 1):
        for a, b in ((-9.6, -7.95), (-7.75, -6.2), (-6.0, -4.5)):
            corners = [
                (x, s * (HOOD + (WIDE - 0.04 - HOOD) * f + 0.012), 3.4 + 0.96 * f)
                for x, f in ((a, 0.12), (b, 0.12), (b, 0.94), (a, 0.94))
            ]
            t.face(corners, BLACK, (0, s, -0.5))
            with t.fine():
                for j in range(1, 8):
                    x = a + (b - a) * j / 8
                    line = [
                        (x, s * (HOOD + (WIDE - 0.04 - HOOD) * f + 0.022), 3.4 + 0.96 * f)
                        for f in (0.12, 0.94)
                    ]
                    t.bar(line, 0.02, 0.014, GREY, (0, s, -0.5))
    for s, face in ((1, "left"), (-1, "right")):
        for a in (-9.5, -8.6, -7.7, -6.8, -5.9, -5.0, -4.1):
            louvre(
                t,
                face,
                s * HOOD,
                (a, a + 0.6),
                (2.42, 3.24),
                GREY,
                6,
                upright=True,
                share=0.6,
                deep=0.025,
            )
        louvre(
            t,
            face,
            s * HOOD,
            (4.55, 6.5),
            (3.5, 4.3),
            Paint((120, 96, 76)),
            13,
            share=0.6,
            deep=0.02,
        )
        t.turned(
            (-4.7, s * 1.22, 1.12),
            (9, s * 1.22, 1.12),
            [(0, 0.05), (0.04, 0.17), (4.5, 0.17), (4.54, 0.05)],
            GEAR.shaded(1.4),
            14,
        )
        t.turned(
            (0.2, s * 1.22, 1.12),
            (9, s * 1.22, 1.12),
            [(0, 0.05), (0.04, 0.17), (4.4, 0.17), (4.44, 0.05)],
            GEAR.shaded(1.4),
            14,
        )
    t.box((4.6, 6.74), (HOOD - 0.02, 1.5), (DECK, 3.3), GREY.shaded(0.95), 0.03)
    roof_box(t, (-2.7, -1.2), (-0.62, 0.62), (4.62, 4.84), BLACK, 0.06)
    for x in (0.0, 0.5):
        t.box((x, x + 0.34), (-0.45, 0.45), (4.64, 4.72), GEAR, 0.02)
    for k, y in enumerate((-0.24, 0.0, 0.24)):
        horn(t, (2.6, y, 4.86), (1 if k != 1 else -1, 0, 0), 0.46, 0.075)
    t.box((2.56, 2.64), (-0.3, 0.3), (4.64, 4.86), IRON)


def cab(t: Train) -> None:
    h = Hull(t)

    def row(
        z: float, back: float, cheek: tuple[float, float], front: tuple[float, float], out: float
    ) -> list[tuple[float, float, float]]:
        left = [(back, out, z), (cheek[0], cheek[1], z), (front[0], front[1], z)]
        return left + [(x, -y, h_) for x, y, h_ in left[::-1]]

    rows = [row(DECK, 6.72, (8.5, WIDE), (8.9, 1.05), WIDE), row(3.4, 6.72, (8.6, WIDE), (9.05, 1.05), WIDE), row(4.3, 6.72, (8.12, WIDE - 0.02), (8.5, 0.98), WIDE - 0.02),
            row(4.56, 6.72, (7.98, 1.36), (8.28, 0.9), 1.36), row(4.68, 6.72, (7.8, 0.95), (7.98, 0.7), 0.95)]  # fmt: skip
    h.grid(rows, BLUE, (7.6, 0, 3))
    h.cap(rows[-1], BLUE, (0, 0, 1))
    h.cap(
        [
            (6.72, WIDE, DECK),
            (6.72, WIDE, 4.3),
            (6.72, 1.36, 4.56),
            (6.72, -1.36, 4.56),
            (6.72, -WIDE, 4.3),
            (6.72, -WIDE, DECK),
        ],
        BLUE,
        (-1, 0, 0),
    )
    h.part = 1
    nose = [
        row(DECK, 8.4, (9.72, WIDE), (10.5, 0.8), WIDE),
        row(3.32, 8.4, (9.72, WIDE), (10.5, 0.8), WIDE),
        row(3.56, 8.4, (9.55, 1.28), (10.16, 0.66), 1.28),
    ]
    h.grid(nose, BLUE, (9.4, 0, 2.6))
    h.cap(nose[-1], BLUE, (0, 0, 1))
    h.part = 0
    h.layer(4.42, 9.0, ROOF, (-99, 8.0))
    h.layer(DECK, 3.02, YELLOW, (8.62, 99))
    for a, b in ((7.02, 7.56), (7.66, 8.16)):
        h.window(rect(a, b, 3.5, 4.12, 0.06, 3), wide=0.035, only=0)
    for s in (-1, 1):
        h.window(
            rect(*sorted((s * 0.06, s * 0.9)), 3.66, 4.22, 0.05, 3), 1, "front", wide=0.04, only=0
        )
        h.window(
            rect(*sorted((s * 1.12, s * 1.42)), 3.66, 4.16, 0.04, 3), 1, "front", wide=0.03, only=0
        )
        h.board("front", (s * 1.16, 3.17), 1, (0.44, 0.2), "5015", WHITE)
        wiper(t, (9.02, s * 0.6, 3.62), (8.72, s * 0.4, 3.98), (1, 0, 0.5))
    for y in (-0.13, 0.13):
        spot, _ = h.spot("front", y, 4.42, 1)
        lamp(t, spot, (1, 0, 0), 0.1, CHROME, deep=0.12, proud=0.06)
    h.seam("front", rect(-0.68, -0.08, DECK + 0.1, 3.24, 0.05, 3), 1, 0.016, closed=True)
    h.window(rect(-0.52, -0.24, 2.72, 3.02, 0.04, 3), 1, "front", wide=0.025)
    h.letter("CSX", "front", (0.36, 2.5), 0.3, BLUE, "narrow", 0.62)
    for face in ("left", "right"):
        h.letter("5015", face, (7.6, 2.72), 0.4, YELLOW, "gill", 0.98, 0.006, False)
        s = 1 if face == "left" else -1
        for u in (-0.76, 0.76):
            bolt = [
                (7.6 + u, 2.98),
                (7.68 + u, 2.98),
                (7.63 + u, 2.76),
                (7.7 + u, 2.76),
                (7.56 + u, 2.44),
                (7.6 + u, 2.68),
                (7.53 + u, 2.68),
            ]
            h.mark("side", bolt, YELLOW, s)
    h.door((6.8, 7.0), (DECK + 0.05, 4.1), out=WIDE, handle=None)
    h.close()
    for s in (-1, 1):
        t.box((7.0, 8.2), sorted((s * WIDE, s * (WIDE + 0.12))), (3.36, 3.41), BLUE, 0.01)
        t.face(
            [
                (7.0, s * WIDE, 4.2),
                (8.15, s * WIDE, 4.2),
                (8.15, s * (WIDE + 0.3), 4.05),
                (7.0, s * (WIDE + 0.3), 4.05),
            ],
            BLUE,
            (0, 0, 1),
        )
        grab(t, 6.78, s * WIDE, (1.85, 3.1), YELLOW)
        grab(t, 9.6, s * WIDE, (1.8, 2.7), YELLOW)
        lamp(t, (11.07, s * 0.98, 1.2), (1, 0, 0), 0.085, CHROME, deep=0.06)
    t.box((7.1, 7.9), (-0.42, 0.42), (4.66, 4.76), WHITE.shaded(0.95), 0.03)


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t)
    cab(t)
    tank(t, (-4.8, 4.8), 1.42, (0.32, 1.02), GEAR.shaded(1.5), 0.2, 6)
    side = truck_frame(AXLES, 1.06, 0.68, 0.38, 0.46, 0.21)
    truck = Paint((104, 96, 88), "matte")
    for x in (7.4, -7.4):
        bogie(t, x, AXLES, 0.533, side, truck, y=1.02, thick=0.14, box=0.18, coils=[(u, 0.42, 0.86, 0.12) for u in (-1.2, -0.84, 0.72, 1.1)],
              plates=[[(-1.7, 1.02), (1.7, 1.02), (1.5, 0.84), (-1.5, 0.84)]], cylinders=[(1.55, 1.1, 1), (-1.55, 1.1, -1), (0.4, 1.1, 1)], flip=x < 0)  # fmt: skip
    return finish(t, "quick" in REST)


engine().save("eng_ac6000cw")
