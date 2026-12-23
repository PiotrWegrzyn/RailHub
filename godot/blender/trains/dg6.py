"""Newag's 6Dg of 2010, the SM42 shunter rebuilt at Nowy Sacz, as PKP Cargo's SM42-1258, 14.24 m over its buffers. After the old game's
`Newag6Dg`: blue with lime edges, a visor roof, twin lamps on both platforms; the short hood leads.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    GEAR,
    IRON,
    Hull,
    bogie,
    finish,
    grab,
    hood_doors,
    horn,
    hoses,
    lamp,
    louvre,
    railing,
    steps,
    tank,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect, rounded
from train_parts import screw_coupling

BLUE = Paint((36, 92, 204))
LIME = Paint((152, 216, 40))
FRAME = Paint((58, 57, 58))
RAIL = Paint((186, 190, 194))
BLACK = Paint((34, 34, 37))
DECK, HOOD, CAB, TOP = 1.38, 1.14, 1.5, 3.2


def frame(t: Train) -> None:
    t.box((-6.5, 6.5), (-1.5, 1.5), (0.96, DECK), FRAME, 0.02)
    t.box((-6.45, 6.45), (-1.46, 1.46), (DECK, DECK + 0.01), FRAME.shaded(1.2).as_("matte"))
    for way in (-1, 1):
        x = way * 6.56
        t.box(sorted((x, x - way * 0.1)), (-1.5, 1.5), (0.72, DECK + 0.02), FRAME, 0.015)
        for y in (-0.875, 0.875):
            t.buffer(x, y, 1.05, way, BLUE, 0.56, 0.24)
        screw_coupling(t, x, 1.02, way)
        hoses(t, x, 0.96, way, (-0.48, -0.34, 0.38, 0.52), 0.36)
        for y in (-1, 1):
            t.sheet(
                "front",
                [(y * 0.6, 0.74), (y * 0.98, 0.74), (y * 0.94, 0.14), (y * 0.7, 0.14)],
                sorted((way * 6.36, way * 6.4)),
                RAIL.shaded(0.8),
            )
            steps(t, way * 6.1, y * 1.5, (0.42, 0.74, 1.06), FRAME.shaded(1.4), 0.56, 0.24, DECK)
            t.box(
                sorted((way * 6.3, way * 6.5)),
                sorted((y * 0.72, y * 1.36)),
                (DECK + 0.14, DECK + 0.62),
                LIME,
                0.04,
            )
            for u in (0.88, 1.18):
                lamp(
                    t,
                    (way * 6.5, y * u, DECK + 0.38),
                    (way, 0, 0),
                    0.105,
                    BLACK,
                    deep=0.04,
                    proud=0.03,
                )
        railing(t, [(way * 6.42, -1.42), (way * 6.42, 1.42)], DECK, 1.02, RAIL, 0.72, 0.02, True)
    for s in (-1, 1):
        railing(t, [(-5.75, s * 1.44), (1.5, s * 1.44)], DECK, 1.02, RAIL, 1.2, 0.02, True)
        railing(t, [(3.95, s * 1.44), (5.75, s * 1.44)], DECK, 1.02, RAIL, 0.9, 0.02, True)
        for a, b in ((-1.5, -0.2), (0.0, 1.3)):
            t.box((a, b), sorted((s * 0.75, s * 1.25)), (0.42, 0.95), FRAME.shaded(1.2), 0.03)


def ring(half: float, top: float, k: float = 1.0) -> list[tuple[float, float]]:
    return [
        (half * k, DECK),
        (half * k, top - 0.34),
        (half * k - 0.02, top - 0.24),
        (half * k - 0.26, top - 0.02),
        (0.0, top),
    ]


def hood(t: Train, near: float, far: float, top: float) -> None:
    way = 1 if far > near else -1
    h = Hull(t)
    n = max(2, round(abs(far - near) / 1.2))
    xs = [near + (far - way * 0.75 - near) * k / n for k in range(n + 1)]
    shapes = {x: ring(HOOD, top) for x in xs}
    shapes[far - way * 0.2] = [
        (HOOD, DECK),
        (HOOD, top - 0.62),
        (HOOD - 0.03, top - 0.5),
        (HOOD - 0.24, top - 0.3),
        (0.0, top - 0.28),
    ]
    shapes[far] = [
        (HOOD - 0.3, DECK),
        (HOOD - 0.3, top - 0.7),
        (HOOD - 0.33, top - 0.6),
        (HOOD - 0.46, top - 0.46),
        (0.0, top - 0.44),
    ]
    order = [*xs, far - way * 0.2, far]
    h.body(order, lambda x: shapes[x], BLUE)
    h.cap(
        [(far, -y, z) for y, z in shapes[far]] + [(far, y, z) for y, z in shapes[far][::-1][1:]],
        BLUE,
        (way, 0, 0),
    )
    h.mark(
        "side",
        [
            (near, top - 0.36),
            (far - way * 0.72, top - 0.36),
            (far - way * 0.18, top - 0.64),
            (far - way * 0.18, top - 0.5),
            (far - way * 0.72, top - 0.22),
            (near, top - 0.22),
        ]
        if way > 0
        else [
            (near, top - 0.22),
            (far - way * 0.72, top - 0.22),
            (far - way * 0.18, top - 0.5),
            (far - way * 0.18, top - 0.64),
            (far - way * 0.72, top - 0.36),
            (near, top - 0.36),
        ],
        LIME,
    )
    doors = sorted(near + (far - way * 0.25 - near) * k / (n + 2) for k in range(n + 3))
    hood_doors(h, HOOD, doors, (DECK + 0.08, top - 0.42), RAIL)
    for u in doors[1:-1]:
        h.seam("top", [(u, -0.86), (u, 0.86)], wide=0.016, paint=BLUE.shaded(0.6))
    if way < 0:
        for s in (1, -1):
            u, v = -3.35, 2.28
            outer = [
                (u + 0.62 * math.cos(math.radians(a)), v + 0.56 * math.sin(math.radians(a)))
                for a in range(20, 201, 15)
            ]
            inner = [
                (u + 0.4 * math.cos(math.radians(a)), v + 0.3 * math.sin(math.radians(a)))
                for a in range(200, 19, -15)
            ]
            h.mark("side", outer + inner, WHITE, s)
            lower = [
                (u - s * -0.05, v + 0.12),
                (u + 0.62, v + 0.12),
                (u + 0.3, v - 0.56),
                (u + 0.02, v - 0.56),
                (u + 0.22, v - 0.1),
                (u - 0.16, v - 0.1),
            ]
            h.mark("side", lower, WHITE, s)
    spot, _ = h.spot("front", 0.0, top - 0.66, way)
    t.box(
        sorted((spot.x - way * 0.05, spot.x + way * 0.05)),
        (-0.24, 0.24),
        (top - 0.86, top - 0.48),
        BLACK,
        0.03,
    )
    lamp(t, (spot.x + way * 0.05, 0, top - 0.67), (way, 0, 0), 0.13, BLACK, deep=0.02, proud=0.03)
    h.letter("SM42-1258", "front" if way > 0 else "back", (0, top - 1.1), 0.11, WHITE, "gill", 0.72)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        spans = ((-2.4, -1.7), (-1.5, -0.8), (-0.6, 0.1), (0.3, 1.0)) if way < 0 else ((4.0, 4.55),)
        for a, b in spans:
            louvre(t, face, s * HOOD, (a, b), (1.6, 2.7), BLUE, 13, share=0.62, deep=0.025)


def cab(t: Train) -> None:
    h = Hull(t)
    shape = [(CAB, DECK), (CAB, 2.72), (CAB - 0.16, 3.72), (0.0, 3.74)]
    h.body([1.62, 2.72, 3.84], shape, BLUE, ends=(True, True))
    for a, b in ((1.8, 2.36), (2.44, 3.0), (3.08, 3.66)):
        h.window(rect(a, b, 2.84, 3.6, 0.06, 3), wide=0.035)
    h.door((1.72, 2.36), (DECK + 0.05, 3.66), out=CAB, handle=RAIL)
    for way in (-1, 1):
        h.window(
            rounded(
                [
                    (-1.24, 3.26 if way < 0 else 3.04),
                    (1.24, 3.26 if way < 0 else 3.04),
                    (1.16, 3.66),
                    (-1.16, 3.66),
                ],
                0.05,
                3,
            ),
            way,
            "front",
            wide=0.04,
        )
        for s in (-1, 1):
            wiper(
                t,
                (2.73 + way * 1.12, s * 0.7, 3.26 if way < 0 else 3.04),
                (2.73 + way * 1.12, s * 0.4, 3.45),
                (way, 0, 0),
            )
    for face in ("left", "right"):
        h.letter("PKP CARGO", face, (3.08, 2.36), 0.22, WHITE, "gill", 1.3, 0.005, False)
        h.letter("SM42-1258", face, (3.08, 1.98), 0.17, WHITE, "gill", 0.98, 0.005, False)
    h.close()
    eaves = [(-1.66, 3.64), (-1.5, 3.86), (-0.95, 4.26), (0.95, 4.26), (1.5, 3.86), (1.66, 3.64)]
    t.loft(
        [
            [(x, y * k, z - d) for y, z in eaves]
            for x, k, d in ((1.05, 0.9, 0.16), (1.5, 1.0, 0.0), (3.96, 1.0, 0.0), (4.45, 0.9, 0.16))
        ],
        BLUE,
    )
    with t.both_sides():
        t.bar(
            [(1.05, 1.5, 3.47), (1.5, 1.67, 3.63), (3.96, 1.67, 3.63), (4.45, 1.5, 3.47)],
            0.05,
            0.1,
            LIME,
        )
    for way, x in ((-1, 1.05), (1, 4.45)):
        t.bar(
            [
                (x, -1.5, 3.47),
                (x, -1.35, 3.68),
                (x, -0.86, 4.08),
                (x, 0.86, 4.08),
                (x, 1.35, 3.68),
                (x, 1.5, 3.47),
            ],
            0.06,
            0.1,
            LIME,
            (way, 0, 0),
        )
    t.box((2.15, 3.3), (-0.5, 0.5), (4.24, 4.4), WHITE.shaded(0.95), 0.03)
    louvre(t, "top", 4.402, (2.28, 3.16), (-0.38, 0.38), RAIL, 8, upright=True, share=0.6)
    for s in (-1, 1):
        horn(t, (3.6, s * 0.7, 4.36), (1, 0, 0), 0.36, 0.06, CHROME)
        t.box((3.56, 3.64), (s * 0.7 - 0.04, s * 0.7 + 0.04), (4.24, 4.36), IRON)
        for x in (1.68, 2.41):
            grab(t, x, s * CAB, (1.55, 2.6), RAIL)


def top(t: Train) -> None:
    louvre(
        t,
        "top",
        TOP + 0.004,
        (-4.6, -3.5),
        (-0.7, 0.7),
        Paint((136, 128, 112)),
        12,
        upright=True,
        share=0.6,
        deep=0.03,
    )
    for x in (-2.0, -1.0):
        t.turned(
            (x, 0, TOP - 0.02),
            (x, 0, 9),
            [(0, 0.19), (0.05, 0.19), (0.06, 0.0)],
            BLACK,
            18,
            caps=False,
        )
    t.turned(
        (0.72, 0.75, TOP - 0.05),
        (0.72, 0.75, 9),
        [(0, 0.13), (1.0, 0.13), (1.0, 0.09), (0.7, 0.09), (0.7, 0)],
        BLACK,
        16,
        caps=False,
    )
    with t.fine():
        for k in range(7):
            t.turned(
                (0.72, 0.75, TOP + 0.05 + 0.12 * k),
                (0.72, 0.75, 9),
                [(0, 0.135), (0.02, 0.145), (0.05, 0.145), (0.07, 0.135)],
                BLACK,
                16,
                caps=False,
            )


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t, 1.62, -5.5, TOP)
    hood(t, 3.84, 5.5, TOP - 0.12)
    cab(t)
    top(t)
    tank(t, (-1.2, 1.2), 0.7, (0.36, 0.96), GEAR, 0.14, 0)
    side = truck_frame((-1.3, 1.3), 0.98, 0.62, 0.36, 0.42)
    for x in (3.75, -3.75):
        bogie(
            t,
            x,
            (-1.3, 1.3),
            0.55,
            side,
            FRAME,
            y=1.0,
            thick=0.13,
            box=0.17,
            coils=[(u, 0.42, 0.88, 0.09) for u in (-0.42, -0.2, 0.2, 0.42)],
            cylinders=[(0.7, 0.98, 1), (-0.7, 0.98, -1)],
        )
    return finish(t, "quick" in REST)


engine().save("eng_dg6")
