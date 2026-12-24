"""The 0 series, the Shinkansen of 1964 that opened the Tokaido line: `eng_shinkansen` leads, `unit_shinkansen_0` is a middle car of 25 m
and `tail_shinkansen` the last one. After the old game's `Series0` for its paint, windows, roof and pantograph.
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
    LENS,
    Hull,
    bogie,
    diamond_pan,
    finish,
    gangway,
    louvre,
    roof_box,
    save_all,
    section,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, Paint, Train, circle, rect, rounded

IVORY = Paint((250, 246, 232), "gloss")
BLUE = Paint((48, 90, 176), "gloss")
ROOF = Paint((184, 191, 196))
BACK, TIP, HALF, LOW = -12.38, 12.35, 1.69, 0.36
WINDOWS = [-9.68 + 1.683 * k for k in range(8)]


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.25, 4.02, 2.5, hip=1.52, low=0.95, lean=0.06)
    x0 = 7.3
    h.body([BACK + (x0 - BACK) * k / 12 for k in range(13)], half, IVORY, ends=(True, False))
    screen = through(
        [(LOW, 8.4), (3.3, 8.7), (3.42, 9.35), (3.5, 9.3), (3.95, 8.55), (4.0, 8.3), (4.02, x0)], 0
    )
    h.nose(x0, half, screen, IVORY, 2.5, 28)

    def wide(z: float) -> float:
        return HALF if z < 2.0 else HALF * max(0.0, 1 - ((z - 2.0) / 1.52) ** 2.3) ** 0.5

    levels = [LOW + (2.0 - LOW) * k / 10 for k in range(10)] + [
        2.0 + 1.52 * math.sin(math.pi / 2 * k / 16) for k in range(17)
    ]
    line = through(
        [
            (LOW, 11.75),
            (1.0, 12.12),
            (1.6, 12.32),
            (2.0, TIP),
            (2.4, 12.2),
            (2.8, 11.75),
            (3.1, 11.1),
            (3.35, 10.2),
            (3.48, 9.2),
            (3.52, 8.2),
        ]
    )
    h.part = 1
    h.nose(
        8.2,
        [(wide(z) * (1.0 if z > 0.9 else 0.9 + 0.1 * (z - LOW) / 0.54), z) for z in levels],
        line,
        IVORY,
        2.1,
        34,
        run=0.7,
    )
    h.part = 0
    h.layer(LOW, 1.34, BLUE)
    head = [
        (BACK - 0.1, 2.25),
        (6.4, 2.25),
        *[
            (6.4 + 0.43 * math.cos(a), 2.68 + 0.43 * math.sin(a))
            for a in (math.radians(-80 + 20 * k) for k in range(9))
        ],
        (6.4, 3.11),
        (BACK - 0.1, 3.11),
    ]
    h.mark("side", head, BLUE)
    h.mark("side", rect(BACK, 7.2, 3.3, 3.37), BLUE)
    h.mark("side", rect(BACK - 0.1, 7.25, 3.52, 4.4), ROOF)
    h.mark("top", rect(BACK - 0.1, 7.25, -1.5, 1.5), ROOF)
    for a in WINDOWS:
        h.window(rect(a, a + 1.33, 2.38, 3.0, 0.14, 4), wide=0.03)
    h.window(rect(3.79, 4.32, 2.38, 3.0, 0.14, 4), wide=0.03)
    for a, b, c, d in (
        (-11.62, -10.9, -11.42, -11.1),
        (4.72, 5.4, 4.9, 5.22),
        (5.62, 6.2, 5.77, 6.05),
    ):
        h.door((a, b), (1.05, 3.2), out=HALF, handle=CHROME)
        h.window(rect(c, d, 2.37, 3.02, 0.08, 3), wide=0.02)
    for s in (-1, 1):
        pane = [(s * 0.05, 3.5), (s * 0.98, 3.44), (s * 1.0, 3.76), (s * 0.05, 3.84)]
        h.window(pane if s > 0 else pane[::-1], 1, "front", wide=0.04, only=0)
    h.window([(8.05, 3.36), (8.85, 3.36), (8.62, 3.72), (8.05, 3.76)], wide=0.035)
    h.seam("front", circle(0, 2.05, 0.78, 36), 1, 0.018, IVORY.shaded(0.55), True)
    h.seam("front", circle(0, 2.05, 0.6, 30), 1, 0.01, IVORY.shaded(0.7), True)
    for y in (-1.02, 1.02):
        h.mark("front", circle(y, 1.74, 0.23, 22), CHROME, 1)
        h.mark("front", circle(y, 1.74, 0.19, 22), LENS, 1)
        h.mark("front", rect(y - 0.19, y + 0.19, 1.73, 1.75), GEAR, 1)
        wiper(t, (9.3, y * 0.35, 3.5), (8.95, y * 0.6, 3.74), (1, 0, 0.8))
    for x in (-10.4, -6.6, -2.4, 1.6, 7.0):
        h.seam("side", [(x, LOW), (x, 1.3)], wide=0.012)
    for k in range(17):
        h.seam(
            "top",
            [(-8.4 + 0.92 * k, -1.45), (-8.4 + 0.92 * k, 1.45)],
            wide=0.014,
            paint=ROOF.shaded(0.8),
        )
    h.mark("front", rect(-0.62, 0.62, 1.0, 3.3), BELLOWS, -1, 0.12)
    for face in ("left", "right"):
        h.letter("21-25", face, (-12.0, 1.75), 0.12, BLUE, "gill", 0.42)
    h.close()
    cone = [(6.95, 3.98), (7.55, 3.98), (7.2, 4.34), (7.08, 4.34)]
    t.sheet("side", rounded(cone, 0.03, 2), (-0.05, 0.05), IVORY, bevel=0.015)


def cooling(t: Train, span: tuple[float, float], n: int) -> None:
    """The casing of the air conditioning along the roof, its louvres and the light panels beside it."""
    t.loft(
        [
            [
                (x, y, z)
                for y, z in (
                    (-0.98, 3.86),
                    (-0.86, 4.14),
                    (-0.7, 4.2),
                    (0.7, 4.2),
                    (0.86, 4.14),
                    (0.98, 3.86),
                )
            ]
            for x in span
        ],
        ROOF,
    )
    first = sum(span) / 2 - (n * 1.66 - 0.56) / 2
    for k in range(n):
        x = first + 1.66 * k
        louvre(
            t,
            "top",
            4.202,
            (x, x + 1.1),
            (-0.55, 0.55),
            ROOF.shaded(0.92),
            8,
            upright=True,
            share=0.75,
            deep=0.02,
        )
        for s in (-1, 1):
            roof_box(
                t,
                (x, x + 1.2),
                tuple(sorted((s * 1.02, s * 1.3))),
                (3.7, 3.88),
                IVORY.shaded(0.97),
                0.05,
            )


def roof(t: Train) -> None:
    cooling(t, (-8.7, 6.4), 9)
    for s in (-1, 1):
        shield = [(-12.2, 3.7), (-12.05, 4.42), (-9.35, 4.42), (-8.85, 3.7)]
        t.sheet("side", shield, sorted((s * 1.16, s * 1.24)), IVORY, bevel=0.01)
        louvre(
            t,
            "left" if s > 0 else "right",
            s * 1.24,
            (-11.6, -9.7),
            (3.95, 4.3),
            IVORY,
            6,
            upright=True,
            share=0.3,
        )
    t.box((-12.3, -8.8), (-1.1, 1.1), (3.85, 4.06), ROOF.shaded(0.8), 0.02)
    diamond_pan(t, -10.5, 4.06, 1.35, Paint((196, 200, 204), "metal"), 0.52, 0.72, 0.9)


def under(t: Train) -> None:
    side = truck_frame((-1.25, 1.25), 0.9, 0.56, 0.34, 0.4)
    for x in (8.0, -8.9):
        bogie(
            t,
            x,
            (-1.25, 1.25),
            0.455,
            side,
            GEAR,
            y=0.98,
            thick=0.1,
            box=0.15,
            coils=[(u, 0.4, 0.74, 0.1) for u in (-0.3, 0.3)],
        )
    t.box((BACK + 0.1, 9.4), (-1.35, 1.35), (0.5, 1.0), DARK)
    gangway(t, BACK, -1, 0.85, (1.0, 3.4), BELLOWS, 0.3, 4)
    plough = Hull(t)
    rows = [
        [
            (10.4, -1.42 * w, z),
            (11.3 + r * 0.5, -1.0 * w, z),
            (11.75 + r, 0, z),
            (11.3 + r * 0.5, 1.0 * w, z),
            (10.4, 1.42 * w, z),
        ]
        for z, r, w in ((0.14, 0.22, 0.98), (0.3, 0.12, 1.0), (0.6, 0.0, 1.0))
    ]
    plough.grid(rows, BLUE.shaded(0.85), (9, 0, 0.4))
    plough.close()


def leading_car() -> Train:
    t = Train()
    shell(t)
    roof(t)
    under(t)
    return t


def middle_car() -> Train:
    t = Train()
    h = Hull(t)
    end = 12.15
    half = section(HALF, LOW, 3.25, 4.02, 2.5, hip=1.52, low=0.95, lean=0.06)
    h.body([-end + 2 * end * k / 12 for k in range(13)], half, IVORY, ends=(True, True))
    h.layer(LOW, 1.34, BLUE)
    h.layer(2.25, 3.11, BLUE)
    h.mark("side", rect(-end, end, 3.3, 3.37), BLUE)
    h.mark("side", rect(-end - 0.1, end + 0.1, 3.52, 4.4), ROOF)
    h.mark("top", rect(-end - 0.1, end + 0.1, -1.5, 1.5), ROOF)
    for k in range(11):
        a = -9.08 + 1.683 * k
        h.window(rect(a, a + 1.33, 2.38, 3.0, 0.14, 4), wide=0.03)
    for s in (-1, 1):
        a, b = sorted((s * 10.2, s * 10.92))
        h.door((a, b), (1.05, 3.2), out=HALF, handle=CHROME)
        h.window(rect(a + 0.2, b - 0.2, 2.37, 3.02, 0.08, 3), wide=0.02)
        h.mark("front", rect(-0.62, 0.62, 1.0, 3.3), BELLOWS, s, 0.12)
    for x in (-9.6, -6.0, -2.0, 2.0, 6.0, 9.6):
        h.seam("side", [(x, LOW), (x, 1.3)], wide=0.012)
    for k in range(25):
        x = -11.4 + 0.95 * k
        h.seam("top", [(x, -1.45), (x, 1.45)], wide=0.014, paint=ROOF.shaded(0.8))
    for face in ("left", "right"):
        h.letter("26-25", face, (-11.55, 1.75), 0.12, BLUE, "gill", 0.42)
    h.close()
    cooling(t, (-11.5, 11.5), 13)
    side = truck_frame((-1.25, 1.25), 0.9, 0.56, 0.34, 0.4)
    for x in (8.75, -8.75):
        bogie(
            t,
            x,
            (-1.25, 1.25),
            0.455,
            side,
            GEAR,
            y=0.98,
            thick=0.1,
            box=0.15,
            coils=[(u, 0.4, 0.74, 0.1) for u in (-0.3, 0.3)],
        )
    t.box((-end + 0.1, end - 0.1), (-1.35, 1.35), (0.5, 1.0), DARK)
    for s in (-1, 1):
        gangway(t, s * end, s, 0.85, (1.0, 3.4), BELLOWS, 0.3, 4)
    return t


save_all(
    {
        "eng_shinkansen": lambda: finish(leading_car(), "quick" in REST),
        "unit_shinkansen_0": lambda: finish(middle_car(), "quick" in REST),
        "tail_shinkansen": lambda: finish(trailing(leading_car()), "quick" in REST),
    }
)
