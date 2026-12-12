"""The mega winery, cooperage and sugar refinery, each a whole-cell site: a château of cream stone
with two round towers among its own vineyard, a great cooperage round a yard of casks, and a sugar
refinery of brick and white blocks round its beet yard and dispatch court."""

import itertools
import math
import random

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.bakeries import _figure
from railroads.ui.pixel.art.cooperage import (
    COOP_NEW_OAK,
    COOP_OLD_OAK,
    _coop_block,
    _coop_cooper,
    _coop_rolled_cask,
    _coop_shavings_heap,
    _coop_standing,
    _coop_stave_rack,
)
from railroads.ui.pixel.art.crafts import _hip
from railroads.ui.pixel.art.grand_food import (
    CHATEAU_STONE,
    _drink_boiler,
    _drink_cask_wagon,
    _drink_clock,
    _drink_cooper_shed,
    _drink_dormer,
    _drink_fountain,
    _drink_logs,
    _drink_round_tower,
    _drink_siding,
    _drink_sign_cask,
    _drink_steam_shop,
    _sugar_block,
    _sugar_char_house,
    _sugar_flume,
    _sugar_sky_board,
    _sugar_store,
)
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import (
    COOPER_ROOF,
    COOPER_WALL,
    DUG,
    GILT,
    GRAPE,
    MILL_SLATE,
    OAK,
    SHAVINGS,
    SUGAR_BEET,
    SUGAR_BLUE,
    SUGAR_CARAMEL,
    SUGAR_GROUND,
    SUGAR_WHITE,
    VINE,
    VINE_POST,
    WINE,
    WINE_ROOF,
    _cask,
    _cask_hoops,
    _cask_rack,
    _cask_raised,
    _cask_stack,
    _cask_staves,
    _cooper_shavings,
    _food_cart,
    _on_roof,
    _roof_rows,
    _round_head,
    _sugar_awning,
    _sugar_bags,
    _sugar_beet,
    _sugar_display,
    _sugar_loaf,
    _sugar_siding,
    _sugar_stack,
    _sugar_wagon,
    _wine_cart,
    _wine_press,
    _wine_window,
)
from railroads.ui.pixel.art.painter import (
    BRICK,
    RGB,
    SLATE,
    STONE,
    TIMBER,
    WINDOW,
    Painter,
    Point,
    Sprite,
    Top,
    along_hex,
    shade,
)
from railroads.ui.pixel.art.parts import (
    METRE,
    _bar,
    _gable_across,
    _on_wall,
    _patch,
    _plinth,
    _ridge,
    _turned,
)

M = METRE

type Ground = list[tuple[float, float]]

# How far out from its middle a site's laid ground and its feet may reach, in units of the
# sprite: a little inside the line the scenery keeps a whole-cell works' foot within
# (scenery.FOOT_REACH, 31 units out), so nothing stands on the road.
CELLARS_REACH = 29.0


def _cellars_hexagon(half: float = CELLARS_REACH) -> Ground:
    """The cell's hexagon `half` units out from its middle, as corners (u, v) in metres."""
    top = half / math.sqrt(3)
    corners = (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    )
    return along_hex(((x / M + 2 * y / M) / 2, (x / M - 2 * y / M) / 2) for x, y in corners)


def _cellars_clip(shape: Ground, edge: Ground) -> Ground:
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
            if (s0 >= 0) != (s1 >= 0):
                t = s0 / (s0 - s1)
                out.append((q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t))
            if s1 >= 0:
                out.append(q1)
        if len(out) < 3:
            return []
    return out


def _cellars_yard(
    p: Painter,
    f: Frame,
    shape: Ground,
    surface: str,
    seed: int,
    fray: float = grounds.FRAY,
    kerb: bool = False,
) -> None:
    """Ground of `surface` laid over `shape` (u, v), cut to the cell's hexagon inside its fence."""
    cut = _cellars_clip(shape, _cellars_hexagon())
    if len(cut) >= 3:
        grounds.lay_ground(p, f, cut, surface, kerb=kerb, fray=fray, seed=seed)


def _cellars_span(v: float, half: float, inset: float = 0.0) -> tuple[float, float]:
    """Where a line along u at `v` runs inside the hexagon `half` units out: its first and last u,
    each `inset` metres in."""
    cut = _cellars_clip(
        [(-80, v - 0.01), (80, v - 0.01), (80, v + 0.01), (-80, v + 0.01)], _cellars_hexagon(half)
    )
    us = [u for u, _ in cut] or [0.0]
    return min(us) + inset, max(us) - inset


def _cellars_canvas() -> tuple[Painter, Frame]:
    """A painter big enough for a whole-cell site, its anchor on the middle of the cell, and the
    ground frame with (0, 0) there."""
    return Painter(70, 96, (35, 64)), Frame(0.0, 0.0)


def _cellars_shade(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """The soft shadow a block over u0..u1, v0..v1 casts on the ground at its shaded foot."""
    a, b = f.at(u1, v1), f.at(u1, v0)
    p.soft(
        [(min(a[0], b[0]) - 0.5 * M, a[1] - 0.6 * M, max(a[0], b[0]) + 1.6 * M, b[1] + 0.9 * M)],
        (34, 30, 24),
        0.32,
        0.6,
    )


# The winery --------------------------------------------------------------------------------


def _cellars_chateau(
    p: Painter,
    x: float,
    y: float,
    length: float,
    depth: float,
    storeys: int,
    bays: int,
    *,
    door: bool,
    side: int = 3,
    rise: float = 0.5,
    inset: float = 0.18,
    chimneys: tuple[float, ...] = (0.2, 0.8),
) -> Top:
    """A range of a château of cream stone `length` by `depth` metres centred on (x, y),
    `storeys` storeys of four and a half metres: stone quoins and bands, `bays` tall windows a
    storey between wine-red shutters along its lit front and `side` along its end, and a hipped
    roof of wine-red tiles `rise` of its depth high with dormers and cream chimneys; with `door`
    its middle bay is a wine-red arched door up steps under a pediment with a gilt oculus."""
    m = M
    high = storeys * 4.5 * m
    length_u, depth_u = length * m, depth * m
    top = p.hall(x, y, length_u, depth_u, high, CHATEAU_STONE, None)
    left, front, right, _ = top
    _plinth(p, top, high, CHATEAU_STONE, 0.6 * m)
    for a, b in ((left, front), (front, right)):
        for t in (0.015, 0.985):
            _bar(
                p,
                _on_wall(a, b, t, 0),
                _on_wall(a, b, t, high),
                0.5 * m,
                shade(CHATEAU_STONE, 1.08),
            )
        _bar(
            p,
            _on_wall(a, b, 0, 0.25 * m),
            _on_wall(a, b, 1, 0.25 * m),
            0.5 * m,
            shade(CHATEAU_STONE, 1.1),
        )
        for k in range(1, storeys):
            drop = k * 4.5 * m
            _bar(
                p,
                _on_wall(a, b, 0, drop),
                _on_wall(a, b, 1, drop),
                0.3 * m,
                shade(CHATEAU_STONE, 0.86),
            )
    middle = bays // 2
    for k in range(bays):
        t = (k + 0.5) / bays
        for s in range(storeys):
            if door and k == middle and s == storeys - 1:
                continue
            head = s * 4.5 * m + 1.0 * m
            _wine_window(p, left, front, length_u, t, 1.1 * m, (head, head + 2.4 * m))
    for k in range(side):
        t = (k + 0.5) / side
        for s in range(storeys):
            head = s * 4.5 * m + 1.0 * m
            _wine_window(p, front, right, depth_u, t, 1.1 * m, (head, head + 2.4 * m))
    t = (middle + 0.5) / bays
    if door:
        p.polygon(
            _round_head(left, front, length_u, t, 2.4 * m, high - 3.6 * m, high),
            shade(CHATEAU_STONE, 0.82),
        )
        p.polygon(_round_head(left, front, length_u, t, 1.9 * m, high - 3.3 * m, high), WINE)
        _bar(
            p,
            _on_wall(left, front, t, high - 3.3 * m),
            _on_wall(left, front, t, high),
            0.06 * m,
            shade(WINE, 0.6),
        )
        for k in range(3):
            p.hall(
                *_on_wall(left, front, t, high + (0.5 + 0.35 * k) * m),
                (3.8 - 0.4 * k) * m,
                (1.1 - 0.3 * k) * m,
                0.35 * m,
                shade(STONE, 1.1),
                shade(STONE, 1.22),
            )
    r = rise * depth_u
    _hip(p, top, r, inset, WINE_ROOF, (0.35, 0.7))
    if door:
        half = 1.6 * m / length_u
        base_l, base_r = (
            _on_wall(left, front, t - half * 1.6, 0),
            _on_wall(left, front, t + half * 1.6, 0),
        )
        peak = _on_wall(left, front, t, -2.6 * m)
        p.polygon([base_l, base_r, peak], CHATEAU_STONE, shade(CHATEAU_STONE, 0.6))
        _bar(p, base_l, peak, 0.25 * m, shade(CHATEAU_STONE, 1.1))
        _bar(p, peak, base_r, 0.25 * m, shade(CHATEAU_STONE, 1.1))
        ox, oy = _on_wall(left, front, t, -0.9 * m)
        p.ellipse(ox - 0.6 * m, oy - 0.6 * m, ox + 0.6 * m, oy + 0.6 * m, GILT)
    for k in range(bays):
        if door and abs(k - middle) < 1:
            continue
        dx, dy = _on_roof(top, r, (k + 0.5) / bays, 0.25)
        _drink_dormer(p, dx, dy)
    for t in chimneys:
        cx, cy = _on_roof(top, r, t, 0.95)
        p.hall(cx, cy + 0.4 * m, 0.9 * m, 1.4 * m, 2.2 * m, CHATEAU_STONE, (80, 70, 66))
    return top


def _cellars_chai(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """The chai, the long barrel hall of cream stone along v from v0 to v1 under a wine-red tiled
    roof: its end towards the court a gable with a great arched door and an oculus, and along its
    side to the court three arched doors, the middle one standing open on rows of casks in the
    cool dark inside, with small oculi under its eaves."""
    m = M
    high = 5.2
    length, depth = u1 - u0, v1 - v0
    top = p.hall(
        *f.at((u0 + u1) / 2, (v0 + v1) / 2), length * m, depth * m, high * m, CHATEAU_STONE, None
    )
    left, front, right, _ = top
    _plinth(p, top, high * m, CHATEAU_STONE, 0.6 * m)
    for a, b in ((left, front), (front, right)):
        for t in (0.02, 0.98):
            _bar(
                p,
                _on_wall(a, b, t, 0),
                _on_wall(a, b, t, high * m),
                0.45 * m,
                shade(CHATEAU_STONE, 1.08),
            )
    for t in (0.2, 0.5, 0.8):
        p.polygon(
            _round_head(front, right, depth * m, t, 3.0 * m, 1.6 * m, high * m),
            shade(CHATEAU_STONE, 0.72),
        )
        if t == 0.5:
            p.polygon(
                _round_head(front, right, depth * m, t, 2.5 * m, 1.85 * m, high * m), (30, 26, 28)
            )
            for k, s in enumerate((-0.035, 0.0, 0.035)):
                _cask(
                    p,
                    *_on_wall(front, right, t + s, high * m - (0.15 + 0.05 * k) * m),
                    "u",
                    shade(OAK, 0.6),
                )
            for s in (-0.03, 0.03):
                _cask(p, *_on_wall(front, right, t + s, high * m - 1.0 * m), "u", shade(OAK, 0.5))
            leaf = 1.25 / depth
            for s0 in (t - 0.5 * 2.5 / depth - leaf, t + 0.5 * 2.5 / depth):
                _patch(
                    p,
                    front,
                    right,
                    (s0, s0 + leaf),
                    (2.2 * m, high * m - 0.05 * m),
                    shade(WINE, 0.85),
                )
        else:
            p.polygon(
                _round_head(front, right, depth * m, t, 2.5 * m, 1.85 * m, high * m),
                shade(WINE, 0.8),
            )
            _bar(
                p,
                _on_wall(front, right, t, 1.85 * m),
                _on_wall(front, right, t, high * m),
                0.06 * m,
                shade(WINE, 0.5),
            )
    for t in (0.35, 0.65):
        ox, oy = _on_wall(front, right, t, 1.0 * m)
        p.ellipse(ox - 0.35 * m, oy - 0.5 * m, ox + 0.35 * m, oy + 0.5 * m, (54, 48, 52))
    p.polygon(
        _round_head(left, front, length * m, 0.5, 2.8 * m, 1.4 * m, high * m),
        shade(CHATEAU_STONE, 0.82),
    )
    p.polygon(_round_head(left, front, length * m, 0.5, 2.3 * m, 1.65 * m, high * m), WINE)
    _bar(
        p,
        _on_wall(left, front, 0.5, 1.65 * m),
        _on_wall(left, front, 0.5, high * m),
        0.06 * m,
        shade(WINE, 0.6),
    )
    rise = 0.42 * length * m
    _gable_across(p, top, rise, WINE_ROOF, CHATEAU_STONE)
    near = _on_wall(left, front, 0.5, -rise)
    far = _on_wall(top[3], right, 0.5, -rise)
    for k in (0.33, 0.66):
        _bar(
            p,
            _on_wall(front, near, k, 0),
            _on_wall(right, far, k, 0),
            0.07 * m,
            shade(WINE_ROOF, 0.6),
        )
    ox, oy = _on_wall(left, front, 0.5, -0.45 * rise)
    p.ellipse(ox - 0.45 * m, oy - 0.45 * m, ox + 0.45 * m, oy + 0.45 * m, shade(CHATEAU_STONE, 0.7))
    p.ellipse(ox - 0.3 * m, oy - 0.3 * m, ox + 0.3 * m, oy + 0.3 * m, (54, 48, 52))


def _cellars_press_house(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """The cuverie, an open press house: a back wall of cream stone and a wine-red tiled roof on
    stout timber posts, sheltering two wooden basket presses stained with wine and casks racked
    two high between them, with tubs of must at its foot."""
    m = M
    high = 4.4
    length, depth = u1 - u0, v1 - v0
    grounds.lay_ground(
        p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "flagstones", kerb=True, seed=51
    )
    p.hall(*f.at((u0 + u1) / 2, v1 - 0.3), length * m, 0.6 * m, high * m, CHATEAU_STONE, None)
    p.hall(
        *f.at(u0 + 0.3, (v0 + v1) / 2),
        0.6 * m,
        depth * m,
        high * m,
        shade(CHATEAU_STONE, 0.95),
        None,
    )
    for k in range(3):
        _cask_rack(p, *f.at(u0 + 1.6 + 1.0 * k, v1 - 1.2 - 1.2 * k), 1, 2)
    _wine_press(p, *f.at(u0 + 0.38 * length, (v0 + v1) / 2 + 0.3))
    _cask_rack(p, *f.at(u0 + 0.52 * length, v1 - 1.3), 4, 2)
    _wine_press(p, *f.at(u0 + 0.85 * length, (v0 + v1) / 2 + 0.2))
    for du, dv in ((0.3, -1.3), (0.62, -1.1)):
        tx, ty = f.at(u0 + du * length, v0 + 1.0 + dv * 0.3)
        _turned(p, tx, ty, [(0, 0.5 * m), (0.6 * m, 0.55 * m)], shade(OAK, 0.9), shade(WINE, 0.9))
    for u in (u0 + 0.2, (u0 + u1) / 2, u1 - 0.2):
        corner = f.at(u, v0 + 0.2)
        _bar(p, corner, (corner[0], corner[1] - high * m), 0.32 * m, shade(TIMBER, 0.72))
    corner = f.at(u1 - 0.2, v1 - 0.2)
    _bar(p, corner, (corner[0], corner[1] - high * m), 0.32 * m, shade(TIMBER, 0.62))
    left, front, right, back = (
        f.at(u0, v0 - 0.4),
        f.at(u1 + 0.4, v0 - 0.4),
        f.at(u1 + 0.4, v1),
        f.at(u0, v1),
    )
    eaves = tuple((c[0], c[1] - high * m) for c in (left, front, right, back))
    p.gable(eaves, 0.45 * depth * m, WINE_ROOF, CHATEAU_STONE)
    _roof_rows(p, eaves, 0.45 * depth * m, WINE_ROOF, (0.35, 0.7))


def _cellars_vines(p: Painter, f: Frame, u0: float, v: float, posts: int) -> None:
    """A row of vines trained along wires on posts 2 m apart from (u0, v) along u, rooted in a
    strip of dug earth: leafy cordons along the wires and purple bunches hanging under them."""
    m = M
    span = 2 * (posts - 1)
    p.polygon(
        [
            f.at(u0 - 0.5, v + 0.35),
            f.at(u0 + span + 0.5, v + 0.35),
            f.at(u0 + span + 0.5, v - 0.35),
            f.at(u0 - 0.5, v - 0.35),
        ],
        DUG,
    )
    for k in range(posts):
        _bar(p, f.at(u0 + 2 * k, v), f.at(u0 + 2 * k, v, 1.6), 0.11 * m, VINE_POST)
    _bar(p, f.at(u0, v, 1.45), f.at(u0 + span, v, 1.45), 0.04 * m, (96, 96, 96))
    rng = random.Random(int(v * 31 + u0 * 7))
    for k in range(posts - 1):
        stem = f.at(u0 + 2 * k + 1, v)
        _bar(p, stem, (stem[0], stem[1] - 0.9 * m), 0.1 * m, shade(VINE_POST, 0.8))
        for j in range(5):
            u = u0 + 2 * k + 0.2 + 0.4 * j
            lx, ly = f.at(u, v, 1.05 + 0.2 * (j % 2))
            tone = shade(VINE, rng.choice((0.8, 0.92, 1.04, 1.16)))
            p.blob(lx - 0.45 * m, ly - 0.45 * m, lx + 0.45 * m, ly + 0.4 * m, tone)
            p.blob(lx - 0.3 * m, ly - 0.42 * m, lx, ly - 0.2 * m, shade(VINE, 1.3))
        for u in (u0 + 2 * k + 0.6, u0 + 2 * k + 1.5):
            gx, gy = f.at(u, v - 0.3, 0.72)
            p.polygon(
                [
                    (gx - 0.17 * m, gy - 0.24 * m),
                    (gx + 0.17 * m, gy - 0.24 * m),
                    (gx, gy + 0.24 * m),
                ],
                GRAPE,
            )
            p.blob(gx - 0.12 * m, gy - 0.2 * m, gx, gy - 0.1 * m, shade(GRAPE, 1.5))


def _cellars_picker(
    p: Painter, f: Frame, u: float, v: float, coat: RGB, facing: int = 1, skirt: bool = False
) -> None:
    """A grape picker standing in the vines at (u, v) with a wicker hod of purple grapes on the
    back."""
    _figure(
        p,
        f,
        u,
        v,
        coat,
        head="bonnet" if skirt else "cap",
        skirt=skirt,
        hat=(214, 200, 160) if skirt else (60, 52, 44),
        facing=facing,
    )
    x, y = f.at(u - 0.25 * facing, v + 0.05, 1.05)
    hod = [
        (x - 0.28 * M, y),
        (x + 0.28 * M, y),
        (x + 0.34 * M, y - 0.75 * M),
        (x - 0.34 * M, y - 0.75 * M),
    ]
    p.polygon(hod, (176, 140, 88), (120, 92, 58))
    for k in range(3):
        _bar(
            p,
            (x - 0.3 * M, y - (0.2 + 0.2 * k) * M),
            (x + 0.3 * M, y - (0.2 + 0.2 * k) * M),
            0.04 * M,
            (136, 104, 64),
        )
    p.blob(x - 0.3 * M, y - 0.95 * M, x + 0.3 * M, y - 0.65 * M, GRAPE)
    p.blob(x - 0.18 * M, y - 0.92 * M, x, y - 0.8 * M, shade(GRAPE, 1.45))


def _cellars_yew(p: Painter, f: Frame, u: float, v: float, tall: float) -> None:
    """A clipped yew `tall` metres high in a cone on (u, v), dark green and lit on its left."""
    x, y = f.at(u, v)
    r = tall * 0.3 * M
    p.blob(x - r * 0.6, y - r * 0.25, x + r * 1.6, y + r * 0.45, (30, 36, 24), 110)
    green = (52, 82, 46)
    tip = (x, y - tall * M)
    p.polygon([(x - r, y - 0.2 * M), (x + r * 0.3, y + r * 0.3), tip], green)
    p.polygon([(x + r * 0.3, y + r * 0.3), (x + r, y - 0.2 * M), tip], shade(green, 0.72))
    p.line(
        [(x - r * 0.6, y - tall * 0.35 * M), (x - r * 0.15, y - tall * 0.75 * M)], shade(green, 1.3)
    )


def _cellars_dovecote(p: Painter, f: Frame, u: float, v: float) -> None:
    """A round pigeonnier of cream stone 5 m across and 7 m high on (u, v), a band of smooth
    stone round it to keep rats off, rows of little flight holes, and a wine-red cone with a
    lantern on its point."""
    x, y = f.at(u, v)
    r, tall = 2.5, 7.0
    _turned(p, x, y, [(0, r * M), (tall * M, r * M)], CHATEAU_STONE)
    arc = np.linspace(0.1, math.pi - 0.1, 9)
    for h, tone in ((4.0, 1.12), (4.3, 0.9)):
        for a0, a1 in itertools.pairwise(arc):
            _bar(
                p,
                (x + r * M * math.cos(a0), y - h * M + r * M / 2 * math.sin(a0)),
                (x + r * M * math.cos(a1), y - h * M + r * M / 2 * math.sin(a1)),
                0.25 * M,
                shade(CHATEAU_STONE, tone),
            )
    for h in (5.2, 6.0):
        for a in np.linspace(0.6, math.pi - 0.6, 5):
            hx, hy = x + r * M * math.cos(a), y - h * M + r * M / 2 * math.sin(a)
            p.blob(hx - 0.12 * M, hy - 0.16 * M, hx + 0.12 * M, hy + 0.1 * M, (50, 44, 46))
    p.rect(x - 0.9 * M, y - 2.2 * M + 0.5 * r * M, x - 0.1 * M, y + 0.5 * r * M - 0.1 * M, WINE)
    eave = y - tall * M
    _turned(p, x, eave, [(0, (r + 0.4) * M), (3.6 * M, 0.4 * M)], WINE_ROOF)
    _turned(p, x, eave - 3.6 * M, [(0, 0.45 * M), (0.9 * M, 0.45 * M), (1.3 * M, 0)], CHATEAU_STONE)


def mega_winery() -> Sprite:
    """A great wine estate filling its cell: a château of cream stone of two storeys, its middle
    pavilion rising to three under a steep wine-red roof, with a pediment with a gilt oculus over
    the arched door at the top of its steps, wine-red shutters at every window,
    dormers and cream chimneys, and a round tower under a tall wine-red cone at either end of its
    front. Before it lies a gravel court round a stone fountain between clipped yews, on one side
    the long chai of cream stone where the casks rest behind arched doors, on the other an open
    press house with two basket presses and a round pigeonnier behind; carts heaped with grapes
    come up the gravel drive between the rows of its own vineyard, which fills the rest of the
    cell, its pickers among the vines with hods of grapes on their backs."""
    p, f = _cellars_canvas()
    rng = random.Random(1855)
    _cellars_yard(p, f, [(-17, -3.5), (11, -3.5), (11, 11.5), (-17, 11.5)], "gravel", 61)
    _cellars_yard(p, f, [(-6.2, -40), (-1.8, -40), (-1.8, -2), (-6.2, -2)], "gravel", 62, fray=0.6)
    _cellars_yard(p, f, [(10, -3), (24, -3), (24, 8), (10, 8)], "earth", 63)
    _cellars_yard(p, f, [(-26, -10.5), (-16, -10.5), (-16, 8), (-26, 8)], "gravel", 64, fray=0.6)
    _cellars_dovecote(p, f, 15.5, 18.5)
    _cellars_shade(p, f, -17, 9, 12.5, 23.5)
    _cellars_chateau(p, *f.at(-12.5, 18), 9, 11, 2, 4, door=False, side=0, chimneys=(0.3,))
    _cellars_chateau(
        p, *f.at(-4, 17.25), 8, 12.5, 3, 3, door=True, side=0, rise=0.62, inset=0.3, chimneys=()
    )
    _cellars_chateau(p, *f.at(4.5, 18), 9, 11, 2, 4, door=False, side=3, chimneys=(0.7,))
    _drink_round_tower(p, *f.at(-17, 12.5), 3, 15, 6.5)
    _drink_round_tower(p, *f.at(9, 12.5), 3, 15, 6.5)
    _cellars_press_house(p, f, 12, 22, 4, 11)
    _cellars_shade(p, f, -25, -17, -9, 7)
    _cellars_chai(p, f, -25, -17, -9, 7)
    for u, v in ((-8.5, 9.5), (0.5, 9.5), (-8.5, -2.5), (0.5, -2.5)):
        _cellars_yew(p, f, u, v, 2.8)
    _drink_fountain(p, *f.at(-4, 4))
    _cask_rack(p, *f.at(-15, 3.5), 1, 2)
    _cask_stack(p, *f.at(-15.2, -2.5), (3, 2), "u")
    _cask(p, *f.at(-13.5, 0.5), "v")
    _figure(p, f, -12.4, 0.4, (98, 92, 84), head="cap", apron=(70, 54, 40), facing=-1)
    _figure(p, f, -9.6, 1.6, (60, 58, 70), head="top", facing=1)
    _figure(
        p, f, -9.0, 1.1, (120, 60, 74), skirt=True, head="bonnet", hat=(230, 220, 196), facing=-1
    )
    _wine_cart(p, *f.at(14.0, 0.8))
    _figure(p, f, 18.6, 1.2, (110, 96, 76), head="cap", facing=-1)
    _wine_cart(p, *f.at(-5.0, -10.0))
    for u, v in ((-15.6, -6.4), (-15.4, 5.2)):
        _cask(p, *f.at(u, v), "up")
    rows = []
    for v in np.arange(-12.4, -32, -2.2):
        a, b = _cellars_span(v, 27.0, 0.8)
        rows.append((v, a, min(b, -7.6)))
    for v in np.arange(-5.6, -32, -2.2):
        a, b = _cellars_span(v, 27.0, 0.8)
        rows.append((v, max(a, -0.4), b))
    rows.sort(key=lambda row: -row[0])
    pickers = [
        (-15.0, -17.8, (70, 90, 120), False),
        (-12.5, -22.2, (180, 160, 120), True),
        (5.5, -15.6, (150, 60, 70), True),
        (12.0, -20.0, (90, 70, 60), False),
        (2.0, -24.4, (200, 190, 170), True),
    ]
    for v, u0, u1 in rows:
        for pick in [q for q in pickers if q[1] > v]:
            pickers.remove(pick)
            _cellars_picker(p, f, pick[0], pick[1], pick[2], rng.choice((-1, 1)), pick[3])
        posts = int((u1 - u0) // 2) + 1
        if posts >= 2:
            _cellars_vines(p, f, u0, v, posts)
    return p.sprite()


# The cooperage ------------------------------------------------------------------------------


def _cellars_coop_office(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """The cooperage's counting house of red brick, two storeys under a hipped slate roof: sash
    windows under white lintels, a panelled door with a fanlight, and on its ridge a little
    weatherboarded bell turret of oak with a clock on its face and a lead cap."""
    m = M
    high = 7.6
    length, depth = u1 - u0, v1 - v0
    top = p.hall(*f.at((u0 + u1) / 2, (v0 + v1) / 2), length * m, depth * m, high * m, BRICK, None)
    left, front, right, _ = top
    _plinth(p, top, high * m, BRICK, 0.6 * m)
    for a, b, span, bays, tone in ((left, front, length, 3, 1.0), (front, right, depth, 2, 0.78)):
        _patch(p, a, b, (0, 1), (3.6 * m, 3.85 * m), shade((226, 218, 200), tone))
        for k in range(bays):
            t = (k + 0.5) / bays
            half = 0.55 / span
            for head in (1.1, 4.7):
                if a == left and k == 1 and head == 4.7:
                    continue
                _patch(
                    p,
                    a,
                    b,
                    (t - half - 0.1 / span, t + half + 0.1 / span),
                    (head * m - 0.25 * m, head * m),
                    shade((226, 218, 200), tone),
                )
                _patch(
                    p, a, b, (t - half, t + half), (head * m, (head + 1.9) * m), shade(WINDOW, tone)
                )
                _bar(
                    p,
                    _on_wall(a, b, t, head * m),
                    _on_wall(a, b, t, (head + 1.9) * m),
                    0.06 * m,
                    shade((236, 232, 222), tone),
                )
                _bar(
                    p,
                    _on_wall(a, b, t - half, (head + 0.95) * m),
                    _on_wall(a, b, t + half, (head + 0.95) * m),
                    0.08 * m,
                    shade((236, 232, 222), tone),
                )
    t = 0.5
    p.polygon(_round_head(left, front, length * m, t, 1.5 * m, 4.6 * m, high * m), (226, 218, 200))
    p.polygon(_round_head(left, front, length * m, t, 1.2 * m, 4.75 * m, high * m), (60, 74, 62))
    _patch(p, left, front, (t - 0.6 / length, t + 0.6 / length), (4.75 * m, 5.3 * m), WINDOW)
    rise = 0.42 * depth * m
    _hip(p, top, rise, 0.22, SLATE, (0.35, 0.7))
    cx, cy = _on_roof(top, rise, 0.5, 0.92)
    turret = p.hall(cx, cy + 0.3 * m, 1.8 * m, 1.8 * m, 2.6 * m, shade(COOPER_WALL, 1.05), None)
    t_left, t_front, t_right, _ = turret
    for a, b, tone in ((t_left, t_front, 1.0), (t_front, t_right, 0.78)):
        for k in range(1, 6):
            _bar(
                p,
                _on_wall(a, b, 0, k * 0.42 * m),
                _on_wall(a, b, 1, k * 0.42 * m),
                0.04 * m,
                shade(COOPER_WALL, 0.8 * tone),
            )
    _drink_clock(p, t_left, t_front, 0.5, 1.0 * m, 0.55)
    apex = ((t_left[0] + t_right[0]) / 2, (t_left[1] + t_right[1]) / 2 - 1.6 * m)
    lead = (112, 118, 124)
    p.polygon([t_left, t_front, apex], lead, shade(lead, 0.6))
    p.polygon([t_front, t_right, apex], shade(lead, 0.72), shade(lead, 0.5))
    _bar(p, apex, (apex[0], apex[1] - 1.0 * m), 0.08 * m, (50, 50, 54))
    p.polygon(
        [
            (apex[0], apex[1] - 1.0 * m),
            (apex[0] + 0.7 * m, apex[1] - 0.85 * m),
            (apex[0], apex[1] - 0.65 * m),
        ],
        GILT,
    )


def _cellars_coop_louvre(p: Painter, top: Top, rise: float, span: tuple[float, float]) -> None:
    """A louvred smoke vent along the ridge of a gable roof over `top`, `rise` high, from
    `span[0]` to `span[1]` of the way along it, smoke from the firing inside curling out of it."""
    m = M
    near, far = _ridge(top, rise)
    a, b = _on_wall(near, far, span[0], 0), _on_wall(near, far, span[1], 0)
    tall = 1.1 * m
    p.polygon([a, b, (b[0], b[1] - tall), (a[0], a[1] - tall)], shade(COOPER_WALL, 0.95))
    for k in (1, 2, 3):
        _bar(
            p,
            _on_wall(a, b, 0, -0.27 * k * m),
            _on_wall(a, b, 1, -0.27 * k * m),
            0.09 * m,
            shade(COOPER_WALL, 0.55),
        )
    w = 1.3 * m
    cap = [
        (a[0] - w * 0.6, a[1] - tall),
        (b[0] - w * 0.6, b[1] - tall),
        (b[0], b[1] - tall - 0.5 * m),
        (a[0], a[1] - tall - 0.5 * m),
    ]
    p.polygon(cap, COOPER_ROOF, shade(COOPER_ROOF, 0.6))
    cap2 = [
        (a[0], a[1] - tall - 0.5 * m),
        (b[0], b[1] - tall - 0.5 * m),
        (b[0] + w * 0.6, b[1] - tall),
        (a[0] + w * 0.6, a[1] - tall),
    ]
    p.polygon(cap2, shade(COOPER_ROOF, 0.72), shade(COOPER_ROOF, 0.5))
    for t in (0.3, 0.75):
        sx, sy = _on_wall(a, b, t, -tall - 0.4 * m)
        p.soft(
            [
                (sx - 0.4 * m, sy - 2.0 * m, sx + 1.0 * m, sy - 0.6 * m),
                (sx + 0.4 * m, sy - 3.4 * m, sx + 1.8 * m, sy - 2.0 * m),
            ],
            (176, 172, 170),
            0.5,
            0.3,
        )


def _cellars_coop_stack(p: Painter, f: Frame, u: float, v: float, tall: float) -> None:
    """The steam shop's slim riveted iron stack `tall` metres high on a square brick foot at
    (u, v), a thin trail of smoke leaving its mouth."""
    m = M
    x, y = f.at(u, v)
    p.hall(x, y, 1.6 * m, 1.6 * m, 1.4 * m, shade(BRICK, 0.9), shade(BRICK, 0.7))
    foot = y - 1.4 * m
    iron = (96, 78, 66)
    _turned(p, x, foot, [(0, 0.5 * m), (tall * m, 0.42 * m)], iron, (30, 28, 30))
    for h in np.arange(2.0, tall, 2.6):
        _bar(
            p,
            (x - 0.46 * m, foot - h * m),
            (x + 0.46 * m, foot - h * m + 0.08 * m),
            0.08 * m,
            shade(iron, 1.25),
        )
    _turned(
        p, x, foot - tall * m, [(0, 0.5 * m), (0.4 * m, 0.55 * m)], shade(iron, 0.8), (30, 28, 30)
    )
    mouth = foot - tall * m
    p.soft(
        [
            (x - 0.4 * m, mouth - 2.2 * m, x + 1.2 * m, mouth - 0.6 * m),
            (x + 0.6 * m, mouth - 3.8 * m, x + 2.6 * m, mouth - 2.2 * m),
            (x + 1.8 * m, mouth - 5.0 * m, x + 3.8 * m, mouth - 3.6 * m),
        ],
        (160, 158, 160),
        0.55,
        0.35,
    )


def _cellars_coop_saw_shed(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float
) -> None:
    """The stave mill, an open shed of oak posts under an iron-grey roof running along v: a
    circular saw on its bench inside cutting a log into staves, sawdust round its foot and
    staves stacked behind it, and a back wall of weatherboards."""
    m = M
    high = 4.2
    length, depth = u1 - u0, v1 - v0
    grounds.lay_ground(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "earth", fray=0.4, seed=71)
    p.hall(*f.at(u0 + 0.25, (v0 + v1) / 2), 0.5 * m, depth * m, high * m, COOPER_WALL, None)
    for k in range(3):
        _cask_staves(p, *f.at(u0 + 1.6, v1 - 1.6 - 1.5 * k), 10 - 3 * k)
    bx, by = f.at((u0 + u1) / 2 + 0.3, (v0 + v1) / 2)
    p.soft([(bx - 1.8 * m, by - 0.4 * m, bx + 2.2 * m, by + 1.2 * m)], SHAVINGS, 0.7, 0.3)
    bench = p.hall(bx, by, 1.2 * m, 3.6 * m, 0.9 * m, shade(TIMBER, 0.9), shade(TIMBER, 1.1))
    sx, sy = _on_wall(bench[0], bench[2], 0.5, 0)
    p.ellipse(sx - 0.55 * m, sy - 0.75 * m, sx + 0.25 * m, sy + 0.05 * m, (176, 180, 186))
    p.ellipse(sx - 0.2 * m, sy - 0.42 * m, sx - 0.05 * m, sy - 0.28 * m, (90, 92, 96))
    lx, ly = f.at((u0 + u1) / 2 + 0.3, (v0 + v1) / 2 + 2.4)
    _bar(
        p, (lx, ly - 1.2 * m), _on_wall(bench[0], bench[2], 0.4, -0.3 * m), 0.55 * m, (104, 80, 58)
    )
    _coop_cooper(p, f, (u0 + u1) / 2 + 1.4, (v0 + v1) / 2 - 1.2, -1, hammer=False)
    for v in (v0 + 0.2, (v0 + v1) / 2, v1 - 0.2):
        post = f.at(u1 - 0.2, v)
        _bar(p, post, (post[0], post[1] - high * m), 0.3 * m, shade(TIMBER, 0.62))
    post = f.at(u0 + 0.2, v0 + 0.2)
    _bar(p, post, (post[0], post[1] - high * m), 0.3 * m, shade(TIMBER, 0.75))
    eaves = tuple(
        (c[0], c[1] - high * m)
        for c in (f.at(u0, v0 - 0.3), f.at(u1 + 0.3, v0 - 0.3), f.at(u1 + 0.3, v1), f.at(u0, v1))
    )
    _gable_across(p, eaves, 0.42 * length * m, COOPER_ROOF, COOPER_WALL)


def _cellars_coop_hall(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> Top:
    """The cooper's hall: the trade's weatherboarded oak shop grown long, its doors open on a
    cask, hoops leant against its wall, a louvred smoke vent along its ridge and the great oak
    cask hooped in gilt standing on its ridge as its sign."""
    m = M
    high = 6.4
    depth = v1 - v0
    hall = _drink_cooper_shed(p, *f.at((u0 + u1) / 2, (v0 + v1) / 2), u1 - u0, depth, high)
    _cask_hoops(p, *_on_wall(hall[0], hall[1], 0.06, high * m), (0.5, 0.45, 0.42, 0.5, 0.45))
    _cask_hoops(p, *_on_wall(hall[0], hall[1], 0.8, high * m), (0.42, 0.5, 0.45))
    rise = 0.38 * depth * m
    _cellars_coop_louvre(p, hall, rise, (0.12, 0.42))
    _cellars_coop_louvre(p, hall, rise, (0.68, 0.9))
    sx, sy = _on_roof(hall, rise, 0.55, 1)
    _drink_sign_cask(p, sx, sy + 0.3 * m)
    return hall


def _cellars_coop_cart(p: Painter, f: Frame, u: float, v: float) -> None:
    """A cart with its horse in the shafts at (u, v), loaded with two tiers of new casks."""

    def casks(on_bed) -> None:
        for s in (-1.3, -0.45, 0.4, 1.25):
            _cask(p, *on_bed(s, 0.0), "u", COOP_NEW_OAK)
        for s in (-0.85, 0.0, 0.85):
            x, y = on_bed(s, 0.0)
            _cask(p, x, y - 0.74 * M, "u", COOP_NEW_OAK)

    _food_cart(p, *f.at(u, v), 3.6, 0.35, (148, 122, 86), casks)


def mega_barrel_maker() -> Sprite:
    """A great cooperage filling its cell round a yard of trodden earth strewn with shavings: the
    cooper's hall, a long weatherboarded oak shop under an iron-grey roof with louvred smoke vents
    along its ridge and a great oak cask hooped in gilt standing on it as its sign, its doors open
    on a cask; the counting house of red brick at its end with a clock in an oak turret on its
    roof; an iron-clad steam shop breathing steam beside two upright boilers and a slim guyed iron
    stack; an open stave mill with a circular saw and oak logs piled before it; a stave yard of
    seasoning cribs and racks of staves leant up to dry; casks raised and fired before the hall,
    coopers driving their hoops down; long ricks of finished casks; a cart being loaded and a
    siding of wagons stacked with casks."""
    p, f = _cellars_canvas()
    rng = random.Random(1759)
    _cellars_yard(p, f, [(-14, 3.5), (-2, 2.5), (13, 0), (13, 13.5), (-14, 13.5)], "earth", 81)
    _cellars_yard(p, f, [(-7, -12.5), (11, -12.5), (11, 3), (-7, 3)], "earth", 82, fray=1.1)
    _cellars_yard(p, f, [(9, -18.5), (22, -18.5), (22, 4.5), (9, 4.5)], "earth", 83)
    _cellars_yard(p, f, [(-20, -12), (-15.5, -12), (-15.5, -4), (-20, -4)], "earth", 84, fray=1.0)
    _cellars_yard(p, f, [(-21, 12.5), (-13, 12.5), (-13, 14.5), (-21, 14.5)], "setts", 85, fray=0.4)
    spots = []
    for cu, cv, spread, count in (
        (0.0, 8.0, 4.5, 40),
        (-7.0, 7.0, 3.0, 14),
        (14.0, -2.0, 3.0, 14),
        (-17.5, -7.0, 2.0, 10),
        (3.0, -2.0, 3.0, 8),
    ):
        for _ in range(count):
            a = rng.uniform(0, 2 * math.pi)
            d = spread * math.sqrt(rng.random())
            spots.append(f.at(cu + d * math.cos(a), cv + d * math.sin(a) * 0.7))
    _cooper_shavings(p, spots)
    _cellars_coop_stack(p, f, 17.5, 17.0, 17.0)
    _cellars_shade(p, f, -21, 12, 14, 22)
    _cellars_coop_office(p, f, -21, -13, 14.5, 22)
    _cellars_coop_hall(p, f, -13, 12, 13.5, 23.5)
    _cellars_coop_saw_shed(p, f, -27, -20, -5, 7)
    _drink_logs(p, *f.at(-24.5, -7.5), (5, 4, 3))
    _drink_logs(p, *f.at(-19.5, -10.5), (4, 3))
    _cellars_shade(p, f, 13, 23, 5, 12)
    _drink_steam_shop(p, *f.at(18, 8.5), 10, 7)
    for u, v in ((24.6, 6.8), (24.6, 10.0)):
        _drink_boiler(p, *f.at(u, v))
    for row in range(4):
        for k in range(5):
            u, v = -13.4 + 2.1 * k, -11.6 - 2.3 * row
            if u - v < 16.5:
                _cask_staves(p, *f.at(u, v), 15 - 5 * ((k + row) % 2))
    _coop_stave_rack(p, f, -17.0, -12.4, -3.0)
    _coop_stave_rack(p, f, -17.0, -12.4, -5.6)
    _coop_standing(
        p,
        f,
        [(4.0 + 0.92 * k, 12.2) for k in range(6)] + [(4.4 + 0.92 * k, 11.3) for k in range(6)],
        OAK,
    )
    for u, v in ((-6.5, 9.0), (-4.5, 10.0)):
        _cask_raised(p, *f.at(u, v))
    _coop_cooper(p, f, -5.4, 8.2, 1)
    _coop_block(p, f, -9.0, 9.4)
    _coop_shavings_heap(p, f, 0.6, 10.6)
    for u, v in ((-1.0, 6.4), (2.0, 7.4), (5.0, 6.2)):
        _cask_raised(p, *f.at(u, v), fire=True)
    _coop_cooper(p, f, 0.2, 5.4, -1)
    _coop_cooper(p, f, 3.6, 6.0, 1)
    _cask_hoops(p, *f.at(9.0, 7.0), (0.5, 0.45, 0.5))
    _coop_standing(
        p, f, [(10.4, 3.4), (11.3, 3.0), (10.7, 2.3), (11.6, 1.9), (12.5, 1.5)], COOP_OLD_OAK
    )
    for k, (u, v, rows) in enumerate(
        (
            (-4.0, -0.5, (8, 7, 6)),
            (-4.0, -4.2, (8, 7, 6, 5)),
            (6.0, -6.5, (9, 8, 7)),
            (6.5, -10.0, (8, 7, 6, 5)),
        )
    ):
        _cask_stack(p, *f.at(u, v), rows, wood=(COOP_NEW_OAK, OAK, COOP_OLD_OAK, OAK)[k])
    _cellars_coop_cart(p, f, 14.5, -2.0)
    _coop_cooper(p, f, 18.5, -3.4, -1, hammer=False)
    _coop_rolled_cask(p, f, 15.0, -7.0)
    _cask_stack(p, *f.at(13.0, -11.0), (7, 6, 5, 4), wood=COOP_NEW_OAK)
    _coop_standing(
        p,
        f,
        [(1.0 + 0.92 * k, -14.6) for k in range(7)] + [(1.4 + 0.92 * k, -15.5) for k in range(7)],
        COOP_NEW_OAK,
    )
    _drink_siding(p, *f.at(-2.0, -20.5), 25.0)
    for u in (-0.6, 6.8, 14.4):
        _drink_cask_wagon(p, *f.at(u, -20.5), (112, 58, 44))
    _cask_stack(p, *f.at(10.0, -16.4), (3, 2), "u", COOP_NEW_OAK)
    _coop_cooper(p, f, 11.8, -16.8, 1, hammer=False)
    return p.sprite()


# The sugar refinery -------------------------------------------------------------------------


def _cellars_sugar_hand(p: Painter, f: Frame, u: float, v: float, facing: int, fork: bool) -> None:
    """A refinery hand at (u, v) in a blue smock and cap, with a beet fork over his shoulder if
    `fork`."""
    _figure(p, f, u, v, (70, 96, 150), head="cap", hat=(52, 56, 70), facing=facing)
    if fork:
        a, b = f.at(u - 0.4 * facing, v, 2.1), f.at(u + 0.9 * facing, v, 0.5)
        _bar(p, a, b, 0.07 * M, (150, 118, 80))
        for k in (-1, 0, 1):
            _bar(
                p,
                b,
                (b[0] + 0.15 * k * M + 0.25 * facing * M, b[1] + 0.35 * M),
                0.05 * M,
                (90, 90, 96),
            )


def _cellars_sugar_goods_shed(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float
) -> None:
    """The sugar goods shed by the siding: a low block of caramel brick banded in white under a slate
    roof, with a timber loading platform along its front on brick piers, sliding blue doors open
    on stacked sacks, and white sacks stamped in blue waiting on the platform."""
    m = M
    high, deck = 5.0, 1.2
    length, depth = u1 - u0, v1 - v0
    top = p.hall(
        *f.at((u0 + u1) / 2, (v0 + v1) / 2), length * m, depth * m, high * m, SUGAR_CARAMEL, None
    )
    left, front, right, _ = top
    _plinth(p, top, high * m, SUGAR_CARAMEL, 1.0 * m)
    for a, b, tone in ((left, front, 1.0), (front, right, 0.8)):
        _patch(p, a, b, (0, 1), (0.6 * m, 0.85 * m), shade(SUGAR_WHITE, tone))
        _patch(p, a, b, (0, 1), (2.6 * m, 2.8 * m), shade(SUGAR_WHITE, tone))
    for t in (0.2, 0.5, 0.8):
        _patch(
            p,
            left,
            front,
            (t - 1.3 / length, t + 1.3 / length),
            (1.1 * m, (high - deck) * m),
            (44, 40, 44),
        )
        for k in range(3):
            sx, sy = _on_wall(left, front, t - 0.8 / length + 0.8 * k / length, (high - deck) * m)
            for j in range(3 - k % 2):
                p.ellipse(
                    sx - 0.35 * m,
                    sy - (0.3 + 0.32 * j) * m,
                    sx + 0.35 * m,
                    sy - 0.02 * m - 0.32 * j * m,
                    shade(SUGAR_WHITE, 0.8),
                )
        s0 = t + 1.3 / length
        _patch(p, left, front, (s0, s0 + 1.2 / length), (1.1 * m, (high - deck) * m), SUGAR_BLUE)
    _patch(p, front, right, (0.3, 0.7), (1.4 * m, 3.4 * m), shade(SUGAR_BLUE, 0.8))
    rise = 0.4 * depth * m
    p.gable(top, rise, MILL_SLATE, SUGAR_CARAMEL)
    _roof_rows(p, top, rise, MILL_SLATE, (0.5,))
    pv0 = v0 - 3.2
    plat = p.hall(
        *f.at((u0 + u1) / 2, (pv0 + v0) / 2),
        length * m,
        (v0 - pv0) * m,
        deck * m,
        SUGAR_CARAMEL,
        shade(TIMBER, 1.05),
    )
    pl, pf, pr, pb = plat
    for k in range(1, 12):
        _bar(
            p,
            _on_wall(pl, pb, k / 12, 0),
            _on_wall(pf, pr, k / 12, 0),
            0.04 * m,
            shade(TIMBER, 0.85),
        )
    _patch(p, pl, pf, (0, 1), (0, 0.3 * m), shade(TIMBER, 0.8))
    for t in np.linspace(0.05, 0.95, 7):
        _patch(p, pl, pf, (t - 0.02, t + 0.02), (0.3 * m, deck * m), shade(SUGAR_CARAMEL, 0.75))
    for u, v, rows in (
        (u0 + 1.5, v0 - 1.3, (3, 2, 1)),
        (u0 + 6.5, v0 - 1.0, (2, 1)),
        (u1 - 3.5, v0 - 1.4, (3, 2)),
    ):
        x, y = f.at(u, v, deck)
        _sugar_bags(p, x, y, rows)


def _cellars_sugar_weighbridge(p: Painter, f: Frame, u: float, v: float) -> None:
    """The weighbridge at the yard's way in: an iron plate 4 by 2.6 m let into the setts with a
    little office of caramel brick beside it under a hipped slate roof, its window looking out on the
    plate and the weighing beam behind it."""
    m = M
    plate = [f.at(u, v), f.at(u + 4.0, v), f.at(u + 4.0, v + 2.6), f.at(u, v + 2.6)]
    p.polygon(plate, (92, 92, 96), (60, 60, 64))
    for k in range(1, 6):
        _bar(
            p,
            f.at(u + 4.0 * k / 6, v + 0.1),
            f.at(u + 4.0 * k / 6, v + 2.5),
            0.04 * m,
            (120, 120, 126),
        )
    top = p.hall(*f.at(u - 2.0, v + 1.4), 3.4 * m, 2.8 * m, 3.4 * m, SUGAR_CARAMEL, None)
    left, front, right, _ = top
    _plinth(p, top, 3.4 * m, SUGAR_CARAMEL, 0.5 * m)
    _patch(p, left, front, (0.25, 0.6), (0.9 * m, 2.0 * m), shade(SUGAR_WHITE, 0.95))
    _patch(p, left, front, (0.29, 0.56), (1.0 * m, 1.9 * m), WINDOW)
    _patch(p, front, right, (0.3, 0.7), (0.9 * m, 3.4 * m), SUGAR_BLUE)
    _hip(p, top, 1.4 * m, 0.25, MILL_SLATE)
    cx, cy = _on_roof(top, 1.4 * m, 0.7, 0.9)
    p.hall(cx, cy + 0.2 * m, 0.5 * m, 0.5 * m, 1.2 * m, shade(SUGAR_CARAMEL, 0.9), (60, 50, 50))


def _cellars_sugar_beet_load(p: Painter):
    """The load of a cart heaped with sugar beet, for _food_cart."""

    def beet(on_bed) -> None:
        for k, (s, w) in enumerate(
            (s, w) for s in np.linspace(-1.4, 1.4, 6) for w in (0.5, 0.0, -0.5)
        ):
            x, y = on_bed(s, w)
            lift = 0.35 * (1 - abs(s) / 1.8) * (1 - abs(w))
            r = 0.26 * M
            p.blob(
                x - r,
                y - r * 0.8 - lift * M,
                x + r,
                y + r * 0.6 - lift * M,
                shade(SUGAR_BEET, (0.86, 1.0, 1.12)[k % 3]),
            )

    return beet


def _cellars_sugar_loaves(p: Painter):
    """The load of a cart of sugarloaves in blue paper, for _food_cart."""

    def loaves(on_bed) -> None:
        for w in (0.42, -0.3):
            for s in np.linspace(-1.3, 1.3, 6):
                _sugar_loaf(p, *on_bed(s + w * 0.3, w), 1.0 * M)

    return loaves


def mega_sugar_refinery() -> Sprite:
    """A great sugar refinery filling its cell: a seven-storey block rendered white and banded in
    sugarloaf blue, its blue name board standing on its roof, rises beside a tall cream char-house
    tower and an older cream-brick block banded in caramel, all over white ground floors with blue
    shutters, and two square stacks banded in white rise behind them. Before the white block's
    dispatch door, under a striped awning, sugarloaves in blue paper stand ranked on a stepped
    stand, sacks stamped in blue wait and a cart is loaded, beside the white sugarloaf store with
    its loaves showing through its arcade; a siding brings wagons of beet to a beet yard of long
    clamps where hands fork the beet into a concrete flume carrying it into the works."""
    p, f = _cellars_canvas()

    def up(u: float, v: float, z: float) -> Point:
        return f.at(u, v, z)

    _cellars_yard(
        p,
        f,
        [(-14, -3), (-2, -4.5), (21, -4.5), (21, 5.5), (10, 5.5), (10, 12.5), (-14, 12.5)],
        "setts",
        91,
        fray=0.7,
    )
    _cellars_yard(
        p, f, [(2, -19), (22, -19), (26, -10), (26, -3), (12, -5), (2, -12)], "setts", 94, fray=0.8
    )
    _cellars_yard(
        p, f, [(-17, -18.5), (-1, -18.5), (-1, -4.5), (-14, -4.5), (-17, -6)], "earth", 92
    )
    _cellars_yard(
        p, f, [(-25.5, -9.5), (-14.5, -9.5), (-14.5, -3.5), (-25.5, -3.5)], "earth", 93, fray=0.6
    )
    _sugar_stack(p, *f.at(-6.0, 26.6), 60 * M)
    _sugar_stack(p, *f.at(8.0, 27.0), 52 * M)
    _sugar_char_house(p, *f.at(-17.5, 18.5), 7, 28)
    _cellars_shade(p, f, -13, 11, 13, 25)
    main = _sugar_block(p, *f.at(-1, 19), 24, 12, 22, 7, (0.03, 0.6), True)
    _sugar_sky_board(p, main, 12, 12 * 0.375 * M, (0.26, 0.74), 2.6)
    _cellars_shade(p, f, -25, -15, -4, 12)
    _sugar_block(p, *f.at(-20, 4), 10, 16, 19, None, None, False)
    _cellars_shade(p, f, 11, 23, 6, 14)
    _sugar_store(p, *f.at(17, 10), 12, 8, 8)
    t = 7.5 / 10
    _sugar_awning(p, main[0], main[1], (t - 0.065, t + 0.065), 17.4 * M, 1.7, 1.0)
    _sugar_display(p, *f.at(1.8, 11.0), 3)
    _sugar_bags(p, *f.at(8.0, 11.2), (2, 1))
    _sugar_bags(p, *f.at(8.6, 9.6), (3, 2, 1))
    _sugar_bags(p, *f.at(13.0, 4.4), (3, 2))
    _figure(p, f, 4.2, 8.6, (54, 50, 56), head="top", facing=-1)
    _cellars_sugar_hand(p, f, 7.4, 8.0, 1, False)
    _food_cart(p, *f.at(3.5, 4.5), 3.4, 0.3, SUGAR_GROUND, _cellars_sugar_loaves(p))
    _cellars_sugar_hand(p, f, 2.2, 3.2, 1, False)
    _food_cart(p, *f.at(13.6, 1.6), 3.4, 0.3, SUGAR_GROUND, _cellars_sugar_loaves(p))
    _sugar_flume(p, up, (-14.6, -1.2), (-2.0, -1.2))
    _sugar_beet(p, *f.at(-21.0, -6.8), 6, 3.0, 1.8)
    _sugar_beet(p, *f.at(-9.5, -6.6), 10, 3.4, 2.2)
    _cellars_sugar_hand(p, f, -4.2, -4.0, -1, True)
    _cellars_sugar_hand(p, f, -15.2, -6.2, 1, True)
    _sugar_beet(p, *f.at(-11.0, -11.2), 10, 3.4, 2.2)
    _sugar_beet(p, *f.at(-13.0, -15.6), 8, 3.0, 2.0)
    _cellars_sugar_hand(p, f, -3.0, -14.6, -1, True)
    _cellars_sugar_weighbridge(p, f, 18.2, -6.0)
    _food_cart(p, *f.at(20.0, -4.7), 3.4, 0.5, SUGAR_GROUND, _cellars_sugar_beet_load(p))
    _figure(p, f, 17.0, -7.4, (60, 56, 52), head="cap", facing=1)
    _cellars_sugar_goods_shed(p, f, 7, 19, -14.0, -9.0)
    _cellars_sugar_hand(p, f, 12.6, -15.6, 1, False)
    _sugar_siding(p, f.at(-14.0, -20.2), f.at(23.0, -20.2))
    for u in (-10.0, -3.4, 3.2):
        _sugar_wagon(p, *f.at(u, -20.2))
    _sugar_wagon(p, *f.at(13.6, -20.2), (SUGAR_WHITE, shade(SUGAR_WHITE, 0.84)))
    return p.sprite()
