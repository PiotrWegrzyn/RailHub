"""Newag's Impuls from Nowy Sacz as Koleje Malopolskie run it, their 45WE-018: end cars of 21.57 m and middle ones of 15.75 m on bogies
they share. `eng_impuls` leads, `unit_impuls_0` is a middle car, three in each train, and `tail_impuls` the last one. After photographs
of it and of EN78-002: silver with a blue foot, yellow doors and a yellow line under the roof that runs down round the windscreen, and
stripes of many colours by the doors.
"""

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
    fan,
    finish,
    half_bogie,
    insulators,
    joint,
    louvre,
    save_all,
    section,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, Paint, Train, circle, rect, rounded

SILVER = Paint((206, 208, 208), "gloss")
FOOT = Paint((96, 110, 182), "gloss")
BLUE = Paint((52, 76, 178), "gloss")
YELLOW = Paint((246, 196, 40), "gloss")
ROOF = Paint((150, 154, 160))
BOX = Paint((84, 88, 94))
BAND = Paint((34, 37, 42), "gloss")
AMBER = Paint((255, 176, 40))
STRIPES = ((214, 52, 92), (112, 76, 168), (70, 146, 214), (134, 192, 76), (242, 156, 48))
HALF, LOW = 1.44, 0.5
END, MIDDLE = 10.79, 7.875
"""From the middle of an end car to its coupler and to the joint behind it, and from the middle of a middle car to its joints."""
BODY_GAP = 0.2


def shape() -> list[tuple[float, float]]:
    return section(HALF, LOW, 3.12, 3.86, 2.9, hip=1.38, low=0.95, lean=0.05, n=12)


def livery(h: Hull, x: tuple[float, float]) -> None:
    h.layer(3.46, 9.0, ROOF, x)
    h.layer(3.24, 3.46, YELLOW, x)
    h.layer(LOW, 0.86, FOOT, x)


def doorway(h: Hull, middle: float) -> None:
    h.mark("side", rect(middle - 0.7, middle + 0.7, LOW + 0.04, 3.3), YELLOW)
    h.door((middle - 0.66, middle + 0.66), (LOW + 0.05, 3.08), leaves=2, handle=None, wide=0.022)
    for a in (-0.46, 0.14):
        h.window(rect(middle + a, middle + a + 0.32, 1.42, 2.92, 0.08, 4), wide=0.028)


def stripes(h: Hull, x: float, way: int) -> None:
    """The region's colours in slanting stripes, from x on the way of the cab."""
    for k, (rgb, u, wide, lean) in enumerate(
        zip(
            STRIPES,
            (0.0, 0.3, 0.58, 1.12, 1.5),
            (0.26, 0.24, 0.3, 0.2, 0.18),
            (0.1, -0.05, 0.08, -0.06, 0.09),
            strict=True,
        )
    ):
        low, high = 0.88, 3.2 - 0.22 * (k % 2)
        h.mark(
            "side",
            [
                (x + way * (u + lean), low),
                (x + way * (u + wide + lean), low),
                (x + way * (u + wide), high),
                (x + way * u, high),
            ],
            Paint(rgb, "gloss"),
        )


def band(h: Hull, a: float, b: float, panes: list[tuple[float, float, float]]) -> None:
    """Windows in one dark band, each from a height of its own."""
    h.mark("side", rect(a, b, 1.62, 2.94, 0.06, 3), BAND)
    for u, v, low in panes:
        h.window(rect(u, v, low, 2.86, 0.07, 3), frame=BAND, wide=0.035)
        h.lay("side", rect(u, v, 2.5, 2.53), BAND, 0, 0.003)


def cab(t: Train, h: Hull) -> None:
    x0 = 6.5
    line = through(
        [
            (LOW, 10.2),
            (0.8, 10.36),
            (1.2, 10.42),
            (1.55, 10.3),
            (1.78, 10.12),
            (2.2, 9.74),
            (2.7, 9.26),
            (3.2, 8.72),
            (3.45, 8.34),
            (3.65, 7.86),
            (3.8, 7.2),
            (3.86, x0),
        ],
        4,
    )
    h.nose(
        x0,
        shape(),
        line,
        SILVER,
        lambda z: 2.75 + 0.35 * max(0.0, min(1.0, (z - 1.6) / 1.0)),
        34,
        0.06,
    )
    h.layer(3.46, 9.0, ROOF, (5.5, 7.4))
    yellow = [
        (5.5, 3.46), (5.5, 3.24), (6.3, 3.14), (7.0, 2.92), (7.7, 2.44), (8.3, 2.02), (8.8, 1.8), (9.6, 1.62), (10.6, 1.5), (10.6, 2.4), (9.0, 3.3), (8.0, 3.9), (7.0, 3.9), (6.4, 3.6),
    ]  # fmt: skip
    h.mark("side", yellow, YELLOW)
    h.layer(3.3, 9.0, YELLOW, (7.0, 8.7))
    h.layer(3.66, 9.0, ROOF.shaded(1.15), (6.4, 8.3))
    h.mark(
        "side",
        [
            (4.2, 0.86),
            (5.6, 0.9),
            (6.6, 1.0),
            (7.6, 1.14),
            (8.6, 1.3),
            (9.4, 1.38),
            (10.6, 1.4),
            (10.6, 0.3),
            (4.2, 0.3),
        ],
        BLUE,
    )
    h.mark("front", rect(-1.17, 1.17, 0.3, 1.38), BLUE, 1)
    h.mark("front", rect(-1.17, 1.17, 1.38, 1.44), SILVER, 1)
    h.mark(
        "front",
        rounded(
            [(-1.0, 1.44), (1.0, 1.44), (1.12, 1.9), (1.0, 2.0), (-1.0, 2.0), (-1.12, 1.9)], 0.05, 3
        ),
        YELLOW,
        1,
    )
    plate = rounded(
        [
            (-0.62, 1.5),
            (0.62, 1.5),
            (0.94, 2.0),
            (1.1, 2.7),
            (1.0, 3.36),
            (0.86, 3.6),
            (-0.86, 3.6),
            (-1.0, 3.36),
            (-1.1, 2.7),
            (-0.94, 2.0),
        ],
        0.08,
        3,
    )
    h.mark("front", plate, BAND, 1)
    h.window(
        rounded(
            [(-0.8, 1.92), (0.8, 1.92), (1.0, 2.66), (0.92, 3.2), (-0.92, 3.2), (-1.0, 2.66)],
            0.08,
            4,
        ),
        1,
        "front",
        frame=None,
        sink=0.012,
    )
    h.letter("KRYNICA", "front", (0, 3.36), 0.13, AMBER, "narrow", 0.92, 0.01)
    h.mark(
        "front",
        rounded([(-0.34, 3.64), (0.34, 3.64), (0.26, 3.78), (-0.26, 3.78)], 0.03, 3),
        BAND,
        1,
    )
    h.mark("front", circle(0, 3.7, 0.05, 12), LENS, 1)
    h.letter("45WE-018", "front", (0, 1.7), 0.12, Paint((236, 238, 238)), "gill", 0.62)
    for s in (-1, 1):
        cluster = rounded(
            [
                (s * 0.76, 1.46),
                (s * 1.04, 1.5),
                (s * 1.4, 1.92),
                (s * 1.34, 2.02),
                (s * 0.92, 1.76),
            ],
            0.04,
            3,
        )
        h.mark("front", cluster, BAND, 1, 0.01)
        for u, v, r, lens in (
            (0.93, 1.6, 0.075, LENS),
            (1.1, 1.75, 0.055, Paint((190, 26, 24), "glass")),
        ):
            h.mark("front", circle(s * u, v, r + 0.014, 14), CHROME, 1)
            h.mark("front", circle(s * u, v, r, 14), lens, 1)
    wiper(t, (10.02, -0.15, 1.9), (9.6, 0.42, 2.36), (0.8, 0, 0.6))
    window = [(5.2, 2.02), (8.05, 1.94), (7.8, 2.28), (7.2, 2.72), (6.5, 2.96), (5.05, 3.02)]
    h.mark("side", rounded(window, 0.06, 3), BAND)
    h.window(
        rounded([(5.42, 2.12), (6.36, 2.1), (6.36, 2.88), (5.32, 2.92)], 0.05, 3),
        frame=None,
        sink=0.012,
    )
    h.window(
        rounded([(6.46, 2.1), (7.76, 2.05), (7.5, 2.32), (7.1, 2.62), (6.46, 2.86)], 0.05, 3),
        frame=None,
        sink=0.012,
    )
    h.seam("side", [(5.62, 0.9), (5.62, 3.24)], wide=0.014)
    h.mark(
        "front",
        rounded([(-0.72, LOW), (0.72, LOW), (0.8, 1.28), (-0.8, 1.28)], 0.06, 3),
        DARK,
        1,
        0.16,
    )
    for s in (-1, 1):
        h.lay(
            "side",
            [(7.0, 1.5), (7.3, 1.72), (7.7, 1.74), (8.0, 1.6), (7.7, 1.66), (7.35, 1.63)],
            RUBBER,
            s,
            0.003,
        )
    with t.both_sides():
        t.box((6.0, 6.16), (1.42, 1.66), (2.9, 3.06), RUBBER, 0.03)


def end_car() -> Train:
    t = Train()
    h = Hull(t)
    back = BODY_GAP - END
    h.body([back + (6.5 - back) * k / 10 for k in range(11)], shape(), SILVER, ends=(True, False))
    livery(h, (-99, 5.5))
    cab(t, h)
    stripes(h, -5.28, 1)
    doorway(h, -6.07)
    band(
        h,
        -5.1,
        3.36,
        [
            (-4.93, -3.63, 1.72),
            (-3.27, -1.93, 1.72),
            (-1.5, -0.2, 1.72),
            (0.24, 1.48, 1.72),
            (1.92, 3.16, 1.72),
        ],
    )
    band(h, -10.44, -7.06, [(-8.64, -7.24, 1.72), (-10.26, -8.9, 1.72)])
    for face in ("left", "right"):
        h.letter("MALOPOLSKA", face, (4.22, 2.2), 0.23, RUBBER, "gill", 1.4, 0.004, False)
        s = 1 if face == "left" else -1
        for k, rgb in enumerate((STRIPES[0], STRIPES[1], STRIPES[2], STRIPES[3])):
            a = 4.02 + 0.1 * k
            h.lay(
                "side",
                [
                    (a, 2.5),
                    (a + 0.08, 2.5),
                    (a + 0.12, 2.86 + 0.05 * k),
                    (a + 0.05, 2.86 + 0.05 * k),
                ],
                Paint(rgb),
                s,
                0.003,
            )
    h.mark("front", rect(-2, 2, 0, 5), BOX, -1)
    h.mark("side", rect(3.3, 6.6, LOW - 0.1, 0.98), None)
    h.mark("side", rect(back - 0.1, back + 1.66, LOW - 0.1, 0.98), None)
    for x in (-7.0, -5.2, 3.5):
        h.seam("side", [(x, LOW), (x, 3.24)], wide=0.01, paint=SILVER.shaded(0.6))
    h.close()
    t.box((back + 0.05, 8.6), (-1.15, 1.15), (0.4, 1.02), DARK)
    side = truck_frame((-1.35, 1.35), 0.82, 0.5, 0.34, 0.36)
    bogie(
        t,
        4.96,
        (-1.35, 1.35),
        0.42,
        side,
        GEAR.shaded(1.3),
        y=1.0,
        thick=0.11,
        box=0.14,
        coils=[(u, 0.4, 0.76, 0.13) for u in (-0.28, 0.28)],
    )
    half_bogie(t, -END, 1, 1.35, 0.39, GEAR.shaded(1.3))
    joint(t, back, -1, 1.24, (0.6, 3.56), BODY_GAP - MEET)
    t.box((9.7, 10.5), (-0.1, 0.1), (0.82, 1.0), IRON, 0.02)
    t.box((10.36, END), (-0.24, 0.24), (0.72, 1.12), GEAR.shaded(1.3), 0.06)
    plough = Hull(t)
    plough.grid(
        [
            [
                (8.2, -1.2, z),
                (9.4 + r, -0.86, z),
                (9.8 + r, 0, z),
                (9.4 + r, 0.86, z),
                (8.2, 1.2, z),
            ]
            for z, r in ((0.16, 0.0), (LOW + 0.04, 0.12))
        ],
        Paint((120, 124, 130)),
        (8, 0, 0.4),
    )
    plough.close()
    gear_on_roof(t, [(1.6, 5.4), (-3.0, 0.6)])
    arm_pan(t, -8.3, 3.84, 1.55, 1, Paint((60, 60, 66), "iron"), 1.45, 0.88)
    insulators(
        t, [(-5.6, -0.4), (-5.6, 0.4), (-4.2, 0.4)], 3.84, 0.26, Paint((150, 82, 54), "gloss")
    )
    return t


def gear_on_roof(t: Train, spans: list[tuple[float, float]]) -> None:
    """The machines that stand on the roof, each behind a low grey side."""
    for a, b in spans:
        rows = []
        for x, k in ((a - 0.3, 0.2), (a, 1.0), (b, 1.0), (b + 0.3, 0.2)):
            rows.append(
                [
                    (x, y, 3.68 + (z - 3.68) * k)
                    for y, z in (
                        (-1.02, 3.6),
                        (-0.92, 4.02),
                        (-0.8, 4.12),
                        (0.8, 4.12),
                        (0.92, 4.02),
                        (1.02, 3.6),
                    )
                ]
            )
        t.loft(rows, BOX)
        fan(t, a + 0.9, 0, 4.11, 0.42, BOX.shaded(1.3), 0.06, 6, 3)
        for x in (a + 1.7, a + 2.6):
            louvre(
                t,
                "top",
                4.124,
                (x, x + 0.7),
                (-0.62, 0.62),
                BOX.shaded(1.4),
                7,
                upright=True,
                share=0.6,
                deep=0.02,
            )


def middle_car() -> Train:
    t = Train()
    h = Hull(t)
    end = MIDDLE - BODY_GAP
    h.body([-end + 2 * end * k / 8 for k in range(9)], shape(), SILVER, ends=(True, True))
    livery(h, (-99, 99))
    stripes(h, -2.36, 1)
    for s in (-1, 1):
        doorway(h, s * 3.15)
    band(h, -2.22, 2.22, [(-2.02, -0.14, 1.72), (0.14, 2.02, 1.72)])
    for s in (-1, 1):
        a, b = sorted((s * 4.1, s * 7.5))
        band(
            h, a, b, [(*sorted((s * 4.32, s * 5.72)), 1.72), (*sorted((s * 5.95, s * 7.32)), 1.72)]
        )
        h.mark("front", rect(-2, 2, 0, 5), BOX, s)
        h.mark("side", rect(*sorted((s * (end - 1.66), s * (end + 0.1))), LOW - 0.1, 0.98), None)
        h.seam("side", [(s * 4.0, LOW), (s * 4.0, 3.24)], wide=0.01, paint=SILVER.shaded(0.6))
    h.close()
    t.box((-end + 0.05, end - 0.05), (-1.15, 1.15), (0.4, 1.02), DARK)
    for s in (-1, 1):
        half_bogie(t, -s * MIDDLE, s, 1.35, 0.39, GEAR.shaded(1.3))
        joint(t, s * end, s, 1.24, (0.6, 3.56), BODY_GAP - MEET)
    gear_on_roof(t, [(1.2, 4.6), (-4.6, -1.2)])
    return t


save_all(
    {
        "eng_impuls": lambda: finish(end_car(), "quick" in REST),
        "unit_impuls_0": lambda: finish(middle_car(), "quick" in REST),
        "tail_impuls": lambda: finish(trailing(end_car()), "quick" in REST),
    }
)
