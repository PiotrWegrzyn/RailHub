"""British Railways' Class 08 diesel shunter of 1952 as 08 920 in Rail Blue, 8.92 m over its buffers and 3.88 m high. After the old
game's `Class08`: outside frames and cranks with yellow rods, wasp stripes on both ends, white handrails.
"""

import itertools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    DARK,
    GEAR,
    IRON,
    Hull,
    finish,
    grab,
    horn,
    hoses,
    lamp,
    louvre,
    rail,
    section,
    stack,
    steps,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, WHITE, Paint, Train, _hull, rect
from train_parts import screw_coupling

BLUE = Paint((24, 90, 128))
YELLOW = Paint((250, 208, 54))
BLACK = Paint((32, 32, 36))
RED = Paint((168, 44, 36))
ROOF = Paint((86, 90, 94))
PALE = Paint((224, 226, 228))
FLOOR, HOOD, CAB, R = 1.42, 1.02, 1.29, 0.686
AXLES = (1.47, -0.28, -2.03)
BACK, FRONT = -3.86, 3.86


def wasp(
    h: Hull, plane: str, u: tuple[float, float], v: tuple[float, float], side: int, lean: int = 1
) -> None:
    """Yellow and black stripes across a part of a face, leaning up one way."""
    h.mark(plane, rect(*u, *v), YELLOW, side)
    tall = v[1] - v[0]
    n = math.ceil((u[1] - u[0] + tall) / 0.36)
    pieces = []
    for k in range(-n, n + 1):
        a = u[0] + k * 0.36
        foot, head = (a, a + tall) if lean > 0 else (a + tall, a)
        line = [(foot, v[0]), (foot + 0.18, v[0]), (head + 0.18, v[1]), (head, v[1])]
        kept = []
        for i, (p, q) in enumerate(line):
            p2, q2 = line[(i + 1) % 4]
            inside, after = u[0] <= p <= u[1], u[0] <= p2 <= u[1]
            if inside:
                kept.append((p, q))
            for edge in u if p < p2 else u[::-1]:
                if min(p, p2) < edge < max(p, p2) and (inside != after or not (inside or after)):
                    kept.append((edge, q + (q2 - q) * (edge - p) / (p2 - p)))
        if len(kept) > 2:
            pieces.append(kept)
    if pieces:
        h.mark(plane, pieces, BLACK, side)


def frame(t: Train) -> None:
    with t.both_sides():
        plate = [
            (-3.7, 1.25),
            (-3.7, 0.72),
            (-2.75, 0.62),
            (-2.45, 0.42),
            (-1.6, 0.42),
            (-1.45, 0.6),
            (-0.8, 0.6),
            (-0.7, 0.42),
            (0.14, 0.42),
            (0.24, 0.6),
            (0.9, 0.6),
            (1.05, 0.42),
            (1.9, 0.42),
            (2.2, 0.62),
            (3.7, 0.72),
            (3.7, 1.25),
        ]
        t.sheet("side", plate, (0.9, 0.95), BLACK, bevel=0.006)
        for x in AXLES:
            t.box((x - 0.24, x + 0.24), (0.94, 1.04), (0.46, 0.94), GEAR, 0.02)
            t.spring(x, 1.0, 1.24, 1.1, IRON, 7, 0.1, 0.09)
        t.box((BACK + 0.1, FRONT - 0.1), (0.8, 1.29), (FLOOR - 0.14, FLOOR), BLUE.shaded(0.8), 0.01)
        t.box((BACK + 0.1, FRONT - 0.1), (0.6, 1.28), (FLOOR, FLOOR + 0.008), ROOF.as_("matte"))
        t.turned(
            (-3.2, 1.05, 1.05),
            (3, 1.05, 1.05),
            [(0, 0.05), (0.03, 0.16), (0.5, 0.16), (0.53, 0.05)],
            GEAR.shaded(1.4),
            14,
        )
        for x in (2.5, -3.0):
            t.box((x - 0.2, x + 0.2), (1.0, 1.25), (0.85, 1.25), BLACK, 0.02)
    t.box((-3.7, 3.7), (-0.88, 0.88), (1.0, FLOOR), DARK)
    for x, angle in zip(AXLES, (-24, -24, -24), strict=True):
        t.wheels(x, R, BLACK, spokes=11, sides=40, weight=(70, 0.18), angle=angle)
        for s in (-1, 1):
            turn = math.radians(angle + (90 if s > 0 else 0))
            pin = (x + 0.33 * math.cos(turn), R + 0.33 * math.sin(turn))
            arm = _hull((x, R), 0.15, pin, 0.1)
            t.tube((x, s * 0.7, R), (x, s * 1.17, R), 0.09, IRON, 14)
            t.sheet("side", arm, sorted((s * 1.08, s * 1.16)), YELLOW)
            t.tube((pin[0], s * 1.1, pin[1]), (pin[0], s * 1.31, pin[1]), 0.05, STEEL, 12)
    for s in (-1, 1):
        turn = math.radians(-24 + (90 if s > 0 else 0))
        pins = [(x + 0.33 * math.cos(turn), R + 0.33 * math.sin(turn)) for x in AXLES]
        for a, b in itertools.pairwise(pins):
            t.rod(b, a, s * 1.19, YELLOW, (0.115, 0.115), 0.1, 0.05)
    for way in (-1, 1):
        x = way * FRONT
        t.box(sorted((x, x - way * 0.09)), (-1.29, 1.29), (0.72, FLOOR), RED, 0.012)
        for y in (-0.87, 0.87):
            t.buffer(x, y, 1.05, way, BLACK, 0.6, 0.23)
        screw_coupling(t, x, 1.02, way)
        hoses(t, x, 0.95, way, (-0.4, 0.4, 0.55), 0.4)
        for y in (-1, 1):
            steps(t, way * 3.5, y * 1.29, (0.42, 0.74, 1.06), PALE, 0.5, 0.2, FLOOR)
            rail(t, [(way * 3.78, y * 1.26, 0.45), (way * 3.78, y * 1.26, 2.35)], PALE, r=0.016)


def bonnet(t: Train) -> None:
    h = Hull(t)
    half = section(HOOD, FLOOR, 2.95, 3.7, 2.1)
    h.body([-2.4, -1.2, 0.0, 1.2, 2.4, 3.28], half, BLUE, ends=(False, True))
    wasp(h, "side", (2.86, 3.28), (FLOOR + 0.02, 3.1), 1, 1)
    wasp(h, "side", (2.86, 3.28), (FLOOR + 0.02, 3.1), -1, -1)
    h.layer(3.1, 3.13, Paint((210, 110, 50)), (-99, 3.27))
    for x in (-1.35, -0.4, 0.55, 1.5, 2.45):
        h.seam("top", [(x, -0.98), (x, 0.98)], wide=0.03, paint=BLUE.shaded(0.72))
    for a, b in ((-0.6, 0.02), (0.04, 0.66), (0.68, 1.3), (1.32, 1.94)):
        h.seam("side", rect(a, b, 2.2, 3.02, 0.02, 2), wide=0.012, closed=True)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        louvre(
            t,
            face,
            s * HOOD,
            (-1.55, -0.78),
            (2.15, 3.0),
            GEAR,
            8,
            upright=True,
            share=0.3,
            behind=DARK,
        )
        rail(
            t,
            [
                (-0.6, s * HOOD, 3.07),
                (-0.6, s * (HOOD + 0.08), 3.07),
                (1.98, s * (HOOD + 0.08), 3.07),
                (1.98, s * HOOD, 3.07),
            ],
            PALE,
            r=0.017,
        )
        with t.fine():
            for x in (2.12, 2.42):
                t.box((x, x + 0.03), sorted((s * HOOD, s * (HOOD + 0.12))), (2.05, 3.12), PALE)
            for k in range(6):
                z = 2.1 + k * 0.19
                t.box(
                    (2.12, 2.45),
                    sorted((s * (HOOD + 0.07), s * (HOOD + 0.11))),
                    (z, z + 0.03),
                    PALE,
                )
            for x in (-0.02, 0.6, 1.24, 1.88):
                t.box(
                    (x - 0.05, x - 0.03), sorted((s * HOOD, s * (HOOD + 0.035))), (2.5, 2.7), PALE
                )
        boxes = ((0.72, 2.12, 2.14), (-0.66, 0.66, 2.02), (-2.35, -1.6, 2.38))
        for a, b, top in boxes:
            t.box(
                (a, b), sorted((s * (HOOD - 0.02), s * 1.26)), (FLOOR, top), BLUE.shaded(1.04), 0.03
            )
            with t.fine():
                mid = (a + b) / 2
                t.box(
                    (mid - 0.006, mid + 0.006),
                    sorted((s * 1.26, s * 1.264)),
                    (FLOOR + 0.05, top - 0.05),
                    DARK,
                )
                for x in (mid - 0.1, mid + 0.06):
                    t.box((x, x + 0.04), sorted((s * 1.26, s * 1.285)), (1.72, 1.75), PALE)
        louvre(t, face, s * 1.26, (0.8, 1.35), (1.6, 2.0), BLUE, 6, share=0.75, deep=0.02)
        t.turned(
            (-1.95, s * 1.26, 2.12),
            (-1.95, s * 9, 2.12),
            [(0, 0.09), (0.03, 0.09), (0.035, 0.07), (0.035, 0)],
            PALE,
            16,
        )
    front = Hull(t)
    ring = [(0.74, FLOOR + 0.3), (0.74, 3.28), (0.6, 3.42), (0.0, 3.46)]
    front.body([3.2, 3.68], ring, YELLOW, ends=(False, True))
    front.close()
    louvre(
        t,
        "front",
        3.68,
        (-0.64, 0.64),
        (1.85, 3.3),
        YELLOW,
        13,
        upright=True,
        share=0.62,
        behind=BLACK,
        deep=0.045,
    )
    louvre(t, "top", 3.74, (2.3, 3.05), (-0.48, 0.48), ROOF, 9, upright=True, share=0.5)
    t.box((2.26, 3.09), (-0.52, 0.52), (3.6, 3.735), ROOF, 0.01)
    stack(t, 1.0, 0.0, 3.68, 0.2, 0.12, BLACK)
    for y in (-0.5, 0.5):
        lamp(t, (3.29, y * 1.75, 2.75), (1, 0, 0), 0.075, PALE)
    lamp(t, (3.69, 0.0, 3.36), (1, 0, 0), 0.06, PALE)
    with t.fine():
        for x in (-1.3, 0.55, 2.0):
            t.pipe(
                [(x, -0.05, 3.69), (x, -0.05, 3.8), (x, 0.05, 3.8), (x, 0.05, 3.69)],
                0.014,
                BLACK,
                6,
                0.03,
            )


def cab(t: Train) -> None:
    h = Hull(t)
    half = section(CAB, FLOOR, 3.1, 3.88, 2.1)
    h.body([BACK + 0.08, -3.1, -2.38], half, BLUE, ends=(True, True))
    h.layer(3.12, 9.0, ROOF)
    wasp(h, "front", (-CAB, 0.0), (FLOOR + 0.02, 3.1), -1, 1)
    wasp(h, "front", (0.0, CAB), (FLOOR + 0.02, 3.1), -1, -1)
    h.window(rect(-3.02, -2.5, 2.38, 3.02, 0.05, 3), wide=0.04)
    h.window(rect(-3.62, -3.36, 2.4, 3.0, 0.05, 3), wide=0.03)
    h.door((-3.7, -3.27), (FLOOR + 0.03, 3.1), out=CAB, handle=PALE)
    for s in (-1, 1):
        h.window(rect(*sorted((s * 0.34, s * 1.02)), 2.3, 3.0, 0.06, 3), -1, "front", wide=0.045)
        h.window(rect(*sorted((s * 1.08, s * 1.24)), 2.45, 3.05, 0.04, 2), 1, "front", wide=0.025)
    for x in (-3.4, -2.9):
        h.seam("top", [(x, -1.27), (x, 1.27)], wide=0.022, paint=ROOF.shaded(0.75))
    for face in ("left", "right"):
        h.letter("08 920", face, (-2.77, 2.08), 0.17, WHITE, "block", 0.62)
    h.close()
    with t.fine():
        for s in (1, -1):
            at = s * (HOOD + 0.002)
            turn = -s
            lines = (
                ((-0.27, 0.05), (0.27, 0.05)),
                ((-0.27, -0.05), (0.27, -0.05)),
                ((-0.12, 0.17), (0.09, 0.05)),
                ((-0.1, 0.05), (0.1, -0.05)),
                ((-0.09, -0.05), (0.12, -0.17)),
            )
            for (u0, v0), (u1, v1) in lines:
                bar = [
                    (-0.26 + turn * u, 2.56 + v + w)
                    for u, v, w in (
                        (u0, v0, -0.02),
                        (u1, v1, -0.02),
                        (u1, v1, 0.02),
                        (u0, v0, 0.02),
                    )
                ]
                t.sheet("side", bar, sorted((at, at + s * 0.004)), WHITE)
            for x in (-3.76, -3.2):
                grab(t, x, s * CAB, (1.65, 2.75), PALE)
    for y in (-0.7, 0.7):
        horn(t, (-3.2, y * 0.5, 3.96), (-1, 0, 0), 0.32, 0.06, IRON)
        wiper(t, (BACK + 0.07, y, 2.28), (BACK + 0.07, y * 0.8, 2.7), (-1, 0, 0))
    lamp(t, (BACK + 0.07, 0.0, 3.4), (-1, 0, 0), 0.075, PALE)


def engine() -> Train:
    t = Train()
    frame(t)
    bonnet(t)
    cab(t)
    return finish(t, "quick" in REST)


engine().save("eng_class08")
