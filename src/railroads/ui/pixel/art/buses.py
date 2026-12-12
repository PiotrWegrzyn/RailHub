"""The motor buses of the streets as lit models in metres (railroads.ui.pixel.art.motor_parts) after
real ones: the open-topped bus of 1910, the coach of the 1940s, the double-decker of the 1950s and
60s, the square bus of the 1970s and 80s and the electric one of today.

Each stands on its own middle facing along u, v running to its right, at its true size: whoever
sets it down draws it MOTOR times that."""

import itertools
import math
from collections.abc import Callable, Sequence

from railroads.ui.pixel.art.carriage_parts import BOARDS, BRASS, IRONWORK, cushion, hull
from railroads.ui.pixel.art.carriages import HELD_OUT, RAISED_HAND
from railroads.ui.pixel.art.early_motors import chauffeur, motoring_lady
from railroads.ui.pixel.art.figures import Man, man
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.motor_parts import (
    AMBER,
    BROW,
    CHROME,
    CROWN,
    DARK,
    FLANK,
    GLASS,
    GLAZED,
    LAMP,
    RUBBER,
    TAIL,
    Shape,
    arch_over,
    bumper,
    disc,
    drum_lamp,
    glazed,
    mudguard,
    old_bonnet,
    on_wheels,
    plate,
    pressed,
    radiator,
    square_lamp,
    steering,
    wheels_at,
    winding_stair,
)
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import lettered, limb, loft, panel, sheen, tyred, unit


def on_top(s: Scene, look: int = 0) -> None:
    """Someone riding on the open top of a bus of the 1910s and 20s."""
    k = look % 6
    if k in (1, 3):
        motoring_lady(s, k)
        return
    man(
        s,
        Man(
            ((126, 100, 74), (0, 0, 0), (92, 102, 124), (0, 0, 0), (148, 140, 126), (98, 112, 94))[
                k
            ],
            ((96, 88, 80), (0, 0, 0), (84, 82, 88), (0, 0, 0), (110, 104, 100), (90, 84, 78))[k],
            ("cap", "", "fedora", "", "boater", "bowler")[k],
            ((132, 108, 78), (0, 0, 0), (92, 100, 116), (0, 0, 0), (224, 198, 136), (66, 60, 62))[
                k
            ],
            waistcoat=(228, 222, 206) if k != 2 else None,
            hair=("brown", "", "black", "", "fair", "grey")[k],
            right=(0.30, -0.04, -0.36),
            left=(0.30, -0.04, -0.38),
            seated=True,
        ),
    )


OPEN_TOPS: tuple[tuple[RGB, RGB, str, RGB, RGB], ...] = (
    ((190, 46, 40), (236, 226, 200), "CHOCOLATE", (238, 228, 198), (132, 60, 42)),
    ((60, 100, 156), (238, 230, 208), "FINE TEAS", (226, 190, 84), (48, 84, 66)),
)


def open_top(s: Scene, look: int = 0) -> None:
    """A motor bus of 1910 to the 1920s, after London's B type: the body of a horse omnibus on a
    lorry's wheels, the driver behind his bonnet and everyone else up in the wind."""
    k = look % len(OPEN_TOPS)
    paint, cream, word, board, ink = OPEN_TOPS[k]
    gloss, plain, pale = sheen(s, paint, 0.6), Paint(paint), Paint(cream)
    black = sheen(s, (54, 53, 57), 0.5)
    for side in (-1.0, 1.0):
        s.box((-2.60, 3.20), (side * 0.42 - 0.06, side * 0.42 + 0.06), (0.62, 0.82), DARK)
    wheels_at(s, (2.56,), 0.92, 0.46, pale, 0.13, 0.80, plain, spokes=12)
    wheels_at(s, (-1.40,), 1.00, 0.50, pale, 0.24, 0.80, plain, spokes=14)
    mudguard(s, [*arch_over(2.56, 0.54, 18, 152), (1.92, 0.60)], (0.50, 0.96), black, 0.02)
    old_bonnet(
        s,
        ((2.02, 0.46, 0.74, 1.46), (2.40, 0.40, 0.74, 1.42), (3.06, 0.36, 0.74, 1.36)),
        gloss,
        (2.16, 2.92),
    )
    radiator(s, 3.18, 0.40, (0.66, 1.44), Paint((176, 176, 172)))
    for side in (-1.0, 1.0):
        drum_lamp(s, (3.16, side * 0.62, 1.14), 0.13, BRASS, BRASS)
    # The saloon, drawn in under its waist.
    stations: list[tuple[float, list[Flat]]] = [
        (u, [(0.76, 0.72), (0.84, 0.80), (1.00, 1.28), (1.00, 1.42)]) for u in (-2.36, 1.20)
    ]
    hull(s, stations, gloss)
    s.box((-2.36, 1.20), (-0.98, 0.98), (1.42, 2.40), pale)
    for side in (-1.0, 1.0):
        wall = side * 0.992
        for n in range(5):
            a = -2.24 + 0.69 * n
            window = [
                (a, wall, 1.52),
                (a + 0.58, wall, 1.52),
                (a + 0.58, wall, 2.14),
                (a, wall, 2.14),
            ]
            panel(s, window, Paint(GLASS).toned(0.95 + 0.1 * (n % 2)), (0, side, 0))
        tilt = math.hypot(0.16, 0.48)
        up = (0.0, side * 0.16 / tilt, 0.45 / tilt)
        lettered(
            s,
            "MOTOR BUS",
            (-0.58, side * 0.938, 1.08),
            (side, 0, 0),
            up,
            (0.23, 0.28),
            Paint((240, 206, 110)),
            0.03,
        )
        with s.thin():
            s.bar((-2.36, wall * 1.01, 1.44), (1.20, wall * 1.01, 1.44), 0.035, plain)
    # The driver's place behind the bonnet, out in front of the saloon.
    s.box((1.20, 2.10), (-0.86, 0.86), (0.84, 0.92), DARK)
    s.box((1.22, 1.62), (-0.76, 0.76), (0.92, 1.34), plain.toned(0.9))
    cushion(s, (1.24, 1.66), (-0.72, 0.72), (1.34, 1.44), Paint((98, 66, 52)))
    s.box((1.98, 2.08), (-0.82, 0.82), (0.92, 1.52), plain)
    steering(s, 1.92, -0.34, 1.72, 0.22)
    with s.placed(1.42, -0.34, 1.44):
        chauffeur(s, k)
    # The platform, the stair and the conductor.
    s.box((-3.20, -2.34), (-0.92, 0.92), (0.46, 0.54), BOARDS)
    winding_stair(s, (-2.40, 0.10), (0.78, 0.84), (0.62, 2.46), gloss, BOARDS)
    s.bar((-3.14, -0.86, 0.54), (-3.14, -0.86, 2.44), 0.04, BRASS)
    with s.placed(-2.86, -0.46, 0.54, 200):
        man(
            s,
            Man(
                (64, 76, 104),
                (72, 70, 74),
                "peaked",
                (54, 64, 92),
                hair="brown",
                right=HELD_OUT,
                left=RAISED_HAND,
                stride=0.04,
            ),
        )
    # The open deck with its benches, its boards and its riders.
    s.box((-3.16, 1.34), (-1.04, 1.04), (2.40, 2.48), pale, BOARDS)
    for side in (-1.0, 1.0):
        sign = [
            (-2.30, side * 1.05, 2.46),
            (1.30, side * 1.05, 2.46),
            (1.30, side * 1.07, 3.12),
            (-2.30, side * 1.07, 3.12),
        ]
        panel(s, sign, Paint(board), (0, side, 0))
        panel(s, [(u, v * 0.985, z) for u, v, z in sign], Paint(board).toned(0.78), (0, -side, 0))
        lettered(
            s,
            word,
            (-0.50, side * 1.062, 2.79),
            (side, 0, 0),
            (0, side * 0.03, 0.9995),
            (2.9 / len(word) / 1.28, 0.42),
            Paint(ink),
            0.02,
        )
        with s.thin():
            for a, b in itertools.pairwise([*sign, sign[0]]):
                s.bar(a, b, 0.04, plain)
            s.bar((-3.12, side * 1.03, 3.16), (1.32, side * 1.06, 3.26), 0.03, BRASS)
            for u in (-3.12, -2.30, 1.30):
                s.bar((u, side * 1.03, 2.46), (u, side * 1.05, 3.22), 0.03, BRASS)
    front = [(1.32, -1.04, 2.46), (1.32, 1.04, 2.46), (1.34, 1.06, 3.08), (1.34, -1.06, 3.08)]
    panel(s, front, Paint(board), (1, 0, 0))
    panel(s, [(u - 0.02, v, z) for u, v, z in front], Paint(board).toned(0.78), (-1, 0, 0))
    lettered(
        s,
        "STATION",
        (1.335, 0.0, 2.77),
        (0, -1, 0),
        (0.03, 0, 0.9995),
        (0.20, 0.34),
        Paint(ink),
        0.02,
    )
    slats = Paint((176, 126, 78), Stuff.PLANKS, 0.1)
    for n in range(6):
        u = 0.84 - 0.62 * n
        for side in (-1.0, 1.0):
            v = side * 0.56
            s.box((u - 0.20, u + 0.20), (v - 0.42, v + 0.42), (2.84, 2.89), slats)
            s.box((u - 0.27, u - 0.23), (v - 0.42, v + 0.42), (2.90, 3.26), slats)
            s.bar((u, v, 2.48), (u, v, 2.84), 0.06, IRONWORK)
            for place in (-0.20, 0.20):
                turn = n * 5 + (3 if side > 0 else 0) + (1 if place > 0 else 0) + k * 2
                if turn % 4 != 1:
                    with s.placed(u - 0.04, v + place, 2.89):
                        on_top(s, turn)


COACH = Shape(
    top=(
        (-3.80, 1.10),
        (-3.76, 1.80),
        (-3.54, 2.34),
        (-3.10, 2.64),
        (-2.30, 2.78),
        (0.0, 2.82),
        (1.70, 2.76),
        (2.16, 2.56),
        (2.60, 1.66),
        (3.10, 1.54),
        (3.50, 1.38),
        (3.64, 1.22),
    ),
    waist=((-3.80, 0.96), (-3.50, 1.40), (-2.90, 1.48), (2.54, 1.50), (3.00, 1.28), (3.64, 1.08)),
    sill=((-3.80, 0.62), (-3.40, 0.44), (2.50, 0.44), (3.64, 0.56)),
    side=(
        (-3.80, 0.80),
        (-3.40, 1.04),
        (-2.80, 1.12),
        (2.10, 1.12),
        (2.60, 0.92),
        (3.10, 0.60),
        (3.64, 0.40),
    ),
    roof=(
        (-3.80, 0.60),
        (-3.10, 0.86),
        (-2.30, 0.94),
        (2.16, 0.92),
        (2.60, 0.78),
        (3.10, 0.42),
        (3.64, 0.26),
    ),
    edge=0.20,
    tucked=0.04,
)
COACHES: tuple[tuple[RGB, RGB], ...] = (
    ((236, 224, 188), (168, 48, 46)),
    ((236, 228, 200), (58, 100, 160)),
    ((232, 222, 180), (74, 124, 84)),
)


def coach(s: Scene, look: int = 0) -> None:
    """A country coach of the 1940s and 50s, after the Bedford OB: all curves, two colours parted
    by a sweep of moulding, its bonnet between its wings."""
    upper, lower = COACHES[look % len(COACHES)]
    wing = sheen(s, lower, 0.7)
    wheels_at(s, (2.66, -1.80), 1.08, 0.44, Paint((232, 224, 204)), 0.24, 0.58, CHROME)
    skin = pressed(s, COACH, sheen(s, upper, 0.6))
    skin.patch(s, (-3.74, 2.50), (0.0, FLANK), sheen(s, lower, 0.65))
    skin.patch(s, (2.50, 3.62), (0.0, CROWN + 1.0), wing)
    windows = [(-2.86 + 0.80 * n, -2.14 + 0.80 * n) for n in range(6)]
    glazed(s, skin, ((-3.40, -2.96), *windows), (2.22, 2.52), share=(0.05, 0.80))
    skin.patch(s, (-3.70, -3.56), (BROW + 0.5, CROWN + 1.0), Paint(GLASS))
    skin.patch(s, (-2.60, 1.80), (GLAZED + 0.92, GLAZED + 0.99), Paint(lower))
    skin.line(s, ((-3.50, FLANK + 0.02), (2.40, FLANK + 0.02)), 0.05, CHROME)
    for u in (1.98,):
        skin.line(s, ((u, 0.3), (u, 3.9)), 0.02, Paint(upper).toned(0.6))
    front = [(3.58, 0.60), (3.54, 0.88), (3.32, 1.08), (2.98, 1.14), (2.62, 1.12), (2.28, 0.96)]
    mudguard(s, [*front, (2.02, 0.70), (1.92, 0.48)], (0.50, 1.14), wing, 0.10, 0.12)
    rear = [
        (-1.14, 0.48),
        (-1.26, 0.76),
        (-1.50, 0.96),
        (-1.80, 1.02),
        (-2.10, 0.96),
        (-2.36, 0.76),
    ]
    mudguard(s, [*rear, (-2.48, 0.48)], (1.06, 1.18), wing, 0.05, 0.04)
    shield = [
        (3.66, v, z)
        for v, z in (
            (-0.30, 0.62),
            (0.30, 0.62),
            (0.34, 0.90),
            (0.26, 1.30),
            (0.0, 1.38),
            (-0.26, 1.30),
            (-0.34, 0.90),
        )
    ]
    panel(s, shield, CHROME, (1, 0, 0))
    with s.thin():
        for n in range(7):
            z = 0.68 + 0.085 * n
            s.bar((3.672, -0.27, z), (3.672, 0.27, z), 0.028, DARK)
    for side in (-1.0, 1.0):
        drum_lamp(s, (3.62, side * 0.80, 1.06), 0.15, wing)
        disc(s, (-3.82, side * 0.66, 0.84), 0.07, -1.0, TAIL)
    s.box((2.02, 2.16), (-0.62, 0.62), (2.60, 2.84), DARK)
    lettered(
        s,
        "TOURS",
        (2.165, 0.0, 2.72),
        (0, -1, 0),
        (0, 0, 1),
        (0.17, 0.18),
        Paint((250, 240, 206)),
        0.006,
    )
    bumper(s, 3.84, 1.04, 0.52, 1.0, thick=0.06, wrap=0.3)
    bumper(s, -3.92, 1.0, 0.54, -1.0, thick=0.06, wrap=0.3)
    plate(s, 3.90, 0.50, 1.0)
    plate(s, -3.83, 0.72, -1.0)


def _box_bus(
    high: float, long: float, half: float, waist: float, sill: float, nose: float
) -> Shape:
    """A bus as straight as a box, its front leaning back by `nose` from its waist to its roof."""
    return Shape(
        top=(
            (-long, high - 0.16),
            (-long + 0.08, high),
            (long - nose - 0.10, high),
            (long - nose, high - 0.10),
            (long - 0.02, waist + 0.12),
            (long, waist),
        ),
        waist=((-long, waist), (long - 0.02, waist), (long, waist - 0.06)),
        sill=((-long, sill), (long, sill)),
        side=((-long, half - 0.05), (-long + 0.10, half), (long - 0.16, half), (long, half - 0.08)),
        roof=((-long, half - 0.20), (long - nose, half - 0.16), (long, half - 0.16)),
        edge=0.14,
        tucked=0.01,
    )


def _bus_side(s: Scene, half: float, way: float, spans: Sequence[Flat], z: Flat, tint: RGB) -> None:
    """Panes set flush in one side of a bus, a gleam over every other one."""
    out = way * (half + 0.012)
    for n, (a, b) in enumerate(spans):
        pane = [(a, out, z[0]), (b, out, z[0]), (b, out, z[1]), (a, out, z[1])]
        panel(s, pane, Paint(tint).toned(0.96 + 0.08 * (n % 2)), (0, way, 0))
        if n % 2 == 0 and b - a > 0.4:
            m = a + (b - a) * 0.3
            edge = out * 1.004
            gleam = [
                (m, edge, z[0]),
                (m + 0.16, edge, z[0]),
                (m + 0.36, edge, z[1]),
                (m + 0.20, edge, z[1]),
            ]
            panel(s, gleam, Paint(tint).toned(1.32), (0, way, 0))


def _bus_doors(
    s: Scene,
    half: float,
    places: Sequence[float],
    z: Flat,
    frame: Paint,
    tint: RGB,
    wide: float = 1.20,
) -> None:
    """Folding doors down the right side of a bus, each in two leaves of glass."""
    out = half + 0.018
    for u in places:
        a, b = u - wide / 2, u + wide / 2
        panel(s, [(a, out, z[0]), (b, out, z[0]), (b, out, z[1]), (a, out, z[1])], frame, (0, 1, 0))
        for n in range(2):
            left = a + 0.05 + n * wide / 2
            leaf = [
                (left, out + 0.006, z[0] + 0.14),
                (left + wide / 2 - 0.10, out + 0.006, z[0] + 0.14),
                (left + wide / 2 - 0.10, out + 0.006, z[1] - 0.07),
                (left, out + 0.006, z[1] - 0.07),
            ]
            panel(s, leaf, Paint(tint).toned(1.08 + 0.12 * n), (0, 1, 0))


SQUARE_BUSES: tuple[tuple[RGB, RGB], ...] = (
    ((232, 180, 48), (232, 180, 48)),
    ((198, 62, 48), (238, 226, 196)),
    ((70, 112, 170), (236, 232, 220)),
)


def square_bus(s: Scene, look: int = 0) -> None:
    """A city bus of the 1970s and 80s, after the Ikarus that ran in every town of the East: a
    square box on wheels with a great flat windscreen and three pairs of folding doors."""
    lower, upper = SQUARE_BUSES[look % len(SQUARE_BUSES)]
    long, half, high = 4.80, 1.25, 2.98
    shape = _box_bus(high, long, half, 1.50, 0.40, 0.10)
    skin = pressed(s, shape, sheen(s, upper, 0.4))
    skin.patch(s, (-long + 0.02, long - 0.03), (0.0, FLANK + 0.5), sheen(s, lower, 0.45))
    on_wheels(s, shape, (-2.50, 2.52), 0.50, Paint((206, 206, 202)), 0.28, DARK, 0.54)
    glass = (1.46, 2.46)
    frame = Paint((58, 58, 62))
    for side in (-1.0, 1.0):
        out = side * (half + 0.008)
        band = [
            (-long + 0.14, out, 1.40),
            (long - 0.24, out, 1.40),
            (long - 0.24, out, 2.52),
            (-long + 0.14, out, 2.52),
        ]
        panel(s, band, frame, (0, side, 0))
    spans = [(-4.58 + 1.12 * n, -3.54 + 1.12 * n) for n in range(8)]
    _bus_side(s, half, -1.0, [*spans, (4.36, 4.52)], glass, GLASS)
    _bus_side(
        s, half, 1.0, ((-3.10, -2.10), (-2.0, -0.74), (0.62, 1.66), (1.76, 2.96)), glass, GLASS
    )
    _bus_doors(s, half, (-3.84, -0.06, 3.76), (0.44, 2.50), Paint((214, 214, 208)), GLASS)
    nose = long + 0.004
    screen = [
        (nose + 0.004, -1.10, 1.46),
        (nose + 0.004, 1.10, 1.46),
        (nose - 0.064, 1.04, 2.42),
        (nose - 0.064, -1.04, 2.42),
    ]
    panel(s, screen, Paint(GLASS).toned(1.15), (1, 0, 0.1))
    for a in (-0.82, 0.22):
        gleam = [
            (nose + 0.009, a, 1.46),
            (nose + 0.009, a + 0.22, 1.46),
            (nose - 0.059, a + 0.46, 2.42),
            (nose - 0.059, a + 0.24, 2.42),
        ]
        panel(s, gleam, Paint(GLASS).toned(1.5), (1, 0, 0.1))
    s.bar((nose + 0.010, 0.0, 1.46), (nose - 0.056, 0.0, 2.42), 0.05, frame)
    s.box((nose - 0.12, nose - 0.04), (-0.86, 0.86), (2.50, 2.82), DARK)
    lettered(
        s,
        "CENTRE",
        (nose - 0.04, 0.0, 2.66),
        (0, -1, 0),
        (0, 0, 1),
        (0.20, 0.22),
        Paint((252, 236, 180)),
        0.008,
    )
    panel(
        s,
        [(nose, -1.06, 0.92), (nose, 1.06, 0.92), (nose, 1.06, 1.20), (nose, -1.06, 1.20)],
        frame,
        (1, 0, 0),
    )
    for side in (-1.0, 1.0):
        for v in (0.64, 0.92):
            disc(s, (nose + 0.008, side * v, 1.06), 0.105, 1.0, LAMP)
        square_lamp(s, nose + 0.002, (0.98, 1.12), (0.78, 0.86), 1.0, AMBER)
    for way, u in ((1.0, long), (-1.0, -long)):
        s.box(
            (u - 0.10 * (way < 0), u + 0.10 * (way > 0)),
            (-1.22, 1.22),
            (0.42, 0.66),
            Paint((206, 206, 200)),
        )
        plate(s, u + way * 0.104, 0.54, way)
    back = -long - 0.004
    panel(
        s,
        [(back, -0.96, 1.62), (back, 0.96, 1.62), (back, 0.96, 2.42), (back, -0.96, 2.42)],
        Paint(GLASS),
        (-1, 0, 0),
    )
    square_lamp(s, back - 0.002, (0.92, 1.14), (0.86, 1.24), -1.0, TAIL)
    for u in (-2.6, 1.2):
        s.box((u - 0.40, u + 0.40), (-0.36, 0.36), (high, high + 0.10), Paint(upper).toned(0.9))


LOW_FLOORS: tuple[tuple[RGB, RGB], ...] = (
    ((238, 190, 50), (198, 48, 42)),
    ((236, 238, 236), (84, 168, 96)),
    ((70, 146, 196), (240, 242, 242)),
)
NIGHT_GLASS: RGB = (46, 56, 66)


def low_floor(s: Scene, look: int = 0) -> None:
    """An electric city bus of today, after the Solaris: dark glass from its nose to its tail, its
    floor a step off the road and its batteries under a fairing on its roof."""
    colour, skirt = LOW_FLOORS[look % len(LOW_FLOORS)]
    long, half, high = 5.10, 1.27, 2.86
    shape = _box_bus(high, long, half, 1.30, 0.24, 0.26)
    skin = pressed(s, shape, sheen(s, colour, 0.5))
    skin.patch(s, (-long + 0.02, long - 0.03), (0.0, 1.7), sheen(s, skirt, 0.5))
    on_wheels(s, shape, (-1.96, 2.52), 0.48, Paint((178, 182, 188)), 0.28, DARK, 0.62)
    dark = Paint((40, 46, 54))
    for side in (-1.0, 1.0):
        out = side * (half + 0.008)
        band = [
            (-long + 0.10, out, 1.12),
            (long - 0.10, out, 1.12),
            (long - 0.34, out, 2.56),
            (-long + 0.10, out, 2.56),
        ]
        panel(s, band, dark, (0, side, 0))
    spans = [(-4.92 + 1.22 * n, -3.76 + 1.22 * n) for n in range(8)]
    _bus_side(s, half, -1.0, spans, (1.20, 2.46), NIGHT_GLASS)
    _bus_side(
        s,
        half,
        1.0,
        ((-4.92, -4.36), (-2.80, -1.10), (0.80, 1.84), (1.92, 2.96)),
        (1.20, 2.46),
        NIGHT_GLASS,
    )
    _bus_doors(s, half, (-3.58, -0.14, 3.86), (0.28, 2.52), dark, NIGHT_GLASS, 1.34)
    skin.patch(
        s, (long - 0.25, long - 0.03), (BROW + 0.04, CROWN + 1.0), Paint(NIGHT_GLASS).toned(1.2)
    )
    nose = long + 0.004
    panel(
        s,
        [(nose, -1.10, 0.98), (nose, 1.10, 0.98), (nose, 1.10, 1.24), (nose, -1.10, 1.24)],
        Paint(NIGHT_GLASS),
        (1, 0, 0),
    )
    sign = [
        (long - 0.262, -0.92, 2.42),
        (long - 0.262, 0.92, 2.42),
        (long - 0.262, 0.92, 2.76),
        (long - 0.262, -0.92, 2.76),
    ]
    panel(s, [(u + 0.06, v, z) for u, v, z in sign], DARK, (1, 0, 0))
    lettered(
        s,
        "AIRPORT",
        (long - 0.20, 0.0, 2.59),
        (0, -1, 0),
        (0, 0, 1),
        (0.18, 0.22),
        Paint((255, 190, 74)),
        0.010,
    )
    for side in (-1.0, 1.0):
        lamp = [
            (nose + 0.002, side * 0.66, 0.62),
            (nose + 0.002, side * 1.12, 0.70),
            (nose + 0.002, side * 1.12, 0.86),
            (nose + 0.002, side * 0.66, 0.74),
        ]
        panel(s, lamp, LAMP, (1, 0, 0))
        s.box(
            (long - 0.06, long + 0.16), (side * 1.36 - 0.07, side * 1.36 + 0.07), (1.80, 2.16), DARK
        )
    back = -long - 0.004
    panel(
        s,
        [(back, -0.90, 1.60), (back, 0.90, 1.60), (back, 0.90, 2.36), (back, -0.90, 2.36)],
        Paint(NIGHT_GLASS),
        (-1, 0, 0),
    )
    square_lamp(s, back - 0.002, (1.00, 1.16), (0.92, 1.50), -1.0, TAIL)
    plate(s, back - 0.002, 0.62, -1.0)
    plate(s, nose + 0.004, 0.40, 1.0)
    cover = Paint(colour).toned(0.93)
    rings = [
        [(u, v, z) for u, v in ((-4.30, -0.98), (3.40, -0.98), (3.40, 0.98), (-4.30, 0.98))]
        if z < high + 0.1
        else [(u, v, z) for u, v in ((-4.10, -0.86), (3.00, -0.86), (3.00, 0.86), (-4.10, 0.86))]
        for z in (high - 0.02, high + 0.28)
    ]
    loft(s, rings, cover, (None, cover.toned(1.06)))


# The double-decker of the 1950s and 60s.

DECKERS: tuple[tuple[RGB, RGB, str, RGB, RGB], ...] = (
    ((176, 40, 36), (232, 222, 198), "FRESH MILK DAILY", (238, 226, 178), (34, 62, 104)),
    ((44, 104, 74), (234, 226, 200), "TEA AND BISCUITS", (236, 214, 150), (150, 44, 38)),
)


def decker(s: Scene, look: int = 0) -> None:
    """A double-decker bus, after the Routemaster: half a cab beside the bonnet, an open platform
    behind and a word along its side between the decks."""
    paint, cream, word, board, ink = DECKERS[look % len(DECKERS)]
    half, top = 1.22, 4.38
    body = sheen(s, paint, 0.6)
    flat_side = Paint(paint)
    s.thing()
    outline: list[Flat] = [
        (-4.12, -1.02),
        (-3.98, -half),
        (3.55, -half),
        (3.72, -1.06),
        (3.76, 0.0),
        (3.72, 1.06),
        (3.55, half),
        (-3.98, half),
        (-4.12, 1.02),
    ]

    def wall(
        z0: float,
        z1: float,
        colour: Paint | Callable[[int, int, Vec], Paint],
        points: Sequence[Flat] = tuple(outline),
    ) -> None:
        for (a, b), (c, d) in zip(points, [*points[1:], points[0]], strict=True):
            way = unit((d - b, a - c, 0.0))
            middle = ((a + c) / 2, (b + d) / 2)
            if way[0] * middle[0] + way[1] * middle[1] < 0:
                way = (-way[0], -way[1], 0.0)
            panel(
                s,
                [(a, b, z0), (c, d, z0), (c, d, z1), (a, b, z1)],
                colour if isinstance(colour, Paint) else colour(0, 0, way),
                way,
            )

    lower: list[Flat] = [(-2.95, -half), (2.42, -half), (2.42, half), (-2.95, half)]
    wall(0.34, 1.18, body, lower)
    wall(1.18, 2.02, body, lower)
    # The bonnet beside the cab, with its radiator and the mudguard over the wheel.
    nose: list[Flat] = [(2.40, -0.30), (3.62, -0.26), (3.66, 0.60), (3.60, 0.98), (2.40, 1.08)]
    wall(0.50, 1.36, body, nose)
    panel(s, [(a, b, 1.36) for a, b in nose], body(0, 0, (0.0, 0.0, 1.0)), (0, 0, 1))
    cab: list[Flat] = [(2.40, -half), (3.36, -half), (3.60, -1.04), (3.60, -0.30), (2.40, -0.30)]
    wall(0.40, 2.12, body, cab)
    for side_out, span in ((-half - 0.006, (2.62, 3.30)),):
        panel(
            s,
            [
                (span[0], side_out, 1.30),
                (span[1], side_out, 1.30),
                (span[1], side_out, 1.98),
                (span[0], side_out, 1.98),
            ],
            Paint(GLASS),
            (0, -1, 0),
        )
    panel(
        s,
        [(3.612, -0.98, 1.36), (3.612, -0.36, 1.36), (3.612, -0.36, 2.02), (3.612, -0.98, 2.02)],
        Paint(GLASS).toned(1.2),
        (1, 0, 0),
    )
    s.box((3.66, 3.69), (-0.22, 0.56), (0.62, 1.28), DARK)
    for k in range(7):
        s.bar((3.70, -0.16 + 0.11 * k, 0.64), (3.70, -0.16 + 0.11 * k, 1.26), 0.026, CHROME)
    for v in (-0.78, 0.84):
        disc(s, (3.70, v, 0.82), 0.14, 1.0, LAMP)
    # The upper deck over all of it.
    wall(2.02, 2.46, body)
    wall(2.46, 2.60, Paint(cream))
    wall(2.60, 3.02, body)
    wall(3.02, 3.80, body)
    wall(3.80, 4.05, body)
    panel(s, [(a, b, 2.02) for a, b in outline], DARK, (0, 0, -1))
    rings = []
    for share, z in ((1.0, 4.05), (0.97, 4.18), (0.86, 4.30), (0.55, top)):
        rings.append([(a * (0.97 + 0.03 * share), b * share, z) for a, b in outline])
    loft(s, rings, sheen(s, paint, 0.45), (None, Paint(paint).toned(1.05)))
    glass = Paint(GLASS)
    for side in (-1.0, 1.0):
        out = side * (half + 0.008)
        for n in range(6):
            a = -2.84 + 0.88 * n
            b = min(a + 0.80, 2.34)
            panel(
                s,
                [(a, out, 1.26), (b, out, 1.26), (b, out, 1.94), (a, out, 1.94)],
                glass.toned(0.92 + 0.1 * (n % 3)),
                (0, side, 0),
            )
        for n in range(8):
            a = -3.86 + 0.93 * n
            panel(
                s,
                [(a, out, 3.08), (a + 0.84, out, 3.08), (a + 0.84, out, 3.74), (a, out, 3.74)],
                glass.toned(0.92 + 0.1 * ((n + 1) % 3)),
                (0, side, 0),
            )
        panel(
            s,
            [(-2.9, out, 2.63), (2.2, out, 2.63), (2.2, out, 2.99), (-2.9, out, 2.99)],
            Paint(board),
            (0, side, 0),
        )
        lettered(
            s,
            word,
            (-0.35, side * (half + 0.012), 2.81),
            (side, 0, 0),
            (0, 0, 1),
            (0.22, 0.25),
            Paint(ink),
            0.006,
        )
        for at in (-2.35, 2.95):
            radius = 0.50
            if side * at > 0 and at > 0:
                wheel_out = 1.10
            else:
                wheel_out = half
            arch = [
                (
                    at + radius * 1.14 * math.cos(math.pi * k / 12),
                    side * (wheel_out + 0.01),
                    radius + radius * 1.14 * math.sin(math.pi * k / 12),
                )
                for k in range(13)
            ]
            panel(
                s,
                [
                    (at + radius * 1.14, side * (wheel_out + 0.01), 0.36),
                    *arch,
                    (at - radius * 1.14, side * (wheel_out + 0.01), 0.36),
                ],
                DARK.toned(0.7),
                (0, side, 0),
            )
            tyred(
                s,
                (at, side * (wheel_out - 0.10), radius),
                radius,
                0.24,
                Paint(paint).toned(0.9),
                CHROME,
                0.6,
                tyre=RUBBER,
            )
    # The platform behind, open on the near side, its pole and the conductor.
    s.box((-4.10, -2.95), (-1.16, 1.16), (0.34, 0.42), Paint((120, 104, 84)))
    panel(
        s,
        [(-4.10, -1.16, 0.42), (-2.95, -1.16, 0.42), (-2.95, -1.16, 2.02), (-4.10, -1.16, 2.02)],
        flat_side.toned(0.95),
        (0, -1, 0),
    )
    panel(
        s,
        [(-4.12, -1.16, 0.40), (-4.12, 0.30, 0.40), (-4.12, 0.30, 2.02), (-4.12, -1.16, 2.02)],
        body(0, 0, (-1.0, 0.0, 0.0)),
        (-1, 0, 0),
    )
    panel(
        s,
        [(-2.95, -1.1, 0.42), (-2.95, 1.1, 0.42), (-2.95, 1.1, 2.02), (-2.95, -1.1, 2.02)],
        Paint(cream).toned(0.8),
        (-1, 0, 0),
    )
    limb(s, ((-4.0, 1.10, 0.42), (-4.0, 1.10, 2.02)), (0.028, 0.028), Paint((240, 240, 236)), 6)
    for u, way, z in ((3.775, 1.0, 3.40), (-4.135, -1.0, 3.40)):
        panel(
            s,
            [
                (u, -0.98, z - 0.32),
                (u, -0.06, z - 0.32),
                (u, -0.06, z + 0.32),
                (u, -0.98, z + 0.32),
            ],
            glass.toned(1.15),
            (way, 0, 0),
        )
        panel(
            s,
            [(u, 0.06, z - 0.32), (u, 0.98, z - 0.32), (u, 0.98, z + 0.32), (u, 0.06, z + 0.32)],
            glass.toned(1.15),
            (way, 0, 0),
        )
        panel(
            s,
            [(u, -0.62, 2.52), (u, 0.62, 2.52), (u, 0.62, 2.96), (u, -0.62, 2.96)],
            DARK,
            (way, 0, 0),
        )
        lettered(
            s,
            "CITY",
            (u, 0.0, 2.74),
            (0, -way, 0),
            (0, 0, 1),
            (0.16, 0.26),
            Paint((246, 240, 220)),
            0.01,
        )
