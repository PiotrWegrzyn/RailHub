"""Mega works of fire filling their whole cell: a great iron foundry, a great glassworks and a
great steelworks, each the same trade as its big works grown grander, laid out round its yards
inside the cell's foot line (scenery.FOOT_REACH), every part at its true size against the house.

The mega foundry is an iron founders' works of soot-stained red brick: a great casting hall at
the back with three cupola furnaces at its end fed from a hoist over stacks of pig iron and coke,
a light-castings shop down one side, a crane yard between them spanned by two travelling cranes,
one tipping a great ladle into a casting pit and the other carrying a new bell, a pattern shop
and stores, a front office with a bell-cote over its clock, and a siding where castings are
loaded. The mega glassworks rises round two English glass cones and the glasshouse between them,
with two lehrs, a three-storey warehouse and cutting shop, a batch store spilling white sand, soda
and lime, an office with a clock in its pediment and a packing yard and siding full of panes,
crates and carboys. The mega steelworks has two blast furnaces with six stoves, three stacks,
skip inclines and stock bins under a high-line trestle, a slag tip, a Bessemer shop of two bays,
a long rolling mill driven from an engine house under a tall chimney, general offices under a
clock tower and a siding of hot-metal cars, ingots and rails."""

import math
import random
from collections.abc import Callable

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import _rod3
from railroads.ui.pixel.art.bakeries import _figure, _horse, _siding, _wheel
from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    BLACK_SAND,
    CREAM_GLAZE,
    FURNACE_GLOW,
    MOLTEN,
    MOULDING_SAND,
    SOOTED_BRICK,
    _craft_bell,
    _craft_cogwheel,
    _craft_cupola,
    _craft_flasks,
    _craft_mound,
    _craft_pipes,
    _craft_smoke,
    _craft_wheelset,
)
from railroads.ui.pixel.art.grand_fire import (
    _fire_casting_hall,
    _fire_casting_pit,
    _fire_crane_rail,
    _fire_gantry,
    _fire_gantry_leg,
    _fire_great_ladle,
    _fire_hung_bell,
    _fire_siding,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _brickwork,
    _hall,
    _ledge,
    _pane,
    _rod,
    _tiles_on,
)
from railroads.ui.pixel.art.industry import (
    GLASS_AMBER,
    GLASS_AQUA,
    GLASS_BRICK,
    GLASS_COBALT,
    GLASS_GREEN,
    GLASS_RUBY,
    GLASS_SEA,
    GOODS_CRATE,
    STEEL_BRICK,
    STEEL_COKE,
    STEEL_LIME,
    STEEL_ORE,
    _girders,
    _glass_baskets,
    _glass_carboys,
    _glass_cone,
    _glass_crates,
    _glass_cullet,
    _glass_heap,
    _glass_house,
    _glass_lehr,
    _glass_packing,
    _glass_panes,
    _glass_roof,
    _steel_bessemer,
    _steel_bins,
    _steel_cooling_bed,
    _steel_dust_catcher,
    _steel_flat,
    _steel_furnace,
    _steel_hopper,
    _steel_hot_blast,
    _steel_hot_car,
    _steel_incline,
    _steel_ingots,
    _steel_pile,
    _steel_shed,
    _steel_siding,
    _steel_slag,
    _steel_stack,
    _steel_stock,
    _steel_stove,
    _steel_teeming,
    _steel_trestle,
    _tall_chimney,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, Top, along_hex, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _gable_across, _iso

M = METRE

type Block = tuple[float, float, float, float]
type Ground = list[tuple[float, float]]

# The line a whole-cell works' foot must stay inside (scenery.FOOT_REACH of the way out to each
# edge), in units of the sprite at house scale: half its width and how far its top corner stands
# above the middle.
MFIRE_HALF = 31.0
MFIRE_TOP = 17.89

MFIRE_STONE: RGB = (214, 200, 170)
MFIRE_SASH: RGB = (236, 232, 220)
MFIRE_GLASS: RGB = (62, 74, 92)
MFIRE_DOOR: RGB = (64, 52, 44)
MFIRE_GREEN_DOOR: RGB = (52, 78, 62)
MFIRE_DIAL: RGB = (244, 240, 226)
MFIRE_GILT: RGB = (214, 172, 66)
MFIRE_HANDS: RGB = (30, 28, 30)
MFIRE_SLEEPER: RGB = (86, 66, 50)
MFIRE_WAGON: RGB = (118, 72, 52)
MFIRE_IRON: RGB = (52, 50, 54)


# The cell and its ground.


def _mfire_hexagon(share: float = 1.0) -> Ground:
    """The cell's foot line drawn `share` of the way out, as corners (u, v) in metres round the
    anchor: back, right top, right bottom, front, left bottom and left top."""
    half, top = MFIRE_HALF * share, MFIRE_TOP * share
    corners = ((0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2))
    corners += ((-half, -top / 2),)
    return along_hex(((x + 2 * y) / M / 2, (x - 2 * y) / M / 2) for x, y in corners)


def _mfire_clip(shape: Ground, edge: Ground) -> Ground:
    """`shape` cut to the convex outline `edge`."""
    ring = list(zip(edge, edge[1:] + edge[:1], strict=True))
    turn = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in ring) > 0 else -1

    def side(q: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return turn * ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]))

    out = list(shape)
    for a, b in ring:
        given, out = out, []
        for q0, q1 in zip(given, given[1:] + given[:1], strict=True):
            s0, s1 = side(q0, a, b), side(q1, a, b)
            if s0 >= 0:
                out.append(q0)
            if (s0 >= 0) != (s1 >= 0):
                t = s0 / (s0 - s1)
                out.append((q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t))
        if not out:
            break
    return out


def _mfire_yard(
    p: Painter, f: Frame, shape: Ground, surface: str, seed: int, fray: float = 0.8
) -> None:
    """Lays `surface` over `shape` (u, v in metres), cut to the cell a little inside its foot line
    so the frayed edge stays off the road."""
    inside = _mfire_clip(shape, _mfire_hexagon(0.93))
    if len(inside) >= 3:
        grounds.lay_ground(p, f, inside, surface, fray=fray, seed=seed)


def _mfire_canvas(height: float, anchor: float) -> tuple[Painter, Frame]:
    """A painter for a whole-cell works, `height` units tall with its anchor `anchor` down it."""
    p = Painter(72, height, (36, anchor))
    return p, Frame(0, 0)


# Building parts in metres.


def _mfire_top(f: Frame, block: Block, z: float) -> Top:
    """The top corners of `block` (u0, u1, v0, v1) `z` up: left, front, right and back."""
    u0, u1, v0, v1 = block
    return f.at(u0, v0, z), f.at(u1, v0, z), f.at(u1, v1, z), f.at(u0, v1, z)


def _mfire_roof(
    p: Painter,
    f: Frame,
    block: Block,
    eave: float,
    rise: float,
    roof: RGB,
    wall: RGB,
    rng: random.Random,
    along_u: bool = True,
    cover: str = "slate",
) -> None:
    """A pitched roof of `cover` on `block` from `eave` up `rise`, its ridge along u (a gable on
    the shaded end) or along v (a gable on the lit end), its courses on the planes in view."""
    u0, u1, v0, v1 = block
    top = _mfire_top(f, block, eave)
    if along_u:
        p.gable(top, rise * M, roof, wall)
        half = (v1 - v0) / 2
        slope = Slope(
            (u0, v0, eave), (1, 0), (0, 1), rise / half, u1 - u0, ((0, half), (u1 - u0, half))
        )
        _tiles_on(p, f, slope, roof, cover, rng)
        return
    _gable_across(p, top, rise * M, roof, wall)
    half = (u1 - u0) / 2
    slope = Slope(
        (u1, v0, eave), (0, 1), (-1, 0), rise / half, v1 - v0, ((0, half), (v1 - v0, half))
    )
    _tiles_on(p, f, slope, shade(roof, 0.72), cover, rng)


def _mfire_skylights(
    p: Painter, f: Frame, block: Block, eave: float, rise: float, count: int
) -> None:
    """`count` glazed skylights let into the plane in view of a roof along v on `block`, framed
    in dark bars and glinting."""
    u0, u1, v0, v1 = block
    half = (u1 - u0) / 2
    length = v1 - v0
    for k in range(count):
        a0 = length * (k + 0.2) / count
        a1 = length * (k + 0.8) / count
        b0, b1 = half * 0.25, half * 0.75
        corners = [(u1 - b0, v0 + a0), (u1 - b0, v0 + a1), (u1 - b1, v0 + a1), (u1 - b1, v0 + a0)]
        pts = [f.at(u, v, eave + rise * (u1 - u) / half + 0.04) for u, v in corners]
        p.polygon(pts, (150, 186, 206), (60, 64, 72))
        mid = (a0 + a1) / 2
        _rod3(
            p,
            f,
            (u1 - b0, v0 + mid, eave + rise * b0 / half + 0.05),
            (u1 - b1, v0 + mid, eave + rise * b1 / half + 0.05),
            0.06,
            (70, 74, 84),
        )
        _rod3(
            p,
            f,
            (u1 - b0 - 0.2, v0 + a0 + 0.3, eave + rise * (b0 + 0.2) / half + 0.06),
            (u1 - b0 - 0.2, v0 + mid - 0.3, eave + rise * (b0 + 0.2) / half + 0.06),
            0.08,
            (236, 246, 250),
        )


def _mfire_astride(eave: float, rise: float, half: float, wide: float) -> float:
    """How high the foot of a ventilator or lantern `wide` metres either side of a ridge stands, so
    it sits down on the roof planes `rise` over a half span of `half` rather than floating."""
    return eave + rise * (1 - wide / half) - 0.1


def _mfire_walls(
    p: Painter,
    f: Frame,
    block: Block,
    high: float,
    brick: RGB,
    rng: random.Random,
    plinth: RGB | None = None,
    courses: tuple[float, ...] = (),
    dressing: RGB = MFIRE_STONE,
) -> tuple[Face, Face]:
    """The brick walls of `block` up to `high`: courses of brick, a darker plinth and a string
    course of `dressing` at each of `courses`. Returns the lit and shaded walls."""
    u0, u1, v0, v1 = block
    lit, side = _hall(p, f, block, 0, high, brick, None)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _brickwork(p, Wall(face, length, high), 0, high, brick, rng)
        _pane(p, face, 0, length, 0, 0.6, plinth or shade(brick, 0.72))
        for z in courses:
            _pane(p, face, 0, length, z - 0.16, z + 0.1, dressing)
    return lit, side


def _mfire_window(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    z0: float,
    z1: float,
    glass: RGB = MFIRE_GLASS,
    dressing: RGB = MFIRE_STONE,
    arched: bool = True,
) -> None:
    """A window `wide` across about `s` along `face` from its sill at `z0` up to `z1`: round
    headed under an arch of `dressing` or square under a lintel, with glazing bars and a stone
    sill."""
    half = wide / 2

    def outline(h: float, top: float, foot: float) -> list[Point]:
        if not arched:
            return [
                face.at(s - h, foot),
                face.at(s + h, foot),
                face.at(s + h, top),
                face.at(s - h, top),
            ]
        spring = top - h
        arc = [
            face.at(s + h * math.cos(t), spring + h * math.sin(t) * 0.95)
            for t in [k * math.pi / 8 for k in range(9)]
        ]
        return [face.at(s - h, foot), face.at(s + h, foot), *arc]

    p.polygon(outline(half + 0.22, z1 + 0.22, z0), face.tone(dressing, 0.95))
    p.polygon(outline(half, z1, z0), face.tone(glass))
    bar = face.tone(shade(glass, 1.7))
    _rod(p, face, (s, z0), (s, z1 - (half if arched else 0) * 0.3), 0.07, shade(glass, 1.7))
    z = z0 + 0.55
    while z < z1 - half * (1 if arched else 0.2):
        _bar(p, face.at(s - half, z), face.at(s + half, z), 0.05 * M, bar)
        z += 0.6
    _ledge(p, face, s - half - 0.15, s + half + 0.15, z0, 0.14, 0.12, dressing)


def _mfire_mill_window(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    z0: float,
    z1: float,
    glass: RGB = MFIRE_GLASS,
    dressing: RGB = MFIRE_STONE,
) -> None:
    """A wide works window `wide` across about `s` along `face` from its sill at `z0` up to `z1`:
    a shallow segmental head of brick voussoirs, a cast-iron frame of many small panes, a few of
    them opened, and a stone sill."""
    half = wide / 2
    rise = wide * 0.12

    def outline(h: float, top: float) -> list[Point]:
        head = [
            face.at(s + h * (1 - 2 * k / 8), top - rise + rise * math.sin(math.pi * k / 8))
            for k in range(9)
        ]
        return [face.at(s - h, z0), face.at(s + h, z0), *head]

    p.polygon(outline(half + 0.16, z1 + 0.28), face.tone(shade(dressing, 0.92)))
    p.polygon(outline(half, z1), face.tone(glass))
    bar = shade(glass, 1.75)
    cols = max(2, round(wide / 0.42))
    for k in range(1, cols):
        t = s - half + wide * k / cols
        _rod(p, face, (t, z0), (t, z1 - rise * 0.3), 0.05, bar)
    z = z0 + 0.4
    while z < z1 - rise:
        _rod(p, face, (s - half, z), (s + half, z), 0.05, bar)
        z += 0.4
    _pane(
        p,
        face,
        s - half + wide / cols * 0.15,
        s - half + wide / cols * 0.85,
        z0 + 0.45,
        z0 + 0.75,
        shade(glass, 1.4),
    )
    _ledge(p, face, s - half - 0.12, s + half + 0.12, z0, 0.14, 0.12, dressing)


def _mfire_door(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    high: float,
    leaf: RGB = MFIRE_DOOR,
    dressing: RGB = MFIRE_STONE,
    glow: RGB | None = None,
) -> None:
    """A round-headed doorway `wide` across and `high` about `s` along `face`: an arch of
    `dressing`, the opening dark or glowing with `glow`, and if dark a pair of boarded leaves."""
    half = wide / 2
    spring = high - half

    def arch(h: float, top_extra: float) -> list[Point]:
        arc = [
            face.at(s + h * math.cos(t), spring + top_extra + h * math.sin(t))
            for t in [k * math.pi / 8 for k in range(9)]
        ]
        return [face.at(s - h, 0), face.at(s + h, 0), *arc]

    p.polygon(arch(half + 0.3, 0.05), face.tone(dressing, 0.95))
    p.polygon(arch(half, 0), face.tone(glow or (36, 30, 30)))
    if glow is None:
        _pane(p, face, s - half + 0.1, s - 0.05, 0, spring, leaf)
        _pane(p, face, s + 0.05, s + half - 0.1, 0, spring, leaf, k=0.85)
        for z in (0.6, spring - 0.6):
            _rod(p, face, (s - half + 0.15, z), (s + half - 0.15, z), 0.08, shade(leaf, 0.7))


def _mfire_clock(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """A clock `r` metres round on `face` at (s, z): a gilt ring round a white dial with hour
    marks and black hands at ten to two."""
    steps = [k * 2 * math.pi / 20 for k in range(20)]
    p.polygon(
        [face.at(s + (r + 0.12) * math.cos(t), z + (r + 0.12) * math.sin(t), 0.05) for t in steps],
        face.tone(MFIRE_GILT),
    )
    p.polygon(
        [face.at(s + r * math.cos(t), z + r * math.sin(t), 0.06) for t in steps],
        face.tone(MFIRE_DIAL, 1.05),
    )
    for k in range(12):
        t = k * math.pi / 6
        a = face.at(s + 0.78 * r * math.cos(t), z + 0.78 * r * math.sin(t), 0.07)
        b = face.at(s + 0.92 * r * math.cos(t), z + 0.92 * r * math.sin(t), 0.07)
        _bar(p, a, b, 0.05 * M, MFIRE_HANDS)
    centre = face.at(s, z, 0.08)
    _bar(p, centre, face.at(s - 0.42 * r, z + 0.35 * r, 0.08), 0.09 * M, MFIRE_HANDS)
    _bar(p, centre, face.at(s + 0.5 * r, z + 0.55 * r, 0.08), 0.06 * M, MFIRE_HANDS)


def _mfire_chimney(p: Painter, f: Frame, u: float, v: float, z: float, brick: RGB) -> None:
    """A brick chimney stack 0.9 m square standing on a roof at (u, v) up to `z`, with a pot."""
    _hall(p, f, (u - 0.45, u + 0.45, v - 0.45, v + 0.45), z - 2.2, z, brick, shade(brick, 0.8))
    _hall(p, f, (u - 0.55, u + 0.55, v - 0.55, v + 0.55), z - 0.25, z, shade(brick, 0.9), None)
    x, y = f.at(u, v, z)
    p.polygon(
        [
            (x - 0.18 * M, y),
            (x + 0.18 * M, y),
            (x + 0.14 * M, y - 0.5 * M),
            (x - 0.14 * M, y - 0.5 * M),
        ],
        (176, 98, 66),
    )


def _mfire_man(
    p: Painter, f: Frame, u: float, v: float, coat: RGB = (60, 58, 62), facing: int = 1, **look
) -> None:
    """A works hand in a cap at (u, v)."""
    _figure(p, f, u, v, coat, head=look.pop("head", "cap"), facing=facing, **look)


def _mfire_siding(
    p: Painter, f: Frame, v: float, u0: float, u1: float, buffer: bool = True
) -> None:
    """A standard-gauge siding along u at `v` from `u0` to `u1`, ending at a buffer stop at `u1`."""
    _fire_siding(p, f.at(u0, v), f.at(u1, v))
    if buffer:
        _hall(
            p, f, (u1, u1 + 0.5, v - 1.2, v + 1.2), 0, 0.9, MFIRE_SLEEPER, shade(MFIRE_SLEEPER, 1.1)
        )
        for dv in (-0.72, 0.72):
            x, y = f.at(u1 - 0.05, v + dv, 0.6)
            p.ellipse(x - 0.16 * M, y - 0.16 * M, x + 0.16 * M, y + 0.16 * M, (196, 60, 48))


def _mfire_flat_wagon(
    p: Painter, f: Frame, u: float, v: float, body: RGB = MFIRE_WAGON, long: float = 6.4
) -> float:
    """A four-wheeled flat wagon `long` m along u with its middle on (u, v) of a siding: a planked
    deck on a dark frame, low drop sides, spoked wheels and buffers. Returns its deck height."""
    deck = 1.3
    half = long / 2
    for du in (-half + 1.2, half - 1.2):
        _wheel(p, f, (u + du, v + 0.75, 0.48), 0.48, (70, 66, 64))
    _hall(p, f, (u - half, u + half, v - 1.1, v + 1.1), 0.75, deck - 0.2, MFIRE_IRON, None)
    lit, side = _hall(
        p, f, (u - half, u + half, v - 1.2, v + 1.2), deck - 0.2, deck, body, shade(body, 1.15)
    )
    for face, length in ((lit, long), (side, 2.4)):
        k = 0.6
        while k < length:
            _rod(p, face, (k, deck - 0.2), (k, deck), 0.04, shade(body, 0.7))
            k += 0.6
    for du in (-half + 1.2, half - 1.2):
        _wheel(p, f, (u + du, v - 0.75, 0.48), 0.48, (70, 66, 64))
    for du in (-half - 0.25, half + 0.25):
        x, y = f.at(u + du, v - 0.6, 1.0)
        p.blob(x - 0.18 * M, y - 0.18 * M, x + 0.18 * M, y + 0.18 * M, (40, 38, 40))
    return deck


def _mfire_dray(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    load: Callable[[float], None],
    horse: RGB = (92, 64, 44),
) -> None:
    """A heavy four-wheeled dray 4 m long at (u, v) facing +u with its horse in the shafts:
    a planked bed on iron-tyred wheels, carrying whatever `load` draws on its bed's height."""
    long, half, bed = 4.0, 0.95, 1.0
    for du in (0.6, long - 0.6):
        _wheel(p, f, (u + du, v + half, 0.6), 0.6, (96, 70, 48))
    _hall(
        p,
        f,
        (u, u + long, v - half, v + half),
        bed - 0.18,
        bed,
        (130, 96, 64),
        shade((130, 96, 64), 1.12),
    )
    load(bed)
    for du in (0.6, long - 0.6):
        _wheel(p, f, (u + du, v - half - 0.05, 0.6), 0.6, (96, 70, 48))
    for dv in (-0.45, 0.45):
        _rod3(p, f, (u + long, v + dv, 0.95), (u + long + 2.1, v + dv, 1.05), 0.07, (110, 82, 56))
    _horse(p, f, u + long + 1.75, v, horse, socks=True)


# The mega foundry.

FOUNDRY_ROOF: RGB = (74, 80, 94)
FOUNDRY_PIG: RGB = (96, 84, 80)
FOUNDRY_COKE: RGB = (58, 58, 64)
FOUNDRY_TIMBER: RGB = (120, 92, 64)

# The great casting hall (u0, u1, v0, v1), the light-castings shop down the left, the pattern shop
# on the right, the office at the front corner and the cupolas' feet.
FOUNDRY_HALL: Block = (-20.0, 7.5, 14.0, 23.5)
FOUNDRY_SHOP: Block = (-24.0, -15.5, -13.0, 10.0)
FOUNDRY_PATTERN: Block = (15.0, 22.0, -14.0, 2.5)
FOUNDRY_OFFICE: Block = (9.0, 21.0, -23.0, -16.0)
FOUNDRY_CUPOLAS = ((12.0, 21.0), (12.0, 16.6), (12.0, 12.2))


def _foundry_shop(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The light-castings shop: a long hall of soot-stained red brick with its ridge running back
    from its lit gable, a louvred ventilator along it, round-headed windows glowing dimly from
    within, and on its long shaded side two great doors open on the glow of moulds being poured."""
    u0, u1, v0, v1 = block
    high, rise = 7.0, 3.6
    lit, side = _mfire_walls(
        p, f, block, high, SOOTED_BRICK, rng, courses=(2.9,), dressing=shade(CREAM_GLAZE, 0.9)
    )
    soot = shade(SOOTED_BRICK, 0.6)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, length, 0.6, 1.4, soot)
    width = u1 - u0
    for s in (2.0, width / 2, width - 2.0):
        _mfire_window(
            p,
            lit,
            s,
            1.3,
            1.6,
            5.9 if s != width / 2 else 6.3,
            shade(FURNACE_GLOW, 0.9),
            CREAM_GLAZE,
        )
    length = v1 - v0
    doors = (length * 0.3, length * 0.72)
    s = 1.8
    while s < length - 1.0:
        if all(abs(s - d) > 2.6 for d in doors):
            _mfire_window(p, side, s, 1.2, 1.7, 5.6, shade(FURNACE_GLOW, 0.8), CREAM_GLAZE)
        s += 2.6
    for d in doors:
        _mfire_door(p, side, d, 3.4, 5.2, glow=(214, 110, 48))
        x, y = side.at(d, 1.0, 0.1)
        p.soft([(x - 1.6 * M, y - 2.6 * M, x + 1.6 * M, y + 0.6 * M)], (255, 186, 90), 0.55, 0.7)
        p.blob(x - 0.5 * M, y - 0.2 * M, x + 0.5 * M, y + 0.15 * M, MOLTEN)
        x, y = f.at(u1 + 1.6, v0 + d, 0)
        p.soft([(x - 2.4 * M, y - 1.0 * M, x + 2.4 * M, y + 1.2 * M)], (255, 166, 76), 0.3, 0.9)
    _mfire_roof(p, f, block, high, rise, FOUNDRY_ROOF, SOOTED_BRICK, rng, along_u=False)
    mid = (u0 + u1) / 2
    vent = (mid - 0.8, mid + 0.8, v0 + length * 0.18, v1 - length * 0.18)
    vlit, vside = _hall(
        p,
        f,
        vent,
        _mfire_astride(high, rise, width / 2, 0.8),
        high + rise + 1.0,
        shade(SOOTED_BRICK, 0.8),
        None,
    )
    for face, size in ((vlit, 1.6), (vside, vent[3] - vent[2])):
        for k in range(3):
            z = high + rise - 0.2 + 0.36 * k
            _rod(p, face, (0.05, z), (size - 0.05, z), 0.12, (40, 34, 34))
    _mfire_roof(p, f, vent, high + rise + 1.0, 0.6, FOUNDRY_ROOF, SOOTED_BRICK, rng, along_u=False)
    x, y = lit.at(width / 2, high + rise * 0.55, 0.05)
    p.ellipse(x - 0.55 * M, y - 0.55 * M, x + 0.55 * M, y + 0.55 * M, shade(CREAM_GLAZE, 0.9))
    p.blob(x - 0.35 * M, y - 0.35 * M, x + 0.35 * M, y + 0.35 * M, (60, 40, 34))


def _foundry_pattern(p: Painter, x: float, y: float, r: float, wood: RGB) -> None:
    """A wooden pattern for a wheel casting `r` across, leant on edge at (x, y): a disc of pale
    varnished pine with a darker rim and boss and its spokes picked out."""
    cy = y - r
    p.ellipse(x - 0.5 * r, cy - r, x + 0.5 * r, cy + r, shade(wood, 0.78))
    p.ellipse(x - 0.42 * r, cy - 0.92 * r, x + 0.38 * r, cy + 0.92 * r, wood)
    for k in range(3):
        t = k * math.pi / 3
        _bar(
            p,
            (x - 0.32 * r * math.cos(t), cy - 0.75 * r * math.sin(t)),
            (x + 0.32 * r * math.cos(t), cy + 0.75 * r * math.sin(t)),
            0.12 * r,
            shade(wood, 0.82),
        )
    p.blob(x - 0.12 * r, cy - 0.2 * r, x + 0.12 * r, cy + 0.2 * r, shade(wood, 0.6))


def _foundry_pattern_shop(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The pattern shop, where the wooden patterns for every casting are made: a long low shop of
    red brick lit by skylights along its slate roof over the joiners' benches, round-headed
    windows down its side, a wide door with wooden patterns leant beside it, and a stores loft
    over its far end with a loading door under a timber hoist beam."""
    u0, u1, v0, v1 = block
    high = 5.0
    brick = (162, 82, 60)
    lit, side = _mfire_walls(
        p, f, block, high, brick, rng, courses=(high - 0.3,), dressing=shade(CREAM_GLAZE, 0.92)
    )
    width, length = u1 - u0, v1 - v0
    for s in (1.6, width / 2, width - 1.6):
        _mfire_window(p, lit, s, 1.0, 1.3, 3.9, dressing=shade(CREAM_GLAZE, 0.92))
    door = length * 0.4
    s = 1.8
    while s < length - 1.2:
        if abs(s - door) > 2.0:
            _mfire_window(p, side, s, 1.0, 1.3, 3.9, dressing=shade(CREAM_GLAZE, 0.92))
        s += 2.2
    _mfire_door(p, side, door, 2.6, 3.6, MFIRE_GREEN_DOOR, shade(CREAM_GLAZE, 0.92))
    loft = (u0, u1, v1 - 5.0, v1)
    ll, ls = _hall(p, f, loft, high, high + 3.0, brick, None)
    _brickwork(p, Wall(ls, 5.0, high + 3.0), high, high + 3.0, brick, rng)
    _pane(p, ll, 0, width, high + 2.7, high + 3.0, shade(CREAM_GLAZE, 0.92))
    _pane(p, ls, 0, 5.0, high + 2.7, high + 3.0, shade(CREAM_GLAZE, 0.92))
    _pane(p, ls, 1.8, 3.2, high + 0.1, high + 2.5, (40, 34, 32))
    _pane(p, ls, 1.8, 2.5, high + 0.1, high + 2.5, MFIRE_GREEN_DOOR)
    _mfire_roof(p, f, loft, high + 3.0, 2.6, FOUNDRY_ROOF, brick, rng)
    beam, end = ls.at(2.5, high + 3.2, 0), ls.at(2.5, high + 3.2, 1.6)
    _bar(p, beam, end, 0.24 * M, FOUNDRY_TIMBER)
    _bar(p, end, ls.at(2.5, high - 0.4, 1.5), 0.04 * M, (40, 36, 34))
    _mfire_chimney(p, f, u0 + 1.5, v1 - 1.2, high + 3.0 + 2.2, brick)
    shop = (u0, u1, v0, v1 - 5.0)
    _mfire_roof(p, f, shop, high, 2.8, FOUNDRY_ROOF, brick, rng, along_u=False)
    _mfire_skylights(p, f, shop, high, 2.8, 3)
    for k, (dv, wood) in enumerate(((door + 2.4, (204, 164, 108)), (door + 3.3, (188, 140, 88)))):
        x, y = side.at(dv, 0, 0.3)
        _foundry_pattern(p, x, y, (1.0 - 0.2 * k) * M, wood)


def _foundry_office(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The founders' office at the front: two storeys of red brick with cream stone dressings
    under a slate roof, sash windows, a pedimented doorcase over steps, and over its middle a
    gabled bell-cote with a clock in its face and one of the works' own bells hung in its arch."""
    u0, u1, v0, v1 = block
    high, rise = 7.0, 3.0
    brick = (172, 76, 58)
    lit, side = _mfire_walls(p, f, block, high, brick, rng, courses=(3.4, high - 0.25))
    width, depth = u1 - u0, v1 - v0
    mid = width / 2
    for s in (1.4, 3.3, mid + 2.5, mid + 4.4):
        for z0, z1 in ((1.0, 2.8), (4.2, 6.0)):
            _mfire_window(p, lit, s, 1.0, z0, z1, arched=False)
            _pane(p, lit, s - 0.5, s + 0.5, (z0 + z1) / 2 - 0.04, (z0 + z1) / 2 + 0.04, MFIRE_SASH)
    for s in (1.6, depth - 1.6):
        for z0, z1 in ((1.0, 2.8), (4.2, 6.0)):
            _mfire_window(p, side, s, 1.0, z0, z1, arched=False)
    _mfire_window(p, lit, mid, 1.2, 4.2, 6.2)
    for k in range(4):
        _hall(
            p,
            f,
            (u0 + mid - 1.5 - 0.1 * k, u0 + mid + 1.5 + 0.1 * k, v0 - 1.2 + 0.3 * k, v0),
            0,
            0.18 * (k + 1),
            MFIRE_STONE,
            shade(MFIRE_STONE, 1.08),
        )
    _mfire_door(p, lit, mid, 1.4, 2.9, MFIRE_GREEN_DOOR)
    for side_s in (mid - 1.05, mid + 1.05):
        _pane(p, lit, side_s - 0.18, side_s + 0.18, 0.7, 3.2, MFIRE_STONE, 0.12)
    pediment = [lit.at(mid - 1.4, 3.2, 0.18), lit.at(mid + 1.4, 3.2, 0.18), lit.at(mid, 3.9, 0.18)]
    p.polygon(pediment, shade(MFIRE_STONE, 1.05), shade(MFIRE_STONE, 0.6))
    _mfire_roof(p, f, block, high, rise, FOUNDRY_ROOF, brick, rng)
    for du in (1.0, width - 1.0):
        _mfire_chimney(p, f, u0 + du, v0 + depth / 2, high + rise + 0.6, brick)
    cote = (u0 + mid - 1.3, u0 + mid + 1.3, v0 - 0.2, v0 + 1.6)
    cl, _ = _hall(p, f, cote, high - 0.3, high + 3.6, MFIRE_STONE, None)
    _mfire_clock(p, cl, 1.3, high + 1.0, 0.75)
    arch = [
        cl.at(1.3 + 0.55 * math.cos(t), high + 2.6 + 0.55 * math.sin(t), 0.02)
        for t in [k * math.pi / 8 for k in range(9)]
    ]
    p.polygon([cl.at(0.75, 1.95 + high, 0.02), cl.at(1.85, 1.95 + high, 0.02), *arch], (40, 34, 32))
    _craft_bell(p, *cl.at(1.3, high + 1.95, 0.6))
    _gable_across(p, _mfire_top(f, cote, high + 3.6), 1.2 * M, FOUNDRY_ROOF, MFIRE_STONE)
    x, y = f.at(u0 + mid, v0 + 0.7, high + 4.8)
    _bar(p, (x, y), (x, y - 1.2 * M), 0.08 * M, MFIRE_IRON)
    _bar(p, (x - 0.5 * M, y - 0.9 * M), (x + 0.6 * M, y - 1.0 * M), 0.08 * M, MFIRE_GILT)


def _foundry_pig_iron(p: Painter, f: Frame, u: float, v: float, layers: int) -> None:
    """A stack of pig iron at (u, v), 1.6 m square: layers of rough grey bars laid crosswise in
    turn, each layer's bar ends showing as a row of dark notches on the walls in view."""
    for k in range(layers):
        z0, z1 = 0.24 * k, 0.24 * (k + 1)
        lit, side = _hall(
            p,
            f,
            (u - 0.8, u + 0.8, v - 0.8, v + 0.8),
            z0,
            z1,
            shade(FOUNDRY_PIG, 0.94 + 0.06 * (k % 2)),
            shade(FOUNDRY_PIG, 1.25),
        )
        ends, along = (lit, side) if k % 2 else (side, lit)
        for s in (0.25, 0.65, 1.05, 1.45):
            _pane(p, ends, s - 0.12, s + 0.12, z0 + 0.04, z1 - 0.04, shade(FOUNDRY_PIG, 0.55))
        _rod(p, along, (0.05, z1 - 0.02), (1.55, z1 - 0.02), 0.05, shade(FOUNDRY_PIG, 1.35))
    top = 0.24 * layers
    for s in (-0.4, 0.0, 0.4):
        a, b = (
            ((u - 0.75, v + s), (u + 0.75, v + s))
            if layers % 2
            else ((u + s, v - 0.75), (u + s, v + 0.75))
        )
        _rod3(p, f, (*a, top), (*b, top), 0.04, shade(FOUNDRY_PIG, 0.6))


def _foundry_hoist(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """A lift that raises iron and coke to the cupolas' charging floor: a tall iron frame tower
    braced across, a cage at its foot loaded with a barrow, and a sheave at its head."""
    legs = [(u - 1.0, v - 1.0), (u + 1.0, v - 1.0), (u + 1.0, v + 1.0), (u - 1.0, v + 1.0)]
    for a, b in ((legs[3], legs[0]), (legs[0], legs[1]), (legs[1], legs[2])):
        for z0 in range(0, int(high) - 1, 2):
            _rod3(p, f, (*a, z0), (*b, z0 + 2), 0.08, shade(MFIRE_IRON, 1.4))
            _rod3(p, f, (*b, z0), (*a, z0 + 2), 0.08, shade(MFIRE_IRON, 1.2))
    for q in legs:
        _rod3(p, f, (*q, 0), (*q, high), 0.2, MFIRE_IRON)
    _hall(p, f, (u - 0.8, u + 0.8, v - 0.8, v + 0.8), 0, 1.6, (96, 80, 62), None)
    _hall(
        p,
        f,
        (u - 1.1, u + 1.1, v - 1.1, v + 1.1),
        high,
        high + 0.3,
        MFIRE_IRON,
        shade(MFIRE_IRON, 1.3),
    )
    x, y = f.at(u, v, high + 1.0)
    p.ellipse(x - 0.6 * M, y - 0.6 * M, x + 0.6 * M, y + 0.6 * M, MFIRE_IRON)
    p.blob(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, shade(MFIRE_IRON, 1.6))


def _foundry_bell_load(p: Painter, f: Frame, u: float, v: float) -> Callable[[float], None]:
    """What a dray carries to the siding: a new bell lashed upright on its bed."""

    def load(bed: float) -> None:
        x, y = f.at(u, v, bed)
        _craft_bell(p, x, y + 0.2 * M)

    return load


def mega_foundry() -> Sprite:
    """A great iron foundry filling its cell, all of soot-stained red brick under slate: at the
    back the great casting hall, its louvred monitor along the ridge, arched windows glowing and
    two great doors open on ladles pouring; at its end three riveted cupola furnaces on their
    charging floors, tapping and throwing sparks, fed by a lift tower from stacks of pig iron and a
    heap of coke; down the left a light-castings shop, its doors glowing on moulds being poured;
    a crane yard between them spanned by two travelling cranes on rails, one tipping a great ladle
    into a casting pit, white-hot and throwing sparks, the other carrying a new bell, over a yard
    of castings, a flywheel on edge, bells, wheels, girders and pipes; heaps of moulding sand and
    stacked moulding boxes; a pattern shop and stores with a hoist on the right; the founders'
    office at the front under a bell-cote with a clock and a bell; and a siding where a dray brings
    a bell to wagons being loaded with castings."""
    rng = random.Random(1709)
    p, f = _mfire_canvas(58, 38)
    _mfire_yard(p, f, [(-14.0, -2.0), (14.0, -2.0), (14.5, 13.5), (-14.5, 13.5)], "cinders", 4)
    _mfire_yard(
        p, f, [(-15.5, -14.0), (8.0, -16.0), (14.0, -10.0), (14.0, 0.0), (-15.5, 0.0)], "cinders", 5
    )
    _mfire_yard(p, f, [(8.0, 8.0), (23.0, 8.0), (23.0, 25.0), (8.0, 25.0)], "cinders", 6)
    _mfire_yard(p, f, [(-22.0, -24.5), (8.0, -24.5), (8.0, -16.0), (-22.0, -16.0)], "setts", 7)
    _mfire_yard(
        p, f, [(8.5, -25.0), (21.5, -25.0), (21.5, -23.0), (8.5, -23.0)], "flagstones", 8, 0.4
    )

    hall = FOUNDRY_HALL
    _fire_casting_hall(
        p,
        *f.at((hall[0] + hall[1]) / 2, (hall[2] + hall[3]) / 2),
        (hall[1] - hall[0]) * M,
        (hall[3] - hall[2]) * M,
        9.5 * M,
        (0.3, 0.68),
    )
    _foundry_hoist(p, f, 17.0, 19.5, 8.5)
    _steel_pile(p, *f.at(17.5, 14.0), 2.6 * M, 2.0 * M, FOUNDRY_COKE, 3)
    for u, v in FOUNDRY_CUPOLAS:
        _craft_cupola(p, *f.at(u, v))
    _rod3(p, f, (14.2, 20.4, 6.6), (16.0, 19.5, 8.5), 0.5, FOUNDRY_TIMBER)
    for k, (u, v) in enumerate(((20.5, 9.5), (17.0, 8.0), (20.0, 6.0), (16.5, 4.8))):
        _foundry_pig_iron(p, f, u, v, 5 - k % 2)
    _mfire_man(p, f, 18.5, 10.5, (64, 60, 58), facing=-1)

    _foundry_shop(p, f, FOUNDRY_SHOP, rng)

    for v in (11.5, 0.5):
        _fire_crane_rail(p, f.at(-13.0, v), f.at(9.5, v))
    _craft_cogwheel(p, *f.at(3.5, 9.0, 2.4), 2.2 * M, 22)
    _girders(p, *f.at(10.5, 7.6), 4, 4)
    hook = _fire_gantry(p, f.at(-5.5, 0.5), f.at(-5.5, 11.5), 8.5 * M, 0.45)
    lip = _fire_great_ladle(p, *hook, 1.3)
    _fire_casting_pit(p, *f.at(-7.0, 5.5), lip)
    _fire_gantry_leg(p, *f.at(-5.5, 0.5), 8.5 * M)
    hook = _fire_gantry(p, f.at(7.0, 0.5), f.at(7.0, 11.5), 8.5 * M, 0.55)
    _craft_bell(p, *f.at(1.0, 4.0))
    _craft_wheelset(p, *f.at(10.5, 4.5))
    _craft_wheelset(p, *f.at(12.0, 3.0))
    _craft_pipes(p, *f.at(3.0, 2.0), 4)
    _fire_hung_bell(p, *hook, 2.4 * M)
    _fire_gantry_leg(p, *f.at(7.0, 0.5), 8.5 * M)
    _mfire_man(p, f, -9.0, 3.0, (70, 62, 56), apron=(96, 70, 48))
    _mfire_man(p, f, -4.0, 6.5, (60, 58, 62), facing=-1, apron=(96, 70, 48))

    _foundry_pattern_shop(p, f, FOUNDRY_PATTERN, rng)

    for u, v, half, tall, colour in (
        (-8.5, -3.5, 1.6, 1.2, MOULDING_SAND),
        (-11.5, -8.0, 2.4, 2.0, MOULDING_SAND),
        (-13.6, -11.2, 1.8, 1.4, BLACK_SAND),
    ):
        _craft_mound(p, *f.at(u, v), half * M, tall * M, colour)
    for u, v, layers in ((-6.0, -6.0, 3), (-4.4, -7.4, 2), (-6.0, -9.0, 3), (-4.2, -10.6, 2)):
        _craft_flasks(p, *f.at(u, v), layers)
    _mfire_man(p, f, -7.6, -8.2, (66, 60, 58), facing=-1)
    _mfire_dray(p, f, -10.0, -16.0, _foundry_bell_load(p, f, -8.0, -16.0))
    _mfire_man(p, f, 3.0, -11.0, (52, 56, 70), head="bare")
    _mfire_man(p, f, 4.2, -11.6, (70, 62, 56), facing=-1)

    _mfire_siding(p, f, -20.0, -19.0, 6.0)
    deck = _mfire_flat_wagon(p, f, -13.0, -20.0)
    for du in (-1.5, 1.5):
        _craft_cogwheel(p, *f.at(-13.0 + du, -20.0, deck + 1.15), 1.1 * M, 18)
    deck = _mfire_flat_wagon(p, f, -5.5, -20.0, (96, 88, 80))
    _craft_pipes(p, *f.at(-5.5, -20.0, deck), 5)
    _mfire_man(p, f, -9.0, -22.0, (60, 58, 62))
    _mfire_man(p, f, -1.0, -17.5, (78, 66, 52), facing=-1)

    _foundry_office(p, f, FOUNDRY_OFFICE, rng)
    for u in (8.0, 22.0):
        _lamp_post(p, *f.at(u, -24.2), 4.2)
    _mfire_man(p, f, 13.0, -24.2, (40, 40, 46), head="top")
    for u, v in FOUNDRY_CUPOLAS[:2]:
        _craft_smoke(p, *f.at(u + 0.6, v, 20.0), 2.4 * M, 2)
    return p.sprite()


# The mega glassworks.

GLASSM_SAND: RGB = (232, 222, 190)
GLASSM_SODA: RGB = (240, 240, 236)
GLASSM_LIME: RGB = (210, 206, 194)
GLASSM_STRAW: RGB = (214, 186, 112)
GLASSM_ROOF: RGB = (78, 82, 94)
GLASSM_DRESSING: RGB = (232, 216, 178)

# The great cone, the second cone, the glasshouse joining them, the two lehrs, the batch house, the
# warehouse and cutting shop, the packing house and the office (u0, u1, v0, v1), and the siding.
GLASSM_CONE: tuple[float, float] = (-13.0, 15.0)
GLASSM_CONE_2: tuple[float, float] = (8.0, 20.5)
GLASSM_HOUSE: Block = (-7.2, 3.0, 11.0, 21.0)
GLASSM_LEHRS: tuple[Block, ...] = ((4.0, 18.0, 6.5, 10.5), (4.0, 18.0, 0.5, 4.5))
GLASSM_BATCH: Block = (-24.0, -17.0, -8.0, 6.0)
GLASSM_WAREHOUSE: Block = (19.0, 25.0, -8.0, 10.0)
GLASSM_PACKING: Block = (2.0, 10.0, -16.0, -10.0)
GLASSM_OFFICE: Block = (-14.0, -2.0, -24.0, -18.0)
GLASSM_SIDING = (12.5, -25.0, -6.0)


def _glassm_batch_house(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The batch house where sand, soda and lime are stored, weighed and mixed for the furnaces:
    a long brick store, its ridge running back from its lit gable, open down its long side in
    three wide arched bays, each spilling a heap of white sand, soda or lime onto the ground, and
    a mixing room over its far end lit by works windows, with a hoist door under a timber beam."""
    u0, u1, v0, v1 = block
    high = 6.4
    brick = shade(GLASS_BRICK, 1.04)
    lit, side = _mfire_walls(
        p, f, block, high, brick, rng, courses=(high - 0.3,), dressing=GLASSM_DRESSING
    )
    width, length = u1 - u0, v1 - v0
    _mfire_mill_window(p, lit, width / 2, 2.2, 1.4, 4.4, dressing=GLASSM_DRESSING)
    bays = (2.6, 6.6, 10.6)
    loads = (GLASSM_SAND, GLASSM_SODA, GLASSM_LIME)
    for d in bays:
        _mfire_door(p, side, d, 3.2, 4.4, dressing=GLASSM_DRESSING, glow=(58, 52, 50))
    for k in range(4):
        _pane(
            p,
            side,
            bays[0] - 2.0 + 4.0 * k - 0.3,
            bays[0] - 2.0 + 4.0 * k + 0.3,
            0.6,
            high - 0.3,
            shade(brick, 1.06),
        )
    _mfire_mill_window(p, side, length - 1.6, 1.6, 2.0, 4.6, dressing=GLASSM_DRESSING)
    _mfire_roof(p, f, block, high, 3.2, GLASSM_ROOF, brick, rng, along_u=False)
    for d, load in zip(bays, loads, strict=True):
        _glass_heap(p, *f.at(u1 + 0.3, v0 + d), 1.7 * M, 1.6 * M, load)
    hoist = length - 1.6
    beam, end = side.at(hoist, high + 0.7, 0), side.at(hoist, high + 0.7, 1.5)
    _bar(p, beam, end, 0.22 * M, FOUNDRY_TIMBER)
    _bar(p, end, side.at(hoist, 2.2, 1.4), 0.04 * M, (40, 36, 34))
    x, y = side.at(hoist, 2.0, 1.4)
    p.polygon(
        [
            (x - 0.35 * M, y - 0.6 * M),
            (x + 0.35 * M, y - 0.6 * M),
            (x + 0.28 * M, y),
            (x - 0.28 * M, y),
        ],
        GLASSM_STRAW,
    )
    ventilator = ((u0 + u1) / 2 - 0.7, (u0 + u1) / 2 + 0.7, v0 + length * 0.55, v1 - 1.0)
    foot = _mfire_astride(high, 3.2, width / 2, 0.7)
    vl, vs = _hall(p, f, ventilator, foot, high + 3.8, shade(brick, 0.8), None)
    for face, size in ((vl, 1.4), (vs, ventilator[3] - ventilator[2])):
        for k in range(3):
            _rod(
                p,
                face,
                (0.05, high + 2.85 + 0.3 * k),
                (size - 0.05, high + 2.85 + 0.3 * k),
                0.1,
                (40, 34, 34),
            )
    _mfire_roof(p, f, ventilator, high + 3.8, 0.5, GLASSM_ROOF, brick, rng, along_u=False)


def _glassm_warehouse(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The warehouse and cutting shop where the cooled glass comes out of the lehrs to be cut,
    ground, polished and stored: three storeys of brick, its ridge running back from its lit
    gable, rows of tall windows to light the cutters' benches, a column of loading doors up its
    long side under a cast-iron crane jib, and a lantern of glass along its ridge."""
    u0, u1, v0, v1 = block
    high, rise = 10.2, 3.4
    lit, side = _mfire_walls(
        p,
        f,
        block,
        high,
        GLASS_BRICK,
        rng,
        courses=(3.6, 6.9, high - 0.3),
        dressing=GLASSM_DRESSING,
    )
    width, length = u1 - u0, v1 - v0
    floors = ((1.0, 3.0), (4.2, 6.3), (7.4, 9.5))
    for z0, z1 in floors:
        for s in (1.5, width - 1.5):
            _mfire_mill_window(p, lit, s, 2.0, z0, z1, dressing=GLASSM_DRESSING)
    bay = length * 0.62
    s = 1.6
    while s < length - 1.2:
        if abs(s - bay) > 1.8:
            for z0, z1 in floors:
                _mfire_mill_window(p, side, s, 2.0, z0, z1, dressing=GLASSM_DRESSING)
        s += 2.8
    for z0, z1 in floors:
        _pane(p, side, bay - 0.75, bay + 0.75, z0 - 0.6, z1 + 0.2, (40, 34, 32))
        _pane(p, side, bay - 0.75, bay - 0.05, z0 - 0.6, z1 + 0.2, MFIRE_GREEN_DOOR)
        _ledge(p, side, bay - 0.9, bay + 0.9, z0 - 0.6, 0.5, 0.12, GLASSM_DRESSING)
    x, y = side.at(bay, z0 - 0.4, 0.6)
    _glass_crates(p, x - 0.3 * M, y + 0.2 * M, (GLASS_GREEN,))
    _mfire_roof(p, f, block, high, rise, GLASSM_ROOF, GLASS_BRICK, rng, along_u=False)
    mid = (u0 + u1) / 2
    lantern = (mid - 1.1, mid + 1.1, v0 + length * 0.12, v1 - length * 0.12)
    lt = _mfire_top(f, lantern, high + rise + 1.2)
    foot = _mfire_astride(high, rise, width / 2, 1.1)
    _hall(p, f, lantern, foot, high + rise + 1.2, shade(GLASS_AQUA, 0.95), None)
    _glass_roof(p, lt, 0.8 * M, 12)
    jib = side.at(bay, high + 0.6, 0.1)
    tip = side.at(bay, high + 0.9, 2.2)
    _bar(p, jib, tip, 0.18 * M, MFIRE_IRON)
    _bar(p, side.at(bay, high - 1.2, 0.1), tip, 0.12 * M, MFIRE_IRON)
    _bar(p, tip, side.at(bay, 3.2, 2.1), 0.04 * M, (36, 34, 34))
    cx, cy = side.at(bay, 2.6, 2.1)
    _glass_crates(p, cx - 0.2 * M, cy, (GLASS_AMBER,))
    for dv in (2.0, length - 2.0):
        _mfire_chimney(p, f, u0 + 1.2, v0 + dv, high + rise * 0.4 + 2.0, GLASS_BRICK)


def _glassm_office(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The glass company's office at the front: two storeys of brick with stone quoins and
    dressings under a slate roof, a pediment over its middle bay with a clock in it, round-headed
    windows on the ground floor, and over its door a fanlight of coloured glass, the works' own."""
    u0, u1, v0, v1 = block
    high, rise = 7.2, 2.8
    lit, side = _mfire_walls(
        p, f, block, high, GLASS_BRICK, rng, courses=(3.5, high - 0.25), dressing=GLASSM_DRESSING
    )
    width, depth = u1 - u0, v1 - v0
    mid = width / 2
    for face, length in ((lit, width), (side, depth)):
        for s0 in (0.0, length - 0.5):
            for z in [0.6 + 0.6 * k for k in range(11)]:
                _pane(p, face, s0, s0 + 0.5, z, z + 0.32, GLASSM_DRESSING, k=0.96)
    for s in (1.6, 3.6, width - 3.6, width - 1.6):
        _mfire_window(p, lit, s, 1.0, 1.1, 3.0, dressing=GLASSM_DRESSING)
        _mfire_window(p, lit, s, 1.0, 4.3, 6.2, dressing=GLASSM_DRESSING, arched=False)
    for s in (1.6, depth - 1.6):
        _mfire_window(p, side, s, 1.0, 1.1, 3.0, dressing=GLASSM_DRESSING)
        _mfire_window(p, side, s, 1.0, 4.3, 6.2, dressing=GLASSM_DRESSING, arched=False)
    bay = (u0 + mid - 1.8, u0 + mid + 1.8, v0 - 0.4, v0)
    bl, _ = _hall(p, f, bay, 0, high + 0.4, shade(GLASSM_DRESSING, 0.95), None)
    _mfire_door(p, bl, 1.8, 1.5, 3.0, MFIRE_GREEN_DOOR, GLASSM_DRESSING)
    colours = (GLASS_RUBY, GLASS_AMBER, GLASS_COBALT, GLASS_GREEN, GLASS_AMBER, GLASS_RUBY)
    for k, colour in enumerate(colours):
        t0, t1 = k * math.pi / 6, (k + 1) * math.pi / 6
        fan = [bl.at(1.8, 2.25, 0.02)]
        fan += [
            bl.at(1.8 + 0.72 * math.cos(t), 2.25 + 0.72 * math.sin(t), 0.02)
            for t in (t0, (t0 + t1) / 2, t1)
        ]
        p.polygon(fan, bl.tone(colour, 1.1))
    _mfire_window(p, bl, 1.8, 1.2, 4.3, 6.3, dressing=GLASSM_DRESSING)
    for k in range(3):
        _hall(
            p,
            f,
            (u0 + mid - 1.2 - 0.1 * k, u0 + mid + 1.2 + 0.1 * k, v0 - 1.4 + 0.35 * k, v0 - 0.4),
            0,
            0.18 * (k + 1),
            MFIRE_STONE,
            shade(MFIRE_STONE, 1.08),
        )
    _mfire_roof(p, f, block, high, rise, GLASSM_ROOF, GLASS_BRICK, rng)
    top = _mfire_top(f, bay, high + 0.4)
    _gable_across(p, top, 2.2 * M, GLASSM_ROOF, shade(GLASSM_DRESSING, 0.95))
    _mfire_clock(p, bl, 1.8, high + 1.05, 0.62)
    for du in (0.8, width - 0.8):
        _mfire_chimney(p, f, u0 + du, v0 + depth / 2, high + rise + 0.8, GLASS_BRICK)


def _glassm_wagon(p: Painter, f: Frame, u: float, v: float) -> None:
    """An open wagon 6 m long along v with its middle on (u, v) of a siding along v, loaded with
    crates of glass packed in straw."""
    half = 3.0
    for dv in (-1.8, 1.8):
        x, y = f.at(u - 0.75, v + dv, 0.48)
        p.ellipse(x - 0.48 * M, y - 0.48 * M, x + 0.48 * M, y + 0.48 * M, (46, 44, 46))
    _hall(p, f, (u - 1.1, u + 1.1, v - half, v + half), 0.7, 1.0, MFIRE_IRON, None)
    lit, side = _hall(p, f, (u - 1.25, u + 1.25, v - half, v + half), 1.0, 2.1, MFIRE_WAGON, None)
    for face, length in ((lit, 2.5), (side, 2 * half)):
        for z in (1.37, 1.74):
            _rod(p, face, (0, z), (length, z), 0.04, shade(MFIRE_WAGON, 0.7))
        for s in (0.1, length / 2, length - 0.1):
            _rod(p, face, (s, 1.0), (s, 2.1), 0.1, MFIRE_IRON)
    for dv in (-1.8, 1.8):
        x, y = f.at(u + 1.3, v + dv, 0.48)
        p.ellipse(x - 0.48 * M, y - 0.48 * M, x + 0.48 * M, y + 0.48 * M, (46, 44, 46))
        p.blob(x - 0.16 * M, y - 0.16 * M, x + 0.16 * M, y + 0.16 * M, (120, 118, 118))
    p.polygon(
        [
            f.at(u - 1.15, v - half + 0.1, 2.0),
            f.at(u + 1.15, v - half + 0.1, 2.0),
            f.at(u + 1.15, v + half - 0.1, 2.0),
            f.at(u - 1.15, v + half - 0.1, 2.0),
        ],
        GLASSM_STRAW,
    )
    for k, dv in enumerate((-2.0, -0.7, 0.6, 1.9)):
        for du in (-0.55, 0.55):
            if (k + (du > 0)) % 3 == 2:
                continue
            _glassm_crate(p, f, u + du, v + dv, 2.0)


def _glassm_crate(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A closed slatted crate of glass 1 by 1.2 m at (u, v) standing `z` up, straw poking out."""
    lit, side = _hall(
        p,
        f,
        (u - 0.5, u + 0.5, v - 0.6, v + 0.6),
        z,
        z + 0.8,
        GOODS_CRATE,
        shade(GOODS_CRATE, 1.12),
    )
    for face, length in ((lit, 1.0), (side, 1.2)):
        _rod(p, face, (0, z + 0.4), (length, z + 0.4), 0.06, shade(GOODS_CRATE, 0.68))
        _rod(p, face, (length / 2, z), (length / 2, z + 0.8), 0.06, shade(GOODS_CRATE, 0.68))
    x, y = f.at(u - 0.2, v, z + 0.8)
    p.blob(x - 0.25 * M, y - 0.12 * M, x + 0.2 * M, y + 0.06 * M, GLASSM_STRAW)


def _glassm_crate_load(p: Painter, f: Frame, u: float, v: float) -> Callable[[float], None]:
    """What a dray carries out: crates of glass packed in straw."""

    def load(bed: float) -> None:
        for du, dv, dz in (
            (0.6, 0.4, 0),
            (1.8, 0.4, 0),
            (3.0, 0.4, 0),
            (0.6, -0.4, 0),
            (1.8, -0.4, 0),
            (1.2, 0.0, 0.8),
        ):
            _glassm_crate(p, f, u + du, v + dv, bed + dz)

    return load


def mega_glassworks() -> Sprite:
    """A great glassworks filling its cell, of red brick under slate: two English glass cones at
    the back, the great one 27 m high, hooped with iron and sooted at their smoking tops, their
    furnace mouths glowing with gathers of molten glass drawn out on blowpipes; between them a
    long glasshouse glazed in aqua with a glass lantern on its ridge and its arched windows
    glowing; two long lehr sheds with amber windows and aqua skylights running to a three-storey
    warehouse and cutting shop under a glass lantern, with a crane jib over its loading doors; a
    batch house down the left over heaps of white sand, soda and lime; the company's office at the
    front with a clock in its pediment and a fanlight of coloured glass; a packing house with a
    show window of coloured glass; a siding where crates packed in straw are loaded; and a yard of
    big racks of window panes glinting aqua and sea green, crates and baskets of bottles in green,
    amber and cobalt, carboys in wicker, heaps of coloured cullet, men and a dray at work."""
    rng = random.Random(1834)
    p, f = _mfire_canvas(72, 52)
    _mfire_yard(
        p,
        f,
        [(-17.0, -16.0), (11.0, -16.0), (11.0, 1.5), (2.5, 2.0), (2.5, 12.0), (-17.0, 9.0)],
        "gravel",
        21,
    )
    _mfire_yard(p, f, [(-25.0, -17.0), (-15.0, -17.0), (-15.0, -8.0), (-25.0, -8.0)], "earth", 22)
    _mfire_yard(
        p, f, [(-15.5, -25.5), (0.0, -25.5), (0.0, -24.0), (-15.5, -24.0)], "flagstones", 23, 0.4
    )
    _mfire_yard(p, f, [(11.0, -24.0), (19.0, -24.0), (19.0, 1.5), (11.0, 1.5)], "setts", 24)
    _mfire_yard(p, f, [(2.5, 12.5), (18.0, 12.5), (18.0, 16.0), (2.5, 16.0)], "gravel", 25)

    _glass_cone(p, *f.at(*GLASSM_CONE), 8 * M, 27 * M)
    hu0, hu1, hv0, hv1 = GLASSM_HOUSE
    _glass_house(
        p, *f.at((hu0 + hu1) / 2, (hv0 + hv1) / 2), ((hu1 - hu0) * M, (hv1 - hv0) * M, 7.5 * M)
    )
    _glass_cone(p, *f.at(*GLASSM_CONE_2), 7 * M, 23 * M)
    for lu0, lu1, lv0, lv1 in GLASSM_LEHRS:
        _glass_lehr(p, *f.at((lu0 + lu1) / 2, (lv0 + lv1) / 2), (lu1 - lu0) * M, (lv1 - lv0) * M)

    _glassm_batch_house(p, f, GLASSM_BATCH, rng)
    _glass_heap(p, *f.at(-21.0, -11.5), 2.6 * M, 2.0 * M, GLASSM_SAND)
    _mfire_man(p, f, -18.5, -9.0, (70, 70, 76), facing=1)
    _figure(p, f, -16.0, -11.0, (176, 170, 160), head="cap", apron=(220, 216, 206))

    _glass_cullet(p, *f.at(-12.0, 4.5), 3.2 * M, 2.6 * M, (GLASS_AQUA, GLASS_SEA, GLASS_GREEN))
    _glass_cullet(p, *f.at(-13.5, 0.0), 2.4 * M, 1.9 * M, (GLASS_COBALT, GLASS_AMBER, GLASS_AQUA))
    for u, v in ((-6.5, 7.5), (-1.0, 7.5), (-6.5, 1.5)):
        _glass_panes(p, *f.at(u, v), 4.5, 2.8)
    _mfire_man(p, f, -3.5, 3.5, (62, 70, 86), facing=-1)
    _glass_crates(p, *f.at(-3.0, -2.5), (GLASS_GREEN, GLASS_AMBER, GLASS_COBALT, GLASS_GREEN))
    _glass_crates(p, *f.at(-2.4, -4.1), (GLASS_COBALT, GLASS_GREEN, GLASS_AMBER))
    _glass_carboys(
        p, *f.at(-11.0, -5.5), (GLASS_GREEN, GLASS_AMBER, GLASS_GREEN, GLASS_COBALT, GLASS_AMBER)
    )
    _glass_baskets(p, *f.at(-9.5, -8.5), (GLASS_AMBER, GLASS_GREEN, GLASS_COBALT, GLASS_GREEN))
    _mfire_man(p, f, -5.0, -7.0, (84, 70, 56))

    for u, v, z in (
        (8.0, -5.0, 0.0),
        (9.2, -5.0, 0.0),
        (8.0, -6.4, 0.0),
        (8.6, -5.0, 0.8),
        (15.2, -4.2, 0.0),
    ):
        _glassm_crate(p, f, u, v, z)
    _mfire_man(p, f, 10.4, -6.0, (62, 66, 80), facing=-1)
    _glassm_warehouse(p, f, GLASSM_WAREHOUSE, rng)
    pu0, pu1, pv0, pv1 = GLASSM_PACKING
    _glass_packing(p, *f.at((pu0 + pu1) / 2, (pv0 + pv1) / 2), (pu1 - pu0) * M, (pv1 - pv0) * M)
    su, sv0, sv1 = GLASSM_SIDING
    _siding(p, f, su, sv0, sv1)
    _glassm_wagon(p, f, su, -10.5)
    _mfire_man(p, f, su - 2.0, -13.5, (60, 58, 62), facing=1)
    _mfire_man(p, f, su - 2.2, -7.5, (76, 64, 52), facing=1)
    _mfire_dray(p, f, -9.0, -14.0, _glassm_crate_load(p, f, -9.0, -14.0), (70, 56, 46))

    _glassm_office(p, f, GLASSM_OFFICE, rng)
    for u in (-15.0, -1.0):
        _lamp_post(p, *f.at(u, -25.0), 4.2)
    _figure(p, f, -6.0, -25.4, (40, 40, 50), head="top")
    _figure(p, f, -4.8, -25.6, (110, 60, 80), head="bonnet", skirt=True, facing=-1)
    return p.sprite()


# The mega steelworks.

STEELM_ROOF: RGB = (70, 76, 90)
STEELM_STONE: RGB = (220, 204, 168)

# Where the two blast furnaces, their dust catchers, the six stoves and three stacks stand (u, v),
# and the blocks (u0, u1, v0, v1) of the offices, the engine house and the rolling mill.
STEELM_FURNACES = ((-17.0, 14.5), (-6.0, 14.5))
STEELM_DUSTS = ((-12.0, 17.6), (-1.0, 17.6))
STEELM_STOVES = tuple((u, 22.5) for u in (-12.0, -7.0, -2.0, 3.0, 8.0, 13.0))
STEELM_STACKS = ((-8.0, 26.5), (-1.0, 26.5), (6.0, 26.5))
STEELM_OFFICES: Block = (-23.0, -16.0, -15.0, -2.0)
STEELM_ENGINE: Block = (16.5, 23.0, -1.5, 6.5)
STEELM_MILL: Block = (0.0, 22.0, -14.0, -4.0)
STEELM_SIDING_V = -18.5


def _steelm_offices(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The steel company's general offices: two storeys of red brick with stone dressings, its
    ridge running back from its lit gable, rows of tall sash windows, and at its front a square
    clock tower of three stages rising over the works' gate, a clock on each face in view under a
    stone cornice and a pyramid roof of slate with an iron finial."""
    u0, u1, v0, v1 = block
    high, rise = 7.2, 3.0
    lit, side = _mfire_walls(
        p, f, block, high, STEEL_BRICK, rng, courses=(3.5, high - 0.25), dressing=STEELM_STONE
    )
    width, length = u1 - u0, v1 - v0
    for z0, z1 in ((1.1, 3.0), (4.3, 6.3)):
        for s in (1.6, width - 1.6):
            _mfire_window(p, lit, s, 1.0, z0, z1, dressing=STEELM_STONE, arched=z0 < 2)
        s = 5.6
        while s < length - 0.8:
            _mfire_window(p, side, s, 1.0, z0, z1, dressing=STEELM_STONE, arched=z0 < 2)
            s += 2.0
    _mfire_roof(p, f, block, high, rise, STEELM_ROOF, STEEL_BRICK, rng, along_u=False)
    for dv in (6.0, length - 1.2):
        _mfire_chimney(p, f, u0 + width / 2, v0 + dv, high + rise + 0.4, STEEL_BRICK)
    tower = (u1 - 4.4, u1 + 0.3, v0 - 0.3, v0 + 4.4)
    tl, ts = _mfire_walls(
        p, f, tower, 15.0, STEEL_BRICK, rng, courses=(3.5, 7.2, 11.0), dressing=STEELM_STONE
    )
    side_len = tower[1] - tower[0]
    mid = side_len / 2
    _mfire_door(p, tl, mid, 2.2, 3.2, MFIRE_GREEN_DOOR, STEELM_STONE)
    for face in (tl, ts):
        for s0 in (0.0, side_len - 0.45):
            for z in [0.7 + 0.7 * k for k in range(20)]:
                if z < 14.6:
                    _pane(p, face, s0, s0 + 0.45, z, z + 0.4, STEELM_STONE, k=0.95)
        _mfire_window(p, face, mid, 0.9, 4.4, 6.6, dressing=STEELM_STONE)
        _mfire_window(p, face, mid, 0.6, 8.0, 9.6, dressing=STEELM_STONE)
        _mfire_clock(p, face, mid, 13.0, 1.15)
    for face in (tl, ts):
        _ledge(p, face, -0.15, side_len + 0.15, 15.2, 0.3, 0.4, STEELM_STONE)
    top = _mfire_top(f, (tower[0] - 0.2, tower[1] + 0.2, tower[2] - 0.2, tower[3] + 0.2), 15.2)
    left, front, right, back = top
    apex = f.at((tower[0] + tower[1]) / 2, (tower[2] + tower[3]) / 2, 19.6)
    p.polygon([back, left, apex], shade(STEELM_ROOF, 0.85))
    p.polygon([left, front, apex], STEELM_ROOF, shade(STEELM_ROOF, 0.6))
    p.polygon([front, right, apex], shade(STEELM_ROOF, 0.72), shade(STEELM_ROOF, 0.5))
    for corner in (left, front, right):
        _bar(p, corner, apex, 0.12 * M, shade(STEELM_ROOF, 1.3))
    _bar(p, apex, (apex[0], apex[1] - 1.6 * M), 0.1 * M, MFIRE_IRON)
    _bar(
        p,
        (apex[0] - 0.5 * M, apex[1] - 1.2 * M),
        (apex[0] + 0.5 * M, apex[1] - 1.2 * M),
        0.08 * M,
        MFIRE_GILT,
    )


def _steelm_engine_house(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The mill engine house: a tall block of red brick with stone dressings and great round-headed
    windows lighting the steam engine that drives the rolls, under a hipped slate roof with a
    louvred lantern."""
    u0, u1, v0, v1 = block
    high = 10.0
    lit, side = _mfire_walls(
        p, f, block, high, STEEL_BRICK, rng, courses=(1.2, high - 0.3), dressing=STEELM_STONE
    )
    width, length = u1 - u0, v1 - v0
    for s in (width * 0.28, width * 0.72):
        _mfire_window(p, lit, s, 1.5, 2.0, 8.2, dressing=STEELM_STONE)
    for s in (length * 0.2, length * 0.5, length * 0.8):
        _mfire_window(p, side, s, 1.5, 2.0, 8.2, dressing=STEELM_STONE)
    left, front, right, back = _mfire_top(f, block, high)
    ridge_a = f.at(u0 + width / 2, v0 + width / 2, high + 3.2)
    ridge_b = f.at(u0 + width / 2, v1 - width / 2, high + 3.2)
    p.polygon([back, right, ridge_b], shade(STEELM_ROOF, 0.6))
    p.polygon([left, back, ridge_b, ridge_a], shade(STEELM_ROOF, 0.9), shade(STEELM_ROOF, 0.55))
    p.polygon([left, front, ridge_a], STEELM_ROOF, shade(STEELM_ROOF, 0.55))
    p.polygon([front, right, ridge_b, ridge_a], shade(STEELM_ROOF, 0.74), shade(STEELM_ROOF, 0.5))
    _bar(p, ridge_a, ridge_b, 0.18 * M, shade(STEELM_ROOF, 1.3))
    lantern = (u0 + width / 2 - 0.8, u0 + width / 2 + 0.8, v0 + length * 0.35, v1 - length * 0.35)
    foot = _mfire_astride(high, 3.2, width / 2, 0.8)
    ll, ls = _hall(p, f, lantern, foot, high + 4.0, shade(STEEL_BRICK, 0.85), None)
    for face, size in ((ll, 1.6), (ls, lantern[3] - lantern[2])):
        for k in range(3):
            _rod(
                p,
                face,
                (0.05, high + 2.9 + 0.36 * k),
                (size - 0.05, high + 2.9 + 0.36 * k),
                0.12,
                (40, 36, 36),
            )
    _mfire_roof(p, f, lantern, high + 4.0, 0.6, STEELM_ROOF, STEEL_BRICK, rng, along_u=False)


def mega_steel_mill() -> Sprite:
    """A great steelworks filling its cell on cinder ground: two blast furnaces of light riveted
    steel with their headgears and arching uptakes, each fed by a skip incline from a grid of
    stock bins under a high-line trestle where hopper wagons tip ore and coke, a downcomer falling
    to its dust catcher, and a slag tip glowing where a pot is tipped down it; behind them six
    domed hot-blast stoves, three to a furnace, on the
    hot-blast main and three steel stacks smoking; a Bessemer shop of two red brick bays open on
    converters, one blowing fire and sparks and one pouring into a ladle; a long rolling mill
    under a rust-red roof with a glazed clerestory, its door glowing, driven from a tall engine
    house with a brick chimney; the company's offices under a clock tower at the gate; and a busy
    siding in front: hot-metal cars, ingots teemed from a ladle, a bogie of red-hot ingots, a
    cooling bed of fresh rails and a wagon of rails, with stacks of blue-grey beams."""
    rng = random.Random(1856)
    p, f = _mfire_canvas(70, 46)

    def up(u: float, v: float, z: float) -> Point:
        return f.at(u, v, z)

    _mfire_yard(
        p,
        f,
        [
            (-24.0, -1.0),
            (16.0, -1.0),
            (16.0, 14.0),
            (24.0, 14.0),
            (17.0, 27.0),
            (-14.0, 27.0),
            (-24.0, 18.0),
        ],
        "cinders",
        31,
    )
    _mfire_yard(p, f, [(-16.0, -21.5), (24.0, -21.5), (24.0, -14.0), (-16.0, -14.0)], "cinders", 32)
    _mfire_yard(p, f, [(-15.5, -16.0), (0.0, -16.0), (0.0, -1.0), (-15.5, -1.0)], "earth", 33)
    _mfire_yard(
        p, f, [(-21.0, -18.5), (-14.0, -18.5), (-14.0, -15.0), (-21.0, -15.0)], "setts", 34, 0.4
    )
    p.soft([(*f.at(-24.0, 6.0), *f.at(-4.0, -2.0))], shade(STEEL_ORE, 0.9), 0.3, 1.5)

    for u, v in STEELM_STACKS:
        _steel_stack(p, *f.at(u, v), 48 * M)
    for u, v in STEELM_STOVES:
        _steel_stove(p, *f.at(u, v), 15 * M, 2.8 * M)
    _steel_hot_blast(p, [up(15.0, 19.85, 7), up(-3.5, 19.85, 7), up(-4.5, 17.0, 8.2)])
    dusts = [_steel_dust_catcher(p, *f.at(u, v)) for u, v in STEELM_DUSTS]
    heads = []
    for (u, v), dust in zip(STEELM_FURNACES, dusts, strict=True):
        fx, fy = f.at(u, v)
        heads.append((fy, _steel_furnace(p, fx, fy, 19 * M, 4.6 * M, dust)))
    for (fy, head), (u, _) in zip(heads, STEELM_FURNACES, strict=True):
        under = (head[0], fy - 1.5 * M)
        _steel_incline(p, f.at(u - 1.0, 8.6), under, under[1] - head[1], _iso(0, 0, 1.7 * M, 0))
    _steel_bins(
        p,
        *f.at(-22.5, 8.6),
        (
            (STEEL_ORE, STEEL_COKE, STEEL_ORE, STEEL_LIME),
            (STEEL_COKE, STEEL_ORE, STEEL_LIME, STEEL_COKE),
        ),
    )
    deck = _steel_trestle(p, *f.at(-23.5, 4.6), 21, 6.5)
    for k, load in enumerate((STEEL_ORE, STEEL_COKE, STEEL_ORE)):
        _steel_hopper(p, *_iso(deck[0], deck[1], (k - 1) * 6.6 * M, 0), load)
    _steel_slag(p, *f.at(-12.0, -6.5), 3.6 * M, 4.0 * M)
    _mfire_man(p, f, -12.0, -3.0, (60, 58, 62), facing=1)
    for k, u in enumerate((3.5, 10.0)):
        _steel_bessemer(p, *f.at(u, 7.0), 6.5 * M, 10 * M, 10.5 * M, 6 + k, pouring=k == 1)
    _tall_chimney(p, *f.at(20.0, 10.5), 52 * M)
    _steelm_engine_house(p, f, STEELM_ENGINE, rng)
    _mfire_man(p, f, -1.0, 0.5, (60, 58, 62), facing=1)
    _mfire_man(p, f, 13.5, 1.0, (70, 62, 56), facing=-1)

    _steelm_offices(p, f, STEELM_OFFICES, rng)
    mu0, mu1, mv0, mv1 = STEELM_MILL
    _steel_shed(
        p,
        *f.at((mu0 + mu1) / 2, (mv0 + mv1) / 2),
        (mu1 - mu0) * M,
        (mv1 - mv0) * M,
        9.5 * M,
        3.4 * M,
        0.7,
    )
    _steel_stock(p, *f.at(5.5, -15.8), 7.5, 2.2, 3)
    _steel_cooling_bed(p, *f.at(17.5, -15.9), 8, 5)
    _mfire_man(p, f, 12.0, -15.5, (60, 58, 62), facing=-1)
    v = STEELM_SIDING_V
    _steel_siding(p, *f.at(-19.0, v), 41)
    _steel_hot_car(p, *f.at(-13.0, v))
    _steel_hot_car(p, *f.at(-8.0, v))
    _steel_teeming(p, *f.at(0.0, v))
    _steel_ingots(p, *f.at(9.5, v), 3)
    _steel_flat(p, *f.at(16.5, v))
    _mfire_man(p, f, -4.0, -20.8, (60, 58, 62), facing=1)
    _mfire_man(p, f, 5.5, -20.6, (70, 62, 56), facing=-1)
    for u in (-21.0, -14.5):
        _lamp_post(p, *f.at(u, -16.5), 4.2)
    _figure(p, f, -17.5, -17.0, (40, 40, 48), head="top")
    return p.sprite()
