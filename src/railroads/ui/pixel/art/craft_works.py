"""The shoe factory and the big shoe factory, carpet weaver, saddler and tannery, each taking half its cell and laid out in metres
round its anchor so it can lie on either half or stand turned
(railroads.ui.pixel.art.half_works): a carpet house of cream plaster and madder over a courtyard
of carpets airing, a saddlery round its stable yard and trying ring, and a tanyard of louvred
drying lofts over rows of tan pits."""

import random

from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    SADDLE,
    SADDLER_BAY,
    SADDLER_LACQUER,
    SADDLER_SIGN,
    WEAVE_RUGS,
    _saddle_carriage,
    _saddle_horse,
    _saddle_trough,
    _weave_skeins,
    _weave_vat,
)
from railroads.ui.pixel.art.grand_crafts import (
    _leather_doors,
    _leather_front,
    _leather_gin,
    _leather_loft_block,
    _weave_line,
)
from railroads.ui.pixel.art.half_works import in_depth, lay_yard, site
from railroads.ui.pixel.art.industry import (
    GILT,
    OXBLOOD,
    SHOE_BRICK,
    SHOE_LEATHER,
    SHOE_SLATE,
    SHOE_TRIM,
    TAN_HIDES,
    TAN_LIME,
    TAN_LIQUORS,
    _crates,
    _on_roof,
    _roof_rows,
    _round_head,
    _shoe_boot,
    _shoe_cartons,
    _shoe_stack,
    _shoe_window,
    _stains,
    _tan_bark,
    _tan_cart,
    _tan_frame,
    _tan_pit,
)
from railroads.ui.pixel.art.mega_carpet_saddle import (
    _carpet_bale,
    _carpet_beating,
    _carpet_dye_works,
    _carpet_pavilion,
    _carpet_shed,
    _carpet_wing,
    _cs_person,
    _saddle_rack,
    _saddle_ring,
    _saddle_stables,
    _saddle_workshop,
)
from railroads.ui.pixel.art.mega_fire import _mfire_dray
from railroads.ui.pixel.art.painter import WINDOW, Point, Sprite, shade
from railroads.ui.pixel.art.parts import (
    METRE,
    _bar,
    _gable_across,
    _iso,
    _on_wall,
    _patch,
    _plinth,
    _tiles,
)

M = METRE


def big_carpet_weaver() -> Sprite:
    """A carpet manufactory round a courtyard hung with carpets. At its back the carpet house of
    cream plaster between madder pilasters under hipped madder roofs, a taller middle pavilion
    under its bell turret, indigo-framed windows and carpets thrown over its first-floor
    balconies. Down the left a power-loom weaving shed of madder brick, its looms at work behind
    the big windows. Across the courtyard two lines of carpets air in madder, indigo, saffron
    and cream, two women beat another, and at its corner the brick dye works breathes steam from
    its louvred ridge over vats of dye and skeins of wool drying."""
    p, f = site(62, 26)
    lay_yard(p, f, [(-14, -12), (12, -12), (12, 3.5), (-14, 3.5)], "setts", 61)
    lay_yard(p, f, [(11, -11), (20, -11), (20, 3), (11, 3)], "setts", 62)

    def skeins() -> None:
        for u in (-7.6, -0.4):
            _bar(p, f.at(u, -8.2), f.at(u, -8.2, 2.6), 0.14 * M, (108, 80, 54))
        _weave_skeins(
            p,
            f.at(-7.4, -8.2, 2.55),
            f.at(-0.6, -8.2, 2.55),
            12,
            1.2 * M,
            (WEAVE_RUGS[0][0], WEAVE_RUGS[1][0], WEAVE_RUGS[2][0], (196, 70, 52)),
        )

    in_depth(
        [
            (-8.5, 7.2, lambda: _carpet_wing(p, (-13.0, -4.0), (4.0, 10.2), 11.0, 0)),
            (0.0, 6.6, lambda: _carpet_pavilion(p, (-4.0, 4.0), (3.0, 10.2), 14.0)),
            (8.5, 7.2, lambda: _carpet_wing(p, (4.0, 13.0), (4.0, 10.2), 11.0, 1)),
            (-17.0, -3.0, lambda: _carpet_shed(p, (-20.0, -14.0), (-9.0, 3.0), True, True)),
            (15.5, -3.0, lambda: _carpet_dye_works(p, (12.0, 19.0), (-8.0, 2.0))),
            (
                -1.0,
                -0.5,
                lambda: _weave_line(
                    p,
                    f.at,
                    (-10.0, 8.0),
                    -0.5,
                    3.0,
                    ((-9.4, 3.4, 0), (-5.4, 3.2, 2), (-1.6, 3.6, 1), (2.6, 3.0, 3)),
                ),
            ),
            (
                -2.0,
                -4.5,
                lambda: _weave_line(
                    p,
                    f.at,
                    (-10.0, 6.0),
                    -4.5,
                    3.0,
                    ((-9.6, 3.6, 1), (-5.4, 3.2, 3), (-1.2, 3.6, 0)),
                ),
            ),
            (-4.0, -8.2, skeins),
            (6.0, -7.2, lambda: _carpet_beating(p, 6.0, -7.2, WEAVE_RUGS[2])),
            *(
                (u, v, lambda u=u, v=v, liquor=liquor: _weave_vat(p, *f.at(u, v), liquor))
                for (u, v), liquor in zip(
                    ((13.0, -8.0), (15.4, -8.4), (17.6, -7.8)),
                    ((150, 30, 40), (36, 44, 104), (226, 160, 40)),
                    strict=True,
                )
            ),
            (1.0, -7.0, lambda: _carpet_bale(p, 1.0, -7.0)),
            (2.4, -7.2, lambda: _carpet_bale(p, 2.4, -7.2, 0.0, turn=True)),
            (-6.0, 1.6, lambda: _cs_person(p, -6.0, 1.6, (110, 70, 56), apron=(214, 204, 186))),
            (
                10.0,
                -5.0,
                lambda: _cs_person(
                    p, 10.0, -5.0, (90, 84, 96), apron=(120, 40, 50), hat=(50, 46, 44)
                ),
            ),
        ]
    )
    return p.sprite()


def big_saddler() -> Sprite:
    """A saddlery round its cobbled stable yard: down one side the saddle and harness workshops
    of saddle-tan stucco, a saddle on the bench behind every window, and across the yard the
    brick stables, horses looking out over oxblood half doors and the harness room at their
    gable. In the yard a bay is saddled at a post, new saddles air on a rack, a brougham waits
    and a horse drinks at the trough, and before them a horse canters on the lunge in the sanded
    trying ring."""
    rng = random.Random(1840)
    p, f = site(62, 24)
    lay_yard(p, f, [(-11, -1), (9, -1), (9, 10), (-11, 10)], "setts", 71)

    def post_and_horse() -> None:
        _bar(p, f.at(-6.2, 4.4), f.at(-6.2, 4.4, 1.6), 0.16 * M, SADDLER_SIGN)
        _saddle_horse(p, *f.at(-4.0, 4.0), SADDLER_BAY, -1, SADDLE, M)

    in_depth(
        [
            (-15.0, 1.0, lambda: _saddle_workshop(p, (-19.0, -11.0), (-7.0, 8.5))),
            (12.5, 3.0, lambda: _saddle_stables(p, (9.0, 16.0), (-4.0, 9.5))),
            (-5.0, 7.5, lambda: _saddle_rack(p, (-9.5, -2.5), 7.5, 4)),
            (-4.5, 4.0, post_and_horse),
            (5.0, 6.5, lambda: _saddle_trough(p, *f.at(5.0, 6.5))),
            (6.6, 4.8, lambda: _saddle_horse(p, *f.at(6.6, 4.8), (40, 34, 32), -1, None, M)),
            (1.0, 1.5, lambda: _saddle_carriage(p, *f.at(1.0, 1.5), SADDLER_LACQUER, M)),
            (-2.0, 1.0, lambda: _cs_person(p, -2.0, 1.0, (70, 60, 50), apron=(150, 96, 60))),
            (0.0, -4.4, lambda: _saddle_ring(p, 0.0, -4.4, 4.2, rng)),
            (-8.5, -2.0, lambda: _lamp_post(p, *f.at(-8.5, -2.0), 4.2, 2)),
            (7.5, -2.0, lambda: _lamp_post(p, *f.at(7.5, -2.0), 4.2, 2)),
        ]
    )
    return p.sprite()


def big_tannery() -> Sprite:
    """A tanyard of two drying-loft blocks. The long tannery has a beamhouse of ochre-washed
    walls under two floors of louvred oak drying lofts with hides hanging behind the slats;
    beside it a taller block of three loft floors. Before them long rows of tanning pits kerbed in
    oak, bark liquor from pale to near black and the first ones milky with lime, a cart of raw
    hides at the beamhouse door, hides stretched to dry in a row of oak frames, and a round
    horse-gin bark mill under a conical roof grinding oak bark from the heaps beside it."""
    p, f = site(62, 24)
    lay_yard(p, f, [(-21, -12), (14, -12), (20, -4), (20, 3), (-21, 3)], "mud", 56)

    def lime() -> None:
        x, y = f.at(-14.5, -5.5)
        p.soft([(x - 3 * M, y - 1.5 * M, x + 3 * M, y + 1.5 * M)], TAN_LIME, 0.35, 0.6)

    def long_block() -> None:
        top = _leather_loft_block(p, *f.at(-5.0, 6.3), 20 * M, 8 * M, 4.2 * M, 2, 4.2 * M, 2)
        _leather_doors(p, top[0], top[1], 20 * M, (0.12, 0.6), 4.2 * M, (0.28, 0.4, 0.76, 0.88))

    def tall_block() -> None:
        top = _leather_loft_block(p, *f.at(10.5, 6.5), 10 * M, 7 * M, 4.0 * M, 3, 3.6 * M, 1)
        _leather_doors(p, top[0], top[1], 10 * M, (0.3,), 4.0 * M, (0.7,))

    pits = [
        (-17.0 + 3.0 * j, 0.4 - 2.6 * k, TAN_LIME if j == 0 else TAN_LIQUORS[(j + k) % 3])
        for k in range(3)
        for j in range(6)
    ]
    in_depth(
        [
            (-14.5, -5.5, lime),
            (-5.0, 6.3, long_block),
            (10.5, 6.5, tall_block),
            (17.2, 9.0, lambda: _tan_bark(p, *f.at(17.2, 9.0), 1.3 * M, 1.6 * M)),
            (17.5, 2.0, lambda: _leather_gin(p, *f.at(17.5, 2.0))),
            (19.0, -2.5, lambda: _tan_bark(p, *f.at(19.0, -2.5), 1.8 * M, 1.8 * M)),
            (-18.5, 4.5, lambda: _tan_cart(p, *f.at(-19.0, 4.0))),
            *(
                (
                    u + 1.1,
                    v + 0.8,
                    lambda u=u, v=v, liquor=liquor: _tan_pit(
                        p, f.at, (u, u + 2.2), (v, v + 1.6), liquor
                    ),
                )
                for u, v, liquor in pits
            ),
            *(
                (
                    4.0 + 1.8 * k,
                    -8.2 + 1.5 * k,
                    lambda k=k: _tan_frame(
                        p, *f.at(4.0 + 1.8 * k, -8.2 + 1.5 * k), 3.2 * M, 3.4 * M, TAN_HIDES[k % 3]
                    ),
                )
                for k in range(5)
            ),
        ]
    )
    return p.sprite()


def shoe_factory() -> Sprite:
    """A boot and shoe factory of warm brick, 24 by 9.5 m and three storeys high: even rows of
    tall windows of small panes under cream lintels between pilasters, lamplit rooms of
    stitching benches glimpsed through them, cream bands at every floor and a slate roof lit by
    a strip of glazing, its middle bays rising in a cream-trimmed gable that carries a gilt boot
    on its top. Beside it stands a two-storey leather store with stacked loading doors, a hoist
    and a cart of hides from the tannery under it, a boiler house behind with a tall square
    stack smoking, and along the front a loading dock stacked with crates and cartons of
    shoes."""
    m = METRE
    p, f = site(62, 26)
    wall = SHOE_BRICK
    length, depth, high, rise = 24 * m, 9.5 * m, 12.6 * m, 3 * m

    def at(u: float, v: float) -> Point:
        return f.at(u, v)

    def up(u: float, v: float, z: float) -> Point:
        x, y = f.at(u, v)
        return x, y - z * m

    def boiler_house() -> None:
        boiler = p.hall(*at(18.6, 4.0), 5 * m, 5 * m, 5 * m, wall, None)
        _plinth(p, boiler, 5 * m, wall, 0.5 * m)
        _patch(p, boiler[1], boiler[2], (0.3, 0.7), (1.5 * m, 5 * m), (50, 40, 38))
        p.gable(boiler, 1.8 * m, SHOE_SLATE, wall)
        _shoe_stack(p, *at(18.6, 7.4), 34 * m)

    def works() -> None:
        top = p.hall(*at(-4.0, 4.75), length, depth, high, wall, None)
        left, front, right, _ = top
        _plinth(p, top, high, wall, 0.6 * m)
        _stains(p, left, front, high, (0.03, 0.3, 0.97), shade(wall, 0.68), 1.4 * m)
        bays = 9
        for k in range(bays + 1):
            t = k / bays
            _bar(
                p,
                _on_wall(left, front, t, 0.6 * m),
                _on_wall(left, front, t, high),
                0.55 * m,
                shade(wall, 0.88),
            )
        for k in range(5):
            t = k / 4
            _bar(
                p,
                _on_wall(front, right, t, 0.6 * m),
                _on_wall(front, right, t, high),
                0.55 * m,
                shade(wall, 0.7),
            )
        for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
            for d, w in ((0, 0.6), (4.35, 0.25), (8.55, 0.25)):
                _patch(p, a, b, (0, 1), (d * m, (d + w) * m), shade(SHOE_TRIM, tone))
        floors = ((1.2, 3.75), (5.4, 7.95), (9.6, 12.0))
        for k in range(bays):
            t = (k + 0.5) / bays
            for j, (h0, f0) in enumerate(floors):
                if j == 2 and k in (1, 6, 7):
                    continue
                if j == 2 and k == 3:
                    continue
                _shoe_window(p, left, front, length, t, 1.7 * m, (h0 * m, f0 * m))
        for k in range(4):
            t = (k + 0.5) / 4
            for h0, f0 in floors:
                _shoe_window(p, front, right, depth, t, 1.5 * m, (h0 * m, f0 * m), 0.78)
        t = 1.5 / bays
        p.polygon(_round_head(left, front, length, t, 2.4 * m, high - 3.9 * m, high), SHOE_TRIM)
        p.polygon(_round_head(left, front, length, t, 1.9 * m, high - 3.6 * m, high), OXBLOOD)
        _patch(
            p,
            left,
            front,
            (t - 0.0365, t + 0.0365),
            (high - 3.6 * m, high - 2.9 * m),
            shade(WINDOW, 1.1),
        )
        _bar(
            p,
            _on_wall(left, front, t, high - 2.6 * m),
            _on_wall(left, front, t, high),
            0.08 * m,
            shade(OXBLOOD, 0.6),
        )
        for k in (6, 7):
            t = (k + 0.5) / bays
            _patch(
                p, left, front, (t - 0.042, t + 0.042), (high - 3.9 * m, high - 1.2 * m), SHOE_TRIM
            )
            _patch(
                p, left, front, (t - 0.036, t + 0.036), (high - 3.7 * m, high - 1.2 * m), OXBLOOD
            )
            _bar(
                p,
                _on_wall(left, front, t, high - 3.7 * m),
                _on_wall(left, front, t, high - 1.2 * m),
                0.08 * m,
                shade(OXBLOOD, 0.6),
            )
        p.gable(top, rise, SHOE_SLATE, wall)
        _roof_rows(p, top, rise, SHOE_SLATE, (0.3, 0.6))
        glazing = [
            _on_roof(top, rise, 0.05, 0.62),
            _on_roof(top, rise, 0.95, 0.62),
            _on_roof(top, rise, 0.95, 0.88),
            _on_roof(top, rise, 0.05, 0.88),
        ]
        p.polygon(glazing, (150, 186, 206), (90, 110, 126))
        for k in range(1, 18):
            _bar(
                p,
                _on_roof(top, rise, 0.05 + 0.9 * k / 18, 0.62),
                _on_roof(top, rise, 0.05 + 0.9 * k / 18, 0.88),
                0.07 * m,
                (96, 116, 132),
            )
        _bar(p, left, front, 0.3 * m, shade(SHOE_TRIM, 0.9))
        g0, g1 = 3.5 / bays, 5.5 / bays
        gable = [
            _on_wall(left, front, g0, 0),
            _on_wall(left, front, g0, -1.2 * m),
            _on_wall(left, front, g0 + 0.02, -1.2 * m),
            _on_wall(left, front, (g0 + g1) / 2, -3.6 * m),
            _on_wall(left, front, g1 - 0.02, -1.2 * m),
            _on_wall(left, front, g1, -1.2 * m),
            _on_wall(left, front, g1, 0),
        ]
        p.polygon(gable, wall, shade(wall, 0.6))
        p.polygon(
            [
                gable[2],
                gable[3],
                gable[4],
                _on_wall(left, front, g1 - 0.02, -0.9 * m),
                _on_wall(left, front, (g0 + g1) / 2, -3.2 * m),
                _on_wall(left, front, g0 + 0.02, -0.9 * m),
            ],
            SHOE_TRIM,
        )
        _patch(p, left, front, (g0 + 0.02, g1 - 0.02), (-0.6 * m, 0.9 * m), SHOE_TRIM)
        _patch(p, left, front, (g0 + 0.03, g1 - 0.03), (-0.45 * m, 0.75 * m), OXBLOOD)
        for k in range(6):
            s0 = g0 + 0.035 + (g1 - g0 - 0.07) * k / 6
            _patch(p, left, front, (s0 + 0.004, s0 + 0.016), (-0.2 * m, 0.5 * m), GILT)
        bx, by = _on_wall(left, front, (g0 + g1) / 2, -3.6 * m)
        _shoe_boot(p, bx, by + 0.2 * m, 3.6 * m)

    def leather_store() -> None:
        store = p.hall(*at(12.5, 4.5), 7 * m, 7 * m, 8 * m, shade(wall, 0.94), None)
        s_left, s_front, s_right, _ = store
        _plinth(p, store, 8 * m, wall, 0.5 * m)
        for a, b, tone in ((s_left, s_front, 0.94), (s_front, s_right, 0.74)):
            _patch(p, a, b, (0, 1), (3.9 * m, 4.15 * m), shade(SHOE_TRIM, tone))
        for d0, d1 in ((1.2 * m, 3.6 * m), (8 * m - 3.2 * m, 8 * m)):
            _patch(p, s_left, s_front, (0.36, 0.64), (d0 - 0.2 * m, d1), SHOE_TRIM)
            _patch(p, s_left, s_front, (0.38, 0.62), (d0, d1), shade(SHOE_LEATHER, 0.8))
            _bar(
                p,
                _on_wall(s_left, s_front, 0.5, d0),
                _on_wall(s_left, s_front, 0.5, d1),
                0.08 * m,
                shade(SHOE_LEATHER, 0.5),
            )
        for t in (0.14, 0.86):
            _shoe_window(p, s_left, s_front, 7 * m, t, 1.0 * m, (1.4 * m, 3.4 * m), 0.94)
        for t in (0.3, 0.7):
            _shoe_window(p, s_front, s_right, 7 * m, t, 1.2 * m, (1.4 * m, 3.4 * m), 0.74)
            _shoe_window(p, s_front, s_right, 7 * m, t, 1.2 * m, (5.0 * m, 7.0 * m), 0.74)
        _gable_across(p, store, 3 * m, SHOE_SLATE, shade(wall, 0.94))
        hx, hy = _on_wall(s_left, s_front, 0.5, -2.4 * m)
        _patch(p, s_left, s_front, (0.42, 0.58), (-1.9 * m, 0), shade(SHOE_LEATHER, 0.7))
        beam_end = _iso(hx, hy, 0, -1.6 * m)
        _bar(p, (hx, hy), beam_end, 0.3 * m, (62, 52, 48))
        _bar(p, beam_end, (beam_end[0], beam_end[1] + 3.6 * m), 0.05 * m, (40, 36, 34))
        p.blob(
            beam_end[0] - 0.6 * m,
            beam_end[1] + 3.5 * m,
            beam_end[0] + 0.6 * m,
            beam_end[1] + 4.6 * m,
            (156, 96, 60),
        )

    def dispatch() -> None:
        dock_wall = shade(wall, 0.9)
        deck = p.hall(*at(-3.0, -1.3), 10.4 * m, 2.6 * m, 1.2 * m, dock_wall, (150, 120, 88))
        for k in range(1, 8):
            _bar(
                p,
                _on_wall(deck[0], deck[1], k / 8, 0),
                _on_wall(deck[3], deck[2], k / 8, 0),
                0.04 * m,
                (120, 94, 68),
            )
        _crates(p, *up(-6.0, -1.2, 1.2), (2, 1))
        _shoe_cartons(p, *up(-2.2, -1.4, 1.2), 3, 3, 4)
        _shoe_cartons(p, *up(0.2, -1.0, 1.2), 2, 3, 3)

    lay_yard(p, f, [(-17, -8), (14, -8), (22, -2), (22, 8), (8, 8), (8, 0), (-17, 0)], "setts", 61)
    in_depth(
        [
            (18.6, 6.0, boiler_house),
            (-4.0, 4.75, works),
            (12.5, 4.5, leather_store),
            (-3.0, -1.3, dispatch),
            (3.4, -3.0, lambda: _crates(p, *at(3.4, -3.0), (1,))),
            (12.5, -3.4, lambda: _tan_cart(p, *at(12.5, -3.4))),
        ]
    )
    return p.sprite()


def big_shoe_factory() -> Sprite:
    """A boot and shoe works. Its long works of warm brick, 28 by 9.5 m and four storeys high,
    has rows of tall windows of small panes between pilasters and cream bands, stitching benches
    lit behind them, and a slate roof with a strip of glazing; at its corner rises a tower of
    eight storeys with cream quoins and a balustrade, and on it stands a great gilt boot. Behind its far
    end a square stack smokes. Beside it the leather store of three storeys, its loading doors
    stacked under a hoist over a cart of hides from the tannery, and along the works' front the
    dispatch dock stacked with crates and cartons of shoes, a van of the works backed up to it."""
    m = METRE
    p, f = site(76, 24)
    wall = SHOE_BRICK

    def at(u: float, v: float) -> Point:
        return f.at(u, v)

    def up(u: float, v: float, z: float) -> Point:
        x, y = f.at(u, v)
        return x, y - z * m

    def leather_store() -> None:
        store = p.hall(*at(-13.0, -4.0), 9 * m, 6.4 * m, 11.5 * m, shade(wall, 0.94), None)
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
                _shoe_window(p, s_left, s_front, 9 * m, t, 1.2 * m, (h0 * m, (h0 + 2.0) * m), 0.94)
        for t in (0.25, 0.75):
            for h0 in (1.4, 5.1, 8.8):
                _shoe_window(
                    p, s_front, s_right, 6.4 * m, t, 1.2 * m, (h0 * m, (h0 + 2.0) * m), 0.74
                )
        _gable_across(p, store, 3.4 * m, SHOE_SLATE, shade(wall, 0.94))
        hx, hy = _on_wall(s_left, s_front, 0.5, -2.6 * m)
        _patch(p, s_left, s_front, (0.43, 0.57), (-2.1 * m, 0), shade(SHOE_LEATHER, 0.7))
        beam_end = _iso(hx, hy, 0, -1.2 * m)
        _bar(p, (hx, hy), beam_end, 0.3 * m, (62, 52, 48))
        _bar(p, beam_end, (beam_end[0], beam_end[1] + 4.6 * m), 0.05 * m, (40, 36, 34))
        p.blob(
            beam_end[0] - 0.7 * m,
            beam_end[1] + 4.5 * m,
            beam_end[0] + 0.7 * m,
            beam_end[1] + 5.7 * m,
            (156, 96, 60),
        )

    def works() -> None:
        length, depth, high, rise = 28 * m, 9.5 * m, 17.4 * m, 3.2 * m
        top = p.hall(*at(-3.0, 5.25), length, depth, high, wall, None)
        _leather_front(p, top, length, depth, high, 4, 9, 3)
        p.gable(top, rise, SHOE_SLATE, wall)
        _tiles(p, top, rise, SHOE_SLATE, (0.3, 0.6))
        glazing = [
            _on_roof(top, rise, 0.04, 0.62),
            _on_roof(top, rise, 0.96, 0.62),
            _on_roof(top, rise, 0.96, 0.88),
            _on_roof(top, rise, 0.04, 0.88),
        ]
        p.polygon(glazing, (150, 186, 206), (90, 110, 126))
        for k in range(1, 18):
            _bar(
                p,
                _on_roof(top, rise, 0.04 + 0.92 * k / 18, 0.62),
                _on_roof(top, rise, 0.04 + 0.92 * k / 18, 0.88),
                0.07 * m,
                (96, 116, 132),
            )

    def boot_tower() -> None:
        tower_h = 28 * m
        tower = p.hall(*at(14.0, 3.5), 6 * m, 6 * m, tower_h, wall, None)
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
            for f in range(6):
                head = 1.4 * m + f * 3.9 * m
                _shoe_window(p, a, b, 6 * m, 0.5, 1.6 * m, (head, head + 2.4 * m), tone)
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
            _round_head(t_left, t_front, 6 * m, 0.5, 3.4 * m, tower_h - 4.4 * m, tower_h), SHOE_TRIM
        )
        p.polygon(
            _round_head(t_left, t_front, 6 * m, 0.5, 2.8 * m, tower_h - 4.1 * m, tower_h), OXBLOOD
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
        p.hall(
            cx, cy - 1.1 * m + 1.2 * m, 3.0 * m, 3.0 * m, 1.2 * m, SHOE_TRIM, shade(SHOE_TRIM, 1.05)
        )
        _shoe_boot(p, cx, cy - 1.1 * m, 6.4 * m)

    def dispatch() -> None:
        deck = p.hall(*at(-1.0, -1.4), 20 * m, 2.8 * m, 1.2 * m, shade(wall, 0.9), (150, 120, 88))
        for k in range(1, 14):
            _bar(
                p,
                _on_wall(deck[0], deck[1], k / 14, 0),
                _on_wall(deck[3], deck[2], k / 14, 0),
                0.04 * m,
                (120, 94, 68),
            )
        _crates(p, *up(-9.0, -1.6, 1.2), (3, 2))
        _shoe_cartons(p, *up(-5.0, -1.8, 1.2), 3, 3, 4)
        _shoe_cartons(p, *up(-2.4, -1.4, 1.2), 2, 3, 3)
        _crates(p, *up(2.6, -1.6, 1.2), (2, 1))
        _shoe_cartons(p, *up(6.0, -1.8, 1.2), 3, 3, 5)

    lay_yard(p, f, [(-20, -9), (14, -9), (19, -2), (19, 1), (-20, 1)], "setts", 59)

    def shoes(bed: float) -> None:
        _shoe_cartons(p, *up(3.4, -5.0, bed), 2, 3, 3)

    in_depth(
        [
            (-19.5, 2.0, lambda: _shoe_stack(p, *at(-19.5, 2.0), 42 * m)),
            (-3.0, 5.25, works),
            (14.0, 3.5, boot_tower),
            (-13.0, -4.0, leather_store),
            (-1.0, -1.4, dispatch),
            (-7.0, -6.6, lambda: _tan_cart(p, *at(-7.0, -6.6))),
            (5.0, -5.0, lambda: _mfire_dray(p, f, 3.0, -5.0, shoes)),
        ]
    )
    return p.sprite()
