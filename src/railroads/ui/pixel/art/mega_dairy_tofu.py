"""The mega dairy, the mega tofu maker and the mega fish dryer, each a works filling its whole
cell, measured in metres by the house (parts.METRE) on the ground of the aircraft works (u along
the lit walls, v back along the shaded ones, the middle of the cell at (22.5, 22.5)).

The mega dairy is a great creamery of whitewash and dairy blue round a yard of setts: a long
two-storey range at the back with a clock in its gabled middle bay over the blue board of the
milk drop and a louvred ventilator on its ridge, a cheese and butter store along one side, a
byre with its cows in a fenced yard before it, three white milk tanks banded in blue on a
cooling house, a boiler house with a slender white chimney, and at the way in a receiving stage
under a blue canopy where the farmers' carts of churns are unloaded, and a weigh house.

The mega tofu maker grows the great white tofu hall into a works round a yard: the mill house
and its water wheel driving the bean mill, the stone race of tanks of tofu along the hall's
front, two white storehouses for the beans, a pressing house along the side, an open shed of
steaming cauldrons beside a soaking shed of great tubs, a merchant's shop under indigo noren at
the way in, and straining cloths drying, a well, carts, bales and a woodpile for the hearths.

The mega fish dryer is a drying works: the tall black curing hall under red pantiles, a packing
house, a cooperage and a salting house, a drying ground of racks of split fish and two flakes
of salted fish laid flat, two smokehouses, an open splitting shed, a timber derrick loading
crates of dried fish and the merchant's counting house by the way in."""

import math
import random
from collections.abc import Sequence
from itertools import pairwise

from railroads.ui.pixel.art.aircraft import (
    AIR_MIDDLE,
    AIR_SITE,
    Facet,
    _air_block,
    _air_cut,
    _air_prism,
    _air_show,
    _air_steps,
)
from railroads.ui.pixel.art.arms_and_rails import _clock, _rod3
from railroads.ui.pixel.art.bakeries import _figure, _wheel
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import Face, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, WHITEWASH, WINDOW, Painter, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, SCALE, _bar, _legs
from railroads.ui.pixel.art.provisions import CHURN, DAIRY_BLUE, HIDE, MILK, PATCH
from railroads.ui.pixel.art.tofu_and_fish import (
    FISH_BATTEN,
    FISH_BOARD,
    FISH_DRIED,
    FISH_FRAME,
    FISH_JERSEY,
    FISH_OILSKIN,
    FISH_PANTILE,
    FISH_POLE,
    FISH_SILVER,
    FISH_TAR,
    FISH_WHITEWASH,
    TOFU_CEDAR,
    TOFU_GRANITE,
    TOFU_INDIGO,
    TOFU_PLASTER,
    TOFU_POST,
    TOFU_RIDGE,
    TOFU_ROOF,
    TOFU_STONE,
    TOFU_TIMBER,
    TOFU_WATER,
    TfHipGable,
    TfRoof,
    _fish_barrel,
    _fish_basket,
    _fish_crane,
    _fish_crate_at,
    _fish_crates,
    _fish_curing_hall,
    _fish_rack,
    _fish_salt_heap,
    _fish_salting_shed,
    _fish_sash,
    _fish_shed,
    _fish_smoke,
    _fish_smokehouse,
    _fish_table,
    _fish_worker,
    _tf_at,
    _tf_cart,
    _tf_cast,
    _tf_cube,
    _tf_gable,
    _tf_person,
    _tf_ridge,
    _tf_slope,
    _tf_steam,
    _tf_tawara,
    _tf_verges,
    _tf_worn,
    _tf_yard,
    _tofu_beans,
    _tofu_carrier,
    _tofu_cloths,
    _tofu_front,
    _tofu_gable_frame,
    _tofu_great_hall,
    _tofu_hearth_shed,
    _tofu_kura,
    _tofu_machiya,
    _tofu_mill,
    _tofu_millstone,
    _tofu_presses,
    _tofu_race,
    _tofu_side,
    _tofu_well,
    _tofu_wheel,
)

M = METRE

type P3 = tuple[float, float, float]

# How far a whole-cell works' foot may reach from the middle of its cell towards each edge, in
# painter units: the game's foot line (scenery.FOOT_REACH, 0.8) of a cell 32 pixels across.
MDT_FOOT_HALF = 16 * 0.8 / SCALE
MDT_FOOT_TOP = 32 / math.sqrt(3) * 0.5 * 0.8 / SCALE


def _mdt_hex(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the hexagon a whole-cell works' foot must stay inside, on the ground in
    metres (u, v) of AIR_SITE, `inset` metres in from its edges: back, right top, right bottom,
    front, left bottom and left top."""
    half = MDT_FOOT_HALF - inset * M * 1.155
    top = MDT_FOOT_TOP - inset * M * 0.667
    corners = [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]
    site = [(22.5 + (x / M + 2 * y / M) / 2, 22.5 + (x / M - 2 * y / M) / 2) for x, y in corners]
    return along_hex(site, AIR_MIDDLE)


def _mdt_within(
    outline: Sequence[tuple[float, float]], inset: float = 1.5
) -> list[tuple[float, float]]:
    """The part of `outline` (u, v) inside the foot line of the cell set `inset` metres in."""
    out = list(outline)
    edge = _mdt_hex(inset)
    for a, b in zip(edge, edge[1:] + edge[:1], strict=True):

        def side(q: tuple[float, float], a=a, b=b) -> float:
            return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])

        sign = 1 if side((22.5, 22.5)) > 0 else -1
        kept: list[tuple[float, float]] = []
        for q0, q1 in zip(out, out[1:] + out[:1], strict=True):
            k0, k1 = side(q0) * sign, side(q1) * sign
            if k0 >= 0:
                kept.append(q0)
            if (k0 >= 0) != (k1 >= 0):
                t = k0 / (k0 - k1)
                kept.append((q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t))
        out = kept
    return out


def _mdt_ground(
    p: Painter, outline: Sequence[tuple[float, float]], surface: str, seed: int, **kw
) -> None:
    """`surface` laid over `outline` (u, v), kept inside the foot line."""
    lay_ground(p, AIR_SITE, _mdt_within(outline, kw.pop("inset", 1.6)), surface, seed=seed, **kw)


def _mdt_quad_roof(
    p: Painter,
    r: TfRoof,
    colour: RGB,
    courses: float | None,
    keep=None,
    seed: int = 0,
) -> None:
    """Both slopes of a straight-pitched roof `r` as flat facets, cut where `keep` (linear in
    space) goes below nought: courses of slates `courses` metres apart along them, each slate a
    touch lighter or darker than the next, a dark line under each course and a dark line of
    their ends along the eaves."""
    rng = random.Random(seed)
    inside = ((r.u0 + r.u1) / 2, (r.v0 + r.v1) / 2, r.wall - 1.0)
    a0, a1, c0, c1 = r._spans()
    half = (c1 - c0) / 2 + r.eave
    long = a1 - a0 + 2 * r.verge
    fall = math.hypot(half, r.rise * half / ((c1 - c0) / 2))
    for side in (1, -1):
        q = (r.at(0, 0, side), r.at(1, 0, side), r.at(1, 1, side), r.at(0, 1, side))
        panels = [Facet(q, colour, inside)]
        if courses is not None:
            n = max(2, round(fall / courses))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                s = rng.uniform(-0.05, 0.0)
                while s < 1:
                    s1 = min(1.0, s + rng.uniform(0.6, 2.2) / long)
                    tone = shade(colour, rng.uniform(0.95, 1.05))
                    s0 = max(0.0, s)
                    panels.append(
                        Facet(
                            (
                                r.at(s0, t0, side),
                                r.at(s1, t0, side),
                                r.at(s1, t1, side),
                                r.at(s0, t1, side),
                            ),
                            tone,
                            inside,
                        )
                    )
                    s = s1
        if keep is not None:
            panels = _air_cut(panels, keep)
        if not panels:
            continue
        _air_show(p, panels, ordered=False)
        if courses is None:
            continue
        tone = shade(colour, 0.84 if side < 0 or not r.along_u else 0.8)
        for k in range(1, n):
            a, b = _mdt_clip_line(r.at(0.002, k / n, side), r.at(0.998, k / n, side), keep)
            if a is not None:
                _bar(p, _tf_at(*a), _tf_at(*b), 0.045 * M, tone)
        a, b = _mdt_clip_line(r.at(0.0, 1.0, side), r.at(1.0, 1.0, side), keep)
        if a is not None:
            _bar(p, _tf_at(*a), _tf_at(*b), 0.1 * M, shade(colour, 0.55))


def _mdt_clip_line(a: P3, b: P3, keep) -> tuple[P3 | None, P3 | None]:
    """The part of the segment from `a` to `b` where `keep` is not below nought."""
    if keep is None:
        return a, b
    ka, kb = keep(a), keep(b)
    if ka < 0 and kb < 0:
        return None, None
    if ka >= 0 and kb >= 0:
        return a, b
    t = ka / (ka - kb)
    m = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
    return (a, m) if ka >= 0 else (m, b)


def _mdt_tree(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """A round-headed tree `high` metres tall on (u, v): a trunk, a soft shadow and a crown of
    leafy clumps lit from the top left."""
    x, y = _tf_at(u, v)
    r = high * 0.32 * M
    p.soft([(x - r * 0.6, y - r * 0.25, x + r * 1.4, y + r * 0.35)], (20, 30, 16), 0.35, 0.15)
    _bar(p, (x, y), (x, y - high * 0.5 * M), 0.32 * M, (92, 72, 54))
    _bar(p, (x, y - high * 0.35 * M), (x + r * 0.4, y - high * 0.55 * M), 0.18 * M, (92, 72, 54))
    cx, cy = x, y - high * 0.64 * M
    p.blob(cx - r, cy - r * 1.05, cx + r, cy + r * 0.9, (44, 76, 38))
    for _ in range(16):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.68)
        bx, by = cx + r * d * math.cos(a), cy + r * d * math.sin(a) - 0.15 * r
        rr = r * rng.uniform(0.28, 0.42)
        lit = -(bx - cx) - (by - cy)
        tone = (
            (98, 140, 62) if lit > 0.25 * r else (72, 116, 52) if lit > -0.3 * r else (54, 92, 44)
        )
        p.blob(bx - rr, by - rr, bx + rr, by + rr, tone)


def _mdt_woodpile(
    p: Painter, u0: float, u1: float, v: float, high: float, rng: random.Random
) -> None:
    """A stack of split logs a metre deep along u from u0 to u1 at v, their sawn ends towards
    the viewer, pale and ringed, under a lean-to roof of boards."""
    bark: RGB = (112, 88, 64)
    end: RGB = (204, 172, 124)
    deep = 1.1
    _air_show(p, _air_block(u0, u1, v, v + deep, 0, high, bark))
    face = Face(AIR_SITE, u0, v, True)
    _pane(p, face, 0, u1 - u0, 0, high, shade(bark, 0.7))
    z = 0.02
    while z < high - 0.25:
        s = rng.uniform(0.0, 0.15)
        while s < u1 - u0 - 0.3:
            r = rng.uniform(0.14, 0.19)
            x, y = face.at(s + r, z + r, 0.02)
            tone = shade(end, rng.uniform(0.84, 1.1))
            p.blob(x - r * M, y - r * M, x + r * M, y + r * M, shade(bark, 0.85))
            p.blob(x - r * M * 0.8, y - r * M * 0.8, x + r * M * 0.8, y + r * M * 0.8, tone)
            p.blob(
                x - r * M * 0.3,
                y - r * M * 0.3,
                x + r * M * 0.3,
                y + r * M * 0.3,
                shade(tone, 0.86),
            )
            s += 2 * r + 0.01
        z += 0.33
    side = Face(AIR_SITE, u1, v, False)
    _pane(p, side, 0, deep, 0, high, shade(bark, 0.95))
    for zz in _air_steps(0.2, high - 0.1, max(2, round(high / 0.25))):
        _rod(p, side, (0, zz), (deep, zz + 0.04), 0.06, shade(bark, 0.75))
    roof = [
        (u0 - 0.2, v - 0.2, high + 0.15),
        (u1 + 0.2, v - 0.2, high + 0.15),
        (u1 + 0.2, v + deep + 0.2, high + 0.5),
        (u0 - 0.2, v + deep + 0.2, high + 0.5),
    ]
    _air_show(p, [Facet(tuple(roof), (120, 112, 100), (u0 + 0.5, v + 0.5, high - 1))])
    _bar(p, _tf_at(*roof[0]), _tf_at(*roof[1]), 0.1 * M, (86, 80, 72))


# The mega dairy ------------------------------------------------------------------------------

DY_GLASS: RGB = shade(WINDOW, 1.1)
DY_SKY: RGB = (150, 172, 196)
DY_STONE: RGB = (188, 184, 172)
DY_SLATE: RGB = shade(DAIRY_BLUE, 0.92)
DY_WOOD: RGB = (150, 116, 80)
DY_MAID: RGB = (88, 118, 170)
DY_APRON: RGB = (246, 246, 240)
DY_CHIMNEY: RGB = (232, 228, 216)
DY_INSIDE: RGB = (52, 48, 50)
DY_IRON: RGB = (44, 44, 48)
DY_POT: RGB = (176, 100, 70)


def _dy_window(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float = 1.2) -> None:
    """A sash window in a dairy-blue surround on a whitewashed wall: dark panes catching the sky
    in their upper corner, white glazing bars and a white sill."""
    h = wide / 2
    _pane(p, face, s - h - 0.14, s + h + 0.14, z0 - 0.12, z1 + 0.14, DAIRY_BLUE)
    _pane(p, face, s - h, s + h, z0, z1, DY_GLASS)
    mid = (z0 + z1) / 2
    _pane(p, face, s - h + 0.06, s - 0.08, mid + 0.12, z1 - 0.08, DY_SKY, k=0.85)
    _rod(p, face, (s, z0), (s, z1), 0.08, WHITEWASH)
    _rod(p, face, (s - h, mid), (s + h, mid), 0.08, WHITEWASH)
    _ledge(p, face, s - h - 0.22, s + h + 0.22, z0 - 0.08, 0.14, 0.12, WHITEWASH)


def _dy_louvre(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float = 1.0) -> None:
    """A cheese-room window shut by louvres of dairy-blue boards that let the air through."""
    h = wide / 2
    _pane(p, face, s - h - 0.12, s + h + 0.12, z0 - 0.1, z1 + 0.12, shade(WHITEWASH, 0.9))
    _pane(p, face, s - h, s + h, z0, z1, shade(DAIRY_BLUE, 0.55))
    for z in _air_steps(z0 + 0.12, z1 - 0.1, max(2, round((z1 - z0) / 0.2))):
        _rod(p, face, (s - h + 0.04, z), (s + h - 0.04, z - 0.05), 0.1, DAIRY_BLUE)


def _dy_door(p: Painter, face: Face, s0: float, s1: float, high: float, fan: bool = False) -> None:
    """A pair of dairy-blue planked doors in a pale surround, a fanlight over them if `fan`."""
    top = high + (0.7 if fan else 0.0)
    _pane(p, face, s0 - 0.18, s1 + 0.18, 0, top + 0.2, shade(WHITEWASH, 0.94))
    _pane(p, face, s0, s1, 0, high, DAIRY_BLUE)
    n = max(3, round((s1 - s0) / 0.28))
    for k in range(1, n):
        s = s0 + (s1 - s0) * k / n
        _rod(p, face, (s, 0.05), (s, high - 0.05), 0.04, shade(DAIRY_BLUE, 0.72))
    mid = (s0 + s1) / 2
    _rod(p, face, (mid, 0.0), (mid, high), 0.08, shade(DAIRY_BLUE, 0.55))
    for z in (high * 0.25, high * 0.75):
        _rod(p, face, (s0 + 0.05, z), (s1 - 0.05, z), 0.07, shade(DAIRY_BLUE, 0.8))
    if fan:
        _pane(p, face, s0, s1, high + 0.08, top, DY_GLASS)
        for k in range(1, 4):
            s = s0 + (s1 - s0) * k / 4
            _rod(p, face, (mid, high + 0.08), (s, top), 0.05, WHITEWASH)


def _dy_stable_door(p: Painter, face: Face, s0: float, s1: float, open_top: bool) -> None:
    """A byre's stable door in two halves, blue, its top half open on the dark inside if
    `open_top`."""
    _pane(p, face, s0 - 0.1, s1 + 0.1, 0, 2.2, shade(WHITEWASH, 0.92))
    _pane(p, face, s0, s1, 0, 2.1, DAIRY_BLUE)
    if open_top:
        _pane(p, face, s0, s1, 1.15, 2.1, DY_INSIDE)
    _rod(p, face, (s0, 1.12), (s1, 1.12), 0.07, shade(DAIRY_BLUE, 0.6))
    for s in _air_steps(s0 + 0.2, s1 - 0.2, 2):
        _rod(p, face, (s, 0.05), (s, 1.08), 0.04, shade(DAIRY_BLUE, 0.72))


def _dy_milk_sign(p: Painter, face: Face, s: float, z: float, wide: float, high: float) -> None:
    """A dairy-blue board with a white rim and a white drop of milk painted on it."""
    _pane(p, face, s - wide / 2 - 0.1, s + wide / 2 + 0.1, z - 0.1, z + high + 0.1, WHITEWASH)
    _pane(p, face, s - wide / 2, s + wide / 2, z, z + high, DAIRY_BLUE)
    x, y = face.at(s, z + high * 0.4, 0.02)
    r = high * 0.26 * M
    white = face.tone(MILK)
    p.blob(x - r, y - r * 0.9, x + r, y + r, white)
    p.polygon([(x - r * 0.8, y - r * 0.35), (x, y - r * 2.2), (x + r * 0.8, y - r * 0.35)], white)


def _dy_bands(p: Painter, face: Face, long: float, wall: float) -> None:
    """The dairy's blue trim round a wall: a blue plinth with the splash of the yard over the
    whitewash above it, a blue band under its eaves and the shadow the eaves throw over it."""
    p.glaze(
        [face.at(0, 0.6), face.at(long, 0.6), face.at(long, 1.3), face.at(0, 1.3)],
        (110, 96, 70),
        0.1,
    )
    _pane(p, face, 0, long, 0, 0.6, DAIRY_BLUE)
    _pane(p, face, 0, long, wall - 0.55, wall, DAIRY_BLUE)
    p.glaze(
        [
            face.at(0, wall - 0.75),
            face.at(long, wall - 0.75),
            face.at(long, wall),
            face.at(0, wall),
        ],
        (20, 18, 30),
        0.18,
    )


def _dy_block(
    p: Painter, u0: float, u1: float, v0: float, v1: float, wall: float
) -> tuple[Face, Face]:
    """A whitewashed block with the dairy's blue trim: its lit front along u and shaded end."""
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, WHITEWASH))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    _dy_bands(p, front, u1 - u0, wall)
    _dy_bands(p, side, v1 - v0, wall)
    return front, side


def _dy_roof(
    p: Painter, r: TfRoof, seed: int, colour: RGB = DAIRY_BLUE, keep=None, far: bool = True
) -> None:
    """A roof of dairy-blue slates on `r` with a whitewashed gable at its visible end, blue
    bargeboards and a blue ridge."""
    g = _tf_gable(p, r, WHITEWASH, far=far)
    long = (r.v1 - r.v0) if r.along_u else (r.u1 - r.u0)
    _rod(p, g, (0, r.wall - 0.05), (long, r.wall - 0.05), 0.12, DAIRY_BLUE)
    _mdt_quad_roof(p, r, colour, 0.42, keep, seed)
    _tf_verges(p, r, shade(DAIRY_BLUE, 0.85), far=far, wide=0.2)
    a, b = _mdt_clip_line(r.at(0.0, 0, 1), r.at(1.0, 0, 1), keep)
    if a is not None:
        _bar(
            p,
            _tf_at(a[0], a[1], a[2] + 0.08),
            _tf_at(b[0], b[1], b[2] + 0.08),
            0.2 * M,
            shade(colour, 0.7),
        )


def _dy_stack(p: Painter, u: float, v: float, z0: float, high: float) -> None:
    """A whitewashed chimney stack rising from a roof, banded in blue under its cap, two red
    chimney pots on it."""
    _air_show(p, _air_block(u - 0.5, u + 0.5, v - 0.35, v + 0.35, z0, z0 + high, WHITEWASH))
    _air_show(
        p,
        _air_block(u - 0.58, u + 0.58, v - 0.43, v + 0.43, z0 + high - 0.3, z0 + high, DAIRY_BLUE),
    )
    for du in (-0.24, 0.24):
        _air_show(p, _air_prism(u + du, v, z0 + high, z0 + high + 0.45, 0.13, 0.1, 8, DY_POT))


def _dy_ventilator(p: Painter, u: float, v: float, z: float) -> None:
    """A louvred ventilator astride a ridge: white louvres on a square drum, a pyramid roof of
    blue slates, a gilt ball and a weather vane with a cow on it."""
    h = 0.85
    _air_show(p, _air_block(u - h, u + h, v - h, v + h, z - 0.6, z + 1.2, WHITEWASH))
    for face in (Face(AIR_SITE, u - h, v - h, True), Face(AIR_SITE, u + h, v - h, False)):
        _pane(p, face, 0.12, 2 * h - 0.12, z + 0.05, z + 1.05, (52, 50, 56))
        for zz in _air_steps(z + 0.15, z + 0.95, 4):
            _rod(p, face, (0.12, zz), (2 * h - 0.12, zz - 0.06), 0.1, WHITEWASH, 0.03)
        _pane(p, face, 0, 2 * h, z + 1.05, z + 1.2, DAIRY_BLUE)
    top = (u, v, z + 2.3)
    eave = [
        (u - h - 0.3, v - h - 0.3, z + 1.2),
        (u + h + 0.3, v - h - 0.3, z + 1.2),
        (u + h + 0.3, v + h + 0.3, z + 1.2),
        (u - h - 0.3, v + h + 0.3, z + 1.2),
    ]
    _air_show(p, [Facet((eave[k], eave[(k + 1) % 4], top), DY_SLATE, (u, v, z)) for k in range(4)])
    gilt: RGB = (226, 186, 92)
    _rod3(p, AIR_SITE, top, (u, v, z + 3.7), 0.07, DY_IRON)
    x, y = _tf_at(u, v, z + 2.45)
    p.blob(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, gilt)
    _rod3(p, AIR_SITE, (u - 0.6, v + 0.6, z + 3.0), (u + 0.6, v - 0.6, z + 3.0), 0.05, DY_IRON)
    cx, cy = _tf_at(u, v, z + 3.45)
    m = 0.6 * M
    p.blob(cx - 0.6 * m, cy - 0.3 * m, cx + 0.5 * m, cy + 0.15 * m, DY_IRON)
    p.blob(cx + 0.4 * m, cy - 0.45 * m, cx + 0.8 * m, cy - 0.08 * m, DY_IRON)
    for dx in (-0.45, -0.2, 0.15, 0.38):
        _bar(p, (cx + dx * m, cy), (cx + dx * m, cy + 0.42 * m), 0.12 * m, DY_IRON)


def _dy_range(p: Painter) -> None:
    """The great creamery range across the back of the yard: two storeys of whitewash with the
    dairy's blue trim, a row of sash windows on each floor, a middle bay standing forward under
    its own gable with a clock in it over the blue board of the milk drop and the great doors,
    chimney stacks at its ends and a louvred ventilator on the ridge breathing steam."""
    u0, u1, v0, v1 = -0.6, 32.0, 38.0, 46.8
    wall, rise = 7.0, 3.5
    b0, b1, bv = 14.2, 20.6, 35.4
    slope = rise / ((v1 - v0) / 2)
    _dy_stack(p, u0 + 1.6, (v0 + v1) / 2, wall + rise - 1.1, 2.0)
    front, side = _dy_block(p, u0, u1, v0, v1, wall)
    for u in (7.4, 9.9, 12.4, 22.4, 25.1, 27.8, 30.5):
        if u != 22.4:
            _dy_window(p, front, u - u0, 1.2, 2.9)
        _dy_window(p, front, u - u0, 4.3, 6.0)
    _dy_door(p, front, 21.5 - u0, 23.6 - u0, 2.8)
    _dy_window(p, side, 1.0, 1.2, 2.9)
    for s in (1.0, 8.0):
        _dy_window(p, side, s, 4.3, 6.0)
    r = TfRoof(u0, u1, v0, v1, wall, rise, 0.55, 0.4, True, 0.0, 0.0)
    _dy_roof(p, r, 1)
    _dy_stack(p, u1 - 1.4, (v0 + v1) / 2, wall + rise - 1.1, 2.0)
    bfront, bside = _dy_block(p, b0, b1, bv, v0, wall + 0.6)
    bw = b1 - b0
    _dy_door(p, bfront, bw / 2 - 1.2, bw / 2 + 1.2, 3.0, fan=True)
    _ledge(p, bfront, bw / 2 - 1.6, bw / 2 + 1.6, 4.05, 0.5, 0.18, WHITEWASH)
    _dy_milk_sign(p, bfront, bw / 2, 4.5, 2.6, 1.3)
    for s in (0.9, bw - 0.9):
        _dy_window(p, bfront, s, 1.2, 2.9, 0.9)
    for s in (1.3, bw - 1.3):
        _dy_window(p, bfront, s, 4.4, 6.1, 1.0)
    _dy_window(p, bside, (v0 - bv) / 2, 4.4, 6.1, 0.9)
    brise = (bw / 2) * slope
    bz = wall + 0.6

    def under_main(q: P3) -> float:
        return q[2] - (wall + (q[1] - v0) * slope) + 0.02

    br = TfRoof(b0, b1, bv, v0 + 6.0, bz, brise, 0.5, 0.45, False, 0.0, 0.0)
    _dy_roof(p, br, 2, keep=under_main, far=False)
    gable = Face(AIR_SITE, b0, bv, True)
    _clock(p, gable, bw / 2, bz + brise * 0.4, 0.6)
    vu, vv = (b0 + b1) / 2, (v0 + v1) / 2
    _dy_ventilator(p, vu, vv, wall + rise + 0.1)
    for k, du in enumerate((-0.4, 0.5)):
        _tf_steam(
            p, vu + du, vv + 1.3, wall + rise + 2.0, 4.5 - k, 1.5, random.Random(50 + k), 0.7, 0.45
        )


def _dy_store(p: Painter) -> None:
    """The cheese and butter store along the side of the yard, built on to the front of the range:
    whitewashed under blue slates, its roof ending against the range's wall under its eaves, its
    rooms aired through louvred windows, a loft door with a hoist in its gable."""
    u0, u1, v0, v1 = -0.6, 6.0, 17.0, 38.0
    wall, rise = 4.4, 2.0
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, WHITEWASH))
    side = Face(AIR_SITE, u1, v0, False)
    front = Face(AIR_SITE, u0, v0, True)
    _dy_bands(p, side, v1 - v0, wall)
    _dy_bands(p, front, u1 - u0, wall)
    for s in (1.6, 4.4, 9.8, 12.6, 15.4, 18.4):
        _dy_louvre(p, side, s, 1.3, 2.9, 1.1)
    _dy_door(p, side, 6.2, 8.2, 2.7)
    _dy_window(p, front, (u1 - u0) / 2, 1.2, 2.6, 1.0)
    r = TfRoof(u0, u1, v0, v1, wall, rise, 0.5, 0.4, False, 0.0, 0.0)
    _dy_roof(p, r, 3, keep=lambda q: v1 - q[1], far=False)
    g = Face(AIR_SITE, u0, v0, True)
    mid = (u1 - u0) / 2
    _pane(p, g, mid - 0.6, mid + 0.6, wall + 0.1, wall + 1.3, shade(WHITEWASH, 0.9))
    _pane(p, g, mid - 0.5, mid + 0.5, wall + 0.15, wall + 1.25, DAIRY_BLUE)
    _rod(p, g, (mid, wall + 0.15), (mid, wall + 1.25), 0.05, shade(DAIRY_BLUE, 0.6))
    beam, tip = g.at(mid, wall + 1.6), g.at(mid, wall + 1.6, 1.0)
    _bar(p, beam, tip, 0.16 * M, DY_WOOD)
    _bar(p, tip, g.at(mid, wall + 0.8, 1.0), 0.03 * M, DY_IRON)
    _dy_stack(p, (u0 + u1) / 2, v1 - 6.0, wall + rise - 0.7, 1.4)


def _dy_boiler(p: Painter, rng: random.Random) -> None:
    """The boiler and engine house built on to the end of the range, that drives the separators
    and scalds the churns: whitewashed, a blue door, its roof ending against the range's gable
    under its verge, a slender chimney of white glazed brick banded in blue
    behind it with a breath of smoke."""
    cu, cv = 35.0, 47.0
    _air_show(p, _air_prism(cu, cv, 0, 0.9, 1.05, 1.05, 8, DY_STONE))
    _air_show(p, _air_prism(cu, cv, 0.9, 15.0, 0.85, 0.55, 18, DY_CHIMNEY))
    for z, wide in ((13.4, 0.66), (14.6, 0.62)):
        _air_show(p, _air_prism(cu, cv, z, z + 0.35, wide, wide, 18, DAIRY_BLUE))
    _air_show(p, _air_prism(cu, cv, 15.0, 15.35, 0.7, 0.7, 18, DY_IRON))
    _dy_smoke(p, cu, cv, 15.4, rng)
    u0, u1, v0, v1 = 32.0, 37.8, 40.2, 45.6
    wall = 4.0
    front, side = _dy_block(p, u0, u1, v0, v1, wall)
    _dy_door(p, front, 2.0, 4.0, 2.8)
    _dy_window(p, side, 2.7, 1.4, 2.9, 1.4)
    r = TfRoof(u0, u1, v0, v1, wall, 1.6, 0.4, 0.35, True, 0.0, 0.0)
    _dy_roof(p, r, 4, keep=lambda q: q[0] - u0)
    for du in (1.6, 4.0):
        _air_show(
            p, _air_prism(u0 + du, (v0 + v1) / 2, wall + 1.6, wall + 2.6, 0.16, 0.16, 8, DY_IRON)
        )
    _tf_steam(p, u0 + 1.6, (v0 + v1) / 2, wall + 2.6, 2.6, 1.1, random.Random(71), 0.5, 0.5)


def _dy_smoke(p: Painter, u: float, v: float, z: float, rng: random.Random) -> None:
    """A thin breath of pale coal smoke leaning off a chimney top."""
    x0, y0 = _tf_at(u, v, z)
    for k in range(6):
        f = k / 5
        r = (0.35 + 0.9 * f) * M * rng.uniform(0.85, 1.1)
        cx = x0 + 1.6 * f * f * M
        cy = y0 - 3.2 * f * M
        p.soft([(cx - r, cy - r * 0.8, cx + r, cy + r * 0.7)], (178, 178, 184), 0.5 - 0.35 * f, 0.2)


def _dy_tank(p: Painter, u: float, v: float, z0: float, high: float, r: float) -> None:
    """An upright milk tank of white-painted iron on the stand, two blue bands round it, a
    domed top with a manhole, and an iron ladder up its side."""
    _air_show(p, _air_prism(u, v, z0, z0 + high, r, r, 24, MILK, 0.25))
    for zz in (0.3, 0.72):
        pts = [
            _tf_at(u + r * math.cos(t), v + r * math.sin(t), z0 + high * zz)
            for t in _air_steps(-2.36, 0.78, 14)
        ]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.32 * M, DAIRY_BLUE)
    ring = []
    for k in range(5):
        f = k / 4
        ring.append((r * math.cos(f * math.pi / 2), z0 + high + 0.7 * math.sin(f * math.pi / 2)))
    for (r0, z0_), (r1, z1_) in pairwise(ring):
        _air_show(p, _air_prism(u, v, z0_, z1_, r0, max(r1, 0.05), 24, MILK, 0.25))
    _air_show(
        p, _air_prism(u, v, z0 + high + 0.62, z0 + high + 0.82, 0.3, 0.3, 10, shade(MILK, 0.9))
    )
    lu, lv = u + r * 0.71 + 0.12, v - r * 0.71 - 0.12
    for dv in (-0.2, 0.2):
        _rod3(
            p,
            AIR_SITE,
            (lu + dv * 0.7, lv + dv * 0.7, z0),
            (lu + dv * 0.7, lv + dv * 0.7, z0 + high + 0.3),
            0.05,
            DY_IRON,
        )
    for zz in _air_steps(z0 + 0.3, z0 + high, round(high / 0.35)):
        _rod3(p, AIR_SITE, (lu - 0.14, lv - 0.14, zz), (lu + 0.14, lv + 0.14, zz), 0.04, DY_IRON)


def _dy_tanks(p: Painter) -> None:
    """The cooling house: a low whitewashed room with blue doors and louvres where the milk is
    cooled, three upright milk tanks standing on its flat leaded roof behind a white rail."""
    u0, u1, v0, v1 = 37.6, 43.4, 18.8, 32.4
    wall = 2.8
    front, side = _dy_block(p, u0, u1, v0, v1, wall)
    _dy_door(p, front, 1.9, 3.9, 2.3)
    for s in (2.2, 6.8, 11.4):
        _dy_louvre(p, side, s, 1.0, 2.0, 1.2)
    _dy_door(p, side, 8.6, 10.0, 2.2)
    _air_show(
        p,
        _air_block(u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12, wall, wall + 0.18, (150, 152, 158)),
    )
    for v in (29.4, 25.6, 21.8):
        _dy_tank(p, 40.5, v, wall + 0.18, 5.8, 1.6)
    for a, b in (
        ((u0 + 0.1, v0 + 0.1), (u1 - 0.1, v0 + 0.1)),
        ((u1 - 0.1, v0 + 0.1), (u1 - 0.1, v1 - 0.1)),
    ):
        for t in _air_steps(0, 1, 6):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            _rod3(p, AIR_SITE, (*q, wall + 0.18), (*q, wall + 1.1), 0.05, WHITEWASH)
        _rod3(p, AIR_SITE, (*a, wall + 1.1), (*b, wall + 1.1), 0.07, WHITEWASH)
        _rod3(p, AIR_SITE, (*a, wall + 0.65), (*b, wall + 0.65), 0.04, WHITEWASH)


def _dy_churn(p: Painter, u: float, v: float, z: float = 0.0, upside: bool = False) -> None:
    """A tall milk churn of tinned steel, standing or turned upside down to drain."""
    c = CHURN
    if upside:
        _air_show(p, _air_prism(u, v, z, z + 0.08, 0.17, 0.17, 10, shade(c, 0.9), 0.3))
        _air_show(p, _air_prism(u, v, z + 0.08, z + 0.2, 0.13, 0.13, 10, c, 0.3))
        _air_show(p, _air_prism(u, v, z + 0.2, z + 0.32, 0.13, 0.23, 10, c, 0.3))
        _air_show(p, _air_prism(u, v, z + 0.32, z + 0.9, 0.23, 0.23, 10, c, 0.3))
        return
    _air_show(p, _air_prism(u, v, z, z + 0.58, 0.23, 0.23, 10, c, 0.3))
    _air_show(p, _air_prism(u, v, z + 0.58, z + 0.7, 0.23, 0.13, 10, c, 0.3))
    _air_show(p, _air_prism(u, v, z + 0.7, z + 0.82, 0.13, 0.13, 10, c, 0.3))
    _air_show(p, _air_prism(u, v, z + 0.82, z + 0.9, 0.17, 0.17, 10, shade(c, 1.08), 0.3))
    x, y = _tf_at(u, v, z + 0.3)
    _bar(p, (x - 0.18 * M, y), (x + 0.18 * M, y + 0.06 * M), 0.05 * M, shade(c, 0.7))


def _dy_stage(p: Painter, rng: random.Random) -> None:
    """The receiving stage where the farmers' carts are unloaded: a platform of stone at the
    height of a cart's bed under a canopy of blue slates on white posts, rows of churns on it,
    the weighing machine and the men in white coats."""
    u0, u1, v0, v1 = 30.4, 43.4, 5.2, 10.2
    high = 1.05
    _air_show(p, _air_block(u0, u1, v0, v1, 0, high, DY_STONE))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        for s in _air_steps(0, long, max(2, round(long / 0.9))):
            _rod(p, face, (s, 0.02), (s, high - 0.02), 0.03, shade(DY_STONE, 0.8))
        _rod(p, face, (0, high - 0.06), (long, high - 0.06), 0.12, shade(DY_STONE, 1.08))
    posts = [u0 + 0.3 + (u1 - u0 - 0.6) * k / 4 for k in range(5)]
    for u in posts:
        _air_show(p, _air_block(u - 0.1, u + 0.1, v1 - 0.4, v1 - 0.2, high, high + 3.0, WHITEWASH))
    for k in range(9):
        _dy_churn(p, u0 + 0.9 + 1.25 * k, v1 - 1.3, high, upside=k % 4 == 3)
    _air_show(
        p, _air_block(u0 + 8.4, u0 + 9.6, v0 + 1.8, v0 + 2.8, high, high + 1.0, (120, 116, 110))
    )
    _air_show(
        p, _air_block(u0 + 8.3, u0 + 9.7, v0 + 1.7, v0 + 2.9, high + 1.0, high + 1.1, (60, 58, 60))
    )
    for k in range(6):
        _dy_churn(p, u0 + 0.8 + 1.2 * k, v0 + 1.6, high)
    for u in posts:
        _air_show(p, _air_block(u - 0.1, u + 0.1, v0 + 0.2, v0 + 0.4, high, high + 3.0, WHITEWASH))
    _figure(
        p,
        AIR_SITE,
        u0 + 7.2,
        v0 + 1.4,
        (238, 236, 230),
        legs=(70, 70, 80),
        head="cap",
        hat=(60, 60, 70),
        apron=(250, 250, 248),
        z=high,
    )
    _figure(
        p,
        AIR_SITE,
        u0 + 10.8,
        v0 + 2.6,
        (238, 236, 230),
        legs=(70, 70, 80),
        head="cap",
        hat=(60, 60, 70),
        z=high,
        facing=-1,
    )
    r = TfRoof(u0, u1, v0 + 0.2, v1 - 0.2, high + 3.0, 1.5, 0.5, 0.35, True, 0.0, 0.0)
    _dy_roof(p, r, 5)


def _mdt_cart(
    p: Painter,
    u: float,
    v: float,
    wheel: RGB,
    load,
    horse: RGB = (110, 76, 50),
    wood: RGB = DY_WOOD,
) -> None:
    """A two-wheeled cart along u at (u, v), its sides of boards, `load` (u, v, floor) drawing
    what it carries, its wheels painted `wheel` and its horse in the shafts."""
    long, half, floor = 3.0, 0.8, 1.0
    _wheel(p, AIR_SITE, (u + 1.3, v + half + 0.05, 0.75), 0.75, wheel)
    _air_show(p, _air_block(u, u + long, v - half, v + half, floor - 0.12, floor, wood))
    for face, length in (
        (Face(AIR_SITE, u, v - half, True), long),
        (Face(AIR_SITE, u + long, v - half, False), 2 * half),
    ):
        _pane(p, face, 0, length, floor, floor + 0.35, shade(wood, 0.95))
        _rod(p, face, (0, floor + 0.35), (length, floor + 0.35), 0.06, shade(wood, 0.7))
    load(u, v, floor)
    _wheel(p, AIR_SITE, (u + 1.3, v - half - 0.08, 0.75), 0.75, wheel)
    for dv in (-0.45, 0.45):
        _rod3(p, AIR_SITE, (u + long, v + dv, 0.95), (u + long + 2.6, v + dv, 1.6), 0.08, wood)
    _dy_horse(p, u + long + 2.4, v, horse)


def _dy_cart(
    p: Painter, u: float, v: float, churns: int, rng: random.Random, horse: RGB = (110, 76, 50)
) -> None:
    """A farmer's two-wheeled milk cart along u at (u, v), loaded with churns, its horse in the
    shafts."""

    def load(u: float, v: float, floor: float) -> None:
        for k in range(churns):
            _dy_churn(p, u + 0.45 + 0.6 * (k // 2), v - 0.3 + 0.6 * (k % 2), floor)

    _mdt_cart(p, u, v, DAIRY_BLUE, load, horse)


def _dy_cow(p: Painter, u: float, v: float, facing: int) -> None:
    """A black-and-white cow standing at (u, v), twice its size (BEAST) like every farm animal:
    as parts._cow, but casting a soft shadow on the trodden yard instead of a patch of grass."""
    x, y = _tf_at(u, v)
    m, f = BEAST, facing
    half, high, belly = 0.95 * m, 1.4 * m, 0.7 * m
    p.soft([(x - 1.2 * half, y - 0.2 * m, x + 1.3 * half, y + 0.3 * m)], (30, 26, 22), 0.35, 0.1)
    _legs(p, x, y, half, belly, m, shade(HIDE, 0.55))
    p.blob(x - half, y - high, x + half, y - belly + 0.12 * m, HIDE)
    p.blob(
        x - 0.9 * half, y - belly - 0.3 * m, x + 0.9 * half, y - belly + 0.12 * m, shade(HIDE, 0.8)
    )
    p.blob(
        x - 0.8 * half, y - high + 0.02 * m, x + 0.5 * half, y - high + 0.3 * m, shade(HIDE, 1.12)
    )
    p.blob(x - 0.1 * m, y - high + 0.15 * m, x + 0.55 * m, y - belly - 0.05 * m, PATCH)
    p.blob(x - 0.85 * m, y - high + 0.1 * m, x - 0.45 * m, y - high + 0.45 * m, PATCH)
    hx = x + f * (half + 0.22 * m)
    p.blob(hx - 0.3 * m, y - high - 0.08 * m, hx + 0.3 * m, y - high + 0.5 * m, HIDE)
    mx = hx + f * 0.12 * m
    p.blob(mx - 0.17 * m, y - high + 0.26 * m, mx + 0.17 * m, y - high + 0.52 * m, (214, 176, 164))
    for side in (-0.2, 0.2):
        _bar(
            p,
            (hx + side * m, y - high - 0.02 * m),
            (hx + side * 1.5 * m, y - high - 0.2 * m),
            0.07 * m,
            (236, 226, 200),
        )
    tail = x - f * half
    _bar(
        p,
        (tail, y - high + 0.15 * m),
        (tail - f * 0.12 * m, y - belly - 0.1 * m),
        0.08 * m,
        shade(HIDE, 0.6),
    )


def _dy_horse(p: Painter, u: float, v: float, coat: RGB, k: float = 1.7) -> None:
    """A draught horse in harness standing at (u, v) facing +u, drawn large like the farm
    animals (as bakeries._horse, at the size of the cows here): four legs with dark hooves, a
    deep barrel, an arched neck under its mane, a tail, a black collar with a brass hame."""
    hoof, mane = (36, 32, 30), shade(coat, 0.55)

    def at(a: float, s: float, h: float) -> P3:
        return u + a * k, v - s * k, h * k

    x, y = _tf_at(u, v)
    p.soft(
        [(x - 1.0 * k * M, y - 0.25 * k * M, x + 1.3 * k * M, y + 0.3 * k * M)],
        (30, 26, 22),
        0.3,
        0.1,
    )
    far, near = shade(coat, 0.72), coat
    for a in (-0.55, 0.5):
        _rod3(p, AIR_SITE, at(a, -0.18, 0.08), at(a, -0.18, 1.0), 0.15 * k, far)
        _rod3(p, AIR_SITE, at(a, -0.18, 0.0), at(a, -0.18, 0.12), 0.18 * k, hoof)
    _rod3(p, AIR_SITE, at(-0.88, 0, 1.38), at(-1.02, 0, 0.6), 0.2 * k, mane)
    body = [
        at(0.85 * math.cos(t), 0, 1.22 + 0.36 * math.sin(t)) for t in _air_steps(0, 2 * math.pi, 19)
    ]
    p.polygon([_tf_at(*q) for q in body], near)
    back = [
        at(0.8 * math.cos(t), 0, 1.3 + 0.24 * math.sin(t))
        for t in _air_steps(0.3, math.pi - 0.3, 9)
    ]
    for q0, q1 in pairwise(back):
        _rod3(p, AIR_SITE, q0, q1, 0.1 * k, shade(near, 1.16))
    neck = [at(0.5, 0, 1.38), at(0.82, 0, 1.95), at(1.06, 0, 1.92), at(0.9, 0, 1.12)]
    p.polygon([_tf_at(*q) for q in neck], near)
    _rod3(p, AIR_SITE, at(0.52, 0.02, 1.6), at(0.86, 0.02, 2.0), 0.13 * k, mane)
    head = [
        at(0.92, 0, 1.98),
        at(1.2, 0, 1.92),
        at(1.42, 0, 1.45),
        at(1.3, 0, 1.38),
        at(1.02, 0, 1.6),
    ]
    p.polygon([_tf_at(*q) for q in head], near)
    _rod3(p, AIR_SITE, at(0.98, 0, 1.98), at(0.96, 0, 2.18), 0.07 * k, near)
    for a in (-0.6, 0.48):
        _rod3(p, AIR_SITE, at(a, 0.18, 0.08), at(a, 0.18, 1.02), 0.16 * k, near)
        _rod3(p, AIR_SITE, at(a, 0.18, 0.0), at(a, 0.18, 0.12), 0.19 * k, hoof)
    strap: RGB = (40, 32, 28)
    _rod3(p, AIR_SITE, at(0.6, 0.05, 1.05), at(0.8, 0.05, 1.82), 0.24 * k, strap)
    _rod3(p, AIR_SITE, at(0.66, 0.07, 1.15), at(0.84, 0.07, 1.8), 0.06 * k, (226, 186, 92))
    _rod3(p, AIR_SITE, at(0.7, 0.06, 1.4), at(-0.6, 0.06, 1.4), 0.07 * k, strap)


def _dy_fence(p: Painter, a: tuple[float, float], b: tuple[float, float]) -> None:
    """A post-and-rail fence along the ground from `a` to `b` (u, v), 1.2 m high."""
    n = max(1, round(math.dist(a, b) / 2.4))
    post, rail = (112, 84, 56), (196, 172, 128)
    for k in range(n + 1):
        u = a[0] + (b[0] - a[0]) * k / n
        v = a[1] + (b[1] - a[1]) * k / n
        _rod3(p, AIR_SITE, (u, v, 0), (u, v, 1.25), 0.13, post)
    for z in (0.55, 1.05):
        _rod3(p, AIR_SITE, (a[0], a[1], z), (b[0], b[1], z), 0.09, rail)


def _dy_byre(p: Painter, rng: random.Random) -> None:
    """The byre: a long low whitewashed cowshed under blue slates, a row of blue stable doors
    along its front, small windows between them, ventilators along its ridge, a loft door in its
    gable with hay showing."""
    u0, u1, v0, v1 = 4.0, 20.6, 10.4, 15.6
    wall, rise = 3.1, 2.0
    front, side = _dy_block(p, u0, u1, v0, v1, wall)
    for k, s in enumerate((1.4, 5.6, 9.8, 14.0)):
        _dy_stable_door(p, front, s, s + 1.2, open_top=k % 2 == 0)
        _dy_window(p, front, s + 2.7, 1.3, 2.2, 0.8)
    _dy_window(p, side, (v1 - v0) / 2, 1.3, 2.2, 0.8)
    r = TfRoof(u0, u1, v0, v1, wall, rise, 0.45, 0.35, True, 0.0, 0.0)
    _dy_roof(p, r, 6, colour=DY_SLATE)
    g = Face(AIR_SITE, u1, v0, False)
    mid = (v1 - v0) / 2
    _pane(p, g, mid - 0.55, mid + 0.55, wall + 0.15, wall + 1.25, DY_INSIDE)
    p.blob(*g.at(mid - 0.5, wall + 0.6, 0.05), *g.at(mid + 0.45, wall + 0.1, 0.05), (214, 186, 110))
    ra = r.at(0.0, 0, 1)
    for k in range(3):
        u = u0 + 3.6 + 5.0 * k
        _air_show(
            p,
            _air_block(
                u - 0.5, u + 0.5, ra[1] - 0.45, ra[1] + 0.45, ra[2] - 0.2, ra[2] + 0.55, WHITEWASH
            ),
        )
        _air_show(
            p,
            _air_block(
                u - 0.65, u + 0.65, ra[1] - 0.6, ra[1] + 0.6, ra[2] + 0.55, ra[2] + 0.68, DY_SLATE
            ),
        )


def _dy_cow_yard(p: Painter, rng: random.Random) -> None:
    """The cow yard before the byre: trodden earth and mud fenced on three sides, a stone water
    trough and the cows, black and white, drawn twice their size (BEAST)."""
    u0, u1, v0, v1 = 6.8, 21.4, 0.6, 10.4
    _mdt_ground(
        p,
        [(u0 - 0.6, v0 - 0.4), (u1 + 0.4, v0 - 0.4), (u1 + 0.4, v1), (u0 - 0.6, v1)],
        "earth",
        21,
        fray=0.4,
    )
    mud = [
        (14.4 + 4.6 * math.cos(t), 5.4 + 2.8 * math.sin(t))
        for t in _air_steps(0, 2 * math.pi, 24)[:-1]
    ]
    lay_ground(p, AIR_SITE, mud, "mud", seed=22)
    _dy_fence(p, (u0, v0), (u0, v1))
    _air_show(p, _air_block(17.4, 19.8, 8.6, 9.3, 0, 0.6, DY_STONE))
    p.polygon(
        [
            _tf_at(17.5, 8.7, 0.56),
            _tf_at(19.7, 8.7, 0.56),
            _tf_at(19.7, 9.2, 0.56),
            _tf_at(17.5, 9.2, 0.56),
        ],
        (96, 130, 160),
    )
    for cu, cv, f in ((9.6, 6.6, 1), (14.8, 8.6, -1), (14.6, 2.0, 1), (19.6, 5.2, -1)):
        _dy_cow(p, cu, cv, f)
    _dy_fence(p, (u0, v0), (u1, v0))
    _dy_fence(p, (u1, v0), (u1, v1))


def _dy_rack(p: Painter, u0: float, u1: float, v: float) -> None:
    """A rack of wooden rails along the wall where scalded churns are hung upside down to
    drain."""
    for u in _air_steps(u0, u1, max(1, round((u1 - u0) / 2.0))):
        _rod3(p, AIR_SITE, (u, v, 0), (u, v, 1.4), 0.1, DY_WOOD)
    for z in (0.7, 1.35):
        _rod3(p, AIR_SITE, (u0, v, z), (u1, v, z), 0.08, DY_WOOD)
    for k in range(round((u1 - u0) / 0.6)):
        _dy_churn(p, u0 + 0.35 + 0.6 * k, v - 0.32, 0.0, upside=True)


def _dy_pump(p: Painter, u: float, v: float) -> None:
    """A cast-iron yard pump painted blue over a stone trough."""
    _air_show(p, _air_block(u - 0.3, u + 1.6, v - 0.45, v + 0.35, 0, 0.55, DY_STONE))
    p.polygon(
        [
            _tf_at(u - 0.22, v - 0.37, 0.52),
            _tf_at(u + 1.52, v - 0.37, 0.52),
            _tf_at(u + 1.52, v + 0.27, 0.52),
            _tf_at(u - 0.22, v + 0.27, 0.52),
        ],
        (96, 130, 160),
    )
    _air_show(p, _air_prism(u + 0.2, v + 0.65, 0, 1.4, 0.16, 0.13, 8, DAIRY_BLUE))
    _air_show(p, _air_prism(u + 0.2, v + 0.65, 1.4, 1.6, 0.18, 0.06, 8, DAIRY_BLUE))
    _rod3(p, AIR_SITE, (u + 0.2, v + 0.65, 1.25), (u + 0.2, v + 0.15, 1.05), 0.08, DAIRY_BLUE)
    _rod3(p, AIR_SITE, (u + 0.2, v + 0.65, 1.4), (u - 0.4, v + 0.65, 1.7), 0.06, DY_IRON)


def _dy_maid(p: Painter, u: float, v: float, facing: int = 1, yoke: bool = False) -> None:
    """A dairymaid in a blue print dress, a white apron and a white bonnet, a yoke of two
    pails over her shoulders if `yoke`."""
    _figure(
        p,
        AIR_SITE,
        u,
        v,
        DY_MAID,
        skirt=True,
        head="bonnet",
        hat=(246, 244, 238),
        facing=facing,
        tall=1.65,
    )
    x, y = _tf_at(u, v)
    m = M * 1.65 / 1.75
    p.polygon(
        [
            (x - 0.17 * m * facing, y - 0.3 * m),
            (x + 0.1 * m * facing, y - 0.3 * m),
            (x + 0.09 * m * facing, y - 1.05 * m),
            (x - 0.14 * m * facing, y - 1.05 * m),
        ],
        DY_APRON,
    )
    if yoke:
        a = _tf_at(u - 0.5, v + 0.5, 1.4)
        b = _tf_at(u + 0.5, v - 0.5, 1.4)
        _bar(p, a, b, 0.08 * M, DY_WOOD)
        for q in ((u - 0.5, v + 0.5), (u + 0.5, v - 0.5)):
            _rod3(p, AIR_SITE, (*q, 1.4), (*q, 0.75), 0.03, DY_IRON)
            _air_show(p, _air_prism(q[0], q[1], 0.35, 0.75, 0.2, 0.24, 10, CHURN, 0.3))


def _dy_rick(p: Painter, u: float, v: float, r: float, high: float, rng: random.Random) -> None:
    """A round rick of hay on a staddle of stones, its eaves straight and its thatched top
    pulled to a point and roped down."""
    hay: RGB = (204, 176, 104)
    thatch: RGB = (176, 150, 92)
    _air_show(p, _air_prism(u, v, 0, 0.45, r * 0.96, r * 0.96, 18, (150, 144, 132)))
    _air_show(p, _air_prism(u, v, 0.45, high * 0.6, r * 0.92, r, 18, hay))
    for _ in range(40):
        t = rng.uniform(-2.3, 0.75)
        z = rng.uniform(0.6, high * 0.58)
        q = _tf_at(u + r * 0.97 * math.cos(t), v + r * 0.97 * math.sin(t), z)
        _bar(p, q, (q[0], q[1] + 0.35 * M), 0.05 * M, shade(hay, rng.uniform(0.8, 1.1)))
    _air_show(p, _air_prism(u, v, high * 0.6, high, r * 1.12, 0.12, 18, thatch))
    for k in range(5):
        t = -2.2 + 0.72 * k
        _rod3(
            p,
            AIR_SITE,
            (u, v, high),
            (u + r * 1.1 * math.cos(t), v + r * 1.1 * math.sin(t), high * 0.6),
            0.04,
            (120, 100, 70),
        )
    _rod3(p, AIR_SITE, (u, v, high - 0.05), (u, v, high + 0.4), 0.08, thatch)


def _dy_float(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A milkman's float: a low two-wheeled cart with a big brass-bound churn and a rail round
    its bed, painted dairy blue, its pony in the shafts."""
    long, half, floor = 2.2, 0.7, 0.55
    _wheel(p, AIR_SITE, (u + 1.0, v + half + 0.05, 0.7), 0.7, DAIRY_BLUE)
    _air_show(p, _air_block(u, u + long, v - half, v + half, floor - 0.1, floor, DAIRY_BLUE))
    for face, length in (
        (Face(AIR_SITE, u, v - half, True), long),
        (Face(AIR_SITE, u + long, v - half, False), 2 * half),
    ):
        _pane(p, face, 0, length, floor, floor + 0.45, DAIRY_BLUE)
        _rod(p, face, (0.05, floor + 0.38), (length - 0.05, floor + 0.38), 0.05, (226, 186, 92))
    _air_show(p, _air_prism(u + 0.9, v, floor, floor + 1.0, 0.36, 0.36, 14, (196, 170, 96), 0.5))
    _air_show(
        p, _air_prism(u + 0.9, v, floor + 1.0, floor + 1.15, 0.38, 0.2, 14, (210, 184, 106), 0.5)
    )
    _dy_churn(p, u + 1.7, v - 0.25, floor)
    _wheel(p, AIR_SITE, (u + 1.0, v - half - 0.08, 0.7), 0.7, DAIRY_BLUE)
    for dv in (-0.4, 0.4):
        _rod3(p, AIR_SITE, (u + long, v + dv, 0.75), (u + long + 2.2, v + dv, 1.3), 0.07, DY_WOOD)
    _dy_horse(p, u + long + 2.0, v, (178, 150, 110), 1.45)


def _dy_weigh_house(p: Painter, u0: float, v0: float) -> None:
    """The weigh house at the way in: a little whitewashed hut under blue slates, a blue door and
    a window looking out over the iron plate of the weighbridge in the drive before it."""
    u1, v1 = u0 + 3.0, v0 + 2.8
    a0, a1, b0, b1 = u0 - 0.2, u0 + 3.2, v0 - 3.8, v0 - 1.2
    p.polygon([_tf_at(a0, b0), _tf_at(a1, b0), _tf_at(a1, b1), _tf_at(a0, b1)], (78, 76, 74))
    p.polygon(
        [
            _tf_at(a0 + 0.15, b0 + 0.15),
            _tf_at(a1 - 0.15, b0 + 0.15),
            _tf_at(a1 - 0.15, b1 - 0.15),
            _tf_at(a0 + 0.15, b1 - 0.15),
        ],
        (108, 104, 98),
    )
    for k in range(1, 6):
        uu = a0 + (a1 - a0) * k / 6
        _bar(p, _tf_at(uu, b0 + 0.2), _tf_at(uu, b1 - 0.2), 0.04 * M, (86, 84, 82))
    front, side = _dy_block(p, u0, u1, v0, v1, 2.6)
    _dy_window(p, front, 0.9, 1.1, 2.0, 0.9)
    _dy_door(p, front, 1.8, 2.7, 2.1)
    _dy_window(p, side, 1.4, 1.1, 2.0, 0.8)
    _dy_roof(p, TfRoof(u0, u1, v0, v1, 2.6, 1.3, 0.35, 0.3, True, 0.0, 0.0), 8)
    _dy_stack(p, u0 + 0.6, (v0 + v1) / 2 + 0.3, 3.2, 0.9)


def _dy_lamp(p: Painter, u: float, v: float) -> None:
    """A gas lamp on a fluted iron post painted dairy blue, its glass lantern under a little
    cap."""
    _air_show(p, _air_prism(u, v, 0, 0.35, 0.16, 0.12, 8, DAIRY_BLUE))
    _air_show(p, _air_prism(u, v, 0.35, 3.0, 0.07, 0.06, 8, DAIRY_BLUE))
    _rod3(p, AIR_SITE, (u - 0.3, v + 0.3, 2.7), (u + 0.3, v - 0.3, 2.7), 0.05, DAIRY_BLUE)
    _air_show(p, _air_prism(u, v, 3.0, 3.55, 0.16, 0.22, 4, (236, 226, 176), 0.4))
    _air_show(p, _air_prism(u, v, 3.55, 3.8, 0.26, 0.04, 4, DY_IRON))


def _dy_boxes(p: Painter, u: float, v: float, rows: Sequence[int]) -> None:
    """Pale wooden boxes of butter stacked at (u, v), `rows[0]` along u, `rows[1]` on those."""
    wood: RGB = (214, 190, 140)
    for level, count in enumerate(rows):
        for k in range(count):
            a = u + (k + 0.3 * level) * 0.62
            z = level * 0.42
            _air_show(p, _air_block(a, a + 0.58, v, v + 0.5, z, z + 0.4, wood))
            x, y = _tf_at(a + 0.29, v, z + 0.2)
            _bar(
                p,
                (x - 0.2 * M, y + 0.1 * M),
                (x + 0.2 * M, y + 0.2 * M),
                0.04 * M,
                shade(wood, 0.7),
            )


def mega_dairy() -> Sprite:
    """A great creamery filling its cell, the landmark of the dairy: a yard of setts behind a
    long two-storey range of whitewash and dairy blue, its middle bay standing forward under a
    gable with a clock over the blue board of the milk drop and great blue doors, a louvred
    ventilator with a cow on its vane breathing steam from its ridge; the cheese and butter store
    along one side aired through blue louvres, a boiler house with a slender white chimney banded
    in blue at the other end and three white milk tanks banded in blue on a stand; a receiving
    stage under a blue canopy at the way in, where a farmer's cart of churns is unloaded and
    churns stand in rows; churns drying upside down on a rack, a blue pump, a milk float at the
    door, dairymaids with their pails, a rick of hay and a long low byre with its cows in a
    fenced yard before it."""
    rng = random.Random(1880)
    p = Painter(72, 88, (36, 62))
    yard = [
        (6.0, 17.2),
        (22.0, 17.2),
        (24.0, 12.0),
        (36.4, 12.0),
        (36.8, 34.0),
        (38.6, 37.6),
        (6.0, 38.0),
    ]
    _mdt_ground(p, yard, "setts", 11, fray=0.5)
    drive = [
        (22.6, 11.2),
        (26.0, 0.0),
        (32.0, -1.6),
        (45.4, 0.6),
        (46.0, 4.6),
        (37.0, 12.6),
        (24.6, 13.4),
    ]
    _mdt_ground(p, drive, "gravel", 12, fray=0.7)
    _mdt_ground(
        p, [(33.6, 33.2), (37.4, 33.2), (37.6, 37.4), (33.4, 37.4)], "cinders", 13, fray=0.4
    )
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(-0.6, 32.0, 38.0, 46.8, 0, 9.0),
            _tf_cube(-0.6, 6.0, 17.0, 38.0, 0, 5.4),
            _tf_cube(32.0, 37.8, 40.2, 45.6, 0, 4.8),
            _tf_cube(4.0, 20.6, 10.4, 15.6, 0, 3.6),
        ],
        0.3,
    )
    _tf_cast(
        p,
        drive,
        [_tf_cube(37.4, 43.4, 18.8, 32.4, 0, 6.0), _tf_cube(30.4, 43.4, 5.2, 10.2, 0, 4.4)],
        0.3,
    )
    _dy_range(p)
    _dy_boiler(p, rng)
    _dy_store(p)
    for k in range(7):
        x, y = _tf_at(34.4 + 0.5 * (k % 3), 35.0 + 0.6 * (k // 3))
        p.blob(x - 0.7 * M, y - 0.5 * M, x + 0.7 * M, y + 0.2 * M, (40, 38, 40))
    _dy_rack(p, 22.0, 30.4, 37.4)
    _dy_pump(p, 8.6, 30.0)
    _dy_maid(p, 9.6, 27.0, 1, yoke=True)
    _dy_maid(p, 23.2, 33.2, -1)
    _dy_maid(p, 26.0, 33.6, 1)
    _figure(p, AIR_SITE, 19.8, 32.8, (60, 64, 80), head="top", hat=(36, 34, 36))
    _dy_float(p, 12.4, 31.6, rng)
    _dy_boxes(p, 6.8, 24.6, [3, 2, 1])
    _figure(
        p, AIR_SITE, 8.8, 23.2, (238, 236, 230), legs=(70, 70, 80), head="cap", hat=(60, 60, 70)
    )
    _dy_lamp(p, 21.2, 25.0)
    _dy_maid(p, 18.0, 22.0, -1, yoke=True)
    for cu, cv in ((15.2, 19.6), (15.8, 19.0), (16.4, 19.8)):
        _dy_churn(p, cu, cv)
    for cu, cv in ((8.2, 35.6), (8.8, 35.0), (9.4, 35.8), (29.0, 21.0), (29.6, 20.4), (30.2, 21.2)):
        _dy_churn(p, cu, cv)
    _figure(
        p,
        AIR_SITE,
        30.6,
        22.2,
        (238, 236, 230),
        legs=(70, 70, 80),
        head="cap",
        hat=(60, 60, 70),
        facing=-1,
    )
    _dy_tanks(p)
    _mdt_tree(p, 47.8, 22.4, 7.5, random.Random(4))
    _mdt_tree(p, 49.6, 27.8, 6.5, random.Random(5))
    _dy_weigh_house(p, 44.6, 13.2)
    _figure(p, AIR_SITE, 43.6, 12.4, (60, 60, 70), head="top", hat=(36, 34, 36), facing=-1)
    _dy_rick(p, -0.4, 11.6, 2.3, 5.4, rng)
    _dy_byre(p, rng)
    _dy_cart(p, 24.0, 15.0, 6, rng, (70, 56, 46))
    _dy_cow_yard(p, rng)
    _dy_stage(p, rng)
    _dy_cart(p, 33.0, 3.4, 8, rng)
    _figure(p, AIR_SITE, 32.4, 2.0, (120, 104, 80), head="cap", hat=(80, 70, 56))
    return p.sprite()


# The mega tofu maker -------------------------------------------------------------------------

TOFU_WORKER: RGB = (238, 236, 230)


def _tofu_mega_worker(p: Painter, u: float, v: float) -> None:
    """A tofu maker in white with an indigo apron and a white headband."""
    _tf_person(p, u, v, TOFU_WORKER, (70, 72, 84), apron=TOFU_INDIGO, band=(250, 250, 250))


def _tofu_bales(p: Painter, u: float, v: float, rows: Sequence[int]) -> None:
    """Straw bales of soybeans stacked at (u, v) along u, `rows[0]` deep in two rows along v,
    the next layer laid in the hollows of the one under it."""
    for level, count in enumerate(rows):
        for k in range(count):
            for row in range(2 if level == 0 else 1):
                bv = v + row * 1.0 + 0.5 * level
                _tf_tawara(p, u + k * 1.0 + 0.5 * level, bv, 0.58 * level, along_v=True, long=0.95)


def _tofu_vat(p: Painter, u: float, v: float, r: float, rng: random.Random) -> None:
    """A great round tub of cedar staves bound with bamboo hoops, the soybeans soaking in it
    swollen pale under the water."""
    high = 1.1
    _air_show(p, _air_prism(u, v, 0, high, r * 0.94, r, 18, TOFU_CEDAR))
    for zz in (0.22, 0.6, 0.95):
        pts = [
            _tf_at(u + r * math.cos(t), v + r * math.sin(t), zz * high)
            for t in _air_steps(-2.36, 0.78, 10)
        ]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.07 * M, (150, 128, 70))
    top = [
        _tf_at(u + (r - 0.06) * math.cos(t), v + (r - 0.06) * math.sin(t), high - 0.05)
        for t in _air_steps(0, 2 * math.pi, 18)
    ]
    p.polygon(top, shade(TOFU_WATER, 0.85))
    for _ in range(int(r * 14)):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, r - 0.15)
        x, y = _tf_at(u + d * math.cos(a), v + d * math.sin(a), high - 0.05)
        p.blob(x - 0.07 * M, y - 0.045 * M, x + 0.07 * M, y + 0.045 * M, (230, 214, 160))


def _tofu_soak_shed(
    p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> None:
    """The soaking shed: a roof of silver tiles on pale posts, open on every side over great
    tubs where the beans soak overnight before they are ground."""
    h = 3.0
    posts = [(u, v) for u in _air_steps(u0, u1, 2) for v in (v0, v1)]
    for pu, pv in posts:
        if pv == v1:
            _air_show(p, _air_block(pu - 0.09, pu + 0.09, pv - 0.09, pv + 0.09, 0, h, TOFU_POST))
    for vu, vv in (
        (u0 + 1.4, v0 + 3.4),
        (u0 + 3.8, v0 + 3.5),
        (u0 + 1.6, v0 + 1.3),
        (u0 + 4.0, v0 + 1.4),
    ):
        _tofu_vat(p, vu, vv, 0.95, rng)
    for pu, pv in posts:
        if pv == v0:
            _air_show(p, _air_block(pu - 0.09, pu + 0.09, pv - 0.09, pv + 0.09, 0, h, TOFU_POST))
    _air_show(p, _air_block(u0 - 0.1, u1 + 0.1, v0 - 0.12, v0 + 0.12, h - 0.25, h, TOFU_TIMBER))
    _air_show(p, _air_block(u1 - 0.12, u1 + 0.12, v0 - 0.1, v1 + 0.1, h - 0.25, h, TOFU_TIMBER))
    r = TfRoof(u0, u1, v0, v1, h, 1.5, 0.5, 0.4, True, 0.25, 0.12)
    g = _tf_gable(p, r, TOFU_PLASTER)
    _rod(p, g, (0, h + 0.05), (v1 - v0, h + 0.05), 0.14, TOFU_POST)
    _tf_slope(p, r, 1, shade(TOFU_ROOF, 0.95), None)
    _tf_slope(p, r, -1, TOFU_ROOF, 0.3)
    _tf_verges(p, r, TOFU_RIDGE)
    _tf_ridge(p, r, TOFU_RIDGE, (226, 224, 218), 0.45)


def _tofu_press_house(
    p: Painter, u0: float, u1: float, v0: float, v1: float, plan: str, rng: random.Random
) -> None:
    """The pressing house along the side of the yard: a long white workshop under a hollowed roof
    of silver tiles, its bays open to the yard under indigo noren where the curds are pressed."""
    wall = 3.4
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, TOFU_PLASTER))
    _tofu_side(p, Face(AIR_SITE, u0, v0, True), u1 - u0, wall)
    _tofu_front(p, Face(AIR_SITE, u1, v0, False), v1 - v0, wall, rng, plan)
    r = TfRoof(u0, u1, v0, v1, wall, 1.75, 0.75, 0.45, False, 0.3, 0.16)
    g = _tf_gable(p, r, TOFU_PLASTER, far=False)
    _tofu_gable_frame(p, g, r)
    _tf_slope(p, r, -1, shade(TOFU_ROOF, 0.95), None)
    _tf_slope(p, r, 1, TOFU_ROOF, 0.3)
    _tf_verges(p, r, TOFU_RIDGE, far=False)
    _tf_ridge(p, r, TOFU_RIDGE, (226, 224, 218))


def _tofu_trough(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A long granite trough where the beans are washed, fed by a bamboo spout, a shallow
    basket of washed beans on its rim."""
    _air_show(p, _air_block(u, u + 2.6, v, v + 0.9, 0, 0.6, TOFU_GRANITE))
    p.polygon(
        [
            _tf_at(u + 0.12, v + 0.12, 0.55),
            _tf_at(u + 2.48, v + 0.12, 0.55),
            _tf_at(u + 2.48, v + 0.78, 0.55),
            _tf_at(u + 0.12, v + 0.78, 0.55),
        ],
        TOFU_WATER,
    )
    for _ in range(18):
        x, y = _tf_at(rng.uniform(u + 0.3, u + 2.3), rng.uniform(v + 0.25, v + 0.65), 0.55)
        p.blob(x - 0.06 * M, y - 0.04 * M, x + 0.06 * M, y + 0.04 * M, (232, 216, 160))
    bamboo: RGB = (150, 160, 80)
    _rod3(p, AIR_SITE, (u + 2.2, v + 2.4, 1.4), (u + 2.0, v + 0.5, 1.0), 0.12, bamboo)
    for dv in (2.4, 1.6):
        _rod3(p, AIR_SITE, (u + 2.2, v + dv, 0), (u + 2.2, v + dv, 1.45), 0.08, TOFU_POST)
    x, y = _tf_at(u + 2.0, v + 0.5, 0.95)
    _bar(p, (x, y), (x, y + 0.35 * M), 0.08 * M, (214, 232, 244))


def mega_tofu_maker() -> Sprite:
    """A mega tofu works filling its cell: the great white hall at its back under a
    hip-and-gable roof of silver tiles, steam pouring from the louvred lantern along its ridge,
    its long front of shop bays under a pent roof hung with indigo noren; a stone race of running
    water along its front boxed into tanks of white tofu, turned by a great water wheel that
    drives the bean mill in a little white mill house; two white storehouses of beans with namako
    walls, straw bales stacked high, an open shed of steaming cauldrons and a soaking shed of
    great tubs; at the way in the merchant's shop of two storeys under its indigo noren, the
    straining cloths drying on poles, a well, handcarts of tubs and the workers and sellers going
    to and fro."""
    rng = random.Random(31)
    p = Painter(72, 88, (36, 62))
    yard = [
        (2.0, 12.0),
        (12.0, 7.0),
        (31.0, 7.0),
        (34.0, 11.0),
        (47.0, 15.0),
        (47.6, 31.0),
        (40.0, 36.4),
        (30.0, 37.4),
        (5.0, 37.6),
        (-3.0, 35.4),
        (-3.6, 22.0),
    ]
    _tf_yard(p, _mdt_within(yard, 1.8), "earth", 31)
    front = [(12.6, -2.8), (30.4, -2.8), (30.8, 7.6), (12.4, 7.6)]
    _tf_yard(p, _mdt_within(front, 1.8), "gravel", 32)
    _tf_yard(
        p, _mdt_within([(34.0, 0.4), (44.2, 0.4), (45.0, 13.0), (34.0, 12.0)], 1.8), "earth", 33
    )
    for k in range(9):
        x, y = _tf_at(22.0 - 0.1 * k, 8.4 + 2.2 * k)
        p.blob(x - 0.5 * M, y - 0.26 * M, x + 0.5 * M, y + 0.28 * M, shade(TOFU_STONE, 0.85))
        p.blob(x - 0.5 * M, y - 0.31 * M, x + 0.5 * M, y + 0.22 * M, (182, 178, 170))
    hall = (7.6, 29.6, 36.2, 44.0)
    mill = (-2.2, 3.2, 35.6, 40.4)
    kura_a = (33.4, 39.2, 37.6, 43.6)
    kura_b = (36.6, 42.4, 2.6, 8.6)
    shed = (30.4, 37.6, 18.4, 23.0)
    soak = (39.8, 45.0, 22.8, 28.4)
    press = (-3.4, 2.6, 12.4, 27.8)
    race = (-1.8, 28.4, 30.4, 33.2)
    shop = (13.4, 29.0, -0.8, 6.0)
    _tf_cast(
        p,
        _mdt_within(yard, 1.8),
        [
            _tf_cube(*hall, 0, 9.6),
            _tf_cube(*mill, 0, 4.9),
            _tf_cube(*kura_a, 0, 8.4),
            _tf_cube(*shed, 3.4, 4.8),
            _tf_cube(*soak, 3.0, 4.5),
            _tf_cube(-1.9, 3.9, 31.6, 32.4, 0, 5.5),
            _tf_cube(*press, 0, 5.0),
        ],
        0.3,
    )
    _tf_cast(p, _mdt_within(front, 1.8), [_tf_cube(*shop, 0, 7.8)], 0.3)
    _tofu_mill(p, *mill, rng)
    _tofu_great_hall(p, *hall, "owowowow", rng)
    _tofu_kura(p, *kura_a, 6.4)
    _tofu_bales(p, 30.6, 34.4, [3, 2, 1])
    _tofu_bales(p, 40.4, 36.8, [2, 1])
    _tofu_millstone(p, 4.0, 34.6)
    _tofu_wheel(p, 1.0, 32.0, 2.9, 0.8)
    tanks = [(6.2 + 2.6 * k, 8.4 + 2.6 * k) for k in range(8)]
    _tofu_race(p, *race, tanks, rng)
    for k in range(2):
        x0 = 13.0 + 7.8 * k
        _air_show(
            p, _air_block(x0, x0 + 1.6, race[2] - 0.2, race[3] + 0.2, 0.3, 0.45, TOFU_GRANITE)
        )
    _tofu_presses(p, 25.6, 27.4, 4)
    _tofu_press_house(p, *press, "owowow", rng)
    _tofu_soak_shed(p, *soak, rng)
    _tofu_hearth_shed(p, *shed, (32.0, 34.6, 37.2 - 0.2), rng)
    for k in range(5):
        _air_show(
            p,
            _air_block(
                28.6, 29.4, 19.0 + 0.4 * k, 19.35 + 0.4 * k, 0, 0.9 - 0.08 * k, (150, 112, 74)
            ),
        )
    _tofu_trough(p, 12.4, 24.0, rng)
    _tofu_well(p, 9.6, 15.6)
    _tofu_beans(p, 11.4, 22.6)
    for su, sv in (
        (10.6, 28.4),
        (17.4, 28.2),
        (22.6, 28.6),
        (33.8, 16.8),
        (41.0, 21.4),
        (5.0, 20.6),
        (14.6, 23.2),
    ):
        _tofu_mega_worker(p, su, sv)
    for k, (tu, tv) in enumerate(((4.4, 16.2), (5.2, 15.8), (4.8, 15.0), (4.7, 15.8))):
        z = 0.36 if k == 3 else 0.0
        _air_show(p, _air_prism(tu, tv, z, z + 0.36, 0.3, 0.33, 12, TOFU_CEDAR))
    _tofu_cloths(p, 18.0, 21.0, 21.0)
    _tofu_cloths(p, 18.6, 21.6, 18.6)
    _tofu_cloths(p, 19.2, 22.2, 16.2)
    _tf_cart(p, 25.0, 14.8, "t", rng)
    _tofu_carrier(p, 13.6, 12.6)
    _tofu_carrier(p, 31.4, 11.6)
    _tf_cart(p, 32.0, 7.4, "t", random.Random(3))
    _mdt_woodpile(p, 41.4, 46.8, 15.6, 1.7, random.Random(8))
    _tofu_mega_worker(p, 40.4, 14.0)
    _tofu_kura(p, *kura_b, 6.0)
    _tofu_bales(p, 39.0, 10.4, [2, 1])
    _tf_person(p, 39.8, 1.2, (214, 196, 150), (90, 80, 70), hat=(214, 186, 120))
    _tofu_machiya(p, *shop, "owowdwow", rng)
    _tofu_carrier(p, 31.4, -1.6)
    _tf_person(p, 16.6, -2.2, (150, 70, 80), (60, 58, 66), hat=None)
    _tf_person(p, 20.8, -1.8, (90, 96, 120), (60, 58, 66))
    ra, rb = TfHipGable(*hall, 6.6, 0.74, 1.2, 0.55).parts()["ridge"]
    for k in range(9):
        u = ra[0] + 4.4 + (rb[0] - ra[0] - 8.8) * k / 8
        _tf_steam(p, u, ra[1] - 0.8, ra[2] + 0.6, 1.6, 1.6, random.Random(60 + k), 0.6, 0.55)
    for k, u in enumerate((13.2, 18.0, 22.8)):
        _tf_steam(p, u, ra[1], ra[2] + 1.4, 8.0 - k, 4.0, random.Random(40 + k), 0.4)
    um = (shed[2] + shed[3]) / 2
    _tf_steam(p, 35.8, um, 5.6, 6.0, 3.2, rng, 0.35)
    for hu in (34.4, 37.0):
        _tf_steam(p, hu, shed[2] - 0.6, 2.4, 1.6, 1.4, random.Random(int(hu)), 0.2, 0.5)
    return p.sprite()


# The mega fish dryer --------------------------------------------------------------------------


def _fish_split_shed(
    p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> None:
    """The splitting shed: a roof of tarred boards on rough posts, open on every side over the
    trestle tables where the fish are split and gutted, baskets of fresh fish and tubs by them
    and the workers at the tables."""
    h = 3.0
    posts = [(u, v) for u in _air_steps(u0, u1, 3) for v in (v0, v1)]
    for pu, pv in posts:
        if pv == v1:
            _air_show(p, _air_block(pu - 0.1, pu + 0.1, pv - 0.1, pv + 0.1, 0, h, FISH_POLE))
    step = (u1 - u0) / 3
    for k in range(3):
        a = u0 + step * k + 0.7
        _fish_table(p, a, (v0 + v1) / 2 - 0.1)
        _fish_worker(p, a + 0.6, (v0 + v1) / 2 - 0.6, FISH_OILSKIN if k % 2 else FISH_JERSEY)
        _fish_basket(p, a + 2.6, v0 + 0.8, fish=k != 1)
    for pu, pv in posts:
        if pv == v0:
            _air_show(p, _air_block(pu - 0.1, pu + 0.1, pv - 0.1, pv + 0.1, 0, h, FISH_POLE))
    _air_show(p, _air_block(u0 - 0.1, u1 + 0.1, v0 - 0.12, v0 + 0.12, h - 0.25, h, FISH_BATTEN))
    _air_show(p, _air_block(u1 - 0.12, u1 + 0.12, v0 - 0.1, v1 + 0.1, h - 0.25, h, FISH_BATTEN))
    r = TfRoof(u0, u1, v0, v1, h, 1.8, 0.45, 0.35, True, 0.0, 0.0)
    g = _tf_gable(p, r, FISH_BOARD)
    long = v1 - v0
    for k in range(1, round(long / 0.3)):
        s = long * k / round(long / 0.3)
        zt = h + r.rise * (1 - abs(2 * s / long - 1)) - 0.12
        _pane(p, g, s - 0.15, s + 0.15, h, zt, FISH_BOARD, k=rng.uniform(0.9, 1.06))
    _tf_slope(p, r, 1, shade(FISH_TAR, 0.95), None)
    _tf_slope(p, r, -1, FISH_TAR, 0.42)
    _tf_verges(p, r, shade(FISH_BOARD, 0.8), wide=0.18)


def _fish_office(
    p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> None:
    """The fish merchant's counting house by the way in: two storeys of whitewashed fieldstone
    under red pantiles, sash windows in white frames, a black door under a fanlight, a stone
    stack on its gable with a breath of peat smoke."""
    wall = 5.4
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, FISH_WHITEWASH))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.45, shade(FISH_WHITEWASH, 0.8))
        p.glaze(
            [face.at(0, 0.45), face.at(long, 0.45), face.at(long, 1.1), face.at(0, 1.1)],
            (110, 100, 80),
            0.1,
        )
        p.glaze(
            [
                face.at(0, wall - 0.5),
                face.at(long, wall - 0.5),
                face.at(long, wall),
                face.at(0, wall),
            ],
            (20, 18, 30),
            0.2,
        )
    lw = u1 - u0
    mid = lw / 2
    _pane(p, front, mid - 0.6, mid + 0.6, 0, 2.3, FISH_FRAME)
    _pane(p, front, mid - 0.5, mid + 0.5, 0, 2.2, (40, 40, 44))
    _pane(p, front, mid - 0.5, mid + 0.5, 2.3, 2.75, (128, 148, 166))
    _ledge(p, front, mid - 0.9, mid + 0.9, 0.18, 0.5, 0.18, (190, 184, 170))
    for s in (1.1, lw - 1.1):
        _fish_sash(p, front, s, 1.0, 2.3)
    for s in (1.1, mid, lw - 1.1):
        _fish_sash(p, front, s, 3.4, 4.7)
    for s in (1.4, v1 - v0 - 1.4):
        _fish_sash(p, side, s, 1.0, 2.3)
        _fish_sash(p, side, s, 3.4, 4.7)
    r = TfRoof(u0, u1, v0, v1, wall, 2.4, 0.4, 0.3, True, 0.0, 0.0)
    g = _tf_gable(p, r, FISH_WHITEWASH)
    _fish_sash(p, g, (v1 - v0) / 2, wall + 0.4, wall + 1.4)
    _tf_slope(p, r, 1, shade(FISH_PANTILE, 0.95), None, 12)
    _tf_slope(p, r, -1, FISH_PANTILE, 0.36, 12)
    _tf_verges(p, r, (226, 222, 212), wide=0.2)
    ra, rb = r.at(0, 0, 1), r.at(1, 0, 1)
    _bar(
        p,
        _tf_at(ra[0], ra[1], ra[2] + 0.06),
        _tf_at(rb[0], rb[1], rb[2] + 0.06),
        0.18 * M,
        shade(FISH_PANTILE, 0.7),
    )
    for cu in (u0 + 0.6, u1 - 0.6):
        _air_show(
            p,
            _air_block(
                cu - 0.45,
                cu + 0.45,
                (v0 + v1) / 2 - 0.35,
                (v0 + v1) / 2 + 0.35,
                wall + 1.6,
                wall + 3.4,
                FISH_WHITEWASH,
            ),
        )
        _air_show(
            p,
            _air_block(
                cu - 0.5,
                cu + 0.5,
                (v0 + v1) / 2 - 0.4,
                (v0 + v1) / 2 + 0.4,
                wall + 3.3,
                wall + 3.5,
                (190, 184, 170),
            ),
        )
    _fish_smoke(p, u1 - 0.6, (v0 + v1) / 2, wall + 3.5, 2.6, 1.0, random.Random(91), 0.5)


def _fish_crate_on(p: Painter, u: float, v: float, z: float) -> None:
    """One slatted crate of dried fish 0.86 m a side standing at (u, v, z)."""
    _fish_crate_at(p, u + 0.43, v + 0.43, z)


def _fish_flake(p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random) -> None:
    """A flake: a low deck of slats on rough posts where salted split fish are laid out flat in
    rows to dry in the sun, pale where they have dried and silver where fresh."""
    deck = 0.85
    for u in _air_steps(u0, u1, max(2, round((u1 - u0) / 2.5))):
        for v in (v0 + 0.15, v1 - 0.15):
            _air_show(p, _air_block(u - 0.07, u + 0.07, v - 0.07, v + 0.07, 0, deck, FISH_POLE))
    p.polygon(
        [_tf_at(u0, v0, deck), _tf_at(u1, v0, deck), _tf_at(u1, v1, deck), _tf_at(u0, v1, deck)],
        shade(FISH_BOARD, 0.9),
    )
    front = Face(AIR_SITE, u0, v0, True)
    _pane(p, front, 0, u1 - u0, deck - 0.1, deck, shade(FISH_POLE, 1.1))
    _pane(p, Face(AIR_SITE, u1, v0, False), 0, v1 - v0, deck - 0.1, deck, shade(FISH_POLE, 1.1))
    for k in range(1, round((u1 - u0) / 0.22)):
        u = u0 + 0.22 * k
        _bar(p, _tf_at(u, v0, deck), _tf_at(u, v1, deck), 0.03 * M, shade(FISH_BOARD, 0.7))
    rows = max(1, round((v1 - v0 - 0.3) / 0.55))
    for row in range(rows):
        v = v0 + 0.15 + (v1 - v0 - 0.3) * (row + 0.5) / rows
        n = round((u1 - u0 - 0.4) / 0.5)
        for k in range(n):
            u = u0 + 0.2 + (u1 - u0 - 0.4) * (k + 0.5) / n + rng.uniform(-0.04, 0.04)
            tone = FISH_DRIED if rng.random() < 0.65 else FISH_SILVER
            pts = [
                (-0.26, 0.0),
                (-0.08, -0.16),
                (0.18, -0.11),
                (0.27, -0.05),
                (0.27, 0.05),
                (0.18, 0.11),
                (-0.08, 0.16),
            ]
            p.polygon([_tf_at(u + a, v + b, deck + 0.03) for a, b in pts], tone)
            _bar(
                p,
                _tf_at(u - 0.2, v, deck + 0.035),
                _tf_at(u + 0.2, v, deck + 0.035),
                0.03 * M,
                shade(tone, 0.82),
            )


def mega_fish_dryer() -> Sprite:
    """A mega fish drying works filling its cell: the tall curing hall of black tarred boards at
    its back under red pantiles with a louvred lantern along its ridge and a hoist at its gable;
    a weathered packing house with its great doors open, a whitewashed salting house with salt
    heaped in it, two stone smokehouses smoking; the drying ground of racks of poles hung with
    silver-grey split fish in rows; an open splitting shed of tables and baskets; a timber
    derrick swinging a crate of dried fish onto a cart, crates and salt barrels stacked, salt
    heaped white, and the merchant's whitewashed counting house by the way in."""
    rng = random.Random(27)
    p = Painter(72, 88, (36, 62))
    hall = (6.0, 26.0, 37.6, 44.8)
    pack = (29.0, 40.0, 32.6, 38.2)
    salt = (38.4, 46.4, 17.0, 21.8)
    office = (34.4, 40.4, 1.8, 6.8)
    split = (15.4, 27.0, -0.6, 3.8)
    smokes = ((-2.0, 1.0, 26.2, 29.2), (1.2, 4.2, 30.8, 33.8))
    racks = [(2.8 - 0.5 * k, 14.4 - 0.3 * k, 7.2 + 3.4 * k) for k in range(6)]
    crane = (27.4, 29.2)
    yard = [
        (15.0, 6.0),
        (32.0, 8.6),
        (45.0, 14.0),
        (46.4, 24.0),
        (41.0, 31.4),
        (41.0, 39.0),
        (30.0, 39.6),
        (27.0, 36.6),
        (4.0, 36.6),
        (3.6, 29.6),
        (15.6, 28.0),
    ]
    _tf_worn(
        p,
        _mdt_within([(-3.0, 4.6), (16.0, 4.6), (16.0, 26.6), (-3.0, 26.6)], 1.6),
        "earth",
        0.35,
        70,
    )
    for k, (u0, u1, v) in enumerate(racks):
        _tf_worn(
            p,
            [(u0 - 0.6, v - 1.1), (u1 + 0.6, v - 1.1), (u1 + 0.6, v + 1.1), (u0 - 0.6, v + 1.1)],
            "earth",
            0.6,
            80 + k,
        )
    _tf_yard(p, _mdt_within(yard, 1.8), "gravel", 27)
    _tf_yard(
        p, _mdt_within([(13.6, -2.6), (29.0, -2.6), (29.0, 6.0), (13.6, 6.0)], 1.8), "gravel", 28
    )
    _tf_yard(
        p, _mdt_within([(-3.0, 25.0), (5.4, 25.0), (5.4, 35.4), (-3.0, 35.4)], 1.8), "gravel", 29
    )
    _tf_yard(
        p, _mdt_within([(32.0, -1.0), (42.6, -1.0), (42.6, 9.0), (32.0, 9.0)], 1.8), "gravel", 30
    )
    _tf_cast(
        p,
        _mdt_within(yard, 1.8),
        [
            _tf_cube(*hall, 0, 9.0),
            _tf_cube(*pack, 0, 6.0),
            _tf_cube(*salt, 0, 5.1),
            _tf_cube(crane[0] - 0.2, crane[0] + 0.2, crane[1] - 0.2, crane[1] + 0.2, 0, 7.5),
        ],
        0.26,
    )
    _mdt_woodpile(p, -1.0, 4.4, 35.0, 1.6, random.Random(9))
    vents = [_fish_smokehouse(p, *sm, rng) for sm in smokes]
    _fish_curing_hall(p, *hall, rng)
    for k, (bu, bv) in enumerate(((26.8, 37.0), (27.0, 36.2), (27.8, 36.6), (26.9, 35.4))):
        _fish_barrel(p, bu, bv, salt=k % 3 != 2)
    _fish_shed(p, *pack, 3.6, "DwDw", rng)
    _fish_crates(p, 40.8, 34.0, [2, 1], 0.9)
    _fish_rack(p, *racks[5], rng, 3.0)
    _fish_crates(p, 17.4, 33.0, [4, 3, 2], 0.9)
    _fish_rack(p, *racks[4], rng, 3.0)
    tu, tv = 30.6, 25.4
    _tf_cart(p, tu + 0.6, tv - 0.1, "c", rng, (150, 126, 96))
    _fish_crane(p, crane[0], crane[1], (tu, tv), 8.0, 2.9)
    _fish_crates(p, 33.6, 27.6, [3, 2, 1], 0.9)
    _fish_worker(p, 29.0, 27.0, FISH_JERSEY)
    _fish_rack(p, *racks[3], rng, 3.0)
    _fish_shed(p, 42.4, 48.0, 24.2, 29.4, 3.0, "Dw", rng)
    for k, (bu, bv) in enumerate(((41.0, 23.4), (41.8, 23.2), (41.3, 22.7), (41.4, 23.1))):
        _fish_barrel(p, bu, bv, 0.9 if k == 3 else 0.0, salt=False)
    _fish_salt_heap(p, 35.8, 14.8, 1.3, 1.2)
    _fish_salting_shed(p, *salt, 3, rng)
    for bu, bv in ((44.0, 15.2), (44.8, 14.8), (44.4, 14.0)):
        _fish_barrel(p, bu, bv)
    _fish_flake(p, 16.6, 26.0, 22.2, 24.4, rng)
    _fish_worker(p, 20.4, 21.4, FISH_OILSKIN)
    _fish_worker(p, 24.0, 21.2, FISH_JERSEY)
    _fish_rack(p, *racks[2], rng, 3.0)
    _fish_crates(p, 29.2, 17.6, [3, 2], 0.9)
    _fish_flake(p, 17.2, 26.6, 15.8, 18.0, rng)
    _fish_worker(p, 22.0, 15.0, FISH_OILSKIN)
    _fish_rack(p, *racks[1], rng, 3.0)
    for k, (bu, bv) in enumerate(((30.8, 12.0), (31.6, 11.6), (31.2, 10.8), (30.4, 11.2))):
        _fish_barrel(p, bu, bv, salt=k != 2)
    _tf_cart(p, 21.8, 10.4, "b", rng, (150, 126, 96))
    _fish_worker(p, 16.4, 9.0, FISH_JERSEY)
    _fish_rack(p, *racks[0], rng, 3.0)
    _fish_basket(p, 15.6, 5.8)
    _fish_basket(p, 16.6, 5.4)
    _fish_split_shed(p, *split, rng)
    _fish_office(p, *office, rng)

    def crates(u: float, v: float, floor: float) -> None:
        for k in range(3):
            _fish_crate_on(p, u + 0.5 + 0.9 * k, v - 0.45, floor)
        _fish_crate_on(p, u + 0.9, v - 0.45, floor + 0.72)

    _mdt_cart(p, 40.6, 10.0, (150, 126, 96), crates, (88, 70, 56))
    _fish_worker(p, 44.8, 8.8, FISH_OILSKIN)
    _fish_worker(p, 33.0, 1.0, FISH_JERSEY)
    _figure(p, AIR_SITE, 31.6, 4.0, (54, 50, 56), head="top", hat=(30, 30, 34))
    for k, vent in enumerate(vents):
        _fish_smoke(p, *vent, 7.0, 3.0, random.Random(80 + k), 0.6)
    return p.sprite()
