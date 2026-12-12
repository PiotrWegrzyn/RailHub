"""The oil well, built as a lit model in metres (railroads.ui.pixel.art.lit_scene) after the first
rigs of Oil Creek in Pennsylvania: a tall open derrick of pine over the well, the walking beam that
pumps it rocking on its post, worked by a band wheel and a belt from the engine in a boarded house
at the end of the line, and the well's gas burning at a standpipe.

It is told by its derrick against the sky and by black crude: led by a pipe to a vat, what runs over
glistening in a pit that gives back the derrick's legs, soaked into the ground round the well, and
drawn off into blue barrels with white heads, as oil was sold in. It stands on the land's own
ground, trodden bare only where its people walk. u runs along the line of the rig and v out from it
towards the viewer, from the middle of the well's two sixths of its hex."""

import itertools
import math
import random
from collections.abc import Sequence

from railroads.ui.pixel.art.estates import _smoke
from railroads.ui.pixel.art.farms import _laid
from railroads.ui.pixel.art.harbour import IRON, WEATHERED, Wall, person
from railroads.ui.pixel.art.lit_farmsteads import ACROSS, UP, _over
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Part, Scene, Stuff, Vec, drawn, lit
from railroads.ui.pixel.art.mirror_works import kept_in
from railroads.ui.pixel.art.painter import Painter, Sprite, drawn_at, fineness, ground_turn
from railroads.ui.pixel.art.parts import SCALE
from railroads.ui.pixel.art.station_parts import walls

# Crude gives back less of the sky and of what stands round it than water does: CRUDE_OWN of what
# it shows is its own black.
CRUDE_OWN = 0.8
CRUDE = Paint((20, 17, 17), Stuff.POOL, CRUDE_OWN)
SOAKED = Paint((64, 51, 42), Stuff.YARD, 1.5)

# The timbers of a rig: sawn pine weathered by the sun, darker on the sides away from the viewer so
# the near ones stand out before them, and black where crude has run.
RIG = Paint((190, 150, 102), Stuff.TIMBER)
FAR_RIG = Paint((132, 102, 72), Stuff.TIMBER)
OILED = Paint((74, 58, 47), Stuff.TIMBER)
RIG_FLOOR = Paint((128, 102, 76), Stuff.PLANKS, 0.3)
OLD_BOARDS = Paint((146, 112, 80), Stuff.BOARDS, 0.3)
ROOF_BOARDS = Paint((118, 112, 106), Stuff.BOARDS, 0.34)
BELT = Paint((92, 62, 44))
RUSTY = Paint((122, 74, 52), Stuff.STEEL)
SHADE = Paint((38, 32, 30))

# How far from the middle of the well its shadow shows, in metres across v and along u: a little past
# its two sixths of the hex, on which the derrick's does not end.
SHADOW_ROOM: Flat = (16.2, 18.7)

FLAME = (Paint((244, 128, 40)), Paint((255, 226, 130)))
# Barrels of oil: staves in the blue of the rare tier oil is of (railroads.sim.ports.TIER_COLOURS),
# darkened, as Standard Oil's were, and white heads.
BLUE_STAVES = Paint((64, 108, 168), Stuff.BOARDS, 0.17)
WHITE_HEAD = Paint((228, 224, 212))
HOOP = Paint((58, 54, 54))
TANK_STAVES = Paint((166, 124, 82), Stuff.BOARDS, 0.26)


# Round timbers, pipes and wheels.


def _pole(
    s: Scene,
    a: Sequence[float],
    b: Sequence[float],
    thick: Flat,
    paint: Paint,
    cap: Paint | None = None,
    sides: int = 8,
) -> None:
    """A round log or pipe from `a` to `b`, leaning any way, its radius `thick[0]` at `a` and
    `thick[1]` at `b`, closed at `b` in `cap`."""
    d = [q - p for p, q in zip(a, b, strict=True)]
    long = math.hypot(*d)
    d = [x / long for x in d]
    ref = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
    p = _cross(d, ref)
    size = math.hypot(*p)
    p = [x / size for x in p]
    q = _cross(d, p)

    def rim(middle: Sequence[float], radius: float, turn: float) -> Vec:
        c, n = radius * math.cos(turn), radius * math.sin(turn)
        return tuple(m + c * x + n * y for m, x, y in zip(middle, p, q, strict=True))  # type: ignore[return-value]

    turns = [2 * math.pi * k / sides for k in range(sides + 1)]
    for one, two in itertools.pairwise(turns):
        out = rim((0.0, 0.0, 0.0), 1.0, (one + two) / 2)
        corners = [rim(a, thick[0], one), rim(b, thick[1], one)]
        corners += [rim(b, thick[1], two), rim(a, thick[0], two)]
        s.face(corners, paint, out)
    s.face([rim(b, thick[1], turn) for turn in turns[:-1]], cap or paint, d)


def _cross(a: Sequence[float], b: Sequence[float]) -> list[float]:
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _big_wheel(s: Scene, radius: float, wide: float, paint: Paint, spokes: int = 6) -> None:
    """A wooden wheel with a broad rim, standing along u about its axle at the middle."""
    rim, steps = 0.17 * radius, 20
    ring = [
        (math.cos(2 * math.pi * k / steps), math.sin(2 * math.pi * k / steps))
        for k in range(steps + 1)
    ]
    for (c0, n0), (c1, n1) in itertools.pairwise(ring):
        for r, way in ((radius, 1.0), (radius - rim, -1.0)):
            corners = [(r * c0, v, r * n0) for v in (-wide / 2, wide / 2)]
            corners += [(r * c1, v, r * n1) for v in (wide / 2, -wide / 2)]
            s.face(corners, paint.toned(0.9), (way * (c0 + c1), 0.0, way * (n0 + n1)))
        for side in (-1.0, 1.0):
            v = side * wide / 2
            corners = [(radius * c0, v, radius * n0), (radius * c1, v, radius * n1)]
            corners += [
                ((radius - rim) * c, v, (radius - rim) * n) for c, n in ((c1, n1), (c0, n0))
            ]
            s.face(corners, paint, (0.0, side, 0.0))
    for k in range(spokes):
        c, n = math.cos(math.pi * k / spokes), math.sin(math.pi * k / spokes)
        r = radius - rim / 2
        s.bar((-r * c, 0.0, -r * n), (r * c, 0.0, r * n), wide * 0.45, paint.toned(0.82), 0.2)
    _pole(s, (0.0, -wide * 0.8, 0.0), (0.0, wide * 0.8, 0.0), (0.2, 0.2), IRON)


# Barrels, vats and pits.


def _barrel(s: Scene, size: float = 1.25) -> None:
    """A barrel of oil standing on its end, its staves blue and its head white."""
    r, h = 0.34 * size, 0.95 * size
    s.lathe([(0.0, r * 0.84), (h / 2, r), (h, r * 0.84)], BLUE_STAVES, WHITE_HEAD, sides=12)
    for at in (0.16, 0.84):
        wide = r * (0.84 + 0.16 * (1 - abs(at - 0.5) * 2)) + 0.02
        s.lathe([(h * at - 0.05, wide), (h * at + 0.05, wide)], HOOP, sides=12)


def _barrel_lying(s: Scene, size: float = 1.25) -> None:
    """A barrel of oil on its side along u, its white heads to either end."""
    r, h = 0.34 * size, 0.95 * size
    sections = (-h / 2, 0.84 * r), (0.0, r), (h / 2, 0.84 * r)
    ring = [(math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)) for k in range(13)]
    skin = [[(u, wide * c, r + wide * z) for c, z in ring] for u, wide in sections]
    s.skin(skin, BLUE_STAVES, (0.0, r))
    for end, way in ((0, -1.0), (2, 1.0)):
        s.face(skin[end][:-1], WHITE_HEAD, (way, 0.0, 0.0), (0.0, 1.0, 0.0))
    for at in (-0.33, 0.33):
        wide = r * (1 - 0.32 * abs(at)) + 0.02
        hoop = [
            [(u, wide * c, r + wide * z) for c, z in ring] for u in (h * at - 0.05, h * at + 0.05)
        ]
        s.skin(hoop, HOOP, (0.0, r))


def _stack(s: Scene, rows: Sequence[int], size: float = 1.25) -> None:
    """Barrels lying side by side along v, their heads to +u, `rows` of them from the ground up."""
    step = 0.70 * size
    for tier, count in enumerate(rows):
        for k in range(count):
            with s.placed(0.0, (k - (count - 1) / 2) * step, tier * 0.59 * size):
                _barrel_lying(s, size)


def _vat(s: Scene, radius: float, high: float, full: float = 0.4) -> None:
    """An open vat of staves in iron hoops on sills, `full` metres short of brimming with crude."""
    for v in (-0.6 * radius, 0.0, 0.6 * radius):
        reach = math.sqrt(radius**2 - v**2) + 0.15
        s.box((-reach, reach), (v - 0.15, v + 0.15), (0.0, 0.22), OILED)
    foot, inner = 0.22, radius - 0.16
    s.thing()
    s.lathe([(foot, radius), (high, radius * 0.97)], TANK_STAVES, sides=28)
    for k in range(4):
        z = foot + (high - foot) * (0.08 + 0.28 * k)
        r = radius * (1 - 0.03 * (z - foot) / (high - foot)) + 0.03
        s.lathe([(z - 0.07, r), (z + 0.07, r)], HOOP, sides=28)
    ring = [(math.cos(2 * math.pi * k / 28), math.sin(2 * math.pi * k / 28)) for k in range(29)]
    for (c0, n0), (c1, n1) in itertools.pairwise(ring):
        outer = radius * 0.97
        rim = [(outer * c0, outer * n0, high), (outer * c1, outer * n1, high)]
        rim += [(inner * c1, inner * n1, high), (inner * c0, inner * n0, high)]
        s.face(rim, TANK_STAVES.toned(1.1), (0.0, 0.0, 1.0))
        wall = [(inner * c0, inner * n0, high - full), (inner * c1, inner * n1, high - full)]
        wall += [(inner * c1, inner * n1, high), (inner * c0, inner * n0, high)]
        s.face(wall, OILED.toned(0.8), (-(c0 + c1), -(n0 + n1), 0.0))
    s.face([(inner * c, inner * n, high - full) for c, n in ring[:-1]], CRUDE, (0, 0, 1), (1, 0, 0))


def _pit(s: Scene, long: float, wide: float) -> None:
    """A pit of crude dug in the ground within a low rim of planks, brimming and glossy."""
    a, b, rim, level = long / 2, wide / 2, 0.5, 0.3
    for u, v in (((-a, a), (b - 0.16, b)), ((-a, a), (-b, 0.16 - b))):
        s.box(u, v, (0.0, rim), OILED.toned(1.25))
    for u, v in (((a - 0.16, a), (-b, b)), ((-a, 0.16 - a), (-b, b))):
        s.box(u, v, (0.0, rim), OILED.toned(1.25))
    for u in (-a, -a / 3, a / 3, a):
        for v in (-b, b):
            s.box((u - 0.12, u + 0.12), (v - 0.12, v + 0.12), (0.0, rim + 0.16), OILED)
    a, b = a - 0.16, b - 0.16
    s.face([(-a, -b, level), (a, -b, level), (a, b, level), (-a, b, level)], CRUDE, (0, 0, 1))


# The derrick, the beam that pumps its well and the house of the engine working it.

# The four sides of a derrick by the corners they join, the near ones first.
SIDES = (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)))
DERRICK_HIGH, DERRICK_FOOT, DERRICK_TOP = 21.0, 3.1, 0.72
GIRTS = (0.5, 5.4, 9.0, 12.1, 14.8, 17.1, 19.1, DERRICK_HIGH)


def _derrick(s: Scene) -> None:
    """A derrick of four tall legs braced by boards crossing between girts, open at its foot where
    the men work, on a floor of planks, the crown pulley its rope runs over on top."""

    def spot(corner: tuple[int, int], z: float) -> Vec:
        half = DERRICK_FOOT + (DERRICK_TOP - DERRICK_FOOT) * z / DERRICK_HIGH
        return corner[0] * half, corner[1] * half, z

    s.box((-3.7, 3.7), (-3.7, 3.7), (0.0, 0.5), RIG_FLOOR)
    for number, (a, b) in enumerate(SIDES):
        wood = RIG if number < 2 else FAR_RIG
        with s.thin():
            for k, (low, high) in enumerate(itertools.pairwise(GIRTS)):
                tones = [0.90 + 0.05 * ((3 * k + 2 * number + n) % 4) for n in range(3)]
                s.bar(spot(a, high), spot(b, high), 0.12, wood.toned(tones[0] + 0.06), 0.34)
                if k == 0:
                    continue
                s.bar(spot(a, low), spot(b, high), 0.10, wood.toned(tones[1]), 0.25)
                s.bar(spot(b, low), spot(a, high), 0.10, wood.toned(tones[2]), 0.25)
    for corner, _ in SIDES:
        wood = FAR_RIG if corner == (-1, -1) else RIG
        for low, high, tone in ((0.5, 2.3, 0.52), (2.3, 3.6, 0.74), (3.6, DERRICK_HIGH, 1.0)):
            s.bar(spot(corner, low), spot(corner, high), 0.44, wood.toned(tone))
    top = DERRICK_HIGH
    s.thing()
    s.box((-1.15, 1.15), (-1.15, 1.15), (top, top + 0.22), RIG_FLOOR.toned(1.2))
    for v in (-0.3, 0.3):
        s.box((-0.95, 0.95), (v - 0.1, v + 0.1), (top + 0.22, top + 0.62), RIG)
    with s.placed(0.0, 0.0, top + 0.85):
        _big_wheel(s, 0.62, 0.22, IRON, 3)


def _walking_beam(s: Scene, post: float, wheel: float) -> None:
    """The walking beam rocking on its samson post at u = `post`, one end over the well at u = 0,
    the other pulled by the crank of the band wheel at u = `wheel`."""
    head, tail = (-0.3, 0.0, 5.05), (wheel + 0.1, 0.0, 3.75)
    share = (post - head[0]) / (tail[0] - head[0])
    pivot = head[2] + (tail[2] - head[2]) * share
    s.box((2.6, wheel + 1.4), (-0.3, 0.3), (0.0, 0.45), RIG.toned(0.8))
    for v in (-0.46, 0.46):
        s.bar((post, v, 0.45), (post, v, pivot - 0.35), 0.4, RIG)
        for du in (-1.7, 1.7):
            s.bar((post + du, v, 0.45), (post, v, pivot - 1.2), 0.22, RIG.toned(0.9))
    s.box((post - 0.3, post + 0.3), (-0.62, 0.62), (pivot - 0.62, pivot - 0.32), IRON)
    s.thing()
    s.bar(head, tail, 0.5, RIG.toned(1.06), 0.78)
    for at in (0.04, 0.5, 0.95):
        one, two = (
            [p + (q - p) * t for p, q in zip(head, tail, strict=True)]
            for t in (at - 0.012, at + 0.012)
        )
        s.bar(one, two, 0.56, IRON, 0.86)
    _pole(s, (0.0, 0.0, 0.5), (0.0, 0.0, 1.5), (0.24, 0.24), IRON)
    _pole(s, (0.0, 0.0, 1.5), (0.0, 0.0, 4.75), (0.06, 0.06), IRON)
    with s.placed(wheel, 0.75, 1.85):
        _big_wheel(s, 1.62, 0.42, RIG)
    crank = (wheel - 0.35, 0.0, 1.25)
    s.bar((wheel, 0.2, 1.85), (crank[0], 0.2, crank[2]), 0.14, IRON, 0.26)
    s.bar(crank, (wheel - 0.1, 0.0, tail[2] - 0.2), 0.16, RIG, 0.24)
    for v in (0.3, 1.2):
        s.bar((wheel, v, 0.0), (wheel, v, 2.0), 0.3, RIG.toned(0.8))


def _engine_house(s: Scene, u: Flat, v: Flat) -> None:
    """The boarded house of the engine, its door open on the dark and a window by it, under a roof
    of boards with an iron stack."""
    eaves, ridge = 2.75, 4.6
    s.thing()
    s.box(u, v, (0.0, eaves), OLD_BOARDS)
    front, end = walls(s, u, v)[:2]
    _open_door(front, 1.5, 1.5, 2.2)
    _window(front, 4.1, 1.1)
    _window(end, (v[1] - v[0]) / 2, 1.1)
    s.gable(u, v, (eaves, ridge), ROOF_BOARDS, OLD_BOARDS, 0.45, 0.35)
    _verges(s, u, v, (eaves, ridge), 0.45, 0.35, OLD_BOARDS.toned(0.8))
    at = u[1] - 1.4, (v[0] + v[1]) / 2 - 0.9
    _smokestack(s, at, (3.2, 8.4))


def _verges(s: Scene, u: Flat, v: Flat, z: Flat, over: float, ends: float, paint: Paint) -> None:
    """Boards up the edges of a pitched roof (Scene.gable) at its gables."""
    (eaves, ridge), middle, half = z, (v[0] + v[1]) / 2, (v[1] - v[0]) / 2
    fall = (ridge - eaves) / half
    for at in (u[0] - ends, u[1] + ends):
        for side in (-1.0, 1.0):
            foot = (at, middle + side * (half + over), eaves - over * fall - 0.1)
            s.bar(foot, (at, middle, ridge - 0.1), 0.1, paint, 0.3)


def _smokestack(s: Scene, at: Flat, z: Flat, radius: float = 0.27) -> None:
    """A rusty iron stack with a collar at its head."""
    low, top = z
    s.thing()
    s.lathe([(low, radius), (top, radius)], RUSTY, SHADE, at, 10)
    s.lathe([(top - 0.3, radius + 0.08), (top, radius + 0.08)], RUSTY.toned(0.8), SHADE, at, 10)


def _open_door(wall: Wall, at: float, wide: float, high: float) -> None:
    """A doorway open on the dark within, its door of boards swung back along the wall."""
    wall.patch((at - wide / 2 - 0.12, at + wide / 2 + 0.12), (0.0, high + 0.14), WEATHERED, 0.04)
    wall.patch((at - wide / 2, at + wide / 2), (0.0, high), SHADE, 0.06)
    leaf = (at + wide / 2 + 0.06, at + wide * 1.5)
    wall.block(leaf, (0.08, high), 0.12, OLD_BOARDS.toned(1.12))


def _window(wall: Wall, at: float, low: float) -> None:
    """A small window of four panes."""
    pane = Paint((214, 204, 182), Stuff.WINDOW, 2, 2)
    wall.patch((at - 0.5, at + 0.5), (low, low + 1.0), pane, 0.05)


def rig(s: Scene) -> None:
    """An open derrick with its walking beam and engine house in one line, a pipe leading its
    crude to a vat the barrels are filled from, and what runs over glistening in a pit."""
    with s.placed(-6.5, -3.0):
        _derrick(s)
        _walking_beam(s, 4.5, 8.6)
        for z in ((3.3, 2.2), (0.35, 1.2)):
            s.bar((8.6, 0.75, z[0]), (12.2, 0.75, z[1]), 0.34, BELT, 0.06)
        _engine_house(s, (11.0, 16.9), (-2.5, 2.2))
    with s.placed(-11.4, -2.0):
        _gas_flare(s, 5.2)
    with s.placed(-4.9, 7.3):
        _pit(s, 6.6, 4.2)
    _flow_line(s, ((-6.5, -3.0, 1.2), (-6.5, 2.7, 1.2), (4.6, 2.7, 1.2), (4.6, 5.0, 3.5)))
    with s.placed(5.6, 6.6):
        _vat(s, 2.5, 3.2)
    with s.placed(0.9, 8.8, 0.0, 62):
        _stack(s, (4, 3, 2))
    for u, v in ((4.5, 10.2), (5.5, 10.0), (3.6, 10.6)):
        with s.placed(u, v):
            _barrel(s)
    with s.placed(-0.6, 5.0, 0.0, 200):
        person(s, 2)
    with s.placed(2.6, 9.4, 0.0, 30):
        person(s, 1)


def _gas_flare(s: Scene, high: float) -> None:
    """The well's gas burning at the head of an iron standpipe."""
    s.lathe([(0.0, 0.3), (0.3, 0.3), (0.34, 0.13), (high, 0.11)], IRON, IRON, sides=8)
    s.lathe([(high - 0.3, 0.2), (high, 0.2)], IRON, SHADE, sides=8)
    flame = [(0.0, 0.16), (0.5, 0.42), (1.0, 0.36), (1.7, 0.16), (2.4, 0.0)]
    heart = [(0.0, 0.14), (0.45, 0.30), (0.9, 0.22), (1.5, 0.0)]
    with s.thin(), s.shadeless():
        with s.placed(0.0, 0.0, high, lean=8):
            s.lathe(flame, FLAME[0], sides=10)
        # The pale heart of the flame stands out of it towards the viewer, as it glows through it.
        with s.placed(0.16, 0.30, high, lean=4):
            s.lathe(heart, FLAME[1], sides=10)


def _flow_line(s: Scene, points: Sequence[Vec], radius: float = 0.14) -> None:
    """An iron pipe through `points`, a collar at each bend, on posts where it runs level."""
    for a, b in itertools.pairwise(points):
        _pole(s, a, b, (radius, radius), IRON)
        if a[2] == b[2]:
            count = max(1, round(math.dist(a, b) / 3.2))
            for k in range(count):
                t = (k + 0.5) / count
                u, v = (p + (q - p) * t for p, q in zip(a[:2], b[:2], strict=True))
                s.box((u - 0.12, u + 0.12), (v - 0.12, v + 0.12), (0.0, a[2] - radius), OILED)
    for u, v, z in points[1:-1]:
        _pole(s, (u, v, z - 0.2), (u, v, z + 0.2), (radius + 0.08, radius + 0.08), IRON)


# Where the ground is trodden bare, in rounds of earth (u, v, r) `r` metres across, where crude has
# soaked into it, in patches (u, v, long, wide), and the head of the stack its smoke drifts from.
TRODDEN = (
    (-6.8, -2.4, 5.0),
    (-10.8, -1.8, 1.4),
    (-4.8, 4.6, 4.0),
    (-1.0, 7.0, 3.4),
    (2.6, 6.6, 3.6),
    (5.0, 7.0, 3.4),
    (1.0, 0.6, 3.2),
    (6.0, 1.6, 3.0),
)
SOAKED_AT = ((-5.4, 1.8, 6.4, 5.0), (-4.7, 7.2, 8.2, 5.6), (5.0, 7.2, 7.4, 6.2))
STACK_AT: Vec = (9.0, -4.05, 8.4)


def oil_well() -> Sprite:
    """The oil well (rig), its model lit and laid over its trodden earth, its smoke over it."""
    s = Scene()
    with s.lying():
        for u, v, long, wide in SOAKED_AT:
            a, b = long / 2, wide / 2
            corners = [(u - a, v - b, 0.01), (u + a, v - b, 0.01)]
            s.face([*corners, (u + a, v + b, 0.01), (u - a, v + b, 0.01)], SOAKED, (0, 0, 1))
    rig(s)
    heading = 45 + ground_turn()
    model = kept_in(drawn(lit(s, heading), Part.WHOLE), SHADOW_ROOM)
    with drawn_at(fineness() * SCALE):
        ground = Painter(42, 34, (21, 20))
        cos, sin = math.cos(math.radians(heading)), math.sin(math.radians(heading))
        blobs = []
        for u, v, r in TRODDEN:
            x, y, far = (cos * u - sin * v) * ACROSS, (sin * u + cos * v) * ACROSS / 2, r * ACROSS
            blobs.append((x - far, y - far / 2, x + far, y + far / 2))
        _laid(ground, blobs, "earth", 0.62, 0.5)
        haze = Painter(60, 54, (30, 34))
        u, v, z = STACK_AT
        x, y = (cos * u - sin * v) * ACROSS, (sin * u + cos * v) * ACROSS / 2 - z * UP
        _smoke(haze, x, y, random.Random(7))
    return _over((ground.sprite(), model, haze.sprite()))
