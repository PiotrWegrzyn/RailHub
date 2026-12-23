"""Budd's Rail Diesel Car of 1949, all of stainless steel, as VIA Rail's RDC-4 number 6251: an express and mail car 22.5 m long. After
the old game's `BuddRdc` for its doors, windows and lettering, here as long as the real one.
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
    bogie,
    finish,
    flutes,
    grab,
    horn,
    hoses,
    knuckle,
    lamp,
    louvre,
    roof_box,
    section,
    stack,
    steps,
    tank,
    through,
    truck_frame,
    wiper,
)  # fmt: skip
from train_kit import REST, STEEL, WHITE, Paint, Train, circle, rect

INOX = Paint((160, 167, 177), "gloss")
RIB = Paint((178, 184, 193), "gloss")
GREY = Paint((196, 199, 206))
BLUE = Paint((52, 120, 246))
YELLOW = Paint((255, 180, 40))
RED = Paint((214, 40, 46))
TRUCK = Paint((117, 119, 122))
HALF, LOW, END = 1.53, 1.05, 10.45
DOORS = ((-5.98, -5.2), (-5.2, -4.43), (4.79, 5.71))


def shell(t: Train) -> None:
    h = Hull(t)
    half = section(HALF, LOW, 3.42, 3.98, 2.5)
    front = through(
        [
            (LOW, END),
            (3.3, END),
            (3.6, END - 0.06),
            (3.8, END - 0.2),
            (3.92, END - 0.45),
            (3.98, END - 0.9),
        ]
    )
    x0 = END - 0.9
    h.body([-x0 + k * x0 / 5 for k in range(11)], half, INOX)
    for way in (1, -1):
        h.nose(way * x0, half, lambda z, way=way: way * front(z), GREY, 5.0, 24)
    h.layer(LOW, 1.17, YELLOW)
    h.layer(3.02, 3.25, BLUE, (-9.05, 8.65))
    h.mark("side", rect(8.65, 12, 1.17, 3.45), GREY)
    h.mark("side", rect(-12, -9.05, 1.17, 3.45), GREY)
    for a, b in DOORS:
        h.mark("side", rect(a, b, 1.17, 3.25), GREY.shaded(1.02))
        h.door((a, b), (1.08, 3.22), out=HALF)
        h.window(rect(a + 0.17, b - 0.17, 2.1, 2.85, 0.06, 3), wide=0.03)
    for u in (0.95, 2.05, 3.15):
        h.window(rect(u, u + 0.78, 2.08, 2.84, 0.1, 4), wide=0.045)
    for way in (-1, 1):
        a, b = sorted((way * 9.15, way * 9.75))
        h.door((a, b), (1.08, 3.22), out=HALF)
        h.window(rect(a + 0.12, b - 0.12, 2.2, 2.85, 0.06, 3), wide=0.03)
        h.mark("front", rect(-0.42, 0.42, 1.12, 3.25), GREY.shaded(0.94), way)
        h.seam("front", rect(-0.42, 0.42, 1.12, 3.25, 0.05, 2), way, 0.02, closed=True)
        h.window(rect(-0.26, 0.26, 2.25, 2.9, 0.07, 3), way, "front", wide=0.035)
        for y in (-1, 1):
            h.window(
                rect(*sorted((y * 0.6, y * 1.22)), 2.15, 2.92, 0.09, 4), way, "front", wide=0.045
            )
            h.board("front", (y * 0.92, 3.36), way, (0.5, 0.22), "6251", WHITE)
        for z in (3.4, 3.62):
            spot, _ = h.spot("front", 0.0, z, way)
            lamp(t, spot, (way, 0, 0), 0.1, CHROME, deep=0.06, proud=0.05)
        h.letter("VIA", "front" if way > 0 else "back", (0, 1.75), 0.24, YELLOW, "narrow", 0.55)
    for k in range(17):
        y = -1.36 + k * 0.17
        h.seam("top", [(-9.6, y), (9.6, y)], wide=0.03, paint=INOX.shaded(0.84))
    turn = {"right": 1, "left": -1}
    for face, s in turn.items():
        h.letter(
            "Canada",
            face,
            (7.15 if s > 0 else 7.1, 2.42),
            0.44,
            Paint((250, 250, 250)),
            "roman",
            1.9,
            0.017,
        )
        h.letter("VIA", face, (-8.0, 2.42), 0.36, YELLOW, "narrow", 1.0, 0.017)
        h.letter("6251", face, (-1.85, 2.55), 0.18, WHITE, "block", 0.5, 0.02)
        h.lay("side", rect(-2.2, -1.5, 2.42, 2.68), Paint((40, 46, 54)), -s, 0.016)
        flag = (8.25 if s > 0 else 5.95, 2.78)
        h.lay("side", rect(flag[0], flag[0] + 0.32, flag[1], flag[1] + 0.17), WHITE, -s, 0.017)
        for a in (0.0, 0.24):
            h.lay(
                "side",
                rect(flag[0] + a, flag[0] + a + 0.08, flag[1], flag[1] + 0.17),
                RED,
                -s,
                0.018,
            )
    h.close()
    spans = ((-9.03, -6.02), (-4.4, 4.76), (5.74, 8.62))
    for s in (-1, 1):
        flutes(t, s, HALF, spans, (1.2, 2.0), 11, RIB)
        flutes(
            t,
            s,
            HALF,
            ((-9.03, -6.02), (-4.4, 0.85), (4.05, 4.76), (5.74, 8.62)),
            (2.06, 2.96),
            3,
            RIB,
            0.008,
        )
        flutes(t, s, HALF, ((-9.03, 8.62),), (3.27, 3.44), 3, RIB)
        for x in (-4.3, 4.68, 5.82, -6.1, 9.05, -9.05):
            grab(t, x, s * (HALF + 0.01), (1.5, 2.4), STEEL)


def dome(t: Train) -> None:
    low = [(-4.9, -0.98, 3.7), (3.7, -0.98, 3.7), (3.7, 0.98, 3.7), (-4.9, 0.98, 3.7)]
    mid = [(-4.75, -0.95, 4.12), (2.9, -0.95, 4.12), (2.9, 0.95, 4.12), (-4.75, 0.95, 4.12)]
    top = [(-4.5, -0.62, 4.43), (2.0, -0.62, 4.43), (2.0, 0.62, 4.43), (-4.5, 0.62, 4.43)]
    t.loft([low, mid, top], INOX)
    for x in (-3.9, -2.75, -0.9, 0.25):
        for y in (-1, 1):
            with t.moved(0, 0, 0):
                louvre(
                    t,
                    "top",
                    4.432,
                    (x, x + 1.0),
                    tuple(sorted((y * 0.06, y * 0.58))),
                    INOX.shaded(0.8),
                    7,
                    share=0.3,
                )
    for x in (4.6, 5.7):
        roof_box(t, (x, x + 0.75), (-0.45, 0.45), (3.92, 4.06), INOX.shaded(0.9), 0.06)
    for y in (-0.3, 0.3):
        stack(t, 2.6, y, 4.1, 0.24, 0.07, GEAR)
    for way in (-1, 1):
        for k, (y, z) in enumerate(((-0.3, 4.12), (-0.1, 4.2), (0.1, 4.12), (0.3, 4.2))):
            horn(
                t,
                (way * 9.0, y, z),
                (way * (1 if k % 2 else -1), 0, 0),
                0.42,
                0.07,
                Paint((44, 44, 48), "iron"),
            )
        t.box((way * 9.0 - 0.05, way * 9.0 + 0.05), (-0.36, 0.36), (3.9, 4.22), IRON)


def under(t: Train) -> None:
    t.box((-10.2, 10.2), (-1.3, 1.3), (0.9, LOW + 0.02), DARK)
    with t.both_sides():
        t.box((0.7, 3.5), (0.7, 1.36), (0.4, 1.0), Paint((206, 205, 199)), 0.04)
        t.box((-1.3, 0.45), (0.6, 1.3), (0.36, 0.98), GEAR, 0.03)
        t.box((-3.3, -1.5), (0.6, 1.3), (0.42, 0.98), GEAR.shaded(1.3), 0.03)
        t.box((-4.9, -3.6), (0.7, 1.25), (0.5, 0.98), GEAR, 0.03)
        louvre(t, "left", 1.3, (-1.2, 0.35), (0.42, 0.9), GEAR.shaded(1.6), 9, share=0.4)
        with t.fine():
            for x in (1.1, 1.8, 2.5, 3.2):
                t.box((x, x + 0.014), (1.36, 1.366), (0.44, 0.96), DARK)
    tank(t, (3.75, 4.75), 0.9, (0.4, 0.98), GEAR.shaded(1.2), 0.14, 2)
    side = truck_frame((-1.295, 1.295), 0.92, 0.55, 0.34, 0.45)
    for x in (7.33, -7.33):
        bogie(t, x, (-1.295, 1.295), 0.419, side, TRUCK, y=1.0, thick=0.13, box=0.15, coils=[(u, 0.42, 0.74, 0.11) for u in (-0.4, -0.14, 0.14, 0.4)],
              cylinders=[(0.72, 0.95, 1), (-0.72, 0.95, -1)])  # fmt: skip
    for way in (-1, 1):
        knuckle(t, way * (END - 0.05), 0.88, way)
        hoses(t, way * (END - 0.02), 1.0, way, (-0.55, 0.45, 0.6), 0.4)
        plough = [[(way * (END - 0.1), y, z) for y in (-1.35, 0.0, 1.35)] for z in (0.2, 0.95)]
        plough[0] = [
            (way * (END - 0.1), -1.35, 0.2),
            (way * (END + 0.22), 0, 0.2),
            (way * (END - 0.1), 1.35, 0.2),
        ]
        h = Hull(t)
        h.grid(plough, GREY.shaded(0.8), (0, 0, 0.5))
        h.mark("front", circle(0, 0.88, 0.3, 14), DARK, way, 0.05)
        h.close()
        for y in (-1, 1):
            steps(t, way * 9.45, y * 1.5, (0.4, 0.7), GEAR, 0.6, 0.18, 1.06)
            wiper(t, (way * (END + 0.0), y * 0.9, 2.14), (way * END, y * 0.75, 2.55), (way, 0, 0))
            lamp(
                t,
                (way * (END - 0.03), y * 1.2, 1.5),
                (way, 0, 0),
                0.07,
                CHROME,
                Paint((176, 26, 24), "glass"),
            )
    for way in (-1, 1):
        t.box((way * END - 0.06, way * END + 0.06), (-1.3, 1.3), (0.94, 1.06), TRUCK, 0.02)


def engine() -> Train:
    t = Train()
    shell(t)
    dome(t)
    under(t)
    return finish(t, "quick" in REST)


engine().save("eng_budd_rdc")
