"""Fablok's SM42 diesel shunter of 1963 in green with orange stripes, 14.24 m over its buffers and 4.4 m high. After the old game's
`Shunter` for its paint, hoods, rails and number.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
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
    lamp,
    louvre,
    railing,
    roof_box,
    section,
    stack,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect
from train_parts import screw_coupling

GREEN = Paint((34, 122, 98))
ORANGE = Paint((236, 132, 58))
BEAM = Paint((214, 96, 48))
FRAME = Paint((52, 50, 50))
RAIL = Paint((214, 218, 224))
DECK, HOOD, CAB = 1.42, 1.12, 1.5


def frame(t: Train) -> None:
    t.box((-6.5, 6.5), (-1.5, 1.5), (1.0, DECK), FRAME, 0.02)
    t.box((-6.45, 6.45), (-1.46, 1.46), (DECK, DECK + 0.01), FRAME.shaded(1.25).as_("matte"))
    for way in (-1, 1):
        x = way * 6.55
        t.box(sorted((x, x - way * 0.1)), (-1.5, 1.5), (0.78, DECK + 0.02), BEAM, 0.015)
        for y in (-0.875, 0.875):
            t.buffer(x, y, 1.05, way, IRON, 0.57, 0.23)
        screw_coupling(t, x, 1.02, way)
        hoses(t, x, 0.96, way, (-0.45, 0.4, 0.55), 0.4)
        for y in (-1, 1):
            t.sheet(
                "front",
                [(y * 0.62, 0.8), (y * 0.98, 0.8), (y * 0.98, 0.16), (y * 0.7, 0.16)],
                sorted((way * 6.4, way * 6.44)),
                IRON,
            )
            steps(t, way * 6.15, y * 1.5, (0.46, 0.78, 1.1), IRON, 0.5, 0.22, DECK)
            lamp(
                t,
                (way * 6.56, y * 1.3, DECK + 0.18),
                (way, 0, 0),
                0.09,
                RAIL,
                deep=0.12,
                proud=0.04,
            )
        railing(t, [(way * 6.42, -1.42), (way * 6.42, 1.42)], DECK, 0.95, RAIL, 0.72, 0.02, True)
    for s in (-1, 1):
        railing(t, [(-1.05, s * 1.44), (5.85, s * 1.44)], DECK, 0.95, RAIL, 1.15, 0.02)
        railing(t, [(-5.85, s * 1.44), (-4.05, s * 1.44)], DECK, 0.95, RAIL, 0.9, 0.02)
        t.turned(
            (0.4, s * 1.12, 0.82),
            (3, s * 1.12, 0.82),
            [(0, 0.05), (0.04, 0.2), (1.3, 0.2), (1.34, 0.05)],
            GEAR.shaded(1.3),
            16,
        )
    tank(t, (-1.75, 0.2), 1.05, (0.42, 1.0), GEAR, 0.16, 2)


def hood(t: Train, x: tuple[float, float], way: int, top: float) -> None:
    h = Hull(t)
    half = section(HOOD, DECK, top - 0.38, top, 2.6)
    far, near = (x[1], x[0]) if way > 0 else (x[0], x[1])
    front = through(
        [
            (DECK, far),
            (top - 0.6, far),
            (top - 0.3, far - way * 0.05),
            (top - 0.12, far - way * 0.18),
            (top, far - way * 0.5),
        ]
    )
    x0 = far - way * 0.5
    n = max(2, round(abs(x0 - near) / 1.2))
    h.body([near + (x0 - near) * k / n for k in range(n + 1)], half, GREEN)
    h.nose(x0, half, front, GREEN, 5.0, 24)
    h.layer(2.42, 2.56, ORANGE)
    for s in (-1, 1):
        h.mark(
            "front",
            [
                (s * 0.02, 2.2),
                (s * 0.02, 2.02),
                (s * 1.12, 2.42),
                (s * 1.12, 2.56),
                (s * 0.95, 2.56),
            ],
            ORANGE,
            way,
        )
    xs = [near + (x0 - near) * k / (n + 1) for k in range(n + 2)]
    hood_doors(h, HOOD, sorted(xs), (DECK + 0.08, 2.38), RAIL)
    hood_doors(h, HOOD, sorted(xs), (2.6, top - 0.36), RAIL)
    for u in xs[1:-1]:
        h.seam("top", [(u, -1.0), (u, 1.0)], wide=0.02, paint=GREEN.shaded(0.7))
    spot, _ = h.spot("front", 0.0, top - 0.22, way)
    lamp(t, spot, (way, 0, 0), 0.14, GREEN, deep=0.3, proud=0.08)
    h.letter("SM42-406", "front" if way > 0 else "back", (0, 2.74), 0.1, WHITE, "gill", 0.62)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        if way > 0:
            for a, b in ((2.35, 3.25), (3.35, 4.25)):
                louvre(t, face, s * HOOD, (a, b), (1.62, 2.38), GREEN, 9, share=0.5)
                louvre(t, face, s * HOOD, (a, b), (2.62, 2.9), GREEN, 4, share=0.5)
        else:
            louvre(t, face, s * HOOD, (-5.35, -4.45), (1.62, 2.32), GREEN, 9, share=0.5)


def cab(t: Train) -> None:
    h = Hull(t)
    half = section(CAB, DECK, 3.82, 4.02, 4.0)
    h.body([-3.98, -2.6, -1.18], half, GREEN, ends=(True, True))
    h.window(rect(-2.86, -1.6, 2.92, 3.74, 0.07, 3), wide=0.045)
    h.seam("side", [(-2.23, 2.92), (-2.23, 3.74)], wide=0.035, paint=GREEN)
    h.door((-3.72, -3.05), (DECK + 0.05, 3.84), out=CAB, handle=RAIL)
    h.window(rect(-3.58, -3.18, 2.92, 3.74, 0.06, 3), wide=0.035)
    for way in (-1, 1):
        for s in (-1, 1):
            low = 3.36 if way > 0 else 3.18
            h.window(
                rect(*sorted((s * 0.2, s * 1.02)), low, 3.76, 0.05, 3), way, "front", wide=0.035
            )
            h.window(
                rect(*sorted((s * 1.1, s * 1.38)), 2.8, 3.76, 0.05, 3), way, "front", wide=0.03
            )
            wiper(
                t,
                (-2.58 + way * 1.42, s * 0.7, low),
                (-2.58 + way * 1.42, s * 0.55, low + 0.25),
                (way, 0, 0),
            )
    for face in ("left", "right"):
        h.letter("SM42-406", face, (-2.05, 2.42), 0.22, WHITE, "gill", 1.35, 0.005, False)
        h.letter("PKP", face, (-2.2, 2.05), 0.14, WHITE, "gill", 0.4)
    h.close()
    eaves = [(-1.62, 3.86), (-1.5, 4.0), (-0.8, 4.22), (0.8, 4.22), (1.5, 4.0), (1.62, 3.86)]
    t.loft(
        [
            [(x, y * k, z - d) for y, z in eaves]
            for x, k, d in (
                (-4.18, 0.99, 0.03),
                (-4.0, 1.0, 0.0),
                (-1.16, 1.0, 0.0),
                (-0.98, 0.99, 0.03),
            )
        ],
        GREEN,
    )
    for s in (-1, 1):
        grab(t, -3.86, s * CAB, (1.65, 2.8), RAIL)
        grab(t, -2.96, s * CAB, (1.65, 2.8), RAIL)
    for y in (-0.35, 0.3):
        horn(t, (-2.4, y, 4.32), (1 if y < 0 else -1, 0, 0), 0.42, 0.075, CHROME)
        t.box((-2.44, -2.36), (y - 0.04, y + 0.04), (4.2, 4.32), IRON)


def top(t: Train) -> None:
    fan(t, 3.35, 0, 3.24, 0.6, FRAME, 0.1, 8, 4)
    roof_box(t, (-1.15, 0.35), (-0.72, 0.72), (3.12, 3.48), GREEN.shaded(0.92), 0.06)
    for x in (-0.75, -0.1):
        stack(t, x, 0.0, 3.46, 0.26, 0.13, IRON)
    with t.fine():
        for x in (1.3, 4.6, 5.6):
            for y in (-0.55, 0.55):
                t.pipe(
                    [
                        (x - 0.06, y, 3.2),
                        (x - 0.06, y, 3.3),
                        (x + 0.06, y, 3.3),
                        (x + 0.06, y, 3.2),
                    ],
                    0.014,
                    FRAME,
                    6,
                    0.02,
                )


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t, (-1.18, 6.05), 1, 3.24)
    hood(t, (-6.05, -3.98), -1, 3.07)
    cab(t)
    top(t)
    side = truck_frame((-1.3, 1.3), 1.0, 0.62, 0.36, 0.42)
    for x in (3.75, -3.75):
        bogie(t, x, (-1.3, 1.3), 0.55, side, GEAR, y=1.0, thick=0.13, box=0.17, coils=[(u, 0.42, 0.9, 0.09) for u in (-0.42, -0.2, 0.2, 0.42)],
              cylinders=[(0.7, 1.0, 1), (-0.7, 1.0, -1)])  # fmt: skip
    return finish(t, "quick" in REST)


engine().save("eng_sm42")
