"""The Union Pacific's DDA40X "Centennial" of 1969 as 6936, 30 m long on two bogies of four axles. After the old game's `Centennial`, whose
places were measured on photographs of 6936 and 6915.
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
    through,
    truck_frame,
    up_shield,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect

YELLOW = Paint((252, 190, 42))
GREY = Paint((138, 142, 146))
DECKING = Paint((107, 109, 110), "matte")
RED = Paint((206, 40, 38))
SILVER = Paint((168, 172, 176))
GREEN = Paint((112, 138, 112))
BLACK = Paint((34, 34, 36))
DECK, HOOD, WIDE = 1.73, 0.98, 1.56
AXLES = (-2.61, -0.87, 0.87, 2.61)


def frame(t: Train) -> None:
    t.box((-14.6, 14.6), (-WIDE, WIDE), (DECK - 0.3, DECK), GREY, 0.015)
    t.box((-14.55, 14.55), (-WIDE + 0.03, WIDE - 0.03), (DECK, DECK + 0.01), DECKING)
    with t.both_sides():
        t.box((-14.6, 14.6), (WIDE, WIDE + 0.004), (DECK - 0.12, DECK - 0.04), RED)
    t.box((-14.3, 14.3), (-1.0, 1.0), (1.1, DECK - 0.26), DARK)
    for way in (-1, 1):
        x = way * 14.68
        pilot(t, x, way, WIDE, (0.72, DECK + 0.02), GREY)
        knuckle(t, x, 0.88, way)
        hoses(t, x, 0.94, way, (-0.78, -0.62, 0.62, 0.78), 0.36)
        for y in (-1, 1):
            steps(
                t,
                way * 14.32,
                y * WIDE,
                (0.42, 0.75, 1.08, 1.4),
                WHITE.shaded(0.95),
                0.62,
                0.22,
                DECK,
            )
            railing(t, [(way * 14.6, y * 1.48), (way * 14.6, y * 0.5)], DECK, 1.05, WHITE, 0.7)
    for s in (-1, 1):
        railing(t, [(-14.3, s * 1.5), (-9.0, s * 1.5)], DECK, 1.05, WHITE, 1.4)
        railing(t, [(-6.85, s * 1.5), (9.9, s * 1.5)], DECK, 1.05, WHITE, 1.65)


def hoods(t: Train) -> None:
    h = Hull(t)
    half = section(HOOD, DECK, 4.32, 4.54, 3.4)
    h.body([-13.95 + 2.0 * k for k in range(13)], half, YELLOW, ends=(True, False))
    h.layer(4.2, 9.0, GREY)
    h.layer(4.13, 4.2, RED)
    h.mark("side", rect(-13.95, -12.1, 3.0, 4.13), BLACK)
    h.mark("front", rect(-0.9, 0.9, 3.4, 4.1), YELLOW.shaded(0.92), -1)
    rows = [
        [-13.8 + 0.86 * k for k in range(5)],
        [-6.8 + 0.78 * k for k in range(7)],
        [-1.55 + 0.78 * k for k in range(6)],
        [6.2 + 0.8 * k for k in range(6)],
    ]
    for xs in rows:
        hood_doors(h, HOOD, xs, (DECK + 0.08, 2.95 if xs[0] < -12 else 4.08), IRON)
    h.seam("side", [(-1.83, DECK), (-1.83, 4.5)], wide=0.1, paint=BLACK)
    for face in ("left", "right"):
        turn = 1 if face == "right" else -1
        for word, middle, long in (
            ("UNION", -4.7 if turn > 0 else 3.6, 3.9),
            ("PACIFIC", 2.35 if turn > 0 else -4.0, 5.6),
        ):
            h.letter(word, face, (middle, 3.05), 0.82, RED, "narrow", long, 0.012, False)
        up_shield(h, face, (7.7 if turn > 0 else -8.6, 3.0), 1.25)
    for y in (-0.13, 0.13):
        spot, _ = h.spot("front", y, 4.24, -1)
        lamp(t, spot, (-1, 0, 0), 0.095, CHROME, deep=0.05, proud=0.05)
    h.board("front", (-0.55, 4.0), -1, (0.5, 0.2), "6936", WHITE)
    h.board("front", (0.55, 4.0), -1, (0.5, 0.2), "6936", WHITE)
    h.close()
    for a, b in ((-9.75, -1.95), (-1.72, 6.1)):
        wings(t, a, b)
    for s, face in ((1, "left"), (-1, "right")):
        louvre(
            t,
            face,
            s * HOOD,
            (-13.85, -12.2),
            (3.05, 4.08),
            BLACK.shaded(1.5),
            12,
            upright=True,
            share=0.4,
        )
        louvre(t, face, s * HOOD, (8.9, 10.2), (3.4, 4.05), BLACK.shaded(1.5), 8, share=0.4)
    for s, a, b in ((1, 6.95, 8.95), (-1, -8.95, -6.95)):
        h = Hull(t)
        h.grid(
            [
                [(a, s * HOOD, z), (a + 0.3, s * y, z), (b - 0.3, s * y, z), (b, s * HOOD, z)]
                for y, z in ((1.52, DECK), (1.52, 2.7), (1.3, 3.0), (HOOD, 3.1))
            ],
            YELLOW,
            ((a + b) / 2, 0, 2.2),
        )
        h.close()


def wings(t: Train, a: float, b: float) -> None:
    """The radiators leaning out along the top of a hood, screens in their slanting sides, under a flat roof."""
    ring = [
        (-HOOD, 4.0),
        (-1.3, 4.52),
        (-1.26, 4.7),
        (-1.05, 4.79),
        (1.05, 4.79),
        (1.26, 4.7),
        (1.3, 4.52),
        (HOOD, 4.0),
    ]
    t.loft([[(x, y, z) for y, z in ring] for x in (a, b)], GREY)
    n = round((b - a) / 1.3)
    step = (b - a) / n
    for s in (-1, 1):
        for k in range(n):
            u0, u1 = a + k * step + 0.06, a + (k + 1) * step - 0.06
            low, high = (s * (HOOD + 0.045), 4.05), (s * 1.295, 4.49)
            t.face([(u0, *low), (u1, *low), (u1, *high), (u0, *high)], BLACK, (0, s, -1))
            with t.fine():
                for j in range(1, 7):
                    u = u0 + (u1 - u0) * j / 7
                    t.bar(
                        [(u, low[0] + s * 0.012, low[1]), (u, high[0] + s * 0.012, high[1])],
                        0.02,
                        0.014,
                        GREY,
                        (0, s, -1),
                    )


def cab(t: Train) -> None:
    h = Hull(t)
    half = section(WIDE, DECK, 4.0, 4.56, 2.5)
    x0 = 12.0
    h.body([10.25, 11.1, x0], half, YELLOW, ends=(True, False))
    front = through(
        [
            (DECK, 12.7),
            (3.15, 12.98),
            (3.26, 12.98),
            (3.9, 12.74),
            (4.02, 12.86),
            (4.24, 12.8),
            (4.42, 12.6),
            (4.56, x0),
        ],
        0,
    )
    h.nose(x0, half, front, YELLOW, 3.4, 26)
    bonnet = [
        (WIDE, DECK),
        (WIDE, 2.4),
        (WIDE, 2.98),
        (WIDE * 0.96, 3.14),
        (WIDE * 0.72, 3.27),
        (WIDE * 0.35, 3.38),
        (0, 3.4),
    ]
    h.part = 1
    h.nose(
        12.5,
        bonnet,
        through(
            [(DECK, 14.5), (2.9, 14.42), (3.1, 14.3), (3.25, 14.05), (3.36, 13.6), (3.4, 12.5)], 3
        ),
        YELLOW,
        3.6,
        28,
        run=0.5,
    )
    h.part = 0
    h.layer(4.1, 9.0, GREY, (-99, 12.3))
    h.mark("top", [(12.9, -1.4), (14.25, -1.2), (14.42, 0), (14.25, 1.2), (12.9, 1.4)], GREEN)
    h.layer(DECK, DECK + 0.09, RED)
    for a, b in ((11.0, 11.42), (11.5, 11.92), (12.02, 12.36)):
        h.window(rect(a, b, 3.2, 3.84, 0.06, 3), wide=0.035)
    h.door((10.35, 10.92), (DECK + 0.12, 3.95), out=WIDE)
    for s in (-1, 1):
        h.window(
            rect(*sorted((s * 0.08, s * 1.3)), 3.32, 3.86, 0.06, 3), 1, "front", wide=0.04, only=0
        )
        h.board("front", (s * 0.66, 4.13), 1, (0.66, 0.22), "6936", WHITE)
        wiper(t, (13.0, s * 0.6, 3.3), (12.88, s * 0.8, 3.66), (1, 0, 0.3))
    for z in (2.72, 2.95):
        spot, _ = h.spot("front", 0.0, z, 1)
        lamp(t, spot, (1, 0, 0), 0.1, CHROME, deep=0.06, proud=0.05)
    h.seam("front", rect(-0.34, 0.34, DECK + 0.1, 3.1, 0.05, 3), 1, 0.016, closed=True)
    h.letter("UP", "front", (0, 2.4), 0.16, RED, "narrow", 0.24)
    for s in (-1, 1):
        h.letter("6936", "front", (s * 0.86, 2.72), 0.2, RED, "narrow", 0.52)
    h.letter("UNION", "front", (-0.85, 2.38), 0.17, RED, "narrow", 0.66)
    h.letter("PACIFIC", "front", (0.86, 2.38), 0.17, RED, "narrow", 0.78)
    for face in ("left", "right"):
        h.letter("6936", face, (11.7, 2.55), 0.46, RED, "narrow", 1.25, 0.008, False)
    h.close()
    for s in (-1, 1):
        t.box((10.95, 12.4), sorted((s * WIDE, s * (WIDE + 0.13))), (3.06, 3.11), GREY, 0.01)
        grab(t, 10.28, s * WIDE, (2.0, 3.2), WHITE)
        grab(t, 14.0, s * 1.3, (1.95, 2.9), WHITE)
    for k, (y, way, long) in enumerate(
        ((-0.24, 1, 0.52), (0.0, 1, 0.44), (0.24, 1, 0.48), (-0.12, -1, 0.42), (0.12, -1, 0.42))
    ):
        horn(t, (11.6, y, 4.72 + 0.05 * (k % 2)), (way, 0, 0), long, 0.08)
    t.box((11.55, 11.65), (-0.32, 0.32), (4.52, 4.74), IRON)
    t.box((10.6, 11.2), (-0.5, 0.5), (4.52, 4.62), GREY.shaded(0.85), 0.03)


def top(t: Train) -> None:
    for x in (5.15, 2.41, 0.87, -0.68, -2.98, -4.53, -6.07, -8.81):
        fan(t, x, 0, 4.78, 0.58, SILVER, 0.16, 8, 4)
    for x in (4.0, -7.4):
        roof_box(t, (x - 0.4, x + 0.4), (-0.4, 0.4), (4.77, 4.95), BLACK.shaded(1.4), 0.05)
    for a, b in ((6.3, 8.4), (-13.6, -11.2)):
        roof_box(t, (a, b), (-0.62, 0.62), (4.5, 4.62), GREY.shaded(0.94), 0.06)
    for x in (9.0, 9.7):
        t.box((x, x + 0.5), (-0.7, 0.7), (4.53, 4.56), DARK)


def gear(t: Train) -> None:
    tank(t, (-6.0, 5.7), 1.42, (0.34, 1.2), GEAR.shaded(1.3), 0.32, 7)
    with t.both_sides():
        for a, b in ((-5.9, -0.3), (0.2, 5.6)):
            t.turned(
                (a, 1.2, 1.3),
                (9, 1.2, 1.3),
                [(0, 0.05), (0.05, 0.15), (b - a - 0.05, 0.15), (b - a, 0.05)],
                GEAR.shaded(1.5),
                14,
            )
    side = truck_frame(AXLES, 1.1, 0.7, 0.36, 0.48, 0.2, 0.03)
    for x in (9.91, -9.91):
        bogie(t, x, AXLES, 0.508, side, SILVER, y=1.02, thick=0.14, box=0.18, coils=[(u, 0.42, 0.82, 0.1) for u in (-1.98, -1.5, -0.24, 0.24, 1.5, 1.98)],
              plates=[[(-0.42, 1.08), (0.42, 1.08), (0.3, 0.78), (-0.3, 0.78)]], cylinders=[(2.05, 1.12, 1), (-2.05, 1.12, -1), (0.6, 1.12, 1), (-0.6, 1.12, -1)])  # fmt: skip


def engine() -> Train:
    t = Train()
    frame(t)
    hoods(t)
    cab(t)
    top(t)
    gear(t)
    return finish(t, "quick" in REST)


engine().save("eng_centennial")
