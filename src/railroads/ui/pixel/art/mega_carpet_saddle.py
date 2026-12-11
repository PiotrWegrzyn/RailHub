"""The mega carpet weaver and the mega saddler as whole-hex sites: a carpet manufactory round its
courtyard under a campanile chimney, and a great saddlery with its stable yard and carriage
works, each filling its cell up to the line its foot must stay inside."""

import math
import random
from itertools import pairwise

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _across,
    _block,
    _clip,
    _cylinder,
    _face,
    _rod3,
    _straight,
)
from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    BUCKLE,
    GILT,
    SADDLE,
    SADDLE_TAN,
    SADDLER_BAY,
    SADDLER_BRICK,
    SADDLER_GLASS,
    SADDLER_GREEN,
    SADDLER_IRON,
    SADDLER_LACQUER,
    SADDLER_LAMPLIT,
    SADDLER_SIGN,
    SADDLER_SLATE,
    SADDLER_STONE,
    SADDLER_STUCCO,
    SADDLER_TILE,
    WEAVE_CREAM,
    WEAVE_INDIGO,
    WEAVE_MADDER,
    WEAVE_PLASTER,
    WEAVE_ROOF,
    WEAVE_RUGS,
    WEAVE_SAFFRON,
    _broken_roof,
    _hip,
    _saddle_arcade,
    _saddle_balconette,
    _saddle_bench_window,
    _saddle_bridles,
    _saddle_carriage,
    _saddle_collar,
    _saddle_cupola,
    _saddle_head,
    _saddle_horse,
    _saddle_saddle,
    _saddle_sash,
    _saddle_stable_door,
    _saddle_stack,
    _saddle_trough,
    _weave_belfry,
    _weave_hanging,
    _weave_loom,
    _weave_rug,
    _weave_skeins,
    _weave_vat,
)
from railroads.ui.pixel.art.grand_crafts import DYE_BRICK, _weave_line, _weave_sash
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import OXBLOOD, _on_roof, _round_head, _spoked_wheel
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, WINDOW, Painter, Point, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import (
    METRE,
    _bar,
    _gable_across,
    _iso,
    _on_wall,
    _patch,
    _plinth,
    _ridge,
    _tiles,
    _turned,
)

M = METRE
CS_FRAME = Frame(0.0, 0.0)

# The line a whole-hex site's foot stays inside (scenery.FOOT_REACH of the way to each edge of
# the cell), on the ground in metres round the anchor: how far its edges stand from the middle,
# the way each faces, and its corners: back, right top, right bottom, front, left bottom, left
# top.
CS_FOOT = 29.21
CS_CORNERS = (
    (-23.85, 23.85),
    (8.73, 32.59),
    (32.59, 8.73),
    (23.85, -23.85),
    (-8.73, -32.59),
    (-32.59, -8.73),
)


def _cs_at(u: float, v: float) -> Point:
    return _iso(0, 0, u * M, v * M)


def _cs_up(u: float, v: float, z: float) -> Point:
    x, y = _cs_at(u, v)
    return x, y - z * M


def _cs_hex(inset: float) -> list[tuple[float, float]]:
    """The cell's foot line `inset` metres further in, its edges parallel to the cell's."""
    k = (CS_FOOT - inset) / CS_FOOT
    return along_hex((u * k, v * k) for u, v in CS_CORNERS)


def _cs_yard(
    p: Painter,
    corners: list[tuple[float, float]],
    surface: str,
    seed: int,
    inset: float = 1.6,
    kerb: bool = False,
) -> None:
    """Lays `surface` over the ground inside `corners` (u, v metres), cut back to the cell's foot
    line set `inset` metres in, so its frayed edge stays clear of the road."""
    inside = _clip(list(corners), _cs_hex(inset))
    if len(inside) > 2:
        grounds.lay(p, [_cs_at(u, v) for u, v in inside], surface, kerb=kerb, seed=seed)


def _cs_cast(
    p: Painter, u: tuple[float, float], v: tuple[float, float], high: float, k: float = 0.2
) -> None:
    """The soft shadow a block from `u[0]` to `u[1]` and `v[0]` to `v[1]`, `high` metres tall,
    casts on the ground beside its shaded wall."""
    u1, (v0, v1) = u[1], v
    reach = min(0.3 * high, 3.0)
    shape = [(u1, v0), (u1 + reach, v0 + 0.4 * reach), (u1 + reach, v1), (u1, v1)]
    inside = _clip(shape, _cs_hex(0.3))
    if len(inside) > 2:
        p.glaze([_cs_at(a, b) for a, b in inside], (24, 30, 20), k)


def _cs_hall(
    p: Painter,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    wall: RGB,
    roof: RGB | None = None,
):
    """A block standing from `u[0]` to `u[1]` and `v[0]` to `v[1]` metres, `high` tall."""
    (u0, u1), (v0, v1) = u, v
    return p.hall(
        *_cs_at((u0 + u1) / 2, (v0 + v1) / 2), (u1 - u0) * M, (v1 - v0) * M, high * M, wall, roof
    )


def _cs_person(
    p: Painter,
    u: float,
    v: float,
    coat: RGB,
    legs: RGB = (56, 54, 60),
    hat: RGB | None = None,
    apron: RGB | None = None,
    skirt: bool = False,
    high: float = 1.75,
    z: float = 0.0,
) -> None:
    """Someone `high` metres tall standing at (u, v), `z` up: legs or a long skirt, a coat lit
    on its left, an apron if given, a head and a hat if given."""
    x, y = _cs_up(u, v, z)
    k = high / 1.75 * M

    def pt(a: float, b: float) -> Point:
        return x + a * k, y - b * k

    if z == 0:
        p.blob(x - 0.3 * k, y - 0.1 * k, x + 0.5 * k, y + 0.14 * k, (40, 40, 40), 80)
    if skirt:
        p.polygon([pt(-0.3, 0), pt(0.3, 0), pt(0.18, 0.95), pt(-0.18, 0.95)], coat)
        p.polygon([pt(0.05, 0), pt(0.3, 0), pt(0.18, 0.95), pt(0.05, 0.95)], shade(coat, 0.78))
    else:
        _bar(p, pt(-0.09, 0), pt(-0.09, 0.84), 0.16 * k, shade(legs, 0.92))
        _bar(p, pt(0.09, 0), pt(0.09, 0.84), 0.16 * k, shade(legs, 0.72))
    p.polygon([pt(-0.23, 0.8), pt(0.23, 0.8), pt(0.2, 1.42), pt(-0.2, 1.42)], coat)
    p.polygon([pt(0.04, 0.8), pt(0.23, 0.8), pt(0.2, 1.42), pt(0.04, 1.42)], shade(coat, 0.8))
    if apron is not None:
        p.polygon([pt(-0.2, 0.3), pt(0.14, 0.3), pt(0.12, 1.25), pt(-0.18, 1.25)], apron)
    p.blob(*pt(-0.13, 1.72), *pt(0.13, 1.42), (226, 180, 150))
    if hat is not None:
        p.polygon([pt(-0.2, 1.62), pt(0.2, 1.62), pt(0.15, 1.8), pt(-0.15, 1.8)], hat)
        _bar(p, pt(-0.24, 1.62), pt(0.24, 1.62), 0.06 * k, shade(hat, 0.8))


# The carpet manufactory.

CARPET_SLATE: RGB = (104, 98, 108)
CARPET_STONE: RGB = (232, 214, 178)


def _carpet_wing(
    p: Painter, u: tuple[float, float], v: tuple[float, float], high: float, rugs: int
) -> None:
    """A wing of the carpet house from `u[0]` to `u[1]` and `v[0]` to `v[1]`, `high` metres tall:
    cream plaster between madder pilasters, saffron string courses, round-headed windows on its
    ground floor, two floors of indigo sashes over them, a carpet thrown over the balcony of every
    other window of the first floor beginning with the `rugs`th colourway, and a hipped madder roof
    with a little plastered stack."""
    m = M
    wall, roof = WEAVE_PLASTER, WEAVE_ROOF
    length, depth = (u[1] - u[0]) * m, (v[1] - v[0]) * m
    hi = high * m
    bays = round((u[1] - u[0]) / 3.4)
    top = _cs_hall(p, u, v, high, wall)
    left, front, right, _ = top
    _plinth(p, top, hi, wall, 0.7 * m)
    for a, b, size, count, tone in (
        (left, front, length, bays, 1.0),
        (front, right, depth, 3, 0.78),
    ):
        for z in (4.4, 8.6):
            _patch(
                p, a, b, (0, 1), (hi - (z + 0.3) * m, hi - z * m), shade(WEAVE_SAFFRON, 0.92 * tone)
            )
        _patch(p, a, b, (0, 1), (0, 0.6 * m), shade(WEAVE_CREAM, 0.95 * tone))
        for k in range(count + 1):
            t = k / count
            _bar(
                p,
                _on_wall(a, b, t, 0.6 * m),
                _on_wall(a, b, t, hi - 0.7 * m),
                0.5 * m,
                shade(WEAVE_MADDER, 0.9 * tone),
            )
        for k in range(count):
            t = (k + 0.5) / count
            p.polygon(
                _round_head(a, b, size, t, 1.8 * m, hi - 3.6 * m, hi - 0.9 * m),
                shade(WEAVE_INDIGO, tone),
            )
            p.polygon(
                _round_head(a, b, size, t, 1.4 * m, hi - 3.4 * m, hi - 1.0 * m),
                shade(WINDOW, 1.05 * tone),
            )
            _weave_sash(p, a, b, size, t, (hi - 7.9 * m, hi - 5.2 * m), tone)
            _weave_sash(p, a, b, size, t, (hi - 11.6 * m, hi - 9.6 * m), tone)
    for k in range(bays):
        t = (k + 0.5) / bays
        x0, y0 = _on_wall(left, front, t - 1.2 * m / length, hi - 5.0 * m)
        x1, y1 = _on_wall(left, front, t + 1.2 * m / length, hi - 5.0 * m)
        p.polygon(
            [(x0, y0), (x1, y1), _iso(x1, y1, 0, -0.8 * m), _iso(x0, y0, 0, -0.8 * m)],
            shade(WEAVE_CREAM, 0.92),
        )
        hx, hy = _iso(x0, y0 - 1.0 * m, 0.1 * m, -0.8 * m)
        _bar(p, (hx - 0.05 * m, hy - 0.05 * m), _iso(hx, hy, 2.3 * m, 0), 0.1 * m, (52, 46, 44))
        if (k + rugs) % 2 == 0:
            _weave_hanging(p, hx, hy, 2.2 * m, 1.7 * m, WEAVE_RUGS[(k + rugs) % len(WEAVE_RUGS)])
    _hip(p, top, 4.4 * m, 0.3, roof, (0.33, 0.66))
    rb, rf = _ridge(top, 4.4 * m)
    x, y = _on_wall(rb, rf, 0.5, 0.8 * m)
    p.hall(x, y + 0.4 * m, 1.0 * m, 1.0 * m, 2.4 * m, wall, None)
    p.hall(x, y - 2.0 * m, 1.4 * m, 1.4 * m, 0.3 * m, shade(WEAVE_MADDER, 0.9), (50, 40, 40))


def _carpet_pavilion(
    p: Painter, u: tuple[float, float], v: tuple[float, float], tall: float
) -> None:
    """The middle pavilion of the carpet house, `tall` metres high, standing forward of its
    wings: madder pilasters at its corners, a great round-headed window of indigo and gilt at its
    top, down its front one showpiece carpet two floors high hung from a gilt rail, its door, and
    a hipped roof crowned by the manufactory's bell turret."""
    m = M
    wall, roof = WEAVE_PLASTER, WEAVE_ROOF
    plen, deep, hi = (u[1] - u[0]) * m, (v[1] - v[0]) * m, tall * m
    pav = _cs_hall(p, u, v, tall, wall)
    p_left, p_front, p_right, _ = pav
    _plinth(p, pav, hi, wall, 0.7 * m)
    for a, b, tone in ((p_left, p_front, 1.0), (p_front, p_right, 0.78)):
        for t in (0, 1):
            _bar(
                p,
                _on_wall(a, b, t, 0.6 * m),
                _on_wall(a, b, t, hi),
                0.7 * m,
                shade(WEAVE_MADDER, 0.9 * tone),
            )
        _patch(p, a, b, (0, 1), (0, 0.6 * m), shade(WEAVE_CREAM, 0.95 * tone))
        _patch(p, a, b, (0, 1), (hi - 4.7 * m, hi - 4.4 * m), shade(WEAVE_SAFFRON, 0.92 * tone))
    for t in (0.12, 0.3, 0.48):
        _weave_sash(p, p_front, p_right, deep, t, (0.9 * m, 2.9 * m), 0.78)
        _weave_sash(p, p_front, p_right, deep, t, (hi - 11.6 * m, hi - 9.6 * m), 0.78)
        _weave_sash(p, p_front, p_right, deep, t, (hi - 7.9 * m, hi - 5.2 * m), 0.78)
    p.polygon(
        _round_head(p_left, p_front, plen, 0.5, 3.4 * m, hi - 4.2 * m, hi), shade(WEAVE_MADDER, 0.9)
    )
    p.polygon(_round_head(p_left, p_front, plen, 0.5, 2.8 * m, hi - 3.9 * m, hi), (236, 206, 140))
    _patch(p, p_left, p_front, (0.37, 0.63), (hi - 2.6 * m, hi), WEAVE_INDIGO)
    _bar(
        p,
        _on_wall(p_left, p_front, 0.5, hi - 2.6 * m),
        _on_wall(p_left, p_front, 0.5, hi),
        0.08 * m,
        GILT,
    )
    rug_w, rug_l = 6.0 * m, 8.6 * m

    def face(s: float, d: float) -> Point:
        return _on_wall(p_left, p_front, (plen - rug_w) / 2 / plen + s / plen, 1.4 * m + d)

    _bar(p, face(-0.3 * m, -0.1 * m), face(rug_w + 0.3 * m, -0.1 * m), 0.2 * m, GILT)
    _weave_rug(p, face, rug_w, rug_l, (WEAVE_MADDER, WEAVE_INDIGO, WEAVE_SAFFRON))
    _hip(p, pav, 5.0 * m, 0.42, roof, (0.33, 0.66))
    rb, rf = _ridge(pav, 5.0 * m)
    _weave_belfry(p, *_on_wall(rb, rf, 0.5, 0), wall, roof)


def _carpet_campanile(p: Painter, u: float, v: float, tall: float) -> None:
    """The engine's chimney built as an Italian bell tower, `tall` metres high on (u, v): a
    plinth of madder brick dressed in cream stone with an arched door, a square shaft tapering up
    it with a sunk panel down every face, banded in cream and indigo-glazed brick, a gallery of
    three arches a side under a corbelled cream cornice near its head, and the flue over it,
    smoking."""
    m = M
    brick, stone = DYE_BRICK, CARPET_STONE
    x, y = _cs_at(u, v)
    plinth = 6.0
    base = p.hall(x, y, 5.0 * m, 5.0 * m, plinth * m, brick, None)
    b_left, b_front, b_right, _ = base
    for a, c, tone in ((b_left, b_front, 1.0), (b_front, b_right, 0.78)):
        _patch(p, a, c, (0, 1), (plinth * m - 0.7 * m, plinth * m), shade(stone, tone))
        _patch(p, a, c, (0, 1), (0, 0.5 * m), shade(stone, tone))
        _patch(p, a, c, (0, 1), (2.2 * m, 2.45 * m), shade(stone, 0.95 * tone))
        for t in (0.04, 0.96):
            _patch(p, a, c, (t - 0.04, t + 0.04), (0.5 * m, 5.3 * m), shade(stone, 0.95 * tone))
    p.polygon(_round_head(b_left, b_front, 5.0 * m, 0.5, 1.6 * m, 2.0 * m, plinth * m), stone)
    p.polygon(
        _round_head(b_left, b_front, 5.0 * m, 0.5, 1.2 * m, 2.2 * m, plinth * m), (52, 40, 38)
    )
    head = 4.6
    foot_z, top_z = y - plinth * m, y - (tall - head) * m
    r0, r1 = 1.9 * m, 1.45 * m

    def ring(r: float, z: float) -> tuple[Point, Point, Point]:
        return (x - r, z), (x, z + r / 2), (x + r, z)

    def at(t: float, side: int, s: float) -> Point:
        z = foot_z + (top_z - foot_z) * t
        r = r0 + (r1 - r0) * t
        left, front, right = ring(r, z)
        a, b = (left, front) if side == 0 else (front, right)
        return a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s

    for side, tone in ((0, 1.0), (1, 0.78)):
        p.polygon(
            [at(0, side, 0), at(0, side, 1), at(1, side, 1), at(1, side, 0)],
            shade(brick, tone),
            shade(brick, 0.5),
        )
        p.polygon(
            [
                at(0.03, side, 0.22),
                at(0.03, side, 0.78),
                at(0.97, side, 0.78),
                at(0.97, side, 0.22),
            ],
            shade(brick, 0.84 * tone),
        )
        for k, band in enumerate((0.1, 0.24, 0.42, 0.58, 0.76, 0.93)):
            colour = stone if k % 2 == 0 else WEAVE_INDIGO
            thick = 0.016 if k % 2 == 0 else 0.012
            p.polygon(
                [
                    at(band, side, 0),
                    at(band, side, 1),
                    at(band + thick, side, 1),
                    at(band + thick, side, 0),
                ],
                shade(colour, tone),
            )
    gal_r = r1 + 0.2 * m
    gz = top_z
    sill = p.hall(x, gz, 2 * gal_r + 0.4 * m, 2 * gal_r + 0.4 * m, 0.4 * m, stone, None)
    p.polygon(list(sill), shade(stone, 1.05))
    gal = p.hall(x, gz - 0.4 * m, 2 * gal_r, 2 * gal_r, 2.6 * m, brick, None)
    g_left, g_front, g_right, _ = gal
    for a, c, tone in ((g_left, g_front, 1.0), (g_front, g_right, 0.78)):
        for t in (1 / 6, 0.5, 5 / 6):
            p.polygon(
                _round_head(a, c, 2 * gal_r, t, 0.75 * m, 0.3 * m, 2.4 * m),
                shade(brick, 1.2 * tone),
            )
            p.polygon(_round_head(a, c, 2 * gal_r, t, 0.55 * m, 0.42 * m, 2.4 * m), (40, 32, 32))
        _patch(p, a, c, (0, 1), (2.4 * m, 2.6 * m), shade(stone, tone))
        for t in (0.0, 1.0):
            _patch(p, a, c, (t - 0.04, t + 0.04), (0, 2.6 * m), shade(brick, 0.85 * tone))
    courses = ((0.15, 0.25, stone), (0.35, 0.3, WEAVE_MADDER), (0.25, 0.45, stone))
    z = gz - 3.0 * m
    for grow, high, colour in courses:
        side = 2 * gal_r + 2 * grow * m
        cap = p.hall(x, z, side, side, high * m, colour, None)
        p.polygon(list(cap), shade(colour, 1.06))
        z -= high * m
    c_left, _, c_right, _ = cap
    flue = [_on_wall(c_left, c_right, t, 0) for t in (0.25, 0.75)]
    half = (flue[1][0] - flue[0][0]) / 2
    cy = flue[0][1]
    p.polygon(
        [(x - half, cy), (x, cy + half / 2), (x + half, cy), (x, cy - half / 2)], (34, 28, 28)
    )
    sx, sy = x, cy
    p.soft(
        [
            (sx - 1.0 * m, sy - 3.0 * m, sx + 1.6 * m, sy - 0.6 * m),
            (sx + 0.4 * m, sy - 5.6 * m, sx + 3.6 * m, sy - 2.8 * m),
            (sx + 2.2 * m, sy - 7.6 * m, sx + 5.6 * m, sy - 5.0 * m),
        ],
        (214, 210, 212),
        0.75,
        0.45,
    )


def _carpet_vent(p: Painter, x: float, y: float, long: float, roof: RGB) -> None:
    """A louvred vent `long` metres long astride a ridge running back along the shaded walls at
    (x, y), the steam of the dye coppers rising from it."""
    m = M
    vent = p.hall(x, y + 0.5 * m, 1.4 * m, long * m, 1.3 * m, (46, 38, 36), None)
    for a, b, tone in ((vent[0], vent[1], 1.0), (vent[1], vent[2], 0.78)):
        for r in range(3):
            d = (0.2 + 0.32 * r) * m
            _patch(p, a, b, (0, 1), (d, d + 0.16 * m), shade((196, 180, 160), tone))
    _gable_across(p, vent, 0.7 * m, shade(roof, 0.9), (46, 38, 36))
    p.soft(
        [
            (x - 1.2 * m, y - 4.6 * m, x + 1.6 * m, y - 2.6 * m),
            (x - 0.2 * m, y - 6.8 * m, x + 2.8 * m, y - 4.4 * m),
        ],
        (246, 244, 240),
        0.8,
        0.4,
    )


def _carpet_dye_works(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The brick dye works, its gable to the courtyard: a great arched doorway glowing from the
    coppers inside with an arched window either side, tall windows along its side, a tiled roof
    whose ridge carries two louvred vents breathing steam."""
    m = M
    roofing = (110, 104, 108)
    high = 6.0
    wide, long = (u[1] - u[0]) * m, (v[1] - v[0]) * m
    dye = _cs_hall(p, u, v, high, DYE_BRICK)
    d_left, d_front, d_right, d_back = dye
    _plinth(p, dye, high * m, DYE_BRICK, 0.5 * m)
    p.polygon(_round_head(d_left, d_front, wide, 0.5, 3.2 * m, 1.6 * m, high * m), (236, 206, 150))
    p.polygon(_round_head(d_left, d_front, wide, 0.5, 2.6 * m, 1.9 * m, high * m), (60, 46, 42))
    gx, gy = _on_wall(d_left, d_front, 0.5, high * m - 0.1 * m)
    p.blob(gx - 0.9 * m, gy - 1.4 * m, gx + 0.9 * m, gy, (230, 130, 50))
    p.blob(gx - 0.5 * m, gy - 1.0 * m, gx + 0.5 * m, gy - 0.1 * m, (250, 190, 90))
    for t in (0.17, 0.83):
        p.polygon(_round_head(d_left, d_front, wide, t, 1.5 * m, 1.6 * m, 4.4 * m), (236, 206, 150))
        p.polygon(
            _round_head(d_left, d_front, wide, t, 1.1 * m, 1.8 * m, 4.3 * m), shade(WINDOW, 0.9)
        )
    n = round((v[1] - v[0]) / 3.2)
    for k in range(n):
        t = (k + 0.5) / n
        p.polygon(
            _round_head(d_front, d_right, long, t, 1.5 * m, 1.6 * m, 4.6 * m),
            shade((236, 206, 150), 0.78),
        )
        p.polygon(
            _round_head(d_front, d_right, long, t, 1.1 * m, 1.8 * m, 4.5 * m), shade(WINDOW, 0.72)
        )
    rise = 3.0 * m
    _gable_across(p, dye, rise, roofing, DYE_BRICK)
    near = _on_wall(d_left, d_front, 0.5, -rise)
    far = _on_wall(d_back, d_right, 0.5, -rise)
    for t in (0.18, 0.38, 0.58, 0.78):
        a = _on_wall(d_front, d_right, t, 0)
        b = _on_wall(near, far, t, 0)
        _bar(p, a, b, 0.06 * m, shade(roofing, 0.62))
    for t in (0.3, 0.72):
        _carpet_vent(p, *_on_wall(near, far, t, 0), (v[1] - v[0]) * 0.22, roofing)


def _carpet_sawtooth(
    p: Painter,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    teeth: int,
    rise: float,
    across_u: bool,
) -> None:
    """A weaving shed's ridge-and-furrow roof `z` metres up over the block from `u[0]` to `u[1]`
    and `v[0]` to `v[1]`: `teeth` slate slopes, each glazed along its upper half, rising `rise`
    to a crest over the upright north light of the next, stepping along u if `across_u`, else
    along v, their saw-toothed ends walled in brick."""
    f = CS_FRAME
    glass = (150, 182, 196)
    (u0, u1), (v0, v1) = u, v
    if across_u:
        cuts = [u0 + (u1 - u0) * k / teeth for k in range(teeth + 1)]
        for a, b in pairwise(cuts):
            slope = [(a, v0, z + rise), (a, v1, z + rise), (b, v1, z), (b, v0, z)]
            _face(p, f, slope, CARPET_SLATE, 0.6)
            mid = (a + b) / 2
            _face(
                p,
                f,
                [
                    (a + 0.25, v0 + 0.5, z + rise * 0.97),
                    (a + 0.25, v1 - 0.5, z + rise * 0.97),
                    (mid, v1 - 0.5, z + rise / 2),
                    (mid, v0 + 0.5, z + rise / 2),
                ],
                glass,
                0.6,
            )
            for k in range(1, round((v1 - v0) / 1.6)):
                vv = v0 + 0.5 + (v1 - v0 - 1.0) * k / round((v1 - v0) / 1.6)
                _rod3(
                    p,
                    f,
                    (a + 0.25, vv, z + rise * 0.97),
                    (mid, vv, z + rise / 2),
                    0.06,
                    (80, 88, 96),
                )
            _rod3(
                p,
                f,
                (a, v0, z + rise + 0.05),
                (a, v1, z + rise + 0.05),
                0.16,
                shade(CARPET_SLATE, 1.3),
            )
            _face(p, f, [(a, v0, z), (a, v0, z + rise), (b, v0, z)], DYE_BRICK, 0.55)
    else:
        cuts = [v1 - (v1 - v0) * k / teeth for k in range(teeth + 1)]
        for b, a in pairwise(cuts):
            slope = [(u0, b, z + rise), (u1, b, z + rise), (u1, a, z), (u0, a, z)]
            _face(p, f, slope, CARPET_SLATE, 0.6)
            mid = (a + b) / 2
            _face(
                p,
                f,
                [
                    (u0 + 0.5, b - 0.25, z + rise * 0.97),
                    (u1 - 0.5, b - 0.25, z + rise * 0.97),
                    (u1 - 0.5, mid, z + rise / 2),
                    (u0 + 0.5, mid, z + rise / 2),
                ],
                glass,
                0.6,
            )
            for k in range(1, round((u1 - u0) / 1.6)):
                uu = u0 + 0.5 + (u1 - u0 - 1.0) * k / round((u1 - u0) / 1.6)
                _rod3(
                    p,
                    f,
                    (uu, b - 0.25, z + rise * 0.97),
                    (uu, mid, z + rise / 2),
                    0.06,
                    (80, 88, 96),
                )
            _rod3(
                p,
                f,
                (u0, b, z + rise + 0.05),
                (u1, b, z + rise + 0.05),
                0.16,
                shade(CARPET_SLATE, 1.3),
            )
            _face(p, f, [(u1, a, z), (u1, b, z), (u1, b, z + rise)], DYE_BRICK, 0.55)


def _carpet_shed(
    p: Painter,
    u: tuple[float, float],
    v: tuple[float, float],
    across_u: bool,
    looms: bool,
    door: float | None = None,
) -> None:
    """A power-loom weaving shed of madder brick dressed in cream under a ridge-and-furrow roof
    stepping along u if `across_u`, else along v: tall round-headed windows down its walls, a
    pair of boarded doors `door` of the way along its shaded wall if given, and, if `looms`,
    Brussels looms at work behind the big windows of its lit wall."""
    m = M
    high = 6.0
    wide, long = (u[1] - u[0]) * m, (v[1] - v[0]) * m
    shed = _cs_hall(p, u, v, high, DYE_BRICK)
    s_left, s_front, s_right, _ = shed
    _plinth(p, shed, high * m, DYE_BRICK, 0.5 * m)
    for a, b, tone in ((s_left, s_front, 1.0), (s_front, s_right, 0.78)):
        _patch(p, a, b, (0, 1), (0.6 * m, 0.95 * m), shade(CARPET_STONE, tone))
        _patch(p, a, b, (0, 1), (0, 0.35 * m), shade(CARPET_STONE, 0.9 * tone))
    n = max(2, round((u[1] - u[0]) / 3.4))
    for k in range(n):
        t = (k + 0.5) / n
        if looms:
            _weave_loom(
                p,
                s_left,
                s_front,
                wide,
                t,
                2.0 * m,
                (1.1 * m, high * m - 0.8 * m),
                WEAVE_RUGS[k % len(WEAVE_RUGS)],
            )
        else:
            p.polygon(
                _round_head(s_left, s_front, wide, t, 1.7 * m, 1.0 * m, high * m - 1.0 * m),
                CARPET_STONE,
            )
            p.polygon(
                _round_head(s_left, s_front, wide, t, 1.3 * m, 1.2 * m, high * m - 1.1 * m),
                (236, 206, 140),
            )
    n = max(2, round((v[1] - v[0]) / 3.0))
    for k in range(n):
        t = (k + 0.5) / n
        if door is not None and abs(t - door) < 0.5 / n:
            p.polygon(
                _round_head(s_front, s_right, long, t, 2.8 * m, 1.2 * m, high * m),
                shade(CARPET_STONE, 0.78),
            )
            p.polygon(
                _round_head(s_front, s_right, long, t, 2.3 * m, 1.4 * m, high * m), (70, 50, 40)
            )
            _patch(p, s_front, s_right, (t - 0.004, t + 0.004), (2.6 * m, high * m), (44, 32, 26))
            continue
        p.polygon(
            _round_head(s_front, s_right, long, t, 1.7 * m, 1.0 * m, high * m - 1.0 * m),
            shade(CARPET_STONE, 0.78),
        )
        p.polygon(
            _round_head(s_front, s_right, long, t, 1.3 * m, 1.2 * m, high * m - 1.1 * m),
            shade((236, 206, 140), 0.74),
        )
        _bar(
            p,
            _on_wall(s_front, s_right, t, 1.2 * m),
            _on_wall(s_front, s_right, t, high * m - 1.1 * m),
            0.07 * m,
            shade(CARPET_STONE, 0.7),
        )
    teeth = round(((u[1] - u[0]) if across_u else (v[1] - v[0])) / 3.6)
    _carpet_sawtooth(p, u, v, high, teeth, 2.6, across_u)


def _carpet_dray(p: Painter, u: float, v: float, rng: random.Random, out: bool = False) -> None:
    """A dray of the works at (u, v) loaded with rolled carpets for the station, their ends
    showing the spiral of border and field, and a bay horse in its shafts heading along the lit
    walls, or out towards the lit side if `out`."""
    f = CS_FRAME
    local = _across if out else _straight
    at = local(u, v)
    body = (70, 52, 40)
    near, far = (0.8, -0.8) if not out else (-0.8, 0.8)
    for a in (0.7, 2.9):
        _lux_wheel(p, f, at, a, far, 0.52 if a < 1 else 0.44, body)
    _block(p, f, at, (0.0, 3.6), (-0.75, 0.75), (0.9, 1.08), body, shade(body, 1.2), 0.7)
    for layer, rolls in enumerate(((-0.5, 0.0, 0.5), (-0.25, 0.25), (0.0,))):
        for s in rolls:
            field, border, _ = WEAVE_RUGS[rng.randrange(len(WEAVE_RUGS))]
            z = 1.08 + 0.24 + layer * 0.4
            _cylinder(p, f, at(0.05, s, z), at(3.5, s, z), 0.24, field, cap=border, steps=10)
    for side in (-0.45, 0.45):
        _rod3(p, f, at(3.5, side, 1.0), at(5.7, side * 0.85, 1.2), 0.07, (70, 56, 44))
    _lux_horse(p, f, local(*at(5.0, 0, 0)[:2]), (128, 78, 48), (44, 34, 30))
    for a in (0.7, 2.9):
        _lux_wheel(p, f, at, a, near, 0.52 if a < 1 else 0.44, body)


def _carpet_carried(p: Painter, u: float, v: float, colours: tuple[RGB, RGB, RGB]) -> None:
    """Two weavers carrying a rolled carpet on their shoulders along the lit walls from (u, v)."""
    _cs_person(p, u + 3.4, v, (70, 76, 96), hat=(60, 56, 52))
    _cylinder(
        p,
        CS_FRAME,
        (u - 0.3, v, 1.5),
        (u + 3.8, v, 1.5),
        0.22,
        colours[0],
        cap=colours[1],
        steps=10,
    )
    _cs_person(p, u, v, (110, 70, 56), apron=(214, 204, 186))


def _carpet_rack(p: Painter, u: tuple[float, float], v: float, count: int) -> None:
    """A rack of poles along the lit walls from `u[0]` to `u[1]` at `v`, hung with `count`
    skeins of wool dyed madder, saffron, indigo and green to dry."""
    m = M
    post = (108, 80, 54)
    for uu in u:
        _bar(p, _cs_at(uu, v), _cs_up(uu, v, 2.7), 0.14 * m, post)
    _bar(p, _cs_up(u[0] - 0.2, v, 2.65), _cs_up(u[1] + 0.2, v, 2.65), 0.1 * m, (130, 96, 64))
    _weave_skeins(
        p,
        _cs_up(u[0] + 0.3, v, 2.65),
        _cs_up(u[1] - 0.3, v, 2.65),
        count,
        1.3 * m,
        (WEAVE_MADDER, WEAVE_SAFFRON, WEAVE_INDIGO, (196, 70, 52), (60, 120, 90)),
    )


WOOL: RGB = (226, 214, 188)
WOOL_BRICK: RGB = (150, 82, 62)


def _carpet_bale(p: Painter, u: float, v: float, z: float = 0.0, turn: bool = False) -> None:
    """A pressed bale of wool 1.3 by 0.8 m and 0.8 m high on (u, v), `z` up, in pale hessian
    bound with two dark bands, lying along the lit walls or, with `turn`, along the shaded ones."""
    f = CS_FRAME
    at = _straight(u, v, z)
    a, s = ((-0.65, 0.65), (-0.4, 0.4)) if not turn else ((-0.4, 0.4), (-0.65, 0.65))
    _block(p, f, at, a, s, (0.0, 0.8), WOOL, shade(WOOL, 1.06), 0.72)
    for t in (0.3, 0.7):
        if turn:
            q = s[0] + (s[1] - s[0]) * t
            _rod3(p, f, at(a[0] - 0.01, q, 0.0), at(a[0] - 0.01, q, 0.8), 0.06, (110, 92, 70))
            _rod3(p, f, at(a[0] - 0.01, q, 0.8), at(a[1], q, 0.8), 0.06, (110, 92, 70))
        else:
            q = a[0] + (a[1] - a[0]) * t
            _rod3(p, f, at(q, s[1] + 0.01, 0.0), at(q, s[1] + 0.01, 0.8), 0.06, (110, 92, 70))
            _rod3(p, f, at(q, s[1] + 0.01, 0.8), at(q, s[0], 0.8), 0.06, (110, 92, 70))


def _carpet_wool_store(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The wool store, three storeys of dark brick under slate: small segmental windows in rows,
    a column of loading doors up its lit face under a timber lucam whose jib lowers a bale of
    wool on its rope."""
    m = M
    high = 10.0
    wide, deep = (u[1] - u[0]) * m, (v[1] - v[0]) * m
    store = _cs_hall(p, u, v, high, WOOL_BRICK)
    s_left, s_front, s_right, _ = store
    hi = high * m
    _plinth(p, store, hi, WOOL_BRICK, 0.5 * m)
    for a, b, size, tone in ((s_left, s_front, wide, 1.0), (s_front, s_right, deep, 0.78)):
        for z in (3.4, 6.8):
            _patch(p, a, b, (0, 1), (hi - z * m - 0.2 * m, hi - z * m), shade(CARPET_STONE, tone))
        n = max(2, round(size / m / 2.4))
        for k in range(n):
            t = (k + 0.5) / n
            if a is s_left and abs(t - 0.5) < 0.2:
                continue
            for z0 in (1.0, 4.4, 7.8):
                p.polygon(
                    _round_head(a, b, size, t, 1.0 * m, hi - (z0 + 1.6) * m, hi - z0 * m),
                    shade(CARPET_STONE, 0.95 * tone),
                )
                p.polygon(
                    _round_head(a, b, size, t, 0.75 * m, hi - (z0 + 1.5) * m, hi - (z0 + 0.1) * m),
                    shade(WINDOW, 0.85 * tone),
                )
    for z0 in (0.0, 3.6, 7.0):
        _patch(p, s_left, s_front, (0.4, 0.6), (hi - (z0 + 2.6) * m, hi - z0 * m), (76, 56, 44))
        _patch(
            p,
            s_left,
            s_front,
            (0.42, 0.58),
            (hi - (z0 + 2.4) * m, hi - z0 * m - 0.1 * m),
            (52, 40, 34),
        )
    p.gable(store, 3.0 * m, CARPET_SLATE, WOOL_BRICK)
    _tiles(p, store, 3.0 * m, CARPET_SLATE, (0.33, 0.66))
    f = CS_FRAME
    um = (u[0] + u[1]) / 2
    base = high - 3.2
    _block(
        p,
        f,
        _straight(um, v[0]),
        (-1.2, 1.2),
        (0.0, 1.5),
        (base, high + 0.4),
        (122, 92, 64),
        None,
        0.7,
    )
    _face(
        p,
        f,
        [
            (um - 0.7, v[0] - 1.51, base + 0.4),
            (um + 0.7, v[0] - 1.51, base + 0.4),
            (um + 0.7, v[0] - 1.51, base + 2.6),
            (um - 0.7, v[0] - 1.51, base + 2.6),
        ],
        (44, 34, 28),
    )
    for a, b in ((-1.3, 0.0), (1.3, 0.0)):
        _face(
            p,
            f,
            [
                (um + a, v[0] - 1.6, high + 0.4),
                (um + b, v[0] - 1.6, high + 1.5),
                (um + b, v[0], high + 1.5),
                (um + a, v[0], high + 0.4),
            ],
            shade(CARPET_SLATE, 1.1),
            0.6,
        )
    _face(
        p,
        f,
        [
            (um - 1.2, v[0] - 1.5, high + 0.4),
            (um + 1.2, v[0] - 1.5, high + 0.4),
            (um, v[0] - 1.5, high + 1.45),
        ],
        (122, 92, 64),
        0.6,
    )
    tip = (um, v[0] - 2.0, base + 2.9)
    _rod3(p, f, (um, v[0] - 1.5, base + 2.9), tip, 0.16, (90, 66, 46))
    _rod3(p, f, tip, (um, v[0] - 2.0, base + 0.5), 0.04, (60, 52, 44))
    _block(
        p,
        f,
        _straight(um, v[0] - 2.0),
        (-0.6, 0.6),
        (-0.35, 0.35),
        (base - 0.4, base + 0.5),
        WOOL,
        shade(WOOL, 1.06),
        0.7,
    )
    _cs_person(p, um + 0.2, v[0] - 1.2, (70, 64, 60), hat=(40, 36, 34), z=base + 0.4)


def _carpet_beating(p: Painter, u: float, v: float, colours: tuple[RGB, RGB, RGB]) -> None:
    """A carpet thrown over a beating rail 2.6 m high at (u, v), two women beating the dust out
    of it with cane beaters, the dust rising in puffs."""
    m = M
    _weave_line(p, _cs_at, (u, u + 3.8), v, 2.6, ((u + 0.3, 3.2, WEAVE_RUGS.index(colours)),))
    for du, lift in ((0.8, 0.0), (2.9, 0.4)):
        x, y = _cs_at(u + du, v - 1.2)
        _cs_person(
            p,
            u + du,
            v - 1.2,
            (100, 60, 70) if du < 2 else (60, 74, 110),
            skirt=True,
            apron=(232, 226, 212),
        )
        hand = (x + 0.2 * m, y - 1.3 * m)
        _bar(p, hand, (hand[0] + 0.1 * m, hand[1] - (0.9 + lift) * m), 0.05 * m, (170, 140, 90))
        ex, ey = hand[0] + 0.1 * m, hand[1] - (1.0 + lift) * m
        p.ellipse(ex - 0.2 * m, ey - 0.2 * m, ex + 0.2 * m, ey + 0.2 * m, (170, 140, 90))
    x, y = _cs_up(u + 1.9, v, 1.6)
    p.soft(
        [
            (x - 1.4 * m, y - 0.8 * m, x + 0.4 * m, y + 0.4 * m),
            (x + 0.2 * m, y - 1.6 * m, x + 1.6 * m, y - 0.2 * m),
        ],
        (214, 200, 176),
        0.45,
        0.4,
    )


def _carpet_lodge(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The timekeeper's lodge by the gate where the weavers are clocked in: a single storey of
    cream plaster between madder quoins under a hipped madder roof, a sash window either side of
    its door and over the door a little pediment holding the works clock."""
    m = M
    wall, roof = WEAVE_PLASTER, WEAVE_ROOF
    high = 4.2
    wide, deep = (u[1] - u[0]) * m, (v[1] - v[0]) * m
    lodge = _cs_hall(p, u, v, high, wall)
    l_left, l_front, l_right, _ = lodge
    hi = high * m
    _plinth(p, lodge, hi, wall, 0.6 * m)
    for a, b, tone in ((l_left, l_front, 1.0), (l_front, l_right, 0.78)):
        for t in (0.0, 1.0):
            _bar(
                p,
                _on_wall(a, b, t, 0.6 * m),
                _on_wall(a, b, t, hi),
                0.5 * m,
                shade(WEAVE_MADDER, 0.9 * tone),
            )
        _patch(p, a, b, (0, 1), (0, 0.45 * m), shade(WEAVE_CREAM, 0.95 * tone))
    for t in (0.2, 0.8):
        _weave_sash(p, l_left, l_front, wide, t, (1.0 * m, 3.0 * m))
    _weave_sash(p, l_front, l_right, deep, 0.5, (1.0 * m, 3.0 * m), 0.78)
    _patch(p, l_left, l_front, (0.42, 0.58), (0.9 * m, hi), WEAVE_INDIGO)
    _patch(p, l_left, l_front, (0.44, 0.56), (1.1 * m, hi), (70, 50, 40))
    _hip(p, lodge, 2.4 * m, 0.25, roof, (0.5,))
    px, py = _on_wall(l_left, l_front, 0.5, 0)
    w = 1.5 * m
    p.polygon(
        [
            (px - w, py + 0.1 * m),
            (px + w * 0.2, py - 2.2 * m),
            (px + w, py - 0.1 * m),
            (px + w, py + 0.3 * m),
            (px - w, py + 0.7 * m),
        ],
        wall,
        shade(wall, 0.6),
    )
    _bar(p, (px - w, py + 0.1 * m), (px + w * 0.2, py - 2.2 * m), 0.2 * m, shade(WEAVE_MADDER, 0.9))
    _bar(p, (px + w * 0.2, py - 2.2 * m), (px + w, py - 0.1 * m), 0.2 * m, shade(WEAVE_MADDER, 0.9))
    cx, cy = px + 0.1 * m, py - 0.65 * m
    p.ellipse(cx - 0.55 * m, cy - 0.55 * m, cx + 0.55 * m, cy + 0.55 * m, (246, 240, 226))
    _bar(p, (cx, cy), (cx, cy - 0.4 * m), 0.08 * m, (30, 28, 30))
    _bar(p, (cx, cy), (cx + 0.3 * m, cy + 0.1 * m), 0.08 * m, (30, 28, 30))


def mega_carpet_weaver() -> Sprite:
    """A great carpet manufactory filling its cell round a courtyard. At its back the carpet
    house, 32 m of cream plaster between madder pilasters under hipped madder roofs, three
    storeys of indigo-framed windows with carpets thrown over balconies of its first floor, and
    in its middle a pavilion of four storeys under the bell turret, down whose front hangs one
    great showpiece carpet. Down the left the power-loom weaving sheds of madder brick under
    ridge-and-furrow roofs, Brussels looms at work behind the big windows of their front, and
    behind them the engine's chimney built as a campanile banded in cream and indigo. On the
    right the dark brick wool store lowers a bale from its lucam, and the brick dye works breathes
    steam from its louvred ridge over a yard of dye vats and racks of dyed wool. In the courtyard
    carpets air on a line, two women beat one and weavers carry another across the setts, and a
    dray loaded with rolled carpets heads down the drive for the station."""
    rng = random.Random(1851)
    p = Painter(66, 68, (33, 48))
    _cs_yard(
        p,
        [(-16.0, 7.0), (16.5, 7.0), (16.5, 12.5), (-16.0, 12.5)],
        "flagstones",
        60,
        kerb=True,
    )
    _cs_yard(
        p,
        [
            (-13.8, 7.0),
            (17.0, 7.0),
            (17.0, 2.0),
            (14.0, -9.0),
            (12.0, -9.5),
            (11.0, -30.0),
            (3.0, -30.0),
            (2.0, -9.5),
            (-2.0, -7.5),
            (-13.8, -7.5),
        ],
        "setts",
        61,
    )
    _cs_yard(p, [(12.0, -9.5), (26.0, -9.5), (26.0, -21.0), (12.0, -21.0)], "setts", 62)
    for (u, v, r), colour in zip(
        ((16.4, -12.6, 1.4), (19.0, -13.2, 1.6), (21.6, -12.4, 1.2), (19.6, -17.0, 1.0)),
        (WEAVE_MADDER, WEAVE_INDIGO, WEAVE_SAFFRON, WEAVE_INDIGO),
        strict=True,
    ):
        x, y = _cs_at(u, v)
        p.blob(x - r * M, y - r * M / 2, x + r * M, y + r * M / 2, shade(colour, 0.8), 80)
    _cs_yard(p, [(-3.0, -12.0), (2.5, -12.0), (2.5, -16.0), (-3.0, -16.0)], "earth", 63)
    _cs_cast(p, (-4.6, 4.6), (9.0, 24.0), 21.0)
    _cs_cast(p, (-16.0, 16.0), (12.0, 24.0), 16.0)
    _cs_cast(p, (16.0, 26.0), (-10.0, 5.0), 9.0)
    _cs_cast(p, (18.5, 26.0), (8.0, 14.0), 13.0)
    _cs_cast(p, (-26.2, -12.6), (-8.0, 11.0), 8.6)
    _cs_cast(p, (-19.4, -2.4), (-19.5, -8.0), 8.6)
    _carpet_campanile(p, -19.5, 20.0, 36.0)
    boiler = _cs_hall(p, (-23.5, -16.5), (12.0, 17.0), 5.0, DYE_BRICK)
    p.gable(boiler, 2.0 * M, CARPET_SLATE, DYE_BRICK)
    _carpet_wing(p, (-16.0, -4.6), (12.0, 24.0), 12.4, 0)
    _carpet_pavilion(p, (-4.6, 4.6), (9.0, 24.0), 16.4)
    _carpet_wing(p, (4.6, 16.0), (12.0, 24.0), 12.4, 1)
    for u in (-3.8, 3.8):
        _lamp_post(p, *_cs_at(u, 7.4), 4.5, 2)
    _cs_person(p, 0.0, 8.2, (48, 46, 52), hat=(30, 28, 30))
    _carpet_shed(p, (-26.2, -12.6), (-8.0, 11.0), True, False)
    _weave_line(
        p,
        _cs_at,
        (-10.5, 8.5),
        2.5,
        3.0,
        ((-9.9, 3.4, 0), (-5.9, 3.2, 2), (-2.1, 3.6, 1), (2.1, 3.0, 3), (5.4, 2.6, 2)),
    )
    _carpet_wool_store(p, (18.5, 26.0), (8.0, 14.0))
    _carpet_carried(p, -8.0, -2.5, WEAVE_RUGS[3])
    _cs_person(p, 4.0, -1.0, (110, 70, 56), apron=(214, 204, 186))
    _carpet_shed(p, (-19.4, -2.4), (-19.5, -8.0), True, True, door=0.375)
    for k, (u, v, z) in enumerate(
        ((-1.0, -13.2, 0.0), (0.4, -13.2, 0.0), (-0.3, -13.2, 0.8), (1.8, -14.6, 0.0))
    ):
        _carpet_bale(p, u, v, z, turn=k == 3)
    _cs_person(p, 0.5, -16.5, (60, 80, 120), skirt=True, apron=(230, 224, 210))
    _carpet_dray(p, 6.5, -10.0, rng, out=True)
    _cs_person(p, 9.0, -12.0, (64, 60, 58), hat=(40, 36, 36))
    _carpet_dye_works(p, (16.0, 26.0), (-10.0, 5.0))
    _cs_person(p, 18.0, -11.8, (90, 84, 96), apron=(120, 40, 50), hat=(50, 46, 44))
    for (u, v), liquor in zip(
        ((16.4, -13.4), (19.0, -14.0), (21.6, -13.2)),
        ((150, 30, 40), (36, 44, 104), (226, 160, 40)),
        strict=True,
    ):
        _weave_vat(p, *_cs_at(u, v), liquor)
    _carpet_rack(p, (23.0, 25.5), -11.0, 6)
    _weave_line(p, _cs_at, (-16.0, -11.0), -24.0, 3.0, ((-15.6, 3.2, 1),))
    _carpet_beating(p, -10.0, -25.5, WEAVE_RUGS[2])
    _carpet_rack(p, (14.5, 21.5), -18.0, 16)
    _cs_person(p, 7.5, -24.0, (54, 50, 46), hat=(36, 32, 30))
    for u in (2.6, 11.4):
        _lamp_post(p, *_cs_at(u, -26.0), 4.0)
    _carpet_lodge(p, (12.5, 17.0), (-24.5, -20.5))
    return p.sprite()


# The great saddlery.


def _saddle_palace(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The saddlery's palace of trade in pale limestone, 14 m high and every storey different: a
    rusticated ground floor of round-headed shop windows framed in oxblood and brass showing
    saddles, trunks and bridles in the lamplight, a glass marquise over its doors; a piano nobile
    of tall arched windows on wrought-iron balconies; a floor of square workroom windows; a
    balustrade, and over it a slate mansard of round dormers rising in the middle to a pediment
    that carries a gilt horse's head."""
    m = M
    stone, glass = SADDLER_STONE, SADDLER_GLASS
    length, depth, high = (u[1] - u[0]) * m, (v[1] - v[0]) * m, 14 * m
    bays = round((u[1] - u[0]) / 3.5)
    door = bays // 2
    top = _cs_hall(p, u, v, 14.0, stone)
    left, front, right, _ = top
    for a, b, size, tone, count in (
        (left, front, length, 1.0, bays),
        (front, right, depth, 0.78, round((v[1] - v[0]) / 4.0)),
    ):
        for k in range(8):
            d = high - 0.65 * m * (k + 1)
            _bar(p, _on_wall(a, b, 0, d), _on_wall(a, b, 1, d), 0.06 * m, shade(stone, 0.78 * tone))
        _patch(p, a, b, (0, 1), (high - 5.8 * m, high - 5.1 * m), shade(OXBLOOD, tone))
        _patch(p, a, b, (0, 1), (high - 5.1 * m, high - 4.9 * m), shade(BUCKLE, tone))
        for k in range(count * 4):
            t = (k + 0.5) / (count * 4)
            if k % 4 in (1, 2):
                _patch(
                    p,
                    a,
                    b,
                    (t - 0.25 / (count * 4), t + 0.25 / (count * 4)),
                    (high - 5.6 * m, high - 5.3 * m),
                    shade(GILT, tone),
                )
        for d0, d1, tone2 in (
            (0, 0.9 * m, 1.06),
            (4.3 * m, 4.6 * m, 1.04),
            (high - 8.6 * m, high - 8.3 * m, 1.04),
        ):
            _patch(p, a, b, (0, 1), (d0, d1), shade(stone, tone * tone2))
        for k in range(count):
            t = (k + 0.5) / count
            if not (a is left and k == door):
                _saddle_arcade(
                    p, a, b, size, t, 2.4 * m, (high - 4.4 * m, high - 0.2 * m), k % 3, tone
                )
            p.polygon(
                _round_head(a, b, size, t, 1.7 * m, high - 8.4 * m, high - 5.9 * m),
                shade(stone, 0.86 * tone),
            )
            p.polygon(
                _round_head(a, b, size, t, 1.4 * m, high - 8.2 * m, high - 6.0 * m),
                shade(WINDOW, tone),
            )
            _bar(
                p,
                _on_wall(a, b, t, high - 7.6 * m),
                _on_wall(a, b, t, high - 6.0 * m),
                0.06 * m,
                shade(stone, tone),
            )
            _saddle_balconette(p, a, b, size, t, 1.9 * m, high - 6.0 * m, tone)
            _patch(
                p,
                a,
                b,
                (t - 0.65 * m / size, t + 0.65 * m / size),
                (1.4 * m, 3.0 * m),
                shade(stone, 0.86 * tone),
            )
            _patch(
                p,
                a,
                b,
                (t - 0.5 * m / size, t + 0.5 * m / size),
                (1.55 * m, 2.9 * m),
                shade(WINDOW, tone),
            )
    t = (door + 0.5) / bays
    half = 0.5 / bays
    p.polygon(
        _round_head(left, front, length, t, 2.8 * m, high - 4.6 * m, high), shade(OXBLOOD, 0.9)
    )
    p.polygon(_round_head(left, front, length, t, 2.2 * m, high - 4.2 * m, high), SADDLER_LAMPLIT)
    _patch(
        p,
        left,
        front,
        (t - 0.27 * half, t + 0.27 * half),
        (high - 2.6 * m, high),
        shade(OXBLOOD, 0.7),
    )
    _bar(
        p,
        _on_wall(left, front, t, high - 2.6 * m),
        _on_wall(left, front, t, high),
        0.06 * m,
        BUCKLE,
    )
    marquise = [
        _on_wall(left, front, t - 0.54 * half * 2, high - 4.8 * m),
        _on_wall(left, front, t + 0.54 * half * 2, high - 4.8 * m),
    ]
    outer = [_iso(px, py, 0, -2.4 * m) for px, py in marquise]
    p.polygon(
        [
            marquise[0],
            marquise[1],
            (outer[1][0], outer[1][1] + 0.4 * m),
            (outer[0][0], outer[0][1] + 0.4 * m),
        ],
        shade(glass, 1.05),
        SADDLER_IRON,
    )
    _bar(
        p,
        (outer[0][0], outer[0][1] + 0.4 * m),
        (outer[1][0], outer[1][1] + 0.4 * m),
        0.14 * m,
        SADDLER_IRON,
    )
    for px, py in outer:
        _bar(p, (px, py + 0.4 * m), (px, py + 0.4 * m + 0.6 * m), 0.06 * m, SADDLER_IRON)
    _patch(p, left, front, (0, 1), (0, 0.5 * m), shade(stone, 1.05))
    _patch(p, front, right, (0, 1), (0, 0.5 * m), shade(stone, 0.8))
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _patch(p, a, b, (0, 1), (-0.6 * m, 0), shade(stone, 0.62 * tone))
        _bar(
            p,
            _on_wall(a, b, 0, -0.6 * m),
            _on_wall(a, b, 1, -0.6 * m),
            0.22 * m,
            shade(stone, 1.05 * tone),
        )
        for k in range(45):
            s = (k + 0.5) / 45
            _bar(
                p,
                _on_wall(a, b, s, -0.6 * m),
                _on_wall(a, b, s, 0),
                0.12 * m,
                shade(stone, 0.9 * tone),
            )
    roof_top = tuple((px, py - 0.6 * m) for px, py in (left, front, right, top[3]))
    inner = _broken_roof(p, roof_top, 3.4 * m, 1.3 * m, 1.2 * m, 0.2, SADDLER_SLATE)
    cx = (inner[0][0] + inner[2][0]) / 2
    cy = (inner[0][1] + inner[2][1]) / 2
    for along in (-0.3, 0.3):
        fx, fy = _iso(cx, cy, along * length, 0.6 * m)
        p.hall(fx, fy, 1.1 * m, 0.8 * m, 2.6 * m, stone, None)
        p.hall(fx, fy - 2.6 * m, 1.5 * m, 1.2 * m, 0.35 * m, shade(stone, 1.06), shade(stone, 1.1))
        p.hall(fx, fy - 2.95 * m, 0.9 * m, 0.6 * m, 0.3 * m, shade(stone, 0.9), (44, 38, 38))
    for k in range(bays):
        if k == door:
            continue
        s = (k + 0.5) / bays
        dx, dy = _on_wall(
            _on_wall(roof_top[0], inner[0], 0.5, 0), _on_wall(roof_top[1], inner[1], 0.5, 0), s, 0
        )
        dormer = p.hall(dx, dy + 0.5 * m, 1.6 * m, 1.2 * m, 1.8 * m, stone, None)
        d_left, d_front, d_right, d_back = dormer
        p.polygon(
            _round_head(d_left, d_front, 1.6 * m, 0.5, 0.9 * m, 0.25 * m, 1.6 * m),
            shade(WINDOW, 1.05),
        )
        crown = _on_wall(d_left, d_front, 0.5, -0.55 * m)
        p.polygon(
            [d_left, crown, d_front, d_right, (crown[0] + 1.2 * m, crown[1] - 0.6 * m), d_back],
            shade(SADDLER_SLATE, 1.15),
            shade(SADDLER_SLATE, 0.6),
        )
        _bar(p, d_left, crown, 0.12 * m, shade(stone, 1.04))
        _bar(p, crown, d_front, 0.12 * m, shade(stone, 1.04))
    pa = _on_wall(left, front, door / bays, -0.6 * m)
    pb = _on_wall(left, front, (door + 1) / bays, -0.6 * m)
    apex = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 - 2.4 * m)
    p.polygon(
        [
            (pa[0], pa[1] + 0.6 * m),
            (pb[0], pb[1] + 0.6 * m),
            (pb[0], pb[1] - 0.6 * m),
            apex,
            (pa[0], pa[1] - 0.6 * m),
        ],
        stone,
        shade(stone, 0.6),
    )
    p.polygon(
        [
            (pa[0] + 0.5 * m, pa[1] - 0.3 * m),
            (pb[0] - 0.5 * m, pb[1] - 0.3 * m),
            (apex[0], apex[1] + 0.6 * m),
        ],
        shade(stone, 0.86),
    )
    s0, s1 = (door + 0.15) / bays, (door + 0.85) / bays
    _patch(p, left, front, (s0, s1), (-0.4 * m, 0.4 * m), OXBLOOD)
    for k in range(5):
        s = s0 + (s1 - s0) * (k + 0.2) / 5
        _patch(p, left, front, (s, s + (s1 - s0) * 0.1), (-0.25 * m, 0.25 * m), GILT)
    p.hall(apex[0], apex[1] + 0.2 * m, 1.6 * m, 1.6 * m, 0.8 * m, stone, shade(stone, 1.05))
    _saddle_head(p, apex[0], apex[1] - 0.55 * m, 3.4 * m)


def _saddle_brougham_on(
    p: Painter, a: Point, b: Point, length: float, t: float, foot: float, coat: RGB, tone: float
) -> None:
    """A brougham standing side on along the wall under the edge from `a` to `b`, which is
    `length` units long, about `t` along it with its wheels on `foot` down it, as it shows
    through the glass: a lacquered body with its window, a coachman's box and its four wheels."""
    m = M

    def at(s: float, h: float) -> Point:
        return _on_wall(a, b, t + s * m / length, foot - h * m)

    body = shade(coat, tone)
    p.polygon(
        [at(-1.2, 0.5), at(-1.3, 1.8), at(0.9, 1.8), at(1.2, 1.2), at(1.1, 0.5)],
        body,
        shade(body, 0.6),
    )
    p.polygon([at(-0.9, 1.6), at(-0.2, 1.6), at(-0.2, 1.1), at(-0.9, 1.1)], (120, 140, 150))
    p.polygon([at(1.2, 1.2), at(1.9, 1.3), at(1.9, 1.5), at(1.1, 1.45)], body)
    for s, r in ((-0.8, 0.55), (1.3, 0.42)):
        x, y = at(s, r)
        _spoked_wheel(p, x, y, r * m)


def _saddle_showroom(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The carriage showroom of green cast iron and glass, its barrel vault of glass running back
    from a great arched window of radiating bars on its gable to the yard, carriages lamplit
    inside: a black brougham and an oxblood landau through the gable, more down its side."""
    m = M
    f = CS_FRAME
    glass, iron = SADDLER_GLASS, SADDLER_GREEN
    (u0, u1), (v0, v1) = u, v
    high = 6.0
    wide, long = (u1 - u0) * m, (v1 - v0) * m
    hall = _cs_hall(p, u, v, high, iron)
    h_left, h_front, h_right, _ = hall
    hi = high * m
    for a, b, tone in ((h_left, h_front, 1.0), (h_front, h_right, 0.78)):
        _patch(p, a, b, (0, 1), (0.4 * m, hi - 0.5 * m), shade((150, 124, 92), tone))
        _patch(p, a, b, (0, 1), (0.4 * m, 2.0 * m), shade(glass, 0.92 * tone))
        _patch(p, a, b, (0, 1), (hi - 2.0 * m, hi - 0.5 * m), shade(SADDLER_LAMPLIT, 0.8 * tone))
    for s, coat in ((0.2, SADDLER_LACQUER), (0.5, OXBLOOD), (0.8, (40, 58, 50))):
        _saddle_brougham_on(p, h_front, h_right, long, s, hi - 0.5 * m, coat, 0.8)
    _saddle_brougham_on(p, h_left, h_front, wide, 0.42, hi - 0.5 * m, OXBLOOD, 1.0)
    for a, b, size, tone in ((h_left, h_front, wide, 1.0), (h_front, h_right, long, 0.78)):
        panes = max(2, round(size / m / 1.6))
        for k in range(panes + 1):
            t = k / panes
            _bar(p, _on_wall(a, b, t, 0), _on_wall(a, b, t, hi), 0.16 * m, shade(iron, tone))
        for d in (0.4, 2.0):
            _bar(p, _on_wall(a, b, 0, d * m), _on_wall(a, b, 1, d * m), 0.12 * m, shade(iron, tone))
        _patch(p, a, b, (0, 1), (0, 0.4 * m), shade(iron, 0.9 * tone))
        _patch(p, a, b, (0, 1), (hi - 0.5 * m, hi), shade(SADDLER_STONE, 0.8 * tone))
    uc, r, rise = (u0 + u1) / 2, (u1 - u0) / 2, 3.6
    steps = 10
    arc = [
        (uc - r * math.cos(math.pi * k / steps), high + rise * math.sin(math.pi * k / steps))
        for k in range(steps + 1)
    ]
    for (ua, za), (ub, zb) in pairwise(arc):
        _face(p, f, [(ua, v0, za), (ua, v1, za), (ub, v1, zb), (ub, v0, zb)], glass, 0.7)
    for k in range(1, round((v1 - v0) / 2.0)):
        vv = v0 + (v1 - v0) * k / round((v1 - v0) / 2.0)
        for (ua, za), (ub, zb) in pairwise(arc):
            _rod3(p, f, (ua, vv, za), (ub, vv, zb), 0.12, shade(iron, 1.1))
    for ua, za in arc[1:-1:2]:
        _rod3(p, f, (ua, v0, za + 0.02), (ua, v1, za + 0.02), 0.07, shade(iron, 1.2))
    _rod3(p, f, (uc, v0, high + rise + 0.05), (uc, v1, high + rise + 0.05), 0.16, iron)
    gable = [(ua, v0, za) for ua, za in arc]
    p.polygon([f.at(*q) for q in gable], shade(glass, 0.86), shade(iron, 0.8))
    hub = (uc, v0, high + 0.2)
    for k in range(steps + 1):
        _rod3(p, f, hub, gable[k], 0.07, iron)
    for k in range(steps):
        _rod3(p, f, gable[k], gable[k + 1], 0.16, iron)
    _rod3(p, f, (u0, v0, high), (u1, v0, high), 0.2, iron)
    for ua in (u0 + 0.1, uc - 0.9, uc + 0.9, u1 - 0.1):
        _rod3(p, f, (ua, v0 - 0.02, 0.0), (ua, v0 - 0.02, high), 0.18, iron)


def _saddle_workshop(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The saddle and harness workshops, two storeys and an attic of saddle-tan stucco under a
    tiled roof with a brick stack on its far gable: big windows of small panes down the yard
    side, a saddle on the bench behind each, dormers in the roof, and sash windows in its near
    gable over the stables that stand against it."""
    m = M
    wall = SADDLER_STUCCO
    high = 8.4
    hi = high * m
    (u0, u1), (v0, v1) = u, v
    wide, long = (u1 - u0) * m, (v1 - v0) * m
    _saddle_stack(p, *_cs_up((u0 + u1) / 2, v1 - 0.4, high + 2.6), 1.4 * m, 4.4 * m, SADDLER_BRICK)
    top = _cs_hall(p, u, v, high, wall)
    left, front, right, back = top
    _plinth(p, top, hi, wall, 0.6 * m)
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.35 * m), shade(SADDLER_STONE, tone))
        _patch(p, a, b, (0, 1), (hi - 4.3 * m, hi - 4.05 * m), shade(SADDLER_STONE, tone))
    n = round((v1 - v0) / 3.4)
    for k in range(n):
        t = (k + 0.5) / n
        leather = (SADDLE, SADDLE_TAN)[k % 2]
        _saddle_bench_window(
            p, front, right, long, t, 2.4 * m, (hi - 3.4 * m, hi - 0.8 * m), leather, 0.78
        )
        _saddle_bench_window(
            p,
            front,
            right,
            long,
            t,
            2.4 * m,
            (0.9 * m, hi - 5.0 * m),
            (SADDLE_TAN, SADDLE)[k % 2],
            0.78,
        )
    for t in (0.2, 0.8):
        _saddle_sash(p, left, front, wide, t, (0.9 * m, 3.4 * m), 1.0)
    rise = 4.0 * m
    _gable_across(p, top, rise, SADDLER_TILE, wall)
    ox, oy = _on_wall(left, front, 0.5, -1.4 * m)
    p.ellipse(ox - 0.55 * m, oy - 0.55 * m, ox + 0.55 * m, oy + 0.55 * m, SADDLER_STONE)
    p.ellipse(ox - 0.4 * m, oy - 0.4 * m, ox + 0.4 * m, oy + 0.4 * m, shade(WINDOW, 1.05))
    near = _on_wall(left, front, 0.5, -rise)
    far = _on_wall(back, right, 0.5, -rise)
    for t in (0.2, 0.4, 0.6, 0.8):
        _bar(
            p,
            _on_wall(front, right, t, 0),
            _on_wall(near, far, t, 0),
            0.05 * m,
            shade(SADDLER_TILE, 0.6),
        )
    for t in (0.25, 0.55, 0.85):
        ex, ey = _on_wall(front, right, t, 0)
        rx, ry = _on_wall(near, far, t, 0)
        dx, dy = ex + (rx - ex) * 0.4, ey + (ry - ey) * 0.4
        dormer = p.hall(dx - 0.3 * m, dy + 0.9 * m, 1.4 * m, 1.8 * m, 1.6 * m, wall, None)
        _patch(p, dormer[1], dormer[2], (0.22, 0.78), (0.3 * m, 1.4 * m), shade(WINDOW, 0.85))
        p.gable(dormer, 0.8 * m, SADDLER_TILE, wall)
    bx, by = _on_wall(front, right, 0.03, 1.2 * m)
    tip = _iso(bx, by, 1.6 * m, 0)
    _bar(p, (bx, by), tip, 0.12 * m, SADDLER_IRON)
    _saddle_collar(p, tip[0], tip[1] + 0.1 * m, shade(wall, 0.78), 1.0)


def _saddle_stables(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The stable block of brick under slate: horses looking out over oxblood half doors down its
    yard side, a louvred ventilator on its ridge, and at its gable to the street the harness room
    with bridles and collars hung on pegs under a little pent roof."""
    m = M
    wall = SADDLER_BRICK
    high = 4.6
    hi = high * m
    v0, v1 = v
    long = (v1 - v0) * m
    stable = _cs_hall(p, u, v, high, wall)
    st_left, st_front, st_right, st_back = stable
    _plinth(p, stable, hi, wall, 0.5 * m)
    for a, b, tone in ((st_left, st_front, 1.0), (st_front, st_right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.3 * m), shade(SADDLER_STONE, tone))
    coats = ((70, 46, 34), None, (196, 168, 126), (40, 34, 32), (120, 70, 40))
    n = round((v1 - v0 - 4.0) / 2.6)
    for k in range(n):
        t = (4.0 + 2.6 * (k + 0.5)) / (v1 - v0)
        _saddle_stable_door(p, st_front, st_right, long, t, hi, coats[k % len(coats)], 0.78)
    _patch(p, st_left, st_front, (0.25, 0.75), (1.6 * m, hi), (34, 28, 26))
    _saddle_bridles(p, st_left, st_front, (0.12, 0.24), 1.2 * m, 2)
    _saddle_bridles(p, st_left, st_front, (0.76, 0.9), 1.2 * m, 2)
    for t in (0.36, 0.64):
        _saddle_collar(p, *_on_wall(st_left, st_front, t, 1.9 * m), (34, 28, 26), 1.0)
    eave = [_on_wall(st_left, st_front, t, 0.7 * m) for t in (0.08, 0.92)]
    p.polygon(
        [eave[0], eave[1], _iso(*eave[1], 0, -1.0 * m), _iso(*eave[0], 0, -1.0 * m)],
        shade(SADDLER_SLATE, 1.1),
        shade(SADDLER_SLATE, 0.6),
    )
    for e in eave:
        post = _iso(*e, 0, -1.0 * m)
        _bar(p, post, (post[0], post[1] + 3.9 * m), 0.1 * m, SADDLER_SIGN)
    rise = 3.0 * m
    _gable_across(p, stable, rise, SADDLER_SLATE, wall)
    near = _on_wall(st_left, st_front, 0.5, -rise)
    far = _on_wall(st_back, st_right, 0.5, -rise)
    _patch(p, st_left, st_front, (0.4, 0.6), (-1.8 * m, -0.4 * m), shade(OXBLOOD, 0.9))
    for t in (0.35, 0.75):
        _saddle_cupola(p, *_on_wall(near, far, t, 0), SADDLER_STONE, SADDLER_SLATE)


def _saddle_works(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The carriage works behind, of brick under a slate roof with a glazed lantern along its
    ridge, and its smithy's tall iron stack smoking from the end of its roof."""
    m = M
    stone, glass = SADDLER_STONE, SADDLER_GLASS
    high = 6.0
    works = _cs_hall(p, u, v, high, SADDLER_BRICK)
    _, w_front, w_right, _ = works
    _plinth(p, works, high * m, SADDLER_BRICK, 0.5 * m)
    deep = (v[1] - v[0]) * m
    p.polygon(
        _round_head(w_front, w_right, deep, 0.5, 4.2 * m, 0.9 * m, high * m), shade(stone, 0.78)
    )
    p.polygon(_round_head(w_front, w_right, deep, 0.5, 3.6 * m, 1.2 * m, high * m), (40, 32, 30))
    p.gable(works, 2.8 * m, SADDLER_SLATE, SADDLER_BRICK)
    rb, rf = _ridge(works, 2.8 * m)
    lantern = p.hall(
        *_on_wall(rb, rf, 0.5, 0.5 * m),
        (u[1] - u[0] - 3) * m,
        2.4 * m,
        1.6 * m,
        shade(stone, 0.9),
        None,
    )
    for a, b, tone in ((lantern[0], lantern[1], 1.0), (lantern[1], lantern[2], 0.78)):
        _patch(p, a, b, (0.03, 0.97), (0.3 * m, 1.2 * m), shade(glass, 0.8 * tone))
    p.gable(lantern, 0.9 * m, SADDLER_SLATE, shade(stone, 0.9))
    sx, sy = _on_roof(works, 2.8 * m, 0.5, 0.3)
    _saddle_iron_stack_at(p, sx, sy, 9.0, 0.3)


def _saddle_ring(p: Painter, u: float, v: float, r: float, rng: random.Random) -> None:
    """The trying ring where a new saddle is tried on a horse: a round of raked sand `r` metres
    across its middle at (u, v), a white rail round it on posts, a bay with a new saddle
    cantering on the lunge and the groom in the middle with the line and whip."""
    m = M
    f = CS_FRAME
    steps = 28
    rim = [
        (
            u + (r + 0.4) * math.cos(2 * math.pi * k / steps),
            v + (r + 0.4) * math.sin(2 * math.pi * k / steps),
        )
        for k in range(steps)
    ]
    grounds.lay(p, [_cs_at(a, b) for a, b in rim], "sand", kerb=False, fray=0.4, seed=77)
    rail = [
        (u + r * math.cos(2 * math.pi * k / steps), v + r * math.sin(2 * math.pi * k / steps))
        for k in range(steps)
    ]
    white = (238, 234, 222)
    back = [q for q in rail if q[0] - q[1] < u - v]
    front_rail = [q for q in rail if q[0] - q[1] >= u - v]

    def fence(points: list[tuple[float, float]]) -> None:
        for a, b in zip(points, points[1:] + points[:1], strict=False):
            if math.dist(a, b) > 3:
                continue
            for z in (0.6, 1.2):
                _rod3(p, f, (*a, z), (*b, z), 0.09, white)
        for q in points:
            _rod3(p, f, (*q, 0.0), (*q, 1.3), 0.12, shade(white, 0.85))

    fence(sorted(back, key=lambda q: math.atan2(q[1] - v, q[0] - u)))
    hx, hy = _cs_at(u - 1.0, v + 2.6)
    _saddle_horse(p, hx, hy, SADDLER_BAY, -1, SADDLE_TAN, M)
    gx, gy = _cs_at(u, v)
    _bar(p, (gx, gy - 1.0 * m), (hx - 0.4 * m, hy - 1.4 * m), 0.03 * m, (230, 226, 210))
    _cs_person(p, u, v, (60, 66, 54), hat=(40, 36, 34))
    _bar(p, (gx + 0.2 * m, gy - 1.1 * m), (gx + 1.4 * m, gy - 2.6 * m), 0.04 * m, (50, 40, 34))
    ordered = sorted(front_rail, key=lambda q: math.atan2(q[1] - v, q[0] - u))
    fence(ordered)


def _saddle_rack(p: Painter, u: tuple[float, float], v: float, count: int) -> None:
    """A long saddle horse of rails along the lit walls from `u[0]` to `u[1]` at `v`, `count` new
    saddles set out on it to be oiled and aired, in tan and dark leather."""
    m = M
    post = SADDLER_SIGN
    for uu in (u[0], (u[0] + u[1]) / 2, u[1]):
        for dv in (-0.25, 0.25):
            _bar(p, _cs_at(uu, v + dv), _cs_up(uu, v, 0.95), 0.08 * m, shade(post, 0.9))
    _bar(p, _cs_up(u[0], v, 0.95), _cs_up(u[1], v, 0.95), 0.12 * m, shade(post, 1.2))
    for k in range(count):
        uu = u[0] + (u[1] - u[0]) * (k + 0.5) / count
        x, y = _cs_up(uu, v, 1.0)
        _saddle_saddle(p, x, y, (SADDLE, SADDLE_TAN, shade(SADDLE, 0.8))[k % 3], 1, True, M)


def _saddle_wheels(p: Painter, u: float, v: float, count: int) -> None:
    """New carriage wheels leaning in a row along the lit walls from (u, v), varnished, with
    their red-picked spokes."""
    m = M
    for k in range(count):
        x, y = _cs_up(u + 0.7 * k, v, 0.6 + 0.1 * (k % 2))
        _spoked_wheel(p, x, y, (0.6 + 0.1 * (k % 2)) * m)


def _saddle_forge(p: Painter, u: tuple[float, float], v: tuple[float, float]) -> None:
    """The farrier's and wheelwright's shops, a low brick range under slate: at one end the forge
    glowing through its arch with horseshoes hung beside it, a door with a fanlight in the middle,
    and at the other end the wheelwright's open shop, a wheel on the bench in the lamplight; the
    forge's iron stack smokes from the roof."""
    m = M
    high = 4.2
    hi = high * m
    wide = (u[1] - u[0]) * m
    forge = _cs_hall(p, u, v, high, SADDLER_BRICK)
    f_left, f_front, f_right, _ = forge
    _plinth(p, forge, hi, SADDLER_BRICK, 0.4 * m)
    for a, b, tone in ((f_left, f_front, 1.0), (f_front, f_right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.3 * m), shade(SADDLER_STONE, tone))
    p.polygon(_round_head(f_left, f_front, wide, 0.2, 3.0 * m, 0.7 * m, hi), SADDLER_STONE)
    p.polygon(_round_head(f_left, f_front, wide, 0.2, 2.5 * m, 0.9 * m, hi), (36, 28, 26))
    gx, gy = _on_wall(f_left, f_front, 0.24, hi - 1.0 * m)
    p.blob(gx - 0.8 * m, gy - 0.7 * m, gx + 0.8 * m, gy + 0.2 * m, (226, 110, 40))
    p.blob(gx - 0.4 * m, gy - 0.45 * m, gx + 0.4 * m, gy, (250, 200, 90))
    for k in range(3):
        hx, hy = _on_wall(f_left, f_front, 0.05, 1.2 * m + 0.55 * m * k)
        p.ellipse(hx - 0.14 * m, hy - 0.18 * m, hx + 0.14 * m, hy + 0.14 * m, (70, 66, 66))
    _patch(p, f_left, f_front, (0.45, 0.55), (0.9 * m, hi), SADDLER_STONE)
    _patch(p, f_left, f_front, (0.465, 0.535), (1.0 * m, hi), (60, 44, 36))
    _patch(p, f_left, f_front, (0.465, 0.535), (1.0 * m, 1.5 * m), shade(WINDOW, 1.05))
    _patch(p, f_left, f_front, (0.63, 0.93), (1.0 * m, hi), SADDLER_STONE)
    _patch(p, f_left, f_front, (0.645, 0.915), (1.15 * m, hi), shade(SADDLER_LAMPLIT, 0.7))
    _patch(p, f_left, f_front, (0.645, 0.915), (2.8 * m, hi), shade(SADDLER_SIGN, 0.8))
    wx, wy = _on_wall(f_left, f_front, 0.78, 2.4 * m)
    _spoked_wheel(p, wx, wy, 0.6 * m)
    _patch(p, f_front, f_right, (0.3, 0.7), (1.0 * m, 2.6 * m), shade(WINDOW, 0.7))
    rise = 2.2 * m
    p.gable(forge, rise, SADDLER_SLATE, SADDLER_BRICK)
    _tiles(p, forge, rise, SADDLER_SLATE, (0.5,))
    sx, sy = _on_roof(forge, rise, 0.2, 0.7)
    _saddle_iron_stack_at(p, sx, sy, 5.5)


def _saddle_iron_stack_at(p: Painter, sx: float, sy: float, tall: float, r: float = 0.18) -> None:
    """A smithy's iron stack `r` metres round rising `tall` metres from (sx, sy), stayed with a
    band, under a conical cap, smoking."""
    m = M
    _turned(p, sx, sy, [(0, r * m), (tall * m, r * 0.88 * m)], SADDLER_IRON)
    _bar(
        p,
        (sx - (r + 0.04) * m, sy - tall * 0.5 * m),
        (sx + (r + 0.04) * m, sy - tall * 0.5 * m + 0.1 * m),
        0.06 * m,
        (70, 66, 66),
    )
    p.polygon(
        [
            (sx - 2.2 * r * m, sy - tall * m),
            (sx + 2.2 * r * m, sy - tall * m),
            (sx, sy - (tall + 2.5 * r) * m),
        ],
        SADDLER_IRON,
    )
    p.soft(
        [
            (sx - 0.5 * m, sy - (tall + 2.2) * m, sx + 1.0 * m, sy - (tall + 0.8) * m),
            (sx + 0.2 * m, sy - (tall + 3.8) * m, sx + 2.2 * m, sy - (tall + 2.0) * m),
        ],
        (200, 198, 202),
        0.7,
        0.4,
    )


def _saddle_van(p: Painter, u: float, v: float, out: bool = True) -> None:
    """The saddlery's covered van at (u, v) taking saddles, trunks and harness to the station,
    heading out towards the lit side if `out`, else along the lit walls: a box body of oxblood
    lined in gilt under a black roof with its rear doors, a driver on the box and a black horse
    in the shafts."""
    f = CS_FRAME
    local = _across if out else _straight
    at = local(u, v)
    body = OXBLOOD
    near, far = (-0.8, 0.8) if out else (0.8, -0.8)
    for a in (0.6, 2.6):
        _lux_wheel(p, f, at, a, far, 0.5 if a < 1 else 0.42, SADDLER_LACQUER)
    _block(p, f, at, (0.0, 3.2), (-0.75, 0.75), (0.95, 2.7), body, shade(body, 1.1), 0.7)
    _block(
        p,
        f,
        at,
        (-0.1, 3.3),
        (-0.85, 0.85),
        (2.7, 2.85),
        SADDLER_LACQUER,
        shade(SADDLER_LACQUER, 1.6),
        0.7,
    )
    side = 0.76 if out else -0.76
    for z in (1.15, 2.5):
        _rod3(p, f, at(0.15, -side, z), at(3.05, -side, z), 0.05, GILT)
    for a in (0.15, 3.05):
        _rod3(p, f, at(a, -side, 1.15), at(a, -side, 2.5), 0.05, GILT)
    _rod3(p, f, at(1.6, -side, 1.15), at(1.6, -side, 2.5), 0.04, GILT)
    _block(p, f, at, (3.2, 3.7), (-0.6, 0.6), (1.6, 2.0), SADDLER_LACQUER, None, 0.7)
    for k in (-0.45, 0.45):
        _rod3(p, f, at(3.3, k, 1.0), at(5.5, k * 0.85, 1.2), 0.07, SADDLER_LACQUER)
    _lux_horse(p, f, local(*at(4.8, 0, 0)[:2]), (36, 30, 30), (20, 18, 18))
    for a in (0.6, 2.6):
        _lux_wheel(p, f, at, a, near, 0.5 if a < 1 else 0.42, SADDLER_LACQUER)
    x, y = f.at(*at(3.45, 0, 2.0))
    _cs_person_at(p, x, y, (40, 38, 44), (26, 24, 26))


def _cs_person_at(p: Painter, x: float, y: float, coat: RGB, hat: RGB) -> None:
    """Someone sitting up on a box at (x, y): a coat lit on its left, a head and a hat."""
    k = M
    p.polygon(
        [
            (x - 0.22 * k, y),
            (x + 0.22 * k, y),
            (x + 0.2 * k, y - 0.62 * k),
            (x - 0.2 * k, y - 0.62 * k),
        ],
        coat,
    )
    p.blob(x - 0.13 * k, y - 0.92 * k, x + 0.13 * k, y - 0.62 * k, (226, 180, 150))
    p.polygon(
        [
            (x - 0.18 * k, y - 0.82 * k),
            (x + 0.18 * k, y - 0.82 * k),
            (x + 0.15 * k, y - 1.08 * k),
            (x - 0.15 * k, y - 1.08 * k),
        ],
        hat,
    )


def _saddle_gig(p: Painter, u: float, v: float) -> None:
    """A gig standing unharnessed at (u, v) along the lit walls, its shafts resting on the setts:
    two tall yellow-spoked wheels, a varnished body with its seat and dash, and a groom with a
    bucket washing it."""
    f = CS_FRAME
    at = _straight(u, v)
    body = (150, 96, 54)
    _lux_wheel(p, f, at, 0.0, -0.75, 0.7, (200, 160, 70))
    _rod3(p, f, at(0.0, -0.75, 0.7), at(0.0, 0.75, 0.7), 0.08, SADDLER_LACQUER)
    _block(p, f, at, (-0.6, 0.6), (-0.6, 0.6), (0.85, 1.35), body, shade(body, 1.2), 0.7)
    _block(p, f, at, (-0.55, -0.4), (-0.6, 0.6), (1.35, 1.8), SADDLER_LACQUER, None, 0.7)
    for side in (-0.5, 0.5):
        _rod3(p, f, at(0.5, side, 0.9), at(2.8, side * 0.9, 0.05), 0.07, body)
    _lux_wheel(p, f, at, 0.0, 0.75, 0.7, (200, 160, 70))
    _cs_person(p, u + 0.6, v - 1.4, (70, 66, 60), apron=(200, 190, 170))
    x, y = _cs_at(u + 1.3, v - 1.5)
    p.polygon(
        [
            (x - 0.2 * M, y),
            (x + 0.2 * M, y),
            (x + 0.25 * M, y - 0.4 * M),
            (x - 0.25 * M, y - 0.4 * M),
        ],
        (120, 110, 100),
    )


def mega_saddler() -> Sprite:
    """A great saddlery filling its cell round its stable yard. At its back the palace of trade
    in pale limestone, 24 m long and every storey different: lamplit shop windows of saddles,
    trunks and bridles under a glass marquise, arched windows on iron balconies, workrooms, and
    a slate mansard rising in the middle to a pediment carrying a gilt horse's head. Beside it
    the carriage showroom of green iron and glass under a glazed barrel vault, carriages lamplit
    through its great arched window; behind, the carriage works under its lantern and the
    smithy's iron stack smoking. Down the left the saddle and harness workshops of saddle-tan
    stucco, a saddle on the bench behind every window, and the brick stables, horses looking out
    over their half doors and the harness room at the gable. In the yard a bay is saddled at a
    post, new saddles air on a rack, a brougham waits at the door and a horse drinks at the
    trough; before the stables a horse canters on the lunge in the sanded trying ring, and by
    the drive the farrier's forge glows among new carriage wheels."""
    rng = random.Random(1840)
    p = Painter(66, 66, (33, 46))
    _cs_yard(
        p, [(-12.0, 7.0), (15.0, 7.0), (15.0, 12.5), (-12.0, 12.5)], "flagstones", 70, kerb=True
    )
    _cs_yard(
        p,
        [
            (-16.5, 11.5),
            (-12.0, 11.5),
            (-12.0, 7.0),
            (15.5, 7.0),
            (15.5, -6.0),
            (11.0, -9.0),
            (9.5, -30.0),
            (2.5, -30.0),
            (2.0, -11.0),
            (-4.0, -9.0),
            (-16.5, -9.0),
        ],
        "setts",
        71,
    )
    _cs_yard(p, [(-16.5, -9.0), (-11.0, -9.0), (-12.0, -14.5), (-16.5, -14.5)], "setts", 73)
    _cs_yard(p, [(10.0, -6.0), (24.0, -6.0), (24.0, -25.0), (10.0, -25.0)], "earth", 72)
    _cs_cast(p, (-10.0, 14.0), (12.0, 25.0), 18.0)
    _cs_cast(p, (16.0, 26.0), (-5.0, 13.0), 9.0)
    _cs_cast(p, (10.0, 22.0), (-21.0, -15.0), 6.0)
    _cs_cast(p, (-26.0, -17.0), (-1.0, 12.0), 12.0)
    _cs_cast(p, (-25.0, -17.0), (-14.0, -1.0), 7.0)
    _saddle_works(p, (-23.0, -12.0), (14.0, 22.0))
    _saddle_workshop(p, (-26.0, -17.0), (-1.0, 12.0))
    _saddle_palace(p, (-10.0, 14.0), (12.0, 25.0))
    _saddle_rack(p, (-15.0, -10.5), 6.0, 5)
    for u in (-5.6, 9.6):
        _lamp_post(p, *_cs_at(u, 6.6), 4.5, 2)
    _saddle_gig(p, -3.0, 1.5)
    _saddle_carriage(p, *_cs_at(4.5, 3.6), SADDLER_LACQUER, M)
    _cs_person(p, 2.0, 5.0, (40, 38, 44), hat=(26, 24, 26))
    _cs_person(p, 1.0, 5.6, (110, 60, 80), skirt=True)
    hx, hy = _cs_at(-8.0, -1.0)
    _bar(p, _cs_at(-10.2, -0.6), _cs_up(-10.2, -0.6, 1.6), 0.16 * M, SADDLER_SIGN)
    _saddle_horse(p, hx, hy, SADDLER_BAY, -1, SADDLE, M)
    _cs_person(p, -6.6, -2.2, (70, 60, 50), apron=(150, 96, 60))
    _saddle_stables(p, (-25.0, -17.0), (-14.0, -1.0))
    _saddle_trough(p, *_cs_at(-13.5, -9.5))
    _saddle_horse(p, *_cs_at(-11.0, -11.2), (40, 34, 32), -1, None, M)
    _cs_person(p, -9.0, -11.6, (60, 66, 54), hat=(40, 36, 34))
    _saddle_horse(p, *_cs_at(-1.0, -9.0), (196, 168, 126), 1, None, M)
    _cs_person(p, 0.6, -9.6, (60, 66, 54), hat=(40, 36, 34))
    _cs_person(p, 9.0, -6.0, (70, 60, 50), apron=(150, 96, 60))
    _saddle_showroom(p, (16.0, 26.0), (-5.0, 13.0))
    _saddle_wheels(p, 15.0, -9.5, 5)
    _cs_person(p, 18.0, -10.5, (60, 56, 54), apron=(90, 70, 56))
    _saddle_ring(p, -8.0, -19.0, 7.0, rng)
    _saddle_van(p, 6.0, -13.0)
    _cs_person(p, 4.5, -22.0, (40, 38, 44), hat=(26, 24, 26))
    _saddle_forge(p, (10.5, 22.0), (-21.0, -15.0))
    _saddle_wheels(p, 18.6, -21.8, 4)
    _saddle_horse(p, *_cs_at(13.4, -23.6), (90, 60, 44), -1, None, M)
    _cs_person(p, 15.2, -23.4, (64, 58, 54), apron=(96, 70, 50))
    for u in (2.0, 9.6):
        _lamp_post(p, *_cs_at(u, -26.5), 4.0)
    return p.sprite()
