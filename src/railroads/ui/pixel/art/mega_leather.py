"""The mega works of the leather trade, each filling its whole cell: a great tanyard of ochre
beamhouses under louvred oak drying lofts round a yard of tan pits, its drying tower at the back
and its bark mill on the race, and a shoe-factory quarter of the modern age, long works of
concrete and brick round a headquarters tower with a gilt boot on its roof."""

import math
import random

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.appliances import _appl_tree
from railroads.ui.pixel.art.bakeries import _figure
from railroads.ui.pixel.art.crafts import GILT, SADDLER_BAY, _hip, _saddle_horse
from railroads.ui.pixel.art.electronics import _el_lorry
from railroads.ui.pixel.art.grand_crafts import (
    SHOE_CONCRETE,
    SHOE_STEEL,
    _leather_doors,
    _leather_grid,
    _leather_loft_block,
    _leather_rails,
    _leather_wagon,
    _leather_wheel,
)
from railroads.ui.pixel.art.homes import Face, Frame, _hall, _pane, _rod
from railroads.ui.pixel.art.industry import (
    OXBLOOD,
    SHOE_BRICK,
    SHOE_LAMPLIT,
    TAN_BARK,
    TAN_HIDES,
    TAN_LIME,
    TAN_LIQUORS,
    TAN_OAK,
    TAN_OCHRE,
    TAN_ROOF,
    TAN_SLAT,
    _crates,
    _round_head,
    _shoe_boot,
    _shoe_cartons,
    _shoe_stack,
    _stains,
    _tan_bark,
    _tan_cart,
    _tan_frame,
    _tan_louvres,
    _tan_pit,
)
from railroads.ui.pixel.art.painter import (
    CHIMNEY_SHARE,
    RGB,
    Painter,
    Sprite,
    Top,
    along_hex,
    shade,
)
from railroads.ui.pixel.art.parts import (
    METRE,
    SCALE,
    _bar,
    _gable_across,
    _on_wall,
    _patch,
    _plinth,
    _tiles,
    _turned,
)

M = METRE
# The cell round the anchor, in painter units: half its width and half its height, and how far
# out towards its edges a building's foot may reach (the game's scenery.FOOT_REACH).
LEATHER_HALF = 16 / SCALE
LEATHER_TOP = 16 / math.sqrt(3) / SCALE
LEATHER_REACH = 0.8
# The ground of the cell in metres from its middle (Frame), u along the lit walls, v back.
LEATHER_FRAME = Frame(0.0, 0.0)

TAN_STONE: RGB = (176, 166, 148)
TAN_WATER: RGB = (78, 116, 140)
TAN_STUCCO: RGB = (226, 200, 150)
TAN_SASH: RGB = (236, 230, 214)
TAN_GLASS: RGB = (62, 70, 84)
TAN_APRON: RGB = (110, 74, 48)
TAN_SHIRT: RGB = (220, 212, 192)


def _leather_cell(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the line a building's foot must stay inside, `inset` metres further in,
    on the ground (u, v) in metres: back, right back, right front, front, left front and left
    back."""
    reach = LEATHER_REACH - inset * M * math.sqrt(2) / LEATHER_HALF
    half, top = LEATHER_HALF * reach, LEATHER_TOP * reach
    corners = [(0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2)]
    corners.append((-half, -top / 2))
    return along_hex(((x + 2 * y) / 2 / M, (x - 2 * y) / 2 / M) for x, y in corners)


def _leather_clip(points: list[tuple[float, float]], inset: float) -> list[tuple[float, float]]:
    """The part of the outline `points` (u, v) inside the line a building's foot must stay
    inside, `inset` metres further in: where it reaches the edge of the cell, it runs along it."""
    cell = _leather_cell(inset)
    edges = list(zip(cell, cell[1:] + cell[:1], strict=True))
    turn = math.copysign(1, sum(a[0] * b[1] - b[0] * a[1] for a, b in edges))

    def side(a: tuple[float, float], b: tuple[float, float], q: tuple[float, float]) -> float:
        return turn * ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]))

    out = list(points)
    for a, b in edges:
        kept: list[tuple[float, float]] = []
        for q, r in zip(out, out[1:] + out[:1], strict=True):
            sq, sr = side(a, b, q), side(a, b, r)
            if sq >= 0:
                kept.append(q)
            if (sq >= 0) != (sr >= 0):
                t = sq / (sq - sr)
                kept.append((q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t))
        out = kept
    return out


def _leather_shade(p: Painter, ground: tuple[float, float, float, float], reach: float) -> None:
    """The shadow a block standing on `ground` (u0, u1, v0, v1) casts `reach` metres over the
    ground beside its shaded wall, away from the light."""
    f = LEATHER_FRAME
    _u0, u1, v0, v1 = ground
    for k, alpha in ((1.0, 0.16), (0.55, 0.14)):
        r = reach * k
        outline = [(u1, v0), (u1 + r, v0 + r * 0.4), (u1 + r, v1), (u1, v1)]
        clipped = _leather_clip(outline, 0.4)
        if len(clipped) > 2:
            p.glaze([f.at(u, v) for u, v in clipped], (24, 22, 30), alpha)


# The tanyard ------------------------------------------------------------------------------------


def _tan_lay(p: Painter, corners: list[tuple[float, float]], surface: str, seed: int) -> None:
    """Lays `surface` over the ground inside `corners` (u, v), its frayed edge melting into the
    grass, cut back along the edges of the cell where it reaches them."""
    grounds.lay_ground(p, LEATHER_FRAME, _leather_clip(corners, 1.8), surface, seed=seed)


def _tan_range_across(
    p: Painter,
    ground: tuple[float, float, float, float],
    low: float,
    rise: float,
) -> Top:
    """The long beamhouse running back along v on `ground` (u0, u1, v0, v1): ochre-washed walls
    `low` metres high with arched doors and barred windows along its shaded wall, a storey of
    louvred oak drying loft jettied over them, and a steep chestnut-tiled roof `rise` high whose
    gable faces the lit side, a louvred lantern running along its ridge. Returns the corners of
    the loft's top."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    length, depth = (u1 - u0) * M, (v1 - v0) * M
    cx, cy = f.at((u0 + u1) / 2, (v0 + v1) / 2)
    beam = p.hall(cx, cy, length, depth, low * M, TAN_OCHRE, None)
    left, front, right, _ = beam
    _plinth(p, beam, low * M, TAN_OCHRE, 0.6 * M)
    _stains(p, front, right, low * M, (0.05, 0.3, 0.55, 0.8), shade(TAN_OCHRE, 0.6), 1.4 * M)
    _leather_doors(p, front, right, depth, (0.2, 0.62), low * M, (0.36, 0.48, 0.78, 0.9))
    _leather_doors(p, left, front, length, (0.5,), low * M, ())
    storey = 2.7 * M
    loft = p.hall(cx, cy - low * M, length + 0.8 * M, depth + 0.8 * M, storey, TAN_OAK, None)
    l_left, l_front, l_right, _ = loft
    _tan_louvres(p, l_left, l_front, 4, (0.2 * M, storey - 0.1 * M), 1.0)
    _tan_louvres(p, l_front, l_right, 7, (0.2 * M, storey - 0.1 * M), 0.78)
    _gable_across(p, loft, rise * M, TAN_ROOF, TAN_OAK)
    near = _on_wall(l_left, l_front, 0.5, -rise * M)
    far = _on_wall(loft[3], l_right, 0.5, -rise * M)
    for k in range(1, 5):
        t = k / 5
        a = _on_wall(l_left, near, t, 0)
        b = _on_wall(loft[3], far, t, 0)
        p.line([a, b], shade(TAN_ROOF, 1.15))
        c = _on_wall(l_front, near, t, 0)
        d = _on_wall(l_right, far, t, 0)
        p.line([c, d], shade(TAN_ROOF, 0.62))
    lx, ly = _on_wall(near, far, 0.5, 0)
    lantern = p.hall(lx, ly + 0.4 * M, 1.6 * M, depth * 0.62, 1.3 * M, (40, 32, 28), None)
    for a, b, tone in ((lantern[0], lantern[1], 1.0), (lantern[1], lantern[2], 0.78)):
        for r in range(3):
            d = (0.18 + 0.33 * r) * M
            _patch(p, a, b, (0, 1), (d, d + 0.16 * M), shade(TAN_SLAT, tone * 1.1))
    _gable_across(p, lantern, 0.8 * M, shade(TAN_ROOF, 0.9), (40, 32, 28))
    return loft


def _tan_vane(p: Painter, x: float, y: float) -> None:
    """A gilt weather vane standing on (x, y): an iron rod with the arrow of the winds and on it
    a little hide spread as on a frame."""
    _bar(p, (x, y), (x, y - 2.4 * M), 0.12 * M, (46, 44, 46))
    _bar(p, (x - 0.8 * M, y - 1.0 * M), (x + 0.8 * M, y - 1.0 * M), 0.08 * M, (46, 44, 46))
    hide = [
        (0.0, -1.0),
        (0.35, -0.9),
        (0.75, -1.0),
        (0.6, -0.4),
        (0.65, 0.3),
        (0.85, 0.8),
        (0.3, 0.6),
        (0.0, 0.9),
        (-0.3, 0.6),
        (-0.85, 0.8),
        (-0.65, 0.3),
        (-0.6, -0.4),
        (-0.75, -1.0),
        (-0.35, -0.9),
    ]
    cx, cy = x + 0.1 * M, y - 2.0 * M
    p.polygon([(cx + a * 0.55 * M, cy + b * 0.42 * M) for a, b in hide], GILT, shade(GILT, 0.6))


def _tan_counting_house(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """The tannery's counting house on `ground` (u0, u1, v0, v1): two storeys of cream stucco
    with stone quoins, white sash windows and a panelled door under a fanlight on its lit front,
    a hipped roof of chestnut tiles, and over the door a pedimented gablet with the works' clock
    in it, a little louvred bell-cote on the ridge."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    eaves = 7.4
    lit, side = _hall(p, f, ground, 0, eaves, TAN_STUCCO)
    long, deep = u1 - u0, v1 - v0
    for face, size in ((lit, long), (side, deep)):
        _pane(p, face, 0, size, 0, 0.7, (150, 140, 124))
        _pane(p, face, 0, size, 3.5, 3.75, (214, 204, 186))
        _pane(p, face, 0, size, eaves - 0.5, eaves, (214, 204, 186))
        for s in (0.0, size - 0.5):
            for k in range(6):
                z = 0.7 + k * 1.1
                _pane(p, face, s, s + (0.6 if k % 2 else 0.45), z, z + 0.95, (214, 204, 186))
    for face, spots in ((lit, (1.6, 3.3, 5.7, 7.4)), (side, (1.8, 4.0, 6.2))):
        for s in spots:
            for z0 in (1.2, 4.4):
                _pane(p, face, s - 0.55, s + 0.55, z0 - 0.15, z0 + 2.0, TAN_SASH)
                _pane(p, face, s - 0.45, s + 0.45, z0, z0 + 1.85, TAN_GLASS)
                _pane(p, face, s - 0.45, s + 0.45, z0 + 0.92, z0 + 1.0, TAN_SASH)
                _rod(p, face, (s, z0), (s, z0 + 1.85), 0.06, TAN_SASH)
                _pane(p, face, s - 0.65, s + 0.65, z0 - 0.3, z0 - 0.15, (200, 190, 172))
    door = long / 2
    _pane(p, lit, door - 0.9, door + 0.9, 0, 3.0, (200, 190, 172))
    _pane(p, lit, door - 0.65, door + 0.65, 0, 2.35, (82, 52, 34))
    _pane(p, lit, door - 0.65, door + 0.65, 2.45, 2.85, (180, 196, 204))
    _rod(p, lit, (door, 0.1), (door, 2.3), 0.05, (62, 40, 28))
    top = (lit.at(0, eaves), lit.at(long, eaves), side.at(deep, eaves), f.at(u0, v1, eaves))
    _hip(p, top, 3.4 * M, 0.3, TAN_ROOF, (0.33, 0.66))
    gx, gy = lit.at(door, eaves)
    peak = (gx, gy - 2.4 * M)
    base_l, base_r = lit.at(door - 1.6, eaves), lit.at(door + 1.6, eaves)
    p.polygon(
        [lit.at(door - 1.4, eaves - 0.3), lit.at(door + 1.4, eaves - 0.3), base_r, peak, base_l],
        TAN_STUCCO,
        shade(TAN_STUCCO, 0.6),
    )
    _bar(p, base_l, peak, 0.3 * M, (214, 204, 186))
    _bar(p, peak, base_r, 0.3 * M, shade((214, 204, 186), 0.9))
    cx, cy = lit.at(door, eaves + 0.75)
    p.ellipse(cx - 0.75 * M, cy - 0.75 * M, cx + 0.75 * M, cy + 0.75 * M, (60, 56, 52))
    p.ellipse(cx - 0.6 * M, cy - 0.6 * M, cx + 0.6 * M, cy + 0.6 * M, (246, 242, 230))
    _bar(p, (cx, cy), (cx - 0.3 * M, cy - 0.3 * M), 0.1 * M, (30, 30, 34))
    _bar(p, (cx, cy), (cx + 0.15 * M, cy - 0.48 * M), 0.08 * M, (30, 30, 34))
    bx, by = f.at((u0 + u1) / 2, (v0 + v1) / 2, eaves + 3.4)
    cote = p.hall(bx, by + 0.3 * M, 1.3 * M, 1.3 * M, 1.4 * M, (238, 230, 212), None)
    _patch(p, cote[0], cote[1], (0.3, 0.7), (0.2 * M, 1.1 * M), (40, 32, 28))
    _patch(p, cote[1], cote[2], (0.3, 0.7), (0.2 * M, 1.1 * M), (30, 24, 22))
    apex = ((cote[0][0] + cote[2][0]) / 2, (cote[0][1] + cote[2][1]) / 2 - 1.0 * M)
    p.polygon([cote[0], cote[1], apex], shade(TAN_ROOF, 1.05), shade(TAN_ROOF, 0.6))
    p.polygon([cote[1], cote[2], apex], shade(TAN_ROOF, 0.72), shade(TAN_ROOF, 0.5))
    _bar(p, apex, (apex[0], apex[1] - 0.9 * M), 0.08 * M, (46, 44, 46))
    p.blob(apex[0] - 0.14 * M, apex[1] - 1.1 * M, apex[0] + 0.14 * M, apex[1] - 0.82 * M, GILT)


def _tan_bark_mill(p: Painter, ground: tuple[float, float, float, float]) -> Face:
    """The bark mill on `ground` (u0, u1, v0, v1): three storeys of ochre-washed walls on a
    stone plinth, a gabled tile roof, a loft door and a hoist over the yard on its lit wall,
    and small windows; returns its shaded wall, where the wheel turns."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    high = 9.0
    lit, side = _hall(p, f, ground, 0, high, TAN_OCHRE)
    long, deep = u1 - u0, v1 - v0
    for face, size in ((lit, long), (side, deep)):
        _pane(p, face, 0, size, 0, 1.2, TAN_STONE)
        _pane(p, face, 0, size, 1.1, 1.25, shade(TAN_STONE, 0.8))
        for s in (0.0, size - 0.5):
            _pane(p, face, s, s + 0.5, 1.2, high, shade(TAN_OCHRE, 0.93))
    _pane(p, side, 0.5, deep - 0.5, 1.2, 2.6, shade(TAN_OCHRE, 0.7))
    for face, spots in ((lit, (1.6, long - 1.6)), (side, (1.8, deep - 1.8))):
        for s in spots:
            for z0 in (3.6, 6.6):
                _pane(p, face, s - 0.5, s + 0.5, z0, z0 + 1.3, (52, 44, 40))
                _pane(p, face, s - 0.6, s + 0.6, z0 - 0.2, z0, TAN_STONE)
    mid = long / 2
    face_top = lit.at(0, high), lit.at(long, high)
    p.polygon(
        _round_head(*face_top, long * M, mid / long, 2.8 * M, 5.4 * M, high * M),
        shade(TAN_OCHRE, 0.78),
    )
    p.polygon(
        _round_head(*face_top, long * M, mid / long, 2.4 * M, 5.6 * M, high * M), (52, 40, 34)
    )
    _pane(p, lit, mid - 0.7, mid + 0.7, 4.0, 6.0, (110, 74, 48))
    _pane(p, lit, mid - 0.6, mid + 0.6, 6.7, 8.4, (52, 40, 34))
    _pane(p, lit, mid - 0.45, mid + 0.45, 6.8, 8.3, (110, 74, 48))
    top = (lit.at(0, high), lit.at(long, high), side.at(deep, high), f.at(u0, v1, high))
    p.gable(top, 3.6 * M, TAN_ROOF, TAN_OCHRE)
    _tiles(p, top, 3.6 * M, TAN_ROOF, (0.25, 0.5, 0.75))
    hx, hy = lit.at(mid, high + 0.4)
    arm = lit.at(mid, high + 0.4, 1.8)
    _bar(p, (hx, hy), arm, 0.25 * M, (62, 52, 48))
    _bar(p, arm, (arm[0], arm[1] + 4.0 * M), 0.05 * M, (40, 36, 34))
    p.blob(arm[0] - 0.5 * M, arm[1] + 3.8 * M, arm[0] + 0.5 * M, arm[1] + 4.7 * M, TAN_BARK)
    return side


def _tan_race(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The mill race running along v from `v[0]` to `v[1]` between `u[0]` and `u[1]`: a channel
    walled in stone, the water flowing dark in it with light on its ripples, coming out of the
    stone arch of a culvert at its far end and running under a slab into the ground at its near
    end."""
    f = LEATHER_FRAME
    (u0, u1), (v0, v1) = u, v
    p.polygon([f.at(u0, v0), f.at(u1, v0), f.at(u1, v1), f.at(u0, v1)], TAN_STONE)
    p.polygon(
        [f.at(u0 + 0.4, v0), f.at(u1 - 0.4, v0), f.at(u1 - 0.4, v1), f.at(u0 + 0.4, v1)],
        shade(TAN_STONE, 0.6),
    )
    p.polygon(
        [
            f.at(u0 + 0.4, v0, -0.3),
            f.at(u1 - 0.4, v0, -0.3),
            f.at(u1 - 0.4, v1, -0.3),
            f.at(u0 + 0.4, v1, -0.3),
        ],
        TAN_WATER,
    )
    for k in range(9):
        vv = v0 + (v1 - v0) * (k + 0.4) / 9
        uu = u0 + 0.8 + (u1 - u0 - 1.6) * ((k * 3) % 5) / 5
        _bar(p, f.at(uu, vv, -0.3), f.at(uu, vv + 1.2, -0.3), 0.1 * M, shade(TAN_WATER, 1.35))
    a, b = f.at(u0, v1, 1.4), f.at(u1, v1, 1.4)
    p.polygon([a, b, f.at(u1, v1), f.at(u0, v1)], TAN_STONE, shade(TAN_STONE, 0.6))
    span = u1 - u0
    p.polygon(
        _round_head(a, b, span * M, 0.5, (span - 1.0) * M, 0.25 * M, 1.4 * M),
        (34, 40, 44),
    )
    _bar(p, f.at(u0, v1, 1.45), f.at(u1, v1, 1.45), 0.3 * M, shade(TAN_STONE, 1.1))
    p.polygon(
        [f.at(u0, v0 + 0.6, 0.5), f.at(u1, v0 + 0.6, 0.5), f.at(u1, v0), f.at(u0, v0)],
        shade(TAN_STONE, 0.9),
        shade(TAN_STONE, 0.6),
    )
    p.polygon(
        [f.at(u0, v0, 0.5), f.at(u1, v0, 0.5), f.at(u1, v0 + 0.6, 0.5), f.at(u0, v0 + 0.6, 0.5)],
        shade(TAN_STONE, 1.1),
    )


def _tan_tanner(p: Painter, u: float, v: float, rng: random.Random, pole: bool = True) -> None:
    """A tanner in shirtsleeves and a long leather apron at (u, v), working the hides in a pit
    with a long pole if `pole`."""
    f = LEATHER_FRAME
    shirt = TAN_SHIRT if rng.random() < 0.6 else (150, 160, 176)
    facing = 1 if rng.random() < 0.5 else -1
    _figure(p, f, u, v, shirt, apron=TAN_APRON, head="cap", hat=(70, 60, 52), facing=facing)
    if pole:
        x, y = f.at(u, v)
        hand = (x + 0.3 * M * facing, y - 1.2 * M)
        _bar(
            p,
            (hand[0] - 0.5 * M * facing, hand[1] - 1.2 * M),
            (hand[0] + 0.9 * M * facing, hand[1] + 1.3 * M),
            0.09 * M,
            (120, 96, 66),
        )


def _tan_roll(p: Painter, u: float, v: float, z: float, colour: RGB) -> None:
    """A finished hide of leather rolled up and tied, 1.4 m long, lying along u at (u, v), `z`
    up: a round end showing the turns of the roll."""
    f = LEATHER_FRAME
    r = 0.28
    a, b = f.at(u, v, z + r), f.at(u + 1.4, v, z + r)
    _bar(p, a, b, 2 * r * M, colour)
    _bar(p, (a[0], a[1] - r * 0.6 * M), (b[0], b[1] - r * 0.6 * M), 0.18 * M, shade(colour, 1.2))
    for t in (0.25, 0.75):
        c = _on_wall(a, b, t, 0)
        _bar(p, (c[0], c[1] - r * M), (c[0], c[1] + r * M), 0.08 * M, (60, 44, 32))
    p.ellipse(a[0] - r * M, a[1] - r * M, a[0] + r * M * 0.8, a[1] + r * M, shade(colour, 1.12))
    p.ellipse(
        a[0] - r * 0.4 * M,
        a[1] - r * 0.4 * M,
        a[0] + r * 0.3 * M,
        a[1] + r * 0.4 * M,
        shade(colour, 0.7),
    )


def _tan_dray(p: Painter, u: float, v: float) -> None:
    """A long flat dray standing along u at (u, v), loaded with rolls of finished leather, its
    horse in the shafts towards the viewer's left."""
    f = LEATHER_FRAME
    wood = (128, 92, 60)
    x, y = f.at(u, v)
    p.blob(x - 1.5 * M, y - 0.6 * M, x + 4.2 * M, y + 1.6 * M, (50, 46, 40), 90)
    lit, _side = _hall(p, f, (u, u + 4.0, v - 0.8, v + 0.8), 0.7, 1.0, wood, shade(wood, 1.15))
    for k in range(3):
        for j in range(2):
            _tan_roll(p, u + 0.3 + 1.2 * k, v + 0.5 - 0.6 * j, 1.0, TAN_HIDES[(k + j) % 3])
    for k in range(2):
        _tan_roll(p, u + 0.9 + 1.2 * k, v + 0.2, 1.5, TAN_HIDES[(k + 1) % 3])
    for s in (0.7, 3.3):
        wx, wy = lit.at(s, 0.55, 0.1)
        p.ellipse(wx - 0.55 * M, wy - 0.55 * M, wx + 0.55 * M, wy + 0.55 * M, (70, 52, 40))
        p.ellipse(wx - 0.38 * M, wy - 0.38 * M, wx + 0.38 * M, wy + 0.38 * M, (128, 92, 60))
    hx, hy = f.at(u - 2.4, v - 0.2)
    _saddle_horse(p, hx, hy, SADDLER_BAY, -1, None)


def _tan_beam(p: Painter, u: float, v: float) -> None:
    """A beamsman's fleshing beam at (u, v): a board sloping up on its leg, a hide thrown over
    it, and the beamsman in his apron standing at it."""
    f = LEATHER_FRAME
    low, high = f.at(u, v, 0.2), f.at(u + 1.6, v, 1.1)
    _bar(p, f.at(u + 1.4, v), high, 0.12 * M, TAN_OAK)
    _bar(p, low, high, 0.35 * M, shade(TAN_OAK, 1.2))
    hide = TAN_HIDES[0]
    p.polygon(
        [
            f.at(u + 0.5, v, 0.75),
            f.at(u + 1.7, v, 1.25),
            f.at(u + 1.9, v, 0.7),
            f.at(u + 1.6, v, 0.2),
            f.at(u + 0.9, v, 0.25),
        ],
        hide,
        shade(hide, 0.6),
    )
    _figure(
        p,
        LEATHER_FRAME,
        u + 2.6,
        v,
        TAN_SHIRT,
        apron=TAN_APRON,
        head="cap",
        hat=(70, 60, 52),
        facing=-1,
    )


TAN_STOCK: RGB = (184, 140, 98)


def _tan_chimney(p: Painter, u: float, v: float, tall: float) -> None:
    """The boiler chimney of the tannery standing at (u, v), drawn for `tall` metres and lowered
    (CHIMNEY_SHARE): a square base of stone, a round shaft of buff stock brick tapering up from
    3 m across to 2 m, two dark iron bands round it, a corbelled cap blackened by soot and a
    thin plume of pale smoke drifting off it."""
    f = LEATHER_FRAME
    x, y = f.at(u, v)
    high = tall * CHIMNEY_SHARE
    base = 3.0
    p.hall(x, y, 3.4 * M, 3.4 * M, base * M, TAN_STONE, shade(TAN_STONE, 1.1))
    foot = y - base * M
    r0, r1 = 1.5 * M, 1.0 * M
    _turned(p, x, foot, [(0, r0), ((high - base) * M, r1)], TAN_STOCK)
    for k in (0.45, 0.8):
        h = (high - base) * M * k
        r = r0 + (r1 - r0) * k
        _turned(p, x, foot - h, [(0, r * 1.06), (0.3 * M, r * 1.06)], (60, 56, 54))
    top = foot - (high - base) * M
    _turned(
        p,
        x,
        top + 1.0 * M,
        [(0, r1 * 1.1), (0.5 * M, r1 * 1.35), (1.2 * M, r1 * 1.35)],
        (70, 60, 56),
        (34, 30, 30),
    )
    for k in range(3):
        r = (0.9 + 0.45 * k) * M
        cx, cy = x + (0.6 + 1.3 * k) * M, top - (1.4 + 2.2 * k) * M
        p.blob(cx - r, cy - r, cx + r, cy + r, shade((214, 212, 216), 1.0 - 0.05 * k), 200 - 40 * k)


def _tan_lucam(p: Painter, u: float, v: float, z0: float, z1: float, rope: float) -> None:
    """A lucam jutting 1.4 m out of a loft wall at (u, v), from `z0` to `z1` up: a boarded oak
    housing 2.6 m wide under its own little tiled gable, its loading doors open on the dark loft,
    a hoist beam over them and the rope hanging `rope` metres down from it."""
    f = LEATHER_FRAME
    ground = (u - 1.3, u + 1.3, v - 1.4, v)
    lit, side = _hall(p, f, ground, z0, z1, shade(TAN_OAK, 1.15))
    for s in (0.6, 1.3, 2.0):
        _rod(p, lit, (s, z0 + 0.1), (s, z1 - 0.1), 0.05, shade(TAN_OAK, 0.8))
    _pane(p, lit, 0.7, 1.9, z0 + 0.2, z1 - 0.6, (34, 26, 22))
    _pane(p, lit, 0.15, 0.65, z0 + 0.2, z1 - 0.6, shade(TAN_OAK, 1.3))
    top = (lit.at(0, z1), lit.at(2.6, z1), side.at(1.4, z1), f.at(u - 1.3, v, z1))
    _gable_across(p, top, 1.3 * M, TAN_ROOF, shade(TAN_OAK, 1.15))
    beam = lit.at(1.3, z1 + 0.3, 1.6)
    _bar(p, lit.at(1.3, z1 + 0.3), beam, 0.25 * M, (62, 52, 48))
    _bar(p, beam, (beam[0], beam[1] + rope * M), 0.05 * M, (40, 36, 34))


def _tan_bark_shed(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """A long open-fronted bark shed on `ground` (u0, u1, v0, v1): a boarded back wall, oak posts
    along its open front, oak bark tied in bundles stacked high inside it with their cut ends
    towards the yard, and a tiled roof."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    eaves = 3.6
    back, _ = _hall(p, f, (u0, u1, v1 - 0.3, v1), 0, eaves, shade(TAN_OAK, 0.9))
    for k in range(int(u1 - u0) * 2):
        s = k * 0.5
        _rod(p, back, (s, 0.1), (s, eaves - 0.1), 0.04, shade(TAN_OAK, 0.7))
    bays = round((u1 - u0) / 4)
    width = (u1 - u0) / bays
    for b in range(bays):
        s0, s1 = u0 + b * width + 0.35, u0 + (b + 1) * width - 0.35
        high = 2.6 - 0.4 * (b % 2)
        lit, _side = _hall(
            p, f, (s0, s1, v0 + 0.6, v1 - 0.4), 0, high, shade(TAN_BARK, 0.8), shade(TAN_BARK, 1.05)
        )
        rows, cols = int(high / 0.5), int((s1 - s0) / 0.55)
        for r in range(rows):
            for c in range(cols):
                cx, cy = lit.at(0.3 + c * 0.55 + 0.27 * (r % 2), 0.25 + r * 0.5)
                tone = 1.15 if (r + c) % 3 else 0.95
                p.blob(
                    cx - 0.26 * M,
                    cy - 0.22 * M,
                    cx + 0.26 * M,
                    cy + 0.22 * M,
                    shade(TAN_BARK, tone),
                )
                p.blob(
                    cx - 0.12 * M, cy - 0.1 * M, cx + 0.1 * M, cy + 0.1 * M, shade(TAN_BARK, 0.7)
                )
    for k in range(bays + 1):
        x, y = f.at(u0 + k * width, v0)
        _bar(p, (x, y), (x, y - eaves * M), 0.3 * M, shade(TAN_OAK, 1.2))
    top = (f.at(u0, v0, eaves), f.at(u1, v0, eaves), f.at(u1, v1, eaves), f.at(u0, v1, eaves))
    p.gable(top, 1.8 * M, TAN_ROOF, TAN_OAK)
    _tiles(p, top, 1.8 * M, TAN_ROOF, (0.33, 0.66))


def mega_tannery() -> Sprite:
    """A great leather works filling its whole cell. At its back corner rises the drying tower,
    an ochre beamhouse under five storeys of louvred oak drying lofts with hides hanging behind
    the slats, its hipped roof crowned by a louvred vent and a gilt vane in the shape of a hide;
    beside it the long drying range runs along the back, three storeys of lofts over its
    beamhouse, a lucam hoisting rolls of finished leather onto a dray, and down the left side
    the lime beamhouse with a louvred lantern on its ridge, its lime pits and white heaps before
    its gable. In the middle lies the tanyard, forty oak-kerbed pits in five rows brimming with
    bark liquor from pale to near black, tanners working the hides in them with long poles and a
    beamsman fleshing a hide at the beamhouse door. On the right the bark mill turns its
    undershot wheel on a stone-walled race, heaps of oak bark at its door and the round stack of
    the boiler house smoking behind it. Along the front two rows of hides stand stretched in oak
    frames before the open bark shed, carts of raw hides come in along the setts, and on the
    front corner stands the stucco counting house with the works' clock in a gablet over its
    door."""
    rng = random.Random(1871)
    f = LEATHER_FRAME
    p = Painter(70, 76, (35, 54))
    tower = (-22.0, -11.5, 13.0, 23.5)
    range_ = (-10.7, 14.5, 13.5, 23.5)
    beamhouse = (-24.0, -14.0, -8.0, 10.5)
    office = (11.5, 21.0, -23.0, -16.0)
    mill = (16.5, 24.5, 0.0, 9.0)
    _tan_lay(p, [(-13.0, -8.5), (14.5, -8.5), (14.5, 11.0), (-13.0, 11.0)], "mud", 71)
    _tan_lay(p, [(-13.5, -13.0), (34.0, -13.0), (34.0, -8.5), (-13.5, -8.5)], "setts", 72)
    _tan_lay(p, [(-14.0, -13.0), (-11.5, -13.0), (-11.5, 11.0), (-14.0, 11.0)], "setts", 73)
    _tan_lay(p, [(-11.5, 10.5), (15.0, 10.5), (15.0, 13.5), (-11.5, 13.5)], "setts", 74)
    _tan_lay(p, [(-24.0, -16.0), (-14.0, -16.0), (-14.0, -8.0), (-24.0, -8.0)], "mud", 75)
    _tan_lay(p, [(15.0, -8.5), (25.0, -8.5), (25.0, 13.0), (17.0, 16.5), (15.0, 13.0)], "earth", 76)
    _tan_lay(p, [(-11.0, -23.0), (11.0, -23.0), (11.0, -13.0), (-11.0, -13.0)], "earth", 77)
    _tan_lay(p, [(12.0, -24.8), (21.0, -24.8), (21.0, -23.0), (12.0, -23.0)], "flagstones", 78)
    lx, ly = f.at(-19.0, -12.0)
    p.soft([(lx - 5 * M, ly - 2.5 * M, lx + 5 * M, ly + 2.5 * M)], TAN_LIME, 0.35, 0.6)
    _tan_race(p, (25.2, 27.8), (-6.0, 12.5))
    _leather_shade(p, tower, 4.0)
    t_beam = _leather_loft_block(
        p, *f.at(-16.75, 18.25), 10.5 * M, 10.5 * M, 4.6 * M, 5, 6.5 * M, 1, hipped=True
    )
    _leather_doors(p, t_beam[0], t_beam[1], 10.5 * M, (0.5,), 4.6 * M, (0.18, 0.82))
    vx, vy = f.at(-16.75, 18.25, 4.6 + 5 * 2.7 + 6.5 - 0.6)
    _tan_vane(p, vx, vy - 2.4 * M)
    _leather_shade(p, range_, 4.0)
    r_beam = _leather_loft_block(p, *f.at(1.9, 18.5), 25.2 * M, 10.0 * M, 4.6 * M, 3, 5.0 * M, 3)
    _leather_doors(
        p, r_beam[0], r_beam[1], 25.2 * M, (0.16, 0.5, 0.84), 4.6 * M, (0.3, 0.38, 0.62, 0.7, 0.94)
    )
    _patch(p, r_beam[1], r_beam[2], (0.35, 0.65), (1.0 * M, 4.6 * M), (52, 40, 34))
    _tan_lucam(p, 5.0, 13.1, 8.4, 11.4, 9.0)
    _tan_chimney(p, 17.5, 12.0, 40.0)
    _leather_shade(p, beamhouse, 3.0)
    _tan_range_across(p, beamhouse, 5.0, 4.2)
    for k in range(2):
        for j in range(3):
            u0, v0 = -22.6 + 3.1 * j, -11.0 - 2.7 * k
            _tan_pit(p, f.at, (u0, u0 + 2.3), (v0, v0 + 1.7), TAN_LIME)
    for u, v in ((-20.5, -15.0), (-17.5, -15.8)):
        hx, hy = f.at(u, v)
        p.blob(hx - 1.4 * M, hy - 1.0 * M, hx + 1.4 * M, hy + 0.4 * M, shade(TAN_LIME, 0.92))
        p.blob(hx - 0.9 * M, hy - 1.2 * M, hx + 0.5 * M, hy - 0.5 * M, TAN_LIME)
    for k in range(5):
        v0 = (7.8, 5.1, 2.4, -3.2, -5.9)[k]
        for j in range(8):
            u0 = -10.8 + 3.1 * j
            _tan_pit(p, f.at, (u0, u0 + 2.3), (v0, v0 + 1.7), TAN_LIQUORS[(j + k) % 3])
    for u, v in ((-5.0, 9.8), (4.3, 6.8), (10.5, 1.4), (-2.0, -0.4), (7.0, -4.6), (-8.0, 4.1)):
        _tan_tanner(p, u, v, rng)
    _tan_tanner(p, -16.0, -12.2, rng)
    _tan_dray(p, 3.4, 11.4)
    _tan_beam(p, -13.2, 1.0)
    _leather_shade(p, mill, 3.0)
    wheel_side = _tan_bark_mill(p, mill)
    wx, wy = wheel_side.at(4.5, 2.6, 1.3)
    _leather_wheel(p, wx, wy, 3.2 * M)
    for (u, v), half in (((17.4, -3.4), 2.4), ((23.2, -3.8), 2.0)):
        _tan_bark(p, *f.at(u, v), half * M, half * M)
    _tan_cart(p, *f.at(6.0, -11.0))
    _saddle_horse(p, *f.at(11.2, -11.4), (96, 70, 52), 1, None)
    _tan_cart(p, *f.at(19.5, -11.2))
    for k in range(5):
        _tan_frame(p, *f.at(-9.5 + 4.0 * k, -15.5), 3.4 * M, 3.6 * M, TAN_HIDES[k % 3])
    for k in range(4):
        _tan_frame(p, *f.at(-7.5 + 4.0 * k, -19.5), 3.4 * M, 3.6 * M, TAN_HIDES[(k + 1) % 3])
    for u, v in ((-11.5, -17.5), (8.5, -21.5)):
        _tan_tanner(p, u, v, rng, pole=False)
    _tan_bark_shed(p, (-9.0, 7.0, -25.5, -22.5))
    _leather_shade(p, office, 2.5)
    _tan_counting_house(p, office)
    _figure(p, f, 15.0, -23.8, (52, 50, 58), head="top", facing=1)
    _figure(p, f, 17.0, -24.0, (96, 60, 64), head="bonnet", hat=(70, 50, 60), skirt=True, facing=-1)
    return p.sprite()


# The shoe-factory quarter ------------------------------------------------------------------------

SHOE_GLASS: RGB = (150, 170, 184)


def _shoe_lay(p: Painter, corners: list[tuple[float, float]], surface: str, seed: int) -> None:
    """Lays `surface` over the ground inside `corners` (u, v) up to a stone kerb, cut back along
    the edges of the cell where it reaches them."""
    grounds.lay_ground(p, LEATHER_FRAME, _leather_clip(corners, 1.0), surface, kerb=True, seed=seed)


def _shoe_block(p: Painter, ground: tuple[float, float, float, float], floors: int) -> Top:
    """A works of the shoe quarter standing on `ground` (u0, u1, v0, v1), `floors` storeys of 4 m:
    a frame of pale concrete on a grid of 6 m bays, red brick under the sills, wide steel windows
    with the stitching rooms lit behind them and a flat roof with roof lights."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    return _leather_grid(
        p, *f.at((u0 + u1) / 2, (v0 + v1) / 2), (u1 - u0) * M, (v1 - v0) * M, floors, 4.0 * M
    )


def _shoe_shop(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """The works' own shoe shop on `ground` (u0, u1, v0, v1): a pavilion of two storeys in the
    concrete frame of the quarter, its ground floor all plate glass with shoes set out on stands
    behind it, a canopy over its door and a little gilt boot over the canopy, the offices above
    lit through steel windows, and a flat roof behind a parapet."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    high = 8.0
    lit, side = _hall(p, f, ground, 0, high, SHOE_BRICK, (92, 88, 90))
    for face, size in ((lit, long), (side, deep)):
        _pane(p, face, 0, size, 0, 0.5, SHOE_CONCRETE)
        _pane(p, face, 0.4, size - 0.4, 0.5, 3.6, SHOE_GLASS)
        _pane(p, face, 0.4, size - 0.4, 0.5, 1.4, (226, 214, 190))
        for k in range(int(size / 1.1)):
            s = 0.8 + k * 1.1
            if s > size - 0.8:
                break
            colour = (OXBLOOD, (40, 34, 32), (150, 96, 58), (226, 214, 190))[k % 4]
            _pane(p, face, s - 0.22, s + 0.22, 1.45, 1.75, colour)
            _pane(p, face, s - 0.2, s + 0.15, 2.2, 2.45, colour if k % 2 else (40, 34, 32))
        _pane(p, face, 0, size, 3.6, 4.6, SHOE_CONCRETE)
        _pane(p, face, 0.4, size - 0.4, 4.9, 7.0, SHOE_GLASS)
        _pane(p, face, 0.4, size - 0.4, 4.9, 5.9, SHOE_LAMPLIT, 0.95)
        for k in range(1, int(size / 1.0)):
            _rod(
                p,
                face,
                (k * size / int(size / 1.0), 4.9),
                (k * size / int(size / 1.0), 7.0),
                0.06,
                SHOE_STEEL,
            )
        _pane(p, face, 0, size, 7.0, high, SHOE_CONCRETE)
        for s in (0.0, size / 2, size):
            _rod(p, face, (s, 0), (s, high), 0.4, SHOE_CONCRETE)
    door = long * 0.3
    _pane(p, lit, door - 0.8, door + 0.8, 0.0, 2.7, (52, 56, 64))
    _hall(
        p,
        f,
        (u0 + door - 1.8, u0 + door + 1.8, v0 - 1.6, v0),
        3.0,
        3.3,
        SHOE_CONCRETE,
        shade(SHOE_CONCRETE, 1.06),
    )
    bx, by = f.at(u0 + door, v0 - 0.8, 3.3)
    _shoe_boot(p, bx, by, 1.6 * M)


def _shoe_worker(p: Painter, u: float, v: float, rng: random.Random, z: float = 0.0) -> None:
    """A worker of the shoe works standing `z` up at (u, v): a man in overalls and a cap or a
    woman in a work dress and headscarf."""
    f = LEATHER_FRAME
    facing = 1 if rng.random() < 0.5 else -1
    if rng.random() < 0.5:
        coat = rng.choice(((70, 82, 110), (96, 92, 84), (60, 62, 70)))
        _figure(p, f, u, v, coat, head="cap", hat=(52, 50, 54), facing=facing, z=z)
    else:
        coat = rng.choice(((150, 70, 64), (90, 110, 140), (200, 190, 170)))
        _figure(
            p, f, u, v, coat, head="bonnet", hat=(226, 220, 206), skirt=True, facing=facing, z=z
        )


def _shoe_power_house(p: Painter, ground: tuple[float, float, float, float]) -> None:
    """The power house of the quarter on `ground` (u0, u1, v0, v1): one tall hall 13 m high in the
    same concrete frame, red brick between its piers and tall strips of steel glazing from near
    its foot to under its cornice, a flat roof behind a concrete parapet with a ventilator."""
    f = LEATHER_FRAME
    u0, u1, v0, v1 = ground
    high = 13.0
    lit, side = _hall(p, f, ground, 0, high, SHOE_BRICK, (92, 88, 90))
    for face, size in ((lit, u1 - u0), (side, v1 - v0)):
        bays = max(1, round(size / 3.0))
        _pane(p, face, 0, size, 0, 0.8, SHOE_CONCRETE)
        _pane(p, face, 0, size, high - 1.2, high, SHOE_CONCRETE)
        for k in range(bays):
            s0, s1 = k * size / bays + 0.55, (k + 1) * size / bays - 0.55
            _pane(p, face, s0, s1, 1.8, high - 2.0, SHOE_GLASS)
            _pane(p, face, s0, s1, 1.8, 5.0, (110, 120, 128))
            for z in (4.0, 6.5, 9.0):
                _rod(p, face, (s0, z), (s1, z), 0.07, SHOE_STEEL)
            _rod(p, face, ((s0 + s1) / 2, 1.8), ((s0 + s1) / 2, high - 2.0), 0.06, SHOE_STEEL)
        for k in range(bays + 1):
            s = k * size / bays
            _rod(p, face, (s, 0), (s, high), 0.5, SHOE_CONCRETE)
    _hall(
        p,
        f,
        (u0 + 2.0, u1 - 2.0, (v0 + v1) / 2 - 1.2, (v0 + v1) / 2 + 1.2),
        high,
        high + 1.8,
        SHOE_CONCRETE,
        (110, 120, 128),
    )


def mega_shoe_factory() -> Sprite:
    """A shoe-factory quarter of the modern age filling its whole cell, in the manner of the
    great shoe town of the 1930s. At its back corner rises the headquarters, a tower of thirteen
    storeys in a frame of pale concrete filled with red brick and wide steel windows, an oxblood
    band up its corner and a gilt boot on its roof; from it two long works of five storeys run
    along the back and the left side, the stitching rooms lit behind every window, and on the
    right the power house of the same grid smokes from its square stack. Between them lies the
    works' square, a green crossed by paved paths and planted with rows of limes, the works'
    lorries going round it on the asphalt streets among the workers. Along the front a siding
    runs past the dispatch platform, cartons and crates of shoes stacked on it and oxblood goods
    wagons loading, and on the front corner the works' own shoe shop shows its shoes behind
    plate glass under a little gilt boot."""
    rng = random.Random(1932)
    f = LEATHER_FRAME
    p = Painter(70, 84, (35, 64))
    back = (-10.0, 13.0, 14.0, 25.0)
    left = (-26.0, -15.0, -12.0, 11.0)
    power = (15.0, 24.0, -5.0, 7.0)
    shop = (14.5, 22.0, -22.5, -15.5)
    _shoe_lay(p, [(-14.5, 8.0), (14.0, 8.0), (14.0, 13.6), (-14.5, 13.6)], "asphalt", 81)
    _shoe_lay(p, [(-14.5, -15.0), (-9.0, -15.0), (-9.0, 8.0), (-14.5, 8.0)], "asphalt", 82)
    _shoe_lay(p, [(-9.0, -15.0), (34.0, -15.0), (34.0, -9.5), (-9.0, -9.5)], "asphalt", 83)
    _shoe_lay(p, [(9.0, -9.5), (14.6, -9.5), (14.6, 8.0), (9.0, 8.0)], "asphalt", 84)
    _shoe_lay(p, [(-10.0, -20.0), (13.5, -20.0), (13.5, -15.0), (-10.0, -15.0)], "concrete", 85)
    _shoe_lay(p, [(13.5, -30.0), (30.0, -30.0), (30.0, -22.5), (13.5, -22.5)], "concrete", 86)
    _shoe_lay(p, [(-24.5, -14.0), (-14.5, -14.0), (-14.5, -12.0), (-24.5, -12.0)], "concrete", 87)
    for (u0, v0), (u1, v1) in (((-9.0, -9.5), (9.0, 8.0)), ((-9.0, 8.0), (9.0, -9.5))):
        du, dv = (u1 - u0), (v1 - v0)
        n = math.hypot(du, dv)
        ou, ov = -dv / n * 0.8, du / n * 0.8
        grounds.lay_ground(
            p,
            f,
            [(u0 + ou, v0 + ov), (u1 + ou, v1 + ov), (u1 - ou, v1 - ov), (u0 - ou, v0 - ov)],
            "flagstones",
            kerb=True,
            seed=88,
        )
    _leather_rails(p, f.at, (-11.0, 13.5), -22.0)
    t_top = _leather_grid(p, *f.at(-17.0, 18.0), 10.0 * M, 10.0 * M, 13, 3.6 * M)
    t_left, t_front, t_right, _ = t_top
    high = 13 * 3.6 * M + 0.8 * M
    _bar(
        p,
        _on_wall(t_front, t_right, 0.0, 0),
        _on_wall(t_front, t_right, 0.0, high),
        1.2 * M,
        OXBLOOD,
    )
    cx = (t_left[0] + t_right[0]) / 2
    cy = (t_left[1] + t_right[1]) / 2
    p.hall(cx, cy - 2.2 * M, 4.0 * M, 3.0 * M, 2.6 * M, SHOE_CONCRETE, shade(SHOE_CONCRETE, 1.05))
    p.hall(cx, cy + 1.4 * M, 2.8 * M, 2.8 * M, 0.7 * M, OXBLOOD, shade(OXBLOOD, 1.2))
    _shoe_boot(p, cx, cy + 0.7 * M, 4.6 * M)
    _shoe_block(p, back, 5)
    _shoe_stack(p, *f.at(19.0, 10.5), 56 * M)
    _shoe_block(p, left, 5)
    trees = [(-6.5 + 5.0 * k, 6.6) for k in range(4)]
    trees += [(side, 1.5 - 5.0 * k) for side in (-7.6, 7.6) for k in range(3)]
    trees += [(-21.0, -16.8), (-17.0, -17.8), (-13.0, -18.8)]
    walkers = [(-4.0, 3.5), (3.5, -4.5), (-1.0, -1.5), (1.0, -0.5), (5.0, 3.6), (-5.0, -6.0)]
    walkers += [(-12.0, 4.0), (-11.0, -2.0), (-13.0, -9.0), (11.5, -3.0), (6.0, 10.0)]
    walkers += [(-19.0, -13.0), (-5.0, -11.0), (6.0, -13.5), (9.0, -11.5)]
    things = [(u - v, 0, u, v) for u, v in trees] + [(u - v, 1, u, v) for u, v in walkers]
    things += [(0.5 - 11.0 + 3.0, 2, 0.5, 11.0), (0.0 + 12.6 + 3.0, 2, 0.0, -12.6)]
    for _, kind, u, v in sorted(things):
        if kind == 0:
            _appl_tree(p, f, u, v, 7.0 + 0.5 * (v < -15), rng)
        elif kind == 1:
            _shoe_worker(p, u, v, rng)
        else:
            _el_lorry(p, f, u, v, 0.0, (52, 50, 54), shade(OXBLOOD, 1.0 + 0.1 * (v < 0)))
    _shoe_power_house(p, power)
    p.hall(*f.at(2.0, -18.0), 22.0 * M, 3.0 * M, 1.1 * M, SHOE_CONCRETE, shade(SHOE_CONCRETE, 0.9))
    _shoe_cartons(p, *f.at(-7.0, -18.8, 1.1), 3, 3, 4)
    _crates(p, *f.at(-2.5, -19.0, 1.1), (3, 2))
    _shoe_cartons(p, *f.at(4.0, -18.8, 1.1), 4, 3, 5)
    _shoe_cartons(p, *f.at(9.5, -18.8, 1.1), 3, 3, 3)
    for u in (0.8, 7.6):
        _shoe_worker(p, u, -17.6, rng, 1.1)
    _leather_wagon(p, *f.at(-6.0, -22.0), OXBLOOD)
    _leather_wagon(p, *f.at(8.5, -22.0), shade(OXBLOOD, 1.1))
    _shoe_shop(p, shop)
    _shoe_worker(p, 15.5, -23.6, rng)
    _shoe_worker(p, 18.5, -23.8, rng)
    return p.sprite()
