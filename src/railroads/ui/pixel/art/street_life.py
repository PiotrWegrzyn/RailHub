"""What stands and walks along the streets of towns before cars (railroads.ui.pixel.road_surfaces):
horse cabs at the kerbs, gas lamps and people out walking on the pavements, lit from the upper
left as the parked cars are (railroads.ui.pixel.art.parked_cars).

Cabs and walkers are drawn as farm animals are, twice their size (BEAST), and lamps half as big
again (LAMP), so they read from afar where at their true size they would be specks. A cab is an
open, black-lacquered carriage on red-spoked wheels with its seats and folded hood, the cabman on
the box in a bowler and a horse in harness, some carrying a couple; one stands along each side of
a cell that runs aslant, facing either way along it (CAB_SIDES, CAB_FACINGS), anchored on the
middle of where it stands. A lamp is a cast-iron post with a ladder bar and a glazed lantern, anchored on its foot,
and a walker a gentleman in a top hat with his cane or a couple arm in arm, the lady under a
parasol, anchored on their feet."""

import math
from functools import partial

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.art.painter import Painter, Sprite, shade
from railroads.ui.pixel.art.parked_cars import LIGHT, LIGHT_GAIN, car_heading
from railroads.ui.pixel.art.parts import BEAST, METRE
from railroads.ui.pixel.projection import RGB, Point

# Cabs stand only along the edges that run aslant, where their horse and wheels show from the
# side.
CAB_SIDES = (1, 2)
CAB_FACINGS = (0, 1)
# Each horse's coat, its mane and tail, and the cab's upholstery.
CAB_HORSES: dict[str, tuple[RGB, RGB, RGB]] = {
    "grey": ((218, 216, 208), (236, 234, 226), (158, 34, 40)),
    "bay": ((132, 78, 44), (40, 32, 28), (150, 30, 36)),
    "chestnut": ((164, 94, 50), (128, 70, 38), (52, 84, 62)),
    "black": ((52, 44, 40), (30, 26, 24), (150, 30, 36)),
}
# Whether a cab carries a couple.
CAB_FARES = (0, 1)
LAMP = 1.5 * METRE
LACQUER: RGB = (32, 32, 36)
GILT: RGB = (204, 168, 82)
SPOKES: RGB = (172, 44, 38)
LEATHER: RGB = (26, 26, 28)
SHAFT: RGB = (88, 62, 38)
SKIN: RGB = (226, 182, 150)
HAT: RGB = (24, 24, 26)
COACHMAN: RGB = (46, 54, 82)
IRON: RGB = (40, 56, 46)
GLASS_LIT: RGB = (248, 230, 168)
STRAW: RGB = (232, 212, 160)
SHADOW: RGB = (0, 0, 0)
# The gentlemen's coats, and the ladies' dresses with the ribbons on their hats.
COATS: tuple[RGB, ...] = ((34, 34, 40), (92, 64, 44), (96, 98, 104))
DRESSES: tuple[tuple[RGB, RGB], ...] = (
    ((196, 112, 132), (120, 40, 70)),
    ((112, 138, 184), (40, 58, 110)),
    ((150, 172, 120), (70, 96, 52)),
)
# Where along a cab the horse's rump stands, in metres ahead of the carriage's middle, and the
# middle of the cab and horse together, which the sprite is anchored on.
HORSE_AT = 0.95
MIDDLE = 0.78
# How far the cab and its horse reach from their middle and how high they come, in metres.
CAB_REACH = 2.9
CAB_HIGH = 2.4
# A horse's side, rump at 0, nose forward, in metres along and up: its body, neck and head.
HORSE = (
    (0.0, 1.32),
    (0.08, 1.52),
    (0.45, 1.56),
    (0.95, 1.5),
    (1.35, 1.58),
    (1.6, 1.62),
    (1.78, 1.4),
    (1.72, 1.2),
    (1.5, 1.02),
    (0.55, 1.0),
    (0.2, 1.08),
    (0.05, 1.18),
)
NECK = (
    (1.35, 1.55),
    (1.55, 1.68),
    (1.85, 2.02),
    (2.02, 2.14),
    (2.08, 1.86),
    (2.0, 1.75),
    (1.8, 1.42),
    (1.6, 1.3),
)
HEAD = (
    (1.98, 2.18),
    (2.05, 2.3),
    (2.1, 2.2),
    (2.2, 2.12),
    (2.5, 1.86),
    (2.55, 1.76),
    (2.45, 1.72),
    (2.2, 1.84),
    (2.02, 1.9),
)
MANE = (
    (1.38, 1.58),
    (1.58, 1.72),
    (1.88, 2.07),
    (2.02, 2.22),
    (1.96, 2.12),
    (1.8, 1.96),
    (1.5, 1.64),
)
TAIL = (
    (0.06, 1.45),
    (0.0, 1.4),
    (-0.12, 1.0),
    (-0.07, 0.7),
    (0.03, 0.72),
    (0.0, 1.05),
    (0.07, 1.36),
)
COLLAR = ((1.56, 1.74), (1.68, 1.8), (1.9, 1.52), (1.78, 1.44))
SADDLE = ((0.95, 1.46), (1.25, 1.5), (1.25, 1.63), (0.95, 1.59))
# The carriage's sides, middle at 0, the horse ahead.
TUB = (
    (-1.6, 0.62),
    (0.2, 0.62),
    (0.4, 0.78),
    (0.55, 1.15),
    (0.35, 1.22),
    (0.1, 0.95),
    (-0.75, 0.95),
    (-1.05, 1.05),
    (-1.55, 1.12),
    (-1.7, 0.95),
)
SEAT = ((-1.45, 0.95), (-0.85, 0.95), (-0.85, 1.12), (-1.45, 1.12))
SEAT_BACK = ((-1.6, 1.0), (-1.42, 1.0), (-1.38, 1.5), (-1.56, 1.52))
HOOD = ((-1.98, 1.28), (-1.4, 1.28), (-1.36, 1.5), (-1.5, 1.7), (-1.76, 1.74), (-1.96, 1.58))
BOX = ((0.0, 0.95), (0.45, 0.95), (0.5, 1.4), (0.05, 1.4))
CUSHION = ((0.05, 1.4), (0.47, 1.4), (0.47, 1.48), (0.05, 1.48))
COACHMAN_COAT = ((0.05, 1.46), (0.42, 1.46), (0.44, 1.76), (0.36, 2.04), (0.12, 2.04), (0.04, 1.76))
COACHMAN_HEAD = ((0.15, 2.03), (0.33, 2.03), (0.33, 2.21), (0.15, 2.21))
BOWLER = ((0.1, 2.19), (0.38, 2.19), (0.35, 2.25), (0.31, 2.36), (0.17, 2.36), (0.13, 2.25))
SITTER = ((-1.42, 1.1), (-1.0, 1.1), (-1.04, 1.48), (-1.3, 1.7), (-1.42, 1.58))
SITTER_HEAD = ((-1.36, 1.68), (-1.18, 1.68), (-1.18, 1.86), (-1.36, 1.86))
TOP_HAT = ((-1.4, 1.84), (-1.14, 1.84), (-1.17, 1.88), (-1.18, 2.1), (-1.36, 2.1), (-1.37, 1.88))
LADY_HAT = ((-1.46, 1.84), (-1.08, 1.84), (-1.16, 1.9), (-1.2, 1.97), (-1.34, 1.97), (-1.38, 1.9))
# Each wheel: how far ahead of the middle it stands, how big across it is and how far out.
WHEELS = ((-1.3, 1.15, 0.7), (0.22, 0.86, 0.62))


def cab_name(horse: str, fare: int, side: int, facing: int) -> str:
    """The sprite of a cab with `horse`, carrying a couple if `fare`, waiting along `side` of a
    cell and facing one way along it or the other."""
    return f"cab_{horse}_{fare}_{side % 3}_{facing}"


def _point(unit: float, x: float, y: float, z: float) -> Point:
    """A point `x`, `y` metres across and down the plane and `z` metres up, `unit` painter units
    to a metre."""
    return x * unit, (y * TILT - z) * unit


class _Cab:
    """Draws the parts of a cab facing `front`, `unit` painter units to a metre, each where it
    stands along the cab from its middle, sorted from the furthest from the viewer."""

    def __init__(self, p: Painter, front: tuple[float, float], unit: float) -> None:
        self.p, self.front, self.unit = p, front, unit
        self.parts: list[tuple[float, int, partial[None]]] = []

    def corner(self, along: float, up: float, aside: float) -> Point:
        fx, fy = self.front
        along -= MIDDLE
        return _point(self.unit, fx * along - fy * aside, fy * along + fx * aside, up)

    def add(self, along: float, aside: float, draw: partial[None]) -> None:
        fx, fy = self.front
        self.parts.append((fy * (along - MIDDLE) + fx * aside, len(self.parts), draw))

    def slab(
        self,
        profile: tuple[tuple[float, float], ...],
        half_wide: float,
        colour: RGB,
        aside: float = 0.0,
        shift: float = 0.0,
    ) -> None:
        """A shape with the side `profile` (along, up), `half_wide` metres either side of
        `aside`, moved `shift` metres along."""
        alongs = [along for along, _ in profile]
        self.add(
            (min(alongs) + max(alongs)) / 2 + shift,
            aside,
            partial(
                self._slab,
                tuple((along + shift, up) for along, up in profile),
                half_wide,
                colour,
                aside,
            ),
        )

    def _slab(
        self,
        profile: tuple[tuple[float, float], ...],
        half_wide: float,
        colour: RGB,
        aside: float,
    ) -> None:
        fx, fy = self.front
        near = half_wide if fx >= 0 else -half_wide
        p = self.p
        p.polygon([self.corner(a, h, aside - near) for a, h in profile], shade(colour, 0.7))
        area = sum(
            a0 * h1 - a1 * h0
            for (a0, h0), (a1, h1) in zip(profile, profile[1:] + profile[:1], strict=True)
        )
        faces = []
        for (a0, h0), (a1, h1) in zip(profile, profile[1:] + profile[:1], strict=True):
            na, nh = (h1 - h0, a0 - a1) if area > 0 else (h0 - h1, a1 - a0)
            length = math.hypot(na, nh) or 1.0
            na, nh = na / length, nh / length
            light = 1 + LIGHT_GAIN * na * (fx * LIGHT[0] + fy * LIGHT[1])
            faces.append(
                (
                    na * fy * TILT + nh,
                    [
                        self.corner(a0, h0, aside - near),
                        self.corner(a1, h1, aside - near),
                        self.corner(a1, h1, aside + near),
                        self.corner(a0, h0, aside + near),
                    ],
                    shade(colour, (0.82 + 0.28 * max(nh, 0.0)) * light),
                )
            )
        for _, face, tone in sorted(faces, key=lambda face: face[0]):
            p.polygon(face, tone)
        out = 1 if near > 0 else -1
        light = 1 + LIGHT_GAIN * out * (-fy * LIGHT[0] + fx * LIGHT[1])
        p.polygon([self.corner(a, h, aside + near) for a, h in profile], shade(colour, light))

    def rod(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        aside: float,
        wide: float,
        colour: RGB,
    ) -> None:
        """A thin rod from (along, up) `start` to `end`, `aside` metres to the left."""
        self.add(
            (start[0] + end[0]) / 2, aside, partial(self._rod, start, end, aside, wide, colour)
        )

    def _rod(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        aside: float,
        wide: float,
        colour: RGB,
    ) -> None:
        _bar(self.p, self.corner(*start, aside), self.corner(*end, aside), wide * self.unit, colour)

    def wheel(self, along: float, size: float, aside: float) -> None:
        self.add(along, aside, partial(self._wheel, along, size, aside))

    def _wheel(self, along: float, size: float, aside: float) -> None:
        """A wheel `size` metres across, upright in the way the cab faces: a dark iron-shod rim,
        red spokes and a hub, the ground showing between the spokes."""
        radius = size / 2
        turns = [n * math.tau / 24 for n in range(24)]

        def rim(share: float, turn: float) -> Point:
            r = radius * share
            return self.corner(along + r * math.cos(turn), radius + r * math.sin(turn), aside)

        hub = self.corner(along, radius, aside)
        for n in range(10):
            turn = n * math.tau / 10
            _bar(self.p, hub, rim(0.86, turn), 0.05 * self.unit, SPOKES)
        for t0, t1 in zip(turns, turns[1:] + turns[:1], strict=True):
            self.p.polygon([rim(1.0, t0), rim(1.0, t1), rim(0.84, t1), rim(0.84, t0)], LACQUER)
        self.p.polygon([rim(0.2, turn) for turn in turns[::3]], shade(SPOKES, 0.7))

    def draw(self) -> None:
        for _, _, draw in sorted(self.parts, key=lambda part: (part[0], part[1])):
            draw()


def _bar(p: Painter, a: Point, b: Point, wide: float, colour: RGB) -> None:
    """A straight bar `wide` painter units thick from `a` to `b`."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / length * wide / 2, (bx - ax) / length * wide / 2
    p.polygon(
        [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)], colour
    )


def cab(horse: str, fare: int, side: int, facing: int) -> Sprite:
    """A cab with `horse`, carrying a couple if `fare`, waiting along `side` of a cell and facing
    one way or the other."""
    coat, mane, upholstery = CAB_HORSES[horse]
    front = car_heading(side, facing)
    reach = CAB_REACH * BEAST
    high = CAB_HIGH * BEAST
    p = Painter(reach * 2 + 4, reach + high + 4, (reach + 2, reach / 2 + high + 2))
    c = _Cab(p, front, BEAST)
    fx = front[0]
    shadow = [
        c.corner(a + 0.4, 0.0, w + 0.3)
        for a, w in ((-1.9, -0.75), (3.4, -0.45), (3.4, 0.45), (-1.9, 0.75))
    ]
    p.glaze(shadow, SHADOW, 0.22)
    for along, size, out in WHEELS:
        for way in (1, -1):
            c.wheel(along, size, out * way)
    c.slab(TUB, 0.6, LACQUER)
    c.rod((-1.5, 0.82), (0.32, 0.82), 0.6 if fx >= 0 else -0.6, 0.035, GILT)
    c.slab(SEAT, 0.55, upholstery)
    c.slab(SEAT_BACK, 0.55, upholstery)
    if fare:
        lady, ribbon = DRESSES[0]
        c.slab(SITTER, 0.17, COATS[0], -0.25)
        c.slab(SITTER_HEAD, 0.09, SKIN, -0.25)
        c.slab(TOP_HAT, 0.11, HAT, -0.25)
        c.slab(SITTER, 0.2, lady, 0.25)
        c.slab(SITTER_HEAD, 0.09, SKIN, 0.25)
        c.slab(LADY_HAT, 0.19, STRAW, 0.25)
        c.slab(LADY_HAT[2:5], 0.1, ribbon, 0.25)
    c.slab(HOOD, 0.62, LEATHER)
    c.slab(BOX, 0.45, LACQUER)
    c.slab(CUSHION, 0.43, upholstery)
    c.slab(COACHMAN_COAT, 0.22, COACHMAN)
    c.slab(COACHMAN_HEAD, 0.1, SKIN)
    c.slab(BOWLER, 0.14, HAT)
    for way in (1, -1):
        c.rod((0.45, 0.95), (HORSE_AT + 1.7, 1.38), 0.36 * way, 0.05, SHAFT)
        c.rod((0.42, 1.78), (HORSE_AT + 2.4, 1.8), 0.12 * way, 0.025, LEATHER)
    for at in (0.25, 1.55):
        for way in (1, -1):
            stride = 0.08 * way
            leg = (
                (at + stride - 0.05, 0.08),
                (at + stride + 0.05, 0.08),
                (at + 0.07, 1.06),
                (at - 0.08, 1.1),
            )
            hoof = (
                (at + stride - 0.06, 0.0),
                (at + stride + 0.07, 0.0),
                (at + stride + 0.05, 0.09),
                (at + stride - 0.05, 0.09),
            )
            c.slab(leg, 0.05, shade(coat, 0.85), 0.16 * way, HORSE_AT)
            c.slab(hoof, 0.06, LEATHER, 0.16 * way, HORSE_AT)
    c.slab(TAIL, 0.06, mane, 0.0, HORSE_AT)
    c.slab(HORSE, 0.27, coat, 0.0, HORSE_AT)
    c.slab(NECK, 0.16, coat, 0.0, HORSE_AT)
    c.slab(HEAD, 0.1, coat, 0.0, HORSE_AT)
    c.slab(MANE, 0.06, mane, 0.0, HORSE_AT)
    c.slab(SADDLE, 0.29, LEATHER, 0.0, HORSE_AT)
    c.slab(COLLAR, 0.2, LEATHER, 0.0, HORSE_AT)
    c.draw()
    return p.sprite()


def _frustum(
    p: Painter,
    unit: float,
    centre: tuple[float, float],
    radii: tuple[float, float],
    heights: tuple[float, float],
    colour: RGB,
) -> None:
    """A four-sided post or lantern standing corner on to the viewer at `centre` (across and down
    the plane, in metres), `radii` metres from its middle to its corners at its foot and top,
    from `heights` metres up: its two faces turned to the viewer, the left one lit, and its
    top."""
    (x, y), (low, high), (r0, r1) = centre, heights, radii

    def ring(r: float, z: float) -> list[Point]:
        return [
            _point(unit, x + dx * r, y + dy * r, z) for dx, dy in ((-1, 0), (0, 1), (1, 0), (0, -1))
        ]

    foot, top = ring(r0, low), ring(r1, high)
    p.polygon([foot[0], foot[1], top[1], top[0]], shade(colour, 1.12))
    p.polygon([foot[1], foot[2], top[2], top[1]], shade(colour, 0.78))
    p.polygon(top, shade(colour, 1.25))


def street_lamp() -> Sprite:
    """A gas lamp on the pavement: a cast-iron post on a fluted foot, a ladder bar under a glazed
    lantern with its cap and finial, and its shadow on the pavement."""
    u = LAMP
    high = 4.4 * u
    p = Painter(6.0 * u + 4, high + 2.0 * u + 4, (1.0 * u + 2, high + 2))
    p.glaze(
        [
            _point(u, -0.08, 0.06, 0),
            _point(u, 3.1, 2.1, 0),
            _point(u, 3.3, 1.8, 0),
            _point(u, 0.1, -0.08, 0),
        ],
        SHADOW,
        0.25,
    )
    p.glaze(
        [
            _point(u, 2.9 + dx, 1.85 + dy, 0)
            for dx, dy in ((-0.25, 0), (0, 0.22), (0.25, 0), (0, -0.22))
        ],
        SHADOW,
        0.25,
    )
    centre = (0.0, 0.0)
    _frustum(p, u, centre, (0.2, 0.15), (0.0, 0.6), IRON)
    _frustum(p, u, centre, (0.17, 0.17), (0.6, 0.7), IRON)
    _frustum(p, u, centre, (0.085, 0.065), (0.7, 3.15), IRON)
    _bar(p, _point(u, -0.38, 0, 2.86), _point(u, 0.38, 0, 2.86), 0.07 * u, IRON)
    for end in (-0.38, 0.38):
        p.ellipse(*_point(u, end - 0.05, 0, 2.91), *_point(u, end + 0.05, 0, 2.81), IRON)
    _frustum(p, u, centre, (0.08, 0.19), (3.15, 3.3), IRON)
    _frustum(p, u, centre, (0.19, 0.27), (3.3, 3.86), GLASS_LIT)
    for corner in ((-1, 0), (0, 1), (1, 0)):
        bottom = _point(u, corner[0] * 0.19, corner[1] * 0.19, 3.3)
        top = _point(u, corner[0] * 0.27, corner[1] * 0.27, 3.86)
        _bar(p, bottom, top, 0.035 * u, IRON)
    _frustum(p, u, centre, (0.31, 0.04), (3.86, 4.12), IRON)
    _frustum(p, u, centre, (0.045, 0.03), (4.12, 4.32), IRON)
    return p.sprite()


def _person(
    p: Painter, x: float, coat: RGB, hat: tuple[RGB, RGB] | None = None, dress: RGB | None = None
) -> None:
    """A gentleman in a top hat or, with a `dress`, a lady in a hat of `hat` (brim, ribbon),
    standing `x` metres across from the anchor."""
    u = BEAST
    if dress is None:
        for leg in (-0.09, 0.09):
            _frustum(p, u, (x + leg, 0.0), (0.07, 0.07), (0.0, 0.85), shade(coat, 0.7))
        _frustum(p, u, (x, 0.0), (0.21, 0.2), (0.72, 1.4), coat)
        _frustum(p, u, (x, 0.0), (0.22, 0.12), (1.36, 1.5), coat)
        _frustum(p, u, (x, 0.0), (0.1, 0.09), (1.5, 1.72), SKIN)
        _frustum(p, u, (x, 0.0), (0.18, 0.18), (1.7, 1.74), HAT)
        _frustum(p, u, (x, 0.0), (0.1, 0.11), (1.74, 1.98), HAT)
        return
    brim, ribbon = hat or (STRAW, dress)
    _frustum(p, u, (x, 0.0), (0.34, 0.15), (0.0, 1.0), dress)
    _frustum(p, u, (x, 0.0), (0.15, 0.13), (1.0, 1.38), shade(dress, 0.92))
    _frustum(p, u, (x, 0.0), (0.18, 0.1), (1.34, 1.44), shade(dress, 0.92))
    _frustum(p, u, (x, 0.0), (0.09, 0.085), (1.44, 1.64), SKIN)
    _frustum(p, u, (x, 0.0), (0.22, 0.22), (1.62, 1.66), brim)
    _frustum(p, u, (x, 0.0), (0.1, 0.09), (1.66, 1.76), ribbon)


def walker(kind: str, look: int) -> Sprite:
    """People out walking: a gentleman in a top hat with his cane, or a couple, the lady in a
    dress of `look` under a parasol."""
    u = BEAST
    high = 2.4 * u
    p = Painter(3.0 * u + 4, high + 1.2 * u + 4, (1.2 * u + 2, high + 2))
    p.glaze(
        [_point(u, dx, dy, 0) for dx, dy in ((-0.6, 0.1), (0.9, 0.8), (1.5, 0.6), (0.6, -0.15))],
        SHADOW,
        0.22,
    )
    coat = COATS[look % len(COATS)]
    if kind == "gent":
        _bar(p, _point(u, 0.3, 0.05, 0.95), _point(u, 0.38, 0.1, 0.0), 0.04 * u, LEATHER)
        _person(p, 0.0, coat)
        return p.sprite()
    dress, ribbon = DRESSES[look % len(DRESSES)]
    _person(p, -0.27, coat)
    _person(p, 0.27, coat, (STRAW, ribbon), dress)
    _bar(p, _point(u, 0.45, 0, 1.25), _point(u, 0.5, 0, 2.15), 0.03 * u, LEATHER)
    p.polygon(
        [_point(u, 0.5 + dx * 0.55, dy * 0.55, 2.0) for dx, dy in ((-1, 0), (0, 1), (1, 0))]
        + [_point(u, 0.5, 0, 2.3)],
        shade(dress, 1.1),
    )
    p.polygon(
        [_point(u, 0.5 - 0.55, 0, 2.0), _point(u, 0.5, 0, 2.3), _point(u, 0.5, 0.55, 2.0)],
        shade(dress, 1.25),
    )
    return p.sprite()


WALKERS = ("gent", "couple")
WALKER_LOOKS = (0, 1, 2)


def walker_name(kind: str, look: int) -> str:
    return f"walker_{kind}_{look}"


STREET_LIFE = {
    **{
        cab_name(horse, fare, side, facing): partial(cab, horse, fare, side, facing)
        for horse in CAB_HORSES
        for fare in CAB_FARES
        for side in CAB_SIDES
        for facing in CAB_FACINGS
    },
    "street_lamp": street_lamp,
    **{
        walker_name(kind, look): partial(walker, kind, look)
        for kind in WALKERS
        for look in WALKER_LOOKS
    },
}
