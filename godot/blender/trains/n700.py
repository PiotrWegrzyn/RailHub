"""The N700, the Shinkansen of 2007 of the Tokaido and Sanyo lines: `eng_n700` of 27.35 m leads, `unit_n700_0` is a middle car of 25 m and
`tail_n700` the last one. After the old game's `N700` and photographs of set Z13: white
over a grey belly, a broad blue stripe drawn out to a point on its long bill. The pink 500 series there is for later.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    BELLOWS,
    DARK,
    GEAR,
    LENS,
    Hull,
    arm_pan,
    bogie,
    finish,
    gangway,
    insulators,
    save_all,
    section,
    through,
    trailing,
    truck_frame,
)  # fmt: skip
from train_kit import REST, Paint, Train, rect, rounded

WHITE = Paint((246, 248, 248), "gloss")
BELLY = Paint((168, 173, 179))
BLUE = Paint((30, 76, 176), "gloss")
SCREEN = Paint((36, 42, 52), "glass")
SHIELD = Paint((226, 228, 226))
HALF, LOW, BACK = 1.68, 0.3, -13.45

WIDE = through(
    [
        (2.5, HALF),
        (6.0, HALF),
        (8.0, 1.66),
        (10.0, 1.58),
        (11.4, 1.44),
        (12.4, 1.2),
        (13.1, 0.86),
        (13.45, 0.52),
        (13.62, 0.2),
    ]
)
HIGH = through(
    [
        (2.5, 3.6),
        (3.6, 3.58),
        (4.8, 3.36),
        (6.0, 2.98),
        (7.4, 2.64),
        (9.0, 2.36),
        (10.6, 2.12),
        (12.0, 1.84),
        (12.9, 1.55),
        (13.4, 1.26),
        (13.62, 0.98),
    ]
)
FOOT = through([(2.5, LOW), (11.5, LOW), (12.6, 0.36), (13.3, 0.5), (13.62, 0.72)])


def slice_at(x: float) -> list[tuple[float, float]]:
    """Half the bill's section at a place along it."""
    if x <= 2.5:
        return section(HALF, LOW, 2.7, 3.6, 2.5, hip=1.5, low=0.95, lean=0.05, n=12)
    w, top, foot = WIDE(x), HIGH(x), FOOT(x)
    share = min(1.0, (x - 2.5) / 4.0)
    eave = 2.7 + (foot + (top - foot) * 0.42 - 2.7) * share
    return section(
        w,
        foot,
        eave,
        top,
        2.5 - 0.25 * share,
        hip=w * 0.9,
        low=foot + (eave - foot) * 0.4,
        lean=0.05 * (1 - share),
        n=12,
    )


def shell(t: Train) -> None:
    h = Hull(t)
    h.body(
        [BACK + (2.5 - BACK) * k / 8 for k in range(9)]
        + [2.5 + 11.12 * (1 - (1 - k / 26) ** 1.35) for k in range(1, 27)],
        slice_at,
        WHITE,
        ends=(True, True),
    )
    h.part = 1
    broad = through(
        [(3.0, 1.2), (4.5, 1.16), (6.0, 1.08), (7.2, 0.94), (8.2, 0.72), (9.0, 0.44), (9.5, 0.12)]
    )
    tall = through(
        [
            (3.0, 3.6),
            (4.4, 3.62),
            (5.6, 3.6),
            (6.4, 3.48),
            (7.3, 3.18),
            (8.2, 2.84),
            (9.0, 2.52),
            (9.5, 2.3),
        ]
    )
    h.body(
        [3.0 + 6.5 * k / 18 for k in range(19)],
        lambda x: section(broad(x), 1.9, 1.9 + (tall(x) - 1.9) * 0.3, tall(x), 2.3, n=12),
        WHITE,
    )
    h.part = 0
    h.layer(LOW - 0.1, 0.94, BELLY)
    h.mark(
        "side", [(BACK - 0.1, 1.7), (3.4, 1.7), (6.6, 1.98), (3.4, 2.06), (BACK - 0.1, 2.06)], BLUE
    )
    h.mark("side", [(BACK - 0.1, 1.5), (0.6, 1.5), (2.4, 1.6), (BACK - 0.1, 1.6)], BLUE)
    h.mark(
        "top",
        rounded(
            [
                (6.35, -1.0),
                (7.4, -0.86),
                (8.35, -0.5),
                (8.5, 0),
                (8.35, 0.5),
                (7.4, 0.86),
                (6.35, 1.0),
            ],
            0.12,
            3,
        ),
        SCREEN,
        only=1,
    )
    h.mark(
        "side",
        rounded(
            [(5.7, 2.86), (7.9, 2.72), (8.5, 2.9), (7.3, 3.4), (6.3, 3.5), (5.7, 3.38)], 0.1, 3
        ),
        SCREEN,
        only=1,
    )
    h.seam("top", [(6.4, 0), (8.45, 0)], wide=0.03, paint=WHITE.shaded(0.9))
    for k in range(11):
        a = -9.15 + 0.961 * k
        h.window(rect(a, a + 0.37, 2.2, 2.77, 0.11, 4), wide=0.025)
    for a, b, c in ((-10.98, -10.1, -10.66), (1.3, 2.12, 1.58), (2.26, 2.7, 2.38)):
        h.door((a, b), (1.02, 3.05), out=HALF, handle=None)
        h.window(rect(c, c + (0.26 if c < 2 else 0.19), 2.19, 2.8, 0.08, 3), wide=0.02)
    for s in (-1, 1):
        lamp = [(11.35, s * 0.62), (12.05, s * 0.52), (11.95, s * 0.92), (11.45, s * 1.02)]
        h.mark("top", rounded(lamp, 0.05, 2), BELLY.shaded(0.8))
        h.mark(
            "top",
            rounded(
                [(11.45, s * 0.67), (11.95, s * 0.6), (11.88, s * 0.86), (11.5, s * 0.95)], 0.05, 2
            ),
            LENS,
        )
    h.seam(
        "top",
        [(12.2, -1.2), (12.45, -0.5), (12.5, 0), (12.45, 0.5), (12.2, 1.2)],
        wide=0.014,
        paint=WHITE.shaded(0.55),
    )
    for face in ("left", "right"):
        h.letter("N700", face, (-12.05, 2.48), 0.42, BLUE, "gill", 1.35, 0.004, False)
    for k in range(9):
        x = -12.6 + 1.9 * k
        h.seam("side", [(x, LOW), (x, 0.94)], wide=0.014)
    for x in (-10.2, -5.0, 0.2):
        h.seam("top", [(x, -1.5), (x, 1.5)], wide=0.012, paint=WHITE.shaded(0.6))
    h.mark("front", rect(-0.7, 0.7, 0.95, 3.1), BELLOWS, -1, 0.1)
    h.close()


def roof(t: Train) -> None:
    for s in (-1, 1):
        t.sheet(
            "side",
            [(-12.0, 3.4), (-11.4, 4.04), (-7.6, 4.04), (-6.9, 3.4)],
            sorted((s * 0.98, s * 1.08)),
            SHIELD,
            bevel=0.02,
        )
    t.box((-11.6, -7.3), (-0.95, 0.95), (3.5, 3.66), SHIELD.shaded(0.9), 0.03)
    arm_pan(t, -9.7, 3.66, 1.3, 1, Paint((106, 108, 116), "iron"), 1.3, 0.9)
    insulators(t, [(-7.9, -0.5), (-7.9, 0.5)], 3.66, 0.26, SHIELD)


def under(t: Train) -> None:
    t.box((BACK + 0.1, 10.8), (-1.2, 1.2), (0.34, 0.9), DARK)
    side = truck_frame((-1.25, 1.25), 0.86, 0.52, 0.34, 0.36)
    for x in (8.4, -9.25):
        bogie(t, x, (-1.25, 1.25), 0.43, side, GEAR.shaded(1.2), y=0.98, thick=0.1, box=0.14)
    gangway(t, BACK, -1, 1.45, (0.5, 3.4), Paint((204, 199, 186)), 0.36, 2)


def leading_car() -> Train:
    t = Train()
    shell(t)
    roof(t)
    under(t)
    return t


def middle_car() -> Train:
    t = Train()
    h = Hull(t)
    end = 12.09
    h.body([-end + 2 * end * k / 12 for k in range(13)], slice_at(0.0), WHITE, ends=(True, True))
    h.layer(LOW - 0.1, 0.94, BELLY)
    h.mark("side", rect(-end - 0.1, end + 0.1, 1.7, 2.06), BLUE)
    h.mark("side", rect(-end - 0.1, end + 0.1, 1.5, 1.6), BLUE)
    for k in range(18):
        a = -9.7 + 1.04 * k
        h.window(rect(a, a + 0.37, 2.2, 2.77, 0.11, 4), wide=0.025)
    for a, b in ((-11.3, -10.46), (9.0, 9.84)):
        h.door((a, b), (1.02, 3.05), out=HALF, handle=None)
        h.window(rect(a + 0.29, b - 0.29, 2.19, 2.8, 0.08, 3), wide=0.02)
    for face in ("left", "right"):
        h.letter("N700", face, (10.95, 2.48), 0.42, BLUE, "gill", 1.35, 0.004, False)
    for k in range(13):
        x = -11.4 + 1.9 * k
        h.seam("side", [(x, LOW), (x, 0.94)], wide=0.014)
    for x in (-8.0, -2.7, 2.7, 8.0):
        h.seam("top", [(x, -1.5), (x, 1.5)], wide=0.012, paint=WHITE.shaded(0.6))
    for s in (-1, 1):
        h.mark("front", rect(-0.7, 0.7, 0.95, 3.1), BELLOWS, s, 0.1)
        for x in (-4.9, -3.0, 1.4, 3.4):
            h.lay(
                "side",
                [(x, 0.48), (x + 0.62, 0.48), (x + 0.5, 0.86), (x - 0.12, 0.86)],
                DARK,
                s,
                0.003,
            )
            for k in range(1, 6):
                u = x + 0.1 * k
                h.lay(
                    "side",
                    [(u, 0.48), (u + 0.05, 0.48), (u - 0.07, 0.86), (u - 0.12, 0.86)],
                    BELLY.shaded(0.8),
                    s,
                    0.006,
                )
    h.close()
    t.box((-end + 0.1, end - 0.1), (-1.2, 1.2), (0.34, 0.9), DARK)
    side = truck_frame((-1.25, 1.25), 0.86, 0.52, 0.34, 0.36)
    for x in (8.75, -8.75):
        bogie(t, x, (-1.25, 1.25), 0.43, side, GEAR.shaded(1.2), y=0.98, thick=0.1, box=0.14)
    for s in (-1, 1):
        gangway(t, s * end, s, 1.45, (0.5, 3.4), Paint((204, 199, 186)), 0.36, 2)
    return t


save_all(
    {
        "eng_n700": lambda: finish(leading_car(), "quick" in REST),
        "unit_n700_0": lambda: finish(middle_car(), "quick" in REST),
        "tail_n700": lambda: finish(trailing(leading_car()), "quick" in REST),
    }
)
