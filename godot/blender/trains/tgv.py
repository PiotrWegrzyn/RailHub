"""The first TGV, SNCF's TGV Sud-Est of 1981, as set 16 in its first colours: a power car (`eng_tgv`), the end trailer with the luggage
(`unit_tgv_0`, 21.85 m), middle ones that share a bogie between every two (`unit_tgv_1`, 18.7 m, six in each train), the other end
trailer (`unit_tgv_2`) and a power car again (`tail_tgv`). After the old game's `SudEst` and a photograph of the bogie of 1987:
orange with a white band and a dark one over it, a grey roof with the resistors' louvres before the pantograph's well.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    GEAR,
    IRON,
    MEET,
    RUBBER,
    Hull,
    about_face,
    arm_pan,
    bogie,
    coil,
    finish,
    gangway,
    grab,
    half_bogie,
    horn,
    insulators,
    joint,
    louvre,
    save_all,
    section,
    steps,
    tank,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, rect, rounded

ORANGE = Paint((250, 116, 40), "gloss")
DEEP = Paint((62, 66, 76), "gloss")
CREAM = Paint((242, 238, 228), "gloss")
STONE = Paint((202, 196, 186))
ROOF = Paint((142, 145, 150))
RIB = Paint((108, 110, 115))
WELL = Paint((56, 57, 61))
HALF, LOW, BACK, TIP = 1.42, 0.72, -11.05, 11.15


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.0, 3.62, 2.8, hip=1.3, low=1.3, lean=0.06, n=12)
    x0 = 4.4
    h.body([BACK + (x0 - BACK) * k / 10 for k in range(11)], half, ORANGE, ends=(True, False))
    line = through(
        [
            (LOW, 10.85),
            (1.0, 11.02),
            (1.35, TIP),
            (1.6, 10.95),
            (1.78, 10.45),
            (2.0, 9.75),
            (2.3, 8.95),
            (2.6, 8.1),
            (2.82, 7.5),
            (2.9, 7.3),
            (3.12, 6.85),
            (3.42, 6.15),
            (3.52, 5.7),
            (3.6, 5.0),
            (3.62, x0),
        ],
        4,
    )
    h.nose(
        x0, half, line, ORANGE, lambda z: 2.5 + 1.2 * max(0.0, min(1.0, (z - 2.4) / 0.9)), 32, 0.05
    )
    h.layer(3.5, 9.0, ROOF, (-99, 6.2))
    h.layer(0.9, 1.52, STONE, (-99, 9.6))
    h.mark("side", [(BACK - 0.1, 1.52), (4.95, 1.52), (4.3, 2.88), (BACK - 0.1, 2.88)], CREAM)
    h.mark("side", [(BACK - 0.1, 1.6), (4.8, 1.6), (4.22, 2.8), (BACK - 0.1, 2.8)], DEEP)
    h.mark("side", [(6.4, 0.9), (9.6, 0.9), (9.5, 1.52), (6.1, 1.52)], CREAM)
    for s in (-1, 1):
        a, b = sorted((s * 0.05, s * 0.98))
        h.window(
            [
                (a, 2.92),
                (b, 2.92),
                (b * 0.97 if s > 0 else b, 3.38),
                (a if s > 0 else a * 0.97, 3.38),
            ],
            1,
            "front",
            wide=0.04,
        )
    h.window(rounded([(5.15, 2.9), (6.7, 2.9), (6.15, 3.34), (5.15, 3.36)], 0.05, 3), wide=0.04)
    h.seam("side", [(5.85, 2.9), (5.85, 3.34)], wide=0.05, paint=RUBBER)
    h.door((4.35, 5.0), (0.95, 2.84), out=HALF)
    for face in ("left", "right"):
        h.letter("TGV", face, (-9.35, 2.2), 0.82, WHITE, "flared", 2.2, 0.006, False, bold=0.03)
        h.letter("SNCF", face, (3.3, 1.78), 0.17, WHITE, "block", 0.62)
        h.letter("16", face, (5.6, 2.1), 0.36, WHITE, "gill", 0.4, 0.006, False)
    h.letter("SNCF", "front", (0, 1.28), 0.13, WHITE, "block", 0.5)
    h.mark("front", rect(-0.46, 0.46, 0.86, 1.18, 0.05, 3), DARK, 1, 0.04)
    for s in (-1, 1):
        a, b = sorted((s * 0.56, s * 1.06))
        h.mark("front", rect(a, b, 1.42, 1.62, 0.07, 3), RUBBER, 1, 0.02)
        for u in (0.68, 0.92):
            h.mark(
                "front",
                [
                    (s * u + 0.085 * c, 1.52 + 0.08 * d)
                    for c, d in (
                        (1, 0),
                        (0.7, 0.7),
                        (0, 1),
                        (-0.7, 0.7),
                        (-1, 0),
                        (-0.7, -0.7),
                        (0, -1),
                        (0.7, -0.7),
                    )
                ],
                Paint((250, 244, 218), "glass") if u < 0.8 else Paint((190, 26, 24), "glass"),
                1,
            )
        wiper(t, (7.42, s * 0.25, 2.9), (6.9, s * 0.5, 3.15), (0.6, 0, 0.8))
    for x in (-7.05, -3.4, 0.2, 3.4):
        h.seam("side", [(x, 0.9), (x, 3.5)], wide=0.012)
    h.mark("front", rect(-0.55, 0.55, 1.0, 3.2), DARK, -1, 0.1)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        louvre(
            t,
            face,
            s * (HALF + 0.001),
            (-6.6, 2.6),
            (1.7, 2.66),
            DEEP.shaded(0.8),
            62,
            upright=True,
            share=0.6,
            deep=0.02,
        )
        grab(t, 4.24, s * HALF, (1.1, 2.2), CHROME)
        grab(t, 5.1, s * HALF, (1.1, 2.2), CHROME)
        steps(t, 4.67, s * 1.32, (0.4, 0.62), GEAR, 0.6, 0.16, 0.9)


def roof(t: Train) -> None:
    ring = [(-1.2, 3.42), (-1.1, 4.12), (-0.98, 4.3), (0.98, 4.3), (1.1, 4.12), (1.2, 3.42)]
    t.loft(
        [
            [(x, y * k, 3.42 + (z - 3.42) * m) for y, z in ring]
            for x, k, m in ((-7.1, 1.0, 1.0), (3.1, 1.0, 1.0), (4.4, 0.97, 0.45), (6.0, 0.92, 0.08))
        ],
        ROOF,
    )
    for k in range(10):
        y = -0.88 + 0.196 * k
        t.box((-1.5, 3.05), (y - 0.05, y + 0.05), (4.29, 4.33), RIB)
    for s in (-1, 1):
        for k in range(9):
            a = -1.4 + 0.5 * k
            corners = [
                (x, s * (1.2 - 0.1 * f + 0.004), 3.42 + 0.7 * f)
                for x, f in ((a, 0.2), (a + 0.4, 0.2), (a + 0.4, 0.85), (a, 0.85))
            ]
            t.face(corners, DARK, (0, s, 0.1))
            with t.fine():
                for j in range(5):
                    f = 0.26 + 0.13 * j
                    t.bar(
                        [
                            (a, s * (1.2 - 0.1 * f + 0.012), 3.42 + 0.7 * f),
                            (a + 0.4, s * (1.2 - 0.1 * f + 0.012), 3.42 + 0.7 * f),
                        ],
                        0.014,
                        0.05,
                        ROOF,
                        (0, 0, 1),
                    )
        t.box((BACK, -7.1), sorted((s * 1.06, s * 1.2)), (3.4, 3.98), WELL.shaded(1.15), 0.02)
    for x in (-5.9, -4.4, -2.7):
        t.turned(
            (x, 0.3, 4.29),
            (x, 0.3, 9),
            [(0, 0.17), (0.03, 0.17), (0.03, 0.0)],
            WELL,
            18,
            caps=False,
        )
    t.box((BACK, -7.1), (-1.08, 1.08), (3.56, 3.68), WELL, 0.01)
    arm_pan(t, -9.9, 3.68, 1.7, 1, Paint((74, 76, 82), "iron"), 1.5, 0.9)
    insulators(
        t, [(-8.0, -0.6), (-8.0, 0.0), (-8.0, 0.6)], 3.68, 0.34, Paint((148, 74, 44), "gloss")
    )
    t.bar([(-8.0, -0.6, 4.05), (-8.0, 0.6, 4.05)], 0.05, 0.04, IRON)
    t.box((4.95, 5.4), (-0.3, 0.3), (3.6, 3.66), DEEP, 0.02)
    for y in (-0.55, 0.55):
        horn(t, (5.6, y, 3.66), (1, 0, 0), 0.34, 0.055, ROOF)


def under(t: Train) -> None:
    t.box((BACK + 0.05, 9.4), (-1.1, 1.1), (0.52, 0.94), DARK)
    with t.both_sides():
        t.sheet(
            "side",
            [(-6.2, 0.9), (-6.0, 0.28), (2.4, 0.28), (2.7, 0.9)],
            (1.26, 1.3),
            ORANGE.shaded(0.95),
            bevel=0.01,
        )
        t.sheet(
            "side",
            [(7.3, 0.92), (7.45, 0.34), (9.1, 0.34), (9.1, 0.92)],
            (1.08, 1.2),
            ORANGE.shaded(0.95),
            bevel=0.01,
        )
        with t.fine():
            for x in (-4.6, -3.0, -1.4, 0.2, 1.6):
                t.box((x, x + 0.014), (1.3, 1.304), (0.34, 0.88), DARK)
    side = truck_frame((-1.5, 1.5), 0.82, 0.5, 0.36, 0.45)
    for x in (4.85, -8.4):
        bogie(
            t,
            x,
            (-1.5, 1.5),
            0.46,
            side,
            GEAR.shaded(1.2),
            y=0.98,
            thick=0.12,
            box=0.15,
            coils=[(u, 0.42, 0.78, 0.11) for u in (-0.34, 0.0, 0.34)],
            cylinders=[(0.9, 0.84, 1), (-0.9, 0.84, -1)],
        )
    plough = Hull(t)
    plough.nose(
        9.0,
        [(1.14, 0.16), (1.2, 0.4), (1.24, 0.74)],
        through([(0.16, 10.62), (0.74, 10.92)], 0),
        ORANGE.shaded(0.95),
        2.6,
        24,
    )
    plough.layer(0.0, 0.5, Paint((150, 154, 158)), (9.6, 99))
    plough.close()
    gangway(t, BACK, -1, 0.6, (0.98, 3.25), RUBBER, 0.14, 2)
    tank(t, (-2.0, 1.2), 1.0, (0.3, 0.6), GEAR, 0.1, 0)


def power_car() -> Train:
    t = Train()
    shell(t)
    roof(t)
    under(t)
    return t


HEIGHT = 3.42
SPRING = Paint((226, 216, 190))


def trailer(
    x: tuple[float, float], windows: list[float], door: float, sign: str
) -> tuple[Train, Hull]:
    """A trailer's body from one x to another, its windows by where each begins and the middle of its door."""
    t = Train()
    h = Hull(t)
    half = section(HALF, LOW, 2.98, HEIGHT, 2.7, hip=1.3, low=1.3, lean=0.06, n=12)
    h.body([x[0] + (x[1] - x[0]) * k / 11 for k in range(12)], half, ORANGE, ends=(True, True))
    h.layer(3.22, 9.0, ROOF)
    h.layer(0.9, 1.52, STONE)
    h.layer(1.52, 2.88, CREAM)
    h.layer(1.6, 2.8, DEEP)
    for a in windows:
        h.window(rect(a, a + 1.44, 1.9, 2.62, 0.1, 4), wide=0.03)
    h.door((door - 0.42, door + 0.42), (0.95, 2.84), out=HALF)
    h.window(rect(door - 0.2, door + 0.2, 1.86, 2.62, 0.08, 3), wide=0.025)
    for face in ("left", "right"):
        s = 1 if face == "left" else -1
        h.letter(
            sign,
            face,
            (door - 0.86, 2.22),
            0.42,
            WHITE,
            "gill",
            0.24 if sign == "2" else 0.14,
            0.005,
            False,
        )
        shield = [(-0.13, 0.17), (0.13, 0.17), (0.13, -0.05), (0.0, -0.2), (-0.13, -0.05)]
        h.lay("side", [(door + 0.8 + u, 2.3 + v) for u, v in shield], WHITE, s, 0.003)
        h.lay("side", [(door + 0.8 + u * 0.8, 2.3 + v * 0.8) for u, v in shield], ORANGE, s, 0.005)
        h.lay("side", rect(door + 0.74, door + 0.86, 2.24, 2.4), Paint((40, 70, 140)), s, 0.007)
    for way in (-1, 1):
        h.mark("front", rect(-2, 2, 0, 5), WELL, way)
    n = round((x[1] - x[0]) / 2.6)
    for k in range(1, n):
        u = x[0] + (x[1] - x[0]) * k / n
        h.seam("side", [(u, 0.9), (u, 1.55)], wide=0.01)
    return t, h


def along_the_roof(t: Train, x: tuple[float, float]) -> None:
    """The ribs of the roof and the line at high voltage from one power car to the other."""
    for k in range(9):
        y = -0.72 + 0.18 * k
        t.box(
            (x[0] + 0.05, x[1] - 0.05),
            (y - 0.04, y + 0.04),
            (HEIGHT - 0.06 - 0.09 * abs(y), HEIGHT + 0.03 - 0.07 * abs(y)),
            RIB,
        )
    n = round((x[1] - x[0]) / 1.9)
    spots = [(x[0] + (x[1] - x[0]) * (k + 0.5) / n, 1.02) for k in range(n)]
    insulators(t, spots, 3.24, 0.2, Paint((158, 76, 46), "gloss"))
    t.tube((x[0] + 0.02, 1.02, 3.47), (x[1] - 0.02, 1.02, 3.47), 0.025, IRON, 8)


def skirts(t: Train, a: float, b: float) -> None:
    with t.both_sides():
        t.sheet(
            "side",
            [(a, 0.9), (a + 0.24, 0.28), (b - 0.24, 0.28), (b, 0.9)],
            (1.26, 1.3),
            ORANGE.shaded(0.95),
            bevel=0.01,
        )
        with t.fine():
            for k in range(1, 6):
                u = a + (b - a) * k / 6
                t.box((u, u + 0.014), (1.3, 1.304), (0.34, 0.88), DARK)


def shared(t: Train, x: float, way: int, end: float, springs: bool) -> None:
    """A trailer's side of a joint at x: its half of the bogie, the corridor within the gap and, on one of the two, the springs that stand
    in the gap on the middle of the bogie."""
    half_bogie(
        t, x, way, 1.5, 0.46, GEAR.shaded(1.2), 0.86, 0.46, 0.36, 0.42, 0.98, 0.12, 0.15, air=False
    )
    joint(t, end, -way, 0.72, (1.0, 3.2), abs(end - x) - MEET, 3)
    with t.both_sides():
        t.box(
            sorted((x + way * MEET, x + way * 0.3)),
            (0.92, 1.38),
            (0.8, 1.28),
            GEAR.shaded(1.1),
            0.02,
        )
    if springs:
        for y in (-1.15, 1.15):
            coil(t, (x, y), 1.31, 2.05, 0.2, SPRING, 5)
            t.turned(
                (x, y, 2.05),
                (x, y, 9),
                [(0, 0.16), (0.02, 0.23), (0.09, 0.23), (0.1, 0.0)],
                GEAR,
                18,
            )


def end_trailer() -> Train:
    t, h = trailer((-10.62, 10.73), [-10.1 + 1.92 * k for k in range(7)], 4.86, "1")
    h.door((8.3, 9.9), (0.98, 2.84), leaves=2, handle=None)
    for face in ("left", "right"):
        h.letter("SNCF", face, (6.7, 1.72), 0.15, WHITE, "block", 0.55)
    h.close()
    along_the_roof(t, (-10.62, 10.73))
    t.box((-10.5, 10.6), (-1.1, 1.1), (0.5, 0.94), DARK)
    side = truck_frame((-1.5, 1.5), 0.82, 0.5, 0.36, 0.45)
    bogie(
        t,
        7.78,
        (-1.5, 1.5),
        0.46,
        side,
        GEAR.shaded(1.2),
        y=0.98,
        thick=0.12,
        box=0.15,
        coils=[(u, 0.42, 0.78, 0.11) for u in (-0.34, 0.0, 0.34)],
        cylinders=[(0.9, 0.84, 1), (-0.9, 0.84, -1)],
    )
    shared(t, -10.92, 1, -10.62, True)
    gangway(t, 10.73, 1, 0.6, (0.98, 3.2), RUBBER, 0.14, 2)
    skirts(t, -8.7, 5.6)
    return t


def middle_trailer() -> Train:
    t, h = trailer((-9.05, 9.05), [-8.4 + 1.9 * k for k in range(8)], 7.7, "2")
    h.close()
    along_the_roof(t, (-9.05, 9.05))
    t.box((-8.95, 8.95), (-1.1, 1.1), (0.5, 0.94), DARK)
    shared(t, -9.35, 1, -9.05, True)
    shared(t, 9.35, -1, 9.05, False)
    skirts(t, -7.1, 7.1)
    return t


def last_trailer() -> Train:
    t, h = trailer((-10.62, 10.73), [-10.1 + 1.92 * k for k in range(8)], 6.4, "2")
    h.close()
    along_the_roof(t, (-10.62, 10.73))
    t.box((-10.5, 10.6), (-1.1, 1.1), (0.5, 0.94), DARK)
    side = truck_frame((-1.5, 1.5), 0.82, 0.5, 0.36, 0.45)
    bogie(
        t,
        7.78,
        (-1.5, 1.5),
        0.46,
        side,
        GEAR.shaded(1.2),
        y=0.98,
        thick=0.12,
        box=0.15,
        coils=[(u, 0.42, 0.78, 0.11) for u in (-0.34, 0.0, 0.34)],
        cylinders=[(0.9, 0.84, 1), (-0.9, 0.84, -1)],
    )
    shared(t, -10.92, 1, -10.62, False)
    gangway(t, 10.73, 1, 0.6, (0.98, 3.2), RUBBER, 0.14, 2)
    skirts(t, -8.7, 5.6)
    return about_face(t)


save_all(
    {
        "eng_tgv": lambda: finish(power_car(), "quick" in REST),
        "unit_tgv_0": lambda: finish(end_trailer(), "quick" in REST),
        "unit_tgv_1": lambda: finish(middle_trailer(), "quick" in REST),
        "unit_tgv_2": lambda: finish(last_trailer(), "quick" in REST),
        "tail_tgv": lambda: finish(trailing(power_car()), "quick" in REST),
    }
)
