"""The mega oil refinery, built as a lit model in metres (railroads.ui.pixel.art.lit_scene): a
refinery of today after the one at Gdańsk, whose silver columns stand ringed with yellow rails
among steelwork painted blue, stacks striped red and white and a flare burning on a lattice tower.

The crude waits in a black tank under a dome of aluminium panes. Furnaces heat it, the tallest
column and the fat one beside it part it, and the cracker, two great vessels in a blue frame, breaks
up what is too heavy. Pipes on a long rack under a row of fans take all of it to white tanks and to
the stand where road tankers fill.

u runs along the front of the works and v out from it towards the viewer, from the middle of the
hex."""

import itertools
import math
from collections.abc import Sequence

from railroads.ui.pixel.art.harbour import person
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.oil_parts import (
    BLACK,
    BLACK_PLATES,
    Flame,
    Metal,
    Plume,
    Worn,
    barrel_stack,
    gallery,
    ladder,
    pipe,
    ribbed_dome,
    ring_rail,
    shiny_ball,
    spot,
    tank_stair,
    turned,
)
from railroads.ui.pixel.art.station_parts import Sash, walls, window

SILVER = Metal(Paint((172, 179, 187)), 0.85)
DULL_SILVER = Metal(Paint((156, 162, 168)), 0.5)
CREAM_STEEL = Metal(Paint((206, 196, 170), Stuff.PLASTER), 0.35)
WHITE_TANK = Metal(Paint((222, 224, 222), Stuff.PLATES, 0.0, 2.0), 0.35)
STEEL_BLUE = Paint((44, 88, 152))
BLUE = Paint((52, 98, 168))
YELLOW = Paint((232, 178, 46))
GRATING = Paint((122, 126, 130), Stuff.PLANKS, 0.25)
RED = Metal(Paint((190, 54, 44)), 0.25)
WHITE = Metal(Paint((232, 230, 224)), 0.25)
AMBER_PIPE = Metal(Paint((222, 152, 52)), 0.5)
LAGGED = Metal(Paint((208, 211, 214)), 0.5)
CONCRETE = Paint((182, 177, 166), Stuff.PLASTER)
FAN = Paint((54, 58, 64))
ALUMINIUM = Metal(Paint((206, 212, 214)), 0.5)
RIB = Paint((150, 156, 160))
OFFICE = Paint((232, 230, 222), Stuff.PLASTER)
GLASS_BAND = Sash(Paint((206, 214, 220)), (8, 1))

GRAVEL = Paint((150, 142, 126), Stuff.GRAVEL)
EARTH = Paint((136, 114, 84), Stuff.EARTH)
ASPHALT = Paint((86, 86, 88), Stuff.ASPHALT)
STAIN = Paint((46, 40, 36), Stuff.ASPHALT)

RACK_V: Flat = (-7.6, -3.4)
RACK_U: Flat = (-19.5, 21.0)
RACK_LEVELS = (4.6, 7.2)


# The columns.


def _column(
    s: Scene,
    at: Flat,
    radius: float,
    high: float,
    galleries: Sequence[tuple[float, float, float]],
    metal: Metal = SILVER,
    overhead: float | None = None,
) -> None:
    """A distillation column on a skirt: strapped, domed, ringed with galleries (how high, and from
    which turn to which), a caged ladder between them, and the pipe from its head running down its
    side at the turn `overhead`."""
    s.thing()
    u, v = at
    with s.placed(u, v):
        turned(
            s,
            [(0.0, radius + 0.7), (0.5, radius + 0.7)],
            Metal(CONCRETE, 0.0),
            sides=24,
            cap=CONCRETE,
        )
        turned(s, [(0.5, radius + 0.22), (2.8, radius), (high, radius)], metal, sides=32)
        for k in range(1, round(high / 2.1)):
            z = 2.1 * k + 1.0
            turned(
                s, [(z, radius + 0.035), (z + 0.12, radius + 0.035)], metal.toned(0.84), sides=32
            )
        head = [
            (high + 0.62 * radius * math.sin(t), radius * math.cos(t))
            for t in (math.pi / 2 * k / 5 for k in range(6))
        ]
        turned(s, head, metal, sides=32)
        for z, a, b in galleries:
            gallery(s, radius, z, (a, b), GRATING, YELLOW)
        levels = [2.0, *(z for z, _, _ in galleries)]
        for k, (low, top) in enumerate(itertools.pairwise(levels)):
            ladder(
                s,
                _out(radius + 0.35, 100.0 if k % 2 else 60.0),
                (low, top + 1.0),
                100.0 if k % 2 else 60.0,
                YELLOW,
            )
        top = high + 0.62 * radius
        if overhead is not None:
            a, b = _out(radius + 1.75, overhead)
            thick = max(0.26, radius * 0.2)
            spots = [(0.0, 0.0, top - 0.2), (0.0, 0.0, top + 1.6), (a, b, top + 1.6), (a, b, 7.4)]
            pipe(s, spots, thick, LAGGED, bend=1.3, sides=12, flanges=(6.0, 16.0, 28.0))


def _out(reach: float, turn: float) -> Flat:
    return reach * math.cos(math.radians(turn)), reach * math.sin(math.radians(turn))


def _fat_column(s: Scene) -> None:
    """The vacuum column: a fat belly between two necks, strapped and ringed, standing on legs of
    steel."""
    s.thing()
    with s.placed(8.8, -15.4):
        shape = [(6.2, 1.9), (9.0, 1.9), (11.4, 3.7), (27.0, 3.7), (29.6, 2.3), (34.5, 2.3)]
        turned(s, shape, SILVER, sides=36)
        turned(
            s,
            [
                (34.5 + 1.4 * math.sin(t), 2.3 * math.cos(t))
                for t in (math.pi / 2 * k / 5 for k in range(6))
            ],
            SILVER,
            sides=36,
        )
        for z in (12.6, 14.8, 17.0, 19.2, 21.4, 23.6, 25.8):
            turned(s, [(z, 3.74), (z + 0.14, 3.74)], SILVER.toned(0.84), sides=36)
        for k in range(8):
            c, n = _out(2.7, 45.0 * k + 22.5)
            s.box((c - 0.2, c + 0.2), (n - 0.2, n + 0.2), (0.0, 9.6), STEEL_BLUE)
        for z in (3.4, 6.4):
            turned(s, [(z, 2.9), (z + 0.3, 2.9)], Metal(STEEL_BLUE, 0.1), sides=8)
        for z, radius, a, b in (
            (11.2, 3.7, -60.0, 200.0),
            (19.8, 3.7, -40.0, 220.0),
            (28.4, 2.9, 0.0, 360.0),
            (34.2, 2.3, 0.0, 360.0),
        ):
            gallery(s, radius, z, (a, b), GRATING, YELLOW)
        ladder(s, _out(4.05, 70.0), (11.2, 20.8), 70.0, YELLOW)
        ladder(s, _out(4.05, 100.0), (19.8, 29.4), 100.0, YELLOW)
        pipe(
            s,
            [(0.0, 0.0, 35.4), (0.0, 0.0, 37.4), (-4.9, 2.6, 37.4), (-4.9, 2.6, 8.0)],
            0.75,
            LAGGED,
            bend=2.0,
            sides=14,
            flanges=(8.0, 18.0, 28.0),
        )


def _columns(s: Scene) -> None:
    """The columns, the tallest in the middle of them."""
    _column(
        s,
        (-9.8, -20.6),
        1.25,
        30.0,
        ((9.5, -30, 190), (18.0, -10, 230), (29.2, 0, 360)),
        overhead=170.0,
    )
    _column(
        s,
        (4.6, -23.2),
        1.35,
        37.0,
        ((14.0, -30, 190), (25.0, -10, 230), (36.2, 0, 360)),
        DULL_SILVER,
        200.0,
    )
    _column(
        s,
        (-2.6, -17.6),
        2.5,
        50.0,
        (
            (8.5, -40, 200),
            (16.0, -20, 240),
            (23.5, -50, 190),
            (31.0, -20, 240),
            (38.5, -50, 190),
            (49.0, 0, 360),
        ),
        overhead=150.0,
    )
    _fat_column(s)
    _column(
        s,
        (15.6, -19.4),
        1.5,
        33.0,
        ((11.0, -40, 200), (21.0, -20, 230), (32.2, 0, 360)),
        overhead=20.0,
    )


# The stacks, the furnaces and the flare.


def _striped_stack(s: Scene, at: Flat, high: float, radius: float) -> None:
    """A tall stack striped red and white from half its height up, railed near its head."""
    s.thing()
    with s.placed(*at):
        turned(
            s,
            [(0.0, radius + 0.9), (0.8, radius + 0.9)],
            Metal(CONCRETE, 0.0),
            sides=20,
            cap=CONCRETE,
        )

        def wide(z: float) -> float:
            return radius * (1 - 0.30 * z / high)

        bands = 7
        low = high * 0.30
        turned(s, [(0.8, radius * 1.12), (3.0, wide(3.0)), (low, wide(low))], DULL_SILVER, sides=24)
        for k in range(bands):
            a, b = (low + (high - low) * (k + e) / bands for e in (0, 1))
            metal = RED if (bands - 1 - k) % 2 == 0 else WHITE
            turned(
                s,
                [(a, wide(a)), (b, wide(b))],
                metal,
                sides=24,
                cap=Paint((34, 30, 30)) if k == bands - 1 else None,
            )
        for z in (low, high - 2.6):
            gallery(s, wide(z), z, (0.0, 360.0), GRATING, YELLOW, out=1.0)
        ladder(s, _out(radius + 0.2, 60.0), (3.0, high - 1.6), 60.0, YELLOW)


def _furnace(s: Scene, at: Flat) -> None:
    """A furnace: a box of silver sheets in a frame of blue steel on short legs, its upper part
    narrower under a short stack, burners glowing through its peepholes."""
    s.thing()
    with s.placed(*at):
        a, b = 3.6, 2.5
        for u in (-a, 0.0, a):
            for v in (-b, b):
                s.box((u - 0.22, u + 0.22), (v - 0.22, v + 0.22), (0.0, 11.2), STEEL_BLUE)
        s.box((-a, a), (-b, b), (2.0, 11.0), DULL_SILVER.paint)
        for z in (2.0, 6.4, 10.8):
            s.box((-a - 0.1, a + 0.1), (b, b + 0.2), (z, z + 0.3), STEEL_BLUE)
            s.box((a, a + 0.2), (-b - 0.1, b + 0.1), (z, z + 0.3), STEEL_BLUE)
        with s.thin():
            for z in (3.4, 4.8):
                for u in (-2.7, -0.9, 0.9, 2.7):
                    s.box((u - 0.24, u + 0.24), (b, b + 0.06), (z, z + 0.45), Paint((250, 158, 58)))
        s.prism(
            [(-1.9, -1.5), (1.9, -1.5), (1.9, 1.5), (-1.9, 1.5)],
            (11.0, 14.6),
            DULL_SILVER.paint.toned(1.08),
        )
        turned(
            s, [(14.6, 1.3), (15.8, 0.85), (24.0, 0.8)], SILVER, sides=18, cap=Paint((34, 30, 30))
        )
        gallery(s, 0.8, 21.6, (0.0, 360.0), GRATING, YELLOW, out=0.9)
        for _side in (-1.0, 1.0):
            with s.thin():
                for z in (7.4, 8.0):
                    s.bar((-a, b + 1.0, z), (a, b + 1.0, z), 0.09, YELLOW)
        s.box((-a, a), (b, b + 1.05), (6.7, 6.85), GRATING)


FLARE_AT: Flat = (-23.4, -6.7)
FLARE_HIGH = 58.0


def _flare(s: Scene) -> None:
    """The flare: a lattice tower striped red and white, narrowing as it rises round the silver pipe
    it stays, with a railed head."""
    s.thing()
    with s.placed(*FLARE_AT):
        panels = 10

        def half(z: float) -> float:
            return 3.2 - 2.4 * (z / FLARE_HIGH) ** 0.8

        rungs = [FLARE_HIGH * (k / panels) ** 0.94 for k in range(panels + 1)]
        for k, (low, top) in enumerate(itertools.pairwise(rungs)):
            paint = (RED if k % 2 else WHITE).paint
            a, b = half(low), half(top)
            corners = ((1, 1), (1, -1), (-1, -1), (-1, 1))
            for (i, j), (m, n) in zip(corners, (*corners[1:], corners[0]), strict=True):
                s.bar((i * a, j * a, low), (i * b, j * b, top), 0.30, paint)
                with s.thin():
                    s.bar((i * a, j * a, low), (m * b, n * b, top), 0.17, paint)
                    s.bar((m * a, n * a, low), (i * b, j * b, top), 0.17, paint)
                    s.bar((i * b, j * b, top), (m * b, n * b, top), 0.2, paint)
        for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            u, v = i * half(0.0), j * half(0.0)
            s.box((u - 0.5, u + 0.5), (v - 0.5, v + 0.5), (0.0, 0.5), CONCRETE)
        turned(s, [(0.0, 0.55), (FLARE_HIGH + 2.2, 0.5)], SILVER, sides=16)
        s.box((-1.3, 1.3), (-1.3, 1.3), (FLARE_HIGH - 0.2, FLARE_HIGH), GRATING)
        ring_rail(s, 1.3, FLARE_HIGH, YELLOW)
        turned(s, [(FLARE_HIGH + 2.2, 0.8), (FLARE_HIGH + 3.4, 0.7)], BLACK, sides=14)
        pipe(
            s,
            [(0.0, 0.4, 3.0), (0.0, 4.4, 3.0), (3.0, 4.4, 3.0), (6.4, 3.8, RACK_LEVELS[0])],
            0.4,
            SILVER,
            sides=12,
        )


# The cracker.


def _cracker(s: Scene) -> None:
    """The cracker: a broad vessel on a cone in a blue steel frame, a slimmer one standing higher
    beside it, thick slanting pipes between the two, galleries and stairs all round."""
    s.thing()
    with s.placed(20.3, -8.95):
        a, b = 5.2, 4.4
        levels = (8.0, 15.0, 22.0, 29.0)
        for u in (-a, 0.6, a):
            for v in (-b, b):
                high = levels[-1] if u < 1 else levels[-2]
                s.box((u - 0.28, u + 0.28), (v - 0.28, v + 0.28), (0.0, high), STEEL_BLUE)
        for k, z in enumerate(levels):
            right = a if k < 3 else 0.6
            for v in (-b, b):
                s.box((-a, right), (v - 0.2, v + 0.2), (z - 0.5, z), STEEL_BLUE)
            for u in (-a, right):
                s.box((u - 0.2, u + 0.2), (-b, b), (z - 0.5, z), STEEL_BLUE)
            s.box((-a, right), (b - 1.1, b + 0.3), (z, z + 0.12), GRATING)
            s.box((right - 1.1, right + 0.3), (-b, b), (z, z + 0.12), GRATING)
            with s.thin():
                for up in (0.6, 1.15):
                    s.bar((-a, b + 0.25, z + up), (right + 0.25, b + 0.25, z + up), 0.1, YELLOW)
                    s.bar((right + 0.25, b + 0.25, z + up), (right + 0.25, -b, z + up), 0.1, YELLOW)
                for j in range(8):
                    at = -a + (right + a) * j / 7
                    s.bar((at, b + 0.25, z), (at, b + 0.25, z + 1.15), 0.1, YELLOW)
        with s.thin():
            for low, top in itertools.pairwise((0.0, *levels[:3])):
                s.bar((0.6, b, low), (a, b, top - 0.5), 0.22, STEEL_BLUE)
                s.bar((a, b, low), (a, -b, top - 0.5), 0.22, STEEL_BLUE)
        with s.placed(-1.9, -0.6):
            body = [(6.0, 0.9), (11.5, 3.3), (26.5, 3.3), (29.4, 2.0), (30.4, 1.2)]
            turned(s, body, CREAM_STEEL, sides=36, cap=CREAM_STEEL.paint)
            for z in (12.4, 15.2, 18.0, 20.8, 23.6, 26.2):
                turned(s, [(z, 3.36), (z + 0.25, 3.36)], CREAM_STEEL.toned(0.82), sides=36)
            gallery(s, 3.3, 25.0, (0.0, 360.0), GRATING, YELLOW)
        with s.placed(3.3, -0.8):
            body = [(9.6, 0.7), (12.6, 1.9), (30.0, 1.9), (31.6, 1.3), (39.0, 1.3)]
            turned(s, body, SILVER, sides=28)
            turned(
                s,
                [
                    (39.0 + 0.9 * math.sin(t), 1.3 * math.cos(t))
                    for t in (math.pi / 2 * k / 4 for k in range(5))
                ],
                SILVER,
                sides=28,
            )
            for z in (30.4, 38.4):
                gallery(s, 1.9 if z < 31 else 1.3, z, (0.0, 360.0), GRATING, YELLOW)
            ladder(s, (0.4, 2.0), (22.0, 39.4), 90.0, YELLOW)
        pipe(
            s,
            [(-1.9, -0.6, 30.0), (-1.9, -0.6, 34.6), (3.3, -0.8, 34.6)],
            0.75,
            CREAM_STEEL,
            bend=1.8,
            sides=14,
        )
        pipe(
            s,
            [(3.3, -0.8, 10.4), (3.3, -0.4, 7.0), (-1.9, -0.2, 3.6), (-1.9, -0.4, 6.6)],
            0.8,
            CREAM_STEEL,
            bend=1.5,
            sides=14,
        )
        pipe(
            s,
            [(3.3, -0.8, 39.4), (3.3, -0.8, 42.0), (3.3, 5.6, 42.0), (3.3, 5.6, 8.0)],
            0.5,
            LAGGED,
            bend=1.7,
            sides=12,
            flanges=(12.0, 22.0, 32.0),
        )
        flip = False
        for low, top in itertools.pairwise((0.0, *levels[:3])):
            start, end = (b - 0.4, -b + 1.4) if not flip else (-b + 1.4, b - 0.4)
            steps = 16
            for k in range(steps):
                at, z = (
                    start + (end - start) * (k + 0.5) / steps,
                    low + (top - low) * (k + 1) / steps,
                )
                s.box((a + 0.5, a + 1.5), (at - 0.22, at + 0.22), (z - 0.1, z), GRATING)
            with s.thin():
                for side in (a + 0.5, a + 1.5):
                    s.bar((side, start, low + 1.1), (side, end, top + 1.1), 0.1, YELLOW)
                    s.bar((side, start, low), (side, end, top), 0.2, STEEL_BLUE)
            flip = not flip


# The pipes.


def _rack(s: Scene) -> None:
    """The pipe rack the length of the works: frames of blue steel carrying two decks of pipes,
    silver, white, black and amber, under a row of fans."""
    s.thing()
    (u0, u1), (v0, v1) = RACK_U, RACK_V
    count = 7
    for k in range(count + 1):
        u = u0 + (u1 - u0) * k / count
        for v in RACK_V:
            s.box((u - 0.2, u + 0.2), (v - 0.2, v + 0.2), (0.0, RACK_LEVELS[1] + 1.9), STEEL_BLUE)
        for z in (*RACK_LEVELS, RACK_LEVELS[1] + 1.9):
            s.box((u - 0.16, u + 0.16), (v0, v1), (z - 0.4, z), STEEL_BLUE)
    metals = (
        (SILVER, 0.34), (AMBER_PIPE, 0.30), (LAGGED, 0.42),
        (BLACK, 0.34), (SILVER, 0.28), (AMBER_PIPE, 0.24),
    )  # fmt: skip
    for deck, z in enumerate(RACK_LEVELS):
        v = v1 - 0.45
        for k in range(len(metals)):
            metal, r = metals[(k + 2 * deck) % len(metals)]
            v -= r
            pipe(
                s,
                [(u0 - 0.5, v, z + r), (u1 + 0.5, v, z + r)],
                r,
                metal,
                sides=12,
                flanges=(6.0 + 2 * k, 21.0 + k, 33.0 + k),
            )
            v -= r + 0.06
    top = RACK_LEVELS[1] + 1.9
    for k in range(count - 1):
        a = u0 + (u1 - u0) * (k + 0.06) / count
        b = u0 + (u1 - u0) * (k + 0.94) / count
        s.box(
            (a, b),
            (v0 - 0.3, v1 + 0.3),
            (top, top + 1.1),
            DULL_SILVER.paint,
            DULL_SILVER.paint.toned(1.06),
        )
        for at in (a + (b - a) * 0.27, a + (b - a) * 0.73):
            middle = (v0 + v1) / 2
            turned(s, [(top + 1.1, 1.14), (top + 1.6, 1.06)], DULL_SILVER, (at, middle), 20, FAN)
            with s.thin():
                for turn in range(4):
                    c, n = _out(0.95, 45.0 * turn + 20 * k)
                    s.bar(
                        (at - c, middle - n, top + 1.63),
                        (at + c, middle + n, top + 1.63),
                        0.16,
                        Paint((168, 172, 176)),
                    )


def _links(s: Scene) -> None:
    """The pipes from the columns, the furnaces and the cracker down into the rack, and from it to
    the tanks."""
    z = RACK_LEVELS[1] + 0.6
    for spots, r, metal in (
        (
            [(-6.9, -15.4, 7.4), (-6.9, -9.4, 7.4), (-6.9, -8.2, 7.4), (-6.9, -6.6, 7.4)],
            0.5,
            LAGGED,
        ),
        ([(-1.0, -15.4, 5.4), (-1.0, -9.6, 5.4), (-1.0, -6.6, 5.4)], 0.4, SILVER),
        (
            [(2.6, -15.4, 3.0), (2.6, -9.6, 3.0), (2.6, -9.6, 5.2), (2.6, -6.8, 5.2)],
            0.34,
            AMBER_PIPE,
        ),
        ([(3.9, -12.8, 8.0), (3.9, -9.6, 8.0), (3.9, -6.6, 8.0)], 0.6, LAGGED),
        ([(12.6, -13.4, 6.4), (12.6, -9.4, 6.4), (12.6, -6.6, z)], 0.36, BLACK),
        ([(15.0, -8.0, 9.0), (13.6, -6.0, 8.0)], 0.4, SILVER),
    ):
        pipe(s, spots, r, metal, sides=12, flanges=(2.6,))
    pipe(
        s,
        [(-12.2, -4.0, 5.0), (-12.2, 0.6, 5.0), (-12.2, 0.6, 1.2), (-12.2, 4.4, 1.2)],
        0.42,
        BLACK,
        sides=12,
        flanges=(2.0, 6.0),
    )
    for at, metal in ((0.8, AMBER_PIPE), (1.9, SILVER)):
        pipe(
            s,
            [
                (at, -4.2, 5.0),
                (at, -0.8, 5.0),
                (at, -0.8, 1.0),
                (at, 14.6, 1.0),
                (at + 3.6, 14.6, 1.0),
            ],
            0.28,
            metal,
            sides=12,
            flanges=(2.0, 8.0, 14.0, 20.0),
        )


# The tanks.


CRUDE_AT: Flat = (-15.8, 11.4)


def _crude_tank(s: Scene) -> None:
    """The crude tank: black plates under a pale dome of aluminium panes, a band of the works' blue
    round its head, a stair up its side."""
    with s.placed(*CRUDE_AT):
        r, high = 8.8, 8.6
        s.lathe([(0.0, r + 0.7), (0.4, r + 0.7)], CONCRETE, CONCRETE.toned(1.05), sides=48)
        turned(s, [(0.4, r), (high, r)], BLACK_PLATES, sides=72)
        turned(s, [(high - 1.5, r + 0.06), (high - 0.5, r + 0.06)], Metal(BLUE, 0.3), sides=72)
        turned(s, [(high - 0.2, r + 0.3), (high + 0.05, r + 0.3)], DULL_SILVER, sides=72)
        s.thing()
        ribbed_dome(s, r + 0.25, (high, high + 2.9), ALUMINIUM, RIB, 6)
        turned(
            s, [(high + 2.7, 0.8), (high + 3.4, 0.7)], DULL_SILVER, sides=12, cap=DULL_SILVER.paint
        )
        ring_rail(s, r + 0.15, high + 0.05, YELLOW, every=1.8)
        tank_stair(s, r + 0.05, (0.2, high), (16.0, 86.0), GRATING, YELLOW)


def _white_tank(s: Scene, at: Flat, r: float, high: float, band: Paint) -> None:
    """A white tank for what the works makes, a band round it in the colour of what it holds."""
    with s.placed(*at):
        s.lathe([(0.0, r + 0.5), (0.35, r + 0.5)], CONCRETE, CONCRETE.toned(1.05), sides=40)
        turned(s, [(0.35, r), (high, r)], WHITE_TANK, sides=56)
        turned(s, [(high * 0.62, r + 0.05), (high * 0.78, r + 0.05)], Metal(band, 0.3), sides=56)
        s.thing()
        turned(s, [(high - 0.1, r + 0.2), (high + 0.1, r + 0.2)], DULL_SILVER, sides=56)
        turned(
            s,
            [(high + 0.1, r + 0.1), (high + 0.9, r * 0.55), (high + 1.25, 0.0)],
            Metal(Paint((226, 227, 224), Stuff.PLASTER), 0.0),
            sides=48,
        )
        ring_rail(s, r + 0.05, high + 0.1, YELLOW, every=1.6)
        tank_stair(s, r + 0.04, (0.2, high), (20.0, 130.0), GRATING, YELLOW, 0.85)


def _ball_tank(s: Scene, at: Flat, r: float) -> None:
    """A ball of white steel for gas under pressure on a ring of legs, a band round its middle and a
    stair over it."""
    with s.placed(*at):
        middle = r + 2.2
        for k in range(8):
            u, v = _out(r * 0.94, 45.0 * k + 22.5)
            turned(s, [(0.0, 0.32), (middle, 0.28)], Metal(Paint((214, 216, 214)), 0.3), (u, v), 10)
        with s.thin():
            for k in range(8):
                (a, b), (c, d) = _out(r * 0.94, 45.0 * k + 22.5), _out(r * 0.94, 45.0 * k + 67.5)
                s.bar((a, b, 0.5), (c, d, middle - 1.4), 0.12, Paint((196, 198, 198)))
                s.bar((c, d, 0.5), (a, b, middle - 1.4), 0.12, Paint((196, 198, 198)))
        s.thing()
        shiny_ball(s, r, middle, Metal(Paint((222, 224, 222)), 0.75), 40)
        turned(
            s, [(middle - 0.32, r + 0.04), (middle + 0.32, r + 0.04)], Metal(BLUE, 0.3), sides=40
        )
        gallery(s, 0.7, middle + r - 0.1, (0.0, 360.0), GRATING, YELLOW, out=1.0)
        steps = 20
        path: list[Vec] = []
        for k in range(steps + 1):
            t = math.radians(8 + 74 * k / steps)
            turn = 40.0 + 70.0 * k / steps
            c, n = _out((r + 0.35) * math.cos(t), turn)
            path.append((c, n, middle + (r + 0.35) * math.sin(t)))
        with s.thin():
            for p, q in itertools.pairwise(path):
                s.bar(p, q, 0.5, GRATING, 0.14)
                s.bar((*p[:2], p[2] + 1.0), (*q[:2], q[2] + 1.0), 0.1, YELLOW)


# The front.


def tanker(s: Scene, tank: Metal, cab: Paint) -> None:
    """A road tanker of today, its cab towards u: a long oval tank on three axles behind a tall flat
    cab."""
    with s.placed(scale=1.1):
        dark = Paint((44, 46, 50))
        s.box((-6.6, 4.4), (-0.5, 0.5), (0.75, 1.05), dark)
        for at in (-5.6, -4.4, -3.2, 1.4, 3.6):
            for side in (-1.0, 1.0):
                with s.placed(at, side, 0.52, roll=-90):
                    s.lathe(
                        [(-0.2, 0.52), (0.2, 0.52)],
                        Paint((36, 36, 38)),
                        Paint((52, 52, 54)),
                        sides=14,
                    )
                    s.lathe(
                        [(0.2, 0.26), (0.23, 0.26)],
                        Paint((176, 180, 184)),
                        Paint((176, 180, 184)),
                        sides=10,
                    )
        with s.placed(0.0, 0.0, 2.15):
            pipe(s, [(-6.8, 0.0, 0.0), (2.0, 0.0, 0.0)], 1.16, tank, sides=24)
            for at in (-6.75, -3.9, -1.0, 1.95):
                pipe(
                    s,
                    [(at - 0.07, 0.0, 0.0), (at + 0.07, 0.0, 0.0)],
                    1.21,
                    tank.toned(0.82),
                    sides=24,
                )
            for at in (-5.2, -2.4, 0.4):
                s.lathe([(1.1, 0.3), (1.32, 0.3)], dark, dark, at=(at, 0.0), sides=10)
        s.box((2.6, 4.5), (-1.15, 1.15), (0.9, 2.2), cab)
        s.box((2.6, 4.46), (-1.12, 1.12), (2.2, 3.1), Paint((176, 196, 208), Stuff.WINDOW, 1, 1))
        s.box((2.6, 4.4), (-1.15, 1.15), (3.1, 3.4), cab.toned(1.08))
        s.box((4.5, 4.58), (-1.0, 1.0), (0.95, 1.5), Paint((200, 204, 206)))


def _loading(s: Scene) -> None:
    """The loading stand: a flat roof edged in blue over two lanes with filling arms, and road
    tankers under it and waiting."""
    u0, u1, v0, v1 = 4.6, 17.4, 11.8, 20.6
    for u in (u0 + 0.8, (u0 + u1) / 2, u1 - 0.8):
        for v in (v0 + 0.5, v1 - 0.5):
            s.box((u - 0.2, u + 0.2), (v - 0.2, v + 0.2), (0.0, 5.6), STEEL_BLUE)
    s.thing()
    s.box((u0, u1), (v0, v1), (5.6, 6.5), BLUE, Paint((214, 216, 214), Stuff.SEAMED, 0.9))
    s.box(
        (u0 + 0.5, u1 - 0.5),
        (v0 + 0.5, v1 - 0.5),
        (6.5, 6.62),
        Paint((206, 208, 206), Stuff.SEAMED, 0.9),
    )
    with s.placed(10.6, 22.8, 0.03, 0):
        tanker(s, Metal(Paint((214, 148, 52)), 0.5), STEEL_BLUE)
    with s.placed(9.8, 17.6, 0.03, 0):
        tanker(s, SILVER, STEEL_BLUE)
    with s.placed(-2.2, 23.4, 0.03, 48):
        tanker(s, SILVER, Paint((226, 226, 220)))


def _control_room(s: Scene) -> None:
    """The control room: a low white block with a band of windows round it under a flat roof."""
    s.thing()
    u, v = (20.4, 27.0), (2.4, 8.6)
    s.box(u, v, (0.0, 0.4), CONCRETE)
    s.box(u, v, (0.4, 4.2), OFFICE)
    front, end, _, _ = walls(s, u, v)
    for wall in (front, end):
        window(wall, wall.long / 2, 1.7, wall.long - 1.2, 1.3, GLASS_BAND)
        wall.block((-0.1, wall.long + 0.1), (4.2, 4.9), 0.2, BLUE)
    s.box(
        (u[0] - 0.1, u[1] + 0.1),
        (v[0] - 0.1, v[1] + 0.1),
        (4.2, 4.75),
        BLUE,
        Paint((196, 194, 186), Stuff.PLASTER),
    )
    s.box((22.0, 23.6), (4.2, 5.6), (4.75, 5.7), DULL_SILVER.paint)


def _life(s: Scene) -> None:
    with s.placed(19.4, 12.6, 0.02, 90):
        barrel_stack(s, 5, 3, 1)
    for u, v, turn, look in (
        (4.0, 25.6, 100, 0),
        (16.8, 24.4, 200, 1),
        (-5.4, 20.6, 40, 2),
        (3.6, 9.0, 80, 4),
        (19.0, 1.0, 150, 0),
    ):
        with s.placed(u, v, 0.03, turn):
            person(s, look)


def crackers(s: Scene) -> None:
    """The mega refinery."""
    _flare(s)
    _striped_stack(s, (-16.6, -19.4), 58.0, 1.7)
    _columns(s)
    _striped_stack(s, (10.6, -24.0), 48.0, 1.5)
    _furnace(s, (-13.0, -13.2))
    _cracker(s)
    _rack(s)
    _links(s)
    _crude_tank(s)
    _white_tank(s, (-2.8, 6.4), 4.5, 9.4, Paint((218, 146, 44)))
    _white_tank(s, (7.6, 4.4), 3.9, 8.4, BLUE)
    _ball_tank(s, (15.6, 4.2), 3.7)
    _control_room(s)
    _loading(s)
    _life(s)


PLUMES: tuple[Plume, ...] = (
    Plume((-16.6, -19.4, 58.4), (226, 228, 230), 8.5, 3.6, (0.9, 2.3), 0.5),
    Plume((10.6, -24.0, 48.4), (226, 228, 230), 6.5, 3.0, (0.8, 2.0), 0.4),
)
FLAMES = (Flame((*FLARE_AT, FLARE_HIGH + 3.3), 9.8, 1.8),)

GROUND = (
    Worn(
        GRAVEL,
        (
            (-16.0, -17.0, 18.0, -17.0, 7.5),
            (-19.0, -6.0, 21.0, -5.0, 5.0),
            (2.0, 5.0, 16.0, 4.0, 6.0),
            spot(*CRUDE_AT, 10.4),
            spot(*FLARE_AT, 4.4),
            spot(23.0, 5.0, 5.4),
        ),
        1.5,
    ),
    Worn(
        ASPHALT,
        (
            (-4.0, 27.4, 2.0, 22.4, 2.6),
            (1.0, 22.4, 19.0, 22.6, 2.7),
            (4.0, 17.4, 18.0, 17.4, 2.4),
            (18.6, 22.0, 18.6, 16.0, 2.2),
            (2.6, 22.0, 2.6, 17.0, 2.2),
        ),
        0.35,
    ),
    Worn(
        STAIN,
        (spot(9.0, 17.8, 1.0), spot(8.4, 22.8, 0.9), spot(-8.0, -9.6, 1.1), spot(6.0, -10.6, 1.3)),
        0.7,
        0.6,
    ),
)
