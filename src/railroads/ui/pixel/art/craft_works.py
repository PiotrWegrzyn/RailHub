"""The big carpet weaver, saddler and tannery, each taking half its cell and laid out in metres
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
    _leather_gin,
    _leather_loft_block,
    _weave_line,
)
from railroads.ui.pixel.art.half_works import in_depth, lay_yard, site
from railroads.ui.pixel.art.industry import (
    TAN_HIDES,
    TAN_LIME,
    TAN_LIQUORS,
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
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.parts import METRE, _bar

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
