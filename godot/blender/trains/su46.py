"""H. Cegielski's SU46 of 1974, as SU46-041 in light and dark green, 18.99 m over her buffers on two bogies of three axles.

Her shape and the places along her sides are the old game's `SU46`, measured there on photographs of 034 and 011. Drawn anew after
041 at Gdynia (the front: lamps in rubber rims, the sockets over their little grille, rails, wipers, the step on the orange beam,
oblong buffers, the two-coloured plough), 034 seen square from the side (the swages, the slats, the cabs' doors and rails, the
bogies with their leaf springs under the axleboxes, the battery box and the air tank) and a picture of her desk. Both ends are alike.
x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diesel_parts import (
    DARK,
    GEAR,
    IRON,
    RUBBER,
    Hull,
    big_lamp,
    bogie,
    coil,
    each_side,
    fan,
    finish,
    horn,
    louvre,
    plate_buffer,
    rail,
    roof_box,
    room,
    small_print,
    through,
    truck_frame,
    wiper,
)
from train_kit import REST, STEEL, WHITE, Paint, Train, curved, rect, rounded
from train_parts import screw_coupling
from train_people import BROWN_HAIR, Look, person

LIGHT = Paint((126, 206, 104))
DEEP = Paint((16, 114, 66))
FOOT = Paint((120, 190, 102))
ROOF = Paint((132, 132, 130))
ORANGE = Paint((240, 112, 32))
YELLOW = Paint((232, 186, 44))
SLATS = Paint((40, 52, 46))
RIM = Paint((62, 68, 80))
OXIDE = Paint((122, 54, 44))
BOX = Paint((88, 88, 84), "matte")
WALLS = Paint((168, 172, 170), "matte")
DESK = Paint((138, 142, 146), "matte")
FLOOR = Paint((74, 70, 66), "matte")
SEAT = Paint((44, 42, 44), "matte")
HALF, LOW, END, BELT = 1.41, 0.92, 8.96, 2.46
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
SHUTTERS = ((2.59, 3.93), (4.03, 5.38))
MIDDLE = (-0.44, 0.48)
DOOR = (7.36, 7.96)
FRONT = through(
    [
        (LOW, 8.8),
        (1.44, 8.9),
        (2.3, END + 0.02),
        (BELT, END),
        (2.7, 8.88),
        (3.42, 8.5),
        (3.5, 8.5),
        (3.9, 8.46),
        (3.98, 8.4),
        (4.03, 8.1),
    ],
    0,
)


def screen(s: int) -> list[tuple[float, float]]:
    a, b = sorted((s * 0.07, s * 1.25))
    return rounded([(a, 2.74), (b, 2.74), (b, 3.37), (a, 3.37)], 0.09, 4)


def cab_pane(way: int) -> list[tuple[float, float]]:
    line = [(8.12, 2.76), (8.64, 2.76), (8.44, 3.42), (8.12, 3.42)]
    return rounded([(way * u, v) for u, v in line], 0.07, 4)


def door_pane(way: int) -> list[tuple[float, float]]:
    a, b = sorted((way * (DOOR[0] + 0.1), way * (DOOR[1] - 0.1)))
    return rect(a, b, 2.76, 3.4, 0.06, 3)


def shell(t: Train) -> None:
    """The body in its colours, its windows cut through, the slatted openings of the engine room and the doors."""
    h = Hull(t)
    x0 = 8.1
    h.body([-x0 + 2 * x0 * k / 10 for k in range(11)], SECTION, DEEP)
    for way in (1, -1):
        h.nose(way * x0, SECTION, lambda z, way=way: way * FRONT(z), DEEP, 16.0, 44)
    h.layer(BELT, 3.47, LIGHT)
    h.layer(LOW, 1.44, FOOT)
    h.mark("side", rect(-8.38, 8.38, 3.47, 4.2), ROOF)
    h.mark("top", rect(-8.38, 8.38, -1.36, 1.36), ROOF)
    for way in (-1, 1):
        h.mark("front", rect(-1.5, 1.5, 3.44, 3.98), LIGHT, way)
        h.mark("side", [(way * 7.95, 0.8), (way * 7.95, 1.12), (way * 7.7, 1.12), (way * -7.7, 1.12), (way * -7.7, 0.8)], None)  # fmt: skip
        for s in (-1, 1):
            h.glaze(screen(s), way, "front", wide=0.04, deep=0.05)
            a, b = sorted((s * 0.28, s * 0.66))
            h.seam("front", rect(a, b, 2.5, 2.68), way, 0.009, LIGHT.shaded(0.6), closed=True)
        h.seam("front", [(-1.36, 3.445), (1.36, 3.445)], way, 0.03, LIGHT.shaded(0.72))
        h.letter(
            "SU46-041",
            "front" if way > 0 else "back",
            (0, 2.25),
            0.17,
            WHITE,
            "narrow",
            0.98,
            0.006,
            True,
            wrap=True,
        )
        h.glaze(cab_pane(way), wide=0.035, deep=0.05)
        h.glaze(door_pane(way), wide=0.028, deep=0.05)
        a, b = sorted((way * DOOR[0], way * DOOR[1]))
        h.door((a, b), (1.4, 3.46), handle=None)
        for x in (8.22, 7.62):
            a, b = sorted((way * (x - 0.22), way * (x + 0.22)))
            h.mark("side", rect(a, b, 1.5, 1.6, 0.03, 3), DARK, 0, 0.03)
    for a, b in DARK_PANES:
        h.mark("side", rect(a - 0.03, b + 0.03, 2.6, 3.44, 0.1, 3), RUBBER)
        h.mark("side", rect(a, b, 2.63, 3.41, 0.08, 3), SLATS, 0, 0.03)
    h.glaze(rect(*MIDDLE, 2.62, 3.42, 0.07, 4), frame=Paint((196, 198, 200)), wide=0.035)
    for x in (-7.2, 7.2):
        h.seam("side", [(x, 1.12), (x, 3.46)], wide=0.012)
    h.seam("side", [(-7.95, 1.44), (7.95, 1.44)], wide=0.012, paint=FOOT.shaded(0.7))
    for face in ("left", "right"):
        turn = 1 if face == "right" else -1
        for words, x, long in (("SU46-041", turn * 1.5, 0.8), ("PKP", turn * -1.1, 0.34)):
            h.lay("side", rect(x - long / 2 - 0.08, x + long / 2 + 0.08, 1.5, 1.7, 0.03, 2), SLATS, -turn, 0.012)  # fmt: skip
            h.letter(words, face, (x, 1.6), 0.13, WHITE, "narrow", long, 0.016)
        for words, x, long in (
            ("|-18,99 m-|", 0.3, 0.42),
            ("-10,40 m-", 1.7, 0.34),
            ("Masa własna 94,3 t", -1.1, 0.62),
            ("Ciężar służbowy 102,0 t", -2.9, 0.84),
        ):
            h.letter(words, face, (turn * x, 1.22), 0.055, WHITE, "gill", long)
    h.close()
    for s, face in ((1, "left"), (-1, "right")):
        for a, b in SHUTTERS:
            louvre(t, face, s * HALF, (a, b), (2.24, 3.44), LIGHT.shaded(0.86), 26, share=0.66, frame=LIGHT)  # fmt: skip
        for a, b in DARK_PANES:
            with t.fine():
                for k in range(17):
                    z = 2.655 + 0.0445 * k
                    t.box((a + 0.02, b - 0.02), sorted((s * (HALF - 0.03), s * (HALF - 0.012))), (z, z + 0.018), SLATS.shaded(1.7))  # fmt: skip
    swages(t)


def swages(t: Train) -> None:
    """The ribs pressed into the sides: four along her whole length under the belt, four more over it where there is no opening."""
    with t.fine(), each_side(t):
        spans = [(-7.1, 7.1, z, DEEP) for z in (1.75, 1.95, 2.17)] + [(-7.1, 2.45, 2.36, DEEP), (5.5, 7.1, 2.36, DEEP)]  # fmt: skip
        spans += [(a, b, z, LIGHT) for a, b in ((-7.1, -4.86), (6.36, 7.1)) for z in (2.73, 2.94, 3.14, 3.34)]  # fmt: skip
        for a, b, z, paint in spans:
            t.loft(
                [
                    [(x, HALF - 0.002 + out, z + v * tall) for x, v in ((a + out, -1), (b - out, -1), (b - out, 1), (a + out, 1))]
                    for out, tall in ((0.0, 0.026), (0.012, 0.02), (0.017, 0.006))
                ],
                paint.shaded(1.1),
            )  # fmt: skip


def face(t: Train) -> None:
    """All that is fixed to one end: lamps, wipers, rails, the beam with what hangs on it, the plough with its yellow foot, and the
    sockets that join her to a second one, over their little grille."""
    for s in (-1, 1):
        big_lamp(t, (END + 0.05, s * 0.98, 1.78), (1, 0, 0), 0.215, DEEP, RIM, 0.2)
        t.turned(
            (END + 0.05, s * 0.98, 1.78),
            (99, s * 0.98, 1.78),
            [(-0.05, 0.236), (0.0, 0.25), (0.02, 0.236), (0.022, 0.19), (0.005, 0.182)],
            RIM,
            28,
            caps=False,
        )
        foot = (FRONT(2.66) + 0.01, s * 0.26, 2.68)
        wiper(t, foot, (FRONT(3.1) + 0.03, s * 0.42, 3.1), (1, 0, 0.5))
        x = END + 0.055
        rail(
            t,
            [(x - 0.06, s * 0.2, 2.5), (x, s * 0.21, 2.5), (x - 0.02, s * 1.18, 2.5), (x - 0.09, s * 1.2, 2.5)],
            DEEP.shaded(0.8),
            r=0.014,
            bend=0.03,
        )  # fmt: skip
        plate_buffer(t, 8.88, s * 0.875, 1.06, 1, OXIDE, 0.615, (0.29, 0.185))
        with t.fine():
            t.sheet(
                "front",
                rect(s * 0.875 - 0.17, s * 0.875 + 0.17, 0.96, 1.16, 0.09, 5),
                (9.494, 9.497),
                DARK,
            )
            t.box((8.98, 9.0), sorted((s * 1.22, s * 1.32)), (1.33, 1.42), Paint((206, 208, 210)))
            for y, cock in ((0.42, Paint((222, 184, 40), "gloss")), (0.56, Paint((190, 40, 38), "gloss"))):  # fmt: skip
                t.box((8.88, 8.98), (s * y - 0.03, s * y + 0.03), (0.9, 0.98), IRON, 0.01)
                t.box((8.92, 8.95), (s * y - 0.012, s * y + 0.012), (0.98, 1.1), cock, 0.004)
                line = [(8.96, s * y, 0.93), (9.1, s * y, 0.8), (9.06, s * (y + 0.02), 0.52), (8.94, s * (y + 0.06), 0.48)]  # fmt: skip
                t.pipe(curved(line, 5), 0.027, RUBBER, 8, 0.0)
        rail(
            t,
            [(8.86, s * 1.24, 0.84), (9.0, s * 1.22, 0.74), (9.0, s * 0.62, 0.74), (8.86, s * 0.6, 0.84)],
            WHITE,
            r=0.013,
            bend=0.04,
        )  # fmt: skip
    t.sheet("front", rect(-1.39, 1.39, 0.8, 1.42), (8.83, 8.88), ORANGE, bevel=0.006)
    t.box((8.8, 9.0), (-1.4, 1.4), (1.42, 1.445), IRON.shaded(1.4), 0.005)
    t.box((8.86, 8.99), (-1.39, 1.39), (1.36, 1.42), ORANGE, 0.008)
    plate = [(-0.26, 0.86), (-0.2, 0.8), (0.2, 0.8), (0.26, 0.86), (0.26, 1.24), (0.2, 1.3), (-0.2, 1.3), (-0.26, 1.24)]  # fmt: skip
    t.sheet("front", plate, (8.88, 8.92), IRON, bevel=0.008)
    screw_coupling(t, 8.92, 1.05, 1)
    with t.fine():
        t.pipe(curved([(8.9, 1.2, 1.24), (9.0, 1.22, 1.0), (8.98, 1.16, 0.6), (8.9, 1.05, 0.5)], 6), 0.03, RUBBER, 8, 0.0)  # fmt: skip
        t.box((8.88, 9.0), (1.13, 1.27), (1.14, 1.32), DARK, 0.02)
        t.sheet("front", rect(0.98, 1.12, 0.9, 1.06), (8.88, 8.884), YELLOW)
    for low, high, out, paint in (
        (0.44, 0.8, 0.0, IRON.shaded(1.5)),
        (0.22, 0.44, 0.06, YELLOW),
    ):
        blade = []
        for y, back in ((-1.24, -0.34), (0.0, 0.0), (1.24, -0.34)):
            top, foot = 8.84 + back, 8.84 + back + out + 0.02
            blade.append(
                [(top, y, high), (foot, y, low), (foot - 0.03, y, low), (top - 0.03, y, high)]
            )
        t.loft(blade, paint)
    x = END + 0.02
    ledge = [(-0.34, 1.93), (0.34, 1.93), (0.2, 2.13), (-0.2, 2.13)]
    t.sheet("front", ledge, (x - 0.02, x + 0.05), DEEP, bevel=0.01)
    for y, z in ((-0.13, 1.98), (0.06, 2.06)):
        t.pipe(
            [(x + 0.04, y, z + 0.04), (x + 0.16, y, z + 0.04), (x + 0.17, y, z - 0.1)],
            0.055,
            DEEP.shaded(1.1),
            12,
            0.05,
        )
        t.turned((x + 0.17, y, z - 0.1), (x + 0.17, y, -9), [(0, 0.066), (0.06, 0.066), (0.06, 0.0)], DEEP, 14)  # fmt: skip
    for a, b in ((-0.44, -0.2), (-0.14, 0.12), (0.18, 0.44)):
        louvre(t, "front", x - 0.01, (a, b), (1.62, 1.89), DEEP, 7, share=0.6, deep=0.02)
    lamp = (8.6, 0.0, 3.71)
    big_lamp(t, lamp, (1, 0, 0), 0.205, LIGHT, RIM, 0.16, red=False)
    t.turned(lamp, (99, 0, 3.71), [(-0.05, 0.224), (0.0, 0.246), (0.025, 0.23), (0.026, 0.186), (0.005, 0.175)], RIM, 28, caps=False)  # fmt: skip
    for y, high in ((-0.62, 4.13), (0.22, 4.18), (0.5, 4.16)):
        horn(t, (7.86, y, high), (1, 0, 0), 0.34, 0.075, Paint((40, 42, 44)))
        t.box((7.9, 7.98), (y - 0.03, y + 0.03), (3.94, high), IRON, 0.006)


def signs(t: Train, way: int) -> None:
    name = "front" if way > 0 else "back"
    x = way * 8.881
    ring = rect(way * 0.42 - 0.13, way * 0.42 + 0.13, 1.105, 1.235, 0.06, 5)
    hole = [(way * 0.42 + (u - way * 0.42) * 0.91, 1.17 + (v - 1.17) * 0.84) for u, v in ring]
    with t.fine():
        t.sheet("front", ring, sorted((x, x + way * 0.003)), WHITE, [hole])
    small_print(t, "850kN", name, x, (way * 0.42, 1.17), 0.06, WHITE, "narrow", length=0.19, depth=0.003)  # fmt: skip


def at_the_doors(t: Train) -> None:
    """The rails, the ladder and the mirror by a cab's doors."""
    dark = DEEP.shaded(0.8)
    with each_side(t):
        for x, low, high in ((8.05, 1.46, 2.96), (7.27, 1.14, 3.44)):
            line = [(x, HALF, low), (x, HALF + 0.07, low + 0.02), (x, HALF + 0.07, high - 0.02), (x, HALF, high)]  # fmt: skip
            rail(t, line, dark, r=0.017, bend=0.04)
        rail(
            t,
            [(8.16, HALF, 2.42), (8.18, HALF + 0.06, 2.42), (8.66, HALF + 0.06, 2.42), (8.68, HALF - 0.02, 2.42)],
            dark,
            r=0.013,
            bend=0.03,
        )  # fmt: skip
        for z in (0.46, 0.74, 1.02):
            t.box((7.36, 7.92), (1.18, 1.42), (z - 0.03, z), GEAR.shaded(1.4), 0.006)
        for x in (7.34, 7.92):
            t.bar([(x, 1.4, 0.44), (x, 1.4, 1.14)], 0.03, 0.02, GEAR.shaded(1.3))
        with t.fine():
            t.box((7.44, 7.54), (HALF, HALF + 0.04), (2.5, 2.53), STEEL, 0.006)
            for z in (1.7, 2.5, 3.2):
                t.box((7.93, 7.98), (HALF, HALF + 0.022), (z - 0.05, z + 0.05), LIGHT.shaded(0.8) if z > BELT else dark, 0.005)  # fmt: skip
            t.pipe([(8.7, HALF - 0.03, 2.98), (8.66, HALF + 0.24, 3.02)], 0.01, DARK, 6, 0.02)
            t.pipe([(8.7, HALF - 0.03, 2.86), (8.66, HALF + 0.24, 2.98)], 0.01, DARK, 6, 0.02)
        t.box((8.62, 8.66), (HALF + 0.16, HALF + 0.34), (2.94, 3.26), RIM, 0.03)
        with t.fine():
            t.box((8.616, 8.62), (HALF + 0.18, HALF + 0.32), (2.97, 3.23), STEEL)


def cab(t: Train, driven: bool) -> None:
    """The driver's room: its walls, the grey desk under the windscreen with its dials and wheel, two seats and who drives."""
    holes = [[(u, v) for u, v in line] for line in (cab_pane(1), door_pane(1))]
    plan = [(7.14, -1.34), (8.44, -1.34), (8.44, 1.34), (7.14, 1.34)]
    whole = rect(-1.34, 1.34, 2.7, 3.42)
    room(t, plan, (1.72, 3.42), WALLS, FLOOR, holes, [whole])
    top = [(8.0, 2.52), (8.14, 2.6), (8.42, 2.72), (8.66, 2.68), (8.66, 2.4), (8.0, 2.4)]
    t.sheet("side", top, (-1.22, 1.22), DESK)
    t.box((8.12, 8.44), (-1.22, 1.22), (1.72, 2.42), DESK.shaded(0.84))
    lean = (-0.45, 0.0, 0.9)
    with t.fine():
        for y in (-1.02, -0.86, -0.7, 0.1, 0.28):
            at = (8.3, y, 2.675)
            to = (at[0] + lean[0], y, at[2] + lean[2])
            t.turned(at, to, [(0.0, 0.07), (0.014, 0.07), (0.017, 0.056)], Paint((34, 36, 38)), 16, caps=False)  # fmt: skip
            t.turned(at, to, [(0.004, 0.058), (0.006, 0.0)], Paint((228, 226, 214)), 14, caps=False)
        for k in range(4):
            t.box((8.24, 8.36), (-0.5 + 0.12 * k, -0.42 + 0.12 * k), (2.66, 2.72), Paint((40, 42, 44)), 0.008)  # fmt: skip
        t.handwheel((8.12, -0.6, 2.68), (-0.3, 0, 1), 0.15, Paint((214, 176, 50)))
        t.tube((8.14, -0.6, 2.56), (8.12, -0.6, 2.68), 0.02, IRON, 8)
        t.tube((8.06, -0.24, 2.56), (8.03, -0.24, 2.72), 0.012, STEEL, 7)
        t.ball((8.03, -0.24, 2.73), 0.026, Paint((190, 40, 36), "gloss"), 8)
        for y in (-0.9, 0.7):
            t.sheet("front", rect(y - 0.36, y + 0.36, 3.24, 3.42), (8.46, 8.466), Paint((196, 186, 150), "matte"))  # fmt: skip
    for y in (-0.72, 0.74):
        t.box((7.42, 7.84), (y - 0.23, y + 0.23), (2.16, 2.27), SEAT, 0.03)
        t.box((7.4, 7.5), (y - 0.23, y + 0.23), (2.27, 2.86), SEAT, 0.04)
        t.tube((7.64, y, 1.72), (7.64, y, 2.16), 0.05, IRON, 10)
    if driven:
        look = Look(Paint((60, 74, 58), "matte"), hair=BROWN_HAIR, beard=True)
        with t.moved(7.62, -0.72, 2.27):
            person(t, look, hands=((0.44, -0.02, 0.42), (0.42, 0.3, 0.42)), gaze=-10)


def engine_room(t: Train) -> None:
    """What shows through the window in the middle: a passage and the diesel behind it."""
    room(t, [(-0.7, -1.33), (0.74, -1.33), (0.74, 1.33), (-0.7, 1.33)], (1.7, 3.5), WALLS.shaded(0.7), FLOOR, [rect(MIDDLE[0] - 0.02, MIDDLE[1] + 0.02, 2.6, 3.44)])  # fmt: skip
    green = Paint((96, 126, 104), "matte")
    t.box((-0.66, 0.7), (-0.62, 0.62), (1.7, 2.86), green, 0.04)
    with t.fine(), each_side(t):
        for k in range(4):
            x = -0.5 + 0.3 * k
            t.box((x, x + 0.2), (0.3, 0.66), (2.86, 3.02), green.shaded(1.15), 0.02)
        t.tube((-0.66, 0.74, 2.7), (0.7, 0.74, 2.7), 0.05, Paint((150, 60, 48), "matte"), 10)


def leaves(t: Train, x: float) -> None:
    """The leaf spring hung under an axlebox."""
    for k in range(5):
        long = 0.54 - 0.085 * k
        t.box((x - long, x + long), (1.13, 1.22), (0.29 - 0.028 * k, 0.314 - 0.028 * k), GEAR.shaded(1.5 - 0.08 * k), 0.004)  # fmt: skip
    t.box((x - 0.05, x + 0.05), (1.11, 1.24), (0.15, 0.42), GEAR.shaded(1.3), 0.01)


def under(t: Train) -> None:
    t.box((-8.7, 8.7), (-1.2, 1.2), (0.8, 1.14), DARK)
    with each_side(t):
        t.box((-0.58, 1.8), (0.7, 1.33), (0.58, 1.12), BOX, 0.02)
        with t.fine():
            t.box((0.5, 0.515), (1.33, 1.336), (0.6, 1.1), DARK)
            for k in range(10):
                x = -0.44 + 0.236 * k
                for z in (0.6, 0.98):
                    t.box((x, x + 0.08), (1.33, 1.345), (z, z + 0.055), BOX.shaded(0.7), 0.008)
            t.tube((-6.8, 1.3, 1.08), (6.8, 1.3, 1.08), 0.022, GEAR.shaded(1.3), 8)
        t.turned((-2.0, 0.98, 0.8), (9, 0.98, 0.8), [(0.0, 0.0), (0.0, 0.12), (0.06, 0.26), (0.16, 0.325), (1.2, 0.325), (1.3, 0.26), (1.36, 0.12), (1.36, 0.0)], BOX.shaded(1.1), 28)  # fmt: skip
        for x in (-1.6, -1.14):
            t.turned((x, 0.98, 0.8), (9, 0.98, 0.8), [(0, 0.333), (0.05, 0.333)], GEAR, 28)
    axles = (1.875, 0.075, -1.875)
    side = truck_frame(axles, 1.06, 0.78, 0.42, 0.42, 0.15)
    for x, flip in ((5.2, False), (-5.2, True)):
        turn = -1 if flip else 1
        bogie(t, x, axles, 0.55, side, GEAR.shaded(1.3), y=1.0, thick=0.12, box=0.16, bolster=0.4, flip=flip)  # fmt: skip
        with each_side(t):
            for a in axles:
                leaves(t, x + turn * a)
            for u in (2.4, 1.3, 0.62, -0.62, -1.36, -2.42):
                coil(t, (x + turn * u, 1.16), 0.34, 0.66, 0.115, GEAR.shaded(1.4), 5)
                t.box((x + turn * u - 0.1, x + turn * u + 0.1), (1.06, 1.24), (0.66, 0.8), GEAR.shaded(1.2), 0.02)  # fmt: skip
            t.sheet(
                "side",
                [(x - 0.31, 1.13), (x + 0.31, 1.13), (x + 0.07, 0.66), (x - 0.07, 0.66)],
                (1.24, 1.3),
                GEAR.shaded(1.5),
                bevel=0.012,
            )
            for u, way in ((0.84, 1), (-0.98, -1)):
                at, to = x + turn * u, turn * way
                t.turned((at - to * 0.24, 1.2, 0.93), (at + to, 1.2, 0.93), [(0, 0.0), (0.0, 0.1), (0.03, 0.115), (0.34, 0.115), (0.38, 0.07), (0.46, 0.03), (0.62, 0.03), (0.62, 0.0)], GEAR.shaded(1.55), 18)  # fmt: skip
                t.bar([(at + to * 0.42, 1.2, 0.98), (at + to * 0.5, 1.18, 0.6)], 0.06, 0.05, GEAR.shaded(1.3))  # fmt: skip


def roof(t: Train) -> None:
    """The housing over the radiators' fans under its mesh, the walks on their brackets, lids, the exhaust and lifting hoops."""
    roof_box(t, (2.7, 5.4), (-0.86, 0.86), (3.98, 4.17), ROOF.shaded(0.95), 0.05)
    for x in (3.4, 4.7):
        fan(t, x, 0, 4.16, 0.56, ROOF.shaded(0.62), 0.05, 8, 4)
    with t.fine():
        for k in range(21):
            x = 2.8 + 0.125 * k
            t.tube((x, -0.74, 4.215), (x, 0.74, 4.215), 0.005, IRON.shaded(1.5), 4)
        for k in range(9):
            y = -0.72 + 0.18 * k
            t.tube((2.78, y, 4.222), (5.32, y, 4.222), 0.005, IRON.shaded(1.5), 4)
    for s in (-1, 1):
        t.box((-6.8, 7.0), sorted((s * 0.98, s * 1.24)), (4.0, 4.025), ROOF.shaded(0.66), 0.005)
        with t.fine():
            for k in range(15):
                x = -6.7 + 0.97 * k
                t.box((x, x + 0.05), sorted((s * 1.0, s * 1.22)), (3.84, 4.0), IRON)
                t.tube((x + 0.025, s * 1.24, 3.9), (x + 0.025, s * 1.29, 3.9), 0.03, IRON, 7)
            for z in (3.6, 3.68):
                t.box((-7.2, 7.0), sorted((s * (1.36 - (z - 3.56) * 0.9), s * (1.375 - (z - 3.56) * 0.9))), (z, z + 0.012), ROOF.shaded(0.8))  # fmt: skip
    for x, long in ((-6.2, 1.5), (-4.3, 1.4), (-2.6, 1.4)):
        roof_box(t, (x, x + long), (-0.6, 0.6), (3.99, 4.09), ROOF.shaded(0.9), 0.05)
        with t.fine():
            for u in (x + 0.3, x + long - 0.3):
                t.pipe([(u, -0.2, 4.08), (u, -0.2, 4.16), (u, 0.2, 4.16), (u, 0.2, 4.08)], 0.014, IRON, 7, 0.03)  # fmt: skip
    t.turned(
        (0.52, 0, 4.0),
        (0.52, 0, 9),
        [(0, 0.26), (0.16, 0.24), (0.16, 0.19), (0.02, 0.19), (0.02, 0)],
        IRON,
        22,
        caps=False,
    )
    for x in (-0.5, 1.35, 2.1):
        t.turned((x, 0, 4.0), (x, 0, 9), [(0, 0.16), (0.06, 0.16), (0.07, 0.24), (0.12, 0.22), (0.16, 0.0)], ROOF.shaded(1.06), 20)  # fmt: skip
    for x in (6.6, -6.9):
        for y in (-0.7, 0.7):
            rail(t, [(x - 0.2, y, 4.0), (x - 0.2, y, 4.13), (x + 0.2, y, 4.13), (x + 0.2, y, 4.0)], ROOF.shaded(1.1), r=0.014, bend=0.05)  # fmt: skip


def engine() -> Train:
    t = Train()
    shell(t)
    for turn in (0, 180):
        with t.moved(turn=turn):
            face(t)
            at_the_doors(t)
            cab(t, turn == 0)
    for way in (-1, 1):
        signs(t, way)
    engine_room(t)
    under(t)
    roof(t)
    return finish(t, "quick" in REST)


engine().save("eng_su46")
