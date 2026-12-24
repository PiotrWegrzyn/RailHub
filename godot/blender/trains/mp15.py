"""EMD's MP15 of 1974 as the Southern Pacific's 2691, 14.83 m over its couplers and 4.57 m high. After the old game's `MP15`: lark dark
grey with a scarlet nose, ends and frame line.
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
    bell,
    blomberg,
    finish,
    grab,
    hood_doors,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    pilot,
    rail,
    railing,
    section,
    steps,
    tank,
    through,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect

GREY = Paint((94, 104, 113))
RED = Paint((224, 60, 42))
TOP = Paint((92, 94, 96))
DECKING = Paint((84, 81, 78), "matte")
RAIL = Paint((196, 198, 200))
DECK, HOOD, CAB, HIGH = 1.5, 1.0, 1.48, 3.52


def frame(t: Train) -> None:
    t.box((-6.85, 6.85), (-1.5, 1.5), (DECK - 0.27, DECK), RED, 0.015)
    t.box((-6.8, 6.8), (-1.46, 1.46), (DECK, DECK + 0.01), DECKING)
    t.box((-6.2, 6.2), (-1.0, 1.0), (0.98, DECK - 0.24), DARK)
    for way in (-1, 1):
        x = way * 6.92
        pilot(t, x, way, 1.5, (0.56, DECK + 0.02), RED, False)
        knuckle(t, x, 0.88, way)
        hoses(t, x, 0.94, way, (-0.72, -0.56, 0.56, 0.72), 0.36)
        t.box(sorted((x + way * 0.02, x + way * 0.2)), (-1.4, 1.4), (0.5, 0.55), GEAR, 0.01)
        louvre(
            t,
            "front" if way > 0 else "back",
            x,
            (-1.35, -0.45),
            (0.98, 1.36),
            RED,
            7,
            upright=True,
            share=0.7,
            deep=0.02,
        )
        for y in (-1, 1):
            steps(t, way * 6.52, y * 1.5, (0.42, 0.72, 1.02, 1.3), GEAR, 0.56, 0.24, DECK)
            for u in (6.2, 6.86):
                rail(
                    t,
                    [
                        (way * u, y * 1.45, 0.7),
                        (way * u, y * 1.52, 0.8),
                        (way * u, y * 1.52, 2.35),
                        (way * u, y * 1.4, 2.5),
                        (way * u, y * 1.4, DECK),
                    ],
                    RAIL,
                    r=0.02,
                    bend=0.08,
                )
        railing(t, [(way * 6.82, -1.3), (way * 6.82, -0.42)], DECK, 1.0, IRON, 0.9)
        railing(t, [(way * 6.82, 1.3), (way * 6.82, 0.42)], DECK, 1.0, IRON, 0.9)
    for s in (-1, 1):
        railing(t, [(-3.4, s * 1.42), (6.1, s * 1.42)], DECK, 1.0, IRON, 1.5)


def hood(t: Train) -> None:
    h = Hull(t)
    half = section(HOOD, DECK, HIGH - 0.24, HIGH, 3.0)
    x0 = 5.85
    h.body([-3.6, -2.0, -0.4, 1.2, 2.8, 4.4, x0], half, GREY)
    h.nose(
        x0,
        half,
        through([(DECK, 6.02), (HIGH - 0.4, 6.02), (HIGH - 0.02, 6.02), (HIGH, x0)], 0),
        RED,
        9.0,
        22,
    )
    h.mark("side", rect(5.55, 6.2, DECK, 4.0), RED)
    h.mark("top", rect(5.55, 6.2, -1.1, 1.1), RED)
    hood_doors(h, HOOD, [-3.45 + 0.72 * k for k in range(13)], (DECK + 0.08, 2.5), IRON)
    hood_doors(h, HOOD, [-3.45 + 0.72 * k for k in range(13)], (2.56, 3.2), IRON)
    for x in (-3.0, -1.0, 0.4, 1.7, 2.75):
        h.seam("top", [(x, -0.95), (x, 0.95)], wide=0.018, paint=GREY.shaded(0.6))
    for face in ("left", "right"):
        h.letter("SOUTHERN", face, (2.5, 2.98), 0.34, WHITE, "gill", 2.3, 0.008, False)
        h.letter("PACIFIC", face, (2.5, 2.5), 0.34, WHITE, "gill", 1.95, 0.008, False)
        h.board("side", (5.05, 3.12), 1 if face == "left" else -1, (0.46, 0.2), "2691", WHITE)
    h.close()
    brow = [(6.0, 3.05), (6.3, 3.14), (6.34, 3.58), (6.2, 3.68), (5.7, 3.68), (5.7, 3.05)]
    t.sheet("side", brow, (-0.96, 0.96), RED, bevel=0.03)
    for y in (-0.15, 0.15):
        lamp(t, (6.33, y, 3.36), (1, 0, 0), 0.11, CHROME, deep=0.04, proud=0.04)
    for y in (-0.62, 0.62):
        lamp(t, (6.33, y, 3.36), (1, 0, 0), 0.085, CHROME, Paint((220, 60, 40), "glass"), deep=0.03)
    louvre(t, "front", 6.022, (-0.74, 0.74), (1.95, 3.02), RED, 14, share=0.5, frame=RED, deep=0.04)
    for s, face in ((1, "left"), (-1, "right")):
        for x in (-1.9, -0.95):
            for z in (1.72, 2.62):
                louvre(t, face, s * HOOD, (x, x + 0.7), (z, z + 0.52), GREY, 7, share=0.45)
        louvre(t, face, s * HOOD, (3.5, 4.5), (1.66, 2.3), GREY, 8, share=0.5)
        rail(
            t,
            [
                (-3.3, s * HOOD, 3.3),
                (-3.3, s * (HOOD + 0.09), 3.3),
                (5.4, s * (HOOD + 0.09), 3.3),
                (5.4, s * HOOD, 3.3),
            ],
            RAIL,
            r=0.016,
        )
        grab(t, 5.9, s * HOOD * 0.98, (1.7, 3.0), RAIL)
    louvre(
        t,
        "top",
        HIGH + 0.004,
        (2.9, 5.5),
        (-0.72, 0.72),
        TOP,
        24,
        upright=True,
        share=0.55,
        frame=TOP,
        deep=0.04,
    )
    t.box((-2.7, -0.42), (-0.68, 0.68), (HIGH - 0.06, 3.86), GREY.shaded(1.06), 0.04)
    for s, face in ((1, "left"), (-1, "right")):
        louvre(
            t,
            face,
            s * 0.68,
            (-2.6, -0.52),
            (3.58, 3.8),
            GREY,
            26,
            upright=True,
            share=0.45,
            deep=0.02,
        )
    for x in (0.1, 1.95):
        t.turned(
            (x, 0, HIGH - 0.03),
            (x, 0, 9),
            [(0, 0.2), (0.06, 0.2), (0.12, 0.15), (0.8, 0.13), (0.8, 0.09), (0.4, 0.09), (0.4, 0)],
            TOP.shaded(1.2),
            18,
            caps=False,
        )
    bell(t, (2.55, 0, HIGH + 0.06), 0.14)
    t.box((2.52, 2.58), (-0.2, 0.2), (HIGH - 0.01, HIGH + 0.08), IRON)


def cab(t: Train) -> None:
    h = Hull(t)
    shape = [(CAB, DECK), (CAB, 3.98), (0.7, 4.42), (0.0, 4.44)]
    h.body([-5.68, -4.6, -3.52], shape, GREY, ends=(True, True))
    h.mark("front", rect(-1.6, 1.6, DECK, 3.2), RED, -1)
    for a, b in ((-5.52, -5.2), (-5.06, -4.16), (-4.02, -3.7)):
        h.window(rect(a, b, 3.18, 3.86, 0.05, 3), wide=0.035)
    h.seam("side", [(-4.61, 3.18), (-4.61, 3.86)], wide=0.03, paint=GREY)
    for way in (-1, 1):
        for s in (-1, 1):
            h.window(
                rect(*sorted((s * 1.06, s * 1.34)), 2.95 if way < 0 else 3.0, 3.88, 0.05, 3),
                way,
                "front",
                wide=0.03,
            )
            h.window(
                rect(*sorted((s * 0.14, s * 0.76)), 3.6 if way > 0 else 3.3, 4.02, 0.05, 3),
                way,
                "front",
                wide=0.03,
            )
            wiper(
                t,
                (-4.6 + way * 1.08, s * 0.45, 3.6 if way > 0 else 3.3),
                (-4.6 + way * 1.08, s * 0.35, 3.86),
                (way, 0, 0),
            )
    for face in ("left", "right"):
        h.letter("2691", face, (-4.6, 2.5), 0.5, WHITE, "gill", 1.4, 0.008, False)
    h.close()
    t.loft(
        [
            [(x, y, z) for y, z in ((-1.62, 3.96), (-0.72, 4.46), (0.72, 4.46), (1.62, 3.96))]
            for x in (-5.86, -3.34)
        ],
        TOP,
    )
    for s in (-1, 1):
        t.box((-5.1, -4.1), sorted((s * CAB, s * (CAB + 0.13))), (3.04, 3.09), TOP, 0.01)
        t.face(
            [
                (-5.1, s * CAB, 3.9),
                (-4.1, s * CAB, 3.9),
                (-4.1, s * (CAB + 0.32), 3.74),
                (-5.1, s * (CAB + 0.32), 3.74),
            ],
            TOP,
            (0, 0, 1),
        )
        grab(t, -5.62, s * CAB, (1.8, 2.9), RAIL)
    for y in (-0.12, 0.12):
        lamp(t, (-5.69, y, 4.12), (-1, 0, 0), 0.09, CHROME, deep=0.04, proud=0.04)
    for k, y in enumerate((-0.32, -0.16, 0.0)):
        horn(t, (-4.5, y, 4.6), (1 if k < 2 else -1, 0, 0), 0.46 - 0.05 * k, 0.075)
    t.box((-4.54, -4.46), (-0.4, 0.08), (4.44, 4.6), IRON)


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t)
    cab(t)
    tank(t, (-1.55, 1.55), 1.36, (0.42, 1.2), GEAR.shaded(1.1), 0.18, 3)
    with t.both_sides():
        t.turned(
            (-1.5, 1.22, 1.3),
            (9, 1.22, 1.3),
            [(0, 0.05), (0.04, 0.12), (2.9, 0.12), (2.94, 0.05)],
            GEAR,
            12,
        )
    for x in (3.68, -3.68):
        blomberg(t, x, GEAR.shaded(1.7))
    return finish(t, "quick" in REST)


engine().save("eng_mp15")
