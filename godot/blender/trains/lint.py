"""An end car of Alstom's Coradia LINT of 1999 as Arriva runs it in Jutland: half of a LINT 41, 20.9 m of its 41.8. After the old game's
`Lint`: turquoise with a thin yellow line, the big raked windscreen in a broad white frame.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    BELLOWS,
    CHROME,
    DARK,
    GEAR,
    IRON,
    RUBBER,
    Hull,
    bogie,
    fan,
    finish,
    gangway,
    lamp,
    louvre,
    section,
    stack,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect, rounded

TURQUOISE = Paint((66, 186, 200), "gloss")
FRAME = Paint((246, 244, 234), "gloss")
ROOF = Paint((128, 134, 140))
CASE = Paint((186, 192, 196))
YELLOW = Paint((250, 206, 60))
HALF, LOW, BACK = 1.375, 0.52, -10.1
WINDOWS = (
    (-9.67, -7.94),
    (-7.58, -5.86),
    (-5.5, -3.77),
    (-3.41, -1.69),
    (0.22, 1.94),
    (2.29, 4.01),
    (4.36, 6.08),
)


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 2.98, 3.74, 2.4, hip=1.27, low=1.05, lean=0.05, n=12)
    x0 = 5.7
    h.body([BACK + (x0 - BACK) * k / 10 for k in range(11)], half, TURQUOISE, ends=(True, False))
    line = through(
        [
            (LOW, 9.75),
            (0.9, 10.1),
            (1.25, 10.2),
            (1.6, 10.08),
            (1.9, 9.8),
            (2.4, 9.26),
            (2.9, 8.66),
            (3.3, 8.02),
            (3.55, 7.4),
            (3.7, 6.6),
            (3.74, x0),
        ],
        4,
    )
    h.nose(
        x0,
        half,
        line,
        TURQUOISE,
        lambda z: 2.7 + 0.5 * max(0.0, min(1.0, (z - 1.2) / 1.0)),
        32,
        0.07,
    )
    h.layer(3.14, 9.0, ROOF, (-99, 7.0))
    h.mark(
        "front",
        rounded(
            [(-1.3, 1.5), (1.3, 1.5), (1.24, 2.6), (1.02, 3.66), (-1.02, 3.66), (-1.24, 2.6)],
            0.2,
            4,
        ),
        FRAME,
        1,
    )
    h.mark(
        "side",
        [
            (9.96, 1.5),
            (8.8, 1.5),
            (8.15, 2.3),
            (7.35, 3.1),
            (6.9, 3.4),
            (6.3, 3.5),
            (6.3, 3.8),
            (8.0, 3.8),
            (9.4, 2.5),
        ],
        FRAME,
    )
    h.mark("top", rect(6.3, 8.0, -1.05, 1.05), FRAME)
    glass = rounded(
        [(-1.06, 1.76), (1.06, 1.76), (1.04, 2.6), (0.84, 3.44), (-0.84, 3.44), (-1.04, 2.6)],
        0.16,
        4,
    )
    h.window(glass, 1, "front", wide=0.045)
    h.mark("front", rect(-0.62, 0.62, 3.02, 3.2, 0.03, 2), RUBBER, 1, 0.01)
    h.letter("STRUER", "front", (0, 3.11), 0.12, Paint((255, 170, 40)), "narrow", 0.7, 0.016)
    for a, b in WINDOWS:
        h.window(rect(a, b, 1.72, 2.92, 0.08, 4), wide=0.04)
    h.window(rounded([(6.44, 1.76), (8.2, 1.76), (7.5, 2.6), (6.44, 2.74)], 0.07, 3), wide=0.04)
    h.mark("side", rect(-1.42, -0.04, LOW + 0.04, 3.04, 0.05, 3), TURQUOISE.towards(WHITE, 0.45))
    h.door((-1.42, -0.04), (LOW + 0.04, 3.04), leaves=2, handle=None, wide=0.02)
    for a in (-1.24, -0.58):
        h.window(rect(a, a + 0.36, 1.2, 2.94, 0.07, 3), wide=0.03)
    h.layer(1.2, 1.245, YELLOW, (BACK, 8.9))
    h.mark("side", rect(-9.95, -8.5, LOW - 0.1, 1.02), None)
    h.mark("side", rect(4.35, 7.35, LOW - 0.1, 1.02), None)
    h.mark(
        "front",
        rounded([(-0.72, 0.62), (0.72, 0.62), (0.84, 1.12), (-0.84, 1.12)], 0.08, 3),
        DARK,
        1,
        0.14,
    )
    for s in (-1, 1):
        for u in (0.86, 0.66):
            spot, _ = h.spot("front", s * u, 1.36, 1)
            lamp(t, spot, (1, s * 0.1, 0), 0.085, CHROME, deep=0.04, proud=0.012)
        wiper(t, (9.98, s * 0.2, 1.74), (9.45, s * 0.6, 2.25), (0.8, 0, 0.5))
    for face in ("left", "right"):
        h.letter("ARRIVA", face, (6.9, 1.46), 0.26, WHITE, "gill", 1.35, 0.004, False)
    h.mark("front", rect(-0.7, 0.7, 0.62, 3.1), BELLOWS, -1, 0.1)
    for x in (-7.76, -5.68, -3.59, 2.12, 4.18):
        h.seam("side", [(x, LOW), (x, 3.1)], wide=0.01, paint=TURQUOISE.shaded(0.6))
    h.close()


def roof(t: Train) -> None:
    for a, b, tone in ((-8.5, -1.6, 0.92), (0.5, 5.9, 1.0)):
        rows = []
        for x, k in (
            (a - 0.6, 0.0),
            (a, 0.8),
            (a + 0.35, 1.0),
            (b - 0.35, 1.0),
            (b, 0.8),
            (b + 0.8, 0.0),
        ):
            rows.append(
                [
                    (x, y, 3.6 + (z - 3.6) * k)
                    for y, z in (
                        (-1.02, 3.5),
                        (-0.9, 3.98),
                        (-0.72, 4.1),
                        (0.72, 4.1),
                        (0.9, 3.98),
                        (1.02, 3.5),
                    )
                ]
            )
        t.loft(rows, CASE.shaded(tone))
        n = round((b - a) / 0.7)
        for s, face in ((1, "left"), (-1, "right")):
            for k in range(n - 1):
                x = a + 0.5 + k * 0.7
                louvre(
                    t,
                    face,
                    s * 0.965,
                    (x, x + 0.4),
                    (3.68, 3.86),
                    CASE,
                    4,
                    upright=True,
                    share=0.25,
                    deep=0.012,
                )
        for x in (a + 1.5, b - 1.5):
            fan(t, x, 0, 4.09, 0.36, CASE.shaded(0.85), 0.06, 6, 3)
    for y in (-0.3, 0.3):
        stack(t, -0.55, y, 3.68, 0.28, 0.1, IRON)
    t.box((-1.1, -0.2), (-0.5, 0.5), (3.68, 3.82), GEAR.shaded(1.2), 0.02)


def under(t: Train) -> None:
    t.box((BACK + 0.05, 7.8), (-1.1, 1.1), (0.4, 1.06), DARK)
    side = truck_frame((-0.95, 0.95), 0.8, 0.48, 0.32, 0.4)
    for x in (5.85, -9.2):
        bogie(
            t,
            x,
            (-0.95, 0.95),
            0.385,
            side,
            GEAR.shaded(1.3),
            y=1.0,
            thick=0.1,
            box=0.13,
            coils=[(u, 0.4, 0.74, 0.12) for u in (-0.26, 0.26)],
        )
    t.box((9.4, 10.35), (-0.09, 0.09), (0.8, 0.96), IRON, 0.02)
    t.box((10.3, 10.55), (-0.18, 0.18), (0.72, 1.04), GEAR.shaded(1.5), 0.04)
    gangway(t, BACK, -1, 1.18, (0.62, 3.5), BELLOWS, 0.42, 6)


def engine() -> Train:
    t = Train()
    shell(t)
    roof(t)
    under(t)
    return finish(t, "quick" in REST)


engine().save("eng_lint")
