"""An end car of Newag's Impuls of 2012 from Nowy Sacz as Koleje Malopolskie run it, 21.4 m long. After the old game's `Impuls`: silver
with yellow doors, a yellow frame round the big windscreen, a blue nose, a stripe of many colours by the door.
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
    LENS,
    RUBBER,
    Hull,
    arm_pan,
    bogie,
    finish,
    gangway,
    louvre,
    roof_box,
    section,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, Paint, Train, circle, rect, rounded

SILVER = Paint((204, 208, 212), "gloss")
ROOF = Paint((168, 172, 178))
YELLOW = Paint((242, 196, 30), "gloss")
BLUE = Paint((35, 78, 172), "gloss")
FOOT = Paint((60, 58, 60))
HALF, LOW, BACK = 1.43, 0.52, -10.6
STRIPES = ((206, 40, 44), (242, 196, 30), (60, 160, 70), (40, 110, 200), (120, 60, 150))


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.05, 3.78, 2.6, hip=1.36, low=1.0, lean=0.05, n=12)
    x0 = 5.9
    h.body([BACK + (x0 - BACK) * k / 11 for k in range(12)], half, SILVER, ends=(True, False))
    line = through(
        [
            (LOW, 10.3),
            (0.9, 10.58),
            (1.4, 10.72),
            (1.8, 10.62),
            (2.1, 10.26),
            (2.4, 9.66),
            (2.7, 9.05),
            (3.1, 8.3),
            (3.4, 7.65),
            (3.62, 7.0),
            (3.74, 6.4),
            (3.78, x0),
        ],
        4,
    )
    h.nose(
        x0, half, line, SILVER, lambda z: 2.6 + 0.7 * max(0.0, min(1.0, (z - 1.6) / 1.0)), 32, 0.07
    )
    h.layer(3.3, 9.0, ROOF, (-99, 6.2))
    h.layer(LOW, 1.3, FOOT, (-99, 8.0))
    h.mark(
        "side",
        [
            (6.2, 3.3),
            (6.9, 3.0),
            (8.0, 2.42),
            (8.9, 1.98),
            (9.9, 1.62),
            (11, 1.5),
            (11, 2.6),
            (8, 4.2),
            (6.2, 4.2),
        ],
        YELLOW,
    )
    h.layer(3.3, 9.0, YELLOW, (6.2, 7.7))
    h.mark("side", [(7.9, 0.4), (11, 0.4), (11, 1.56), (9.9, 1.62), (8.9, 1.96), (7.9, 2.2)], BLUE)
    h.mark(
        "front",
        rounded(
            [(-1.3, 0.4), (1.3, 0.4), (1.24, 1.5), (0.86, 1.98), (-0.86, 1.98), (-1.24, 1.5)],
            0.1,
            3,
        ),
        BLUE,
        1,
    )
    glass = rounded(
        [
            (-0.92, 2.12),
            (0.92, 2.12),
            (1.08, 2.7),
            (0.98, 3.4),
            (0.86, 3.62),
            (-0.86, 3.62),
            (-0.98, 3.4),
            (-1.08, 2.7),
        ],
        0.12,
        4,
    )
    h.window(glass, 1, "front", wide=0.05)
    h.mark("front", rect(-0.6, 0.6, 3.38, 3.54, 0.03, 2), RUBBER, 1, 0.01)
    h.letter("KRYNICA", "front", (0, 3.46), 0.1, Paint((255, 176, 40)), "narrow", 0.8, 0.016)
    for s in (-1, 1):
        cluster = rounded(
            [(s * 0.78, 1.56), (s * 1.22, 1.72), (s * 1.12, 2.06), (s * 0.8, 1.86)], 0.05, 3
        )
        h.mark("front", cluster, RUBBER, 1, 0.01)
        for u, v, lens in (
            (0.88, 1.72, LENS),
            (1.0, 1.84, LENS),
            (1.1, 1.93, Paint((190, 26, 24), "glass")),
        ):
            h.mark("front", circle(s * u, v, 0.055, 12), CHROME, 1)
            h.mark("front", circle(s * u, v, 0.043, 12), lens, 1)
        wiper(t, (10.24, s * 0.2, 2.12), (9.45, s * 0.55, 2.52), (0.8, 0, 0.6))
    h.window(
        rounded([(6.35, 2.0), (8.55, 2.0), (7.9, 2.4), (7.0, 2.92), (6.35, 3.0)], 0.07, 3),
        wide=0.04,
    )
    for k in range(16):
        a = -10.24 + 0.8465 * k
        h.window(rect(a, a + 0.63, 2.18, 3.08, 0.06, 3), wide=0.03)
    h.mark("side", rect(4.36, 5.62, LOW + 0.06, 3.2, 0.05, 3), YELLOW)
    h.door((4.36, 5.62), (LOW + 0.06, 3.2), leaves=2, handle=None, wide=0.02)
    for a in (4.54, 5.14):
        h.window(rect(a, a + 0.3, 1.5, 3.02, 0.07, 3), wide=0.028)
    for k, rgb in enumerate(STRIPES):
        a = 3.78 + 0.11 * k
        h.mark("side", rect(a, a + 0.11, 1.3, 3.24), Paint(rgb, "gloss"))
    for face in ("left", "right"):
        h.letter("MALOPOLSKA", face, (0.6, 1.78), 0.3, BLUE, "gill", 2.9, 0.004, False)
        h.letter("31WE-020", face, (-8.8, 1.62), 0.12, FOOT, "gill", 0.7)
    h.mark("side", rect(-10.4, -9.0, LOW - 0.1, 1.04), None)
    h.mark("side", rect(5.75, 8.65, LOW - 0.1, 1.04), None)
    h.mark(
        "front",
        rounded([(-0.5, 0.66), (0.5, 0.66), (0.5, 1.08), (-0.5, 1.08)], 0.06, 3),
        DARK,
        1,
        0.16,
    )
    h.mark("front", rect(-0.7, 0.7, 0.62, 3.1), BELLOWS, -1, 0.1)
    for x in (-6.9, -3.5, -0.1, 3.3):
        h.seam("side", [(x, 1.3), (x, 3.3)], wide=0.01, paint=SILVER.shaded(0.6))
    h.close()


def roof(t: Train) -> None:
    for a, b in ((1.5, 4.6), (-3.0, 0.2)):
        rows = []
        for x, k in ((a - 0.4, 0.0), (a, 1.0), (b, 1.0), (b + 0.4, 0.0)):
            rows.append(
                [
                    (x, y, 3.62 + (z - 3.62) * k)
                    for y, z in (
                        (-1.0, 3.5),
                        (-0.86, 4.0),
                        (-0.7, 4.08),
                        (0.7, 4.08),
                        (0.86, 4.0),
                        (1.0, 3.5),
                    )
                ]
            )
        t.loft(rows, ROOF.shaded(1.06))
        for x in (a + 0.3, a + 1.6):
            louvre(
                t,
                "top",
                4.082,
                (x, x + 1.0),
                (-0.52, 0.52),
                ROOF.shaded(0.85),
                8,
                upright=True,
                share=0.6,
                deep=0.02,
            )
    roof_box(t, (-8.4, -4.6), (-0.86, 0.86), (3.68, 3.88), ROOF.shaded(0.85), 0.1)
    arm_pan(t, -7.1, 3.86, 1.65, 1, Paint((60, 60, 66), "iron"), 1.45, 0.88)


def under(t: Train) -> None:
    t.box((BACK + 0.05, 8.8), (-1.15, 1.15), (0.4, 1.06), DARK)
    side = truck_frame((-1.35, 1.35), 0.82, 0.5, 0.34, 0.36)
    bogie(
        t,
        7.2,
        (-1.35, 1.35),
        0.42,
        side,
        GEAR.shaded(1.3),
        y=1.0,
        thick=0.11,
        box=0.14,
        coils=[(u, 0.4, 0.76, 0.13) for u in (-0.28, 0.28)],
    )
    side = truck_frame((-1.0, 1.0), 0.8, 0.48, 0.32, 0.36)
    bogie(
        t,
        -9.7,
        (-1.0, 1.0),
        0.38,
        side,
        GEAR.shaded(1.3),
        y=1.0,
        thick=0.11,
        box=0.13,
        coils=[(u, 0.4, 0.74, 0.12) for u in (-0.26, 0.26)],
    )
    t.box((10.2, 10.86), (-0.08, 0.08), (0.82, 0.98), IRON, 0.02)
    t.box((10.8, 11.02), (-0.17, 0.17), (0.74, 1.06), GEAR.shaded(1.4), 0.04)
    gangway(t, BACK, -1, 1.2, (0.64, 3.5), BELLOWS, 0.42, 6)


def engine() -> Train:
    t = Train()
    shell(t)
    roof(t)
    under(t)
    return finish(t, "quick" in REST)


engine().save("eng_impuls")
