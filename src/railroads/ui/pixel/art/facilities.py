"""The facilities that stand on the map beside a station (railroads.sim.facilities), built as
small lit models (railroads.ui.pixel.art.built) like the stations, at the houses' one scale: an
engine shed of each level after a real one of its size and era, the doors of its stalls where
trains stand in them (railroads.sim.sheds), round its turntable and by its lead track:

- level 1, a small timber shed of three roads under three slate gables with louvred smoke vents
  along their ridges and a brick fitters' lean-to, a timber coaling stage, a timber water tank on
  its trestle, a water crane, an enginemen's cabin, an ash pit and a hand-turned turntable;
- level 2, a brick half-roundhouse of six stalls behind round-arched doorways with fanlights,
  louvred vents along its ridge, a smoke jack over every stall and rooflights behind, a brick
  water tower under an open iron tank, a brick coal stage with its hand cranes, a water crane,
  an ash pit and an engine waiting on an open road off the turntable;
- level 3, a full roundhouse of nine stalls behind wide glazed doors, a clerestory round its
  roof, tall smoke jacks and rows of rooflights, an office and stores at its ends, a concrete
  coaling tower over an open road of its own off the turntable, a water tank on a steel trestle
  and an electric turntable under its gallows;

tank engines standing in some stalls and on the turntable, tubs of ash, lamps and stacks of
sleepers about them, and, once the station puts one up, a sand drying house with its raised
sand bin and pipe over the lead; drawn turned towards each way its lead can run
(SHED_HEADINGS). It fills its cell as a building taking the whole cell does, inside the road and
railing round it (YARD_END), and nothing tall stands near enough to the turntable to hide it or
the stalls' doors from any way. Cattle pens, no longer put on the map, are a small fenced pen and shed.

Models are in cells, u and v across the ground and z up; their parts are built in metres and
scaled to cells (M, H)."""

import itertools
import math
from collections.abc import Callable
from dataclasses import replace
from functools import partial

from railroads.sim.sheds import (
    BUILT,
    ROUNDHOUSE_SIZE,
    STALL_FROM,
    STALL_HEADINGS,
    STALL_TO,
    TURNTABLE,
    TURNTABLE_RADIUS,
)
from railroads.ui.pixel.art.built import (
    cone,
    dome,
    gable_roof,
    lathe,
    modelled,
    paddock,
    spot,
    stretched,
    tall,
    upright,
    walls,
    wide,
)
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.painter import RGB, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, SCALE
from railroads.ui.pixel.models import Face, Model

Point = tuple[float, float]
Vec3 = tuple[float, float, float]

STRAW: RGB = (204, 178, 98)
TIMBER: RGB = (200, 178, 134)
TIMBER_TRIM: RGB = (104, 66, 44)
STONE: RGB = (196, 188, 172)
SOOT_BRICK: RGB = (142, 72, 54)
SOOTED: RGB = (98, 58, 48)
DRESSING: RGB = (214, 194, 152)
SLATE: RGB = (76, 82, 96)
RIDGE: RGB = (58, 62, 72)
BOARDS: RGB = (104, 76, 56)
BATTEN: RGB = (78, 56, 42)
TRIM: RGB = (228, 220, 198)
DOOR_RED: RGB = (128, 52, 42)
DOOR_GREEN: RGB = (56, 92, 68)
INSIDE: RGB = (30, 27, 27)
REVEAL: RGB = (88, 52, 44)
PANE: RGB = (66, 82, 98)
GLASS: RGB = (150, 176, 194)
FRAME_WHITE: RGB = (234, 234, 228)
DOOR_GREY: RGB = (62, 70, 70)
IRON: RGB = (56, 60, 64)
SOOT: RGB = (50, 46, 44)
IRON_GREEN: RGB = (46, 62, 54)
TANK_IRON: RGB = (76, 88, 84)
WATER: RGB = (40, 56, 66)
CONCRETE: RGB = (176, 172, 162)
STAIN: RGB = (128, 124, 116)
COAL: RGB = (26, 26, 30)
ASH: RGB = (134, 130, 124)
CINDERS: RGB = (104, 98, 88)
WORN: RGB = (88, 82, 74)
OIL: RGB = (62, 58, 54)
SAND: RGB = (214, 186, 118)
DECK: RGB = (124, 100, 76)
POST: RGB = (92, 70, 52)
SLEEPER: RGB = (66, 50, 38)
ENGINE: RGB = (36, 36, 40)
SMOKEBOX: RGB = (28, 28, 31)
WHEEL: RGB = (44, 44, 48)
BUFFER_BEAM: RGB = (184, 38, 32)
BRASS: RGB = (208, 168, 84)
STEEL: RGB = (150, 150, 156)
LAMP: RGB = (250, 230, 160)
GLOW: RGB = (236, 126, 52)
SMOKE: RGB = (214, 214, 218)
LEATHER: RGB = (72, 52, 40)
WICKER: RGB = (150, 118, 72)
CRATE: RGB = (156, 108, 62)
PIT: RGB = (74, 70, 66)
PIT_FLOOR: RGB = (56, 54, 52)
# The track drawn in a shed's yard, as track on the map is (railroads.ui.pixel.track_art.LOOK):
# dark sleepers under cream rails on brown ballast.
SHOULDER: RGB = (88, 68, 50)
BALLAST: RGB = (120, 96, 70)
SLEEPERS: RGB = (44, 30, 22)
RAIL_FOOT: RGB = (26, 22, 20)
RAIL_HEAD: RGB = (236, 232, 218)

# The roundhouse, its lead track running out along u, built to the measures trains stand in it by
# (railroads.sim.sheds): where its lead track ends, at the edge of its cell, where track laid to it
# joins.
LEAD_END = 0.5 / ROUNDHOUSE_SIZE
# How far out from the middle of its cell the shed's yard reaches, in its own cells: no further
# than a building's foot, inside the railing round the cell; its lead's rails alone run on to the
# edge.
YARD_END = FOOT_REACH / 2 / ROUNDHOUSE_SIZE - 0.015
# The ways an engine shed is drawn turned, its lead track running that way on the map, in
# degrees from the map's x axis: every way a cell beside it lies on hexes and on squares.
SHED_HEADINGS = tuple(range(0, 360, 30))
# How much smaller cattle pens are drawn than built.
PENS_SIZE = 0.6

# A metre across the ground and a metre up in the roundhouse's cells, at the houses' one scale
# (railroads.ui.pixel.art.parts.METRE drawn at SCALE), so a shed stands beside a house as a real
# one would.
M = wide(METRE * SCALE) * math.sqrt(2) / ROUNDHOUSE_SIZE
H = tall(METRE * SCALE)
# The roundhouse's measures in metres: how far from the turntable's middle its stalls' doors and
# backs are, how deep a stall is and how big the turntable, and how much a stall widens: each is
# a slice of the fan round the turntable, as wide as the angle between stalls.
DOORS = STALL_FROM / M
BACKS = STALL_TO / M
DEPTH = BACKS - DOORS
TABLE = TURNTABLE_RADIUS / M
SPREAD = math.tan((STALL_HEADINGS[1] - STALL_HEADINGS[0]) / 2)
# How far out of a wall, in metres, what lies on it stands: a frame, then the glass in it.
LIFT = 0.07
# Track in the roundhouse's cells, as on the map (railroads.ui.pixel.track_art): half its gauge,
# half its bed and shoulders, half a sleeper's length and width and how far apart sleepers lie.
GAUGE = 0.0116 / ROUNDHOUSE_SIZE
BED = 0.0249 / ROUNDHOUSE_SIZE
SHOULDERS = 0.0364 / ROUNDHOUSE_SIZE
SLEEPER_HALF = (0.0196 / ROUNDHOUSE_SIZE, 0.0019 / ROUNDHOUSE_SIZE)
SLEEPER_GAP = 0.0078 / ROUNDHOUSE_SIZE
# Where the first level's shed's front wall stands, along u: halfway between its middle stall's
# door and its outer ones', which stand a little further forward round the turntable.
SHED_FRONT = TURNTABLE[0] - STALL_FROM * (1 + math.cos(STALL_HEADINGS[1] - STALL_HEADINGS[0])) / 2
# How far apart its three roads are at their doors, in metres.
ROADS = DOORS * math.sin(STALL_HEADINGS[1] - STALL_HEADINGS[0])
# How long the first level's shed is, in metres.
SHED_LENGTH = 15.0
# Where the sand drying house stands by the lead, along u: out by the edge of the cell, where it
# hides nothing of the turntable or the stalls' doors.
SAND_HOUSE = 0.28
# The third level's open road off the turntable to its coaling tower, at its angle from the lead,
# and how far the road runs from the turntable's middle and the tower stands; and where its water
# tank stands, at its angle and distance from the turntable's middle: both off to the sides of
# the lead by the edge of the yard, low enough to hide nothing of the turntable from any way.
COAL_ROAD = math.radians(40)
COAL_ROAD_END = 0.345
COALING_TOWER = 0.272
WATER_TANK = (math.radians(-45), 0.3)
# Where the second level's water tower stands, the same way, beside its last stall.
WATER_TOWER = (math.radians(-80), 0.285)
# The stalls an engine stands in at each level, among those trains take last.
PARKED = {1: (5,), 2: (2, 7), 3: (0, 7, 8)}


def _turned_into(m: Model, part: Model, angle: float, du: float, dv: float) -> None:
    """Adds `part`, turned `angle` radians about its origin and moved to (du, dv), to `m`."""
    c, s = math.cos(angle), math.sin(angle)
    for face in part.faces:
        corners = [(u * c - v * s + du, u * s + v * c + dv, z) for u, v, z in face.corners]
        nu, nv, nz = face.normal
        m.faces.append(
            replace(face, corners=corners, normal=(nu * c - nv * s, nu * s + nv * c, nz))
        )
    for (u0, u1), (v0, v1) in part.footprints:
        points = [(u * c - v * s + du, u * s + v * c + dv) for u in (u0, u1) for v in (v0, v1)]
        us, vs = zip(*points, strict=True)
        m.footprints.append(((min(us), max(us)), (min(vs), max(vs))))


def _put(m: Model, part: Model, angle: float, at: Point, shadow: bool = False) -> None:
    """Adds `part`, built in metres, to `m` in cells, turned `angle` radians and standing at
    `at`, casting the shed's soft shadow if `shadow`, as only its halls do."""
    if not shadow:
        part.footprints = []
    _turned_into(m, stretched(part, M, H), angle, *at)


def _round(angle: float, radius: float) -> Point:
    """The point `radius` out from the turntable's middle at `angle`."""
    return TURNTABLE[0] + radius * math.cos(angle), TURNTABLE[1] + radius * math.sin(angle)


def _normal(corners: list[Vec3]) -> Vec3:
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners[:3]
    ux, uy, uz = bx - ax, by - ay, bz - az
    vx, vy, vz = cx - ax, cy - ay, cz - az
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / length, ny / length, nz / length


def _quad(m: Model, corners: list[Vec3], color: RGB, out: Vec3) -> None:
    """A flat face through `corners`, lit as facing `out`'s way."""
    if m.skipping:
        return
    nx, ny, nz = _normal(corners)
    if nx * out[0] + ny * out[1] + nz * out[2] < 0:
        nx, ny, nz = -nx, -ny, -nz
    m.faces.append(Face(corners, color, (nx, ny, nz)))


def _flat(m: Model, points: list[Point], color: RGB, z: float) -> None:
    """A patch lying on the ground through `points`, `z` up."""
    if not m.skipping:
        m.faces.append(Face([(u, v, z) for u, v in points], color, (0.0, 0.0, 1.0)))


def _disc(m: Model, middle: Point, radius: float, color: RGB, z: float, sides: int = 32) -> None:
    """A round patch lying on the ground."""
    u, v = middle
    _flat(
        m,
        [
            (
                u + radius * math.cos(2 * math.pi * k / sides),
                v + radius * math.sin(2 * math.pi * k / sides),
            )
            for k in range(sides)
        ],
        color,
        z,
    )


def _strip(m: Model, a: Point, b: Point, half: float, color: RGB, z: float) -> None:
    """A flat strip `half` either side of the line from `a` to `b`, `z` above the ground."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va) or 1.0
    nu, nv = -(vb - va) / length * half, (ub - ua) / length * half
    _flat(
        m,
        [(ua + nu, va + nv), (ub + nu, vb + nv), (ub - nu, vb - nv), (ua - nu, va - nv)],
        color,
        z,
    )


def _rod(m: Model, a: Vec3, b: Vec3, half: float, color: RGB) -> None:
    """A square rod `half` either side of the straight line from `a` to `b`, sloping as it
    likes."""
    (au, av, az), (bu, bv, bz) = a, b
    du, dv, dz = bu - au, bv - av, bz - az
    length = math.sqrt(du * du + dv * dv + dz * dz) or 1.0
    du, dv, dz = du / length, dv / length, dz / length
    side = (-dv, du, 0.0) if abs(dz) < 0.999 else (1.0, 0.0, 0.0)
    norm = math.hypot(side[0], side[1]) or 1.0
    side = (side[0] / norm * half, side[1] / norm * half, 0.0)
    up = (
        dv * side[2] - dz * side[1],
        dz * side[0] - du * side[2],
        du * side[1] - dv * side[0],
    )
    scale = half / (math.sqrt(up[0] ** 2 + up[1] ** 2 + up[2] ** 2) or 1.0)
    up = (up[0] * scale, up[1] * scale, up[2] * scale)

    def at(p: Vec3, s1: float, s2: float) -> Vec3:
        return (
            p[0] + side[0] * s1 + up[0] * s2,
            p[1] + side[1] * s1 + up[1] * s2,
            p[2] + side[2] * s1 + up[2] * s2,
        )

    for (s1, s2), (t1, t2) in (
        ((-1, -1), (1, -1)),
        ((1, -1), (1, 1)),
        ((1, 1), (-1, 1)),
        ((-1, 1), (-1, -1)),
    ):
        out = (
            side[0] * (s1 + t1) + up[0] * (s2 + t2),
            side[1] * (s1 + t1) + up[1] * (s2 + t2),
            side[2] * (s1 + t1) + up[2] * (s2 + t2),
        )
        _quad(m, [at(a, s1, s2), at(a, t1, t2), at(b, t1, t2), at(b, s1, s2)], color, out)


def _arc(middle: float, spring: float, half: float, rise: float, steps: int = 10) -> list[Point]:
    """The points along an arch over a wall from its left foot to its right, `half` either side
    of `middle` and rising `rise` over its springing at `spring`, as (along, up)."""
    return [
        (
            middle - half * math.cos(math.pi * k / steps),
            spring + rise * math.sin(math.pi * k / steps),
        )
        for k in range(steps + 1)
    ]


class _Wall:
    """A flat upright wall along the ground from `a` to `b`, facing the side `toward` points to,
    to lay windows, doors and bands on: a spot on it is `s` along it from `a`, `z` up and `lift`
    out of it."""

    def __init__(self, a: Point, b: Point, toward: Point) -> None:
        (au, av), (bu, bv) = a, b
        self.length = math.hypot(bu - au, bv - av) or 1.0
        self.a = a
        self.along = ((bu - au) / self.length, (bv - av) / self.length)
        out = (-self.along[1], self.along[0])
        if out[0] * toward[0] + out[1] * toward[1] < 0:
            out = (-out[0], -out[1])
        self.out = out

    def at(self, s: float, z: float, lift: float = 0.0) -> Vec3:
        return (
            self.a[0] + self.along[0] * s + self.out[0] * lift,
            self.a[1] + self.along[1] * s + self.out[1] * lift,
            z,
        )

    def face(self, m: Model, points: list[Point], color: RGB, lift: float = 0.0) -> None:
        if not m.skipping:
            m.faces.append(
                Face(
                    [self.at(s, z, lift) for s, z in points],
                    color,
                    (self.out[0], self.out[1], 0.0),
                )
            )

    def rect(self, m: Model, s: Point, z: Point, color: RGB, lift: float = LIFT) -> None:
        (s0, s1), (z0, z1) = s, z
        self.face(m, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], color, lift)


def _window(
    wall: _Wall,
    m: Model,
    s: Point,
    z: Point,
    panes: tuple[int, int] = (2, 3),
    head: float = 0.0,
    frame: RGB = TRIM,
    glass: RGB = PANE,
    sill: RGB | None = STONE,
    lift: float = LIFT,
) -> None:
    """A window on `wall` from `s[0]` to `s[1]` along and `z[0]` to `z[1]` up to its springing:
    a frame round glass parted by bars into `panes` columns and rows, a round or segmental head
    `head` high over its springing if given, and a stone sill."""
    (s0, s1), (z0, z1) = s, z
    middle, half = (s0 + s1) / 2, (s1 - s0) / 2
    edge = 0.12

    def outline(grow: float) -> list[Point]:
        foot = [(s1 + grow, z0 - grow), (s0 - grow, z0 - grow)]
        if head > 0:
            return foot + _arc(middle, z1, half + grow, head + grow, 8)
        return foot + [(s0 - grow, z1 + grow), (s1 + grow, z1 + grow)]

    wall.face(m, outline(edge), frame, lift)
    wall.face(m, outline(0.0), glass, lift + 0.03)
    with m.fine():
        bar = 0.045
        columns, rows = panes
        for k in range(1, columns):
            at = s0 + (s1 - s0) * k / columns
            top = z1 + (head * math.sqrt(max(0.0, 1 - ((at - middle) / half) ** 2)) if head else 0)
            wall.rect(m, (at - bar, at + bar), (z0, top), frame, lift + 0.05)
        for k in range(1, rows + (1 if head else 0)):
            at = z0 + (z1 - z0) * k / rows
            wall.rect(m, (s0, s1), (at - bar, at + bar), frame, lift + 0.05)
        if sill is not None:
            wall.rect(m, (s0 - 0.18, s1 + 0.18), (z0 - 0.22, z0 - 0.06), sill, lift + 0.07)


def _leaf(
    m: Model,
    hinge: Point,
    swing: Point,
    width: float,
    height: float,
    dress: Callable[[_Wall, Model, float, float], None],
) -> None:
    """A door leaf `width` wide and `height` tall hung at `hinge`, standing open the way of
    `swing`, both its sides dressed by `dress` given a side, the model, its width and height."""
    end = (hinge[0] + swing[0] * width, hinge[1] + swing[1] * width)
    for toward in ((-swing[1], swing[0]), (swing[1], -swing[0])):
        side = _Wall(hinge, end, toward)
        side.rect(m, (0.0, width), (0.05, height), INSIDE, 0.0)
        dress(side, m, width, height)


def _swung(hinge_side: float, opened: float) -> Point:
    """The way a leaf hung on the `hinge_side` side of a doorway in a wall facing -u points once
    swung open `opened` radians out of it."""
    return (-math.sin(opened), -hinge_side * math.cos(opened))


def _boarded_leaf(side: _Wall, m: Model, width: float, height: float) -> None:
    """A ledged and braced timber leaf painted oxblood: ledges across it and braces between
    them, catching the light."""
    side.rect(m, (0.04, width - 0.04), (0.08, height - 0.04), DOOR_RED, 0.02)
    with m.fine():
        for k in range(1, 8):
            at = width * k / 8
            side.rect(
                m, (at - 0.015, at + 0.015), (0.1, height - 0.06), shade(DOOR_RED, 0.78), 0.04
            )
        ledges = (0.45, height / 2, height - 0.45)
        for z in ledges:
            side.rect(m, (0.1, width - 0.1), (z - 0.1, z + 0.1), shade(DOOR_RED, 1.28), 0.05)
        for low, high in ((ledges[0], ledges[1]), (ledges[1], ledges[2])):
            side.face(
                m,
                [
                    (0.12, low + 0.1),
                    (0.36, low + 0.1),
                    (width - 0.12, high - 0.1),
                    (width - 0.36, high - 0.1),
                ],
                shade(DOOR_RED, 1.28),
                0.05,
            )


def _panelled_leaf(side: _Wall, m: Model, width: float, height: float) -> None:
    """A panelled timber leaf painted green, framed in cream, its lower panels raised and its
    upper ones glazed."""
    side.rect(m, (0.04, width - 0.04), (0.08, height - 0.04), TRIM, 0.02)
    with m.fine():
        middle = height * 0.55
        for s0, s1 in ((0.2, width / 2 - 0.08), (width / 2 + 0.08, width - 0.2)):
            side.rect(m, (s0, s1), (0.25, middle - 0.12), DOOR_GREEN, 0.04)
            side.rect(
                m, (s0 + 0.14, s1 - 0.14), (0.4, middle - 0.27), shade(DOOR_GREEN, 1.15), 0.06
            )
            side.rect(m, (s0, s1), (middle + 0.12, height - 0.22), PANE, 0.04)
            side.rect(
                m,
                ((s0 + s1) / 2 - 0.03, (s0 + s1) / 2 + 0.03),
                (middle + 0.12, height - 0.22),
                TRIM,
                0.06,
            )


def _glazed_leaf(side: _Wall, m: Model, width: float, height: float) -> None:
    """A steel leaf framed in white: grey below, glazed in small panes above."""
    side.rect(m, (0.03, width - 0.03), (0.06, height - 0.03), FRAME_WHITE, 0.02)
    side.rect(m, (0.12, width - 0.12), (0.15, height * 0.42), DOOR_GREY, 0.04)
    side.rect(m, (0.12, width - 0.12), (height * 0.46, height - 0.12), GLASS, 0.04)
    with m.fine():
        for k in (1, 2, 3):
            at = width * k / 4
            side.rect(m, (at - 0.03, at + 0.03), (height * 0.46, height - 0.12), FRAME_WHITE, 0.06)
        for k in (1, 2, 3):
            at = height * 0.46 + (height * 0.54 - 0.12) * k / 4
            side.rect(m, (0.12, width - 0.12), (at - 0.03, at + 0.03), FRAME_WHITE, 0.06)


def _puffs(
    m: Model, u: float, v: float, z: float, count: int, size: float, color: RGB = SMOKE
) -> None:
    """Puffs of smoke rising from (u, v, z) and drifting, each bigger and further up."""
    for k in range(count):
        radius = size * (1 + 0.45 * k)
        middle = z + radius + k * size * 2.1
        profile = [
            (middle + radius * math.sin(a), radius * math.cos(a))
            for a in (math.pi * (j / 6 - 0.5) for j in range(7))
        ]
        lathe(m, u + 0.7 * k * size, v - 0.5 * k * size, profile, color, sides=12)


def _locomotive() -> Model:
    """A black six-coupled tank engine in metres, its front buffers at u = 0 and the rest of it
    behind along -u, short enough for the stalls and the turntable: red buffer beams, a smokebox
    and chimney at the front, a brass dome and safety valve, side tanks, a cab with windows and
    an arched roof and a bunker of coal behind it, its wheels coupled by rods."""
    m = Model()
    frames, plate, back = (-9.15, -0.65), 1.35, -9.15
    wheels, radius = (-2.6, -4.6, -6.6), 0.68
    smokebox, boiler, middle = (-1.65, -0.65), (-5.6, -1.65), 2.3
    chimney, crown, steam_dome, valve = -1.15, 3.75, -3.6, -5.2
    cab, roof = (-8.0, -5.6), 3.45
    m.box(frames, (-0.95, 0.95), (0.45, plate - 0.1), ENGINE)
    m.box(frames, (-1.42, 1.42), (plate - 0.1, plate), ENGINE)
    _buffer_beam(m, -0.45, 1.0, plate)
    for at in wheels:
        for side in ((0.7, 0.84), (-0.84, -0.7)):
            m.cylinder_across(at, radius, radius + 0.02, side, WHEEL, shade(WHEEL, 1.25))
    with m.fine():
        for side in ((0.86, 0.92), (-0.92, -0.86)):
            m.box((wheels[-1], wheels[0]), side, (radius - 0.06, radius + 0.06), STEEL)
    m.box((smokebox[0] + 0.1, smokebox[1] - 0.1), (-0.6, 0.6), (plate, middle - 0.3), SMOKEBOX)
    m.cylinder_along(smokebox, 0.78, middle, SMOKEBOX, (52, 52, 56))
    m.cylinder_along(boiler, 0.72, middle, ENGINE, ENGINE)
    with m.fine():
        for at in (boiler[0] + 0.8, (boiler[0] + boiler[1]) / 2, boiler[1] - 0.6):
            m.cylinder_along((at - 0.05, at + 0.05), 0.76, middle, BRASS)
        handle = smokebox[1] + 0.02
        m.box((handle, handle + 0.04), (-0.05, 0.05), (middle - 0.35, middle + 0.35), STEEL)
    top = middle + 0.72
    upright(m, chimney, 0.0, 0.27, (top - 0.1, crown - 0.15), ENGINE)
    upright(m, chimney, 0.0, 0.33, (crown - 0.15, crown), ENGINE)
    upright(m, steam_dome, 0.0, 0.4, (top - 0.1, top + 0.3), BRASS)
    dome(m, steam_dome, 0.0, 0.4, (top + 0.3, top + 0.55), BRASS)
    upright(m, valve, 0.0, 0.17, (top - 0.1, top + 0.45), BRASS)
    for side in ((0.82, 1.42), (-1.42, -0.82)):
        m.box((-5.4, -1.9), side, (plate, 2.75), ENGINE)
    with m.fine():
        m.panel((-4.0, -3.2), (1.95, 2.3), 1.425, BRASS)
    m.box(cab, (-1.42, 1.42), (plate, roof), ENGINE)
    with m.fine():
        m.panel((cab[0] + 0.5, cab[1] - 0.5), (plate + 0.95, roof - 0.35), 1.425, INSIDE)
        for side in (0.55, -0.55):
            m.box(
                (cab[1] - 0.02, cab[1] + 0.01),
                (side - 0.3, side + 0.3),
                (roof - 0.9, roof - 0.45),
                GLASS,
            )
        m.panel((cab[0] + 0.2, cab[1] - 0.2), (plate + 0.05, plate + 0.2), 1.43, BUFFER_BEAM)
    m.vault((cab[0] - 0.15, cab[1] + 0.12), 1.5, (roof, roof + 0.3), ENGINE)
    m.box((back, cab[0]), (-1.42, 1.42), (plate, 2.9), ENGINE)
    m.box((back + 0.15, cab[0] - 0.1), (-1.28, 1.28), (2.9, 3.05), COAL)
    _buffer_beam(m, back - 0.2, -1.0, plate)
    with m.fine():
        for side in (-0.55, 0.55):
            m.box((-0.62, -0.46), (side - 0.12, side + 0.12), (plate, plate + 0.32), FRAME_WHITE)
    return m


def _buffer_beam(m: Model, face: float, way: float, plate: float) -> None:
    """A red buffer beam whose outer face is at `face`, facing the way of `way` along u, with two
    buffers standing out of it."""
    inner = face - way * 0.2
    m.box((min(face, inner), max(face, inner)), (-1.42, 1.42), (0.75, plate), BUFFER_BEAM)
    for side in (-0.9, 0.9):
        stock = (min(face, face + way * 0.36), max(face, face + way * 0.36))
        begin = len(m.faces)
        m.cylinder_along(stock, 0.11, 1.05, ENGINE)
        tip = face + way * 0.36
        m.cylinder_along(
            (min(tip, tip + way * 0.09), max(tip, tip + way * 0.09)), 0.23, 1.05, STEEL
        )
        m.move(begin, 0.0, side)


def _lamp(m: Model, u: float, v: float, tall_lamp: bool = False) -> None:
    """A yard lamp straight up on a post, in metres, round about its post so it looks the same
    from every way: a gas lantern under a cap on a cast post, or a tall electric lamp under its
    shade."""
    high = 7.5 if tall_lamp else 3.6
    upright(m, u, v, 0.14, (0.0, 0.5), IRON_GREEN)
    upright(m, u, v, 0.08, (0.5, high), IRON_GREEN)
    if tall_lamp:
        upright(m, u, v, 0.2, (high - 0.25, high), LAMP)
        cone(m, u, v, 0.42, 0.25, IRON_GREEN, high)
        return
    lathe(m, u, v, [(high, 0.16), (high + 0.45, 0.22)], LAMP)
    cone(m, u, v, 0.3, 0.3, IRON_GREEN, high + 0.45)


def _sleeper_stack(m: Model, u: float, v: float, layers: int, angle: float = 0.0) -> None:
    """A crib of old sleepers stacked crosswise, in metres, its middle at (u, v)."""
    part = Model()
    for k in range(layers):
        z = 0.15 * k
        tone = shade(SLEEPER, 0.88 + 0.08 * (k % 3))
        for j in range(4):
            at = -0.75 + 0.5 * j
            if k % 2:
                part.box((-1.3, 1.3), (at - 0.13, at + 0.13), (z, z + 0.15), tone)
            else:
                part.box((at - 0.13, at + 0.13), (-1.3, 1.3), (z, z + 0.15), tone)
    _turned_into(m, part, angle, u, v)


def _drum(m: Model, u: float, v: float, color: RGB) -> None:
    """An oil drum standing on its end, in metres."""
    upright(m, u, v, 0.3, (0.0, 0.88), color)
    with m.fine():
        for at in (0.3, 0.6):
            upright(m, u, v, 0.315, (at - 0.03, at + 0.03), shade(color, 0.7))


def _heap(
    m: Model, u: float, v: float, radius: float, high: float, color: RGB, base: float = 0.0
) -> None:
    """A heap of sand in metres `radius` round and `high` on (u, v), its foot `base` up: a cone
    with smaller heaps about its flanks."""
    cone(m, u, v, radius, high, color, base)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.4
        cone(
            m,
            u + radius * 0.55 * math.cos(a),
            v + radius * 0.55 * math.sin(a),
            radius * 0.42,
            high * 0.55,
            shade(color, 1.12 if k % 2 else 0.92),
            base,
        )


def _water_crane(m: Model, u: float, v: float, reach: float) -> None:
    """A water crane in metres at (u, v): a cast column on a stone base, its arm swung out
    `reach` across the track with a leather bag hanging from it, a valve wheel at its foot and a
    fire devil glowing by it against frost."""
    m.box((u - 0.45, u + 0.45), (v - 0.45, v + 0.45), (0.0, 0.35), STONE)
    upright(m, u, v, 0.24, (0.35, 3.3), IRON_GREEN)
    upright(m, u, v, 0.32, (2.9, 3.05), IRON_GREEN)
    upright(m, u, v, 0.3, (3.3, 3.6), IRON_GREEN)
    end = v + reach
    _rod(m, (u, v, 3.45), (u, end, 3.45), 0.13, IRON_GREEN)
    _rod(m, (u, end, 3.5), (u, end, 2.9), 0.15, IRON_GREEN)
    _rod(m, (u, end, 2.9), (u, end - 0.2, 1.9), 0.13, LEATHER)
    with m.fine():
        _rod(m, (u, v, 3.7), (u, v + reach * 0.55, 3.5), 0.03, IRON_GREEN)
        m.box((u - 0.04, u + 0.04), (v - 0.36, v + 0.36), (0.85, 0.93), IRON_GREEN)
        upright(m, u, v, 0.06, (0.35, 0.95), IRON_GREEN)
        upright(m, u - 0.7, v - 0.55, 0.24, (0.0, 0.75), ENGINE)
        upright(m, u - 0.7, v - 0.55, 0.2, (0.75, 0.82), GLOW)
        upright(m, u - 0.7, v - 0.55, 0.035, (0.82, 1.6), ENGINE)


def _ash_tub(m: Model, u: float, v: float) -> None:
    """A small iron tub of ash on four wheels, in metres."""
    m.box((u - 0.6, u + 0.6), (v - 0.4, v + 0.4), (0.3, 0.95), IRON)
    m.box((u - 0.52, u + 0.52), (v - 0.32, v + 0.32), (0.95, 1.05), ASH)
    with m.fine():
        for at in (u - 0.35, u + 0.35):
            m.cylinder_across(at, 0.17, 0.17, (v - 0.44, v - 0.38), WHEEL, IRON)
            m.cylinder_across(at, 0.17, 0.17, (v + 0.38, v + 0.44), WHEEL, IRON)


def _track(m: Model, a: Point, b: Point, sleepers: bool = True, shoulders: bool = True) -> None:
    """Track lying on the ground from `a` to `b`, in cells, like track on the map: its bed of
    brown ballast, dark sleepers across it and two cream rails on dark feet."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va) or 1.0
    du, dv = (ub - ua) / length, (vb - va) / length
    if shoulders:
        _strip(m, a, b, SHOULDERS, SHOULDER, 0.0005)
    _strip(m, a, b, BED, BALLAST, 0.0007)
    if sleepers:
        count = max(1, round(length / SLEEPER_GAP))
        for k in range(count):
            t = (k + 0.5) * length / count
            u, v = ua + du * t, va + dv * t
            across, along = SLEEPER_HALF
            _flat(
                m,
                [
                    (u - dv * across - du * along, v + du * across - dv * along),
                    (u - dv * across + du * along, v + du * across + dv * along),
                    (u + dv * across + du * along, v - du * across + dv * along),
                    (u + dv * across - du * along, v - du * across - dv * along),
                ],
                SLEEPERS,
                0.001,
            )
    for side in (-GAUGE, GAUGE):
        shift = (-dv * side, du * side)
        start, stop = (ua + shift[0], va + shift[1]), (ub + shift[0], vb + shift[1])
        _strip(m, start, stop, 0.0009, RAIL_FOOT, 0.0013)
        _strip(m, start, stop, 0.00042, RAIL_HEAD, 0.0016)


def _ash_pit(m: Model, start: float, stop: float) -> None:
    """An ash pit in the lead from `start` to `stop` along u, in cells: a dark pit between brick
    kerbs under the rails, ash spilt round it."""
    _flat(
        m,
        [
            (start - 0.006, -0.024),
            (stop + 0.01, -0.03),
            (stop + 0.004, 0.022),
            (start - 0.01, 0.02),
        ],
        shade(ASH, 0.85),
        0.0004,
    )
    _strip(m, (start, 0.0), (stop, 0.0), BED * 0.95, shade(SOOTED, 0.9), 0.0009)
    _strip(m, (start, 0.0), (stop, 0.0), GAUGE * 0.86, (30, 28, 28), 0.0011)
    for side in (-GAUGE, GAUGE):
        _strip(m, (start, side), (stop, side), 0.0012, RAIL_FOOT, 0.0013)
        _strip(m, (start, side), (stop, side), 0.00042, RAIL_HEAD, 0.0016)


def _turntable_pit(m: Model, level: int) -> None:
    """The turntable's pit, in cells: a ring of stone coping, the dark pit with the circular
    rail its bridge runs on, and the pivot in its middle."""
    rim = 0.9 * M if level < 3 else 1.2 * M
    _disc(m, TURNTABLE, TURNTABLE_RADIUS + rim, STONE if level < 3 else CONCRETE, 0.0006, 40)
    _disc(m, TURNTABLE, TURNTABLE_RADIUS, PIT, 0.0008, 40)
    _disc(m, TURNTABLE, TURNTABLE_RADIUS - 0.5 * M, shade(PIT, 0.86), 0.001, 40)
    with m.fine():
        _disc(m, TURNTABLE, TURNTABLE_RADIUS - 0.9 * M, RAIL_HEAD, 0.0012, 40)
        _disc(m, TURNTABLE, TURNTABLE_RADIUS - 1.05 * M, PIT_FLOOR, 0.0014, 40)
    _disc(m, TURNTABLE, 1.3 * M, STONE, 0.0016, 12)


def _turntable(level: int) -> Model:
    """The turntable's bridge in metres, along u through the middle: for level 1 a timber deck
    on plain beams turned by hand at its push bars, for level 2 iron plate girders with railings,
    for level 3 deep girders with an operator's cab and the gallows that bring it power; the
    end carriages that run on the pit's rail and an engine standing on it."""
    m = Model()
    reach = TABLE - 0.25
    deck = DECK if level == 1 else (82, 80, 80)
    girder = POST if level == 1 else IRON
    m.box((-reach, reach), (-1.7, 1.7), (0.15, 0.42), deck)
    high = {1: 0.75, 2: 1.05, 3: 1.3}[level]
    for side in ((1.45, 1.75), (-1.75, -1.45)):
        m.box((-reach, reach), side, (0.05, high), girder)
    for end in (-1.0, 1.0):
        m.box(sorted((end * (reach - 0.9), end * reach)), (-2.1, 2.1), (0.0, 0.55), girder)
    with m.fine():
        for side in (0.88, -0.88):
            m.box((-reach, reach), (side - 0.06, side + 0.06), (0.42, 0.56), RAIL_HEAD)
        if level == 1:
            for k in range(-9, 10):
                at = k * reach / 9.5
                m.box((at - 0.12, at + 0.12), (-1.45, 1.45), (0.42, 0.46), shade(DECK, 0.85))
        else:
            for k in range(-5, 6):
                at = k * reach / 5.5
                for side in (1.78, -1.78):
                    m.box(
                        (at - 0.04, at + 0.04), (side - 0.04, side + 0.04), (high, high + 0.9), IRON
                    )
            for side in (1.78, -1.78):
                m.box((-reach, reach), (side - 0.04, side + 0.04), (high + 0.85, high + 0.92), IRON)
            for k in range(-7, 8):
                at = k * reach / 7.5
                for side in (1.76, -1.76):
                    m.box(
                        (at - 0.05, at + 0.05),
                        (side - 0.03, side + 0.03),
                        (0.1, high - 0.05),
                        shade(IRON, 1.2),
                    )
    if level < 3:
        for end in (-1.0, 1.0):
            for side in (-1.0, 1.0):
                _rod(
                    m,
                    (end * (reach - 0.3), side * 1.6, 0.9),
                    (end * (reach + 0.4), side * 3.4, 1.0),
                    0.07,
                    POST if level == 1 else IRON_GREEN,
                )
    else:
        cab = (reach - 2.9, reach - 0.9)
        m.box(cab, (1.9, 3.6), (0.0, 0.6), IRON)
        m.box(cab, (1.95, 3.55), (0.6, 2.9), (122, 88, 56))
        m.box((cab[0] - 0.2, cab[1] + 0.2), (1.75, 3.75), (2.9, 3.1), RIDGE)
        with m.fine():
            m.box((cab[0] + 0.3, cab[1] - 0.3), (3.55, 3.58), (1.7, 2.5), GLASS)
            m.box((cab[1], cab[1] + 0.03), (2.2, 3.3), (1.7, 2.5), GLASS)
        for side in (2.0, -2.0):
            m.box((-0.15, 0.15), (side - 0.15, side + 0.15), (0.0, 6.3), IRON)
            _rod(m, (0.0, side, 3.2), (0.0, side * 0.2, 6.1), 0.08, IRON)
        m.box((-0.2, 0.2), (-2.2, 2.2), (6.1, 6.45), IRON)
        upright(m, 0.0, 0.0, 0.3, (6.45, 7.1), IRON)
        dome(m, 0.0, 0.0, 0.3, (7.1, 7.3), IRON)
    _turned_into(m, _locomotive(), 0.0, 4.9, 0.0)
    return m


def _shed_one() -> Model:
    """The first level's engine shed in metres: a timber shed of three roads, its front at u = 0
    facing -u, the roads 0 and ROADS either side running in along +u: walls of dark stained
    boards and battens on a brick plinth, three slate gables in a row with a louvred smoke vent
    along each ridge, oxblood doors swung open, white windows down its sides, and a brick
    fitters' lean-to with a chimney on its -v side."""
    m = Model()
    length, half, eaves, ridge = SHED_LENGTH, 1.5 * ROADS, 5.6, 9.0
    pitch = (ridge - eaves) / (ROADS / 2)
    door, door_high = min(2.1, ROADS / 2 - 0.4), 5.0
    m.footprints.append(((0.0, length), (-half, half)))
    front = _Wall((0.0, -half), (0.0, half), (-1.0, 0.0))
    back = _Wall((length, -half), (length, half), (1.0, 0.0))
    sides = [_Wall((0.0, side * half), (length, side * half), (0.0, side)) for side in (-1.0, 1.0)]
    width = 2 * half
    roads = (-ROADS, 0.0, ROADS)
    edges = (
        [0.0] + [s for road in roads for s in (road + half - door, road + half + door)] + [width]
    )
    for s0, s1 in zip(edges[::2], edges[1::2], strict=True):
        front.face(m, [(s0, 0.0), (s1, 0.0), (s1, door_high), (s0, door_high)], BOARDS)
    front.face(m, [(0.0, door_high), (width, door_high), (width, eaves), (0.0, eaves)], BOARDS)
    back.face(m, [(0.0, 0.0), (width, 0.0), (width, eaves), (0.0, eaves)], BOARDS)
    for side in sides:
        side.face(m, [(0.0, 0.0), (length, 0.0), (length, eaves), (0.0, eaves)], BOARDS)
    for wall in (front, back):
        for road in roads:
            s = road + half
            wall.face(m, [(s - ROADS / 2, eaves), (s + ROADS / 2, eaves), (s, ridge)], BOARDS)
    for wall, span in ((front, width), (back, width), (sides[0], length), (sides[1], length)):
        wall.rect(m, (0.0, span), (0.0, 0.6), SOOT_BRICK, 0.06)
        with m.fine():
            for k in range(1, round(span / 0.65)):
                at = k * span / round(span / 0.65)
                wall.rect(m, (at - 0.04, at + 0.04), (0.6, eaves - 0.25), BATTEN, 0.03)
            wall.rect(m, (0.0, span), (eaves - 0.28, eaves), TRIM, 0.05)
        wall.rect(m, (0.0, 0.25), (0.6, eaves), TRIM, 0.06)
        wall.rect(m, (span - 0.25, span), (0.6, eaves), TRIM, 0.06)
    with m.fine():
        for wall in (front, back):
            for road in roads:
                s = road + half
                for k in range(-4, 5):
                    at = s + k * 0.7
                    top = ridge - (ridge - eaves) * abs(k * 0.7) / (ROADS / 2) - 0.1
                    if top > eaves + 0.1:
                        wall.rect(m, (at - 0.04, at + 0.04), (eaves, top), BATTEN, 0.03)
    for road in roads:
        s = road + half
        for wall in (front, back):
            with m.fine():
                wall.face(
                    m,
                    [
                        (s - 0.55, eaves + 1.0),
                        (s + 0.55, eaves + 1.0),
                        (s + 0.55, eaves + 1.7),
                        (s, eaves + 2.1),
                        (s - 0.55, eaves + 1.7),
                    ],
                    TRIM,
                    0.06,
                )
                for k in range(4):
                    z = eaves + 1.12 + 0.17 * k
                    wall.rect(m, (s - 0.43, s + 0.43), (z, z + 0.07), INSIDE, 0.09)
        _window(back, m, (s - 1.6, s - 0.4), (1.9, 3.7), (2, 3))
        _window(back, m, (s + 0.4, s + 1.6), (1.9, 3.7), (2, 3))
        front.rect(m, (s - door - 0.18, s + door + 0.18), (door_high, door_high + 0.22), TRIM, 0.07)
        for edge in (s - door - 0.18, s + door):
            front.rect(m, (edge, edge + 0.18), (0.6, door_high), TRIM, 0.07)
        inside = _Wall((3.0, road - door), (3.0, road + door), (-1.0, 0.0))
        inside.face(
            m, [(0.0, 0.0), (2 * door, 0.0), (2 * door, door_high), (0.0, door_high)], INSIDE
        )
        for edge, toward in ((road - door, 1.0), (road + door, -1.0)):
            jamb = _Wall((0.0, edge), (3.0, edge), (0.0, toward))
            jamb.face(m, [(0.0, 0.0), (3.0, 0.0), (3.0, door_high), (0.0, door_high)], REVEAL)
        for hinge_side in (-1.0, 1.0):
            _leaf(
                m,
                (-0.05, road + hinge_side * door),
                _swung(hinge_side, math.radians(102)),
                door,
                door_high - 0.1,
                _boarded_leaf,
            )
        with m.fine():
            m.box(
                (-0.5, -0.05), (road - 0.08, road + 0.08), (door_high + 0.4, door_high + 0.5), IRON
            )
            m.box(
                (-0.75, -0.45), (road - 0.18, road + 0.18), (door_high + 0.1, door_high + 0.5), LAMP
            )
    for side in sides:
        for k in range(3):
            at = length * (k + 0.5) / 3
            _window(side, m, (at - 0.75, at + 0.75), (2.1, 3.9), (3, 3))
    for k, road in enumerate(roads):
        edge = 0.45 if k in (0, 2) else 0.0
        low_side = road - ROADS / 2 - (edge if k == 0 else 0.0)
        high_side = road + ROADS / 2 + (edge if k == 2 else 0.0)
        drop = 0.3
        for side_y, low_z in (
            (low_side, eaves - (drop if k == 0 else 0.0)),
            (high_side, eaves - (drop if k == 2 else 0.0)),
        ):
            _quad(
                m,
                [
                    (-0.45, side_y, low_z),
                    (length + 0.45, side_y, low_z),
                    (length + 0.45, road, ridge),
                    (-0.45, road, ridge),
                ],
                SLATE,
                (0.0, 0.0, 1.0),
            )
        with m.fine():
            for t in (0.16, 0.32, 0.48, 0.64, 0.8):
                for side_y, low_z in ((low_side, eaves), (high_side, eaves)):
                    y = side_y + (road - side_y) * t
                    z = low_z + (ridge - low_z) * t + 0.04
                    y2 = side_y + (road - side_y) * (t + 0.02)
                    z2 = low_z + (ridge - low_z) * (t + 0.02) + 0.04
                    _quad(
                        m,
                        [
                            (-0.45, y, z),
                            (length + 0.45, y, z),
                            (length + 0.45, y2, z2),
                            (-0.45, y2, z2),
                        ],
                        shade(SLATE, 0.82),
                        (0.0, 0.0, 1.0),
                    )
            for end in (-0.45, length + 0.45):
                for side_y in (low_side, high_side):
                    _rod(m, (end, side_y, eaves - 0.05), (end, road, ridge + 0.05), 0.09, TRIM)
        m.box(
            (-0.45, length + 0.45), (road - 0.12, road + 0.12), (ridge - 0.08, ridge + 0.12), RIDGE
        )
        vent = (3.0, length - 3.0)
        m.box(vent, (road - 0.7, road + 0.7), (ridge - 0.3, ridge + 0.85), BATTEN)
        with m.fine():
            for k2 in range(5):
                z = ridge + 0.05 + 0.15 * k2
                for side_y in (road - 0.72, road + 0.72):
                    m.box(vent, (side_y - 0.02, side_y + 0.02), (z, z + 0.06), INSIDE)
        _gable(m, vent, (road - 0.75, road + 0.75), (ridge + 0.85, ridge + 1.35), BATTEN, 0.25)
        with m.fine():
            _quad(
                m,
                [
                    (vent[0] - 1.0, road - 2.2, ridge - pitch * 2.2 + 0.05),
                    (vent[1] + 1.0, road - 2.2, ridge - pitch * 2.2 + 0.05),
                    (vent[1] + 1.0, road - 0.75, ridge - pitch * 0.75 + 0.05),
                    (vent[0] - 1.0, road - 0.75, ridge - pitch * 0.75 + 0.05),
                ],
                shade(SLATE, 0.7),
                (0.0, 0.0, 1.0),
            )
    for road in (-ROADS / 2, ROADS / 2):
        with m.fine():
            m.box(
                (-0.45, length + 0.45),
                (road - 0.2, road + 0.2),
                (eaves - 0.02, eaves + 0.06),
                RIDGE,
            )
    _lean_to(m, length, half)
    return m


def _lean_to(m: Model, length: float, half: float) -> None:
    """A brick fitters' lean-to against the shed's -v side, in metres: a slate roof falling from
    the shed's wall, windows and a door, and a chimney with a pot."""
    near, far, low, high = -half, -half - 4.2, 3.5, 5.1
    start, stop = length / 3, length - 1.0
    m.footprints.append(((start, stop), (far, near)))
    m.box((start, stop), (far, near), (0.0, low), SOOT_BRICK)
    _quad(
        m,
        [
            (start - 0.3, near, high),
            (stop + 0.3, near, high),
            (stop + 0.3, far - 0.35, low - 0.15),
            (start - 0.3, far - 0.35, low - 0.15),
        ],
        SLATE,
        (0.0, -0.4, 1.0),
    )
    for end in (start, stop):
        wall = _Wall((end, near), (end, far), (end - (start + stop) / 2, 0.0))
        wall.face(m, [(0.0, low), (4.2, low), (0.0, high)], SOOT_BRICK, 0.0)
    outer = _Wall((start, far), (stop, far), (0.0, -1.0))
    outer.rect(m, (0.0, stop - start), (0.0, 0.45), STONE, 0.05)
    for at in (2.2, 7.8):
        _window(
            outer, m, (at - 0.8, at + 0.8), (1.2, 2.6), (2, 2), head=0.35, frame=TRIM, sill=STONE
        )
    end_wall = _Wall((start, far), (start, near), (-1.0, 0.0))
    end_wall.rect(m, (1.3, 2.5), (0.05, 2.4), DOOR_RED)
    end_wall.rect(m, (1.15, 2.65), (2.4, 2.6), DRESSING)
    stack = (stop - 2.0, far + 0.8)
    m.box(
        (stack[0] - 0.4, stack[0] + 0.4),
        (stack[1] - 0.4, stack[1] + 0.4),
        (low - 0.3, 6.4),
        SOOT_BRICK,
    )
    m.box((stack[0] - 0.5, stack[0] + 0.5), (stack[1] - 0.5, stack[1] + 0.5), (6.4, 6.6), DRESSING)
    upright(m, stack[0], stack[1], 0.16, (6.6, 7.0), (150, 84, 58))
    _puffs(m, stack[0], stack[1], 7.0, 2, 0.45)


def _coaling_stage() -> Model:
    """The first level's coaling stage in metres, along +u beside track along u at v = 0: a
    timber platform on posts at the height of a tender with baskets of coal along its edge, and
    a timber jib crane swinging a basket over the track."""
    m = Model()
    start, stop, near, far, deck = 0.0, 11.0, 2.3, 6.3, 1.5
    m.footprints.append(((start, stop), (near, far)))
    for k in range(6):
        at = start + 0.2 + (stop - start - 0.4) * k / 5
        for side in (near + 0.15, far - 0.15):
            m.box((at - 0.13, at + 0.13), (side - 0.13, side + 0.13), (0.0, deck - 0.2), POST)
    m.box((start, stop), (near, far), (deck - 0.2, deck), DECK)
    with m.fine():
        for k in range(1, 22):
            at = start + (stop - start) * k / 22
            m.box((at - 0.02, at + 0.02), (near, far), (deck, deck + 0.01), shade(DECK, 0.8))
        for k in range(5):
            at = start + 0.4 + k * 0.5
            m.box((at - 0.25, at + 0.25), (far + 0.05, far + 0.6), (0.0, deck * (5 - k) / 5), DECK)
    for at in (3.8, 4.6, 7.8, 8.6):
        upright(m, at, near + 0.45, 0.32, (deck, deck + 0.5), WICKER)
        dome(m, at, near + 0.45, 0.3, (deck + 0.5, deck + 0.68), COAL)
    post = (9.8, near + 0.35)
    m.box(
        (post[0] - 0.14, post[0] + 0.14), (post[1] - 0.14, post[1] + 0.14), (deck, deck + 4.6), POST
    )
    _rod(m, (post[0], post[1], deck + 1.4), (post[0], -0.3, deck + 4.0), 0.1, POST)
    _rod(m, (post[0], post[1], deck + 4.6), (post[0], -0.3, deck + 4.0), 0.04, IRON)
    with m.fine():
        _rod(m, (post[0], -0.3, deck + 4.0), (post[0], -0.3, deck + 2.6), 0.02, IRON)
    upright(m, post[0], -0.3, 0.35, (deck + 2.1, deck + 2.6), WICKER)
    dome(m, post[0], -0.3, 0.33, (deck + 2.6, deck + 2.75), COAL)
    return m


def _timber_tank() -> Model:
    """The first level's water tank in metres, its middle at the origin: a round tank of tarred
    timber staves bound with iron hoops under a low slate cone, on a braced trestle of four timber
    legs, with a ladder up its side."""
    m = Model()
    radius, low, high, legs = 2.2, 3.6, 5.8, 1.6
    for du in (-legs, legs):
        for dv in (-legs, legs):
            m.box((du - 0.18, du + 0.18), (dv - 0.18, dv + 0.18), (0.0, low), POST)
    with m.fine():
        for du in (-legs, legs):
            _rod(m, (du, -legs, 0.3), (du, legs, low - 0.3), 0.07, POST)
            _rod(m, (du, legs, 0.3), (du, -legs, low - 0.3), 0.07, POST)
        for dv in (-legs, legs):
            _rod(m, (-legs, dv, 0.3), (legs, dv, low - 0.3), 0.07, POST)
            _rod(m, (legs, dv, 0.3), (-legs, dv, low - 0.3), 0.07, POST)
    m.box((-legs - 0.4, legs + 0.4), (-legs - 0.4, legs + 0.4), (low - 0.3, low), DECK)
    lathe(m, 0.0, 0.0, [(low, radius), (high, radius)], BATTEN)
    lathe(
        m,
        0.0,
        0.0,
        [(high, radius + 0.15), (high + 0.12, radius + 0.15), (high + 0.9, 0.3), (high + 1.0, 0.0)],
        SLATE,
    )
    with m.fine():
        for z in (low + 0.45, low + 1.2, high - 0.35):
            lathe(m, 0.0, 0.0, [(z, radius + 0.04), (z + 0.08, radius + 0.04)], IRON, cap=None)
        for rail in (-0.25, 0.25):
            _rod(m, (radius + 0.9, rail, 0.0), (radius + 0.1, rail, high), 0.03, IRON)
        for k in range(1, 14):
            t = k / 14
            u = radius + 0.9 - 0.8 * t
            _rod(m, (u, -0.25, high * t), (u, 0.25, high * t), 0.02, IRON)
    return m


def _cabin() -> Model:
    """A small timber cabin in metres, its middle at the origin, where enginemen wait between
    turns: boarded walls on a brick plinth under a slate roof, a door and a window on its +v side
    and a smoking stove pipe."""
    m = Model()
    walls(m, (-2.0, 2.0), (-1.5, 1.5), 2.6, BOARDS, STONE)
    _gable(m, (-2.0, 2.0), (-1.5, 1.5), (2.6, 3.7), SLATE, 0.25)
    face = _Wall((-2.0, 1.5), (2.0, 1.5), (0.0, 1.0))
    face.rect(m, (0.5, 1.5), (0.1, 2.1), DOOR_GREEN)
    _window(face, m, (2.3, 3.3), (1.0, 2.0), (2, 2))
    upright(m, -1.2, -0.6, 0.1, (3.0, 4.6), ENGINE)
    _puffs(m, -1.2, -0.6, 4.7, 2, 0.35)
    return m


def _brick_coal_stage() -> Model:
    """The second level's coal stage in metres, along +u beside track along u at v = 0: a brick
    platform, a coalmen's brick cabin standing on its far end, iron tubs of coal at its edge and
    two hand cranes over the track."""
    m = Model()
    start, stop, near, far, deck = 0.0, 13.0, 2.2, 6.4, 1.8
    m.footprints.append(((start, stop), (near, far)))
    m.box((start, stop), (near, far), (0.0, deck), SOOT_BRICK)
    face = _Wall((start, near), (stop, near), (0.0, -1.0))
    face.rect(m, (0.0, stop - start), (deck - 0.2, deck), DRESSING, 0.05)
    with m.fine():
        for k in range(1, 6):
            at = (stop - start) * k / 6
            face.rect(m, (at - 0.25, at + 0.25), (0.0, deck - 0.2), SOOTED, 0.04)
    for at in (1.6, 5.2, 8.8, 12.0):
        m.box((at - 0.45, at + 0.45), (near + 0.15, near + 0.85), (deck, deck + 0.75), IRON)
        m.box((at - 0.38, at + 0.38), (near + 0.22, near + 0.78), (deck + 0.75, deck + 0.85), COAL)
    hut = Model()
    walls(hut, (0.0, 3.0), (-1.5, 1.5), 2.6, SOOT_BRICK, STONE)
    _gable(hut, (0.0, 3.0), (-1.5, 1.5), (2.6, 3.7), SOOT_BRICK, 0.2)
    door = _Wall((0.0, -1.5), (0.0, 1.5), (-1.0, 0.0))
    door.rect(hut, (0.9, 2.1), (0.05, 2.1), DOOR_GREEN)
    _window(_Wall((0.0, -1.5), (3.0, -1.5), (0.0, -1.0)), hut, (1.0, 2.0), (1.0, 2.0), (2, 2))
    upright(hut, 2.2, 0.7, 0.12, (3.0, 4.4), ENGINE)
    hut.faces = [
        replace(face, corners=[(a, b, c + deck) for a, b, c in face.corners]) for face in hut.faces
    ]
    _turned_into(m, hut, 0.0, stop - 3.2, far - 1.6)
    for post in (3.2, 9.8):
        m.box((post - 0.14, post + 0.14), (near + 0.2, near + 0.5), (deck, deck + 3.4), IRON_GREEN)
        _rod(m, (post, near + 0.35, deck + 0.9), (post, -0.4, deck + 3.0), 0.09, IRON_GREEN)
        _rod(m, (post, near + 0.35, deck + 3.4), (post, -0.4, deck + 3.0), 0.035, IRON)
        with m.fine():
            _rod(m, (post, -0.4, deck + 3.0), (post, -0.4, deck + 1.9), 0.02, IRON)
        m.box((post - 0.35, post + 0.35), (-0.75, -0.05), (deck + 1.4, deck + 1.9), IRON)
    return m


def _sand_house() -> Model:
    """A sand drying house in metres, by track along u at v = 0, standing on its -v side: a
    brick house with a slate roof where a stove dries the sand, its iron stove pipe smoking; a
    raised round bin of dry sand on four braced legs with a ladder, the pipe the sand is blown up
    by and its delivery pipe and hose over the track to fill engines' sand boxes; wet sand heaped
    in a bay of sleepers by the house."""
    m = Model()
    near, far = -5.4, -9.4
    walls(m, (-3.2, 3.2), (far, near), 3.4, SOOT_BRICK, STONE)
    _gable(m, (-3.2, 3.2), (far, near), (3.4, 5.4), SOOT_BRICK, 0.3)
    face = _Wall((-3.2, near), (3.2, near), (0.0, 1.0))
    face.rect(m, (1.1, 2.4), (0.15, 2.5), DOOR_GREEN)
    face.rect(m, (0.95, 2.55), (2.5, 2.7), DRESSING)
    _window(face, m, (4.0, 5.4), (1.2, 2.5), (2, 2), head=0.3)
    end = _Wall((-3.2, near), (-3.2, far), (-1.0, 0.0))
    _window(end, m, (1.4, 2.6), (1.2, 2.5), (2, 2), head=0.3)
    upright(m, 1.9, far + 1.0, 0.2, (4.0, 8.0), ENGINE)
    cone(m, 1.9, far + 1.0, 0.45, 0.4, ENGINE, 8.0)
    _puffs(m, 1.9, far + 1.0, 8.5, 2, 0.5, (226, 224, 218))
    bin_v = -3.4
    for du in (-0.95, 0.95):
        for dv in (-0.95, 0.95):
            m.box((du - 0.1, du + 0.1), (bin_v + dv - 0.1, bin_v + dv + 0.1), (0.0, 5.5), IRON)
    with m.fine():
        for du in (-0.95, 0.95):
            _rod(m, (du, bin_v - 0.95, 0.4), (du, bin_v + 0.95, 4.6), 0.04, IRON)
            _rod(m, (du, bin_v + 0.95, 0.4), (du, bin_v - 0.95, 4.6), 0.04, IRON)
        for dv in (-0.95, 0.95):
            _rod(m, (-0.95, bin_v + dv, 0.4), (0.95, bin_v + dv, 4.6), 0.04, IRON)
        for rail in (-0.3, 0.3):
            _rod(m, (-1.35, bin_v + rail, 0.0), (-1.35, bin_v + rail, 7.6), 0.03, IRON)
        for k in range(1, 22):
            z = 7.6 * k / 22
            _rod(m, (-1.35, bin_v - 0.3, z), (-1.35, bin_v + 0.3, z), 0.02, IRON)
    lathe(m, 0.0, bin_v, [(4.4, 0.3), (5.4, 1.3)], TANK_IRON)
    lathe(m, 0.0, bin_v, [(5.4, 1.3), (7.6, 1.3)], TANK_IRON)
    lathe(
        m, 0.0, bin_v, [(7.6, 1.38), (7.75, 1.38), (8.4, 0.25), (8.6, 0.0)], shade(TANK_IRON, 0.8)
    )
    with m.fine():
        for z in (6.1, 6.9):
            lathe(m, 0.0, bin_v, [(z, 1.33), (z + 0.08, 1.33)], shade(TANK_IRON, 0.7), cap=None)
    _rod(m, (0.0, bin_v + 0.6, 4.7), (0.0, -0.3, 4.35), 0.12, IRON)
    _rod(m, (0.0, -0.3, 4.35), (0.0, -0.15, 3.7), 0.11, LEATHER)
    _rod(m, (-1.0, near + 0.1, 3.0), (-0.5, bin_v - 0.9, 8.0), 0.12, IRON)
    sand = (-5.6, -7.6)
    for side in (-1.6, 1.6):
        m.box(
            (sand[0] - 1.6, sand[0] + 1.6),
            (sand[1] + side - 0.12, sand[1] + side + 0.12),
            (0.0, 0.75),
            SLEEPER,
        )
    m.box((sand[0] - 1.72, sand[0] - 1.48), (sand[1] - 1.6, sand[1] + 1.6), (0.0, 0.75), SLEEPER)
    _heap(m, sand[0], sand[1], 1.5, 1.2, SAND)
    with m.fine():
        for at, size in (((0.6, -2.0), 0.9), ((-0.8, -4.4), 0.7)):
            _disc(m, at, size, shade(SAND, 0.9), 0.05, 12)
    return m


def _water_tower() -> Model:
    """The second level's water tower in metres, its middle at the origin: a square brick base
    with cream quoins, arched windows and a door, and on it, out over the walls on iron brackets,
    an open tank of flanged iron plates full of water, with a ladder and a level gauge, its pipe
    down to the ground."""
    m = Model()
    half, base, tank = 3.2, 5.6, 2.6
    walls(m, (-half, half), (-half, half), base, SOOT_BRICK, STONE)
    for wall in (
        _Wall((-half, -half), (half, -half), (0.0, -1.0)),
        _Wall((-half, half), (half, half), (0.0, 1.0)),
        _Wall((-half, -half), (-half, half), (-1.0, 0.0)),
        _Wall((half, -half), (half, half), (1.0, 0.0)),
    ):
        span = 2 * half
        for edge in (0.0, span - 0.45):
            for k in range(6):
                z = 0.4 + k * 0.85
                wide_quoin = 0.45 if k % 2 else 0.3
                s0 = edge if edge == 0.0 else span - wide_quoin
                wall.rect(m, (s0, s0 + wide_quoin), (z, z + 0.42), DRESSING, 0.05)
        wall.rect(m, (0.0, span), (base - 0.5, base), DRESSING, 0.06)
        _window(wall, m, (half - 0.6, half + 0.6), (3.2, 4.6), (2, 3), head=0.6)
    door = _Wall((half, -half), (half, half), (1.0, 0.0))
    door.rect(m, (half - 0.7, half + 0.7), (0.15, 2.6), DOOR_GREEN, 0.1)
    door.rect(m, (half - 0.85, half + 0.85), (2.6, 2.8), DRESSING, 0.1)
    reach = half + 1.0
    m.box((-half - 0.2, half + 0.2), (-half - 0.2, half + 0.2), (base, base + 0.35), DRESSING)
    m.box((-reach, reach), (-reach, reach), (base + 0.35, base + 0.6), IRON)
    top = base + 0.6 + tank
    m.box((-reach, reach), (-reach, reach), (base + 0.6, top), TANK_IRON)
    _flat(
        m,
        [
            (-reach + 0.3, -reach + 0.3),
            (reach - 0.3, -reach + 0.3),
            (reach - 0.3, reach - 0.3),
            (-reach + 0.3, reach - 0.3),
        ],
        WATER,
        top + 0.01,
    )
    with m.fine():
        for k in range(1, 4):
            z = base + 0.6 + tank * k / 4
            m.box(
                (-reach - 0.06, reach + 0.06),
                (-reach - 0.06, reach + 0.06),
                (z - 0.06, z + 0.06),
                shade(TANK_IRON, 0.7),
            )
        for k in range(1, 7):
            at = -reach + 2 * reach * k / 7
            m.box(
                (at - 0.06, at + 0.06),
                (-reach - 0.07, reach + 0.07),
                (base + 0.6, top),
                shade(TANK_IRON, 0.7),
            )
            m.box(
                (-reach - 0.07, reach + 0.07),
                (at - 0.06, at + 0.06),
                (base + 0.6, top),
                shade(TANK_IRON, 0.7),
            )
        for at in (-half + 0.6, 0.0, half - 0.6):
            for side in (-1.0, 1.0):
                _rod(
                    m,
                    (at, side * half, base - 1.0),
                    (at, side * (reach - 0.1), base + 0.35),
                    0.1,
                    IRON,
                )
                _rod(
                    m,
                    (side * half, at, base - 1.0),
                    (side * (reach - 0.1), at, base + 0.35),
                    0.1,
                    IRON,
                )
        for rail in (-0.3, 0.3):
            _rod(m, (-reach - 0.15, rail, base + 0.6), (-reach - 0.15, rail, top + 0.9), 0.04, IRON)
        for k in range(1, 9):
            z = base + 0.6 + (tank + 0.3) * k / 9
            _rod(m, (-reach - 0.15, -0.3, z), (-reach - 0.15, 0.3, z), 0.03, IRON)
        m.box((reach + 0.02, reach + 0.08), (1.2, 1.8), (base + 0.8, top - 0.2), FRAME_WHITE)
        m.box((reach + 0.08, reach + 0.12), (1.35, 1.65), (base + 2.4, base + 2.7), ENGINE)
    _rod(m, (reach - 0.4, -1.5, base + 0.6), (half + 0.35, -1.5, 0.0), 0.2, IRON)
    m.box((half + 0.1, half + 0.7), (-1.9, -1.1), (0.0, 0.6), STONE)
    m.footprints.append(((-reach, reach), (-reach, reach)))
    return m


def _gable(m: Model, u: Point, v: Point, z: Point, ends: RGB, over: float) -> None:
    """A pitched slate roof in metres over walls `u` by `v`, its ridge along u from eaves at
    `z[0]` to `z[1]`, out `over` past the walls, with gables in `ends`, a dark ridge and, up
    close, courses of slates."""
    (u0, u1), (v0, v1), (low, high) = u, v, z
    out_u, out_v = (u0 - over, u1 + over), (v0 - over, v1 + over)
    drop = (high - low) * over / ((v1 - v0) / 2)
    m.roof(out_u, out_v, (low - drop, high), SLATE, ends)
    for end in u:
        m.faces.append(
            Face(
                [(end, v0, low), (end, v1, low), (end, (v0 + v1) / 2, high)],
                ends,
                (1.0 if end == u1 else -1.0, 0.0, 0.0),
            )
        )
    middle = (v0 + v1) / 2
    m.box(out_u, (middle - 0.12, middle + 0.12), (high - 0.08, high + 0.1), RIDGE)
    with m.fine():
        rows = max(2, round((high - low + drop) / 0.7))
        for k in range(1, rows):
            t = k / rows
            for edge in out_v:
                at = edge + (middle - edge) * t
                lift = low - drop + (high - low + drop) * t
                m.box(out_u, (at - 0.04, at + 0.04), (lift, lift + 0.05), shade(SLATE, 0.8))


def _hip_roof(m: Model, u: Point, v: Point, z: Point, ridge_half: float, color: RGB) -> None:
    """A hipped roof over `u` by `v` from its eaves at `z[0]` to a ridge at `z[1]` along u,
    `ridge_half` either side of its middle."""
    (u0, u1), (v0, v1), (low, high) = u, v, z
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    r0, r1 = mu - ridge_half, mu + ridge_half
    _quad(
        m, [(u0, v0, low), (u1, v0, low), (r1, mv, high), (r0, mv, high)], color, (0.0, -1.0, 1.0)
    )
    _quad(m, [(u1, v1, low), (u0, v1, low), (r0, mv, high), (r1, mv, high)], color, (0.0, 1.0, 1.0))
    _quad(m, [(u0, v1, low), (u0, v0, low), (r0, mv, high)], shade(color, 0.96), (-1.0, 0.0, 1.0))
    _quad(m, [(u1, v0, low), (u1, v1, low), (r1, mv, high)], shade(color, 0.96), (1.0, 0.0, 1.0))
    with m.fine():
        m.box((r0 - 0.1, r1 + 0.1), (mv - 0.12, mv + 0.12), (high - 0.08, high + 0.1), RIDGE)


def _bay_walls(
    m: Model,
    ends: tuple[bool, bool],
    profile: list[Point],
    front: float,
    back: float,
    color: RGB,
) -> tuple[_Wall, _Wall]:
    """A stall's back wall and, where it ends the hall, its side walls, in metres in the stall's
    own frame (its doors at u = 0, facing -u, its back DEPTH along u): brick on a stone plinth up
    to `back` at the back, the sides' tops following the roof's `profile` of (u, z) from its
    front wall `front` high; returns its front and back walls to lay things on."""
    w0, w1 = DOORS * SPREAD, BACKS * SPREAD
    front_wall = _Wall((0.0, -w0), (0.0, w0), (-1.0, 0.0))
    back_wall = _Wall((DEPTH, -w1), (DEPTH, w1), (1.0, 0.0))
    back_wall.face(m, [(0.0, 0.0), (2 * w1, 0.0), (2 * w1, back), (0.0, back)], color)
    back_wall.rect(m, (0.0, 2 * w1), (0.0, 0.6), STONE, 0.05)
    back_wall.rect(m, (0.0, 2 * w1), (back - 0.45, back), DRESSING, 0.06)
    for edge in (0.0, 2 * w1 - 0.45):
        back_wall.rect(m, (edge, edge + 0.45), (0.6, back - 0.45), shade(color, 0.9), 0.08)
    with m.fine():
        back_wall.rect(m, (0.1, 0.32), (0.0, back - 0.1), ENGINE, 0.16)
    for sign, is_end in zip((-1.0, 1.0), ends, strict=True):
        if not is_end:
            continue
        side = _Wall((0.0, sign * w0), (DEPTH, sign * w1), (0.0, sign))
        stretch = side.length / DEPTH
        outline = (
            [(0.0, 0.0), (side.length, 0.0), (side.length, back)]
            + [(u * stretch, z) for u, z in reversed(profile) if 0.0 < u < DEPTH]
            + [(0.0, front)]
        )
        side.face(m, outline, color)
        side.rect(m, (0.0, side.length), (0.0, 0.6), STONE, 0.05)
        for edge in (0.0, side.length - 0.5):
            side.rect(m, (edge, edge + 0.5), (0.6, min(front, back) - 0.3), shade(color, 0.9), 0.08)
        for at in (0.3, 0.55, 0.8):
            s = side.length * at
            _window(side, m, (s - 0.9, s + 0.9), (2.2, 4.4), (3, 3), head=0.9, frame=DRESSING)
        side.rect(m, (1.6, 2.8), (0.15, 2.6), DOOR_GREEN)
        side.rect(m, (1.45, 2.95), (2.6, 2.8), DRESSING)
    return front_wall, back_wall


def _roof(m: Model, profile: list[Point], color: RGB, courses: bool = True) -> None:
    """A stall's roof, in metres in its own frame, through `profile`'s (u, z) points from its
    front eaves to its back eaves, each slope as wide as the stall there, with courses of slates
    up close."""
    for (u0, z0), (u1, z1) in itertools.pairwise(profile):
        if abs(u1 - u0) < 1e-6:
            continue
        w0, w1 = (DOORS + u0) * SPREAD, (DOORS + u1) * SPREAD
        out = (0.0, 0.0, 1.0)
        _quad(m, [(u0, -w0, z0), (u0, w0, z0), (u1, w1, z1), (u1, -w1, z1)], color, out)
        if not courses:
            continue
        with m.fine():
            run = math.hypot(u1 - u0, z1 - z0)
            count = max(1, round(run / 0.8))
            for k in range(1, count):
                t = k / count
                ua, za = u0 + (u1 - u0) * t, z0 + (z1 - z0) * t + 0.04
                ub, zb = ua + (u1 - u0) * 0.05 / run, za + (z1 - z0) * 0.05 / run
                wa, wb = (DOORS + ua) * SPREAD, (DOORS + ub) * SPREAD
                _quad(
                    m,
                    [(ua, -wa, za), (ua, wa, za), (ub, wb, zb), (ub, -wb, zb)],
                    shade(color, 0.84),
                    out,
                )


def _rooflights(
    m: Model, a: Point, b: Point, up: Point, lights: list[Point], bars: int = 4
) -> None:
    """Glazed lights in white frames lying on a stall's roof slope from `a` to `b`, each a (u, z)
    in metres in the stall's frame: from `up[0]` to `up[1]` of the way along the slope, each
    light from `s0` to `s1` of the way across the stall (-1 to 1), parted by `bars` up close."""
    (u0, z0), (u1, z1) = a, b
    run = math.hypot(u1 - u0, z1 - z0)

    def at(t: float, s: float, lift: float) -> Vec3:
        u = u0 + (u1 - u0) * t
        return (u, s * (DOORS + u) * SPREAD, z0 + (z1 - z0) * t + lift)

    t0, t1 = up
    for s0, s1 in lights:
        for grow, color, lift in ((0.15, FRAME_WHITE, 0.05), (0.0, GLASS, 0.09)):
            dt = grow / run
            ds = grow / ((DOORS + (u0 + u1) / 2) * SPREAD)
            corners = [
                at(t0 - dt, s0 - ds, lift),
                at(t0 - dt, s1 + ds, lift),
                at(t1 + dt, s1 + ds, lift),
                at(t1 + dt, s0 - ds, lift),
            ]
            _quad(m, corners, color, (0.0, 0.0, 1.0))
        with m.fine():
            for k in range(1, bars):
                t = t0 + (t1 - t0) * k / bars
                bar = 0.05 / run
                _quad(
                    m,
                    [
                        at(t - bar, s0, 0.12),
                        at(t - bar, s1, 0.12),
                        at(t + bar, s1, 0.12),
                        at(t + bar, s0, 0.12),
                    ],
                    FRAME_WHITE,
                    (0.0, 0.0, 1.0),
                )


def _parked(m: Model) -> None:
    """A tank engine standing in a stall, its front just inside the doors, in metres in the
    stall's frame."""
    _turned_into(m, _locomotive(), math.pi, 0.7, 0.0)


def _arched_bay(ends: tuple[bool, bool], engine: bool, smoking: bool) -> Model:
    """A stall of the second level's half-roundhouse in metres, in its own frame (its doors at
    u = 0 facing -u, the turntable that way): sooty brick walls, a round-arched doorway with a
    cream brick ring and keystone over green doors swung open and a fanlight above them, a
    pitched slate roof with a louvred smoke vent along its ridge, a smoke jack over where an
    engine's chimney stands and a rooflight behind, and round-headed windows in its back wall."""
    m = Model()
    front_high, ridge_at, ridge_high, back_high = 7.4, 0.42 * DEPTH, 10.6, 6.6
    w0, w1 = DOORS * SPREAD, BACKS * SPREAD
    half, spring = min(2.15, w0 - 0.65), 4.4
    m.footprints.append(((0.0, DEPTH), (-w1, w1)))
    profile = [(-0.5, front_high - 0.15), (ridge_at, ridge_high), (DEPTH + 0.5, back_high - 0.15)]
    wall_profile = [(0.0, front_high), (ridge_at, ridge_high - 0.15), (DEPTH, back_high)]
    front, back = _bay_walls(m, ends, wall_profile, front_high, back_high, SOOT_BRICK)
    arch = _arc(w0, spring, half, half)
    front.face(m, [(0.0, 0.0), (w0 - half, 0.0), (w0 - half, spring), (0.0, spring)], SOOT_BRICK)
    front.face(
        m, [(w0 + half, 0.0), (2 * w0, 0.0), (2 * w0, spring), (w0 + half, spring)], SOOT_BRICK
    )
    front.face(
        m,
        [(0.0, spring)] + arch + [(2 * w0, spring), (2 * w0, front_high), (0.0, front_high)],
        SOOT_BRICK,
    )
    ring = _arc(w0, spring, half + 0.45, half + 0.45, 12)
    front.face(m, ring + list(reversed(arch)), DRESSING, 0.05)
    front.face(
        m,
        [
            (w0 - 0.3, spring + half - 0.05),
            (w0 + 0.3, spring + half - 0.05),
            (w0 + 0.38, spring + half + 0.6),
            (w0 - 0.38, spring + half + 0.6),
        ],
        shade(DRESSING, 1.06),
        0.09,
    )
    for edge in (w0 - half - 0.55, w0 + half):
        front.rect(m, (edge, edge + 0.55), (spring - 0.3, spring), DRESSING, 0.08)
    front.rect(m, (0.0, 2 * w0), (0.0, 0.55), STONE, 0.05)
    front.rect(m, (0.0, 2 * w0), (front_high - 0.4, front_high), DRESSING, 0.06)
    for edge in (0.0, 2 * w0 - 0.3):
        front.rect(m, (edge, edge + 0.3), (0.55, front_high - 0.4), DRESSING, 0.06)
    with m.fine():
        front.face(
            m,
            [
                (w0 - half + 0.4, spring + half + 0.5),
                (w0 + half - 0.4, spring + half + 0.5),
                (w0 + half - 0.9, front_high - 0.4),
                (w0 - half + 0.9, front_high - 0.4),
            ],
            SOOTED,
            0.08,
        )
    fan = _Wall((0.35, -w0), (0.35, w0), (-1.0, 0.0))
    fan.face(m, arch, PANE)
    with m.fine():
        fan.rect(m, (w0 - half, w0 + half), (spring - 0.12, spring + 0.06), TRIM, 0.03)
        for a in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
            tip = (w0 - half * math.cos(a), spring + half * math.sin(a))
            fan.face(
                m,
                [
                    (w0 - 0.05, spring),
                    (w0 + 0.05, spring),
                    (tip[0] + 0.05, tip[1]),
                    (tip[0] - 0.05, tip[1]),
                ],
                TRIM,
                0.03,
            )
        inner = _arc(w0, spring, half * 0.42, half * 0.42, 6)
        fan.face(m, inner + [(w0 + half * 0.32, spring)], TRIM, 0.04)
    inside = _Wall((3.0, -half), (3.0, half), (-1.0, 0.0))
    inside.face(m, [(0.0, 0.0), (2 * half, 0.0), (2 * half, spring), (0.0, spring)], INSIDE)
    for edge, toward in ((-half, 1.0), (half, -1.0)):
        jamb = _Wall((0.0, edge), (3.0, edge), (0.0, toward))
        jamb.face(m, [(0.0, 0.0), (0.6, 0.0), (0.6, spring), (0.0, spring)], REVEAL)
        jamb.face(m, [(0.6, 0.0), (3.0, 0.0), (3.0, spring), (0.6, spring)], INSIDE)
    for hinge_side in (-1.0, 1.0):
        _leaf(
            m,
            (-0.05, hinge_side * half),
            _swung(hinge_side, math.radians(100)),
            half,
            spring - 0.15,
            _panelled_leaf,
        )
    _roof(m, profile, SLATE)
    _rooflights(m, (ridge_at, ridge_high), profile[-1], (0.3, 0.68), [(-0.28, 0.28)])
    m.box(
        (ridge_at - 0.15, ridge_at + 0.15),
        (-(DOORS + ridge_at) * SPREAD, (DOORS + ridge_at) * SPREAD),
        (ridge_high - 0.08, ridge_high + 0.14),
        RIDGE,
    )
    vent_half = (DOORS + ridge_at) * SPREAD - 0.6
    m.box(
        (ridge_at - 0.8, ridge_at + 0.8),
        (-vent_half, vent_half),
        (ridge_high - 0.3, ridge_high + 0.9),
        BATTEN,
    )
    with m.fine():
        for k in range(5):
            z = ridge_high + 0.02 + 0.16 * k
            for face_u in (ridge_at - 0.82, ridge_at + 0.82):
                m.box(
                    (face_u - 0.02, face_u + 0.02), (-vent_half, vent_half), (z, z + 0.07), INSIDE
                )
    for low_u, high_u in ((ridge_at - 1.15, ridge_at), (ridge_at + 1.15, ridge_at)):
        _quad(
            m,
            [
                (low_u, -vent_half - 0.2, ridge_high + 0.85),
                (low_u, vent_half + 0.2, ridge_high + 0.85),
                (high_u, vent_half + 0.2, ridge_high + 1.35),
                (high_u, -vent_half - 0.2, ridge_high + 1.35),
            ],
            SLATE,
            (0.0, 0.0, 1.0),
        )
    jack = 3.6
    roof_at = profile[0][1] + (ridge_high - profile[0][1]) * (jack - profile[0][0]) / (
        ridge_at - profile[0][0]
    )
    m.box((jack - 0.6, jack + 0.6), (-0.6, 0.6), (roof_at - 0.4, roof_at + 0.8), IRON)
    upright(m, jack, 0.0, 0.36, (roof_at + 0.8, roof_at + 2.6), IRON)
    cone(m, jack, 0.0, 0.62, 0.45, IRON, roof_at + 2.75)
    with m.fine():
        upright(m, jack, 0.0, 0.2, (roof_at + 2.6, roof_at + 2.8), IRON)
        _quad(
            m,
            [
                (jack + 0.6, -1.0, roof_at + 0.55),
                (jack + 0.6, 1.0, roof_at + 0.55),
                (ridge_at - 1.2, 1.4, ridge_high - 0.2),
                (ridge_at - 1.2, -1.4, ridge_high - 0.2),
            ],
            shade(SLATE, 0.68),
            (0.0, 0.0, 1.0),
        )
    if smoking:
        _puffs(m, jack, 0.0, roof_at + 3.2, 3, 0.6)
    for at in (w1 - 5.2, w1, w1 + 5.2):
        _window(back, m, (at - 1.1, at + 1.1), (1.8, 4.2), (3, 4), head=1.1, frame=DRESSING)
    with m.fine():
        for at in (w1 - 2.6, w1 + 2.6):
            back.rect(m, (at - 0.08, at + 0.08), (0.0, back_high - 0.1), ENGINE, 0.12)
    if engine:
        _parked(m)
    return m


def _glazed_bay(ends: tuple[bool, bool], engine: bool, smoking: bool) -> Model:
    """A stall of the third level's roundhouse in metres, in its own frame (its doors at u = 0
    facing -u): sooty brick walls, a wide doorway under a steel lintel between cream pilasters
    with its number over it and glazed steel doors swung open, a slate roof with a glazed
    clerestory round its middle, a tall smoke jack and two rooflights behind, and wide steel
    windows in its back wall."""
    m = Model()
    front_high, back_high = 7.8, 7.4
    low_at, high_at, crest = 0.3 * DEPTH, 0.57 * DEPTH, 0.44 * DEPTH
    clear_low, clear_high, crest_high = 10.2, 11.8, 12.3
    w0, w1 = DOORS * SPREAD, BACKS * SPREAD
    half, opening = min(2.35, w0 - 0.5), 5.6
    m.footprints.append(((0.0, DEPTH), (-w1, w1)))
    profile = [
        (-0.5, front_high - 0.15),
        (low_at, clear_low),
        (low_at, clear_high),
        (crest, crest_high),
        (high_at, clear_high),
        (high_at, clear_low),
        (DEPTH + 0.5, back_high - 0.15),
    ]
    wall_profile = [(0.0, front_high)] + profile[1:-1] + [(DEPTH, back_high)]
    front, back = _bay_walls(m, ends, wall_profile, front_high, back_high, SOOT_BRICK)
    front.face(m, [(0.0, 0.0), (w0 - half, 0.0), (w0 - half, opening), (0.0, opening)], SOOT_BRICK)
    front.face(
        m, [(w0 + half, 0.0), (2 * w0, 0.0), (2 * w0, opening), (w0 + half, opening)], SOOT_BRICK
    )
    front.face(
        m, [(0.0, opening), (2 * w0, opening), (2 * w0, front_high), (0.0, front_high)], SOOT_BRICK
    )
    front.rect(m, (w0 - half - 0.35, w0 + half + 0.35), (opening, opening + 0.45), IRON, 0.08)
    for edge in (0.0, 2 * w0 - 0.4):
        front.rect(m, (edge, edge + 0.4), (0.0, front_high), CONCRETE, 0.1)
    front.rect(m, (0.0, 2 * w0), (front_high - 0.5, front_high), CONCRETE, 0.1)
    front.rect(m, (0.0, 2 * w0), (0.0, 0.5), CONCRETE, 0.06)
    with m.fine():
        front.rect(m, (w0 - 0.35, w0 + 0.35), (6.35, 6.85), FRAME_WHITE, 0.1)
        front.rect(m, (w0 - 0.08, w0 + 0.08), (6.45, 6.75), ENGINE, 0.12)
        front.face(
            m,
            [
                (w0 - half + 0.3, opening + 0.45),
                (w0 + half - 0.3, opening + 0.45),
                (w0 + half - 0.8, front_high - 0.5),
                (w0 - half + 0.8, front_high - 0.5),
            ],
            SOOTED,
            0.08,
        )
    inside = _Wall((3.0, -half), (3.0, half), (-1.0, 0.0))
    inside.face(m, [(0.0, 0.0), (2 * half, 0.0), (2 * half, opening), (0.0, opening)], INSIDE)
    for edge, toward in ((-half, 1.0), (half, -1.0)):
        jamb = _Wall((0.0, edge), (3.0, edge), (0.0, toward))
        jamb.face(m, [(0.0, 0.0), (0.5, 0.0), (0.5, opening), (0.0, opening)], CONCRETE)
        jamb.face(m, [(0.5, 0.0), (3.0, 0.0), (3.0, opening), (0.5, opening)], INSIDE)
    for hinge_side in (-1.0, 1.0):
        _leaf(
            m,
            (-0.05, hinge_side * half),
            _swung(hinge_side, math.radians(96)),
            half,
            opening - 0.1,
            _glazed_leaf,
        )
    _roof(m, [profile[0], (low_at, clear_low)], SLATE)
    _roof(
        m,
        [(low_at - 0.3, clear_high), (crest, crest_high), (high_at + 0.3, clear_high)],
        shade(SLATE, 0.85),
        courses=False,
    )
    _roof(m, [(high_at, clear_low), (DEPTH + 0.5, back_high - 0.15)], SLATE)
    _rooflights(
        m,
        (high_at, clear_low),
        (DEPTH + 0.5, back_high - 0.15),
        (0.18, 0.78),
        [(-0.62, -0.24), (0.24, 0.62)],
        6,
    )
    for at, toward in ((low_at, -1.0), (high_at, 1.0)):
        w = (DOORS + at) * SPREAD
        band = _Wall((at, -w), (at, w), (toward, 0.0))
        band.face(
            m,
            [(0.0, clear_low), (2 * w, clear_low), (2 * w, clear_high), (0.0, clear_high)],
            SOOT_BRICK,
        )
        band.rect(m, (0.2, 2 * w - 0.2), (clear_low + 0.2, clear_high - 0.15), FRAME_WHITE, 0.05)
        band.rect(m, (0.3, 2 * w - 0.3), (clear_low + 0.3, clear_high - 0.25), GLASS, 0.08)
        with m.fine():
            count = max(2, round(2 * w / 0.9))
            for k in range(1, count):
                s = 2 * w * k / count
                band.rect(
                    m, (s - 0.04, s + 0.04), (clear_low + 0.3, clear_high - 0.25), FRAME_WHITE, 0.1
                )
    jack = 3.4
    roof_at = profile[0][1] + (clear_low - profile[0][1]) * (jack - profile[0][0]) / (
        low_at - profile[0][0]
    )
    lathe(m, jack, 0.0, [(roof_at - 0.3, 1.1), (roof_at + 0.9, 0.5)], SOOT)
    upright(m, jack, 0.0, 0.48, (roof_at + 0.9, 14.3), SOOT)
    lathe(m, jack, 0.0, [(14.45, 0.95), (15.0, 0.08)], SOOT)
    with m.fine():
        upright(m, jack, 0.0, 0.3, (14.3, 14.5), SOOT)
        for z in (11.0, 12.8):
            upright(m, jack, 0.0, 0.52, (z, z + 0.12), shade(SOOT, 0.75))
        _quad(
            m,
            [
                (jack + 0.9, -1.2, roof_at + 0.45),
                (jack + 0.9, 1.2, roof_at + 0.45),
                (low_at - 0.1, 1.6, clear_low - 0.05),
                (low_at - 0.1, -1.6, clear_low - 0.05),
            ],
            shade(SLATE, 0.66),
            (0.0, 0.0, 1.0),
        )
    if smoking:
        _puffs(m, jack, 0.0, 15.2, 3, 0.7)
    for at in (w1 - 4.4, w1 + 4.4):
        _window(
            back,
            m,
            (at - 1.8, at + 1.8),
            (1.9, 5.2),
            (4, 4),
            head=0.5,
            frame=FRAME_WHITE,
            glass=PANE,
        )
    with m.fine():
        back.rect(m, (w1 - 0.08, w1 + 0.08), (0.0, back_high - 0.1), ENGINE, 0.12)
    if engine:
        _parked(m)
    return m


def _office() -> Model:
    """The third level's office in metres against a wall along u at v = 0, standing on its +v
    side: two storeys of sooty brick with cream bands, sash windows in white frames, a door
    under a canopy, a hipped slate roof and two chimneys."""
    m = Model()
    start, stop, near, far, high = 0.6, 16.0, 0.3, 7.3, 7.4
    walls(m, (start, stop), (near, far), high, SOOT_BRICK, STONE)
    outer = _Wall((start, far), (stop, far), (0.0, 1.0))
    end = _Wall((start, near), (start, far), (-1.0, 0.0))
    for wall, span in ((outer, stop - start), (end, far - near)):
        wall.rect(m, (0.0, span), (0.0, 0.6), STONE, 0.05)
        wall.rect(m, (0.0, span), (3.5, 3.75), DRESSING, 0.06)
        wall.rect(m, (0.0, span), (high - 0.4, high), DRESSING, 0.06)
    for k in range(6):
        at = 1.4 + k * 2.55
        if k != 2:
            _window(
                outer, m, (at - 0.55, at + 0.55), (1.0, 2.8), (2, 2), head=0.2, frame=FRAME_WHITE
            )
        _window(outer, m, (at - 0.55, at + 0.55), (4.4, 6.2), (2, 2), head=0.2, frame=FRAME_WHITE)
    door_at = 1.4 + 2 * 2.55
    outer.rect(m, (door_at - 0.65, door_at + 0.65), (0.25, 2.7), DOOR_GREEN, 0.08)
    with m.fine():
        outer.rect(m, (door_at - 0.5, door_at + 0.5), (2.2, 2.6), PANE, 0.11)
    m.box((door_at + start - 1.2, door_at + start + 1.2), (far, far + 1.1), (2.95, 3.1), IRON)
    for edge in (-1.1, 1.1):
        _rod(
            m,
            (door_at + start + edge, far, 3.6),
            (door_at + start + edge, far + 1.1, 3.0),
            0.04,
            IRON,
        )
    m.box((door_at + start - 0.9, door_at + start + 0.9), (far, far + 0.9), (0.0, 0.25), STONE)
    for at in (1.8, 4.9):
        _window(end, m, (at - 0.55, at + 0.55), (1.0, 2.8), (2, 2), head=0.2, frame=FRAME_WHITE)
        _window(end, m, (at - 0.55, at + 0.55), (4.4, 6.2), (2, 2), head=0.2, frame=FRAME_WHITE)
    with m.fine():
        outer.rect(m, (door_at - 2.2, door_at + 2.2), (3.85, 4.25), (40, 52, 80), 0.08)
        for k in range(9):
            s = door_at - 1.9 + k * 0.48
            outer.rect(m, (s, s + 0.28), (3.95, 4.15), TRIM, 0.1)
    _hip_roof(m, (start - 0.4, stop + 0.4), (near - 0.4, far + 0.4), (high, high + 2.8), 4.0, SLATE)
    for at in (4.0, 12.6):
        m.box((at - 0.45, at + 0.45), (3.4, 4.2), (high + 1.5, high + 4.0), SOOT_BRICK)
        m.box((at - 0.55, at + 0.55), (3.3, 4.3), (high + 4.0, high + 4.2), DRESSING)
        upright(m, at - 0.18, 3.8, 0.13, (high + 4.2, high + 4.6), (150, 84, 58))
        upright(m, at + 0.18, 3.8, 0.13, (high + 4.2, high + 4.6), (150, 84, 58))
    _puffs(m, 12.6, 3.8, high + 4.6, 2, 0.45)
    return m


def _stores() -> Model:
    """The third level's stores in metres against a wall along u at v = 0, standing on its -v
    side: a single storey of sooty brick under a slate roof, a wide loading door onto a
    platform stacked with crates and drums, and windows."""
    m = Model()
    start, stop, near, far, high = 0.6, 14.0, -0.3, -6.3, 4.4
    walls(m, (start, stop), (far, near), high, SOOT_BRICK, STONE)
    _gable(m, (start, stop), (far, near), (high, high + 2.4), SOOT_BRICK, 0.35)
    outer = _Wall((start, far), (stop, far), (0.0, -1.0))
    outer.rect(m, (0.0, stop - start), (0.0, 0.6), STONE, 0.05)
    outer.rect(m, (0.0, stop - start), (high - 0.35, high), DRESSING, 0.06)
    for at in (2.2, 5.6, 12.0):
        _window(outer, m, (at - 0.8, at + 0.8), (1.4, 3.2), (3, 3), head=0.3, frame=FRAME_WHITE)
    outer.rect(m, (7.6, 10.2), (0.9, 3.6), DOOR_GREEN, 0.08)
    outer.rect(m, (7.45, 10.35), (3.6, 3.8), DRESSING, 0.08)
    with m.fine():
        for k in range(1, 6):
            at = 7.6 + 2.6 * k / 6
            outer.rect(m, (at - 0.03, at + 0.03), (0.9, 3.6), shade(DOOR_GREEN, 0.75), 0.1)
    m.box((6.6, 11.2), (far - 2.0, far), (0.0, 1.0), CONCRETE)
    for at, color in ((7.2, CRATE), (7.9, CRATE)):
        m.box((at - 0.3, at + 0.3), (far - 1.6, far - 1.0), (1.0, 1.6), color)
    _drum_on(m, 10.2, far - 1.2, 1.0, BUFFER_BEAM)
    _drum_on(m, 10.6, far - 0.6, 1.0, IRON_GREEN)
    end = _Wall((stop, far), (stop, near), (1.0, 0.0))
    _window(end, m, (2.2, 3.8), (1.4, 3.2), (3, 3), head=0.3, frame=FRAME_WHITE)
    return m


def _drum_on(m: Model, u: float, v: float, z: float, color: RGB) -> None:
    """An oil drum standing at (u, v) on something `z` high."""
    upright(m, u, v, 0.3, (z, z + 0.88), color)


def _coaling_tower() -> Model:
    """The third level's coaling tower in metres, over track along u through the origin: a
    concrete bunker on four legs the engines run under, chutes over the track at both ends, a
    skip hoist up its side to the house on top."""
    m = Model()
    legs, bunker_low, bunker_high, house_high = 2.6, 4.8, 8.0, 9.8
    for du in (-legs, legs):
        for dv in (-3.4, 3.4):
            m.box((du - 0.4, du + 0.4), (dv - 0.4, dv + 0.4), (0.0, bunker_low), CONCRETE)
    m.box((-3.2, 3.2), (-4.0, 4.0), (bunker_low, bunker_high), CONCRETE)
    with m.fine():
        for k in range(1, 4):
            z = bunker_low + (bunker_high - bunker_low) * k / 4
            m.box((-3.24, 3.24), (-4.04, 4.04), (z - 0.06, z + 0.06), STAIN)
        for du in (-3.24, 3.24):
            for dv in (-2.4, 0.0, 2.4):
                m.box(
                    (du - 0.02, du + 0.02),
                    (dv - 0.4, dv + 0.4),
                    (bunker_low + 0.4, bunker_high - 2.0),
                    shade(STAIN, 0.9),
                )
    m.box((-3.4, 3.4), (-4.2, 4.2), (bunker_high, bunker_high + 0.35), shade(CONCRETE, 0.92))
    m.box((-2.4, 2.4), (-2.8, 4.6), (bunker_high + 0.35, house_high), CONCRETE)
    m.box((-2.6, 2.6), (-3.0, 4.8), (house_high, house_high + 0.3), shade(CONCRETE, 0.85))
    for du, toward in ((-2.4, -1.0), (2.4, 1.0)):
        side = _Wall((du, -2.8), (du, 4.6), (toward, 0.0))
        for at in (1.4, 3.7, 6.0):
            _window(
                side,
                m,
                (at - 0.6, at + 0.6),
                (bunker_high + 0.7, house_high - 0.4),
                (2, 2),
                frame=FRAME_WHITE,
                sill=None,
            )
    for du in (-1.0, 1.0):
        _quad(
            m,
            [
                (du * 3.2, -1.1, bunker_low + 0.6),
                (du * 3.2, 1.1, bunker_low + 0.6),
                (du * 4.8, 0.9, bunker_low - 0.9),
                (du * 4.8, -0.9, bunker_low - 0.9),
            ],
            IRON,
            (du, 0.0, 1.0),
        )
        _quad(
            m,
            [
                (du * 3.2, -1.1, bunker_low + 0.6),
                (du * 3.2, 1.1, bunker_low + 0.6),
                (du * 4.8, 0.9, bunker_low - 0.9),
                (du * 4.8, -0.9, bunker_low - 0.9),
            ],
            shade(IRON, 0.8),
            (-du, 0.0, -1.0),
        )
        for dv in (-1.0, 1.0):
            _quad(
                m,
                [
                    (du * 3.2, dv * 1.1, bunker_low + 0.6),
                    (du * 4.8, dv * 0.9, bunker_low - 0.9),
                    (du * 4.8, dv * 0.9, bunker_low - 0.4),
                    (du * 3.2, dv * 1.1, bunker_low + 1.1),
                ],
                IRON,
                (0.0, dv, 0.0),
            )
    shaft = (5.2, 6.8)
    for du in (-0.9, 0.9):
        for dv in shaft:
            m.box((du - 0.12, du + 0.12), (dv - 0.12, dv + 0.12), (0.0, house_high + 0.6), IRON)
    with m.fine():
        for k in range(1, 12):
            z = (house_high + 0.6) * k / 12
            for dv in shaft:
                _rod(m, (-0.9, dv, z - 0.8), (0.9, dv, z), 0.04, IRON)
            for du in (-0.9, 0.9):
                m.box((du - 0.05, du + 0.05), shaft, (z - 0.04, z + 0.04), IRON)
    m.box((-1.1, 1.1), (4.4, 7.0), (house_high + 0.6, house_high + 1.8), (122, 88, 56))
    m.box((-1.3, 1.3), (4.2, 7.2), (house_high + 1.8, house_high + 2.0), RIDGE)
    m.box((-0.75, 0.75), (5.4, 6.6), (6.0, 7.6), IRON)
    m.box((-1.8, 1.8), (5.0, 7.4), (0.0, 0.6), CONCRETE)
    _flat(m, [(-1.6, 5.2), (1.6, 5.2), (1.6, 7.2), (-1.6, 7.2)], INSIDE, 0.1)
    m.footprints.append(((-3.2, 3.2), (-4.0, 4.0)))
    return m


def _water_tank() -> Model:
    """The third level's big water tank in metres, its middle at the origin: a riveted steel
    tank under a conical roof on a trestle of braced steel legs, with a walkway round its foot,
    a ladder up and its pipe down the middle."""
    m = Model()
    radius, low, high = 3.6, 4.0, 7.0
    legs = [
        (radius * 0.8 * math.cos(a), radius * 0.8 * math.sin(a))
        for a in (math.pi / 4 + k * math.pi / 2 for k in range(4))
    ]
    for u, v in legs:
        _rod(m, (u * 1.12, v * 1.12, 0.0), (u, v, low), 0.2, IRON)
        m.box(
            (u * 1.12 - 0.5, u * 1.12 + 0.5), (v * 1.12 - 0.5, v * 1.12 + 0.5), (0.0, 0.5), CONCRETE
        )
    with m.fine():
        for (ua, va), (ub, vb) in zip(legs, legs[1:] + legs[:1], strict=True):
            for z0, z1 in ((0.6, low / 2), (low / 2, low - 0.2)):
                ta, tb = 1.12 - 0.12 * z0 / low, 1.12 - 0.12 * z1 / low
                _rod(m, (ua * ta, va * ta, z0), (ub * tb, vb * tb, z1), 0.06, IRON)
                _rod(m, (ub * ta, vb * ta, z0), (ua * tb, va * tb, z1), 0.06, IRON)
            t = 1.06
            _rod(m, (ua * t, va * t, low / 2), (ub * t, vb * t, low / 2), 0.07, IRON)
    upright(m, 0.0, 0.0, 0.5, (0.0, low), IRON)
    lathe(m, 0.0, 0.0, [(low - 0.4, radius + 0.7), (low, radius + 0.7)], IRON, cap=None)
    lathe(m, 0.0, 0.0, [(low, radius), (high, radius)], TANK_IRON)
    lathe(
        m,
        0.0,
        0.0,
        [(high, radius + 0.15), (high + 0.15, radius + 0.15), (high + 1.6, 0.6), (high + 1.8, 0.0)],
        shade(TANK_IRON, 0.75),
    )
    with m.fine():
        for k in range(1, 4):
            z = low + (high - low) * k / 4
            lathe(
                m,
                0.0,
                0.0,
                [(z - 0.05, radius + 0.04), (z + 0.05, radius + 0.04)],
                shade(TANK_IRON, 0.8),
                cap=None,
            )
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            u, v = (radius + 0.7) * math.cos(a), (radius + 0.7) * math.sin(a)
            m.box((u - 0.04, u + 0.04), (v - 0.04, v + 0.04), (low, low + 1.0), IRON)
        lathe(
            m, 0.0, 0.0, [(low + 0.95, radius + 0.72), (low + 1.02, radius + 0.72)], IRON, cap=None
        )
        for rail in (-0.3, 0.3):
            _rod(m, (radius + 1.4, rail, 0.0), (radius + 0.75, rail, low), 0.04, IRON)
            _rod(m, (radius + 0.05, rail, low + 0.9), (radius + 0.05, rail, high + 0.2), 0.04, IRON)
        for k in range(1, 26):
            t = k / 26
            u = radius + 1.4 - 0.65 * t
            _rod(m, (u, -0.3, low * t), (u, 0.3, low * t), 0.025, IRON)
        for k in range(1, 12):
            z = low + 0.9 + (high - low - 0.7) * k / 12
            _rod(m, (radius + 0.08, -0.3, z), (radius + 0.08, 0.3, z), 0.025, IRON)
        for k in range(5):
            a = 2.0 + k * 0.35
            m.box(
                (radius * math.cos(a) - 0.08, radius * math.cos(a) + 0.08),
                (radius * math.sin(a) - 0.08, radius * math.sin(a) + 0.08),
                (low + 1.5, high - 0.6),
                (110, 84, 62),
            )
    m.footprints.append(((-radius, radius), (-radius, radius)))
    return m


def _yard(m: Model, level: int) -> None:
    """The cinder ground of the shed's yard, in cells: round its turntable, along its lead and
    under what stands by it, darker where engines stand and drip."""
    reach = TURNTABLE_RADIUS + 0.04 if level == 1 else STALL_FROM + 0.012
    _disc(m, TURNTABLE, reach, CINDERS, 0.0002, 40)
    _flat(
        m,
        [(TURNTABLE[0], -0.07), (YARD_END, -0.07), (YARD_END, 0.07), (TURNTABLE[0], 0.07)],
        CINDERS,
        0.0002,
    )
    if level == 1:
        _flat(
            m,
            [
                (SHED_FRONT - 0.02, -0.1),
                (TURNTABLE[0], -0.12),
                (TURNTABLE[0], 0.12),
                (SHED_FRONT - 0.02, 0.1),
            ],
            CINDERS,
            0.0002,
        )
        back = SHED_FRONT - (SHED_LENGTH - 0.5) * M
        _flat(
            m,
            [(back, -0.08), (SHED_FRONT, -0.08), (SHED_FRONT, 0.08), (back, 0.08)],
            INSIDE,
            0.0003,
        )
    for k in BUILT[level]:
        angle = STALL_HEADINGS[k]
        _strip(
            m,
            _round(angle, TURNTABLE_RADIUS),
            _round(angle, STALL_FROM - 0.004),
            0.017,
            OIL,
            0.0003,
        )
    _flat(m, [(0.07, -0.022), (0.16, -0.026), (0.2, 0.024), (0.08, 0.02)], WORN, 0.0003)


def _stall_tracks(m: Model, level: int) -> None:
    """The rails from the turntable to each stall's doors and on inside, in cells."""
    for k in BUILT[level]:
        angle = STALL_HEADINGS[k]
        door = _round(angle, STALL_FROM)
        _track(m, _round(angle, TURNTABLE_RADIUS), door)
        if level == 1:
            inside = (SHED_FRONT - 6.0 * M, door[1])
            _track(m, (SHED_FRONT + 0.004, door[1]), inside, shoulders=False)
        else:
            _track(m, door, _round(angle, STALL_FROM + 6.0 * M), shoulders=False)
            angle_floor = [
                _round(angle - 0.2, STALL_FROM - 0.002),
                _round(angle + 0.2, STALL_FROM - 0.002),
                _round(angle + 0.2, STALL_FROM + 0.06),
                _round(angle - 0.2, STALL_FROM + 0.06),
            ]
            _flat(m, angle_floor, INSIDE, 0.0003)


def _lead(m: Model) -> None:
    """The lead track from the turntable to the edge of the shed's cell, with its ash pit."""
    start = TURNTABLE[0] + TURNTABLE_RADIUS
    pit = (start + 0.012, start + 0.052)
    _track(m, (start, 0.0), (pit[0], 0.0))
    _ash_pit(m, *pit)
    _track(m, (pit[1], 0.0), (LEAD_END, 0.0))


def _depot_one(m: Model) -> None:
    """The first level's shed and what stands round it, in cells."""
    shed = _shed_one()
    for k in PARKED[1]:
        road = -_round(STALL_HEADINGS[k], STALL_FROM)[1] / M
        _turned_into(shed, _locomotive(), math.pi, 0.8, road)
    _put(m, shed, math.pi, (SHED_FRONT, 0.0), shadow=True)
    _put(m, _coaling_stage(), 0.0, (0.135, 0.0))
    things = Model()
    _water_crane(things, 0.0, -2.9, 2.9)
    _put(m, things, 0.0, (0.122, 0.0))
    _ash_tubs(m, (0.098, -0.042))
    _put(m, _timber_tank(), 0.0, (-0.235, 0.17))
    _put(m, _cabin(), 0.0, (0.17, -0.16))
    _lamps(m, [(0.062, 0.105), (0.062, -0.1), (0.3, 0.05)], tall_lamp=False)
    _odds(m, [(-0.27, -0.165, "sleepers"), (-0.13, 0.12, "drums")])


def _depot_two(m: Model) -> None:
    """The second level's half-roundhouse and what stands round it, in cells."""
    built = BUILT[2]
    for k in built:
        angle = STALL_HEADINGS[k]
        bay = _arched_bay((k == built[0], k == built[-1]), k in PARKED[2], k == 4)
        _put(m, bay, angle, _round(angle, STALL_FROM), shadow=True)
    _put(m, _water_tower(), 0.0, _round(*WATER_TOWER))
    _put(m, _brick_coal_stage(), 0.0, (0.122, 0.0))
    things = Model()
    _water_crane(things, 0.0, -2.9, 2.9)
    _put(m, things, 0.0, (0.142, 0.0))
    _ash_tubs(m, (0.098, -0.042))
    road = math.radians(98)
    _open_road(m, road, 0.3)
    _put(m, _locomotive(), road + math.pi, _round(road, 0.172))
    _lamps(m, [(0.064, 0.11), (0.064, -0.105), (0.3, 0.055)], tall_lamp=False)
    _odds(m, [(0.02, 0.19, "sleepers"), (0.05, 0.245, "sleepers"), (0.12, -0.13, "drums")])


def _depot_three(m: Model) -> None:
    """The third level's roundhouse and what stands round it, in cells."""
    built = BUILT[3]
    for k in built:
        angle = STALL_HEADINGS[k]
        bay = _glazed_bay((k == built[0], k == built[-1]), k in PARKED[3], k in (3, 6))
        _put(m, bay, angle, _round(angle, STALL_FROM), shadow=True)
    half = (STALL_HEADINGS[1] - STALL_HEADINGS[0]) / 2
    first, last = STALL_HEADINGS[built[0]] - half, STALL_HEADINGS[built[-1]] + half
    corner = STALL_FROM / math.cos(half)
    _put(m, _office(), last, _round(last, corner))
    _put(m, _stores(), first, _round(first, corner))
    _open_road(m, COAL_ROAD, COAL_ROAD_END)
    _put(m, _coaling_tower(), COAL_ROAD + math.pi, _round(COAL_ROAD, COALING_TOWER))
    _put(m, _water_tank(), 0.0, _round(*WATER_TANK))
    things = Model()
    _water_crane(things, 0.0, -2.9, 2.9)
    _put(m, things, 0.0, (0.168, 0.0))
    _ash_tubs(m, (0.1, 0.045))
    _lamps(m, [(0.07, 0.115), (0.07, -0.11), (0.22, -0.045)], tall_lamp=True)
    _odds(m, [(0.13, -0.2, "drums")])


def _open_road(m: Model, angle: float, end: float) -> None:
    """An open road off the turntable at `angle`, running out to `end` from its middle, in
    cells, on cinders, with a buffer stop at its end."""
    _strip(m, _round(angle, TURNTABLE_RADIUS), _round(angle, end + 0.01), 0.03, CINDERS, 0.0002)
    _track(m, _round(angle, TURNTABLE_RADIUS), _round(angle, end))
    stop = Model()
    stop.box((-0.6, 0.0), (-1.4, 1.4), (0.0, 1.2), POST)
    stop.box((-0.6, -0.3), (-1.5, 1.5), (0.7, 1.1), BUFFER_BEAM)
    _put(m, stop, angle, _round(angle, end + 0.002))


def _ash_tubs(m: Model, at: Point) -> None:
    """Two tubs of ash raked out of fireboxes, by the ash pit."""
    part = Model()
    _ash_tub(part, 2.2, 1.4)
    _ash_tub(part, -1.9, 1.9)
    _put(m, part, 0.0, at)


def _lamps(m: Model, spots: list[Point], tall_lamp: bool) -> None:
    """Yard lamps at `spots`, in cells."""
    for at in spots:
        part = Model()
        _lamp(part, 0.0, 0.0, tall_lamp)
        _put(m, part, 0.0, at)


def _odds(m: Model, spots: list[tuple[float, float, str]]) -> None:
    """Stacks of old sleepers and huddles of oil drums at `spots`, in cells."""
    for u, v, kind in spots:
        part = Model()
        if kind == "sleepers":
            _sleeper_stack(part, 0.0, 0.0, 6, 0.4)
            _sleeper_stack(part, 3.2, 0.6, 4, 0.1)
        else:
            for k, (du, dv) in enumerate(((0.0, 0.0), (0.7, 0.2), (0.3, 0.8), (1.2, -0.5))):
                _drum(part, du, dv, (BUFFER_BEAM, IRON_GREEN, ENGINE, IRON_GREEN)[k])
        _put(m, part, 0.0, (u, v))


def roundhouse(level: int = 3, sanded: bool = True) -> Model:
    """An engine shed of `level` (see the module): its yard, the turntable with an engine on it,
    the rails into its stalls and its lead with an ash pit, its shed and what stands round it,
    and, when the station has one, a sand drying house by the lead."""
    m = Model()
    _yard(m, level)
    _turntable_pit(m, level)
    _stall_tracks(m, level)
    _lead(m)
    {1: _depot_one, 2: _depot_two, 3: _depot_three}[level](m)
    bridge = {1: 0.0, 2: STALL_HEADINGS[5], 3: STALL_HEADINGS[3]}[level]
    _put(m, _turntable(level), bridge, TURNTABLE)
    if sanded:
        _put(m, _sand_house(), 0.0, (SAND_HOUSE, 0.0))
    return m


def cattle_pens() -> Model:
    """A fenced pen of trodden straw by a small timber shed with a loading ramp."""
    m = Model()
    for k, color in enumerate((STRAW, shade(STRAW, 0.85))):
        half = 5.0 - k * 1.5
        corners = [(-half, 0), (0, -half / 2), (half, 0), (0, half / 2)]
        ground = [(*spot(px, py), 0.0006 + k * 0.0003) for px, py in corners]
        m.faces.append(Face(ground, color, (0.0, 0.0, 1.0)))
    paddock(m, 0, 0, 5.0)
    u, v, high = (0.1, 0.22), (-0.2, -0.1), 0.09
    walls(m, u, v, high, TIMBER, STONE)
    gable_roof(m, u, v, (high, high + 0.05), shade(TIMBER_TRIM, 1.2), TIMBER, 0.01)
    m.box((0.22, 0.28), (-0.17, -0.13), (0.0, 0.03), TIMBER_TRIM)
    return m


def shed_sprite(heading: int, level: int = 1, sanded: bool = False) -> str:
    """The sprite of an engine shed of `level` whose lead track runs `heading` degrees on the
    map, with a sand drying house by it if `sanded`."""
    return f"engine_shed_{level}_{heading}" + ("_sanded" if sanded else "")


PENS_SPRITE = "cattle_pens_annex"
FACILITIES: dict[str, Callable[[], Sprite]] = {
    shed_sprite(heading, level, sanded): modelled(
        partial(roundhouse, level, sanded),
        across=ROUNDHOUSE_SIZE,
        shadow=0.36,
        heading=math.radians(heading),
    )
    for level in BUILT
    for sanded in (False, True)
    for heading in SHED_HEADINGS
}
FACILITIES[PENS_SPRITE] = modelled(cattle_pens, across=PENS_SIZE, shadow=0.6)
