"""Stadler's FLIRT as Koleje Mazowieckie run it round Warsaw, their ER75 of 2008: four cars on five bogies, 74.08 m. `eng_flirt` leads,
`unit_flirt_0` is a middle car, twice in each train, and `tail_flirt` the last one. After photographs of ER75-001 and 009: white over
yellow with a green band that comes down round the cab, a white mask that widens up to the sign, a grey slash and a rising sun by
every joint.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    GEAR,
    IRON,
    LENS,
    MEET,
    RUBBER,
    Hull,
    arm_pan,
    bogie,
    finish,
    half_bogie,
    insulators,
    joint,
    save_all,
    section,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, circle, rect, rounded

BODY = Paint((250, 250, 248), "gloss")
GREEN = Paint((92, 186, 62), "gloss")
YELLOW = Paint((255, 198, 44), "gloss")
SILVER = Paint((190, 196, 202), "gloss")
ROOF = Paint((190, 196, 202))
PANEL = Paint((120, 126, 132))
SLASH = Paint((142, 146, 152))
RED = Paint((206, 40, 44))
AMBER = Paint((255, 176, 40))
HALF, LOW = 1.44, 0.52
END, MIDDLE = 10.52, 8.0
"""From the middle of an end car to its buffers and to the joint behind it, and from the middle of a middle car to its joints."""
BODY_GAP = 0.22
SIGN = Paint((236, 240, 236))


def shape() -> list[tuple[float, float]]:
    return section(HALF, LOW, 3.06, 3.98, 2.7, hip=1.38, low=0.95, lean=0.05, n=12)


def doorway(h: Hull, middle: float) -> None:
    h.mark("side", rect(middle - 0.75, middle + 0.75, LOW + 0.04, 3.16), YELLOW)
    h.door((middle - 0.7, middle + 0.7), (LOW + 0.05, 3.12), leaves=2, handle=None, wide=0.022)
    for a in (-0.5, 0.14):
        h.window(rect(middle + a, middle + a + 0.36, 1.36, 2.8, 0.09, 4), wide=0.03)
    for a in (-0.98, 0.84):
        h.lay("side", rect(middle + a, middle + a + 0.14, 1.94, 2.62), SIGN)
        h.lay("side", rect(middle + a + 0.02, middle + a + 0.12, 1.96, 2.26), GREEN)


def by_the_joint(h: Hull, x: float, way: int) -> None:
    """What stands beside a joint at x on both sides: the slash that ends the green, and the railway's sun between it and the joint."""

    def lay(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(x + way * u, v) for u, v in points]

    edge = [(0.52, 3.14), (0.72, 2.95), (0.98, 2.6), (1.5, 1.94), (2.3, 0.98)]
    h.mark("side", lay([(0.0, 3.2), *[(u, v) for u, v in edge], (0.0, 0.98)]), BODY)
    slash = [(u + 0.02, v) for u, v in edge] + [(u + 0.36, v) for u, v in edge[::-1]]
    h.mark("side", lay(slash), SLASH)
    u, v = x + way * 0.98, 1.1
    for s in (-1, 1):
        half = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 181, 15)]
        ring = [(u + 0.3 * c, v + 0.34 * d) for c, d in half] + [
            (u + 0.17 * c, v + 0.2 * d) for c, d in half[::-1]
        ]
        h.lay("side", ring, YELLOW, s, 0.003)
        for a in range(20, 161, 28):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            ray = [
                (u + 0.4 * c - 0.045 * d, v + 0.44 * d + 0.045 * c),
                (u + 0.4 * c + 0.045 * d, v + 0.44 * d - 0.045 * c),
                (u + 0.58 * c, v + 0.62 * d),
            ]
            h.lay("side", ray, YELLOW, s, 0.003)


def sides(h: Hull, x: tuple[float, float], doors: tuple[float, ...]) -> None:
    h.layer(3.16, 9.0, ROOF, x)
    h.layer(LOW, 0.98, YELLOW, x)
    h.layer(1.9, 3.12, GREEN, x)
    for middle in doors:
        doorway(h, middle)


def panes(h: Hull, windows: list[tuple[float, float, float]]) -> None:
    for a, b, low in windows:
        h.window(rect(a, b, low, 2.76, 0.1, 4), wide=0.04)


def covers(h: Hull, spans: list[tuple[float, float]]) -> None:
    """The dark panels let into the shoulders of the roof."""
    for a, b in spans:
        for s in (-1, 1):
            h.mark(
                "top", [(a, s * 0.5), (b, s * 0.5), (b - 0.28, s * 1.2), (a - 0.28, s * 1.2)], PANEL
            )
    for a, b in spans:
        h.mark("top", rect(a, b, -0.42, 0.42), PANEL.shaded(1.2))


def cab(t: Train, h: Hull) -> None:
    x0 = 6.9
    line = through(
        [
            (LOW, 9.5),
            (0.9, 9.7),
            (1.3, 9.78),
            (1.75, 9.72),
            (2.05, 9.6),
            (2.5, 9.34),
            (3.0, 9.0),
            (3.35, 8.7),
            (3.6, 8.4),
            (3.8, 8.0),
            (3.92, 7.5),
            (3.98, x0),
        ],
        4,
    )
    h.nose(
        x0, shape(), line, BODY, lambda z: 2.7 + 0.5 * max(0.0, min(1.0, (2.0 - z) / 1.0)), 34, 0.06
    )
    h.layer(3.16, 9.0, SILVER, (6.3, 99))
    h.layer(LOW, 0.8, YELLOW, (6.3, 99))
    green = [
        (6.38, 3.12), (7.3, 3.12), (7.9, 2.98), (8.45, 2.6), (8.95, 2.1), (9.35, 1.72), (10.0, 1.6), (10.0, 1.4), (8.0, 1.4), (7.4, 1.62), (6.95, 1.86), (6.38, 1.9),
    ]  # fmt: skip
    h.mark("side", rect(6.38, 9.9, 1.86, 3.16), SILVER)
    h.mark("side", green, GREEN)
    h.mark(
        "side", [(6.38, 1.9), (6.95, 1.86), (7.4, 1.62), (8.0, 1.4), (8.0, 0.8), (6.38, 0.8)], BODY
    )
    h.mark("front", rect(-1.6, 1.6, 1.4, 1.62), GREEN, 1)
    mask = [
        (-0.64, 1.44),
        (0.64, 1.44),
        (0.8, 2.0),
        (1.13, 3.3),
        (1.0, 3.42),
        (-1.0, 3.42),
        (-1.13, 3.3),
        (-0.8, 2.0),
    ]
    h.mark("front", [(u * 1.13, v) for u, v in mask], SILVER, 1)
    h.mark("front", mask, BODY, 1)
    h.window(
        rounded([(-0.7, 2.02), (0.7, 2.02), (1.02, 3.2), (-1.02, 3.2)], 0.06, 4),
        1,
        "front",
        wide=0.045,
    )
    h.mark(
        "front",
        rounded([(-0.72, 3.4), (0.72, 3.4), (0.62, 3.64), (-0.62, 3.64)], 0.04, 3),
        RUBBER,
        1,
        0.01,
    )
    h.letter("SIEDLCE", "front", (0, 3.51), 0.15, AMBER, "narrow", 0.92, 0.016)
    h.mark(
        "front",
        rounded([(-0.36, 3.67), (0.36, 3.67), (0.26, 3.82), (-0.26, 3.82)], 0.03, 3),
        RUBBER,
        1,
    )
    h.mark("front", circle(0, 3.735, 0.055, 12), LENS, 1)
    for s in (-1, 1):
        leaf = rounded(
            [(s * 0.6, 1.47), (s * 0.98, 1.5), (s * 1.34, 1.72), (s * 1.02, 1.8), (s * 0.68, 1.76)],
            0.05,
            3,
        )
        h.mark("front", leaf, RUBBER, 1, 0.01)
        for u, r, lens in ((0.75, 0.07, LENS), (0.93, 0.085, Paint((190, 26, 24), "glass"))):
            h.mark("front", circle(s * u, 1.63, r + 0.015, 14), CHROME, 1)
            h.mark("front", circle(s * u, 1.63, r, 14), lens, 1)
    wiper(t, (9.62, -0.1, 2.0), (9.3, -0.52, 2.62), (0.9, 0, 0.5))
    h.letter("2 140 001-3", "front", (0, 1.84), 0.11, RUBBER, "gill", 0.62)
    for face in ("left", "right"):
        h.letter("ER75-001", face, (8.5, 1.12), 0.12, RUBBER, "gill", 0.62)
    h.window(rect(6.72, 7.26, 1.72, 2.86, 0.09, 4), wide=0.035)
    h.window(
        rounded([(7.44, 1.78), (8.94, 1.86), (8.56, 2.34), (8.02, 2.74), (7.44, 2.84)], 0.07, 4),
        wide=0.035,
    )
    h.seam("side", [(6.38, 0.8), (6.38, 3.8)], wide=0.016)
    h.seam("side", [(6.38, 1.39), (9.2, 1.39)], wide=0.014)
    h.seam("side", rect(4.35, 5.05, 1.12, 1.88, 0.12, 4), wide=0.012, closed=True)
    h.mark(
        "front",
        rounded([(-0.56, LOW), (0.56, LOW), (0.5, 1.3), (-0.5, 1.3)], 0.06, 3),
        DARK,
        1,
        0.2,
    )
    shield(h, 5.55)
    with t.both_sides():
        t.pipe(
            [(8.0, 1.36, 2.72), (8.04, 1.62, 2.74), (8.0, 1.68, 2.62), (7.92, 1.66, 2.5)],
            0.018,
            IRON,
            8,
        )
        t.turned(
            (8.2, 1.56, 2.92),
            (-9, 1.56, 2.96),
            [(0, 0.0), (0.04, 0.06), (0.16, 0.1), (0.3, 0.085), (0.44, 0.0)],
            GREEN,
            12,
        )
        t.box((7.84, 7.98), (1.58, 1.76), (2.18, 2.56), RUBBER, 0.03)


def shield(h: Hull, x: float) -> None:
    """The white eagle of Mazovia on its red shield."""
    outline = [
        (-0.2, 0.32),
        (0.2, 0.32),
        (0.2, -0.1),
        (0.14, -0.26),
        (0.0, -0.36),
        (-0.14, -0.26),
        (-0.2, -0.1),
    ]
    eagle = [
        (0.0, 0.25), (0.045, 0.2), (0.03, 0.14), (0.15, 0.22), (0.165, 0.02), (0.1, -0.1), (0.05, -0.08), (0.06, -0.2), (0.0, -0.27), (-0.06, -0.2), (-0.05, -0.08),
        (-0.1, -0.1), (-0.165, 0.02), (-0.15, 0.22), (-0.03, 0.14), (-0.045, 0.2),
    ]  # fmt: skip
    h.lay("side", [(x + u * 1.1, 2.62 + v * 1.1) for u, v in outline], WHITE, 0, 0.003)
    h.lay("side", [(x + u, 2.62 + v) for u, v in outline], RED, 0, 0.005)
    h.lay("side", [(x + u, 2.62 + v) for u, v in eagle], WHITE, 0, 0.007)


def end_car() -> Train:
    t = Train()
    h = Hull(t)
    back = BODY_GAP - END
    h.body([back + (6.9 - back) * k / 10 for k in range(11)], shape(), BODY, ends=(True, False))
    sides(h, (-99, 6.38), (-5.77, -0.52))
    cab(t, h)
    by_the_joint(h, -END, 1)
    panes(
        h,
        [
            (-9.72, -8.4, 1.66),
            (-8.1, -6.86, 1.4),
            (-4.68, -3.24, 1.4),
            (-3.02, -1.62, 1.4),
            (0.58, 1.98, 1.4),
            (2.24, 3.64, 1.4),
        ],
    )
    covers(h, [(3.2, 5.6), (-1.2, 1.2), (-5.6, -3.2)])
    for face in ("left", "right"):
        h.letter("KOLEJE MAZOWIECKIE", face, (2.1, 1.16), 0.15, Paint((70, 130, 66)), "gill", 1.62)
    h.mark("side", rect(3.86, 7.12, LOW - 0.1, 1.04), None)
    h.mark("side", rect(back - 0.1, back + 1.6, LOW - 0.1, 1.04), None)
    h.mark("front", rect(-2, 2, 0, 5), PANEL, -1)
    h.close()
    t.box((back + 0.05, 8.3), (-1.15, 1.15), (0.4, 1.08), DARK)
    side = truck_frame((-1.35, 1.35), 0.82, 0.5, 0.34, 0.36)
    bogie(
        t,
        5.48,
        (-1.35, 1.35),
        0.43,
        side,
        GEAR.shaded(1.3),
        y=1.0,
        thick=0.11,
        box=0.14,
        coils=[(u, 0.4, 0.76, 0.13) for u in (-0.28, 0.28)],
    )
    half_bogie(t, -END, 1, 1.35, 0.38, GEAR.shaded(1.3))
    joint(t, back, -1, 1.24, (0.62, 3.62), BODY_GAP - MEET)
    t.box((9.2, 9.96), (-0.1, 0.1), (0.8, 1.0), IRON, 0.02)
    t.box((9.7, 10.3), (-0.24, 0.24), (0.74, 1.12), RED, 0.05)
    t.box((10.26, 10.4), (-0.13, 0.13), (0.8, 1.04), GEAR.shaded(1.5), 0.02)
    for y in (-0.875, 0.875):
        t.turned(
            (9.5, y, 1.04),
            (99, y, 1.04),
            [(0, 0.12), (0.5, 0.12), (0.52, 0.09), (0.94, 0.09)],
            RUBBER,
            18,
        )
        t.box((10.43, END), (y - 0.24, y + 0.24), (0.86, 1.22), RUBBER.shaded(1.4), 0.03)
    plough = Hull(t)
    plough.grid(
        [
            [(8.3, -1.2, z), (9.2 + r, -0.8, z), (9.5 + r, 0, z), (9.2 + r, 0.8, z), (8.3, 1.2, z)]
            for z, r in ((0.16, 0.0), (LOW + 0.05, 0.1))
        ],
        DARK,
        (8, 0, 0.4),
    )
    plough.close()
    arm_pan(t, -9.0, 3.96, 1.45, 1, Paint((110, 52, 46), "iron"), 1.4, 0.88)
    insulators(t, [(-6.9, -0.4), (-6.9, 0.4)], 3.96, 0.24, Paint((206, 208, 208)))
    return t


def middle_car() -> Train:
    t = Train()
    h = Hull(t)
    end = MIDDLE - BODY_GAP
    h.body([-end + 2 * end * k / 8 for k in range(9)], shape(), BODY, ends=(True, True))
    sides(h, (-99, 99), (-3.25, 3.25))
    for way in (-1, 1):
        by_the_joint(h, -way * MIDDLE, way)
        h.mark("front", rect(-2, 2, 0, 5), PANEL, way)
        h.mark("side", rect(*sorted((way * (end - 1.6), way * (end + 0.1))), LOW - 0.1, 1.04), None)
    panes(
        h,
        [
            (-7.2, -5.88, 1.66),
            (-5.58, -4.34, 1.4),
            (-2.28, -0.84, 1.4),
            (-0.66, 0.66, 1.4),
            (0.84, 2.28, 1.4),
            (4.34, 5.58, 1.4),
            (5.88, 7.2, 1.66),
        ],
    )
    covers(h, [(-5.4, -3.0), (-1.2, 1.2), (3.0, 5.4)])
    h.close()
    t.box((-end + 0.05, end - 0.05), (-1.15, 1.15), (0.4, 1.08), DARK)
    for way in (-1, 1):
        half_bogie(t, -way * MIDDLE, way, 1.35, 0.38, GEAR.shaded(1.3))
        joint(t, way * end, way, 1.24, (0.62, 3.62), BODY_GAP - MEET)
    return t


save_all(
    {
        "eng_flirt": lambda: finish(end_car(), "quick" in REST),
        "unit_flirt_0": lambda: finish(middle_car(), "quick" in REST),
        "tail_flirt": lambda: finish(trailing(end_car()), "quick" in REST),
    }
)
