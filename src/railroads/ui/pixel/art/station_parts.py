"""What stations (railroads.ui.pixel.art.stations) are built of and furnished with, in metres as lit
models (railroads.ui.pixel.art.lit_scene): windows and doors, brackets and canopies, roofs,
dormers, gables and chimneys; the platform and the yard behind it; benches, lamps, luggage,
fences and flowers; and the people waiting for a train.

Buildings lie along u with their front at +v, where the platform and the track are. What stands
on a platform is built round its own middle on the ground and set down by Scene.placed."""

import itertools
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from railroads.ui.pixel.art.harbour import (
    FIGURE,
    GOLD,
    IRON,
    LAMPLIGHT,
    SKIN,
    Wall,
    ball,
    sack,
)
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff

BRICK = Paint((170, 78, 58), Stuff.BRICK)
CHIMNEY_BRICK = Paint((156, 74, 56), Stuff.BRICK)
STONE = Paint((206, 194, 168), Stuff.ASHLAR)
COPING = Paint((202, 196, 182), Stuff.COPING)
SLATE = Paint((96, 100, 110), Stuff.SLATES)
LEAD = Paint((138, 144, 152))
WHITE = Paint((236, 232, 220))
WHITE_TIMBER = Paint((234, 230, 218), Stuff.TIMBER)
POT = Paint((178, 98, 66))
TIMBER = Paint((146, 124, 96), Stuff.TIMBER)
DARK_TIMBER = Paint((78, 56, 42), Stuff.TIMBER)
PICKET = Paint((240, 238, 228))
GRASS_GREEN = (96, 130, 62)
HEDGE = Paint((78, 112, 54), Stuff.LEAVES)
GRAVEL = Paint((172, 156, 126), Stuff.YARD, 5.0)
LEATHER = (
    Paint((122, 72, 44)),
    Paint((64, 74, 104)),
    Paint((152, 128, 92)),
    Paint((112, 46, 40)),
    Paint((70, 84, 64)),
)

# How far from the middle of the track nearest it a platform's edge lies: where the track's bank
# ends up close (railroads.ui.pixel.track_art.BANK).
EDGE_FROM_TRACK = 3.22


# Walls, and what is set in them.


def walls(s: Scene, u: Flat, v: Flat) -> tuple[Wall, Wall, Wall, Wall]:
    """The four walls of a block over `u` by `v`: its front at +v, its end at +u, its back and its
    end at -u, each running from its left end to its right as seen from outside."""
    (u0, u1), (v0, v1) = u, v
    return (
        Wall(s, (u0, v1), (u1, v1)),
        Wall(s, (u1, v1), (u1, v0)),
        Wall(s, (u1, v0), (u0, v0)),
        Wall(s, (u0, v0), (u0, v1)),
    )


def lay(wall: Wall, points: Sequence[Flat], paint: Paint, out: float) -> None:
    """A flat patch on a wall through `points`, each along it and up, standing `out` from it."""
    wall.s.face([wall.spot(a, z, out) for a, z in points], paint, (*wall.out, 0.0))


def opening(
    middle: float, low: float, wide: float, high: float, rise: float = 0.0, grow: float = 0.0
) -> list[Flat]:
    """The outline of an opening in a wall, along it and up, `wide` by `high` from `low` up, its
    head an arch `rise` high, half its width for a round one; `grow` bigger at its sides and
    head."""
    half, top = wide / 2 + grow, low + high + grow
    foot = [(middle - half, low), (middle + half, low)]
    if rise <= 0:
        return [*foot, (middle + half, top), (middle - half, top)]
    spring = low + high - rise
    turns = [math.pi * k / 8 for k in range(9)]
    return [
        *foot,
        *((middle + half * math.cos(t), spring + (rise + grow) * math.sin(t)) for t in turns),
    ]


@dataclass(frozen=True)
class Sash:
    """How the windows of a building are made: the colour of their frames and bars, how many
    panes they have across and up, what surrounds them and how wide that is, their sills, the
    arches over them, and how high their own head rises as a share of their width."""

    frame: Paint
    panes: tuple[int, int] = (2, 2)
    casing: Paint | None = None
    casing_wide: float = 0.14
    sill: Paint | None = None
    hood: Paint | None = None
    hood_wide: float = 0.24
    rise: float = 0.0
    glass: Stuff = Stuff.WINDOW


def window(wall: Wall, at: float, low: float, wide: float, high: float, look: Sash) -> None:
    """A window in a wall, its middle `at` along it."""
    rise = look.rise * wide
    if look.hood is not None:
        head = max(rise, 0.1) + 0.28
        points = opening(at, low + high - head, wide, head, rise, look.hood_wide)
        lay(wall, points, look.hood, 0.045)
    if look.casing is not None:
        lay(wall, opening(at, low - 0.02, wide, high, rise, look.casing_wide), look.casing, 0.06)
    frame = Paint(look.frame.colour)
    lay(wall, opening(at, low, wide, high, rise, 0.04), frame, 0.075)
    across, up = look.panes
    panes = Paint(look.frame.colour, look.glass, across, up)
    lay(wall, opening(at, low + 0.03, wide - 0.06, high - 0.05, rise * 0.95), panes, 0.09)
    if look.sill is not None:
        span = (at - wide / 2 - 0.16, at + wide / 2 + 0.16)
        wall.block(span, (low - 0.15, low), 0.17, look.sill)


def door(
    wall: Wall,
    at: float,
    low: float,
    wide: float,
    high: float,
    paint: Paint,
    look: Sash,
    light: float = 0.0,
    leaves: int = 1,
) -> None:
    """A panelled door of `leaves` in a wall, in surrounds like those of the windows `look`, with a
    light of glass `light` high over it."""
    rise = look.rise * wide
    if look.hood is not None:
        head = max(rise, 0.1) + 0.28
        points = opening(at, low + high - head, wide, head, rise, look.hood_wide)
        lay(wall, points, look.hood, 0.045)
    if look.casing is not None:
        lay(wall, opening(at, low, wide, high, rise, look.casing_wide), look.casing, 0.06)
    lay(wall, opening(at, low, wide, high, rise, 0.03), Paint(look.frame.colour), 0.075)
    if light > 0:
        glass = Paint(look.frame.colour, Stuff.WINDOW, 2 * leaves, 1)
        points = opening(at, low + high - light, wide - 0.1, light - 0.05, rise * 0.95)
        lay(wall, points, glass, 0.09)
    top = low + high - light - 0.06 if light > 0 else low + high - rise - 0.06
    if light <= 0 and rise > 0:
        lay(wall, opening(at, low, wide - 0.1, high - 0.05, rise * 0.95), paint, 0.085)
    leaf = (wide - 0.1) / leaves
    for k in range(leaves):
        a = at - wide / 2 + 0.05 + k * leaf
        wall.patch((a + 0.02, a + leaf - 0.02), (low, top), paint, 0.09)
        for z0, z1 in ((0.10, 0.44), (0.52, 0.94)):
            span = (low + (top - low) * z0, low + (top - low) * z1)
            wall.patch((a + 0.12, a + leaf - 0.12), span, paint.toned(0.80), 0.1)


def freight_door(
    wall: Wall, at: float, low: float, wide: float, high: float, paint: Paint, brace: Paint
) -> None:
    """A sliding door of planks hung from a rail, braced with a Z of battens."""
    wall.block((at - wide * 0.55, at + wide * 1.05), (low + high, low + high + 0.12), 0.12, IRON)
    wall.patch((at - wide / 2, at + wide / 2), (low, low + high), paint, 0.08)
    for z in (low + 0.12, low + high - 0.14):
        wall.patch((at - wide / 2, at + wide / 2), (z - 0.1, z + 0.1), brace, 0.11)
    for edge in (at - wide / 2 + 0.09, at + wide / 2 - 0.09):
        wall.patch((edge - 0.09, edge + 0.09), (low, low + high), brace, 0.11)
    foot, head = (at - wide / 2 + 0.15, low + 0.2), (at + wide / 2 - 0.15, low + high - 0.22)
    wall.slant(foot, head, 0.2, brace, 0.12)


def quoins(
    wall: Wall, z: Flat, paint: Paint, high: float = 0.42, wide: Flat = (0.62, 0.38)
) -> None:
    """Dressed stones up both ends of a wall, long and short in turn."""
    count = max(2, round((z[1] - z[0]) / high))
    step = (z[1] - z[0]) / count
    for k in range(count):
        long = wide[k % 2]
        low = z[0] + k * step
        for span in ((-0.05, long), (wall.long - long, wall.long + 0.05)):
            wall.patch(span, (low + 0.02, low + step - 0.02), paint, 0.06)


def band(walls_: Sequence[Wall], z: Flat, out: float, paint: Paint) -> None:
    """A string course or cornice round a building's walls, standing `out` from them."""
    for wall in walls_:
        wall.block((-out, wall.long + out), z, out, paint)


def dentils(wall: Wall, z: Flat, out: float, paint: Paint, every: float = 0.5) -> None:
    """The row of small blocks a cornice rests on."""
    count = max(1, round(wall.long / every))
    for k in range(count):
        at = wall.long * (k + 0.5) / count
        wall.block((at - every * 0.26, at + every * 0.26), z, out, paint)


def bracket(
    wall: Wall,
    at: float,
    top: float,
    out: float,
    drop: float,
    paint: Paint,
    curved: bool = False,
    thick: float = 0.15,
) -> None:
    """A bracket holding up eaves or a canopy `out` from a wall, its foot `drop` below `top`: a
    straight strut, or a curved one springing from the wall."""
    s = wall.s
    foot, corner, tip = (
        wall.spot(at, top - drop, 0.06),
        wall.spot(at, top - thick / 2, 0.06),
        wall.spot(at, top - thick / 2, out),
    )
    s.bar(foot, corner, thick, paint)
    s.bar(corner, tip, thick, paint)
    if not curved:
        s.bar(
            wall.spot(at, top - drop + 0.1, 0.06),
            wall.spot(at, top - 0.12, out * 0.86),
            thick,
            paint,
        )
        return
    turns = [math.pi * (1 - k / 10) for k in range(6)]
    arc = [
        wall.spot(
            at, top - drop + (drop - 0.1) * math.sin(t), 0.06 + (out - 0.1) * (1 + math.cos(t))
        )
        for t in turns
    ]
    for p, q in itertools.pairwise(arc):
        s.bar(p, q, thick, paint)


# Roofs.

FRONT, END, BACK, START = range(4)
ROUND = (FRONT, END, BACK, START)


def skirt(
    s: Scene,
    u: Flat,
    v: Flat,
    out: float,
    z: Flat,
    paint: Paint,
    sides: Sequence[int] = ROUND,
    edge: Paint | None = None,
    thick: float = 0.16,
) -> None:
    """A roof running out from the walls of a block `u` by `v`, from `z[1]` at them down to `z[0]`
    `out` metres off, along the `sides` named, mitred where two meet, with an `edge` board."""
    (u0, u1), (v0, v1), (low, high) = u, v, z
    corners = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
    ways = [(0.0, 1.0), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0)]
    fall = (high - low) / out
    edge = edge or paint.toned(0.62)
    for side in sides:
        a, b = corners[side], corners[(side + 1) % 4]
        nu, nv = ways[side]
        before, after = ways[(side - 1) % 4], ways[(side + 1) % 4]
        ea = out if (side - 1) % 4 in sides else 0.0
        eb = out if (side + 1) % 4 in sides else 0.0
        c = (a[0] + nu * out + before[0] * ea, a[1] + nv * out + before[1] * ea)
        d = (b[0] + nu * out + after[0] * eb, b[1] + nv * out + after[1] * eb)
        top = [(*c, low), (*d, low), (*b, high), (*a, high)]
        s.face(top, paint, (nu * fall, nv * fall, 1.0))
        s.face([(*c, low - thick), (*d, low - thick), (*d, low), (*c, low)], edge, (nu, nv, 0.0))
        for end, corner, way, cut in ((c, a, before, ea), (d, b, after, eb)):
            if cut == 0.0:
                s.face(
                    [(*end, low - thick), (*corner, high - thick), (*corner, high), (*end, low)],
                    edge,
                    (*way, 0.0),
                )


def ridge(
    s: Scene, a: Sequence[float], b: Sequence[float], paint: Paint, wide: float = 0.26
) -> None:
    """A capping along a ridge or a hip from `a` to `b`."""
    with s.thin():
        s.bar(a, b, wide, paint, 0.14)


def hipped(
    s: Scene,
    u: Flat,
    v: Flat,
    z: Flat,
    roof: Paint,
    over: float,
    capping: Paint,
    flare: float = 0.0,
) -> None:
    """A hipped roof over `u` by `v` with capped ridge and hips, its eaves out by `over`, the last
    `flare` metres of them kicked up flatter."""
    (u0, u1), (v0, v1), (eaves, top) = u, v, z
    if flare > 0:
        skirt(s, (u0, u1), (v0, v1), over, (eaves, eaves + over * 0.42), roof)
        eaves, over = eaves + over * 0.42, 0.0
    s.hip(u, v, (eaves, top), roof, over)
    u0, u1, v0, v1 = u0 - over, u1 + over, v0 - over, v1 + over
    half = min(u1 - u0, v1 - v0) / 2
    mid_u, mid_v = (u0 + u1) / 2, (v0 + v1) / 2
    if u1 - u0 >= v1 - v0:
        a, b = (u0 + half, mid_v, top), (u1 - half, mid_v, top)
        ends = {(u0, v0): a, (u0, v1): a, (u1, v0): b, (u1, v1): b}
    else:
        a, b = (mid_u, v0 + half, top), (mid_u, v1 - half, top)
        ends = {(u0, v0): a, (u1, v0): a, (u0, v1): b, (u1, v1): b}
    if math.dist(a, b) > 0.1:
        ridge(s, a, b, capping)
    for (cu, cv), peak in ends.items():
        ridge(s, (cu, cv, eaves + 0.04), peak, capping, 0.2)


def gabled(
    s: Scene,
    u: Flat,
    v: Flat,
    z: Flat,
    roof: Paint,
    wall: Paint,
    over: float,
    ends: float,
    capping: Paint | None = None,
    board: Paint | None = None,
    deep: float = 0.3,
    scallops: int = 0,
) -> None:
    """A pitched roof with its ridge along u, capped, with boards along its verges `deep` across,
    cut into `scallops` along each slope if asked."""
    s.gable(u, v, z, roof, wall, over, ends)
    (u0, u1), (v0, v1), (eaves, top) = u, v, z
    mid, half = (v0 + v1) / 2, (v1 - v0) / 2
    fall = (top - eaves) / half
    if capping is not None:
        ridge(s, (u0 - ends, mid, top + 0.04), (u1 + ends, mid, top + 0.04), capping)
    if board is None:
        return
    for at, way in ((u0 - ends - 0.02, -1.0), (u1 + ends + 0.02, 1.0)):
        for side in (-1.0, 1.0):
            out = half + over
            foot, peak = (mid + side * out, eaves - over * fall), (mid, top)
            s.face(
                [
                    (at, foot[0], foot[1] - deep),
                    (at, peak[0], peak[1] - deep * 1.15),
                    (at, peak[0], peak[1]),
                    (at, foot[0], foot[1]),
                ],
                board,
                (way, 0.0, 0.0),
            )
            for k in range(scallops):
                t = (k + 0.5) / scallops
                cv = foot[0] + (peak[0] - foot[0]) * t
                cz = foot[1] + (peak[1] - foot[1]) * t - deep
                r = out / scallops * 0.42
                turns = [math.pi + math.pi * n / 6 for n in range(7)]
                s.face(
                    [(at, cv + r * math.cos(a), cz + 0.08 + r * math.sin(a)) for a in turns],
                    board,
                    (way, 0.0, 0.0),
                )


def stacked(
    s: Scene, u: float, v: float, rings: Sequence[tuple[float, float, float]], paint: Paint
) -> None:
    """A roof or spire on four sides, through `rings` of it from its foot up: how high each lies
    and how far it reaches either way along u and along v."""
    for (z0, a0, b0), (z1, a1, b1) in itertools.pairwise(rings):
        if z1 - z0 < 1e-6:
            s.face(
                [
                    (u - a0, v - b0, z0),
                    (u + a0, v - b0, z0),
                    (u + a0, v + b0, z0),
                    (u - a0, v + b0, z0),
                ],
                paint,
                (0, 0, 1),
            )
            continue
        low = [
            (u - a0, v + b0, z0),
            (u + a0, v + b0, z0),
            (u + a0, v - b0, z0),
            (u - a0, v - b0, z0),
        ]
        up = [
            (u - a1, v + b1, z1),
            (u + a1, v + b1, z1),
            (u + a1, v - b1, z1),
            (u - a1, v - b1, z1),
        ]
        lift_u, lift_v = (a0 - a1) / (z1 - z0), (b0 - b1) / (z1 - z0)
        normals = ((0, 1, lift_v), (1, 0, lift_u), (0, -1, lift_v), (-1, 0, lift_u))
        for k, normal in enumerate(normals):
            n = (k + 1) % 4
            corners = [low[k], low[n], up[n], up[k]]
            if a1 < 1e-6 and b1 < 1e-6:
                corners = corners[:3]
            s.face(corners, paint, normal)


def dormer(
    s: Scene,
    at: float,
    v: float,
    z: float,
    size: tuple[float, float, float],
    deep: float,
    roof: Paint,
    wall: Paint,
    over: float = 0.25,
    board: Paint | None = None,
    scallops: int = 0,
    capping: Paint | None = None,
) -> Wall:
    """A gabled dormer or cross wing facing the track, its front standing at `v`, its walls up
    from `z`: `size` is how wide it is, how high its walls stand and how far its gable rises over
    them. Gives back its front, to set windows in."""
    wide, high, rise = size
    with s.placed(at, v, 0.0, 90):
        s.box((-deep, 0.0), (-wide / 2, wide / 2), (z, z + high), wall)
        gabled(
            s,
            (-deep, 0.0),
            (-wide / 2, wide / 2),
            (z + high, z + high + rise),
            roof,
            wall,
            over,
            over,
            capping,
            board,
            0.22,
            scallops,
        )
    return Wall(s, (at - wide / 2, v), (at + wide / 2, v))


def chimney(
    s: Scene,
    u: float,
    v: float,
    z: Flat,
    half: Flat = (0.42, 0.42),
    paint: Paint = CHIMNEY_BRICK,
    cap: Paint = STONE,
    pots: int = 1,
) -> None:
    """A chimney stack with a corbelled head and pots, its longer side along u."""
    (low, top), (a, b) = z, half
    s.thing()
    s.box((u - a, u + a), (v - b, v + b), (low, top - 0.62), paint)
    for grow, z0, z1, made in (
        (0.08, top - 0.62, top - 0.44, paint.toned(0.92)),
        (0.17, top - 0.44, top - 0.16, paint),
        (0.22, top - 0.16, top, cap),
    ):
        s.box((u - a - grow, u + a + grow), (v - b - grow, v + b + grow), (z0, z1), made)
    for k in range(pots):
        at = u + (k - (pots - 1) / 2) * 2 * a / max(pots, 1)
        s.lathe(
            [(top, 0.17), (top + 0.5, 0.13), (top + 0.52, 0.16)], POT, POT.toned(0.4), (at, v), 8
        )


def finial(s: Scene, u: float, v: float, z: float, high: float, paint: Paint = IRON) -> None:
    """A spike with a ball on a roof's peak."""
    s.lathe([(z, 0.10), (z + high * 0.5, 0.05), (z + high, 0.02)], paint, at=(u, v), sides=6)
    ball(s, u, v, z + high * 0.42, 0.11 + high * 0.03, paint, 8)


def clock_face(
    wall: Wall, at: float, z: float, radius: float, rim: Paint = IRON, out: float = 0.0
) -> None:
    """A clock standing `out` from a wall: a pale dial in a rim, with its hours and hands."""
    ring = [(math.cos(2 * math.pi * k / 20), math.sin(2 * math.pi * k / 20)) for k in range(20)]
    for reach, paint, lift in ((1.0, rim, 0.10), (0.84, Paint((246, 242, 226)), 0.12)):
        points = [(at + radius * reach * c, z + radius * reach * h) for c, h in ring]
        lay(wall, points, paint, out + lift)
    with wall.s.thin():
        for k in range(12):
            c, h = math.cos(math.radians(30 * k)), math.sin(math.radians(30 * k))
            a, b = radius * 0.62, radius * 0.76
            mark = radius * 0.09
            wall.slant((at + a * c, z + a * h), (at + b * c, z + b * h), mark, IRON, out + 0.14)
        hour, minute = (
            (at - radius * 0.34, z + radius * 0.30),
            (at + radius * 0.12, z + radius * 0.62),
        )
        wall.slant((at, z), hour, radius * 0.13, IRON, out + 0.15)
        wall.slant((at, z), minute, radius * 0.10, IRON, out + 0.15)


def sign(wall: Wall, at: float, z: Flat, long: float, paint: Paint, out: float = 0.1) -> None:
    """A name board on a wall or along the edge of a canopy."""
    wall.block((at - long / 2, at + long / 2), z, out, Paint(paint.colour).toned(0.7))
    wall.patch(
        (at - long / 2 + 0.03, at + long / 2 - 0.03), (z[0] + 0.03, z[1] - 0.03), paint, out + 0.02
    )


# The platform and the ground behind it.


@dataclass(frozen=True)
class Platform:
    """What a platform is built of: its top, the stones or boards along its edge and the wall
    under them, how high over the ground it stands, how deep it is, where along the track it
    starts and ends, the colour of a line painted along its edge, if any, and whether its boards
    run across it rather than along."""

    top: Paint
    edge: Paint
    wall: Paint
    high: float
    deep: float
    along: Flat
    line: Paint | None = None
    across: bool = False

    @property
    def back(self) -> float:
        """How far across from the track it ends."""
        return -EDGE_FROM_TRACK - self.deep


def platform(s: Scene, look: Platform, edge: float = 0.55, ramps: float = 2.2) -> None:
    """A platform along the track, sloping down at both its ends."""
    (u0, u1), high = look.along, look.high
    near, far = -EDGE_FROM_TRACK, look.back
    with s.lying():
        a, b = u0 + ramps, u1 - ramps
        way = (0.0, -1.0, 0.0) if look.across else (1.0, 0.0, 0.0)
        s.face(
            [(a, near - edge, high), (b, near - edge, high), (b, far, high), (a, far, high)],
            look.top,
            (0, 0, 1),
            way,
        )
        s.face(
            [(a, near - edge, high), (b, near - edge, high), (b, near, high), (a, near, high)],
            look.edge,
            (0, 0, 1),
        )
        s.face(
            [(a, near, 0.0), (b, near, 0.0), (b, near, high), (a, near, high)], look.wall, (0, 1, 0)
        )
        for end, flat, side in ((u0, a, -1.0), (u1, b, 1.0)):
            for paint, v0, v1 in ((look.top, far, near - edge), (look.edge, near - edge, near)):
                s.face(
                    [(end, v0, 0.02), (end, v1, 0.02), (flat, v1, high), (flat, v0, high)],
                    paint,
                    (side * high, 0.0, ramps),
                    (0.0, 1.0, 0.0) if paint is look.top else None,
                )
            s.face([(end, near, 0.0), (flat, near, 0.0), (flat, near, high)], look.wall, (0, 1, 0))
        if look.line is not None:
            v0, v1 = near - edge - 0.14, near - edge
            s.face(
                [
                    (a, v0, high + 0.01),
                    (b, v0, high + 0.01),
                    (b, v1, high + 0.01),
                    (a, v1, high + 0.01),
                ],
                look.line,
                (0, 0, 1),
            )


def yard(s: Scene, u: Flat, v: Flat, paint: Paint = GRAVEL, z: float = 0.01) -> None:
    """Ground worn bare round a building, broken up by the grass at its edges."""
    (u0, u1), (v0, v1) = u, v
    with s.lying():
        s.face([(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], paint, (0, 0, 1))


# What stands on a platform and round it. Furniture is drawn a little bigger than true, as the
# people who use it are (FIGURE).

FURNITURE = 1.25


def bench(s: Scene, long: float = 1.9, paint: Paint = TIMBER, legs: Paint = IRON) -> None:
    """A slatted bench with a back, its front to +v."""
    with s.placed(scale=FURNITURE):
        for v in (-0.12, 0.06, 0.24):
            s.box((-long / 2, long / 2), (v - 0.07, v + 0.07), (0.42, 0.48), paint)
        for z in (0.62, 0.82):
            s.box((-long / 2, long / 2), (-0.27, -0.22), (z, z + 0.13), paint)
        for u in (-long / 2 + 0.2, long / 2 - 0.2):
            s.box((u - 0.04, u + 0.04), (-0.26, -0.2), (0.0, 0.95), legs)
            s.box((u - 0.04, u + 0.04), (0.2, 0.28), (0.0, 0.42), legs)


def name_board(
    s: Scene,
    paint: Paint,
    long: float = 3.4,
    high: float = 0.66,
    foot: float = 1.75,
    posts: Paint = WHITE_TIMBER,
) -> None:
    """A station's name on a board between two posts, facing +v."""
    half = long / 2
    for u in (-half, half):
        s.box((u - 0.09, u + 0.09), (-0.09, 0.09), (0.0, foot + high + 0.22), posts)
        s.lathe(
            [(foot + high + 0.22, 0.13), (foot + high + 0.42, 0.02)], posts, at=(u, 0.0), sides=4
        )
    s.box(
        (-half + 0.09, half - 0.09),
        (-0.05, 0.05),
        (foot, foot + high),
        Paint(paint.colour).toned(0.75),
    )
    front = Wall(s, (-half + 0.12, 0.05), (half - 0.12, 0.05))
    front.patch((0.0, front.long), (foot + 0.03, foot + high - 0.03), paint, 0.02)


def lantern(s: Scene, high: float = 3.6, post: Paint = IRON) -> None:
    """An oil or gas lamp on a post, its light behind glass under a little roof."""
    s.lathe([(0.0, 0.17), (0.4, 0.13), (0.5, 0.07), (high, 0.055)], post, sides=8)
    s.lathe([(high, 0.12), (high + 0.5, 0.22)], LAMPLIGHT, sides=4)
    s.lathe([(high + 0.5, 0.30), (high + 0.72, 0.10), (high + 0.86, 0.02)], post, sides=4)


def candelabra(s: Scene, high: float = 5.4, arms: int = 3) -> None:
    """A tall cast-iron lamp post carrying a ring of round lights."""
    s.lathe([(0.0, 0.34), (0.5, 0.28), (0.7, 0.13), (high, 0.08)], IRON, sides=8)
    for k in range(arms):
        t = 2 * math.pi * k / arms + 0.5
        u, v = 0.7 * math.cos(t), 0.7 * math.sin(t)
        s.bar((0.0, 0.0, high - 0.5), (u, v, high - 0.1), 0.08, IRON)
        ball(s, u, v, high + 0.18, 0.26, LAMPLIGHT, 8)
    ball(s, 0.0, 0.0, high + 0.42, 0.30, LAMPLIGHT, 8)


def trunk(s: Scene, look: int = 0, size: tuple[float, float, float] = (1.0, 0.55, 0.5)) -> None:
    """A travelling trunk with straps."""
    long, deep, high = size
    paint = LEATHER[look % len(LEATHER)]
    with s.placed(scale=FURNITURE):
        s.box((-long / 2, long / 2), (-deep / 2, deep / 2), (0.0, high), paint)
        for u in (-long * 0.28, long * 0.28):
            s.box(
                (u - 0.05, u + 0.05),
                (-deep / 2 - 0.015, deep / 2 + 0.015),
                (0.0, high + 0.015),
                paint.toned(0.55),
            )


def churn(s: Scene) -> None:
    """A milk churn."""
    tin = Paint((194, 198, 202))
    s.lathe(
        [(0.0, 0.27), (0.62, 0.27), (0.82, 0.15), (0.94, 0.16), (1.0, 0.18)],
        tin,
        tin.toned(0.8),
        sides=10,
    )


def trolley(s: Scene, loads: int = 3) -> None:
    """A luggage trolley on four wheels, its handle down, piled with trunks and bags."""
    bed = Paint((148, 104, 66), Stuff.PLANKS, 0.2)
    s.box((-1.35, 1.35), (-0.62, 0.62), (0.62, 0.76), bed)
    s.box((-1.4, -1.3), (-0.62, 0.62), (0.76, 1.5), Paint((60, 78, 64), Stuff.TIMBER))
    for u in (-0.9, 0.9):
        for v in (-0.56, 0.56):
            with s.placed(u, v, 0.0):
                _disc(s, 0.32, Paint((58, 50, 46)))
    s.bar((1.35, 0.0, 0.6), (2.3, 0.0, 0.12), 0.07, IRON)
    spots = ((-0.75, 0.1, 0, 4), (0.35, -0.12, 1, -6), (-0.35, 0.05, 2, 12), (0.95, 0.2, 3, 80))
    for k, (u, v, look, turn) in enumerate(spots[:loads]):
        with s.placed(u, v, 0.76 if k != 2 else 1.4, turn):
            trunk(s, look)


def _disc(s: Scene, radius: float, paint: Paint) -> None:
    """A small solid wheel standing along u."""
    ring = [
        (radius * math.cos(2 * math.pi * k / 12), radius + radius * math.sin(2 * math.pi * k / 12))
        for k in range(12)
    ]
    for v, way in ((-0.05, -1.0), (0.05, 1.0)):
        s.face([(a, v, z) for a, z in ring], paint, (0, way, 0))
    for (a, z), (b, y) in zip(ring, [*ring[1:], ring[0]], strict=True):
        s.face([(a, -0.05, z), (b, -0.05, y), (b, 0.05, y), (a, 0.05, z)], paint.toned(1.2))


def planter(s: Scene, bloom: tuple[int, int, int], tub: Paint = TIMBER) -> None:
    """A tub of flowers."""
    s.lathe([(0.0, 0.34), (0.5, 0.44)], tub, tub, sides=8)
    ball(s, 0.0, 0.0, 0.62, 0.46, Paint(bloom, Stuff.FLOWERS), 8)


def flower_bed(
    s: Scene, long: float, wide: float, bloom: tuple[int, int, int], edging: Paint = TIMBER
) -> None:
    """A bed of flowers within a low edging."""
    a, b = long / 2, wide / 2
    s.box((-a, a), (-b, b), (0.0, 0.22), edging)
    s.box((-a + 0.12, a - 0.12), (-b + 0.12, b - 0.12), (0.22, 0.42), Paint(bloom, Stuff.FLOWERS))


def bush(s: Scene, size: float, leaves: tuple[int, int, int] = GRASS_GREEN, seed: int = 1) -> None:
    """A low round bush."""
    paint = Paint(leaves, Stuff.LEAVES)
    for k in range(4):
        t = 2 * math.pi * k / 4 + seed
        r = size * (0.42 + 0.06 * ((seed + k) % 3))
        ball(
            s,
            size * 0.34 * math.cos(t),
            size * 0.34 * math.sin(t),
            r * 0.8,
            r,
            paint.toned(0.86),
            8,
        )
    ball(s, 0.0, 0.0, size * 0.62, size * 0.5, paint, 8)


def tree(
    s: Scene,
    high: float,
    seed: int,
    leaves: tuple[int, int, int] = (92, 124, 58),
    wide: float = 1.0,
) -> None:
    """A broad tree: a trunk forking into limbs under a crown of many clumps of leaves, lighter
    towards its top."""
    rng = random.Random(seed)
    bark = Paint((104, 86, 66), Stuff.TIMBER)
    s.lathe([(0.0, 0.40), (0.6, 0.26), (high * 0.42, 0.19)], bark, sides=8)
    middle, up, out = high * 0.63, high * 0.33, high * 0.34 * wide
    for k in range(5):
        t = 2 * math.pi * k / 5 + rng.uniform(-0.3, 0.3)
        tip = (
            0.62 * out * math.cos(t),
            0.62 * out * math.sin(t),
            middle + rng.uniform(-0.1, 0.2) * up,
        )
        s.bar((0.0, 0.0, high * rng.uniform(0.30, 0.42)), tip, 0.17, bark)
    count = 34
    for k in range(count):
        # Spread evenly over a ball, flattened and cut off a little below.
        z = 1 - 2 * (k + 0.5) / count
        if z < -0.72:
            continue
        ring, t = math.sqrt(1 - z * z), 2.399963 * k + seed
        reach = rng.uniform(0.66, 0.86)
        size = high * rng.uniform(0.095, 0.135)
        green = Paint(leaves, Stuff.LEAVES).toned(0.84 + 0.20 * z + rng.uniform(-0.07, 0.07))
        ball(
            s,
            out * ring * math.cos(t) * reach,
            out * ring * math.sin(t) * reach,
            middle + up * z * reach,
            size,
            green,
            12,
        )
    ball(s, 0.0, 0.0, middle, high * 0.20, Paint(leaves, Stuff.LEAVES).toned(0.7), 10)


def hedge(s: Scene, long: float, high: float = 1.1, wide: float = 0.8) -> None:
    """A clipped hedge along u."""
    s.box((0.0, long), (-wide / 2, wide / 2), (0.0, high), HEDGE, HEDGE.toned(1.12))


def pickets(s: Scene, a: Flat, b: Flat, high: float = 1.05, paint: Paint = PICKET) -> None:
    """A picket fence from `a` to `b`."""
    long = math.dist(a, b)
    turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    with s.placed(a[0], a[1], 0.0, turn), s.thin():
        for z in (high * 0.3, high * 0.74):
            s.box((0.0, long), (-0.04, 0.0), (z, z + 0.08), paint.toned(0.9))
        count = max(1, round(long / 0.34))
        for k in range(count + 1):
            u = long * k / count
            s.box((u - 0.07, u + 0.07), (0.0, 0.035), (0.04, high), paint)


def rail_fence(
    s: Scene, a: Flat, b: Flat, high: float = 1.15, rails: int = 3, paint: Paint = TIMBER
) -> None:
    """A fence of posts and rails from `a` to `b`."""
    long = math.dist(a, b)
    turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    with s.placed(a[0], a[1], 0.0, turn):
        for k in range(rails):
            z = high * (k + 0.75) / (rails + 0.1)
            s.box((0.0, long), (-0.05, 0.05), (z - 0.08, z + 0.08), paint)
        count = max(1, round(long / 2.3))
        for k in range(count + 1):
            u = long * k / count
            s.box((u - 0.11, u + 0.11), (-0.11, 0.11), (0.0, high + 0.12), paint.toned(0.94))


def telegraph_pole(s: Scene, high: float = 8.2, arms: int = 2) -> None:
    """A telegraph pole with its crossarms, along v, and glass insulators."""
    wood = Paint((122, 98, 74), Stuff.TIMBER)
    s.lathe([(0.0, 0.17), (high, 0.11)], wood, wood, sides=8)
    for k in range(arms):
        z = high - 0.5 - 0.7 * k
        s.box((-0.07, 0.07), (-1.1, 1.1), (z - 0.07, z + 0.07), wood)
        for v in (-0.95, -0.55, 0.55, 0.95):
            s.box((-0.06, 0.06), (v - 0.06, v + 0.06), (z + 0.07, z + 0.26), Paint((150, 192, 178)))


# People.

COATS = (
    Paint((52, 56, 72)),
    Paint((96, 70, 52)),
    Paint((66, 78, 66)),
    Paint((60, 52, 54)),
    Paint((120, 104, 80)),
)
DRESSES = (
    Paint((150, 62, 66)),
    Paint((72, 98, 136)),
    Paint((196, 172, 132)),
    Paint((104, 80, 122)),
    Paint((86, 118, 92)),
)
HATS = (Paint((36, 34, 38)), Paint((88, 64, 46)), Paint((208, 182, 126)))


def gentleman(s: Scene, look: int = 0, bag: bool = False) -> None:
    """A man waiting in a long coat and a hat, facing along u."""
    coat, hat = COATS[look % len(COATS)], HATS[look % len(HATS)]
    with s.placed(scale=FIGURE):
        for side in (-0.1, 0.1):
            s.box((-0.08, 0.12), (side - 0.075, side + 0.075), (0.0, 0.5), coat.toned(0.72))
        s.prism([(-0.19, -0.24), (0.19, -0.24), (0.19, 0.24), (-0.19, 0.24)], (0.45, 0.9), coat)
        s.box((-0.14, 0.16), (-0.22, 0.22), (0.9, 1.44), coat)
        for side in (-0.28, 0.28):
            s.box((-0.06, 0.09), (side - 0.06, side + 0.06), (0.8, 1.4), coat.toned(0.88))
        s.box((0.155, 0.17), (-0.06, 0.06), (1.12, 1.42), WHITE)
        s.lathe([(1.44, 0.09), (1.52, 0.13), (1.66, 0.13), (1.72, 0.08)], SKIN, SKIN, sides=8)
        tall = 0.26 if look % 3 == 0 else 0.13
        s.lathe([(1.67, 0.23), (1.70, 0.22), (1.70, 0.14), (1.70 + tall, 0.14)], hat, hat, sides=8)
        if bag:
            s.box((-0.06, 0.26), (0.3, 0.42), (0.42, 0.74), LEATHER[look % len(LEATHER)])


def lady(s: Scene, look: int = 0, parasol: bool = False) -> None:
    """A woman waiting in a long dress, a shawl and a hat, facing along u."""
    dress = DRESSES[look % len(DRESSES)]
    with s.placed(scale=FIGURE):
        s.lathe([(0.0, 0.40), (0.5, 0.29), (0.92, 0.17)], dress, dress, sides=10)
        s.lathe(
            [(0.92, 0.17), (1.12, 0.21), (1.34, 0.17), (1.38, 0.09)], dress.toned(1.14), sides=8
        )
        for side in (-0.22, 0.22):
            s.bar((0.0, side, 1.28), (0.14, side * 0.8, 0.95), 0.10, dress.toned(0.9))
        s.lathe([(1.38, 0.08), (1.46, 0.12), (1.58, 0.12), (1.64, 0.07)], SKIN, SKIN, sides=8)
        hat = HATS[(look + 1) % len(HATS)]
        s.lathe([(1.58, 0.24), (1.62, 0.22), (1.62, 0.13), (1.74, 0.11)], hat, hat, sides=8)
        if parasol:
            cloth = DRESSES[(look + 2) % len(DRESSES)].toned(1.2)
            s.bar((0.16, 0.2, 0.95), (0.06, 0.16, 2.02), 0.04, IRON)
            s.lathe([(1.88, 0.55), (2.06, 0.3), (2.14, 0.03)], cloth, at=(0.06, 0.16), sides=8)


def child(s: Scene, look: int = 0) -> None:
    """A child holding a hoop, facing along u."""
    with s.placed(scale=0.68):
        lady(s, look) if look % 2 else gentleman(s, look + 1)


def porter(s: Scene) -> None:
    """A porter in a dark waistcoat and a red cap, a sack on his shoulder."""
    with s.placed(scale=FIGURE):
        for side in (-0.1, 0.1):
            step = 0.10 if side > 0 else -0.08
            s.box(
                (step - 0.08, step + 0.10),
                (side - 0.075, side + 0.075),
                (0.0, 0.82),
                Paint((60, 58, 66)),
            )
        s.box((-0.13, 0.15), (-0.2, 0.2), (0.8, 1.42), Paint((44, 52, 76)))
        for side in (-0.26, 0.26):
            s.box((-0.06, 0.09), (side - 0.055, side + 0.055), (0.86, 1.38), Paint((226, 220, 206)))
        s.lathe([(1.42, 0.09), (1.5, 0.13), (1.64, 0.13), (1.7, 0.08)], SKIN, SKIN, sides=8)
        s.lathe([(1.62, 0.15), (1.76, 0.16)], Paint((170, 46, 40)), Paint((170, 46, 40)), sides=8)
        with s.placed(-0.05, 0.2, 1.5, 8):
            sack(s)


# How many times his true size the station master is drawn, so he is made out from afar.
STATIONMASTER = 1.75


def stationmaster(s: Scene) -> None:
    """The station master, a stout man in a top hat, a black tail coat and a cream waistcoat with
    a watch chain, his whiskers grey, one hand behind his back and the other holding his watch,
    facing along u."""
    black, cream = Paint((42, 40, 46)), Paint((228, 212, 170))
    grey, whisker, hat = Paint((142, 142, 150)), Paint((200, 192, 180)), Paint((32, 31, 36))
    with s.placed(scale=STATIONMASTER):
        for side in (-0.13, 0.13):
            s.box((-0.09, 0.11), (side - 0.095, side + 0.095), (0.08, 0.82), grey)
            s.box((-0.10, 0.21), (side - 0.085, side + 0.085), (0.0, 0.10), Paint((28, 26, 28)))
        s.box((-0.24, -0.10), (-0.24, 0.24), (0.46, 0.95), black)
        s.lathe(
            [(0.76, 0.22), (0.92, 0.31), (1.12, 0.30), (1.32, 0.24), (1.44, 0.13)], black, sides=12
        )
        belly = [(0.84, 0.24), (0.95, 0.30), (1.10, 0.29), (1.26, 0.24), (1.40, 0.14)]
        s.lathe(belly, cream, at=(0.05, 0.0), sides=12)
        s.box((0.28, 0.335), (-0.035, 0.035), (0.9, 1.3), cream.toned(0.86))
        s.box((0.30, 0.36), (-0.16, 0.16), (1.02, 1.05), GOLD)
        s.box((0.20, 0.235), (-0.07, 0.07), (1.30, 1.44), WHITE)
        s.box((0.235, 0.25), (-0.03, 0.03), (1.28, 1.42), Paint((134, 40, 42)))
        for side in (-1.0, 1.0):
            s.bar((0.0, 0.28 * side, 1.36), (0.0, 0.38 * side, 1.04), 0.14, black)
        s.bar((0.0, 0.38, 1.06), (0.30, 0.26, 1.16), 0.12, black)
        s.box((0.29, 0.38), (0.20, 0.30), (1.11, 1.22), GOLD)
        s.bar((0.0, -0.38, 1.06), (-0.22, -0.14, 0.96), 0.12, black)
        s.lathe([(1.44, 0.11), (1.52, 0.145), (1.67, 0.145), (1.74, 0.10)], SKIN, SKIN, sides=10)
        s.box((0.02, 0.155), (-0.14, 0.14), (1.47, 1.555), whisker)
        s.box((0.145, 0.175), (-0.065, 0.065), (1.565, 1.595), whisker)
        s.lathe([(1.70, 0.26), (1.725, 0.25), (1.725, 0.155), (2.04, 0.165)], hat, hat, sides=12)
        s.lathe([(1.73, 0.162), (1.80, 0.164)], Paint((96, 36, 40)), sides=12)


def sloping(s: Scene, corners: Sequence[Sequence[float]], paint: Paint) -> None:
    """A piece of roof through `corners`, seen from above, its tiles laid along its first edge."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners[0], corners[1], corners[2]
    p, q = (bx - ax, by - ay, bz - az), (cx - ax, cy - ay, cz - az)
    n = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    way = 1.0 if n[2] >= 0 else -1.0
    s.face(corners, paint, (way * n[0], way * n[1], way * n[2]))


def strut(
    s: Scene,
    at: Flat,
    way: Flat,
    top: float,
    out: float,
    drop: float,
    paint: Paint,
    thick: float = 0.15,
) -> None:
    """A curved bracket springing `way` from the corner of a building at `at`, as bracket."""
    (u, v), (du, dv) = at, way
    spots = [
        (0.06 + (out - 0.1) * (1 - math.cos(t)), top - drop + (drop - 0.1) * math.sin(t))
        for t in (math.pi * k / 10 for k in range(6))
    ]
    for (a, z0), (b, z1) in itertools.pairwise(spots):
        s.bar((u + du * a, v + dv * a, z0), (u + du * b, v + dv * b, z1), thick, paint)
    s.bar((u, v, top - drop), (u, v, top), thick, paint)
    s.bar((u, v, top - 0.08), (u + du * out, v + dv * out, top - 0.08), thick, paint)
