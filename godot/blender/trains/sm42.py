"""Fablok's SM42 diesel shunter of 1963 in green with orange chevrons, 14.24 m over its buffers, 4.4 m high.

Drawn anew after photographs: 394 seen square from the side gave every place along it (7.5 m between its bogies), 907 and the
restored engine at Chorzele the front with its chevrons, the FABLOK wings and the lamps on the deck, 769 at Chabowka the left side
with its other grilles, the plates and the bogies. The old game's `Shunter` has its hoods too wide and too low; its paint and its
number stay. The long hood leads. x is forward, y to its left and z up from the rails.
"""

import math
import sys
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    DARK,
    GEAR,
    IRON,
    RUBBER,
    Hull,
    big_lamp,
    bogie,
    each_side,
    fan,
    finish,
    horn,
    louvre,
    plate_buffer,
    rail,
    room,
    section,
    small_print,
    stack,
    through,
    truck_frame,
    wiper,
)
from train_kit import REST, STEEL, WHITE, Paint, Train, curved, rect, rounded
from train_parts import screw_coupling
from train_people import GREY_HAIR, RUDDY, Look, person

GREEN = Paint((26, 112, 82))
ORANGE = Paint((238, 122, 34))
FRAME = Paint((56, 55, 56))
DECKING = Paint((74, 72, 70), "matte")
RAIL = Paint((222, 224, 224))
PLATE = Paint((26, 28, 30))
SILVER = Paint((196, 200, 204), "metal")
WALLS = Paint((186, 184, 164), "matte")
FLOOR = Paint((92, 84, 78), "matte")
DESK = Paint((92, 108, 104), "matte")
SEAT = Paint((70, 52, 44), "matte")
DECK, HOOD, CAB = 1.42, 0.95, 1.46
BAND, TOP = (2.98, 3.22), 3.5
NOSE, FACE, EDGE = 6.22, 6.5, 6.84
"""Where a hood ends, the buffer beam's face and the edge of the deck, either way of the middle."""
WALL = (-3.72, -1.43)
DOOR, PANE = (-3.35, -2.78), (-2.68, -1.5)
SILL = 1.95
UPPER = [(0.74, 3.1), (1.36, 3.1), (1.3, 3.72), (0.74, 3.78)]
LOWER = rect(1.03, 1.37, 2.42, 2.94, 0.08, 4)


def side_pane() -> list[tuple[float, float]]:
    a, b = PANE
    return rounded([(a, 3.03), (b, 3.03), (b - 0.1, 3.74), (a, 3.74)], 0.07, 4)


def door_pane() -> list[tuple[float, float]]:
    return rect(DOOR[0] + 0.05, DOOR[1] - 0.05, 3.07, 3.76, 0.07, 4)


def seen(way: int, s: int, outline: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(s * u, v) for u, v in outline]


def hood(t: Train, near: float, way: int) -> None:
    """A hood from the cab to its end: the band and the chevrons, its doors with their hinges and handles, and the lamp in its roof."""
    h = Hull(t)
    far = way * NOSE
    half = section(HOOD, DECK, BAND[1] + 0.01, TOP, 2.2)
    front = through(
        [
            (DECK, far),
            (BAND[1], far),
            (3.34, far - way * 0.05),
            (3.44, far - way * 0.16),
            (TOP, far - way * 0.42),
        ]
    )
    x0 = far - way * 0.42
    n = max(2, round(abs(x0 - near) / 1.2))
    h.body([near + (x0 - near) * k / n for k in range(n + 1)], half, GREEN)
    h.nose(x0, half, front, GREEN, 5.0, 28, 0.08)
    h.layer(*BAND, ORANGE)
    h.mark("front", [(-0.65, BAND[0]), (0.65, BAND[0]), (0, 2.42)], ORANGE, way)
    h.mark("front", [(-0.52, BAND[1]), (0.52, BAND[1]), (0, 2.74)], GREEN, way)
    for s in (-1, 1):
        h.mark("front", [(0, 2.14), (s * 0.67, 2.68), (s * 0.67, 2.36), (0, 1.86)], ORANGE, way)
    h.mark("front", rect(-0.93, 0.93, DECK, DECK + 0.05), DARK, way)
    for u in (-0.67, -0.34, 0.0, 0.34, 0.67):
        h.seam("front", [(u, DECK + 0.05), (u, BAND[0] - 0.01)], way, 0.012)
    h.seam("front", [(-0.67, BAND[0] - 0.005), (0.67, BAND[0] - 0.005)], way, 0.012)
    seams = (-6.0, -5.85, -5.41, -4.92, -4.44, -3.97) if way < 0 else (-1.36, -0.94, -0.51, -0.04, 0.44, 0.92, 1.41, 1.84, 2.26, 2.77, 3.48, 5.04, 5.2, 5.58, 6.0)  # fmt: skip
    for u in seams[1:-1]:
        h.seam("side", [(u, DECK + 0.06), (u, BAND[0] - 0.02)], wide=0.014)
    for z in (DECK + 0.06, BAND[0] - 0.02):
        h.seam("side", [(seams[1], z), (seams[-2], z)], wide=0.012)
    h.seam("side", [(near, BAND[1] + 0.015), (x0, BAND[1] + 0.015)], wide=0.014)
    for u in (-5.2, -4.4) if way < 0 else (0.2, 1.9, 3.6, 5.2):
        h.seam("top", [(u, -0.9), (u, 0.9)], wide=0.02, paint=GREEN.shaded(0.62))
    h.close()
    with t.fine(), each_side(t):
        for a, b in pairwise(seams[1:-1]):
            if b - a > 0.8:
                continue
            for z in (1.72, 2.68):
                t.tube((a, HOOD + 0.008, z - 0.05), (a, HOOD + 0.008, z + 0.05), 0.013, GREEN, 6)
            t.box((b - 0.1, b - 0.02), (HOOD, HOOD + 0.028), (2.19, 2.21), STEEL.shaded(0.8), 0.005)
        for k in range(int(abs(x0 - near) / 0.42)):
            u = near + way * (0.2 + 0.42 * k)
            t.tube((u, HOOD, BAND[1] + 0.015), (u, HOOD + 0.014, BAND[1] + 0.015), 0.012, DARK, 6)
    lamp = (far + way * 0.02, 0.0, 3.5)
    t.loft(
        [
            [
                (x, r * math.cos(a), z + r * math.sin(a))
                for a in [math.tau * k / 20 for k in range(20)]
            ]
            for x, z, r in (
                (far - way * 0.02, 3.5, 0.215),
                (far - way * 0.3, 3.49, 0.21),
                (far - way * 0.62, 3.42, 0.14),
                (far - way * 0.8, 3.38, 0.06),
            )
        ],
        GREEN,
    )
    big_lamp(t, lamp, (way, 0, 0), 0.215, GREEN, GREEN.shaded(1.1), 0.16, red=False)


def wings(t: Train, x: float, way: int) -> None:
    """The maker's sign on the band: a shield with FABLOK on it between silver wings."""
    lay = sorted((x, x + way * 0.02))
    with t.fine():
        shield = [
            (-0.24, 3.215),
            (0.24, 3.215),
            (0.22, 3.15),
            (0.06, 3.06),
            (0, 3.035),
            (-0.06, 3.06),
            (-0.22, 3.15),
        ]
        t.sheet("front", shield, lay, SILVER, bevel=0.006)
        for s in (-1, 1):
            for k, (long, low) in enumerate(((0.42, 3.18), (0.34, 3.145), (0.27, 3.11))):
                feather = [
                    (s * (0.2 - 0.035 * k), low),
                    (s * (long - 0.05), low),
                    (s * long, low + 0.03),
                    (s * (0.2 - 0.035 * k), low + 0.03),
                ]
                t.sheet("front", feather, sorted((x, x + way * 0.015)), SILVER)
    face = "front" if way > 0 else "back"
    small_print(
        t,
        "FABLOK",
        face,
        x + way * 0.02,
        (0, 3.165),
        0.05,
        PLATE,
        "narrow",
        length=0.3,
        depth=0.002,
    )


def grilles(t: Train) -> None:
    """The slats and the mesh in the hoods' doors: the radiators' on both sides, and those each side has of its own."""
    dark = GREEN.shaded(0.8)
    for s, face in ((1, "left"), (-1, "right")):
        at = s * HOOD
        upright = [
            ((-1.31, -1.0), (1.5, 2.14)),
            ((-1.31, -1.0), (2.2, 2.9)),
            ((-0.88, -0.57), (1.5, 2.14)),
            ((-0.88, -0.57), (2.2, 2.9)),
            ((-4.86, -4.5), (2.16, 2.9)),
            ((-4.4, -4.04), (2.16, 2.9)),
        ]
        if s > 0:
            upright += [((5.1, 5.74), (1.5, 2.9)), ((0.14, 0.86), (1.5, 2.3))]
        for x, z in upright:
            louvre(
                t,
                face,
                at,
                x,
                z,
                dark,
                round((x[1] - x[0]) / 0.045),
                upright=True,
                share=0.42,
                deep=0.02,
            )
        for x in ((3.52, 4.19), (4.27, 4.98)):
            louvre(t, face, at, x, (1.58, 2.9), FRAME.shaded(0.9), 17, share=0.45, deep=0.022)


def cab(t: Train) -> None:
    """The cab over both hoods' width: windows all round, the doors by the short hood, plates, rails, and the roof with its peaks."""
    h = Hull(t)
    half = section(CAB, DECK, 3.8, 3.86, 4.0)
    a, b = WALL
    h.body([a, (a + b) / 2, b], half, GREEN, ends=(True, True))
    h.glaze(side_pane(), wide=0.035)
    h.glaze(door_pane(), wide=0.03)
    for way in (-1, 1):
        for s in (-1, 1):
            h.glaze(rounded(seen(way, s, UPPER), 0.06, 4), way, "front", wide=0.035)
            h.glaze(seen(way, s, LOWER), way, "front", wide=0.03)
    h.door(DOOR, (SILL, 3.8), handle=None)
    h.seam("side", [(DOOR[0], DECK + 0.04), (DOOR[0], SILL)], wide=0.012)
    h.seam("side", [(DOOR[1], DECK + 0.04), (DOOR[1], SILL)], wide=0.012)
    h.seam("side", [(PANE[0] + 0.55, 1.9), (PANE[1] - 0.03, 1.9)], wide=0.01)
    h.seam("side", [(PANE[0] + 0.55, 1.9), (PANE[0] + 0.55, 2.3), (PANE[1] - 0.03, 2.3)], wide=0.01)
    for face in ("left", "right"):
        h.letter(
            "Nap. bat. 96 V", face, (PANE[1] - 0.2, 1.53), 0.045, WHITE, "gill", 0.4, 0.003, True
        )
    h.close()
    with each_side(t):
        t.box(
            (PANE[0] + 0.56, PANE[0] + 0.59),
            (CAB - 0.02, CAB + 0.012),
            (3.03, 3.74),
            RUBBER,
            0.004,
        )
        t.box((DOOR[0] + 0.1, DOOR[1] - 0.1), (CAB - 0.12, CAB + 0.001), (1.55, 1.72), DARK)
        t.box((DOOR[0] + 0.08, DOOR[1] - 0.08), (CAB, CAB + 0.06), (1.7, 1.73), GREEN, 0.008)
        for x in (DOOR[0] - 0.06, DOOR[1] + 0.05):
            line = [
                (x, CAB, DECK + 0.02),
                (x, CAB + 0.08, DECK + 0.04),
                (x, CAB + 0.08, 2.96),
                (x, CAB, 2.98),
            ]
            rail(t, line, RAIL, r=0.016, bend=0.04)
        rail(
            t,
            [
                (PANE[0] + 0.1, CAB, 2.6),
                (PANE[0] + 0.12, CAB + 0.06, 2.6),
                (PANE[1] - 0.06, CAB + 0.06, 2.6),
                (PANE[1] - 0.04, CAB, 2.6),
            ],
            RAIL,
            r=0.014,
            bend=0.03,
        )
        with t.fine():
            t.box((DOOR[1] - 0.12, DOOR[1] - 0.03), (CAB, CAB + 0.04), (2.96, 2.99), STEEL, 0.006)
            for z in (2.2, 3.0, 3.6):
                t.box((DOOR[0] - 0.02, DOOR[0] + 0.025), (CAB, CAB + 0.02), (z - 0.05, z + 0.05), GREEN.shaded(0.8), 0.005)  # fmt: skip
    for s, face in ((1, "left"), (-1, "right")):
        for words, middle, z, high, wide, font in (
            ("PKP", -2.39, 2.77, 0.19, 0.46, "slab"),
            ("SM42", -2.4, 2.44, 0.18, 0.44, "gill"),
            ("406", -2.4, 2.2, 0.18, 0.32, "gill"),
        ):
            lay = sorted((s * CAB, s * (CAB + 0.014)))
            board = rect(middle - wide / 2, middle + wide / 2, z - high / 2, z + high / 2, 0.025, 3)
            t.sheet("side", board, lay, PLATE)
            rim = [
                (middle + (u - middle) * 0.94, z + (v - z) * 0.86)
                for u, v in rect(
                    middle - wide / 2, middle + wide / 2, z - high / 2, z + high / 2, 0.025, 3
                )
            ]
            inner = [(middle + (u - middle) * 0.9, z + (v - z) * 0.76) for u, v in board]
            t.sheet("side", rim, sorted((s * (CAB + 0.013), s * (CAB + 0.017))), WHITE, [inner])
            t.lettering(
                words,
                face,
                s * (CAB + 0.014),
                (middle, z),
                high * 0.56,
                WHITE,
                font,
                length=wide * 0.76,
                depth=0.004,
            )
        with t.fine():
            t.sheet(
                "side",
                rect(-2.72, -2.1, 1.88, 2.04),
                sorted((s * CAB, s * (CAB + 0.006))),
                Paint((228, 228, 220)),
            )
            for words, z in (("Zakład Taboru", 1.99), ("w Nowym Sączu", 1.925)):
                t.lettering(
                    words,
                    face,
                    s * (CAB + 0.006),
                    (-2.41, z),
                    0.045,
                    PLATE,
                    "gill",
                    length=0.44,
                    depth=0.002,
                )
    roof(t)
    inside(t)


def roof(t: Train) -> None:
    """The cab's roof: one bent sheet that runs past both walls, further at the short hood, with a peak against the sun at each end."""
    bow = [
        (-1.56, 3.82),
        (-1.5, 3.88),
        (-1.18, 4.04),
        (-0.7, 4.14),
        (0, 4.18),
        (0.7, 4.14),
        (1.18, 4.04),
        (1.5, 3.88),
        (1.56, 3.82),
    ]
    rows = [
        (x, [(y * wide, z - drop) for y, z in bow])
        for x, wide, drop in (
            (-4.42, 0.9, 0.12),
            (-4.28, 0.97, 0.04),
            (-4.0, 1.0, 0.0),
            (-1.4, 1.0, 0.0),
            (-1.2, 0.98, 0.03),
            (-1.06, 0.92, 0.1),
        )
    ]
    t.loft(
        [[(x, y, z) for y, z in row] + [(x, y, z - 0.03) for y, z in row[::-1]] for x, row in rows],
        GREEN,
    )
    t.box((-2.52, -1.96), (-0.36, 0.36), (4.12, 4.3), GREEN.shaded(0.9), 0.03)
    with t.fine():
        for k in range(5):
            t.box((-2.44 + 0.09 * k, -2.41 + 0.09 * k), (-0.363, 0.363), (4.17, 4.26), DARK, 0.004)
        for x in (-4.02, -1.42):
            strap = [(y * 0.995, z + 0.004) for y, z in bow]
            t.loft(
                [
                    [(u, y, z) for y, z in strap] + [(u, y, z - 0.02) for y, z in strap[::-1]]
                    for u in (x, x + 0.05)
                ],
                GREEN.shaded(0.86),
            )
    for y, way in ((-1.02, 1), (1.02, -1)):
        x = -1.36 if way > 0 else -3.8
        horn(t, (x, y, 3.86), (way, 0, 0), 0.26, 0.085, GREEN.shaded(0.9))
    for way in (-1, 1):
        x = WALL[1] if way > 0 else WALL[0]
        for s in (-1, 1):
            wiper(t, (x, s * 1.02, 3.76), (x, s * 0.98, 3.36), (way, 0, 0))


def inside(t: Train) -> None:
    """What the cab's windows show: its walls, the desk between two seats, and the driver."""
    a, b = WALL
    grow = lambda line: [
        (
            sum(u for u, _ in line) / len(line) + (u - sum(p[0] for p in line) / len(line)) * 1.04,
            sum(v for _, v in line) / len(line) + (v - sum(p[1] for p in line) / len(line)) * 1.04,
        )
        for u, v in line
    ]
    ends = [
        grow(seen(1, s, line))
        for s in (-1, 1)
        for line in (rounded(seen(1, 1, UPPER), 0.06, 4), LOWER)
    ]
    room(
        t,
        [(a + 0.06, -1.39), (b - 0.06, -1.39), (b - 0.06, 1.39), (a + 0.06, 1.39)],
        (SILL, 3.82),
        WALLS,
        FLOOR,
        [grow(side_pane()), grow(door_pane())],
        ends,
        ends,
    )
    t.box((-2.2, -1.56), (-0.62, 0.62), (SILL, 2.92), DESK, 0.03)
    t.box((-2.26, -1.6), (-0.66, 0.66), (2.92, 2.97), DESK.shaded(0.7), 0.015)
    with t.fine():
        for y in (-0.42, -0.2, 0.02, 0.24):
            t.turned(
                (-1.9, y, 2.972),
                (-1.9, y, 9),
                [(0.0, 0.075), (0.015, 0.075), (0.018, 0.06)],
                SILVER,
                14,
                caps=False,
            )
            t.turned(
                (-1.9, y, 2.972),
                (-1.9, y, 9),
                [(0.004, 0.06), (0.005, 0.0)],
                Paint((232, 230, 220)),
                12,
                caps=False,
            )
        for y in (-0.5, 0.5):
            t.handwheel((-2.12, y, 3.02), (0, 0, 1), 0.13, IRON)
            t.tube((-2.12, y, 2.96), (-2.12, y, 3.02), 0.018, IRON, 7)
    for s in (-1, 1):
        t.box((-2.5, -2.08), (s * 1.0 - 0.21, s * 1.0 + 0.21), (2.4, 2.5), SEAT, 0.03)
        t.box((-2.52, -2.43), (s * 1.0 - 0.21, s * 1.0 + 0.21), (2.5, 2.98), SEAT, 0.03)
        t.tube((-2.3, s * 1.0, SILL), (-2.3, s * 1.0, 2.4), 0.045, IRON, 10)
    look = Look(
        Paint((52, 70, 104), "matte"),
        "cap",
        Paint((40, 46, 62), "matte"),
        skin=RUDDY,
        hair=GREY_HAIR,
    )
    with t.moved(-2.32, -1.0, 2.5):
        person(t, look, hands=((0.38, -0.1, 0.42), (0.36, 0.32, 0.46)), gaze=12)


def on_the_hood(t: Train) -> None:
    """The box over the engine by the cab with its louvres and the exhaust, the radiators' fan, lifting eyes and the flap on the band."""
    rows = []
    for x, low, high, wide in (
        (-1.43, 3.4, 4.1, 0.7),
        (0.6, 3.4, 4.1, 0.7),
        (0.88, 3.4, 4.02, 0.68),
        (0.96, 3.4, 3.84, 0.64),
    ):
        rows.append(
            [
                (x, -wide, low),
                (x, wide, low),
                (x, wide, high - 0.12),
                (x, wide - 0.05, high - 0.03),
                (x, wide - 0.14, high),
                (x, -wide + 0.14, high),
                (x, -wide + 0.05, high - 0.03),
                (x, -wide, high - 0.12),
            ]
        )
    t.loft(rows, GREEN)
    with t.fine(), each_side(t):
        for row in range(2):
            for k in range(6):
                x = -1.2 + 0.33 * k
                for n in range(4):
                    t.box(
                        (x, x + 0.24),
                        (0.7, 0.708),
                        (3.62 + 0.18 * row + 0.03 * n, 3.632 + 0.18 * row + 0.03 * n),
                        DARK,
                    )
    stack(t, -1.12, 0.22, 4.08, 0.2, 0.15, IRON)
    stack(t, -1.12, -0.22, 4.08, 0.2, 0.15, IRON)
    fan(t, 4.12, 0, TOP + 0.01, 0.62, FRAME, 0.07, 8, 4)
    with t.fine():
        for x in (-5.7, -4.3, 1.4, 2.9, 5.2):
            for y in (-0.5, 0.5):
                t.pipe(
                    [
                        (x - 0.06, y, TOP - 0.05),
                        (x - 0.06, y, TOP + 0.06),
                        (x + 0.06, y, TOP + 0.06),
                        (x + 0.06, y, TOP - 0.05),
                    ],
                    0.013,
                    GREEN.shaded(0.8),
                    6,
                    0.025,
                )
        with each_side(t):
            t.box((0.3, 0.63), (HOOD - 0.02, HOOD + 0.03), (2.86, 3.24), GREEN, 0.012)
            for x in (-4.9, 0.05, 5.0):
                t.sheet(
                    "side",
                    rect(x, x + 0.13, BAND[1] + 0.05, BAND[1] + 0.17),
                    (HOOD - 0.06, HOOD - 0.02),
                    WHITE,
                )


def frame(t: Train) -> None:
    """The deck and the sills under it, deeper where the steps to the cab are cut into them."""
    t.box((-EDGE, EDGE), (-1.49, 1.49), (DECK - 0.035, DECK), DECKING)
    t.box((-FACE, FACE), (-1.3, 1.3), (0.94, DECK - 0.03), DARK)
    with t.both_sides():
        sill = [
            (-FACE, DECK - 0.03),
            (FACE, DECK - 0.03),
            (FACE, 0.6),
            (FACE - 0.28, 0.6),
            (FACE - 0.42, 0.93),
            (-2.0, 0.93),
            (-2.3, 0.62),
            (-3.42, 0.62),
            (-3.72, 0.93),
            (-FACE + 0.42, 0.93),
            (-FACE + 0.28, 0.6),
            (-FACE, 0.6),
        ]
        holes = [rect(-3.06, -2.68, z, z + 0.15) for z in (0.68, 0.9, 1.12)]
        t.sheet("side", sill, (1.44, 1.47), FRAME, holes, bevel=0.004)
        for z in (0.68, 0.9, 1.12):
            t.box((-3.06, -2.68), (1.28, 1.44), (z - 0.02, z), DECKING)
            t.box((-3.06, -2.68), (1.26, 1.28), (z, z + 0.17), DARK)
        with t.fine():
            for x in (-3.3, -2.45):
                t.tube((x, 1.47, 0.86), (x, 1.485, 0.86), 0.045, FRAME.shaded(1.3), 12)
            for x in (-1.0, 1.2, 3.4, 5.2):
                t.box((x, x + 0.012), (1.47, 1.476), (0.95, DECK - 0.04), DARK)
            for x in (-5.4, -4.2, 0.2, 2.4, 4.4):
                t.tube((x, 1.47, 1.3), (x, 1.483, 1.3), 0.018, FRAME.shaded(1.4), 7)
    for face, s in (("left", 1), ("right", -1)):
        for words, x, wide in (
            ("|- 14,24 m -|", 4.6, 0.62),
            ("Masa własna 68,0 t", 2.2, 0.8),
            ("|- 7,50 m -|", -0.4, 0.55),
            ("Ham. O-GP", -4.6, 0.5),
        ):
            small_print(
                t,
                words,
                face,
                s * 1.47,
                (x, 1.2),
                0.065,
                WHITE.shaded(0.9),
                "gill",
                length=wide,
                depth=0.002,
            )


def beam(t: Train) -> None:
    """The front end from its beam down: buffers, hook, hoses with their cocks, the shunters' handles, the ploughs and what stands on
    the deck's edge."""
    outline = [
        (-1.48, DECK - 0.035),
        (1.48, DECK - 0.035),
        (1.48, 0.6),
        (1.2, 0.6),
        (1.2, 0.98),
        (0.42, 0.98),
        (0.32, 0.92),
        (-0.32, 0.92),
        (-0.42, 0.98),
        (-1.2, 0.98),
        (-1.2, 0.6),
        (-1.48, 0.6),
    ]
    t.sheet("front", outline, (FACE - 0.03, FACE), ORANGE, bevel=0.005)
    pocket = rounded(
        [(-0.29, 1.02), (0.29, 1.02), (0.29, 1.36), (0.22, 1.37), (-0.22, 1.37), (-0.29, 1.36)],
        0.04,
        3,
    )
    t.sheet("front", pocket, (FACE, FACE + 0.04), IRON, bevel=0.008)
    screw_coupling(t, FACE + 0.04, 1.13, 1)
    for s in (-1, 1):
        plate_buffer(t, FACE, s * 0.875, 1.06, 1)
        with t.fine():
            for y, cock in (
                (0.46, Paint((190, 40, 38), "gloss")),
                (0.62, Paint((222, 184, 40), "gloss")),
            ):
                t.box((FACE - 0.02, FACE + 0.1), (s * y - 0.035, s * y + 0.035), (0.86, 0.95), cock, 0.01)  # fmt: skip
                t.pipe(
                    curved(
                        [
                            (FACE + 0.08, s * y, 0.9),
                            (FACE + 0.2, s * y, 0.76),
                            (FACE + 0.12, s * (y - 0.04), 0.5),
                            (FACE - 0.04, s * (y - 0.06), 0.52),
                        ],
                        5,
                    ),
                    0.025,
                    RUBBER,
                    8,
                    0.0,
                )
        rail(
            t,
            [
                (FACE - 0.02, s * 1.14, 0.98),
                (FACE + 0.12, s * 1.14, 0.8),
                (FACE + 0.12, s * 0.5, 0.8),
                (FACE - 0.02, s * 0.5, 0.96),
            ],
            RAIL,
            r=0.014,
            bend=0.04,
        )
        blade = []
        for y, back, low in ((0.36, 0.0, 0.2), (0.8, -0.03, 0.2), (1.24, -0.14, 0.34)):
            line = [
                (0.1, low),
                (0.02, low + 0.12),
                (-0.01, low + 0.26),
                (0.03, 0.62 if low < 0.3 else 0.64),
            ]
            blade.append(
                [(FACE + back + x, s * y, z) for x, z in line]
                + [(FACE - 0.025 + back + x, s * y, z) for x, z in line[::-1]]
            )
        t.loft(blade, IRON)
        for y in (0.5, 1.0):
            t.box((FACE - 0.16, FACE - 0.03), sorted((s * y, s * (y + 0.07))), (0.45, 0.98), DARK)
        big_lamp(t, (EDGE + 0.02, s * 1.24, 1.66), (1, 0, 0), 0.2, GREEN, GREEN.shaded(1.1), 0.24)
        t.box((EDGE - 0.17, EDGE - 0.09), (s * 1.24 - 0.13, s * 1.24 + 0.13), (DECK, 1.5), GREEN)
        with t.fine():
            t.pipe(
                [
                    (EDGE - 0.12, s * 1.24 - 0.05, 1.86),
                    (EDGE - 0.12, s * 1.24 - 0.05, 1.95),
                    (EDGE - 0.12, s * 1.24 + 0.05, 1.95),
                    (EDGE - 0.12, s * 1.24 + 0.05, 1.86),
                ],
                0.014,
                GREEN,
                7,
                0.02,
            )
        x, y = EDGE - 0.05, 1.44
        hoop = [
            (x - 0.18, s * y, DECK),
            (x - 0.14, s * (y - 0.03), 2.1),
            (x - 0.02, s * (y - 0.2), 2.52),
            (x, 0, 2.54),
        ]
        rail(t, hoop, RAIL, r=0.02, bend=0.14)
        for at in (0.32, 0.98):
            rail(t, [(x, s * at, DECK), (x, s * at, 2.54)], RAIL, r=0.018)
    rail(t, [(EDGE - 0.05, -0.98, 1.78), (EDGE - 0.05, 0.98, 1.78)], RAIL, r=0.016)


def signs(t: Train, way: int) -> None:
    face = "front" if way > 0 else "back"
    x = way * (FACE + 0.001)
    for words, z in (("SM42", 1.29), ("406", 1.17)):
        small_print(t, 
            words, face, x, (-way * 0.48, z), 0.09, WHITE, "gill", length=0.28 if z > 1.2 else 0.2, depth=0.003,
        )  # fmt: skip
    with t.fine():
        ring = rect(way * 0.44 - 0.11, way * 0.44 + 0.11, 1.21, 1.33, 0.055, 5)
        hole = [(way * 0.44 + (u - way * 0.44) * 0.9, 1.27 + (v - 1.27) * 0.84) for u, v in ring]
        t.sheet("front", ring, sorted((x, x + way * 0.003)), WHITE, [hole])
    small_print(
        t,
        "850kN",
        face,
        x,
        (way * 0.44, 1.27),
        0.055,
        WHITE,
        "narrow",
        length=0.16,
        depth=0.003,
    )


def rails(t: Train) -> None:
    """The white rails along the walkways, bent down at both ends."""
    with each_side(t):
        for a, b, posts in (
            (-0.78, 5.9, (0.56, 1.9, 3.23, 4.57)),
            (-5.7, -4.25, (-4.98,)),
        ):
            y = 1.42
            line = [
                (a, y, DECK),
                (a, y, 2.42),
                (a + 0.14, y, 2.52),
                (b - 0.14, y, 2.52),
                (b, y, 2.42),
                (b, y, DECK),
            ]
            rail(t, line, RAIL, r=0.019, bend=0.08)
            rail(t, [(a, y, 1.74), (b, y, 1.74)], RAIL, r=0.016)
            for x in posts:
                rail(t, [(x, y, DECK), (x, y, 2.52)], RAIL, r=0.017)
            with t.fine():
                for x in (a, *posts, b):
                    t.box((x - 0.05, x + 0.05), (y - 0.035, y + 0.035), (DECK, DECK + 0.015), RAIL)


def under(t: Train) -> None:
    """The bogies with coil springs either side of each axlebox and their long brake rods, and the tanks between them."""
    side = truck_frame((-1.3, 1.3), 1.0, 0.74, 0.5, 0.5, 0.16)
    for x in (3.75, -3.75):
        bogie(
            t,
            x,
            (-1.3, 1.3),
            0.55,
            side,
            GEAR.shaded(1.15),
            y=1.0,
            thick=0.12,
            box=0.17,
            coils=[(a + u, 0.44, 0.9, 0.085) for a in (-1.3, 1.3) for u in (-0.34, 0.34)],
            cylinders=[(1.72, 0.66, 1), (-1.72, 0.66, -1)],
        )
        with each_side(t):
            t.tube((x - 1.7, 1.2, 0.36), (x + 1.7, 1.2, 0.36), 0.028, GEAR.shaded(1.3), 8)
            with t.fine():
                for u in (-0.5, 0.5):
                    t.bar(
                        [(x + u, 1.18, 0.78), (x + u * 1.15, 1.2, 0.36)],
                        0.03,
                        0.02,
                        GEAR.shaded(1.2),
                    )
    with each_side(t):
        for a, b, low in ((-1.28, -0.62, 0.4), (-0.56, 0.1, 0.4), (0.16, 0.4, 0.5)):
            t.box((a, b), (0.6, 1.26), (low, 0.92), GEAR.shaded(1.25), 0.03)
        t.turned(
            (0.62, 0.98, 0.66),
            (9, 0.98, 0.66),
            [(0, 0.05), (0.05, 0.21), (1.05, 0.21), (1.1, 0.05)],
            GEAR.shaded(1.4),
            20,
        )
        with t.fine():
            for x in (0.85, 1.45):
                t.turned((x, 0.98, 0.66), (9, 0.98, 0.66), [(0, 0.216), (0.04, 0.216)], IRON, 20)
            t.box((-0.3, -0.27), (1.26, 1.275), (0.46, 0.86), WHITE.shaded(0.8))
    t.box((-1.2, 0.0), (-0.6, 0.6), (0.4, 0.92), GEAR)


def engine() -> Train:
    t = Train()
    frame(t)
    hood(t, WALL[1], 1)
    hood(t, WALL[0], -1)
    grilles(t)
    on_the_hood(t)
    cab(t)
    beam(t)
    with t.moved(turn=180):
        beam(t)
    for way in (-1, 1):
        wings(t, way * (NOSE + 0.002), way)
        signs(t, way)
    rails(t)
    under(t)
    return finish(t, "quick" in REST)


engine().save("eng_sm42")
