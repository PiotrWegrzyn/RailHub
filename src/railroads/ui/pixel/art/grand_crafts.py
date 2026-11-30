"""Big and mega works of the crafts grown into industry, each drawn as a building of its own:
yellow-brick cotton mills of Łódź with dyed cloth drying, carpet halls hung with rugs, tanneries
of drying lofts and tan pits, shoe factories under giant boots, furniture works in lumber yards,
paper mills turning waterwheels, newspaper press houses under big signs, glowing forges of tool
works and great engine halls of machine works under gantry cranes."""

import math
from collections.abc import Callable
from itertools import pairwise

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.crafts import (
    BUCKLE,
    GILT,
    SADDLE,
    SADDLE_TAN,
    SADDLER_BAY,
    SADDLER_BRICK,
    SADDLER_IRON,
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
    WEAVE_TIMBER,
    _hip,
    _saddle_bench_window,
    _saddle_bridles,
    _saddle_collar,
    _saddle_cupola,
    _saddle_display,
    _saddle_horse,
    _saddle_sash,
    _saddle_stable_door,
    _saddle_stack,
    _saddle_trestle,
    _saddle_trough,
    _weave_belfry,
    _weave_chimney,
    _weave_hanging,
    _weave_loom,
    _weave_skeins,
    _weave_vat,
)
from railroads.ui.pixel.art.industry import (
    OXBLOOD,
    SHOE_BRICK,
    SHOE_LAMPLIT,
    SHOE_LEATHER,
    SHOE_SLATE,
    SHOE_TRIM,
    TAN_HIDES,
    TAN_LIME,
    TAN_LIQUORS,
    TAN_OAK,
    TAN_OCHRE,
    TAN_ROOF,
    TAN_SLAT,
    _crates,
    _on_roof,
    _round_head,
    _shoe_boot,
    _shoe_cartons,
    _shoe_stack,
    _shoe_window,
    _spoked_wheel,
    _stains,
    _tan_bark,
    _tan_cart,
    _tan_frame,
    _tan_louvres,
    _tan_pit,
)
from railroads.ui.pixel.art.painter import (
    RGB,
    WINDOW,
    Painter,
    Point,
    Sprite,
    Top,
    shade,
)
from railroads.ui.pixel.art.parts import (
    BEAST,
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


def _crafts_lay(
    p: Painter,
    at: Callable[[float, float], Point],
    corners: list[tuple[float, float]],
    surface: str,
    seed: int = 0,
    cut: float = 3.0,
    kerb: bool = False,
) -> None:
    """Lays `surface` over the ground inside `corners`, placed on the ground by `at`, every corner
    cut `cut` of their units back so the yard follows the work rather than a ruled outline."""
    outline = []
    for k, (u, v) in enumerate(corners):
        for nu, nv in (corners[k - 1], corners[(k + 1) % len(corners)]):
            t = min(cut / max(math.hypot(nu - u, nv - v), 1e-6), 0.4)
            outline.append(at(u + (nu - u) * t, v + (nv - v) * t))
    grounds.lay(p, outline, surface, kerb=kerb, seed=seed)


DYE_BRICK: RGB = (176, 96, 70)


def _weave_line(
    p: Painter,
    at: Callable[[float, float], Point],
    u: tuple[float, float],
    v: float,
    tall: float,
    rugs: tuple[tuple[float, float, int], ...],
) -> None:
    """A line strung along the lit walls from `u[0]` to `u[1]` at `v`, `tall` metres up on two
    posts, where `at` places a spot on the ground, with carpets thrown over it to air, each
    `(start, width, colourway)` along it, hanging a metre short of the ground."""
    m = METRE

    def up(uu: float, z: float) -> Point:
        x, y = at(uu, v)
        return x, y - z * m

    post = (108, 80, 54)
    for uu in u:
        _bar(p, at(uu, v), up(uu, tall + 0.2), 0.14 * m, post)
    _bar(p, up(u[0] - 0.1, tall), up(u[1] + 0.1, tall), 0.06 * m, (90, 86, 80))
    for start, wide, k in rugs:
        _weave_hanging(
            p, *up(start, tall), wide * m, (tall - 0.6) * m, WEAVE_RUGS[k % len(WEAVE_RUGS)]
        )


def _weave_gallery(
    p: Painter,
    up: Callable[[float, float, float], Point],
    u: tuple[float, float],
    floor: float,
    rugs: tuple[tuple[float, float, int], ...],
) -> None:
    """A timber gallery 1.3 m deep along a lit wall from `u[0]` to `u[1]`, its floor `floor`
    metres up, where `up(u, v, z)` places a point, on struts, with a slatted balustrade and
    carpets thrown over its rail, each `(start, width, colourway)` along it."""
    m = METRE
    rail = floor + 1.0
    mid = (u[0] + u[1]) / 2
    p.hall(
        *up(mid, -0.65, floor - 0.25),
        (u[1] - u[0]) * m,
        1.3 * m,
        0.25 * m,
        WEAVE_TIMBER,
        shade(WEAVE_TIMBER, 1.25),
    )
    span = u[1] - u[0]
    for k in range(round(span / 3.5) + 1):
        uu = u[0] + 0.3 + (span - 0.6) * k / round(span / 3.5)
        _bar(
            p,
            up(uu, -0.05, floor - 1.0),
            up(uu, -1.2, floor - 0.2),
            0.14 * m,
            shade(WEAVE_TIMBER, 0.8),
        )
    for k in range(round(span * 2) + 1):
        uu = u[0] + 0.2 + (span - 0.4) * k / round(span * 2)
        _bar(p, up(uu, -1.25, floor), up(uu, -1.25, rail), 0.07 * m, shade(WEAVE_TIMBER, 0.9))
    _bar(
        p,
        up(u[0] + 0.1, -1.25, rail),
        up(u[1] - 0.1, -1.25, rail),
        0.16 * m,
        shade(WEAVE_TIMBER, 1.2),
    )
    for start, wide, k in rugs:
        _weave_hanging(
            p, *up(start, -1.3, rail), wide * m, 2.0 * m, WEAVE_RUGS[k % len(WEAVE_RUGS)]
        )


def _weave_sash(
    p: Painter,
    a: Point,
    b: Point,
    length: float,
    t: float,
    span: tuple[float, float],
    tone: float = 1.0,
) -> None:
    """A window 1.4 m wide in an indigo frame about `t` along the wall under the edge from `a`
    to `b`, which is `length` units long, from `span[0]` to `span[1]` down it, with a cream
    glazing cross."""
    m = METRE
    half = 0.7 * m / length
    _patch(
        p,
        a,
        b,
        (t - half - 0.15 * m / length, t + half + 0.15 * m / length),
        (span[0] - 0.15 * m, span[1] + 0.1 * m),
        shade(WEAVE_INDIGO, tone),
    )
    _patch(p, a, b, (t - half, t + half), span, shade(WINDOW, 1.05 * tone))
    _bar(
        p,
        _on_wall(a, b, t, span[0]),
        _on_wall(a, b, t, span[1]),
        0.08 * m,
        shade(WEAVE_CREAM, tone),
    )
    d = span[0] + (span[1] - span[0]) * 0.35
    _bar(
        p,
        _on_wall(a, b, t - half, d),
        _on_wall(a, b, t + half, d),
        0.08 * m,
        shade(WEAVE_CREAM, tone),
    )


def _weave_vent(p: Painter, top: Top, rise: float, along: float, long: float, roof: RGB) -> None:
    """A louvred vent `long` long astride a ridge at `along` its length, steam of the dye
    coppers rising from it."""
    m = METRE
    back, front = _ridge(top, rise)
    x, y = _on_wall(back, front, along, 0)
    vent = p.hall(x, y + 0.5 * m, long, 1.4 * m, 1.3 * m, (46, 38, 36), None)
    for a, b, tone in ((vent[0], vent[1], 1.0), (vent[1], vent[2], 0.78)):
        for r in range(3):
            d = (0.2 + 0.32 * r) * m
            _patch(p, a, b, (0, 1), (d, d + 0.16 * m), shade((196, 180, 160), tone))
    p.gable(vent, 0.7 * m, shade(roof, 0.9), (46, 38, 36))
    p.soft(
        [
            (x - 1.2 * m, y - 4.6 * m, x + 1.6 * m, y - 2.6 * m),
            (x - 0.2 * m, y - 6.8 * m, x + 2.8 * m, y - 4.4 * m),
        ],
        (246, 244, 240),
        0.8,
        0.4,
    )


def _weave_glazing(
    p: Painter,
    eave: tuple[Point, Point],
    end: tuple[Point, Point],
    up_slope: tuple[float, float],
    along: tuple[float, float],
    lights: int,
) -> None:
    """A strip of roof lights over a loom hall on the roof slope from the eave `eave[0]` up to
    the ridge `eave[1]` at its near end and from `end[0]` to `end[1]` at its far end, from
    `up_slope[0]` to `up_slope[1]` of the way up and `along[0]` to `along[1]` of the way along,
    in `lights` panes between iron bars."""
    m = METRE

    def at(t: float, f: float) -> Point:
        return _on_wall(_on_wall(eave[0], end[0], t, 0), _on_wall(eave[1], end[1], t, 0), f, 0)

    (f0, f1), (t0, t1) = up_slope, along
    p.polygon([at(t0, f0), at(t1, f0), at(t1, f1), at(t0, f1)], (156, 188, 204), (90, 104, 116))
    for k in range(1, lights):
        t = t0 + (t1 - t0) * k / lights
        _bar(p, at(t, f0), at(t, f1), 0.1 * m, (80, 88, 96))


def big_carpet_weaver() -> Sprite:
    """A carpet manufactory round a courtyard hung with carpets. At its back the manufactory of
    warm cream plaster, 28 by 9 m and three storeys high under a madder-red roof with a bell
    turret and two chimneys: looms showing through big indigo-framed windows below, a timber
    gallery hung with carpets along its first floor and small windows above. Along the
    courtyard's side the long loom hall, its gable to the street, its looms lit through tall
    windows. Across the courtyard three lines of carpets air in madder, indigo, saffron and cream,
    and at its corner the brick dye house steams from its louvred ridge, with vats of dye and
    skeins of wool drying before it."""
    m = METRE
    p = Painter(52, 36, (26, 22))

    def at(u: float, v: float) -> Point:
        return _iso(0, 0, (u - 18.5) * m, (v - 7.5) * m)

    def up(u: float, v: float, z: float) -> Point:
        x, y = at(u, v)
        return x, y - z * m

    _crafts_lay(p, at, [(8, -7), (39, -7), (39, 14), (8, 14)], "setts", 54)
    for (u, v, r), colour in zip(
        ((28.6, -1.2, 1.4), (31.4, -1.6, 1.6), (34.4, -1.0, 1.2), (24, 6, 1.0)),
        (WEAVE_MADDER, WEAVE_INDIGO, WEAVE_SAFFRON, WEAVE_INDIGO),
        strict=True,
    ):
        x, y = at(u, v)
        p.blob(x - r * m, y - r * m / 2, x + r * m, y + r * m / 2, shade(colour, 0.8), 90)
    p.shadow(21, 6, 3)
    wall, roof = WEAVE_PLASTER, WEAVE_ROOF
    length, depth, high, rise = 28 * m, 9 * m, 11.6 * m, 4.0 * m
    top = p.hall(*at(22, 17.5), length, depth, high, wall, None)
    left, front, right, _ = top
    _plinth(p, top, high, wall, 0.6 * m)
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        for z in (4.4, 8.2):
            _patch(
                p,
                a,
                b,
                (0, 1),
                (high - (z + 0.25) * m, high - z * m),
                shade(WEAVE_SAFFRON, 0.92 * tone),
            )
        _patch(p, a, b, (0, 1), (0, 0.35 * m), shade(wall, 0.82 * tone))
    for k in range(6):
        t = (k + 0.5) / 6
        _weave_loom(
            p, left, front, length, t, 2.8 * m, (high - 3.4 * m, high - 0.7 * m), WEAVE_RUGS[k % 4]
        )
        _weave_sash(p, left, front, length, t, (high - 7.7 * m, high - 5.2 * m))
        _weave_sash(p, left, front, length, t, (high - 11.1 * m, high - 9.1 * m))
    for t in (0.25, 0.75):
        for z0, z1 in ((3.4, 1.0), (7.6, 5.2), (11.0, 9.0)):
            _weave_sash(p, front, right, 9 * m, t, (high - z0 * m, high - z1 * m), 0.78)
    p.gable(top, rise, roof, wall)
    _tiles(p, top, rise, roof, (0.2, 0.4, 0.6, 0.8))
    _weave_chimney(p, top, rise, 0.15, 1.8 * m)
    _weave_chimney(p, top, rise, 0.85, 1.8 * m)
    back, ridge_front = _ridge(top, rise)
    _weave_belfry(p, *_on_wall(back, ridge_front, 0.5, 0), wall, roof)
    _weave_gallery(
        p,
        up,
        (9.0, 35.0),
        4.6,
        ((10.0, 2.6, 0), (14.4, 3.0, 1), (19.2, 2.6, 2), (24.0, 3.0, 3), (29.0, 2.8, 1)),
    )
    hall_wall = shade(wall, 0.96)
    loom = p.hall(*at(4, 7.5), 8 * m, 29 * m, 6 * m, hall_wall, None)
    l_left, l_front, l_right, _ = loom
    _plinth(p, loom, 6 * m, hall_wall, 0.6 * m)
    for k in range(7):
        t = (k + 0.5) / 7
        _patch(
            p,
            l_front,
            l_right,
            (t - 0.045, t + 0.045),
            (1.0 * m, 5.0 * m),
            shade(WEAVE_INDIGO, 0.78),
        )
        _patch(
            p,
            l_front,
            l_right,
            (t - 0.036, t + 0.036),
            (1.2 * m, 4.9 * m),
            shade((236, 206, 140), 0.78),
        )
        _patch(
            p,
            l_front,
            l_right,
            (t - 0.036, t + 0.036),
            (3.2 * m, 4.6 * m),
            shade(WEAVE_RUGS[k % 4][0], 0.8),
        )
        _patch(
            p,
            l_front,
            l_right,
            (t - 0.036, t + 0.036),
            (3.2 * m, 3.45 * m),
            shade(WEAVE_RUGS[k % 4][1], 0.8),
        )
        for s in (t - 0.03, t + 0.03):
            _bar(
                p,
                _on_wall(l_front, l_right, s, 1.2 * m),
                _on_wall(l_front, l_right, s, 4.9 * m),
                0.12 * m,
                shade(WEAVE_TIMBER, 0.78),
            )
    _patch(p, l_left, l_front, (0.3, 0.7), (1.6 * m, 6 * m), shade(WEAVE_INDIGO, 0.9))
    _patch(p, l_left, l_front, (0.34, 0.66), (1.8 * m, 6 * m), (60, 48, 44))
    _gable_across(p, loom, 3.4 * m, roof, hall_wall)
    near = _on_wall(l_left, l_front, 0.5, -3.4 * m)
    far = _on_wall(loom[3], l_right, 0.5, -3.4 * m)
    _weave_glazing(p, (l_front, near), (l_right, far), (0.3, 0.75), (0.04, 0.96), 9)
    _weave_line(
        p,
        at,
        (9.5, 30.5),
        9.5,
        3.0,
        ((10.2, 3.2, 0), (14.2, 3.4, 2), (18.4, 3.0, 1), (22.2, 3.6, 3), (26.6, 3.2, 2)),
    )
    _weave_line(
        p,
        at,
        (9.5, 30.5),
        5.0,
        3.0,
        ((10.0, 3.6, 1), (14.4, 3.2, 3), (18.6, 3.6, 0), (23.0, 3.0, 2), (26.8, 3.2, 1)),
    )
    _weave_line(p, at, (9.5, 22.5), 0.5, 3.0, ((10.2, 3.4, 2), (14.4, 3.0, 0), (18.2, 3.6, 3)))
    for (u, v), liquor in zip(
        ((21.6, -3.0), (24.2, -3.3), (26.8, -2.9)),
        ((150, 30, 40), (36, 44, 104), (226, 160, 40)),
        strict=True,
    ):
        _weave_vat(p, *at(u, v), liquor)
    for u in (13.0, 21.4):
        _bar(p, at(u, -5.4), up(u, -5.4, 2.6), 0.14 * m, (108, 80, 54))
    _bar(p, up(12.8, -5.4, 2.55), up(21.6, -5.4, 2.55), 0.1 * m, (130, 96, 64))
    _weave_skeins(
        p,
        up(13.2, -5.4, 2.55),
        up(21.2, -5.4, 2.55),
        16,
        1.2 * m,
        (WEAVE_MADDER, WEAVE_SAFFRON, WEAVE_INDIGO, (196, 70, 52)),
    )
    dye = p.hall(*at(35.5, -3.5), 6 * m, 5 * m, 3.8 * m, DYE_BRICK, None)
    d_left, d_front, d_right, _ = dye
    _plinth(p, dye, 3.8 * m, DYE_BRICK, 0.4 * m)
    _patch(p, d_left, d_front, (0.28, 0.72), (0.9 * m, 3.8 * m), (50, 40, 38))
    _patch(p, d_left, d_front, (0.34, 0.66), (2.9 * m, 3.8 * m), (230, 130, 50))
    _patch(p, d_front, d_right, (0.3, 0.7), (1.0 * m, 2.6 * m), shade(WINDOW, 0.8))
    p.gable(dye, 1.8 * m, (110, 104, 108), DYE_BRICK)
    _tiles(p, dye, 1.8 * m, (110, 104, 108))
    _weave_vent(p, dye, 1.8 * m, 0.5, 3.4 * m, (110, 104, 108))
    return p.sprite()


def _leather_loft_block(
    p: Painter,
    x: float,
    y: float,
    length: float,
    depth: float,
    low: float,
    lofts: int,
    rise: float,
    vents: int,
    hipped: bool = False,
) -> Top:
    """A tannery block standing on (x, y), `length` by `depth` units: a beamhouse `low` high of
    ochre-washed walls, jettied over it `lofts` storeys of louvred drying loft with hides
    glimpsed through the slats, under a steep chestnut-tiled roof `rise` high, hipped if
    `hipped`, with `vents` louvred vents on its ridge. Returns the corners of the beamhouse's
    top."""
    m = METRE
    beam = p.hall(x, y, length, depth, low, TAN_OCHRE, None)
    left, front, _, _ = beam
    _plinth(p, beam, low, TAN_OCHRE, 0.6 * m)
    _stains(p, left, front, low, (0.04, 0.2, 0.5, 0.7, 0.95), shade(TAN_OCHRE, 0.72), 1.4 * m)
    storey = 2.7 * m
    loft = p.hall(x, y - low, length + 0.8 * m, depth + 0.8 * m, storey * lofts, TAN_OAK, None)
    l_left, l_front, l_right, _ = loft
    for a, b, size, tone in ((l_left, l_front, length, 1.0), (l_front, l_right, depth, 0.78)):
        bays = max(2, round(size / (2.6 * m)))
        for k in range(lofts):
            _tan_louvres(p, a, b, bays, (0.2 * m + storey * k, storey * (k + 1) - 0.1 * m), tone)
    if hipped:
        _hip(p, loft, rise, 0.36, TAN_ROOF, (0.25, 0.5, 0.75))
    else:
        p.gable(loft, rise, TAN_ROOF, TAN_OAK)
        _tiles(p, loft, rise, TAN_ROOF, (0.2, 0.4, 0.6, 0.8))
    back, front_ridge = _ridge(loft, rise)
    for k in range(vents):
        vx, vy = _on_wall(back, front_ridge, (k + 0.5) / vents, 0)
        vent = p.hall(
            vx, vy + 0.5 * m, min(4.5 * m, length / vents * 0.6), 2 * m, 1.9 * m, (40, 32, 28), None
        )
        v_left, v_front, v_right, _ = vent
        for a, b, tone in ((v_left, v_front, 1.0), (v_front, v_right, 0.78)):
            for r in range(4):
                d = (0.25 + 0.3 * r) * m
                _patch(p, a, b, (0, 1), (d, d + 0.17 * m), shade(TAN_SLAT, tone * 1.1))
        p.gable(vent, 1.0 * m, shade(TAN_ROOF, 0.9), (40, 32, 28))
    return beam


def _leather_doors(
    p: Painter,
    a: Point,
    b: Point,
    length: float,
    spots: tuple[float, ...],
    low: float,
    windows: tuple[float, ...],
) -> None:
    """Arched beamhouse doors at `spots` and barred windows at `windows` along the wall under the
    edge from `a` to `b`, which is `length` units long, its foot `low` down it."""
    m = METRE
    for t in spots:
        p.polygon(_round_head(a, b, length, t, 3 * m, low - 3.5 * m, low), shade(TAN_OCHRE, 0.78))
        p.polygon(_round_head(a, b, length, t, 2.6 * m, low - 3.3 * m, low), (52, 40, 34))
        _patch(
            p,
            a,
            b,
            (t - 1.3 * m / length, t - 0.02 * m / length),
            (low - 2.3 * m, low),
            (110, 74, 48),
        )
    for t in windows:
        _patch(
            p,
            a,
            b,
            (t - 0.6 * m / length, t + 0.6 * m / length),
            (low - 3.2 * m, low - 1.6 * m),
            (52, 44, 40),
        )
        for s in (t - 0.25 * m / length, t + 0.25 * m / length):
            _bar(
                p,
                _on_wall(a, b, s, low - 3.2 * m),
                _on_wall(a, b, s, low - 1.6 * m),
                0.07 * m,
                (40, 34, 32),
            )


def _leather_gin(p: Painter, x: float, y: float) -> None:
    """A horse-gin bark mill standing on (x, y): a round house 6 m across of ochre-washed walls
    under a conical tiled roof with a little louvred cap, a dark door, and outside it a sweep
    turning its shaft with a horse walking round at its end, bark heaped by its door."""
    m = METRE
    r = 3.0 * m
    _turned(p, x, y, [(0, r), (3.0 * m, r)], TAN_OCHRE)
    _turned(
        p,
        x,
        y - 3.0 * m,
        [(0, r * 1.18), (0.2 * m, r * 1.18), (3.6 * m, 0.45 * m), (3.6 * m, 0)],
        TAN_ROOF,
    )
    _turned(
        p, x, y - 6.4 * m, [(0, 0.5 * m), (0.8 * m, 0.5 * m)], (40, 32, 28), shade(TAN_ROOF, 0.9)
    )
    p.polygon([(x - 0.7 * m, y - 7.2 * m), (x + 0.7 * m, y - 7.2 * m), (x, y - 8.0 * m)], TAN_ROOF)
    p.polygon(
        [
            (x - 2.2 * m, y + 0.6 * m),
            (x - 1.0 * m, y + 1.2 * m),
            (x - 1.0 * m, y - 1.3 * m),
            (x - 2.2 * m, y - 1.9 * m),
        ],
        (52, 40, 34),
    )
    hx, hy = _iso(x, y, 1.0 * m, -4.6 * m)
    _bar(p, (x + 0.6 * r, y - 1.2 * m), (hx, hy - 1.4 * m), 0.18 * m, shade(TAN_OAK, 1.2))
    _saddle_horse(p, hx - 0.4 * m, hy, (96, 70, 52), -1, None)


def big_tannery() -> Sprite:
    """A tanyard of two drying-loft blocks. The long tannery, 22 by 10 m, has a beamhouse of
    ochre-washed walls under two floors of louvred oak drying lofts with hides hanging behind the
    slats; beside it a taller block of three loft floors. Before them long rows of tanning pits
    kerbed in oak, bark liquor from pale to near black and the first ones milky with lime, a cart
    of raw hides at the beamhouse door, hides stretched to dry in a row of oak frames, and a
    round horse-gin bark mill under a conical roof grinding oak bark from the heaps beside it."""
    m = METRE
    p = Painter(58, 40, (29, 25))

    def at(u: float, v: float) -> Point:
        return _iso(0, 0, (u - 22) * m, (v - 2) * m)

    _crafts_lay(p, at, [(-1, -11), (37, -11), (37, 7), (-1, 7)], "mud", 56)
    lx, ly = at(2.0, -4.0)
    p.soft([(lx - 4 * m, ly - 2 * m, lx + 4 * m, ly + 2 * m)], TAN_LIME, 0.35, 0.6)
    p.shadow(20, 6, 3)
    _tan_bark(p, *at(41, 17), 3.0 * m, 3.0 * m)
    b1 = _leather_loft_block(p, *at(11, 12), 22 * m, 10 * m, 4.2 * m, 2, 4.2 * m, 2)
    _leather_doors(p, b1[0], b1[1], 22 * m, (0.12, 0.6), 4.2 * m, (0.28, 0.4, 0.76, 0.88))
    _patch(p, b1[1], b1[2], (0.35, 0.65), (1.0 * m, 4.2 * m), (52, 40, 34))
    b2 = _leather_loft_block(p, *at(29.5, 14), 11 * m, 8 * m, 4.0 * m, 3, 3.6 * m, 1)
    _leather_doors(p, b2[0], b2[1], 11 * m, (0.3,), 4.0 * m, (0.7,))
    _tan_bark(p, *at(41, 9.5), 2.4 * m, 2.2 * m)
    _leather_gin(p, *at(41, 4))
    _tan_bark(p, *at(45.5, 2.5), 2.2 * m, 2.0 * m)
    _tan_cart(p, *at(3.6, 5.2))
    for k in range(3):
        for j in range(8):
            u0 = 1.0 + 3.1 * j
            liquor = TAN_LIME if j == 0 else TAN_LIQUORS[(j + k) % 3]
            v0 = 2.6 - 2.7 * k
            _tan_pit(p, at, (u0, u0 + 2.3), (v0, v0 + 1.7), liquor)
    for k in range(6):
        u, v = 27.0 + 1.6 * k, -9.4 + 2.6 * k
        _tan_frame(p, *at(u, v), 3.4 * m, 3.6 * m, TAN_HIDES[k % 3])
    return p.sprite()


def _leather_wheel(p: Painter, x: float, y: float, r: float) -> None:
    """An undershot waterwheel `r` units across its middle turning on an axle at (x, y), seen
    edge on along the shaded walls: an oak rim and spokes, paddles round it and white water
    breaking under it."""
    m = METRE

    def rim(a: float, k: float = 1.0) -> Point:
        return x + math.cos(a) * r * k, y - math.cos(a) * r * k / 2 - math.sin(a) * r * k

    oak = shade(TAN_OAK, 1.15)
    turns = [2 * math.pi * k / 16 for k in range(17)]
    for a0, a1 in pairwise(turns):
        _bar(p, rim(a0), rim(a1), 0.28 * m, oak)
    for k in range(8):
        a = 2 * math.pi * k / 8
        _bar(p, (x, y), rim(a, 0.95), 0.14 * m, shade(oak, 0.85))
    for k in range(16):
        a = 2 * math.pi * k / 16 + 0.1
        _bar(p, rim(a, 0.92), rim(a, 1.12), 0.3 * m, shade(oak, 0.7))
    p.blob(x - 0.3 * m, y - 0.3 * m, x + 0.3 * m, y + 0.3 * m, (50, 46, 44))
    wx, wy = rim(-math.pi / 2)
    p.soft([(wx - 1.6 * m, wy - 0.6 * m, wx + 1.6 * m, wy + 0.6 * m)], (236, 244, 248), 0.8, 0.3)


def _leather_front(
    p: Painter,
    top: Top,
    length: float,
    depth: float,
    high: float,
    floors: int,
    bays: int,
    sides: int,
) -> None:
    """The walls of a brick shoe works `high` units up with `floors` floors: a plinth, cream
    bands at every floor, pilasters between `bays` bays along its lit wall and `sides` along its
    shaded one, and in each bay a tall window of small panes with stitching benches lit behind
    it."""
    m = METRE
    left, front, right, _ = top
    wall = SHOE_BRICK
    _plinth(p, top, high, wall, 0.6 * m)
    storey = (high - 0.6 * m) / floors
    for a, b, count, tone in ((left, front, bays, 0.88), (front, right, sides, 0.7)):
        for k in range(count + 1):
            t = k / count
            _bar(p, _on_wall(a, b, t, 0.6 * m), _on_wall(a, b, t, high), 0.5 * m, shade(wall, tone))
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.6 * m), shade(SHOE_TRIM, tone))
        for f in range(1, floors):
            d = 0.6 * m + storey * f
            _patch(p, a, b, (0, 1), (d - 0.12 * m, d + 0.12 * m), shade(SHOE_TRIM, tone))
    for a, b, size, count, tone in (
        (left, front, length, bays, 1.0),
        (front, right, depth, sides, 0.78),
    ):
        for k in range(count):
            t = (k + 0.5) / count
            for f in range(floors):
                head = 0.6 * m + storey * f + 0.9 * m
                _shoe_window(
                    p,
                    a,
                    b,
                    size,
                    t,
                    min(1.8 * m, size / count * 0.55),
                    (head, head + storey - 1.7 * m),
                    tone,
                )


def _leather_van(p: Painter, x: float, y: float, body: RGB) -> None:
    """A closed delivery van of the shoe works standing at (x, y), side on and heading left, a
    horse in harness before it, its box body painted `body` with a gilt band along it, on big
    spoked wheels; drawn twice its size like its horse (BEAST)."""
    m = BEAST

    def at(s: float, h: float) -> Point:
        return x + s * m, y - h * m

    p.blob(x - 2.6 * m, y - 0.25 * m, x + 1.6 * m, y + 0.35 * m, (50, 48, 44), 120)
    p.polygon([at(-1.0, 0.75), at(-1.0, 2.2), at(1.2, 2.2), at(1.2, 0.75)], body, shade(body, 0.6))
    p.polygon([at(-1.05, 2.2), at(1.25, 2.2), at(1.2, 2.32), at(-1.0, 2.32)], shade(body, 0.7))
    p.polygon([at(-0.9, 1.75), at(1.1, 1.75), at(1.1, 1.62), at(-0.9, 1.62)], GILT)
    for s in (-0.3, 0.4):
        _bar(p, at(s, 0.8), at(s, 1.55), 0.03 * m, shade(body, 0.7))
    p.polygon([at(-1.0, 1.4), at(-1.4, 1.35), at(-1.45, 1.9), at(-1.0, 1.95)], shade(body, 0.8))
    _spoked_wheel(p, *at(-0.6, 0.45), 0.45 * m)
    _spoked_wheel(p, *at(0.75, 0.55), 0.55 * m)
    _bar(p, at(-1.0, 0.8), at(-1.7, 1.05), 0.06 * m, (40, 36, 34))
    _saddle_horse(p, *at(-2.8, 0), SADDLER_BAY, -1, None, m)


def big_shoe_factory() -> Sprite:
    """A boot and shoe works. Its long works of warm brick, 38 by 12 m and four storeys high,
    has rows of tall windows of small panes between pilasters and cream bands, stitching benches
    lit behind them, and a slate roof with a strip of glazing; at its corner rises a tower of
    eight storeys with cream quoins and a balustrade, and on it stands a great gilt boot. Behind its far
    end a square stack smokes. Beside it the leather store of three storeys, its loading doors
    stacked under a hoist over a cart of hides from the tannery, and along the works' front the
    dispatch dock stacked with crates and cartons of shoes, a van of the works backed up to it."""
    m = METRE
    p = Painter(56, 50, (28, 34))

    def at(u: float, v: float) -> Point:
        return _iso(0, 0, (u - 19.5) * m, (v - 6) * m)

    def up(u: float, v: float, z: float) -> Point:
        x, y = at(u, v)
        return x, y - z * m

    wall = SHOE_BRICK
    _crafts_lay(p, at, [(-12, -4.5), (42, -4.5), (42, 3), (-12, 3)], "setts", 59, 2)
    p.shadow(22, 7, 3)
    _shoe_stack(p, *at(37, 19), 42 * m)
    store = p.hall(*at(-8, 9), 12 * m, 10 * m, 11.5 * m, shade(wall, 0.94), None)
    s_left, s_front, s_right, _ = store
    _plinth(p, store, 11.5 * m, wall, 0.5 * m)
    for a, b, tone in ((s_left, s_front, 0.94), (s_front, s_right, 0.74)):
        for d in (4.0, 7.7):
            _patch(p, a, b, (0, 1), (d * m, (d + 0.25) * m), shade(SHOE_TRIM, tone))
    for d0, d1 in ((8.3, 11.5), (4.6, 7.5), (0.8, 3.7)):
        _patch(p, s_left, s_front, (0.4, 0.6), ((d0 - 0.2) * m, d1 * m), SHOE_TRIM)
        _patch(p, s_left, s_front, (0.42, 0.58), (d0 * m, d1 * m), shade(SHOE_LEATHER, 0.8))
        _bar(
            p,
            _on_wall(s_left, s_front, 0.5, d0 * m),
            _on_wall(s_left, s_front, 0.5, d1 * m),
            0.08 * m,
            shade(SHOE_LEATHER, 0.5),
        )
    for t in (0.15, 0.85):
        for h0 in (1.4, 5.1, 8.8):
            _shoe_window(p, s_left, s_front, 12 * m, t, 1.2 * m, (h0 * m, (h0 + 2.0) * m), 0.94)
    for t in (0.25, 0.75):
        for h0 in (1.4, 5.1, 8.8):
            _shoe_window(p, s_front, s_right, 10 * m, t, 1.2 * m, (h0 * m, (h0 + 2.0) * m), 0.74)
    _gable_across(p, store, 3.4 * m, SHOE_SLATE, shade(wall, 0.94))
    hx, hy = _on_wall(s_left, s_front, 0.5, -2.6 * m)
    _patch(p, s_left, s_front, (0.43, 0.57), (-2.1 * m, 0), shade(SHOE_LEATHER, 0.7))
    beam_end = _iso(hx, hy, 0, -1.8 * m)
    _bar(p, (hx, hy), beam_end, 0.3 * m, (62, 52, 48))
    _bar(p, beam_end, (beam_end[0], beam_end[1] + 4.6 * m), 0.05 * m, (40, 36, 34))
    p.blob(
        beam_end[0] - 0.7 * m,
        beam_end[1] + 4.5 * m,
        beam_end[0] + 0.7 * m,
        beam_end[1] + 5.7 * m,
        (156, 96, 60),
    )
    _tan_cart(p, *at(-7.5, 2.6))
    length, depth, high, rise = 38 * m, 12 * m, 17.4 * m, 3.2 * m
    top = p.hall(*at(19, 12), length, depth, high, wall, None)
    _leather_front(p, top, length, depth, high, 4, 12, 4)
    p.gable(top, rise, SHOE_SLATE, wall)
    _tiles(p, top, rise, SHOE_SLATE, (0.3, 0.6))
    glazing = [
        _on_roof(top, rise, 0.04, 0.62),
        _on_roof(top, rise, 0.96, 0.62),
        _on_roof(top, rise, 0.96, 0.88),
        _on_roof(top, rise, 0.04, 0.88),
    ]
    p.polygon(glazing, (150, 186, 206), (90, 110, 126))
    for k in range(1, 24):
        _bar(
            p,
            _on_roof(top, rise, 0.04 + 0.92 * k / 24, 0.62),
            _on_roof(top, rise, 0.04 + 0.92 * k / 24, 0.88),
            0.07 * m,
            (96, 116, 132),
        )
    tower_h = 31 * m
    tower = p.hall(*at(37.5, 5.5), 7 * m, 7 * m, tower_h, wall, None)
    t_left, t_front, t_right, _ = tower
    _plinth(p, tower, tower_h, wall, 0.6 * m)
    for a, b, tone in ((t_left, t_front, 1.0), (t_front, t_right, 0.78)):
        for t in (0.03, 0.97):
            _bar(
                p,
                _on_wall(a, b, t, 0),
                _on_wall(a, b, t, tower_h),
                0.45 * m,
                shade(SHOE_TRIM, tone),
            )
        for f in range(7):
            head = 1.4 * m + f * 3.9 * m
            _shoe_window(p, a, b, 7 * m, 0.5, 1.6 * m, (head, head + 2.4 * m), tone)
        _patch(p, a, b, (0, 1), (0, 0.7 * m), shade(SHOE_TRIM, tone))
        _patch(p, a, b, (0, 1), (-1.1 * m, 0), shade(SHOE_TRIM, tone * 0.94))
        for k in range(14):
            s = (k + 0.5) / 14
            _bar(
                p,
                _on_wall(a, b, s, -1.0 * m),
                _on_wall(a, b, s, -0.2 * m),
                0.12 * m,
                shade(SHOE_TRIM, tone * 0.8),
            )
    p.polygon(
        _round_head(t_left, t_front, 7 * m, 0.5, 3.4 * m, tower_h - 4.4 * m, tower_h), SHOE_TRIM
    )
    p.polygon(
        _round_head(t_left, t_front, 7 * m, 0.5, 2.8 * m, tower_h - 4.1 * m, tower_h), OXBLOOD
    )
    _bar(
        p,
        _on_wall(t_left, t_front, 0.5, tower_h - 2.8 * m),
        _on_wall(t_left, t_front, 0.5, tower_h),
        0.08 * m,
        shade(OXBLOOD, 0.6),
    )
    cx = (t_left[0] + t_right[0]) / 2
    cy = (t_left[1] + t_right[1]) / 2
    p.hall(cx, cy - 1.1 * m + 1.2 * m, 3.0 * m, 3.0 * m, 1.2 * m, SHOE_TRIM, shade(SHOE_TRIM, 1.05))
    _shoe_boot(p, cx, cy - 1.1 * m, 6.4 * m)
    deck = p.hall(*at(17, 3.4), 26 * m, 2.8 * m, 1.2 * m, shade(wall, 0.9), (150, 120, 88))
    for k in range(1, 14):
        _bar(
            p,
            _on_wall(deck[0], deck[1], k / 14, 0),
            _on_wall(deck[3], deck[2], k / 14, 0),
            0.04 * m,
            (120, 94, 68),
        )
    _crates(p, *up(5.0, 3.2, 1.2), (3, 2))
    _shoe_cartons(p, *up(10.6, 3.0, 1.2), 3, 3, 4)
    _shoe_cartons(p, *up(13.4, 3.4, 1.2), 2, 3, 3)
    _crates(p, *up(23.0, 3.2, 1.2), (2, 1))
    _shoe_cartons(p, *up(27.4, 3.0, 1.2), 3, 3, 5)
    _leather_van(p, *at(19.5, -2.6), OXBLOOD)
    return p.sprite()


SHOE_CONCRETE: RGB = (214, 208, 196)
SHOE_STEEL: RGB = (66, 74, 86)


def _leather_grid(
    p: Painter, x: float, y: float, length: float, depth: float, floors: int, storey: float
) -> Top:
    """A modern shoe works standing on (x, y), `length` by `depth` units and `floors` storeys
    `storey` units high: a frame of pale concrete on a grid of 6 m bays, red brick under the
    sills and wide steel windows of many panes filling the rest, the benches lit behind them,
    and a flat roof behind a concrete parapet with roof lights. Returns the corners of its
    top."""
    m = METRE
    high = floors * storey + 0.8 * m
    top = p.hall(x, y, length, depth, high, SHOE_BRICK, (92, 88, 90))
    left, front, right, back = top
    for a, b, size, tone in ((left, front, length, 1.0), (front, right, depth, 0.78)):
        bays = max(1, round(size / (6.15 * m)))
        for f in range(floors):
            d0 = 0.8 * m + storey * f
            _patch(p, a, b, (0, 1), (d0 - 0.45 * m, d0), shade(SHOE_CONCRETE, tone))
            glass = (d0 + 0.2 * m, d0 + storey - 1.0 * m)
            _patch(p, a, b, (0, 1), glass, shade((150, 170, 184), tone))
            _patch(
                p,
                a,
                b,
                (0, 1),
                (glass[0] + (glass[1] - glass[0]) * 0.45, glass[1]),
                shade(SHOE_LAMPLIT, tone * 0.95),
            )
            _patch(p, a, b, (0, 1), (glass[1] - 0.35 * m, glass[1]), shade((92, 60, 42), tone))
            panes = bays * 6
            for k in range(1, panes):
                _bar(
                    p,
                    _on_wall(a, b, k / panes, glass[0]),
                    _on_wall(a, b, k / panes, glass[1]),
                    0.06 * m,
                    shade(SHOE_STEEL, tone),
                )
            for d in (glass[0] + (glass[1] - glass[0]) * 0.4,):
                _bar(
                    p, _on_wall(a, b, 0, d), _on_wall(a, b, 1, d), 0.06 * m, shade(SHOE_STEEL, tone)
                )
        _patch(p, a, b, (0, 1), (high - 0.8 * m, high), shade(SHOE_CONCRETE, tone * 0.92))
        for k in range(bays + 1):
            t = k / bays
            _bar(
                p,
                _on_wall(a, b, t, 0),
                _on_wall(a, b, t, high),
                0.5 * m,
                shade(SHOE_CONCRETE, tone),
            )
    rim = [(px, py) for px, py in (left, front, right, back)]
    p.polygon(rim, (92, 88, 90), shade(SHOE_CONCRETE, 0.8))
    _bar(p, left, front, 0.25 * m, SHOE_CONCRETE)
    _bar(p, front, right, 0.25 * m, shade(SHOE_CONCRETE, 0.9))
    for k in range(3):
        cx, cy = _on_wall(
            _on_wall(left, back, 0.5, 0), _on_wall(front, right, 0.5, 0), (k + 0.5) / 3, 0
        )
        p.hall(cx, cy, length / 5, 2.0 * m, 0.8 * m, shade(SHOE_CONCRETE, 0.9), (150, 186, 206))
    return top


def _leather_wagon(p: Painter, x: float, y: float, colour: RGB) -> None:
    """A covered goods wagon 9 m long standing on rails at (x, y) along the lit walls, its
    planked body painted `colour` with a sliding door, a curved grey roof and dark buffers and
    wheels."""
    m = METRE
    left, front, right, back = p.hall(x, y - 1.0 * m, 9 * m, 2.8 * m, 2.8 * m, colour, None)
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        for k in range(1, 12):
            _bar(
                p,
                _on_wall(a, b, k / 12, 0.1 * m),
                _on_wall(a, b, k / 12, 2.7 * m),
                0.04 * m,
                shade(colour, 0.8 * tone),
            )
    _patch(p, left, front, (0.38, 0.62), (0.2 * m, 2.6 * m), shade(colour, 0.85))
    _bar(
        p,
        _on_wall(left, front, 0.5, 0.2 * m),
        _on_wall(left, front, 0.5, 2.6 * m),
        0.06 * m,
        shade(colour, 0.6),
    )
    _patch(p, left, front, (0.42, 0.58), (1.0 * m, 1.5 * m), GILT)
    roof = shade((150, 150, 150), 0.9)
    p.polygon([left, front, right, back], roof, shade(roof, 0.7))
    _bar(
        p,
        _on_wall(left, back, 0.5, -0.25 * m),
        _on_wall(front, right, 0.5, -0.25 * m),
        0.6 * m,
        shade(roof, 1.1),
    )
    for t in (0.18, 0.82):
        wx, wy = _on_wall(left, front, t, 3.25 * m)
        p.ellipse(wx - 0.5 * m, wy - 0.5 * m, wx + 0.5 * m, wy + 0.5 * m, (40, 38, 38))
    for t, dy in ((0, 1.9), (1, 1.9)):
        bx, by = _on_wall(left, front, t, dy * m)
        p.blob(bx - 0.25 * m, by - 0.25 * m, bx + 0.25 * m, by + 0.25 * m, (40, 38, 38))


def _leather_rails(
    p: Painter, at: Callable[[float, float], Point], u: tuple[float, float], v: float
) -> None:
    """A siding of standard gauge along the lit walls from `u[0]` to `u[1]` at `v`, where `at`
    places a spot on the ground: timber sleepers on ballast under two steel rails."""
    m = METRE
    grounds.lay(
        p,
        [at(u[0], v - 1.6), at(u[1], v - 1.6), at(u[1], v + 1.6), at(u[0], v + 1.6)],
        "gravel",
        fray=0.3,
        seed=61,
    )
    for k in range(int((u[1] - u[0]) / 0.7)):
        uu = u[0] + 0.35 + 0.7 * k
        _bar(p, at(uu, v - 1.25), at(uu, v + 1.25), 0.22 * m, (104, 82, 62))
    for side in (-0.72, 0.72):
        _bar(p, at(u[0], v + side), at(u[1], v + side), 0.1 * m, (70, 70, 76))


def big_saddler() -> Sprite:
    """A whole saddlery round a cobbled stable yard. At its back a saddle-tan stucco house of
    two storeys and an attic, 22 by 10 m, under a tiled roof between brick gable stacks: an
    oxblood shopfront with brass rails and lamplit windows of saddles at one end, big windows
    over the benches of the stitching and cutting rooms along the rest, and a black horse collar
    with brass hames hung over the yard on an iron bracket. Along the yard's side a brick stable
    block under slate with a louvred ventilator on its ridge, horses looking out over its
    oxblood half doors, and at its end the harness room, its gable to the street, with bridles
    and collars hung on pegs under a little pent roof. In the yard a bay is being saddled at a
    post, saddles stand on trestles, a stone trough and pump, and sides of leather are stacked
    at the workshop door."""
    m = METRE
    p = Painter(54, 32, (27, 21))

    def at(u: float, v: float) -> Point:
        return _iso(0, 0, (u - 17) * m, (v - 4.5) * m)

    def up(u: float, v: float, z: float) -> Point:
        x, y = at(u, v)
        return x, y - z * m

    _crafts_lay(p, at, [(8, -7.5), (31, -7.5), (31, 11), (8, 11)], "setts", 73, 2)
    p.shadow(19, 6, 3)
    wall, high, rise = SADDLER_STUCCO, 8.4 * m, 4.4 * m
    _saddle_stack(p, *up(8.6, 15, 8.4 + 2.6), 1.4 * m, 4.4 * m, SADDLER_BRICK)
    top = p.hall(*at(19.5, 15), 23 * m, 10 * m, high, wall, None)
    left, front, right, _ = top
    length = 23 * m
    _plinth(p, top, high, wall, 0.6 * m)
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.35 * m), shade(SADDLER_STONE, tone))
        _patch(p, a, b, (0, 1), (high - 4.3 * m, high - 4.05 * m), shade(SADDLER_STONE, tone))
    for k, u in enumerate((2.0, 5.6, 9.2)):
        _saddle_bench_window(
            p,
            left,
            front,
            length,
            u / 23,
            2.6 * m,
            (high - 3.4 * m, high - 0.8 * m),
            (SADDLE, SADDLE_TAN)[k % 2],
        )
        _saddle_bench_window(
            p,
            left,
            front,
            length,
            u / 23,
            2.6 * m,
            (0.9 * m, high - 5.0 * m),
            (SADDLE_TAN, SADDLE)[k % 2],
        )
    t0, t1 = 12.2 / 23, 22.4 / 23
    _patch(p, left, front, (t0, t1), (high - 4.0 * m, high), OXBLOOD)
    _patch(p, left, front, (t0, t1), (high - 4.0 * m, high - 3.3 * m), shade(OXBLOOD, 1.15))
    for k in range(12):
        t = t0 + 0.02 + 0.033 * k
        _patch(p, left, front, (t, t + 0.018), (high - 3.8 * m, high - 3.5 * m), BUCKLE)
    _bar(
        p,
        _on_wall(left, front, t0, high - 4.0 * m),
        _on_wall(left, front, t1, high - 4.0 * m),
        0.1 * m,
        BUCKLE,
    )
    _saddle_display(
        p, left, front, length, (t0 + 0.02, t0 + 0.17), (high - 3.1 * m, high - 0.75 * m), 0
    )
    _saddle_display(
        p, left, front, length, (t1 - 0.17, t1 - 0.02), (high - 3.1 * m, high - 0.75 * m), 1
    )
    tm = (t0 + t1) / 2
    _patch(p, left, front, (tm - 0.04, tm + 0.04), (high - 3.1 * m, high), shade(OXBLOOD, 0.8))
    _patch(
        p, left, front, (tm - 0.03, tm + 0.03), (high - 2.9 * m, high - 1.7 * m), SADDLER_LAMPLIT
    )
    for u in (13.4, 16.0, 19.8, 22.0):
        _saddle_sash(p, left, front, length, u / 23, (0.8 * m, 3.4 * m), 1.0)
    for t in (0.3, 0.7):
        _saddle_sash(p, front, right, 10 * m, t, (0.8 * m, 3.4 * m), 0.78)
        _saddle_sash(p, front, right, 10 * m, t, (high - 3.2 * m, high - 0.9 * m), 0.78)
    p.gable(top, rise, SADDLER_TILE, wall)
    _tiles(p, top, rise, SADDLER_TILE, (0.2, 0.4, 0.6, 0.8))
    for along in (0.22, 0.5, 0.78):
        dx, dy = _on_roof(top, rise, along, 0.35)
        dormer = p.hall(dx, dy + 0.4 * m, 1.8 * m, 1.6 * m, 1.6 * m, wall, None)
        _patch(p, dormer[0], dormer[1], (0.22, 0.78), (0.3 * m, 1.4 * m), shade(WINDOW, 1.05))
        _gable_across(p, dormer, 0.9 * m, SADDLER_TILE, wall)
    _saddle_stack(p, *up(30.6, 15, 8.4 + 2.2), 1.4 * m, 4.4 * m, SADDLER_BRICK)
    bx, by = _on_wall(left, front, 11.3 / 23, 1.0 * m)
    tip = _iso(bx, by, 0, -1.8 * m)
    _bar(p, (bx, by), tip, 0.12 * m, SADDLER_IRON)
    _bar(p, (bx, by + 0.6 * m), _iso(bx, by, 0, -0.9 * m), 0.08 * m, SADDLER_IRON)
    _saddle_collar(p, tip[0], tip[1] + 0.1 * m, wall, 2.0)
    stable_wall = SADDLER_BRICK
    stable = p.hall(*at(4, 2), 8 * m, 18 * m, 4.6 * m, stable_wall, None)
    st_left, st_front, st_right, _ = stable
    _plinth(p, stable, 4.6 * m, stable_wall, 0.5 * m)
    for a, b, tone in ((st_left, st_front, 1.0), (st_front, st_right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.3 * m), shade(SADDLER_STONE, tone))
    for t, coat in (
        (0.38, (70, 46, 34)),
        (0.56, None),
        (0.74, (196, 168, 126)),
        (0.92, (40, 34, 32)),
    ):
        _saddle_stable_door(p, st_front, st_right, 18 * m, t, 4.6 * m, coat, 0.78)
    _patch(p, st_front, st_right, (0.06, 0.16), (1.6 * m, 4.6 * m), (34, 28, 26))
    _saddle_bridles(p, st_front, st_right, (0.17, 0.25), 1.2 * m, 3)
    for t in (0.275, 0.315):
        _saddle_collar(
            p, *_on_wall(st_front, st_right, t, 1.1 * m), shade(SADDLER_BRICK, 0.78), 1.3
        )
    eave = [_on_wall(st_front, st_right, t, 0.7 * m) for t in (0.16, 0.34)]
    p.polygon(
        [eave[0], eave[1], _iso(*eave[1], 1.0 * m, 0), _iso(*eave[0], 1.0 * m, 0)],
        shade(SADDLER_SLATE, 1.1),
        shade(SADDLER_SLATE, 0.6),
    )
    for e in eave:
        _bar(
            p,
            (e[0] + 1.0 * m, e[1] + 0.5 * m),
            (e[0] + 1.0 * m, e[1] + 3.9 * m),
            0.1 * m,
            SADDLER_SIGN,
        )
    _saddle_sash(p, st_left, st_front, 8 * m, 0.5, (1.0 * m, 3.0 * m), 1.0)
    _gable_across(p, stable, 3.4 * m, SADDLER_SLATE, stable_wall)
    _patch(p, st_left, st_front, (0.4, 0.6), (-2.0 * m, -0.4 * m), shade(OXBLOOD, 0.9))
    cx, cy = _on_wall(
        _on_wall(st_left, st_front, 0.5, -3.4 * m),
        _on_wall(stable[3], st_right, 0.5, -3.4 * m),
        0.55,
        0,
    )
    _saddle_cupola(p, cx, cy, SADDLER_STONE, SADDLER_SLATE)
    hx, hy = at(14.5, 3.0)
    _bar(p, at(12.2, 3.6), up(12.2, 3.6, 1.6), 0.16 * m, SADDLER_SIGN)
    _saddle_horse(p, hx, hy, SADDLER_BAY, -1, None)
    _saddle_trestle(p, *at(16.8, 1.0), SADDLE)
    _saddle_trestle(p, *at(25.2, 5.4), SADDLE_TAN)
    _saddle_trestle(p, *at(27.6, 4.2), SADDLE)
    _saddle_trough(p, *at(24.5, -3.2))
    for k, leather in enumerate((SADDLE_TAN, SADDLE, shade(SADDLE, 0.8))):
        p.hall(*up(10.2, 8.4, 0.25 * k), 2.2 * m, 1.4 * m, 0.25 * m, leather, shade(leather, 1.15))
    for u0, u1 in ((8.2, 17.6), (20.4, 30.8)):
        coping = p.hall(
            *up((u0 + u1) / 2, -7.6, 0),
            (u1 - u0) * m,
            0.45 * m,
            1.2 * m,
            SADDLER_BRICK,
            SADDLER_STONE,
        )
        _patch(p, coping[0], coping[1], (0, 1), (0, 0.15 * m), SADDLER_STONE)
    for u in (17.6, 20.4):
        p.hall(*at(u, -7.6), 0.8 * m, 0.8 * m, 2.4 * m, SADDLER_STONE, shade(SADDLER_STONE, 1.05))
        bx, by = up(u, -7.6, 2.4)
        p.blob(
            bx - 0.32 * m, by - 0.6 * m, bx + 0.32 * m, by + 0.02 * m, shade(SADDLER_STONE, 1.04)
        )
        p.blob(
            bx - 0.18 * m, by - 0.52 * m, bx + 0.02 * m, by - 0.3 * m, shade(SADDLER_STONE, 1.12)
        )
    return p.sprite()
