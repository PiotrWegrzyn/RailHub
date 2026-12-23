"""H. Cegielski's SU46 of 1974, 18.99 m over its buffers on two bogies of three axles. After the old game's `SU46`, whose places were
measured on photographs of SU46-034 and 011: light green over dark, white-rimmed lamps, orange beams.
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
    bogie,
    fan,
    finish,
    flutes,
    grab,
    horn,
    hoses,
    lamp,
    louvre,
    roof_box,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect, rounded
from train_parts import screw_coupling

LIGHT = Paint((146, 240, 138))
DEEP = Paint((24, 148, 104))
FOOT = Paint((130, 198, 118))
ROOF = Paint((124, 119, 112))
ORANGE = Paint((240, 106, 34))
SHUT = Paint((33, 44, 40))
HALF, LOW, END = 1.41, 0.92, 8.96
SECTION = [
    (HALF, LOW),
    (HALF, 3.44),
    (1.36, 3.56),
    (1.05, 3.9),
    (0.98, 3.95),
    (0.45, 4.02),
    (0.0, 4.03),
]
DARK_PANES = ((-4.68, -4.08), (-3.86, -2.56), (-1.94, -0.65), (0.68, 1.96), (5.6, 6.22))


def shell(t: Train) -> None:
    h = Hull(t)
    x0 = 8.1
    h.body([-x0 + 2 * x0 * k / 10 for k in range(11)], SECTION, DEEP)
    front = through(
        [
            (LOW, 8.8),
            (1.44, 8.9),
            (2.3, END + 0.02),
            (2.46, END),
            (2.7, 8.88),
            (3.42, 8.5),
            (3.5, 8.5),
            (3.9, 8.46),
            (3.98, 8.4),
            (4.03, x0),
        ],
        0,
    )
    for way in (1, -1):
        h.nose(way * x0, SECTION, lambda z, way=way: way * front(z), DEEP, 5.5, 26)
    h.layer(2.44, 3.47, LIGHT)
    h.layer(LOW, 1.44, FOOT)
    h.mark("side", rect(-8.38, 8.38, 3.47, 4.2), ROOF)
    h.mark("top", rect(-8.38, 8.38, -1.36, 1.36), ROOF)
    for way in (-1, 1):
        h.mark("front", rect(-1.5, 1.5, 3.42, 3.98), LIGHT, way)
        h.mark("front", rect(-1.5, 1.5, LOW, 1.4), ORANGE, way)
        for s in (-1, 1):
            a, b = sorted((s * 0.12, s * 1.24))
            h.window(
                rounded([(a, 2.74), (b, 2.74), (b, 3.36), (a, 3.36)], 0.08, 3),
                way,
                "front",
                wide=0.045,
            )
            spot, _ = h.spot("front", s * 0.92, 1.78, way)
            t.turned(
                spot,
                (spot.x + way, spot.y, spot.z),
                [(-0.12, 0.23), (0.04, 0.23), (0.05, 0.17)],
                WHITE,
                24,
                caps=False,
            )
            lamp(
                t,
                spot + type(spot)((way * 0.005, 0, 0)),
                (way, 0, 0),
                0.15,
                CHROME,
                deep=0.04,
                proud=0.03,
            )
            spot, _ = h.spot("front", s * 0.52, 1.72, way)
            lamp(t, spot, (way, 0, 0), 0.075, CHROME, Paint((176, 26, 24), "glass"), deep=0.05)
            wiper(t, (way * 8.88, s * 0.7, 2.72), (way * 8.72, s * 0.5, 3.1), (way, 0, 0.4))
        h.letter("SU46-041", "front" if way > 0 else "back", (0, 2.12), 0.17, WHITE, "gill", 1.02)
        spot, _ = h.spot("front", 0.0, 3.72, way)
        lamp(t, spot, (way, 0, 0), 0.15, LIGHT, deep=0.06, proud=0.05)
        a, b = sorted((way * 8.05, way * 8.44))
        lean = (
            [(a, 2.75), (b + 0.12 * (way > 0), 2.75), (b - 0.12 * (way > 0) + 0.0, 3.39), (a, 3.39)]
            if way > 0
            else [(a - 0.12, 2.75), (b, 2.75), (b, 3.39), (a + 0.12, 3.39)]
        )
        h.window(lean, wide=0.035)
        a, b = sorted((way * 7.28, way * 7.88))
        h.door((a, b), (LOW + 0.04, 3.42), out=HALF)
        h.window(rect(a + 0.13, b - 0.13, 2.72, 3.34, 0.06, 3), wide=0.03)
    for a, b in DARK_PANES:
        h.mark("side", rect(a - 0.03, b + 0.03, 2.55, 3.42, 0.1, 3), RUBBER)
        h.mark("side", rect(a, b, 2.58, 3.39, 0.08, 3), SHUT, 0, 0.02)
    h.window(rect(-0.42, 0.0, 2.59, 3.39, 0.05, 3), wide=0.03)
    h.window(rect(0.04, 0.46, 2.59, 3.39, 0.05, 3), wide=0.03)
    for x in (-6.9, -4.9, -0.5, 2.5, 5.5, 6.9):
        h.seam("side", [(x, LOW), (x, 2.5)], wide=0.012)
    for face in ("left", "right"):
        turn = 1 if face == "right" else -1
        for words, x, long in (("SU46-041", turn * 1.64, 1.05), ("PKP", turn * -0.7, 0.36)):
            h.lay(
                "side",
                rect(x - long / 2 - 0.1, x + long / 2 + 0.1, 1.48, 1.72, 0.03, 2),
                SHUT,
                -turn,
                0.016,
            )
            h.letter(words, face, (x, 1.6), 0.14, WHITE, "gill", long, 0.02)
    h.close()
    spans = ((-7.2, 7.2),)
    for s, face in ((1, "left"), (-1, "right")):
        flutes(t, s, HALF, spans, (1.76, 2.42), 6, DEEP.shaded(1.1), 0.012)
        flutes(t, s, HALF, ((-7.2, -4.76), (6.3, 7.2)), (2.5, 3.42), 8, LIGHT.shaded(0.97), 0.012)
        for a, b in ((2.59, 3.93), (4.03, 5.38)):
            louvre(
                t,
                face,
                s * HALF,
                (a, b),
                (2.2, 3.41),
                LIGHT.shaded(0.8),
                18,
                share=0.62,
                frame=LIGHT,
            )
        for a, b in DARK_PANES:
            with t.fine():
                n = round((b - a) / 0.1)
                for k in range(n):
                    x = a + (b - a) * (k + 0.5) / n
                    t.box(
                        (x - 0.012, x + 0.012),
                        sorted((s * (HALF - 0.018), s * (HALF - 0.002))),
                        (2.62, 3.35),
                        SHUT.shaded(1.9),
                    )
        for x in (7.22, 7.94, -7.22, -7.94):
            grab(t, x, s * HALF, (1.1, 2.2), CHROME)


def under(t: Train) -> None:
    t.box((-8.7, 8.7), (-1.2, 1.2), (0.8, LOW + 0.02), DARK)
    tank(t, (-0.5, 1.93), 1.28, (0.5, 0.98), GEAR.shaded(1.4), 0.12, 2)
    with t.both_sides():
        t.box((-2.2, -0.7), (0.7, 1.2), (0.5, 0.92), GEAR, 0.03)
    side = truck_frame((-1.9, -0.1, 1.85), 1.0, 0.62, 0.38, 0.4)
    for x, flip in ((5.225, False), (-5.225, True)):
        bogie(t, x, (-1.9, 0.05, 1.85), 0.55, side, GEAR.shaded(1.3), y=1.0, thick=0.13, box=0.17, coils=[(u, 0.44, 0.9, 0.09) for u in (-2.2, -1.6, -0.3, 0.4, 1.5, 2.2)],
              cylinders=[(1.0, 1.0, 1), (-1.0, 1.0, -1)], flip=flip)  # fmt: skip
    for way in (-1, 1):
        x = way * 8.88
        t.box(sorted((x, x - way * 0.12)), (-1.38, 1.38), (0.9, 1.36), ORANGE, 0.015)
        for y in (-0.875, 0.875):
            t.buffer(x, y, 1.06, way, IRON, 0.615, 0.23)
        screw_coupling(t, x, 1.02, way)
        hoses(t, x, 0.98, way, (-0.5, -0.36, 0.4, 0.54), 0.4)
        for y in (-1, 1):
            t.sheet(
                "front",
                [(y * 0.6, 0.92), (y * 1.24, 0.92), (y * 1.18, 0.2), (y * 0.72, 0.2)],
                sorted((way * 8.66, way * 8.7)),
                Paint((230, 180, 40)),
            )
            steps(t, way * 7.58, y * HALF, (0.42, 0.7), GEAR.shaded(1.4), 0.5, 0.2, LOW)


def roof(t: Train) -> None:
    roof_box(t, (2.8, 5.6), (-0.8, 0.8), (3.98, 4.12), ROOF.shaded(0.92), 0.05)
    for x in (3.53, 4.87):
        fan(t, x, 0, 4.11, 0.58, ROOF.shaded(0.68), 0.12, 8, 5)
    for s in (-1, 1):
        t.box((-6.8, 6.9), sorted((s * 0.98, s * 1.22)), (3.93, 3.96), ROOF.shaded(0.6), 0.005)
        with t.fine():
            for k in range(14):
                t.box(
                    (-6.6 + 1.02 * k, -6.56 + 1.02 * k),
                    sorted((s * 1.0, s * 1.2)),
                    (3.84, 3.94),
                    IRON,
                )
    for x, long in ((-5.6, 1.6), (-3.4, 1.4), (-1.2, 1.4)):
        roof_box(t, (x, x + long), (-0.55, 0.55), (3.99, 4.1), ROOF.shaded(0.9), 0.05)
    t.turned(
        (0.52, 0, 4.0),
        (0.52, 0, 9),
        [(0, 0.24), (0.14, 0.24), (0.14, 0.19), (0.02, 0.19), (0.02, 0)],
        IRON,
        20,
        caps=False,
    )
    for x in (1.2, 1.9):
        t.turned(
            (x, 0, 4.0),
            (x, 0, 9),
            [(0, 0.14), (0.05, 0.14), (0.06, 0.2), (0.12, 0.2), (0.14, 0)],
            ROOF.shaded(1.1),
            16,
        )
    for way in (-1, 1):
        for y in (-0.35, 0.35):
            horn(t, (way * 7.4, y, 4.12), (way, 0, 0), 0.45, 0.075, CHROME)
            t.box((way * 7.4 - 0.04, way * 7.4 + 0.04), (y - 0.04, y + 0.04), (4.0, 4.12), IRON)


def engine() -> Train:
    t = Train()
    shell(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_su46")
