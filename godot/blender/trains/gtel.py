"""The Union Pacific's third gas turbine of 1958, the "Big Blow" X-18: the cab unit (`eng_gtel`), the turbine unit behind it
(`unit_gtel_0`) and its fuel tender (`unit_gtel_1`), 50.6 m in all. After the old game's `GasTurbine`, `TurbineUnit` and `TurbineTender`.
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
    gangway,
    grab,
    hood_doors,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    railing,
    roof_box,
    section,
    steps,
    through,
    truck_frame,
    up_shield,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect

YELLOW = Paint((252, 180, 40))
RED = Paint((196, 36, 32))
ROOF = Paint((150, 154, 158))
SILVER = Paint((158, 162, 166))
SILL = Paint((120, 124, 130))
GREEN = Paint((58, 104, 64))
PILOT = Paint((88, 91, 96))
HALF, LOW = 1.55, 1.22
AXLES = (-2.21, 0.0, 2.21)


def body(xs: list[float], ends: tuple[bool, bool]) -> tuple[Train, Hull]:
    t = Train()
    h = Hull(t)
    h.body(xs, section(HALF, LOW, 3.86, 4.24, 2.8), YELLOW, ends=ends)
    return t, h


def liveries(h: Hull, sill: bool) -> None:
    h.layer(3.84, 3.91, RED)
    h.layer(3.91, 9.0, ROOF)
    h.layer(1.38, 1.45, RED)
    if sill:
        h.layer(LOW, 1.38, SILL)


def trucks(t: Train, places: tuple[float, float]) -> None:
    side = truck_frame(AXLES, 1.0, 0.68, 0.36, 0.5, 0.22, 0.02)
    for x in places:
        bogie(t, x, AXLES, 0.508, side, SILVER, y=1.02, thick=0.13, box=0.18, coils=[(u, 0.38, 0.8, 0.075) for u in (-1.32, -1.1, -0.88, 0.88, 1.1, 1.32)],
              plates=[[(-1.55, 0.5), (-1.55, 0.36), (-0.65, 0.36), (-0.65, 0.5)], [(0.65, 0.5), (0.65, 0.36), (1.55, 0.36), (1.55, 0.5)]])  # fmt: skip
        with t.both_sides():
            for u in (-2.68, 2.68):
                t.box((x + u - 0.05, x + u + 0.05), (1.1, 1.2), (0.3, 0.9), SILVER, 0.01)


def cab_unit() -> Train:
    x0 = 8.1
    t, h = body([-10.0, *(-10.0 + 2.2 * k for k in range(1, 8)), x0], (True, False))
    half = section(HALF, LOW, 3.86, 4.24, 2.8)
    brow = through(
        [(LOW, 8.75), (3.2, 8.75), (3.35, 8.72), (4.02, 8.5), (4.12, 8.42), (4.2, 8.3), (4.24, x0)],
        0,
    )
    h.nose(x0, half, brow, YELLOW, 4.0, 26)
    bonnet = [
        (HALF, LOW),
        (HALF, 2.0),
        (HALF, 2.7),
        (HALF * 0.985, 2.95),
        (HALF * 0.93, 3.12),
        (HALF * 0.75, 3.27),
        (HALF * 0.4, 3.35),
        (0, 3.37),
    ]
    h.part = 1
    h.nose(
        8.4,
        bonnet,
        through(
            [
                (LOW, 10.05),
                (2.4, 9.98),
                (2.8, 9.85),
                (3.05, 9.65),
                (3.2, 9.4),
                (3.3, 9.05),
                (3.37, 8.4),
            ],
            4,
        ),
        YELLOW,
        2.4,
        28,
        run=0.6,
    )
    h.part = 0
    liveries(h, False)
    h.layer(3.84, 9.0, YELLOW, (5.85, 99))
    h.mark("side", rect(5.8, 5.9, 3.84, 4.4), YELLOW)
    h.mark("top", [(8.62, -1.24), (9.42, -0.95), (9.75, 0), (9.42, 0.95), (8.62, 1.24)], GREEN)
    for a, b in ((7.55, 8.04), (8.1, 8.5)):
        h.window(rect(a, b, 3.08, 3.68, 0.05, 3), wide=0.035)
    h.window(rect(7.0, 7.34, 3.08, 3.6, 0.05, 3), wide=0.03)
    h.door((6.88, 7.46), (1.46, 3.78), out=HALF)
    for s in (-1, 1):
        h.window(
            rect(*sorted((s * 0.06, s * 1.24)), 3.42, 4.0, 0.06, 3), 1, "front", wide=0.04, only=0
        )
        h.board("side", (9.5, 2.66), s, (0.62, 0.24), "X-18", WHITE, RUBBER)
    spot, _ = h.spot("front", 0.0, 3.05, 1)
    lamp(t, spot + type(spot)((0.0, 0, 0.12)), (1, 0, 0.02), 0.17, YELLOW, deep=0.5, proud=0.14)
    for words, z, long in (("UNION", 2.52, 0.8), ("PACIFIC", 2.3, 1.05)):
        h.letter(words, "front", (0, z), 0.16, RED, "gill", long, fine=False)
    wing = [
        (-0.95, 2.1),
        (-0.3, 2.06),
        (0.3, 2.06),
        (0.95, 2.1),
        (0.7, 1.9),
        (0.3, 1.78),
        (-0.3, 1.78),
        (-0.7, 1.9),
    ]
    h.mark("front", wing, Paint((150, 176, 206)), 1)
    up_shield(h, "front", (0, 1.95), 0.5)
    for s in (-1, 1):
        a, b = sorted((s * 0.72, s * 1.3))
        h.lay("front", rect(a, b, 1.5, 1.52), RED, 1)
    for face in ("left", "right"):
        h.letter("UNION", face, (1.7, 3.12), 0.56, RED, "gill", 3.1, 0.006, False)
        h.letter("PACIFIC", face, (1.7, 2.35), 0.56, RED, "gill", 3.9, 0.006, False)
        h.letter("18", face, (7.95, 2.4), 0.46, RED, "gill", 0.56, 0.006, False)
        up_shield(h, face, (5.5, 2.75), 1.05)
        for x in (-8.4, -0.9):
            h.lay("side", rect(x, x + 0.16, 3.3, 3.46), DARK, 1 if face == "left" else -1)
    hood_doors(h, HALF, (-8.2, -7.35), (1.5, 3.7))
    h.seam("side", rect(-7.3, -2.6, 1.55, 3.2), wide=0.016, closed=True)
    h.mark("front", rect(-0.5, 0.5, 1.5, 3.5), DARK, -1, 0.1)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        louvre(t, face, s * HALF, (-7.2, -2.7), (1.65, 3.1), YELLOW, 11, share=0.55, deep=0.03)
        with t.fine():
            for k in range(1, 10):
                x = -7.2 + 0.45 * k
                t.box((x, x + 0.03), sorted((s * HALF, s * (HALF + 0.035))), (1.65, 3.1), YELLOW)
        for x in (6.78, 7.56):
            grab(t, x, s * HALF, (1.6, 2.9), CHROME)
        steps(t, 7.17, s * 1.52, (0.5, 0.78, 1.06), SILVER, 0.6, 0.16, LOW)
        wiper(t, (8.74, s * 0.6, 3.4), (8.62, s * 0.75, 3.78), (1, 0, 0.3))
        for x0_, x1, z in ((-0.4, 1.4, 0.98), (2.0, 3.0, 1.0), (-3.4, -2.4, 1.0)):
            t.turned(
                (x0_, s * 1.25, z),
                (9, s * 1.25, z),
                [(0, 0.05), (0.05, 0.16), (x1 - x0_ - 0.05, 0.16), (x1 - x0_, 0.05)],
                SILVER,
                14,
            )
    t.box((-2.4, 2.2), (-1.3, 1.3), (0.55, 0.9), SILVER.shaded(0.9), 0.04)
    louvre(t, "right", -1.3, (-2.2, 2.0), (0.58, 0.86), SILVER, 26, upright=True, share=0.5)
    louvre(t, "left", 1.3, (-2.2, 2.0), (0.58, 0.86), SILVER, 26, upright=True, share=0.5)
    t.box((-9.9, 9.6), (-1.35, 1.35), (0.98, LOW + 0.02), DARK)
    apron = Hull(t)
    apron.nose(
        8.75,
        [(1.48, z) for z in (0.2, 0.5, 0.8, 1.05, 1.24)],
        through([(0.2, 10.3), (0.75, 10.24), (1.24, 10.1)], 0),
        PILOT,
        2.8,
        22,
    )
    apron.mark("front", rect(-0.4, 0.4, 0.62, 1.12, 0.05, 3), DARK, 1, 0.12)
    apron.close()
    knuckle(t, 10.05, 0.88, 1)
    hoses(t, 10.2, 0.7, 1, (-0.6, 0.6, 0.74), 0.3)
    knuckle(t, -10.02, 0.88, -1)
    gangway(t, -10.0, -1, 0.52, (1.4, 3.6), RUBBER, 0.24, 3)
    trucks(t, (6.4, -6.4))
    for x in (-7.3, -5.55, -3.8, -2.05):
        roof_box(t, (x - 0.8, x + 0.8), (-0.78, 0.78), (4.18, 4.33), ROOF.shaded(0.72), 0.05)
        with t.fine():
            for k in range(1, 4):
                t.box((x - 0.8 + 0.4 * k, x - 0.78 + 0.4 * k), (-0.72, 0.72), (4.33, 4.336), DARK)
    roof_box(t, (-0.75, 0.15), (-0.7, 0.7), (4.18, 4.38), Paint((136, 116, 104)), 0.04)
    for a, b, n in ((1.4, 5.5, 3), (-9.6, -8.35, 1)):
        hatch(t, a, b, n)
    roof_box(t, (6.4, 7.8), (-0.6, 0.6), (4.18, 4.32), YELLOW, 0.05)
    for y in (-0.95, 0.95):
        horn(t, (7.4, y * 0.85, 4.28), (1, 0, 0), 0.4, 0.07, Paint((60, 60, 64), "iron"))
    return finish(t, "quick" in REST)


def hatch(t: Train, a: float, b: float, n: int) -> None:
    """A raised part of the roof with screens in its slanting sides, over the radiators and the intakes."""
    low = [(a, -1.24, 4.05), (b, -1.24, 4.05), (b, 1.24, 4.05), (a, 1.24, 4.05)]
    high = [(a, -0.78, 4.56), (b, -0.78, 4.56), (b, 0.78, 4.56), (a, 0.78, 4.56)]
    t.loft([low, high], ROOF)
    step = (b - a) / n
    for s in (-1, 1):
        for k in range(n):
            u0, u1 = a + 0.12 + k * step, a + (k + 1) * step - 0.12
            corners = [
                (u, s * (1.24 - 0.46 * share + 0.006), 4.05 + 0.51 * share + 0.006)
                for u, share in ((u0, 0.12), (u1, 0.12), (u1, 0.9), (u0, 0.9))
            ]
            t.face(corners, DARK, (0, s, 1))
            with t.fine():
                for j in range(8):
                    u = u0 + (u1 - u0) * (j + 0.5) / 8
                    t.bar(
                        [
                            (u, s * (1.24 - 0.46 * 0.12 + 0.01), 4.05 + 0.51 * 0.12 + 0.01),
                            (u, s * (1.24 - 0.46 * 0.9 + 0.01), 4.05 + 0.51 * 0.9 + 0.01),
                        ],
                        0.03,
                        0.012,
                        ROOF,
                        (0, s, 1),
                    )


def turbine_unit() -> Train:
    t, h = body([-10.0 + 2.0 * k for k in range(11)], (True, True))
    liveries(h, True)
    for face in ("left", "right"):
        up_shield(h, face, (7.1, 2.75), 1.15)
        h.letter("18 B", face, (-8.0, 2.55), 0.46, RED, "gill", 1.5, 0.006, False)
        for x in (-6.0, 8.6):
            h.lay("side", rect(x, x + 0.16, 3.3, 3.46), DARK, 1 if face == "left" else -1)
    hood_doors(h, HALF, (-9.7, -9.05), (1.5, 3.7))
    hood_doors(h, HALF, (9.05, 9.7), (1.5, 3.7))
    hood_doors(h, HALF, (-1.3, -0.4, 0.5), (1.5, 3.7))
    hood_doors(h, HALF, (2.3, 3.0), (1.5, 3.7))
    h.mark("side", rect(-4.6, -1.6, 1.55, 3.6), YELLOW.shaded(0.9), 0, 0.03)
    h.seam("side", [(-3.1, 1.55), (-3.1, 3.6)], wide=0.03)
    h.seam("side", [(-4.6, 2.55), (-1.6, 2.55)], wide=0.03)
    for way in (-1, 1):
        h.mark("front", rect(-0.5, 0.5, 1.5, 3.5), DARK, way, 0.1)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        for a, b, z0, z1 in (
            (0.9, 1.75, 1.65, 2.5),
            (0.9, 1.75, 2.7, 3.55),
            (3.3, 4.1, 1.65, 2.5),
            (3.3, 4.1, 2.7, 3.55),
            (4.25, 5.1, 1.6, 3.6),
            (5.15, 6.0, 1.6, 3.6),
        ):
            louvre(
                t, face, s * HALF, (a, b), (z0, z1), YELLOW, round((z1 - z0) / 0.085), share=0.45
            )
        for x in (-9.45, 9.45):
            steps(t, x, s * 1.52, (0.5, 0.78, 1.06), SILVER, 0.5, 0.16, LOW)
        for x in (-2.6, -1.4, 0.0, 1.3):
            t.turned(
                (x, s * 1.2, 1.0),
                (x + 9, s * 1.2, 1.0),
                [(0, 0.05), (0.04, 0.15), (0.86, 0.15), (0.9, 0.05)],
                SILVER.shaded(0.9),
                12,
            )
    t.box((-9.9, 9.9), (-1.35, 1.35), (0.98, LOW + 0.02), DARK)
    t.box((-2.6, 2.6), (-1.2, 1.2), (0.62, 1.0), GEAR.shaded(1.4), 0.03)
    trucks(t, (6.4, -6.4))
    for way in (-1, 1):
        knuckle(t, way * 10.02, 0.88, way)
        hoses(t, way * 10.0, 0.9, way, (-0.6, 0.6), 0.4)
        gangway(t, way * 10.0, way, 0.52, (1.4, 3.6), RUBBER, 0.24, 3)
    hatch(t, 6.7, 8.5, 1)
    hatch(t, 4.0, 6.2, 2)
    roof_box(t, (-7.8, -5.4), (-0.6, 0.6), (4.18, 4.42), ROOF.shaded(0.9), 0.05)
    t.box((-5.0, -1.9), (-0.72, 0.72), (4.15, 4.67), SILVER, 0.03)
    louvre(
        t,
        "top",
        4.675,
        (-4.85, -2.05),
        (-0.6, 0.6),
        IRON,
        9,
        upright=True,
        share=0.35,
        frame=SILVER,
        deep=0.04,
    )
    t.turned(
        (-0.4, -1.05, 4.5),
        (-0.4, 1.05, 4.5),
        [(0, 0.0), (0, 0.24), (0.03, 0.26), (2.07, 0.26), (2.1, 0.24), (2.1, 0)],
        SILVER,
        22,
    )
    return finish(t, "quick" in REST)


def tender() -> Train:
    t = Train()
    h = Hull(t)
    half = [
        (1.2, 1.28),
        (1.42, 1.5),
        (1.54, 1.85),
        (1.56, 2.3),
        (1.54, 2.75),
        (1.42, 3.15),
        (1.2, 3.4),
        (0.8, 3.58),
        (0.4, 3.64),
        (0.0, 3.65),
    ]
    shrink = lambda k: [(y * k, 2.45 + (z - 2.45) * k) for y, z in half]
    h.body(
        [-4.95, -4.86, -4.6, -2.3, 0.0, 2.3, 4.6, 4.86, 4.95],
        lambda x: shrink(1.0 if abs(x) < 4.7 else 0.96 if abs(x) < 4.9 else 0.88),
        YELLOW,
        ends=(True, True),
    )
    for x in (-3.4, -1.7, 0.0, 1.7, 3.4):
        h.seam("side", [(x, 1.2), (x, 3.6)], wide=0.014, paint=YELLOW.shaded(0.62))
        h.seam("top", [(x, -1.5), (x, 1.5)], wide=0.014, paint=YELLOW.shaded(0.62))
    for face in ("left", "right"):
        h.letter(
            "UNION PACIFIC", face, (0.0, 2.35), 0.62, RED, "gill", 6.4, 0.006, False, wrap=True
        )
    h.close()
    t.box((-5.0, 5.0), (-1.16, 1.16), (0.96, 1.3), SILL, 0.02)
    t.box((-4.6, 4.7), (-0.5, 0.5), (3.6, 3.68), SILL.shaded(0.85), 0.01)
    for x in (-3.6, 0.0, 3.4):
        roof_box(t, (x - 0.35, x + 0.35), (-0.36, 0.36), (3.66, 3.86), SILVER, 0.05)
    for y in (-0.52, 0.52):
        railing(t, [(-4.6, y), (4.7, y)], 3.62, 0.62, SILVER, 1.0, 0.016, True)
    for way in (-1, 1):
        with t.fine():
            for y in (0.62, 0.98):
                t.pipe(
                    [
                        (way * 5.08, -y * way, 0.5),
                        (way * 5.08, -y * way, 3.4),
                        (way * 4.6, -y * way, 4.1),
                    ],
                    0.02,
                    SILVER,
                    6,
                )
            for k in range(10):
                t.tube(
                    (way * 5.08, -0.62 * way, 0.62 + 0.3 * k),
                    (way * 5.08, -0.98 * way, 0.62 + 0.3 * k),
                    0.013,
                    SILVER,
                    6,
                )
        knuckle(t, way * 5.05, 0.88, way)
        hoses(t, way * 5.0, 0.95, way, (-0.6, 0.6), 0.4)
        with t.both_sides():
            t.turned(
                (way * 1.9, 1.14, 1.1),
                (way * 9, 1.14, 1.1),
                [(0, 0.05), (0.04, 0.17), (0.7, 0.17), (0.74, 0.05)],
                WHITE.shaded(0.85),
                14,
            )
    side = truck_frame((-1.55, 0, 1.55), 0.96, 0.66, 0.36, 0.4, 0.2, 0.02)
    for x in (2.95, -2.95):
        bogie(
            t,
            x,
            (-1.55, 0, 1.55),
            0.47,
            side,
            SILVER,
            y=1.0,
            thick=0.12,
            box=0.17,
            coils=[(u, 0.38, 0.76, 0.075) for u in (-0.95, -0.75, -0.55, 0.55, 0.75, 0.95)],
        )
    return finish(t, "quick" in REST)


for name, make in (("eng_gtel", cab_unit), ("unit_gtel_0", turbine_unit), ("unit_gtel_1", tender)):
    make().save(name)
