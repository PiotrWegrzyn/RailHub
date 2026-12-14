"""What breweries are built of, in metres as lit models (railroads.ui.pixel.art.lit_scene), after the
brick tower breweries of England, such as Harveys of Lewes and the one at Hook Norton, and the low,
wide copper kettles of the Lech brewery in Poznań: the kettles, walls of red brick banded with
stone, floors behind white louvres where the beer cools, a hoist in a lattice of black timber and
white boards that carries the malt up to the top floor, gablets, slates and stacks.

Each thing builds round its own middle on the ground and is set down by Scene.placed."""

import itertools
import math
from collections.abc import Callable, Sequence
from functools import cache

import numpy as np

from railroads.ui.pixel.art.harbour import IRON, Wall
from railroads.ui.pixel.art.lit_scene import _VIEW, SUN, Flat, Floats, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.mirror_works import heading
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.station_parts import Sash, hipped, lay, ridge, walls

RED_BRICK = Paint((184, 92, 68), Stuff.BRICK)
STACK_BRICK = Paint((166, 80, 60), Stuff.BRICK)
STONE_TRIM = Paint((222, 204, 168), Stuff.COPING)
SLATES = Paint((126, 132, 144), Stuff.SLATES)
LEAD = Paint((132, 138, 146))
BLACK_TIMBER = Paint((46, 42, 42))
WHITE_BOARD = Paint((234, 230, 218))
LOUVRES = Paint((226, 222, 208), Stuff.CLAPBOARD, 0.3)
HOP_GREEN = Paint((52, 96, 62), Stuff.BOARDS, 0.22)
HOP_BOARD = Paint((44, 84, 56))
GILT = Paint((238, 192, 84))
SETTS = Paint((160, 152, 141), Stuff.SETTS, 0.3, 0.55)
GLOWING_SETTS = Paint((222, 138, 78), Stuff.SETTS, 0.0, 0.55)
FLAGS = Paint((176, 166, 148), Stuff.ASHLAR)
SASH = Sash(
    Paint((236, 232, 220)), (3, 4), sill=STONE_TRIM, hood=STONE_TRIM, hood_wide=0.14, rise=0.12
)
FIRE, EMBERS = Paint((255, 196, 92)), Paint((238, 118, 44))
BRONZE = Paint((166, 118, 66))
IRON_GREEN = Paint((40, 66, 54))
SKYLIGHT = Paint((62, 84, 76), Stuff.GLAZED, 0.62, 1.3)
LEAF = Paint((128, 54, 33))


# Copper.

# What burnished copper inside a brewhouse gives back, by how far up the way its light came from
# points: the pale floor, the dark line of the walls round it, and over them the dim of the roof.
BURNISHED: tuple[tuple[float, RGB], ...] = (
    (-1.0, (140, 56, 34)),
    (-0.45, (118, 45, 27)),
    (-0.12, (70, 24, 15)),
    (0.10, (116, 45, 27)),
    (0.35, (226, 108, 62)),
    (0.65, (206, 86, 46)),
    (1.0, (140, 52, 30)),
)
# The great windows, and the sun and its glow, as the copper gives them back.
WINDOWS_ON_COPPER = (255, 172, 110)
SUN_ON_COPPER, GLOW_ON_COPPER = (255, 226, 202), (246, 146, 100)


@cache
def _seen(turn: float) -> tuple[Vec, Vec]:
    """Which way the viewer and the sun stand, in the metres of a scene whose u runs `turn` degrees
    on the map."""
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def in_scene(way: Sequence[float]) -> Vec:
        x, y, z = (float(a) for a in way)
        return x * c + y * n, y * c - x * n, z

    return in_scene(_VIEW[2]), in_scene(SUN)


def _burnished(s: Scene, normal: Vec, tone: float = 1.0) -> Paint:
    """The colour a facet of burnished copper looking `normal` shows: what it gives back of the hall
    it stands in and of its windows, and the sun in it."""
    viewer, sun = _seen(heading())
    n = s._frames[-1].way(normal)
    facing = sum(a * b for a, b in zip(n, viewer, strict=True))
    back = [2 * facing * a - b for a, b in zip(n, viewer, strict=True)]
    ups = [up for up, _ in BURNISHED]
    colour = [
        float(np.interp(back[2], ups, [shade[k] for _, shade in BURNISHED])) for k in range(3)
    ]
    colour = [
        c + (to - c) * 0.55 * _windows(back, viewer)
        for c, to in zip(colour, WINDOWS_ON_COPPER, strict=True)
    ]
    to_sun = max(0.0, sum(a * b for a, b in zip(back, sun, strict=True)))
    streak, rim = _streaks(n, viewer, sun)
    for share, light in (
        (0.42 * to_sun**5, GLOW_ON_COPPER),
        (0.95 * to_sun**34, SUN_ON_COPPER),
        (0.85 * streak, GLOW_ON_COPPER),
        (0.40 * rim, GLOW_ON_COPPER),
    ):
        colour = [c + (to - c) * share for c, to in zip(colour, light, strict=True)]
    r, g, b = (min(255, round(c * tone)) for c in colour)
    return Paint((r, g, b))


def _windows(back: Sequence[float], viewer: Vec) -> float:
    """How much of the light coming back along `back` comes in by the great windows, which stand on
    the viewer's side of the kettles, parted by their posts."""
    flat = math.hypot(viewer[0], viewer[1])
    ahead = (back[0] * viewer[0] + back[1] * viewer[1]) / flat
    aside = (back[0] * viewer[1] - back[1] * viewer[0]) / flat
    if ahead <= 0.05:
        return 0.0
    posts = 1.0 if abs(math.remainder(math.atan2(aside, ahead), 0.42)) > 0.06 else 0.25
    tall = min(1.0, max(0.0, (back[2] + 0.30) / 0.16)) * min(1.0, max(0.0, (0.74 - back[2]) / 0.18))
    return min(1.0, (ahead - 0.05) / 0.35) * tall * posts


def _streaks(n: Vec, viewer: Vec, sun: Vec) -> tuple[float, float]:
    """How much of the streak of light a facet looking `n` lies in that runs up something round
    standing upright, half way round from the sun to the viewer, and of the pale rim it has on the
    side away from the sun."""
    upright = math.hypot(n[0], n[1])
    if upright < 0.3:
        return 0.0, 0.0

    def turn(way: Vec) -> float:
        return math.atan2(way[1], way[0])

    half = (
        viewer[0] / math.hypot(*viewer[:2]) + sun[0] / math.hypot(*sun[:2]),
        viewer[1] / math.hypot(*viewer[:2]) + sun[1] / math.hypot(*sun[:2]),
        0.0,
    )
    off = math.remainder(turn(n) - turn(half), math.tau)
    far = math.remainder(turn(n) - turn(viewer), math.tau)
    away = 1.0 if math.remainder(turn(sun) - turn(viewer), math.tau) < 0 else -1.0
    steep = min(1.0, (upright - 0.3) / 0.6)
    glint = 0.75 * math.exp(-((off / 0.20) ** 2)) + 0.25 * math.exp(-((off / 0.55) ** 2))
    edge = math.exp(-(((far - away * 1.32) / 0.22) ** 2))
    return steep * glint, steep * edge


def burnished(s: Scene, profile: Sequence[Flat], sides: int, tone: float = 1.0) -> None:
    """Something round of burnished copper on an upright axis: `profile` gives how far out it reaches
    at each height, (z, r)."""
    ring = [(math.cos(math.tau * k / sides), math.sin(math.tau * k / sides)) for k in range(sides)]
    for (z0, r0), (z1, r1) in itertools.pairwise(profile):
        for k in range(sides):
            (c0, n0), (c1, n1) = ring[k], ring[(k + 1) % sides]
            mid_c, mid_n = (c0 + c1) / 2, (n0 + n1) / 2
            size = math.hypot(r0 - r1, z1 - z0) or 1.0
            normal = (mid_c * (z1 - z0) / size, mid_n * (z1 - z0) / size, (r0 - r1) / size)
            corners = [
                (r0 * c0, r0 * n0, z0),
                (r0 * c1, r0 * n1, z0),
                (r1 * c1, r1 * n1, z1),
                (r1 * c0, r1 * n0, z1),
            ]
            s.face(corners, _burnished(s, normal, tone), normal)


# The outline of a brew kettle a metre from its middle to its side, low and wide as the one at
# Lech: how far out it reaches at each height over its foot, straight up its belly to the rim its
# dome is bolted down by, over the flat dome and up its flared neck to where its flue begins.
KETTLE: tuple[Flat, ...] = (
    (0.00, 0.985),
    (0.04, 1.00),
    (0.38, 1.00),
    (0.43, 0.985),
    (0.50, 0.94),
    (0.57, 0.87),
    (0.64, 0.765),
    (0.71, 0.63),
    (0.77, 0.49),
    (0.82, 0.375),
    (0.87, 0.295),
    (0.94, 0.235),
    (1.03, 0.195),
    (1.14, 0.170),
    (1.24, 0.160),
)
# How high the rim its dome is bolted down by lies, and how thick its flue is.
RIM, FLUE = 0.40, KETTLE[-1][1]


def kettle_outline(radius: float, steps: int = 40) -> list[Flat]:
    heights = np.linspace(KETTLE[0][0], KETTLE[-1][0], steps)
    reaches = np.interp(heights, [z for z, _ in KETTLE], [r for _, r in KETTLE])
    # Smoothed once, for no crease to show where two lengths of the outline meet.
    smooth = reaches.copy()
    smooth[1:-1] = 0.25 * reaches[:-2] + 0.5 * reaches[1:-1] + 0.25 * reaches[2:]
    return [(float(z) * radius, float(r) * radius) for z, r in zip(heights, smooth, strict=True)]


def _hoops(s: Scene, radius: float, foot: float) -> None:
    """The strip of bronze a kettle's dome is bolted down by, and those riveted up its belly where
    two of its sheets meet."""
    rim = foot + RIM * radius
    s.lathe([(rim - 0.07, 1.012 * radius), (rim + 0.07, 1.004 * radius)], BRONZE, sides=64)
    sheets = round(math.tau * radius / 1.5)
    with s.thin():
        for k in range(sheets):
            with s.placed(turn=360 * (k + 0.35) / sheets):
                s.box((radius, radius + 0.03), (-0.04, 0.04), (foot + 0.05, rim - 0.05), BRONZE)


def _manhole(s: Scene, outline: Sequence[Flat], radius: float, turn: float) -> None:
    """The manhole in a kettle's dome, `turn` degrees from u towards v: two leaves of copper in a
    frame of bronze, bent to the dome."""
    dome = [(r, z) for z, r in outline if z > outline[0][0] + RIM * radius][::-1]
    half, frame = 0.17 * radius, 0.025 * radius
    with s.placed(turn=turn):
        for grow, lift, inner, paint in ((frame, 0.05, 0.0, BRONZE), (0.0, 0.09, frame / 2, LEAF)):
            reaches = np.linspace(0.86 * radius + grow, 0.62 * radius - grow, 7)
            heights = np.interp(reaches, [r for r, _ in dome], [z for _, z in dome])
            leaf = [
                (float(r) + lift, float(z) + lift) for r, z in zip(reaches, heights, strict=True)
            ]
            for (r0, z0), (r1, z1) in itertools.pairwise(leaf):
                low, high = (half * (0.4 + 0.6 * r / radius) + grow for r in (r0, r1))
                for side in (-1.0, 1.0):
                    corners = [
                        (r0, side * inner, z0),
                        (r0, side * low, z0),
                        (r1, side * high, z1),
                        (r1, side * inner, z1),
                    ]
                    s.face(corners, paint, (z1 - z0, 0.0, r0 - r1))


def kettle(
    s: Scene, radius: float, foot: float, roof: float, top: float, door: float = 74.0
) -> None:
    """A copper brew kettle `radius` metres from its middle to its side, standing `foot` metres up in
    the lamplight of its hall: its belly, the flat dome bolted down on it with the manhole `door`
    degrees from u towards v, its flared neck, and its flue, out through the roof `roof` high and up
    to `top` under a copper cowl."""
    outline = [(foot + z, r) for z, r in kettle_outline(radius)]
    low, neck = outline[-1]
    s.thing()
    with s.lamplit():
        burnished(s, outline, sides=72)
        _manhole(s, outline, radius, door)
        _hoops(s, radius, foot)
        burnished(s, [(low, neck), (roof, 0.97 * neck)], sides=20)
        for z in (low, low + 0.09 * radius):
            burnished(s, [(z - 0.05, 1.12 * neck), (z + 0.05, 1.12 * neck)], sides=20)
    burnished(s, [(roof, 0.97 * neck), (top, 0.94 * neck)], sides=20)
    for z in (top - 0.5, top - 0.12):
        burnished(s, [(z - 0.06, 1.1 * neck), (z + 0.06, 1.1 * neck)], sides=20, tone=0.86)
    _cowl(s, top, neck)


def flashed(s: Scene, z: float, radius: float) -> None:
    """The lead laid round the flue of a kettle `radius` metres from its middle to its side, where it
    comes out through a roof `z` high."""
    flue = FLUE * radius
    s.lathe([(z - 0.5, flue + 0.42), (z + 0.1, flue + 0.30)], LEAD, sides=20)
    s.lathe([(z + 0.1, flue + 0.30), (z + 0.5, flue + 0.05)], LEAD, sides=20)


def _cowl(s: Scene, top: float, neck: float) -> None:
    """The copper hat over a kettle's flue, on three stays, for the steam to leave under."""
    for k in range(3):
        turn = math.tau * (k + 0.2) / 3
        u, v = 0.8 * neck * math.cos(turn), 0.8 * neck * math.sin(turn)
        s.bar((u, v, top - 0.05), (1.2 * u, 1.2 * v, top + 0.9 * neck), 0.07, IRON)
    low = top + 0.8 * neck
    burnished(s, [(low, 1.8 * neck), (low + 0.25 * neck, 1.6 * neck)], sides=20, tone=0.8)
    burnished(s, [(low + 0.25 * neck, 1.6 * neck), (low + 1.35 * neck, 0.06)], sides=20)


# The stacked building.

# A band leaning in between two blocks of a building, as its corners from the lower left round to the
# upper left.
type Side = tuple[Vec, Vec, Vec, Vec]


def tapered(
    s: Scene, low: tuple[Flat, Flat], high: tuple[Flat, Flat], z: Flat, paint: Paint
) -> list[Side]:
    """A band leaning in all round from a block over `low`, where it runs along u and along v, at
    `z[0]` to one over `high` at `z[1]`. Gives back its sides as corners, from the lower left round to
    the upper left: its front, its right, its back and its left."""
    rings = [
        [(u0, v1, at), (u1, v1, at), (u1, v0, at), (u0, v0, at)]
        for ((u0, u1), (v0, v1)), at in ((low, z[0]), (high, z[1]))
    ]
    ways = ((0.0, 1.0), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0))
    sides: list[Side] = []
    for k, (nu, nv) in enumerate(ways):
        n = (k + 1) % 4
        a, b, c, d = rings[0][k], rings[0][n], rings[1][n], rings[1][k]
        lean = ((a[0] - d[0]) * nu + (a[1] - d[1]) * nv) / (z[1] - z[0])
        s.face((a, b, c, d), paint, (nu, nv, lean))
        sides.append((a, b, c, d))
    return sides


def slanted(
    s: Scene, u: Flat, v: Flat, z: Flat, low: float, high: float, paint: Paint
) -> list[Side]:
    """A band leaning in all round a block `u` by `v` from `z[0]`, where it stands `low` metres out
    from the block, to `z[1]`, where it stands `high` metres out, less than nothing for in: tapered
    alike on every side."""

    def grown(by: float) -> tuple[Flat, Flat]:
        return (u[0] - by, u[1] + by), (v[0] - by, v[1] + by)

    return tapered(s, grown(low), grown(high), z, paint)


def _laid_on(side: Side, out: float) -> tuple[Callable[[float, float], Vec], Vec]:
    """Where a spot of a band leaning in (tapered) lies, by how far along it and up it is from 0 to
    1, `out` metres off it; and which way the band looks."""
    a, b, c, d = (np.array(corner) for corner in side)
    normal = np.cross(b - a, d - a)
    normal = normal / np.linalg.norm(normal)
    if normal[2] < 0:
        normal = -normal

    def spot(along: float, up: float) -> Vec:
        point = (a + (b - a) * along) * (1 - up) + (d + (c - d) * along) * up + normal * out
        x, y, z = (float(value) for value in point)
        return x, y, z

    x, y, z = (float(value) for value in normal)
    return spot, (x, y, z)


def louvred(s: Scene, side: Side, bays: int) -> None:
    """Louvres set in a band leaning in (tapered), `bays` of them along it between dark timbers."""
    spot, normal = _laid_on(side, 0.05)
    gap = 0.10
    for k in range(bays):
        left, right = (k + gap) / bays, (k + 1 - gap) / bays
        corners = [spot(left, 0.14), spot(right, 0.14), spot(right, 0.86), spot(left, 0.86)]
        s.face(corners, LOUVRES, normal)


def skylight(s: Scene, side: Side, middle: float, wide: float, up: Flat) -> None:
    """A skylight lying on the front slope of a roof (tapered), its middle `middle` along u and as
    `wide` all the way from `up[0]` to `up[1]` up the slope, as shares of it: panes between green
    bars in a frame of lead."""
    (left, right), (low, high) = (side[0][0], side[1][0]), (side[3][0], side[2][0])

    def along(u: float, share: float) -> float:
        a, b = left + (low - left) * share, right + (high - right) * share
        return (u - a) / (b - a)

    with s.thin():
        for grow, out, paint in ((0.22, 0.05, LEAD), (0.0, 0.09, SKYLIGHT)):
            spot, normal = _laid_on(side, out)
            a, b = middle - wide / 2 - grow, middle + wide / 2 + grow
            foot, head = up[0] - 0.12 * grow, up[1] + 0.12 * grow
            corners = [(a, foot), (b, foot), (b, head), (a, head)]
            s.face([spot(along(u, share), share) for u, share in corners], paint, normal)


def gablet(s: Scene, at: Vec, wide: float, high: float, deep: float, turn: float) -> None:
    """A little gable standing out of a roof at `at`, its front looking `turn` degrees from u towards
    v: a fan of panes in a white frame under two small slopes of slate."""
    with s.placed(*at, turn - 90):
        half = wide / 2
        peak = (0.0, 0.0, high)
        s.face([(-half, 0.0, 0.0), (half, 0.0, 0.0), peak], BLACK_TIMBER, (0, 1, 0))
        wall = Wall(s, (-half, 0.0), (half, 0.0))
        inner = 0.16
        lay(wall, [(inner, 0.06), (wide - inner, 0.06), (half, high - 0.2)], WHITE_BOARD, 0.04)
        glass = Paint((74, 92, 108))
        for k in range(3):
            lo = inner + 0.14 + (wide - 2 * inner - 0.28) * k / 3
            hi = inner + 0.14 + (wide - 2 * inner - 0.28) * (k + 1) / 3
            head = [(high - 0.42) * (1 - abs(x - half) / (half - inner)) for x in (lo, hi)]
            lay(
                wall,
                [
                    (lo + 0.05, 0.16),
                    (hi - 0.05, 0.16),
                    (hi - 0.05, max(0.2, head[1])),
                    (lo + 0.05, max(0.2, head[0])),
                ],
                glass,
                0.06,
            )
        for side in (-1.0, 1.0):
            foot = side * (half + 0.14)
            s.face(
                [
                    (foot, 0.16, -0.1),
                    (0.0, 0.16, high + 0.08),
                    (0.0, -deep, high + 0.08),
                    (foot, -deep * 0.2, -0.1),
                ],
                SLATES,
                (side * high, 0.0, half),
            )


def flat_roof(s: Scene, u: Flat, v: Flat, z: Flat, over: float, inset: float) -> None:
    """A steep roof of slates over a block `u` by `v` from eaves flared `over` metres out up to a flat
    of lead `inset` metres in from its walls, with a crest of iron round it."""
    (u0, u1), (v0, v1), (eaves, top) = u, v, z
    flare = eaves + 0.42 * over
    slanted(s, u, v, (eaves, flare), over, 0.1, SLATES)
    slanted(s, u, v, (flare, top), 0.1, -inset, SLATES)
    for side in (-1.0, 1.0):
        for along in (-1.0, 1.0):
            foot = (
                (u0 - 0.1) if side < 0 else (u1 + 0.1),
                (v0 - 0.1) if along < 0 else (v1 + 0.1),
                flare,
            )
            head = (
                (u0 + inset) if side < 0 else (u1 - inset),
                (v0 + inset) if along < 0 else (v1 - inset),
                top,
            )
            ridge(s, foot, head, LEAD, 0.2)
    a, b, c, d = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    s.box((a - 0.08, b + 0.08), (c - 0.08, d + 0.08), (top - 0.12, top + 0.06), LEAD)
    with s.thin():
        for p, q in (((a, d), (b, d)), ((b, d), (b, c)), ((b, c), (a, c)), ((a, c), (a, d))):
            s.bar((*p, top + 0.5), (*q, top + 0.5), 0.07, BLACK_TIMBER)
            posts = max(2, round(math.dist(p, q) / 0.32))
            for k in range(posts + 1):
                x, y = (f + (t - f) * k / posts for f, t in zip(p, q, strict=True))
                s.bar((x, y, top), (x, y, top + 0.62), 0.05, BLACK_TIMBER)


def hoist(s: Scene, wide: float, deep: float, z: Flat, storeys: int) -> None:
    """The shaft the malt goes up in, standing out from a wall along v = 0 on black posts: frames of
    black timber crossed over white boards, a pair of panes in every other one, under a little hipped
    roof of slate."""
    low, top = z
    s.thing()
    half = wide / 2
    s.box((-half, half), (0.0, deep), (low, top), WHITE_BOARD)
    storey = (top - low) / storeys
    for wall in (
        Wall(s, (-half, deep), (half, deep)),
        Wall(s, (half, deep), (half, 0.0)),
        Wall(s, (-half, 0.0), (-half, deep)),
    ):
        for k in range(storeys):
            foot = low + storey * k
            head = foot + storey
            if k % 2 == 0:
                wall.slant((0.08, foot + 0.05), (wall.long - 0.08, head - 0.05), 0.16, BLACK_TIMBER)
                wall.slant((0.08, head - 0.05), (wall.long - 0.08, foot + 0.05), 0.16, BLACK_TIMBER)
            else:
                wall.patch(
                    (0.2, wall.long - 0.2), (foot + 0.2, head - 0.2), Paint((70, 88, 104)), 0.04
                )
                middle = wall.long / 2
                wall.patch(
                    (middle - 0.05, middle + 0.05), (foot + 0.1, head - 0.1), WHITE_BOARD, 0.06
                )
            wall.patch((0.0, wall.long), (foot - 0.08, foot + 0.08), BLACK_TIMBER, 0.07)
        wall.patch((0.0, wall.long), (top - 0.16, top), BLACK_TIMBER, 0.07)
        for at in (0.0, wall.long - 0.14):
            wall.patch((at, at + 0.14), (low, top), BLACK_TIMBER, 0.08)
    hipped(s, (-half, half), (0.0, deep), (top, top + 0.8 * half + 0.35), SLATES, 0.28, LEAD)


def brick_stack(s: Scene, size: float, high: float) -> None:
    """A square chimney of red brick, panelled, under a corbelled head."""
    s.thing()
    half = size / 2
    s.box((-half - 0.15, half + 0.15), (-half - 0.15, half + 0.15), (0.0, 1.6), STACK_BRICK)
    s.box((-half, half), (-half, half), (1.6, high - 1.3), STACK_BRICK)
    for grow, low, top in ((0.1, 1.3, 1.0), (0.2, 1.0, 0.35), (0.06, 0.35, 0.0)):
        s.box(
            (-half - grow, half + grow),
            (-half - grow, half + grow),
            (high - low, high - top),
            STACK_BRICK.toned(0.94 if grow > 0.1 else 1.04),
            Paint((36, 32, 32)),
        )


def brick_walls(
    s: Scene, u: Flat, v: Flat, high: float, bands: Sequence[float] = (), plinth: float = 0.5
) -> tuple[Wall, ...]:
    """A block of red brick on a pale plinth, with a band of stone round it at each height of
    `bands`. Gives back its walls."""
    s.thing()
    s.box((u[0] - 0.08, u[1] + 0.08), (v[0] - 0.08, v[1] + 0.08), (0.0, plinth), STONE_TRIM)
    s.box(u, v, (plinth, high), RED_BRICK)
    sides = walls(s, u, v)
    for z in bands:
        for wall in sides:
            wall.patch((0.0, wall.long), (z, z + 0.26), STONE_TRIM, 0.03)
    return sides


def round_room(reach: float, fade: float = 1.2) -> Callable[[Floats, Floats], Floats]:
    """How solid a yard's ground may be at spots round its middle: all of it within `reach` metres,
    fading to nothing over the last `fade` of them."""

    def room(u: Floats, v: Floats) -> Floats:
        return np.clip((np.float32(reach) - np.hypot(u, v)) / np.float32(fade), 0, 1)

    return room
