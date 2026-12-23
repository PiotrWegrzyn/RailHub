"""The Uerdingen railbus of the Deutsche Bundesbahn, its VT 98 of 1955, 13.95 m over its buffers on two axles 6 m apart. After the old
game's `Uerdingen`: dark red with a cream belt, glazed all round its rounded ends.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    GEAR,
    IRON,
    Hull,
    coil,
    finish,
    grab,
    horn,
    hoses,
    lamp,
    louvre,
    section,
    stack,
    steps,
    tank,
    through,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, WHITE, Paint, Train, rect
from train_parts import screw_coupling

RED = Paint((165, 36, 46))
CREAM = Paint((250, 241, 216))
SHEET = Paint((118, 116, 113))
SOLE = Paint((40, 38, 38))
HALF, LOW, END = 1.48, 0.56, 6.36
WINDOWS = [-4.29 + 1.375 * k for k in range(7)]
DOORS = (-5.48, 5.16)


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 2.96, 3.3, 2.5, lean=0.03)
    front = through(
        [
            (LOW, END - 0.02),
            (1.4, END),
            (2.0, END - 0.01),
            (2.8, END - 0.14),
            (3.0, END - 0.26),
            (3.15, END - 0.48),
            (3.26, END - 0.8),
            (3.3, END - 1.2),
        ]
    )
    x0 = END - 1.2
    h.body([-x0 + k * x0 / 4 for k in range(9)], half, RED)
    for way in (1, -1):
        h.nose(way * x0, half, lambda z, way=way: way * front(z), RED, 2.7, 28)
    h.layer(LOW, 0.74, SOLE)
    h.layer(1.86, 1.96, CREAM)
    h.layer(2.86, 2.95, CREAM)
    h.mark("top", rect(-4.85, 4.85, -0.92, 0.92), SHEET)
    for y in (-0.8, -0.3, 0.3, 0.8):
        h.mark("top", rect(-4.85, 4.85, y - 0.12, y + 0.12), SHEET.shaded(0.86))
    for u in WINDOWS:
        h.window(rect(u - 0.61, u + 0.61, 2.02, 2.8, 0.09, 4), wide=0.035)
        h.seam("side", [(u - 0.6, 2.56), (u + 0.6, 2.56)], wide=0.022, paint=STEEL)
        h.seam("side", [(u, 2.56), (u, 2.79)], wide=0.022, paint=STEEL)
    for middle in DOORS:
        h.door((middle - 0.45, middle + 0.45), (0.76, 2.86), leaves=2, out=HALF)
        for a in (-0.33, 0.1):
            h.window(rect(middle + a, middle + a + 0.23, 2.02, 2.8, 0.05, 3), wide=0.025)
    for way in (-1, 1):
        for y in (-1, 1):
            h.window(
                rect(*sorted((y * 0.06, y * 0.82)), 2.02, 2.76, 0.07, 4), way, "front", wide=0.035
            )
            h.window(
                rect(*sorted((y * 0.9, y * 1.38)), 2.02, 2.76, 0.07, 4), way, "front", wide=0.035
            )
        h.mark("front", [(-0.17, 1.58), (0, 1.48), (0.17, 1.58), (0, 1.68)], CREAM, way)
        for k in range(4):
            h.seam("front", [(-0.32, 1.2 + 0.05 * k), (0.32, 1.2 + 0.05 * k)], way, 0.022)
        h.letter("VT 98 9514", "front" if way > 0 else "back", (0, 1.02), 0.08, CREAM, "gill", 0.5)
    h.seam("side", [(-5.7, 0.78), (5.7, 0.78)], wide=0.01)
    for face in ("left", "right"):
        h.letter("VT 98 9514", face, (0.25, 1.1), 0.12, CREAM, "gill", 0.86)
        h.letter("DB", face, (0.25, 1.4), 0.13, CREAM, "gill", 0.2)
        for x in (-4.85, 4.53):
            h.letter("2", face, (x, 1.62), 0.15, CREAM, "gill", 0.09)
        h.seam("side", rect(0.1, 0.4, 1.3, 1.5, 0.05, 3), wide=0.014, paint=CREAM, closed=True)
    for x in (-3.0, -1.0, 1.0, 3.0):
        for k in range(3):
            h.seam("top", [(x - 0.3, -1.24 - 0.04 * k), (x + 0.3, -1.24 - 0.04 * k)], wide=0.02)
            h.seam("top", [(x - 0.3, 1.24 + 0.04 * k), (x + 0.3, 1.24 + 0.04 * k)], wide=0.02)
    for way in (-1, 1):
        spot, _ = h.spot("front", 0.0, 2.93, way)
        lamp(t, spot, (way, 0, 0.1), 0.1, CREAM, deep=0.12, proud=0.06)
        for y in (-0.95, 0.95):
            spot, _ = h.spot("front", y, 1.42, way)
            lamp(t, spot, (way, 0, 0), 0.115, CHROME, deep=0.12, proud=0.05)
            spot, _ = h.spot("front", y, 1.16, way)
            lamp(t, spot, (way, 0, 0), 0.05, CHROME, Paint((170, 24, 22), "glass"), deep=0.08)
            wiper(
                t,
                (way * (END + 0.0), y * 0.5, 2.0),
                (way * (END - 0.06), y * 0.3, 2.4),
                (way, 0, 0.1),
            )
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        louvre(t, face, s * HALF, (-1.35, -0.8), (0.86, 1.34), RED, 9, share=0.75)
        for middle in DOORS:
            for a in (-0.52, 0.52):
                grab(t, middle + a, s * HALF, (1.0, 1.7), STEEL)


def under(t: Train) -> None:
    t.box((-6.1, 6.1), (-1.3, 1.3), (0.5, 0.62), DARK)
    for x in (3.0, -3.0):
        t.wheels(x, 0.45, GEAR, spokes=0, sides=34, boss=0.15)
        with t.both_sides():
            t.box((x - 0.16, x + 0.16), (0.94, 1.1), (0.32, 0.6), GEAR, 0.02)
            t.turned(
                (x, 1.06, 0.45),
                (x, 2, 0.45),
                [(0, 0.12), (0.08, 0.11), (0.09, 0)],
                GEAR.shaded(1.4),
                14,
            )
            t.spring(x, 1.04, 0.62, 1.5, IRON, 6, 0.08, 0.08)
            coil(t, (x - 0.8, 1.04), 0.4, 0.6, 0.07)
            coil(t, (x + 0.8, 1.04), 0.4, 0.6, 0.07)
    with t.both_sides():
        t.box((-1.7, -0.1), (0.35, 1.2), (0.24, 0.6), GEAR, 0.05)
        t.box((0.15, 1.5), (0.35, 1.2), (0.28, 0.6), GEAR.shaded(1.3), 0.05)
        t.box((-5.2, -4.3), (0.6, 1.2), (0.3, 0.58), GEAR, 0.03)
        t.box((4.3, 5.0), (0.6, 1.2), (0.32, 0.58), GEAR, 0.03)
    tank(t, (1.7, 2.3), 0.9, (0.26, 0.6), GEAR, 0.12, 1)
    for way in (-1, 1):
        x = way * (END - 0.06)
        for y in (-0.875, 0.875):
            t.buffer(x, y, 1.0, way, SOLE, 0.66, 0.18)
        screw_coupling(t, x, 0.96, way)
        hoses(t, x, 0.8, way, (-0.4, 0.4), 0.34)
        for y in (-1, 1):
            t.sheet(
                "front",
                [(y * 0.6, 0.62), (y * 0.86, 0.62), (y * 0.86, 0.16), (y * 0.66, 0.16)],
                sorted((way * 6.1, way * 6.07)),
                SOLE,
            )
            for middle in DOORS:
                steps(t, middle, y * 1.44, (0.42,), IRON, 0.8, 0.25, 0.6)


def roof(t: Train) -> None:
    for x in (-3.6, 0.0, 3.6):
        t.turned(
            (x, 0, 3.27),
            (x, 0, 9),
            [(0, 0.1), (0.05, 0.1), (0.07, 0.15), (0.12, 0.14), (0.14, 0)],
            CREAM.shaded(0.85),
            16,
        )
    for x in (-1.9, 1.7):
        stack(t, x, 0.55, 3.22, 0.2, 0.08, IRON)
    horn(t, (4.55, -0.35, 3.4), (1, 0, 0), 0.42, 0.075, WHITE)
    horn(t, (4.55, -0.52, 3.4), (1, 0, 0), 0.34, 0.06, WHITE)
    t.box((4.5, 4.62), (-0.6, -0.28), (3.22, 3.38), IRON)


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_vt98")
