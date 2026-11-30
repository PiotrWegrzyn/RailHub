"""A shipyard filling its cell, built like a model on a layout and measured in metres by the house
(parts.METRE): a coaster's hull on a slipway running down into a basin, in red-lead primer below
its waterline and grey above, staged and shored, under a yellow Goliath gantry crane lowering a
block onto it and a black hammerhead crane on the quay, with a long plating shed behind and
steel plates, planks and a hull block waiting round it.

The yard is laid out in metres: u along the slipway from its head (0) to the water, v across it
from the front edge (0) to the back, z up from the yard. The ship, its hull cut into faces lit by
which way they face (_facet), is laid out in metres of its own (_ship)."""

import math
from itertools import pairwise

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.commerce import _planks
from railroads.ui.pixel.art.homes import Face, Frame, _hall, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _turned

type Vec = tuple[float, float, float]

# The yard, u by v metres, and where its quay edge stands along u, the basin beyond it lying
# WATER_DOWN metres below the yard.
YARD = (44.5, 43.5)
QUAY = 39.0
WATER_DOWN = 1.4

# The slipway: its middle across the yard, how wide its slab is either side of it, and the ship
# on it: where its stern stands, how long it is and how far its keel rises along it from the
# blocks at its stern.
SLIP_V = 12.5
SLIP_HALF = 7.0
STERN_U = 38.0
SHIP_LONG = 37.5
KEEL_LOW, KEEL_RISE = 1.5, 0.022
# The ship's half breadth, its depth to the deck at its middle and its waterline over its keel.
BEAM_HALF = 4.3
DEPTH = 4.7
WATERLINE = 3.3
BOOT_TOP = 0.35

# The Goliath crane: where it stands along the slip, its two rails across it, and how high its
# girder runs.
GANTRY_U = 7.5
RAILS = (1.2, 25.5)
GIRDER_LOW = 23.0

# The hammerhead crane on the quay: where its tower stands, how high it is, and how far its jib
# reaches out over the slip in front of it and back behind it.
HAMMER = (35.0, 23.5)
HAMMER_HIGH = 24.0
HAMMER_JIB = (-15.0, 10.0)

# The plating shed behind the slip: its ground (u0, u1, v0, v1), its walls' height and its
# roof's rise.
SHED = (3.0, 31.0, 29.5, 43.0)
SHED_HIGH = 10.0
SHED_RISE = 3.4

# Where light falls from, and which way the viewer looks from, in (u, v, z).
LIGHT: Vec = (-0.2, -0.6, 0.8)
VIEW: Vec = (1.0, -1.0, 1.0)

RED_LEAD: RGB = (186, 74, 48)
HULL_GREY: RGB = (132, 138, 142)
DECK_GREY: RGB = (118, 116, 110)
BATTLESHIP: RGB = (104, 112, 120)
BOOT: RGB = (52, 50, 52)
HOUSE_WHITE: RGB = (214, 214, 206)
RUST: RGB = (140, 80, 48)
HOLD: RGB = (40, 36, 36)
CRANE: RGB = (228, 178, 36)
CRANE_DARK: RGB = (50, 48, 50)
CRANE_BLACK: RGB = (46, 46, 50)
CABLE: RGB = (48, 46, 46)
CONCRETE: RGB = (172, 168, 158)
WATER: RGB = (66, 112, 146)
QUAY_STONE: RGB = (150, 144, 132)
COPING: RGB = (196, 190, 178)
TIMBER: RGB = (150, 112, 74)
STAGING: RGB = (186, 156, 112)
POLE: RGB = (152, 140, 122)
CLADDING: RGB = (138, 150, 158)
SHED_ROOF: RGB = (96, 102, 110)
GLAZING: RGB = (170, 200, 218)
DOORWAY: RGB = (46, 42, 44)
PLATE: RGB = (112, 118, 126)
WELD: RGB = (210, 236, 255)
BOLLARD: RGB = (46, 46, 50)
GLASS: RGB = (70, 86, 104)


def _at(u: float, v: float, z: float = 0.0) -> Point:
    """Where a point of the yard shows on the sprite, the yard's middle at the anchor."""
    m = METRE
    cu, cv = u - YARD[0] / 2, v - YARD[1] / 2
    return (cu + cv) * m, (cu - cv) * m / 2 - z * m


FRAME = Frame(*_at(0, 0))


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _tone(colour: RGB, normal: Vec) -> RGB:
    """`colour` on a face turned `normal`: as bright as a lit wall facing the front left, as dark
    as a shaded one facing the front right, brighter on top and darker underneath."""
    return shade(colour, 0.835 + 0.28 * _dot(normal, LIGHT))


def _normal(points: list[Vec], inside: Vec) -> Vec:
    """The way out of a flat face through `points`, away from `inside`."""
    nu = nv = nz = 0.0
    for (u0, v0, z0), (u1, v1, z1) in zip(points, points[1:] + points[:1], strict=True):
        nu += (v0 - v1) * (z0 + z1)
        nv += (z0 - z1) * (u0 + u1)
        nz += (u0 - u1) * (v0 + v1)
    length = math.sqrt(nu * nu + nv * nv + nz * nz)
    if length < 1e-9:
        return (0.0, 0.0, 1.0)
    n = len(points)
    out = tuple(sum(q[i] for q in points) / n - inside[i] for i in range(3))
    sign = 1 if nu * out[0] + nv * out[1] + nz * out[2] >= 0 else -1
    return (sign * nu / length, sign * nv / length, sign * nz / length)


def _facet(
    p: Painter,
    points: list[Vec],
    colour: RGB,
    inside: Vec,
    normal: Vec | None = None,
    edged: bool = False,
) -> bool:
    """A flat face through `points` lit by which way it faces out of a shape round `inside`, if
    it faces the viewer, with a dark edge round it if `edged`, as the Painter's walls have;
    whether it was drawn."""
    n = _normal(points, inside) if normal is None else normal
    if _dot(n, VIEW) <= 1e-6:
        return False
    tone = _tone(colour, n)
    p.polygon([_at(*q) for q in points], tone, shade(tone, 0.62) if edged else tone)
    return True


def _block(
    p: Painter,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
) -> None:
    """A box standing square to the yard: its lit and shaded sides and its top."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    inside = ((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    _facet(p, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], colour, inside, None, True)
    _facet(p, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], colour, inside, None, True)
    _facet(
        p,
        [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)],
        top or colour,
        inside,
        None,
        True,
    )


def _beam(p: Painter, a: Vec, b: Vec, wide: float, colour: RGB, deep: float | None = None) -> None:
    """A square steel member `wide` by `deep` metres from `a` to `b`, its sides lit as they face."""
    au, av, az = a
    du, dv, dz = b[0] - au, b[1] - av, b[2] - az
    run = math.sqrt(du * du + dv * dv + dz * dz)
    du, dv, dz = du / run, dv / run, dz / run
    flat = math.hypot(du, dv)
    side = (dv / flat, -du / flat, 0.0) if flat > 1e-6 else (0.0, 1.0, 0.0)
    up = (
        side[1] * dz - side[2] * dv,
        side[2] * du - side[0] * dz,
        side[0] * dv - side[1] * du,
    )
    hw, hd = wide / 2, (deep or wide) / 2
    corners = [
        tuple(sw * hw * side[i] + su * hd * up[i] for i in range(3))
        for sw, su in ((1, 1), (-1, 1), (-1, -1), (1, -1))
    ]

    def moved(base: Vec, c: Vec) -> Vec:
        return base[0] + c[0], base[1] + c[1], base[2] + c[2]

    middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    edged = min(wide, deep or wide) >= 0.6
    for k in range(4):
        c0, c1 = corners[k], corners[(k + 1) % 4]
        quad = [moved(a, c0), moved(b, c0), moved(b, c1), moved(a, c1)]
        _facet(p, quad, colour, middle, None, edged)
    for end, other in ((a, b), (b, a)):
        _facet(p, [moved(end, c) for c in corners], colour, other, None, edged)


def _cast(p: Painter, points: list[Vec], k: float = 0.32) -> None:
    """The shadow a shape through `points` casts on the yard, away from the light."""
    lu, lv, lz = LIGHT
    ground = [(u - lu / lz * z, v - lv / lz * z) for u, v, z in points]
    layer = _layer(p)
    layer.polygon([_at(u, v) for u, v in _hull2d(ground)], (24, 22, 30))
    layer.image.putalpha(layer.image.getchannel("A").point(lambda a: round(a * k)))
    _lay(p, layer, _shipyard_yard(0.0))


def _hull2d(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The convex hull of `points`, round it in order."""
    pts = sorted(set(points))

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for pt in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], pt) <= 0:
            lower.pop()
        lower.append(pt)
    upper: list[tuple[float, float]] = []
    for pt in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], pt) <= 0:
            upper.pop()
        upper.append(pt)
    return lower[:-1] + upper[:-1]


# The ship, in its own metres: x along it from its stern, y out from its middle line and z up
# from the line of its keel.


def _breadth(x: float) -> float:
    """The ship's half breadth at its deck `x` metres from its stern: a round cruiser stern, a
    long parallel body and a fine bow."""
    if x < 6:
        return BEAM_HALF * math.sqrt(max(0.0, 1 - ((6 - x) / 6) ** 2))
    if x < 23:
        return BEAM_HALF
    t = min(1.0, (x - 23) / (SHIP_LONG - 23))
    return BEAM_HALF * (1 - t**1.7)


def _sheer(x: float) -> float:
    """The height of the ship's deck at its side over its keel line, rising to the bow."""
    f = x / SHIP_LONG
    return DEPTH + 1.1 * f**2.6 + 0.3 * (1 - f) ** 3


def _keel(x: float) -> float:
    """How high the ship's bottom stands over its keel line: cut away under the stern for its
    rudder and screw, and rising up a raked stem at the bow."""
    if x < 4.6:
        return 2.7 if x < 3.9 else 2.7 * (4.6 - x) / 0.7
    if x > SHIP_LONG - 5.5:
        t = (x - (SHIP_LONG - 5.5)) / 5.5
        return (_sheer(x) - 0.1) * t**1.5
    return 0.0


def _fullness(x: float) -> float:
    """How square the ship's section is `x` metres from its stern: square amidships, finer at
    its ends."""
    f = _breadth(x) / BEAM_HALF
    return 2.4 + 7.6 * f**3


def _ship(x: float, y: float, z: float) -> Vec:
    """Where a point of the ship stands in the yard, the ship lying on the slip with its keel
    rising to its bow."""
    return STERN_U - x, SLIP_V + y, KEEL_LOW + KEEL_RISE * x + z


def _stations() -> list[float]:
    """Where the ship's hull is cut across, closer together at its ends where it curves."""
    t = np.linspace(0, 1, 40)
    return list(SHIP_LONG * (0.5 - 0.5 * np.cos(np.pi * t)))


def _section(x: float, levels: int = 11) -> list[tuple[float, float]]:
    """The ship's section `x` from its stern as (y, z) points from its keel up to its deck edge:
    a superellipse, square amidships and finer at the ends."""
    b, top, low, power = _breadth(x), _sheer(x), _keel(x), _fullness(x)
    points = []
    for k in range(levels):
        turn = math.pi / 2 * k / (levels - 1)
        y = b * math.sin(turn) ** (2 / power)
        z = top - (top - low) * math.cos(turn) ** (2 / power)
        points.append((y, z))
    return points


def _clipped(points: list[tuple[float, float, float]], level: float, below: bool) -> list:
    """The part of a flat face through ship points (x, y, z) below or above `level`."""
    out = []
    n = len(points)
    for k in range(n):
        a, b = points[k], points[(k + 1) % n]
        a_in = a[2] <= level if below else a[2] >= level
        b_in = b[2] <= level if below else b[2] >= level
        if a_in:
            out.append(a)
        if a_in != b_in:
            t = (level - a[2]) / (b[2] - a[2])
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out


def _hull(p: Painter) -> None:
    """The ship's hull on both sides, red lead under the waterline and grey over it, faces that
    look away from the viewer left out."""
    xs = _stations()
    sections = [_section(x) for x in xs]
    for side in (1, -1):
        for i in range(len(xs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            for j in range(len(sections[i]) - 1):
                (y00, z00), (y01, z01) = sections[i][j], sections[i][j + 1]
                (y10, z10), (y11, z11) = sections[i + 1][j], sections[i + 1][j + 1]
                local = [
                    (x0, side * y00, z00),
                    (x1, side * y10, z10),
                    (x1, side * y11, z11),
                    (x0, side * y01, z01),
                ]
                xm = (x0 + x1) / 2
                axis = _ship(xm, 0, (_sheer(xm) + _keel(xm)) / 2)
                world = [_ship(*q) for q in local]
                n = _normal(world, axis)
                if _dot(n, VIEW) <= 1e-6:
                    continue
                boot = _clipped(local, WATERLINE, False)
                for part, colour in (
                    (_clipped(local, WATERLINE, True), RED_LEAD),
                    (_clipped(boot, WATERLINE + BOOT_TOP, True) if boot else [], BOOT),
                    (_clipped(local, WATERLINE + BOOT_TOP, False), HULL_GREY),
                ):
                    if len(part) >= 3:
                        _facet(p, [_ship(*q) for q in part], colour, axis, n)


def _deck(p: Painter) -> None:
    """The ship's deck between its two deck edges, and a bulwark round it."""
    xs = _stations()
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        b0, b1 = _breadth(x0), _breadth(x1)
        z0, z1 = _sheer(x0), _sheer(x1)
        quad = [_ship(x0, -b0, z0), _ship(x1, -b1, z1), _ship(x1, b1, z1), _ship(x0, b0, z0)]
        _facet(p, quad, DECK_GREY, _ship((x0 + x1) / 2, 0, z0 - 2))


def _bulwark(p: Painter, side: int, high: float = 1.0) -> None:
    """A bulwark `high` metres along one side of the ship's deck, grey with a lit top rail."""
    xs = _stations()
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        b0, b1 = _breadth(x0) * side, _breadth(x1) * side
        z0, z1 = _sheer(x0), _sheer(x1)
        quad = [
            _ship(x0, b0, z0),
            _ship(x1, b1, z1),
            _ship(x1, b1, z1 + high),
            _ship(x0, b0, z0 + high),
        ]
        inside = _ship((x0 + x1) / 2, 0, z0 + high / 2)
        if side > 0:
            n = tuple(-c for c in _normal(quad, inside))
            _facet(p, quad, HULL_GREY, inside, n)
        else:
            _facet(p, quad, HULL_GREY, inside)
    if side < 0:
        rail = [_at(*_ship(x, -_breadth(x), _sheer(x) + high)) for x in xs]
        for a, b in pairwise(rail):
            _bar(p, a, b, 0.14 * METRE, shade(HULL_GREY, 1.3))


def _layer(p: Painter) -> Painter:
    """A clear canvas as big as `p`'s, to draw on and lay onto it through a hole (_lay)."""
    k = fineness()
    return Painter(p.image.width / k, p.image.height / k, (p.anchor[0] / k, p.anchor[1] / k))


def _lay(p: Painter, layer: Painter, hole: list[Point]) -> None:
    """What is drawn on `layer` laid onto `p` only inside `hole`, such as the inside of a hold
    seen through its hatch."""
    k = fineness()
    ax, ay = p.anchor
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon([(ax + x * k, ay + y * k) for x, y in hole], fill=255)
    layer.image.putalpha(ImageChops.multiply(layer.image.getchannel("A"), mask))
    p.image.alpha_composite(layer.image)


def _hold(p: Painter, x0: float, x1: float, half: float) -> None:
    """An open hatch over the hold from `x0` to `x1`, its grey coaming standing a metre over the
    deck, and the hold inside primed in red lead, its far side ribbed with frames and shaded under
    the near coaming."""
    m = METRE
    zt = _sheer(x1) + 1.1
    floor = 1.5
    inside = _ship((x0 + x1) / 2, 0, (zt + floor) / 2)
    hold = _layer(p)
    _facet(
        hold,
        [
            _ship(x0, -half, floor),
            _ship(x1, -half, floor),
            _ship(x1, half, floor),
            _ship(x0, half, floor),
        ],
        shade(RED_LEAD, 0.5),
        _ship(x0, 0, 0),
    )
    far = [_ship(x0, half, floor), _ship(x1, half, floor), _ship(x1, half, zt), _ship(x0, half, zt)]
    hold.polygon([_at(*q) for q in far], shade(RED_LEAD, 0.86), shade(RED_LEAD, 0.86))
    for x in np.arange(x0 + 0.35, x1, 0.62):
        _bar(
            hold,
            _at(*_ship(x, half - 0.12, floor)),
            _at(*_ship(x, half - 0.12, zt)),
            0.2 * m,
            shade(RED_LEAD, 0.62),
        )
        _bar(
            hold,
            _at(*_ship(x + 0.1, half - 0.16, floor)),
            _at(*_ship(x + 0.1, half - 0.16, zt)),
            0.07 * m,
            shade(RED_LEAD, 1.08),
        )
    for z in (floor + 1.6, floor + 3.0):
        _bar(
            hold,
            _at(*_ship(x0, half - 0.1, z)),
            _at(*_ship(x1, half - 0.1, z)),
            0.16 * m,
            shade(RED_LEAD, 0.66),
        )
    bulkhead = [
        _ship(x1, -half, floor),
        _ship(x1, half, floor),
        _ship(x1, half, zt),
        _ship(x1, -half, zt),
    ]
    hold.polygon([_at(*q) for q in bulkhead], shade(RED_LEAD, 0.6), shade(RED_LEAD, 0.6))
    hold.glaze(
        [
            _at(*_ship(x0, -half, zt)),
            _at(*_ship(x1, -half, zt)),
            _at(*_ship(x1, half, zt - 2.6)),
            _at(*_ship(x0, half, zt - 2.6)),
        ],
        (20, 16, 20),
        0.45,
    )
    rim = [_at(*_ship(x, y, zt)) for x, y in ((x0, -half), (x1, -half), (x1, half), (x0, half))]
    _lay(p, hold, rim)
    for x in (x0, x1):
        if x == x0:
            face = [
                _ship(x0, -half, _sheer(x0)),
                _ship(x0, half, _sheer(x0)),
                _ship(x0, half, zt),
                _ship(x0, -half, zt),
            ]
            _facet(p, face, HULL_GREY, inside)
    near = [
        _ship(x0, -half, _sheer(x0)),
        _ship(x1, -half, _sheer(x1)),
        _ship(x1, -half, zt),
        _ship(x0, -half, zt),
    ]
    _facet(p, near, HULL_GREY, inside)
    for a, b in (((x0, -half), (x1, -half)), ((x0, -half), (x0, half))):
        _bar(p, _at(*_ship(*a, zt)), _at(*_ship(*b, zt)), 0.22 * m, shade(HULL_GREY, 1.4))
    for a, b in (((x1, -half), (x1, half)), ((x0, half), (x1, half))):
        _bar(p, _at(*_ship(*a, zt)), _at(*_ship(*b, zt)), 0.18 * m, shade(HULL_GREY, 1.15))


def _ship_box(
    p: Painter,
    x: tuple[float, float],
    half: float,
    z: tuple[float, float],
    colour: RGB,
    top: RGB,
    y: float = 0.0,
) -> None:
    """A box on the ship from `x[0]` to `x[1]` along it and `half` either side of `y` across it,
    such as a deckhouse, tilted with the ship."""
    (x0, x1), (z0, z1) = x, z
    c = [_ship(xx, y + yy, zz) for xx in (x0, x1) for yy in (-half, half) for zz in (z0, z1)]
    inside = tuple(sum(q[i] for q in c) / len(c) for i in range(3))
    faces = [
        ([0, 4, 5, 1], colour),
        ([2, 3, 7, 6], colour),
        ([0, 2, 3, 1], colour),
        ([4, 5, 7, 6], colour),
        ([1, 5, 7, 3], top),
    ]
    for idx, col in faces:
        _facet(p, [c[i] for i in idx], col, inside)


def _superstructure(p: Painter) -> None:
    """The ship's deckhouse aft in white undercoat: a poop house with portholes, a boat deck with
    a lifeboat in its davits and a wheelhouse over it, railed round, and a grey funnel with a
    black top."""
    m = METRE
    z = _sheer(5.0)
    tiers = (
        ((1.0, 10.0), 3.7, (z, z + 2.5)),
        ((2.6, 9.6), 2.4, (z + 2.5, z + 4.9)),
        ((6.4, 9.9), 2.1, (z + 4.9, z + 7.2)),
    )
    for x, half, zz in tiers:
        _ship_box(p, x, half, zz, HOUSE_WHITE, DECK_GREY)
    for k in range(5):
        xw = 2.0 + 1.6 * k
        a = _at(*_ship(xw, -3.71, z + 1.4))
        p.blob(a[0] - 0.3 * m, a[1] - 0.3 * m, a[0] + 0.3 * m, a[1] + 0.3 * m, shade(GLASS, 0.9))
        p.point(a[0] - 0.15 * m, a[1] - 0.15 * m, shade(GLASS, 1.8))
    for k in range(3):
        xw = 3.2 + 1.7 * k
        a, b = _at(*_ship(xw, -2.41, z + 3.9)), _at(*_ship(xw + 1.0, -2.41, z + 3.9))
        _bar(p, a, b, 0.75 * m, GLASS)
    for k in range(3):
        xw = 6.7 + 1.0 * k
        a, b = _at(*_ship(xw, -2.11, z + 6.3)), _at(*_ship(xw + 0.75, -2.11, z + 6.3))
        _bar(p, a, b, 0.95 * m, GLASS)
    for x, half, (_, z1) in tiers[:2]:
        for zr in (z1 + 0.5, z1 + 1.0):
            _bar(
                p,
                _at(*_ship(x[0], -half, zr)),
                _at(*_ship(x[1], -half, zr)),
                0.06 * m,
                shade(HOUSE_WHITE, 0.85),
            )
            _bar(
                p,
                _at(*_ship(x[0], -half, zr)),
                _at(*_ship(x[0], half, zr)),
                0.06 * m,
                shade(HOUSE_WHITE, 0.7),
            )
    bz = z + 2.5
    boat = (232, 110, 52)
    for xd in (3.2, 7.4):
        _beam(p, _ship(xd, -2.5, bz), _ship(xd, -2.6, bz + 2.0), 0.2, HOUSE_WHITE)
        _beam(p, _ship(xd, -2.6, bz + 2.0), _ship(xd, -3.2, bz + 2.2), 0.2, HOUSE_WHITE)
    _ship_box(p, (3.5, 7.1), 0.6, (bz + 0.4, bz + 1.1), boat, shade(boat, 0.8), -3.05)
    _ship_box(p, (3.8, 6.8), 0.55, (bz + 1.1, bz + 1.35), HOUSE_WHITE, HOUSE_WHITE, -3.05)
    fx, fy = _at(*_ship(4.6, 0, z + 4.9))
    r = 1.15 * m
    _turned(p, fx, fy, [(0, r), (3.4 * m, r * 0.96)], HULL_GREY)
    _turned(p, fx, fy - 2.8 * m, [(0, r * 0.97), (0.9 * m, r * 0.96)], BOOT, shade(BOOT, 0.7))
    _bar(
        p,
        (fx - 0.55 * r, fy - 0.2 * m),
        (fx - 0.55 * r, fy - 2.8 * m),
        0.18 * m,
        shade(HULL_GREY, 1.3),
    )


def _mast(p: Painter, x: float, high: float) -> None:
    """A foremast on the ship's centre line `x` from its stern, stayed to the deck edges on both
    sides, with a lamp platform near its head."""
    m = METRE
    z = _sheer(x)
    for side in (1, -1):
        foot = _ship(x - 1.2, side * (_breadth(x - 1.2) - 0.2), _sheer(x - 1.2) + 1.0)
        if side > 0:
            _bar(p, _at(*_ship(x, 0, z + high * 0.85)), _at(*foot), 0.06 * m, CABLE)
    _beam(p, _ship(x, 0, z), _ship(x, 0, z + high), 0.45, HULL_GREY)
    _ship_box(
        p,
        (x - 0.6, x + 0.6),
        0.6,
        (z + high * 0.7, z + high * 0.7 + 0.25),
        HULL_GREY,
        shade(HULL_GREY, 1.2),
    )
    foot = _ship(x - 1.2, -(_breadth(x - 1.2) - 0.2), _sheer(x - 1.2) + 1.0)
    _bar(p, _at(*_ship(x, 0, z + high * 0.85)), _at(*foot), 0.06 * m, CABLE)
    lx, ly = _at(*_ship(x, 0, z + high + 0.3))
    p.blob(lx - 0.25 * m, ly - 0.3 * m, lx + 0.25 * m, ly + 0.2 * m, HOUSE_WHITE)


def _forecastle(p: Painter) -> None:
    """The windlass and mooring bitts on the bow, and the anchor stowed in its hawse pipe."""
    m = METRE
    x = SHIP_LONG - 4.0
    z = _sheer(x)
    _ship_box(p, (x - 0.5, x + 0.5), 1.2, (z, z + 0.6), BATTLESHIP, shade(BATTLESHIP, 1.3))
    for yb in (-0.75, 0.75):
        _ship_box(
            p,
            (x - 0.35, x + 0.35),
            0.22,
            (z + 0.6, z + 0.95),
            shade(BATTLESHIP, 0.7),
            BATTLESHIP,
            yb,
        )
    xa = SHIP_LONG - 2.6
    b = _section_at(xa, _sheer(xa) - 1.2) + 0.05
    top = _at(*_ship(xa, -b, _sheer(xa) - 0.7))
    foot = _at(*_ship(xa + 0.1, -b, _sheer(xa) - 2.0))
    _bar(p, top, foot, 0.25 * m, BOOT)
    _bar(
        p,
        (foot[0] - 0.55 * m, foot[1] - 0.35 * m),
        (foot[0] + 0.55 * m, foot[1] + 0.05 * m),
        0.3 * m,
        BOOT,
    )
    p.blob(top[0] - 0.3 * m, top[1] - 0.3 * m, top[0] + 0.3 * m, top[1] + 0.2 * m, shade(BOOT, 0.7))


def _section_at(x: float, z: float) -> float:
    """How far out the ship's side stands at `z` over its keel line `x` from its stern."""
    points = _section(x, 41)
    for (y0, z0), (y1, z1) in pairwise(points):
        if z0 <= z <= z1 and z1 > z0:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return points[-1][0] if z > points[-1][1] else 0.0


def _stern_gear(p: Painter) -> None:
    """The bronze screw and the rudder behind it under the ship's counter, on the sole piece
    running aft from its keel."""
    m = METRE
    _ship_box(p, (1.3, 4.6), 0.25, (0.0, 0.35), RED_LEAD, shade(RED_LEAD, 1.05))
    xr = (1.1, 2.3)
    rudder = [
        _ship(xr[0], 0, 0.35),
        _ship(xr[1], 0, 0.35),
        _ship(xr[1], 0, 2.7),
        _ship(xr[0], 0, 2.7),
    ]
    _facet(p, rudder, RED_LEAD, _ship(1.7, 1, 1.5))
    _beam(p, _ship(2.3, 0, 0.35), _ship(2.3, 0, 2.7), 0.3, shade(RED_LEAD, 0.9))
    bronze = (196, 150, 70)
    u, v, zc = _ship(3.2, 0, 1.4)
    r = 1.05
    for k in range(3):
        turn = math.radians(70 + 120 * k)
        dv, dz = math.cos(turn), math.sin(turn)
        blade = []
        for t, w in (
            (0.15, 0.18),
            (0.55, 0.42),
            (0.95, 0.22),
            (1.0, 0.0),
            (0.95, -0.22),
            (0.55, -0.42),
            (0.15, -0.18),
        ):
            blade.append(_at(u + w * 0.3, v + (dv * t - dz * w) * r, zc + (dz * t + dv * w) * r))
        tone = shade(bronze, 1.15 if k == 0 else 0.92 if k == 1 else 0.78)
        p.polygon(blade, tone, shade(bronze, 0.6))
    hx, hy = _at(u, v, zc)
    p.blob(hx - 0.3 * m, hy - 0.3 * m, hx + 0.3 * m, hy + 0.3 * m, shade(bronze, 0.75))


def _blocks(p: Painter) -> None:
    """The keel blocks the ship sits on and the two timber ways of its launching cradle."""
    for x in np.arange(4.5, SHIP_LONG - 5, 1.8):
        u, v, z = _ship(x, 0, 0)
        _block(p, (u - 0.5, u + 0.5), (v - 0.9, v + 0.9), (0.0, z), TIMBER, shade(TIMBER, 1.1))


def _plating_gap(p: Painter, x0: float, x1: float, z0: float) -> None:
    """Plates not yet hung on the near side of the bow from `x0` to `x1` and from `z0` up to the
    deck: the dark inside of the hull showing between frames primed in red lead."""
    m = METRE
    xs = np.linspace(x0, x1, 8)
    top = [_at(*_ship(x, -_breadth(x) - 0.02, _sheer(x) - 0.4)) for x in xs]
    low = [_at(*_ship(x, -_breadth(x) - 0.02, z0)) for x in xs]
    p.polygon(top + low[::-1], HOLD, HOLD)
    for x in np.arange(x0 + 0.3, x1, 0.65):
        b = _breadth(x) + 0.02
        _bar(p, _at(*_ship(x, -b, _sheer(x) - 0.4)), _at(*_ship(x, -b, z0)), 0.22 * m, RED_LEAD)
    for z in (z0 + 1.0,):
        line = [_at(*_ship(x, -_breadth(x) - 0.02, z)) for x in xs]
        for a, b in pairwise(line):
            _bar(p, a, b, 0.18 * m, shade(RED_LEAD, 0.8))


def _seams(p: Painter) -> None:
    """The seams of the hull's plating on the near side: strakes along it and butts across."""
    m = METRE
    xs = [x for x in _stations() if 1.0 < x < SHIP_LONG - 1.0]
    for z in (1.2, 2.0, 3.3):
        line = []
        for x in xs:
            sec = _section(x, 41)
            y = next((yy for yy, zz in sec if zz >= z), None)
            if y is not None and z > _keel(x) + 0.15:
                line.append(_at(*_ship(x, -y - 0.01, z)))
        for a, b in pairwise(line):
            _bar(p, a, b, 0.07 * m, shade(RED_LEAD if z < WATERLINE else HULL_GREY, 0.82))
    for x in np.arange(5.5, SHIP_LONG - 4, 5.2):
        b = _breadth(x)
        z_top = _sheer(x) - 0.1
        _bar(
            p,
            _at(*_ship(x, -b - 0.01, 0.8)),
            _at(*_ship(x, -b - 0.01, z_top)),
            0.07 * m,
            (110, 100, 96),
        )


def _draft_marks(p: Painter) -> None:
    """White draught marks up the near side of the ship at its stern and its bow."""
    m = METRE
    for x in (2.4, SHIP_LONG - 4.2):
        for z in np.arange(max(_keel(x) + 0.3, 0.6), WATERLINE, 0.5):
            y = _section_at(x, z) + 0.03
            a, b = _at(*_ship(x, -y, z)), _at(*_ship(x + 0.3, -y, z))
            _bar(p, a, b, 0.12 * m, (236, 234, 226))


def _welding(p: Painter, spots: tuple[tuple[float, float], ...]) -> None:
    """Welders at work on the staging: at each of `spots` (x along the ship, z up its keel line)
    a blue-white flash glowing on the hull with sparks falling from it."""
    m = METRE
    for x, z in spots:
        y = _section_at(x, z) + 0.1
        cx, cy = _at(*_ship(x, -y, z))
        p.soft([(cx - 1.6 * m, cy - 1.2 * m, cx + 1.6 * m, cy + 1.2 * m)], WELD, 0.55, 0.7)
        p.blob(cx - 0.22 * m, cy - 0.22 * m, cx + 0.22 * m, cy + 0.22 * m, (255, 255, 255))
        for dx, dy in ((-0.5, 0.9), (0.3, 1.3), (0.8, 0.7), (-0.2, 1.8)):
            _bar(
                p,
                (cx + dx * 0.4 * m, cy + dy * 0.4 * m),
                (cx + dx * m, cy + dy * m),
                0.08 * m,
                (255, 196, 90),
            )


def _staging(p: Painter, x0: float, x1: float) -> None:
    """Timber staging along the near side of the hull from `x0` to `x1`: poles standing on the
    yard a metre out from the hull and planks laid between them at each lift."""
    m = METRE
    poles = np.arange(x0, x1 + 0.01, 2.6)
    tops = {}
    for x in poles:
        u, v, _ = _ship(x, -_breadth(x) - 1.1, 0)
        top = KEEL_LOW + KEEL_RISE * x + _sheer(x) + 1.4
        tops[x] = (u, v, top)
    for k, x in enumerate(poles):
        u, v, top = tops[x]
        _bar(p, _at(u, v, 0), _at(u, v, top), 0.2 * m, POLE)
        if k + 1 < len(poles):
            u1, v1, top1 = tops[poles[k + 1]]
            for z in np.arange(1.9, min(top, top1) - 0.3, 1.9):
                _bar(p, _at(u, v - 0.25, z), _at(u1, v1 - 0.25, z), 0.35 * m, STAGING)
                _bar(
                    p,
                    _at(u, v - 0.25, z - 0.18),
                    _at(u1, v1 - 0.25, z - 0.18),
                    0.1 * m,
                    shade(STAGING, 0.6),
                )
            _bar(p, _at(u, v, 0.4), _at(u1, v1, min(top, top1) - 0.6), 0.1 * m, shade(POLE, 0.85))


def _shores(p: Painter) -> None:
    """Timber shores propping the near side of the hull from the yard."""
    m = METRE
    for x in np.arange(6, SHIP_LONG - 6, 3.6):
        b = _breadth(x)
        foot = _ship(x, -b - 2.4, 0)
        foot = (foot[0], foot[1], 0.0)
        head = _ship(x, -b + 0.3, 0.9)
        _bar(p, _at(*foot), _at(*head), 0.32 * m, shade(TIMBER, 0.9))


def _goliath_leg(p: Painter, v: float) -> None:
    """One leg of the Goliath crane standing on its rail at `v`: two raking columns meeting under
    the girder, braced across, on a sill with its wheel bogies, a ladder up its outer column."""
    u = GANTRY_U
    _block(p, (u - 4.2, u + 4.2), (v - 0.6, v + 0.6), (0.6, 1.6), CRANE)
    for du in (-3.4, -1.6, 1.6, 3.4):
        _block(p, (u + du - 0.55, u + du + 0.55), (v - 0.5, v + 0.5), (0.0, 0.7), CRANE_DARK)
    for du in (-3.2, 3.2):
        _beam(p, (u + du, v, 1.6), (u + du * 0.3, v, GIRDER_LOW), 1.1, CRANE)
    _beam(p, (u - 2.6, v, 8.0), (u + 2.6, v, 8.0), 0.5, CRANE)
    _beam(p, (u - 2.0, v, 14.0), (u + 2.0, v, 14.0), 0.5, CRANE)
    _beam(p, (u - 2.6, v, 8.0), (u + 2.0, v, 14.0), 0.35, CRANE)
    _beam(p, (u + 2.6, v, 8.0), (u - 2.0, v, 14.0), 0.35, CRANE)
    _beam(p, (u - 1.4, v, GIRDER_LOW - 0.6), (u + 1.4, v, GIRDER_LOW - 0.6), 0.8, CRANE)
    m = METRE
    for side in (-0.35, 0.35):
        _bar(
            p,
            _at(u + 3.9, v + side - 0.8, 1.6),
            _at(u + 1.6, v + side - 0.8, GIRDER_LOW - 0.8),
            0.07 * m,
            CRANE_DARK,
        )
    for k in range(1, 14):
        t = k / 14
        a = _at(u + 3.9 - 2.3 * t, v - 1.15, 1.6 + (GIRDER_LOW - 2.4) * t)
        b = _at(u + 3.9 - 2.3 * t, v - 0.45, 1.6 + (GIRDER_LOW - 2.4) * t)
        _bar(p, a, b, 0.05 * m, CRANE_DARK)


def _goliath_top(p: Painter) -> None:
    """The Goliath crane's box girder across the slip with its walkway rails, the crab running
    on it with its machinery house, the driver's cab hung under its near end, and the hoist
    ropes down to a red-lead block being lowered onto the ship."""
    m = METRE
    u = GANTRY_U
    v0, v1 = RAILS[0] - 1.6, RAILS[1] + 1.6
    z0, z1 = GIRDER_LOW, GIRDER_LOW + 2.8
    _block(p, (u - 1.3, u + 1.3), (v0, v1), (z0, z1), CRANE, shade(CRANE, 1.04))
    for k in np.linspace(v0 + 0.8, v1 - 0.8, 14):
        _bar(
            p, _at(u + 1.31, k, z0 + 0.15), _at(u + 1.31, k, z1 - 0.15), 0.12 * m, shade(CRANE, 0.7)
        )
    _bar(p, _at(u + 1.31, v0, z0 + 0.25), _at(u + 1.31, v1, z0 + 0.25), 0.2 * m, shade(CRANE, 0.62))
    for du in (-1.3, 1.3):
        _bar(p, _at(u + du, v0, z1 + 1.0), _at(u + du, v1, z1 + 1.0), 0.1 * m, shade(CRANE, 0.7))
    for vv in np.linspace(v0, v1, 12):
        _bar(p, _at(u - 1.3, vv, z1), _at(u - 1.3, vv, z1 + 1.0), 0.08 * m, shade(CRANE, 0.7))
    _block(p, (u + 0.2, u + 2.4), (v0 + 3.2, v0 + 5.4), (z0 - 2.6, z0), shade(CRANE, 0.96), CRANE)
    _pane(p, Face(FRAME, u + 0.2, v0 + 3.2, True), 0.3, 1.9, z0 - 2.0, z0 - 0.7, GLASS)
    cv = SLIP_V
    _block(
        p, (u - 1.6, u + 1.6), (cv - 2.0, cv + 2.0), (z1, z1 + 2.6), shade(CRANE, 0.95), CRANE_DARK
    )
    _pane(p, Face(FRAME, u - 1.6, cv - 2.0, True), 0.6, 1.3, z1 + 1.0, z1 + 2.0, GLASS)
    hook_z = 16.5
    for du in (-0.5, 0.5):
        _bar(p, _at(u + du, cv, z0 - 0.1), _at(u + du * 0.4, cv, hook_z + 0.8), 0.1 * m, CABLE)
    _block(p, (u - 0.6, u + 0.6), (cv - 0.5, cv + 0.5), (hook_z, hook_z + 1.0), CRANE_DARK)
    load = (14.0, 15.4)
    for du, dv in ((-3, -2.5), (3, -2.5), (-3, 2.5), (3, 2.5)):
        _bar(p, _at(u, cv, hook_z), _at(u + du, cv + dv, load[1]), 0.07 * m, CABLE)
    _block(p, (u - 3, u + 3), (cv - 2.5, cv + 2.5), load, RED_LEAD, shade(RED_LEAD, 1.05))
    for k in range(1, 6):
        uu = u - 3 + k
        _bar(
            p,
            _at(uu, cv - 2.5, load[1]),
            _at(uu, cv + 2.5, load[1]),
            0.12 * m,
            shade(RED_LEAD, 0.7),
        )


def _rails(p: Painter, v: float) -> None:
    """The crane's rail on its concrete beam across the yard at `v`."""
    m = METRE
    p.polygon(
        [_at(3.0, v - 0.7), _at(QUAY - 0.5, v - 0.7), _at(QUAY - 0.5, v + 0.7), _at(3.0, v + 0.7)],
        shade(CONCRETE, 0.92),
    )
    for dv in (-0.25, 0.25):
        _bar(p, _at(3.0, v + dv), _at(QUAY - 0.5, v + dv), 0.12 * m, (150, 150, 156))


# The hexagon of the cell the yard fills, in units of the sprite: half its width, out to the
# game's foot line inside its fence (railroads.ui.pixel.scenery.FOOT_REACH), and how far in from
# its edges the yard and the basin end.
SHIPYARD_HALF = 31.0
SHIPYARD_INSET = 0.4


def _shipyard_edges(inset: float = SHIPYARD_INSET) -> list[tuple[float, float, float]]:
    """The six edges of the cell's hexagon, `inset` units in, each as (a, b, c): a point (x, y)
    of the sprite lies inside it where a x + b y is at least c."""
    half = SHIPYARD_HALF
    top = half / math.sqrt(3)
    corners = [(0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2)]
    corners.append((-half, -top / 2))
    edges = []
    for (x0, y0), (x1, y1) in zip(corners, [*corners[1:], corners[0]], strict=True):
        long = math.dist((x0, y0), (x1, y1))
        a, b = (y0 - y1) / long, (x1 - x0) / long
        edges.append((a, b, a * x0 + b * y0 + inset))
    return edges


def _shipyard_cut(points: list[Point], a: float, b: float, c: float) -> list[Point]:
    """The part of the outline `points` where a x + b y is at least c."""
    out: list[Point] = []
    for (x0, y0), (x1, y1) in zip(points, [*points[1:], points[0]], strict=True):
        s0, s1 = a * x0 + b * y0 - c, a * x1 + b * y1 - c
        if s0 >= 0:
            out.append((x0, y0))
        if (s0 >= 0) != (s1 >= 0):
            t = s0 / (s0 - s1)
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return out


def _shipyard_hexagon(inset: float = SHIPYARD_INSET) -> list[Point]:
    """The cell's hexagon `inset` units in from its edges."""
    shape: list[Point] = [(-40, -40), (40, -40), (40, 40), (-40, 40)]
    for edge in _shipyard_edges(inset):
        shape = _shipyard_cut(shape, *edge)
    return shape


def _shipyard_along_u(u: float, z: float = 0.0) -> tuple[float, float, float]:
    """The edge (a, b, c) of the ground beyond `u` along the yard, seen `z` up: a point of the
    sprite lies on the yard's side of it where a x + b y is at least c."""
    x, y = _at(u, 0, z)
    return -1.0, -2.0, -(x + 2 * y)


def _shipyard_yard(beyond: float = 0.5) -> list[Point]:
    """The yard: the cell's hexagon set in, as far as `beyond` metres past the quay's edge."""
    return _shipyard_cut(_shipyard_hexagon(), *_shipyard_along_u(QUAY + beyond))


def _shipyard_basin() -> list[Point]:
    """The water of the basin, from the foot of the quay out to the cell's hexagon set in."""
    a, b, c = _shipyard_along_u(QUAY, -WATER_DOWN)
    return _shipyard_cut(_shipyard_hexagon(), -a, -b, -c)


def _shipyard_span(u: float, z: float = 0.0) -> tuple[float, float]:
    """How far along v a line across the yard at `u`, `z` up, runs inside the cell's hexagon
    set in."""
    lo, hi = -99.0, 99.0
    (x0, y0), (x1, y1) = _at(u, 0, z), _at(u, 1, z)
    for a, b, c in _shipyard_edges():
        base, slope = a * x0 + b * y0 - c, a * (x1 - x0) + b * (y1 - y0)
        if slope > 0:
            lo = max(lo, -base / slope)
        elif slope < 0:
            hi = min(hi, -base / slope)
    return lo, hi


def _ground(p: Painter) -> None:
    """The yard's base: granite setts filling the cell's hexagon, a concrete slipway down its
    middle into the basin, and the basin's water below the stone face of its quay, edged with
    stone coping out to the edge of the cell."""
    m = METRE
    lu = YARD[0]
    grounds.lay(p, _shipyard_yard(), "setts", kerb=True, seed=11)
    s0, s1 = SLIP_V - SLIP_HALF, SLIP_V + SLIP_HALF
    slip = [_at(0, s0), _at(QUAY, s0), _at(QUAY, s1), _at(0, s1)]
    grounds.lay(p, slip, "concrete", kerb=True, seed=12)
    basin = _shipyard_basin()
    p.polygon(basin, WATER)
    near = _shipyard_along_u(QUAY, -WATER_DOWN)
    for a, b in zip(basin, [*basin[1:], basin[0]], strict=True):
        if max(abs(near[0] * x + near[1] * y - near[2]) for x, y in (a, b)) > 0.05:
            _bar(p, a, b, 0.5 * m, COPING)
    lo, hi = _shipyard_span(QUAY)
    for v0, v1 in ((lo, s0), (s1, hi)):
        face = [_at(QUAY, v0, 0), _at(QUAY, v1, 0), _at(QUAY, v1, -WATER_DOWN)]
        face.append(_at(QUAY, v0, -WATER_DOWN))
        for edge in _shipyard_edges():
            face = _shipyard_cut(face, *edge)
        p.polygon(face, shade(QUAY_STONE, 0.72))
        for u, z, wide, colour in (
            (QUAY, -0.45, 0.06, shade(QUAY_STONE, 0.55)),
            (QUAY, -0.9, 0.06, shade(QUAY_STONE, 0.55)),
            (QUAY - 0.25, 0.02, 0.5, COPING),
        ):
            a, b = _shipyard_span(u, z)
            _bar(p, _at(u, max(v0, a), z), _at(u, min(v1, b), z), wide * m, colour)
    for u, v, r in ((33.5, 5.0, 0.9), (22.0, 6.2, 0.7), (11.0, 28.0, 0.8)):
        x, y = _at(u, v)
        p.blob(x - r * 1.6 * m, y - r * 0.5 * m, x + r * 1.6 * m, y + r * 0.5 * m, (62, 60, 62))
    for u, v, r in ((26.0, 0.9, 1.1), (36.0, 18.6, 0.8)):
        x, y = _at(u, v)
        p.blob(
            x - r * 1.6 * m, y - r * 0.6 * m, x + r * 1.6 * m, y + r * 0.6 * m, shade(WATER, 0.95)
        )
        p.blob(x - r * 0.9 * m, y - r * 0.4 * m, x - r * 0.2 * m, y, shade(WATER, 1.35))
    p.polygon(
        [
            _at(QUAY, s0, 0),
            _at(lu, s0, -WATER_DOWN - 0.4),
            _at(lu, s1, -WATER_DOWN - 0.4),
            _at(QUAY, s1, 0),
        ],
        shade(CONCRETE, 0.86),
    )
    p.polygon(
        [_at(QUAY, s1, 0), _at(lu, s1, -WATER_DOWN), _at(QUAY, s1, -WATER_DOWN)],
        shade(QUAY_STONE, 0.95),
    )
    p.glaze(
        [
            _at(QUAY + 1.2, s0, -WATER_DOWN),
            _at(lu, s0, -WATER_DOWN),
            _at(lu, s1, -WATER_DOWN),
            _at(QUAY + 1.2, s1, -WATER_DOWN),
        ],
        WATER,
        0.75,
    )
    for v in (SLIP_V - 2.4, SLIP_V + 2.4):
        _bar(p, _at(0.6, v, 0.15), _at(QUAY, v, 0.15), 0.6 * m, shade(TIMBER, 0.85))
        _bar(
            p, _at(QUAY, v, 0.15), _at(lu - 0.5, v, -WATER_DOWN - 0.1), 0.6 * m, shade(TIMBER, 0.7)
        )
    for v, u0, u1 in ((5, 41, 43.5), (21, 40.5, 42), (31, 41.5, 44), (38, 40.5, 43)):
        _bar(
            p, _at(u0, v, -WATER_DOWN), _at(u1, v + 0.8, -WATER_DOWN), 0.12 * m, shade(WATER, 1.35)
        )


def _hut(p: Painter, u: float, v: float) -> None:
    """The foreman's hut: a small timber cabin of tarred boards under a felt roof with a door and
    a window facing the slip and a stovepipe."""
    m = METRE
    long, deep, high = 3.6, 2.6, 2.6
    wall, felt = (96, 92, 78), (54, 54, 58)
    lit, end = _hall(p, FRAME, (u, u + long, v, v + deep), 0, high, wall, None)
    for s in np.arange(0.25, long, 0.3):
        _rod(p, lit, (s, 0.05), (s, high - 0.05), 0.04, shade(wall, 0.8))
    for s in np.arange(0.25, deep, 0.3):
        _rod(p, end, (s, 0.05), (s, high - 0.05), 0.04, shade(wall, 0.8))
    _pane(p, lit, 0.4, 1.3, 0, 2.0, (70, 50, 40))
    _pane(p, lit, 1.9, 3.1, 1.0, 1.9, (224, 214, 160))
    _rod(p, lit, (2.5, 1.0), (2.5, 1.9), 0.06, (236, 232, 222))
    _ledge(p, lit, 1.8, 3.2, 1.0, 0.15, 0.08, (236, 232, 222))
    _pane(p, end, 0.8, 1.8, 1.0, 1.9, (224, 214, 160))
    top = [
        FRAME.at(u - 0.2, v - 0.25, high + 0.2),
        FRAME.at(u + long + 0.2, v - 0.25, high + 0.2),
        FRAME.at(u + long + 0.2, v + deep + 0.2, high + 0.55),
        FRAME.at(u - 0.2, v + deep + 0.2, high + 0.55),
    ]
    p.polygon([(x, y + 0.2 * m) for x, y in top[:2]] + top[1::-1], shade(felt, 0.7))
    p.polygon(top, felt, shade(felt, 0.6))
    sx, sy = FRAME.at(u + 2.8, v + 1.6, high + 0.45)
    _bar(p, (sx, sy), (sx, sy - 1.2 * m), 0.18 * m, (40, 40, 44))


def _launch(p: Painter, u: float, v0: float, v1: float) -> None:
    """The yard's motor launch moored in the basin, its bow towards the front: a dark blue hull,
    a varnished deck, a white cabin and a short mast."""
    m = METRE
    z = -WATER_DOWN
    hull, deck = (40, 62, 96), (176, 130, 80)
    steps = 10
    edge = []
    for k in range(steps + 1):
        t = k / steps
        half = (
            1.1 * (1 - max(0.0, (t - 0.55) / 0.45) ** 1.6)
            if t > 0.55
            else 1.1 - 0.15 * (0.55 - t) / 0.55
        )
        edge.append((v1 + (v0 - v1) * t, half))
    x, y = _at(u, (v0 + v1) / 2, z)
    p.blob(x - 2.6 * m, y - 1.2 * m, x + 2.6 * m, y + 1.6 * m, shade(WATER, 0.8), 160)
    inside = (u, (v0 + v1) / 2, z)
    for side in (-1, 1):
        for (va, ha), (vb, hb) in pairwise(edge):
            quad = [
                (u + side * ha, va, z + 0.8),
                (u + side * hb, vb, z + 0.8),
                (u + side * hb * 0.8, vb, z),
                (u + side * ha * 0.8, va, z),
            ]
            _facet(p, quad, hull, inside)
    stern = [
        (u - edge[0][1], v1, z + 0.8),
        (u + edge[0][1], v1, z + 0.8),
        (u + edge[0][1] * 0.8, v1, z),
        (u - edge[0][1] * 0.8, v1, z),
    ]
    _facet(p, stern, hull, inside)
    top = [(u - h, vv, z + 0.8) for vv, h in edge] + [(u + h, vv, z + 0.8) for vv, h in edge[::-1]]
    p.polygon([_at(*q) for q in top], deck, shade(deck, 0.6))
    _bar(
        p,
        _at(u - edge[0][1], v1, z + 0.85),
        _at(u - edge[5][1], edge[5][0], z + 0.85),
        0.12 * m,
        shade(hull, 1.8),
    )
    cab = v1 - 2.6
    _block(
        p,
        (u - 0.75, u + 0.75),
        (cab - 1.8, cab),
        (z + 0.8, z + 2.0),
        HOUSE_WHITE,
        shade(HOUSE_WHITE, 0.95),
    )
    _pane(p, Face(FRAME, u - 0.75, cab - 1.8, True), 0.2, 1.3, z + 1.3, z + 1.8, GLASS)
    _pane(p, Face(FRAME, u + 0.75, cab - 1.8, False), 0.3, 1.5, z + 1.3, z + 1.8, GLASS)
    _beam(p, (u, cab - 1.0, z + 2.0), (u, cab - 1.0, z + 3.6), 0.12, HOUSE_WHITE)


def _bollard(p: Painter, u: float, v: float) -> None:
    """A cast-iron bollard on the quay edge."""
    m = METRE
    x, y = _at(u, v)
    _turned(
        p,
        x,
        y,
        [(0, 0.32 * m), (0.55 * m, 0.26 * m), (0.7 * m, 0.38 * m)],
        BOLLARD,
        shade(BOLLARD, 1.4),
    )


def _shed(p: Painter) -> None:
    """The plating shed: a long steel-framed hall clad in grey corrugated sheet on a dark plinth,
    two great doors open on its lit side with welding flashing blue inside, a band of windows
    high along it, a long roof light down its roof and ventilators on its ridge."""
    m = METRE
    u0, u1, v0, v1 = SHED
    lit, end = _hall(p, FRAME, SHED, 0, SHED_HIGH, CLADDING)
    long = u1 - u0
    deep = v1 - v0
    for s in np.arange(0.5, long, 0.6):
        _rod(p, lit, (s, 1.2), (s, SHED_HIGH - 0.1), 0.06, shade(CLADDING, 0.86))
    for s in np.arange(0.5, deep, 0.6):
        _rod(p, end, (s, 1.2), (s, SHED_HIGH - 0.1), 0.06, shade(CLADDING, 0.86))
    for s in np.arange(0, long + 0.1, 5.6):
        _rod(p, lit, (s, 0), (s, SHED_HIGH), 0.35, shade(CLADDING, 0.72))
    _pane(p, lit, 0, long, 0, 1.2, shade(CLADDING, 0.62))
    _pane(p, end, 0, deep, 0, 1.2, shade(CLADDING, 0.62))
    _pane(p, lit, 0.2, long - 0.2, 7.0, 8.6, GLASS)
    for s in np.arange(1.0, long, 1.4):
        _rod(p, lit, (s, 7.0), (s, 8.6), 0.08, shade(GLASS, 1.6))
    for s0, s1 in ((4.0, 10.5), (16.5, 23.0)):
        _pane(p, lit, s0, s1, 0, 6.6, DOORWAY)
        _pane(p, lit, s1, s1 + (s1 - s0) * 0.5, 0, 6.6, shade(CLADDING, 0.8))
        _ledge(p, lit, s0 - 0.3, s1 + 0.3, 6.9, 0.3, 0.3, shade(CLADDING, 0.7))
        cx, cy = lit.at((s0 + s1) / 2 + 1, 1.4)
        p.soft([(cx - 2.2 * m, cy - 1.6 * m, cx + 2.2 * m, cy + 1.2 * m)], WELD, 0.5, 0.9)
        p.blob(cx - 0.25 * m, cy - 0.25 * m, cx + 0.25 * m, cy + 0.25 * m, (255, 255, 255))
    d0, d1 = deep * 0.22, deep * 0.62
    _pane(p, end, d0, d1, 0, 7.6, DOORWAY)
    cx, cy = end.at((d0 + d1) / 2, 1.2)
    p.soft([(cx - 1.8 * m, cy - 1.3 * m, cx + 1.8 * m, cy + 1.0 * m)], WELD, 0.35, 0.9)
    _pane(p, end, d1, d1 + (d1 - d0) * 0.45, 0, 7.6, shade(CLADDING, 0.86))
    for s in np.arange(d1 + 0.4, d1 + (d1 - d0) * 0.45, 0.6):
        _rod(p, end, (s, 0.2), (s, 7.5), 0.06, shade(CLADDING, 0.7))
    _ledge(p, end, d0 - 0.4, d1 + (d1 - d0) * 0.5, 7.9, 0.35, 0.35, shade(CLADDING, 0.66))
    _pane(p, end, deep * 0.78, deep * 0.86, 0, 2.2, DOORWAY)
    for s, z0, reach in ((0.15, 9.9, 2.6), (0.4, 9.9, 1.6), (0.9, 9.9, 2.2)):
        _rod(p, end, (deep * s, z0), (deep * s, z0 - reach), 0.12, shade(RUST, 0.95))
    for s, reach in ((0.07, 2.0), (0.33, 3.0), (0.61, 1.6), (0.86, 2.4)):
        _rod(
            p,
            lit,
            (long * s, SHED_HIGH - 0.1),
            (long * s, SHED_HIGH - reach),
            0.14,
            shade(RUST, 1.05),
        )
    top = (
        lit.at(0, SHED_HIGH),
        end.at(0, SHED_HIGH),
        end.at(deep, SHED_HIGH),
        FRAME.at(u0, v1, SHED_HIGH),
    )
    p.gable(top, SHED_RISE * m, SHED_ROOF, CLADDING)
    left, front, right, back = top
    rb = ((left[0] + back[0]) / 2, (left[1] + back[1]) / 2 - SHED_RISE * m)
    rf = ((front[0] + right[0]) / 2, (front[1] + right[1]) / 2 - SHED_RISE * m)

    def roof(t: float, up: float) -> Point:
        ex, ey = left[0] + (front[0] - left[0]) * t, left[1] + (front[1] - left[1]) * t
        rx, ry = rb[0] + (rf[0] - rb[0]) * t, rb[1] + (rf[1] - rb[1]) * t
        return ex + (rx - ex) * up, ey + (ry - ey) * up

    for up in np.arange(0.08, 1.0, 0.08):
        _bar(p, roof(0, up), roof(1, up), 0.06 * m, shade(SHED_ROOF, 0.82))
    p.polygon(
        [roof(0.03, 0.5), roof(0.97, 0.5), roof(0.97, 0.82), roof(0.03, 0.82)],
        GLAZING,
        shade(GLAZING, 0.6),
    )
    for t in np.arange(0.06, 0.97, 0.04):
        _bar(p, roof(t, 0.5), roof(t, 0.82), 0.07 * m, shade(GLAZING, 0.65))
    for t in (0.2, 0.45, 0.7):
        x, y = roof(t, 1.0)
        p.hall(
            x, y - 0.4 * m, 1.4 * m, 1.4 * m, 1.2 * m, shade(SHED_ROOF, 0.9), shade(SHED_ROOF, 1.25)
        )


def _plates(p: Painter, u: float, v: float, long: float, wide: float, high: float) -> None:
    """A stack of steel plates on timber bearers, rusting on top, their edges ruled."""
    for du in (0.6, long - 0.6):
        _block(
            p,
            (u + du - 0.2, u + du + 0.2),
            (v - 0.2, v + wide + 0.2),
            (0, 0.25),
            shade(TIMBER, 0.7),
        )
    _block(p, (u, u + long), (v, v + wide), (0.25, 0.25 + high), PLATE, shade(RUST, 1.05))
    lit = Face(FRAME, u, v, True)
    end = Face(FRAME, u + long, v, False)
    for z in np.arange(0.4, high + 0.2, 0.18):
        _rod(p, lit, (0, z), (long, z), 0.05, shade(PLATE, 0.75))
        _rod(p, end, (0, z), (wide, z), 0.05, shade(PLATE, 0.6))


def _sections(p: Painter, u: float, v: float, long: float, wide: float, high: float) -> None:
    """A prefabricated hull block in red lead waiting for the crane: a box of plating with its
    frames and stiffeners showing along its open top."""
    m = METRE
    _block(p, (u, u + long), (v, v + wide), (0, high), RED_LEAD, shade(RED_LEAD, 0.6))
    for k in range(1, round(long / 0.9)):
        uu = u + k * 0.9
        _bar(p, _at(uu, v, high), _at(uu, v + wide, high), 0.12 * m, shade(RED_LEAD, 1.1))
    for vv in np.arange(v + 1.0, v + wide, 1.0):
        _bar(p, _at(u, vv, high), _at(u + long, vv, high), 0.1 * m, shade(RED_LEAD, 0.95))
    lit = Face(FRAME, u, v, True)
    for s in np.arange(0.9, long, 0.9):
        _rod(p, lit, (s, 0), (s, high), 0.05, shade(RED_LEAD, 0.85))


def _lerp(a: Vec, b: Vec, t: float) -> Vec:
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _lattice(
    p: Painter, a: Vec, b: Vec, c: Vec, d: Vec, bays: int, colour: RGB, wide: float
) -> None:
    """The bracing of a lattice panel between the chords from `a` to `b` and from `d` to `c`: a
    strut across at every bay and a diagonal zigzagging through them."""
    for k in range(bays + 1):
        t = k / bays
        _beam(p, _lerp(a, b, t), _lerp(d, c, t), wide, colour)
    for k in range(bays):
        t0, t1 = k / bays, (k + 1) / bays
        if k % 2:
            _beam(p, _lerp(a, b, t0), _lerp(d, c, t1), wide * 0.8, colour)
        else:
            _beam(p, _lerp(d, c, t0), _lerp(a, b, t1), wide * 0.8, colour)


def _hammerhead_tower(p: Painter) -> None:
    """The hammerhead crane's square lattice tower of black steel on its concrete pedestal by
    the quay, braced on every face, and the slewing deck at its top."""
    u, v = HAMMER
    h, top = 1.6, HAMMER_HIGH
    _block(p, (u - 2.6, u + 2.6), (v - 2.6, v + 2.6), (0.0, 1.2), CONCRETE, shade(CONCRETE, 1.05))
    corners = {
        "back": (u - h, v + h),
        "left": (u - h, v - h),
        "right": (u + h, v + h),
        "front": (u + h, v - h),
    }
    bays = 8
    dark = shade(CRANE_BLACK, 0.8)
    for a, b in (("left", "back"), ("back", "right")):
        (ua, va), (ub, vb) = corners[a], corners[b]
        _lattice(p, (ua, va, 1.2), (ua, va, top), (ub, vb, top), (ub, vb, 1.2), bays, dark, 0.2)
    _beam(p, (*corners["back"], 1.2), (*corners["back"], top), 0.45, CRANE_BLACK)
    for a, b in (("left", "front"), ("front", "right")):
        (ua, va), (ub, vb) = corners[a], corners[b]
        _lattice(
            p, (ua, va, 1.2), (ua, va, top), (ub, vb, top), (ub, vb, 1.2), bays, CRANE_BLACK, 0.24
        )
    for name in ("left", "right", "front"):
        _beam(p, (*corners[name], 1.2), (*corners[name], top), 0.5, CRANE_BLACK)
    _block(
        p,
        (u - 2.2, u + 2.2),
        (v - 2.2, v + 2.2),
        (top, top + 0.9),
        CRANE_BLACK,
        shade(CRANE_BLACK, 1.5),
    )


def _hammerhead_jib(p: Painter) -> None:
    """The hammerhead crane's long lattice jib across the slip, its machinery house and
    counterweight at its back end, the driver's cab under it and the trolley out over the ship's
    stern."""
    u, v = HAMMER
    z0, z1 = HAMMER_HIGH + 0.9, HAMMER_HIGH + 3.6
    va, vb = v + HAMMER_JIB[0], v + HAMMER_JIB[1]
    w = 1.3
    bays = 12
    _block(
        p, (u - 1.2, u + 1.2), (vb - 4.0, vb - 0.4), (z0 - 2.6, z0), shade(CONCRETE, 0.85), CONCRETE
    )
    far, near = u - w, u + w
    dark = shade(CRANE_BLACK, 0.8)
    _lattice(p, (far, va, z0), (far, vb, z0), (far, vb, z1), (far, va, z1), bays, dark, 0.16)
    _beam(p, (far, va, z0), (far, vb, z0), 0.35, CRANE_BLACK)
    _beam(p, (far, va, z1), (far, vb, z1), 0.35, CRANE_BLACK)
    _lattice(
        p, (far, va, z1), (far, vb, z1), (near, vb, z1), (near, va, z1), bays, CRANE_BLACK, 0.16
    )
    _block(
        p,
        (u - 1.7, u + 1.7),
        (vb - 6.0, vb - 0.6),
        (z1, z1 + 2.6),
        shade(CRANE_BLACK, 1.25),
        shade(CRANE_BLACK, 1.9),
    )
    _pane(
        p,
        Face(FRAME, u + 1.7, vb - 6.0, False),
        0.8,
        2.2,
        z1 + 0.8,
        z1 + 1.8,
        shade(CRANE_BLACK, 0.6),
    )
    _lattice(
        p, (near, va, z0), (near, vb, z0), (near, vb, z1), (near, va, z1), bays, CRANE_BLACK, 0.18
    )
    _beam(p, (near, va, z0), (near, vb, z0), 0.4, CRANE_BLACK)
    _beam(p, (near, va, z1), (near, vb, z1), 0.4, CRANE_BLACK)
    _block(
        p,
        (u + 0.2, u + 2.0),
        (v - 4.6, v - 2.4),
        (z0 - 2.3, z0),
        HOUSE_WHITE,
        shade(HOUSE_WHITE, 0.9),
    )
    _pane(p, Face(FRAME, u + 0.2, v - 4.6, True), 0.3, 1.5, z0 - 1.8, z0 - 0.6, GLASS)
    _pane(p, Face(FRAME, u + 2.0, v - 4.6, False), 0.3, 1.8, z0 - 1.8, z0 - 0.6, GLASS)


def _hammerhead_hook(p: Painter) -> None:
    """The hammerhead crane's trolley on its jib and its hook let down over the ship's stern."""
    m = METRE
    u, v = HAMMER
    z0 = HAMMER_HIGH + 0.9
    tv = v + HAMMER_JIB[0] + 3.0
    _block(p, (u - 0.9, u + 0.9), (tv - 1.0, tv + 1.0), (z0 - 0.8, z0), shade(CRANE_BLACK, 1.3))
    hook = 17.5
    for dv in (-0.35, 0.35):
        _bar(p, _at(u, tv + dv, z0 - 0.8), _at(u, tv + dv * 0.5, hook + 0.9), 0.08 * m, CABLE)
    _block(p, (u - 0.45, u + 0.45), (tv - 0.45, tv + 0.45), (hook, hook + 0.9), CRANE)
    _bar(p, _at(u, tv, hook), _at(u, tv, hook - 0.7), 0.14 * m, CRANE_DARK)


def shipyard() -> Sprite:
    """A shipyard filling its cell, 44 by 43 m: a coaster 37 m long on a slipway, its hull in
    red-lead primer under the waterline and grey above with a black boot-top, its white deckhouse
    and funnel aft, its hold open, some bow plates still to hang and welders at work on the
    staging along its side, shored up on keel blocks over its bronze screw; a yellow Goliath crane
    straddling the slip and lowering a red-lead block onto it; a black hammerhead crane on the
    quay with its hook over the ship's stern; a long grey plating shed with welding flashing in
    its doors; stacks of steel plates, sawn planks and a hull block waiting round them, the
    foreman's hut; and a stone quay with bollards along the basin the slip runs into, the yard's
    launch moored in it."""
    p = Painter(72, 62, (36, 40))
    _ground(p)
    for v in RAILS:
        _rails(p, v)
    hull_outline = [
        _ship(x, s * _breadth(x), z)
        for x in _stations()
        for s in (-1, 1)
        for z in (_keel(x), _sheer(x) + 1.0)
    ]
    _cast(p, hull_outline, 0.3)
    u0, u1, v0, v1 = SHED
    _cast(p, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (0, SHED_HIGH)], 0.3)
    _shed(p)
    _plates(p, 12.0, 26.6, 6.0, 2.4, 0.9)
    _plates(p, 19.0, 26.5, 5.5, 2.6, 1.4)
    _plates(p, 26.0, 26.8, 5.0, 2.2, 0.6)
    _launch(p, 41.8, 27.5, 35.0)
    _hammerhead_tower(p)
    _hammerhead_jib(p)
    _goliath_leg(p, RAILS[1])
    _blocks(p)
    _hull(p)
    _bulwark(p, 1)
    _deck(p)
    _hold(p, 11.0, 25.0, 2.9)
    _superstructure(p)
    _forecastle(p)
    _mast(p, 27.5, 8.0)
    _bulwark(p, -1)
    _seams(p)
    _stern_gear(p)
    _draft_marks(p)
    _plating_gap(p, 28.0, 33.0, 2.6)
    _staging(p, 22.0, 34.8)
    _welding(p, ((24.5, 3.6), (31.0, 4.3)))
    _shores(p)
    _hammerhead_hook(p)
    _sections(p, 13.0, 2.2, 6.0, 2.9, 2.0)
    _plates(p, 20.5, 2.4, 5.5, 2.5, 1.1)
    _planks(p, *_at(30.0, 3.6), 5.5, 1.0)
    _hut(p, 34.0, 2.2)
    _goliath_leg(p, RAILS[0])
    _goliath_top(p)
    for v in (2.0, 21.0, 27.5, 34.5, 41.0):
        _bollard(p, QUAY - 0.7, v)
    return p.sprite()
