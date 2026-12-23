"""EMD's SD70ACe-T4 of 2015 in the BNSF's orange and black as 3972, 23.37 m over its couplers and 4.85 m high. After the old game's
`HoodDiesel` with the wide cab: radiators flaring out over the walkways at its back.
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
    fan,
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

ORANGE = Paint((238, 108, 28))
BLACK = Paint((40, 40, 44))
YELLOW = Paint((236, 190, 50))
RAIL = Paint((214, 212, 204))
DECK, HOOD, WIDE, TOP = 1.6, 1.12, 1.55, 4.6
AXLES = (-2.05, 0.0, 2.05)


def frame(t: Train) -> None:
    t.box((-11.1, 11.1), (-WIDE, WIDE), (DECK - 0.28, DECK), BLACK, 0.015)
    t.box((-11.05, 11.05), (-WIDE + 0.04, WIDE - 0.04), (DECK, DECK + 0.01), GEAR)
    with t.both_sides():
        t.box((-11.1, 11.1), (WIDE, WIDE + 0.004), (DECK - 0.17, DECK - 0.08), YELLOW)
    t.box((-10.7, 10.7), (-1.0, 1.0), (1.0, DECK - 0.25), DARK)
    for way in (-1, 1):
        x = way * 11.16
        pilot(t, x, way, WIDE, (0.74, DECK + 0.02), BLACK)
        knuckle(t, x, 0.88, way)
        hoses(t, x, 0.94, way, (-0.8, -0.64, 0.64, 0.8), 0.34)
        for y in (-1, 1):
            steps(t, way * 10.8, y * WIDE, (0.44, 0.76, 1.08, 1.36), YELLOW, 0.62, 0.22, DECK)
            railing(t, [(way * 11.08, y * 1.46), (way * 11.08, y * 0.45)], DECK, 1.05, RAIL, 0.7)
            lamp(t, (x + way * 0.01, y * 1.0, 1.24), (way, 0, 0), 0.085, CHROME, deep=0.05)
    for s in (-1, 1):
        railing(t, [(-10.7, s * 1.48), (6.6, s * 1.48)], DECK, 1.05, RAIL, 1.7)


def hood(t: Train) -> None:
    h = Hull(t)
    half = section(HOOD, DECK, 4.3, TOP, 3.2)
    h.body([-10.5 + 1.93 * k for k in range(10)], half, ORANGE, ends=(True, False))
    h.layer(3.66, 9.0, BLACK)
    h.layer(3.6, 3.66, YELLOW)
    h.mark("front", rect(-1.2, 1.2, DECK, 4.7), ORANGE, -1)
    hood_doors(h, HOOD, [-10.3 + 0.82 * k for k in range(7)], (DECK + 0.08, 3.2), IRON)
    hood_doors(h, HOOD, [-4.9 + 0.83 * k for k in range(15)], (DECK + 0.08, 3.54), IRON)
    hood_doors(h, HOOD, [-4.9 + 0.83 * k for k in range(15)], (3.72, 4.3), BLACK.shaded(1.6))
    for face in ("left", "right"):
        h.letter("BNSF", face, (0.2, 2.66), 1.0, BLACK, "block", 3.9, 0.008, False)
    for s in (-1, 1):
        h.board("front", (s * 0.62, 3.95), -1, (0.5, 0.22), "3972", WHITE)
    for y in (-0.14, 0.14):
        spot, _ = h.spot("front", y, 4.2, -1)
        lamp(t, spot, (-1, 0, 0), 0.1, CHROME, deep=0.04, proud=0.05)
    h.letter("BNSF", "back", (0, 2.6), 0.32, BLACK, "block", 1.2, 0.006, False)
    h.close()
    ring = [
        (-HOOD, 3.3),
        (-1.5, 4.16),
        (-1.5, 4.5),
        (-1.3, 4.72),
        (1.3, 4.72),
        (1.5, 4.5),
        (1.5, 4.16),
        (HOOD, 3.3),
    ]
    t.loft([[(x, y, z) for y, z in ring] for x in (-10.55, -5.1)], BLACK)
    for s in (-1, 1):
        for k in range(4):
            a, b = -10.4 + 1.32 * k, -9.2 + 1.32 * k
            corners = [
                (x, s * (HOOD + 0.38 * f + 0.012), 3.3 + 0.86 * f)
                for x, f in ((a, 0.12), (b, 0.12), (b, 0.94), (a, 0.94))
            ]
            t.face(corners, BLACK.shaded(0.6), (0, s, -0.5))
            with t.fine():
                for j in range(1, 7):
                    x = a + (b - a) * j / 7
                    t.bar(
                        [(x, s * (HOOD + 0.38 * f + 0.02), 3.3 + 0.86 * f) for f in (0.12, 0.94)],
                        0.02,
                        0.014,
                        BLACK.shaded(1.9),
                        (0, s, -0.5),
                    )
    for x in (-9.7, -8.55, -7.4, -6.25):
        fan(t, x, 0, 4.71, 0.54, BLACK.shaded(1.5), 0.12, 8, 4)
    for s, face in ((1, "left"), (-1, "right")):
        louvre(t, face, s * HOOD, (4.6, 6.5), (3.72, 4.28), BLACK.shaded(1.7), 7, share=0.5)
        louvre(t, face, s * HOOD, (5.0, 6.5), (3.0, 3.5), ORANGE.shaded(0.7), 6, share=0.5)
        for a in (-10.1, -9.28, -8.46, -7.64, -6.82):
            louvre(t, face, s * HOOD, (a, a + 0.5), (2.2, 3.0), BLACK.shaded(1.2), 9, share=0.45)
        t.turned(
            (-5.6, s * 1.22, 1.12),
            (9, s * 1.22, 1.12),
            [(0, 0.05), (0.04, 0.17), (5.3, 0.17), (5.34, 0.05)],
            GEAR.shaded(2.0),
            14,
        )
        t.turned(
            (0.2, s * 1.22, 1.12),
            (9, s * 1.22, 1.12),
            [(0, 0.05), (0.04, 0.17), (5.3, 0.17), (5.34, 0.05)],
            GEAR.shaded(2.0),
            14,
        )
    roof_box(t, (-1.6, 1.0), (-0.5, 0.5), (4.56, 4.74), BLACK.shaded(1.2), 0.06)
    t.box((1.6, 2.5), (-0.34, 0.34), (4.58, 4.82), GEAR, 0.03)
    roof_box(t, (3.2, 5.6), (-0.6, 0.6), (4.56, 4.68), BLACK.shaded(1.3), 0.05)


def cab(t: Train) -> None:
    h = Hull(t)

    def row(
        z: float, back: float, cheek: tuple[float, float], front: tuple[float, float], out: float
    ) -> list[tuple[float, float, float]]:
        left = [(back, out, z), (cheek[0], cheek[1], z), (front[0], front[1], z)]
        return left + [(x, -y, v) for x, y, v in left[::-1]]

    rows = [row(DECK, 6.8, (8.9, WIDE), (9.45, 0.98), WIDE), row(3.5, 6.8, (8.9, WIDE), (9.45, 0.98), WIDE), row(4.36, 6.8, (8.72, WIDE - 0.02), (9.2, 0.96), WIDE - 0.02),
            row(4.64, 6.8, (8.56, 1.34), (8.94, 0.86), 1.34), row(4.74, 6.8, (8.3, 0.9), (8.5, 0.6), 0.9)]  # fmt: skip
    h.grid(rows, ORANGE, (7.6, 0, 3))
    h.cap(rows[-1], ORANGE, (0, 0, 1))
    h.cap(
        [
            (6.8, WIDE, DECK),
            (6.8, WIDE, 4.36),
            (6.8, 1.34, 4.64),
            (6.8, 0.9, 4.74),
            (6.8, -0.9, 4.74),
            (6.8, -1.34, 4.64),
            (6.8, -WIDE, 4.36),
            (6.8, -WIDE, DECK),
        ],
        ORANGE,
        (-1, 0, 0),
    )
    h.part = 1
    nose = [
        row(DECK, 8.7, (10.05, WIDE), (10.92, 0.74), WIDE),
        row(3.1, 8.7, (10.05, WIDE), (10.92, 0.74), WIDE),
        row(3.36, 8.7, (9.9, 1.3), (10.6, 0.62), 1.3),
        row(3.46, 8.7, (9.7, 0.9), (10.1, 0.5), 0.9),
    ]
    h.grid(nose, ORANGE, (9.4, 0, 2.6))
    h.cap(nose[-1], ORANGE, (0, 0, 1))
    h.part = 0
    for a, b in ((7.05, 7.4), (7.7, 8.24), (8.32, 8.8)):
        h.window(rect(a, b, 3.5, 4.12, 0.06, 3), wide=0.035, only=0)
    for s in (-1, 1):
        h.window(
            rect(*sorted((s * 0.08, s * 0.9)), 3.62, 4.24, 0.06, 3), 1, "front", wide=0.04, only=0
        )
        h.window(
            rect(*sorted((s * 1.08, s * 1.42)), 3.62, 4.2, 0.05, 3), 1, "front", wide=0.03, only=0
        )
        h.board("front", (s * 0.52, 4.44), 1, (0.56, 0.2), "3972", WHITE, tall=0.6)
        wiper(t, (9.44, s * 0.6, 3.58), (9.33, s * 0.4, 3.94), (1, 0, 0.3))
    for y in (-0.12, 0.12):
        spot, _ = h.spot("front", y, 2.95, 1)
        lamp(t, spot, (1, 0, 0), 0.1, CHROME, deep=0.06, proud=0.05)
    h.seam("front", rect(-0.62, 0.0, DECK + 0.1, 2.76, 0.05, 3), 1, 0.016, closed=True)
    h.letter("BNSF", "front", (0.36, 2.3), 0.26, BLACK, "block", 0.66)
    h.layer(DECK, DECK + 0.1, YELLOW)
    for face in ("left", "right"):
        h.letter("3972", face, (7.95, 2.72), 0.46, BLACK, "block", 1.3, 0.006, False)
    h.door((6.86, 7.5), (DECK + 0.14, 4.2), out=WIDE)
    h.close()
    for s in (-1, 1):
        t.box((7.6, 8.85), sorted((s * WIDE, s * (WIDE + 0.12))), (3.36, 3.41), ORANGE, 0.01)
        t.face(
            [
                (7.6, s * WIDE, 4.2),
                (8.8, s * WIDE, 4.2),
                (8.8, s * (WIDE + 0.3), 4.06),
                (7.6, s * (WIDE + 0.3), 4.06),
            ],
            ORANGE,
            (0, 0, 1),
        )
        grab(t, 6.84, s * WIDE, (1.85, 3.2), RAIL)
        grab(t, 9.8, s * WIDE, (1.8, 2.8), RAIL)
    t.box((7.3, 8.1), (-0.42, 0.42), (4.73, 4.84), ORANGE.shaded(0.95), 0.03)
    for k, y in enumerate((-0.24, 0.0, 0.24)):
        horn(t, (6.2, y, 4.8), (1 if k != 1 else -1, 0, 0), 0.46, 0.075)
    t.box((6.16, 6.24), (-0.3, 0.3), (4.58, 4.8), IRON)


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t)
    cab(t)
    tank(t, (-5.0, 5.0), 1.42, (0.34, 1.02), GEAR.shaded(2.0), 0.2, 6)
    side = truck_frame(AXLES, 1.06, 0.68, 0.38, 0.44, 0.21)
    truck = Paint((132, 128, 122), "matte")
    for x in (7.7, -7.7):
        bogie(t, x, AXLES, 0.533, side, truck, y=1.02, thick=0.14, box=0.18, coils=[(u, 0.42, 0.86, 0.12) for u in (-1.24, -0.86, 0.86, 1.24)],
              plates=[[(-1.7, 1.02), (1.7, 1.02), (1.5, 0.84), (-1.5, 0.84)]], cylinders=[(1.6, 1.1, 1), (-1.6, 1.1, -1), (0.4, 1.1, 1), (-0.4, 1.1, -1)])  # fmt: skip
    return finish(t, "quick" in REST)


engine().save("eng_sd70ace_t4")
