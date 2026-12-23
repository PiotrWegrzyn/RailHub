"""The Great Western's diesel railcar No. 22 of 1940, "the Flying Banana", 20 m long. After the old game's `FlyingBanana`, whose
places were measured off five photographs of it at Didcot: here as long as the real one.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    DARK,
    GEAR,
    IRON,
    RUBBER,
    Hull,
    bogie,
    finish,
    grab,
    hoses,
    lamp,
    louvre,
    tank,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, Paint, Train, rect
from train_parts import screw_coupling

BROWN = Paint((100, 66, 45))
CREAM = Paint((255, 238, 176))
ROOF = Paint((178, 183, 190))
GOLD = Paint((214, 172, 84))
MAROON = Paint((120, 32, 34))
HALF = 1.36
LOW = 7.22
DOME = (
    (8.885, 1.0, 9.36, 2.88), (8.83, 0.99, 9.26, 3.02), (8.73, 0.95, 9.16, 3.11), (8.58, 0.885, 9.02, 3.2), (8.42, 0.805, 8.88, 3.3),
    (8.21, 0.71, 8.69, 3.4), (7.89, 0.52, 8.42, 3.455), (7.56, 0.27, 8.04, 3.479), (LOW, 0.0, LOW, 3.479),
)  # fmt: skip
WIDE = (-7.29, -5.54, -2.57, -0.8, 0.97, 2.75)
NARROW = ((-4.37, -3.74), (5.07, 5.64), (7.08, 7.54))


def shell(t: Train) -> None:
    h = Hull(t)
    half = [(HALF, 0.87), *((HALF * share, z) for _, share, _, z in DOME)]
    h.body([-LOW + k * LOW / 5 for k in range(11)], half, BROWN)
    for way in (-1, 1):
        rows = []
        for z, corner, cheek, prow, across in (
            (0.87, 7.9, 7.98, 8.02, 1.0),
            (1.17, 8.05, 9.1, 9.5, 1.0),
            (1.97, 8.3, 9.24, 9.62, 1.0),
            (2.06, 8.3, 9.2, 9.57, 1.0),
        ):
            rows.append(
                [
                    (LOW, HALF, z),
                    (corner, HALF, z),
                    (cheek, 0.99 * across, z),
                    (prow, 0, z),
                    (cheek, -0.99 * across, z),
                    (corner, -HALF, z),
                    (LOW, -HALF, z),
                ]
            )
        for crease, share, middle, z in DOME:
            y = HALF * share
            mid = (crease + middle) / 2 if z > 2.9 else 9.02
            near = y / 2 if z > 2.9 else 0.92
            rows.append(
                [
                    (LOW, y, z),
                    (crease - (0.35 if z < 2.9 else 0.0), y, z),
                    (mid, near, z),
                    (middle, 0, z),
                    (mid, -near, z),
                    (crease - (0.35 if z < 2.9 else 0.0), -y, z),
                    (LOW, -y, z),
                ]
            )
        h.grid([[(way * x, y, z) for x, y, z in row] for row in rows], BROWN, (way * LOW, 0, 2.0))
    h.layer(1.97, 2.84, CREAM)
    h.layer(2.84, 2.9, RUBBER)
    h.layer(2.9, 9.0, ROOF)
    for u in WIDE:
        h.window(rect(u - 0.6, u + 0.6, 2.04, 2.68, 0.07, 3), wide=0.035)
        for k in range(4):
            a = u - 0.56 + k * 0.29
            h.mark("side", rect(a, a + 0.24, 2.715, 2.8), DARK)
    for a, b in NARROW:
        h.window(rect(a, b, 2.04, 2.68, 0.06, 3), wide=0.03)
    for a, b in ((-4.51, -3.69), (6.38, 7.0), (7.0, 7.62)):
        h.door((a, b), (1.05, 2.8), out=HALF, handle=GOLD)
    for way in (-1, 1):
        h.window(
            rect(*sorted((way * 8.2, way * 8.62)), 2.1, 2.76, 0.04, 2), frame=MAROON, wide=0.045
        )
        h.window(
            [(way * 8.74, 2.08), (way * 9.06, 2.08), (way * 8.98, 2.72), (way * 8.74, 2.76)],
            frame=MAROON,
            wide=0.035,
        )
        for y in (-1, 1):
            a, b = sorted((y * 0.07, y * 0.93))
            h.window(rect(a, b, 2.08, 2.56, 0.05, 2), way, "front", wide=0.035)
            h.window(rect(a, b, 2.6, 2.79, 0.04, 2), way, "front", wide=0.03)
        h.seam("front", [(0, 1.2), (0, 1.95)], way, 0.018, GOLD)
        h.seam("front", [(-0.95, 1.9), (0.95, 1.9)], way, 0.018, GOLD)
        h.seam("front", [(-0.95, 1.24), (0.95, 1.24)], way, 0.018, GOLD)
    h.seam("side", [(-9.6, 1.94), (9.6, 1.94)], wide=0.02, paint=GOLD)
    h.seam("side", [(-7.9, 0.91), (7.9, 0.91)], wide=0.02, paint=GOLD)
    for k in range(10):
        at = -6.9 + k * 1.533
        h.seam("top", [(at, -1.3), (at, 1.3)], wide=0.018, paint=ROOF.shaded(0.75))
        h.seam("side", [(at, 0.92), (at, 1.92)], wide=0.01, paint=BROWN.shaded(0.6))
    h.close()
    with t.fine():
        for face, at in (("left", HALF), ("right", -HALF)):
            for x in (-7.3, 5.33):
                t.lettering("No 22", face, at, (x, 1.62), 0.17, GOLD, "roman", 0.6)
            t.turned(
                (0.4, at, 1.55),
                (0.4, at * 2, 1.55),
                [(0, 0.17), (0.004, 0.17), (0.004, 0.145), (0.002, 0.145)],
                GOLD,
                24,
                caps=False,
            )
            t.lettering("GWR", face, at, (0.4, 1.55), 0.1, GOLD, "engraved", 0.2)


def under(t: Train) -> None:
    t.box((-8.2, 8.2), (-1.2, 1.2), (0.7, 0.9), DARK)
    with t.both_sides():
        skirt = [(-4.83, 0.88), (-4.35, 0.26), (-4.2, 0.2), (4.05, 0.2), (4.2, 0.26), (4.71, 0.88)]
        t.sheet("side", skirt, (HALF - 0.05, HALF - 0.01), BROWN)
        louvre(
            t, "left", HALF - 0.01, (-1.35, 0.15), (0.3, 0.78), BROWN.shaded(1.15), 9, share=0.35
        )
        with t.fine():
            for x in (-3.4, -2.4, 1.2, 2.3, 3.4):
                t.box((x, x + 0.012), (HALF - 0.012, HALF - 0.006), (0.22, 0.86), DARK)
        t.box((-9.0, 9.0), (0.5, 0.62), (0.72, 0.95), IRON)
    frame = truck_frame((-1.295, 1.295), 0.92, 0.6, 0.34, 0.4)
    for x in (6.55, -6.55):
        bogie(
            t,
            x,
            (-1.295, 1.295),
            0.47,
            frame,
            GEAR,
            coils=[(-0.3, 0.42, 0.7, 0.09), (0.0, 0.42, 0.7, 0.09), (0.3, 0.42, 0.7, 0.09)],
            box=0.13,
        )


def ends(t: Train) -> None:
    for way in (-1, 1):
        x = way * 9.42
        t.box(sorted((x, x - way * 0.12)), (-1.2, 1.2), (0.92, 1.18), IRON, 0.01)
        for y in (-0.87, 0.87):
            t.buffer(x, y, 1.06, way, IRON, 0.57, 0.19)
        screw_coupling(t, x, 1.0, way)
        hoses(t, x, 0.98, way, (-0.35, 0.35), 0.4)
        for y in (-0.62, 0.62):
            lamp(t, (way * 9.32, y, 1.36), (way, y * 0.4, 0), 0.085, STEEL)
            wiper(t, (way * 9.35, y * 0.75, 2.06), (way * 9.3, y * 0.6, 2.45), (way, 0, 0.2))
        for y in (-1, 1):
            grab(t, way * 8.12, y * HALF, (1.35, 2.3), GOLD)
    for k in range(8):
        x = -6.6 + k * 1.886
        t.turned(
            (x, 0, 3.47),
            (x, 0, 9),
            [(0, 0.09), (0.03, 0.09), (0.05, 0.13), (0.08, 0.13), (0.1, 0.06), (0.1, 0)],
            ROOF.shaded(0.8),
            16,
        )


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    ends(t)
    tank(t, (-3.9, -1.6), 1.0, (0.35, 0.8), GEAR, 0.1, 0)
    return finish(t, "quick" in REST)


engine().save("eng_aec_railcar")
