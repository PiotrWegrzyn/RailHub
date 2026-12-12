"""The steel mill and the big steel mill, each filling its whole cell on cinder ground inside its
foot line (scenery.FOOT_REACH), laid out in metres round the middle of the cell like the mega
steelworks (railroads.ui.pixel.art.mega_fire) and a step below it: the steel mill one blast
furnace with its stoves and stacks, a Bessemer shop, a rolling mill and a siding; the big steel
mill two furnaces, a Bessemer shop of two bays and a mill driven from an engine house under a
tall chimney."""

import random

from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import (
    STEEL_COKE,
    STEEL_LIME,
    STEEL_ORE,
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
from railroads.ui.pixel.art.mega_fire import (
    _mfire_canvas,
    _mfire_man,
    _mfire_yard,
    _steelm_engine_house,
)
from railroads.ui.pixel.art.painter import Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _iso

M = METRE


def _ground(p: Painter, f: Frame, seed: int) -> None:
    """Cinder ground over the whole cell, darker with ore dust by the stock bins."""
    _mfire_yard(
        p,
        f,
        [(-33.0, -9.0), (-9.0, -33.0), (24.0, -24.0), (33.0, 9.0), (9.0, 33.0), (-24.0, 24.0)],
        "cinders",
        seed,
    )
    p.soft([(*f.at(-24.0, 6.0), *f.at(-6.0, -2.0))], shade(STEEL_ORE, 0.9), 0.3, 1.5)


def _furnaces(
    p: Painter,
    f: Frame,
    furnaces: tuple[tuple[float, float], ...],
    stoves: tuple[float, ...],
    stacks: tuple[float, ...],
    main: float,
) -> None:
    """Blast furnaces at `furnaces` (u, v), each with its dust catcher behind it, a row of
    domed hot-blast stoves along u at `stoves` behind them on the hot-blast main running back to
    `main` along u, steel stacks at `stacks` behind those, and a skip incline up to every
    furnace's throat from the stock bins in front of it."""
    back = max(v for _, v in furnaces)
    for u in stacks:
        _steel_stack(p, *f.at(u, back + 12.0), 44 * M)
    for u in stoves:
        _steel_stove(p, *f.at(u, back + 8.0), 14 * M, 2.7 * M)
    _steel_hot_blast(
        p,
        [
            f.at(max(stoves) + 2.0, back + 5.35, 7),
            f.at(main, back + 5.35, 7),
            f.at(main - 1.0, back + 2.5, 8.2),
        ],
    )
    heads = []
    for u, v in furnaces:
        dust = _steel_dust_catcher(p, *f.at(u + 5.0, v + 3.1))
        fx, fy = f.at(u, v)
        heads.append((fy, _steel_furnace(p, fx, fy, 18 * M, 4.4 * M, dust)))
    for (fy, head), (u, _) in zip(heads, furnaces, strict=True):
        under = (head[0], fy - 1.5 * M)
        _steel_incline(p, f.at(u - 1.0, 8.6), under, under[1] - head[1], _iso(0, 0, 1.7 * M, 0))


def steel_mill() -> Sprite:
    """A steelworks filling its cell on cinder ground: a blast furnace of light riveted steel with
    its headgear and arching uptake, fed by a skip incline from a row of stock bins under a short
    high-line trestle where a hopper wagon tips ore, a downcomer falling to its dust catcher, and
    a slag tip glowing where a pot is tipped down it; behind it three domed hot-blast stoves on
    the hot-blast main and two steel stacks smoking; a Bessemer shop open on its converter blowing
    fire and sparks; a rolling mill under a rust-red roof with a glazed clerestory, its door
    glowing; and a siding in front with a hot-metal car, ingots teemed from a ladle, a wagon of
    fresh rails and stacks of blue-grey beams."""
    p, f = _mfire_canvas(66, 44)
    _ground(p, f, 41)
    _furnaces(p, f, ((-10.0, 13.5),), (-4.0, 1.0, 6.0), (0.0, 6.0), -5.5)
    _steel_bins(p, *f.at(-24.0, 8.6), ((STEEL_ORE, STEEL_COKE, STEEL_ORE, STEEL_LIME),))
    deck = _steel_trestle(p, *f.at(-25.0, 4.6), 14, 6.5)
    _steel_hopper(p, *deck, STEEL_ORE)
    _steel_slag(p, *f.at(-15.0, -7.0), 3.4 * M, 3.6 * M)
    _mfire_man(p, f, -14.0, -2.5, (60, 58, 62), facing=1)
    _steel_bessemer(p, *f.at(8.0, 6.0), 6.5 * M, 10 * M, 10.5 * M, 6)
    _mfire_man(p, f, 1.0, 1.0, (60, 58, 62), facing=1)
    _steel_shed(p, *f.at(9.0, -9.0), 18 * M, 9 * M, 8.5 * M, 3.0 * M, 0.7)
    _steel_stock(p, *f.at(-4.0, -12.5), 7.5, 2.2, 3)
    _steel_cooling_bed(p, *f.at(20.0, -12.5), 6, 4)
    v = -18.5
    _steel_siding(p, *f.at(-16.0, v), 34)
    _steel_hot_car(p, *f.at(-10.0, v))
    _steel_teeming(p, *f.at(-1.0, v))
    _steel_ingots(p, *f.at(7.5, v), 2)
    _steel_flat(p, *f.at(13.5, v))
    _mfire_man(p, f, 3.0, -21.0, (70, 62, 56), facing=-1)
    for u in (-18.0, -11.0):
        _lamp_post(p, *f.at(u, -15.0), 4.2)
    return p.sprite()


def big_steel_mill() -> Sprite:
    """A big steelworks filling its cell on cinder ground: two blast furnaces of light riveted
    steel with their headgears and arching uptakes, each fed by a skip incline from stock bins
    under a high-line trestle where hopper wagons tip ore and coke, downcomers falling to their
    dust catchers and a slag tip glowing; behind them four domed hot-blast stoves on the
    hot-blast main and three steel stacks smoking; a Bessemer shop of two bays open on its
    converters, one blowing fire and sparks and one pouring into a ladle; a long rolling mill
    under a rust-red roof with a glazed clerestory, driven from a tall engine house with a brick
    chimney; and a siding in front with hot-metal cars, ingots teemed from a ladle, a bogie of
    red-hot ingots, a cooling bed of fresh rails and a wagon of rails."""
    rng = random.Random(1867)
    p, f = _mfire_canvas(70, 46)
    _ground(p, f, 51)
    _furnaces(p, f, ((-17.0, 14.0), (-6.0, 14.0)), (-11.0, -5.0, 1.0, 7.0), (-6.0, 0.5, 7.0), -4.5)
    _steel_bins(
        p,
        *f.at(-22.5, 8.6),
        (
            (STEEL_ORE, STEEL_COKE, STEEL_ORE, STEEL_LIME),
            (STEEL_COKE, STEEL_ORE, STEEL_LIME, STEEL_COKE),
        ),
    )
    deck = _steel_trestle(p, *f.at(-23.5, 4.6), 19, 6.5)
    for k, load in enumerate((STEEL_ORE, STEEL_COKE)):
        _steel_hopper(p, *_iso(deck[0], deck[1], (k - 0.5) * 6.6 * M, 0), load)
    _steel_slag(p, *f.at(-12.0, -6.5), 3.6 * M, 4.0 * M)
    _mfire_man(p, f, -12.0, -3.0, (60, 58, 62), facing=1)
    for k, u in enumerate((3.5, 10.0)):
        _steel_bessemer(p, *f.at(u, 7.0), 6.5 * M, 10 * M, 10.5 * M, 6 + k, pouring=k == 1)
    _tall_chimney(p, *f.at(20.0, 10.5), 48 * M)
    _steelm_engine_house(p, f, (16.5, 23.0, -1.5, 6.5), rng)
    _mfire_man(p, f, -1.0, 0.5, (60, 58, 62), facing=1)
    _steel_shed(p, *f.at(9.0, -9.0), 22 * M, 10 * M, 9.5 * M, 3.4 * M, 0.7)
    _steel_stock(p, *f.at(-6.0, -13.0), 7.5, 2.2, 3)
    _steel_cooling_bed(p, *f.at(18.5, -15.0), 8, 5)
    _mfire_man(p, f, 12.0, -15.5, (60, 58, 62), facing=-1)
    v = -18.5
    _steel_siding(p, *f.at(-19.0, v), 41)
    _steel_hot_car(p, *f.at(-13.0, v))
    _steel_hot_car(p, *f.at(-8.0, v))
    _steel_teeming(p, *f.at(0.0, v))
    _steel_ingots(p, *f.at(9.5, v), 3)
    _steel_flat(p, *f.at(16.5, v))
    for u in (-21.0, -14.5):
        _lamp_post(p, *f.at(u, -16.5), 4.2)
    return p.sprite()
