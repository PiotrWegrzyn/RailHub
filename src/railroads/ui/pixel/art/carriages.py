"""The carriages of the town as lit models in metres (railroads.ui.pixel.art.carriage_parts) after
real ones: landaus, broughams and gigs, hansom cabs, omnibuses, mail coaches and the steam fire
engine.

Each stands on the middle of its whole length, horses and all, facing along u, v running to its
right, at its true size: whoever sets it down draws it DRAWN times that."""

import itertools
import math
from dataclasses import replace

from railroads.ui.pixel.art.carriage_parts import (
    BOARDS,
    BRASS,
    CURTAIN,
    DARK_SOOT,
    IRONWORK,
    LACQUER,
    LEATHER,
    OAK,
    PANE,
    axle,
    cabin_side,
    carriage_lamp,
    cushion,
    first,
    hull,
    pair,
    pole,
    reins,
    shafts,
    single,
    spring,
    wrapped,
)
from railroads.ui.pixel.art.figures import Man, Woman, man, woman
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_folk import HELD_OUT, coachman, fare, lady_riding
from railroads.ui.pixel.art.street_parts import lettered, limb, loft, panel, sheen, unit

# Each look of a carriage: its body, its wheels, its lining and its horses.
LANDAUS: tuple[tuple[RGB, RGB, RGB, tuple[str, str]], ...] = (
    ((44, 110, 78), (236, 200, 96), (196, 66, 58), ("bay", "bay")),
    ((170, 46, 52), (222, 70, 58), (236, 222, 192), ("grey", "grey")),
    ((58, 88, 158), (236, 200, 96), (222, 206, 172), ("chestnut", "chestnut")),
)


def landau(s: Scene, look: int = 0) -> None:
    """An open landau and pair, after the Brewster company's drawing of one: a boat-shaped body
    with both its hoods folded, a coachman on the box and a couple facing ahead."""
    body, wheels, lining, names = LANDAUS[look % len(LANDAUS)]
    with s.placed(-1.35):
        coat = sheen(s, body, 0.75)
        wheel = Paint(wheels)
        axle(s, -1.12, 0.56, 1.46, wheel, 14)
        axle(s, 1.16, 0.46, 1.36, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -1.12, side * 0.56, 0.70, 0.95)
            spring(s, 1.16, side * 0.50, 0.62, 0.8)
            s.bar((0.55, side * 0.34, 0.92), (1.45, side * 0.30, 0.86), 0.07, wheel)
        stations: list[tuple[float, list[Flat]]] = []
        for u, low, wide, high in (
            (-1.42, 1.20, 0.44, 1.34),
            (-1.20, 0.98, 0.55, 1.34),
            (-0.85, 0.78, 0.62, 1.32),
            (-0.52, 0.66, 0.64, 1.29),
            (-0.34, 0.50, 0.655, 1.27),
            (0.16, 0.50, 0.655, 1.27),
            (0.34, 0.68, 0.64, 1.29),
            (0.62, 0.84, 0.60, 1.32),
            (0.86, 1.06, 0.52, 1.34),
        ):
            stations.append(
                (
                    u,
                    [
                        (wide * 0.55, low),
                        (wide * 0.86, low + (high - low) * 0.16),
                        (wide, low + (high - low) * 0.55),
                        (wide * 0.985, high),
                    ],
                )
            )
        hull(s, stations, coat, Paint(lining).toned(0.9))
        moulding = Paint(wheels).toned(1.05)
        with s.thin():
            for side in (-1.0, 1.0):
                rail = [
                    (u, side * (half[-1][0] + 0.012), half[-1][1] + 0.01) for u, half in stations
                ]
                for a, b in itertools.pairwise(rail):
                    s.bar(a, b, 0.035, LEATHER)
                for u in (-0.33, 0.16):
                    s.bar((u, side * 0.665, 0.55), (u, side * 0.655, 1.25), 0.022, moulding)
                s.bar((-0.33, side * 0.672, 1.10), (0.16, side * 0.672, 1.10), 0.022, moulding)
                s.bar((0.06, side * 0.69, 1.18), (0.13, side * 0.69, 1.18), 0.035, BRASS)
                s.box(
                    (-0.25, 0.08), (side * 0.75 - 0.13, side * 0.75 + 0.13), (0.34, 0.37), IRONWORK
                )
        for u0, way in ((-1.46, -1.0), (0.92, 1.0)):
            for k, (out, z, thick) in enumerate(
                ((0.0, 1.42, 0.10), (0.10, 1.40, 0.085), (0.18, 1.35, 0.07))
            ):
                hood = [
                    (u0 + way * out, -0.60 + 0.02 * k, z),
                    (u0 + way * out, 0.60 - 0.02 * k, z),
                ]
                limb(
                    s, hood, (thick, thick), Paint((132, 92, 62)).toned(1.1 - 0.1 * k), 8, ends=True
                )
        seat = Paint(lining)
        cushion(s, (-1.18, -0.66), (-0.52, 0.52), (0.95, 1.09), seat)
        cushion(s, (-1.32, -1.14), (-0.52, 0.52), (1.06, 1.50), seat)
        cushion(s, (0.32, 0.66), (-0.48, 0.48), (0.92, 1.04), seat)
        with s.placed(-0.94, 0.27, 1.09):
            fare(s, look)
        with s.placed(-0.94, -0.27, 1.09):
            lady_riding(s, look)
        dash = sheen(s, LACQUER, 0.6)
        loft(
            s,
            [
                [(u, v, z) for v in (-0.46, 0.46)] + [(u + 0.04, v, z) for v in (0.46, -0.46)]
                for u, z in ((1.24, 0.98), (1.46, 1.04), (1.66, 1.20), (1.76, 1.46))
            ],
            dash,
        )
        s.box((0.96, 1.34), (-0.48, 0.48), (0.98, 1.50), Paint(LACQUER))
        cushion(s, (0.94, 1.36), (-0.50, 0.50), (1.50, 1.60), Paint((64, 66, 92)))
        with s.placed(1.12, 0.0, 1.60):
            coachman(s, look)
        for side in (-1.0, 1.0):
            carriage_lamp(s, 0.98, side * 0.62, 1.42)
        pole(s, (1.40, 4.35), (0.72, 1.06), wheel)
        reins(s, (1.50, 0.0, 1.98), pair(s, 3.18, names))


def hansom(s: Scene, look: int = 0) -> None:
    """A hansom cab, after the drawings of Brewster's and one at Ewell: a black hooded seat for
    two slung low between two tall wheels, its driver up behind and the horse's reins over the
    roof."""
    k = look % 3
    trim = ((238, 198, 88), (226, 70, 56), (230, 220, 196))[k]
    horse_name = ("chestnut", "grey", "bay")[k]
    with s.placed(-1.20):
        coat = sheen(s, ((80, 78, 90), (78, 88, 118), (70, 116, 98))[k], 0.9)
        panels = sheen(s, ((226, 188, 92), (172, 50, 48), (66, 124, 100))[k], 0.6)
        wheel = Paint(trim)
        axle(s, 0.0, 0.68, 1.48, wheel, 14)
        sides = [
            (-0.60, 1.02),
            (-0.30, 0.78),
            (0.30, 0.62),
            (0.40, 0.44),
            (0.98, 0.44),
            (1.12, 0.56),
            (1.10, 0.92),
            (0.60, 1.06),
            (0.52, 1.30),
            (0.46, 2.16),
            (0.20, 2.26),
            (-0.42, 2.26),
            (-0.62, 2.12),
            (-0.70, 1.50),
        ]
        wide = 0.56
        body = Paint(((80, 78, 90), (78, 88, 118), (70, 116, 98))[k])
        for side in (-1.0, 1.0):
            panel(
                s,
                [(-0.60, side * wide, 1.02), (-0.30, side * wide, 0.78), (0.30, side * wide, 0.62)]
                + [
                    (0.60, side * wide, 1.06),
                    (0.52, side * wide, 1.30),
                    (-0.69, side * wide, 1.42),
                ],
                first(panels, (0, side, 0)),
                (0, side, 0),
            )
            panel(
                s,
                [(0.30, side * wide, 0.62), (0.40, side * wide, 0.44), (0.98, side * wide, 0.44)]
                + [(1.12, side * wide, 0.56), (1.10, side * wide, 0.92), (0.60, side * wide, 1.06)],
                first(panels, (0, side, 0)),
                (0, side, 0),
            )
            panel(
                s,
                [(-0.69, side * wide, 1.42), (0.52, side * wide, 1.30), (0.46, side * wide, 2.16)]
                + [
                    (0.20, side * wide, 2.26),
                    (-0.42, side * wide, 2.26),
                    (-0.62, side * wide, 2.12),
                ],
                first(coat, (0, side, 0)),
                (0, side, 0),
            )
            glass = side * (wide + 0.012)
            panel(
                s,
                [
                    (-0.44, glass, 1.52),
                    (0.30, glass, 1.50),
                    (0.27, glass, 2.04),
                    (-0.40, glass, 2.06),
                ],
                PANE,
                (0, side, 0),
            )
            panel(
                s,
                [
                    (-0.44, glass * 1.005, 1.52),
                    (-0.25, glass * 1.005, 1.52),
                    (-0.22, glass * 1.005, 2.05),
                    (-0.40, glass * 1.005, 2.06),
                ],
                CURTAIN,
                (0, side, 0),
            )
            with s.thin():
                for a, b in (((-0.58, 1.04), (0.28, 0.66)), ((-0.68, 1.45), (0.50, 1.33))):
                    s.bar((a[0], glass, a[1]), (b[0], glass, b[1]), 0.022, wheel)
                s.bar((0.62, glass, 0.50), (0.62, glass, 1.02), 0.02, wheel)
            carriage_lamp(s, 0.56, side * (wide + 0.09), 1.46)
        # The roof, the back, the footwell and the doors folded shut over the fare's knees.
        strip = [(sides[k], sides[k + 1]) for k in (9, 10, 11, 12)] + [(sides[-1], sides[0])]
        for (u0, z0), (u1, z1) in strip:
            way = (z0 - z1, 0.0, u1 - u0) if u1 < u0 else (z1 - z0, 0.0, u0 - u1)
            middle = ((u0 + u1) / 2 + 0.1, 0, (z0 + z1) / 2 - 1.5)
            way = (middle[0], 0.0, middle[2])
            panel(
                s,
                [(u0, -wide, z0), (u1, -wide, z1), (u1, wide, z1), (u0, wide, z0)],
                first(coat, unit(way)),
                way,
            )
        panel(
            s,
            [(0.52, -wide, 1.30), (0.52, wide, 1.30), (0.46, wide, 2.16), (0.46, -wide, 2.16)],
            PANE.toned(0.7),
            (1, 0, 0),
        )
        panel(
            s,
            [(0.60, -wide, 1.06), (0.60, wide, 1.06), (0.52, wide, 1.30), (0.52, -wide, 1.30)],
            body.toned(0.8),
            (1, 0, 0.3),
        )
        panel(
            s,
            [(0.60, -wide, 1.06), (0.60, wide, 1.06), (1.10, wide, 0.92), (1.10, -wide, 0.92)],
            first(coat, (0.2, 0, 1)),
            (0.2, 0, 1),
        )
        dash = [
            [(u, v, z) for v in (-0.50, 0.50)] + [(u + 0.03, v, z) for v in (0.50, -0.50)]
            for u, z in ((1.06, 0.50), (1.18, 0.60), (1.26, 0.86), (1.24, 1.12))
        ]
        loft(s, dash, coat)
        for side in (-0.28, 0.28):
            with s.placed(0.16, side, 0.92):
                (fare if side > 0 else _rider)(s, look)
        for side in (-1.0, 1.0):
            s.bar((-0.62, side * 0.30, 1.30), (-1.06, side * 0.26, 1.78), 0.035, IRONWORK)
            s.bar((-0.62, side * 0.30, 0.98), (-1.00, side * 0.26, 1.30), 0.035, IRONWORK)
        s.box((-1.04, -0.66), (-0.30, 0.30), (1.28, 1.32), Paint(LACQUER))
        cushion(s, (-1.16, -0.72), (-0.30, 0.30), (1.80, 1.90), Paint((70, 46, 40)))
        s.box((-1.18, -1.10), (-0.30, 0.30), (1.90, 2.14), Paint((70, 46, 40)))
        with s.placed(-0.96, 0.0, 1.90):
            coachman(s, look + 1)
        shaft = wheel.toned(0.95)
        shafts(s, (0.95, 3.15), 0.36, (0.98, 1.16), shaft)
        bits = single(s, 2.42, horse_name)
        with s.thin():
            for side, (u, v, z) in zip((-1.0, 1.0), bits, strict=True):
                s.rope((-0.60, side * 0.1, 2.30), (u, v, z), 0.022, LEATHER)
                s.rope((-0.62, 0.0, 2.36), (-0.60, side * 0.1, 2.30), 0.022, LEATHER)


def _rider(s: Scene, look: int) -> None:
    lady_riding(s, look, shaded=False)


RAISED_HAND: Vec = (0.10, 0.05, 0.34)


OMNIBUSES: tuple[tuple[RGB, RGB, RGB, tuple[str, str]], ...] = (
    ((46, 112, 80), (240, 192, 74), (244, 214, 128), ("bay", "chestnut")),
    ((186, 54, 46), (240, 204, 108), (246, 224, 152), ("grey", "bay")),
    ((240, 218, 160), (204, 62, 50), (150, 44, 40), ("bay", "bay")),
)


def omnibus(s: Scene, look: int = 0) -> None:
    """A horse omnibus, after the one at the London Transport Museum and those that carried
    passengers back to back on a bench along the roof: a long glazed body lettered in gold, its
    door and ladder behind, the conductor on the step and the driver up in front."""
    paint, wheels, gold, names = OMNIBUSES[look % len(OMNIBUSES)]
    with s.placed(-1.30):
        wheel, gilt = Paint(wheels), Paint(gold)
        coat = sheen(s, paint, 0.7)
        axle(s, -1.22, 0.64, 1.66, wheel, 14)
        axle(s, 1.16, 0.48, 1.54, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -1.22, side * 0.60, 0.74, 0.9)
            spring(s, 1.16, side * 0.56, 0.66, 0.8)
        stations: list[tuple[float, list[Flat]]] = [
            (
                u,
                [(0.58 * w, low), (0.70 * w, low + 0.10), (0.80 * w, 1.30), (0.82 * w, 1.42)],
            )
            for u, low, w in (
                (-1.92, 0.92, 1.0),
                (-1.60, 0.80, 1.0),
                (0.95, 0.80, 1.0),
                (1.38, 0.96, 1.0),
                (1.55, 1.16, 0.97),
            )
        ]
        hull(s, stations, coat)
        s.box((-1.94, 1.55), (-0.80, 0.80), (1.42, 2.10), Paint(paint).toned(0.96))
        roof = [
            [
                (u, v, z)
                for v, z in ((-0.88, 2.10), (-0.84, 2.17), (0.0, 2.24), (0.84, 2.17), (0.88, 2.10))
            ]
            for u in (-2.02, 1.66)
        ]
        loft(s, roof, Paint((206, 198, 178)), (Paint((188, 180, 160)),) * 2)
        for side in (-1.0, 1.0):
            wall = side * 0.805
            for n in range(5):
                u = -1.82 + 0.665 * n
                panel(
                    s,
                    [
                        (u, wall, 1.50),
                        (u + 0.54, wall, 1.50),
                        (u + 0.54, wall, 2.02),
                        (u, wall, 2.02),
                    ],
                    PANE.toned(0.85 + 0.12 * ((n * 3) % 4) / 3),
                    (0, side, 0),
                )
                head = side * 0.812
                if n in (1, 3):
                    panel(
                        s,
                        [
                            (u + 0.16, head, 1.50),
                            (u + 0.38, head, 1.50),
                            (u + 0.36, head, 1.80),
                            (u + 0.18, head, 1.80),
                        ],
                        Paint((70, 58, 60)),
                        (0, side, 0),
                    )
                    panel(
                        s,
                        [
                            (u + 0.20, head, 1.78),
                            (u + 0.34, head, 1.78),
                            (u + 0.34, head, 1.95),
                            (u + 0.20, head, 1.95),
                        ],
                        Paint((214, 172, 142)),
                        (0, side, 0),
                    )
            with s.thin():
                for z in (1.43, 2.07):
                    s.bar((-1.94, wall * 1.01, z), (1.55, wall * 1.01, z), 0.03, gilt)
                s.bar((-1.86, side * 0.765, 0.99), (1.40, side * 0.765, 0.99), 0.024, gilt)
            tilt = math.hypot(0.10, 0.40)
            lettered(
                s,
                "OMNIBUS",
                (0.17, side * 0.765, 1.21),
                (side, 0, 0),
                (0, side * 0.10 / tilt, 0.40 / tilt),
                (0.165, 0.25),
                gilt,
                0.03,
            )
        # The way in: a door behind, its step with the conductor on it, and irons up to the roof.
        panel(
            s,
            [
                (-1.935, -0.34, 0.98),
                (-1.935, 0.34, 0.98),
                (-1.945, 0.34, 2.04),
                (-1.945, -0.34, 2.04),
            ],
            Paint((58, 46, 44)),
            (-1, 0, 0),
        )
        s.box((-2.32, -1.92), (-0.44, 0.44), (0.56, 0.62), OAK)
        for side in (-1.0, 1.0):
            s.bar((-2.02, side * 0.36, 0.60), (-1.92, side * 0.36, 1.0), 0.04, IRONWORK)
        for z in (1.10, 1.40, 1.70, 2.0):
            s.bar((-1.98, 0.46, z), (-1.98, 0.74, z), 0.03, IRONWORK)
        for v in (0.46, 0.74):
            s.bar((-1.98, v, 1.0), (-2.02, v, 2.55), 0.03, IRONWORK)
        with s.placed(-2.12, -0.12, 0.62, 180):
            man(
                s,
                Man(
                    (58, 66, 92),
                    (70, 66, 66),
                    "bowler",
                    (40, 38, 42),
                    waistcoat=(176, 60, 50),
                    hair="red",
                    right=RAISED_HAND,
                    left=(0.08, 0.02, -0.5),
                    stride=0.03,
                ),
            )
        # The bench along the roof with its riders back to back, and the boards before their feet.
        s.box((-1.72, 1.10), (-0.10, 0.10), (2.24, 2.60), Paint((134, 96, 62)))
        s.box((-1.72, 1.10), (-0.34, 0.34), (2.58, 2.64), BOARDS)
        for side in (-1.0, 1.0):
            panel(
                s,
                [
                    (-1.80, side * 0.86, 2.20),
                    (1.20, side * 0.86, 2.20),
                    (1.20, side * 0.90, 2.52),
                    (-1.80, side * 0.90, 2.52),
                ],
                Paint((238, 228, 204)),
                (0, side, 0),
            )
            panel(
                s,
                [
                    (-1.80, side * 0.85, 2.20),
                    (1.20, side * 0.85, 2.20),
                    (1.20, side * 0.89, 2.52),
                    (-1.80, side * 0.89, 2.52),
                ],
                Paint((206, 196, 172)),
                (0, -side, 0),
            )
            lettered(
                s,
                ("TEA AND COFFEE", "SOAP", "COCOA")[look % 3],
                (-0.30, side * 0.885, 2.36),
                (side, 0, 0),
                (0, side * 0.12, 0.99),
                (0.165 if look % 3 == 0 else 0.28, 0.21),
                Paint((150, 40, 36)),
                0.02,
            )
        for n, (u, side, who) in enumerate(
            (
                (-1.35, 1.0, 0),
                (-0.80, -1.0, 1),
                (-0.45, 1.0, 2),
                (0.10, -1.0, 0),
                (0.38, 1.0, 1),
                (0.80, -1.0, 2),
            )
        ):
            with s.placed(u, side * 0.16, 2.64, 90 * side):
                fare(s, who + look + n // 3)
        # The driver before the roof, over the dash.
        s.box((1.50, 1.80), (-0.50, 0.50), (1.90, 2.28), Paint(paint).toned(0.9))
        s.box((1.78, 2.26), (-0.50, 0.50), (1.70, 1.76), OAK)
        panel(
            s,
            [(2.26, -0.50, 1.72), (2.26, 0.50, 1.72), (2.46, 0.50, 2.08), (2.46, -0.50, 2.08)],
            Paint(LACQUER),
            (-1, 0, 1),
        )
        panel(
            s,
            [(2.27, -0.50, 1.72), (2.27, 0.50, 1.72), (2.47, 0.50, 2.08), (2.47, -0.50, 2.08)],
            Paint(LACQUER),
            (1, 0, -1),
        )
        cushion(s, (1.46, 1.90), (-0.46, 0.46), (2.28, 2.38), Paint((86, 48, 44)))
        with s.placed(1.66, 0.0, 2.38):
            coachman(s, look + 1)
        for side in (-1.0, 1.0):
            carriage_lamp(s, 1.62, side * 0.72, 1.62)
        pole(s, (1.40, 4.65), (0.76, 1.08), wheel)
        reins(s, (2.02, 0.0, 2.76), pair(s, 3.48, names))


# The painted canvas over the roof of a closed carriage.
ROOFING: RGB = (190, 180, 158)

BROUGHAMS: tuple[tuple[RGB, RGB, RGB, str], ...] = (
    ((58, 116, 84), (66, 66, 76), (238, 202, 98), "bay"),
    ((166, 54, 56), (70, 60, 68), (232, 90, 66), "grey"),
    ((76, 106, 170), (62, 68, 92), (240, 232, 212), "chestnut"),
)


def brougham(s: Scene, look: int = 0) -> None:
    """A brougham and horse, after the Brewster company's drawings: a closed carriage for two hung
    low between its wheels, its coachman up before it."""
    k = look % len(BROUGHAMS)
    lower, upper, wheels, name = BROUGHAMS[k]
    half = 0.58
    with s.placed(-1.08):
        wheel = Paint(wheels)
        axle(s, -1.04, 0.55, 1.46, wheel, 14)
        axle(s, 1.02, 0.45, 1.36, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -1.04, side * 0.56, 0.68, 0.9)
            spring(s, 1.02, side * 0.50, 0.60, 0.8)
        gloss, dark = sheen(s, lower, 0.75), sheen(s, upper, 0.85)
        belly = [
            (-1.08, 1.34),
            (-1.00, 1.02),
            (-0.70, 0.76),
            (0.12, 0.76),
            (0.24, 1.02),
            (0.27, 1.34),
        ]
        door = [(-0.60, 0.76), (-0.55, 0.50), (0.04, 0.50), (0.09, 0.76)]
        head = [(-1.08, 1.34), (0.27, 1.34), (0.25, 2.06), (-1.04, 2.06)]
        for outline, coat in ((belly, gloss), (door, gloss), (head, dark)):
            cabin_side(s, outline, half, coat)
        rim = [(0.27, 1.34), (0.24, 1.02), (0.12, 0.76), (0.09, 0.76), (0.04, 0.50), (-0.55, 0.50)]
        rim += [(-0.60, 0.76), (-0.70, 0.76), (-1.00, 1.02), (-1.08, 1.34)]
        wrapped(s, rim, half, gloss)
        wrapped(s, [(-1.08, 1.34), (-1.04, 2.06)], half, dark)
        wrapped(s, [(0.25, 2.06), (0.27, 1.34)], half, dark)
        roof = [
            [
                (u, v * half * 1.06, z)
                for v, z in ((-1, 2.05), (-0.8, 2.12), (0, 2.15), (0.8, 2.12), (1, 2.05))
            ]
            for u in (-1.12, 0.33)
        ]
        loft(s, roof, Paint(ROOFING), (Paint(upper),) * 2, closed=False)
        panel(
            s,
            [(0.274, -0.46, 1.42), (0.274, 0.46, 1.42), (0.258, 0.46, 1.96), (0.258, -0.46, 1.96)],
            PANE.toned(1.1),
            (1, 0, 0),
        )
        moulding = Paint(wheels)
        with s.thin():
            for side in (-1.0, 1.0):
                out = side * (half + 0.010)
                window = [
                    (-0.50, out, 1.42),
                    (0.02, out, 1.42),
                    (0.02, out, 1.96),
                    (-0.50, out, 1.96),
                ]
                panel(s, window, PANE, (0, side, 0))
                out *= 1.006
                blind = [
                    (-0.50, out, 1.78),
                    (0.02, out, 1.78),
                    (0.02, out, 1.96),
                    (-0.50, out, 1.96),
                ]
                panel(s, blind, CURTAIN, (0, side, 0))
                for a, b in (
                    ((-1.08, 1.34), (0.27, 1.34)),
                    ((-0.58, 0.54), (-0.58, 2.03)),
                    ((0.08, 0.54), (0.08, 2.03)),
                ):
                    s.bar((a[0], out, a[1]), (b[0], out, b[1]), 0.022, moulding)
                s.bar((0.0, side * 0.62, 1.22), (0.06, side * 0.62, 1.22), 0.04, BRASS)
                s.box(
                    (-0.40, -0.12), (side * 0.72 - 0.12, side * 0.72 + 0.12), (0.34, 0.37), IRONWORK
                )
                carriage_lamp(s, 0.20, side * 0.70, 1.44)
        s.box((0.26, 1.00), (-0.42, 0.42), (0.92, 1.36), Paint(lower))
        cushion(s, (0.46, 0.92), (-0.46, 0.46), (1.40, 1.52), Paint((84, 74, 78)))
        dash = [
            [(u, v, z) for v in (-0.44, 0.44)] + [(u + 0.04, v, z) for v in (0.44, -0.44)]
            for u, z in ((0.96, 0.98), (1.20, 0.96), (1.42, 1.10), (1.54, 1.42))
        ]
        loft(s, dash, sheen(s, LACQUER, 0.6))
        with s.placed(0.70, 0.0, 1.52):
            coachman(s, k + 1)
        shafts(s, (1.20, 3.10), 0.36, (0.76, 1.14), wheel)
        reins(s, (1.06, 0.0, 1.90), single(s, 2.42, name))


GIGS: tuple[tuple[RGB, RGB, str], ...] = (
    ((168, 58, 50), (240, 206, 108), "chestnut"),
    ((62, 96, 150), (226, 92, 60), "grey"),
    ((86, 120, 78), (236, 222, 186), "bay"),
)


def gig(s: Scene, look: int = 0) -> None:
    """A light gig on two tall wheels, its hood folded back: the doctor on his round, or a couple
    out for a drive."""
    k = look % len(GIGS)
    paint, wheels, name = GIGS[k]
    with s.placed(-1.30):
        wheel, gloss = Paint(wheels), sheen(s, paint, 0.7)
        axle(s, 0.0, 0.66, 1.46, wheel, 14)
        for side in (-1.0, 1.0):
            spring(s, 0.0, side * 0.50, 0.80, 0.95)
        stations: list[tuple[float, list[Flat]]] = [
            (u, [(0.30 * w, low), (0.46 * w, low + 0.10), (0.53 * w, high)])
            for u, low, high, w in (
                (-0.52, 1.08, 1.30, 0.95),
                (-0.36, 0.90, 1.26, 1.0),
                (0.16, 0.86, 1.20, 1.0),
                (0.34, 0.84, 1.02, 1.0),
                (0.78, 0.82, 0.94, 0.94),
            )
        ]
        hull(s, stations, gloss, Paint(paint).toned(0.7))
        dash = [
            [(u, v, z) for v in (-0.46, 0.46)] + [(u + 0.03, v, z) for v in (0.46, -0.46)]
            for u, z in ((0.76, 0.84), (0.94, 0.98), (1.00, 1.26))
        ]
        loft(s, dash, sheen(s, LACQUER, 0.6))
        seat = Paint((118, 72, 52))
        cushion(s, (-0.34, 0.14), (-0.48, 0.48), (1.08, 1.22), seat)
        cushion(s, (-0.46, -0.32), (-0.48, 0.48), (1.16, 1.58), seat)
        for n, (out, z, thick) in enumerate(
            ((0.0, 1.50, 0.10), (0.10, 1.46, 0.085), (0.18, 1.39, 0.07))
        ):
            ends = [(-0.54 - out, side * (0.52 - 0.02 * n), z) for side in (-1.0, 1.0)]
            limb(s, ends, (thick, thick), Paint((76, 66, 66)).toned(1.15 - 0.1 * n), 8, ends=True)
        with s.placed(-0.10, 0.25, 1.22):
            fare(s, (2, 0, 1)[k])
        if k == 0:
            s.box((-0.30, 0.10), (-0.40, -0.12), (1.22, 1.46), Paint((96, 60, 44)))
            s.bar((-0.16, -0.26, 1.50), (-0.04, -0.26, 1.50), 0.03, Paint((70, 44, 34)))
        else:
            with s.placed(-0.10, -0.25, 1.22):
                lady_riding(s, k + 1, shaded=k == 1)
        shafts(s, (0.50, 2.62), 0.36, (0.88, 1.14), wheel)
        reins(s, (0.30, 0.25, 1.62), single(s, 1.96, name))


MAIL_COACHES: tuple[tuple[RGB, RGB, RGB, str, tuple[str, str]], ...] = (
    ((232, 180, 48), (58, 54, 58), (70, 62, 62), "POST", ("bay", "bay")),
    ((164, 46, 44), (58, 54, 60), (232, 184, 74), "MAIL", ("chestnut", "grey")),
)


def mail_coach(s: Scene, look: int = 0) -> None:
    """A mail coach and pair as ran from town to town before the railway and on the side roads long
    after it: trunks and baskets strapped on its roof, the guard behind them with his horn."""
    k = look % len(MAIL_COACHES)
    paint, upper, wheels, word, names = MAIL_COACHES[k]
    half = 0.70
    with s.placed(-1.62):
        wheel = Paint(wheels)
        axle(s, -1.12, 0.68, 1.66, wheel, 14)
        axle(s, 1.18, 0.52, 1.56, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -1.12, side * 0.62, 0.84, 1.0)
            spring(s, 1.18, side * 0.58, 0.70, 0.9)
        gloss, dark = sheen(s, paint, 0.6), sheen(s, upper, 0.7)
        belly = [
            (-1.36, 1.46),
            (-1.22, 1.02),
            (-0.86, 0.78),
            (0.62, 0.78),
            (0.82, 1.02),
            (0.90, 1.46),
        ]
        head = [(-1.36, 1.46), (0.90, 1.46), (0.86, 2.16), (-1.32, 2.16)]
        cabin_side(s, belly, half, gloss)
        cabin_side(s, head, half, dark)
        wrapped(s, list(reversed(belly)), half, gloss)
        wrapped(s, [(-1.36, 1.46), (-1.32, 2.16)], half, dark)
        wrapped(s, [(0.86, 2.16), (0.90, 1.46)], half, dark)
        wrapped(s, [(-1.40, 2.16), (0.94, 2.16)], half * 1.05, dark)
        s.box(
            (-1.40, 0.94), (-half * 1.05, half * 1.05), (2.10, 2.16), Paint(upper), Paint(ROOFING)
        )
        for side in (-1.0, 1.0):
            out = side * (half + 0.010)
            for a, b in ((-1.18, -0.68), (-0.52, 0.04), (0.20, 0.72)):
                panel(
                    s,
                    [(a, out, 1.54), (b, out, 1.54), (b, out, 2.04), (a, out, 2.04)],
                    PANE,
                    (0, side, 0),
                )
                edge = out * 1.005
                fold = [
                    (a, edge, 1.54),
                    (a + 0.13, edge, 1.54),
                    (a + 0.09, edge, 2.04),
                    (a, edge, 2.04),
                ]
                panel(s, fold, Paint((206, 188, 150)), (0, side, 0))
            lettered(
                s,
                word,
                (-0.24, out, 1.22),
                (side, 0, 0),
                (0, 0, 1),
                (0.20, 0.28),
                Paint((58, 50, 46) if k == 0 else (240, 206, 110)),
                0.006,
            )
            with s.thin():
                trim = Paint((58, 50, 48) if k == 0 else (238, 196, 92))
                for a, b in (
                    ((-1.36, 1.46), (0.90, 1.46)),
                    ((-0.60, 0.80), (-0.60, 2.12)),
                    ((0.12, 0.80), (0.12, 2.12)),
                ):
                    s.bar((a[0], out * 1.006, a[1]), (b[0], out * 1.006, b[1]), 0.026, trim)
            carriage_lamp(s, 0.84, side * 0.82, 1.60)
            s.box((-0.42, -0.06), (side * 0.84 - 0.12, side * 0.84 + 0.12), (0.42, 0.45), IRONWORK)
        # What goes on the roof, behind its rail, and the guard on the seat after it.
        with s.thin():
            for side in (-0.66, 0.66):
                s.bar((-1.30, side, 2.34), (0.80, side, 2.34), 0.03, BRASS)
                for u in (-1.30, -0.60, 0.10, 0.80):
                    s.bar((u, side, 2.14), (u, side, 2.34), 0.03, BRASS)
        for u, v, long, wide, high, colour in (
            (0.42, -0.24, 0.62, 0.62, 0.36, (134, 84, 54)),
            (0.46, 0.36, 0.48, 0.36, 0.28, (184, 144, 92)),
            (-0.22, 0.12, 0.54, 0.90, 0.42, (104, 72, 56)),
            (-0.22, -0.42, 0.44, 0.26, 0.26, (196, 168, 118)),
        ):
            s.box(
                (u - long / 2, u + long / 2),
                (v - wide / 2, v + wide / 2),
                (2.16, 2.16 + high),
                Paint(colour),
            )
            for at in (-0.28, 0.28):
                strap = u + long * at
                s.box(
                    (strap - 0.025, strap + 0.025),
                    (v - wide / 2 - 0.008, v + wide / 2 + 0.008),
                    (2.16, 2.17 + high),
                    LEATHER,
                )
        cushion(s, (-1.22, -0.84), (-0.46, 0.46), (2.36, 2.46), Paint((122, 62, 50)))
        with s.placed(-1.02, 0.0, 2.46):
            hands = man(
                s,
                Man(
                    (178, 58, 50) if k == 0 else (62, 78, 128),
                    (222, 212, 188),
                    "top",
                    skirts=0.4,
                    waistcoat=(232, 196, 96),
                    hair="black",
                    right=(0.26, -0.06, 0.12),
                    left=(0.20, -0.05, -0.40),
                    seated=True,
                ),
            )
            u, v, z = hands["right"]
            horn = ((u - 0.12, v - 0.10, z - 0.80), (u + 0.62, v + 0.12, z - 0.64))
            limb(s, horn, (0.014, 0.05), BRASS, 7)
        s.box((0.90, 1.44), (-0.50, 0.50), (1.18, 1.56), Paint(paint))
        cushion(s, (0.98, 1.44), (-0.52, 0.52), (1.80, 1.92), Paint((122, 62, 50)))
        s.box((1.02, 1.40), (-0.46, 0.46), (1.56, 1.80), Paint(upper))
        dash = [
            [(u, v, z) for v in (-0.50, 0.50)] + [(u + 0.04, v, z) for v in (0.50, -0.50)]
            for u, z in ((1.40, 1.16), (1.70, 1.18), (1.92, 1.34), (2.02, 1.62))
        ]
        loft(s, dash, sheen(s, LACQUER, 0.6))
        with s.placed(1.22, 0.0, 1.92):
            coachman(s, k * 2)
        pole(s, (1.46, 4.50), (0.78, 1.10), OAK)
        reins(s, (1.60, 0.0, 2.30), pair(s, 3.36, names))


def outside_passenger(s: Scene, look: int = 0) -> None:
    """Someone riding on the roof of an omnibus of the 1880s and 90s."""
    k = look % 6
    if k in (1, 4):
        woman(
            s,
            Woman(
                ((0, 0, 0), (150, 96, 132), (0, 0, 0), (0, 0, 0), (92, 136, 120))[k],
                "bell",
                hat=("", "wide", "", "", "boater")[k],
                hat_colour=((0, 0, 0), (110, 66, 96), (0, 0, 0), (0, 0, 0), (226, 200, 140))[k],
                ribbon=(232, 208, 150),
                hair=("", "brown", "", "", "red")[k],
                puffed=0.05,
                right=(0.26, -0.10, -0.36),
                left=(0.26, -0.10, -0.36),
                seated=True,
            ),
        )
        return
    man(
        s,
        Man(
            ((126, 96, 70), (0, 0, 0), (84, 94, 118), (96, 112, 92), (0, 0, 0), (150, 144, 134))[k],
            ((98, 88, 80), (0, 0, 0), (126, 118, 108), (90, 84, 80), (0, 0, 0), (104, 100, 100))[k],
            ("bowler", "", "top", "bowler", "", "boater")[k],
            ((76, 60, 52), (0, 0, 0), (48, 46, 54), (58, 56, 60), (0, 0, 0), (224, 198, 136))[k],
            waistcoat=(226, 218, 196) if k != 3 else None,
            hair=("brown", "", "grey", "black", "", "fair")[k],
            beard=k == 2,
            right=(0.30, -0.04, -0.36),
            left=(0.30, -0.04, -0.38),
            seated=True,
        ),
    )


GARDEN_SEATS: tuple[tuple[RGB, RGB, str, RGB, RGB, tuple[str, str]], ...] = (
    ((196, 58, 48), (242, 208, 112), "MUSTARD", (238, 198, 78), (140, 40, 36), ("grey", "grey")),
    ((52, 110, 82), (240, 200, 92), "PIANOS", (234, 226, 204), (36, 66, 110), ("bay", "chestnut")),
    ((72, 110, 168), (236, 222, 180), "COCOA", (132, 48, 42), (244, 222, 160), ("chestnut", "bay")),
)


def garden_seat(s: Scene, look: int = 0) -> None:
    """A garden-seat omnibus of 1881 on, after the Star company's at the London Bus Museum: rows of
    benches facing ahead along its roof behind boards with an advertisement, a winding stair up
    from the platform, and the driver up before them all."""
    paint, wheels, word, board, ink, names = GARDEN_SEATS[look % len(GARDEN_SEATS)]
    with s.placed(-1.15):
        wheel, gilt = Paint(wheels), Paint(wheels)
        gloss = sheen(s, paint, 0.7)
        axle(s, -0.98, 0.70, 1.70, wheel, 14)
        axle(s, 1.10, 0.50, 1.58, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -0.98, side * 0.60, 0.86, 1.0)
            spring(s, 1.10, side * 0.56, 0.68, 0.9)
        # The saloon, its sides drawn in under the waist so the wheels clear them.
        stations: list[tuple[float, list[Flat]]] = [
            (u, [(0.50, low), (0.62, low + 0.08), (0.80, 1.28), (0.82, 1.44)])
            for u, low in ((-1.66, 0.82), (1.02, 0.82), (1.34, 1.02))
        ]
        hull(s, stations, gloss)
        s.box((-1.66, 1.34), (-0.80, 0.80), (1.44, 2.14), Paint(paint).toned(0.94))
        for side in (-1.0, 1.0):
            wall = side * 0.812
            for a, b in ((-1.50, -0.62), (-0.50, 0.34), (0.46, 1.20)):
                window = [(a, wall, 1.52), (b, wall, 1.52), (b, wall, 2.06), (a, wall, 2.06)]
                panel(s, window, PANE.toned(0.95), (0, side, 0))
                m = a + (b - a) * 0.35
                gleam = [
                    (m, wall * 1.004, 1.52),
                    (m + 0.18, wall * 1.004, 1.52),
                    (m + 0.32, wall * 1.004, 2.06),
                    (m + 0.14, wall * 1.004, 2.06),
                ]
                panel(s, gleam, PANE.toned(1.3), (0, side, 0))
            tilt = math.hypot(0.18, 0.40)
            up = (0.0, side * 0.18 / tilt, 0.38 / tilt)
            lettered(
                s,
                "STATION",
                (-0.14, side * 0.755, 1.16),
                (side, 0, 0),
                up,
                (0.18, 0.24),
                gilt,
                0.03,
            )
            with s.thin():
                for z in (1.45, 2.10):
                    s.bar((-1.66, wall * 1.01, z), (1.34, wall * 1.01, z), 0.03, gilt)
        panel(
            s,
            [(1.352, -0.62, 1.52), (1.352, 0.62, 1.52), (1.352, 0.62, 2.04), (1.352, -0.62, 2.04)],
            PANE,
            (1, 0, 0),
        )
        panel(
            s,
            [
                (-1.672, -0.34, 0.90),
                (-1.672, 0.34, 0.90),
                (-1.672, 0.34, 2.06),
                (-1.672, -0.34, 2.06),
            ],
            Paint((62, 48, 46)),
            (-1, 0, 0),
        )
        # The platform, the stair winding up round its near corner and the conductor.
        s.box((-2.42, -1.64), (-0.66, 0.66), (0.50, 0.57), OAK)
        turns = [math.radians(4 + 88 * n / 8) for n in range(9)]
        tin = Paint(paint).toned(0.82)
        edge = [
            (-1.70 - 0.74 * math.sin(a), 0.84 * math.cos(a), 0.62 + 1.62 * n / 8)
            for n, a in enumerate(turns)
        ]
        for (u0, v0, z0), (u1, v1, z1) in itertools.pairwise(edge):
            out = ((u0 + u1) / 2 + 1.70, (v0 + v1) / 2, 0.0)
            riser = [
                (u0, v0, z0 - 0.16),
                (u1, v1, z1 - 0.16),
                (u1, v1, z1 + 0.62),
                (u0, v0, z0 + 0.62),
            ]
            panel(s, riser, tin, (out[0], out[1], 0.0))
            panel(s, riser, tin.toned(0.8), (-out[0], -out[1], 0.0))
            inner = (-1.74, 0.16)
            panel(s, [(u0, v0, z1), (u1, v1, z1), (*inner, z1)], OAK, (0, 0, 1))
        with s.placed(-2.10, -0.30, 0.57, 180):
            man(
                s,
                Man(
                    (70, 80, 104),
                    (78, 74, 76),
                    "peaked",
                    (58, 66, 90),
                    hair="brown",
                    right=HELD_OUT,
                    left=(0.10, 0.16, 0.30),
                    stride=0.04,
                ),
            )
        s.bar((-2.36, -0.60, 0.57), (-2.36, -0.60, 2.22), 0.035, BRASS)
        # The deck over it all with its benches, boards and riders.
        s.box((-2.40, 1.72), (-0.90, 0.90), (2.20, 2.28), Paint((226, 216, 190)), BOARDS)
        for side in (-1.0, 1.0):
            foot, top = side * 0.94, side * 0.98
            sign = [(-1.66, foot, 2.24), (1.50, foot, 2.24), (1.50, top, 2.74), (-1.66, top, 2.74)]
            panel(s, sign, Paint(board), (0, side, 0))
            back = [(u, v * 0.985, z) for u, v, z in sign]
            panel(s, back, Paint(board).toned(0.75), (0, -side, 0))
            lettered(
                s,
                word,
                (-0.08, side * 0.965, 2.49),
                (side, 0, 0),
                (0, side * 0.08, 0.997),
                (2.5 / len(word) / 1.28, 0.34),
                Paint(ink),
                0.02,
            )
            with s.thin():
                for a, b in itertools.pairwise([*sign, sign[0]]):
                    s.bar(a, b, 0.035, Paint(ink))
                s.bar((-2.36, side * 0.94, 2.92), (1.55, side * 0.98, 2.92), 0.028, BRASS)
                for u in (-2.36, -1.66, -0.1, 1.5):
                    s.bar((u, side * 0.94, 2.26), (u, side * 0.97, 2.92), 0.028, BRASS)
        slats = Paint((176, 126, 78), Stuff.PLANKS, 0.1)
        riders = iter((0, 1, 2, 5, 4, 3, 0, 2, 1))
        for n, u in enumerate((0.92, 0.24, -0.44, -1.12)):
            for side in (-1.0, 1.0):
                v = side * 0.46
                s.box((u - 0.20, u + 0.20), (v - 0.38, v + 0.38), (2.62, 2.67), slats)
                s.box((u - 0.26, u - 0.22), (v - 0.38, v + 0.38), (2.70, 3.06), slats)
                s.bar((u, v, 2.28), (u, v, 2.62), 0.05, IRONWORK)
                for place in (-0.19, 0.19):
                    if (n * 2 + (side > 0) + (place > 0) * 3 + look) % 5 in (0, 2, 3):
                        with s.placed(u - 0.04, v + place, 2.67):
                            outside_passenger(s, next(riders, 3) + look)
        # The driver, his board sloping down before his feet.
        cushion(s, (1.36, 1.80), (-0.44, 0.44), (2.56, 2.68), Paint((92, 54, 48)))
        s.box((1.40, 1.76), (-0.40, 0.40), (2.28, 2.56), Paint(paint).toned(0.85))
        step = [(1.72, -0.52, 2.20), (1.72, 0.52, 2.20), (2.26, 0.52, 2.02), (2.26, -0.52, 2.02)]
        panel(s, step, BOARDS, (0.3, 0, 1))
        panel(s, [(u, v, z - 0.03) for u, v, z in step], OAK.toned(0.7), (-0.3, 0, -1))
        guard = [(2.26, -0.52, 1.99), (2.26, 0.52, 1.99), (2.44, 0.52, 2.28), (2.44, -0.52, 2.28)]
        panel(s, guard, Paint(LACQUER), (-1, 0, 0.4))
        panel(s, [(u + 0.01, v, z) for u, v, z in guard], Paint(LACQUER), (1, 0, -0.4))
        with s.placed(1.58, 0.0, 2.68):
            coachman(s, look + 2)
        for side in (-1.0, 1.0):
            carriage_lamp(s, 1.44, side * 0.70, 1.62)
        pole(s, (1.34, 4.48), (0.76, 1.08), wheel)
        reins(s, (1.96, 0.0, 3.04), pair(s, 3.30, names))


def fire_engine(s: Scene, _look: int = 0) -> None:
    """A steam fire engine and pair, after Shand Mason's of 1882 in Prague: a brass boiler behind,
    the pump before it and the crew in brass helmets along both its sides."""
    red, gold = (196, 46, 40), (236, 196, 96)
    with s.placed(-1.45):
        paint, gilt, brass = sheen(s, red, 0.7), Paint(gold), sheen(s, (226, 184, 92), 0.9)
        wheel = Paint((206, 60, 46))
        axle(s, -0.92, 0.76, 1.56, wheel, 14)
        axle(s, 1.12, 0.52, 1.44, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, 1.12, side * 0.50, 0.70, 0.8)
            s.bar((-1.70, side * 0.36, 0.86), (1.30, side * 0.36, 0.86), 0.10, Paint(red))
            flank = [
                (-0.60, side * 0.46, 0.92),
                (0.90, side * 0.46, 0.92),
                (0.90, side * 0.46, 1.36),
                (-0.60, side * 0.46, 1.36),
            ]
            panel(s, flank, first(paint, (0, side, 0)), (0, side, 0))
            lettered(
                s,
                "FIRE",
                (0.15, side * 0.47, 1.14),
                (side, 0, 0),
                (0, 0, 1),
                (0.20, 0.27),
                gilt,
                0.006,
            )
            with s.thin():
                for a, b in itertools.pairwise([*flank, flank[0]]):
                    s.bar(a, b, 0.025, gilt)
            s.box((-0.66, 0.96), (side * 0.56 - 0.18, side * 0.56 + 0.18), (1.36, 1.42), BOARDS)
            s.box((-0.60, 0.92), (side * 0.86 - 0.11, side * 0.86 + 0.11), (0.80, 0.84), BOARDS)
        s.box((-0.60, 0.90), (-0.46, 0.46), (0.92, 1.36), Paint(red))
        # The boiler, banded and domed, with its funnel and the pump before it.
        boiler = (-1.30, 0.0)
        s.lathe(
            [(0.52, 0.30), (0.80, 0.34), (1.62, 0.34)],
            brass(0, 0, (0.6, 0.5, 0.3)),
            None,
            boiler,
            14,
        )
        s.lathe([(1.62, 0.36), (1.70, 0.36), (1.92, 0.16)], Paint((214, 170, 80)), None, boiler, 14)
        s.lathe(
            [(1.92, 0.14), (2.46, 0.12), (2.50, 0.17), (2.56, 0.17)],
            Paint((232, 190, 100)),
            DARK_SOOT,
            boiler,
            12,
        )
        for z in (0.92, 1.28):
            s.lathe([(z, 0.352), (z + 0.05, 0.352)], Paint((120, 60, 44)), None, boiler, 14)
        s.lathe(
            [(0.92, 0.13), (1.58, 0.13), (1.70, 0.05)],
            Paint((196, 200, 204)),
            None,
            (-0.78, 0.22),
            9,
        )
        s.lathe(
            [(0.92, 0.13), (1.58, 0.13), (1.70, 0.05)],
            Paint((196, 200, 204)),
            None,
            (-0.78, -0.22),
            9,
        )
        s.box((-1.80, -1.62), (-0.40, 0.40), (0.60, 0.66), OAK)
        crew = Man(
            (58, 70, 108),
            (58, 62, 84),
            "fireman",
            (236, 192, 88),
            belt=(60, 48, 44),
            right=(0.30, -0.04, -0.36),
            left=(0.30, -0.04, -0.38),
            seated=True,
        )
        for n, (u, side) in enumerate(((-0.28, 1.0), (0.46, 1.0), (-0.28, -1.0), (0.46, -1.0))):
            with s.placed(u, side * 0.40, 1.42, 90 * side):
                man(s, replace(crew, beard=n % 2 == 0, hair=("brown", "black", "red", "grey")[n]))
        s.box((0.94, 1.40), (-0.46, 0.46), (1.00, 1.54), Paint(red))
        cushion(s, (0.94, 1.38), (-0.50, 0.50), (1.54, 1.66), Paint((84, 60, 52)))
        board = [(1.40, -0.48, 1.06), (1.40, 0.48, 1.06), (1.86, 0.48, 1.34), (1.86, -0.48, 1.34)]
        panel(s, board, Paint(red), (-0.5, 0, 1))
        panel(s, [(u, v, z - 0.03) for u, v, z in board], Paint(red).toned(0.7), (0.5, 0, -1))
        for side in (-0.24, 0.24):
            with s.placed(1.18, side, 1.66):
                hold = (0.34, -0.06, -0.28) if side < 0 else (0.20, 0.04, 0.10)
                hands = man(s, replace(crew, right=hold, hair="grey" if side < 0 else "brown"))
            if side > 0:
                u, v, z = hands["right"]
                bell = (u + 1.18, v + side, z + 0.80)
                s.lathe(
                    [(bell[2] - 0.10, 0.10), (bell[2], 0.05), (bell[2] + 0.03, 0.02)],
                    BRASS,
                    None,
                    bell[:2],
                    9,
                )
        for side in (-1.0, 1.0):
            carriage_lamp(s, 1.30, side * 0.60, 1.40)
        pole(s, (1.44, 4.50), (0.76, 1.10), wheel)
        reins(s, (1.54, -0.24, 2.06), pair(s, 3.34, ("grey", "grey")))
