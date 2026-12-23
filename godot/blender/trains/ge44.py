"""General Electric's 44-ton switcher of 1940 as the Arcade & Attica's 110, 10.19 m over its couplers and 4.04 m high. After the old
game's `GE44`: the cab in the middle of two low hoods alike, orange under a black top with black stripes round the noses.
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
    bell,
    bogie,
    finish,
    grab,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    rail,
    section,
    stack,
    steps,
    through,
    truck_frame,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect, rounded

ORANGE = Paint((252, 146, 36))
BLACK = Paint((50, 50, 55))
DECK = Paint((82, 74, 66), "matte")
FLOOR, HOOD, CAB = 1.33, 0.97, 1.5


def frame(t: Train) -> None:
    t.box((-4.6, 4.6), (-1.5, 1.5), (1.13, FLOOR), BLACK, 0.02)
    t.box((-4.5, 4.5), (-1.44, 1.44), (FLOOR, FLOOR + 0.012), DECK)
    with t.both_sides():
        belly = rounded(
            [(-1.95, 1.14), (-1.5, 0.4), (1.5, 0.4), (1.95, 1.14)], (0.02, 0.12, 0.12, 0.02), 4
        )
        t.sheet("side", belly, (0.4, 1.46), ORANGE, bevel=0.02)
        with t.fine():
            for a, b in ((-1.2, -0.02), (0.02, 1.2)):
                t.lining("left", 1.462, [(a, 0.55), (b, 0.55), (b, 1.02), (a, 1.02)], 0.012, DARK)
                t.box((a + 0.5, a + 0.62), (1.46, 1.485), (0.9, 0.93), IRON)
    for way in (-1, 1):
        plate = rounded(
            [(-1.5, FLOOR), (-1.5, 0.62), (-1.15, 0.36), (1.15, 0.36), (1.5, 0.62), (1.5, FLOOR)],
            (0.01, 0.05, 0.05, 0.05, 0.05, 0.01),
            3,
        )
        t.sheet("front", plate, sorted((way * 4.6, way * 4.68)), BLACK, bevel=0.01)
        knuckle(t, way * 4.68, 0.88, way)
        hoses(t, way * 4.68, 0.86, way, (-0.5, 0.42, 0.56), 0.36)
        for y in (-1, 1):
            steps(t, way * 4.35, y * 1.5, (0.42, 0.72, 1.02), IRON, 0.5, 0.16, FLOOR)


def hood(t: Train, way: int) -> None:
    h = Hull(t)
    half = section(HOOD, FLOOR, 2.82, 3.13, 2.6)
    lean = through([(FLOOR, 4.24), (2.6, 4.12), (2.8, 4.06), (3.0, 3.92), (3.13, 3.5)])
    h.body([0.85, 1.6, 2.4, 3.3], half, ORANGE)
    h.nose(3.3, half, lean, ORANGE, 5.0, 26)
    h.layer(2.76, 9.0, BLACK)
    for k in range(6):
        z, run = 1.52 + k * 0.2, 3.05 + 0.1 * k
        h.mark(
            "side", [(run, z + 0.06), (3.6, z), (4.6, z), (4.6, z + 0.085), (3.6, z + 0.085)], BLACK
        )
        h.mark("front", rect(-1.2, 1.2, z, z + 0.085), BLACK, 1)
    for a, b in ((0.95, 1.65), (1.67, 2.37), (2.39, 3.05)):
        h.seam("side", rect(a, b, FLOOR + 0.12, 2.72, 0.03, 2), wide=0.012, closed=True)
        h.seam("top", [(b, -0.9), (b, 0.9)], wide=0.014)
    for face, y in (("left", HOOD), ("right", -HOOD)):
        louvre(t, face, y, (3.12, 3.9), (1.62, 2.68), ORANGE.towards(BLACK, 0.35), 11, share=0.55)
        for x in (1.08, 1.8, 2.5):
            for z in (1.62, 2.2):
                louvre(t, face, y, (x, x + 0.42), (z, z + 0.32), ORANGE, 5, share=0.75, deep=0.02)
        with t.fine():
            for x in (1.58, 2.3, 2.98):
                s = 1 if y > 0 else -1
                t.box((x - 0.012, x + 0.012), sorted((y, y + s * 0.03)), (1.95, 2.12), IRON)
    h.close()
    lamp(t, (4.06, 0, 2.62), (1, 0, 0.05), 0.17, BLACK, deep=0.16, proud=0.12)
    with t.fine():
        t.lettering("110", "front", 4.13, (0.42, 2.63), 0.14, WHITE, "block", 0.34)
        t.lettering("A&A", "front", 4.13, (-0.42, 2.63), 0.13, WHITE, "block", 0.34)
    stack(t, 1.1, 0.62, 3.0, 0.72, 0.15, BLACK)
    for y in (-1, 1):
        rail(
            t,
            [
                (4.5, y * 1.42, FLOOR),
                (4.5, y * 1.42, 2.25),
                (4.2, y * 1.42, 2.25),
                (4.2, y * 1.42, FLOOR),
            ],
            BLACK,
            r=0.017,
        )
        rail(
            t,
            [
                (3.5, y * 1.42, FLOOR),
                (3.5, y * 1.42, 2.2),
                (3.2, y * 1.42, 2.2),
                (3.2, y * 1.42, FLOOR),
            ],
            BLACK,
            r=0.017,
        )
        rail(
            t,
            [
                (3.05, y * HOOD, 2.35),
                (3.05, y * (HOOD + 0.07), 2.35),
                (1.0, y * (HOOD + 0.07), 2.35),
                (1.0, y * HOOD, 2.35),
            ],
            BLACK,
            r=0.014,
        )
        for k in range(4):
            z = 1.6 + k * 0.32
            rail(
                t,
                [
                    (4.0, y * HOOD * 0.98, z),
                    (4.0, y * 1.06, z),
                    (3.6, y * 1.06, z),
                    (3.6, y * HOOD * 0.98, z),
                ],
                BLACK,
                r=0.012,
            )
    bell(t, (3.55, 0.45 * way, 3.12), 0.1)
    if way < 0:
        faces = t.faces
        t.faces = [
            ([type(p)((-p.x, -p.y, p.z)) for p in points], paint, fine)
            for points, paint, fine in faces
        ]


def cab(t: Train) -> None:
    h = Hull(t)
    half = section(CAB, FLOOR, 3.74, 4.02, 3.2)
    h.body([-0.93, 0.0, 0.93], half, ORANGE, ends=(True, True))
    h.layer(2.86, 9.0, BLACK)
    for a, b in ((-0.8, -0.52), (-0.42, 0.42), (0.52, 0.8)):
        h.window(rect(a, b, 2.95, 3.72, 0.05, 3), wide=0.03)
    h.seam("side", [(0.0, 2.95), (0.0, 3.72)], wide=0.025, paint=BLACK)
    for way in (-1, 1):
        for y in (-1, 1):
            h.window(
                rect(*sorted((y * 0.98, y * 1.36)), 2.55, 3.7, 0.05, 3), way, "front", wide=0.03
            )
            h.window(
                rect(*sorted((y * 0.34, y * 0.86)), 3.24, 3.72, 0.05, 3), way, "front", wide=0.03
            )
    h.lay("side", rect(-0.6, 0.6, 1.92, 2.78), ORANGE.shaded(1.02))
    h.seam("side", rect(-0.62, 0.62, 1.9, 2.8), wide=0.02, paint=BLACK, closed=True)
    h.close()
    roof = [
        [(x, y, z) for y, z in half_roof]
        for x, half_roof in (
            (
                s * 1.06,
                [(-1.58, 3.72), (-1.3, 3.95), (-0.6, 4.05), (0.6, 4.05), (1.3, 3.95), (1.58, 3.72)],
            )
            for s in (-1, 1)
        )
    ]
    t.loft(roof, BLACK)
    with t.fine():
        for face, at in (("left", CAB), ("right", -CAB)):
            t.lettering("ARCADE", face, at, (0, 2.62), 0.18, BLACK, "block", 0.92)
            t.lettering("AND", face, at, (0, 2.38), 0.09, BLACK, "block", 0.24)
            t.lettering("ATTICA", face, at, (0, 2.1), 0.18, BLACK, "block", 0.88)
            t.lettering("110", face, at, (0, 1.68), 0.17, BLACK, "block", 0.42)
    for s in (-1, 1):
        for y in (-1, 1):
            grab(t, s * 0.86, y * CAB, (1.5, 2.85), BLACK)
            steps(t, s * 1.09, y * 1.44, (1.55, 1.78, 2.0), IRON, 0.32, 0.34, 2.0)
    horn(t, (0.1, 0.5, 4.1), (1, 0, 0), 0.4, 0.07)
    horn(t, (-0.1, 0.64, 4.1), (-1, 0, 0), 0.34, 0.06)
    t.box((-0.25, 0.25), (0.42, 0.72), (4.03, 4.07), IRON)


def engine() -> Train:
    t = Train()
    frame(t)
    cab(t)
    for way in (1, -1):
        part = Train()
        hood(part, way)
        t.faces += part.faces
    side = truck_frame((-1.04, 1.04), 0.88, 0.52, 0.3, 0.42)
    for x in (2.88, -2.88):
        bogie(
            t,
            x,
            (-1.04, 1.04),
            0.42,
            side,
            GEAR.shaded(0.85),
            y=1.0,
            coils=[(-0.24, 0.36, 0.72, 0.09), (0.0, 0.36, 0.72, 0.09), (0.24, 0.36, 0.72, 0.09)],
            cylinders=[(0.75, 0.86, 1), (-0.75, 0.86, -1)],
        )
    t.turned(
        (-0.8, 0, 1.12), (1, 0, 1.12), [(0, 0.0), (0, 0.18), (1.6, 0.18), (1.6, 0)], RUBBER, 12
    )
    return finish(t, "quick" in REST)


engine().save("eng_ge44")
