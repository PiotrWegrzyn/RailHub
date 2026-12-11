"""The sheep farm: a hill farm sitting in the green hills, its land walled round along the six
edges of its cell, level with the roads, and parted by dry-stone walls running mostly the same
ways into irregular fields and a fold, measured in metres by the
house (parts.METRE), the sheep and the sheepdog drawn twice their size (parts.BEAST) and the
shepherd and the shearer half as big again, so they show among the flock. The land's own grass
runs on under it: only the ground trodden bare at the gates, the trough and the yard is drawn,
feathered into it."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.art.furs_and_cocoa import _cast, _disc, _gable_roof, _oval_glaze
from railroads.ui.pixel.art.grounds import lay
from railroads.ui.pixel.art.groves import _laid_over
from railroads.ui.pixel.art.herds import (
    FENCE_HEX,
    LIGHT_TONE,
    SHADE_TONE,
    Pose,
    _blot,
    _bush,
    _contact,
    _front_gabled,
    _holding,
    _moss,
    _part,
    _smooth,
    _tussock,
)
from railroads.ui.pixel.art.homes import (
    FIELDSTONE,
    SHADED,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _band,
    _casement,
    _door,
    _hall,
    _pane,
    _quoins,
    _rod,
    _roof_plane,
    _rubble,
    _strip,
    _verge_shadow,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, SCALE, _bar, _turned
from railroads.ui.pixel.art.pastures import Trodden, hillside
from railroads.ui.pixel.art.yards import RIGHT_WING

M = METRE

type Ground = tuple[float, float]
type Profile = list[tuple[float, float]]
type Item = tuple[float, Callable[[], None]]

# The walls are of the hills' own grey stone, weathered and spotted with lichen.
WALL_STONE: RGB = (152, 150, 140)
WALL_WARM: RGB = (160, 150, 132)
WALL_GAP: RGB = (70, 68, 64)
WALL_LICHEN: tuple[RGB, ...] = ((190, 184, 136), (150, 160, 118), (206, 202, 182))
WALL_MOSS: RGB = (84, 108, 54)
CAST: RGB = (24, 22, 30)
GATE_OAK: RGB = (150, 112, 76)
GATE_POST: RGB = (112, 84, 58)
GORSE: RGB = (236, 200, 60)
HAWTHORN: RGB = (240, 236, 222)

# A ewe's fleece, the dark face and legs of a hill breed, and the farm's mark on her back.
FLEECE: RGB = (238, 232, 216)
FLEECE_GREY: RGB = (224, 218, 200)
FLEECE_CREAM: RGB = (232, 224, 202)
SHORN: RGB = (226, 212, 192)
FACE: RGB = (46, 40, 38)
HOOF: RGB = (30, 26, 26)
MUZZLE: RGB = (92, 82, 76)
SMIT: RGB = (100, 120, 172)

# The farm's buildings: fieldstone walls, a slate roof, golden thatch and hessian woolpacks.
SLATE: RGB = (84, 92, 106)
DRESSED: RGB = (196, 186, 164)
SASH: RGB = (240, 236, 226)
CURTAIN: RGB = (214, 200, 176)
GREEN_DOOR: RGB = (58, 92, 70)
THATCH: RGB = (196, 160, 94)
BARN_DOOR: RGB = (132, 98, 66)
LEDGE: RGB = (112, 84, 56)
DARK: RGB = (36, 30, 28)
HESSIAN: RGB = (212, 194, 150)
STENCIL: RGB = (96, 108, 150)
HAZEL: RGB = (146, 112, 74)
PLANK: RGB = (126, 98, 68)
CART_BLUE: RGB = (70, 98, 136)
CART_RED: RGB = (168, 62, 46)
WATER: RGB = (100, 134, 150)
SKIN: RGB = (214, 168, 136)


# The dry-stone walls ----------------------------------------------------------------------------


def _sheep_open_smooth(points: list[Ground], rounds: int = 3) -> list[Ground]:
    """An open line through `points` with its corners rounded off (Chaikin), its ends kept."""
    for _ in range(rounds):
        out: list[Ground] = [points[0]]
        for (u0, v0), (u1, v1) in pairwise(points):
            out.append((0.75 * u0 + 0.25 * u1, 0.75 * v0 + 0.25 * v1))
            out.append((0.25 * u0 + 0.75 * u1, 0.25 * v0 + 0.75 * v1))
        out.append(points[-1])
        points = out
    return points


def _sheep_resampled(points: list[Ground], step: float) -> list[tuple[float, float, float]]:
    """Points about every `step` metres along a line, each with how far along it it lies."""
    total = [0.0]
    for (u0, v0), (u1, v1) in pairwise(points):
        total.append(total[-1] + math.hypot(u1 - u0, v1 - v0))
    count = max(1, round(total[-1] / step))
    out, j = [], 0
    for k in range(count + 1):
        t = total[-1] * k / count
        while j < len(points) - 2 and total[j + 1] < t:
            j += 1
        a = (t - total[j]) / (total[j + 1] - total[j] or 1.0)
        (u0, v0), (u1, v1) = points[j], points[j + 1]
        out.append((u0 + (u1 - u0) * a, v0 + (v1 - v0) * a, t))
    return out


# The hexagon the farm's land fills, in painter units round the anchor: its half width and the
# height of its top corner over the anchor, inside the fence the game draws along the cell's
# edges and the foot line within it (railroads.ui.pixel.scenery), where the walls across the
# fields end.
SHEEP_HALF = 29.8
SHEEP_TOP = SHEEP_HALF * 0.577


def _sheep_to_fence(start: Point, toward: Point) -> Point:
    """Where a wall from `start` heading through `toward` (painter units round the anchor) meets
    the fence the game draws round the cell (herds.FENCE_HEX), so that it joins it."""
    top = FENCE_HEX * math.tan(math.pi / 6)
    dx, dy = toward[0] - start[0], toward[1] - start[1]

    def inside(k: float) -> bool:
        x, y = start[0] + dx * k, start[1] + dy * k
        return abs(x) <= FENCE_HEX and abs(y) <= top - abs(x) * top / 2 / FENCE_HEX

    low, high = 0.0, 1.0
    while inside(high):
        high *= 2
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (mid, high) if inside(mid) else (low, mid)
    return start[0] + dx * low, start[1] + dy * low


def _sheep_ground(f: Frame, x: float, y: float) -> Ground:
    """The ground point (u, v) of `f` that shows at (x, y) in painter units round the anchor."""
    s, d = (x - f.x) / M, 2 * (y - f.y) / M
    return (s + d) / 2, (s - d) / 2


def _sheep_course(
    f: Frame, points: list[Point], rng: random.Random, wander: float = 0.0, step: float = 3.0
) -> list[Ground]:
    """The ground points of a wall laid along `points` (painter units round the anchor), about
    every `step` units, each moved up to `wander` units off the line, so it runs straight
    between its corners or wanders a little as a wall built by hand does."""
    out = [_sheep_ground(f, *points[0])]
    for (x0, y0), (x1, y1) in pairwise(points):
        count = max(1, round(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(1, count + 1):
            t = k / count
            nudge = rng.uniform(-wander, wander) if k < count else 0.0
            out.append(_sheep_ground(f, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + nudge))
    return out


def _sheep_strip(f: Frame, points: list[Point], wide: float, off: float = 0.0) -> list[Point]:
    """The outline in painter units of a strip `wide` metres across on the ground, running
    `off` metres to the side of the line through `points` (painter units)."""
    line = _sheep_open_smooth([_sheep_ground(f, x, y) for x, y in points], 2)
    left, right = [], []
    for k, (u, v) in enumerate(line):
        (u0, v0), (u1, v1) = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
        long = math.hypot(u1 - u0, v1 - v0) or 1.0
        nu, nv = -(v1 - v0) / long, (u1 - u0) / long
        left.append(f.at(u + nu * (off + wide / 2), v + nv * (off + wide / 2)))
        right.append(f.at(u + nu * (off - wide / 2), v + nv * (off - wide / 2)))
    return left + right[::-1]


def _sheep_patch(f: Frame, x: float, y: float, r: float, rng: random.Random) -> list[Point]:
    """The outline in painter units of a ragged patch of ground about `r` metres round the
    ground point at (x, y)."""
    u, v = _sheep_ground(f, x, y)
    out = []
    for k in range(14):
        a, d = 2 * math.pi * k / 14, r * rng.uniform(0.7, 1.15)
        out.append(f.at(u + d * math.cos(a), v + d * math.sin(a)))
    return out


def _sheep_worn(
    p: Painter, outline: list[Point], surface: str, share: float, seed: int, fray: float = 0.9
) -> None:
    """The grass over `outline` (painter units) trodden thin, `surface` showing through it by
    `share`."""
    layer = p.layer()
    lay(layer, outline, surface, fray=fray, seed=seed)
    layer.image.putalpha(layer.image.getchannel("A").point(lambda a: round(a * share)))
    p.image.alpha_composite(layer.image)


class SheepWall:
    """A dry-stone wall about 1.3 m high winding along the ground through `points` (u, v), or
    round them if `closed`: broad at its foot and battered in to its top, laid in rough courses
    of grey fieldstone spotted with lichen, coped with stones set on edge, its top rising and
    sagging a little as it goes, open at `gaps` (from, to metres along it), with moss along its
    foot and rank grass left standing either side of it."""

    FOOT = 0.42
    TOP = 0.26

    def __init__(
        self,
        points: list[Ground],
        rng: random.Random,
        gaps: tuple[tuple[float, float], ...] = (),
        closed: bool = False,
        high: float = 1.3,
    ) -> None:
        if closed:
            ring = _smooth(points, 3)
            points = [*ring, ring[0]]
        else:
            points = _sheep_open_smooth(points)
        self.line = _sheep_resampled(points, 1.2)
        self.rng = rng
        length = self.line[-1][2]
        phase, wave = rng.uniform(0, 2 * math.pi), rng.uniform(3.0, 6.0)
        heights = [
            high + 0.1 * math.sin(phase + t / wave) + rng.uniform(-0.02, 0.02)
            for _, _, t in self.line
        ]
        self.pieces: list[tuple[Ground, Ground, float, float, bool, bool]] = []
        for ((u0, v0, t0), (u1, v1, t1)), (h0, h1) in zip(
            pairwise(self.line), pairwise(heights), strict=True
        ):
            if any(g0 <= (t0 + t1) / 2 <= g1 for g0, g1 in gaps):
                continue
            cap0 = any(abs(t0 - g1) < 0.7 for _, g1 in gaps) or (not closed and t0 < 0.01)
            cap1 = any(abs(t1 - g0) < 0.7 for g0, _ in gaps) or (not closed and t1 > length - 0.01)
            self.pieces.append(((u0, v0), (u1, v1), h0, h1, cap0, cap1))

    def at(self, t: float) -> Ground:
        """The ground point `t` metres along the wall."""
        for (u0, v0, t0), (u1, v1, t1) in pairwise(self.line):
            if t0 <= t <= t1:
                a = (t - t0) / ((t1 - t0) or 1.0)
                return u0 + (u1 - u0) * a, v0 + (v1 - v0) * a
        return self.line[-1][0], self.line[-1][1]

    def cast(self, p: Painter, f: Frame) -> None:
        """The shadow the wall casts over the ground, away from the light."""
        for (u0, v0), (u1, v1), h0, h1, _, _ in self.pieces:
            d0, d1 = h0 * 0.5, h1 * 0.5
            p.glaze(
                [
                    f.at(u0, v0),
                    f.at(u1, v1),
                    f.at(u1 + d1, v1 + d1 / 2),
                    f.at(u0 + d0, v0 + d0 / 2),
                ],
                CAST,
                0.24,
            )

    def items(
        self, p: Painter, f: Frame, keep: Callable[[Ground], bool] | None = None
    ) -> list[Item]:
        """Each stretch of the wall whose middle `keep` keeps, to draw in its turn among what
        stands round it, keyed by how near the viewer it stands."""
        out: list[Item] = []
        for a, b, h0, h1, c0, c1 in self.pieces:
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if keep is None or keep(mid):
                out.append(
                    (
                        mid[0] - mid[1],
                        lambda a=a, b=b, h0=h0, h1=h1, c0=c0, c1=c1: self._stretch(
                            p, f, a, b, (h0, h1), (c0, c1)
                        ),
                    )
                )
        return out

    def _stretch(
        self,
        p: Painter,
        f: Frame,
        a: Ground,
        b: Ground,
        heights: tuple[float, float],
        caps: tuple[bool, bool],
    ) -> None:
        """A stretch of the wall from `a` to `b`, `heights` high at its ends, its ends showing
        where `caps` says it stops at a gap: the grass behind it, its face towards the viewer,
        its coping and the grass before it."""
        rng = self.rng
        (u0, v0), (u1, v1) = a, b
        h0, h1 = heights
        long = math.hypot(u1 - u0, v1 - v0) or 1.0
        du, dv = (u1 - u0) / long, (v1 - v0) / long
        nu, nv = -dv, du
        if nu - nv < 0:
            nu, nv = -nu, -nv
        tone = max(0.72, min(1.04, 0.88 + 0.14 * (-nu - nv)))
        u0, v0, long = u0 - du * 0.05, v0 - dv * 0.05, long + 0.1

        def high(s: float) -> float:
            return h0 + (h1 - h0) * s / long

        def at(s: float, z: float, side: float = 1.0) -> Point:
            w = self.FOOT - (self.FOOT - self.TOP) * z / max(high(s), 0.5)
            return f.at(u0 + du * s + side * nu * w, v0 + dv * s + side * nv * w, z)

        def tufts(side: float, share: float) -> None:
            for _ in range(int(long / 0.9) + 1):
                if rng.random() < share:
                    s = rng.uniform(0, long)
                    x, y = f.at(u0 + du * s + side * nu * 0.75, v0 + dv * s + side * nv * 0.75)
                    _tussock(p, x, y, rng.uniform(0.35, 0.62), rng)

        tufts(-1, 0.55)
        for s, cap in zip((0.0, long), caps, strict=True):
            if cap:
                p.polygon(
                    [at(s, 0, 1), at(s, 0, -1), at(s, high(s), -1), at(s, high(s), 1)],
                    shade(WALL_STONE, 0.8),
                )
        p.polygon(
            [at(0, 0), at(long, 0), at(long, high(long)), at(0, high(0))], shade(WALL_GAP, tone)
        )
        z = 0.0
        while z < max(h0, h1) - 0.1:
            tall = rng.uniform(0.3, 0.42) * (1.2 if z < 0.1 else 1.0)
            s = -rng.uniform(0, 0.4)
            while s < long:
                stone = rng.uniform(0.38, 0.8)
                lo, hi = max(s, 0.0) + 0.04, min(s + stone, long) - 0.04
                top = min(z + tall - 0.04, high((lo + hi) / 2) - 0.03)
                if hi - lo > 0.1 and top - z > 0.1:
                    k = tone * rng.uniform(0.8, 1.16)
                    colour = shade(WALL_WARM if rng.random() < 0.15 else WALL_STONE, k)
                    p.polygon(
                        [at(lo, z + 0.04), at(hi, z + 0.05), at(hi, top), at(lo, top - 0.02)],
                        colour,
                    )
                    p.polygon(
                        [at(lo, top - 0.02), at(hi, top), at(hi, top - 0.06), at(lo, top - 0.08)],
                        shade(colour, 1.1),
                    )
                s += stone
            z += tall
        p.polygon(
            [
                at(0, high(0), 1),
                at(long, high(long), 1),
                at(long, high(long), -1),
                at(0, high(0), -1),
            ],
            shade(WALL_STONE, 0.9),
        )
        s = rng.uniform(0.0, 0.15)
        while s < long - 0.1:
            lean, tall, w = (
                rng.uniform(-0.06, 0.06),
                rng.uniform(0.2, 0.32),
                rng.uniform(0.09, 0.13),
            )
            z0, lit = high(s), shade(WALL_STONE, rng.uniform(0.98, 1.22))
            crest = [at(s - w + lean, z0 + tall, 0.7), at(s + w + lean, z0 + tall, 0.7)]
            p.polygon([at(s - w, z0), at(s + w, z0), crest[1], crest[0]], shade(lit, tone * 0.9))
            p.polygon(
                [*crest, at(s + w + lean, z0 + tall, -0.7), at(s - w + lean, z0 + tall, -0.7)], lit
            )
            s += w * 2 + rng.uniform(0.02, 0.06)
        for _ in range(int(long * 0.8)):
            x, y = at(rng.uniform(0.2, long - 0.2), rng.uniform(0.2, 1.0))
            r = rng.uniform(0.1, 0.2) * M
            _oval_glaze(p, x - r, y - r * 0.6, x + r, y + r * 0.6, rng.choice(WALL_LICHEN), 0.35)
        p.glaze([at(0, 0), at(long, 0), at(long, 0.28), at(0, 0.28)], WALL_MOSS, 0.4)
        tufts(1, 0.6)


def _sheep_gatepost(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gatepost of squared oak 1.6 m high under a sloping cap, green with moss at its foot."""
    _hall(p, f, (u - 0.16, u + 0.16, v - 0.16, v + 0.16), 0, 1.55, GATE_POST)
    _hall(
        p,
        f,
        (u - 0.19, u + 0.19, v - 0.19, v + 0.19),
        1.55,
        1.62,
        shade(GATE_POST, 0.9),
        shade(GATE_POST, 1.2),
    )
    x, y = f.at(u, v, 0.15)
    p.glaze(
        [
            (x - 0.3 * M, y),
            (x + 0.3 * M, y),
            (x + 0.3 * M, y - 0.25 * M),
            (x - 0.3 * M, y - 0.25 * M),
        ],
        WALL_MOSS,
        0.35,
    )


def _sheep_gate(p: Painter, f: Frame, hinge: Ground, latch: Ground, swing: float = 0.0) -> None:
    """A five-barred field gate of weathered oak, hung on an oak post at `hinge`, shutting
    against one at `latch`, swung `swing` radians open."""
    du, dv = latch[0] - hinge[0], latch[1] - hinge[1]
    c, s = math.cos(swing), math.sin(swing)
    eu, ev = hinge[0] + du * c + dv * s, hinge[1] - du * s + dv * c
    tone = 1.0 if abs(eu - hinge[0]) >= abs(ev - hinge[1]) else SHADED

    def at(t: float, z: float) -> Point:
        return f.at(hinge[0] + (eu - hinge[0]) * t, hinge[1] + (ev - hinge[1]) * t, z)

    _sheep_gatepost(p, f, *latch)
    lit = shade(GATE_OAK, tone)
    for z in (0.25, 0.5, 0.75, 1.0, 1.22):
        _bar(p, at(0.08, z - 0.04), at(0.96, z - 0.04), 0.05 * M, shade(GATE_OAK, 0.55 * tone))
        _bar(p, at(0.08, z), at(0.96, z), 0.11 * M, lit)
    for t in (0.08, 0.5, 0.96):
        _bar(p, at(t, 0.2), at(t, 1.28), 0.12 * M, lit)
    _bar(p, at(0.1, 0.25), at(0.5, 1.22), 0.1 * M, lit)
    _sheep_gatepost(p, f, *hinge)


# Sheep -------------------------------------------------------------------------------------------


def _sheep_woolly(
    cx: float, cz: float, rx: float, rz: float, rng: random.Random, sides: int = 22
) -> Profile:
    """A round woolly outline about (cx, cz), `rx` by `rz` metres, its back domed and its rim
    tufted."""
    points = []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        r = 1.0 + (0.07 if i % 2 else -0.02) + rng.uniform(-0.03, 0.03)
        z = cz + rz * r * math.sin(a)
        if math.sin(a) > 0:
            z += 0.06 * rz * math.sin(a) * (1 - abs(math.cos(a)))
        points.append((cx + rx * r * math.cos(a), z))
    return _smooth(points, 1)


def _sheep_turned(shape: Profile, poll: tuple[float, float], angle: float, k: float) -> Profile:
    """`shape`, drawn round (0, 0), `k` times its size, set on `poll` and turned by `angle`."""
    c, s = math.cos(angle), math.sin(angle)
    return [(poll[0] + k * (a * c - b * s), poll[1] + k * (a * s + b * c)) for a, b in shape]


def _sheep_leg(dx: float, top: float, wide: float = 0.072) -> Profile:
    """A slim leg `dx` along a beast, from `top` down to the ground, tapering to its foot."""
    return [(dx - wide, top), (dx + wide, top), (dx + wide * 0.7, 0.0), (dx - wide * 0.7, 0.0)]


SHEEP_HEAD: Profile = _smooth(
    [
        (-0.05, 0.07),
        (0.12, 0.07),
        (0.28, 0.01),
        (0.33, -0.06),
        (0.29, -0.12),
        (0.1, -0.12),
        (-0.05, -0.07),
    ],
    2,
)
SHEEP_MUZZLE: Profile = [(0.22, 0.02), (0.335, -0.05), (0.3, -0.115), (0.2, -0.105)]
SHEEP_SHORN: Profile = _smooth(
    [
        (-0.5, 0.74),
        (0.0, 0.78),
        (0.4, 0.76),
        (0.48, 0.6),
        (0.36, 0.48),
        (-0.1, 0.46),
        (-0.48, 0.5),
        (-0.56, 0.62),
    ],
    2,
)


def sheep_beast(
    p: Painter,
    x: float,
    y: float,
    heading: float,
    pose: str,
    rng: random.Random,
    metre: float = BEAST,
    fleece: RGB = FLEECE,
    smit: RGB | None = None,
) -> None:
    """A hill ewe on (x, y), drawn twice her size (BEAST), 1.3 m long: a deep round fleece in
    tufts and curls, lit on her back and shaded under her belly, on slim dark legs, and a dark
    face with her ears out sideways and a knot of wool on her poll; grazing with her muzzle in
    the grass, standing with her head up, lying with her legs folded under her, or, `pose`
    "shorn", slim and pale with her fleece clipped off; `smit` the farm's mark daubed on her
    back. A lamb is the same, `metre` smaller, its head bigger and greyer for its size."""
    b = Pose(x, y, heading, metre)
    lamb = metre < BEAST * 0.8
    shorn = pose == "shorn"
    lying = pose == "lie"
    if lying:
        body = _sheep_woolly(-0.05, 0.3, 0.58, 0.3, rng)
    elif shorn:
        body = SHEEP_SHORN
    elif lamb:
        body = _sheep_woolly(-0.04, 0.64, 0.48, 0.24, rng)
    else:
        body = _sheep_woolly(-0.05, 0.62, 0.6, 0.33, rng)
    _contact(p, b, -0.62, 0.62, 0.34, 0.32)
    wool = SHORN if shorn else fleece
    if not lying:
        for dx in (0.32, -0.4):
            _part(p, b, _sheep_leg(dx, 0.5), shade(FACE, 0.8), y=-0.12)
    low, high = (0.15, 0.5) if lying else (0.46, 0.82)
    under = [(-1.0, low), (1.0, low), (1.0, -0.3), (-1.0, -0.3)]
    deeper = [(-1.0, low + 0.08), (1.0, low + 0.08), (1.0, -0.3), (-1.0, -0.3)]
    sunlit = [(-1.0, 1.3), (1.0, 1.3), (1.0, high), (-1.0, high)]
    curls: list[tuple[Profile, RGB]] = []
    if not shorn:
        for _ in range(9 if lamb else 18):
            cx, cz = rng.uniform(-0.58, 0.48), rng.uniform(low + 0.02, high + 0.1)
            k = rng.choice((1.02, 1.06)) if cz > high - 0.06 else rng.choice((0.86, 0.9, 0.95))
            curls.append((_blot(cx, cz, rng.uniform(0.06, 0.09), 0.05, rng, 6), shade(wool, k)))
    if smit is not None:
        curls.append((_blot(-0.26, high + 0.03, 0.09, 0.055, rng, 6), smit))
    _part(
        p,
        b,
        body,
        shade(wool, 1.07),
        [(curl, shade(tone, 1.06)) for curl, tone in curls[:6]],
        lift=0.17 * metre,
    )
    _part(
        p,
        b,
        body,
        wool,
        curls,
        [(under, SHADE_TONE, 0.14), (deeper, SHADE_TONE, 0.12), (sunlit, LIGHT_TONE, 0.1)],
    )
    if not lying:
        for dx in (0.3, -0.42):
            _part(p, b, _sheep_leg(dx, 0.5), FACE, [(_sheep_leg(dx, 0.08, 0.07), HOOF)], y=0.12)
    if lying:
        poll, angle = (0.52, 0.62), -0.35
    elif pose == "graze":
        poll, angle = (0.54, 0.44), -1.3
    else:
        poll, angle = (0.54, 0.86), -0.45
    k = 1.3 if lamb else 1.18
    neck_top = 0.52 if lying else 0.8
    neck = [
        (0.2, neck_top),
        (poll[0] - 0.02, poll[1] + 0.07),
        (poll[0] + 0.07, poll[1] - 0.1),
        (0.44, neck_top - 0.32),
    ]
    _part(p, b, _smooth(neck, 1), shade(wool, 0.96), [], [(under, SHADE_TONE, 0.1)])
    if not shorn and not lamb:
        _part(p, b, _blot(poll[0] - 0.03, poll[1] + 0.04, 0.08, 0.06, rng, 6), shade(wool, 1.02))
    _sheep_ear(p, b, poll, -1)
    _part(
        p,
        b,
        _sheep_turned(SHEEP_HEAD, poll, angle, k),
        shade(FACE, 1.3) if lamb else FACE,
        [(_sheep_turned(SHEEP_MUZZLE, poll, angle, k), MUZZLE)],
    )
    _sheep_ear(p, b, poll, 1)
    tail = (0.66, 0.46) if not lying else (0.38, 0.22)
    _bar(p, b.at(-0.62, 0, tail[0]), b.at(-0.68, 0, tail[1]), 0.1 * metre, shade(wool, 0.9))


def _sheep_ear(p: Painter, b: Pose, poll: tuple[float, float], side: int) -> None:
    """An ear sticking out sideways and a little down from the poll, far (`side` -1) or near."""
    root = b.at(poll[0] + 0.03, side * 0.06, poll[1])
    tip = b.at(poll[0] - 0.02, side * 0.22, poll[1] - 0.06)
    _bar(p, root, tip, 0.075 * b.metre, shade(FACE, 0.85 if side < 0 else 1.15))


def _sheep_sat_up(p: Painter, x: float, y: float, metre: float = BEAST) -> None:
    """A ewe sat up on her rump to be shorn against the shearer's legs, her belly clipped pale
    and her fleece falling away from her in one piece, her dark face looking out over it."""
    m = metre
    _oval_glaze(p, x - 0.5 * m, y - 0.15 * m, x + 0.6 * m, y + 0.15 * m, CAST, 0.3)
    p.blob(x - 0.36 * m, y - 0.95 * m, x + 0.3 * m, y + 0.05 * m, SHORN)
    p.blob(x - 0.42 * m, y - 0.7 * m, x + 0.1 * m, y + 0.08 * m, FLEECE_GREY)
    p.blob(x - 0.62 * m, y - 0.35 * m, x - 0.05 * m, y + 0.1 * m, shade(FLEECE, 0.96))
    for dx in (0.12, 0.24):
        _bar(p, (x + dx * m, y - 0.3 * m), (x + (dx + 0.12) * m, y - 0.05 * m), 0.07 * m, FACE)
    hx, hy = x - 0.02 * m, y - 1.02 * m
    p.blob(hx - 0.12 * m, hy - 0.12 * m, hx + 0.12 * m, hy + 0.14 * m, FACE)
    p.blob(hx - 0.07 * m, hy + 0.04 * m, hx + 0.07 * m, hy + 0.18 * m, MUZZLE)


# The sheepdog and the people -------------------------------------------------------------------

COLLIE_BLACK: RGB = (34, 32, 34)
COLLIE_WHITE: RGB = (236, 232, 222)
COLLIE_BODY: Profile = _smooth(
    [
        (-0.42, 0.52),
        (-0.1, 0.5),
        (0.22, 0.54),
        (0.36, 0.5),
        (0.36, 0.34),
        (0.18, 0.3),
        (-0.2, 0.32),
        (-0.44, 0.38),
    ],
    2,
)
COLLIE_LOW: Profile = _smooth(
    [
        (-0.42, 0.34),
        (-0.1, 0.36),
        (0.22, 0.4),
        (0.38, 0.36),
        (0.38, 0.18),
        (0.18, 0.14),
        (-0.2, 0.14),
        (-0.46, 0.2),
    ],
    2,
)
COLLIE_RUFF: Profile = _smooth([(0.22, 0.12), (0.38, 0.1), (0.4, -0.08), (0.26, -0.12)], 1)
COLLIE_HEAD: Profile = _smooth(
    [(-0.06, 0.06), (0.08, 0.05), (0.22, -0.04), (0.2, -0.08), (0.02, -0.1), (-0.08, -0.04)], 1
)
COLLIE_BLAZE: Profile = [(0.04, 0.06), (0.24, -0.02), (0.2, -0.1), (0.06, -0.1)]


def _sheep_collie(
    p: Painter, x: float, y: float, heading: float, pose: str, metre: float = BEAST
) -> None:
    """A black-and-white border collie on (x, y), drawn twice its size (BEAST), 0.9 m long:
    crouched low with its head out at the sheep it is holding, or standing; a white ruff,
    blaze, feet and tail tip, and its ears pricked."""
    b = Pose(x, y, heading, metre)
    low = pose == "crouch"
    body = COLLIE_LOW if low else COLLIE_BODY
    _contact(p, b, -0.5, 0.5, 0.18, 0.32)
    knee = 0.26 if low else 0.42

    def legs(side: float, tone: float) -> None:
        for dx in (0.26, -0.36):
            paw = (_sheep_leg(dx, 0.1, 0.05), COLLIE_WHITE)
            _part(p, b, _sheep_leg(dx, knee, 0.04), shade(COLLIE_BLACK, tone), [paw], y=side)

    legs(-0.08, 0.9)
    drop = 0.14 if low else 0.0
    tail = [(-0.42, 0.44 - drop), (-0.6, 0.3 - drop), (-0.66, 0.12 - drop * 0.4)]
    for (ax, az), (bx, bz) in pairwise(tail):
        _bar(p, b.at(ax, 0, az), b.at(bx, 0, bz), 0.09 * metre, COLLIE_BLACK)
    tx, ty = b.at(tail[-1][0], 0, tail[-1][1])
    r = 0.06 * metre
    p.blob(tx - r, ty - r, tx + r, ty + r, COLLIE_WHITE)
    chest, band = (0.3, 0.3) if low else (0.44, 0.46)
    _part(
        p,
        b,
        body,
        COLLIE_BLACK,
        [([(x_, z_ + chest) for x_, z_ in COLLIE_RUFF], COLLIE_WHITE)],
        [([(-1, 0.6), (1, 0.6), (1, band), (-1, band)], LIGHT_TONE, 0.12)],
    )
    legs(0.08, 1.0)
    poll = (0.42, 0.42) if low else (0.4, 0.66)
    _part(
        p,
        b,
        _sheep_turned(COLLIE_HEAD, poll, 0.0, 1.0),
        COLLIE_BLACK,
        [(_sheep_turned(COLLIE_BLAZE, poll, 0.0, 1.0), COLLIE_WHITE)],
    )
    for side in (-1, 1):
        root = b.at(poll[0] - 0.02, side * 0.05, poll[1] + 0.04)
        _bar(p, root, b.at(poll[0] - 0.02, side * 0.05, poll[1] + 0.12), 0.06 * metre, COLLIE_BLACK)


def _sheep_figure(
    p: Painter,
    x: float,
    y: float,
    coat: RGB,
    legs: RGB,
    hat: RGB,
    facing: int,
    lean: float = 0.0,
    crook: bool = False,
) -> None:
    """A countryman on (x, y), half as big again as his true 1.8 m so he shows among the flock:
    breeches, a long coat of `coat` belted at the waist, a red neckerchief and a felt hat of
    `hat`, bent forward `lean` metres at the shoulder, facing right or with `facing` -1 left;
    with a shepherd's crook taller than himself in his hand if `crook`."""
    s, fc = 1.5 * METRE, facing
    _oval_glaze(p, x - 0.35 * s, y - 0.12 * s, x + 0.55 * s, y + 0.12 * s, CAST, 0.3)
    hip, shoulder = (x, y - 0.9 * s), (x + fc * lean * s, y - 1.48 * s)
    for d, k in ((-0.1, 0.8), (0.1, 1.0)):
        foot = (x + fc * d * s, y)
        _bar(p, (hip[0] + fc * d * 0.5 * s, hip[1]), foot, 0.17 * s, shade(legs, k))
        toe, heel = foot[0] + fc * 0.16 * s, foot[0] - fc * 0.08 * s
        p.blob(min(toe, heel), y - 0.07 * s, max(toe, heel), y + 0.03 * s, (34, 28, 26))
    hem = y - 0.55 * s
    body = [
        (hip[0] - 0.24 * s, hem),
        (hip[0] + 0.24 * s, hem),
        (shoulder[0] + 0.2 * s, shoulder[1]),
        (shoulder[0] - 0.2 * s, shoulder[1]),
    ]
    p.polygon(body, coat)
    p.polygon(
        [body[1], body[2], (shoulder[0] + 0.02 * s, shoulder[1]), (hip[0] + 0.02 * s, hem)],
        shade(coat, 0.78),
    )
    _bar(p, (x - 0.22 * s, y - 0.92 * s), (x + 0.22 * s, y - 0.92 * s), 0.06 * s, shade(coat, 0.6))
    if crook:
        hand = (x + fc * 0.42 * s, y - 1.12 * s)
        top = (x + fc * 0.48 * s, y - 2.15 * s)
        _bar(p, (x + fc * 0.52 * s, y + 0.02 * s), top, 0.06 * s, (112, 84, 58))
        hook = [
            (top[0] + fc * 0.12 * s * math.sin(a), top[1] - 0.12 * s * (1 - math.cos(a)))
            for a in [math.pi * k / 6 for k in range(7)]
        ]
        for a, b in pairwise(hook):
            _bar(p, a, b, 0.06 * s, (112, 84, 58))
    else:
        hand = (x + fc * (0.3 + lean) * s, y - (0.95 - lean * 0.6) * s)
    elbow = ((shoulder[0] + hand[0]) / 2 + fc * 0.06 * s, (shoulder[1] + hand[1]) / 2 + 0.05 * s)
    sleeve = shade(coat, 0.92)
    _bar(p, (shoulder[0] + fc * 0.1 * s, shoulder[1] + 0.05 * s), elbow, 0.13 * s, sleeve)
    _bar(p, elbow, hand, 0.12 * s, sleeve)
    p.blob(hand[0] - 0.06 * s, hand[1] - 0.06 * s, hand[0] + 0.06 * s, hand[1] + 0.06 * s, SKIN)
    hx, hy = shoulder[0] + fc * 0.03 * s, shoulder[1] - 0.17 * s
    _bar(
        p,
        (shoulder[0] - 0.12 * s, shoulder[1] + 0.01 * s),
        (shoulder[0] + 0.12 * s, shoulder[1] + 0.01 * s),
        0.08 * s,
        (170, 48, 40),
    )
    p.blob(hx - 0.12 * s, hy - 0.14 * s, hx + 0.12 * s, hy + 0.13 * s, SKIN)
    p.blob(hx - 0.22 * s, hy - 0.12 * s, hx + 0.22 * s, hy - 0.02 * s, hat)
    p.blob(hx - 0.13 * s, hy - 0.24 * s, hx + 0.12 * s, hy - 0.06 * s, shade(hat, 1.1))


# The farm's buildings ------------------------------------------------------------------------


def _sheep_stack(
    p: Painter,
    g: Frame,
    roof: Roof,
    ground: tuple[float, float, float, float],
    top: float,
    rng: random.Random,
) -> None:
    """A fieldstone chimney stack up through the ridge at a gable end on `ground` (u0, u1, v0,
    v1) to `top`, its foot cut by the roof, under a slate cap with two slim clay pots."""
    u0, u1, v0, v1 = ground
    lit = [g.at(u0, v0, top), g.at(u1, v0, top)]
    lit += [g.at(u, v0, roof.height(u, v0)) for u in (u1, u0)]
    p.polygon(lit, FIELDSTONE)
    side = [g.at(u1, v0, top), g.at(u1, v1, top)]
    side += [g.at(u1, v, roof.height(u1, v)) for v in (v1, (v0 + v1) / 2, v0)]
    p.polygon(side, shade(FIELDSTONE, SHADED))
    z = top - 0.12
    while z > roof.height(u0, v0) + 0.1:
        _bar(p, g.at(u0, v0, z), g.at(u1, v0, z), 0.04 * M, shade(FIELDSTONE, 0.72))
        _bar(p, g.at(u1, v0, z), g.at(u1, v1, z), 0.04 * M, shade(FIELDSTONE, 0.6))
        z -= rng.uniform(0.25, 0.35)
    _hall(
        p,
        g,
        (u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1),
        top,
        top + 0.14,
        shade(SLATE, 1.1),
        shade(SLATE, 1.3),
    )
    for k in range(2):
        cx, cy = g.at((u0 + u1) / 2, v0 + (v1 - v0) * (k + 0.5) / 2, top + 0.14)
        _turned(
            p,
            cx,
            cy,
            [(0, 0.12 * M), (0.36 * M, 0.1 * M), (0.42 * M, 0.12 * M)],
            (150, 84, 58),
            (44, 36, 34),
        )


def _sheep_farmhouse(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The farmhouse 13 by 6.2 m: two low storeys of grey fieldstone with dressed quoins and
    window surrounds, white sash windows, a roof of blue slate grown over with lichen, a chimney
    stack at each gable, a stone porch with its own little slate roof over a green boarded
    door, geraniums in pots either side of it and a bench by the wall."""
    long, deep, high, rise = 13.0, 6.2, 5.0, 3.5
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, FIELDSTONE)
    for face, width in ((lit, long), (side, deep)):
        _rubble(p, Wall(face, width, high), 0, high, rng)
        _quoins(p, face, width, 0, high, DRESSED)
    for s in (1.5, 3.6, 9.4, 11.5):
        _casement(
            p,
            lit,
            s,
            0.9,
            2.1,
            0.95,
            FIELDSTONE,
            SASH,
            bars="sash",
            surround=DRESSED,
            curtain=CURTAIN,
        )
    for s in (1.5, 3.6, 6.5, 9.4, 11.5):
        _casement(p, lit, s, 3.0, 4.15, 0.9, FIELDSTONE, SASH, bars="sash", surround=DRESSED)
    for z0, z1 in ((0.9, 2.1), (3.0, 4.15)):
        _casement(p, side, deep / 2, z0, z1, 0.95, FIELDSTONE, SASH, bars="sash", surround=DRESSED)
    for face, width in ((lit, long), (side, deep)):
        p.glaze(
            [face.at(0, 0), face.at(width, 0), face.at(width, 0.4), face.at(0, 0.4)],
            WALL_MOSS,
            0.3,
        )

    def gable(wall: Wall) -> None:
        _rubble(p, wall, high, wall.apex or high, rng)
        _casement(p, side, deep / 2, high + 0.5, high + 1.35, 0.6, FIELDSTONE, SASH, bars="cross")

    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        SLATE,
        "slate",
        FIELDSTONE,
        rng,
        eave=0.3,
        verge=0.25,
        dress_gable=gable,
        board=shade(SLATE, 0.8),
    )
    _moss(p, g, roof, rng, 30)
    for u0 in (0.25, long - 1.05):
        _sheep_stack(
            p, g, roof, (u0, u0 + 0.8, deep / 2 - 0.5, deep / 2 + 0.5), high + rise + 1.1, rng
        )
    _sheep_porch(p, g, 5.4, rng)
    for s, flower in ((4.85, (206, 52, 60)), (8.0, (226, 132, 182))):
        x, y = lit.at(s, 0, 0.6)
        _turned(p, x, y, [(0, 0.22 * M), (0.4 * M, 0.28 * M)], (176, 98, 64), (70, 56, 40))
        for _ in range(5):
            dx, dy = rng.uniform(-0.25, 0.25) * M, rng.uniform(-0.75, -0.4) * M
            cx, cy = x + dx, y + dy
            p.blob(cx - 0.12 * M, cy - 0.1 * M, cx + 0.12 * M, cy + 0.1 * M, (60, 106, 48))
            p.blob(cx - 0.07 * M, cy - 0.12 * M, cx + 0.07 * M, cy + 0.02 * M, flower)
    for z, o in ((0.45, 0.35), (0.85, 0.08)):
        _rod(p, lit, (9.9, z), (11.5, z), 0.08, (126, 96, 66), o)
    for t in (10.05, 11.35):
        _bar(p, lit.at(t, 0, 0.5), lit.at(t, 0.45, 0.5), 0.07 * M, (96, 72, 50))


def _sheep_porch(p: Painter, g: Frame, s: float, rng: random.Random) -> None:
    """A stone porch 2.2 m wide jutting 1.5 m from the house's lit wall at `s` along it, its
    gable to the front under a slate roof, a green boarded door in it."""
    wide, out, high = 2.2, 1.5, 2.5
    pg = g.moved(s, -out)
    lit, side = _hall(p, pg, (0, wide, 0, out), 0, high, FIELDSTONE)
    _rubble(p, Wall(lit, wide, high), 0, high, rng)
    _rubble(p, Wall(side, out, high), 0, high, rng)
    _door(p, lit, wide / 2, 1.0, 0.0, 2.0, FIELDSTONE, GREEN_DOOR, DRESSED, planks=True)
    _front_gabled(
        p,
        pg,
        wide,
        out + 0.1,
        high,
        1.2,
        SLATE,
        "slate",
        FIELDSTONE,
        rng,
        0.2,
        0.2,
        shade(SLATE, 0.6),
    )


def _sheep_thatch(p: Painter, g: Frame, slope: Slope, colour: RGB, rng: random.Random) -> None:
    """Thatch over a plane of roof: straw combed down its fall in streaks of lighter and darker
    gold, weathered grey in patches low down, and a thick rounded edge along its eave."""
    a = 0.05
    while a < slope.length - 0.05:
        reach = slope.reach(a)
        b0 = rng.uniform(0.0, 0.3) * reach
        b1 = min(reach, b0 + rng.uniform(0.8, 2.2))
        tone = shade(colour, rng.uniform(0.86, 1.12))
        _bar(p, g.spot(slope.spot(a, b0)), g.spot(slope.spot(a, b1)), 0.07 * M, tone)
        a += rng.uniform(0.08, 0.16)
    for _ in range(int(slope.length * 0.8)):
        x, y = g.spot(slope.spot(rng.uniform(0.3, slope.length - 0.3), rng.uniform(0, 1.0)))
        r = rng.uniform(0.3, 0.6) * M
        _oval_glaze(p, x - r, y - r * 0.5, x + r, y + r * 0.5, (128, 120, 100), 0.2)
    for b, wide, k in ((0.06, 0.3, 0.7), (0.2, 0.1, 1.08)):
        ends = g.spot(slope.spot(0, b)), g.spot(slope.spot(slope.length, b))
        _bar(p, *ends, wide * M, shade(colour, k))


def _sheep_thatch_ridge(p: Painter, g: Frame, slope: Slope, colour: RGB) -> None:
    """A block-cut ridge of thatch along the top of a plane, its lower edge cut in points and
    pinned down with hazel spars and liggers."""
    reach, band = slope.reach(slope.length / 2), 0.75
    a0, a1 = 0.1, slope.length - 0.1

    def at(a: float, b: float) -> Point:
        return g.spot(slope.spot(a, b))

    p.polygon(
        [at(a0, reach), at(a1, reach), at(a1, reach - band), at(a0, reach - band)],
        shade(colour, 0.92),
    )
    a = a0
    while a < a1 - 0.3:
        mid = a + 0.3
        p.polygon(
            [at(a, reach - band), at(mid, reach - band - 0.28), at(a + 0.6, reach - band)],
            shade(colour, 0.92),
        )
        _bar(p, at(mid, reach - band - 0.15), at(mid, reach - band + 0.12), 0.05 * M, HAZEL)
        a += 0.6
    for b in (reach - 0.35, reach - 0.6):
        _bar(p, at(a0, b), at(a1, b), 0.05 * M, shade(HAZEL, 1.05))
    _bar(p, at(a0, reach - 0.05), at(a1, reach - 0.05), 0.2 * M, shade(colour, 1.1))


def _sheep_long_roof(
    p: Painter,
    g: Frame,
    long: float,
    deep: float,
    high: float,
    rise: float,
    rng: random.Random,
    dress: Callable[[Wall], None],
    eave: float = 0.5,
    verge: float = 0.4,
) -> None:
    """A deep roof of thatch over a block `long` by `deep` with walls `high`, its ridge `rise`
    over them along the lit wall and its gable on the shaded wall, of fieldstone dressed by
    `dress(wall)`: straw combed down its fall, a block-cut ridge and thick rounded eaves and
    verges."""
    k = rise / (deep / 2)
    ze, zt = high - eave * k, high + rise
    run, reach = long + 2 * verge, deep / 2 + eave
    top = ((0, reach), (run, reach))
    front = Slope((-verge, -eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((long + verge, deep + eave, ze), (-1, 0), (0, -1), k, run, top)
    end = Face(g, long, 0, False)
    _roof_plane(p, g, back, shade(THATCH, 0.62), "thatch", rng)
    p.polygon(
        [end.at(0, high - 0.05), end.at(deep, high - 0.05), end.at(deep / 2, zt)],
        end.tone(FIELDSTONE),
    )
    gable = Wall(end, deep, high, zt)
    dress(gable)
    _verge_shadow(p, gable)
    _strip(p, g, back, 0, verge, shade(THATCH, 0.62))
    _roof_plane(p, g, front, THATCH, "thatch", rng)
    _sheep_thatch(p, g, front, THATCH, rng)
    _sheep_thatch_ridge(p, g, front, THATCH)
    edge = [
        (long + verge, -eave, ze),
        (long + verge, deep / 2, zt),
        (long + verge, deep + eave, ze),
    ]
    for (u0, v0, z0), (u1, v1, z1) in pairwise(edge):
        _bar(p, g.at(u0, v0, z0), g.at(u1, v1, z1), 0.36 * M, shade(THATCH, 0.62))
        _bar(
            p,
            g.at(u0 - 0.1, v0, z0 + 0.1),
            g.at(u1 - 0.1, v1, z1 + 0.1),
            0.14 * M,
            shade(THATCH, 0.86),
        )


def _sheep_barn_leaf(p: Painter, face: Face, s0: float, s1: float, tall: float) -> None:
    """A leaf of a boarded barn door from `s0` to `s1` along a wall, braced with a Z of
    ledges."""
    _pane(p, face, s0 + 0.04, s1 - 0.04, 0.03, tall, BARN_DOOR)
    s = s0 + 0.24
    while s < s1 - 0.1:
        _rod(p, face, (s, 0.06), (s, tall - 0.04), 0.03, shade(BARN_DOOR, 0.76))
        s += 0.28
    for z in (0.5, tall - 0.5):
        _rod(p, face, (s0 + 0.1, z), (s1 - 0.1, z), 0.12, LEDGE)
    _rod(p, face, (s0 + 0.14, 0.55), (s1 - 0.14, tall - 0.55), 0.1, LEDGE)


def _sheep_woolpack(
    p: Painter, f: Frame, u: float, v: float, z: float = 0.0, tall: float = 1.5
) -> None:
    """A woolpack standing on (u, v): a bale of hessian a metre square and 1.5 m high packed
    hard with fleeces so its sides bulge, sewn up along its top with its corners tied in ears,
    the farm's name stencilled on it in blue."""
    g = f.moved(u - 0.5, v - 0.5)
    if z <= 0:
        _cast(p, g, (0, 1, 0, 1), tall * 0.8)
    lit, side = _hall(p, g, (0, 1, 0, 1), z, z + tall - 0.1, HESSIAN, None)
    for face in (lit, side):
        for s0, s1 in ((0.0, 0.12), (0.88, 1.0)):
            _pane(p, face, s0, s1, z + 0.1, z + tall - 0.2, HESSIAN, 0.04, 0.9)
        _pane(p, face, 0.2, 0.8, z + 0.25, z + tall - 0.35, HESSIAN, 0.06, 1.04)
        _rod(p, face, (0.0, z + 0.04), (1.0, z + 0.04), 0.06, shade(HESSIAN, 0.72))
    _pane(p, lit, 0.2, 0.78, z + 0.7, z + 0.82, STENCIL, 0.07)
    _pane(p, lit, 0.28, 0.7, z + 0.5, z + 0.58, STENCIL, 0.07, 0.9)
    top, a = z + tall - 0.1, g.at
    p.polygon([a(0, 0, top), a(1, 0, top), a(1, 1, top), a(0, 1, top)], shade(HESSIAN, 1.1))
    x, y = a(0.5, 0.5, top + 0.06)
    p.blob(x - 0.55 * M, y - 0.24 * M, x + 0.55 * M, y + 0.2 * M, shade(HESSIAN, 1.14))
    _bar(p, a(0.1, 0.5, top + 0.1), a(0.9, 0.5, top + 0.1), 0.04 * M, shade(HESSIAN, 0.8))
    for cu, cv in ((0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)):
        ex, ey = a(cu, cv, top + 0.02)
        k = 0.92 if cu > 0.5 else 1.06
        p.blob(ex - 0.12 * M, ey - 0.2 * M, ex + 0.12 * M, ey + 0.04 * M, shade(HESSIAN, k))


def _sheep_wool_barn(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The wool barn 12.5 by 7.5 m: walls of fieldstone with dressed quoins, great boarded cart
    doors to the yard, one leaf open on woolpacks stacked in the dark, slits for air along its
    side, the taking-in door to the wool loft high in its gable with a hoist beam over it and a
    woolpack swinging up on its rope, an owl hole under the apex, and a deep roof of golden
    thatch."""
    long, deep, high, rise = 12.5, 7.5, 5.2, 4.4
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, FIELDSTONE)
    for face, width in ((lit, long), (side, deep)):
        _rubble(p, Wall(face, width, high), 0, high, rng)
        _quoins(p, face, width, 0, high, DRESSED)
        p.glaze(
            [face.at(0, 0), face.at(width, 0), face.at(width, 0.4), face.at(0, 0.4)],
            WALL_MOSS,
            0.3,
        )
    door0, door1 = 4.6, 8.0
    middle = (door0 + door1) / 2
    _pane(p, lit, door0 - 0.18, door1 + 0.18, 0, 3.6, DRESSED)
    _pane(p, lit, door0, door1, 0, 3.4, DARK)
    _sheep_barn_leaf(p, lit, door0, middle, 3.35)
    _pane(p, lit, middle + 0.3, door1 - 0.3, 0.02, 1.2, shade(HESSIAN, 0.5))
    _pane(p, lit, middle + 0.5, door1 - 0.5, 1.2, 2.2, shade(HESSIAN, 0.42))
    for s in (1.4, 3.0, 9.6, 11.2):
        _pane(p, lit, s - 0.08, s + 0.08, 2.0, 3.5, DARK)
        _pane(p, lit, s - 0.25, s + 0.25, 3.5, 3.65, DRESSED)
    _pane(p, side, 2.2, 3.2, 0.0, 2.2, DRESSED)
    _pane(p, side, 2.3, 3.1, 0.0, 2.1, shade(BARN_DOOR, 0.85))
    for s in (2.45, 2.65, 2.85):
        _rod(p, side, (s, 0.05), (s, 2.05), 0.03, shade(BARN_DOOR, 0.68))

    def gable(wall: Wall) -> None:
        _rubble(p, wall, high, wall.apex or high, rng)
        _pane(p, side, 2.9, 4.6, 4.1, 6.3, DRESSED)
        _pane(p, side, 3.05, 4.45, 4.1, 6.15, DARK)
        _pane(p, side, 3.08, 3.7, 4.15, 6.1, BARN_DOOR)
        _pane(p, side, 2.9, 4.6, 4.02, 4.14, shade(DRESSED, 1.05))
        p.polygon([side.at(3.55, 7.7), side.at(3.95, 7.7), side.at(3.75, 8.1)], DARK)

    _sheep_long_roof(p, g, long, deep, high, rise, rng, gable)
    beam, s = 6.9, deep / 2
    _bar(p, side.at(s, beam, 0), side.at(s, beam, 1.7), 0.26 * M, (100, 74, 50))
    _bar(p, side.at(s, beam + 0.1, 0), side.at(s, beam + 0.1, 1.7), 0.1 * M, (140, 108, 76))
    pack = side.ground(s, 1.5)
    _bar(p, side.at(s, beam - 0.1, 1.5), g.at(*pack, 5.3), 0.05 * M, (196, 182, 150))
    _sheep_woolpack(p, g, *pack, 3.85, 1.4)


def _sheep_shearing_shed(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The shearing shed 8 by 5 m, open to the yard between stone pillars under a lean-to of
    slate on an oak beam: in its shade fleeces rolled on the slatted wool table and heaped on
    the floor."""
    long, deep, front, back = 8.0, 5.0, 2.6, 3.9
    g = f.moved(u, v)
    a = g.at
    _cast(p, g, (0, long, 0, deep), back * 0.8)
    p.polygon(
        [a(0, deep, 0), a(long, deep, 0), a(long, deep, back), a(0, deep, back)], (58, 52, 48)
    )
    p.polygon([a(0, 0, 0), a(0, deep, 0), a(0, deep, back), a(0, 0, front)], (46, 42, 40))
    p.polygon([a(0, 0, 0), a(long, 0, 0), a(long, deep, 0), a(0, deep, 0)], (92, 80, 64))
    for k in range(5):
        x, y = a(0.8 + 0.62 * k, 1.5 + 0.25 * (k % 2))
        _turned(
            p,
            x,
            y,
            [(0, 0.5 * M), (0.3 * M, 0.44 * M), (0.48 * M, 0.2 * M)],
            shade(FLEECE_GREY, 0.84 + 0.04 * (k % 3)),
        )
    _hall(p, g, (4.6, 6.6, 0.7, 1.7), 0.75, 0.85, PLANK, shade(PLANK, 1.2))
    for t in (4.7, 6.5):
        _bar(p, a(t, 0.8, 0), a(t, 0.8, 0.78), 0.08 * M, shade(PLANK, 0.76))
    for k, t in enumerate((5.0, 5.75)):
        x, y = a(t, 1.2, 0.85)
        p.blob(
            x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.08 * M, shade(FLEECE, 0.88 + 0.06 * k)
        )
        p.blob(x - 0.32 * M, y - 0.46 * M, x + 0.24 * M, y - 0.06 * M, FLEECE)
    p.polygon(
        [a(long, 0, 0), a(long, deep, 0), a(long, deep, back), a(long, 0, front)],
        shade(FIELDSTONE, SHADED),
    )
    _rubble(p, Wall(Face(g, long, 0, False), deep, front), 0, front, rng)
    for s in (0.0, 3.8, 7.55):
        _hall(p, g, (s, s + 0.45, -0.1, 0.35), 0, front, shade(FIELDSTONE, 1.04))
        _rubble(p, Wall(Face(g, s, -0.1, True), 0.45, front), 0, front, rng)
    _rod(p, Face(g, 0, -0.12, True), (0, front - 0.05), (long + 0.4, front - 0.05), 0.26, LEDGE)
    k, eave, run = (back - front) / deep, 0.4, long + 0.6
    slope = Slope(
        (-0.3, -eave, front - eave * k),
        (1, 0),
        (0, 1),
        k,
        run,
        ((0, deep + 2 * eave), (run, deep + 2 * eave)),
    )
    _roof_plane(p, g, slope, SLATE, "slate", rng)
    _band(p, g, [slope.spot(0, 0), slope.spot(run, 0)], 0.14, shade(SLATE, 0.62))
    _band(p, g, [slope.spot(run, 0), slope.spot(run, deep + 2 * eave)], 0.14, shade(SLATE, 0.5))
    for _ in range(14):
        x, y = g.spot(slope.spot(rng.uniform(0.3, run - 0.3), rng.uniform(0, 1.6)))
        r = rng.uniform(0.2, 0.4) * M
        _oval_glaze(p, x - r * 1.6, y - r * 0.6, x + r * 1.6, y + r * 0.6, (122, 126, 100), 0.22)


def _sheep_shearing(p: Painter, f: Frame, u: float, v: float) -> None:
    """Clipping out in the yard: a board of planks laid on the ground, the shearer in his white
    shirt bent over a ewe sat up on her rump, her fleece falling away from her in one piece, and
    the fleeces clipped so far rolled up beside them."""
    g = f.moved(u, v)
    _hall(p, g, (0, 2.8, 0, 2.4), 0, 0.12, PLANK, shade(PLANK, 1.3))
    for t in (0.6, 1.2, 1.8):
        _bar(p, g.at(0.05, t, 0.12), g.at(2.75, t, 0.12), 0.03 * M, shade(PLANK, 0.95))
    for k, (fu, fv) in enumerate(((0.4, 2.0), (0.9, 2.1))):
        x, y = g.at(fu, fv, 0.12)
        p.blob(
            x - 0.4 * M, y - 0.5 * M, x + 0.4 * M, y + 0.05 * M, shade(FLEECE_GREY, 0.9 + 0.06 * k)
        )
        p.blob(x - 0.3 * M, y - 0.52 * M, x + 0.22 * M, y - 0.1 * M, FLEECE)
    x, y = g.at(1.2, 0.9, 0.12)
    p.blob(x - 0.9 * M, y - 0.3 * M, x + 0.5 * M, y + 0.25 * M, shade(FLEECE, 0.94))
    _sheep_sat_up(p, *g.at(1.1, 1.0, 0.12))
    _sheep_figure(p, *g.at(2.0, 1.5, 0.12), (236, 232, 222), (78, 70, 64), (90, 74, 58), -1, 0.5)


def _sheep_hurdles(p: Painter, f: Frame, a: Ground, b: Ground) -> None:
    """A run of wattle hurdles from `a` to `b`: hazel rods woven between stakes a metre high,
    each hurdle 1.8 m long."""
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    tone = 1.0 if abs(b[0] - a[0]) >= abs(b[1] - a[1]) else SHADED

    def at(t: float, z: float) -> Point:
        return f.at(a[0] + (b[0] - a[0]) * t / long, a[1] + (b[1] - a[1]) * t / long, z)

    p.polygon([at(0, 0.05), at(long, 0.05), at(long, 1.0), at(0, 1.0)], shade(HAZEL, 0.62 * tone))
    for k, z in enumerate((0.15, 0.3, 0.45, 0.6, 0.75, 0.9)):
        _bar(p, at(0, z), at(long, z), 0.1 * M, shade(HAZEL, tone * (1.12 if k % 2 else 1.0)))
    t = 0.0
    while t <= long + 0.01:
        _bar(p, at(t, 0), at(t, 1.12), 0.09 * M, shade(HAZEL, 0.8 * tone))
        t += 1.8


def _sheep_trough(p: Painter, f: Frame, u: float, v: float) -> None:
    """A trough hewn from one long stone, full of water from the spring that runs into it by an
    iron pipe, drawn half as big again as it stands so it shows among the flock."""
    long, deep, high = 3.0, 1.1, 0.8
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, deep), high)
    lit, _ = _hall(
        p, g, (0, long, 0, deep), 0, high, shade(WALL_STONE, 1.02), shade(WALL_STONE, 1.1)
    )
    rim = 0.18
    p.polygon(
        [
            g.at(rim, rim, high),
            g.at(long - rim, rim, high),
            g.at(long - rim, deep - rim, high),
            g.at(rim, deep - rim, high),
        ],
        WATER,
    )
    x, y = g.at(0.7, 0.45, high)
    p.blob(x, y - 0.1 * M, x + 1.2 * M, y + 0.1 * M, shade(WATER, 1.4))
    _bar(
        p,
        g.at(long - 0.3, deep / 2, high + 0.25),
        g.at(long + 0.4, deep / 2, high + 0.25),
        0.08 * M,
        (60, 58, 56),
    )
    p.glaze([lit.at(0, 0), lit.at(long, 0), lit.at(long, 0.25), lit.at(0, 0.25)], WALL_MOSS, 0.4)


def _sheep_cart(p: Painter, f: Frame, u: float, v: float) -> None:
    """A two-wheeled farm cart painted blue with red wheels, its shafts let down to the ground,
    loaded with three woolpacks for the wool merchant."""
    g = f.moved(u, v)
    long, wide, bed = 3.2, 1.8, 1.05
    a = g.at
    for t in (0.35, 1.45):
        _bar(p, a(long, t, bed - 0.07), a(long + 2.6, t, 0.25), 0.12 * M, shade(CART_BLUE, 0.8))
    _hall(p, g, (0, long, 0, wide), bed, bed + 0.12, shade(CART_BLUE, 0.7), (150, 120, 84))
    for pu, pv in ((0.8, 0.95), (1.75, 0.6), (2.6, 1.05)):
        _sheep_woolpack(p, g, pu, pv, bed + 0.12, 1.35)
    _hall(p, g, (0, long, -0.05, 0.05), bed, bed + 0.7, CART_BLUE, shade(CART_BLUE, 1.2))
    for z in (bed + 0.25, bed + 0.5):
        _rod(p, Face(g, 0, -0.05, True), (0.1, z), (long - 0.1, z), 0.04, shade(CART_BLUE, 0.7))
    wheel = Face(g, long / 2, -0.15, True)
    _disc(p, wheel, 0, 0.75, 0.75, (60, 44, 36))
    _disc(p, wheel, 0, 0.75, 0.66, CART_RED)
    _disc(p, wheel, 0, 0.75, 0.52, (54, 46, 40))
    for k in range(6):
        c, s = 0.55 * math.cos(math.pi * k / 6), 0.55 * math.sin(math.pi * k / 6)
        _rod(p, wheel, (-c, 0.75 - s), (c, 0.75 + s), 0.06, CART_RED)
    _disc(p, wheel, 0, 0.75, 0.13, shade(CART_RED, 0.7))


# The farm ----------------------------------------------------------------------------------------


def sheep_farm() -> Sprite:
    """A hill sheep farm sitting in the green hills, filling its cell: turf nibbled short with stones
    and heather in it (pastures.hillside) inside the game's fence, parted by dry-stone walls of grey fieldstone that wander across it the ways
    of the cell's edges into irregular fields and run on into the same wall the game builds round
    it (fences, scenery.fence_style), with a fold built against two of them, field gates of oak
    hung on oak posts, and rank grass and gorse along their feet; the grass trodden to mud at
    the gates and round the stone trough, the yard trodden bare and the ruts of a cart track
    running in from the gate in the wall round it through the fields to the yard. At
    its back the farmstead in a row: the long fieldstone farmhouse under blue slate, the open
    shearing shed with ewes penned in hurdles before it and a shearer clipping one out on a
    board in the yard, and the thatched wool barn, woolpacks stacked by its cart doors and
    loaded on a blue cart, one swinging up on its hoist to the loft. Over the fields the flock
    of white ewes with dark faces and legs, drawn twice their size (BEAST), grazing, standing
    and lying out in loose bunches with their lambs, the shorn ones slim and pale in the yard,
    and the shepherd with his crook and his collie bringing a bunch of them in to the gate."""
    rng = random.Random(5)
    p = Painter(84, 82, (42, 54))
    f = _holding(42.0, 42.0)
    stone = random.Random(6)
    half, top = SHEEP_HALF, SHEEP_TOP

    def edge(x: float) -> float:
        """How low on the screen the lower edges of the farm's land run at `x`."""
        return top - abs(x) * top / 2 / half

    def wall(points: list[Point], wander: float = 0.0, high: float = 1.3) -> SheepWall:
        return SheepWall(_sheep_course(f, points, stone, wander), stone, high=high)

    yard_a = wall([_sheep_to_fence((-6.6, -4.81), (-26.35, -10.52)), (-6.6, -4.81)], 0.25)
    yard_b = wall([(-3.5, -3.91), (6.0, -1.17)], 0.25)
    yard_c = wall(
        [(9.1, -0.27), (11.8, 0.51), (11.8, 5.0), _sheep_to_fence((11.8, 5.0), (27.0, edge(27.0)))],
        0.25,
    )
    split_a = wall([(1.0, -2.61), (-6.3, -0.5)], 0.25)
    split_b = wall(
        [
            (-9.4, 0.4),
            (-11.5, 1.0),
            (-11.5, 3.41),
            (-20.0, 5.87),
            _sheep_to_fence((-20.0, 5.87), (-20.0, edge(-20.0))),
        ],
        0.25,
    )
    cross_a = wall([(-11.5, 1.0), (-4.9, 2.9)], 0.25)
    cross_b = wall(
        [(-1.8, 3.8), (1.0, 4.61), (1.0, 8.0), _sheep_to_fence((1.0, 8.0), (16.4, edge(16.4)))],
        0.25,
    )
    fold_at = (3.25, 7.0)
    fold_a = wall([(1.0, 4.61), (5.5, 5.91), (5.5, 6.75)], 0.1)
    fold_b = wall([(5.5, 8.45), (5.5, 9.3)], 0.1)
    walls = [yard_a, yard_b, yard_c, split_a, split_b, cross_a, cross_b, fold_a, fold_b]
    stead = Frame(*f.at(13.71, 33.17), RIGHT_WING)

    def depth(g: Frame, u: float, v: float) -> float:
        """How near the viewer the ground (u, v) of `g` stands, in the measure of `f` (u - v)."""
        return (g.at(u, v)[1] - f.y) * 2 / M

    def on_stead(x: float, y: float) -> Point:
        """Where the ground drawn at (x, y) before the farmstead its row lies on its row."""
        a, b = (x - f.x) / M, (y - f.y) * 2 / M
        return stead.at((a + b) / 2 - 17.0, (a - b) / 2 - 35.4)

    gates = (
        ((yard_a.at(yard_a.line[-1][2]), yard_b.at(0.0)), 0.0),
        ((yard_b.at(yard_b.line[-1][2]), yard_c.at(0.0)), 0.0),
        ((split_a.at(split_a.line[-1][2]), split_b.at(0.0)), 1.0),
        ((cross_a.at(cross_a.line[-1][2]), cross_b.at(0.0)), -1.25),
        ((fold_a.at(fold_a.line[-1][2]), fold_b.at(0.0)), 0.0),
    )

    trodden = random.Random(7)
    gate_in = (-FENCE_HEX / 2, FENCE_HEX * math.tan(math.pi / 6) * 3 / 4)
    track = [
        gate_in,
        (-12.0, 9.5),
        (-6.5, 5.6),
        (-3.35, 3.35),
        (1.5, 1.3),
        (7.55, -0.72),
        (9.0, -2.6),
    ]
    for k, off in enumerate((-0.55, 0.55)):
        _sheep_worn(p, _sheep_strip(f, track, 0.9, off), "earth", 0.9, 20 + k, 0.4)
    worn = [(x * SCALE, y * SCALE / TILT, 0.75) for x, y in track]
    muddy = [(gate_in[0] * SCALE, gate_in[1] * SCALE / TILT, 1.0)]
    for (hinge, latch), _ in gates:
        x, y = f.at((hinge[0] + latch[0]) / 2, (hinge[1] + latch[1]) / 2)
        muddy.append((x * SCALE, y * SCALE / TILT, 1.2))
    lay(
        p,
        [
            on_stead(-5.8, -11.6),
            on_stead(5.0, -6.8),
            on_stead(12.6, -2.8),
            on_stead(22.4, 2.4),
            on_stead(25.0, 5.8),
            (20.6, 7.8),
            (13.6, 6.4),
            (12.6, 4.4),
            (12.2, 1.2),
            (4.0, -1.0),
            (-2.0, -2.8),
            (-8.0, -4.6),
        ],
        "earth",
        seed=24,
    )
    for k, (x, y, r) in enumerate(
        ((*on_stead(-0.8, -8.2), 1.4), (13.6, 2.8, 1.8), (*on_stead(5.2, -5.6), 1.8))
    ):
        _sheep_worn(p, _sheep_patch(f, x, y, r, trodden), "mud", 0.85, 30 + k, 0.6)
    for k, ((hinge, latch), _) in enumerate(gates, 1):
        x, y = f.at((hinge[0] + latch[0]) / 2, (hinge[1] + latch[1]) / 2)
        _sheep_worn(p, _sheep_patch(f, x, y, 2.2, trodden), "mud", 0.8, 40 + k, 0.7)
    _sheep_worn(p, _sheep_patch(f, -10.4, -3.6, 2.6, trodden), "mud", 0.85, 50, 0.8)
    _sheep_worn(p, _sheep_patch(f, *fold_at, 2.4, trodden), "earth", 0.6, 51, 0.8)
    _sheep_worn(
        p, _sheep_patch(f, gate_in[0] + 0.8, gate_in[1] - 1.2, 2.0, trodden), "mud", 0.8, 52, 0.7
    )
    for each in walls:
        each.cast(p, f)
    _sheep_farmhouse(p, stead, -15.0, -1.0, rng)
    _sheep_shearing_shed(p, stead, 0.0, 0.0, rng)
    _sheep_wool_barn(p, stead, 9.8, -2.4, rng)

    things: list[Item] = []
    for each in walls:
        things += each.items(p, f)
    for gate, swing in gates:
        (u0, v0), (u1, v1) = gate
        things.append(((u0 + u1 - v0 - v1) / 2, lambda g=gate, s=swing: _sheep_gate(p, f, *g, s)))
    fleeces = (FLEECE, FLEECE, FLEECE, FLEECE_GREY, FLEECE_CREAM)

    def ewe(
        u: float,
        v: float,
        pose: str,
        look: float | None = None,
        metre: float = 0.0,
        g: Frame = f,
    ) -> None:
        if look is None:
            look = rng.uniform(-0.6, 0.6) + (math.pi if rng.random() < 0.5 else 0.0)
        size = metre or BEAST * rng.uniform(0.94, 1.04)
        grown = size >= BEAST * 0.8
        fleece = rng.choice(fleeces) if grown else FLEECE
        smit = SMIT if rng.random() < 0.25 and grown and pose != "shorn" else None
        things.append(
            (
                depth(g, u, v),
                lambda: sheep_beast(p, *g.at(u, v), look, pose, rng, size, fleece, smit),
            )
        )

    def lamb(u: float, v: float, look: float, pose: str = "stand") -> None:
        ewe(u, v, pose, look, BEAST * 0.62)

    for u, v, pose in (
        (4.0, 4.0, "graze"),
        (6.6, 2.6, "graze"),
        (10.2, 5.4, "stand"),
        (3.4, 9.2, "lie"),
        (5.6, 10.8, "lie"),
        (11.2, 12.6, "graze"),
        (13.6, 8.8, "graze"),
        (3.0, 15.6, "graze"),
        (12.4, 17.0, "lie"),
        (13.2, 3.2, "graze"),
    ):
        ewe(u, v, pose)
    lamb(5.4, 4.1, 0.2)
    lamb(4.2, 17.2, math.pi - 0.3, "lie")
    lamb(12.2, 11.2, 0.1)
    lamb(9.0, 6.0, math.pi + 0.2)
    things.append((10.4 - 19.6, lambda: _sheep_trough(p, f, 7.4, 19.6)))
    for u, v, look in ((8.0, 18.0, -0.55), (10.0, 18.2, -0.5)):
        ewe(u, v, "graze", look)
    for u, v, pose in (
        (20.6, 8.4, "stand"),
        (22.2, 10.0, "stand"),
        (23.6, 8.0, "graze"),
        (21.4, 6.2, "stand"),
        (24.6, 10.2, "stand"),
    ):
        ewe(u, v, pose, -0.45 + rng.uniform(-0.25, 0.25))
    lamb(23.0, 6.6, -0.4)
    things.append((24.4 - 3.4, lambda: _sheep_collie(p, *f.at(24.4, 3.4), -0.4, "crouch")))
    shepherd = ((98, 86, 62), (84, 72, 58), (64, 54, 44))
    things.append(
        (29.4 - 2.6, lambda: _sheep_figure(p, *f.at(29.4, 2.6), *shepherd, -1, crook=True))
    )
    for u, v, pose in (
        (34.0, 4.0, "graze"),
        (37.8, 7.2, "lie"),
        (32.6, 8.4, "graze"),
        (18.6, 2.2, "graze"),
        (39.0, 3.0, "graze"),
        (28.6, 8.2, "lie"),
    ):
        ewe(u, v, pose)
    lamb(38.4, 4.6, math.pi - 0.2)
    lamb(30.0, 9.6, 0.3, "lie")
    for u, v, pose in (
        (18.8, 17.2, "graze"),
        (21.8, 19.6, "lie"),
        (25.0, 16.6, "graze"),
        (28.0, 19.0, "graze"),
        (39.0, 15.6, "graze"),
        (40.0, 19.8, "stand"),
        (32.2, 18.9, "lie"),
    ):
        ewe(u, v, pose)
    lamb(27.0, 20.2, 0.0)
    lamb(26.2, 18.2, math.pi, "lie")
    for u, v, pose in ((31.1, 14.1, "stand"), (33.5, 13.8, "lie"), (33.1, 12.9, "graze")):
        ewe(u, v, pose)
    for u, v in ((-3.6, -3.8), (-6.0, -5.2), (-1.4, -6.4)):
        ewe(u, v, "shorn", g=stead)
    pen = [(0.4, -4.4), (4.2, -4.4), (4.2, -0.6), (0.4, -0.6)]
    for a, b in pairwise([*pen, pen[0]]):
        key = depth(stead, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        things.append((key, lambda a=a, b=b: _sheep_hurdles(p, stead, a, b)))
    for u, v, pose in ((1.4, -3.0, "stand"), (2.4, -1.6, "stand"), (3.2, -3.4, "graze")):
        ewe(u, v, pose, math.pi + rng.uniform(-0.3, 0.3), g=stead)
    things.append((depth(stead, 5.0, -3.4), lambda: _sheep_shearing(p, stead, 4.8, -3.4)))
    things.append((depth(stead, 19.2, -8.4), lambda: _sheep_cart(p, stead, 16.0, -8.4)))
    for wu, wv in (
        (11.0, -3.8),
        (12.1, -4.2),
        (11.4, -5.3),
        (13.2, -3.9),
        (20.6, -4.2),
        (21.7, -3.9),
    ):
        things.append(
            (depth(stead, wu, wv), lambda wu=wu, wv=wv: _sheep_woolpack(p, stead, wu, wv))
        )
    for x, y, r, blossom in (
        (-29.4, 0.4, 1.1, GORSE),
        (-28.8, 6.8, 1.0, None),
        (-28.4, -6.4, 0.8, GORSE),
        (-12.6, 12.8, 1.0, None),
        (-3.6, 15.6, 1.2, GORSE),
        (8.6, 14.0, 0.9, None),
        (22.4, 10.2, 1.0, HAWTHORN),
        (29.4, 3.4, 1.1, HAWTHORN),
        (-17.4, -10.6, 1.2, None),
        (-24.0, -11.4, 0.9, GORSE),
    ):
        u, v = _sheep_ground(f, x, y)
        things.append((u - v, lambda x=x, y=y, r=r, b=blossom: _bush(p, x, y, r, rng, b)))
    for _, draw in sorted(things, key=lambda t: t[0]):
        draw()
    turf = hillside(67, [Trodden(tuple(worn), "earth", 0.9), Trodden(tuple(muddy), "mud", 0.9)])
    return _laid_over(turf.picture(), p.sprite())
