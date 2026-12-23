"""Alstom's Coradia LINT 41 of 1999 as Arriva runs it in Jutland: two cars on three bogies, 41.81 m. `eng_lint` leads and `tail_lint`
follows it; `unit_lint_0` is a middle car for longer trains. After photographs of AR 2048 and 1025 at Tonder: turquoise, paler under the
roof, a thin yellow line, and the windscreen in a broad cream frame.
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
    bogie,
    fan,
    finish,
    half_bogie,
    joint,
    louvre,
    save_all,
    section,
    stack,
    through,
    trailing,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, WHITE, Paint, Train, circle, rect, rounded

TURQUOISE = Paint((34, 142, 162), "gloss")
PALE = Paint((142, 210, 222), "gloss")
CREAM = Paint((246, 240, 218), "gloss")
ROOF = Paint((128, 134, 140))
CASE = Paint((146, 152, 158))
YELLOW = Paint((246, 206, 60))
AMBER = Paint((255, 150, 40))
HALF, LOW = 1.375, 0.5
END, MIDDLE = 10.452, 8.45
"""From the middle of an end car to its coupler and to the joint behind it, and from the middle of a middle car to its joints."""
BODY_GAP = 0.2


def shape() -> list[tuple[float, float]]:
    return section(HALF, LOW, 3.02, 3.72, 2.6, hip=1.29, low=1.0, lean=0.05, n=12)


def livery(h: Hull, x: tuple[float, float]) -> None:
    h.layer(3.4, 9.0, ROOF, x)
    h.layer(2.96, 3.4, PALE, x)
    h.layer(1.06, 1.11, YELLOW, x)


def doorway(h: Hull, middle: float) -> None:
    h.mark(
        "side",
        rect(middle - 0.72, middle + 0.72, LOW + 0.04, 2.92, 0.04, 3),
        PALE.towards(TURQUOISE, 0.4),
    )
    h.door((middle - 0.68, middle + 0.68), (LOW + 0.05, 2.88), leaves=2, handle=None, wide=0.022)
    for a in (-0.5, 0.14):
        h.window(rect(middle + a, middle + a + 0.36, 0.98, 2.76, 0.08, 4), wide=0.03)


def panes(h: Hull, windows: list[tuple[float, float, float]]) -> None:
    for a, b, low in windows:
        h.window(rect(a, b, low, 2.8, 0.07, 4), wide=0.035)


def cab(t: Train, h: Hull) -> None:
    x0 = 6.7
    line = through(
        [
            (LOW, 9.9),
            (0.9, 10.2),
            (1.2, 10.24),
            (1.5, 10.2),
            (1.78, 10.08),
            (2.3, 9.76),
            (2.8, 9.38),
            (3.15, 9.04),
            (3.4, 8.66),
            (3.56, 8.2),
            (3.67, 7.5),
            (3.72, x0),
        ],
        4,
    )
    h.nose(x0, shape(), line, TURQUOISE, 3.0, 34, 0.06)
    livery(h, (-99, 7.0))
    h.layer(3.4, 9.0, ROOF, (6.6, 99))
    frame = [
        (6.9, 3.5),
        (7.5, 3.3),
        (8.1, 2.84),
        (8.65, 2.1),
        (8.95, 1.6),
        (9.2, 1.3),
        (10.6, 1.3),
        (10.6, 2.2),
        (9.7, 3.0),
        (8.9, 3.6),
        (7.4, 3.62),
    ]
    h.mark("side", rect(6.95, 10.5, 2.9, 3.5), TURQUOISE)
    h.mark("side", frame, CREAM)
    h.mark(
        "front",
        rounded(
            [(-1.24, 1.3), (1.24, 1.3), (1.34, 2.4), (1.14, 3.44), (-1.14, 3.44), (-1.34, 2.4)],
            0.06,
            3,
        ),
        CREAM,
        1,
    )
    h.mark("front", [(-0.92, 3.28), (0.92, 3.28), (1.0, 4.0), (-1.0, 4.0)], ROOF, 1)
    h.window(
        rounded(
            [(-0.98, 1.72), (0.98, 1.72), (1.06, 2.5), (0.94, 3.3), (-0.94, 3.3), (-1.06, 2.5)],
            0.12,
            4,
        ),
        1,
        "front",
        wide=0.045,
    )
    h.mark("front", rect(-0.72, 0.72, 1.78, 2.02, 0.03, 2), RUBBER, 1, 0.01)
    h.letter("STRUER", "front", (0, 1.9), 0.14, AMBER, "narrow", 0.86, 0.016)
    h.mark("front", circle(0, 1.52, 0.14, 24), TURQUOISE.towards(CREAM, 0.3), 1)
    h.mark("front", circle(0, 1.52, 0.1, 24), CREAM, 1)
    for s in (-1, 1):
        for u, v, r, lens in (
            (0.96, 1.42, 0.065, LENS),
            (0.92, 1.6, 0.06, Paint((190, 26, 24), "glass")),
        ):
            h.mark("front", circle(s * u, v, r + 0.014, 14), CHROME, 1)
            h.mark("front", circle(s * u, v, r, 14), lens, 1)
    h.mark(
        "front",
        rounded([(-0.94, LOW + 0.02), (0.94, LOW + 0.02), (1.02, 1.2), (-1.02, 1.2)], 0.06, 3),
        DARK,
        1,
        0.18,
    )
    wiper(t, (9.0, 0.1, 3.3), (9.6, -0.1, 2.46), (0.8, 0, 0.4))
    h.window(
        rounded(
            [(6.86, 1.66), (8.7, 1.62), (8.36, 2.16), (7.86, 2.62), (7.3, 2.84), (6.86, 2.86)],
            0.06,
            4,
        ),
        wide=0.035,
    )
    for face in ("left", "right"):
        h.letter("ARRIVA", face, (5.72, 1.3), 0.26, WHITE, "gill", 1.15, 0.004, False)
    h.seam("side", circle(7.6, 1.36, 0.17, 20), wide=0.02, paint=PALE, closed=True)


def boxes(t: Train, spans: list[tuple[float, float]]) -> None:
    """The air conditioning and the engines' coolers on the roof, in long rounded cases."""
    for a, b in spans:
        rows = []
        for x, k in (
            (a - 0.25, 0.1),
            (a, 0.75),
            (a + 0.25, 1.0),
            (b - 0.25, 1.0),
            (b, 0.75),
            (b + 0.25, 0.1),
        ):
            rows.append(
                [
                    (x, y, 3.56 + (z - 3.56) * k)
                    for y, z in (
                        (-1.0, 3.46),
                        (-0.92, 3.96),
                        (-0.74, 4.12),
                        (0.74, 4.12),
                        (0.92, 3.96),
                        (1.0, 3.46),
                    )
                ]
            )
        t.loft(rows, CASE)
        for x in (a + 0.8, b - 0.8):
            fan(t, x, 0, 4.11, 0.36, CASE.shaded(0.8), 0.06, 6, 3)
        for s, face in ((1, "left"), (-1, "right")):
            for k in range(round((b - a) / 0.75) - 1):
                x = a + 0.45 + k * 0.75
                louvre(
                    t,
                    face,
                    s * 0.965,
                    (x, x + 0.42),
                    (3.64, 3.84),
                    CASE,
                    4,
                    upright=True,
                    share=0.3,
                    deep=0.012,
                )


def end_car() -> Train:
    t = Train()
    h = Hull(t)
    back = BODY_GAP - END
    h.body(
        [back + (6.7 - back) * k / 10 for k in range(11)], shape(), TURQUOISE, ends=(True, False)
    )
    cab(t, h)
    doorway(h, -0.7)
    panes(
        h,
        [
            (-9.9, -8.3, 1.58),
            (-7.62, -5.96, 1.28),
            (-5.7, -4.04, 1.28),
            (-3.78, -2.12, 1.28),
            (0.72, 2.16, 1.58),
            (2.42, 4.16, 1.58),
            (4.42, 6.16, 1.58),
        ],
    )
    h.mark("front", rect(-2, 2, 0, 5), ROOF, -1)
    h.mark("side", rect(4.78, 8.02, LOW - 0.1, 0.98), None)
    h.mark("side", rect(back - 0.1, back + 1.4, LOW - 0.1, 0.98), None)
    for x in (-8.0, -1.76, 0.5, 6.5):
        h.seam("side", [(x, LOW), (x, 3.2)], wide=0.01, paint=TURQUOISE.shaded(0.6))
    h.close()
    t.box((back + 0.05, 8.9), (-1.1, 1.1), (0.4, 1.02), DARK)
    side = truck_frame((-0.95, 0.95), 0.8, 0.48, 0.32, 0.4)
    bogie(
        t,
        6.4,
        (-0.95, 0.95),
        0.385,
        side,
        GEAR.shaded(1.3),
        y=0.98,
        thick=0.1,
        box=0.13,
        coils=[(u, 0.4, 0.74, 0.12) for u in (-0.26, 0.26)],
    )
    half_bogie(t, -END, 1, 0.95, 0.385, GEAR.shaded(1.3), 0.8, 0.48, 0.32, 0.4, 0.98, 0.1)
    joint(t, back, -1, 1.18, (0.6, 3.46), BODY_GAP - MEET)
    t.box((9.5, 10.2), (-0.09, 0.09), (0.78, 0.94), IRON, 0.02)
    t.box((10.12, END), (-0.2, 0.2), (0.7, 1.04), GEAR.shaded(1.5), 0.05)
    plough = Hull(t)
    plough.grid(
        [
            [
                (8.0, -1.15, z),
                (9.2 + r, -0.8, z),
                (9.55 + r, 0, z),
                (9.2 + r, 0.8, z),
                (8.0, 1.15, z),
            ]
            for z, r in ((0.16, 0.0), (LOW + 0.04, 0.12))
        ],
        GEAR,
        (8, 0, 0.4),
    )
    plough.close()
    boxes(t, [(1.7, 6.2), (-5.4, -1.2)])
    exhausts(t, 0.4)
    return t


def exhausts(t: Train, x: float) -> None:
    for y in (-0.3, 0.3):
        stack(t, x, y, 3.66, 0.3, 0.1, IRON)
    t.box((x - 0.4, x + 0.4), (-0.5, 0.5), (3.66, 3.8), GEAR.shaded(1.2), 0.02)


def middle_car() -> Train:
    t = Train()
    h = Hull(t)
    end = MIDDLE - BODY_GAP
    h.body([-end + 2 * end * k / 8 for k in range(9)], shape(), TURQUOISE, ends=(True, True))
    livery(h, (-99, 99))
    for s in (-1, 1):
        doorway(h, s * 3.3)
        panes(h, [(*sorted((s * 4.36, s * 5.96)), 1.28), (*sorted((s * 6.3, s * 7.9)), 1.58)])
        h.mark("front", rect(-2, 2, 0, 5), ROOF, s)
        h.mark("side", rect(*sorted((s * (end - 1.4), s * (end + 0.1))), LOW - 0.1, 0.98), None)
        h.seam("side", [(s * 6.13, LOW), (s * 6.13, 3.2)], wide=0.01, paint=TURQUOISE.shaded(0.6))
    panes(h, [(-2.24, -0.84, 1.28), (-0.7, 0.7, 1.28), (0.84, 2.24, 1.28)])
    h.close()
    t.box((-end + 0.05, end - 0.05), (-1.1, 1.1), (0.4, 1.02), DARK)
    for s in (-1, 1):
        half_bogie(
            t, -s * MIDDLE, s, 0.95, 0.385, GEAR.shaded(1.3), 0.8, 0.48, 0.32, 0.4, 0.98, 0.1
        )
        joint(t, s * end, s, 1.18, (0.6, 3.46), BODY_GAP - MEET)
    boxes(t, [(1.2, 5.2), (-5.2, -1.2)])
    exhausts(t, 0.0)
    return t


save_all(
    {
        "eng_lint": lambda: finish(end_car(), "quick" in REST),
        "unit_lint_0": lambda: finish(middle_car(), "quick" in REST),
        "tail_lint": lambda: finish(trailing(end_car()), "quick" in REST),
    }
)
