"""The machine works, small, big and mega, modelled in metres like the homes (parts.METRE): a
Victorian engineering works of blue engineering brick dressed in buff, under green slate with a
glazed lantern along its ridge, its riveted iron boiler stack held up by guy wires, and the
machines it makes going out of its doors in machine green and red lead.

What tells them apart from every other works is a finished machine at its true size on its way
out: a horizontal mill engine in machine green, the rim of its crimson flywheel turned bright.

The small one is an engineer's shop: one erecting shop with great doors in its gable and an office
leaning on its far end, its new engine going out of the doors on a low trolley behind two horses.
The big one is a works: a longer erecting shop, a timber pattern shop, a stock yard of steel and
copper with a new boiler in red lead, and a derrick crane setting the engine on a railway wagon.
The mega one is a great engineering works: a towering erecting hall with a glazed clerestory and
a great arched window in its gable, a grand office of stone with a clock in its pediment, two
iron stacks, a travelling gantry crane over the stock yard and a great mill engine going out of
the hall's doors on a railway wagon."""

import math
import random
from collections.abc import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _beam,
    _block,
    _clip,
    _clock,
    _cylinder,
    _dot,
    _face,
    _flat,
    _flat_on,
    _line3,
    _minus,
    _plus,
    _rails,
    _rod3,
    _straight,
    _tone,
    _towards,
    _turned3,
    _unit,
    _wheel,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _boarding,
    _brickwork,
    _caps,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import METRE, SCALE, _bar

type Vec = tuple[float, float, float]
type Local = Callable[[float, float, float], Vec]

M = METRE

MW_BRICK: RGB = (102, 106, 122)
MW_BRICK_DARK: RGB = (74, 76, 90)
MW_DRESSING: RGB = (224, 202, 152)
MW_ASHLAR: RGB = (214, 198, 162)
MW_SLATE: RGB = (86, 98, 96)
MW_LEAD: RGB = (112, 120, 128)
MW_ROOF_GLASS: RGB = (172, 202, 216)
MW_WINDOW: RGB = (52, 62, 80)
MW_SASH: RGB = (214, 210, 196)
MW_DOOR: RGB = (128, 60, 42)
MW_DARK: RGB = (34, 32, 36)
MW_GREEN: RGB = (60, 110, 72)
MW_CRIMSON: RGB = (158, 46, 44)
MW_RED_LEAD: RGB = (186, 76, 50)
MW_OXIDE: RGB = (118, 64, 48)
MW_IRON: RGB = (54, 54, 60)
MW_STEEL: RGB = (196, 200, 206)
MW_PLATE: RGB = (118, 124, 134)
MW_BRASS: RGB = (230, 188, 84)
MW_COPPER: RGB = (208, 122, 66)
MW_OAK: RGB = (128, 96, 66)
MW_PINE: RGB = (226, 198, 138)
MW_DEAL: RGB = (166, 134, 94)
MW_BOARDS: RGB = (226, 214, 184)
MW_TRIM: RGB = (60, 86, 70)
MW_SMOKE: RGB = (170, 168, 170)
MW_ROPE: RGB = (64, 62, 62)
MW_OVERALLS: RGB = (60, 82, 124)
MW_MOLESKIN: RGB = (122, 104, 82)
MW_SKIN: RGB = (226, 184, 152)
MW_SHADOW: RGB = (20, 18, 30)

# The line the foot of a whole-cell works stays inside, clear of the road and the railing along
# its cell's edges (scenery.FOOT_REACH of the way out to the edges of a cell 32 pixels wide at the
# map's scale), in units of the sprite about its anchor: half its width and how far its top
# corner stands above its middle.
MW_FOOT_HALF = 0.8 * 16 / SCALE
MW_FOOT_TOP = MW_FOOT_HALF * 0.577


def _mw_frame(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` and the frame of metres on it with `centre` (u, v) on its
    anchor."""
    p = Painter(width, height, anchor)
    cu, cv = centre
    return p, Frame(-(cu + cv) * M, -(cu - cv) * M / 2)


def _mw_shade(p: Painter, f: Frame, corners: list[tuple[float, float]], alpha: float) -> None:
    """A soft shadow over the ground inside `corners` (u, v), `alpha` deep, its edge blurred."""
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(p._at([f.at(u, v) for u, v in corners]), fill=round(255 * alpha))
    overlay = Image.new("RGBA", p.image.size, MW_SHADOW)
    overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(0.6 * M * p._k)))
    p.image.alpha_composite(overlay)


def _mw_smoke(p: Painter, f: Frame, top: Vec, size: float) -> None:
    """Coal smoke curling up and away to the right from the mouth of a stack at `top`."""
    x, y = f.at(*top)
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in (
            (0.1, -0.5, 0.5 * size),
            (0.6, -1.4, 0.75 * size),
            (1.4, -2.5, 0.95 * size),
            (2.5, -3.4, 1.05 * size),
        )
    ]
    p.soft(blobs, MW_SMOKE, 0.75, 0.25)
    p.soft(blobs[1:3], shade(MW_SMOKE, 1.3), 0.35, 0.3)


def _mw_ring(centre: Vec, e1: Vec, e2: Vec, r: float, t0: float, t1: float, n: int) -> list[Vec]:
    return [
        _plus(_plus(centre, e1, r * math.cos(t)), e2, r * math.sin(t))
        for t in np.linspace(t0, t1, n)
    ]


def _mw_disc(centre: Vec, e1: Vec, e2: Vec, r: float, steps: int = 24) -> list[Vec]:
    return _mw_ring(centre, e1, e2, r, 0, 2 * math.pi * (1 - 1 / steps), steps)


# Brick sheds with their ridge along the lit wall, between parapet gables.


def _mw_walls(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    wall: RGB,
    rng: random.Random,
) -> tuple[Face, Face]:
    """The lit side wall and the gable end of a shed from `u` to `v`, of brick over a plinth of
    darker brick, the gable rising `rise` over its eaves. Returns the lit wall and the gable."""
    (u0, u1), (v0, v1) = u, v
    lit, end = Face(f, u0, v0, True), Face(f, u1, v0, False)
    long, deep = u1 - u0, v1 - v0
    p.polygon([lit.at(0, 0), lit.at(long, 0), lit.at(long, high), lit.at(0, high)], wall)
    _brickwork(p, Wall(lit, long, high), 0.7, high, wall, rng)
    _pane(p, lit, 0, long, 0, 0.7, MW_BRICK_DARK)
    gable = [(0, 0), (deep, 0), (deep, high), (deep / 2, high + rise), (0, high)]
    p.polygon([end.at(s, z) for s, z in gable], end.tone(wall))
    _brickwork(p, Wall(end, deep, high, high + rise), 0.7, high + rise, wall, rng)
    _pane(p, end, 0, deep, 0, 0.7, MW_BRICK_DARK)
    for face, length in ((lit, long), (end, deep)):
        _ledge(p, face, 0, length, 0.72, 0.08, 0.1, MW_DRESSING)
    _ledge(p, lit, 0, long, high - 0.05, 0.18, 0.3, MW_DRESSING)
    return lit, end


def _mw_roof(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    rng: random.Random,
    part: str,
    eave: float = 0.45,
) -> Slope:
    """One slope of a shed's slate roof between parapet gables: the `back` one or the `front` one
    over the lit wall, its eave `eave` out from the wall."""
    (u0, u1), (v0, v1) = u, v
    k = rise / ((v1 - v0) / 2)
    deep = (v1 - v0) / 2 + eave
    ze = high - eave * k
    top = ((0.0, deep), (u1 - u0, deep))
    if part == "back":
        slope = Slope((u1, v1 + eave, ze), (-1, 0), (0, -1), k, u1 - u0, top)
        _roof_plane(p, f, slope, shade(MW_SLATE, 0.74), "slate", rng)
        return slope
    slope = Slope((u0, v0 - eave, ze), (1, 0), (0, 1), k, u1 - u0, top)
    _roof_plane(p, f, slope, shade(MW_SLATE, 1.04), "slate", rng)
    _caps(p, f, slope, shade(MW_SLATE, 0.9))
    return slope


def _mw_coping(
    p: Painter, f: Frame, u: float, v: tuple[float, float], high: float, rise: float
) -> None:
    """The buff stone coping of a parapet gable at `u`, standing a little proud of the roof, with
    a kneeler at each eave and a ball on the apex."""
    v0, v1 = v
    mid = (v0 + v1) / 2
    lift = 0.35
    line = [(u, v0 - 0.15, high + 0.05), (u, mid, high + rise + lift), (u, v1 + 0.15, high + 0.05)]
    _line3(p, f, line, 0.42, shade(MW_DRESSING, 0.8))
    _line3(p, f, [_plus(q, (0, 0, 1), 0.12) for q in line], 0.22, MW_DRESSING)
    for vv in (v1, v0):
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.35, u + 0.12),
            (-vv - 0.3, -vv + 0.3),
            (high - 0.4, high + 0.25),
            MW_DRESSING,
            shade(MW_DRESSING, 1.05),
            0.75,
        )
    _turned3(
        p,
        f,
        (u - 0.1, mid, high + rise + lift + 0.15),
        [(0.0, 0.16), (0.12, 0.26), (0.32, 0.26), (0.45, 0.12)],
        MW_DRESSING,
    )


def _mw_lantern(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    width: float,
    tall: float,
    rng: random.Random,
) -> None:
    """A glazed lantern along a shed's ridge from `u[0]` to `u[1]`, `width` across and its glass
    `tall` high: iron-framed lights down its lit side and across its end, under a low lead roof."""
    ua, ub = u
    v0, v1 = v
    mid = (v0 + v1) / 2
    k = rise / ((v1 - v0) / 2)
    half = width / 2
    foot = high + rise - half * k
    top = foot + tall
    lk, over = 0.3, 0.2
    span = half + over
    run = ub - ua + 2 * over
    eaves = ((0.0, span), (run, span))
    back = Slope((ub + over, mid + span, top - over * lk), (-1, 0), (0, -1), lk, run, eaves)
    _roof_plane(p, f, back, shade(MW_LEAD, 0.74), "seam", rng)
    end = Face(f, ub, mid - half, False)
    outline = [(0, foot), (0, top), (half, top + half * lk), (width, top), (width, foot)]
    outline.append((half, high + rise))
    p.polygon([end.at(s, z) for s, z in outline], end.tone(MW_IRON))
    inner = [(0.1, foot + 0.12), (0.1, top - 0.1), (width - 0.1, top - 0.1), (width - 0.1, foot)]
    inner.append((half, high + rise + 0.12))
    p.polygon([end.at(s, z) for s, z in inner], end.tone(MW_ROOF_GLASS, 0.92))
    for s in np.arange(0.5, width - 0.2, 0.5):
        low = high + rise - abs(s - half) * k
        _rod(p, end, (s, low), (s, top), 0.06, MW_IRON)
    lit = Face(f, ua, mid - half, True)
    _pane(p, lit, 0, ub - ua, foot, top, MW_IRON)
    _pane(p, lit, 0.1, ub - ua - 0.1, foot + 0.14, top - 0.1, MW_ROOF_GLASS)
    _pane(p, lit, 0.1, ub - ua - 0.1, foot + 0.14, foot + (top - foot) * 0.35, MW_ROOF_GLASS, k=0.9)
    for s in np.arange(0.0, ub - ua + 0.01, 0.55):
        _rod(p, lit, (s, foot), (s, top), 0.07, MW_IRON)
    _rod(
        p,
        lit,
        (0, foot + (top - foot) * 0.55),
        (ub - ua, foot + (top - foot) * 0.55),
        0.06,
        MW_IRON,
    )
    front = Slope((ua - over, mid - span, top - over * lk), (1, 0), (0, 1), lk, run, eaves)
    _roof_plane(p, f, front, shade(MW_LEAD, 1.04), "seam", rng)
    _caps(p, f, front, shade(MW_LEAD, 0.92))


def _mw_glazing(p: Painter, f: Frame, slope: Slope, b: tuple[float, float], inset: float) -> None:
    """A band of patent glazing let into a slate slope from `b[0]` to `b[1]` up it, in panes on
    iron bars, `inset` in from its ends."""
    b0, b1 = b
    a0, a1 = inset, slope.length - inset
    corners = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    p.polygon([f.spot(slope.spot(*c)) for c in corners], MW_IRON)
    inner = [
        (a0 + 0.08, b0 + 0.08),
        (a1 - 0.08, b0 + 0.08),
        (a1 - 0.08, b1 - 0.08),
        (a0 + 0.08, b1 - 0.08),
    ]
    p.polygon([f.spot(slope.spot(*c)) for c in inner], MW_ROOF_GLASS)
    for a in np.arange(a0, a1, 0.62):
        _line3(p, f, [slope.spot(a, b0), slope.spot(a, b1)], 0.06, shade(MW_IRON, 1.2))
    _line3(
        p,
        f,
        [slope.spot(a0 + 0.1, b1 - 0.12), slope.spot(a1 - 0.1, b1 - 0.12)],
        0.06,
        shade(MW_ROOF_GLASS, 1.15),
    )


def _mw_pilasters(
    p: Painter, f: Frame, lit: Face, stations: list[float], high: float, wall: RGB
) -> None:
    """Brick pilasters standing out of a lit wall at each of `stations` along it, capped in buff."""
    for s in stations:
        u, v = lit.ground(s)
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.32, u + 0.32),
            (-v, -v + 0.22),
            (0.7, high - 0.3),
            shade(wall, 1.04),
            None,
            0.82,
        )
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.4, u + 0.4),
            (-v, -v + 0.3),
            (high - 0.55, high - 0.3),
            MW_DRESSING,
            shade(MW_DRESSING, 1.06),
            0.8,
        )


def _mw_window(
    p: Painter, face: Face, s: float, wide: float, sill: float, spring: float, panes: float = 0.5
) -> None:
    """A tall round-headed iron window centred `s` along a wall: a buff brick arch and sill, many
    small panes between white glazing bars."""
    half = wide / 2
    surround = _arched(s - half - 0.2, s + half + 0.2, sill - 0.05, spring, half + 0.2)
    _flat_on(p, face, surround, MW_DRESSING)
    _flat_on(p, face, _arched(s - half, s + half, sill, spring, half), MW_WINDOW)
    for z in np.arange(sill + panes, spring + half * 0.6, panes):
        reach = half if z <= spring else math.sqrt(max(0.0, half**2 - (z - spring) ** 2))
        _rod(p, face, (s - reach, z), (s + reach, z), 0.05, MW_SASH)
    for ds in (-half / 3, half / 3):
        top = spring + math.sqrt(max(0.0, half**2 - ds**2))
        _rod(p, face, (s + ds, sill), (s + ds, top), 0.05, MW_SASH)
    _ledge(p, face, s - half - 0.25, s + half + 0.25, sill, 0.12, 0.14, MW_DRESSING)


def _mw_bulls_eye(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """A round window `r` across in a buff ring, crossed by iron bars."""
    turns = np.linspace(0, 2 * math.pi, 21)[:-1]
    ring = [(s + (r + 0.22) * math.cos(t), z + (r + 0.22) * math.sin(t)) for t in turns]
    _flat_on(p, face, ring, MW_DRESSING)
    _flat_on(p, face, [(s + r * math.cos(t), z + r * math.sin(t)) for t in turns], MW_WINDOW)
    _rod(p, face, (s - r, z), (s + r, z), 0.06, MW_SASH)
    _rod(p, face, (s, z - r), (s, z + r), 0.06, MW_SASH)


def _mw_great_door(
    p: Painter, face: Face, s: float, wide: float, tall: float, inside: Callable[[], None] | None
) -> None:
    """A great doorway centred `s` along a wall, `wide` and `tall`, under a buff arch, its two
    boarded leaves of oxide red folded back against the wall, `inside` drawn in its gloom."""
    half = wide / 2
    arch = half * 0.35
    _flat_on(p, face, _arched(s - half - 0.3, s + half + 0.3, 0, tall, arch + 0.3), MW_DRESSING)
    _flat_on(p, face, _arched(s - half, s + half, 0, tall, arch), MW_DARK)
    if inside is not None:
        inside()
    for side in (-1, 1):
        a0, a1 = s + side * (half + 0.35), s + side * (half + 0.35 + half * 0.92)
        lo, hi = min(a0, a1), max(a0, a1)
        _pane(p, face, lo, hi, 0.02, tall - 0.15, MW_DOOR, o=0.06)
        for ss in np.linspace(lo, hi, 6)[1:-1]:
            _rod(p, face, (ss, 0.05), (ss, tall - 0.2), 0.04, shade(MW_DOOR, 0.72), 0.07)
        for z in (0.6, tall / 2, tall - 0.7):
            _rod(p, face, (lo, z), (hi, z), 0.1, shade(MW_DOOR, 0.82), 0.08)
        edge = s + side * (half + 0.05)
        _rod(p, face, (edge, 0), (edge, tall), 0.1, MW_IRON, 0.02)


def _mw_gloom(
    p: Painter, face: Face, s: float, wide: float, things: list[tuple[float, float, float, RGB]]
) -> None:
    """Shapes half seen in the gloom of a doorway: for each (s, z0, z1, colour) a dim upright
    patch, as of a machine being erected inside."""
    for ds, z0, z1, colour in things:
        _pane(p, face, s + ds - wide / 2, s + ds + wide / 2, z0, z1, shade(colour, 0.5), o=-0.02)


def _mw_erecting_shop(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    rng: random.Random,
    bays: int,
    door: tuple[float, float],
    lantern: tuple[float, float],
    tiers: tuple[tuple[float, float], ...],
    gable: Callable[[Face], None],
    inside: Callable[[Face, float], None] | None = None,
) -> None:
    """An erecting shop of blue engineering brick between parapet gables: tall round-headed
    windows in each of `tiers` (sill, spring) between brick pilasters along its lit side, a great
    door `door` (wide, tall) in its gable with `gable` dressing the wall over it, a green slate
    roof with a band of patent glazing and a glazed lantern `lantern` (wide, tall) on its ridge."""
    (u0, u1), (v0, v1) = u, v
    long, deep = u1 - u0, v1 - v0
    _mw_roof(p, f, u, v, high, rise, rng, "back")
    lit, end = _mw_walls(p, f, u, v, high, rise, MW_BRICK, rng)
    step = long / bays
    for sill, spring in tiers:
        for k in range(bays):
            _mw_window(p, lit, (k + 0.5) * step, min(2.0, step * 0.42), sill, spring)
    for sill, _ in tiers[1:]:
        _ledge(p, lit, 0, long, sill - 0.35, 0.1, 0.18, MW_DRESSING)
    _mw_pilasters(p, f, lit, [k * step for k in range(1, bays)], high, MW_BRICK)

    def gloom() -> None:
        if inside is not None:
            inside(end, deep / 2)

    _mw_great_door(p, end, deep / 2, door[0], door[1], gloom)
    gable(end)
    front = _mw_roof(p, f, u, v, high, rise, rng, "front")
    reach = (v1 - v0) / 2 + 0.45
    _mw_glazing(p, f, front, (reach * 0.18, reach * 0.62), 1.2)
    _mw_lantern(p, f, (u0 + 2.0, u1 - 2.0), v, high, rise, lantern[0], lantern[1], rng)
    for uu in (u0, u1):
        _mw_coping(p, f, uu, v, high, rise)


# Timber sheds with their ridge running back, their gable to the front.


def _mw_timber_shop(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    rng: random.Random,
) -> None:
    """The pattern shop: two storeys of cream weatherboard on a brick plinth under a slate roof
    whose ridge runs back, its gable to the front with a door and a loading door on the upper
    floor under a hooded hoist, and rows of windows down its side, for the light the pattern
    makers carve by."""
    (u0, u1), (v0, v1) = u, v
    wide, deep = u1 - u0, v1 - v0
    k = rise / (wide / 2)
    eave, verge = 0.4, 0.35
    ze = high - eave * k
    reach = wide / 2 + eave
    run = deep + 2 * verge
    top = ((0.0, reach), (run, reach))
    left = Slope((u0 - eave, v1 + verge, ze), (0, -1), (1, 0), k, run, top)
    right = Slope((u1 + eave, v0 - verge, ze), (0, 1), (-1, 0), k, run, top)
    _roof_plane(p, f, left, shade(MW_SLATE, 1.06), "slate", rng)
    front, side = Face(f, u0, v0, True), Face(f, u1, v0, False)
    outline = [(0, 0), (wide, 0), (wide, high), (wide / 2, high + rise), (0, high)]
    p.polygon([front.at(s, z) for s, z in outline], MW_BOARDS)
    _boarding(p, Wall(front, wide, high, high + rise), 0.6, high + rise, MW_BOARDS, rng)
    p.polygon(
        [side.at(0, 0), side.at(deep, 0), side.at(deep, high), side.at(0, high)],
        side.tone(MW_BOARDS),
    )
    _boarding(p, Wall(side, deep, high), 0.6, high, MW_BOARDS, rng)
    for face, length in ((front, wide), (side, deep)):
        _pane(p, face, 0, length, 0, 0.6, MW_BRICK_DARK)
        _rod(p, face, (0, high / 2), (length, high / 2), 0.12, shade(MW_BOARDS, 0.7))
        for s in (0.06, length - 0.06):
            _rod(p, face, (s, 0.6), (s, high), 0.14, MW_TRIM)
    for s in np.arange(1.1, deep - 0.6, 1.55):
        for sill in (1.2, high / 2 + 0.8):
            _pane(p, side, s - 0.5, s + 0.5, sill, sill + 1.5, MW_TRIM)
            _pane(p, side, s - 0.4, s + 0.4, sill + 0.08, sill + 1.42, MW_WINDOW)
            _rod(p, side, (s, sill + 0.08), (s, sill + 1.42), 0.05, MW_SASH)
            _rod(p, side, (s - 0.4, sill + 0.75), (s + 0.4, sill + 0.75), 0.05, MW_SASH)
    mid = wide / 2
    _pane(p, front, mid - 0.75, mid + 0.75, 0.05, 2.4, MW_TRIM)
    _pane(p, front, mid - 0.65, mid + 0.65, 0.05, 2.3, shade(MW_TRIM, 0.8))
    _rod(p, front, (mid, 0.05), (mid, 2.3), 0.05, shade(MW_TRIM, 0.6))
    for s in (mid - 2.4, mid + 2.4):
        _pane(p, front, s - 0.55, s + 0.55, 1.2, 2.7, MW_TRIM)
        _pane(p, front, s - 0.45, s + 0.45, 1.28, 2.62, MW_WINDOW)
    loft = high / 2 + 0.6
    _pane(p, front, mid - 0.8, mid + 0.8, loft, loft + 2.0, MW_TRIM)
    _pane(p, front, mid - 0.7, mid + 0.7, loft, loft + 1.9, MW_DARK)
    _pane(p, front, mid - 0.7, mid - 0.05, loft + 0.05, loft + 1.85, shade(MW_TRIM, 0.9), o=-0.02)
    hood = high + rise - 1.1
    at = _straight(0, 0)
    _block(
        p,
        f,
        at,
        (u0 + mid - 0.5, u0 + mid + 0.5),
        (-v0, -v0 + 1.1),
        (hood - 0.7, hood),
        MW_BOARDS,
        None,
        0.72,
    )
    _mw_hood(p, f, (u0 + mid - 0.6, u0 + mid + 0.6), v0 - 1.15, v0, hood, 0.55)
    _rod3(p, f, (u0 + mid, v0 - 0.95, hood - 0.7), (u0 + mid, v0 - 0.95, loft + 0.6), 0.04, MW_ROPE)
    _block(
        p,
        f,
        at,
        (u0 + mid - 0.25, u0 + mid + 0.25),
        (-v0 + 0.75, -v0 + 1.05),
        (loft + 0.2, loft + 0.6),
        MW_PINE,
        None,
        0.7,
    )
    _roof_plane(p, f, right, shade(MW_SLATE, 0.9), "slate", rng)
    _caps(p, f, right, shade(MW_SLATE, 0.92))
    rake = [
        (u0 - eave, v0 - verge, ze),
        (u0 + mid, v0 - verge, high + rise),
        (u1 + eave, v0 - verge, ze),
    ]
    _line3(p, f, rake, 0.3, shade(MW_BOARDS, 1.04))
    _line3(p, f, [_plus(q, (0, 0, 1), -0.2) for q in rake], 0.08, shade(MW_BOARDS, 0.7))


def _mw_hood(
    p: Painter, f: Frame, u: tuple[float, float], v0: float, v1: float, z: float, rise: float
) -> None:
    """A little slate hood running back from `v0` to `v1` over (u, z), its ridge `rise` up."""
    ua, ub = u
    mid = (ua + ub) / 2
    _flat(
        p,
        f,
        [(ua, v0, z), (mid, v0, z + rise), (mid, v1, z + rise), (ua, v1, z)],
        shade(MW_SLATE, 1.08),
    )
    _flat(
        p,
        f,
        [(mid, v0, z + rise), (ub, v0, z), (ub, v1, z), (mid, v1, z + rise)],
        shade(MW_SLATE, 0.86),
    )
    _line3(p, f, [(ua, v0, z), (mid, v0, z + rise), (ub, v0, z)], 0.12, MW_BOARDS)


# The things a works makes and keeps.


def _mw_flywheel(
    p: Painter,
    f: Frame,
    centre: Vec,
    ea: Vec,
    axis: Vec,
    r: float,
    paint: RGB,
    wide: float = 0.32,
    spokes: int = 6,
) -> None:
    """A flywheel `r` round turning on `axis` (pointing out of its face towards the viewer), its
    face in the plane of `ea` and the upright: a rim turned bright, a painted web of curved spokes
    and a boss on the shaft."""
    ez = (0.0, 0.0, 1.0)
    back = _plus(centre, axis, -wide)
    n = 32
    ts = np.linspace(0, 2 * math.pi, n + 1)

    def ring(c: Vec, rr: float) -> list[Vec]:
        return [_plus(_plus(c, ea, rr * math.cos(t)), ez, rr * math.sin(t)) for t in ts]

    def way(t: float, k: float = 1.0) -> Vec:
        return _plus(_plus((0.0, 0.0, 0.0), ea, k * math.cos(t)), ez, k * math.sin(t))

    side = _tone(axis)
    ob, of_ = ring(back, r), ring(centre, r)
    ib, if_ = ring(back, r * 0.8), ring(centre, r * 0.8)
    for k in range(n):
        _flat(p, f, [ob[k], ob[k + 1], ib[k + 1], ib[k]], shade(paint, side * 0.45))
    for k in range(n):
        inward = way((ts[k] + ts[k + 1]) / 2, -1.0)
        if _dot(inward, _towards()) > 0:
            _flat(p, f, [ib[k], ib[k + 1], if_[k + 1], if_[k]], shade(paint, _tone(inward) * 0.7))
    hub = _plus(centre, axis, -wide * 0.4)
    for k in range(spokes):
        t = 2 * math.pi * k / spokes + 0.35
        e_out, e_side = way(t), way(t + math.pi / 2)
        root, tip = _plus(hub, e_out, r * 0.18), _plus(hub, e_out, r * 0.82)
        bend = _plus(_plus(hub, e_out, r * 0.5), e_side, r * 0.05)
        for a, b, w0, w1 in ((root, bend, 0.13, 0.1), (bend, tip, 0.1, 0.075)):
            quad = [
                _plus(a, e_side, -w0 * r),
                _plus(b, e_side, -w1 * r),
                _plus(b, e_side, w1 * r),
                _plus(a, e_side, w0 * r),
            ]
            _flat(p, f, quad, shade(paint, side))
            edge = [_plus(a, e_side, w0 * r), _plus(b, e_side, w1 * r)]
            _line3(p, f, edge, 0.03, shade(paint, side * 0.62))
    for k in range(n):
        out = way((ts[k] + ts[k + 1]) / 2)
        if _dot(out, _towards()) > 0:
            _flat(p, f, [ob[k], ob[k + 1], of_[k + 1], of_[k]], shade(MW_STEEL, _tone(out)))
    for k in range(n):
        _flat(p, f, [of_[k], of_[k + 1], if_[k + 1], if_[k]], shade(paint, side))
    _line3(p, f, of_, 0.05, shade(MW_STEEL, 1.1))
    _line3(p, f, if_, 0.04, shade(paint, side * 0.6))
    _flat(p, f, _mw_disc(hub, ea, ez, r * 0.22, 16), shade(paint, side * 0.9))
    _flat(p, f, _mw_disc(_plus(centre, axis, 0.06), ea, ez, r * 0.12, 12), shade(MW_STEEL, side))
    _flat(p, f, _mw_disc(_plus(centre, axis, 0.08), ea, ez, r * 0.05, 8), shade(MW_IRON, side))


def _mw_engine(p: Painter, f: Frame, at: Local, r: float, wheel: RGB = MW_CRIMSON) -> None:
    """A horizontal mill engine standing on local metres `at`, its cylinder towards `a` at 0 and
    its crank 4 m along, in machine green: a girder bed, a cylinder banded in brass with its
    valve chest, a brass governor, bright guide bars and connecting rod, and a flywheel `r` round
    painted `wheel` on the near side of the bed with its rim turned bright."""
    paint = MW_GREEN
    axle = r + 0.12
    ea = _unit(_minus(at(1, 0, 0), at(0, 0, 0)))
    es = _unit(_minus(at(0, 1, 0), at(0, 0, 0)))
    lit = shade(paint, 1.12)
    _block(p, f, at, (0.3, 4.6), (-0.32, 0.32), (0.0, axle - 0.55), paint, lit, 0.72)
    _block(p, f, at, (-0.1, 1.7), (-0.5, 0.5), (0.0, axle - 0.5), paint, lit, 0.72)
    _cylinder(
        p, f, at(-0.2, 0, axle), at(1.8, 0, axle), 0.52, paint, cap=MW_STEEL, steps=18, gloss=0.2
    )
    for a in (0.0, 0.9, 1.6):
        ring = _mw_ring(
            at(a, 0, axle), es, (0, 0, 1), 0.535, math.radians(-30), math.radians(200), 10
        )
        _line3(p, f, ring, 0.07, MW_BRASS)
    _block(p, f, at, (0.3, 1.4), (0.35, 0.7), (axle - 0.5, axle + 0.35), paint, lit, 0.72)
    for z in (axle + 0.16, axle - 0.16):
        _rod3(p, f, at(1.8, 0.05, z), at(3.3, 0.05, z), 0.07, MW_STEEL)
    _block(p, f, at, (2.4, 2.75), (-0.18, 0.18), (axle - 0.15, axle + 0.15), MW_STEEL, None, 0.7)
    _rod3(p, f, at(2.0, 0, axle + 0.3), at(2.0, 0, axle + 1.25), 0.06, MW_BRASS)
    for da in (-0.25, 0.25):
        _rod3(p, f, at(2.0, 0, axle + 1.15), at(2.0 + da, 0, axle + 0.8), 0.04, MW_BRASS)
        _flat(p, f, _mw_disc(at(2.0 + da, 0.02, axle + 0.78), ea, (0, 0, 1), 0.13, 10), MW_BRASS)
    _block(p, f, at, (3.6, 4.4), (-0.42, 0.42), (axle - 0.6, axle - 0.1), paint, lit, 0.72)
    _rod3(p, f, at(4.0, -0.4, axle), at(4.0, 0.55, axle), 0.2, MW_STEEL)
    _rod3(p, f, at(2.6, 0.12, axle), at(3.75, 0.3, axle + 0.38), 0.12, MW_STEEL)
    _mw_flywheel(p, f, at(4.0, 0.55 + 0.32, axle), ea, es, r, wheel)


def _mw_boiler(p: Painter, f: Frame, at: Local, a: tuple[float, float], z: float, r: float) -> None:
    """A Lancashire boiler in red lead lying along local metres `at` from `a[0]` to `a[1]`, its
    axis `z` up: riveted seams round it, a manhole and a valve seating on top, and on its near
    end the two dark mouths of its flues."""
    a0, a1 = a
    _cylinder(
        p,
        f,
        at(a0, 0, z),
        at(a1, 0, z),
        r,
        MW_RED_LEAD,
        cap=shade(MW_RED_LEAD, 0.92),
        steps=22,
        gloss=0.12,
    )
    es = _unit(_minus(at(0, 1, 0), at(0, 0, 0)))
    for aa in np.arange(a0 + 0.9, a1 - 0.3, 1.3):
        ring = _mw_ring(
            at(aa, 0, z), es, (0, 0, 1), r + 0.01, math.radians(-40), math.radians(185), 12
        )
        _line3(p, f, ring, 0.05, shade(MW_RED_LEAD, 0.72))
    _block(
        p,
        f,
        at,
        (a0 + 1.4, a0 + 2.1),
        (-0.3, 0.3),
        (z + r - 0.1, z + r + 0.18),
        MW_RED_LEAD,
        shade(MW_RED_LEAD, 1.1),
        0.7,
    )
    _turned3(
        p,
        f,
        at(a1 - 1.6, 0, z + r - 0.05),
        [(0.0, 0.26), (0.3, 0.22), (0.38, 0.3), (0.45, 0.3)],
        MW_RED_LEAD,
    )
    end = at(a1 + 0.01, 0, z)
    ea = _unit(_minus(at(1, 0, 0), at(0, 0, 0)))
    if _dot(ea, _towards()) > 0:
        for side in (-0.42, 0.42):
            _flat(p, f, _mw_disc(_plus(end, es, side * r), es, (0, 0, 1), 0.36 * r, 14), MW_DARK)
        _flat(
            p,
            f,
            _mw_disc(_plus(end, (0, 0, 1), 0.62 * r), es, (0, 0, 1), 0.14 * r, 10),
            shade(MW_RED_LEAD, 0.7),
        )


def _mw_trolley(p: Painter, f: Frame, at: Local, long: float, load: Callable[[], None]) -> None:
    """A low trolley of oak on four small iron wheels along local metres `at`, `long` long, its
    pole forward, with `load` on its deck."""
    deck = 0.75
    for a in (0.8, long - 0.8):
        _lux_wheel(p, f, at, a - 0.42, -0.85, 0.42, MW_IRON)
    _block(p, f, at, (0.0, long), (-0.95, 0.95), (0.42, deck), MW_OAK, shade(MW_OAK, 1.12), 0.7)
    for a in np.arange(0.4, long, 0.55):
        _rod3(p, f, at(a, -0.95, deck + 0.01), at(a, 0.95, deck + 0.01), 0.03, shade(MW_OAK, 0.8))
    _rod3(p, f, at(0.0, 0.96, 0.5), at(long, 0.96, 0.5), 0.08, MW_IRON)
    _rod3(p, f, at(long, 0, 0.6), at(long + 2.4, 0, 0.9), 0.12, MW_OAK)
    for a in (0.8, long - 0.8):
        _lux_wheel(p, f, at, a - 0.42, 0.85, 0.42, MW_IRON)
    load()


def _mw_wagon(p: Painter, f: Frame, at: Local, long: float, load: Callable[[], None]) -> None:
    """A trolley wagon of the railway along local metres `at`, `long` long, on two pairs of wheels
    under a raised platform at each end and its deck dropped low between them for a heavy load:
    oxide brown with black ironwork, its buffers on the near end, `load` in its well."""
    ends = (1.3, long - 1.3)
    for a in ends:
        _wheel(p, f, at, a, -0.76, 0.46, MW_IRON, 8)
    _block(p, f, at, (2.4, long - 2.4), (-1.25, -1.1), (0.3, 1.0), MW_IRON, None, 0.7)
    for a0, a1 in ((0.0, 2.6), (long - 2.6, long)):
        _block(p, f, at, (a0 + 0.3, a1 - 0.3), (-0.9, 0.9), (0.55, 0.95), MW_IRON, None, 0.7)
        _block(p, f, at, (a0, a1), (-1.3, 1.3), (0.95, 1.2), MW_OXIDE, shade(MW_OXIDE, 1.15), 0.7)
        for a in np.arange(a0 + 0.3, a1, 0.45):
            _rod3(p, f, at(a, -1.3, 1.21), at(a, 1.3, 1.21), 0.03, shade(MW_OXIDE, 0.8))
    _block(
        p, f, at, (2.4, long - 2.4), (-1.1, 1.1), (0.35, 0.55), MW_OXIDE, shade(MW_OXIDE, 1.12), 0.7
    )
    load()
    _block(
        p, f, at, (2.4, long - 2.4), (1.1, 1.25), (0.3, 1.0), MW_OXIDE, shade(MW_OXIDE, 1.1), 0.7
    )
    for k in range(1, 6):
        a = 2.4 + (long - 4.8) * k / 6
        _rod3(p, f, at(a, 1.26, 0.32), at(a, 1.26, 0.98), 0.08, shade(MW_OXIDE, 0.7))
    for a in ends:
        _wheel(p, f, at, a, 0.76, 0.46, MW_IRON, 8)
        _block(p, f, at, (a - 0.5, a + 0.5), (0.85, 0.95), (0.62, 0.98), MW_IRON, None, 0.7)
    for s in (-0.8, 0.8):
        _cylinder(
            p, f, at(long, s, 1.07), at(long + 0.45, s, 1.07), 0.17, MW_IRON, cap=MW_STEEL, steps=10
        )


def _mw_fitter(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    legs: RGB,
    pose: str = "stand",
    facing: int = 1,
) -> None:
    """A fitter 1.75 m tall standing at (u, v) in a jacket of `coat` and trousers of `legs` under
    a flat cap: standing, or with an arm raised to point the way if `pose` is "point", or with
    both hands up to a load if "reach"."""
    x, y = f.at(u, v)
    h = 1.75 * M
    w = 0.2 * M
    p.blob(x - 0.3 * M, y - 0.1 * M, x + 0.4 * M, y + 0.12 * M, shade(MW_SHADOW, 2.2))
    for d, k in ((-0.09, 0.85), (0.09, 0.7)):
        leg = [
            (x + d * M - w * 0.42, y),
            (x + d * M + w * 0.42, y),
            (x + d * M + w * 0.42, y - 0.84 * M),
            (x + d * M - w * 0.42, y - 0.84 * M),
        ]
        p.polygon(leg, shade(legs, k))
    body = [
        (x - 0.24 * M, y - 0.8 * M),
        (x + 0.24 * M, y - 0.8 * M),
        (x + 0.21 * M, y - 1.45 * M),
        (x - 0.21 * M, y - 1.45 * M),
    ]
    p.polygon(body, coat)
    p.polygon(
        [(x + 0.04 * M, y - 0.8 * M), body[1], body[2], (x + 0.04 * M, y - 1.45 * M)],
        shade(coat, 0.76),
    )
    shoulder = (x + facing * 0.18 * M, y - 1.38 * M)
    if pose == "point":
        hands = [(x + facing * 0.62 * M, y - 1.66 * M)]
    elif pose == "reach":
        hands = [(x + facing * 0.45 * M, y - 1.9 * M), (x + facing * 0.2 * M, y - 1.95 * M)]
    else:
        hands = [(x + facing * 0.3 * M, y - 0.9 * M)]
    for hand in hands:
        _bar(p, shoulder, hand, 0.12 * M, shade(coat, 0.9))
    if pose != "reach":
        _bar(
            p,
            (x - facing * 0.2 * M, y - 1.38 * M),
            (x - facing * 0.24 * M, y - 0.88 * M),
            0.12 * M,
            shade(coat, 0.82),
        )
    p.blob(x - 0.12 * M, y - h, x + 0.12 * M, y - 1.43 * M, MW_SKIN)
    p.blob(x - 0.15 * M, y - h - 0.05 * M, x + 0.16 * M, y - h + 0.12 * M, (58, 56, 60))
    peak = [
        (x - 0.02 * M, y - h + 0.06 * M),
        (x + facing * 0.24 * M, y - h + 0.1 * M),
        (x, y - h + 0.14 * M),
    ]
    p.polygon(peak, (48, 46, 50))


def _mw_plates(p: Painter, f: Frame, u: float, v: float, count: int, long: float = 2.6) -> None:
    """A stack of steel plates on timber bearers at (u, v), each a shade apart, rust at their
    edges."""
    at = _straight(0, 0)
    for du in (0.4, long - 0.4):
        _block(
            p,
            f,
            at,
            (u + du - 0.15, u + du + 0.15),
            (-v - 0.8, -v + 0.8),
            (0, 0.15),
            MW_OAK,
            None,
            0.7,
        )
    z = 0.15
    for k in range(count):
        tint = shade(MW_PLATE, 0.94 + 0.12 * ((k * 7) % 3) / 2)
        off = 0.06 * ((k * 5) % 3 - 1)
        _block(
            p,
            f,
            at,
            (u + off, u + long + off),
            (-v - 0.75, -v + 0.75),
            (z, z + 0.08),
            tint,
            shade(tint, 1.12),
            0.6,
        )
        z += 0.08
    _rod3(p, f, (u, v - 0.76, z - 0.04), (u + long, v - 0.76, z - 0.04), 0.03, (150, 96, 62))


def _mw_bars(p: Painter, f: Frame, u: float, v: float, long: float, copper: bool) -> None:
    """A rack of round bars on timber trestles at (u, v), `long` long: steel, or copper tubes
    catching the light if `copper`."""
    for du in (0.5, long - 0.5):
        for dv in (-0.5, 0.5):
            _rod3(p, f, (u + du, v + dv, 0), (u + du, v + dv * 0.6, 0.85), 0.1, MW_OAK)
        _rod3(p, f, (u + du, v - 0.6, 0.85), (u + du, v + 0.6, 0.85), 0.12, shade(MW_OAK, 1.1))
    colour = MW_COPPER if copper else MW_PLATE
    for row, z in enumerate((0.95, 1.08, 1.21)):
        for k in range(4 - row):
            vv = v + 0.4 - 0.2 * k - 0.1 * row
            _rod3(p, f, (u, vv, z), (u + long, vv, z), 0.13, shade(colour, 0.8))
            _rod3(
                p,
                f,
                (u, vv - 0.02, z + 0.04),
                (u + long, vv - 0.02, z + 0.04),
                0.05,
                shade(colour, 1.3),
            )


def _mw_ingots(p: Painter, f: Frame, u: float, v: float, rows: tuple[int, ...]) -> None:
    """Copper ingots piled crosswise at (u, v), bright on top."""
    at = _straight(0, 0)
    z = 0.0
    lit = shade(MW_COPPER, 1.25)
    for layer, count in enumerate(rows):
        for k in range(count):
            if layer % 2 == 0:
                du = 0.36 * k
                _block(
                    p,
                    f,
                    at,
                    (u + du, u + du + 0.3),
                    (-v - 0.5, -v + 0.5),
                    (z, z + 0.16),
                    MW_COPPER,
                    lit,
                    0.7,
                )
            else:
                dv = 0.45 - 0.33 * k
                _block(
                    p,
                    f,
                    at,
                    (u - 0.05, u + 0.36 * rows[0] - 0.1),
                    (-v - dv - 0.14, -v - dv + 0.14),
                    (z, z + 0.16),
                    MW_COPPER,
                    lit,
                    0.7,
                )
        z += 0.16


def _mw_castings(p: Painter, f: Frame, u: float, v: float) -> None:
    """Rough castings waiting by the shop at (u, v): an iron block, a pulley wheel leaning on it
    and a cylinder casting in red lead."""
    at = _straight(u, v)
    _block(p, f, at, (0.0, 1.0), (-0.4, 0.4), (0.0, 0.5), MW_IRON, shade(MW_IRON, 1.2), 0.7)
    ea = (1.0, 0.0, 0.0)
    lean = _unit((0.3, -1.0, 0.25))
    _flat(
        p,
        f,
        _mw_disc(_plus(at(1.9, 0.0, 0.75), lean, 0.05), ea, (0, 0.2, 0.98), 0.75, 18),
        shade(MW_IRON, 0.9),
    )
    _flat(
        p,
        f,
        _mw_disc(_plus(at(1.9, 0.0, 0.75), lean, 0.12), ea, (0, 0.2, 0.98), 0.25, 10),
        shade(MW_IRON, 1.3),
    )
    _cylinder(
        p,
        f,
        at(2.9, 0, 0.45),
        at(3.9, 0, 0.45),
        0.45,
        MW_RED_LEAD,
        cap=shade(MW_RED_LEAD, 0.85),
        steps=14,
    )


def _mw_stack(p: Painter, f: Frame, u: float, v: float, tall: float, r: float) -> None:
    """A riveted iron boiler stack `tall` high and `r` round on a brick foot at (u, v), banded at
    every ring of plates under a flared cap, held up by three guy wires, smoking."""
    collar = tall * 0.7
    reach = tall * 0.26
    ends = [(-0.95, 0.3), (-0.1, 1.0), (0.95, -0.3)]
    wires = [(u + du * reach, v + dv * reach, 0.0) for du, dv in ends]
    behind = [w for w in wires if (w[0] - u) - (w[1] - v) < 0]
    for w in behind:
        _rod3(p, f, (u, v, collar), w, 0.05, (78, 78, 82))
    foot = (u - r - 0.4, u + r + 0.4), (-v - r - 0.4, -v + r + 0.4), (0.0, 1.2)
    _block(p, f, _straight(0, 0), *foot, MW_BRICK_DARK, shade(MW_BRICK_DARK, 1.1), 0.75)
    _cylinder(p, f, (u, v, 1.2), (u, v, tall), r, MW_IRON, cap=MW_DARK, steps=16, gloss=0.18)
    front = (-0.75 * math.pi, 0.25 * math.pi)
    for z in np.arange(2.2, tall - 0.4, 1.4):
        _line3(
            p,
            f,
            _mw_ring((u, v, z), (1, 0, 0), (0, 1, 0), r + 0.02, *front, 10),
            0.05,
            shade(MW_IRON, 0.62),
        )
    _turned3(
        p, f, (u, v, tall), [(0.0, r * 1.02), (0.35, r * 1.4), (0.55, r * 1.4)], MW_IRON, MW_DARK
    )
    _line3(
        p,
        f,
        _mw_ring((u, v, collar), (1, 0, 0), (0, 1, 0), r * 1.06, *front, 10),
        0.14,
        shade(MW_IRON, 0.85),
    )
    for w in wires:
        if w not in behind:
            _rod3(p, f, (u, v, collar), w, 0.05, (78, 78, 82))
    for w in wires:
        _block(
            p,
            f,
            _straight(0, 0),
            (w[0] - 0.2, w[0] + 0.2),
            (-w[1] - 0.2, -w[1] + 0.2),
            (0, 0.25),
            MW_DEAL,
            None,
            0.7,
        )
    _mw_smoke(p, f, (u, v, tall + 0.6), 1.0 + r)


# The small works.


def _mw_office_lean_to(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], rng: random.Random
) -> None:
    """The engineer's office, a lean-to of brick against the shop's far gable: a sash window and
    a green door in its lit wall under a slate roof falling away from the shop, and a chimney with
    two pots."""
    (u0, u1), (v0, v1) = u, v
    low, high = 3.4, 5.0
    lit = Face(f, u0, v0, True)
    long = u1 - u0
    p.polygon([lit.at(0, 0), lit.at(long, 0), lit.at(long, high), lit.at(0, low)], MW_BRICK)
    _brickwork(p, Wall(lit, long, low), 0.6, low, MW_BRICK, rng)
    _pane(p, lit, 0, long, 0, 0.6, MW_BRICK_DARK)
    _pane(p, lit, 0.55, 1.65, 1.05, 2.75, MW_DRESSING)
    _pane(p, lit, 0.65, 1.55, 1.15, 2.65, MW_WINDOW)
    _rod(p, lit, (0.65, 1.9), (1.55, 1.9), 0.07, MW_SASH)
    _rod(p, lit, (1.1, 1.15), (1.1, 2.65), 0.05, MW_SASH)
    _ledge(p, lit, 0.5, 1.7, 1.05, 0.1, 0.12, MW_DRESSING)
    _pane(p, lit, 2.2, 3.2, 0.0, 2.35, MW_DRESSING)
    _pane(p, lit, 2.3, 3.1, 0.0, 2.25, MW_TRIM)
    _rod(p, lit, (2.7, 0.05), (2.7, 2.2), 0.04, shade(MW_TRIM, 0.6))
    k = (high - low) / long
    eave = 0.35
    run = v1 - v0 + 0.6
    roof = Slope(
        (u0 - eave, v1 + 0.3, low - eave * k),
        (0, -1),
        (1, 0),
        k,
        run,
        ((0.0, long + eave), (run, long + eave)),
    )
    _roof_plane(p, f, roof, shade(MW_SLATE, 1.08), "slate", rng)
    su, sv = u0 + 0.9, v0 + 1.6
    base = low + (su - u0) * k
    at = _straight(0, 0)
    _block(
        p,
        f,
        at,
        (su - 0.35, su + 0.35),
        (-sv - 0.45, -sv + 0.45),
        (base - 0.4, base + 1.4),
        MW_BRICK,
        None,
        0.75,
    )
    _block(
        p,
        f,
        at,
        (su - 0.45, su + 0.45),
        (-sv - 0.55, -sv + 0.55),
        (base + 1.4, base + 1.6),
        MW_DRESSING,
        shade(MW_DRESSING, 1.05),
        0.75,
    )
    for dv in (0.22, -0.22):
        _turned3(
            p,
            f,
            (su, sv + dv, base + 1.6),
            [(0.0, 0.13), (0.4, 0.11), (0.45, 0.14)],
            (186, 100, 62),
            (52, 40, 36),
        )


def _mw_small_gloom(face: Face, mid: float, p: Painter) -> None:
    _mw_gloom(p, face, mid, 1.2, [(-0.8, 0.5, 2.6, MW_GREEN), (0.9, 0.3, 1.4, MW_RED_LEAD)])
    _rod(p, face, (mid + 0.2, 4.4), (mid + 0.2, 2.2), 0.05, (80, 78, 80), -0.02)


def machine_works() -> Sprite:
    """An engineer's shop: a shop of blue engineering brick dressed in buff, 10 by 8 m, tall
    round-headed iron windows between pilasters, a green slate roof with a band of patent glazing
    and a glazed lantern along its ridge between parapet gables, its great doors of oxide red
    folded back in its gable, and its office leaning on its far end with a chimney of two pots; a
    riveted iron boiler stack on guy wires smoking behind it; and on the setts before the doors a new horizontal mill engine
    in machine green, its crimson flywheel's rim turned bright, going out on a low oak trolley
    behind two horses, a fitter leading them, with steel plates, bars, copper ingots and rough
    castings stacked by the shop."""
    rng = random.Random(1851)
    p, f = _mw_frame(64, 64, (32, 42), (20.0, 13.0))
    lay_ground(
        p,
        f,
        [(22.0, 12.0), (28.0, 11.0), (33.5, 14.0), (31.0, 18.0), (26.0, 20.0), (22.0, 20.0)],
        "setts",
        seed=3,
    )
    lay_ground(
        p, f, [(12.0, 6.0), (20.0, 5.5), (23.0, 9.0), (22.0, 12.6), (11.0, 12.6)], "earth", seed=5
    )
    _mw_shade(p, f, [(22.0, 12.5), (25.0, 13.5), (25.0, 21.5), (22.0, 21.0)], 0.35)
    _mw_stack(p, f, 19.0, 21.0, 13.5, 0.5)
    _mw_office_lean_to(p, f, (9.2, 12.0), (14.0, 20.0), rng)
    _mw_erecting_shop(
        p,
        f,
        (12.0, 22.0),
        (13.0, 21.0),
        6.6,
        3.8,
        rng,
        3,
        (4.0, 4.6),
        (2.6, 1.6),
        ((1.4, 4.6),),
        lambda end: _mw_bulls_eye(p, end, 5.5, 7.6, 0.75),
        lambda face, mid: _mw_small_gloom(face, mid, p),
    )
    _mw_bars(p, f, 12.5, 10.6, 4.0, False)
    _mw_bars(p, f, 17.5, 10.8, 3.5, True)
    _mw_plates(p, f, 13.5, 7.5, 5)
    _mw_ingots(p, f, 18.5, 7.6, (3, 3, 2))
    _mw_castings(p, f, 21.0, 10.2)
    _mw_fitter(p, f, 21.5, 7.0, MW_OVERALLS, MW_MOLESKIN)

    def engine() -> None:
        _mw_engine(p, f, _straight(23.6, 16.1, 0.75), 1.65)

    _mw_trolley(p, f, _straight(23.0, 16.0), 5.4, engine)
    _lux_horse(p, f, _straight(29.4, 16.0), (118, 76, 46), (40, 32, 28))
    _lux_horse(p, f, _straight(32.4, 16.0), (64, 52, 44), (30, 26, 24))
    _mw_fitter(p, f, 33.0, 14.2, MW_MOLESKIN, (60, 58, 64), "point")
    _mw_fitter(p, f, 22.6, 14.0, MW_OVERALLS, (48, 58, 92))
    return p.sprite()


# The big works.


def _mw_derrick(
    p: Painter,
    f: Frame,
    mast: tuple[float, float],
    high: float,
    legs: tuple[tuple[float, float], tuple[float, float]],
    head: Vec,
    hook: float,
) -> None:
    """A Scotch derrick of timber: a mast `high` on a crib of sleepers at `mast`, two stiff legs
    from its top down to cribs weighted with iron at `legs`, a jib from its foot to `head` slung
    from the mast top on its tackle, and its rope down to a hook `hook` up, a hand winch at its
    foot."""
    mu, mv = mast
    top = (mu, mv, high)
    at = _straight(0, 0)
    pieces: list[tuple[float, Callable[[], None]]] = []
    for lu, lv in legs:

        def leg(lu: float = lu, lv: float = lv) -> None:
            _block(
                p,
                f,
                at,
                (lu - 0.9, lu + 0.9),
                (-lv - 0.9, -lv + 0.9),
                (0.0, 0.45),
                MW_OAK,
                shade(MW_OAK, 1.1),
                0.7,
            )
            _block(
                p,
                f,
                at,
                (lu - 0.6, lu + 0.6),
                (-lv - 0.6, -lv + 0.6),
                (0.45, 1.0),
                MW_IRON,
                shade(MW_IRON, 1.3),
                0.7,
            )
            _beam(p, f, (lu, lv, 0.9), _plus(top, (0, 0, 1), -0.4), 0.32, 0.32, MW_DEAL)

        pieces.append(((lu - lv + mu - mv) / 2, leg))

    def upright() -> None:
        _block(
            p,
            f,
            at,
            (mu - 1.0, mu + 1.0),
            (-mv - 1.0, -mv + 1.0),
            (0.0, 0.5),
            MW_OAK,
            shade(MW_OAK, 1.1),
            0.7,
        )
        _block(
            p,
            f,
            at,
            (mu - 0.24, mu + 0.24),
            (-mv - 0.24, -mv + 0.24),
            (0.4, high),
            MW_DEAL,
            None,
            0.75,
        )
        for z in np.arange(2.0, high - 1.0, 3.2):
            _block(
                p,
                f,
                at,
                (mu - 0.27, mu + 0.27),
                (-mv - 0.27, -mv + 0.27),
                (z, z + 0.14),
                MW_IRON,
                None,
                0.7,
            )
        _block(
            p,
            f,
            at,
            (mu - 0.3, mu + 0.3),
            (-mv - 0.3, -mv + 0.3),
            (high, high + 0.35),
            MW_IRON,
            None,
            0.7,
        )
        _block(
            p,
            f,
            at,
            (mu + 0.3, mu + 1.0),
            (-mv - 0.5, -mv + 0.5),
            (0.5, 1.3),
            MW_IRON,
            shade(MW_IRON, 1.3),
            0.7,
        )
        winch = _straight(mu + 0.65, mv)
        _flat(p, f, _mw_disc(winch(0, 0.55, 0.95), (1, 0, 0), (0, 0, 1), 0.38, 14), MW_IRON)
        _flat(p, f, _mw_disc(winch(0, 0.56, 0.95), (1, 0, 0), (0, 0, 1), 0.12, 8), MW_STEEL)
        jib_foot = (mu + 0.2, mv - 0.2, 1.2)
        _beam(p, f, jib_foot, head, 0.36, 0.36, MW_DEAL)
        for d in (-0.15, 0.15):
            _rod3(p, f, _plus(top, (d, -d, -0.1)), _plus(head, (d, -d, 0.15)), 0.05, MW_ROPE)
        _rod3(p, f, head, (head[0], head[1], hook), 0.09, MW_ROPE)
        _block(
            p,
            f,
            at,
            (head[0] - 0.2, head[0] + 0.2),
            (-head[1] - 0.2, -head[1] + 0.2),
            (head[2] - 0.3, head[2] + 0.1),
            MW_IRON,
            None,
            0.7,
        )

    pieces.append(((mu - mv), upright))
    for _, draw in sorted(pieces, key=lambda piece: piece[0]):
        draw()


def _mw_slung(p: Painter, f: Frame, centre: Vec, hook: float, spread: float) -> None:
    """A hook `hook` up over `centre` and two chains from it down to slings round a load either
    side of `centre`, `spread` apart along u."""
    u, v, z = centre
    _rod3(p, f, (u, v, hook + 0.05), (u + 0.15, v, hook - 0.35), 0.1, MW_IRON)
    for du in (-spread / 2, spread / 2):
        _rod3(p, f, (u, v, hook - 0.3), (u + du, v, z), 0.08, (70, 68, 68))


def big_machine_works() -> Sprite:
    """An engineering works: an erecting shop of blue engineering brick dressed in buff, 30 by
    10 m, with two tiers of tall round-headed windows between pilasters, green slates with a band
    of patent glazing and a glazed lantern along its ridge between parapet gables and its great
    doors in the gable; a pattern shop of cream weatherboard with its hooded hoist; a riveted iron
    stack on guy wires behind it; and in the yard a Scotch derrick of timber with its stiff legs
    on cribs of iron weights, lowering a new mill engine in machine green with its crimson
    flywheel onto a trolley wagon on the siding, fitters steadying it, a new Lancashire boiler in
    red lead on timber chocks, and steel plates, bars and copper stacked along the shop."""
    rng = random.Random(1867)
    p, f = _mw_frame(80, 76, (40, 50), (23.0, 21.0))
    lay_ground(p, f, [(41.0, 22.0), (43.8, 22.4), (44.0, 29.6), (41.0, 30.4)], "setts", seed=11)
    lay_ground(p, f, [(10.6, 16.8), (40.6, 16.8), (40.8, 21.0), (10.6, 21.0)], "cinders", seed=12)
    lay_ground(p, f, [(10.8, 12.9), (43.0, 12.9), (43.6, 16.9), (10.8, 16.9)], "gravel", seed=13)
    lay_ground(p, f, [(2.5, 21.0), (10.6, 21.0), (10.6, 24.0), (3.0, 25.0)], "earth", seed=14)
    _mw_shade(p, f, [(41.0, 21.0), (43.4, 22.4), (43.4, 29.8), (41.0, 31.0)], 0.35)
    _mw_stack(p, f, 6.0, 23.0, 20.0, 0.62)
    _mw_erecting_shop(
        p,
        f,
        (11.0, 41.0),
        (21.0, 31.0),
        8.6,
        3.4,
        rng,
        6,
        (4.4, 6.0),
        (2.4, 1.6),
        ((1.3, 3.6), (5.0, 7.1)),
        lambda end: _mw_bulls_eye(p, end, 5.0, 9.8, 0.9),
        lambda face, mid: _mw_gloom(
            p, face, mid, 1.6, [(-1.0, 0.4, 3.4, MW_GREEN), (1.2, 0.2, 2.0, MW_RED_LEAD)]
        ),
    )
    _mw_shade(p, f, [(10.5, 13.0), (12.4, 13.8), (12.4, 20.6), (10.5, 20.4)], 0.3)
    _mw_timber_shop(p, f, (2.0, 10.5), (12.9, 20.4), 6.8, 3.4, rng)
    _rails(p, f, _straight(10.8, 15.4), 0.0, 32.6, bed=False)
    for k, (pu, pv) in enumerate(((10.9, 19.9), (11.0, 18.7))):
        _block(
            p,
            f,
            _straight(0, 0),
            (pu, pu + 1.2),
            (-pv - 0.5, -pv + 0.5),
            (0, 0.8 - 0.25 * k),
            MW_PINE,
            shade(MW_PINE, 1.06),
            0.72,
        )
    _mw_plates(p, f, 21.2, 19.2, 7, 3.0)
    _mw_ingots(p, f, 25.0, 19.4, (4, 3, 4, 2))
    _mw_bars(p, f, 27.4, 19.4, 4.6, True)
    _mw_castings(p, f, 32.8, 19.4)
    for cu in (13.6, 18.6):
        _block(
            p,
            f,
            _straight(0, 0),
            (cu - 0.3, cu + 0.3),
            (-18.8 - 1.0, -18.8 + 1.0),
            (0, 0.55),
            MW_OAK,
            shade(MW_OAK, 1.1),
            0.7,
        )
    _mw_boiler(p, f, _straight(12.6, 18.8), (0.0, 7.5), 1.55, 1.05)
    _mw_bars(p, f, 13.0, 13.4, 5.6, False)

    def engine() -> None:
        _mw_engine(p, f, _straight(28.6, 15.7, 0.55), 1.8)
        _mw_slung(p, f, (31.0, 15.7, 2.2), 4.8, 3.0)

    _mw_derrick(p, f, (39.0, 18.6), 14.0, ((44.2, 18.6), (38.6, 13.2)), (31.0, 15.7, 11.0), 4.8)
    _mw_wagon(p, f, _straight(26.0, 15.4), 11.0, engine)
    _mw_fitter(p, f, 28.6, 13.1, MW_OVERALLS, MW_MOLESKIN, "reach")
    _mw_fitter(p, f, 35.4, 13.2, MW_MOLESKIN, (60, 58, 64), "reach", -1)
    _mw_fitter(p, f, 24.0, 17.6, MW_OVERALLS, (48, 58, 92))
    _mw_fitter(p, f, 11.6, 16.4, (190, 186, 172), MW_MOLESKIN)
    return p.sprite()


# The mega works.


def _mw_office(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], rng: random.Random
) -> None:
    """The works office: two storeys of buff ashlar, rusticated below, tall sash windows under
    a cornice and a hipped green slate roof, and in the middle a bay standing forward under a
    pediment with the works clock in it, its door up three steps between lamps."""
    (u0, u1), (v0, v1) = u, v
    long, deep = u1 - u0, v1 - v0
    high, rise, eave = 8.4, 3.0, 0.5
    k = rise / (deep / 2)
    inset = deep / 2
    end_pitch = rise / inset
    g = eave * k / end_pitch
    ze = high - eave * k
    run, reach, wide = long + 2 * g, deep / 2 + eave, deep + 2 * eave
    hips = ((0.0, 0.0), (inset + g, reach), (run - inset - g, reach), (run, 0.0))
    ends = ((0.0, 0.0), (reach, inset + g), (wide, 0.0))
    front = Slope((u0 - g, v0 - eave, ze), (1, 0), (0, 1), k, run, hips)
    back = Slope((u1 + g, v1 + eave, ze), (-1, 0), (0, -1), k, run, hips)
    right = Slope((u1 + g, v0 - eave, ze), (0, 1), (-1, 0), end_pitch, wide, ends)
    left = Slope((u0 - g, v1 + eave, ze), (0, -1), (1, 0), end_pitch, wide, ends)
    _roof_plane(p, f, back, shade(MW_SLATE, 0.74), "slate", rng)
    _roof_plane(p, f, left, shade(MW_SLATE, 1.1), "slate", rng)
    lit, side = Face(f, u0, v0, True), Face(f, u1, v0, False)
    for face, length in ((lit, long), (side, deep)):
        p.polygon(
            [face.at(0, 0), face.at(length, 0), face.at(length, high), face.at(0, high)],
            face.tone(MW_ASHLAR),
        )
        for z in np.arange(0.9, 4.0, 0.55):
            _rod(p, face, (0, z), (length, z), 0.05, shade(MW_ASHLAR, 0.78))
        _pane(p, face, 0, length, 0, 0.6, shade(MW_ASHLAR, 0.8))
        _ledge(p, face, 0, length, 4.2, 0.14, 0.22, MW_ASHLAR)
        _ledge(p, face, 0, length, high, 0.3, 0.45, shade(MW_ASHLAR, 1.06))
        for s in np.arange(1.4, length - 0.8, 2.2):
            mid = long / 2
            if face.lit and abs(s - mid) < 3.4:
                continue
            for sill, tall in ((1.2, 2.2), (5.0, 2.3)):
                _pane(
                    p,
                    face,
                    s - 0.58,
                    s + 0.58,
                    sill - 0.08,
                    sill + tall + 0.1,
                    shade(MW_ASHLAR, 1.08),
                )
                _pane(p, face, s - 0.48, s + 0.48, sill, sill + tall, MW_WINDOW)
                _rod(p, face, (s, sill), (s, sill + tall), 0.05, MW_SASH)
                _rod(
                    p, face, (s - 0.48, sill + tall / 2), (s + 0.48, sill + tall / 2), 0.07, MW_SASH
                )
                _ledge(p, face, s - 0.65, s + 0.65, sill, 0.1, 0.12, MW_ASHLAR)
            _ledge(p, face, s - 0.7, s + 0.7, 5.0 + 2.3 + 0.45, 0.14, 0.16, MW_ASHLAR)
    mid = u0 + long / 2
    bay = (mid - 3.0, mid + 3.0)
    _block(p, f, _straight(0, 0), bay, (-v0, -v0 + 0.7), (0, high + 0.2), MW_ASHLAR, None, 0.8)
    face = Face(f, bay[0], v0 - 0.7, True)
    for s in (0.25, 5.75):
        _pane(p, face, s - 0.25, s + 0.25, 0.6, high, shade(MW_ASHLAR, 1.07))
    _pane(p, face, 1.9, 4.1, 0.0, 3.4, shade(MW_ASHLAR, 1.08))
    _flat_on(p, face, _arched(2.2, 3.8, 0.45, 2.6, 0.8), MW_DARK)
    _flat_on(p, face, _arched(2.32, 3.68, 0.45, 2.6, 0.68), (86, 58, 42))
    for s in (1.6, 4.4):
        _pane(p, face, s - 0.4, s + 0.4, 5.0, 7.5, MW_WINDOW)
        _rod(p, face, (s - 0.4, 6.25), (s + 0.4, 6.25), 0.07, MW_SASH)
    _flat_on(p, face, _arched(2.45, 3.55, 5.0, 7.0, 0.55), MW_WINDOW)
    _ledge(p, face, 0, 6.0, high + 0.2, 0.32, 0.45, shade(MW_ASHLAR, 1.06))
    for step in range(3):
        _block(
            p,
            f,
            _straight(0, 0),
            (bay[0] + 1.8 - 0.3 * step, bay[0] + 4.2 + 0.3 * step),
            (-v0 + 0.7 + 0.35 * (step + 1), -v0 + 0.7 + 0.35 * step),
            (0, 0.45 - 0.15 * step),
            shade(MW_ASHLAR, 1.04),
            None,
            0.8,
        )
    _roof_plane(p, f, right, shade(MW_SLATE, 0.86), "slate", rng)
    _roof_plane(p, f, front, shade(MW_SLATE, 1.04), "slate", rng)
    _caps(p, f, front, shade(MW_SLATE, 0.92))
    _caps(p, f, right, shade(MW_SLATE, 0.86))
    apex = high + 0.2 + 2.4
    tri = [(0.0, high + 0.2), (6.0, high + 0.2), (3.0, apex)]
    pv = v0 - 0.7
    meet = v0 - eave + (apex - ze) / k
    foot = v0 - eave + (high + 0.2 - ze) / k
    c = bay[0] + 3.0
    for side in (bay[0] - 0.15, bay[1] + 0.15):
        plane = [
            (side, pv - 0.15, high + 0.2),
            (c, pv - 0.15, apex),
            (c, meet, apex),
            (side, foot, high + 0.2),
        ]
        _face(p, f, plane, MW_SLATE, 0.7)
    p.polygon([face.at(s, z) for s, z in tri], face.tone(MW_ASHLAR, 1.02))
    _line3(
        p,
        f,
        [
            (bay[0] - 0.1, pv - 0.12, high + 0.25),
            (bay[0] + 3.0, pv - 0.12, apex + 0.2),
            (bay[1] + 0.1, pv - 0.12, high + 0.25),
        ],
        0.36,
        shade(MW_ASHLAR, 1.08),
    )
    oculus = [
        (3.0 + 0.55 * math.cos(t), high + 1.15 + 0.55 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 17)[:-1]
    ]
    _flat_on(p, face, oculus, shade(MW_ASHLAR, 0.82))
    _flat_on(
        p,
        face,
        [(3.0 + (s - 3.0) * 0.7, high + 1.15 + (z - high - 1.15) * 0.7) for s, z in oculus],
        MW_WINDOW,
    )

    def roof(uu: float, vv: float) -> float:
        z = ze + (vv - v0 + eave) * k
        reach = abs(uu - c)
        if reach <= 3.15 and vv <= meet:
            z = max(z, apex - (apex - high - 0.2) * reach / 3.15)
        return z

    _mw_clock_turret(p, f, mid, v0 + 2.2, high + rise + 3.4, roof)
    _turned3(
        p,
        f,
        (bay[0] + 3.0, pv + 0.2, apex + 0.3),
        [(0.0, 0.2), (0.15, 0.3), (0.4, 0.3), (0.55, 0.14)],
        MW_ASHLAR,
    )
    for s in (1.4, 4.6):
        lamp = face.ground(s, 0.5)
        _rod3(p, f, (lamp[0], lamp[1], 0.0), (lamp[0], lamp[1], 2.6), 0.08, MW_IRON)
        x, y = f.at(lamp[0], lamp[1], 2.9)
        p.blob(x - 0.2 * M, y - 0.3 * M, x + 0.2 * M, y + 0.3 * M, (250, 226, 150))


def _mw_clock_turret(
    p: Painter, f: Frame, u: float, v: float, z1: float, roof: Callable[[float, float], float]
) -> None:
    """The works clock: a square turret of ashlar rising up to `z1` out of a roof at (u, v), its
    walls ending on the roof under them (`roof` gives its height over any (u, v)), a white clock
    face with a brass rim on its two faces to the viewer under a cornice, and over it a lead dome,
    a gilt ball and a weather vane."""
    at = _straight(0, 0)
    side = 1.4
    ua, ub, va, vb = u - side, u + side, v - side, v + side
    steps = np.linspace(0, 1, 9)
    lit = [(ua, va, z1), (ub, va, z1)]
    lit += [(ub + (ua - ub) * t, va, roof(ub + (ua - ub) * t, va)) for t in steps]
    _face(p, f, lit, MW_ASHLAR, 0.78)
    shaded = [(ub, va, z1), (ub, vb, z1)]
    shaded += [(ub, vb + (va - vb) * t, roof(ub, vb + (va - vb) * t)) for t in steps]
    _face(p, f, shaded, MW_ASHLAR, 0.78)
    z0 = max(roof(uu, vv) for uu in (ua, u, ub) for vv in (va, vb)) + 0.1
    for face in (Face(f, ua, va, True), Face(f, ub, va, False)):
        for s in (0.18, 2 * side - 0.18):
            _pane(p, face, s - 0.18, s + 0.18, z0, z1 - 0.3, MW_ASHLAR, k=1.07)
        _clock(p, face, side, z1 - 1.45, 0.88)
        _ledge(p, face, 0, 2 * side, z1 - 2.7, 0.08, 0.12, MW_ASHLAR)
    _block(
        p,
        f,
        at,
        (u - side - 0.25, u + side + 0.25),
        (-v - side - 0.25, -v + side + 0.25),
        (z1, z1 + 0.4),
        shade(MW_ASHLAR, 1.05),
        shade(MW_ASHLAR, 1.12),
        0.78,
    )
    _turned3(
        p,
        f,
        (u, v, z1 + 0.4),
        [(0.0, 1.45), (0.25, 1.45), (0.9, 1.15), (1.5, 0.62), (1.9, 0.22), (2.1, 0.1)],
        MW_LEAD,
    )
    _turned3(
        p, f, (u, v, z1 + 2.45), [(0.0, 0.12), (0.12, 0.24), (0.34, 0.24), (0.46, 0.1)], MW_BRASS
    )
    vane = (u, v, z1 + 2.9)
    _rod3(p, f, vane, _plus(vane, (0, 0, 1), 1.2), 0.06, MW_IRON)
    _rod3(p, f, _plus(vane, (-0.5, 0.5, 0.95)), _plus(vane, (0.5, -0.5, 0.95)), 0.08, MW_BRASS)
    _rod3(p, f, _plus(vane, (0.0, 0.0, 0.7)), _plus(vane, (0.32, 0.32, 0.7)), 0.05, MW_IRON)


def _mw_gantry(
    p: Painter,
    f: Frame,
    u: float,
    rails: tuple[float, float],
    high: float,
    under: Callable[[], None],
    hook: float,
    load: Callable[[], None],
) -> None:
    """A travelling gantry crane of riveted iron in oxide red astride the stock yard at `u`: a
    braced A-frame leg on each rail from `rails[0]` to `rails[1]`, a pair of lattice girders across
    them carrying the crab with its winding house, its rope down to a hook `hook` up over the
    middle, `under` drawn between its far and near legs."""
    v0, v1 = rails
    paint = MW_OXIDE
    at = _straight(0, 0)

    def leg(rail: float) -> None:
        _block(
            p,
            f,
            at,
            (u - 3.2, u + 3.2),
            (-rail - 0.4, -rail + 0.4),
            (0.15, 0.75),
            paint,
            shade(paint, 1.12),
            0.65,
        )
        for side in (-1, 1):
            _flat(
                p,
                f,
                _mw_disc((u + side * 2.5, rail - 0.42, 0.45), (1, 0, 0), (0, 0, 1), 0.38, 12),
                MW_IRON,
            )
            _beam(
                p, f, (u + side * 2.7, rail, 0.75), (u + side * 0.7, rail, high), 0.42, 0.42, paint
            )
        zs = np.linspace(0.75, high, 6)
        for k in range(5):
            t0, t1 = (zs[k] - 0.75) / (high - 0.75), (zs[k + 1] - 0.75) / (high - 0.75)
            a = u - 2.7 + 2.0 * t0
            b = u + 2.7 - 2.0 * t1
            _rod3(p, f, (a, rail - 0.1, zs[k]), (b, rail - 0.1, zs[k + 1]), 0.1, shade(paint, 0.85))
        _beam(p, f, (u - 1.8, rail, high * 0.42), (u + 1.8, rail, high * 0.42), 0.3, 0.3, paint)

    leg(v1)
    for du in (0.75, -0.75):
        _block(
            p,
            f,
            at,
            (u + du - 0.25, u + du + 0.25),
            (-v1 - 1.2, -v0 + 1.2),
            (high, high + 1.4),
            paint,
            shade(paint, 1.12),
            0.65,
        )
        for vv in np.arange(v0 - 0.9, v1 + 0.9, 1.0):
            _rod3(
                p,
                f,
                (u + du + 0.26, vv, high + 0.1),
                (u + du + 0.26, vv + 0.9, high + 1.3),
                0.06,
                shade(paint, 0.62),
            )
    crab = (v0 + v1) / 2
    _block(
        p,
        f,
        at,
        (u - 1.3, u + 1.3),
        (-crab - 1.4, -crab + 1.4),
        (high + 1.4, high + 2.0),
        MW_IRON,
        shade(MW_IRON, 1.2),
        0.7,
    )
    _block(
        p,
        f,
        at,
        (u - 1.1, u + 1.1),
        (-crab - 1.6, -crab + 0.2),
        (high + 2.0, high + 3.6),
        MW_BOARDS,
        shade(MW_SLATE, 1.1),
        0.72,
    )
    _pane(p, Face(f, u - 1.1, crab - 0.2, True), 0.4, 1.8, high + 2.5, high + 3.3, MW_WINDOW)
    under()
    _rod3(p, f, (u, crab, high), (u, crab, hook), 0.07, MW_ROPE)
    _rod3(p, f, (u - 0.2, crab, high), (u - 0.2, crab, hook), 0.05, MW_ROPE)
    _block(
        p,
        f,
        at,
        (u - 0.3, u + 0.3),
        (-crab - 0.2, -crab + 0.2),
        (hook - 0.4, hook),
        MW_IRON,
        None,
        0.7,
    )
    load()
    leg(v0)


def _mw_hall_gable(p: Painter, end: Face, deep: float) -> None:
    """The great window over the hall's doors: a tall arched light of many panes in a buff
    surround, a stone band under it, and a date stone in the gable over it."""
    mid = deep / 2
    _ledge(p, end, 0, deep, 8.0, 0.12, 0.2, MW_DRESSING)
    sill, spring, half = 8.6, 11.6, 3.0
    _flat_on(
        p,
        end,
        _arched(mid - half - 0.35, mid + half + 0.35, sill - 0.1, spring, half + 0.35),
        MW_DRESSING,
    )
    _flat_on(p, end, _arched(mid - half, mid + half, sill, spring, half), MW_WINDOW)
    for z in np.arange(sill + 0.6, spring + half, 0.6):
        reach = half if z <= spring else math.sqrt(max(0.0, half**2 - (z - spring) ** 2))
        _rod(p, end, (mid - reach, z), (mid + reach, z), 0.06, MW_SASH)
    for ds in (-2.0, -1.0, 0.0, 1.0, 2.0):
        top = spring + math.sqrt(max(0.0, half**2 - ds**2))
        _rod(p, end, (mid + ds, sill), (mid + ds, top), 0.06 if ds else 0.12, MW_SASH)
    _pane(p, end, mid - 0.7, mid + 0.7, spring + half + 0.6, spring + half + 1.3, MW_DRESSING)


def _mw_hall_gloom(p: Painter, face: Face, mid: float) -> None:
    _mw_gloom(p, face, mid, 2.0, [(-1.4, 0.3, 4.2, MW_GREEN), (1.4, 0.2, 2.6, MW_RED_LEAD)])
    for ds in (-0.6, 0.9):
        _rod(p, face, (mid + ds, 6.6), (mid + ds, 3.2), 0.06, (86, 84, 84), -0.02)


def _mw_cupola(p: Painter, f: Frame, u: float, v: float, tall: float) -> None:
    """A cupola furnace of the iron foundry at (u, v): a riveted iron shaft on a brick hearth,
    its tapping spout glowing at the foot, a charging stage on iron legs with its door glowing
    halfway up, and a spark arrester smoking at its top."""
    at = _straight(0, 0)
    r = 0.85
    _block(
        p,
        f,
        at,
        (u - 1.3, u + 1.3),
        (-v - 1.3, -v + 1.3),
        (0.0, 1.6),
        MW_BRICK_DARK,
        shade(MW_BRICK_DARK, 1.1),
        0.75,
    )
    _cylinder(p, f, (u, v, 1.6), (u, v, tall), r, MW_IRON, cap=MW_DARK, steps=16, gloss=0.16)
    front = (-0.75 * math.pi, 0.25 * math.pi)
    for z in np.arange(2.4, tall - 0.3, 1.2):
        _line3(
            p,
            f,
            _mw_ring((u, v, z), (1, 0, 0), (0, 1, 0), r + 0.02, *front, 10),
            0.05,
            shade(MW_IRON, 0.62),
        )
    _rod3(p, f, (u + 0.9, v - 0.2, 1.0), (u + 1.7, v - 0.2, 0.8), 0.22, MW_IRON)
    x, y = f.at(u + 1.75, v - 0.2, 0.7)
    p.soft([(x - 0.35 * M, y - 0.25 * M, x + 0.35 * M, y + 0.25 * M)], (255, 170, 70), 0.9, 0.1)
    stage = tall * 0.55
    for du, dv in ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5)):
        _rod3(p, f, (u + du, v + dv, 0.0), (u + du, v + dv, stage), 0.14, MW_IRON)
    _block(
        p,
        f,
        at,
        (u - 1.6, u + 1.6),
        (-v - 1.6, -v + 1.6),
        (stage - 0.2, stage),
        MW_OAK,
        shade(MW_OAK, 1.12),
        0.7,
    )
    for a, b in (
        ((u - 1.6, v - 1.6), (u + 1.6, v - 1.6)),
        ((u + 1.6, v - 1.6), (u + 1.6, v + 1.6)),
    ):
        _rod3(p, f, (*a, stage + 1.0), (*b, stage + 1.0), 0.06, MW_IRON)
        for t in np.linspace(0, 1, 6):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            _rod3(p, f, (*q, stage), (*q, stage + 1.0), 0.05, MW_IRON)
    door = Face(f, u - 0.5, v - r, True)
    _pane(p, door, 0.0, 1.0, stage + 0.3, stage + 1.3, (255, 160, 64))
    _pane(p, door, 0.15, 0.85, stage + 0.4, stage + 1.1, (255, 214, 140))
    _cylinder(p, f, (u, v, tall), (u, v, tall + 1.2), r * 1.3, MW_IRON, cap=MW_DARK, steps=16)
    _mw_smoke(p, f, (u, v, tall + 1.6), 1.4)


def _mw_foundry(p: Painter, f: Frame, u0: float, v0: float) -> None:
    """The iron foundry where the castings are poured: two cupola furnaces from (u0, v0) on."""
    for cu, cv, tall in ((u0 + 2.5, v0 + 4.5, 12.5), (u0 + 5.2, v0 + 9.5, 11.0)):
        _mw_cupola(p, f, cu, cv, tall)


def _mw_hex(inset: float) -> list[tuple[float, float]]:
    """The corners of the hexagon the works' foot stays inside, `inset` metres in from its edges,
    in metres (u, v) about the anchor: back, right top, right bottom, front, left bottom, left
    top."""
    half, top = MW_FOOT_HALF - inset * M * 1.15, MW_FOOT_TOP - inset * M * 0.66
    corners = [(0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2)]
    corners.append((-half, -top / 2))
    return along_hex(((x / M + 2 * y / M) / 2, (x / M - 2 * y / M) / 2) for x, y in corners)


def _mw_inside(points: list[tuple[float, float]], inset: float) -> list[tuple[float, float]]:
    """The part of the ground inside `points` within the works' foot line, `inset` in from it."""
    return _clip(points, _mw_hex(inset))


def _mw_lay(
    p: Painter, f: Frame, points: list[tuple[float, float]], surface: str, seed: int
) -> None:
    lay_ground(p, f, _mw_inside(points, 1.9), surface, seed=seed)


def mega_machine_works() -> Sprite:
    """A great engineering works filling its cell: an erecting hall of blue engineering brick
    dressed in buff, 40 by 18 m and 13 m to its eaves, two tiers of tall round-headed windows
    between pilasters, a glazed clerestory along its ridge and patent glazing in its green
    slates, its gable a great arched window over great doors with rails running out of them;
    three riveted iron stacks on guy wires smoking behind it; at its far end the two cupola
    furnaces of the iron foundry on their charging stages, glowing and smoking; a works office
    of buff ashlar before a flagged forecourt, a round window in its pediment and over it a clock
    turret under a lead dome; a travelling gantry crane of riveted iron in oxide red astride the
    stock yard lifting steel plates over stacks of plates, bars and copper, a new boiler in red
    lead on chocks and a horse trolley of copper ingots; and out of the great doors on a trolley
    wagon a great mill engine in machine green, its crimson flywheel 5 m across with its rim
    turned bright, fitters about it."""
    rng = random.Random(1880)
    p, f = _mw_frame(100, 104, (50, 64), (0.0, 0.0))
    hall_u, hall_v = (-20.0, 20.0), (-2.0, 16.0)
    track_v = 7.0
    _mw_lay(p, f, [(18.0, 1.5), (40.0, 1.5), (40.0, 12.5), (18.0, 12.5)], "setts", 31)
    _mw_lay(p, f, [(-7.0, -21.5), (18.0, -21.5), (19.0, -3.0), (-7.0, -3.0)], "cinders", 32)
    _mw_lay(p, f, [(-23.0, -30.0), (-6.0, -30.0), (-6.0, -16.4), (-23.0, -16.4)], "flagstones", 33)
    _mw_lay(p, f, [(-6.0, -27.0), (24.0, -27.0), (24.0, -21.0), (-6.0, -21.0)], "setts", 34)
    _mw_lay(p, f, [(-30.0, -8.0), (-20.0, -8.0), (-20.0, -3.6), (-30.0, -3.6)], "earth", 35)
    _mw_shade(p, f, [(20.0, -2.5), (24.0, -0.5), (24.0, 12.0), (20.0, 16.0)], 0.38)
    for su, sv, tall in ((-9.0, 21.5, 26.0), (1.0, 22.0, 28.0), (11.0, 21.0, 24.0)):
        _mw_stack(p, f, su, sv, tall, 0.8)
    _mw_foundry(p, f, -30.5, -6.0)
    _mw_erecting_shop(
        p,
        f,
        hall_u,
        hall_v,
        13.0,
        5.8,
        rng,
        8,
        (6.0, 6.8),
        (5.2, 3.0),
        ((1.4, 5.4), (7.4, 10.8)),
        lambda end: _mw_hall_gable(p, end, 18.0),
        lambda face, mid: _mw_hall_gloom(p, face, mid),
    )
    _rails(p, f, _straight(20.0, track_v), 0.0, 10.4, bed=False)

    def engine() -> None:
        _mw_engine(p, f, _straight(22.0, track_v + 0.5, 0.55), 2.55)

    _mw_wagon(p, f, _straight(20.4, track_v), 9.6, engine)
    _mw_fitter(p, f, 22.6, 4.0, MW_OVERALLS, MW_MOLESKIN, "point")
    _mw_fitter(p, f, 28.2, 3.8, MW_MOLESKIN, (60, 58, 64), "stand", -1)
    for rail in (-17.5, -5.5):
        _rod3(p, f, (-4.0, rail, 0.08), (17.5, rail, 0.08), 0.16, (150, 152, 158))

    def stock() -> None:
        _mw_plates(p, f, -3.0, -8.6, 8, 3.2)
        _mw_bars(p, f, -3.6, -14.5, 6.0, False)
        _mw_bars(p, f, 8.5, -7.2, 6.0, True)
        _mw_ingots(p, f, 10.5, -13.0, (4, 3, 4, 3, 2))
        _mw_plates(p, f, 10.0, -9.8, 5, 2.8)
        _mw_shade(p, f, [(2.7, -12.5), (5.3, -12.5), (5.3, -10.5), (2.7, -10.5)], 0.25)
        _mw_fitter(p, f, 6.2, -12.6, MW_OVERALLS, MW_MOLESKIN, "reach", -1)
        _mw_fitter(p, f, 1.8, -12.2, MW_MOLESKIN, (60, 58, 64), "point")

    def hung() -> None:
        _mw_slung(p, f, (4.0, -11.5, 4.4), 6.2, 2.4)
        at = _straight(0, 0)
        _block(
            p, f, at, (2.7, 5.3), (10.7, 12.3), (4.0, 4.25), MW_PLATE, shade(MW_PLATE, 1.15), 0.6
        )
        light = shade(MW_PLATE, 1.1)
        _block(p, f, at, (2.8, 5.2), (10.8, 12.2), (4.25, 4.45), shade(MW_PLATE, 0.92), light, 0.6)

    _mw_shade(p, f, [(-4.5, -16.5), (-2.4, -15.0), (-2.4, -7.0), (-4.5, -8.0)], 0.3)
    _mw_office(p, f, (-23.0, -4.5), (-16.0, -8.0), rng)
    _mw_gantry(p, f, 4.0, (-17.5, -5.5), 10.5, stock, 6.2, hung)
    for cu in (13.5, 18.0):
        at = _straight(0, 0)
        _block(
            p, f, at, (cu - 0.3, cu + 0.3), (18.6, 20.6), (0, 0.55), MW_OAK, shade(MW_OAK, 1.1), 0.7
        )
    _mw_boiler(p, f, _straight(12.0, -19.6), (0.0, 7.6), 1.55, 1.05)
    _mw_castings(p, f, -6.0, -20.0)
    _mw_fitter(p, f, 20.6, -20.8, MW_OVERALLS, (48, 58, 92), "stand", -1)

    def copper() -> None:
        _mw_ingots(p, f, 2.6, -24.0, (5, 4, 5, 3))

    _mw_trolley(p, f, _straight(2.0, -24.0), 4.4, copper)
    _lux_horse(p, f, _straight(9.6, -24.0), (150, 104, 66), (60, 44, 34))
    _mw_fitter(p, f, 11.4, -24.8, MW_MOLESKIN, (60, 58, 64), "point")
    _mw_fitter(p, f, -13.6, -19.0, (40, 40, 46), (40, 40, 46))
    return p.sprite()
