"""The Transrapid 08 of Shanghai's line to Pudong Airport of 2004, 3.7 m wide: an end section (`eng_transrapid`, 26.6 m), middle ones
(`unit_transrapid_0`, 24.8 m) and an end section again (`tail_transrapid`). It hangs 0.82 m down round its guideway. After the old game's
`Transrapid`: white over dark skirts that hang down round the guideway's edges, a navy screen, a blue and an orange stripe, SMT.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    BELLOWS,
    CHROME,
    DARK,
    GEAR,
    Hull,
    finish,
    gangway,
    save_all,
    section,
    strip,
    through,
    trailing,
)  # fmt: skip
from train_kit import REST, Paint, Train, circle, rect, rounded

WHITE = Paint((244, 246, 246), "gloss")
SKIRT = Paint((84, 92, 98))
BLUE = Paint((24, 114, 160), "gloss")
ORANGE = Paint((250, 112, 46), "gloss")
NAVY = Paint((36, 44, 76), "glass")
BAND = Paint((40, 46, 58), "glass")
PANE = Paint((74, 84, 98), "glass")
SKY = Paint((184, 216, 226))
PEACH = Paint((246, 206, 180))
HALF, LOW, BACK = 1.84, -0.82, -13.0


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 2.5, 3.66, 2.25, hip=1.72, low=0.1, n=14)
    x0 = 7.0
    h.body([BACK + (x0 - BACK) * k / 12 for k in range(13)], half, WHITE, ends=(True, False))
    line = through(
        [
            (LOW, 12.7),
            (-0.2, 13.1),
            (0.3, 13.3),
            (0.75, 13.18),
            (1.2, 12.86),
            (1.8, 12.3),
            (2.4, 11.6),
            (2.9, 10.8),
            (3.25, 9.9),
            (3.5, 8.9),
            (3.62, 7.9),
            (3.66, x0),
        ],
        4,
    )
    h.nose(x0, half, line, WHITE, 3.0, 34, 0.08)
    h.layer(LOW, 0.14, SKIRT)
    h.mark("side", rounded([(-11.3, 1.72), (6.8, 1.72), (6.8, 2.8), (-11.3, 2.8)], 0.12, 4), BAND)
    for k in range(7):
        a = -11.05 + 2.58 * k
        h.mark("side", rect(a, a + 2.08, 1.79, 2.73, 0.08, 3), PANE, 0, 0.01)
    for x in (7.36, -12.15):
        oval = [(x + 0.2 * c, 1.98 + 0.62 * d) for c, d in circle(0, 0, 1, 20)]
        h.window(oval, wide=0.05)
        h.seam("side", rect(x - 0.46, x + 0.46, 0.2, 3.0, 0.1, 3), wide=0.018, closed=True)
    fin = rounded(
        [(8.05, 1.6), (11.7, 1.32), (11.2, 1.9), (10.1, 2.5), (8.9, 2.78), (8.05, 2.78)], 0.1, 4
    )
    h.window(fin, frame=None, sink=0.012)
    run = [
        (BACK - 0.2, 1.27),
        (5.6, 1.27),
        (7.4, 1.25),
        (9.0, 1.1),
        (10.4, 0.82),
        (11.6, 0.6),
        (13.4, 0.5),
    ]
    h.mark("side", strip(run, 0.25), BLUE)
    h.mark("side", strip([(u, v - 0.29) for u, v in run], 0.13), ORANGE)
    h.mark("side", rect(-2.7, -0.5, 0.88, 1.5), WHITE)
    flap = rounded([(-0.9, 0.16), (0.9, 0.16), (1.04, 0.86), (-1.04, 0.86)], 0.06, 3)
    h.mark("front", flap, WHITE, 1)
    screen = rounded(
        [(-1.2, 0.92), (1.2, 0.92), (1.12, 2.2), (0.86, 3.06), (-0.86, 3.06), (-1.12, 2.2)], 0.12, 4
    )
    h.mark("front", screen, NAVY, 1)
    for s in (-1, 1):
        pane = [(s * 0.1, 1.5), (s * 1.0, 1.5), (s * 0.92, 2.2), (s * 0.7, 2.78), (s * 0.1, 2.78)]
        h.window(rounded(pane, 0.08, 3), 1, "front", frame=None, sink=0.012)
        h.mark("front", circle(s * 0.95, 0.72, 0.09, 14), CHROME, 1)
        h.mark("front", circle(s * 0.95, 0.72, 0.07, 14), Paint((250, 244, 218), "glass"), 1)
    h.seam("front", flap, 1, 0.016, closed=True)
    h.letter("SMT", "front", (0, 0.5), 0.26, BLUE, "block", 0.8, 0.006, wrap=True)
    steps = 12
    for k in range(steps):
        a = -11.6 + 18.0 * k / steps
        h.mark(
            "top",
            rect(a, a + 18.0 / steps + 0.001, -0.62, 0.62),
            PEACH.towards(SKY, min(1.0, max(0.0, (k - 3) / 6))),
        )
    for face in ("left", "right"):
        h.letter("SMT", face, (-1.6, 1.2), 0.5, BLUE, "block", 1.55, 0.004, False)
    for k in range(18):
        x = -12.4 + 1.42 * k
        h.seam("side", [(x, LOW), (x, 0.12)], wide=0.022, paint=DARK)
    for x in (-6.0, 0.6, 7.95):
        h.seam("side", [(x, 0.16), (x, 3.4)], wide=0.01, paint=WHITE.shaded(0.6))
        h.seam("top", [(x, -1.6), (x, 1.6)], wide=0.012, paint=WHITE.shaded(0.6))
    h.letter("SMT", "top", (2.4, 0.0), 0.72, WHITE, "block", 4.0, 0.004, False, wrap=True)
    h.mark("front", rect(-0.8, 0.8, 0.3, 3.0), BELLOWS, -1, 0.1)
    h.close()
    t.turned(
        (6.2, 0, 3.62),
        (6.2, 0, 9),
        [(0, 0.26), (0.1, 0.17), (0.42, 0.05), (0.5, 0)],
        WHITE,
        18,
        caps=False,
    )


def under(t: Train) -> None:
    t.box((BACK + 0.1, 11.4), (-1.3, 1.3), (-0.06, 0.2), DARK)
    with t.both_sides():
        for k in range(7):
            a = -12.6 + 3.02 * k
            t.box((a, a + 2.8), (1.36, 1.66), (LOW + 0.04, LOW + 0.34), GEAR.shaded(1.4), 0.03)
    gangway(t, BACK, -1, 1.5, (0.2, 3.3), BELLOWS, 0.3, 4)


def end_section() -> Train:
    t = Train()
    shell(t)
    under(t)
    return t


def middle_section() -> Train:
    t = Train()
    h = Hull(t)
    end = 12.08
    half = section(HALF, LOW, 2.5, 3.66, 2.25, hip=1.72, low=0.1, n=14)
    h.body([-end + 2 * end * k / 12 for k in range(13)], half, WHITE, ends=(True, True))
    h.layer(LOW, 0.14, SKIRT)
    h.mark("side", rounded([(-9.86, 1.72), (9.86, 1.72), (9.86, 2.8), (-9.86, 2.8)], 0.12, 4), BAND)
    for k in range(8):
        a = -9.62 + 2.44 * k
        h.mark("side", rect(a, a + 2.1, 1.79, 2.73, 0.08, 3), PANE, 0, 0.01)
    for s in (-1, 1):
        x = s * 10.9
        h.window([(x + 0.2 * c, 1.98 + 0.62 * d) for c, d in circle(0, 0, 1, 20)], wide=0.05)
        h.seam("side", rect(x - 0.46, x + 0.46, 0.2, 3.0, 0.1, 3), wide=0.018, closed=True)
        h.mark("front", rect(-0.8, 0.8, 0.3, 3.0), BELLOWS, s, 0.1)
    h.mark("side", rect(-end - 0.1, end + 0.1, 1.145, 1.395), BLUE)
    h.mark("side", rect(-end - 0.1, end + 0.1, 0.915, 1.045), ORANGE)
    h.mark("side", rect(-1.1, 1.1, 0.88, 1.5), WHITE)
    for k in range(10):
        a = -11.0 + 2.2 * k
        h.mark(
            "top", rect(a, a + 2.201, -0.62, 0.62), PEACH.towards(SKY, min(1.0, abs(k - 4.5) / 4.5))
        )
    for face in ("left", "right"):
        h.letter("SMT", face, (0.0, 1.2), 0.5, BLUE, "block", 1.55, 0.004, False)
    for k in range(17):
        x = -11.36 + 1.42 * k
        h.seam("side", [(x, LOW), (x, 0.12)], wide=0.022, paint=DARK)
    for x in (-6.1, 0.0, 6.1):
        h.seam("top", [(x, -1.6), (x, 1.6)], wide=0.012, paint=WHITE.shaded(0.6))
    h.close()
    t.box((-end + 0.1, end - 0.1), (-1.3, 1.3), (-0.06, 0.2), DARK)
    with t.both_sides():
        for k in range(8):
            a = -11.9 + 3.02 * k
            t.box((a, a + 2.66), (1.36, 1.66), (LOW + 0.04, LOW + 0.34), GEAR.shaded(1.4), 0.03)
    for s in (-1, 1):
        gangway(t, s * end, s, 1.5, (0.2, 3.3), BELLOWS, 0.3, 4)
    return t


save_all(
    {
        "eng_transrapid": lambda: finish(end_section(), "quick" in REST),
        "unit_transrapid_0": lambda: finish(middle_section(), "quick" in REST),
        "tail_transrapid": lambda: finish(trailing(end_section()), "quick" in REST),
    }
)
