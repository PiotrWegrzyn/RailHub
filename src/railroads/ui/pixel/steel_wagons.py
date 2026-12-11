"""The steel goods wagons from 1931 on (railroads.ui.pixel.wagon_eras): ribbed mineral wagons
stained with rust, steel vans with a round emblem of what they carry, insulated vans, covered
hoppers with a window on their grain, tanks banded in their good's colour, containers, low wagons
for what is too big to box, and flat ones for vehicles.

A loaded van or hopper stands open on what it carries; an empty one is shut. Both have the good's
colour and name on them (railroads.ui.pixel.wagon_paint).

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

from collections.abc import Callable

from railroads.sim.goods import Good
from railroads.ui.pixel.classic_wagons import (
    AIRY,
    COLD,
    COVERED,
    MINERALS,
    STRONG,
    _cask_wagon,
    _stock_van,
    _strong_van,
    _vat_wagon,
    big_letters,
    doorway,
)
from railroads.ui.pixel.early_wagons import CARRIED, STAKED, stake_wagon
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.steel_parts import (
    ALONG,
    ALUMINIUM,
    HAIR,
    UP,
    data_panel,
    door_rails,
    emblem,
    far_body,
    low_edge,
    name_band,
    number_of,
    pressed_ends,
    running_gear,
    steel_door,
    steel_floor,
    steel_roof,
    steel_side,
    steel_walls,
)
from railroads.ui.pixel.wagon_bodies import (
    BRIGHT_IRON,
    IRONWORK,
    STEEL_FRAME,
    lengths,
    mixed,
    painted,
)
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_letters import lettering, width
from railroads.ui.pixel.wagon_loads import HERDS, LOADS, loaded
from railroads.ui.pixel.wagon_paint import Sign, faded, sign_of
from railroads.ui.pixel.wagon_shapes import (
    Bed,
    add,
    block,
    brace,
    drum,
    flat,
    heap,
    on_end,
    on_side,
    pick,
    roll,
    turned,
)
from railroads.ui.pixel.wagon_vehicles import VEHICLES, vehicles

WHITE: RGB = (240, 238, 230)
PALE: RGB = (232, 230, 220)

# Goods in bulk that go in covered hoppers, and how their heaps look.
BULK: dict[Good, tuple[RGB, ...]] = {
    Good.WHEAT: ((226, 182, 92), (240, 198, 108), (208, 162, 76)),
    Good.RICE: ((246, 240, 218), (232, 224, 196), (250, 246, 232)),
    Good.SOYBEANS: ((214, 200, 124), (196, 180, 104), (226, 214, 142)),
    Good.MAIZE: ((250, 202, 64), (238, 180, 44), (252, 216, 96)),
    Good.SALT: ((246, 248, 252), (228, 234, 244), (214, 222, 236)),
    Good.CEMENT: ((186, 186, 182), (168, 168, 166), (200, 200, 194)),
    Good.FERTILISER: ((226, 212, 164), (206, 194, 142), (238, 226, 184)),
}
FRUIT = AIRY - {Good.MILK}

# The tanks: their shell, the band round their middle, and the ink on it.
TANKS: dict[Good, tuple[RGB, RGB, RGB]] = {
    Good.OIL: ((62, 60, 66), (196, 62, 48), WHITE),
    Good.FUEL: ((206, 204, 196), (214, 168, 40), (70, 44, 24)),
    Good.GAS: ((226, 230, 232), (52, 108, 176), WHITE),
    Good.CHEMICALS: ((128, 150, 86), (236, 206, 70), (40, 38, 36)),
    Good.MILK: ((236, 240, 242), (58, 112, 186), WHITE),
    Good.JUICE: ((238, 170, 84), (226, 96, 34), WHITE),
    Good.BEER: ((216, 156, 72), (134, 62, 30), (255, 226, 160)),
    Good.WINE: ((150, 62, 78), (96, 26, 44), (244, 214, 160)),
    Good.SOY_SAUCE: ((132, 84, 62), (186, 50, 42), (250, 226, 170)),
}

# All that goes by these wagons.
STEEL_GOODS = CARRIED | VEHICLES

# Half how wide a steel van's door opens.
DOOR = 0.08

type Builder = Callable[[Model, Good, bool, Era, RGB], None]


def steel_wagon(m: Model, good: Good, full: bool, e: Era, part: str = "") -> None:
    """A steel wagon for a good, loaded or empty; a plane wagon carries one `part` of the planes."""
    if good in VEHICLES:
        _vehicle_wagon(m, good, full, e, part)
        return
    _builder(good, e)(m, good, full, e, faded(good, 0.14))


def _builder(good: Good, e: Era) -> Builder:
    special = SPECIAL[e.generation].get(good)
    if special is not None:
        return special
    for goods, build in (
        (MINERALS, _mineral_wagon), (TANKS, _tank_wagon), (BULK, _covered_hopper), (COVERED, _steel_van), (COLD | FRUIT, _cold_van),
        (STRONG, _strong_van), (HERDS, _stock_van), (STAKED, stake_wagon),
    ):  # fmt: skip
        if good in goods:
            return build
    return _low_wagon


# Open wagons ----------------------------------------------------------------------------------


def _mineral_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A steel mineral wagon: ribbed sides flaking with rust, a pair of flap doors in each, its
    name in big letters, a white stripe showing the end that tips open, and its number on a black
    panel."""
    h, wide = e.half, e.wide
    body = mixed(paint, (126, 126, 128), 0.22)
    running_gear(m, e, h)
    z0, top = e.floor, e.floor + 0.102
    steel_walls(m, h, wide, (z0, top), body, full, 0.05)
    if keeping_fine():
        door, dark = h / 3 - 0.012, shade(body, 0.6)
        painted(
            m,
            [
                (-door, door, z0 + 0.008, top - 0.018, dark),
                (-door + ALONG, door - ALONG, z0 + 0.008 + UP, top - 0.018 - UP, shade(body, 1.05)),
                (-HAIR, HAIR, z0 + 0.008, top - 0.018, dark),
                *((u, u + HAIR * 12, z0 + 0.004, z0 + 0.02, IRONWORK) for u in (-door * 0.7, -door * 0.3, door * 0.25, door * 0.65)),
            ],
            wide,
            0.0018,
        )  # fmt: skip
        for out in (1.0, -1.0):
            brace(
                m,
                (out * (h - 0.07), z0 + 0.006),
                (out * (h - 0.012), top - 0.01),
                0.0088,
                out * (wide + 0.0024),
                out,
                WHITE,
            )
        big_letters(m, sign_of(good), h, (z0 + top) / 2 + 0.006, wide + 0.0028)
        data_panel(m, number_of(good, 3), (-h + 0.036, z0 + 0.0215), wide, body)
    if full:
        loaded(m, good, Bed(h - 0.0115, wide - 0.0075, top - 0.0015))


def _low_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A low-sided steel wagon with the load standing over its drop sides, its name along them."""
    h, wide, sign = e.half, e.wide, sign_of(good)
    running_gear(m, e, h)
    z0, top = e.floor, e.floor + 0.046
    steel_walls(m, h, wide, (z0, top), paint, full, 0.06)
    if keeping_fine():
        middle = (z0 + top) / 2 + 0.001
        half = (width(sign.name, True, True) / 2 + 2) * ALONG
        painted(m, [(-half, half, z0 + 0.004, top - 0.006, shade(paint, 0.74))], wide, 0.0018)
        lettering(m, sign.name, (0.0, middle), wide + 0.0024, sign.ink, block=True, bold=True)
        for out in (1.0, -1.0):
            for u in (-h / 3, h / 3):
                on_side(
                    m,
                    (u - 0.003, u + 0.003),
                    (z0 + 0.002, top - 0.002),
                    out * (wide + 0.0024),
                    out,
                    shade(paint, 1.4),
                )
                on_side(
                    m,
                    (u - 0.003, u + 0.003),
                    (top - 0.01, top - 0.006),
                    out * (wide + 0.0028),
                    out,
                    IRONWORK,
                )
        data_panel(m, number_of(good), (-h + 0.04, middle), wide, paint)
    if full:
        loaded(m, good, Bed(h - 0.0115, wide - 0.0075, top - 0.0015))


# Covered vans ---------------------------------------------------------------------------------


def _far_opening(m: Model, good: Good, half: float, wide: float, z: tuple[float, float]) -> None:
    load, (z0, z1) = LOADS[good], z
    middle = (z0 + z1) / 2
    with m.coarse():
        m.box((-half, half), (-wide - 0.001, wide + 0.001), (z0 + 0.008, middle), load.color)
        m.box(
            (-half, half),
            (-wide - 0.001, wide + 0.001),
            (middle, z1 - 0.01),
            load.top or load.color,
        )


def _steel_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A steel van: ribbed sides with a broad band round them and the good's name on it in big
    letters, its picture in a round emblem, pressed ends, a running board along the roof and a
    sliding door, drawn back on a loaded one from what is stacked inside."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    running_gear(m, e, e.half)
    z = z0, z1 = (e.floor + 0.002, e.top)
    roof, crown = mixed((146, 148, 150), paint, 0.16), z1 + 0.017
    far_body(m, h, wide, z, paint, roof, crown)
    board = sign.board or shade(paint, 0.68)
    band = (z0 + (z1 - z0) * 0.36, z1 - 0.016)
    with m.coarse():
        for span in ((-h, -DOOR), (DOOR, h)):
            m.box(span, (-wide - 0.001, wide + 0.001), band, board)
    if full:
        _far_opening(m, good, DOOR, wide, z)
    if not keeping_fine():
        return
    for a, b in ((-h, -DOOR), (DOOR, h)):
        steel_side(m, (a, b), z, wide, paint, 0.056, 0.7)
        edge = shade(board, 1.5 if sum(board) < 300 else 0.7)
        painted(
            m,
            [
                (a, b, band[0], band[1], board),
                (a, b, band[0] - UP * 1.6, band[0] - UP * 1.6 + HAIR, edge),
                (a, b, band[1] + UP * 0.7, band[1] + UP * 0.7 + HAIR, edge),
            ],
            wide,
            0.0018,
        )
    for out in (1.0, -1.0):
        span = (-h + 0.006, -DOOR - 0.004) if out > 0 else (DOOR + 0.004, h - 0.006)
        name_band(m, sign, span, band, wide, out)
    data_panel(m, number_of(good), (-h + 0.036, z0 + 0.024), wide, paint)
    pressed_ends(m, h, wide, z, paint)
    if full:
        doorway(m, good, DOOR, wide, z, paint)
        steel_door(
            m,
            (DOOR + 0.002, min(3 * DOOR + 0.002, h - 0.004)),
            (z0 + 0.004, z1 - 0.006),
            wide,
            paint,
        )
    else:
        at = ((DOOR + h) / 2, (band[0] + band[1]) / 2 - 0.004)
        emblem(m, good, at, 0.0365, wide, edge_of(board))
        for out in (1.0, -1.0):
            on_side(m, (-DOOR, DOOR), z, out * wide, out, shade(paint, 0.7))
        steel_door(
            m, (-DOOR + 0.001, DOOR - 0.001), (z0 + 0.004, z1 - 0.006), wide, shade(paint, 1.08)
        )
    door_rails(m, (-DOOR, h - 0.003), (z0 + 0.003, z1 - 0.003), wide, DOOR)
    steel_roof(m, h, wide, (z1, crown), roof)


def edge_of(board: RGB) -> RGB:
    """What outlines a thing on a board: dark on a pale one, pale on a dark."""
    return shade(board, 0.55) if sum(board) > 380 else WHITE


def _cold_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """An insulated van with a thick hinged door: white, banded in its good's colour, for meat, fish
    and milk foods, and painted as bright as what it carries for fruit, a round emblem on its
    side and ice hatches at both ends of its roof."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    fruit = good in FRUIT
    vivid = mixed(paint, LOADS[good].top or LOADS[good].color, 0.45)
    body = mixed(PALE, vivid, 0.08) if not fruit else shade(vivid, 1.08)
    stripe = vivid if not fruit else PALE
    running_gear(m, e, e.half)
    z = z0, z1 = (e.floor + 0.002, e.top)
    roof, crown = mixed((214, 214, 208), paint, 0.06), z1 + 0.019
    far_body(m, h, wide, z, body, roof, crown)
    foot, head = (z0 + 0.01, z0 + 0.034), (z1 - 0.024, z1 - 0.008)
    with m.coarse():
        m.box((-h, h), (-wide - 0.001, wide + 0.001), (z0 + 0.004, z0 + 0.04), stripe)
    if full:
        _far_opening(m, good, DOOR, wide, z)
    if not keeping_fine():
        return
    spans = ((-h, -DOOR), (DOOR, h))
    for a, b in spans:
        for out in (1.0, -1.0):
            on_side(m, (a, b), z, out * wide, out, body)
        seams = [
            (u, u + HAIR, z0, z1, shade(body, 0.86))
            for u in (a + (b - a) * k / 5 for k in range(1, 5))
        ]
        painted(
            m,
            [
                *seams, (a, b, z0, z0 + 0.0055, shade(body, 0.7)), (a, b, *foot, stripe), (a, b, foot[1] + UP, foot[1] + UP + HAIR, stripe),
                (a, b, *head, stripe), (a, a + HAIR, z0, z1, shade(body, 0.66)), (b - HAIR, b, z0, z1, shade(body, 0.66)),
            ],
            wide,
            0.0006,
        )  # fmt: skip
    ink = sign.ink if sign.board or fruit else shade(vivid, 0.7)
    for out in (1.0, -1.0):
        span = (-h + 0.004, -DOOR - 0.004) if out > 0 else (DOOR + 0.004, h - 0.004)
        name_band(m, Sign(sign.name, ink), span, (foot[1] + 0.004, head[0]), wide, out)
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), z, out, shade(body, 0.97))
        on_end(m, end + out * 0.0005, (-wide, wide), foot, out, stripe)
        for v in (-wide, -0.0022, wide - 0.0045):
            on_end(m, end + out * 0.0009, (v, v + 0.0045), z, out, shade(body, 0.78))
        side = out * (wide - 0.027)
        for k in range(5):
            low = z0 + 0.012 + (z1 - z0 - 0.024) * k / 4
            block(
                m,
                tuple(sorted((end, end + out * 0.005))),
                tuple(sorted((side, side + out * 0.02))),
                (low, low + 0.0028),
                BRIGHT_IRON,
            )
    if full:
        doorway(m, good, DOOR, wide, z, body)
        _thick_door(m, (DOOR + 0.001, min(3 * DOOR, h - 0.004)), z, wide, body, True)
    else:
        emblem(
            m,
            good,
            ((DOOR + h) / 2, (foot[1] + head[0]) / 2 + 0.002),
            0.034,
            wide,
            shade(vivid, 0.8),
        )
        for out in (1.0, -1.0):
            on_side(m, (-DOOR, DOOR), z, out * wide, out, shade(body, 0.8))
        _thick_door(m, (-DOOR + 0.001, DOOR - 0.001), z, wide, body, False)
    steel_roof(m, h, wide, (z1, crown), roof)
    for u in (-h + 0.04, h - 0.04):
        for v in (-0.04, 0.04):
            high = crown - 0.0015
            block(
                m,
                (u - 0.02, u + 0.02),
                (v - 0.0175, v + 0.0175),
                (high - 0.008, high + 0.005),
                shade(roof, 0.82),
                shade(roof, 1.08),
            )
            flat(
                m,
                (u - 0.0025, u + 0.0025),
                (v - 0.0175, v + 0.0175),
                high + 0.0054,
                shade(roof, 0.62),
            )


def _thick_door(
    m: Model, span: tuple[float, float], z: tuple[float, float], wide: float, body: RGB, open_: bool
) -> None:
    """A cold van's thick door on strap hinges, shut with a lever, or swung back against the side."""
    (a, b), (z0, z1) = span, z
    low, high = z0 + 0.004, z1 - 0.006
    patches = [
        (a, b, low, high, shade(body, 0.5)),
        (a + ALONG, b - ALONG, low + UP, high - UP, shade(body, 0.92 if open_ else 1.06)),
    ]
    if open_:
        patches.append((a + 0.012, b - 0.012, low + 0.014, high - 0.014, shade(body, 0.76)))
        patches.append(
            (
                a + 0.012 + ALONG,
                b - 0.012 - ALONG,
                low + 0.014 + UP,
                high - 0.014 - UP,
                shade(body, 0.96),
            )
        )
    for k in range(3):
        at = low + (high - low) * (0.14 + 0.36 * k)
        c, d = (a, a + 0.014) if open_ else (a, a + (b - a) * 0.5)
        patches.append((c, d, at - UP * 0.5, at + UP * 0.5, shade(IRONWORK, 1.1)))
    if not open_:
        middle = (low + high) / 2
        patches.append((b - 0.016, b - 0.016 + HAIR, low + 0.012, high - 0.012, IRONWORK))
        patches.append((b - 0.024, b - 0.012, middle, middle + HAIR, BRIGHT_IRON))
    painted(m, patches, wide, 0.0026)


# Covered hoppers ------------------------------------------------------------------------------


def _covered_hopper(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A covered hopper for what is poured: a ribbed steel body whose ends slope in over the wheels
    down to the chutes under its middle, a long window showing how high it is filled, its name
    and emblem over it, and three hatches along the roof, open over the heap when it is loaded."""
    h, wide, sign = e.half - 0.002, e.wide, sign_of(good)
    body = mixed(paint, (196, 194, 186), 0.3)
    running_gear(m, e, e.half)
    top, crown = e.top - 0.006, e.top + 0.008
    roof = mixed((168, 168, 164), paint, 0.2)
    waist, low = e.floor + 0.05, e.floor - 0.012
    lean, foot = h - 0.016, h * 0.46
    grain = BULK[good]
    hatches = (-h * 0.56, 0.0, h * 0.56)
    with m.coarse():
        m.box((-lean, lean), (-wide, wide), (waist, top), body)
        m.box((-foot - 0.05, foot + 0.05), (-wide, wide), (low + 0.02, waist), shade(body, 0.94))
        m.box((-lean, lean), (-wide * 0.9, wide * 0.9), (top, crown), roof)
        if full:
            for u in hatches:
                m.box((u - 0.045, u + 0.045), (-0.045, 0.045), (crown, crown + 0.018), grain[0])
            m.box(
                (-h * 0.5, h * 0.5),
                (-wide - 0.001, wide + 0.001),
                (waist + 0.002, waist + 0.026),
                grain[0],
            )
    if not keeping_fine():
        return
    for u in (-h + 0.005, h - 0.005):
        for v in (-wide + 0.008, wide - 0.008):
            block(
                m,
                (u - 0.003, u + 0.003),
                (v - 0.003, v + 0.003),
                (e.floor - 0.002, top - 0.004),
                IRONWORK,
                BRIGHT_IRON,
            )
    for a, b in ((-h, -h + 0.04), (-h + 0.04, -h + 0.075), (h - 0.075, h - 0.04), (h - 0.04, h)):
        for side in ((-wide + 0.006, 0.0), (0.0, wide - 0.006)):
            flat(m, (a, b), side, e.floor + 0.0005, shade(STEEL_FRAME, 1.1))
    _hopper_shell(m, (lean, foot), (low, waist, top), wide, body)
    bays = lengths(-lean, lean, 2 * lean / 3 + 1e-6)
    glass = (waist + 0.006, waist + 0.006 + UP * 4)
    for bay, (a, b) in enumerate(bays):
        _level_glass(m, (a + 0.014, b - 0.014), glass, wide, body, grain if full else None, bay)
    board = (glass[1] + UP * 2, top - UP * 1.5)
    ink = Sign(sign.name, _dark_or_light(body))
    for out in (1.0, -1.0):
        a, b = bays[0] if out > 0 else bays[2]
        name_band(m, ink, (a + 0.002, b - 0.002), board, wide, out)
    middle, badge = (bays[2][0] + bays[2][1]) / 2, (board[0] + board[1]) / 2
    emblem(m, good, (middle, badge + 0.001), 0.0285, wide, shade(body, 0.55))
    data_panel(m, number_of(good), (0.0, waist - 0.02), wide - 0.002, body)
    steel_roof(m, lean, wide - 0.004, (top, crown), roof, 0.075)
    for u in hatches:
        _hatch(m, u, crown, roof, grain if full else None)


def _level_glass(
    m: Model,
    span: tuple[float, float],
    z: tuple[float, float],
    wide: float,
    body: RGB,
    grain: tuple[RGB, ...] | None,
    seed: int,
) -> None:
    """A long window in a hopper's sides: what is in it up to the top of the glass, or the dark."""
    (a, b), (z0, z1) = span, z
    patches = [
        (a, b, z0 - UP, z1 + UP * 0.6, shade(body, 0.5)),
        (a + ALONG, b - ALONG, z0, z1 - UP * 0.6, grain[0] if grain else (54, 60, 70)),
    ]
    for n in range(7 if grain else 2):
        u = a + ALONG * 2 + (b - a - ALONG * 6) * (n + roll(seed, n)) / (7 if grain else 2)
        level = z0 + UP * (int(3 * roll(seed, n, 1)) if grain else 2)
        tint = pick(grain, seed, n, 3) if grain else (112, 126, 142)
        patches.append((u, u + ALONG * (2 if grain else 5), level, level + HAIR, tint))
    painted(m, patches, wide, 0.002)


def _dark_or_light(color: RGB) -> RGB:
    return (52, 46, 44) if sum(color) > 400 else WHITE


def _hopper_shell(
    m: Model, ends: tuple[float, float], z: tuple[float, float, float], wide: float, body: RGB
) -> None:
    """A hopper's two sides, upright down to their waist and sloping in at both ends under it to the
    chutes, ribbed, with the slopes at its ends."""
    (lean, foot), (low, waist, top) = ends, z
    for a, b in lengths(-lean, lean, 2 * lean / 3 + 1e-6):
        steel_side(m, (a, b), (waist, top), wide, body, 0.05, 0.6)
    under_: list[tuple[float, float]] = [
        (-lean, waist),
        (lean, waist),
        (foot + 0.02, low + 0.016),
        (-foot - 0.02, low + 0.016),
    ]
    for out in (1.0, -1.0):
        side: list[Vec3] = [(u, out * wide, c) for u, c in under_]
        add(m, side, shade(body, 0.86), (0, out, 0))
        for k in range(1, 8):
            u = -lean + 2 * lean * k / 8
            reach = waist - (waist - low - 0.016) * min(1.0, (lean - abs(u)) / (lean - foot - 0.02))
            on_side(m, (u, u + HAIR), (reach, waist), out * (wide + 0.0006), out, shade(body, 1.2))
    for out in (1.0, -1.0):
        end = out * lean
        on_end(m, end, (-wide, wide), (waist, top), out, shade(body, 0.96))
        for v in (-wide, -wide * 0.34, wide * 0.34 - 0.004, wide - 0.004):
            on_end(m, end + out * 0.0005, (v, v + 0.004), (waist, top), out, shade(body, 1.2))
        slope: list[Vec3] = [
            (end, -wide, waist),
            (end, wide, waist),
            (out * (foot + 0.02), wide, low + 0.016),
            (out * (foot + 0.02), -wide, low + 0.016),
        ]
        add(m, slope, shade(body, 0.6), (out * 0.5, 0, -0.86))
        side = out * (wide - 0.03)
        for k in range(6):
            at = waist - 0.04 + (top - waist + 0.034) * k / 5
            block(
                m,
                tuple(sorted((end, end + out * 0.006))),
                tuple(sorted((side, side + out * 0.02))),
                (at, at + 0.0026),
                BRIGHT_IRON,
            )
    for u in (-foot * 0.5, foot * 0.5):
        block(
            m,
            (u - 0.04, u + 0.04),
            (-0.036, 0.036),
            (low - 0.004, low + 0.017),
            shade(body, 0.6),
            shade(body, 0.8),
        )
        block(m, (u - 0.03, u + 0.03), (-0.028, 0.028), (low - 0.014, low - 0.004), IRONWORK)


def _hatch(m: Model, u: float, high: float, roof: RGB, grain: tuple[RGB, ...] | None) -> None:
    """A hatch in a hopper's roof: shut, or its lid laid back on the roof beside the heap that shows
    in it."""
    half, deep = 0.042, 0.04
    rim = (high - 0.004, high + 0.0065)
    if grain is None:
        block(
            m,
            (u - half, u + half),
            (-deep, deep),
            rim,
            shade(roof, 0.74),
            shade(roof, 1.16),
            tile=0.05,
        )
        for v in (-deep * 0.5, deep * 0.5):
            flat(
                m,
                (u - half + 0.006, u + half - 0.006),
                (v - 0.0024, v + 0.0024),
                rim[1] + 0.0004,
                IRONWORK,
            )
        return
    block(
        m, (u - half, u + half), (-deep, deep), rim, shade(roof, 0.74), shade(roof, 0.5), tile=0.05
    )
    heap(
        m,
        Bed(half - 0.003, deep - 0.003, rim[1] - 0.001, u),
        0.019,
        grain,
        0.015,
        0.18,
        int((u + 1) * 99),
    )
    lid = (u + half + 0.002, u + half + 0.03)
    block(
        m,
        lid,
        (-deep, deep),
        (rim[0] + 0.003, rim[1]),
        shade(roof, 0.7),
        shade(roof, 1.2),
        tile=0.05,
    )


# Tanks ----------------------------------------------------------------------------------------


def _tank_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A welded steel tank on cradles, banded round its middle in its good's colour with its name on
    the band, its picture by it, a walkway along the top with a ladder down each side, and a
    dome, its lid shut and a red seal on it when it is loaded, thrown open when it is empty."""
    h, wide = e.half, e.wide
    shell, band, ink = TANKS[good]
    sign = sign_of(good)
    running_gear(m, e, h)
    z = e.floor
    r = min(wide - 0.018, (e.top + 0.004 - z) / 2)
    half, middle = h - 0.016, z + 0.005 + r
    crown = middle + r
    belt = (width(sign.name, False, True) / 2 + 3) * ALONG
    with m.coarse():
        for a, b, tint in ((-half, -belt, shell), (-belt, belt, band), (belt, half, shell)):
            m.box((a, b), (-r, r), (z + 0.006, middle + r * 0.62), tint)
            m.box((a, b), (-r * 0.7, r * 0.7), (middle, crown), shade(tint, 1.06))
        m.box((-0.028, 0.028), (-0.026, 0.026), (crown - 0.008, crown + 0.013), shade(shell, 1.1))
    if not keeping_fine():
        return
    low_edge(m, h, wide, z + 0.0012, shade(STEEL_FRAME, 1.1))
    steel_floor(m, h - 0.001, wide - 0.004, z + 0.0012, (96, 92, 90))
    cut = half - 0.045
    profile = [(r * 0.62, -half), (r * 0.92, -half + 0.008), (r, -half + 0.02), (r, -cut - 0.0012), (r, -cut + 0.0012), (r, -belt), (r, belt),
               (r, cut - 0.0012), (r, cut + 0.0012), (r, half - 0.02), (r * 0.92, half - 0.008), (r * 0.62, half)]  # fmt: skip
    seam, cap = shade(shell, 0.74), shade(shell, 1.05)
    bands = (cap, cap, shell, seam, shell, band, shell, seam, shell, cap, cap)
    near = r * drum(m, (0.0, 0.0, middle), profile, bands, shade(shell, 0.96))
    lettering(m, sign.name, (0.0, middle), near + 0.001, ink, bold=True)
    for u in (-half + 0.05, half - 0.05, -belt - 0.02, belt + 0.02):
        for side in ((0.018, wide - 0.014), (-wide + 0.014, -0.018)):
            block(
                m, (u - 0.006, u + 0.006), side, (z, z + 0.02), STEEL_FRAME, shade(STEEL_FRAME, 1.4)
            )
    _tank_badge(m, good, ((belt + cut) / 2, middle), near, shell)
    data_panel(m, number_of(good), (-(belt + cut) / 2 - 0.006, middle), near - 0.0012, shell)
    for a, b in lengths(-half * 0.6, half * 0.6, 0.05):
        for v in (-0.0175, 0.0115):
            block(
                m,
                (a, b),
                (v, v + 0.006),
                (crown + 0.0016, crown + 0.0038),
                shade(ALUMINIUM, 0.7),
                ALUMINIUM,
            )
    turned(m, (0.0, 0.0, crown - 0.005), ((0.0245, 0.0), (0.0245, 0.0125), (0.0175, 0.017)), (shade(shell, 0.94), shade(shell, 1.1)),
           sides=12, top=shade(shell, 1.16) if full else (36, 32, 32))  # fmt: skip
    if full:
        turned(
            m,
            (0.0, 0.0, crown + 0.0118),
            ((0.0085, 0.0), (0.0085, 0.0045)),
            ((214, 56, 46),),
            sides=8,
            top=(236, 92, 74),
        )
    else:
        for way in (1.0, -1.0):
            lid: list[Vec3] = [(-0.0125, way * 0.0006 - 0.017, crown + 0.012), (0.0125, way * 0.0006 - 0.017, crown + 0.012),
                               (0.0125, way * 0.0006 - 0.017, crown + 0.034), (-0.0125, way * 0.0006 - 0.017, crown + 0.034)]  # fmt: skip
            add(m, lid, shade(shell, 1.1), (0, way, 0))
    for out in (1.0, -1.0):
        at = -out * (belt + 0.018)
        for du in (-0.008, 0.008):
            on_side(
                m,
                (at + du, at + du + HAIR),
                (z, crown - 0.002),
                out * (r + 0.004),
                out,
                BRIGHT_IRON,
            )
        for k in range(7):
            low = z + 0.006 + (crown - z - 0.016) * k / 6
            on_side(
                m, (at - 0.008, at + 0.008), (low, low + HAIR), out * (r + 0.0043), out, BRIGHT_IRON
            )


def _tank_badge(m: Model, good: Good, at: tuple[float, float], near: float, shell: RGB) -> None:
    emblem(m, good, at, 0.0245, near - 0.0028, edge_of(shell))


# Containers -----------------------------------------------------------------------------------


def _container_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A flat wagon for containers: two boxes lashed down on a loaded one, the bare deck with its
    chains on an empty one."""
    h, wide = e.half, e.wide
    running_gear(m, e, h, mixed(STEEL_FRAME, paint, 0.3))
    z = e.floor + 0.003
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z - 0.008, z), shade(paint, 0.8))
    if keeping_fine():
        low_edge(m, h, wide, z, shade(paint, 0.9))
        steel_floor(m, h - 0.001, wide - 0.004, z - 0.0005, (120, 96, 74))
        for u in (-h * 0.9, -h * 0.08, h * 0.08, h * 0.9):
            for v in (-wide + 0.012, wide - 0.012):
                block(
                    m,
                    (u - 0.005, u + 0.005),
                    (v - 0.005, v + 0.005),
                    (z, z + 0.005),
                    (214, 170, 60),
                    (240, 200, 90),
                )
    if full:
        for k in range(2):
            middle = (k - 0.5) * h
            container(
                m, good, (middle - h / 2 + 0.008, middle + h / 2 - 0.008), z + 0.003, e, paint
            )


def container(
    m: Model, good: Good, span: tuple[float, float], z: float, e: Era, paint: RGB
) -> None:
    """A container of the 1930s: a panelled wooden box with a low arched roof, doors in its ends and
    lifting eyes, lettered with its good and its picture."""
    (a, b), wide, sign = span, e.wide - 0.006, sign_of(good)
    top = e.top + 0.002
    body, roof = shade(paint, 1.06), mixed((206, 200, 186), paint, 0.2)
    with m.coarse():
        m.box((a, b), (-wide, wide), (z, top), body)
        m.box((a, b), (-wide, wide), (top, top + 0.012), roof)
    if not keeping_fine():
        return
    dark, light = shade(body, 0.6), shade(body, 1.34)
    for out in (1.0, -1.0):
        on_side(m, span, (z, top), out * wide, out, body)
    count = 6
    patches = [(a, b, z, z + UP, dark), (a, b, top - UP * 1.4, top, light)]
    for k in range(count + 1):
        u = min(max(a + (b - a) * k / count, a), b - HAIR)
        patches.append((u, u + HAIR, z, top, light if k in (0, count) else shade(body, 0.8)))
    painted(m, patches, wide, 0.0006)
    middle = (a + b) / 2
    for out in (1.0, -1.0):
        name_band(m, sign, (a + 0.004, b - 0.004), (z + 0.066, top - 0.004), wide, out)
    _wide_emblem(m, good, (middle, z + 0.036), wide, edge_of(body))
    for end, out in ((b, 1.0), (a, -1.0)):
        on_end(m, end, (-wide, wide), (z, top), out, shade(body, 0.96))
        for v in (-wide, -0.002, wide - 0.004):
            on_end(m, end + out * 0.0006, (v, v + 0.004), (z, top), out, dark)
        for at in (z + 0.03, top - 0.03):
            on_end(m, end + out * 0.0009, (-0.03, 0.03), (at, at + 0.0026), out, BRIGHT_IRON)
    start = len(m.faces)
    steel_roof(m, (b - a) / 2 - 0.002, wide, (top, top + 0.011), roof, 0.08)
    m.move(start, middle, 0.0)


def _wide_emblem(m: Model, good: Good, at: tuple[float, float], wide: float, ring: RGB) -> None:
    """An emblem in the same place along both sides."""
    u, z = at
    start = len(m.faces)
    emblem(m, good, (0.0, z), 0.031, wide, ring)
    m.move(start, u, 0.0)


# Vehicles -------------------------------------------------------------------------------------


def _vehicle_wagon(m: Model, good: Good, full: bool, e: Era, part: str) -> None:
    running_gear(m, e, e.half)
    vehicles(m, good, full, e, part)


SPECIAL: dict[int, dict[Good, Builder]] = {
    5: {
        Good.WINE: _cask_wagon,
        Good.MISO: _vat_wagon,
        Good.SOY_SAUCE: _vat_wagon,
        Good.FURNITURE: _container_wagon,
        Good.LUXURIES: _container_wagon,
        Good.PORCELAIN: _container_wagon,
    },
    6: {},
    7: {},
}
