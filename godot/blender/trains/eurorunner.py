"""Siemens' Eurorunner ER20 of 2002 in the yellow and silver of its own hire fleet, Dispolok, 19.27 m over its buffers. After the old
game's `Eurorunner`: cabs in sulphur yellow, a dark cap over the windscreen that runs on over the roof, a silver body with ribbed grilles.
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
    horn,
    hoses,
    lamp,
    louvre,
    roof_box,
    section,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, Paint, Train, rect, rounded
from train_parts import screw_coupling

YELLOW = Paint((255, 232, 74))
SILVER = Paint((200, 205, 209))
CAP = Paint((54, 58, 65))
BLACK = Paint((34, 36, 38))
HALF, LOW = 1.435, 0.96


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.2, 4.18, 2.6, lean=0.04, n=12)
    x0 = 7.5
    h.body([-x0 + x0 * k / 6 for k in range(13)], half, SILVER)
    line = through(
        [
            (LOW, 9.02),
            (1.5, 9.08),
            (2.55, 9.02),
            (2.7, 8.98),
            (3.4, 8.62),
            (3.7, 8.42),
            (3.95, 8.14),
            (4.1, 7.86),
            (4.18, x0),
        ],
        3,
    )
    for way in (1, -1):
        h.nose(way * x0, half, lambda z, way=way: way * line(z), YELLOW, 4.2, 30)
    for way in (-1, 1):
        h.layer(LOW, 9.0, YELLOW, tuple(sorted((way * 6.1, way * 99))))
    h.mark("side", rect(-6.2, -3.45, LOW, 4.3), YELLOW, -1)
    h.mark("side", rect(3.45, 6.2, LOW, 4.3), YELLOW, 1)
    h.mark("top", rect(-6.2, -3.45, -1.45, -0.42), YELLOW)
    h.mark("top", rect(3.45, 6.2, 0.42, 1.45), YELLOW)
    for way in (-1, 1):
        a, b = sorted((way * 6.15, way * 99))
        h.mark("top", [(a, -0.98), (b, -0.98), (b, 0.98), (a, 0.98)], CAP)
        cap = rounded(
            [
                (-1.0, 2.5),
                (1.0, 2.5),
                (1.12, 3.0),
                (1.02, 3.98),
                (0.98, 4.3),
                (-0.98, 4.3),
                (-1.02, 3.98),
                (-1.12, 3.0),
            ],
            0.1,
            3,
        )
        h.mark("front", cap, CAP, way)
        h.window(
            rounded(
                [(-0.9, 2.62), (0.9, 2.62), (0.98, 3.0), (0.9, 3.5), (-0.9, 3.5), (-0.98, 3.0)],
                0.1,
                4,
            ),
            way,
            "front",
            wide=0.035,
        )
        h.mark(
            "front",
            rounded([(-1.02, 1.36), (1.02, 1.36), (0.98, 2.46), (-0.98, 2.46)], 0.08, 3),
            SILVER,
            way,
        )
        for s in (-1, 1):
            h.mark(
                "front", rect(*sorted((s * 0.52, s * 1.06)), 1.62, 1.84, 0.05, 3), BLACK, way, 0.02
            )
            for u, lens in (
                (0.66, Paint((250, 244, 218), "glass")),
                (0.9, Paint((190, 26, 24), "glass")),
            ):
                spot, _ = h.spot("front", s * u, 1.73, way)
                lamp(t, spot, (way, 0, 0), 0.08, CHROME, lens, deep=0.02, proud=0.02)
            wiper(t, (way * 9.02, s * 0.5, 2.58), (way * 8.85, s * 0.3, 3.0), (way, 0, 0.4))
        spot, _ = h.spot("front", 0.0, 3.68, way)
        lamp(t, spot, (way, 0, 0.3), 0.075, CHROME, deep=0.04, proud=0.02)
        h.letter("ER 20-010", "front" if way > 0 else "back", (0, 2.14), 0.13, BLACK, "gill", 0.8)
        a, b = sorted((way * 7.32, way * 7.98))
        h.window(rect(a, b, 2.62, 3.34, 0.07, 3), wide=0.04)
        a, b = sorted((way * 6.42, way * 7.1))
        h.door((a, b), (LOW + 0.05, 3.3), out=HALF)
        h.window(rect(a + 0.14, b - 0.14, 2.55, 3.18, 0.06, 3), wide=0.025)
    for x in (-3.45, -2.05, -0.65, 0.75, 2.15, 3.45, 4.8, -4.8):
        h.seam("side", [(x, LOW), (x, 3.3)], wide=0.016, paint=SILVER.shaded(0.5))
    for x in (-3.4, -1.4, 0.6):
        h.seam("top", [(x, -1.3), (x, 1.3)], wide=0.016, paint=SILVER.shaded(0.6))
    for face in ("left", "right"):
        h.letter("ER 20-010", face, (0.05, 1.28), 0.15, BLACK, "gill", 0.92)
        h.letter("DISPOLOK", face, (0.05, 2.3), 0.34, CAP, "gill", 2.1, 0.005, False)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        way = s
        for a in (3.6, 4.95):
            u = sorted((way * a, way * (a + 1.1)))
            louvre(
                t,
                face,
                s * HALF,
                (u[0], u[1]),
                (1.5, 3.16),
                YELLOW,
                15,
                upright=True,
                share=0.7,
                deep=0.03,
            )
            u = sorted((-way * (a - 1.2), -way * (a - 0.1)))
            louvre(
                t,
                face,
                s * HALF,
                (u[0], u[1]),
                (1.5, 3.16),
                SILVER,
                15,
                upright=True,
                share=0.7,
                deep=0.03,
            )
        for x in (6.34, 7.18, -6.34, -7.18):
            grab(t, x, s * HALF, (1.2, 2.3), CHROME)


def under(t: Train) -> None:
    t.box((-8.8, 8.8), (-1.25, 1.25), (0.8, LOW + 0.02), DARK)
    tank(t, (-2.6, 2.6), 1.3, (0.3, 0.98), GEAR.shaded(1.4), 0.12, 4)
    side = truck_frame((-1.35, 1.35), 0.92, 0.56, 0.36, 0.46)
    for x in (5.2, -5.2):
        bogie(
            t,
            x,
            (-1.35, 1.35),
            0.55,
            side,
            GEAR.shaded(1.5),
            y=1.02,
            thick=0.13,
            box=0.18,
            coils=[(u, 0.46, 0.9, 0.13) for u in (-0.4, 0.0, 0.4)],
            cylinders=[(0.95, 0.9, 1), (-0.95, 0.9, -1)],
        )
        with t.both_sides():
            t.tube((x - 0.2, 1.24, 0.78), (x + 1.1, 1.24, 0.86), 0.045, IRON, 10)
            t.tube((x + 0.5, 1.24, 0.8), (x + 1.1, 1.24, 0.86), 0.06, GEAR.shaded(1.8), 10)
    for way in (-1, 1):
        x = way * 9.02
        t.box(sorted((x, x - way * 0.2)), (-1.3, 1.3), (0.72, 1.3), BLACK, 0.03)
        for y in (-0.875, 0.875):
            t.buffer(x, y, 1.05, way, BLACK, 0.615, 0.24)
        screw_coupling(t, x, 1.02, way)
        hoses(t, x, 0.98, way, (-0.5, -0.36, 0.4, 0.54), 0.36)
        plough = Hull(t)
        plough.grid(
            [
                [(x - way * 0.35, -1.32, v), (x + way * r, 0, v), (x - way * 0.35, 1.32, v)]
                for v, r in ((0.16, 0.16), (0.42, 0.06), (0.74, 0.0))
            ],
            BLACK,
            (x - way * 2, 0, 0.4),
        )
        plough.close()
        for y in (-1, 1):
            steps(t, way * 6.76, y * HALF, (0.42, 0.7), GEAR.shaded(1.5), 0.56, 0.2, LOW)


def roof(t: Train) -> None:
    roof_box(t, (0.9, 4.5), (-0.78, 0.78), (4.1, 4.3), SILVER, 0.06)
    for x in (1.83, 3.52):
        fan(t, x, 0, 4.29, 0.64, CAP.shaded(1.2), 0.1, 9, 5)
    roof_box(t, (4.7, 5.9), (-0.5, 0.5), (4.12, 4.26), SILVER.shaded(0.88), 0.05)
    roof_box(t, (-3.4, 0.6), (-0.5, 0.5), (4.12, 4.24), SILVER.shaded(0.96), 0.05)
    t.box((-0.35, 0.3), (-0.28, 0.28), (4.23, 4.36), IRON, 0.02)
    for s in (1, -1):
        for k in range(5):
            a = 0.95 + 0.72 * k
            t.box((a, a + 0.5), sorted((s * 1.02, s * 1.2)), (3.98, 4.06), DARK, 0.01)
    for way in (-1, 1):
        for y in (-0.6, 0.6):
            horn(t, (way * 7.0, y, 4.24), (way, 0, 0), 0.4, 0.065, CHROME)
            t.box((way * 7.0 - 0.04, way * 7.0 + 0.04), (y - 0.04, y + 0.04), (4.12, 4.24), IRON)


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_eurorunner")
