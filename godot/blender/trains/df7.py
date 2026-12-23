"""The Dongfeng 7 of 1982, the heavy shunter of China's big yards, as DF7 0140, 18.8 m long and 4.75 m high. After the old game's `DF7`:
railway blue under a grey roof, a white band that turns down into a V on each end, striped end plates over red ploughs.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    CHROME,
    DARK,
    IRON,
    Hull,
    bogie,
    fan,
    finish,
    grab,
    hood_doors,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    railing,
    roof_box,
    section,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, Paint, Train, rect

BLUE = Paint((46, 108, 200))
WHITE = Paint((246, 247, 242))
ROOF = Paint((134, 145, 150))
RED = Paint((206, 48, 40))
SLATE = Paint((60, 63, 64))
DECK, HOOD, CAB = 1.58, 1.1, 1.56


def frame(t: Train) -> None:
    t.box((-8.8, 8.8), (-1.6, 1.6), (DECK - 0.3, DECK), WHITE, 0.015)
    t.box((-8.75, 8.75), (-1.56, 1.56), (DECK, DECK + 0.01), SLATE.as_("matte"))
    t.box((-8.4, 8.4), (-1.05, 1.05), (1.02, DECK - 0.27), DARK)
    for way in (-1, 1):
        x = way * 8.86
        h = Hull(t)
        h.cap(
            [(x, -1.6, 0.72), (x, 1.6, 0.72), (x, 1.6, DECK + 0.02), (x, -1.6, DECK + 0.02)],
            BLUE,
            (way, 0, 0),
        )
        for s in (-1, 1):
            for k in range(3):
                a = 0.45 + 0.42 * k
                h.mark(
                    "front",
                    [
                        (s * a, 0.72),
                        (s * (a + 0.2), 0.72),
                        (s * (a + 0.55), DECK + 0.02),
                        (s * (a + 0.35), DECK + 0.02),
                    ],
                    WHITE,
                    way,
                )
        h.close()
        t.box(sorted((x - way * 0.01, x - way * 0.09)), (-1.6, 1.6), (0.72, DECK + 0.02), BLUE)
        knuckle(t, x, 0.88, way)
        hoses(t, x, 0.94, way, (-0.72, -0.56, 0.56, 0.72), 0.34)
        plough = Hull(t)
        plough.grid(
            [
                [
                    (x - way * 0.3, -1.45, v),
                    (x - way * 0.02 + way * r, 0, v),
                    (x - way * 0.3, 1.45, v),
                ]
                for v, r in ((0.14, 0.34), (0.4, 0.2), (0.74, 0.0))
            ],
            RED,
            (x - way * 2, 0, 0.4),
        )
        plough.close()
        for y in (-1, 1):
            steps(
                t, way * 8.5, y * 1.6, (0.44, 0.76, 1.08, 1.36), SLATE.shaded(1.3), 0.56, 0.22, DECK
            )
        railing(t, [(way * 8.74, -1.5), (way * 8.74, -0.42)], DECK, 1.06, WHITE, 0.6, 0.021, True)
        railing(t, [(way * 8.74, 1.5), (way * 8.74, 0.42)], DECK, 1.06, WHITE, 0.6, 0.021, True)
    for s in (-1, 1):
        railing(t, [(-8.2, s * 1.54), (4.45, s * 1.54)], DECK, 1.06, WHITE, 1.15, 0.021, True)
        railing(t, [(6.6, s * 1.54), (8.2, s * 1.54)], DECK, 1.06, WHITE, 0.8, 0.021, True)


def hoods(t: Train) -> None:
    long = Hull(t)
    half = section(HOOD, DECK, 4.08, 4.42, 2.6)
    back = through([(DECK, -8.24), (3.9, -8.24), (4.15, -8.16), (4.32, -7.98), (4.42, -7.6)])
    long.body([-7.6 + 1.52 * k for k in range(9)], half, BLUE)
    long.nose(-7.6, half, back, BLUE, 5.5, 26)
    short = Hull(t)
    low = section(HOOD, DECK, 3.5, 3.76, 2.6)
    short.body([6.4, 7.4, 7.9], low, BLUE)
    short.nose(
        7.9,
        low,
        through([(DECK, 8.22), (3.4, 8.22), (3.6, 8.14), (3.72, 8.02), (3.76, 7.9)]),
        BLUE,
        5.5,
        26,
    )
    long.layer(4.12, 9.0, ROOF)
    short.layer(3.56, 9.0, ROOF)
    for h, way in ((long, -1), (short, 1)):
        h.layer(2.84, 3.02, WHITE)
        for s in (-1, 1):
            h.mark(
                "front",
                [(s * 1.1, 2.84), (s * 1.1, 3.02), (s * 0.02, 2.2), (s * 0.02, 2.0)],
                WHITE,
                way,
            )
        h.letter("DF7 0140", "front" if way > 0 else "back", (0, 1.82), 0.14, WHITE, "gill", 0.84)
    hood_doors(long, HOOD, [-7.4 + 0.86 * k for k in range(5)], (DECK + 0.08, 2.5), WHITE)
    hood_doors(long, HOOD, [-3.4 + 0.76 * k for k in range(11)], (DECK + 0.08, 2.76), WHITE)
    hood_doors(long, HOOD, [-3.4 + 0.76 * k for k in range(11)], (3.08, 4.06), WHITE)
    hood_doors(short, HOOD, (6.6, 7.2, 7.8), (DECK + 0.08, 2.78), WHITE)
    for face in ("left", "right"):
        long.letter("0140", face, (-1.9, 3.56), 0.3, WHITE, "gill", 0.86, 0.008, False)
    for x in (-3.2, -0.6, 1.8, 3.8):
        long.seam("top", [(x, -1.0), (x, 1.0)], wide=0.02, paint=ROOF.shaded(0.66))
    spot, _ = long.spot("front", 0.0, 4.02, -1)
    lamp(t, spot, (-1, 0, 0), 0.19, BLUE, deep=0.3, proud=0.12)
    for y in (-0.8, 0.8):
        spot, _ = long.spot("front", y, 3.5, -1)
        lamp(t, spot, (-1, 0, 0), 0.075, CHROME, Paint((190, 26, 24), "glass"), deep=0.05)
        spot, _ = short.spot("front", y, 3.24, 1)
        lamp(t, spot, (1, 0, 0), 0.075, CHROME, Paint((190, 26, 24), "glass"), deep=0.05)
    spot, out = long.spot("front", 0.0, 3.4, -1)
    for a, b in ((0.0, 0.16), (0.0, 0.12)):
        t.turned(
            spot,
            spot + out,
            [(a, b), (0.012 if b > 0.13 else 0.016, b), (0.012 if b > 0.13 else 0.016, 0)],
            RED if b > 0.13 else WHITE,
            20,
            caps=False,
        )
    long.close()
    short.close()
    t.turned(
        (7.35, 0, 3.84),
        (9, 0, 3.84),
        [(0, 0.0), (0, 0.26), (0.7, 0.28), (0.72, 0.24), (0.62, 0.22)],
        BLUE,
        24,
        caps=False,
    )
    lamp(t, (8.03, 0, 3.84), (1, 0, 0), 0.21, CHROME, deep=0.02, proud=0.03)
    for s, face in ((1, "left"), (-1, "right")):
        for a, b in ((-7.05, -5.57), (-5.48, -4.02)):
            louvre(
                t,
                face,
                s * HOOD,
                (a, b),
                (2.62, 3.98),
                SLATE,
                17,
                upright=True,
                share=0.35,
                frame=BLUE.shaded(0.8),
                deep=0.035,
            )
        louvre(
            t,
            face,
            s * HOOD,
            (0.12, 1.06),
            (3.14, 4.0),
            BLUE,
            7,
            upright=True,
            share=0.55,
            deep=0.02,
        )
        for x in (1.75, 2.5, 3.3):
            louvre(t, face, s * HOOD, (x, x + 0.52), (3.2, 3.96), BLUE, 9, share=0.65, deep=0.02)
        t.box((1.7, 4.45), sorted((s * HOOD, s * 1.5)), (1.62, 1.84), SLATE.shaded(1.2), 0.02)


def cab(t: Train) -> None:
    h = Hull(t)
    shape = [(CAB, DECK), (CAB, 3.94), (1.2, 4.42), (0.72, 4.6), (0.0, 4.62)]
    h.body([4.55, 5.5, 6.46], shape, BLUE, ends=(True, True))
    h.layer(2.84, 3.02, WHITE)
    for a, b in ((4.66, 5.18), (5.26, 5.82), (5.9, 6.24)):
        h.window(rect(a, b, 3.12, 3.82, 0.05, 3), wide=0.035)
    h.door((4.62, 5.22), (DECK + 0.05, 2.8), out=CAB, handle=WHITE)
    for way in (-1, 1):
        for s in (-1, 1):
            h.window(
                rect(*sorted((s * 1.14, s * 1.42)), 3.1, 3.86, 0.05, 3), way, "front", wide=0.03
            )
    for s in (-1, 1):
        h.window(rect(*sorted((s * 0.08, s * 0.78)), 3.9, 4.32, 0.05, 3), 1, "front", wide=0.035)
        wiper(t, (6.47, s * 0.5, 3.9), (6.47, s * 0.35, 4.14), (1, 0, 0))
    for face in ("left", "right"):
        h.letter("DF7 0140", face, (5.5, 2.4), 0.26, WHITE, "gill", 1.4, 0.006, False)
    h.close()
    t.loft(
        [
            [
                (x, y, z)
                for y, z in (
                    (-1.9, 3.7),
                    (-1.22, 4.46),
                    (-0.74, 4.64),
                    (0.74, 4.64),
                    (1.22, 4.46),
                    (1.9, 3.7),
                )
            ]
            for x in (4.4, 6.62)
        ],
        ROOF,
    )
    roof_box(t, (5.0, 5.7), (-0.35, 0.35), (4.62, 4.76), ROOF.shaded(0.9), 0.05)
    for s in (-1, 1):
        for x in (4.6, 6.42):
            grab(t, x, s * CAB, (1.8, 2.9), WHITE)
        horn(t, (6.1, s * 0.4, 4.74), (1, 0, 0), 0.42, 0.07, CHROME)
        t.box((6.06, 6.14), (s * 0.4 - 0.04, s * 0.4 + 0.04), (4.6, 4.74), IRON)


def top(t: Train) -> None:
    t.box((-7.05, -3.5), (-0.74, 0.74), (4.36, 4.56), ROOF.shaded(0.95), 0.03)
    for x in (-6.15, -4.4):
        fan(t, x, 0, 4.54, 0.62, ROOF.shaded(0.72), 0.1, 8, 4)
    drum = Paint((150, 132, 118))
    for x in (-3.2, -1.65):
        t.turned(
            (x, 0.0, 4.56),
            (9, 0.0, 4.56),
            [(0, 0.05), (0.04, 0.28), (1.4, 0.28), (1.44, 0.05)],
            drum,
            20,
        )
    t.turned(
        (0.15, 0, 4.4),
        (0.15, 0, 9),
        [(0, 0.15), (0.24, 0.15), (0.24, 0.11), (0.04, 0.11), (0.04, 0)],
        IRON,
        16,
        caps=False,
    )
    t.box((1.95, 3.65), (-0.58, 0.58), (4.4, 4.5), ROOF.shaded(1.05), 0.03)


def engine() -> Train:
    t = Train()
    frame(t)
    hoods(t)
    cab(t)
    top(t)
    tank(t, (-1.75, 1.65), 1.36, (0.44, 1.26), SLATE.shaded(1.35), 0.16, 3)
    side = truck_frame((-1.8, 0, 1.8), 1.02, 0.66, 0.38, 0.4)
    for x in (4.75, -4.75):
        bogie(t, x, (-1.8, 0, 1.8), 0.525, side, SLATE, y=1.02, thick=0.13, box=0.17, coils=[(u, 0.42, 0.94, 0.09) for u in (-2.12, -1.46, -0.34, 0.34, 1.46, 2.12)],
              cylinders=[(0.9, 1.04, 1), (-0.9, 1.04, -1)])  # fmt: skip
        for a in (-1.8, 0, 1.8):
            for s in (-1, 1):
                t.turned(
                    (x + a, s * 0.812, 0.525),
                    (x + a, s * 9, 0.525),
                    [(0.0, 0.52), (0.006, 0.52), (0.006, 0.455), (0.0, 0.455)],
                    WHITE,
                    32,
                    caps=False,
                )
    return finish(t, "quick" in REST)


engine().save("eng_df7")
