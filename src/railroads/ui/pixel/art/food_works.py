"""Works of the food trades taking half a cell, modelled in metres round their anchor so they can
lie on either half or stand turned (railroads.ui.pixel.art.half_works): the cannery and the big
cannery, cream halls under silver roofs with their retorts steaming and the water tank made like
a giant tin can, and the big dairy of whitewash and dairy blue with its milk tanks, churns and
cows."""

import math
import random

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.aircraft import AIR_SITE, _air_block, _air_prism, _air_show, _air_steps
from railroads.ui.pixel.art.arms_and_rails import _rod3
from railroads.ui.pixel.art.crafts import _craft_log_pile, _craft_smokehouse, _craft_sty
from railroads.ui.pixel.art.grand_food import (
    _craft_butcher_house,
    _craft_curing_hall,
    _craft_pig_gate,
    _craft_street_wall,
    _food_belt,
    _food_can_shop,
    _food_fruit,
    _food_gable_hall,
    _food_hall,
    _food_van,
    _meat_cold_store,
    _meat_dock,
    _meat_hall,
    _meat_lairs,
    _meat_van,
    _sugar_block,
    _sugar_char_house,
    _sugar_store,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.half_works import in_depth, lay_yard, site
from railroads.ui.pixel.art.homes import Face, Frame, _hall, _pane, _rod
from railroads.ui.pixel.art.industry import (
    FOOD_APPLE,
    FOOD_BRICK,
    FOOD_CHERRY,
    FOOD_CREAM,
    FOOD_GILT,
    FOOD_GREEN,
    FOOD_GREEN_APPLE,
    FOOD_IRON,
    FOOD_PEACH,
    FOOD_RENDER,
    FOOD_SETTS,
    FOOD_TOMATO,
    MILL_GLASS,
    NORTH_LIGHT,
    SUGAR_GROUND,
    TIMBER,
    _butcher_sign,
    _food_basket,
    _food_cart,
    _food_cases,
    _food_conveyor,
    _food_retort,
    _food_tank,
    _food_tinplate,
    _meat_wagon,
    _sugar_awning,
    _sugar_bags,
    _sugar_beet,
    _sugar_display,
    _sugar_loaf,
    _sugar_siding,
    _sugar_stack,
    _sugar_wagon,
    _works_siding,
)
from railroads.ui.pixel.art.mega_dairy_tofu import (
    DY_CHIMNEY,
    DY_IRON,
    DY_SLATE,
    DY_STONE,
    _dy_block,
    _dy_cart,
    _dy_churn,
    _dy_cow,
    _dy_door,
    _dy_fence,
    _dy_louvre,
    _dy_maid,
    _dy_milk_sign,
    _dy_roof,
    _dy_smoke,
    _dy_stack,
    _dy_tank,
    _dy_ventilator,
    _dy_window,
)
from railroads.ui.pixel.art.mega_fire import _mfire_door, _mfire_man, _mfire_roof, _mfire_window
from railroads.ui.pixel.art.painter import RGB, WHITEWASH, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _fence, _on_wall, _pig
from railroads.ui.pixel.art.provisions import DAIRY_BLUE
from railroads.ui.pixel.art.tofu_and_fish import TfRoof, _tf_steam

M = METRE

FOOD_PIPE: RGB = (78, 80, 88)


def _name_board(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, board: RGB, letters: RGB
) -> None:
    """A painted name board on `face` from `s0` to `s1` and `z0` to `z1`: a framed board of
    `board` lettered in a line of `letters`."""
    _pane(p, face, s0 - 0.12, s1 + 0.12, z0 - 0.12, z1 + 0.12, shade(letters, 0.8), o=0.04)
    _pane(p, face, s0, s1, z0, z1, board, o=0.06)
    z = (z0 + z1) / 2
    s = s0 + 0.3
    while s < s1 - 0.4:
        wide = 0.22 if int(s * 7) % 3 else 0.34
        _rod(p, face, (s, z - 0.2), (s, z + 0.2), wide * 0.5, letters, 0.08)
        s += wide + 0.16


def _cannery_hall(
    p: Painter, f: Frame, block: tuple[float, float, float, float], eave: float, rng: random.Random
) -> Face:
    """The canning hall: walls rendered cream over a red-brick plinth between red-brick
    pilasters, tall round-headed windows framed in brick, a cart door with green doors, a name
    board, an oculus in its gable, and a silver roof of corrugated iron with a glazed clerestory
    along its ridge. Returns its shaded end."""
    u0, u1, v0, v1 = block
    lit, side = _hall(p, f, block, 0, eave, FOOD_RENDER, None)
    rise = (v1 - v0) / 2 * 0.62
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, length, 0, 0.6, FOOD_BRICK)
        _pane(p, face, 0, length, 0.6, 0.78, FOOD_CREAM)
        _pane(p, face, 0, length, eave - 0.8, eave, shade(FOOD_BRICK, 0.92))
        bays = max(2, round(length / 3))
        bay = length / bays
        for k in range(bays + 1):
            _pane(p, face, bay * k - 0.22, bay * k + 0.22, 0.6, eave - 0.8, FOOD_BRICK, o=0.05)
        for k in range(bays):
            s = bay * (k + 0.5)
            if face.lit and k == 1:
                _mfire_door(p, face, s, 2.6, 4.0, FOOD_GREEN, FOOD_BRICK)
                continue
            if face.lit and k == bays - 1:
                continue
            glass = MILL_GLASS if face.lit else shade(MILL_GLASS, 0.86)
            _mfire_window(p, face, s, bay * 0.5, 2.2, eave - 1.4, glass, FOOD_BRICK)
    _name_board(
        p, lit, (u1 - u0) * 0.42, (u1 - u0) * 0.86, eave - 0.65, eave + 0.55, FOOD_GREEN, FOOD_GILT
    )
    _mfire_roof(p, f, block, eave, rise, FOOD_IRON, FOOD_RENDER, rng, cover="seam")
    for z, r, colour in (
        (eave + rise * 0.42, 0.85, FOOD_BRICK),
        (eave + rise * 0.42, 0.6, MILL_GLASS),
    ):
        ring = [
            side.at((v1 - v0) / 2 + r * math.cos(a), z + r * math.sin(a), 0.05) for a in _turns(16)
        ]
        p.polygon(ring, side.tone(colour))
    middle = (v0 + v1) / 2
    lantern = (u0 + 1.5, u1 - 1.5, middle - 1.2, middle + 1.2)
    base = eave + rise - 0.9
    llit, lside = _hall(p, f, lantern, base, base + 1.5, FOOD_CREAM, None)
    for face, length in ((llit, lantern[1] - lantern[0]), (lside, 2.4)):
        _pane(p, face, 0.1, length - 0.1, base + 0.25, base + 1.25, shade(NORTH_LIGHT, 0.82))
        s = 0.1
        while s < length:
            _rod(p, face, (s, base + 0.2), (s, base + 1.3), 0.07, FOOD_CREAM)
            s += 0.7
    _mfire_roof(p, f, lantern, base + 1.5, 0.7, FOOD_IRON, FOOD_CREAM, rng, cover="seam")
    return side


def _turns(count: int) -> list[float]:
    return [2 * math.pi * k / count for k in range(count)]


def _retorts(p: Painter, f: Frame, u: float, vs: tuple[float, ...], long: float) -> None:
    """A battery of steel retorts cooking the sealed tins, lying along u from `u` at each of
    `vs`, the steam main running over their doors."""
    for k, v in enumerate(reversed(vs)):
        _food_retort(p, *f.at(u, v), long, 0.85, k % 2 == 1)
    end = u + long + 1.6
    for v in vs:
        _rod3(p, f, (end, v, 2.1), (end, v, 2.75), 0.12, FOOD_PIPE)
    _rod3(p, f, (end, min(vs) - 0.8, 2.75), (end, max(vs) + 1.0, 2.75), 0.2, FOOD_PIPE)


def _dock(p: Painter, f: Frame, block: tuple[float, float, float, float]) -> float:
    """A loading dock of brick under a plank floor along a hall's front. Returns its height."""
    high = 1.1
    _hall(p, f, block, 0, high, shade(FOOD_BRICK, 0.9), shade(TIMBER, 1.15))
    u0, u1, v0, v1 = block
    u = u0 + 0.4
    while u < u1:
        _rod3(p, f, (u, v0, high + 0.01), (u, v1, high + 0.01), 0.05, shade(TIMBER, 0.85))
        u += 0.45
    for k in range(3):
        _hall(
            p,
            f,
            (u0 - 0.35 * (k + 1), u0 - 0.35 * k, v0, v0 + 2.0),
            0,
            0.3 * (3 - k),
            shade(TIMBER, 0.8),
            shade(TIMBER, 1.1),
        )
    return high


def food_plant() -> Sprite:
    """A Victorian cannery, putting up fruit and vegetables in tins: a hall 18 by 10 m with walls
    8 m high, rendered cream over a red-brick plinth between red-brick pilasters, tall
    round-headed windows framed in brick, a painted name board, and a silver corrugated-iron roof
    with a glazed clerestory along its ridge. A belt carries a file of bright tins out of its
    gable end down to cases waiting in the yard, beside a battery of four steel retorts cooking
    the sealed tins, steam blowing off their valves, and over them stands the works' water tank
    on a steel trestle, made and painted like a giant tin can with a red label and a peach on
    it. A farm cart heaped with apples, peaches and cabbages stands at the cart door, baskets of
    cherries, peaches and tomatoes set down by it; along the hall a loading dock is stacked with
    slatted cases of tins labelled red, yellow and green, and bundles of bright tinplate for
    making the tins wait in the yard."""
    rng = random.Random(1858)
    p, f = site(60, 22)
    lay_yard(
        p, f, [(-16, -8), (13, -8), (19, -2), (19, 13), (6, 13), (6, 1.5), (-16, 1.5)], "setts", 12
    )
    hall = (-12.0, 6.0, 1.2, 10.8)

    def produce(on_bed) -> None:
        _food_fruit(p, on_bed, (FOOD_PEACH, FOOD_APPLE, (110, 160, 72)))

    def dock() -> None:
        high = _dock(p, f, (-3.0, 4.5, -1.0, 1.5))
        for u, v, rows, first in ((-1.6, 0.2, (3, 2, 1), 0), (2.0, 0.6, (2, 1), 1)):
            _food_cases(p, *f.at(u, v, high), rows, first)

    in_depth(
        [
            (-3.0, 6.5, lambda: _cannery_hall(p, f, hall, 8.0, rng)),
            (16.2, 7.8, lambda: _food_tank(p, *f.at(16.2, 7.8), 0.9, 7.5)),
            (10.0, 5.6, lambda: _retorts(p, f, 7.6, (2.6, 4.8, 7.0, 9.2), 4.6)),
            (7.0, 2.0, lambda: _food_conveyor(p, *f.at(6.2, 2.2), 4.4, 4.6, 1.4)),
            (0.8, 0.2, dock),
            (12.5, 0.6, lambda: _food_cases(p, *f.at(11.6, 0.8), (2, 1), 2)),
            (10.5, -4.0, lambda: _food_tinplate(p, *f.at(10.5, -4.0), 3)),
            (14.0, -3.4, lambda: _food_tinplate(p, *f.at(14.0, -3.4), 2)),
            (-11.0, -5.0, lambda: _food_cart(p, *f.at(-12.0, -5.0), 3.4, 0.5, FOOD_SETTS, produce)),
            (-7.0, -1.4, lambda: _food_basket(p, *f.at(-7.0, -1.4), FOOD_CHERRY)),
            (-5.8, -2.3, lambda: _food_basket(p, *f.at(-5.8, -2.3), FOOD_PEACH)),
            (-6.6, -3.4, lambda: _food_basket(p, *f.at(-6.6, -3.4), FOOD_TOMATO)),
            (3.0, -5.0, lambda: _mfire_man(p, f, 3.0, -5.0, (70, 92, 150))),
            (6.6, -2.6, lambda: _mfire_man(p, f, 6.6, -2.6, (236, 234, 226), facing=-1)),
        ]
    )
    return p.sprite()


# The ground of the dairy's parts (mega_dairy_tofu) has the middle of the cell at (22.5, 22.5):
# the big dairy stands with its anchor there.
DAIRY_MIDDLE = 22.5


def _dairy_hall(p: Painter, rng: random.Random) -> None:
    """The dairy hall, a storey and a half of whitewash with the dairy's blue trim: sash windows,
    blue doors with a fanlight under the blue board of the milk drop, a loft door in its gable,
    chimney stacks at its ends and a louvred ventilator on its ridge breathing steam."""
    c = DAIRY_MIDDLE
    u0, u1, v0, v1 = c - 15.0, c + 7.0, c + 2.6, c + 10.2
    wall, rise = 5.0, 2.8
    _dy_stack(p, u0 + 1.4, (v0 + v1) / 2, wall + rise - 1.0, 1.8)
    front, side = _dy_block(p, u0, u1, v0, v1, wall)
    long = u1 - u0
    for s in (1.6, 4.0, 6.4, 15.6, 18.0, 20.4):
        _dy_window(p, front, s, 1.3, 3.0)
    for s in (2.8, 5.2, 16.8, 19.2):
        _dy_louvre(p, front, s, 3.6, 4.5, 0.8)
    _dy_door(p, front, long / 2 - 1.2, long / 2 + 1.2, 2.8, fan=True)
    _dy_milk_sign(p, front, long / 2, 3.75, 2.6, 0.95)
    _dy_door(p, side, 2.0, 3.6, 2.6)
    _dy_window(p, side, 6.0, 1.3, 3.0, 1.0)
    r = TfRoof(u0, u1, v0, v1, wall, rise, 0.5, 0.4, True, 0.0, 0.0)
    _dy_roof(p, r, 1)
    g = Face(AIR_SITE, u1, v0, False)
    mid = (v1 - v0) / 2
    _pane(p, g, mid - 0.55, mid + 0.55, wall + 0.15, wall + 1.3, shade(WHITEWASH, 0.9))
    _pane(p, g, mid - 0.45, mid + 0.45, wall + 0.2, wall + 1.25, DAIRY_BLUE)
    _dy_stack(p, u1 - 1.4, (v0 + v1) / 2, wall + rise - 1.0, 1.8)
    vu, vv = (u0 + u1) / 2, (v0 + v1) / 2
    _dy_ventilator(p, vu, vv, wall + rise + 0.1)
    _tf_steam(p, vu, vv + 1.0, wall + rise + 1.8, 3.5, 1.2, random.Random(52), 0.6, 0.4)


def _dairy_cooling(p: Painter) -> None:
    """The cooling house: a low whitewashed room with a blue door and louvres, two upright milk
    tanks standing on its leaded roof behind a white rail."""
    c = DAIRY_MIDDLE
    u0, u1, v0, v1 = c + 8.5, c + 13.5, c + 2.0, c + 10.0
    wall = 2.8
    front, side = _dy_block(p, u0, u1, v0, v1, wall)
    _dy_door(p, front, 1.6, 3.4, 2.3)
    for s in (1.6, 6.4):
        _dy_louvre(p, side, s, 1.0, 2.0, 1.2)
    _dy_door(p, side, 3.4, 4.6, 2.2)
    _air_show(
        p,
        _air_block(u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12, wall, wall + 0.18, (150, 152, 158)),
    )
    for v in (v1 - 2.1, v0 + 2.1):
        _dy_tank(p, (u0 + u1) / 2, v, wall + 0.18, 5.4, 1.5)
    for a, b in (
        ((u0 + 0.1, v0 + 0.1), (u1 - 0.1, v0 + 0.1)),
        ((u1 - 0.1, v0 + 0.1), (u1 - 0.1, v1 - 0.1)),
    ):
        for t in _air_steps(0, 1, 5):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            _rod3(p, AIR_SITE, (*q, wall + 0.18), (*q, wall + 1.1), 0.05, WHITEWASH)
        _rod3(p, AIR_SITE, (*a, wall + 1.1), (*b, wall + 1.1), 0.07, WHITEWASH)


def _dairy_chimney(p: Painter, rng: random.Random) -> None:
    """The boiler's slender chimney of white glazed brick banded in blue, smoking thinly."""
    cu, cv = DAIRY_MIDDLE + 17.0, DAIRY_MIDDLE + 7.4
    _air_show(p, _air_prism(cu, cv, 0, 0.9, 1.0, 1.0, 8, DY_STONE))
    _air_show(p, _air_prism(cu, cv, 0.9, 13.0, 0.8, 0.52, 18, DY_CHIMNEY))
    for z, wide in ((11.4, 0.62), (12.4, 0.58)):
        _air_show(p, _air_prism(cu, cv, z, z + 0.32, wide, wide, 18, DAIRY_BLUE))
    _air_show(p, _air_prism(cu, cv, 13.0, 13.3, 0.66, 0.66, 18, DY_IRON))
    _dy_smoke(p, cu, cv, 13.4, rng)


def _dairy_stage(p: Painter) -> None:
    """The receiving stage where the farmers' carts are unloaded: a stone platform at the height
    of a cart's bed under a canopy of blue slates on white posts, a row of churns on it."""
    c = DAIRY_MIDDLE
    u0, u1, v0, v1 = c - 5.0, c + 5.0, c - 2.0, c + 2.0
    high = 1.05
    _air_show(p, _air_block(u0, u1, v0, v1, 0, high, DY_STONE))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        for s in _air_steps(0, long, max(2, round(long / 0.9))):
            _rod(p, face, (s, 0.02), (s, high - 0.02), 0.03, shade(DY_STONE, 0.8))
        _rod(p, face, (0, high - 0.06), (long, high - 0.06), 0.12, shade(DY_STONE, 1.08))
    for k in range(7):
        _dy_churn(p, u0 + 0.9 + 1.3 * k, v1 - 1.2, high, upside=k % 3 == 2)
    for k in range(4):
        _dy_churn(p, u0 + 1.5 + 2.2 * k, v0 + 0.8, high)
    for u in (u0 + 0.3, (u0 + u1) / 2, u1 - 0.3):
        _air_show(p, _air_block(u - 0.1, u + 0.1, v0 + 0.2, v0 + 0.4, high, high + 2.9, WHITEWASH))
    r = TfRoof(u0, u1, v0 + 0.2, v1, high + 2.9, 1.0, 0.4, 0.3, True, 0.0, 0.0)
    _dy_roof(p, r, 5, colour=DY_SLATE)


def _cow_yard(p: Painter, rng: random.Random) -> None:
    """A fenced yard of trodden earth with three cows in it and a water trough."""
    c = DAIRY_MIDDLE
    u0, u1, v0, v1 = c - 20.0, c - 10.5, c - 8.0, c + 1.0
    lay_ground(p, AIR_SITE, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], "mud", fray=0.4, seed=17)
    _dy_fence(p, (u0, v1), (u0, v0))
    _dy_fence(p, (u1, v1), (u0, v1))
    _air_show(p, _air_block(u0 + 1.0, u0 + 3.2, v1 - 1.4, v1 - 0.8, 0, 0.7, (130, 128, 122)))
    for u, v, facing in ((c - 17.5, c - 2.0, 1), (c - 13.2, c - 0.5, -1), (c - 15.0, c - 5.6, 1)):
        _dy_cow(p, u, v, facing)
    _dy_fence(p, (u1, v0), (u1, v1))
    _dy_fence(p, (u0, v0), (u1, v0))


def big_dairy() -> Sprite:
    """A dairy grown into a creamery of whitewash and dairy blue: a long hall of a storey and a
    half with sash windows, blue doors under the blue board of the milk drop and a louvred
    ventilator on its ridge breathing steam, a cooling house with two white milk tanks banded in
    blue on its roof, the boiler's slender white chimney, a receiving stage under a blue canopy
    lined with churns where a farmer's cart unloads, and three cows in a fenced yard."""
    rng = random.Random(1880)
    p, _ = site(60, 22)
    c = DAIRY_MIDDLE
    lay_yard(p, Frame(0, 0), [(-10, -12), (14, -12), (19, -2), (19, 12), (-10, 2)], "setts", 14)
    in_depth(
        [
            (17.0, 7.4, lambda: _dairy_chimney(p, rng)),
            (-4.0, 7.0, lambda: _dairy_hall(p, rng)),
            (11.0, 6.0, lambda: _dairy_cooling(p)),
            (0.0, 0.5, lambda: _dairy_stage(p)),
            (-15.0, -3.5, lambda: _cow_yard(p, rng)),
            (-1.0, -5.0, lambda: _dy_cart(p, c - 3.0, c - 4.6, 4, rng)),
            (7.0, -2.5, lambda: _dy_maid(p, c + 7.0, c - 2.5, -1, yoke=True)),
            (9.0, -7.0, lambda: _dy_churn(p, c + 9.0, c - 7.0)),
            (9.7, -7.6, lambda: _dy_churn(p, c + 9.7, c - 7.6, upside=True)),
        ]
    )
    return p.sprite()


def big_food_plant() -> Sprite:
    """A big cannery: a long cream cannery hall with a clerestory and a painted name board, a
    taller second hall turning its gabled front to the yard, and beside them the brick tin shop
    under its north lights where the cans are made, with bundles of bright tinplate at its door.
    Steel retorts steam in the yard; a belt carries a file of tins from the second hall over the
    yard towards the siding, where wagons of fruit and a van wait, a farm cart brings more, and
    behind it all stands a big water tank on a steel trestle, made and painted like a giant tin
    can."""
    p, f = site(62, 26)
    lay_yard(p, f, [(-22, -12), (13, -12), (20, -4), (20, 12), (-13, 12), (-22, 4)], "setts", 29)

    def fruit(on_bed) -> None:
        _food_fruit(p, on_bed, (FOOD_APPLE, FOOD_PEACH, FOOD_CHERRY))

    def siding() -> None:
        _sugar_siding(p, f.at(-15.0, -7.6), f.at(11.0, -7.6))

    in_depth(
        [
            (-17.0, 0.0, lambda: _food_can_shop(p, *f.at(-17.0, 0.0), 7, 7)),
            (-4.5, 6.0, lambda: _food_hall(p, *f.at(-4.5, 6.0), 17, 9, 9, 1, True)),
            (9.5, 4.6, lambda: _food_gable_hall(p, *f.at(9.5, 4.6), 9, 11, 10, False)),
            (17.2, 7.2, lambda: _food_tank(p, *f.at(17.2, 7.2), 1.1, 9)),
            (-20.0, 5.5, lambda: _food_tinplate(p, *f.at(-20.0, 5.5), 3)),
            (-13.0, -4.5, lambda: _food_tinplate(p, *f.at(-13.0, -4.5), 2)),
            (-3.0, -3.0, lambda: _retorts(p, f, -6.0, (-4.4, -2.2), 5.0)),
            (11.0, -3.0, lambda: _food_belt(p, f.at, (11.0, -1.0, 6.5), (11.0, -5.6, 3.6))),
            (-2.0, -7.6, siding),
            (
                -10.0,
                -7.6,
                lambda: _sugar_wagon(
                    p, *f.at(-10.0, -7.6), (FOOD_APPLE, FOOD_GREEN_APPLE, FOOD_PEACH)
                ),
            ),
            (-3.4, -7.6, lambda: _sugar_wagon(p, *f.at(-3.4, -7.6), (FOOD_PEACH, FOOD_CHERRY))),
            (4.0, -7.6, lambda: _food_van(p, *f.at(4.0, -7.6))),
            (15.0, -6.5, lambda: _food_cases(p, *f.at(15.0, -6.5), (2, 1), 1)),
            (-17.5, -6.0, lambda: _food_cart(p, *f.at(-18.5, -6.5), 3.4, 0.5, FOOD_SETTS, fruit)),
            (-12.0, -1.5, lambda: _food_basket(p, *f.at(-12.0, -1.5), FOOD_CHERRY)),
            (-10.6, -0.6, lambda: _food_basket(p, *f.at(-10.6, -0.6), FOOD_PEACH)),
            (-11.0, -2.6, lambda: _food_basket(p, *f.at(-11.0, -2.6), FOOD_APPLE)),
        ]
    )
    return p.sprite()


def big_sugar_refinery() -> Sprite:
    """A big sugar refinery: a long cream-brick block of six storeys, banded in caramel and windowed in white
    over a ground floor rendered white with blue shutters and a long blue name board, rises
    between two cream char-house towers, and the square stack of its boilers rises behind it
    banded in white. Beside it stands the white sugarloaf store; a striped blue-and-white awning
    shades the dispatch door, where loaves stand on a stepped stand, sacks wait and a dray is
    loaded, and before it a beet train stands at the siding by two long beet clamps."""
    p, f = site(76, 24)
    lay_yard(p, f, [(-22, -12), (-4, -12), (-4, 1), (-22, 1)], "earth", 31)
    lay_yard(p, f, [(-4, -12), (14, -12), (20, -4), (20, 12), (-4, 12)], "setts", 32)
    door = 6.5 / 9

    def block() -> None:
        main = _sugar_block(p, *f.at(-1.0, 5.7), 22, 9.4, 18, 7, (0.03, 0.62), False)
        _sugar_awning(p, main[0], main[1], (door - 0.06, door + 0.06), 14.2 * M, 1.7, 1.0)

    def loaves(on_bed) -> None:
        for w in (0.42, -0.3):
            for s in np.linspace(-1.2, 1.2, 5):
                _sugar_loaf(p, *on_bed(s + w * 0.3, w), 1.0 * M)

    def siding() -> None:
        _sugar_siding(p, f.at(-15.0, -7.6), f.at(8.0, -7.6))

    in_depth(
        [
            (-18.5, 0.5, lambda: _sugar_stack(p, *f.at(-18.5, 0.5), 52 * M)),
            (-15.5, 6.0, lambda: _sugar_char_house(p, *f.at(-15.5, 6.0), 6, 24)),
            (-1.0, 6.0, block),
            (13.0, 4.0, lambda: _sugar_char_house(p, *f.at(13.0, 4.0), 6, 22)),
            (13.0, -4.0, lambda: _sugar_store(p, *f.at(13.0, -4.0), 8, 7, 7)),
            (-12.0, -4.0, lambda: _sugar_beet(p, *f.at(-12.0, -4.0), 8, 3.0, 2.0)),
            (-16.0, -4.6, lambda: _sugar_beet(p, *f.at(-16.0, -4.6), 5, 2.6, 1.6)),
            (2.6, -1.8, lambda: _sugar_display(p, *f.at(2.6, -1.8), 3)),
            (7.0, -1.4, lambda: _sugar_bags(p, *f.at(7.0, -1.4), (2, 1))),
            (8.2, -3.0, lambda: _sugar_bags(p, *f.at(8.2, -3.0), (3, 2, 1))),
            (1.0, -4.2, lambda: _food_cart(p, *f.at(0.0, -4.2), 3.4, 0.3, SUGAR_GROUND, loaves)),
            (-2.0, -7.6, siding),
            *((u, -7.6, lambda u=u: _sugar_wagon(p, *f.at(u, -7.6))) for u in (-12.0, -5.5, 1.0)),
        ]
    )
    return p.sprite()


def big_meat_factory() -> Sprite:
    """A big meat works round a yard: two red-brick slaughter halls with tidy rows of
    round-headed windows under cream arches and slate roofs with louvred vents, the butcher's
    sign of a white ox head on an oxblood board hung from a bracket, cattle lairs of pens of
    brown steers under a long lair roof, a white-tiled cold store with insulated doors and two
    refrigerating plants on its roof, a loading dock with a meat wagon at it, and a siding with
    white refrigerator vans."""
    p, f = site(62, 26)
    lay_yard(p, f, [(-8, -12), (13, -12), (20, -4), (20, 1), (-8, 1)], "setts", 34)

    def hall() -> None:
        top = _meat_hall(p, *f.at(-6.0, 6.0), (18 * M, 8 * M, 9 * M), (1, 4))
        _butcher_sign(p, *_on_wall(top[0], top[1], 0.02, 1.6 * M))

    def siding() -> None:
        _works_siding(p, f.at(-6.0, -7.6), f.at(12.0, -7.6))

    in_depth(
        [
            (-6.0, 6.0, hall),
            (7.0, 4.2, lambda: _meat_hall(p, *f.at(7.0, 4.2), (7 * M, 12 * M, 9 * M), (1,))),
            (15.0, 3.0, lambda: _meat_cold_store(p, *f.at(15.0, 3.0), (8 * M, 8 * M, 9 * M), 2)),
            (-16.0, -5.0, lambda: _meat_lairs(p, *f.at(-21.0, -8.2), 2, (2, 1))),
            (8.0, -3.5, lambda: _meat_dock(p, *f.at(10.0, -3.4), 14)),
            (-1.5, -4.4, lambda: _meat_wagon(p, *f.at(-1.5, -4.4))),
            (3.0, -7.6, siding),
            (0.0, -7.6, lambda: _meat_van(p, *f.at(0.0, -7.6))),
            (7.5, -7.6, lambda: _meat_van(p, *f.at(7.5, -7.6))),
        ]
    )
    return p.sprite()


def big_sausage_maker() -> Sprite:
    """A smoked-meats works: on the street a pork butcher's house of two half-timbered storeys
    over its shop, the shop front in white tiles with windows of sausages and hams under red and
    pink awnings; behind it a curing hall of smoke-browned brick; two smokehouses with wood smoke
    seeping from their louvred lanterns and beech logs stacked before them; and a delivery yard
    behind a brick wall, entered through a gateway with the gilt pig standing on its iron arch,
    where a white meat wagon waits to be loaded and pink pigs root in a pen by their sty."""
    p, f = site(62, 24)
    lay_yard(p, f, [(-9, -5), (8, -5), (8, 4.5), (-9, 4.5)], "setts", 36)
    lay_yard(p, f, [(-9, 4.5), (19, 4.5), (19, 12), (-9, 12)], "earth", 37)
    pen = [(8.5, -4.5), (19.0, -4.5), (19.0, 3.5), (8.5, 3.5)]

    def pigs() -> None:
        near_left, near_right, far_right, far_left = (f.at(u, v) for u, v in pen)
        grounds.lay(p, [near_left, near_right, far_right, far_left], "mud", fray=0.4, seed=37)
        _fence(p, near_left, far_left, METRE)
        _fence(p, far_left, far_right, METRE)
        _craft_sty(p, *f.at(17.0, 2.0))
        _pig(p, *f.at(14.0, -0.5), BEAST, 1)
        _pig(p, *f.at(11.5, -2.5), BEAST, -1)
        _pig(p, *f.at(15.5, -3.5), BEAST, -1)
        _fence(p, near_left, near_right, METRE)
        _fence(p, near_right, far_right, METRE)

    def walls() -> None:
        _craft_street_wall(p, f.at(-9.0, -5.0), f.at(-2.5, -5.0))
        _craft_street_wall(p, f.at(2.5, -5.0), f.at(8.5, -5.0))
        _craft_pig_gate(p, *f.at(0.0, -5.0), 5, 3.0)

    in_depth(
        [
            (-3.0, 7.2, lambda: _craft_curing_hall(p, *f.at(-3.0, 7.2), 16 * M, 6 * M, 7 * M)),
            (9.0, 8.0, lambda: _craft_smokehouse(p, *f.at(9.0, 8.0), 7)),
            (14.0, 8.0, lambda: _craft_smokehouse(p, *f.at(14.0, 8.0), 7)),
            (9.0, 5.0, lambda: _craft_log_pile(p, *f.at(9.0, 5.0), 3.0 * M, 1.4 * M)),
            (14.0, 5.0, lambda: _craft_log_pile(p, *f.at(14.0, 5.0), 3.0 * M, 1.4 * M)),
            (13.5, -0.5, pigs),
            (-4.0, 0.5, lambda: _meat_wagon(p, *f.at(-4.0, 0.5))),
            (-15.0, 0.0, lambda: _craft_butcher_house(p, *f.at(-15.0, 0.0), 11 * M, 7 * M, 2)),
            (0.0, -5.0, walls),
        ]
    )
    return p.sprite()
