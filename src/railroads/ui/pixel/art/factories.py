"""The factory and the big factory, Victorian works of red brick under north-light roofs, each
taking half its cell and modelled in metres round its anchor so it can lie on either half or
stand turned (railroads.ui.pixel.art.half_works): rows of round-headed iron windows under cream
arches between pilasters, a saw of glazed teeth on the roof, a clock tower under a slate pyramid,
an engine house and its chimney, and a cinder yard of crated goods, sawn planks and girders. The
big factory grows round its yard: two halls at a right angle, the clock tower carrying the works'
water tank, a taller chimney and a siding with a van and an open wagon at the loading dock."""

import random

from railroads.ui.pixel.art.arms_and_rails import _cylinder, _face, _rod3
from railroads.ui.pixel.art.half_works import (
    brick_walls,
    crates,
    girders,
    in_depth,
    lay_yard,
    open_wagon,
    pilasters,
    planks,
    pyramid,
    sawtooth,
    siding,
    site,
    stack,
    van,
)
from railroads.ui.pixel.art.homes import Face, Frame, _hall, _pane, _rod
from railroads.ui.pixel.art.industry import DRESSING, MILL_BRICK, MILL_GLASS, MILL_SLATE
from railroads.ui.pixel.art.mega_fire import (
    _mfire_clock,
    _mfire_door,
    _mfire_dray,
    _mfire_man,
    _mfire_roof,
    _mfire_window,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE

M = METRE

FACTORY_GLASS: RGB = (150, 178, 196)
FACTORY_CRATE: RGB = (176, 138, 88)
FACTORY_PLANK: RGB = (204, 170, 118)
FACTORY_STEEL: RGB = (84, 90, 96)
FACTORY_DOOR: RGB = (60, 76, 64)
FACTORY_GILT: RGB = (214, 172, 66)
FACTORY_RUT: RGB = (72, 64, 58)


def _factory_hall(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eave: float,
    teeth: int,
    rng: random.Random,
    door: float | None = None,
) -> tuple[Face, Face]:
    """A red-brick works hall of two storeys on `block` up to `eave`: round-headed iron windows
    under cream arches in every bay between pilasters, cream string courses, a big arched loading
    door at `door` along its lit wall with a taking-in door and a hoist over it, and a
    north-light roof of `teeth` glazed teeth. Returns its lit and shaded walls."""
    u0, u1, v0, v1 = block
    floor = eave * 0.52
    lit, side = brick_walls(p, f, block, eave, MILL_BRICK, rng, DRESSING, (floor,))
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        bays = max(2, round(length / 2.6))
        bay = length / bays
        pilasters(p, face, [bay * k for k in range(bays + 1)], 0.6, eave - 0.3, MILL_BRICK)
        glass = MILL_GLASS if face.lit else shade(MILL_GLASS, 0.88)
        for k in range(bays):
            s = bay * (k + 0.5)
            if door is not None and face.lit and abs(s - door) < bay / 2:
                continue
            _mfire_window(p, face, s, bay * 0.56, 1.2, floor - 0.9, glass, DRESSING)
            _mfire_window(p, face, s, bay * 0.56, floor + 0.6, eave - 1.0, glass, DRESSING)
    if door is not None:
        _mfire_door(p, lit, door, 3.0, floor - 0.4, FACTORY_DOOR, DRESSING)
        _pane(p, lit, door - 0.8, door + 0.8, floor + 0.4, eave - 0.8, shade(DRESSING, 0.9))
        _pane(p, lit, door - 0.65, door + 0.65, floor + 0.5, eave - 0.9, FACTORY_DOOR)
        _rod(p, lit, (door, floor + 0.5), (door, eave - 0.9), 0.05, shade(FACTORY_DOOR, 0.6))
        beam = eave - 0.5
        _rod3(p, f, (u0 + door, v0, beam), (u0 + door, v0 - 1.8, beam), 0.22, (50, 46, 46))
        _rod3(
            p,
            f,
            (u0 + door, v0 - 1.6, beam),
            (u0 + door, v0 - 1.6, floor + 0.8),
            0.05,
            (40, 38, 38),
        )
        crates(p, f, u0 + door - 0.5, v0 - 2.1, (1,), FACTORY_CRATE, 1.0)
    sawtooth(p, f, block, eave, 2.8, teeth, MILL_SLATE, FACTORY_GLASS, MILL_BRICK, DRESSING, rng)
    return lit, side


def _clock_tower(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    high: float,
    rng: random.Random,
    tank: bool = False,
) -> None:
    """The works' clock tower of red brick on `block` up to `high`: cream quoins and bands,
    narrow round-headed windows up its stair, a clock on each face in view, and a slate pyramid
    with a gilt vane, or with `tank` an iron water tank riveted on its top instead."""
    u0, u1, v0, v1 = block
    lit, side = brick_walls(p, f, block, high, MILL_BRICK, rng, DRESSING, (high - 4.2,))
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        for s in (0.25, length - 0.25):
            _pane(p, face, s - 0.25, s + 0.25, 0.6, high, shade(DRESSING, 0.94), o=0.04)
        for z in (2.0, 5.4, 8.8):
            if z + 2.4 < high - 4.6:
                _mfire_window(p, face, length / 2, 0.9, z, z + 2.4, MILL_GLASS, DRESSING)
        _mfire_clock(p, face, length / 2, high - 2.2, 1.2)
    if not tank:
        apex = pyramid(
            p,
            f,
            (u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3),
            high,
            4.0,
            MILL_SLATE,
            shade(MILL_SLATE, 1.25),
        )
        u, v, z = apex
        _rod3(p, f, (u, v, z), (u, v, z + 2.0), 0.1, (50, 50, 56))
        _face(p, f, [(u, v, z + 2.0), (u + 1.2, v - 1.2, z + 1.7), (u, v, z + 1.4)], FACTORY_GILT)
        return
    _hall(p, f, (u0 - 0.4, u1 + 0.4, v0 - 0.4, v1 + 0.4), high, high + 0.4, DRESSING, DRESSING)
    middle = ((u0 + u1) / 2, (v0 + v1) / 2)
    r = (u1 - u0) / 2 + 0.2
    _cylinder(p, f, (*middle, high + 0.4), (*middle, high + 3.6), r, (64, 72, 76), cap=(56, 62, 66))
    for z in (high + 1.2, high + 2.4):
        _cylinder(p, f, (*middle, z), (*middle, z + 0.12), r + 0.04, (44, 50, 54), steps=16)
    _cylinder(p, f, (*middle, high + 3.6), (*middle, high + 4.4), r * 0.4, (64, 72, 76), r1=0.05)


def _engine_house(
    p: Painter, f: Frame, block: tuple[float, float, float, float], rng: random.Random
) -> None:
    """The engine house: tall round-headed windows lighting the engine inside, its door in the
    gable end and a slate roof."""
    u0, u1, v0, v1 = block
    eave = 5.6
    lit, side = brick_walls(p, f, block, eave, MILL_BRICK, rng, DRESSING)
    for s in ((u1 - u0) * 0.3, (u1 - u0) * 0.72):
        _mfire_window(p, lit, s, 1.3, 1.2, eave - 0.8, MILL_GLASS, DRESSING)
    deep = v1 - v0
    _mfire_door(p, side, deep / 2, 1.8, 3.2, FACTORY_DOOR, DRESSING)
    _mfire_window(p, side, deep / 2, 0.9, 3.9, eave - 0.4, MILL_GLASS, DRESSING)
    _mfire_roof(p, f, block, eave, 2.2, MILL_SLATE, MILL_BRICK, rng)


def _ruts(p: Painter, f: Frame, u: float, v0: float, v1: float) -> None:
    """The wheel ruts a cart track wears out of a loading door at `u`, from `v0` out to `v1`."""
    for du in (-0.75, 0.75):
        _rod3(p, f, (u + du, v0, 0.01), (u + du, v1, 0.01), 0.3, FACTORY_RUT)


def factory() -> Sprite:
    """A Victorian brick factory 24 by 10.5 m and two storeys high: rows of round-headed iron
    windows under cream brick arches between pilasters, a north-light roof of six glazed teeth,
    a stair tower at its end with a clock under a slate pyramid, an engine house with a tall
    round chimney smoking behind it, a big arched loading door with a hoist over it and a cart
    track worn out of it, and a cinder yard of crated goods, sawn planks and steel girders where a
    dray loads crates."""
    rng = random.Random(1851)
    p, f = site(60, 22)
    lay_yard(p, f, [(-12, -12), (12, -12), (14, -6), (14, 0), (-12, 0), (-14, -6)], "cinders", 7)
    lay_yard(p, f, [(13, 9.5), (17, 9.5), (17, 14), (13, 14)], "cinders", 8)
    hall = (-11.0, 13.0, 0.0, 10.5)
    door = 14.4

    def loads(bed: float) -> None:
        crates(p, f, -3.2, -8.45, (3, 2), FACTORY_CRATE, 0.85, bed)

    in_depth(
        [
            (18.2, 5.2, lambda: stack(p, f, 18.2, 5.2, 28.0, MILL_BRICK, DRESSING, rng, 0.75)),
            (-13.5, 2.75, lambda: _clock_tower(p, f, (-15.5, -11.0, 0.5, 5.0), 14.0, rng)),
            (1.0, 5.25, lambda: _factory_hall(p, f, hall, 8.8, 6, rng, door)),
            (15.0, 5.3, lambda: _engine_house(p, f, (13.0, 17.0, 2.4, 8.2), rng)),
            (3.4, -4.0, lambda: _ruts(p, f, hall[0] + door, -0.2, -8.0)),
            (-9.0, -5.0, lambda: crates(p, f, -9.5, -5.6, (3, 2, 1), FACTORY_CRATE)),
            (-12.0, -8.0, lambda: crates(p, f, -12.5, -8.4, (2, 1), shade(FACTORY_CRATE, 0.9))),
            (8.0, -7.8, lambda: planks(p, f, 6.0, -8.4, 5.5, 4, FACTORY_PLANK)),
            (11.0, -3.0, lambda: girders(p, f, 9.5, -4.6, 7.0, 4, FACTORY_STEEL)),
            (-1.0, -7.8, lambda: _mfire_dray(p, f, -3.5, -7.8, loads)),
            (-6.0, -2.4, lambda: _mfire_man(p, f, -6.0, -2.4, (70, 64, 60))),
            (5.6, -2.0, lambda: _mfire_man(p, f, 5.6, -2.0, (58, 66, 84), facing=-1)),
        ]
    )
    return p.sprite()


def big_factory() -> Sprite:
    """A big Victorian brick works round a yard: two red-brick halls of two storeys under
    north-light roofs set at a right angle, rows of round-headed iron windows under cream arches,
    an arched loading door with a hoist, a clock tower at the corner of the yard carrying the
    works' iron water tank, an engine house and a taller round chimney smoking, a siding along
    the front where a red van and an open wagon of crated goods stand at the buffers, and crates,
    planks and girders stacked in the yard of setts."""
    rng = random.Random(1866)
    p, f = site(64, 24)
    lay_yard(p, f, [(-20, -14), (12, -14), (12, 2), (-20, 2)], "setts", 9)
    lay_yard(p, f, [(-21, -6), (-12, -6), (-12, 10), (-21, 10)], "cinders", 10)
    hall_a = (-13.0, 10.0, 2.0, 10.6)
    hall_b = (10.0, 18.0, -8.4, 10.6)

    def loads(floor: float) -> None:
        crates(p, f, -3.6, -8.0, (4, 3), FACTORY_CRATE, 0.85, floor)

    in_depth(
        [
            (-16.5, 7.5, lambda: stack(p, f, -16.5, 7.0, 29.0, MILL_BRICK, DRESSING, rng, 1.1)),
            (-16.5, 0.0, lambda: _engine_house(p, f, (-19.5, -14.0, -3.5, 3.5), rng)),
            (-1.0, 6.5, lambda: _factory_hall(p, f, hall_a, 9.0, 6, rng, 8.6)),
            (14.0, 1.0, lambda: _factory_hall(p, f, hall_b, 9.0, 2, rng)),
            (7.6, -1.0, lambda: _clock_tower(p, f, (5.6, 9.6, -3.0, 1.0), 15.0, rng, tank=True)),
            (-4.0, -7.4, lambda: siding(p, f, -7.4, -16.0, 8.0)),
            (-9.0, -7.4, lambda: van(p, f, -10.5, -7.4, (150, 56, 44))),
            (-2.0, -7.4, lambda: open_wagon(p, f, -2.6, -7.4, (122, 96, 70), loads)),
            (-9.0, -3.0, lambda: crates(p, f, -9.5, -3.6, (3, 2, 1), FACTORY_CRATE)),
            (5.5, -3.5, lambda: crates(p, f, 4.5, -4.0, (2, 2), shade(FACTORY_CRATE, 0.9))),
            (1.5, -4.6, lambda: girders(p, f, -1.5, -5.0, 6.0, 3, FACTORY_STEEL)),
            (-2.0, -2.0, lambda: planks(p, f, -3.5, -2.6, 4.5, 4, FACTORY_PLANK)),
            (-6.5, -4.6, lambda: _mfire_man(p, f, -6.5, -4.6, (70, 64, 60))),
            (2.6, -2.6, lambda: _mfire_man(p, f, 2.6, -2.6, (58, 66, 84), facing=-1)),
        ]
    )
    return p.sprite()
