"""EMD's F7 of 1949 as the Great Northern's 274 in the colours of the Empire Builder, 15.44 m over its couplers. After the old game's
`F7` for its paint and lettering; its nose and cab are the E8's, as on the real ones, from EMD's drawing of that.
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
    blomberg,
    bulldog,
    fan,
    finish,
    gangway,
    grab,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    roof_box,
    section,
    stack,
    steps,
    tank,
    through,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, circle, rect

GREEN = Paint((66, 74, 50))
ROOF = Paint((46, 50, 38))
ORANGE = Paint((255, 122, 52))
GOLD = Paint((255, 196, 48))
SILVER = Paint((190, 192, 194), "metal")
TRUCK = Paint((74, 70, 66), "matte")
HALF, LOW, BACK, NOSE = 1.51, 1.24, -7.2, 7.2


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.7, 4.2, 2.4)
    x = NOSE - 2.66
    h.body([BACK, *(BACK + 1.9 * k for k in range(1, 6)), x], half, GREEN, ends=(True, False))
    brow = through(
        [
            (LOW, NOSE - 1.76),
            (3.4, NOSE - 1.6),
            (3.63, NOSE - 1.54),
            (3.99, NOSE - 1.72),
            (4.1, NOSE - 1.84),
            (4.16, NOSE - 2.06),
            (4.2, x),
        ],
        3,
    )
    h.nose(x, half, brow, GREEN, 3.4, 26)
    bulldog(h, NOSE, ORANGE, HALF, LOW)
    h.layer(3.74, 9.0, ROOF)
    h.layer(LOW, 1.56, ORANGE)
    h.layer(2.24, 3.03, ORANGE)
    h.layer(1.56, 2.24, GREEN)
    for z in (1.56, 2.24, 3.03):
        h.layer(z - 0.028, z + 0.028, GOLD, (-99, NOSE - 0.5 if z < 3 else 5.1))
    for grow, paint in ((0.055, GOLD), (0.0, GREEN)):
        h.mark(
            "front",
            [
                (-1.6, 1.56 - grow),
                (1.6, 1.56 - grow),
                (1.6, 2.24 + grow),
                (1.0, 2.3 + grow),
                (0.32, 2.8 + grow),
                (-0.32, 2.8 + grow),
                (-1.0, 2.3 + grow),
                (-1.6, 2.24 + grow),
            ],
            paint,
            1,
        )
    h.mark("side", rect(-6.95, 3.0, 3.06, 3.7), SILVER.shaded(0.6))
    for u in (2.45, -3.7):
        h.mark("side", circle(u, 2.64, 0.28, 20), SILVER)
        h.mark("side", circle(u, 2.64, 0.21, 20), Paint((50, 64, 80), "glass"), 0, 0.03, RUBBER)
    h.window([(4.22, 3.12), (4.74, 3.12), (4.74, 3.64), (4.22, 3.64)], frame=ROOF, wide=0.035)
    h.window([(4.82, 3.12), (5.19, 3.12), (4.98, 3.64), (4.82, 3.64)], frame=ROOF, wide=0.035)
    h.window(rect(3.36, 3.83, 3.09, 3.54, 0.05, 3), wide=0.03)
    h.door((3.24, 3.95), (LOW + 0.02, 3.68), out=HALF)
    h.door((-5.25, -4.6), (LOW + 0.02, 3.0), out=HALF)
    for u0, u1 in ((3.24, 3.95), (-5.25, -4.6)):
        h.seam("side", rect(u0, u1, 1.27, 2.98), wide=0.03, paint=GOLD, closed=True)
    for s in (-1, 1):
        a, b = sorted((s * 0.06, s * 1.22))
        glass = (
            [(a, 3.54), (b, 3.42), (b, 3.94), (a, 4.02)]
            if s > 0
            else [(a, 3.42), (b, 3.54), (b, 4.02), (a, 3.94)]
        )
        h.window(glass, 1, "front", wide=0.04, only=0)
    for x in (2.98, 1.3, -0.6, -2.5, -4.4, -6.3):
        h.seam("side", [(x, LOW), (x, 3.03)], wide=0.012)
    for face in ("left", "right"):
        turn = 1 if face == "right" else -1
        h.letter("GREAT", face, (-0.6 - turn * 1.35, 1.9), 0.3, GOLD, "block", 1.7)
        h.letter("NORTHERN", face, (-0.6 + turn * 1.15, 1.9), 0.3, GOLD, "block", 2.6)
        h.letter("274", face, (4.6, 2.62), 0.2, ROOF, "block", 0.42)
        h.board("side", (NOSE - 0.76, 2.52), -turn, (0.66, 0.32), "274", WHITE, ROOF)
    for z, r in ((3.13, 0.19), (2.45, 0.15)):
        spot, _ = h.spot("front", 0.0, z, 1)
        lamp(t, spot + type(spot)((-0.03, 0, 0)), (1, 0, 0.03), r, CHROME, deep=0.2, proud=0.09)
    spot, out = h.spot("front", 0.0, 1.92, 1)
    t.turned(
        spot,
        spot + out,
        [(0.0, 0.3), (0.015, 0.3), (0.018, 0.26), (0.018, 0)],
        Paint((176, 38, 34)),
        28,
        caps=False,
    )
    t.turned(spot, spot + out, [(0.018, 0.19), (0.022, 0.19), (0.022, 0)], WHITE, 24, caps=False)
    h.mark("front", rect(-0.62, 0.62, 1.35, 3.3), DARK, -1, 0.1)
    h.close()
    for y in (-1, 1):
        face = "left" if y > 0 else "right"
        louvre(t, face, y * HALF, (-6.92, 2.97), (3.08, 3.68), SILVER, 7, share=0.62, deep=0.025)
        with t.fine():
            for k in range(20):
                u = -6.92 + k * 0.5186
                t.box((u, u + 0.03), sorted((y * HALF, y * (HALF + 0.03))), (3.06, 3.7), SILVER)
        for u, z in ((-0.1, 2.35), (0.55, 2.35), (-1.4, 2.35), (-2.05, 2.35), (1.45, 2.35)):
            louvre(t, face, y * HALF, (u, u + 0.46), (z, z + 0.42), ORANGE, 7, share=0.7, deep=0.02)
        for u in (3.16, 4.03, -5.33, -4.52):
            grab(t, u, y * HALF, (1.45, 2.9), SILVER)
        steps(t, 3.6, y * 1.5, (0.55, 0.83, 1.1), GEAR, 0.62, 0.16, 1.25)
        steps(t, BACK + 0.45, y * 1.5, (0.52, 0.83, 1.1), GEAR, 0.5, 0.16, 1.25)
        wiper(t, (NOSE - 1.58, y * 0.55, 3.55), (NOSE - 1.66, y * 0.75, 3.85), (1, 0, 0.3))


def under(t: Train) -> None:
    t.box((BACK, 6.2), (-1.36, 1.36), (1.02, LOW + 0.02), DARK)
    h = Hull(t)
    pale = Paint((158, 160, 160))
    h.nose(
        5.75,
        [(1.44, z) for z in (0.16, 0.5, 0.8, 1.05, 1.24)],
        through([(0.16, NOSE + 0.42), (0.7, NOSE + 0.36), (1.24, NOSE + 0.16)], 0),
        pale,
        2.6,
        22,
    )
    h.mark("front", rect(-0.42, 0.42, 0.62, 1.12, 0.06, 3), DARK, 1, 0.12)
    h.close()
    t.box((NOSE - 0.2, NOSE + 0.32), (-0.42, 0.42), (1.2, 1.3), pale, 0.02)
    knuckle(t, NOSE + 0.02, 0.87, 1)
    hoses(t, NOSE + 0.28, 0.6, 1, (-0.62, 0.62), 0.3)
    knuckle(t, BACK - 0.02, 0.87, -1)
    hoses(t, BACK, 0.9, -1, (-0.5, 0.5, 0.65), 0.4)
    gangway(t, BACK, -1, 0.55, (1.2, 3.75), RUBBER, 0.35, 4)
    tank(t, (-2.2, 2.2), 1.4, (0.36, 1.04), GEAR.shaded(1.2), 0.16, 3)
    blomberg(t, 4.55, TRUCK)
    blomberg(t, -4.6, TRUCK)


def roof(t: Train) -> None:
    roof_box(t, (-4.6, 1.2), (-0.78, 0.78), (4.08, 4.25), ROOF.shaded(1.15), 0.08)
    for x in (-4.0, -2.9, -0.45, 0.65):
        fan(t, x, 0, 4.24, 0.44, SILVER.shaded(0.85), 0.1)
    for x in (-2.05, -1.25):
        stack(t, x, 0, 4.22, 0.2, 0.15, GEAR, 0.34)
    for k, y in enumerate((-0.2, 0.0, 0.2)):
        horn(t, (3.7, y, 4.36), (1, 0, 0), 0.46 - 0.06 * k, 0.07)
    t.box((3.66, 3.74), (-0.26, 0.26), (4.16, 4.36), IRON)
    for x in (-6.4, -5.3):
        roof_box(t, (x - 0.35, x + 0.35), (-0.4, 0.4), (4.14, 4.26), ROOF.shaded(1.1), 0.05)


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_f7")
