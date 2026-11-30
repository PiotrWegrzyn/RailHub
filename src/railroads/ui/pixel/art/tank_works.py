"""Tank works, small, big and mega, filling their whole cell like a model on a layout: long
assembly halls under sawtooth roofs in olive and khaki camouflage, great doors open on a tank on
the line, muddy test tracks with tanks churning them, sidings of tanks chained on flat wagons, a
gantry crane over a yard of bare steel hulls and turrets, and a guarded gate. Everything is
measured in metres by the house (parts.METRE), with the tanks at their true size."""

import itertools
import math
import random
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type TankSpot = tuple[float, float, float]
type TankBox = tuple[float, float, float, float, float, float]

M = METRE

TANK_OLIVE: RGB = (100, 110, 62)
TANK_SAND: RGB = (184, 164, 112)
TANK_STEEL: RGB = (64, 64, 66)
TANK_WHEEL: RGB = (74, 80, 70)
TANK_PRIMER: RGB = (92, 96, 102)
TANK_CAMO: RGB = (102, 112, 66)
TANK_KHAKI: RGB = (176, 160, 108)
TANK_BROWN: RGB = (110, 86, 58)
TANK_BLACK: RGB = (50, 56, 40)
TANK_MUD: RGB = (116, 92, 62)
TANK_WET_MUD: RGB = (88, 70, 50)
TANK_CONCRETE: RGB = (182, 178, 166)
TANK_GUNMETAL: RGB = (80, 86, 92)
TANK_NORTH_LIGHT: RGB = (136, 164, 176)
TANK_GLASS: RGB = (70, 84, 96)
TANK_INTERIOR: RGB = (40, 40, 36)
TANK_HAZARD: RGB = (228, 184, 44)
TANK_BARRIER: RGB = (200, 50, 42)
TANK_TRIM: RGB = (236, 234, 226)
TANK_BALLAST: RGB = (128, 122, 112)
TANK_SLEEPER: RGB = (84, 66, 50)
TANK_RAIL: RGB = (156, 158, 164)
TANK_WATER: RGB = (100, 118, 120)
TANK_DECK: RGB = (120, 92, 64)
TANK_CRANE: RGB = (196, 160, 64)
TANK_LAMP: RGB = (255, 226, 150)

# Where the light comes from: the left, a little towards the viewer and high up, so walls facing
# the viewer on the left are lit and those on the right shaded, as on the painted buildings.
TANK_LIGHT: TankSpot = (-0.15, -0.55, 0.82)
# The way towards the viewer: a step along it does not move a point on the picture.
TANK_VIEW: TankSpot = (1.0, -1.0, 1.0)
# How far a shadow falls along the ground for every metre of height.
TANK_SHADOW_FALL = (TANK_LIGHT[0] / -TANK_LIGHT[2], TANK_LIGHT[1] / -TANK_LIGHT[2])


def _tank_at(u: float, v: float, z: float = 0.0) -> Point:
    """Where a point `u` metres along the lit walls, `v` back along the shaded ones and `z` up
    from the middle of the cell shows in the sprite."""
    return (u + v) * M, (u - v) * M / 2 - z * M


def _tank_dot(a: TankSpot, b: TankSpot) -> float:
    """The dot product of two directions."""
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _tank_normal(points: list[TankSpot]) -> TankSpot:
    """Which way a flat face through `points` faces, by Newell's method."""
    nx = ny = nz = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:] + points[:1], strict=True):
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / length, ny / length, nz / length


def _tank_lit(colour: RGB, normal: TankSpot) -> RGB:
    """`colour` on a face turned `normal`: full on walls lit from the left, darker on the
    shaded ones and a touch brighter on tops."""
    return shade(colour, 0.8 + 0.36 * max(0.0, _tank_dot(normal, TANK_LIGHT)))


def _tank_mean(points: list[TankSpot]) -> TankSpot:
    """The middle of `points`."""
    n = len(points)
    return (
        sum(q[0] for q in points) / n,
        sum(q[1] for q in points) / n,
        sum(q[2] for q in points) / n,
    )


def _tank_faces(
    p: Painter, faces: list[list[TankSpot]], colour: RGB, centre: TankSpot, outline: float = 0.62
) -> None:
    """The faces of a convex solid round `centre` that face the viewer, each lit by its way."""
    for face in faces:
        n = _tank_normal(face)
        mid = _tank_mean(face)
        if _tank_dot(n, (mid[0] - centre[0], mid[1] - centre[1], mid[2] - centre[2])) < 0:
            n = (-n[0], -n[1], -n[2])
        if _tank_dot(n, TANK_VIEW) <= 1e-6:
            continue
        fill = _tank_lit(colour, n)
        p.polygon([_tank_at(*q) for q in face], fill, shade(fill, outline) if outline else None)


def _tank_loft(
    p: Painter,
    ring0: list[TankSpot],
    ring1: list[TankSpot],
    colour: RGB,
    outline: float = 0.62,
    caps: bool = True,
) -> None:
    """A convex solid between two rings of corners lying in parallel planes, or only the band
    round it without its two ends if not `caps`."""
    count = len(ring0)
    sides = [
        [ring0[i], ring0[(i + 1) % count], ring1[(i + 1) % count], ring1[i]] for i in range(count)
    ]
    ends = [ring0, ring1[::-1]] if caps else []
    _tank_faces(p, [*ends, *sides], colour, _tank_mean(ring0 + ring1), outline)


def _tank_block(
    p: Painter, box: TankBox, colour: RGB, top: RGB | None = None, outline: float = 0.62
) -> None:
    """A box standing on the ground from u0 to u1, v0 to v1 and z0 to z1, its top in `top`."""
    u0, u1, v0, v1, z0, z1 = box
    _tank_faces(
        p,
        [
            [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)],
            [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)],
        ],
        colour,
        ((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2),
        outline,
    )
    _tank_faces(
        p,
        [[(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)]],
        top or colour,
        ((u0 + u1) / 2, (v0 + v1) / 2, z0),
        outline,
    )


def _tank_flat(p: Painter, points: list[tuple[float, float]], colour: RGB, z: float = 0.0) -> None:
    """A patch lying flat on the ground (or `z` up) through `points`."""
    p.polygon([_tank_at(u, v, z) for u, v in points], colour)


def _tank_layer(p: Painter) -> Painter:
    """A clear canvas the size of `p`'s, its anchor on the same spot."""
    k = fineness()
    return Painter(p.image.width / k, p.image.height / k, (p.anchor[0] / k, p.anchor[1] / k))


def _tank_pixels(p: Painter, points: list[Point]) -> list[Point]:
    """Where points of the sprite's layout fall on its canvas, in pixels."""
    k = fineness()
    return [(p.anchor[0] + x * k, p.anchor[1] + y * k) for x, y in points]


def _tank_merge(
    p: Painter, layer: Painter, clip: list[Point] | None = None, alpha: float = 1.0
) -> None:
    """`layer` laid over `p`, only inside the outline `clip` if given and `alpha` opaque."""
    image = layer.image
    if clip is not None or alpha < 1:
        mask = Image.new("L", image.size, 0 if clip is not None else round(255 * alpha))
        if clip is not None:
            ImageDraw.Draw(mask).polygon(_tank_pixels(p, clip), fill=round(255 * alpha))
        image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
    p.image.alpha_composite(image)


def _tank_hair(p: Painter, points: list[Point], colour: RGB) -> None:
    """A line one pixel wide however finely the sprite is drawn: wires, aerials and chains."""
    ImageDraw.Draw(p.image).line(_tank_pixels(p, points), fill=colour, width=1)


def _tank_blob(
    rng: random.Random, s: float, z: float, rs: float, rz: float
) -> list[tuple[float, float]]:
    """An irregular rounded patch about (s, z), `rs` and `rz` across its two ways."""
    turn = rng.uniform(0, math.tau)
    out = []
    for k in range(10):
        a = turn + k * math.tau / 10
        r = rng.uniform(0.72, 1.18)
        out.append((s + rs * r * math.cos(a), z + rz * r * math.sin(a)))
    return out


def _tank_camo(
    p: Painter,
    surface: Callable[[float, float], Point],
    span: tuple[float, float, float, float],
    seed: int,
    tone: float = 1.0,
    size: float = 2.6,
    colours: tuple[RGB, ...] = (TANK_KHAKI, TANK_BROWN, TANK_BLACK),
    clip: tuple[float, float, float, float] | None = None,
) -> None:
    """Disruptive camouflage over the surface `surface` maps (s, t) metres onto, between
    `span` (s0, s1, t0, t1), or only the part of it in `clip`: patches of khaki, brown and
    black-green over the olive under it."""
    s0, s1, t0, t1 = span
    rng = random.Random(seed)
    layer = _tank_layer(p)
    area = (s1 - s0) * (t1 - t0)
    for colour, cover, scale in zip(colours, (0.34, 0.26, 0.1), (1.0, 0.9, 0.55), strict=False):
        r = size * scale
        for _ in range(max(1, round(area * cover / (r * r * 2.2)))):
            s = rng.uniform(s0 - r, s1 + r)
            t = rng.uniform(t0 - r * 0.5, t1 + r * 0.5)
            shape = _tank_blob(rng, s, t, r * rng.uniform(0.9, 1.5), r * rng.uniform(0.45, 0.75))
            layer.polygon([surface(a, b) for a, b in shape], shade(colour, tone))
    c0, c1, d0, d1 = clip or span
    _tank_merge(p, layer, [surface(c0, d0), surface(c1, d0), surface(c1, d1), surface(c0, d1)])


def _tank_outline(points: list[Point]) -> list[Point]:
    """The convex hull of points on the picture."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o: Point, a: Point, b: Point) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[Point] = []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    upper: list[Point] = []
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def _tank_corners(box: TankBox) -> list[TankSpot]:
    """The eight corners of `box`."""
    u0, u1, v0, v1, z0, z1 = box
    return [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


@dataclass
class _TankItem:
    """Something standing in the works: the box round it, how to draw it, the box whose
    shadow it casts and how much nearer than it is it is drawn where nothing else tells."""

    box: TankBox
    draw: Callable[[Painter], None]
    shadow: TankBox | None
    bias: float = 0.0

    def depth(self) -> float:
        u0, u1, v0, v1, z0, z1 = self.box
        return (u0 + u1) / 2 - (v0 + v1) / 2 + (z0 + z1) / 4 + self.bias

    def screen(self) -> tuple[float, float, float, float]:
        points = [_tank_at(*q) for q in _tank_corners(self.box)]
        xs, ys = [q[0] for q in points], [q[1] for q in points]
        return min(xs), max(xs), min(ys), max(ys)


def _tank_behind(a: TankBox, b: TankBox) -> bool | None:
    """Whether a thing in box `a` lies behind one in box `b`, by an axis that parts them, or
    None when no axis does."""
    eps = 1e-6
    if a[1] <= b[0] + eps:
        return True
    if b[1] <= a[0] + eps:
        return False
    if a[2] >= b[3] - eps:
        return True
    if b[2] >= a[3] - eps:
        return False
    if a[5] <= b[4] + eps:
        return True
    if b[5] <= a[4] + eps:
        return False
    return None


class _TankScene:
    """What a works is made of: patches on the ground, laid first in the order given, the
    shadows of what stands on them, and the things standing, drawn back to front."""

    def __init__(self, ground: list[tuple[float, float]]) -> None:
        self.plate = ground
        self.flats: list[Callable[[Painter], None]] = []
        self.items: list[_TankItem] = []

    def flat(self, draw: Callable[[Painter], None]) -> None:
        self.flats.append(draw)

    def put(
        self,
        box: TankBox,
        draw: Callable[[Painter], None],
        shadow: bool | TankBox = True,
        bias: float = 0.0,
    ) -> None:
        """Something standing in `box`, drawn by `draw`, casting the shadow of `shadow` (its own
        box if True), and drawn `bias` nearer than it is where nothing else tells."""
        cast = box if shadow is True else (shadow or None)
        self.items.append(_TankItem(box, draw, cast, bias))

    def render(self, p: Painter) -> None:
        layer = _tank_layer(p)
        for draw in self.flats:
            draw(layer)
        _tank_merge(p, layer, [_tank_at(u, v) for u, v in self.plate])
        self._shadows(p)
        for item in self._ordered():
            item.draw(p)

    def _shadows(self, p: Painter) -> None:
        mask = Image.new("L", p.image.size, 0)
        draw = ImageDraw.Draw(mask)
        fu, fv = TANK_SHADOW_FALL
        for item in self.items:
            if item.shadow is None or item.shadow[5] < 0.3:
                continue
            u0, u1, v0, v1, _, z1 = item.shadow
            points = []
            for u in (u0, u1):
                for v in (v0, v1):
                    points.append(_tank_at(u, v))
                    points.append(_tank_at(u + fu * z1, v + fv * z1))
            draw.polygon(_tank_pixels(p, _tank_outline(points)), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(0.35 * M * fineness()))
        plate = Image.new("L", p.image.size, 0)
        ImageDraw.Draw(plate).polygon(
            _tank_pixels(p, [_tank_at(u, v) for u, v in self.plate]), fill=255
        )
        mask = ImageChops.multiply(mask, plate).point(lambda a: a * 0.42)
        shadow = Image.new("RGBA", p.image.size, (24, 22, 30, 0))
        shadow.putalpha(mask)
        p.image.alpha_composite(shadow)

    def _ordered(self) -> list[_TankItem]:
        items = self.items
        n = len(items)
        screens = [item.screen() for item in items]
        after: list[set[int]] = [set() for _ in range(n)]
        waiting = [0] * n
        for i in range(n):
            for j in range(i + 1, n):
                a, b = screens[i], screens[j]
                if a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2]:
                    continue
                first = _tank_behind(items[i].box, items[j].box)
                if first is None:
                    first = items[i].depth() <= items[j].depth()
                lo, hi = (i, j) if first else (j, i)
                after[lo].add(hi)
                waiting[hi] += 1
        order: list[_TankItem] = []
        done = [False] * n
        for _ in range(n):
            ready = [k for k in range(n) if not done[k] and waiting[k] == 0]
            pool = ready or [k for k in range(n) if not done[k]]
            k = min(pool, key=lambda k: items[k].depth())
            done[k] = True
            order.append(items[k])
            for later in after[k]:
                waiting[later] -= 1
        return order


# The hex the works fills, as far out as a whole-cell works may reach (registry.MOST_WIDTH),
# in units of the sprite: half its width and how far its top corner stands above its middle.
TANK_HEX_HALF = 32.6
TANK_HEX_TOP = 19.57 * TANK_HEX_HALF / 33.9


def _tank_ground(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the cell's hexagon on the ground, `inset` metres in from its edges, in
    metres: back, right top, right bottom, front, left bottom and left top."""
    half, top = TANK_HEX_HALF - inset * M * 1.15, TANK_HEX_TOP - inset * M * 0.66
    corners = [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]
    out = []
    for x, y in corners:
        a, b = x / M, 2 * y / M
        out.append(((a + b) / 2, (a - b) / 2))
    return out


def _tank_model(
    p: Painter,
    u: float,
    v: float,
    heading: float,
    paint: RGB = TANK_OLIVE,
    z: float = 0.0,
    mud: float = 0.3,
    turret: bool = True,
    traverse: float = 0.0,
    seed: int = 1,
    pitch: float = 0.0,
    body: bool = True,
) -> None:
    """A main battle tank at its true size, 7 m long and 3.5 m wide, standing `z` up at (u, v)
    and heading `heading` radians from the u axis: tracks round six road wheels, a sprocket and
    an idler, a hull with a sloped glacis, fenders and stowage bins, exhaust louvres on its rear
    deck, and unless it is a bare hull a cast turret turned `traverse`, with a mantlet, a long
    gun with a fume extractor, a commander's cupola and an aerial; mud caked `mud` high."""
    c, s = math.cos(heading), math.sin(heading)
    cp, sp = math.cos(pitch), math.sin(pitch)

    def w(a: float, b: float, h: float) -> TankSpot:
        a, h = a * cp - h * sp, a * sp + h * cp
        return u + a * c - b * s, v + a * s + b * c, z + h

    def pt(a: float, b: float, h: float) -> Point:
        return _tank_at(*w(a, b, h))

    near = 1 if -s - c > 0 else -1
    front_shows = c - s > 0
    rng = random.Random(seed)
    steel = TANK_STEEL
    if body:
        profile = [(-3.0, 0.02), (2.9, 0.02), (3.45, 0.5), (3.35, 0.95), (-3.4, 0.95), (-3.5, 0.48)]
        for side in (-near, near):
            b0, b1 = side * 1.12, side * 1.76
            _tank_loft(
                p, [w(a, b0, h) for a, h in profile], [w(a, b1, h) for a, h in profile], steel, 0.5
            )
            if side != near:
                continue
            face = side * 1.765

            def on(a: float, h: float, face: float = face) -> Point:
                return pt(a, face, h)

            p.polygon([on(a, h) for a, h in profile], shade(steel, 0.55))
            for k in range(6):
                a = -2.45 + k * 0.98
                ring = [
                    on(a + 0.37 * math.cos(t), 0.4 + 0.37 * math.sin(t)) for t in _tank_turns(12)
                ]
                p.polygon(ring, shade(TANK_WHEEL, 0.95), shade(TANK_WHEEL, 0.5))
                hub = [on(a + 0.13 * math.cos(t), 0.4 + 0.13 * math.sin(t)) for t in _tank_turns(8)]
                p.polygon(hub, shade(TANK_WHEEL, 1.3))
            for a, h, r in ((-3.02, 0.52, 0.36), (2.95, 0.55, 0.3)):
                p.polygon(
                    [on(a + r * math.cos(t), h + r * math.sin(t)) for t in _tank_turns(10)],
                    shade(steel, 1.1),
                    shade(steel, 0.5),
                )
            belt = shade(steel, 1.18)
            for strip in (
                [(-3.0, 0.02), (2.9, 0.02), (2.95, 0.16), (-3.08, 0.16)],
                [(-3.4, 0.8), (3.36, 0.8), (3.35, 0.95), (-3.4, 0.95)],
                [(2.9, 0.02), (3.45, 0.5), (3.35, 0.62), (2.83, 0.16)],
                [(-3.0, 0.02), (-3.5, 0.48), (-3.38, 0.55), (-2.92, 0.16)],
            ):
                p.polygon([on(a, h) for a, h in strip], belt)
            for k in range(26):
                a = -2.95 + k * 0.23
                _bar(p, on(a, 0.02), on(a, 0.16), 0.03 * M, shade(steel, 0.7))
            if mud > 0:
                for _ in range(7):
                    a = rng.uniform(-3.2, 3.0)
                    r = rng.uniform(0.3, 0.6)
                    blob = [
                        on(
                            a + r * math.cos(t),
                            rng.uniform(0, 0.2) + r * 0.55 * math.sin(t) * mud / 0.3,
                        )
                        for t in _tank_turns(8)
                    ]
                    p.polygon(blob, shade(TANK_MUD, rng.uniform(0.85, 1.05)))
        belly = [(-3.3, 0.4), (3.1, 0.4), (3.5, 0.98), (-3.45, 0.98)]
        _tank_loft(
            p,
            [w(a, -1.12, h) for a, h in belly],
            [w(a, 1.12, h) for a, h in belly],
            shade(paint, 0.8),
        )
        fender = [(-3.48, 0.95), (3.42, 0.95), (3.42, 1.03), (-3.48, 1.03)]
        _tank_loft(
            p,
            [w(a, -1.8, h) for a, h in fender],
            [w(a, 1.8, h) for a, h in fender],
            shade(paint, 0.92),
            0.55,
        )
        bins = [(-2.9, 1.03), (-0.7, 1.03), (-0.7, 1.42), (-2.9, 1.42)]
        _tank_loft(
            p,
            [w(a, -near * 1.53, h) for a, h in bins],
            [w(a, -near * 1.78, h) for a, h in bins],
            shade(paint, 0.88),
        )
        body = [(-3.45, 1.0), (3.3, 1.0), (3.52, 1.12), (2.05, 1.8), (-3.45, 1.8)]
        _tank_loft(p, [w(a, -1.52, h) for a, h in body], [w(a, 1.52, h) for a, h in body], paint)
        _tank_loft(
            p,
            [w(a, near * 1.53, h) for a, h in bins],
            [w(a, near * 1.78, h) for a, h in bins],
            shade(paint, 0.88),
        )
        deck = shade(paint, 0.62)
        p.polygon(
            [pt(-3.3, -1.25, 1.8), pt(-2.2, -1.25, 1.8), pt(-2.2, 1.25, 1.8), pt(-3.3, 1.25, 1.8)],
            deck,
        )
        for k in range(5):
            a = -3.2 + k * 0.22
            _bar(p, pt(a, -1.15, 1.8), pt(a, 1.15, 1.8), 0.05 * M, shade(paint, 0.45))
        if front_shows:
            for b in (-1.2, 1.2):
                q = pt(3.45, b, 1.16)
                p.blob(
                    q[0] - 0.14 * M,
                    q[1] - 0.12 * M,
                    q[0] + 0.14 * M,
                    q[1] + 0.12 * M,
                    (232, 228, 200),
                )

            def glacis(t: float, b: float) -> Point:
                return pt(3.52 - 1.47 * t, b, 1.12 + 0.68 * t)

            for b in (-0.8, -0.3, 0.2):
                p.polygon(
                    [
                        glacis(0.45, b),
                        glacis(0.45, b + 0.4),
                        glacis(0.62, b + 0.4),
                        glacis(0.62, b),
                    ],
                    shade(steel, 1.2),
                )
    if not turret:
        ring = [pt(-0.5 + 0.95 * math.cos(t), 0.95 * math.sin(t), 1.8) for t in _tank_turns(14)]
        p.polygon(ring, shade(paint, 0.45))
        return
    ct, st = math.cos(traverse), math.sin(traverse)

    def tw(a: float, b: float, h: float) -> TankSpot:
        return w(-0.3 + a * ct - b * st, a * st + b * ct, h)

    low = [
        (1.6, -0.78),
        (1.6, 0.78),
        (0.5, 1.42),
        (-1.5, 1.36),
        (-2.05, 0.95),
        (-2.05, -0.95),
        (-1.5, -1.36),
        (0.5, -1.42),
    ]
    high = [
        (1.1, -0.56),
        (1.1, 0.56),
        (0.35, 1.12),
        (-1.4, 1.1),
        (-1.9, 0.8),
        (-1.9, -0.8),
        (-1.4, -1.1),
        (0.35, -1.12),
    ]
    root, muzzle = tw(1.5, 0, 2.22), tw(6.3, 0, 2.3)
    gun_first = _tank_dot((muzzle[0] - root[0], muzzle[1] - root[1], 0), TANK_VIEW) < 0

    def gun() -> None:
        r0, r1 = _tank_at(*root), _tank_at(*muzzle)

        def along(t: float) -> Point:
            return r0[0] + (r1[0] - r0[0]) * t, r0[1] + (r1[1] - r0[1]) * t

        barrel = shade(paint, 0.9)
        _bar(p, r0, r1, 0.26 * M, shade(barrel, 0.6))
        _bar(p, r0, r1, 0.2 * M, barrel)
        _bar(p, along(0.0), along(1.0), 0.06 * M, shade(barrel, 1.3))
        _bar(p, along(0.38), along(0.56), 0.42 * M, shade(barrel, 0.6))
        _bar(p, along(0.385), along(0.555), 0.36 * M, barrel)
        _bar(p, along(0.385), along(0.555), 0.1 * M, shade(barrel, 1.25))
        _bar(p, along(0.95), along(1.0), 0.34 * M, shade(steel, 0.9))

    if gun_first:
        gun()
    _tank_loft(p, [tw(a, b, 1.8) for a, b in low], [tw(a, b, 2.62) for a, b in high], paint)
    mantlet = [(1.05, -0.42), (1.68, -0.36), (1.68, 0.36), (1.05, 0.42)]
    _tank_loft(
        p,
        [tw(a, b, 1.98) for a, b in mantlet],
        [tw(a, b, 2.5) for a, b in mantlet],
        shade(paint, 0.92),
    )
    cupola = [(-0.9 + 0.42 * math.cos(t), 0.55 + 0.42 * math.sin(t)) for t in _tank_turns(10)]
    _tank_loft(
        p,
        [tw(a, b, 2.62) for a, b in cupola],
        [tw(a, b, 2.92) for a, b in cupola],
        shade(paint, 0.95),
    )
    hatch = [
        _tank_at(*tw(-0.9 + 0.3 * math.cos(t), 0.55 + 0.3 * math.sin(t), 2.92))
        for t in _tank_turns(10)
    ]
    p.polygon(hatch, shade(paint, 1.2), shade(paint, 0.6))
    lid = [
        _tank_at(*tw(-0.9 + 0.32 * math.cos(t), -0.55 + 0.32 * math.sin(t), 2.63))
        for t in _tank_turns(10)
    ]
    p.polygon(lid, shade(paint, 1.05), shade(paint, 0.6))
    _bar(p, _tank_at(*tw(-0.7, 0.75, 3.0)), _tank_at(*tw(0.0, 0.75, 3.05)), 0.07 * M, (40, 40, 42))
    foot = _tank_at(*tw(-1.7, -0.75, 2.62))
    _tank_hair(p, [foot, (foot[0] - 0.5 * M, foot[1] - 2.3 * M)], (44, 46, 40))
    if not gun_first:
        gun()


def _tank_turns(count: int) -> list[float]:
    """`count` angles evenly round a circle."""
    return [k * math.tau / count for k in range(count)]


def _tank_model_box(
    u: float, v: float, heading: float, z: float = 0.0, gun: float = 3.0
) -> TankBox:
    """The box round a tank on the ground (u, v) heading `heading`, its gun reaching `gun`
    metres past its nose."""
    c, s = math.cos(heading), math.sin(heading)
    corners = [
        (u + a * c - b * s, v + a * s + b * c) for a in (-3.5, 3.5 + gun * 0.4) for b in (-1.8, 1.8)
    ]
    us, vs = [q[0] for q in corners], [q[1] for q in corners]
    return min(us), max(us), min(vs), max(vs), z, z + 3.0


def _tank_put(
    scene: _TankScene,
    u: float,
    v: float,
    heading: float,
    paint: RGB = TANK_OLIVE,
    z: float = 0.0,
    mud: float = 0.3,
    seed: int = 1,
) -> None:
    """A tank standing in the works (_tank_model), drawn over what it stands on."""
    box = _tank_model_box(u, v, heading, z)
    scene.put(
        box,
        lambda p: _tank_model(p, u, v, heading, paint, z, mud, seed=seed),
        (box[0] + 0.6, box[1] - 0.6, box[2] + 0.6, box[3] - 0.6, z, z + 2.0),
        20.0 if z else 0.0,
    )


def _tank_ribs(
    p: Painter,
    face: Callable[[float, float], Point],
    length: float,
    z0: float,
    z1: float,
    every: float = 1.1,
) -> None:
    """The shadows in the troughs of corrugated sheeting from `z0` to `z1` up a wall."""
    layer = _tank_layer(p)
    for k in range(1, round(length / every)):
        s = k * every
        _bar(layer, face(s, z0), face(s, z1), 0.12 * M, (16, 18, 12))
    _tank_merge(p, layer, None, 0.22)


def _tank_hazard(
    p: Painter,
    face: Callable[[float, float], Point],
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    tone: float,
) -> None:
    """A strip striped yellow and black from `s0` to `s1` along a wall and `z0` to `z1` up it."""
    p.polygon([face(s0, z0), face(s1, z0), face(s1, z1), face(s0, z1)], shade((40, 38, 36), tone))
    step = (s1 - s0) * 1.4
    z = z0
    while z < z1:
        top = min(z1, z + step * 0.5)
        p.polygon(
            [
                face(s0, z),
                face(s1, z + step * 0.25),
                face(s1, min(z1, top + step * 0.25)),
                face(s0, top),
            ],
            shade(TANK_HAZARD, tone),
        )
        z += step


def _tank_glazing(
    p: Painter,
    face: Callable[[float, float], Point],
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    tone: float,
    mullion: float = 1.5,
) -> None:
    """A band of steel-framed windows from `s0` to `s1` along a wall and `z0` to `z1` up it."""
    glass = shade(TANK_GLASS, tone)
    p.polygon([face(s0, z0), face(s1, z0), face(s1, z1), face(s0, z1)], glass)
    p.polygon(
        [
            face(s0, z1 - (z1 - z0) * 0.35),
            face(s1, z1 - (z1 - z0) * 0.35),
            face(s1, z1),
            face(s0, z1),
        ],
        shade(glass, 1.35),
    )
    frame = shade(TANK_GUNMETAL, tone * 0.9)
    k = s0
    while k <= s1 + 1e-6:
        _bar(p, face(k, z0), face(k, z1), 0.12 * M, frame)
        k += mullion
    _bar(p, face(s0, (z0 + z1) / 2), face(s1, (z0 + z1) / 2), 0.08 * M, frame)
    _bar(p, face(s0, z0), face(s1, z0), 0.18 * M, shade(TANK_CONCRETE, tone))


@dataclass(frozen=True)
class _TankDoor:
    """A great sliding door `at` metres along a wall, `wide` across and `tall` high: open on
    the assembly line inside, with a tank on it, or shut."""

    at: float
    wide: float = 6.5
    tall: float = 6.0
    open: bool = True
    tank: bool = True


def _tank_interior(
    p: Painter,
    face: Callable[[float, float, float], Point],
    door: _TankDoor,
    depth_way: TankSpot,
    line: Callable[[Painter], None] | None,
) -> None:
    """What shows through an open door: the dim shop floor running in, lamps hanging in rows,
    and the next tank on the line."""
    layer = _tank_layer(p)
    s0, s1 = door.at - door.wide / 2, door.at + door.wide / 2
    hole = [face(s0, 0, 0), face(s1, 0, 0), face(s1, door.tall, 0), face(s0, door.tall, 0)]
    layer.polygon(hole, TANK_INTERIOR)
    du, dv, _ = depth_way
    floor = shade(TANK_INTERIOR, 1.6)
    for k in range(4):
        layer.polygon(
            [
                (x + (du + dv) * M * 4 * k, y + (du - dv) * M / 2 * 4 * k)
                for x, y in (
                    face(s0 - 1, 0, 0),
                    face(s1 + 1, 0, 0),
                    face(s1 + 1, 0, -4),
                    face(s0 - 1, 0, -4),
                )
            ],
            shade(floor, 1 - 0.15 * k),
        )
    mid = face(door.at, 0, 0)
    for k in range(1, 6):
        x, y = mid[0] + (du + dv) * M * 2.5 * k, mid[1] + (du - dv) * M / 2 * 2.5 * k
        _bar(layer, (x - 0.9 * M, y), (x + 0.9 * M, y + 0.0), 0.12 * M, TANK_HAZARD)
    for k in range(1, 5):
        for side in (-1.6, 1.6):
            x, y = face(door.at + side, door.tall - 0.6, 0)
            x, y = x + (du + dv) * M * 3 * k, y + (du - dv) * M / 2 * 3 * k
            layer.blob(x - 0.22 * M, y - 0.12 * M, x + 0.22 * M, y + 0.12 * M, TANK_LAMP)
    if line is not None:
        line(layer)
    _tank_merge(p, layer, hole)


def _tank_wall_door(
    p: Painter,
    face: Callable[[float, float, float], Point],
    door: _TankDoor,
    tone: float,
    depth_way: TankSpot,
    line: Callable[[Painter], None] | None,
) -> None:
    """A great door in a wall: hazard-striped jambs and a steel lintel round it, and open on
    the shop inside with its leaves slid aside along their rail, or shut."""
    s0, s1, top = door.at - door.wide / 2, door.at + door.wide / 2, door.tall

    def flat(s: float, z: float) -> Point:
        return face(s, z, 0)

    if door.open:
        _tank_interior(p, face, door, depth_way, line)
    else:
        leaf = shade((92, 98, 70), tone)
        p.polygon([flat(s0, 0), flat(s1, 0), flat(s1, top), flat(s0, top)], leaf)
        _tank_ribs(p, flat, door.wide, 0.2, top, 0.55)
        _bar(p, flat(door.at, 0), flat(door.at, top), 0.12 * M, shade(leaf, 0.6))
    for a, b in ((s0 - 0.45, s0), (s1, s1 + 0.45)):
        _tank_hazard(p, flat, a, b, 0, top, tone)
    lintel = shade(TANK_GUNMETAL, tone)
    p.polygon(
        [
            face(s0 - 0.6, top + 0.7, 0.25),
            face(s1 + 0.6 + (door.wide if door.open else 0), top + 0.7, 0.25),
            face(s1 + 0.6 + (door.wide if door.open else 0), top, 0.25),
            face(s0 - 0.6, top, 0.25),
        ],
        lintel,
        shade(lintel, 0.6),
    )
    if door.open:
        leaf = shade((96, 102, 72), tone)
        for k, off in enumerate((0.3, 0.55)):
            a, b = s1 + 0.5 + k * 0.4, s1 + 0.5 + k * 0.4 + door.wide / 2 + 0.2
            p.polygon(
                [face(a, 0, off), face(b, 0, off), face(b, top, off), face(a, top, off)],
                shade(leaf, 1 - 0.08 * k),
                shade(leaf, 0.6),
            )
            _tank_ribs(p, lambda s, z, a=a, off=off: face(a + s, z, off), b - a, 0.2, top, 0.55)
            _tank_hazard(p, lambda s, z, off=off: face(s, z, off), a, a + 0.35, 0, top, tone)


def _tank_sawtooth(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    high: float,
    teeth: int,
    rise: float,
    seed: int,
    camo: bool = True,
) -> None:
    """A sawtooth roof over a hall: `teeth` ridges across it, each a slope of sheeting painted in
    camouflage rising towards the right to a strip of glazing facing that way, capped along its
    crest, with the gable end of every tooth on the lit wall."""
    width = (u1 - u0) / teeth
    depth = v1 - v0
    n = _tank_normal([(0, 0, 0), (width, 0, rise), (width, 1, rise)])
    n = (-abs(n[0]), 0.0, abs(n[2]))
    tone = 0.8 + 0.36 * max(0.0, _tank_dot(n, TANK_LIGHT))
    for k in range(teeth):
        a, b = u0 + k * width, u0 + (k + 1) * width
        slope = [
            _tank_at(a, v0, high),
            _tank_at(b, v0, high + rise),
            _tank_at(b, v1, high + rise),
            _tank_at(a, v1, high),
        ]
        roof = shade(TANK_CAMO, tone)
        p.polygon(slope, roof, shade(roof, 0.6))
        if camo:
            _tank_camo(
                p,
                lambda s, t, a=a: _tank_at(u0 + t, v0 + s, high + rise * (t - (a - u0)) / width),
                (0, depth, 0, u1 - u0),
                seed,
                tone,
                3.2,
                clip=(0, depth, a - u0, b - u0),
            )
        for t in (0.33, 0.66):
            _bar(
                p,
                _tank_at(a + width * t, v0, high + rise * t),
                _tank_at(a + width * t, v1, high + rise * t),
                0.06 * M,
                shade(roof, 0.8),
            )
        glass = _tank_lit(TANK_NORTH_LIGHT, (1, 0, 0))
        p.polygon(
            [
                _tank_at(b, v0, high),
                _tank_at(b, v1, high),
                _tank_at(b, v1, high + rise),
                _tank_at(b, v0, high + rise),
            ],
            glass,
            shade(glass, 0.55),
        )
        p.polygon(
            [
                _tank_at(b, v0, high + rise * 0.55),
                _tank_at(b, v1, high + rise * 0.55),
                _tank_at(b, v1, high + rise),
                _tank_at(b, v0, high + rise),
            ],
            shade(glass, 1.15),
        )
        bays = max(2, round(depth / 1.6))
        for j in range(bays + 1):
            v = v0 + depth * j / bays
            _bar(
                p,
                _tank_at(b, v, high),
                _tank_at(b, v, high + rise),
                0.1 * M,
                shade(TANK_GUNMETAL, 0.8),
            )
        _bar(
            p,
            _tank_at(b, v0, high + rise * 0.5),
            _tank_at(b, v1, high + rise * 0.5),
            0.07 * M,
            shade(TANK_GUNMETAL, 0.8),
        )
        _bar(
            p,
            _tank_at(b, v0, high + rise),
            _tank_at(b, v1, high + rise),
            0.22 * M,
            shade(TANK_GUNMETAL, 1.25),
        )
        gable = [_tank_at(a, v0, high), _tank_at(b, v0, high), _tank_at(b, v0, high + rise)]
        p.polygon(gable, TANK_CAMO, shade(TANK_CAMO, 0.6))
        _bar(
            p,
            _tank_at(a, v0, high),
            _tank_at(b, v0, high + rise),
            0.16 * M,
            shade(TANK_GUNMETAL, 1.05),
        )
        if k % 2 == 1 and depth > 8:
            for t in (0.3, 0.7):
                vu, vv = a + width * 0.45, v0 + depth * t
                _tank_ventilator(p, vu, vv, high + rise * 0.45)


def _tank_ventilator(p: Painter, u: float, v: float, z: float) -> None:
    """A round roof ventilator standing on a roof at (u, v), `z` up: a short steel drum under a
    conical cowl."""
    ring = [(u + 0.35 * math.cos(t), v + 0.35 * math.sin(t)) for t in _tank_turns(10)]
    _tank_loft(
        p,
        [(a, b, z) for a, b in ring],
        [(a, b, z + 0.8) for a, b in ring],
        shade(TANK_GUNMETAL, 1.1),
        0.6,
    )
    cowl = [(u + 0.55 * math.cos(t), v + 0.55 * math.sin(t)) for t in _tank_turns(10)]
    _tank_loft(
        p,
        [(a, b, z + 0.8) for a, b in cowl],
        [(u + (a - u) * 0.15, v + (b - v) * 0.15, z + 1.25) for a, b in cowl],
        shade(TANK_GUNMETAL, 1.25),
        0.6,
    )


def _tank_hall(
    scene: _TankScene,
    ground: tuple[float, float, float, float],
    high: float,
    teeth: int,
    seed: int,
    doors: tuple[_TankDoor, ...] = (),
    end_doors: tuple[_TankDoor, ...] = (),
    rise: float = 2.6,
    line: Callable[[Painter, float, float], None] | None = None,
) -> None:
    """A long assembly hall on `ground` (u0, u1, v0, v1), `high` metres to its eaves, of
    corrugated sheeting painted in olive, khaki, brown and black camouflage on a concrete
    plinth, steel stanchions every bay, a band of windows under the eaves and a sawtooth roof
    of `teeth` glazed ridges, with great doors in its lit wall and its end."""
    u0, u1, v0, v1 = ground
    length, depth = u1 - u0, v1 - v0

    def draw(p: Painter) -> None:
        def lit(s: float, z: float, o: float = 0.0) -> Point:
            return _tank_at(u0 + s, v0 - o, z)

        def end(s: float, z: float, o: float = 0.0) -> Point:
            return _tank_at(u1 + o, v0 + s, z)

        for face, span, tone, way in (
            (lit, length, 1.0, (0.0, 1.0, 0.0)),
            (end, depth, 0.8, (-1.0, 0.0, 0.0)),
        ):
            wall = shade(TANK_CAMO, tone)
            p.polygon(
                [face(0, 0), face(span, 0), face(span, high), face(0, high)], wall, shade(wall, 0.6)
            )
            _tank_camo(
                p,
                lambda s, z, face=face: face(s, z),
                (0, span, 0.9, high - 2.4),
                seed + (0 if face is lit else 7),
                tone,
            )
            _tank_ribs(p, lambda s, z, face=face: face(s, z), span, 0.9, high - 2.4)
            p.polygon(
                [face(0, 0), face(span, 0), face(span, 0.9), face(0, 0.9)],
                shade(TANK_CONCRETE, tone * 0.92),
            )
            _tank_glazing(
                p, lambda s, z, face=face: face(s, z), 0.4, span - 0.4, high - 2.2, high - 0.8, tone
            )
            bays = max(1, round(span / 6))
            for k in range(bays + 1):
                s = span * k / bays
                s = min(max(s, 0.25), span - 0.25)
                p.polygon(
                    [
                        face(s - 0.25, 0.9, 0.12),
                        face(s + 0.25, 0.9, 0.12),
                        face(s + 0.25, high, 0.12),
                        face(s - 0.25, high, 0.12),
                    ],
                    shade(TANK_GUNMETAL, tone),
                )
            p.polygon(
                [
                    face(0, high - 0.7, 0.1),
                    face(span, high - 0.7, 0.1),
                    face(span, high, 0.1),
                    face(0, high, 0.1),
                ],
                shade(TANK_BLACK, tone * 1.2),
            )
            for door in doors if face is lit else end_doors:
                inner = None
                if line is not None and door.tank:
                    inner = partial(_tank_on_line, line, face, door.at)
                _tank_wall_door(p, face, door, tone, way, inner)
        _tank_sawtooth(p, u0, u1, v0, v1, high, teeth, rise, seed + 3)

    scene.put((u0, u1, v0, v1, 0.0, high + rise), draw)


def _tank_on_line(
    line: Callable[[Painter, float, float], None],
    face: Callable[[float, float, float], Point],
    at: float,
    p: Painter,
) -> None:
    """The tank on the line seen through the door `at` metres along the wall `face`."""
    line(p, *_tank_ground_of(face, at))


def _tank_ground_of(face: Callable[[float, float, float], Point], s: float) -> tuple[float, float]:
    """Where on the ground (u, v) a point `s` along a wall stands, from where it shows."""
    x, y = face(s, 0, 0)
    a, b = x / M, 2 * y / M
    return (a + b) / 2, (a - b) / 2


# How far in from the edges of the cell the yard's ground ends, in metres: inside the fence
# (0.9 m in), its frayed edge reaching out to it.
TANK_YARD_INSET = 1.4


def _tank_clip(
    points: list[tuple[float, float]], within: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """The part of the outline `points` (u, v) inside the convex outline `within`."""
    edges = list(zip(within, within[1:] + within[:1], strict=True))
    turn = math.copysign(1, sum(a[0] * b[1] - b[0] * a[1] for a, b in edges))
    out = list(points)
    for (u0, v0), (u1, v1) in edges:
        sides = [turn * ((u1 - u0) * (q[1] - v0) - (v1 - v0) * (q[0] - u0)) for q in out]
        kept: list[tuple[float, float]] = []
        for k, a in enumerate(out):
            b, sa, sb = out[(k + 1) % len(out)], sides[k], sides[(k + 1) % len(out)]
            if sa >= 0:
                kept.append(a)
            if (sa >= 0) != (sb >= 0):
                t = sa / (sa - sb)
                kept.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        out = kept
        if len(out) < 3:
            return []
    return out


def _tank_lay(
    p: Painter,
    points: list[tuple[float, float]],
    surface: str,
    *,
    kerb: bool = False,
    fray: float = grounds.FRAY,
    seed: int = 0,
    within: float = TANK_YARD_INSET,
) -> None:
    """`surface` laid over the ground inside `points` (u, v), kept `within` metres in from the
    edges of the cell."""
    shape = _tank_clip(points, _tank_ground(within))
    if shape:
        outline = [_tank_at(u, v) for u, v in shape]
        grounds.lay(p, outline, surface, kerb=kerb, fray=fray, seed=seed)


def _tank_unlay(p: Painter, points: list[tuple[float, float]], soft: float = 0.5) -> None:
    """Lifts the ground laid inside `points` (u, v), so the grass of the map shows there, its
    edge softened `soft` metres."""
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(_tank_pixels(p, [_tank_at(u, v) for u, v in points]), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(soft * M * fineness()))
    keep = ImageChops.invert(mask)
    p.image.putalpha(ImageChops.multiply(p.image.getchannel("A"), keep))


def _tank_yard(scene: _TankScene, seed: int) -> None:
    """The works' yard of earth trodden by tanks, filling its hexagon inside the fence."""
    scene.flat(lambda p: _tank_lay(p, _tank_ground(TANK_YARD_INSET), "earth", seed=seed))


def _tank_oval(
    cu: float, cv: float, ru: float, rv: float, turn: float, count: int = 48
) -> list[tuple[float, float]]:
    """Points round an oval on the ground centred at (cu, cv), `ru` and `rv` across its two
    ways, turned `turn` radians."""
    c, s = math.cos(turn), math.sin(turn)
    out = []
    for k in range(count):
        t = k * math.tau / count
        a, b = ru * math.cos(t), rv * math.sin(t)
        out.append((cu + a * c - b * s, cv + a * s + b * c))
    return out


def _tank_ruts(
    p: Painter, line: list[tuple[float, float]], colour: RGB, closed: bool = True
) -> None:
    """A pair of tank-track ruts along `line` on the ground, 2.9 m apart."""
    count = len(line)
    for side in (-1.45, 1.45):
        points = []
        for k in range(count):
            a, b = line[(k - 1) % count], line[(k + 1) % count]
            if not closed:
                a, b = line[max(0, k - 1)], line[min(count - 1, k + 1)]
            du, dv = b[0] - a[0], b[1] - a[1]
            length = math.hypot(du, dv) or 1.0
            u, v = line[k]
            points.append(_tank_at(u - dv / length * side, v + du / length * side))
        if closed:
            points.append(points[0])
        for q0, q1 in itertools.pairwise(points):
            _bar(p, q0, q1, 0.55 * M, colour)
            _bar(p, q0, q1, 0.18 * M, shade(colour, 0.78))


def _tank_puddle(p: Painter, u: float, v: float, ru: float, rv: float, seed: int) -> None:
    """A muddy puddle on the ground with the sky glinting in it."""
    rng = random.Random(seed)
    edge = [
        _tank_at(u + ru * r * math.cos(t), v + rv * r * math.sin(t))
        for t, r in ((t, rng.uniform(0.8, 1.15)) for t in _tank_turns(12))
    ]
    p.polygon(edge, shade(TANK_WET_MUD, 0.9))
    inner = [
        (x * 0.82 + _tank_at(u, v)[0] * 0.18, y * 0.82 + _tank_at(u, v)[1] * 0.18) for x, y in edge
    ]
    p.polygon(inner, TANK_WATER)
    x, y = _tank_at(u - ru * 0.25, v + rv * 0.2)
    p.blob(x - ru * 0.35 * M, y - 0.1 * M, x + ru * 0.35 * M, y + 0.1 * M, shade(TANK_WATER, 1.35))


def _tank_test_track(
    scene: _TankScene,
    cu: float,
    cv: float,
    ru: float,
    rv: float,
    turn: float,
    seed: int,
) -> list[tuple[float, float]]:
    """A muddy test track round an oval, 6 m wide, churned into ruts with puddles standing in
    them, the grass of the map inside it; returns points along its middle."""
    middle = _tank_oval(cu, cv, ru, rv, turn)
    rng = random.Random(seed)

    def draw(p: Painter) -> None:
        _tank_lay(p, _tank_oval(cu, cv, ru + 3.4, rv + 3.4, turn), "mud", fray=0.4, seed=seed)
        _tank_unlay(p, _tank_oval(cu, cv, ru - 3.5, rv - 3.5, turn), 0.3)
        _tank_ruts(p, middle, TANK_WET_MUD)
        for k in range(0, len(middle), 7):
            u, v = middle[(k + seed) % len(middle)]
            _tank_puddle(
                p,
                u + rng.uniform(-1, 1),
                v + rng.uniform(-1, 1),
                rng.uniform(1.0, 1.8),
                rng.uniform(0.7, 1.2),
                seed + k,
            )
        for _ in range(26):
            k = rng.randrange(len(middle))
            u, v = middle[k]
            x, y = _tank_at(u + rng.uniform(-2.6, 2.6), v + rng.uniform(-2.6, 2.6))
            r = rng.uniform(0.2, 0.45) * M
            p.blob(
                x - r, y - r / 2, x + r, y + r / 2, shade(TANK_MUD, rng.choice((0.7, 0.85, 1.2)))
            )

    scene.flat(draw)
    return middle


def _tank_test_lane(
    scene: _TankScene, u: float, v0: float, v1: float, hump: tuple[float, float], seed: int
) -> None:
    """A straight muddy test lane along v at `u` from `v0` to `v1`, rutted, with puddles in it
    and an earth hump `hump` (where it starts, how high) for tanks to drive over."""
    rng = random.Random(seed)
    start, high = hump

    def draw(p: Painter) -> None:
        lane = [(u - 3.8, v0), (u + 3.8, v0), (u + 3.8, v1), (u - 3.8, v1)]
        _tank_lay(p, lane, "mud", fray=0.6, seed=seed)
        _tank_ruts(p, [(u, v0 + 0.5), (u, v1 - 0.5)], TANK_WET_MUD, closed=False)
        for k in range(4):
            vv = v0 + (v1 - v0) * (k + 0.5) / 4
            if start - 2 < vv < start + 10:
                continue
            _tank_puddle(
                p,
                u + rng.uniform(-1.6, 1.6),
                vv,
                rng.uniform(1.0, 1.6),
                rng.uniform(0.7, 1.1),
                seed + k,
            )

    scene.flat(draw)
    profile = [(start, 0.0), (start + 4.5, high), (start + 6.5, high), (start + 11.0, 0.0)]

    def mound(p: Painter) -> None:
        _tank_loft(
            p,
            [(u - 3.6, b, h) for b, h in profile],
            [(u + 3.6, b, h) for b, h in profile],
            shade(TANK_MUD, 1.05),
            0.7,
        )
        for k in range(1, 6):
            b = start + 6.5 + 4.5 * k / 6
            _bar(
                p,
                _tank_at(u - 3.4, b, high * (1 - k / 6)),
                _tank_at(u + 3.4, b, high * (1 - k / 6)),
                0.08 * M,
                shade(TANK_MUD, 0.8),
            )
        _tank_ruts(p, [(u, start + 4.5), (u, start + 6.5)], shade(TANK_WET_MUD, 1.1), closed=False)

    scene.put((u - 3.6, u + 3.6, start, start + 11.0, 0.0, high), mound)


def _tank_churning(
    scene: _TankScene,
    line: list[tuple[float, float]],
    at: int,
    seed: int,
    ahead: int = 1,
    z: float = 0.0,
    pitch: float = 0.0,
) -> None:
    """A tank driving along `line` at its point `at`, `z` up and pitched `pitch`, spraying mud
    from its tracks and blowing a puff of exhaust."""
    u, v = line[at]
    nu, nv = line[(at + ahead) % len(line)]
    heading = math.atan2(nv - v, nu - u)
    c, s = math.cos(heading), math.sin(heading)
    box = _tank_model_box(u, v, heading, z)
    rng = random.Random(seed)

    def draw(p: Painter) -> None:
        for _ in range(9):
            a = -3.6 - rng.uniform(0, 2.2)
            b = rng.choice((-1.5, 1.5)) + rng.uniform(-0.4, 0.4)
            h = rng.uniform(0.2, 1.6)
            x, y = _tank_at(u + a * c - b * s, v + a * s + b * c, h + z - 3.6 * math.sin(pitch))
            r = rng.uniform(0.12, 0.3) * M
            p.blob(x - r, y - r, x + r, y + r, shade(TANK_MUD, rng.choice((0.7, 0.85))))
        _tank_model(p, u, v, heading, mud=0.7, seed=seed, z=z, pitch=pitch)
        _tank_exhaust(p, *_tank_at(u - 3.3 * c, v - 3.3 * s, 2.2 + z - 3.3 * math.sin(pitch)))

    scene.put(
        box,
        draw,
        (box[0] + 0.6, box[1] - 0.6, box[2] + 0.6, box[3] - 0.6, 0, 2.0 + z),
        20.0 if z else 0.0,
    )


def _tank_exhaust(p: Painter, x: float, y: float) -> None:
    """A puff of grey diesel exhaust drifting up and back from (x, y)."""
    layer = _tank_layer(p)
    for k, r in enumerate((0.6, 0.9, 1.2)):
        cx, cy = x - k * 0.7 * M, y - k * 1.0 * M
        layer.blob(
            cx - r * M,
            cy - r * M,
            cx + r * M,
            cy + r * M,
            (108, 106, 104) if k % 2 else (128, 126, 124),
        )
    _tank_merge(p, layer, None, 0.55)


def _tank_siding(scene: _TankScene, u0: float, u1: float, v: float) -> None:
    """A siding along u from `u0` to `u1` at `v`: a ballast bed, sleepers and two rails."""

    def draw(p: Painter) -> None:
        bed = [(u0, v - 1.9), (u1, v - 1.9), (u1, v + 1.9), (u0, v + 1.9)]
        p.polygon(
            [(x, y + 0.25) for x, y in (_tank_at(a, b) for a, b in bed)], shade(TANK_BALLAST, 0.7)
        )
        _tank_flat(p, bed, TANK_BALLAST)
        k = u0 + 0.35
        while k < u1:
            _bar(p, _tank_at(k, v - 1.3), _tank_at(k, v + 1.3), 0.24 * M, TANK_SLEEPER)
            k += 0.7
        for side in (-0.72, 0.72):
            _bar(
                p, _tank_at(u0, v + side), _tank_at(u1, v + side), 0.16 * M, shade(TANK_RAIL, 0.55)
            )
            _bar(p, _tank_at(u0, v + side, 0.12), _tank_at(u1, v + side, 0.12), 0.09 * M, TANK_RAIL)

    scene.flat(draw)


def _tank_buffer_stop(scene: _TankScene, u: float, v: float) -> None:
    """A buffer stop closing a siding at `u`, facing +u."""

    def draw(p: Painter) -> None:
        _tank_block(p, (u, u + 0.8, v - 1.4, v + 1.4, 0, 0.9), shade(TANK_SLEEPER, 1.2))
        _tank_block(p, (u + 0.8, u + 1.0, v - 1.4, v + 1.4, 0.6, 1.2), TANK_BARRIER)

    scene.put((u, u + 1.0, v - 1.4, v + 1.4, 0, 1.2), draw)


def _tank_flat_wagon(
    scene: _TankScene, u: float, v: float, load: str = "tank", seed: int = 1
) -> None:
    """A bogie flat wagon 14 m long on the siding at (u, v), its deck of planks on a steel frame,
    carrying a tank chained down to it, a bare hull or nothing."""
    deck = 1.3

    def wagon(p: Painter) -> None:
        for a in (-4.6, 4.6):
            _tank_block(p, (u + a - 1.3, u + a + 1.3, v - 1.0, v + 1.0, 0.15, 0.95), (52, 52, 54))
            for b in (-0.9, 0.9):
                x, y = _tank_at(u + a + b, v - 1.02, 0.5)
                p.ellipse(x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.42 * M, (70, 70, 72))
                p.blob(x - 0.15 * M, y - 0.15 * M, x + 0.15 * M, y + 0.15 * M, (150, 150, 154))
        frame = shade(TANK_GUNMETAL, 0.85)
        _tank_block(p, (u - 7, u + 7, v - 1.5, v + 1.5, 0.95, deck), frame, TANK_DECK)
        k = u - 6.6
        while k < u + 7:
            _bar(
                p,
                _tank_at(k, v - 1.5, deck),
                _tank_at(k, v + 1.5, deck),
                0.04 * M,
                shade(TANK_DECK, 0.75),
            )
            k += 0.6
        for b in (-0.75, 0.75):
            _tank_block(p, (u + 7, u + 7.4, v + b - 0.18, v + b + 0.18, 0.9, 1.2), (60, 60, 62))
        for k in range(5):
            x0, y0 = _tank_at(u - 6 + k * 3, v - 1.5, deck)
            _bar(p, (x0, y0), (x0, y0 + 0.5 * M), 0.1 * M, shade(frame, 0.7))

    scene.put((u - 7.4, u + 7.4, v - 1.5, v + 1.5, 0.0, deck), wagon)
    if load == "none":
        return
    tank_box = (u - 3.6, u + 3.6, v - 1.8, v + 1.8, deck, deck + 3.0)

    def tank(p: Painter) -> None:
        _tank_model(
            p,
            u + 0.4,
            v,
            0.0,
            z=deck,
            mud=0.0,
            turret=load == "tank",
            seed=seed,
            traverse=math.pi if seed % 2 else 0.0,
        )
        chain = (46, 46, 48)
        for a, a1 in ((-3.0, -4.4), (2.6, 4.0), (-1.0, -2.0), (1.0, 2.0)):
            top = _tank_at(u + 0.4 + a, v - 1.75, deck + 0.9)
            foot = _tank_at(u + 0.4 + a1, v - 1.5, deck)
            _tank_hair(p, [top, foot], chain)

    scene.put(tank_box, tank, False)


def _tank_loading_ramp(
    scene: _TankScene, foot: float, end: float, v: float, deck: float = 1.3
) -> None:
    """An end-loading ramp of concrete at the end of a siding: a slope rising from the ground
    at `foot` to a platform at the wagons' deck height ending against them at `end`, kerbed
    along its sides and its edge striped."""
    slope = foot + (end - foot) * 0.55
    u0, u1 = min(foot, end), max(foot, end)

    def draw(p: Painter) -> None:
        side = [(foot, 0.0), (slope, deck), (end, deck), (end, 0.0)]
        _tank_loft(
            p, [(a, v - 2.6, h) for a, h in side], [(a, v + 2.6, h) for a, h in side], TANK_CONCRETE
        )
        for k in range(1, 9):
            a = foot + (slope - foot) * k / 9
            h = deck * k / 9
            _bar(
                p,
                _tank_at(a, v - 2.5, h),
                _tank_at(a, v + 2.5, h),
                0.08 * M,
                shade(TANK_CONCRETE, 0.78),
            )
        for b in (-2.6, 2.6):
            kerb = [
                (foot, 0.0),
                (slope, deck + 0.25),
                (end, deck + 0.25),
                (end, deck),
                (slope, deck),
            ]
            _tank_loft(
                p,
                [(a, v + b - 0.12, h) for a, h in kerb],
                [(a, v + b + 0.12, h) for a, h in kerb],
                (88, 90, 92),
                0.5,
            )
        edge = end - 0.25 if end > foot else end + 0.25
        for k in range(6):
            a, b = v - 2.5 + k * 5.0 / 6, v - 2.5 + (k + 0.5) * 5.0 / 6
            _bar(p, _tank_at(edge, a, deck), _tank_at(edge, b, deck), 0.3 * M, TANK_HAZARD)

    scene.put((u0, u1, v - 2.7, v + 2.7, 0.0, deck), draw)


def _tank_gantry(
    scene: _TankScene,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    at: float,
    high: float,
    hook: float,
    load: str = "turret",
) -> None:
    """A gantry crane on rails along u from `u0` to `u1`, standing at `at`: an A-frame leg at
    each end of a double box girder spanning `v0` to `v1` `high` up, ochre with hazard stripes,
    a trolley with its cab on the girder and a turret or hull hanging from its hook over `hook`."""

    def rails(p: Painter) -> None:
        for v in (v0, v1):
            _bar(
                p, _tank_at(u0, v - 0.2), _tank_at(u1, v - 0.2), 0.5 * M, shade(TANK_CONCRETE, 0.85)
            )
            _bar(p, _tank_at(u0, v), _tank_at(u1, v), 0.12 * M, TANK_RAIL)

    scene.flat(rails)
    for v in (v0, v1):

        def leg(p: Painter, v: float = v) -> None:
            _tank_block(p, (at - 2.2, at + 2.2, v - 0.5, v + 0.5, 0.0, 0.8), shade(TANK_CRANE, 0.7))
            for a in (-1.8, 1.8):
                post = [
                    (at + a - 0.3, v - 0.3),
                    (at + a + 0.3, v - 0.3),
                    (at + a + 0.3, v + 0.3),
                    (at + a - 0.3, v + 0.3),
                ]
                head = [
                    (at + a * 0.25 - 0.3, v - 0.3),
                    (at + a * 0.25 + 0.3, v - 0.3),
                    (at + a * 0.25 + 0.3, v + 0.3),
                    (at + a * 0.25 - 0.3, v + 0.3),
                ]
                _tank_loft(
                    p,
                    [(q[0], q[1], 0.8) for q in post],
                    [(q[0], q[1], high - 1.4) for q in head],
                    TANK_CRANE,
                )
            _tank_block(
                p,
                (at - 1.2, at + 1.2, v - 0.3, v + 0.3, high * 0.45, high * 0.45 + 0.4),
                TANK_CRANE,
            )
            _tank_hazard(p, lambda s, z: _tank_at(at - 2.2 + s, v - 0.5, z), 0, 4.4, 0.2, 0.8, 1.0)

        scene.put((at - 2.2, at + 2.2, v - 0.5, v + 0.5, 0.0, high - 1.4), leg)
    span = (at - 1.3, at + 1.3, v0 - 1.2, v1 + 1.2, high - 1.4, high)

    def girder(p: Painter) -> None:
        for a in (-1.3, 0.5):
            _tank_block(p, (at + a, at + a + 0.8, v0 - 1.2, v1 + 1.2, high - 1.4, high), TANK_CRANE)
            _tank_hazard(
                p,
                lambda s, z, a=a: _tank_at(at + a + s, v0 - 1.2, z),
                0,
                0.8,
                high - 1.4,
                high,
                1.0,
            )
        _tank_block(
            p,
            (at - 1.4, at + 1.4, hook - 1.3, hook + 1.3, high, high + 0.9),
            shade(TANK_CRANE, 0.9),
        )
        _tank_block(
            p,
            (at - 1.0, at + 1.0, v0 + 1.0, v0 + 3.0, high - 3.2, high - 1.4),
            shade(TANK_CRANE, 0.95),
        )
        x0, y0 = _tank_at(at - 1.0, v0 + 1.0, high - 2.9)
        x1, y1 = _tank_at(at + 1.0, v0 + 1.0, high - 2.9)
        p.polygon(
            [(x0, y0), (x1, y1), (x1, y1 - 1.1 * M), (x0, y0 - 1.1 * M)], shade(TANK_GLASS, 1.3)
        )

    scene.put(span, girder)
    drop = 5.0 if load == "turret" else 4.6

    def hanging(p: Painter) -> None:
        for b in (-0.5, 0.5):
            _tank_hair(
                p,
                [_tank_at(at, hook + b, high - 1.4), _tank_at(at, hook + b * 0.3, drop + 1.6)],
                (40, 40, 42),
            )
        _tank_block(
            p, (at - 0.4, at + 0.4, hook - 0.4, hook + 0.4, drop + 1.2, drop + 1.7), (60, 60, 62)
        )
        for a, b in ((-0.9, -0.7), (0.9, -0.7), (0.9, 0.7), (-0.9, 0.7)):
            _tank_hair(
                p,
                [
                    _tank_at(at, hook, drop + 1.2),
                    _tank_at(at + a, hook + b, drop - 0.3 if load == "turret" else drop - 1.8),
                ],
                (40, 40, 42),
            )
        if load == "turret":
            _tank_model(
                p,
                at + 0.3,
                hook,
                math.pi / 2,
                TANK_PRIMER,
                z=drop - 2.62,
                mud=0,
                body=False,
                seed=5,
            )
        elif load == "tank":
            _tank_model(p, at, hook, 0.0, TANK_OLIVE, z=drop - 1.8, mud=0, seed=5, traverse=math.pi)
        else:
            _tank_model(p, at, hook, 0.0, TANK_PRIMER, z=drop - 1.8, mud=0, turret=False, seed=5)

    scene.put(
        (at - 3.5, at + 3.5, hook - 2, hook + 2, drop - 1.8, high - 1.5),
        hanging,
        (at - 1.5, at + 1.5, hook - 1.2, hook + 1.2, 0, 0.5),
    )


def _tank_hull_on_blocks(scene: _TankScene, u: float, v: float, heading: float, seed: int) -> None:
    """A bare welded hull in grey primer on timber blocks, waiting for its turret."""
    box = _tank_model_box(u, v, heading, 0.0, 0.0)

    def draw(p: Painter) -> None:
        for a in (-2.2, 2.2):
            c, s = math.cos(heading), math.sin(heading)
            cu, cv = u + a * c, v + a * s
            _tank_block(
                p, (cu - 0.6, cu + 0.6, cv - 0.6, cv + 0.6, 0, 0.3), shade((150, 112, 74), 0.9)
            )
        _tank_model(p, u, v, heading, TANK_PRIMER, z=0.3, mud=0, turret=False, seed=seed)

    scene.put((box[0], box[1], box[2], box[3], 0, 2.2), draw)


def _tank_turret_on_stand(scene: _TankScene, u: float, v: float, heading: float, seed: int) -> None:
    """A turret in grey primer set on a low steel stand, its gun fitted."""

    def draw(p: Painter) -> None:
        _tank_block(p, (u - 1.1, u + 1.1, v - 1.1, v + 1.1, 0, 0.7), shade(TANK_GUNMETAL, 0.9))
        _tank_model(
            p,
            u + 0.3 * math.cos(heading),
            v + 0.3 * math.sin(heading),
            heading,
            TANK_PRIMER,
            z=0.7 - 1.8,
            mud=0,
            body=False,
            seed=seed,
        )

    c, s = math.cos(heading), math.sin(heading)
    tip = (u + 6.3 * c, v + 6.3 * s)
    scene.put(
        (
            min(u - 2.2, tip[0]),
            max(u + 2.2, tip[0]),
            min(v - 2.2, tip[1]),
            max(v + 2.2, tip[1]),
            0,
            1.6,
        ),
        draw,
        (u - 2, u + 2, v - 1.5, v + 1.5, 0, 1.5),
    )


def _tank_sentry(p: Painter, u: float, v: float, coat: RGB = (84, 92, 58)) -> None:
    """A soldier 1.8 m tall standing at (u, v), in a helmet."""
    x, y = _tank_at(u, v)
    _bar(p, (x - 0.12 * M, y), (x - 0.12 * M, y - 0.85 * M), 0.2 * M, shade(coat, 0.7))
    _bar(p, (x + 0.12 * M, y), (x + 0.12 * M, y - 0.85 * M), 0.2 * M, shade(coat, 0.6))
    p.polygon(
        [
            (x - 0.3 * M, y - 0.8 * M),
            (x + 0.3 * M, y - 0.8 * M),
            (x + 0.26 * M, y - 1.5 * M),
            (x - 0.26 * M, y - 1.5 * M),
        ],
        coat,
    )
    p.blob(x - 0.14 * M, y - 1.75 * M, x + 0.14 * M, y - 1.45 * M, (222, 180, 150))
    p.blob(x - 0.19 * M, y - 1.85 * M, x + 0.19 * M, y - 1.62 * M, shade(coat, 0.75))


def _tank_gate(
    scene: _TankScene, u: float, v: float, along: tuple[float, float], wide: float = 7.5
) -> None:
    """A guarded gate in the fence at (u, v), the fence running `along` there: concrete gate
    posts either side of the road, a red and white barrier lowered across it just inside, a
    sentry box with a pitched roof beside it and a sentry standing by."""
    du, dv = along
    length = math.hypot(du, dv)
    du, dv = du / length, dv / length
    nu, nv = -dv, du
    if nu * -u + nv * -v < 0:
        nu, nv = -nu, -nv
    for side in (-1, 1):
        pu, pv = u + side * du * (wide / 2 + 0.5), v + side * dv * (wide / 2 + 0.5)
        scene.put(
            (pu - 0.5, pu + 0.5, pv - 0.5, pv + 0.5, 0, 3.0),
            lambda p, pu=pu, pv=pv: _tank_block(
                p,
                (pu - 0.5, pu + 0.5, pv - 0.5, pv + 0.5, 0, 3.0),
                TANK_CONCRETE,
                shade(TANK_CONCRETE, 1.1),
            ),
        )
    bu, bv = u - du * (wide / 2 + 0.2) + nu * 1.6, v - dv * (wide / 2 + 0.2) + nv * 1.6
    eu, ev = bu + du * (wide + 0.2), bv + dv * (wide + 0.2)

    def barrier(p: Painter) -> None:
        _tank_block(p, (bu - 0.3, bu + 0.3, bv - 0.3, bv + 0.3, 0, 1.1), (60, 60, 62))
        a, b = _tank_at(bu, bv, 1.0), _tank_at(eu, ev, 1.0)
        for k in range(8):
            t0, t1 = k / 8, (k + 1) / 8
            _bar(
                p,
                (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1),
                0.22 * M,
                TANK_BARRIER if k % 2 == 0 else TANK_TRIM,
            )
        _tank_block(p, (eu - 0.15, eu + 0.15, ev - 0.15, ev + 0.15, 0, 0.9), (60, 60, 62))

    scene.put(
        (min(bu, eu) - 0.3, max(bu, eu) + 0.3, min(bv, ev) - 0.3, max(bv, ev) + 0.3, 0, 1.2),
        barrier,
    )
    su, sv = u - du * (wide / 2 + 2.8) + nu * 3.2, v - dv * (wide / 2 + 2.8) + nv * 3.2

    def sentry(p: Painter) -> None:
        _tank_block(p, (su - 1.0, su + 1.0, sv - 1.0, sv + 1.0, 0, 2.5), (196, 184, 146))
        _tank_block(p, (su - 1.0, su + 1.0, sv - 1.0, sv + 1.0, 0, 0.3), shade(TANK_CONCRETE, 0.8))
        x0, y0 = _tank_at(su - 0.6, sv - 1.0, 1.3)
        x1, y1 = _tank_at(su + 0.6, sv - 1.0, 1.3)
        p.polygon(
            [(x0, y0), (x1, y1), (x1, y1 - 0.8 * M), (x0, y0 - 0.8 * M)], shade(TANK_GLASS, 1.2)
        )
        x0, y0 = _tank_at(su + 1.0, sv - 0.5, 2.1)
        x1, y1 = _tank_at(su + 1.0, sv + 0.5, 2.1)
        p.polygon(
            [(x0, y0), (x1, y1), (x1, y1 + 2.0 * M), (x0, y0 + 2.0 * M)], shade(TANK_INTERIOR, 1.3)
        )
        roof = [
            (su - 1.25, sv - 1.25),
            (su + 1.25, sv - 1.25),
            (su + 1.25, sv + 1.25),
            (su - 1.25, sv + 1.25),
        ]
        _tank_loft(
            p,
            [(a, b, 2.5) for a, b in roof],
            [(su + (a - su) * 0.2, sv + (b - sv) * 0.2, 3.3) for a, b in roof],
            (70, 78, 50),
        )
        _tank_sentry(p, su + 1.9, sv - 1.6)

    scene.put((su - 1.3, su + 2.4, sv - 2.0, sv + 1.3, 0, 3.3), sentry)


def _tank_fence(
    scene: _TankScene,
    ground: list[tuple[float, float]],
    gaps: list[tuple[float, float, float]] = (),
) -> None:
    """A security fence round the works on the edge of its ground: steel posts every 3 m, chain
    link between them and barbed wire along the top, left open `half` either side of each of
    `gaps` (u, v, half) on it."""
    for (u0, v0), (u1, v1) in zip(ground, ground[1:] + ground[:1], strict=True):
        length = math.hypot(u1 - u0, v1 - v0)
        runs = [(0.0, 1.0)]
        for gu, gv, half in gaps:
            t = ((gu - u0) * (u1 - u0) + (gv - v0) * (v1 - v0)) / length**2
            off = abs((u1 - u0) * (gv - v0) - (v1 - v0) * (gu - u0)) / length
            if 0 < t < 1 and off < 2.5:
                runs = [(0.0, t - half / length), (t + half / length, 1.0)]
        for r0, r1 in runs:
            count = max(1, round((r1 - r0) * length / 3))
            for k in range(count):
                t0, t1 = r0 + (r1 - r0) * k / count, r0 + (r1 - r0) * (k + 1) / count
                a = (u0 + (u1 - u0) * t0, v0 + (v1 - v0) * t0)
                b = (u0 + (u1 - u0) * t1, v0 + (v1 - v0) * t1)
                last = k == count - 1

                def panel(
                    p: Painter,
                    a: tuple[float, float] = a,
                    b: tuple[float, float] = b,
                    last: bool = last,
                ) -> None:
                    mesh = [
                        _tank_at(*a, 0.1),
                        _tank_at(*b, 0.1),
                        _tank_at(*b, 2.2),
                        _tank_at(*a, 2.2),
                    ]
                    layer = _tank_layer(p)
                    layer.polygon(mesh, (70, 74, 70))
                    _tank_merge(p, layer, None, 0.28)
                    for z in (0.15, 2.2, 2.45, 2.7):
                        _tank_hair(p, [_tank_at(*a, z), _tank_at(*b, z)], (66, 68, 66))
                    for q in (a, b) if last else (a,):
                        _bar(p, _tank_at(*q), _tank_at(*q, 2.75), 0.1 * M, (92, 96, 98))

                us, vs = (a[0], b[0]), (a[1], b[1])
                scene.put((min(us), max(us) + 0.05, min(vs), max(vs) + 0.05, 0, 2.8), panel, False)


def _tank_on_edge(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    """The point `t` of the way from `a` to `b`."""
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def _tank_office(
    scene: _TankScene, u0: float, u1: float, v0: float, v1: float, storeys: int = 2
) -> None:
    """The works office: a flat-roofed block of buff render, rows of windows, a canopy over its
    door and a flagpole flying a red flag on its roof."""
    high = 3.4 * storeys + 0.6
    render = (200, 188, 152)

    def draw(p: Painter) -> None:
        _tank_block(p, (u0, u1, v0, v1, 0, high), render, shade(TANK_CONCRETE, 0.85))
        for face, span, tone in (
            (lambda s, z: _tank_at(u0 + s, v0, z), u1 - u0, 1.0),
            (lambda s, z: _tank_at(u1, v0 + s, z), v1 - v0, 0.8),
        ):
            p.polygon(
                [face(0, 0), face(span, 0), face(span, 0.6), face(0, 0.6)],
                shade(TANK_CONCRETE, tone * 0.8),
            )
            for st in range(storeys):
                z = 1.0 + st * 3.4
                count = max(1, round(span / 2.4))
                for k in range(count):
                    s = (k + 0.5) * span / count
                    p.polygon(
                        [
                            face(s - 0.6, z),
                            face(s + 0.6, z),
                            face(s + 0.6, z + 1.5),
                            face(s - 0.6, z + 1.5),
                        ],
                        shade(TANK_GLASS, tone * 1.2),
                    )
                    _bar(
                        p,
                        face(s - 0.7, z - 0.1),
                        face(s + 0.7, z - 0.1),
                        0.12 * M,
                        shade(TANK_TRIM, tone),
                    )
            p.polygon(
                [face(0, high - 0.5), face(span, high - 0.5), face(span, high), face(0, high)],
                shade(render, tone * 0.85),
            )
        mid = (u0 + u1) / 2
        p.polygon(
            [
                _tank_at(mid - 1, v0, 0),
                _tank_at(mid + 1, v0, 0),
                _tank_at(mid + 1, v0, 2.4),
                _tank_at(mid - 1, v0, 2.4),
            ],
            shade(TANK_INTERIOR, 1.4),
        )
        _tank_block(p, (mid - 1.6, mid + 1.6, v0 - 1.4, v0, 2.6, 2.85), shade(TANK_CONCRETE, 0.9))
        fx, fy = _tank_at(u0 + 1.5, (v0 + v1) / 2, high)
        _bar(p, (fx, fy), (fx, fy - 6 * M), 0.12 * M, (200, 200, 204))
        p.polygon(
            [
                (fx, fy - 6 * M),
                (fx + 2.4 * M, fy - 5.6 * M),
                (fx + 2.2 * M, fy - 4.6 * M),
                (fx, fy - 4.8 * M),
            ],
            (196, 46, 42),
        )

    scene.put((u0, u1, v0 - 1.4, v1, 0, high), draw)


def _tank_cylinder(
    p: Painter, u0: float, u1: float, v: float, z: float, r: float, colour: RGB
) -> None:
    """A horizontal cylinder lying along u from `u0` to `u1`, its axis at (v, z)."""
    ring = [(v + r * math.cos(t), z + r * math.sin(t)) for t in _tank_turns(16)]
    _tank_loft(p, [(u0, a, b) for a, b in ring], [(u1, a, b) for a, b in ring], colour, 0, False)
    _tank_loft(p, [(u1 - 0.01, a, b) for a, b in ring], [(u1, a, b) for a, b in ring], colour, 0.7)


def _tank_fuel_point(scene: _TankScene, u: float, v: float) -> None:
    """Two diesel tanks lying on concrete cradles, olive with a white band, and a pump."""
    for k in range(2):
        cv = v + k * 3.4

        def draw(p: Painter, cv: float = cv) -> None:
            for a in (u - 2.2, u + 2.2):
                _tank_block(p, (a - 0.4, a + 0.4, cv - 1.1, cv + 1.1, 0, 0.7), TANK_CONCRETE)
            _tank_cylinder(p, u - 3.6, u + 3.6, cv, 1.8, 1.2, (88, 98, 62))
            ring = [(cv + 1.22 * math.cos(t), 1.8 + 1.22 * math.sin(t)) for t in _tank_turns(16)]
            _tank_loft(
                p,
                [(u + 1.2, a, b) for a, b in ring],
                [(u + 1.7, a, b) for a, b in ring],
                (220, 218, 206),
                0,
                False,
            )
            _tank_loft(
                p,
                [(u - 3.0, a, b) for a, b in ring],
                [(u - 2.7, a, b) for a, b in ring],
                shade((88, 98, 62), 0.8),
                0,
                False,
            )

        scene.put((u - 3.4, u + 3.4, cv - 1.4, cv + 1.4, 0, 3.2), draw)
    pu, pv = u + 5.5, v - 1.0

    def pump(p: Painter) -> None:
        _tank_block(p, (pu - 1.4, pu + 1.4, pv - 0.8, pv + 0.8, 0, 0.25), TANK_CONCRETE)
        _tank_block(
            p, (pu - 0.4, pu + 0.4, pv - 0.3, pv + 0.3, 0.25, 1.9), (176, 44, 40), (210, 208, 200)
        )

    scene.put((pu - 1.4, pu + 1.4, pv - 0.8, pv + 0.8, 0, 1.9), pump)


def _tank_drums(
    scene: _TankScene, u: float, v: float, rows: int, cols: int, colour: RGB = (74, 86, 56)
) -> None:
    """Fuel drums standing in rows on a pallet."""
    for i in range(rows):
        for j in range(cols):
            cu, cv = u + i * 0.7, v + j * 0.7

            def draw(p: Painter, cu: float = cu, cv: float = cv) -> None:
                ring = [(cu + 0.3 * math.cos(t), cv + 0.3 * math.sin(t)) for t in _tank_turns(10)]
                _tank_loft(
                    p, [(a, b, 0.0) for a, b in ring], [(a, b, 0.9) for a, b in ring], colour, 0.55
                )
                _bar(
                    p,
                    _tank_at(cu - 0.3, cv, 0.45),
                    _tank_at(cu, cv - 0.3, 0.45),
                    0.05 * M,
                    shade(colour, 0.6),
                )

            scene.put((cu - 0.3, cu + 0.3, cv - 0.3, cv + 0.3, 0, 0.9), draw)


def _tank_crates(scene: _TankScene, u: float, v: float, rows: tuple[int, ...]) -> None:
    """Olive ammunition crates stacked on (u, v), stencilled in pale yellow."""
    for level, count in enumerate(rows):
        for k in range(count):
            cu = u + k * 1.25 + level * 0.6
            z = level * 0.55

            def draw(p: Painter, cu: float = cu, z: float = z) -> None:
                _tank_block(p, (cu, cu + 1.15, v, v + 0.7, z, z + 0.55), (96, 100, 64))
                _bar(
                    p,
                    _tank_at(cu + 0.3, v, z + 0.3),
                    _tank_at(cu + 0.85, v, z + 0.3),
                    0.08 * M,
                    (220, 200, 120),
                )

            scene.put((cu, cu + 1.15, v, v + 0.7, z, z + 0.55), draw)


def _tank_road(
    scene: _TankScene,
    points: list[tuple[float, float]],
    seed: int = 0,
    within: float = TANK_YARD_INSET,
) -> None:
    """An apron or road of kerbed concrete through `points` on the ground, kept `within` metres
    in from the edges of the cell: the way in through the gate runs out to the road round it."""
    scene.flat(lambda p: _tank_lay(p, points, "concrete", kerb=True, seed=seed, within=within))


def _tank_walkway(scene: _TankScene, u0: float, u1: float, v: float) -> None:
    """A yellow line painted along the apron, marking the walkway along a hall's front."""
    scene.flat(
        lambda p: _bar(p, _tank_at(u0, v), _tank_at(u1, v), 0.18 * M, shade(TANK_HAZARD, 0.95))
    )


TANK_PINE: tuple[RGB, RGB, RGB] = ((34, 58, 38), (52, 84, 54), (76, 110, 70))


def _tank_pine(scene: _TankScene, u: float, v: float, high: float = 11.0, seed: int = 0) -> None:
    """A spruce at its true size, `high` metres tall: a short trunk under tiers of dark
    needles, each lit on its left and its tip catching the light."""
    rng = random.Random(seed)
    wide = high * 0.21

    def draw(p: Painter) -> None:
        x, y = _tank_at(u, v)
        p.blob(
            x - wide * 0.9 * M,
            y - wide * 0.35 * M,
            x + wide * 1.1 * M,
            y + wide * 0.4 * M,
            (62, 70, 40),
        )
        _bar(p, (x, y), (x, y - high * 0.3 * M), 0.35 * M, (88, 60, 38))
        tiers = 5
        for k in range(tiers):
            foot = high * (0.14 + 0.15 * k)
            top = foot + high * 0.32
            half = wide * (1 - k / (tiers + 0.6)) * rng.uniform(0.92, 1.06)
            dark, mid, light = TANK_PINE
            p.polygon(
                [
                    (x - half * M, y - foot * M),
                    (x, y - top * M),
                    (x + half * M, y - foot * M),
                    (x + half * 0.2 * M, y - (foot - 0.5) * M),
                ],
                mid,
                shade(dark, 0.9),
            )
            p.polygon(
                [
                    (x, y - top * M),
                    (x + half * M, y - foot * M),
                    (x + half * 0.2 * M, y - (foot - 0.5) * M),
                ],
                dark,
            )
            p.polygon(
                [
                    (x - half * 0.75 * M, y - (foot + 0.3) * M),
                    (x - 0.1 * M, y - (top - 0.5) * M),
                    (x - half * 0.2 * M, y - (foot + 0.1) * M),
                ],
                light,
            )

    scene.put(
        (u - wide, u + wide, v - wide, v + wide, 0, high),
        draw,
        (u - wide * 0.5, u + wide * 0.5, v - wide * 0.5, v + wide * 0.5, 0, high * 0.8),
    )


def _tank_floodlight(scene: _TankScene, u: float, v: float, high: float = 13.0) -> None:
    """A floodlight mast: a tapering steel pole on a concrete foot with a frame of four lamps
    at its head."""

    def draw(p: Painter) -> None:
        _tank_block(p, (u - 0.5, u + 0.5, v - 0.5, v + 0.5, 0, 0.5), TANK_CONCRETE)
        foot, head = _tank_at(u, v, 0.5), _tank_at(u, v, high)
        p.polygon(
            [
                (foot[0] - 0.22 * M, foot[1]),
                (foot[0] + 0.22 * M, foot[1]),
                (head[0] + 0.1 * M, head[1]),
                (head[0] - 0.1 * M, head[1]),
            ],
            (150, 154, 158),
            (90, 92, 96),
        )
        _bar(p, (head[0] - 1.2 * M, head[1]), (head[0] + 1.2 * M, head[1]), 0.15 * M, (90, 92, 96))
        for dx in (-1.0, -0.35, 0.35, 1.0):
            x, y = head[0] + dx * M, head[1] - 0.45 * M
            p.rect(x - 0.28 * M, y - 0.3 * M, x + 0.28 * M, y + 0.3 * M, (70, 72, 76))
            p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.15 * M, (240, 236, 210))

    scene.put(
        (u - 1.4, u + 1.4, v - 0.6, v + 0.6, 0, high + 0.8),
        draw,
        (u - 0.2, u + 0.2, v - 0.2, v + 0.2, 0, high),
    )


def _tank_vault(
    p: Painter, u0: float, u1: float, v0: float, v1: float, z: float, rise: float, seed: int
) -> None:
    """A barrel vault over a nave from `v0` to `v1`, springing `z` up and rising `rise` to its
    crown, running along u: sheeted in camouflage, ribbed every bay, a strip of roof lights
    along its crown, and closed at its end by an arched gable."""
    half = (v1 - v0) / 2
    radius = (half * half + rise * rise) / (2 * rise)
    low = z + rise - radius
    mid = (v0 + v1) / 2
    edge = math.asin(half / radius)

    def on(u: float, t: float) -> TankSpot:
        return u, mid + radius * math.sin(t), low + radius * math.cos(t)

    steps = 16
    turns = [-edge + 2 * edge * k / steps for k in range(steps + 1)]
    seen = [t for t in turns if math.cos(t) - math.sin(t) > 0.05]
    top = seen[-1]
    for t0, t1 in itertools.pairwise(turns):
        if t1 > top:
            break
        normal = (0.0, math.sin((t0 + t1) / 2), math.cos((t0 + t1) / 2))
        fill = _tank_lit(TANK_CAMO, normal)
        p.polygon(
            [
                _tank_at(*on(u0, t0)),
                _tank_at(*on(u1, t0)),
                _tank_at(*on(u1, t1)),
                _tank_at(*on(u0, t1)),
            ],
            fill,
        )
    clip = [_tank_at(*on(u0, t)) for t in turns if t <= top] + [
        _tank_at(*on(u1, t)) for t in reversed(turns) if t <= top
    ]

    def surface(s: float, a: float) -> Point:
        return _tank_at(*on(u0 + s, a / radius))

    rng = random.Random(seed)
    layer = _tank_layer(p)
    length, arc = u1 - u0, (top + edge) * radius
    for colour, cover, size in (
        (TANK_KHAKI, 0.32, 3.6),
        (TANK_BROWN, 0.25, 3.2),
        (TANK_BLACK, 0.1, 2.0),
    ):
        for _ in range(round(length * arc * cover / (size * size * 2.2))):
            s = rng.uniform(-size, length + size)
            a = rng.uniform(-edge * radius - size, top * radius + size)
            shape = _tank_blob(
                rng, s, a, size * rng.uniform(0.9, 1.5), size * rng.uniform(0.45, 0.75)
            )
            normal = (0.0, math.sin(a / radius), math.cos(a / radius))
            layer.polygon([surface(q, b) for q, b in shape], _tank_lit(colour, normal))
    _tank_merge(p, layer, clip)
    glass = _tank_lit(TANK_NORTH_LIGHT, (0, 0, 1))
    p.polygon(
        [
            _tank_at(*on(u0 + 1, -0.12)),
            _tank_at(*on(u1 - 1, -0.12)),
            _tank_at(*on(u1 - 1, 0.12)),
            _tank_at(*on(u0 + 1, 0.12)),
        ],
        glass,
        shade(glass, 0.6),
    )
    bays = round(length / 5)
    for k in range(bays + 1):
        u = u0 + length * k / bays
        points = [_tank_at(*on(u, t)) for t in turns if t <= top]
        for a, b in itertools.pairwise(points):
            _bar(p, a, b, 0.14 * M, shade(TANK_CAMO, 0.62))
    gable = [_tank_at(*on(u1, t)) for t in turns]
    p.polygon(gable, shade(TANK_CAMO, 0.8), shade(TANK_CAMO, 0.5))
    _tank_camo(
        p, lambda s, h: _tank_at(u1, v0 + s, h), (0, v1 - v0, z, z + rise), seed + 1, 0.8, 2.4
    )
    _bar(p, _tank_at(*on(u1, -edge)), _tank_at(*on(u1, edge)), 0.3 * M, shade(TANK_GUNMETAL, 0.85))
    for a, b in itertools.pairwise(gable):
        _bar(p, a, b, 0.22 * M, shade(TANK_GUNMETAL, 0.9))


def _tank_nave(
    scene: _TankScene,
    ground: tuple[float, float, float, float],
    high: float,
    rise: float,
    seed: int,
    aisle: float,
    door: _TankDoor,
    line: Callable[[Painter, float, float], None],
) -> None:
    """The high nave of the great assembly hall on `ground`, its walls `high` to the springing
    of a camouflaged barrel vault: a clerestory of tall windows over the aisle roofs `aisle`
    high, and at its end a gable wall with the greatest door of the works, open."""
    u0, u1, v0, v1 = ground
    length, depth = u1 - u0, v1 - v0

    def draw(p: Painter) -> None:
        def lit(s: float, z: float, o: float = 0.0) -> Point:
            return _tank_at(u0 + s, v0 - o, z)

        def end(s: float, z: float, o: float = 0.0) -> Point:
            return _tank_at(u1 + o, v0 + s, z)

        for face, span, tone, foot in ((lit, length, 1.0, aisle), (end, depth, 0.8, 0.0)):
            wall = shade(TANK_CAMO, tone)
            p.polygon(
                [face(0, foot), face(span, foot), face(span, high), face(0, high)],
                wall,
                shade(wall, 0.6),
            )
            _tank_camo(
                p,
                lambda s, z, face=face: face(s, z),
                (0, span, max(foot, 0.9), high),
                seed + (0 if face is lit else 5),
                tone,
                3.0,
            )
            _tank_ribs(p, lambda s, z, face=face: face(s, z), span, max(foot, 0.9), high)
            if face is lit:
                bays = round(span / 4.5)
                for k in range(bays):
                    s = (k + 0.5) * span / bays
                    _tank_glazing(
                        p,
                        lambda q, z, face=face: face(q, z),
                        s - 1.6,
                        s + 1.6,
                        aisle + 1.6,
                        high - 1.4,
                        tone,
                        0.8,
                    )
            else:
                p.polygon(
                    [face(0, 0), face(span, 0), face(span, 0.9), face(0, 0.9)],
                    shade(TANK_CONCRETE, tone * 0.92),
                )
                for s in (1.2, span - 1.2):
                    _tank_glazing(
                        p,
                        lambda q, z, face=face: face(q, z),
                        s - 0.9,
                        s + 0.9,
                        3,
                        high - 2,
                        tone,
                        0.9,
                    )
                _tank_wall_door(
                    p,
                    face,
                    door,
                    tone,
                    (-1.0, 0.0, 0.0),
                    partial(_tank_on_line, line, face, door.at),
                )
            bays = max(1, round(span / 6))
            for k in range(bays + 1):
                s = min(max(span * k / bays, 0.25), span - 0.25)
                p.polygon(
                    [
                        face(s - 0.3, foot, 0.12),
                        face(s + 0.3, foot, 0.12),
                        face(s + 0.3, high, 0.12),
                        face(s - 0.3, high, 0.12),
                    ],
                    shade(TANK_GUNMETAL, tone),
                )
            p.polygon(
                [
                    face(0, high - 0.8, 0.12),
                    face(span, high - 0.8, 0.12),
                    face(span, high, 0.12),
                    face(0, high, 0.12),
                ],
                shade(TANK_BLACK, tone * 1.2),
            )
        _tank_vault(p, u0, u1, v0, v1, high, rise, seed + 2)

    scene.put((u0, u1, v0, v1, 0.0, high + rise), draw)


def _tank_trench(scene: _TankScene, u0: float, u1: float, v0: float, v1: float, seed: int) -> None:
    """A wading trench dug across the test ground, its banks of churned mud and its muddy water
    rippled."""
    rng = random.Random(seed)

    def draw(p: Painter) -> None:
        bank = [
            (u0 - 1.2, v0 - 1.2),
            (u1 + 1.2, v0 - 1.2),
            (u1 + 1.2, v1 + 1.2),
            (u0 - 1.2, v1 + 1.2),
        ]
        _tank_lay(p, bank, "mud", fray=0.4, seed=seed)
        _tank_flat(p, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], shade(TANK_WET_MUD, 0.7))
        p.polygon(
            [_tank_at(u0, v1), _tank_at(u1, v1), _tank_at(u1, v1, -1.0), _tank_at(u0, v1, -1.0)],
            shade(TANK_WET_MUD, 0.55),
        )
        water = [
            (u0 + 0.3, v0 + 0.3),
            (u1 - 0.3, v0 + 0.3),
            (u1 - 0.3, v1 - 0.3),
            (u0 + 0.3, v1 - 0.3),
        ]
        _tank_flat(p, water, shade(TANK_WATER, 0.92), -0.3)
        for _ in range(14):
            u = rng.uniform(u0 + 1, u1 - 1)
            v = rng.uniform(v0 + 0.8, v1 - 0.8)
            _bar(
                p,
                _tank_at(u - 0.9, v, -0.3),
                _tank_at(u + 0.9, v, -0.3),
                0.08 * M,
                shade(TANK_WATER, 1.3),
            )

    scene.flat(draw)


def _tank_fording(scene: _TankScene, u: float, v: float, heading: float, seed: int) -> None:
    """A tank wading through the trench, sunk to its fenders, pushing a bow wave of foam."""
    c, s = math.cos(heading), math.sin(heading)
    box = _tank_model_box(u, v, heading)
    rng = random.Random(seed)

    def draw(p: Painter) -> None:
        _tank_model(p, u, v, heading, z=-0.95, mud=0.0, seed=seed)
        rim = []
        for t in _tank_turns(28):
            a, b = 4.0 * math.cos(t), 2.3 * math.sin(t)
            q = (u + a * c - b * s, v + a * s + b * c)
            if (q[0] - u) - (q[1] - v) >= -0.2:
                rim.append(q)
        rim.sort(key=lambda q: math.atan2(q[1] - v, q[0] - u))
        layer = _tank_layer(p)
        layer.polygon([_tank_at(a, b, -0.3) for a, b in rim], shade(TANK_WATER, 0.92))
        _tank_merge(p, layer, None, 0.9)
        for _ in range(16):
            t = rng.uniform(-1.4, 1.4)
            a, b = 3.9 * math.cos(t), 2.2 * math.sin(t)
            x, y = _tank_at(u + a * c - b * s, v + a * s + b * c, rng.uniform(-0.3, 0.6))
            r = rng.uniform(0.15, 0.4) * M
            p.blob(
                x - r,
                y - r * 0.7,
                x + r,
                y + r * 0.7,
                (226, 230, 226) if rng.random() < 0.6 else shade(TANK_WATER, 1.4),
            )

    scene.put(box, draw, (box[0] + 0.6, box[1] - 0.6, box[2] + 0.6, box[3] - 0.6, 0, 1.0))


def _tank_embankment(
    scene: _TankScene, u: float, foot: float, crest: float, high: float, wide: float = 7.0
) -> None:
    """An earth ramp on the test ground for tanks to climb: a slope from `foot` up to a short
    flat crest at `crest` `high` metres up, then a steep drop, scored with ruts."""
    way = 1 if crest > foot else -1
    profile = [(foot, 0.0), (crest, high), (crest + way * 2.5, high), (crest + way * 4.5, 0.0)]
    v0, v1 = min(q[0] for q in profile), max(q[0] for q in profile)

    def draw(p: Painter) -> None:
        _tank_loft(
            p,
            [(u - wide / 2, b, h) for b, h in profile],
            [(u + wide / 2, b, h) for b, h in profile],
            shade(TANK_MUD, 1.08),
            0.65,
        )
        for k in range(1, 8):
            b = foot + (crest - foot) * k / 8
            _bar(
                p,
                _tank_at(u - wide / 2 + 0.2, b, high * k / 8),
                _tank_at(u + wide / 2 - 0.2, b, high * k / 8),
                0.07 * M,
                shade(TANK_MUD, 0.82),
            )
        for side in (-1.45, 1.45):
            _bar(
                p,
                _tank_at(u + side, foot, 0.0),
                _tank_at(u + side, crest, high),
                0.55 * M,
                TANK_WET_MUD,
            )
            _bar(
                p,
                _tank_at(u + side, crest, high),
                _tank_at(u + side, crest + way * 2.5, high),
                0.55 * M,
                TANK_WET_MUD,
            )

    scene.put((u - wide / 2, u + wide / 2, v0, v1, 0.0, high), draw)


def _tank_watchtower(scene: _TankScene, u: float, v: float, high: float = 8.0) -> None:
    """A guard tower of steel on four splayed legs, braced, with a boarded cabin under a pitched
    roof, a searchlight on its rail and a ladder up one leg."""
    steel = (86, 92, 88)

    def draw(p: Painter) -> None:
        legs = [(-1.6, -1.6), (1.6, -1.6), (1.6, 1.6), (-1.6, 1.6)]
        for a, b in legs:
            _bar(
                p, _tank_at(u + a, v + b), _tank_at(u + a * 0.6, v + b * 0.6, high), 0.2 * M, steel
            )
        for h0, h1 in ((0.3, high * 0.5), (high * 0.5, high)):
            for (a0, b0), (a1, b1) in ((legs[0], legs[1]), (legs[1], legs[2])):
                k0, k1 = 1 - 0.4 * h0 / high, 1 - 0.4 * h1 / high
                _tank_hair(
                    p,
                    [
                        _tank_at(u + a0 * k0, v + b0 * k0, h0),
                        _tank_at(u + a1 * k1, v + b1 * k1, h1),
                    ],
                    steel,
                )
                _tank_hair(
                    p,
                    [
                        _tank_at(u + a1 * k0, v + b1 * k0, h0),
                        _tank_at(u + a0 * k1, v + b0 * k1, h1),
                    ],
                    steel,
                )
        cabin = (u - 1.4, u + 1.4, v - 1.4, v + 1.4, high, high + 2.2)
        _tank_block(p, (u - 1.6, u + 1.6, v - 1.6, v + 1.6, high - 0.2, high), shade(steel, 1.1))
        _tank_block(p, cabin, (150, 128, 90))
        for face, span in (
            (lambda s, z: _tank_at(u - 1.4 + s, v - 1.4, z), 2.8),
            (lambda s, z: _tank_at(u + 1.4, v - 1.4 + s, z), 2.8),
        ):
            p.polygon(
                [
                    face(0.3, high + 1.0),
                    face(span - 0.3, high + 1.0),
                    face(span - 0.3, high + 1.9),
                    face(0.3, high + 1.9),
                ],
                (54, 62, 72),
            )
        roof = [(u - 1.9, v - 1.9), (u + 1.9, v - 1.9), (u + 1.9, v + 1.9), (u - 1.9, v + 1.9)]
        _tank_loft(
            p,
            [(a, b, high + 2.2) for a, b in roof],
            [(u + (a - u) * 0.1, v + (b - v) * 0.1, high + 3.2) for a, b in roof],
            (72, 80, 52),
        )
        x, y = _tank_at(u + 1.6, v - 1.6, high + 0.5)
        p.ellipse(x - 0.35 * M, y - 0.35 * M, x + 0.35 * M, y + 0.35 * M, (60, 62, 64))
        p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, TANK_LAMP)

    scene.put(
        (u - 1.9, u + 1.9, v - 1.9, v + 1.9, 0.0, high + 3.2),
        draw,
        (u - 1.6, u + 1.6, v - 1.6, v + 1.6, 0, high + 3),
    )


def tank_factory() -> Sprite:
    """A tank works filling its cell: a long assembly hall and a shorter one meeting it in an
    L, both of corrugated sheeting painted in olive, khaki, brown and black camouflage under
    sawtooth roofs of glazed ridges, the great doors of the long one open on a tank on the line
    with the next rolling out onto the apron, a new tank churning round a muddy test track,
    two diesel tanks at a fuel point, a few spruces, and a fence round it all with a guarded
    gate and the office by it, flying a red flag."""
    p = Painter(72, 84, (36, 56))
    ground = _tank_ground(0.4)
    scene = _TankScene(ground)
    _tank_yard(scene, 1)
    _tank_road(scene, [(-17, -3), (20, -3), (20, 10), (-17, 10)])
    _tank_road(scene, [(-4.6, -36), (3.4, -36), (3.4, -3), (-4.6, -3)], 2, 0.4)
    line = _tank_test_track(scene, 17, -10, 8.5, 12.5, 0.0, 7)

    def on_line(q: Painter, u: float, v: float) -> None:
        _tank_model(q, u - 2.0, v + 3.9, -math.pi / 2, shade(TANK_OLIVE, 0.7), mud=0, seed=9)

    _tank_hall(
        scene,
        (-22, 18, 10, 24),
        11,
        6,
        11,
        (_TankDoor(14, open=False), _TankDoor(30)),
        line=on_line,
    )
    _tank_hall(
        scene,
        (-29, -17, -11.5, 7),
        9,
        2,
        21,
        (),
        (_TankDoor(9.5),),
        rise=2.8,
        line=lambda q, u, v: _tank_model(
            q, u - 3.7, v + 2.0, 0.0, shade(TANK_OLIVE, 0.7), mud=0, seed=2
        ),
    )
    _tank_put(scene, 8, 6.2, -math.pi / 2, seed=3, mud=0.0)
    _tank_churning(scene, line, 30, 4)
    _tank_fuel_point(scene, 24, 11)
    _tank_office(scene, -17, -9, -25, -18)
    fence = _tank_ground(0.9)
    gate = _tank_on_edge(fence[4], fence[3], 0.25)
    _tank_gate(scene, *gate, (fence[3][0] - fence[4][0], fence[3][1] - fence[4][1]))
    _tank_drums(scene, -14, -8, 2, 3)
    _tank_crates(scene, 2, -2, (3, 2))
    _tank_fence(scene, fence, [(*gate, 4.3)])
    _tank_walkway(scene, -16.5, 18, 8.6)
    for k, (u, v) in enumerate(((-23.0, -15.0), (-20.0, -18.0), (29.0, 1.5), (5.5, -26.3))):
        _tank_pine(scene, u, v, 10.0 + 1.5 * (k % 2), k)
    scene.render(p)
    return p.sprite()


def big_tank_factory() -> Sprite:
    """A bigger tank works filling its cell: a long, tall assembly hall in olive, khaki, brown and
    black camouflage under seven glazed sawtooth ridges, two of its great doors open on tanks on
    the line, a production yard where an ochre gantry crane lifts a turret over rows of bare
    hulls and turrets in grey primer, three new tanks lined up on the apron under floodlights,
    one in desert khaki, a siding where tanks stand chained down on flat wagons by a concrete
    end-loading ramp with the next tank waiting on it, a straight muddy test lane with a tank
    climbing its earth hump, and a fence round it all with a guarded gate."""
    p = Painter(72, 84, (36, 56))
    ground = _tank_ground(0.4)
    scene = _TankScene(ground)
    _tank_yard(scene, 3)
    _tank_road(scene, [(-13, -9), (19, -9), (19, 9), (-13, 9)])
    _tank_road(
        scene,
        [(-30, -19.5), (-8, -19.5), (-8, -9), (-13, -9), (-13, -13.5), (-30, -13.5)],
        seed=2,
    )
    _tank_road(scene, [(-29.5, -13), (-13.5, -13), (-13.5, 7.5), (-29.5, 7.5)], seed=4)

    def on_line(q: Painter, u: float, v: float) -> None:
        _tank_model(q, u - 2.0, v + 3.9, -math.pi / 2, shade(TANK_OLIVE, 0.7), mud=0, seed=9)

    _tank_hall(
        scene,
        (-21, 19, 9, 23),
        12.5,
        7,
        31,
        (_TankDoor(9, open=False), _TankDoor(21), _TankDoor(33)),
        line=on_line,
    )
    _tank_gantry(scene, -29, -14, -12, 6.5, -20.5, 10.5, -2.5)
    for u, v, heading in ((-25.5, -6.5, math.pi / 2), (-25.5, 2.5, math.pi / 2)):
        _tank_hull_on_blocks(scene, u, v, heading, 3)
    for u, v in ((-16.8, -8.5), (-16.8, -3.5), (-16.8, 1.5)):
        _tank_turret_on_stand(scene, u, v, math.pi, 4)
    _tank_put(scene, 12, 5.2, -math.pi / 2, seed=3, mud=0.0)
    for k, u in enumerate((-8, -0.5, 7)):
        _tank_put(
            scene, u, -3.5, -math.pi / 2, TANK_SAND if k == 1 else TANK_OLIVE, seed=10 + k, mud=0.0
        )
    _tank_siding(scene, -14, 15.2, -22.0)
    _tank_buffer_stop(scene, -14, -22.0)
    _tank_flat_wagon(scene, -6.4, -22.0, "tank", 1)
    _tank_flat_wagon(scene, 8.4, -22.0, "tank", 2)
    _tank_loading_ramp(scene, 24.5, 15.8, -22.0)
    _tank_put(scene, 19.3, -22.0, math.pi, z=1.3, seed=6, mud=0.0)
    _tank_test_lane(scene, 24.0, -17.0, -3.0, (-15.5, 1.6), 5)
    _tank_churning(scene, [(24.0, -7.0), (24.0, -8.0)], 0, 8, z=0.8, pitch=0.33)
    _tank_road(scene, [(18, -2.5), (36, -2.5), (36, 3.5), (18, 3.5)], 5, 0.4)
    fence = _tank_ground(0.9)
    gate = _tank_on_edge(fence[2], fence[3], 0.25)
    _tank_gate(scene, *gate, (fence[3][0] - fence[2][0], fence[3][1] - fence[2][1]))
    _tank_drums(scene, -10, 3, 2, 2)
    _tank_crates(scene, 13.5, -8, (3, 2, 1))
    _tank_fence(scene, fence, [(*gate, 4.3)])
    _tank_walkway(scene, -12.5, 19, 7.6)
    _tank_floodlight(scene, -11.5, -8.0)
    _tank_floodlight(scene, 17.0, -6.5)
    for k, (u, v) in enumerate(((30.5, 6.0), (-9.5, -28.5))):
        _tank_pine(scene, u, v, 10.5, k + 3)
    scene.render(p)
    return p.sprite()


def mega_tank_factory() -> Sprite:
    """A great tank works filling its cell, spectacular: a vast final-assembly hall whose high
    nave runs under a camouflaged barrel vault between lower aisles of glazed sawtooth ridges, a
    clerestory of tall windows along it, its great doors and the greatest at its gable end open
    on tanks on the line; a column of new tanks, one in desert khaki, rolling to the siding
    where an ochre gantry lowers one onto a flat wagon beside another chained down; a test
    ground of churned mud where a tank climbs a steep earth ramp nose to the sky and another
    wades through a water trench pushing a bow wave; floodlights, guard towers and a gate in the
    fence round it all."""
    p = Painter(72, 92, (36, 64))
    ground = _tank_ground(0.4)
    scene = _TankScene(ground)
    _tank_yard(scene, 5)
    _tank_road(scene, [(-36, -3), (20, -3), (20, 4), (-36, 4)], 0, 0.4)
    _tank_road(scene, [(-19, -19.5), (19, -19.5), (19, -13.5), (-19, -13.5)], seed=2)

    def mud(p: Painter) -> None:
        rng = random.Random(3)
        ground = [(17, -19.5), (40, -19.5), (40, 12), (19, 12), (19, -3), (17, -3)]
        _tank_lay(p, ground, "mud", seed=3)
        for k in range(4):
            u0 = 19 + k * 3.2
            _tank_ruts(
                p,
                [(u0, -19), (u0 + 2.5, -13), (u0 + 1, -4), (u0 - 1, 1)],
                TANK_WET_MUD,
                closed=False,
            )
        for k in range(5):
            _tank_puddle(
                p,
                rng.uniform(19, 29),
                rng.uniform(-18, -1),
                rng.uniform(1, 1.6),
                rng.uniform(0.6, 1.0),
                40 + k,
            )

    scene.flat(mud)

    def on_line(q: Painter, u: float, v: float) -> None:
        _tank_model(q, u - 2.0, v + 3.9, -math.pi / 2, shade(TANK_OLIVE, 0.7), mud=0, seed=9)

    def on_nave(q: Painter, u: float, v: float) -> None:
        _tank_model(q, u - 3.7, v + 2.0, 0.0, shade(TANK_OLIVE, 0.72), mud=0, seed=12)

    _tank_hall(
        scene,
        (-22, 18, 4, 10),
        10,
        8,
        41,
        (_TankDoor(8, 6.2, 6.5), _TankDoor(20, 6.2, 6.5, open=False), _TankDoor(32, 6.2, 6.5)),
        (),
        rise=1.9,
        line=on_line,
    )
    _tank_nave(scene, (-22, 18, 10, 19), 17, 3.6, 51, 10, _TankDoor(4.5, 6.8, 8.0), on_nave)
    _tank_hall(scene, (-22, 18, 19, 24), 10, 8, 61, (), (), rise=1.9)
    _tank_put(scene, 10, 0.2, -math.pi / 2, seed=13, mud=0.0)
    _tank_put(scene, 21.9, 14.5, 0.0, seed=14, mud=0.1)
    for k, u in enumerate((-12.0, -3.0, 6.0, 15.0)):
        _tank_put(
            scene, u, -16.5, math.pi, TANK_SAND if k == 2 else TANK_OLIVE, seed=20 + k, mud=0.15
        )
    _tank_siding(scene, -16.5, 16, -25.3)
    _tank_buffer_stop(scene, -16.5, -25.3)
    _tank_flat_wagon(scene, -8.4, -25.3, "none", 1)
    _tank_flat_wagon(scene, 6.6, -25.3, "tank", 2)
    _tank_gantry(scene, -15, -1.5, -28.6, -21.4, -8.4, 9.5, -25.3, "tank")
    _tank_embankment(scene, 24.5, -3.0, 3.5, 3.2)
    _tank_churning(scene, [(24.5, 0.25), (24.5, 1.25)], 0, 31, z=1.6, pitch=0.457)
    _tank_trench(scene, 17.5, 28.3, -11.5, -7.0, 7)
    _tank_fording(scene, 22.5, -9.2, -math.pi / 2, 32)
    _tank_watchtower(scene, -21.5, -18.0)
    _tank_watchtower(scene, 29.8, 2.6)
    fence = _tank_ground(0.9)
    gate = _tank_on_edge(fence[5], fence[0], 0.3)
    _tank_gate(scene, *gate, (fence[0][0] - fence[5][0], fence[0][1] - fence[5][1]))
    _tank_crates(scene, -14, -7.5, (3, 2))
    _tank_drums(scene, 13.5, -8.5, 2, 3)
    _tank_fence(scene, fence, [(*gate, 4.3)])
    _tank_walkway(scene, -21.5, 18, 3.4)
    _tank_floodlight(scene, -19.5, -10.5)
    _tank_floodlight(scene, 16.5, -10.5)
    scene.render(p)
    return p.sprite()
