"""EMD's SD24 of 1958 as the Burlington's 504, a road diesel with a high short hood, 18.49 m over its couplers and 4.57 m high. After the
old game's `HoodDiesel` for its paint and lettering.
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
    stack,
    steps,
    tank,
    truck_frame,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect

RED = Paint((206, 40, 38))
GREY = Paint((168, 172, 176))
ROOF = Paint((138, 142, 146))
RAIL = Paint((190, 192, 194))
TRUCK = Paint((62, 58, 54), "matte")
DECK, HOOD, CAB = 1.55, 1.0, 1.5
TOP = 4.28


def frame(t: Train) -> None:
    t.box((-8.72, 8.72), (-1.5, 1.5), (DECK - 0.24, DECK), RED, 0.015)
    t.box((-8.7, 8.7), (-1.47, 1.47), (DECK, DECK + 0.01), GREY.shaded(0.62).as_("matte"))
    t.box((-8.4, 8.4), (-1.0, 1.0), (1.0, DECK - 0.2), DARK)
    for way in (-1, 1):
        pilot(t, way * 8.8, way, 1.5, (0.72, DECK + 0.02), RED)
        knuckle(t, way * 8.8, 0.88, way)
        hoses(t, way * 8.8, 0.92, way, (-0.75, -0.6, 0.6, 0.75), 0.36)
        for y in (-1, 1):
            steps(t, way * 8.45, y * 1.5, (0.45, 0.78, 1.1), GEAR, 0.6, 0.2, DECK)
            with t.fine():
                t.pipe(
                    [
                        (way * 8.8, y * 1.44, 0.5),
                        (way * 8.83, y * 1.44, 0.5),
                        (way * 8.83, y * 1.44, 2.5),
                        (way * 8.76, y * 1.44, 2.6),
                    ],
                    0.018,
                    RAIL,
                    8,
                )
        railing(t, [(way * 8.72, -1.4), (way * 8.72, -0.45)], DECK, 1.02, RAIL)
        railing(t, [(way * 8.72, 1.4), (way * 8.72, 0.45)], DECK, 1.02, RAIL)
    for y in (-1, 1):
        railing(t, [(-8.35, y * 1.44), (3.72, y * 1.44)], DECK, 1.02, RAIL, 1.7)
        railing(t, [(5.74, y * 1.44), (8.3, y * 1.44)], DECK, 1.02, RAIL, 1.3)


def hoods(t: Train) -> None:
    half = section(HOOD, DECK, TOP - 0.34, TOP, 3.0)
    long = Hull(t)
    long.body([-8.2, -5.8, -3.4, -1.0, 1.4, 3.8], half, RED, ends=(True, False))
    short = Hull(t)
    short.body(
        [5.6, 6.8, 8.0, 8.12],
        lambda x: half if x < 8.1 else section(HOOD - 0.05, DECK, TOP - 0.4, TOP - 0.05, 3.0),
        RED,
        ends=(False, True),
    )
    for h in (long, short):
        h.layer(3.5, 9.0, GREY)
        h.layer(TOP - 0.2, 9.0, ROOF)
    hood_doors(long, HOOD, (-8.0, -7.0, -6.0), (DECK + 0.1, 2.4), side=0)
    hood_doors(long, HOOD, [-5.9 + 0.78 * k for k in range(12)], (DECK + 0.1, 3.42), side=0)
    hood_doors(short, HOOD, (5.75, 6.55, 7.35), (DECK + 0.1, 3.3), side=0)
    for k in range(4):
        z = 1.95 + 0.36 * k
        short.mark(
            "side", [(7.45 + 0.1 * k, z), (9, z), (9, z + 0.16), (7.52 + 0.1 * k, z + 0.16)], WHITE
        )
        short.mark("front", rect(-1.2, 1.2, z, z + 0.16), WHITE, 1)
    for face in ("left", "right"):
        long.letter("Burlington", face, (-2.35, 2.75), 0.84, WHITE, "slab", 6.6, 0.012, False)
    short.board("front", (0, 3.94), 1, (0.0001 + 0.5, 0.22), "504", WHITE)
    for y in (-0.62, 0.62):
        short.board("front", (y, 3.72), 1, (0.44, 0.24), "504", WHITE)
    for y in (-0.14, 0.14):
        spot, _ = short.spot("front", y, 3.45, 1)
        lamp(t, spot, (1, 0, 0), 0.1, CHROME, deep=0.05, proud=0.06)
        spot, _ = long.spot("front", y, 3.7, -1)
        lamp(t, spot, (-1, 0, 0), 0.1, CHROME, deep=0.05, proud=0.06)
    long.close()
    short.close()
    for s, face in ((1, "left"), (-1, "right")):
        louvre(
            t,
            face,
            s * HOOD,
            (-8.02, -6.05),
            (2.5, 3.42),
            GREY,
            12,
            upright=True,
            share=0.5,
            frame=RED,
        )
        louvre(t, face, s * HOOD, (2.95, 3.68), (1.9, 3.3), RED.shaded(0.7), 13, share=0.4)
        for x in (-0.9, 0.5):
            louvre(t, face, s * HOOD, (x, x + 0.95), (3.56, 3.94), GREY, 6, share=0.75)
        grab(t, 8.0, s * HOOD, (1.7, 3.3), RAIL)
        t.turned(
            (-3.7, s * 1.2, 1.12),
            (0, s * 1.2, 1.12),
            [(0, 0.05), (0.04, 0.17), (3.4, 0.17), (3.44, 0.05)],
            GEAR,
            14,
        )
        t.turned(
            (0.2, s * 1.2, 1.12),
            (4, s * 1.2, 1.12),
            [(0, 0.05), (0.04, 0.17), (3.4, 0.17), (3.44, 0.05)],
            GEAR,
            14,
        )


def cab(t: Train) -> None:
    h = Hull(t)
    half = section(CAB, DECK, 4.0, 4.4, 2.6)
    h.body([3.75, 4.7, 5.65], half, RED, ends=(True, True))
    h.layer(3.86, 9.0, ROOF)
    for a, b in ((4.0, 4.32), (4.5, 4.92), (5.0, 5.42)):
        h.window(rect(a, b, 3.02, 3.72, 0.06, 3), wide=0.035)
    for s in (-1, 1):
        h.window(rect(*sorted((s * 1.1, s * 1.38)), 2.95, 3.75, 0.05, 3), 1, "front", wide=0.03)
        h.window(rect(*sorted((s * 1.1, s * 1.38)), 2.95, 3.75, 0.05, 3), -1, "front", wide=0.03)
    for face in ("left", "right"):
        h.letter("504", face, (4.7, 2.4), 0.42, WHITE, "slab", 0.95, 0.008, False)
    h.close()
    t.loft(
        [
            [
                (x, y, z)
                for y, z in (
                    (-1.58, 3.98),
                    (-1.2, 4.32),
                    (-0.5, 4.44),
                    (0.5, 4.44),
                    (1.2, 4.32),
                    (1.58, 3.98),
                )
            ]
            for x in (3.6, 5.85)
        ],
        ROOF,
    )
    for s in (-1, 1):
        t.box((4.45, 5.47), sorted((s * 1.5, s * 1.66)), (2.86, 2.92), ROOF, 0.01)
        t.face(
            [
                (4.4, s * 1.5, 3.86),
                (5.5, s * 1.5, 3.86),
                (5.5, s * 1.8, 3.72),
                (4.4, s * 1.8, 3.72),
            ],
            ROOF,
            (0, 0, 1),
        )
        grab(t, 3.68, s * 1.45, (1.8, 2.9), RAIL)
        grab(t, 5.74, s * 1.45, (1.8, 2.9), RAIL)
    for y, way in ((-0.4, 1), (-0.22, 1), (0.25, -1)):
        horn(t, (4.9, y, 4.6), (way, 0, 0), 0.5, 0.08)
        t.box((4.87, 4.93), (y - 0.03, y + 0.03), (4.42, 4.6), IRON)
    t.turned(
        (4.3, 0.5, 4.42),
        (4.3, 0.5, 9),
        [(0, 0.08), (0.12, 0.08), (0.16, 0.04), (0.16, 0)],
        Paint((240, 150, 40), "glass"),
        12,
    )


def roof(t: Train) -> None:
    for x in (-7.3, -6.0, -4.7):
        fan(t, x, 0, TOP - 0.02, 0.6, ROOF.shaded(0.95), 0.12, 8, 4)
    roof_box(t, (-2.6, 1.0), (-0.55, 0.55), (TOP - 0.06, TOP + 0.12), ROOF, 0.08)
    t.turned(
        (0.9, 0.0, TOP + 0.12),
        (3, 0, TOP + 0.12),
        [(0, 0.05), (0.05, 0.22), (1.3, 0.22), (1.35, 0.05)],
        GREY,
        18,
    )
    stack(t, -0.8, 0, TOP + 0.08, 0.2, 0.2, IRON, 0.5)
    for x in (6.2, 7.2):
        roof_box(t, (x - 0.3, x + 0.3), (-0.3, 0.3), (TOP - 0.03, TOP + 0.05), ROOF, 0.04)


def gear(t: Train) -> None:
    tank(t, (-2.75, 2.75), 1.4, (0.34, 1.0), GEAR.shaded(1.1), 0.18, 4)
    side = truck_frame((-2.07, 0, 2.07), 1.02, 0.62, 0.36, 0.42)
    for x in (5.35, -5.35):
        bogie(t, x, (-2.07, 0, 2.07), 0.508, side, TRUCK, y=1.0, thick=0.14, box=0.17, coils=[(u, 0.42, 0.84, 0.13) for u in (-1.2, -0.88, 0.88, 1.2)],
              plates=[[(-1.5, 0.98), (1.5, 0.98), (1.32, 0.8), (-1.32, 0.8)]], cylinders=[(1.6, 1.04, 1), (-1.6, 1.04, -1), (0.4, 1.04, 1), (-0.4, 1.04, -1)])  # fmt: skip


def engine() -> Train:
    t = Train()
    frame(t)
    hoods(t)
    cab(t)
    roof(t)
    gear(t)
    return finish(t, "quick" in REST)


engine().save("eng_sd24")
