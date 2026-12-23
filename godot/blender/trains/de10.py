"""The Japanese National Railways' DE10 of 1966, 14.15 m over its couplers and 3.97 m high. After the old game's `DE10`: vermilion under a
grey top with a white band all the way round, on five axles, three under the long hood and two under the short one.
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
    rail,
    roof_box,
    section,
    stack,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, Paint, Train, rect

RED = Paint((238, 82, 44))
GREY = Paint((132, 137, 142))
CREAM = Paint((250, 247, 236))
ENDS = Paint((104, 108, 112))
DECK, HOOD, CAB, TOP = 1.3, 1.18, 1.45, 3.12


def frame(t: Train) -> None:
    t.box((-6.5, 6.5), (-1.44, 1.44), (1.04, DECK), CREAM, 0.015)
    t.box((-6.45, 6.45), (-1.4, 1.4), (DECK, DECK + 0.01), GREY.shaded(0.6).as_("matte"))
    t.box((-6.3, 6.3), (-1.0, 1.0), (0.86, 1.06), DARK)
    for way in (-1, 1):
        x = way * 6.52
        t.box(sorted((x, x - way * 0.08)), (-1.44, 1.44), (0.6, DECK + 0.02), ENDS, 0.015)
        knuckle(t, x, 0.88, way)
        hoses(t, x, 0.9, way, (-0.62, -0.48, 0.48, 0.62), 0.36)
        for y in (-1, 1):
            t.sheet(
                "front",
                [(y * 0.6, 0.62), (y * 1.0, 0.62), (y * 0.96, 0.14), (y * 0.7, 0.14)],
                sorted((x - way * 0.2, x - way * 0.16)),
                IRON,
            )
            steps(t, way * 6.22, y * 1.44, (0.42, 0.72, 1.0), GREY, 0.46, 0.2, DECK)
            rail(
                t,
                [
                    (way * 6.44, y * 1.38, 0.62),
                    (way * 6.44, y * 1.38, 2.2),
                    (way * 6.44, y * 0.62, 2.2),
                    (way * 6.44, y * 0.62, DECK),
                ],
                CREAM,
                r=0.02,
            )
            rail(
                t,
                [
                    (way * 5.3, y * 1.38, DECK),
                    (way * 5.3, y * 1.38, 2.05),
                    (way * 4.7, y * 1.38, 2.05),
                    (way * 4.7, y * 1.38, DECK),
                ],
                CREAM,
                r=0.02,
            )
            lamp(
                t,
                (x + way * 0.02, y * 1.18, 1.14),
                (way, 0, 0),
                0.075,
                CHROME,
                Paint((190, 24, 22), "glass"),
                deep=0.04,
            )
        with t.fine():
            t.box(sorted((x, x + way * 0.03)), (-1.44, 1.44), (1.02, 1.06), CREAM)


def hood(t: Train, near: float, far: float) -> None:
    way = 1 if far > near else -1
    h = Hull(t)
    half = section(HOOD, DECK, TOP - 0.22, TOP, 3.0)
    front = through(
        [
            (DECK, far),
            (TOP - 0.34, far),
            (TOP - 0.14, far - way * 0.06),
            (TOP - 0.04, far - way * 0.2),
            (TOP, far - way * 0.4),
        ]
    )
    x0 = far - way * 0.4
    n = max(2, round(abs(x0 - near) / 1.3))
    h.body([near + (x0 - near) * k / n for k in range(n + 1)], half, RED)
    h.nose(x0, half, front, RED, 6.0, 24)
    h.layer(2.56, 2.72, CREAM)
    h.layer(2.72, 9.0, GREY)
    xs = [near + (x0 - near) * k / (n + 2) for k in range(n + 3)]
    hood_doors(h, HOOD, sorted(x for x in xs if x < 3.6), (DECK + 0.07, 2.52), CREAM)
    for k in range(1, n + 1):
        u = near + (x0 - near) * k / (n + 1)
        h.mark("side", rect(u - 0.03, u + 0.03, DECK, 2.9), CREAM.shaded(0.94))
        h.seam("top", [(u, -1.1), (u, 1.1)], wide=0.02, paint=GREY.shaded(0.7))
    for y in (-0.72, 0.72):
        spot, _ = h.spot("front", y, 2.86, way)
        lamp(t, spot, (way, 0, 0), 0.12, CHROME, deep=0.12, proud=0.05)
    h.letter("DE10 1001", "front" if way > 0 else "back", (0, 2.86), 0.13, CREAM, "gill", 0.92)
    h.close()
    spots = [(near + (x0 - near) * (0.12 + 0.3 * k), y) for k in range(3) for y in (-0.72, 0.72)]
    with t.fine():
        for x, y in spots:
            t.pipe(
                [
                    (x - 0.07, y, TOP - 0.05),
                    (x - 0.07, y, TOP + 0.06),
                    (x + 0.07, y, TOP + 0.06),
                    (x + 0.07, y, TOP - 0.05),
                ],
                0.013,
                CREAM,
                6,
                0.02,
            )


def cab(t: Train) -> None:
    h = Hull(t)
    half = section(CAB, DECK, 3.6, 3.9, 3.0)
    h.body([-3.4, -2.25, -1.12], half, RED, ends=(True, True))
    h.layer(3.62, 9.0, GREY)
    h.layer(2.56, 2.72, CREAM)
    for a in (-3.3, -2.58, -1.86):
        h.window(rect(a, a + 0.64, 2.8, 3.54, 0.05, 3), wide=0.035)
    for way in (-1, 1):
        for s in (-1, 1):
            h.window(
                rect(*sorted((s * 0.78, s * 1.32)), 2.8, 3.52, 0.05, 3), way, "front", wide=0.035
            )
            h.window(
                rect(*sorted((s * 0.24, s * 0.68)), 3.16, 3.52, 0.05, 3), way, "front", wide=0.035
            )
            wiper(
                t,
                (-2.26 + way * 1.15, s * 1.05, 2.8),
                (-2.26 + way * 1.15, s * 0.95, 3.15),
                (way, 0, 0),
            )
    for face in ("left", "right"):
        h.letter("DE10 1001", face, (-2.26, 2.3), 0.18, CREAM, "gill", 1.3, 0.005, False)
    h.door((-3.32, -2.76), (DECK + 0.04, 2.5), out=CAB, handle=CREAM)
    h.close()
    eaves = [(-1.53, 3.62), (-1.36, 3.82), (-0.95, 3.94), (0.95, 3.94), (1.36, 3.82), (1.53, 3.62)]
    t.loft(
        [
            [(x, y * k, z - d) for y, z in eaves]
            for x, k, d in (
                (-3.6, 0.97, 0.05),
                (-3.42, 1.0, 0.0),
                (-1.1, 1.0, 0.0),
                (-0.92, 0.97, 0.05),
            )
        ],
        GREY,
    )
    roof_box(t, (-2.55, -1.95), (-0.3, 0.3), (3.92, 4.02), GREY.shaded(0.9), 0.05)
    for y in (-0.55, 0.55):
        horn(t, (-1.6, y, 4.02), (1 if y > 0 else -1, 0, 0), 0.4, 0.07, CREAM)
        t.box((-1.64, -1.56), (y - 0.04, y + 0.04), (3.92, 4.02), IRON)
    for s in (-1, 1):
        for x in (-3.42, -1.08):
            grab(t, x + (0.04 if x < -2 else -0.04), s * CAB, (1.5, 2.6), CREAM)


def gear(t: Train) -> None:
    for s, face in ((1, "left"), (-1, "right")):
        for a in (3.58, 4.38, 5.18):
            louvre(
                t,
                face,
                s * HOOD,
                (a, a + 0.72),
                (1.42, 2.5),
                IRON,
                16,
                share=0.35,
                frame=RED,
                deep=0.02,
            )
            with t.fine():
                for k in range(1, 9):
                    x = a + 0.08 * k
                    t.box(
                        (x - 0.008, x + 0.008),
                        sorted((s * HOOD, s * (HOOD + 0.026))),
                        (1.42, 2.5),
                        IRON,
                    )
        louvre(t, face, s * HOOD, (0.8, 1.6), (2.76, 2.9), GREY, 3, share=0.5)
        t.box((-0.95, 2.6), sorted((s * HOOD, s * 1.42)), (1.62, 1.82), ENDS.shaded(0.7), 0.02)
        t.turned(
            (-1.9, s * 1.18, 0.78),
            (3, s * 1.18, 0.78),
            [(0, 0.05), (0.04, 0.2), (1.2, 0.2), (1.24, 0.05)],
            GEAR.shaded(1.4),
            16,
        )
    tank(t, (-0.55, 1.15), 1.25, (0.34, 1.04), GEAR, 0.16, 2)
    disc = Paint((92, 86, 80), "matte")
    side = truck_frame((-1.45, 0.0, 1.45), 0.92, 0.56, 0.36, 0.34)
    bogie(
        t,
        3.45,
        (-1.45, 0, 1.45),
        0.43,
        side,
        GEAR,
        y=0.96,
        thick=0.1,
        box=0.15,
        coils=[(u, 0.4, 0.86, 0.12) for u in (-0.95, -0.55, 0.55, 0.95)],
        wheel=disc,
    )
    side = truck_frame((-0.95, 0.95), 0.92, 0.56, 0.36, 0.34)
    bogie(
        t,
        -4.1,
        (-0.95, 0.95),
        0.43,
        side,
        GEAR,
        y=0.96,
        thick=0.1,
        box=0.15,
        coils=[(u, 0.4, 0.86, 0.12) for u in (-0.42, 0.42)],
        wheel=disc,
    )
    fan(t, 4.75, 0, TOP - 0.03, 0.7, GREY.shaded(0.72), 0.08, 10, 5)
    for x in (-0.72, -3.82):
        stack(t, x, 0.55, TOP - 0.05, 0.74, 0.19, GREY.shaded(0.95))
    for a, b in ((0.4, 2.2), (-5.7, -4.4)):
        t.box((a, b), (-0.7, 0.7), (TOP - 0.02, TOP + 0.03), GREY.shaded(1.08), 0.015)


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t, -1.12, 6.02)
    hood(t, -3.4, -6.02)
    cab(t)
    gear(t)
    return finish(t, "quick" in REST)


engine().save("eng_de10")
