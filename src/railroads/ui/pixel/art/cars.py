"""Car factories, small, big and mega, like models on a layout: the motor works of the 1910s
to the 1930s, at the true size of the houses round them and their new cars.

What tells them apart from every other works is the new cars at their true size: lined up on the
concrete in black, maroon, bottle green, navy, cream, fawn and dove grey, running round a test
track, and chained down on railway wagons and lorries going to the dealers.

The small one is a works of brick: an assembly hall under a sawtooth roof glazed towards the
yard, a lower body shop beside it, a power house with two steel stacks, a small test oval round a
field of grass and two rows of new cars. The big one is a whole plant: a daylight factory of four
storeys, its concrete frame filled with steel windows and a water tank on its roof, the
assembly hall, a body shop, a power house with three stacks, a test oval with banked curves, a
siding of wagons of steel and of new cars, and three rows of new cars. The mega one is a great
works like Fiat's Lingotto: a factory five storeys tall with a test track banked steeply on its
roof and its end rounded round the ramp the cars climb, a final-assembly hall under a great roof
of glass, a press shop, a paint shop with its tall banded stack, a full test circuit and a
siding of long wagons of new cars. Everything is measured in metres by the house (parts.METRE)."""

import itertools
import math
import random
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import _clip
from railroads.ui.pixel.art.homes import Face, Frame, _pane
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type CarSpot = tuple[float, float, float]
type CarBox = tuple[float, float, float, float, float, float]

M = METRE

# The cell's ground in metres from its middle: `u` along the lit walls, `v` back along the shaded
# ones, so that a point shows where Frame(0, 0) puts it.
CAR_SITE = Frame(0.0, 0.0)
# How far the corners of the cell's hexagon lie from its middle on the ground, in metres.
CAR_HEX = 35.5

CAR_FRAME: RGB = (214, 208, 192)
CAR_SLAB: RGB = (226, 222, 208)
CAR_BRICK: RGB = (156, 80, 58)
CAR_BLUE_BRICK: RGB = (88, 84, 90)
CAR_RENDER: RGB = (228, 216, 186)
CAR_SASH: RGB = (46, 54, 54)
CAR_GLASS: RGB = (98, 118, 130)
CAR_SKY: RGB = (170, 188, 198)
CAR_TAR: RGB = (96, 94, 92)
CAR_SLATE: RGB = (84, 90, 104)
CAR_NORTH_LIGHT: RGB = (156, 178, 190)
CAR_STEEL: RGB = (128, 136, 146)
CAR_STACK: RGB = (66, 62, 60)
CAR_TYRE: RGB = (30, 30, 32)
CAR_NICKEL: RGB = (226, 226, 218)
CAR_WING: RGB = (34, 34, 38)
CAR_INTERIOR: RGB = (44, 40, 38)
CAR_LAMP: RGB = (255, 226, 156)
CAR_OXIDE: RGB = (138, 70, 52)
CAR_WAGON_GREY: RGB = (118, 116, 110)
CAR_BALLAST: RGB = (132, 126, 116)
CAR_SLEEPER: RGB = (82, 64, 48)
CAR_RAIL: RGB = (160, 162, 168)
CAR_IRON: RGB = (54, 58, 60)
CAR_SMOKE: RGB = (206, 204, 200)
CAR_TRACK: RGB = (196, 192, 180)

# The paints of the cars, lower body and upper works: black, maroon, bottle green, navy, cream,
# stone fawn and dove grey, some two-toned, as they were in the 1920s and 30s.
CAR_PAINTS: list[tuple[RGB, RGB]] = [
    ((38, 38, 42), (38, 38, 42)),
    ((112, 34, 42), (40, 38, 42)),
    ((40, 80, 56), (40, 80, 56)),
    ((40, 52, 88), (40, 52, 88)),
    ((226, 214, 180), (40, 38, 42)),
    ((156, 134, 102), (74, 56, 44)),
    ((176, 174, 164), (66, 68, 72)),
    ((112, 34, 42), (112, 34, 42)),
    ((226, 214, 180), (112, 34, 42)),
    ((48, 92, 64), (226, 214, 180)),
]

# Where the light comes from: the left, a little towards the viewer and high up.
CAR_LIGHT: CarSpot = (-0.15, -0.55, 0.82)
# The way towards the viewer.
CAR_VIEW: CarSpot = (1.0, -1.0, 1.0)
# How far a shadow falls along the ground for every metre of height.
CAR_SHADOW_FALL = (CAR_LIGHT[0] / -CAR_LIGHT[2], CAR_LIGHT[1] / -CAR_LIGHT[2])


def _car_at(u: float, v: float, z: float = 0.0) -> Point:
    """Where a point `u` metres along the lit walls, `v` back along the shaded ones and `z` up
    from the middle of the cell shows in the sprite."""
    return (u + v) * M, (u - v) * M / 2 - z * M


def _car_dot(a: CarSpot, b: CarSpot) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _car_normal(points: list[CarSpot]) -> CarSpot:
    """Which way a flat face through `points` faces, by Newell's method."""
    nx = ny = nz = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:] + points[:1], strict=True):
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / length, ny / length, nz / length


def _car_lit(colour: RGB, normal: CarSpot) -> RGB:
    """`colour` on a face turned `normal`: full on walls lit from the left, darker on the shaded
    ones and a touch brighter on tops."""
    return shade(colour, 0.8 + 0.36 * max(0.0, _car_dot(normal, CAR_LIGHT)))


def _car_mean(points: list[CarSpot]) -> CarSpot:
    n = len(points)
    return (
        sum(q[0] for q in points) / n,
        sum(q[1] for q in points) / n,
        sum(q[2] for q in points) / n,
    )


def _car_faces(
    p: Painter, faces: list[list[CarSpot]], colour: RGB, centre: CarSpot, outline: float = 0.62
) -> None:
    """The faces of a convex solid round `centre` that face the viewer, each lit by its way."""
    for face in faces:
        n = _car_normal(face)
        mid = _car_mean(face)
        if _car_dot(n, (mid[0] - centre[0], mid[1] - centre[1], mid[2] - centre[2])) < 0:
            n = (-n[0], -n[1], -n[2])
        if _car_dot(n, CAR_VIEW) <= 1e-6:
            continue
        fill = _car_lit(colour, n)
        p.polygon([_car_at(*q) for q in face], fill, shade(fill, outline) if outline else None)


def _car_facing(p: Painter, face: list[CarSpot], colour: RGB, outward: CarSpot) -> None:
    """One flat face whose outside lies towards `outward`, drawn lit if it faces the viewer."""
    n = _car_normal(face)
    if _car_dot(n, outward) < 0:
        n = (-n[0], -n[1], -n[2])
    if _car_dot(n, CAR_VIEW) <= 1e-6:
        return
    p.polygon([_car_at(*q) for q in face], _car_lit(colour, n))


def _car_loft(
    p: Painter,
    ring0: list[CarSpot],
    ring1: list[CarSpot],
    colour: RGB,
    outline: float = 0.62,
    caps: bool = True,
) -> None:
    """A convex solid between two rings of corners lying in parallel planes."""
    count = len(ring0)
    sides = [
        [ring0[i], ring0[(i + 1) % count], ring1[(i + 1) % count], ring1[i]] for i in range(count)
    ]
    ends = [ring0, ring1[::-1]] if caps else []
    _car_faces(p, [*ends, *sides], colour, _car_mean(ring0 + ring1), outline)


def _car_block(
    p: Painter, box: CarBox, colour: RGB, top: RGB | None = None, outline: float = 0.62
) -> None:
    """A box standing from u0 to u1, v0 to v1 and z0 to z1, its top in `top`."""
    u0, u1, v0, v1, z0, z1 = box
    centre = ((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    _car_faces(
        p,
        [
            [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)],
            [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)],
        ],
        colour,
        centre,
        outline,
    )
    _car_faces(
        p,
        [[(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)]],
        top or colour,
        ((u0 + u1) / 2, (v0 + v1) / 2, z0),
        outline,
    )


def _car_flat(p: Painter, points: list[tuple[float, float]], colour: RGB, z: float = 0.0) -> None:
    """A patch lying flat `z` up through `points`."""
    p.polygon([_car_at(u, v, z) for u, v in points], colour)


def _car_layer(p: Painter) -> Painter:
    """A clear canvas the size of `p`'s, its anchor on the same spot."""
    k = fineness()
    return Painter(p.image.width / k, p.image.height / k, (p.anchor[0] / k, p.anchor[1] / k))


def _car_pixels(p: Painter, points: list[Point]) -> list[Point]:
    k = fineness()
    return [(p.anchor[0] + x * k, p.anchor[1] + y * k) for x, y in points]


def _car_merge(
    p: Painter, layer: Painter, clip: list[Point] | None = None, alpha: float = 1.0
) -> None:
    """`layer` laid over `p`, only inside the outline `clip` if given and `alpha` opaque."""
    image = layer.image
    if clip is not None or alpha < 1:
        mask = Image.new("L", image.size, 0 if clip is not None else round(255 * alpha))
        if clip is not None:
            ImageDraw.Draw(mask).polygon(_car_pixels(p, clip), fill=round(255 * alpha))
        image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
    p.image.alpha_composite(image)


def _car_hair(p: Painter, points: list[Point], colour: RGB) -> None:
    """A line one pixel wide however finely the sprite is drawn: glazing bars, wires, chains."""
    ImageDraw.Draw(p.image).line(_car_pixels(p, points), fill=colour, width=1)


def _car_turns(count: int, start: float = 0.0) -> list[float]:
    return [start + k * math.tau / count for k in range(count)]


def _car_hull(points: list[Point]) -> list[Point]:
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


def _car_corners(box: CarBox) -> list[CarSpot]:
    u0, u1, v0, v1, z0, z1 = box
    return [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


@dataclass
class _CarItem:
    """Something standing in the works: the box round it, how to draw it, the box whose shadow
    it casts and how much nearer than it is it is drawn where nothing else tells."""

    box: CarBox
    draw: Callable[[Painter], None]
    shadow: CarBox | None
    bias: float = 0.0

    def depth(self) -> float:
        u0, u1, v0, v1, z0, z1 = self.box
        return (u0 + u1) / 2 - (v0 + v1) / 2 + (z0 + z1) / 4 + self.bias

    def screen(self) -> tuple[float, float, float, float]:
        points = [_car_at(*q) for q in _car_corners(self.box)]
        xs, ys = [q[0] for q in points], [q[1] for q in points]
        return min(xs), max(xs), min(ys), max(ys)


def _car_behind(a: CarBox, b: CarBox) -> bool | None:
    """Whether a thing in box `a` lies behind one in box `b`, by an axis that parts them."""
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


def _car_hex(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the cell's hexagon on the ground, `inset` metres in from its edges: back,
    right top, right bottom, front, left bottom and left top."""
    r = CAR_HEX - inset / math.cos(math.pi / 6)
    return [
        (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
        for a in (135, 75, 15, -45, -105, -165)
    ]


class _CarScene:
    """What a works is made of: the ground laid first, patches lying on it, the shadows of what
    stands on them, and the things standing, drawn back to front."""

    def __init__(self, bound: float = 1.5) -> None:
        self.bound = _car_hex(bound)
        self.grounds: list[Callable[[Painter], None]] = []
        self.flats: list[Callable[[Painter], None]] = []
        self.items: list[_CarItem] = []

    def ground(self, draw: Callable[[Painter], None]) -> None:
        self.grounds.append(draw)

    def flat(self, draw: Callable[[Painter], None]) -> None:
        self.flats.append(draw)

    def put(
        self,
        box: CarBox,
        draw: Callable[[Painter], None],
        shadow: bool | CarBox = True,
        bias: float = 0.0,
    ) -> None:
        cast = box if shadow is True else (shadow or None)
        self.items.append(_CarItem(box, draw, cast, bias))

    def render(self, p: Painter) -> None:
        for draw in self.grounds:
            draw(p)
        layer = _car_layer(p)
        for draw in self.flats:
            draw(layer)
        _car_merge(p, layer, [_car_at(u, v) for u, v in self.bound])
        self._shadows(p)
        for item in self._ordered():
            item.draw(p)

    def _shadows(self, p: Painter) -> None:
        mask = Image.new("L", p.image.size, 0)
        draw = ImageDraw.Draw(mask)
        fu, fv = CAR_SHADOW_FALL
        for item in self.items:
            if item.shadow is None or item.shadow[5] < 0.3:
                continue
            u0, u1, v0, v1, _, z1 = item.shadow
            points = []
            for u in (u0, u1):
                for v in (v0, v1):
                    points.append(_car_at(u, v))
                    points.append(_car_at(u + fu * z1, v + fv * z1))
            draw.polygon(_car_pixels(p, _car_hull(points)), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(0.35 * M * fineness()))
        plate = Image.new("L", p.image.size, 0)
        ImageDraw.Draw(plate).polygon(
            _car_pixels(p, [_car_at(u, v) for u, v in self.bound]), fill=255
        )
        mask = ImageChops.multiply(mask, plate).point(lambda a: a * 0.4)
        shadow = Image.new("RGBA", p.image.size, (24, 22, 30, 0))
        shadow.putalpha(mask)
        p.image.alpha_composite(shadow)

    def _ordered(self) -> list[_CarItem]:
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
                first = _car_behind(items[i].box, items[j].box)
                if first is None:
                    first = items[i].depth() <= items[j].depth()
                lo, hi = (i, j) if first else (j, i)
                after[lo].add(hi)
                waiting[hi] += 1
        order: list[_CarItem] = []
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


def _car_pave(
    scene: _CarScene,
    area: list[tuple[float, float]],
    surface: str,
    inset: float = 3.0,
    kerb: bool = True,
    seed: int = 0,
    fray: float = grounds.FRAY,
) -> None:
    """Lays `surface` over `area` (u, v corners) cut to the cell's hexagon `inset` metres in, so
    where it meets the edge of the site it runs along the cell's edge."""

    def draw(p: Painter) -> None:
        points = _clip(list(area), _car_hex(inset))
        if len(points) >= 3:
            grounds.lay(
                p, [_car_at(u, v) for u, v in points], surface, kerb=kerb, fray=fray, seed=seed
            )

    scene.ground(draw)


# The motor car


def _car_motor(
    p: Painter,
    u: float,
    v: float,
    heading: float,
    paint: tuple[RGB, RGB],
    z: float = 0.0,
    style: str = "saloon",
    roll: float = 0.0,
) -> None:
    """A motor car of the 1920s at its true size, 3.9 m long, 1.7 m wide and 1.75 m tall,
    standing `z` up at (u, v) and heading `heading` radians from the u axis, leant `roll` towards
    its left: four spoked wheels under black wings sweeping into running boards, a tall bonnet
    with a nickel radiator and lamps, and a saloon's upright cabin with its windows, or a
    tourer's open seats under a folded hood; the lower body and the upper works in `paint`."""
    lower, upper = paint
    c, s = math.cos(heading), math.sin(heading)
    cr, sr = math.cos(roll), math.sin(roll)

    def d(a: float, b: float, h: float) -> CarSpot:
        b, h = b * cr - h * sr, b * sr + h * cr
        return a * c - b * s, a * s + b * c, h

    def w(a: float, b: float, h: float) -> CarSpot:
        x, y, q = d(a, b, h)
        return u + x, v + y, z + q

    def pt(a: float, b: float, h: float) -> Point:
        return _car_at(*w(a, b, h))

    near = 1 if _car_dot(d(0, 1, 0), CAR_VIEW) > 0 else -1
    front = _car_dot(d(1, 0, 0), CAR_VIEW) > 0

    def prism_b(profile: list[tuple[float, float]], b0: float, b1: float, colour: RGB) -> None:
        _car_loft(p, [w(a, b0, h) for a, h in profile], [w(a, b1, h) for a, h in profile], colour)

    def prism_a(profile: list[tuple[float, float]], a0: float, a1: float, colour: RGB) -> None:
        _car_loft(p, [w(a0, b, h) for b, h in profile], [w(a1, b, h) for b, h in profile], colour)

    def wheel(a0: float, side: int) -> None:
        b0 = side * 0.7
        for b, colour, r in (
            (b0 - side * 0.08, shade(CAR_TYRE, 0.8), 0.36),
            (b0, CAR_TYRE, 0.36),
        ):
            p.polygon(
                [pt(a0 + r * math.cos(t), b, 0.36 + r * math.sin(t)) for t in _car_turns(14)],
                colour,
            )
        spokes = lower if sum(lower) > 160 else (170, 142, 100)
        p.polygon(
            [
                pt(a0 + 0.24 * math.cos(t), b0 + side * 0.01, 0.36 + 0.24 * math.sin(t))
                for t in _car_turns(12)
            ],
            shade(spokes, 0.9),
        )
        p.polygon(
            [
                pt(a0 + 0.08 * math.cos(t), b0 + side * 0.02, 0.36 + 0.08 * math.sin(t))
                for t in _car_turns(8)
            ],
            CAR_NICKEL,
        )

    def wing(a0: float, side: int) -> None:
        b0, b1 = side * 0.5, side * 0.86
        arc = [
            (a0 + 0.47 * math.cos(math.radians(t)), 0.36 + 0.47 * math.sin(math.radians(t)))
            for t in range(8, 181, 24)
        ]
        for (a1, h1), (a2, h2) in itertools.pairwise(arc):
            mid_t = math.atan2((h1 + h2) / 2 - 0.36, (a1 + a2) / 2 - a0)
            _car_facing(
                p,
                [w(a1, b0, h1), w(a2, b0, h2), w(a2, b1, h2), w(a1, b1, h1)],
                CAR_WING,
                d(math.cos(mid_t), 0, math.sin(mid_t)),
            )
        if side == near:
            inner = [(a0 + (a - a0) * 0.86, 0.36 + (h - 0.36) * 0.86) for a, h in arc]
            p.polygon(
                [pt(a, b1, h) for a, h in arc + inner[::-1]], _car_lit(CAR_WING, d(0, side, 0))
            )

    def body_parts() -> list[Callable[[], None]]:
        def body() -> None:
            prism_b(
                [(-1.66, 0.5), (0.58, 0.44), (0.58, 1.1), (-1.6, 1.12), (-1.74, 0.82)],
                -0.66,
                0.66,
                lower,
            )
            b = near * 0.665
            _bar(
                p,
                pt(-1.62, b, 1.0),
                pt(0.58, b, 1.0),
                0.05 * M,
                shade(upper, 0.8) if upper != lower else shade(lower, 1.25),
            )

        def cabin() -> None:
            if style == "tourer":
                p.polygon(
                    [
                        pt(-1.5, -0.56, 1.11),
                        pt(0.45, -0.56, 1.11),
                        pt(0.45, 0.56, 1.11),
                        pt(-1.5, 0.56, 1.11),
                    ],
                    (86, 58, 44),
                )
                for a in (-1.1, -0.15):
                    prism_b(
                        [(a, 1.1), (a + 0.16, 1.1), (a + 0.16, 1.42), (a, 1.42)],
                        -0.58,
                        0.58,
                        (96, 62, 46),
                    )
                prism_b(
                    [(-1.72, 1.08), (-1.3, 1.08), (-1.36, 1.38), (-1.66, 1.4)],
                    -0.62,
                    0.62,
                    (64, 58, 50),
                )
                ring = [(0.5, -0.6, 1.1), (0.5, 0.6, 1.1), (0.46, 0.6, 1.55), (0.46, -0.6, 1.55)]
                p.polygon([pt(*q) for q in ring], shade(CAR_SKY, 0.85))
                _bar(p, pt(0.46, -0.6, 1.55), pt(0.46, 0.6, 1.55), 0.05 * M, CAR_NICKEL)
                return
            profile = [(-1.52, 1.1), (0.54, 1.1), (0.46, 1.7), (-1.36, 1.74), (-1.54, 1.52)]
            prism_b(profile, -0.62, 0.62, upper)
            roof = [
                w(0.46, -0.6, 1.71),
                w(-1.36, -0.6, 1.75),
                w(-1.36, 0.6, 1.75),
                w(0.46, 0.6, 1.71),
            ]
            p.polygon([_car_at(*q) for q in roof], _car_lit((44, 44, 46), (0, 0, 1)))
            glass = (58, 66, 76)
            b = near * 0.625
            for a0, a1 in ((0.36, -0.22), (-0.3, -0.86), (-0.94, -1.3)):
                p.polygon(
                    [pt(a0, b, 1.22), pt(a1, b, 1.22), pt(a1, b, 1.62), pt(a0, b, 1.62)],
                    _car_lit(glass, d(0, near, 0)),
                )
                p.polygon(
                    [pt(a0, b, 1.5), pt(a1, b, 1.5), pt(a1, b, 1.62), pt(a0, b, 1.62)],
                    _car_lit(shade(CAR_SKY, 0.8), d(0, near, 0)),
                )
            if front:
                p.polygon(
                    [
                        pt(0.535, -0.5, 1.18),
                        pt(0.535, 0.5, 1.18),
                        pt(0.47, 0.5, 1.62),
                        pt(0.47, -0.5, 1.62),
                    ],
                    _car_lit(shade(CAR_SKY, 0.75), d(1, 0, 0.1)),
                )
            else:
                p.polygon(
                    [
                        pt(-1.535, -0.3, 1.3),
                        pt(-1.535, 0.3, 1.3),
                        pt(-1.45, 0.3, 1.58),
                        pt(-1.45, -0.3, 1.58),
                    ],
                    _car_lit(glass, d(-1, 0, 0)),
                )

        def bonnet() -> None:
            prism_a(
                [(-0.44, 0.58), (0.44, 0.58), (0.44, 1.0), (0.3, 1.08), (-0.3, 1.08), (-0.44, 1.0)],
                0.56,
                1.5,
                lower,
            )
            for k in range(4):
                a = 0.82 + k * 0.12
                _car_hair(
                    p, [pt(a, near * 0.445, 0.72), pt(a, near * 0.445, 0.92)], shade(lower, 0.6)
                )

        def radiator() -> None:
            prism_a(
                [(-0.4, 0.5), (0.4, 0.5), (0.4, 1.1), (0.3, 1.16), (-0.3, 1.16), (-0.4, 1.1)],
                1.5,
                1.6,
                CAR_NICKEL,
            )
            if front:
                p.polygon(
                    [
                        pt(1.605, -0.3, 0.58),
                        pt(1.605, 0.3, 0.58),
                        pt(1.605, 0.3, 1.06),
                        pt(1.605, -0.3, 1.06),
                    ],
                    (58, 58, 56),
                )
                _bar(p, pt(1.7, -0.74, 0.46), pt(1.7, 0.74, 0.46), 0.1 * M, CAR_NICKEL)

        def lamps() -> None:
            for side in (-near, near):
                x, y = pt(1.48, side * 0.56, 0.98)
                r = 0.13 * M
                p.ellipse(x - r, y - r, x + r, y + r, CAR_NICKEL)

        return [body, cabin, bonnet, radiator, lamps]

    under = [w(-1.85, -0.85, 0), w(1.75, -0.85, 0), w(1.75, 0.85, 0), w(-1.85, 0.85, 0)]
    p.glaze([_car_at(*q) for q in under], (20, 18, 28), 0.4)
    far = -near
    wheel(1.15, far)
    wheel(-1.2, far)
    wing(1.15, far)
    wing(-1.2, far)
    prism_b([(-0.98, 0.34), (0.78, 0.34), (0.78, 0.42), (-0.98, 0.42)], -0.86, 0.86, CAR_WING)
    for draw in _car_order(body_parts(), front):
        draw()
    wheel(1.15, near)
    wheel(-1.2, near)
    wing(1.15, near)
    wing(-1.2, near)


def _car_order(parts: list[Callable[[], None]], front: bool) -> list[Callable[[], None]]:
    """The body, cabin, bonnet, radiator and lamps of a car in the order they are drawn: back
    to front as its nose or its tail is the nearer."""
    body, cabin, bonnet, radiator, lamps = parts
    if front:
        return [body, cabin, bonnet, radiator, lamps]
    return [radiator, lamps, bonnet, body, cabin]


def _car_box_of(
    u: float, v: float, heading: float, long: float, wide: float, high: float, z: float = 0.0
) -> CarBox:
    """The box round something `long` by `wide` standing at (u, v) heading `heading`."""
    c, s = math.cos(heading), math.sin(heading)
    corners = [(u + a * c - b * s, v + a * s + b * c) for a in (-long, long) for b in (-wide, wide)]
    us, vs = [q[0] for q in corners], [q[1] for q in corners]
    return min(us), max(us), min(vs), max(vs), z, z + high


def _car_put(
    scene: _CarScene,
    u: float,
    v: float,
    heading: float,
    paint: tuple[RGB, RGB],
    style: str = "saloon",
    z: float = 0.0,
    roll: float = 0.0,
    bias: float = 0.0,
) -> None:
    """A car standing in the works (_car_motor)."""
    box = _car_box_of(u, v, heading, 1.95, 0.9, 1.8, z)
    scene.put(
        box,
        lambda p: _car_motor(p, u, v, heading, paint, z, style, roll),
        (box[0] + 0.3, box[1] - 0.3, box[2] + 0.3, box[3] - 0.3, z, z + 1.5),
        bias,
    )


def _car_rows(
    scene: _CarScene,
    u: float,
    v: float,
    along: tuple[float, float],
    count: int,
    heading: float,
    seed: int,
    gap: float = 2.6,
    tourers: float = 0.25,
    skip: tuple[int, ...] = (),
) -> None:
    """A row of `count` new cars parked side by side from (u, v), `gap` metres apart along
    `along`, all heading `heading`, in the paints of the works."""
    rng = random.Random(seed)
    for k in range(count):
        paint = rng.choice(CAR_PAINTS)
        style = "tourer" if rng.random() < tourers else "saloon"
        if k in skip:
            continue
        _car_put(scene, u + along[0] * gap * k, v + along[1] * gap * k, heading, paint, style)


# Walls, windows and doors


def _car_courses(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    colour: RGB,
    every: float = 0.45,
) -> None:
    """Faint courses of brickwork on a wall from `s0` to `s1` and `z0` to `z1`."""
    layer = _car_layer(p)
    z = z0 + every
    while z < z1 - 0.05:
        _car_hair(layer, [face.at(s0, z), face.at(s1, z)], face.tone(shade(colour, 0.7)))
        z += every
    _car_merge(p, layer, None, 0.45)


def _car_sash(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    rng: random.Random,
    pane: float = 0.62,
    row: float = 0.55,
) -> None:
    """A great steel-framed window of small panes from `s0` to `s1` along a wall and `z0` to `z1`
    up it: grey glass catching the sky in its upper lights, a few panes swung open, heavier
    mullions every third pane and the shadow of its head across its top."""
    a = face.at
    _pane(p, face, s0, s1, z0, z1, CAR_GLASS)
    h = z1 - z0
    _pane(p, face, s0, s1, z1 - h * 0.4, z1, CAR_SKY, k=0.9)
    w = s1 - s0
    p.glaze(
        [a(s0 + w * 0.18, z1), a(s0 + w * 0.42, z1), a(s0 + w * 0.3, z0), a(s0 + w * 0.06, z0)],
        (236, 242, 246),
        0.16,
    )
    cols = max(2, round(w / pane))
    rows = max(2, round(h / row))
    dx, dz = w / cols, h / rows
    for i in range(cols):
        for j in range(rows):
            if rng.random() < 0.06:
                _pane(
                    p,
                    face,
                    s0 + i * dx,
                    s0 + (i + 1) * dx,
                    z0 + j * dz,
                    z0 + (j + 1) * dz,
                    (44, 52, 60),
                )
    bar = face.tone(CAR_SASH)
    for i in range(1, cols):
        s = s0 + i * dx
        if i % 3 == 0:
            _bar(p, a(s, z0), a(s, z1), 0.1 * M, bar)
        else:
            _car_hair(p, [a(s, z0), a(s, z1)], bar)
    for j in range(1, rows):
        z = z0 + j * dz
        _car_hair(p, [a(s0, z), a(s1, z)], bar)
    _pane(p, face, s0, s1, z1 - 0.3, z1, (20, 18, 30), k=0.0)
    p.glaze(
        [a(s0, z1 - 0.3), a(s1, z1 - 0.3), a(s1, z1 - 0.6), a(s0, z1 - 0.6)], (20, 18, 30), 0.25
    )


def _car_doorway(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    tall: float,
    inside: Callable[[Painter, float, float], None] | None = None,
    leaf: RGB = (52, 82, 66),
    leaves: bool = True,
) -> None:
    """A great door `wide` across and `tall` high `s` along a wall, open on the dim shop inside
    with its lamps hanging in rows, and whatever `inside` puts on the floor there; a concrete
    frame round it and its two planked leaves slid aside."""
    s0, s1 = s - wide / 2, s + wide / 2
    hole = [face.at(s0, 0), face.at(s1, 0), face.at(s1, tall), face.at(s0, tall)]
    layer = _car_layer(p)
    layer.polygon(hole, CAR_INTERIOR)
    du, dv = face.inward()
    g0, g1 = face.ground(s0 - 2), face.ground(s1 + 2)
    for k in range(5):
        quad = [
            (g0[0] + du * 2.5 * k, g0[1] + dv * 2.5 * k),
            (g1[0] + du * 2.5 * k, g1[1] + dv * 2.5 * k),
            (g1[0] + du * 2.5 * (k + 1), g1[1] + dv * 2.5 * (k + 1)),
            (g0[0] + du * 2.5 * (k + 1), g0[1] + dv * 2.5 * (k + 1)),
        ]
        _car_flat(layer, quad, shade(CAR_INTERIOR, 1.9 - 0.22 * k))
    for k in range(1, 5):
        for side in (-wide * 0.3, wide * 0.3):
            gu, gv = face.ground(s + side)
            x, y = _car_at(gu + du * 2.6 * k, gv + dv * 2.6 * k, tall - 0.3)
            layer.blob(x - 0.25 * M, y - 0.12 * M, x + 0.25 * M, y + 0.12 * M, CAR_LAMP)
    if inside is not None:
        gu, gv = face.ground(s)
        inside(layer, gu + du * 3.2, gv + dv * 3.2)
    _car_merge(p, layer, hole)
    p.glaze(
        [face.at(s0, tall), face.at(s1, tall), face.at(s1, tall - 0.8), face.at(s0, tall - 0.8)],
        (10, 10, 16),
        0.35,
    )
    _pane(p, face, s0 - 0.35, s0, 0, tall, CAR_SLAB, o=0.12, k=0.92)
    _pane(p, face, s1, s1 + 0.35, 0, tall, CAR_SLAB, o=0.12, k=0.92)
    _pane(p, face, s0 - 0.45, s1 + 0.45, tall, tall + 0.55, CAR_SLAB, o=0.14)
    for k in range(2 if leaves else 0):
        a0 = s1 + 0.4 + k * 0.25
        a1 = a0 + wide / 2 + 0.2
        _pane(p, face, a0, a1, 0.05, tall + 0.05, leaf, o=0.25 + 0.1 * k, k=1 - 0.08 * k)
        for t in range(1, 6):
            q = a0 + (a1 - a0) * t / 6
            _car_hair(
                p,
                [face.at(q, 0.05, 0.25 + 0.1 * k), face.at(q, tall, 0.25 + 0.1 * k)],
                face.tone(shade(leaf, 0.7)),
            )
        _bar(
            p,
            face.at(a0, tall * 0.5, 0.26 + 0.1 * k),
            face.at(a1, tall * 0.5, 0.26 + 0.1 * k),
            0.08 * M,
            face.tone(shade(leaf, 0.6)),
        )
    if leaves:
        _bar(
            p,
            face.at(s0 - 0.4, tall + 0.1, 0.3),
            face.at(s1 + wide + 1.0, tall + 0.1, 0.3),
            0.1 * M,
            face.tone(CAR_IRON),
        )


def _car_frame_wall(
    p: Painter,
    face: Face,
    span: float,
    floors: int,
    storey: float,
    parapet: float,
    bay: float,
    rng: random.Random,
    frame: RGB = CAR_FRAME,
    spandrel: RGB = CAR_BRICK,
    doors: dict[int, Callable[[Painter, Face, float, float], None]] | None = None,
) -> None:
    """A wall of a daylight factory: a frame of concrete piers and floor slabs filled bay by bay
    with great steel windows over panels of brick, a plinth at its foot and a parapet over its
    top floor; in the ground-floor bays named in `doors`, what they draw instead."""
    n = max(1, round(span / bay))
    b = span / n
    high = floors * storey + parapet
    _pane(p, face, 0, span, 0, high, frame)
    for f in range(floors):
        z0 = f * storey
        foot = 0.55 if f == 0 else 0.0
        for k in range(n):
            s0, s1 = k * b + 0.42, (k + 1) * b - 0.42
            if f == 0 and doors and k in doors:
                doors[k](p, face, s0, s1)
                continue
            _pane(p, face, s0, s1, z0 + foot, z0 + 1.05, spandrel)
            _car_courses(p, face, s0, s1, z0 + foot, z0 + 1.05, spandrel, 0.22)
            _car_sash(p, face, s0, s1, z0 + 1.1, z0 + storey - 0.5, rng)
        _pane(p, face, 0, span, z0 + storey - 0.5, z0 + storey, CAR_SLAB, o=0.06)
    _pane(p, face, 0, span, 0, 0.55, shade(frame, 0.82), o=0.04)
    for k in range(n + 1):
        s = k * b
        s0, s1 = max(0.0, s - 0.42), min(span, s + 0.42)
        _pane(p, face, s0, s1, 0, high, frame, o=0.14, k=1.04)
        edge = s1 if face.lit else s0
        tone = 0.8 if face.lit else 1.0
        p.polygon(
            [
                face.at(edge, 0, 0),
                face.at(edge, 0, 0.14),
                face.at(edge, high, 0.14),
                face.at(edge, high, 0),
            ],
            shade(frame, tone),
        )
    _pane(p, face, 0, span, high - parapet, high, frame, o=0.16)
    _bar(
        p,
        face.at(0, high - parapet, 0.16),
        face.at(span, high - parapet, 0.16),
        0.08 * M,
        face.tone(shade(frame, 0.75)),
    )


def _car_parapet_top(
    p: Painter, outer: tuple[float, float, float, float], z: float, rim: float, colour: RGB
) -> None:
    """The coping along the top of a parapet round a flat roof `rim` metres thick, `z` up."""
    u0, u1, v0, v1 = outer
    for strip in (
        [(u0, v1 - rim), (u1, v1 - rim), (u1, v1), (u0, v1)],
        [(u0, v0), (u0 + rim, v0), (u0 + rim, v1), (u0, v1)],
        [(u0, v0), (u1, v0), (u1, v0 + rim), (u0, v0 + rim)],
        [(u1 - rim, v0), (u1, v0), (u1, v1), (u1 - rim, v1)],
    ):
        _car_flat(p, strip, shade(colour, 1.1), z)


def _car_flat_roof(
    p: Painter, ground: tuple[float, float, float, float], z: float, parapet: float, colour: RGB
) -> None:
    """A flat roof of tarred felt inside a parapet `parapet` high round `ground`, with the inside
    of its far parapets: what shows over the walls drawn after it."""
    u0, u1, v0, v1 = ground
    rim = 0.35
    _car_flat(
        p,
        [(u0 + rim, v0 + rim), (u1 - rim, v0 + rim), (u1 - rim, v1 - rim), (u0 + rim, v1 - rim)],
        CAR_TAR,
        z,
    )
    rng = random.Random(int(u0 * 7 + v0 * 3))
    for _ in range(int((u1 - u0) * (v1 - v0) / 30)):
        a, b = rng.uniform(u0 + 1, u1 - 2), rng.uniform(v0 + 1, v1 - 2)
        _car_flat(
            p,
            [(a, b), (a + 1.6, b), (a + 1.6, b + 1.1), (a, b + 1.1)],
            shade(CAR_TAR, rng.uniform(0.9, 1.1)),
            z,
        )
    back = Face(CAR_SITE, u0 + rim, v1 - rim, True)
    _pane(p, back, 0, u1 - u0 - 2 * rim, z, z + parapet, colour, k=0.86)
    left = Face(CAR_SITE, u0 + rim, v0 + rim, False)
    _pane(p, left, 0, v1 - v0 - 2 * rim, z, z + parapet, colour, k=1.12)


def _car_water_tank(p: Painter, u: float, v: float, z: float) -> None:
    """A water tank on a roof: a round tank of timber staves bound with iron hoops under a
    conical lid, standing on four steel legs braced across."""
    legs = 3.6
    r = 1.7
    for du, dv in ((-1.1, 1.1), (1.1, 1.1), (-1.1, -1.1), (1.1, -1.1)):
        _bar(
            p,
            _car_at(u + du, v + dv, z),
            _car_at(u + du * 0.9, v + dv * 0.9, z + legs),
            0.16 * M,
            shade(CAR_IRON, 1.2),
        )
    for (a, b), (c, d) in (((-1.1, -1.1), (1.1, -1.1)), ((1.1, -1.1), (1.1, 1.1))):
        _car_hair(
            p, [_car_at(u + a, v + b, z + 0.3), _car_at(u + c, v + d, z + legs - 0.3)], CAR_IRON
        )
        _car_hair(
            p, [_car_at(u + c, v + d, z + 0.3), _car_at(u + a, v + b, z + legs - 0.3)], CAR_IRON
        )
    ring = [(u + r * math.cos(t), v + r * math.sin(t)) for t in _car_turns(16)]
    staves = (122, 86, 60)
    _car_loft(
        p,
        [(a, b, z + legs) for a, b in ring],
        [(a, b, z + legs + 2.8) for a, b in ring],
        staves,
        0.7,
    )
    for h in (0.5, 1.4, 2.3):
        _car_loft(
            p,
            [(u + (a - u) * 1.03, v + (b - v) * 1.03, z + legs + h) for a, b in ring],
            [(u + (a - u) * 1.03, v + (b - v) * 1.03, z + legs + h + 0.12) for a, b in ring],
            CAR_IRON,
            0.0,
            caps=False,
        )
    lid = [(u + (a - u) * 1.08, v + (b - v) * 1.08, z + legs + 2.8) for a, b in ring]
    tip = [(u + (a - u) * 0.05, v + (b - v) * 0.05, z + legs + 3.9) for a, b in ring]
    _car_loft(p, lid, tip, (80, 84, 88), 0.65)


def _car_cowl(p: Painter, u: float, v: float, z: float) -> None:
    """An extractor on a roof: a galvanised drum on a short trunk under a conical cowl."""
    ring = [(math.cos(t), math.sin(t)) for t in _car_turns(12)]
    tin = (176, 180, 182)
    _car_loft(
        p,
        [(u + 0.3 * x, v + 0.3 * y, z) for x, y in ring],
        [(u + 0.3 * x, v + 0.3 * y, z + 1.2) for x, y in ring],
        tin,
        0.6,
    )
    _car_loft(
        p,
        [(u + 0.6 * x, v + 0.6 * y, z + 1.2) for x, y in ring],
        [(u + 0.6 * x, v + 0.6 * y, z + 1.7) for x, y in ring],
        tin,
        0.6,
    )
    _car_loft(
        p,
        [(u + 0.75 * x, v + 0.75 * y, z + 1.85) for x, y in ring],
        [(u + 0.05 * x, v + 0.05 * y, z + 2.5) for x, y in ring],
        shade(tin, 0.9),
        0.6,
    )


def _car_daylight(
    scene: _CarScene,
    ground: tuple[float, float, float, float],
    floors: int,
    seed: int,
    storey: float = 4.2,
    bay: float = 6.0,
    tank: tuple[float, float] | None = None,
    lift: tuple[float, float] | None = None,
    doors: dict[int, Callable[[Painter, Face, float, float], None]] | None = None,
    vents: tuple[tuple[float, float], ...] = (),
) -> None:
    """A daylight factory on `ground` (u0, u1, v0, v1), `floors` storeys of `storey` metres: a
    frame of concrete filled with steel windows, a flat roof behind a parapet, the brick head of
    its stair and lift tower over it at `lift`, its water tank at `tank` and the cowls of the
    fans drawing the fumes out of its paint booths at `vents`."""
    u0, u1, v0, v1 = ground
    parapet = 1.0
    top = floors * storey

    def draw(p: Painter) -> None:
        rng = random.Random(seed)
        _car_flat_roof(p, ground, top, parapet, CAR_FRAME)
        for face, span in (
            (Face(CAR_SITE, u0, v0, True), u1 - u0),
            (Face(CAR_SITE, u1, v0, False), v1 - v0),
        ):
            _car_frame_wall(
                p, face, span, floors, storey, parapet, bay, rng, doors=doors if face.lit else None
            )
        _car_parapet_top(p, ground, top + parapet, 0.35, CAR_FRAME)
        if lift is not None:
            a, b = lift
            _car_block(
                p, (a, a + 5.0, b, b + 4.2, top, top + 4.2), CAR_BRICK, shade(CAR_FRAME, 1.05)
            )
            for f in (Face(CAR_SITE, a, b, True),):
                _car_courses(p, f, 0, 5.0, top, top + 4.0, CAR_BRICK)
                _pane(p, f, 1.8, 3.0, top + 0.1, top + 2.3, (60, 52, 48))
            _car_block(p, (a - 0.1, a + 5.1, b - 0.1, b + 4.3, top + 4.2, top + 4.5), CAR_FRAME)
        if tank is not None:
            _car_water_tank(p, tank[0], tank[1], top)
        for a, b in sorted(vents, key=lambda q: q[0] - q[1]):
            _car_cowl(p, a, b, top)

    extra = 8.3 if tank is not None else (4.5 if lift is not None else (2.6 if vents else 0.0))
    scene.put(
        (u0, u1, v0, v1, 0.0, top + parapet + extra), draw, (u0, u1, v0, v1, 0.0, top + parapet)
    )


def _car_sawtooth(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    high: float,
    teeth: int,
    rise: float,
    wall: RGB,
) -> None:
    """A sawtooth roof over a hall: `teeth` ridges along it, each a slope of slates rising to a
    strip of glazing facing the yard, capped with lead along its crest, the end of every tooth a
    gable of the hall's end wall."""
    w = (v1 - v0) / teeth
    for k in reversed(range(teeth)):
        a, b = v0 + k * w, v0 + (k + 1) * w
        slope = [(u0, a, high + rise), (u1, a, high + rise), (u1, b, high), (u0, b, high)]
        _car_facing(p, slope, CAR_SLATE, (0.0, rise, w))
        for t in (0.25, 0.5, 0.75):
            z = high + rise * (1 - t)
            _car_hair(
                p, [_car_at(u0, a + w * t, z), _car_at(u1, a + w * t, z)], shade(CAR_SLATE, 0.72)
            )
        glass = [(u0, a, high), (u1, a, high), (u1, a, high + rise), (u0, a, high + rise)]
        _car_facing(p, glass, CAR_NORTH_LIGHT, (0.0, -1.0, 0.0))
        p.polygon(
            [
                _car_at(u0, a, high + rise * 0.55),
                _car_at(u1, a, high + rise * 0.55),
                _car_at(u1, a, high + rise),
                _car_at(u0, a, high + rise),
            ],
            shade(CAR_SKY, 1.02),
        )
        n = max(2, round((u1 - u0) / 1.1))
        for j in range(n + 1):
            u = u0 + (u1 - u0) * j / n
            _car_hair(p, [_car_at(u, a, high), _car_at(u, a, high + rise)], shade(CAR_SASH, 1.2))
        _bar(
            p,
            _car_at(u0, a, high + rise * 0.5),
            _car_at(u1, a, high + rise * 0.5),
            0.07 * M,
            shade(CAR_SASH, 1.2),
        )
        _bar(p, _car_at(u0, a, high + rise), _car_at(u1, a, high + rise), 0.2 * M, (104, 118, 124))
        gable = [(u1, a, high), (u1, a, high + rise), (u1, b, high)]
        _car_facing(p, gable, wall, (1.0, 0.0, 0.0))
        _bar(p, _car_at(u1, a, high + rise), _car_at(u1, b, high), 0.18 * M, shade(CAR_SLAB, 0.8))


def _car_brick_face(
    p: Painter,
    face: Face,
    span: float,
    high: float,
    rng: random.Random,
    openings: tuple[tuple[float, float, float], ...] = (),
    inside: Callable[[Painter, float, float], None] | None = None,
    wall: RGB = CAR_BRICK,
    bay: float = 5.2,
) -> None:
    """A brick wall of a hall `span` long and `high` to its eaves: piers between great steel
    windows over a plinth of blue brick, a concrete cornice, and great doors (at, wide, tall) open
    on the shop inside, with what `inside` puts there. A window beside a door keeps to its side
    of it, and one over a door stands above it."""
    _pane(p, face, 0, span, 0, high, wall)
    _car_courses(p, face, 0, span, 0.7, high - 0.5, wall)
    _pane(p, face, 0, span, 0, 0.7, CAR_BLUE_BRICK)
    bays = max(1, round(span / bay))
    b = span / bays
    for k in range(bays):
        s0, s1 = k * b + 0.55, (k + 1) * b - 0.55
        z0 = 1.6
        for at, wide, tall in openings:
            left, right = at - wide / 2 - 0.6, at + wide + 1.2
            if s1 <= left or s0 >= right:
                continue
            if left - s0 >= 1.6:
                s1 = left
            elif s1 - right >= 1.6:
                s0 = right
            else:
                z0 = tall + 1.0
        if high - 1.0 - z0 > 0.9 and s1 - s0 > 1.0:
            _car_sash(p, face, s0, s1, z0, high - 1.0, rng)
            _pane(p, face, s0 - 0.1, s1 + 0.1, z0 - 0.15, z0, CAR_SLAB, o=0.1)
    for k in range(bays + 1):
        s = min(max(k * b, 0.3), span - 0.3)
        _pane(p, face, s - 0.3, s + 0.3, 0.7, high, shade(wall, 0.92), o=0.22)
        edge = s + 0.3 if face.lit else s - 0.3
        p.polygon(
            [
                face.at(edge, 0.7, 0),
                face.at(edge, 0.7, 0.22),
                face.at(edge, high, 0.22),
                face.at(edge, high, 0),
            ],
            shade(wall, 0.72 if face.lit else 0.95),
        )
    _pane(p, face, 0, span, high - 0.5, high, CAR_SLAB, o=0.24)
    for at, wide, tall in openings:
        _car_doorway(p, face, at, wide, tall, inside)


def _car_shed(
    scene: _CarScene,
    ground: tuple[float, float, float, float],
    high: float,
    teeth: int,
    seed: int,
    doors: tuple[tuple[float, float, float], ...] = (),
    end_doors: tuple[tuple[float, float, float], ...] = (),
    inside: Callable[[Painter, float, float], None] | None = None,
    wall: RGB = CAR_BRICK,
) -> None:
    """A long hall of brick on `ground` (u0, u1, v0, v1), `high` metres to its eaves, under a
    sawtooth roof of `teeth` glazed ridges, with great doors (at, wide, tall) in its lit wall and
    its end (_car_brick_face)."""
    u0, u1, v0, v1 = ground
    rise = min(2.4, (v1 - v0) / teeth * 0.55)

    def draw(p: Painter) -> None:
        rng = random.Random(seed)
        _car_brick_face(p, Face(CAR_SITE, u0, v0, True), u1 - u0, high, rng, doors, inside, wall)
        _car_brick_face(
            p, Face(CAR_SITE, u1, v0, False), v1 - v0, high, rng, end_doors, inside, wall
        )
        _car_sawtooth(p, u0, u1, v0, v1, high, teeth, rise, wall)

    scene.put((u0, u1, v0, v1, 0.0, high + rise), draw)


def _car_arched(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, dressing: RGB
) -> None:
    """A tall round-headed window from `s0` to `s1` and `z0` up to the crown of its arch at `z1`,
    small panes in iron glazing bars, a gauged arch of `dressing` over it and a sill."""
    r = (s1 - s0) / 2
    mid = (s0 + s1) / 2
    spring = z1 - r
    arc = [
        (mid - r * math.cos(t), spring + r * math.sin(t))
        for t in [k * math.pi / 10 for k in range(11)]
    ]
    outline = [(s0, z0), (s1, z0)] + arc[::-1]
    p.polygon([face.at(s, z) for s, z in outline], face.tone(CAR_GLASS))
    p.polygon(
        [face.at(s, z) for s, z in [(s0, spring - 0.6), (s1, spring - 0.6)] + arc[::-1]],
        face.tone(CAR_SKY, 0.85),
    )
    bar = face.tone(CAR_SASH)
    for t in (0.33, 0.66):
        s = s0 + (s1 - s0) * t
        _car_hair(
            p,
            [face.at(s, z0), face.at(s, spring + r * math.sin(math.acos(abs(s - mid) / r)) - 0.05)],
            bar,
        )
    z = z0 + 0.6
    while z < spring:
        _car_hair(p, [face.at(s0, z), face.at(s1, z)], bar)
        z += 0.6
    ring = [
        (mid - (r + 0.25) * math.cos(t), spring + (r + 0.25) * math.sin(t))
        for t in [k * math.pi / 10 for k in range(11)]
    ]
    for (sa, za), (sb, zb) in itertools.pairwise(ring):
        _bar(p, face.at(sa, za, 0.04), face.at(sb, zb, 0.04), 0.3 * M, face.tone(dressing))
    _pane(p, face, s0 - 0.15, s1 + 0.15, z0 - 0.2, z0, dressing, o=0.1)


def _car_stack(
    p: Painter,
    u: float,
    v: float,
    r: float,
    z0: float,
    z1: float,
    colour: RGB = CAR_STACK,
    band: RGB | None = None,
) -> None:
    """A tall steel stack from `z0` to `z1`: riveted rings in `colour`, bands every few metres
    in `band`, a flared cap and soot round its mouth."""
    ring = [(math.cos(t), math.sin(t)) for t in _car_turns(18)]

    def loft(rad: float, a: float, b: float, colour: RGB, outline: float = 0.0) -> None:
        _car_loft(
            p,
            [(u + rad * x, v + rad * y, a) for x, y in ring],
            [(u + rad * x, v + rad * y, b) for x, y in ring],
            colour,
            outline,
            caps=False,
        )

    loft(r, z0, z1, colour)
    z = z0 + 2.5
    while z < z1 - 1.5:
        if band is None:
            loft(r * 1.05, z, z + 0.2, shade(colour, 0.75))
        else:
            loft(r * 1.02, z, z + 0.9, band)
        z += 3.0
    loft(r * 1.18, z1 - 0.5, z1, shade(colour, 0.85))
    p.polygon([_car_at(u + r * 1.18 * x, v + r * 1.18 * y, z1) for x, y in ring], (48, 46, 46))
    p.polygon([_car_at(u + r * 0.95 * x, v + r * 0.95 * y, z1) for x, y in ring], (22, 20, 20))
    layer = _car_layer(p)
    _car_loft(
        layer,
        [(u + r * x, v + r * y, z1 - 3.0) for x, y in ring],
        [(u + r * x, v + r * y, z1 - 0.5) for x, y in ring],
        (20, 20, 20),
        0.0,
        caps=False,
    )
    _car_merge(p, layer, None, 0.35)


def _car_smoke(p: Painter, u: float, v: float, z: float, seed: int, puffs: int = 5) -> None:
    """A thin drift of pale smoke rising from a stack's mouth at (u, v, z) and leaning away."""
    rng = random.Random(seed)
    x, y = _car_at(u, v, z)
    blobs = []
    for k in range(puffs):
        r = (0.9 + 0.35 * k) * M
        cx = x + (0.7 * k + rng.uniform(-0.2, 0.2)) * M
        cy = y - (1.4 * k + 0.8) * M
        blobs.append((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8))
    p.soft(blobs, CAR_SMOKE, 0.55, 0.5)


def _car_power(
    scene: _CarScene,
    ground: tuple[float, float, float, float],
    high: float,
    stacks: int,
    stack_high: float,
    seed: int,
) -> None:
    """A power house of brick on `ground`, `high` to its eaves: tall round-headed windows between
    piers, a slate roof with a louvred lantern along its ridge, a round window in its gable, and
    a row of `stacks` steel stacks rising from its ridge, smoking."""
    u0, u1, v0, v1 = ground
    vm = (v0 + v1) / 2
    rise = (v1 - v0) * 0.32
    dressing = (214, 196, 160)

    def draw(p: Painter) -> None:
        lit, end = Face(CAR_SITE, u0, v0, True), Face(CAR_SITE, u1, v0, False)
        back = [(u0, vm, high + rise), (u1, vm, high + rise), (u1, v1, high), (u0, v1, high)]
        _car_facing(p, back, CAR_SLATE, (0, rise, (v1 - v0) / 2))
        for face, span in ((lit, u1 - u0), (end, v1 - v0)):
            _pane(p, face, 0, span, 0, high, CAR_BRICK)
            _car_courses(p, face, 0, span, 0.8, high, CAR_BRICK)
            _pane(p, face, 0, span, 0, 0.8, CAR_BLUE_BRICK)
            bays = max(2, round(span / 4.2))
            b = span / bays
            for k in range(bays):
                _car_arched(p, face, k * b + 0.9, (k + 1) * b - 0.9, 1.4, high - 1.2, dressing)
            for k in range(bays + 1):
                s = min(max(k * b, 0.35), span - 0.35)
                _pane(p, face, s - 0.35, s + 0.35, 0.8, high - 0.4, shade(CAR_BRICK, 0.94), o=0.2)
            _pane(p, face, 0, span, high - 0.45, high, dressing, o=0.25)
        gable = [(u1, v0, high), (u1, vm, high + rise), (u1, v1, high)]
        _car_facing(p, gable, CAR_BRICK, (1, 0, 0))
        oc = end.at(vm - v0, high + rise * 0.42)
        r = rise * 0.22 * M
        p.ellipse(oc[0] - r * 0.6, oc[1] - r, oc[0] + r * 0.6, oc[1] + r, shade(CAR_GLASS, 0.8))
        front = [(u0, v0, high), (u1, v0, high), (u1, vm, high + rise), (u0, vm, high + rise)]
        _car_facing(p, front, CAR_SLATE, (0, -rise, (v1 - v0) / 2))
        for t in (0.2, 0.4, 0.6, 0.8):
            _car_hair(
                p,
                [
                    _car_at(u0, v0 + (vm - v0) * t, high + rise * t),
                    _car_at(u1, v0 + (vm - v0) * t, high + rise * t),
                ],
                shade(CAR_SLATE, 0.72),
            )
        _bar(p, _car_at(u1, v0, high), _car_at(u1, vm, high + rise), 0.25 * M, shade(dressing, 0.8))
        la, lb = u0 + 2, u1 - 2
        _car_block(
            p,
            (la, lb, vm - 0.9, vm + 0.9, high + rise - 0.3, high + rise + 1.1),
            (196, 192, 180),
            CAR_SLATE,
        )
        lface = Face(CAR_SITE, la, vm - 0.9, True)
        k = 0.4
        while k < lb - la - 0.3:
            _car_hair(
                p, [lface.at(k, high + rise), lface.at(k, high + rise + 1.0)], shade(CAR_SASH, 1.3)
            )
            k += 0.5
        spots = [u0 + (u1 - u0) * (k + 0.5) / stacks for k in range(stacks)]
        for k, su in enumerate(spots):
            _car_stack(p, su, vm + 0.6, 0.85, high + rise - 0.6, stack_high)
            _car_smoke(p, su, vm + 0.6, stack_high, seed + k, 4 if k % 2 else 5)

    scene.put((u0, u1, v0, v1, 0.0, stack_high), draw, (u0, u1, v0, v1, 0.0, high + rise * 0.6))


# The yard


def _car_siding(scene: _CarScene, u0: float, u1: float, v: float, seed: int = 5) -> None:
    """A siding along u from `u0` to `u1` at `v`: a bed of ballast, sleepers and two rails, and
    a buffer stop of timber closing its end at `u1`."""
    _car_pave(
        scene,
        [(u0, v - 1.8), (u1 + 1.2, v - 1.8), (u1 + 1.2, v + 1.8), (u0, v + 1.8)],
        "gravel",
        2.0,
        False,
        seed,
        0.35,
    )

    def draw(p: Painter) -> None:
        k = u0 + 0.35
        while k < u1 + 0.6:
            _bar(p, _car_at(k, v - 1.3), _car_at(k, v + 1.3), 0.24 * M, CAR_SLEEPER)
            k += 0.7
        for side in (-0.72, 0.72):
            _bar(
                p,
                _car_at(u0, v + side),
                _car_at(u1 + 0.6, v + side),
                0.16 * M,
                shade(CAR_RAIL, 0.5),
            )
            _bar(
                p,
                _car_at(u0, v + side, 0.12),
                _car_at(u1 + 0.6, v + side, 0.12),
                0.08 * M,
                CAR_RAIL,
            )

    scene.flat(draw)

    def stop(p: Painter) -> None:
        for side in (-0.72, 0.72):
            _bar(
                p,
                _car_at(u1 - 0.2, v + side, 0.1),
                _car_at(u1 + 0.8, v + side, 1.1),
                0.14 * M,
                shade(CAR_RAIL, 0.6),
            )
        _car_block(p, (u1 + 0.5, u1 + 0.9, v - 1.3, v + 1.3, 0.7, 1.25), (150, 46, 38))
        _car_block(p, (u1 + 0.9, u1 + 1.1, v - 1.0, v + 1.0, 0.0, 1.1), CAR_SLEEPER)

    scene.put((u1 - 0.2, u1 + 1.1, v - 1.3, v + 1.3, 0.0, 1.25), stop)


def _car_wagon_wheels(
    p: Painter, u: float, v: float, spots: tuple[float, ...], r: float = 0.46
) -> None:
    """The wheels on the near side of a wagon standing at (u, v): an iron disc, a bright tyre
    and an axle box on a spring above each."""
    for a in spots:
        disc = [
            _car_at(u + a + r * math.cos(t), v - 0.98, r + r * math.sin(t)) for t in _car_turns(14)
        ]
        p.polygon(disc, (52, 50, 50), (34, 32, 32))
        inner = [
            _car_at(u + a + r * 0.78 * math.cos(t), v - 0.99, r + r * 0.78 * math.sin(t))
            for t in _car_turns(14)
        ]
        p.polygon(inner, (68, 66, 64))
        x, y = _car_at(u + a, v - 1.0, r)
        p.blob(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, (130, 128, 124))
        _car_block(
            p,
            (u + a - 0.22, u + a + 0.22, v - 1.08, v - 0.94, r + 0.15, r + 0.5),
            CAR_IRON,
            outline=0.0,
        )


def _car_buffers(p: Painter, u: float, v: float, z: float) -> None:
    """A pair of buffers on the end of a wagon facing +u at `u`, `z` up."""
    for side in (-0.85, 0.85):
        _car_block(
            p,
            (u, u + 0.4, v + side - 0.14, v + side + 0.14, z - 0.14, z + 0.14),
            (60, 60, 62),
            outline=0.0,
        )
        x, y = _car_at(u + 0.42, v + side, z)
        p.blob(x - 0.22 * M, y - 0.24 * M, x + 0.12 * M, y + 0.24 * M, (180, 178, 172))


def _car_steel_wagon(
    scene: _CarScene, u: float, v: float, paint: RGB, load: str, seed: int
) -> None:
    """A four-wheeled open wagon of planks on the siding at (u, v), its ironwork black, loaded
    with steel: sheets stacked flat, or bundles of bars."""
    rng = random.Random(seed)

    def draw(p: Painter) -> None:
        _car_block(p, (u - 3.1, u + 3.1, v - 0.95, v + 0.95, 0.8, 1.05), CAR_IRON)
        _car_wagon_wheels(p, u, v, (-1.6, 1.6))
        box = (u - 3.0, u + 3.0, v - 1.2, v + 1.2, 1.05, 2.1)
        _car_block(p, box, paint, shade(paint, 0.45))
        side = Face(CAR_SITE, u - 3.0, v - 1.2, True)
        for z in (1.31, 1.57, 1.83):
            _car_hair(p, [side.at(0, z), side.at(6.0, z)], shade(paint, 0.7))
        for s in (0.15, 1.6, 3.0, 4.4, 5.85):
            _bar(p, side.at(s, 1.05, 0.03), side.at(s, 2.1, 0.03), 0.1 * M, CAR_IRON)
        _bar(p, side.at(1.6, 1.1, 0.03), side.at(3.0, 2.05, 0.03), 0.08 * M, CAR_IRON)
        _bar(p, side.at(4.4, 1.1, 0.03), side.at(3.0, 2.05, 0.03), 0.08 * M, CAR_IRON)
        end = Face(CAR_SITE, u + 3.0, v - 1.2, False)
        for z in (1.31, 1.57, 1.83):
            _car_hair(p, [end.at(0, z), end.at(2.4, z)], shade(paint, 0.6))
        for a0, a1, b0, b1 in (
            (-3.0, 3.0, -1.2, -1.08),
            (-3.0, 3.0, 1.08, 1.2),
            (-3.0, -2.88, -1.2, 1.2),
            (2.88, 3.0, -1.2, 1.2),
        ):
            _car_flat(
                p,
                [(u + a0, v + b0), (u + a1, v + b0), (u + a1, v + b1), (u + a0, v + b1)],
                shade(paint, 1.15),
                2.1,
            )
        if load == "sheets":
            z = 1.6
            for _ in range(4):
                du = rng.uniform(-0.15, 0.15)
                _car_block(
                    p,
                    (u - 2.6 + du, u + 2.6 + du, v - 0.95, v + 0.95, z, z + 0.16),
                    shade(CAR_STEEL, rng.uniform(0.92, 1.06)),
                    shade(CAR_STEEL, 1.18),
                    0.55,
                )
                z += 0.16
        else:
            for k in range(3):
                b = -0.6 + k * 0.6
                for j in range(2):
                    _car_block(
                        p,
                        (
                            u - 2.85,
                            u + 2.85,
                            v + b - 0.24,
                            v + b + 0.24,
                            1.75 + j * 0.3,
                            2.05 + j * 0.3,
                        ),
                        shade((96, 98, 104), 1 + 0.06 * j),
                        shade((150, 152, 158), 1),
                        0.5,
                    )
                    x0, y0 = _car_at(u + 2.85, v + b - 0.24, 1.75 + j * 0.3)
                    x1, y1 = _car_at(u + 2.85, v + b + 0.24, 2.05 + j * 0.3)
                    for q in range(4):
                        t = (q + 0.5) / 4
                        p.point(x0 + (x1 - x0) * t, y0 + (y1 - y0) * (1 - t), (176, 178, 184))
        _car_buffers(p, u + 3.1, v, 1.0)

    scene.put((u - 3.2, u + 3.5, v - 1.2, v + 1.2, 0.0, 2.6), draw)


def _car_car_flat(scene: _CarScene, u: float, v: float, seed: int, cars: int = 3) -> None:
    """A long bogie wagon on the siding at (u, v), its deck of planks on a steel frame, with
    new cars chained down along it, chocked, nose to tail."""
    rng = random.Random(seed)
    deck = 1.15
    half = 6.6
    paints = [rng.choice(CAR_PAINTS) for _ in range(cars)]

    def draw(p: Painter) -> None:
        for a in (-4.6, 4.6):
            _car_block(p, (u + a - 1.2, u + a + 1.2, v - 0.95, v + 0.95, 0.25, 0.85), (50, 50, 52))
            _car_wagon_wheels(p, u + a, v, (-0.8, 0.8), 0.42)
        frame = (66, 64, 62)
        _car_block(p, (u - half, u + half, v - 1.3, v + 1.3, 0.85, deck), frame, (124, 96, 68))
        k = u - half + 0.4
        while k < u + half:
            _bar(p, _car_at(k, v - 1.3, deck), _car_at(k, v + 1.3, deck), 0.04 * M, (96, 72, 52))
            k += 0.55
        for k in range(6):
            x0, y0 = _car_at(u - half + 0.6 + k * 2.3, v - 1.3, deck)
            _bar(p, (x0, y0), (x0, y0 + 0.4 * M), 0.1 * M, shade(frame, 0.7))
        _car_buffers(p, u + half, v, 0.95)
        spacing = 2 * half / cars
        for k in range(cars):
            cu = u - half + spacing * (k + 0.5)
            _car_motor(p, cu, v, 0.0, paints[k], deck, "saloon" if k % 2 == 0 else "tourer")
            for da, db in ((-1.6, -0.75), (1.4, -0.75)):
                _car_hair(
                    p,
                    [_car_at(cu + da, v + db, deck + 0.4), _car_at(cu + da * 1.25, v - 1.25, deck)],
                    (70, 70, 72),
                )
            for da in (-1.75, 1.6):
                _car_block(
                    p,
                    (cu + da - 0.12, cu + da + 0.12, v - 0.95, v - 0.55, deck, deck + 0.22),
                    (150, 112, 74),
                    outline=0.0,
                )

    scene.put((u - half - 0.2, u + half + 0.5, v - 1.3, v + 1.3, 0.0, deck + 1.8), draw)


def _car_lorry(
    p: Painter, u: float, v: float, heading: float, paint: RGB, load: str, seed: int = 0
) -> None:
    """A lorry of the 1920s at its true size heading `heading` from (u, v): a tall bonnet behind
    a black radiator, a cab with a roof and open sides, solid tyres, and a bed of planks behind
    loaded with steel sheet, or, made long, a low bed carrying two new cars to the dealers."""
    c, s = math.cos(heading), math.sin(heading)
    rng = random.Random(seed)
    tail = -7.4 if load == "cars" else -3.2

    def d(a: float, b: float, h: float) -> CarSpot:
        return a * c - b * s, a * s + b * c, h

    def w(a: float, b: float, h: float) -> CarSpot:
        x, y, q = d(a, b, h)
        return u + x, v + y, q

    def pt(a: float, b: float, h: float) -> Point:
        return _car_at(*w(a, b, h))

    def prism_b(
        profile: list[tuple[float, float]], b0: float, b1: float, colour: RGB, edge: float = 0.62
    ) -> None:
        _car_loft(
            p, [w(a, b0, h) for a, h in profile], [w(a, b1, h) for a, h in profile], colour, edge
        )

    near = 1 if _car_dot(d(0, 1, 0), CAR_VIEW) > 0 else -1
    front = _car_dot(d(1, 0, 0), CAR_VIEW) > 0
    axles = [2.3, -1.9] if load != "cars" else [2.3, -4.6, -5.8]

    def wheel(a0: float, side: int) -> None:
        b0 = side * 0.82
        p.polygon(
            [pt(a0 + 0.5 * math.cos(t), b0, 0.5 + 0.5 * math.sin(t)) for t in _car_turns(14)],
            CAR_TYRE,
        )
        p.polygon(
            [
                pt(a0 + 0.32 * math.cos(t), b0 + side * 0.02, 0.5 + 0.32 * math.sin(t))
                for t in _car_turns(12)
            ],
            shade(paint, 0.9),
        )
        p.polygon(
            [
                pt(a0 + 0.1 * math.cos(t), b0 + side * 0.04, 0.5 + 0.1 * math.sin(t))
                for t in _car_turns(8)
            ],
            (60, 60, 60),
        )

    under = [w(tail - 0.2, -1.1, 0), w(3.3, -1.1, 0), w(3.3, 1.1, 0), w(tail - 0.2, 1.1, 0)]
    p.glaze([_car_at(*q) for q in under], (20, 18, 28), 0.4)
    for a in axles:
        wheel(a, -near)
    prism_b([(tail, 0.62), (3.15, 0.62), (3.15, 0.9), (tail, 0.9)], -0.5, 0.5, CAR_WING)

    def bed() -> None:
        prism_b([(tail, 0.9), (0.8, 0.9), (0.8, 1.1), (tail, 1.1)], -1.08, 1.08, (128, 98, 70))
        if load == "cars":
            for k, a in enumerate((-1.5 if not front else -5.6, -5.6 if not front else -1.5)):
                _car_motor(
                    p,
                    *w(a, 0, 0)[:2],
                    heading,
                    CAR_PAINTS[(seed + k * 3) % len(CAR_PAINTS)],
                    1.1,
                    "saloon",
                )
            return
        for side in (-1.04, 1.04):
            prism_b(
                [(tail, 1.1), (0.8, 1.1), (0.8, 1.5), (tail, 1.5)],
                side - 0.04,
                side + 0.04,
                (140, 108, 76),
            )
        z = 1.1
        for _ in range(4):
            da = rng.uniform(-0.1, 0.1)
            prism_b(
                [
                    (tail + 0.3 + da, z),
                    (0.5 + da, z),
                    (0.5 + da, z + 0.14),
                    (tail + 0.3 + da, z + 0.14),
                ],
                -0.92,
                0.92,
                shade(CAR_STEEL, rng.uniform(0.94, 1.06)),
                0.55,
            )
            z += 0.14

    def cab() -> None:
        prism_b([(0.85, 0.9), (1.05, 0.9), (1.05, 2.5), (0.85, 2.5)], -1.0, 1.0, shade(paint, 0.9))
        prism_b(
            [(0.75, 2.5), (2.05, 2.5), (2.05, 2.62), (0.75, 2.62)], -1.06, 1.06, shade(paint, 0.85)
        )
        for b in (-0.98, 0.98):
            _car_hair(p, [pt(1.98, b, 1.15), pt(1.98, b, 2.5)], CAR_IRON)
        prism_b([(1.05, 0.9), (2.0, 0.9), (2.0, 1.45), (1.05, 1.45)], -1.0, 1.0, paint)
        p.polygon(
            [pt(1.98, -0.9, 1.6), pt(1.98, 0.9, 1.6), pt(1.98, 0.9, 2.4), pt(1.98, -0.9, 2.4)],
            shade(CAR_SKY, 0.7),
        )
        p.polygon(
            [
                pt(1.3, near * 0.2, 1.45),
                pt(1.65, near * 0.2, 1.45),
                pt(1.65, near * 0.2, 1.95),
                pt(1.3, near * 0.2, 1.95),
            ],
            (64, 70, 110),
        )
        x, y = pt(1.45, near * 0.2, 2.1)
        p.blob(x - 0.15 * M, y - 0.15 * M, x + 0.15 * M, y + 0.15 * M, (222, 180, 150))

    def bonnet() -> None:
        _car_loft(
            p,
            [
                w(2.0, b, h)
                for b, h in (
                    (-0.52, 0.9),
                    (0.52, 0.9),
                    (0.52, 1.55),
                    (0.34, 1.65),
                    (-0.34, 1.65),
                    (-0.52, 1.55),
                )
            ],
            [
                w(3.05, b, h)
                for b, h in (
                    (-0.52, 0.9),
                    (0.52, 0.9),
                    (0.52, 1.55),
                    (0.34, 1.65),
                    (-0.34, 1.65),
                    (-0.52, 1.55),
                )
            ],
            paint,
        )
        _car_loft(
            p,
            [w(3.05, b, h) for b, h in ((-0.5, 0.75), (0.5, 0.75), (0.5, 1.72), (-0.5, 1.72))],
            [w(3.17, b, h) for b, h in ((-0.5, 0.75), (0.5, 0.75), (0.5, 1.72), (-0.5, 1.72))],
            (44, 44, 46),
        )
        if front:
            p.polygon(
                [
                    pt(3.18, -0.4, 0.85),
                    pt(3.18, 0.4, 0.85),
                    pt(3.18, 0.4, 1.62),
                    pt(3.18, -0.4, 1.62),
                ],
                (70, 68, 64),
            )
            _bar(p, pt(3.18, -0.5, 1.7), pt(3.18, 0.5, 1.7), 0.08 * M, (214, 180, 90))

    def wings(side: int) -> None:
        prism_b(
            [(1.6, 0.95), (2.0, 1.0), (2.85, 1.08), (2.95, 0.95)],
            side * 0.55,
            side * 1.02,
            CAR_WING,
        )

    wings(-near)
    for draw in [bed, cab, bonnet] if front else [bonnet, cab, bed]:
        draw()
    for a in axles:
        wheel(a, near)
    wings(near)


def _car_put_lorry(
    scene: _CarScene, u: float, v: float, heading: float, paint: RGB, load: str, seed: int = 0
) -> None:
    tail = 7.6 if load == "cars" else 3.4
    c, s = math.cos(heading), math.sin(heading)
    mid = (3.3 - tail) / 2
    cu, cv = u + mid * c, v + mid * s
    box = _car_box_of(cu, cv, heading, (3.3 + tail) / 2, 1.1, 2.9)
    scene.put(box, lambda p: _car_lorry(p, u, v, heading, paint, load, seed))


def _car_person(
    p: Painter, u: float, v: float, coat: RGB, cap: RGB = (64, 60, 56), z: float = 0.0
) -> None:
    """A worker 1.75 m tall standing at (u, v) in a coat or overalls and a flat cap."""
    x, y = _car_at(u, v, z)
    p.blob(x - 0.35 * M, y - 0.12 * M, x + 0.45 * M, y + 0.16 * M, (40, 38, 44))
    trousers = shade(coat, 0.72)
    _bar(p, (x - 0.11 * M, y), (x - 0.1 * M, y - 0.85 * M), 0.19 * M, trousers)
    _bar(p, (x + 0.11 * M, y), (x + 0.1 * M, y - 0.85 * M), 0.19 * M, shade(trousers, 0.85))
    p.polygon(
        [
            (x - 0.27 * M, y - 0.78 * M),
            (x + 0.27 * M, y - 0.78 * M),
            (x + 0.24 * M, y - 1.48 * M),
            (x - 0.24 * M, y - 1.48 * M),
        ],
        coat,
    )
    p.polygon(
        [
            (x + 0.02 * M, y - 0.8 * M),
            (x + 0.27 * M, y - 0.78 * M),
            (x + 0.24 * M, y - 1.48 * M),
            (x + 0.04 * M, y - 1.48 * M),
        ],
        shade(coat, 0.8),
    )
    p.blob(x - 0.13 * M, y - 1.73 * M, x + 0.13 * M, y - 1.46 * M, (224, 184, 152))
    p.blob(x - 0.17 * M, y - 1.8 * M, x + 0.19 * M, y - 1.64 * M, cap)


def _car_people(scene: _CarScene, spots: list[tuple[float, float]], seed: int) -> None:
    """Workers about the yard, in blue overalls, brown dust coats and the odd white coat."""
    rng = random.Random(seed)
    coats = [(58, 76, 118), (58, 76, 118), (122, 98, 66), (226, 224, 214), (70, 70, 74)]
    for u, v in spots:
        coat = rng.choice(coats)
        scene.put(
            (u - 0.3, u + 0.3, v - 0.3, v + 0.3, 0.0, 1.8),
            lambda p, u=u, v=v, coat=coat: _car_person(p, u, v, coat),
            False,
        )


def _car_tree(scene: _CarScene, u: float, v: float, high: float, seed: int) -> None:
    """A lime tree at its true size, `high` metres tall: a short trunk under a round crown of
    leaf clusters, lit on its left."""
    rng = random.Random(seed)
    wide = high * 0.36
    leaves = [(44, 74, 38), (62, 98, 48), (90, 128, 64), (118, 150, 78)]

    def draw(p: Painter) -> None:
        x, y = _car_at(u, v)
        _bar(p, (x, y), (x - 0.1 * M, y - high * 0.45 * M), 0.45 * M, (84, 66, 50))
        cx, cy = x, y - high * 0.62 * M
        clusters = []
        for _ in range(26):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(0, 1) ** 0.6
            clusters.append(
                (
                    cx + math.cos(a) * r * wide * M,
                    cy + math.sin(a) * r * wide * 0.85 * M,
                    rng.uniform(0.32, 0.5) * wide * M,
                )
            )
        clusters.sort(key=lambda q: q[1])
        for qx, qy, qr in clusters:
            light = ((cx - qx) + (cy - qy)) / (wide * M)
            k = 0 if light < -0.6 else 1 if light < 0.1 else 2
            p.blob(qx - qr, qy - qr * 0.9, qx + qr, qy + qr * 0.9, leaves[k])
            p.blob(qx - qr * 0.75, qy - qr * 0.85, qx + qr * 0.25, qy - qr * 0.05, leaves[k + 1])

    scene.put(
        (u - wide * 0.5, u + wide * 0.5, v - wide * 0.5, v + wide * 0.5, 0.0, high),
        draw,
        (u - wide * 0.6, u + wide * 0.6, v - wide * 0.6, v + wide * 0.6, high * 0.25, high * 0.9),
    )


def _car_lodge(scene: _CarScene, u0: float, u1: float, v0: float, v1: float) -> None:
    """A gate lodge of brick with a hipped slate roof, a chimney, a door and a window looking out
    on the gate."""

    def draw(p: Painter) -> None:
        high = 3.0
        _car_block(p, (u0, u1, v0, v1, 0.0, high), CAR_BRICK)
        lit, end = Face(CAR_SITE, u0, v0, True), Face(CAR_SITE, u1, v0, False)
        _car_courses(p, lit, 0, u1 - u0, 0.3, high, CAR_BRICK)
        _car_courses(p, end, 0, v1 - v0, 0.3, high, CAR_BRICK)
        _pane(p, lit, 0.6, 1.5, 0, 2.2, (52, 82, 66))
        _pane(p, lit, 2.1, (u1 - u0) - 0.6, 1.0, 2.3, CAR_GLASS)
        _pane(p, end, 0.8, (v1 - v0) - 0.8, 1.0, 2.3, CAR_GLASS)
        _pane(p, lit, 2.0, (u1 - u0) - 0.5, 0.85, 1.0, CAR_SLAB, o=0.1)
        eave = [
            (u0 - 0.3, v0 - 0.3),
            (u1 + 0.3, v0 - 0.3),
            (u1 + 0.3, v1 + 0.3),
            (u0 - 0.3, v1 + 0.3),
        ]
        mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
        ridge = [(mu - 0.6, mv), (mu + 0.6, mv), (mu + 0.6, mv), (mu - 0.6, mv)]
        _car_loft(
            p,
            [(a, b, high) for a, b in eave],
            [(a, b, high + 1.9) for a, b in ridge],
            CAR_SLATE,
            0.6,
        )
        _car_block(
            p,
            (mu + 0.6, mu + 1.2, mv + 0.2, mv + 0.8, high + 1.0, high + 2.6),
            CAR_BRICK,
            (60, 50, 46),
        )

    scene.put((u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3, 0.0, 5.6), draw)


def _car_pump(scene: _CarScene, u: float, v: float) -> None:
    """A petrol pump for filling the new cars: a tall green column with a glass cylinder and a
    white globe on top, its hose hanging at its side."""

    def draw(p: Painter) -> None:
        _car_block(p, (u - 0.3, u + 0.3, v - 0.3, v + 0.3, 0.0, 0.3), CAR_SLAB)
        _car_block(p, (u - 0.22, u + 0.22, v - 0.22, v + 0.22, 0.3, 2.1), (40, 86, 60))
        _car_block(p, (u - 0.18, u + 0.18, v - 0.18, v + 0.18, 2.1, 2.5), (210, 186, 110))
        x, y = _car_at(u, v, 2.75)
        p.ellipse(x - 0.28 * M, y - 0.3 * M, x + 0.28 * M, y + 0.3 * M, (246, 244, 236))
        hx, hy = _car_at(u + 0.22, v - 0.1, 1.6)
        _bar(p, (hx, hy), (hx + 0.2 * M, hy + 0.9 * M), 0.08 * M, (30, 30, 30))

    scene.put((u - 0.3, u + 0.3, v - 0.3, v + 0.3, 0.0, 3.0), draw)


def _car_fuel_tank(scene: _CarScene, u0: float, u1: float, v: float, r: float = 1.25) -> None:
    """A tank of motor spirit lying along u on two brick saddles, painted silver, with a ladder
    to the manhole on its top."""

    def draw(p: Painter) -> None:
        for a in (u0 + 1.0, u1 - 1.0):
            _car_block(p, (a - 0.4, a + 0.4, v - r * 0.8, v + r * 0.8, 0.0, 0.7), CAR_BRICK)
        ring = [(v + r * math.cos(t), 0.6 + r + r * math.sin(t)) for t in _car_turns(18)]
        _car_loft(
            p, [(u0, b, h) for b, h in ring], [(u1, b, h) for b, h in ring], (196, 198, 196), 0.62
        )
        for a in (u0 + 1.4, (u0 + u1) / 2, u1 - 1.4):
            _car_loft(
                p,
                [(a, b, h) for b, h in ring],
                [(a + 0.12, b, h) for b, h in ring],
                (160, 162, 160),
                0.0,
                caps=False,
            )
        _car_block(
            p,
            ((u0 + u1) / 2 - 0.3, (u0 + u1) / 2 + 0.3, v - 0.3, v + 0.3, 0.6 + 2 * r, 0.8 + 2 * r),
            (150, 152, 150),
        )
        _bar(
            p,
            _car_at(u1 + 0.3, v - 0.3, 0),
            _car_at(u1 + 0.3, v - 0.3, 0.6 + 2 * r),
            0.07 * M,
            CAR_IRON,
        )
        _bar(
            p,
            _car_at(u1 + 0.3, v + 0.3, 0),
            _car_at(u1 + 0.3, v + 0.3, 0.6 + 2 * r),
            0.07 * M,
            CAR_IRON,
        )

    scene.put((u0, u1 + 0.4, v - r, v + r, 0.0, 0.8 + 2 * r), draw)


def _car_steel_stack(scene: _CarScene, u: float, v: float, seed: int, layers: int = 6) -> None:
    """Sheets of steel stacked on timber bearers by a shop door, waiting for the presses."""
    rng = random.Random(seed)

    def draw(p: Painter) -> None:
        for a in (-1.4, 0.0, 1.4):
            _car_block(p, (u + a - 0.15, u + a + 0.15, v - 1.0, v + 1.0, 0.0, 0.18), (120, 92, 64))
        z = 0.18
        for _ in range(layers):
            du, dv = rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1)
            colour = shade(CAR_STEEL, rng.uniform(0.9, 1.06))
            _car_block(
                p,
                (u - 1.9 + du, u + 1.9 + du, v - 0.95 + dv, v + 0.95 + dv, z, z + 0.12),
                colour,
                shade(colour, 1.16),
                0.5,
            )
            z += 0.12

    scene.put((u - 2.0, u + 2.0, v - 1.0, v + 1.0, 0.0, 0.2 + 0.12 * layers), draw)


def _car_lamp(scene: _CarScene, u: float, v: float, high: float = 5.0) -> None:
    """A cast-iron lamp post with a lantern on its bracket."""

    def draw(p: Painter) -> None:
        _bar(p, _car_at(u, v, 0), _car_at(u, v, 0.5), 0.3 * M, CAR_IRON)
        _bar(p, _car_at(u, v, 0.5), _car_at(u, v, high), 0.13 * M, CAR_IRON)
        x, y = _car_at(u, v, high + 0.35)
        p.polygon(
            [
                (x - 0.3 * M, y - 0.2 * M),
                (x + 0.3 * M, y - 0.2 * M),
                (x + 0.2 * M, y + 0.35 * M),
                (x - 0.2 * M, y + 0.35 * M),
            ],
            (240, 232, 196),
        )
        p.polygon(
            [(x - 0.38 * M, y - 0.2 * M), (x, y - 0.5 * M), (x + 0.38 * M, y - 0.2 * M)], CAR_IRON
        )

    scene.put((u - 0.2, u + 0.2, v - 0.2, v + 0.2, 0.0, high + 0.8), draw, False)


# Test tracks


def _car_lay(
    p: Painter,
    outline: list[tuple[float, float]],
    holes: list[list[tuple[float, float]]],
    surface: str,
    kerb: bool = True,
    seed: int = 0,
) -> None:
    """Lays `surface` over the ground inside `outline` and outside `holes` (u, v corners), as
    grounds.lay does, so a track can run round a field of the map's own grass."""
    k = fineness()
    ax, ay = p.anchor

    def px(points: list[tuple[float, float]]) -> list[Point]:
        return [(ax + x * k, ay + y * k) for x, y in (_car_at(u, v) for u, v in points)]

    mask = Image.new("L", p.image.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.polygon(px(outline), fill=255)
    for hole in holes:
        draw.polygon(px(hole), fill=0)
    box = mask.getbbox()
    if box is None:
        return
    pad = 3
    x0, y0 = max(box[0] - pad, 0), max(box[1] - pad, 0)
    x1, y1 = min(box[2] + pad, p.image.width), min(box[3] + pad, p.image.height)
    part = mask.crop((x0, y0, x1, y1))
    py, pxs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    x = (pxs + 0.5 - ax) / (k * M)
    y = (py + 0.5 - ay) / (k * M)
    u, v = (x + 2 * y) / 2, (x - 2 * y) / 2
    rgb, _ = grounds.SURFACES[surface](u, v, seed)
    alpha = np.asarray(part, dtype=np.float32) / 255
    if kerb:
        core = part.filter(ImageFilter.MinFilter(max(3, int(grounds.KERB * M * k * 2) | 1)))
        band = (alpha > 0.5) & (np.asarray(core, dtype=np.float32) < 128)
        rgb[band] = np.asarray(grounds.KERB_STONE, np.float32)
    pixels = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    layer = Image.new("RGBA", p.image.size, (0, 0, 0, 0))
    layer.paste(Image.fromarray(pixels, "RGBA"), (x0, y0))
    p.image.alpha_composite(layer)


def _car_stadium(
    cu: float, cv: float, half: float, r: float, steps: int = 18
) -> list[tuple[float, float]]:
    """Points round a test track's line `r` from its middle: two straights along u from
    `cu - half` to `cu + half` and a half circle at either end."""
    out = []
    for k in range(steps + 1):
        t = math.radians(-90 + 180 * k / steps)
        out.append((cu + half + r * math.cos(t), cv + r * math.sin(t)))
    for k in range(steps + 1):
        t = math.radians(90 + 180 * k / steps)
        out.append((cu - half + r * math.cos(t), cv + r * math.sin(t)))
    return out


@dataclass(frozen=True)
class _CarCurve:
    """A banked curve of a test track round (cu, cv) from angle `a0` to `a1` in degrees, its
    lane from `r_in` to `r_out`, its outer edge `bank` metres over its inner one where it is
    banked fully, standing `z0` up, its retaining wall rising from `foot` to `wall` metres out."""

    cu: float
    cv: float
    a0: float
    a1: float
    r_in: float
    r_out: float
    bank: float
    z0: float = 0.0
    foot: float = 0.0
    wall: float = 0.0

    def lean(self, t: float) -> float:
        """How fully banked the curve is at angle `t`, easing in over its first and last 40°."""
        x = min(1.0, max(0.0, min(t - self.a0, self.a1 - t) / 40))
        return x * x * (3 - 2 * x)

    def at(self, r: float, t: float) -> CarSpot:
        a = math.radians(t)
        rise = (
            self.bank
            * self.lean(t)
            * min(1.0, max(0.0, (r - self.r_in) / (self.r_out - self.r_in)))
        )
        return self.cu + r * math.cos(a), self.cv + r * math.sin(a), self.z0 + rise

    def place(self, t: float, share: float) -> tuple[float, float, float, float, float]:
        """Where a car running round the curve at angle `t`, `share` of the way across its lane,
        stands, which way it heads and how far it leans."""
        r = self.r_in + (self.r_out - self.r_in) * share
        u, v, z = self.at(r, t)
        roll = -math.atan(self.bank * self.lean(t) / (self.r_out - self.r_in))
        return u, v, z, math.radians(t + 90), roll

    def faces(self, steps: int = 20) -> tuple[list, list]:
        """The faces of the lane and of the retaining wall round its outside, each with the way
        its outside lies."""
        surfaces, walls = [], []
        out = self.wall or self.r_out
        for k in range(steps):
            t0 = self.a0 + (self.a1 - self.a0) * k / steps
            t1 = self.a0 + (self.a1 - self.a0) * (k + 1) / steps
            tm = math.radians((t0 + t1) / 2)
            lane = [
                self.at(self.r_in, t0),
                self.at(self.r_in, t1),
                self.at(self.r_out, t1),
                self.at(self.r_out, t0),
            ]
            surfaces.append((lane, (-math.cos(tm) * 0.3, -math.sin(tm) * 0.3, 1.0)))
            top0, top1 = self.at(self.r_out, t0)[2] + 0.5, self.at(self.r_out, t1)[2] + 0.5
            c0, s0 = math.cos(math.radians(t0)), math.sin(math.radians(t0))
            c1, s1 = math.cos(math.radians(t1)), math.sin(math.radians(t1))
            rim = [
                (self.cu + self.r_out * c0, self.cv + self.r_out * s0, top0),
                (self.cu + self.r_out * c1, self.cv + self.r_out * s1, top1),
                (self.cu + out * c1, self.cv + out * s1, top1),
                (self.cu + out * c0, self.cv + out * s0, top0),
            ]
            surfaces.append((rim, (0.0, 0.0, 1.0)))
            inner = [
                (self.cu + self.r_out * c0, self.cv + self.r_out * s0, self.at(self.r_out, t0)[2]),
                (self.cu + self.r_out * c1, self.cv + self.r_out * s1, self.at(self.r_out, t1)[2]),
                (self.cu + self.r_out * c1, self.cv + self.r_out * s1, top1),
                (self.cu + self.r_out * c0, self.cv + self.r_out * s0, top0),
            ]
            surfaces.append((inner, (-math.cos(tm), -math.sin(tm), 0.0)))
            wall = [
                (self.cu + out * c0, self.cv + out * s0, self.foot),
                (self.cu + out * c1, self.cv + out * s1, self.foot),
                (self.cu + out * c1, self.cv + out * s1, top1),
                (self.cu + out * c0, self.cv + out * s0, top0),
            ]
            walls.append((wall, (math.cos(tm), math.sin(tm), 0.0)))
        return surfaces, walls


def _car_depth(points: list[CarSpot]) -> float:
    q = _car_mean(points)
    return q[0] - q[1] + q[2] * 0.5


def _car_draw_faces(p: Painter, faces: list, colour: RGB, edge: float | None = None) -> None:
    """Faces (points, outside) drawn back to front, those facing the viewer, lit by their way,
    with an edge `edge` as dark if given."""
    for points, outward in sorted(faces, key=lambda f: _car_depth(f[0])):
        n = _car_normal(points)
        if _car_dot(n, outward) < 0:
            n = (-n[0], -n[1], -n[2])
        if _car_dot(n, CAR_VIEW) <= 1e-6:
            continue
        fill = _car_lit(colour, n)
        p.polygon([_car_at(*q) for q in points], fill, shade(fill, edge) if edge else None)


def _car_curve_marks(p: Painter, curve: _CarCurve, seed: int) -> None:
    """The dark bands tyres have worn round a curve's lane, and the gutter along its inside."""
    layer = _car_layer(p)
    ts = [curve.a0 + (curve.a1 - curve.a0) * k / 24 for k in range(25)]
    for share, wide in ((0.32, 0.12), (0.62, 0.1)):
        lo = curve.r_in + (curve.r_out - curve.r_in) * (share - wide)
        hi = curve.r_in + (curve.r_out - curve.r_in) * (share + wide)
        band = [_car_at(*curve.at(lo, t)) for t in ts] + [
            _car_at(*curve.at(hi, t)) for t in ts[::-1]
        ]
        layer.polygon(band, (60, 58, 56))
    _car_merge(p, layer, None, 0.14)
    _car_hair(p, [_car_at(*curve.at(curve.r_in + 0.05, t)) for t in ts], (110, 108, 102))


def _car_lane_marks(
    p: Painter, u0: float, u1: float, v_in: float, v_out: float, z: float = 0.0
) -> None:
    """The dark bands tyres have worn along a straight of a test track."""
    layer = _car_layer(p)
    for share, wide in ((0.32, 0.12), (0.62, 0.1)):
        a = v_in + (v_out - v_in) * (share - wide)
        b = v_in + (v_out - v_in) * (share + wide)
        layer.polygon(
            [_car_at(u0, a, z), _car_at(u1, a, z), _car_at(u1, b, z), _car_at(u0, b, z)],
            (60, 58, 56),
        )
    _car_merge(p, layer, None, 0.14)


def _car_circuit(
    scene: _CarScene,
    cu: float,
    cv: float,
    half: float,
    r_in: float,
    r_out: float,
    bank: float,
    seed: int,
    runners: tuple[tuple[str, float, float], ...] = (),
) -> None:
    """A test track on the ground round a field of grass: two straights along u and a curve at
    either end, of concrete with a kerb, its curves banked `bank` metres behind retaining walls,
    and new cars running round it: ("left"/"right", angle, share) on a curve, ("straight", u,
    share) on a straight."""
    outer, inner = (
        _car_stadium(cu, cv, half, r_out + (0.5 if bank else 0)),
        _car_stadium(cu, cv, half, r_in),
    )

    def ground(p: Painter) -> None:
        _car_lay(p, outer, [inner], "concrete", True, seed)

    scene.ground(ground)

    def marks(p: Painter) -> None:
        for side in (-1, 1):
            _car_lane_marks(p, cu - half, cu + half, cv + side * r_in, cv + side * r_out)

    scene.flat(marks)
    rng = random.Random(seed)
    curves = {
        "right": _CarCurve(cu + half, cv, -90, 90, r_in, r_out, bank, wall=r_out + 0.5),
        "left": _CarCurve(cu - half, cv, 90, 270, r_in, r_out, bank, wall=r_out + 0.5),
    }
    for where, a, share in runners:
        if where != "straight":
            continue
        side = -1 if share < 0 else 1
        r = r_in + (r_out - r_in) * abs(share)
        heading = 0.0 if side < 0 else math.pi
        _car_put(
            scene,
            a,
            cv + side * r,
            heading,
            rng.choice(CAR_PAINTS),
            "tourer" if rng.random() < 0.5 else "saloon",
        )
    if not bank:
        for name, curve in curves.items():
            for where, a, share in runners:
                if where == name:
                    u, v, _, heading, _ = curve.place(a, share)
                    _car_put(scene, u, v, heading, rng.choice(CAR_PAINTS))
        return
    for name, curve in curves.items():
        mine = [(a, share, rng.choice(CAR_PAINTS)) for where, a, share in runners if where == name]

        def draw(p: Painter, curve: _CarCurve = curve, mine: list = mine, name: str = name) -> None:
            surfaces, walls = curve.faces(22)
            _car_draw_faces(p, surfaces, CAR_TRACK)
            _car_curve_marks(p, curve, seed + (1 if name == "left" else 2))
            for a, share, paint in sorted(mine, key=lambda q: -q[0] if name == "left" else q[0]):
                u, v, z, heading, roll = curve.place(a, share)
                _car_motor(p, u, v, heading, paint, z, "saloon", roll)
            _car_draw_faces(p, walls, (186, 180, 166), 0.92)

        cx = curve.cu
        box = (
            cx - r_out - 0.6,
            cx + r_out + 0.6,
            cv - r_out - 0.6,
            cv + r_out + 0.6,
            0.0,
            bank + 0.6,
        )
        if name == "left":
            box = (cx - r_out - 0.6, cx, cv - r_out - 0.6, cv + r_out + 0.6, 0.0, bank + 0.6)
        else:
            box = (cx, cx + r_out + 0.6, cv - r_out - 0.6, cv + r_out + 0.6, 0.0, bank + 0.6)
        scene.put(box, draw, False)


def _car_timing_hut(scene: _CarScene, u: float, v: float) -> None:
    """A timekeeper's hut of boards beside the track, a clock over its window and a small flag."""

    def draw(p: Painter) -> None:
        _car_block(p, (u - 1.2, u + 1.2, v - 1.0, v + 1.0, 0.0, 2.6), (232, 226, 206))
        lit = Face(CAR_SITE, u - 1.2, v - 1.0, True)
        for s in (0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1):
            _car_hair(p, [lit.at(s, 0.1), lit.at(s, 2.5)], shade((232, 226, 206), 0.8))
        _pane(p, lit, 0.5, 1.9, 1.2, 2.1, CAR_GLASS)
        _car_loft(
            p,
            [
                (a, b, 2.6)
                for a, b in (
                    (u - 1.5, v - 1.3),
                    (u + 1.5, v - 1.3),
                    (u + 1.5, v + 1.3),
                    (u - 1.5, v + 1.3),
                )
            ],
            [(a, b, 3.4) for a, b in ((u - 0.4, v), (u + 0.4, v), (u + 0.4, v), (u - 0.4, v))],
            (120, 56, 48),
            0.6,
        )
        _bar(p, _car_at(u, v, 3.3), _car_at(u, v, 5.2), 0.06 * M, (230, 228, 220))
        x, y = _car_at(u, v, 5.2)
        p.polygon([(x, y), (x + 0.9 * M, y + 0.25 * M), (x, y + 0.5 * M)], (200, 46, 42))

    scene.put((u - 1.5, u + 1.5, v - 1.3, v + 1.3, 0.0, 5.3), draw)


def _car_bay_door(
    inside: Callable[[Painter, float, float], None] | None, tall: float = 3.6
) -> Callable[[Painter, Face, float, float], None]:
    """A ground-floor bay of a daylight factory opened as a door, its leaves folded inside."""

    def draw(p: Painter, face: Face, s0: float, s1: float) -> None:
        _pane(p, face, s0, s1, 0.0, 4.2, CAR_BRICK)
        _car_doorway(p, face, (s0 + s1) / 2, s1 - s0 - 0.8, tall, inside, leaves=False)

    return draw


def _car_stack_item(
    scene: _CarScene,
    u: float,
    v: float,
    r: float,
    high: float,
    colour: RGB,
    band: RGB | None,
    seed: int,
) -> None:
    """A stack standing on its own brick foot in the yard, smoking."""

    def draw(p: Painter) -> None:
        _car_block(
            p,
            (u - r - 0.5, u + r + 0.5, v - r - 0.5, v + r + 0.5, 0.0, 2.2),
            CAR_BRICK,
            shade(CAR_SLAB, 0.9),
        )
        _car_stack(p, u, v, r, 2.2, high, colour, band)
        _car_smoke(p, u, v, high, seed, 5)

    scene.put(
        (u - r - 0.5, u + r + 0.5, v - r - 0.5, v + r + 0.5, 0.0, high),
        draw,
        (u - r, u + r, v - r, v + r, 0.0, high * 0.7),
    )


def _car_glass_hall(
    scene: _CarScene,
    ground: tuple[float, float, float, float],
    high: float,
    seed: int,
    end_doors: tuple[tuple[float, float, float], ...] = (),
    side_doors: tuple[tuple[float, float, float], ...] = (),
    inside: Callable[[Painter, float, float], None] | None = None,
) -> None:
    """The final-assembly hall: long walls of brick and steel windows (_car_brick_face) under a
    great pitched roof of glass in iron glazing bars, like a station's train shed, a louvred
    ventilator along its ridge, and its end a glazed screen over the doors the cars come out of."""
    u0, u1, v0, v1 = ground
    um = (u0 + u1) / 2
    rise = (u1 - u0) * 0.34
    top = high + rise

    def plane(p: Painter, ua: float, ub: float, za: float, zb: float, outward: CarSpot) -> None:
        corners = [(ua, v0, za), (ub, v0, zb), (ub, v1, zb), (ua, v1, za)]
        _car_facing(p, corners, CAR_NORTH_LIGHT, outward)
        rng = random.Random(seed + int(ua))
        n = max(4, round((v1 - v0) / 0.9))
        for k in range(n):
            if rng.random() < 0.12:
                va, vb = v0 + (v1 - v0) * k / n, v0 + (v1 - v0) * (k + 1) / n
                t0, t1 = sorted((rng.uniform(0.1, 0.5), rng.uniform(0.5, 0.9)))
                pts = [
                    (ua + (ub - ua) * t, v, za + (zb - za) * t)
                    for t, v in ((t0, va), (t0, vb), (t1, vb), (t1, va))
                ]
                p.polygon([_car_at(*q) for q in pts], (78, 92, 104))
        for k in range(n + 1):
            v = v0 + (v1 - v0) * k / n
            _car_hair(p, [_car_at(ua, v, za), _car_at(ub, v, zb)], (70, 78, 84))
        for t in (0.33, 0.66):
            _bar(
                p,
                _car_at(ua + (ub - ua) * t, v0, za + (zb - za) * t),
                _car_at(ua + (ub - ua) * t, v1, za + (zb - za) * t),
                0.08 * M,
                (84, 92, 98),
            )
        sheen = [
            (ua + (ub - ua) * 0.15, v0 + 2),
            (ua + (ub - ua) * 0.55, v0 + 2),
            (ua + (ub - ua) * 0.75, v0 + 9),
            (ua + (ub - ua) * 0.35, v0 + 9),
        ]
        p.glaze(
            [_car_at(u, v, za + (zb - za) * (u - ua) / (ub - ua)) for u, v in sheen],
            (250, 252, 255),
            0.18,
        )

    def draw(p: Painter) -> None:
        rng = random.Random(seed)
        side = Face(CAR_SITE, u1, v0, False)
        _car_brick_face(p, side, v1 - v0, high, rng, side_doors, inside)
        plane(p, u0, um, high, top, (-rise, 0.0, (u1 - u0) / 2))
        plane(p, um, u1, top, high, (rise, 0.0, (u1 - u0) / 2))
        for ua, ub in ((u0 - 0.2, u0 + 0.2), (u1 - 0.2, u1 + 0.2)):
            _car_flat(p, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], CAR_SLAB, high)
        _car_block(
            p,
            (um - 0.7, um + 0.7, v0 + 1.0, v1 - 1.0, top - 0.3, top + 0.9),
            (210, 206, 194),
            CAR_SLATE,
            0.6,
        )
        vent = Face(CAR_SITE, um + 0.7, v0 + 1.0, False)
        k = 0.3
        while k < v1 - v0 - 2.2:
            _car_hair(p, [vent.at(k, top - 0.2), vent.at(k, top + 0.8)], (120, 120, 116))
            k += 0.45
        end = Face(CAR_SITE, u0, v0, True)
        _car_brick_face(p, end, u1 - u0, high, rng, end_doors, inside, bay=u1 - u0)
        gable = [end.at(0, high), end.at(u1 - u0, high), end.at(um - u0, top)]
        p.polygon(gable, CAR_NORTH_LIGHT)
        p.polygon(
            [
                end.at(0.6, high + 0.3),
                end.at(u1 - u0 - 0.6, high + 0.3),
                end.at(um - u0, top - 0.5),
            ],
            shade(CAR_SKY, 0.95),
        )
        for k in range(1, 12):
            s = (u1 - u0) * k / 12
            ztop = high + rise * (1 - abs(s - (um - u0)) / ((u1 - u0) / 2))
            _car_hair(p, [end.at(s, high), end.at(s, ztop)], (70, 78, 84))
        for t in (0.35, 0.7):
            z = high + rise * t
            half = (u1 - u0) / 2 * (1 - t)
            _car_hair(p, [end.at(um - u0 - half, z), end.at(um - u0 + half, z)], (70, 78, 84))
        _bar(p, end.at(0, high, 0.1), end.at(um - u0, top, 0.1), 0.25 * M, (232, 228, 214))
        _bar(p, end.at(um - u0, top, 0.1), end.at(u1 - u0, high, 0.1), 0.25 * M, (210, 206, 192))

    scene.put((u0, u1, v0, v1, 0.0, top + 0.9), draw)


def _car_press(p: Painter, u: float, v: float) -> None:
    """A great press for body panels seen through a door: two columns, a bed and a crown, in
    machine green, with a sheet of steel on its bed."""
    green = (54, 88, 70)
    for du in (-1.3, 1.3):
        _car_block(p, (u + du - 0.35, u + du + 0.35, v - 0.6, v + 0.6, 0.0, 4.2), green)
    _car_block(p, (u - 1.6, u + 1.6, v - 0.8, v + 0.8, 0.0, 1.0), shade(green, 0.9))
    _car_block(p, (u - 1.0, u + 1.0, v - 0.6, v + 0.6, 1.0, 1.15), CAR_STEEL)
    _car_block(p, (u - 1.7, u + 1.7, v - 0.8, v + 0.8, 3.4, 4.6), green)


def _car_press_shop(
    scene: _CarScene,
    ground: tuple[float, float, float, float],
    high: float,
    seed: int,
    end_doors: tuple[tuple[float, float, float], ...] = (),
    side_doors: tuple[tuple[float, float, float], ...] = (),
) -> None:
    """The press shop: a tall hall of brick (_car_brick_face) under a low roof with a glazed
    monitor along its ridge, its doors open on the great presses stamping out panels."""
    u0, u1, v0, v1 = ground
    um = (u0 + u1) / 2
    m = min(1.8, (u1 - u0) * 0.2)
    low, mon, crown = high + 1.0, high + 2.5, high + 3.1

    def press(p: Painter, u: float, v: float) -> None:
        _car_press(p, u, v)

    def draw(p: Painter) -> None:
        rng = random.Random(seed)
        _car_facing(
            p,
            [(u0, v0, high), (um - m, v0, low), (um - m, v1, low), (u0, v1, high)],
            CAR_SLATE,
            (-1.0, 0.0, 2.0),
        )
        _car_facing(
            p,
            [(um - m, v0, mon), (um, v0, crown), (um, v1, crown), (um - m, v1, mon)],
            CAR_SLATE,
            (-1.0, 0.0, 2.0),
        )
        _car_facing(
            p,
            [(um, v0, crown), (um + m, v0, mon), (um + m, v1, mon), (um, v1, crown)],
            CAR_SLATE,
            (1.0, 0.0, 2.0),
        )
        glass = [(um + m, v0, low), (um + m, v1, low), (um + m, v1, mon), (um + m, v0, mon)]
        _car_facing(p, glass, CAR_NORTH_LIGHT, (1.0, 0.0, 0.0))
        k = v0 + 0.6
        while k < v1:
            _car_hair(p, [_car_at(um + m, k, low), _car_at(um + m, k, mon)], CAR_SASH)
            k += 0.8
        _car_facing(
            p,
            [(um + m, v0, low), (u1, v0, high), (u1, v1, high), (um + m, v1, low)],
            CAR_SLATE,
            (1.0, 0.0, 2.0),
        )
        for t in (0.5,):
            _car_hair(
                p,
                [
                    _car_at(um + m + (u1 - um - m) * t, v0, low - (low - high) * t),
                    _car_at(um + m + (u1 - um - m) * t, v1, low - (low - high) * t),
                ],
                shade(CAR_SLATE, 0.7),
            )
        side = Face(CAR_SITE, u1, v0, False)
        _car_brick_face(p, side, v1 - v0, high, rng, side_doors, press)
        end = Face(CAR_SITE, u0, v0, True)
        _car_brick_face(p, end, u1 - u0, high, rng, end_doors, press, bay=u1 - u0)
        outline = [
            (0, high),
            (um - m - u0, low),
            (um - m - u0, mon),
            (um - u0, crown),
            (um + m - u0, mon),
            (um + m - u0, low),
            (u1 - u0, high),
        ]
        p.polygon([end.at(s, z) for s, z in outline], CAR_BRICK)
        _car_courses(p, end, 0.3, u1 - u0 - 0.3, high, mon, CAR_BRICK)
        p.polygon(
            [
                end.at(s, z)
                for s, z in (
                    (um - m - u0 + 0.3, low + 0.2),
                    (um + m - u0 - 0.3, low + 0.2),
                    (um + m - u0 - 0.3, mon - 0.2),
                    (um - m - u0 + 0.3, mon - 0.2),
                )
            ],
            CAR_GLASS,
        )
        for (sa, za), (sb, zb) in itertools.pairwise(outline):
            _bar(p, end.at(sa, za, 0.1), end.at(sb, zb, 0.1), 0.2 * M, CAR_SLAB)

    scene.put((u0, u1, v0, v1, 0.0, crown), draw)


def _car_roof_box(p: Painter, u: float, v: float, z: float) -> None:
    """The timekeepers' box on a roof track's field: a small glazed room of rendered concrete
    under a flat roof with a deep brim."""
    _car_block(p, (u - 1.5, u + 1.5, v - 1.0, v + 1.0, z, z + 2.5), CAR_RENDER)
    lit = Face(CAR_SITE, u - 1.5, v - 1.0, True)
    _pane(p, lit, 0.3, 2.7, 1.0, 2.1, CAR_GLASS)
    _pane(p, lit, 0.3, 2.7, 1.6, 2.1, CAR_SKY, k=0.9)
    end = Face(CAR_SITE, u + 1.5, v - 1.0, False)
    _pane(p, end, 0.3, 1.7, 1.0, 2.1, CAR_GLASS)
    _car_block(p, (u - 1.8, u + 1.8, v - 1.3, v + 1.3, z + 2.5, z + 2.72), shade(CAR_RENDER, 1.05))


def _car_lingotto(
    scene: _CarScene,
    ground: tuple[float, float, float, float],
    floors: int,
    seed: int,
    roof_cars: tuple[tuple[str, float, float], ...],
    storey: float = 4.2,
    doors: dict[int, Callable[[Painter, Face, float, float], None]] | None = None,
) -> None:
    """A great factory like Fiat's Lingotto on `ground`: `floors` storeys of a concrete frame
    rendered cream and glazed bay after bay, its end rounded round the ramp the cars climb, its
    windows winding up it, and on its roof a test track: two straights and two curves banked
    steeply behind their parapets, with new cars running round it ("left"/"right", angle, share
    across the lane, or "front"/"back", u, share)."""
    u0, u1, v0, v1 = ground
    big = (v1 - v0) / 2
    vm = (v0 + v1) / 2
    ue = u1 - big
    top = floors * storey
    parapet = 1.0
    r_out = big - 0.7
    r_in = r_out - 3.8
    bank = 2.6
    curves = {
        "left": _CarCurve(
            u0 + big, vm, 90, 270, r_in, r_out, bank, top, top + parapet - 0.05, big - 0.2
        ),
        "right": _CarCurve(
            ue, vm, -90, 90, r_in, r_out, bank, top, top + parapet - 0.05, big - 0.2
        ),
    }
    rng = random.Random(seed)
    runners = [(where, a, share, rng.choice(CAR_PAINTS)) for where, a, share in roof_cars]

    def ramp_wall(p: Painter) -> None:
        steps = 30
        segs = []
        for k in range(steps):
            t0, t1 = -90 + 180 * k / steps, -90 + 180 * (k + 1) / steps
            tm = math.radians((t0 + t1) / 2)
            if math.cos(tm) - math.sin(tm) <= 0:
                continue
            segs.append((math.cos(tm) - math.sin(tm), t0, t1, tm))
        segs.sort()
        for _, t0, t1, tm in segs:
            out = (math.cos(tm), math.sin(tm), 0.0)

            def at(t: float, z: float) -> CarSpot:
                a = math.radians(t)
                return ue + big * math.cos(a), vm + big * math.sin(a), z

            _car_facing(
                p,
                [at(t0, 0), at(t1, 0), at(t1, top + parapet), at(t0, top + parapet)],
                CAR_RENDER,
                out,
            )
            _car_facing(
                p, [at(t0, 0), at(t1, 0), at(t1, 0.55), at(t0, 0.55)], shade(CAR_RENDER, 0.82), out
            )
            for f in range(-1, floors):
                lo0 = f * storey + 1.2 + storey * (t0 + 90) / 180
                lo1 = f * storey + 1.2 + storey * (t1 + 90) / 180
                za0, za1 = max(0.8, lo0), max(0.8, lo1)
                zb0, zb1 = min(top - 0.4, lo0 + 2.3), min(top - 0.4, lo1 + 2.3)
                if zb0 - za0 < 0.2 or zb1 - za1 < 0.2:
                    continue
                _car_facing(p, [at(t0, za0), at(t1, za1), at(t1, zb1), at(t0, zb0)], CAR_GLASS, out)
                zc0, zc1 = max(za0, zb0 - 0.9), max(za1, zb1 - 0.9)
                _car_facing(
                    p,
                    [at(t0, zc0), at(t1, zc1), at(t1, zb1), at(t0, zb0)],
                    shade(CAR_SKY, 0.9),
                    out,
                )
            _car_hair(p, [_car_at(*at(t0, 0.6)), _car_at(*at(t0, top))], shade(CAR_RENDER, 0.6))

    def draw(p: Painter) -> None:
        wall_rng = random.Random(seed + 1)
        arc = [
            (
                ue + (big - 0.3) * math.cos(math.radians(t)),
                vm + (big - 0.3) * math.sin(math.radians(t)),
            )
            for t in range(-90, 91, 10)
        ]
        _car_flat(p, [(u0 + 0.3, v0 + 0.3), *arc, (u0 + 0.3, v1 - 0.3)], (156, 152, 142), top)
        _pane(
            p,
            Face(CAR_SITE, u0 + 0.3, v1 - 0.3, True),
            0,
            ue - u0 - 0.3,
            top,
            top + parapet,
            CAR_RENDER,
            k=0.86,
        )
        _pane(
            p,
            Face(CAR_SITE, u0 + 0.3, v0 + 0.3, False),
            0,
            v1 - v0 - 0.6,
            top,
            top + parapet,
            CAR_RENDER,
            k=1.12,
        )
        for sign in (-1, 1):
            a, b = vm + sign * r_in, vm + sign * r_out
            _car_flat(p, [(u0 + big, a), (ue, a), (ue, b), (u0 + big, b)], CAR_TRACK, top + 0.02)
            _car_lane_marks(p, u0 + big, ue, a, b, top + 0.02)
        walls = []
        for name, curve in curves.items():
            surfaces, wall = curve.faces(26)
            _car_draw_faces(p, surfaces, CAR_TRACK)
            _car_curve_marks(p, curve, seed + len(name))
            walls += wall
        placed = []
        for where, a, share, paint in runners:
            if where in curves:
                u, v, z, heading, roll = curves[where].place(a, share)
            else:
                sign = -1 if where == "front" else 1
                u, v, z = a, vm + sign * (r_in + (r_out - r_in) * share), top + 0.02
                heading, roll = (0.0 if sign < 0 else math.pi), 0.0
            placed.append(
                (
                    u - v,
                    lambda q, u=u, v=v, z=z, h=heading, r=roll, c=paint: _car_motor(
                        q, u, v, h, c, z, "saloon", r
                    ),
                )
            )
        hu = (u0 + big + ue) / 2
        placed.append((hu - vm, lambda q: _car_roof_box(q, hu, vm, top)))
        for _, put in sorted(placed, key=lambda e: e[0]):
            put(p)
        front = Face(CAR_SITE, u0, v0, True)
        _car_frame_wall(
            p,
            front,
            ue - u0,
            floors,
            storey,
            parapet,
            5.4,
            wall_rng,
            CAR_RENDER,
            shade(CAR_RENDER, 0.86),
            doors,
        )
        ramp_wall(p)
        _car_draw_faces(p, walls, CAR_RENDER, 0.94)
        _car_flat(
            p,
            [(u0, v0), (ue, v0), (ue, v0 + 0.35), (u0, v0 + 0.35)],
            shade(CAR_RENDER, 1.1),
            top + parapet,
        )
        foot = _car_at(u0 + 0.6, v0 + 0.6, top + parapet)
        _bar(p, foot, (foot[0], foot[1] - 5.5 * M), 0.1 * M, (226, 224, 216))
        x, y = foot[0], foot[1] - 5.4 * M
        p.polygon(
            [(x, y), (x + 1.3 * M, y + 0.3 * M), (x + 1.3 * M, y + 1.0 * M), (x, y + 0.8 * M)],
            (112, 34, 42),
        )

    scene.put(
        (u0, u1, v0, v1, 0.0, top + parapet + bank + 6.0),
        draw,
        (u0, u1, v0, v1, 0.0, top + parapet),
    )


def _car_rolling_out(
    paint: tuple[RGB, RGB], heading: float
) -> Callable[[Painter, float, float], None]:
    """What an open door shows: the next new car on the line inside, heading out."""

    def inside(p: Painter, u: float, v: float) -> None:
        _car_motor(p, u, v, heading, paint)

    return inside


def car_factory() -> Sprite:
    """A motor works of the 1910s: a brick assembly hall under a sawtooth roof glazed towards
    the yard, its door open on the line with the next car rolling out, a lower body shop beside
    it, a power house with two steel stacks smoking, a small test oval round a field of grass
    with a new car on it, and two rows of new cars in black, maroon, green, navy and cream on the
    concrete yard, a lorry bringing steel sheet and the gate lodge on the road out."""
    p = Painter(72, 84, (36, 56))
    scene = _CarScene()
    _car_pave(
        scene,
        [
            (-17, -11),
            (1.5, -11),
            (1.5, -1.5),
            (30, -1.5),
            (30, 2.5),
            (14, 2.5),
            (14, 7),
            (6, 7),
            (6, 4),
            (-12, 4),
            (-12, -1.8),
            (-22, -1.8),
            (-22, -5),
            (-17, -5),
        ],
        "concrete",
        seed=3,
    )
    _car_shed(
        scene,
        (-12, 6, 4, 16),
        7.0,
        3,
        1,
        doors=((12.5, 4.6, 4.2),),
        inside=_car_rolling_out(CAR_PAINTS[4], -math.pi / 2),
    )
    _car_shed(scene, (6, 13, 7, 16), 4.4, 2, 2, end_doors=((4.0, 3.4, 3.4),))
    _car_power(scene, (-21, -13.5, 0.0, 8.0), 7.0, 2, 17.0, 4)
    _car_circuit(
        scene, 10, -8, 4.0, 2.6, 5.6, 0.0, 6, (("straight", 9.0, -0.5), ("left", 215.0, 0.5))
    )
    _car_rows(scene, -13.5, -3.0, (1, 0), 6, -math.pi / 2, 11)
    _car_rows(scene, -13.5, -8.5, (1, 0), 5, -math.pi / 2, 12)
    _car_put(scene, 0.5, 1.6, -math.pi / 2, CAR_PAINTS[2])
    _car_put_lorry(scene, -8.0, 1.9, 0.0, (52, 74, 62), "steel", 3)
    _car_steel_stack(scene, -19.5, -3.4, 7)
    _car_pump(scene, 4.6, -0.6)
    _car_lodge(scene, 20.0, 23.0, 3.4, 6.4)
    _car_people(scene, [(2.2, 2.0), (-3.0, 2.8), (-1.0, -10.4), (-16.5, -3.6), (21.5, 2.0)], 9)
    _car_tree(scene, -22.0, -8.0, 9.0, 1)
    _car_tree(scene, 18.0, 12.0, 8.0, 2)
    scene.render(p)
    return p.sprite()


def big_car_factory() -> Sprite:
    """A motor works grown into a plant of the 1920s: a daylight factory of four storeys, its
    concrete frame filled with steel windows over brick and a water tank on its roof, its doors
    open on new cars; a long assembly hall of brick under a glazed sawtooth roof with the next
    car rolling out of its end; a body shop beside it; a power house with three steel stacks
    smoking; a test oval with banked curves and cars running round it; a siding of wagons of
    steel sheet and bars and a long wagon of new cars chained down; and three rows of new cars on
    the concrete yard between them, a petrol pump, a tank of motor spirit and the gate lodge."""
    p = Painter(72, 84, (36, 56))
    scene = _CarScene()
    _car_pave(
        scene,
        [
            (-25, -10.5),
            (-17, -10.5),
            (-17, -6.5),
            (28, -6.5),
            (28, -2.5),
            (12, -2.5),
            (12, 10.8),
            (-17, 10.8),
            (-17, -4.2),
            (-25, -4.2),
        ],
        "concrete",
        seed=21,
    )
    _car_pave(scene, [(9, 14.6), (16.5, 14.6), (16.5, 10.5), (9, 10.5)], "concrete", seed=22)
    _car_daylight(
        scene,
        (-16, 8, 11, 22),
        4,
        23,
        tank=(-9.5, 17.0),
        lift=(1.0, 15.5),
        doors={
            1: _car_bay_door(_car_rolling_out(CAR_PAINTS[2], -math.pi / 2)),
            3: _car_bay_door(None),
        },
    )
    _car_shed(
        scene,
        (12, 22, -2, 15),
        8.0,
        4,
        24,
        doors=((5.0, 4.6, 4.4),),
        end_doors=((12.0, 4.4, 4.4),),
        inside=_car_rolling_out(CAR_PAINTS[8], -math.pi / 2),
    )
    _car_shed(scene, (9, 16, 15, 21), 6.0, 2, 25)
    _car_power(scene, (-26, -18, -3, 8), 8.0, 3, 21.0, 26)
    _car_circuit(
        scene,
        0,
        -13.5,
        6.0,
        3.4,
        6.6,
        1.3,
        27,
        (("right", 25.0, 0.6), ("left", 215.0, 0.5), ("straight", -1.0, -0.45)),
    )
    _car_rows(scene, -14.0, 7.6, (1, 0), 8, -math.pi / 2, 31)
    _car_rows(scene, -14.0, 2.4, (1, 0), 8, -math.pi / 2, 32, skip=(3,))
    _car_rows(scene, -9.0, -2.8, (1, 0), 5, -math.pi / 2, 33)
    _car_put(scene, 17.0, -4.5, -math.pi / 2, CAR_PAINTS[4])
    _car_siding(scene, -13.6, 14.2, -23.5, 28)
    _car_steel_wagon(scene, -10.2, -23.5, CAR_OXIDE, "sheets", 1)
    _car_steel_wagon(scene, -3.4, -23.5, CAR_WAGON_GREY, "bars", 2)
    _car_car_flat(scene, 6.9, -23.5, 3)
    _car_fuel_tank(scene, -24.0, -18.5, -8.6)
    _car_steel_stack(scene, -22.0, -14.0, 29)
    _car_pump(scene, 10.6, -4.6)
    _car_lodge(scene, 21.5, 24.5, -11.0, -8.0)
    _car_lamp(scene, 11.0, -6.0)
    _car_lamp(scene, -16.5, 1.0)
    _car_people(
        scene,
        [(9.0, 0.2), (-15.5, -1.0), (15.2, -5.6), (-4.0, -23.5 - 1.6), (9.4, -4.4), (-20.0, -5.5)],
        34,
    )
    _car_tree(scene, -22.0, 13.0, 10.0, 35)
    _car_tree(scene, 24.0, 9.0, 9.0, 36)
    _car_tree(scene, -15.5, -18.0, 9.0, 37)
    scene.render(p)
    return p.sprite()


def mega_car_factory() -> Sprite:
    """A great motor works like Fiat's Lingotto, spectacular: a factory five storeys tall,
    its concrete frame rendered cream and glazed bay after bay, its end rounded round the ramp
    the cars climb with its windows winding up it, and on its roof a test track banked steeply at
    both ends with new cars racing round; a final-assembly hall under a great roof of glass with
    the next car coming out of its end; a press shop with a glazed monitor and great presses
    seen through its doors; a paint shop with its tall maroon stack banded cream; a full test
    circuit with banked curves round a field of grass; a siding of long wagons of new cars chained
    down; a lorry carrying two cars to the dealers; and rows of new cars waiting on the yards."""
    p = Painter(72, 96, (36, 68))
    scene = _CarScene()
    _car_pave(scene, [(-16, -2.6), (16, -2.6), (16, 9.6), (-16, 9.6)], "concrete", seed=41)
    _car_pave(scene, [(15.5, -21.5), (26, -21.5), (26, -8.5), (15.5, -8.5)], "concrete", seed=42)
    _car_pave(
        scene, [(-27, -14.5), (-17.5, -14.5), (-17.5, -8.5), (-27, -8.5)], "concrete", seed=43
    )
    _car_lingotto(
        scene,
        (-18, 14, 9.5, 22.5),
        5,
        44,
        (("left", 168.0, 0.55), ("back", -3.0, 0.5), ("front", 1.5, 0.4), ("right", 52.0, 0.55)),
        doors={
            2: _car_bay_door(_car_rolling_out(CAR_PAINTS[4], -math.pi / 2)),
            4: _car_bay_door(None),
        },
    )
    _car_glass_hall(
        scene,
        (16, 24.5, -8.5, 13),
        8.0,
        45,
        end_doors=((4.25, 4.4, 4.6),),
        side_doors=((13.0, 4.0, 4.4),),
        inside=_car_rolling_out(CAR_PAINTS[1], -math.pi / 2),
    )
    _car_press_shop(
        scene,
        (-26, -18, -8.5, 7),
        10.0,
        46,
        end_doors=((4.0, 4.0, 4.8),),
        side_doors=((9.0, 4.2, 4.8),),
    )
    _car_daylight(
        scene,
        (-15, -7, -1.5, 6),
        2,
        47,
        bay=4.0,
        vents=((-12.5, 1.0), (-9.5, 1.0), (-12.5, 4.0), (-9.5, 4.0)),
    )
    _car_stack_item(scene, -16.3, 7.95, 0.95, 25.0, (112, 34, 42), (226, 214, 180), 48)
    _car_circuit(
        scene,
        0.0,
        -11.0,
        7.0,
        3.6,
        7.2,
        2.0,
        49,
        (
            ("left", 200.0, 0.6),
            ("right", 18.0, 0.55),
            ("right", -40.0, 0.35),
            ("straight", 3.0, -0.5),
            ("straight", -2.0, 0.45),
        ),
    )
    _car_timing_hut(scene, 0.0, -11.0)
    _car_rows(scene, -6.0, 5.6, (1, 0), 4, -math.pi / 2, 51)
    _car_put_lorry(scene, 12.0, 0.2, 0.0, (40, 60, 92), "cars", 4)
    for row, v in enumerate((-13.0, -17.6)):
        _car_rows(scene, 17.4, v, (1, 0), 3, -math.pi / 2, 52 + row)
    _car_siding(scene, -14.0, 14.2, -23.0, 53)
    _car_car_flat(scene, -7.0, -23.0, 54)
    _car_car_flat(scene, 6.9, -23.0, 55)
    _car_steel_stack(scene, -23.5, -11.5, 56, 8)
    _car_pump(scene, 14.6, 4.0)
    _car_lamp(scene, 15.0, -2.0)
    _car_lamp(scene, -6.0, -2.2)
    _car_people(
        scene,
        [(4.0, 4.5), (-5.0, 3.0), (20.0, -10.0), (-20.0, -10.5), (13.6, -2.8), (1.5, -20.0)],
        57,
    )
    _car_tree(scene, 19.5, 16.5, 9.0, 58)
    _car_tree(scene, -17.0, -16.0, 8.0, 59)
    scene.render(p)
    return p.sprite()
