"""The goods wagons of the third and fourth generations (railroads.ui.pixel.wagon_eras), from 1873
to 1930: planked open wagons with their good's name in white letters, covered vans framed in
timber, pale insulated vans with ice hatches, slatted fruit and cattle vans, iron tanks with a
dome, wagons carrying two giant wine casks or rows of stoneware acid jars, salt wagons with
peaked roofs, and strong vans for bullion.

A loaded van stands with its doors open on what it carries (railroads.ui.pixel.wagon_loads), an
empty one with them shut, and both have the good's colour and name on their sides
(railroads.ui.pixel.wagon_paint).

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math
from collections.abc import Callable
from dataclasses import replace

from railroads.sim.goods import Good
from railroads.ui.pixel.early_wagons import STAKED, numbers, stake_wagon
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_bodies import (
    BRASS,
    BRIGHT_IRON,
    DECK,
    DOT,
    INSIDE,
    IRONWORK,
    PEN,
    TIMBER,
    canvas_roof,
    chassis,
    deck,
    lengths,
    mixed,
    on_dots,
    painted,
    planked_end,
    side_door,
    walls,
)
from railroads.ui.pixel.wagon_doors import DARK, STOCKS, Stock, picture, show
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_letters import Reaches, lettering, spread, strokes, width
from railroads.ui.pixel.wagon_loads import HERDS, LOADS, keg, loaded, sheet
from railroads.ui.pixel.wagon_paint import Sign, faded, sign_of
from railroads.ui.pixel.wagon_shapes import (
    Bed,
    add,
    block,
    both_sides,
    brace,
    circle,
    dome,
    drum,
    flat,
    heap,
    ledge,
    on_end,
    on_side,
    pick,
    roll,
    rolled,
    turned,
    way_out,
)
from railroads.ui.pixel.wagon_vehicles import VINTAGE, grown, vintage

# The grey of a lead-painted roof, the white of an insulated van and the sheets thrown over part of
# a load.
LEAD: RGB = (150, 148, 142)
PALE: RGB = (232, 228, 214)
TARPAULINS: tuple[RGB, ...] = ((86, 92, 84), (76, 80, 92), (104, 92, 72))

MINERALS = frozenset(
    {Good.COAL, Good.IRON, Good.COPPER, Good.LIMESTONE, Good.CLAY, Good.SAND, Good.WOOD_CHIPS}
)
# Goods that go in covered vans, in cold ones and in airy ones between open slats.
COVERED = frozenset(
    {
        Good.GOODS, Good.CLOTHES, Good.SHOES, Good.SILK, Good.FURS, Good.COFFEE, Good.COCOA, Good.TEA,
        Good.WAX, Good.INCENSE, Good.PAPER, Good.NEWSPAPERS, Good.PORCELAIN, Good.LUXURIES, Good.CANS,
        Good.BREAD, Good.REFINED_SUGAR, Good.VODKA, Good.COLA, Good.ELECTRONICS, Good.APPLIANCES,
        Good.PLASTICS, Good.TOOLS,
    }
)  # fmt: skip
COLD = frozenset({Good.MEAT, Good.SAUSAGES, Good.DAIRY, Good.TOFU, Good.FISH})
AIRY = frozenset(
    {Good.APPLES, Good.ORANGES, Good.DATES, Good.GRAPES, Good.BANANAS, Good.EGGS, Good.MILK}
)
PEAKED = frozenset({Good.SALT, Good.CEMENT, Good.FERTILISER})
STRONG = frozenset({Good.GOLD, Good.SILVER, Good.DIAMONDS})
SHEETED = frozenset(
    {Good.WOOL, Good.COTTON, Good.HOPS, Good.FLAX, Good.WHEAT, Good.LEATHER, Good.RICE, Good.MACHINERY,
     Good.POTATOES, Good.RUBBER}
)  # fmt: skip

# Goods whose wagons have a brakeman's cab in the fourth generation, and how long it is.
CABBED = frozenset(
    {
        Good.IRON,
        Good.LIMESTONE,
        Good.STEEL,
        Good.LOGS,
        Good.OIL,
        Good.BEER,
        Good.BRICKS,
        Good.COTTON,
        Good.CHEMICALS,
        Good.CEMENT,
        Good.CASTINGS,
        Good.MACHINERY,
        Good.GUNS,
        Good.BARRELS,
    }
)
CAB = 12 * DOT[0]

# Half how wide a van's door opens.
DOOR = 0.07


def classic_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """A wagon of the third or fourth generation for a good, loaded or empty; some of the fourth
    with a brakeman's cab at the back."""
    build, paint = _builder(good, e), faded(good)
    if e.generation == 3 or good not in CABBED:
        build(m, good, full, e, paint)
        return
    start = len(m.faces)
    build(m, good, full, replace(e, less=CAB / 2), paint)
    m.move(start, CAB / 2, 0.0)
    _brake_cab(m, e, -e.half, paint, e.floor + SIDES.get(build, 0.0))


type Builder = Callable[[Model, Good, bool, Era, RGB], None]


def _builder(good: Good, e: Era) -> Builder:
    if e.generation == 4 and good in COVERED:
        return _company_van
    for goods, build in (
        (MINERALS, _mineral_wagon), (COVERED, _van), (COLD, _cold_van), (AIRY, _airy_van), (PEAKED, _peaked_van),
        (STRONG, strong_van), (HERDS, stock_van), (STAKED, stake_wagon),
    ):  # fmt: skip
        if good in goods:
            return build
    return BUILDERS.get(good, _open_wagon)


# Open wagons ----------------------------------------------------------------------------------

# How high over its floor the sides of an open wagon and of a mineral one of the fourth generation
# stand.
OPEN, DEEP = 0.047, 0.096


def _open_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A planked open wagon, its name on its sides, its load standing over them and the bulky
    ones partly under a tarpaulin."""
    h, wide = e.half, e.wide
    chassis(m, e, h, shade(paint, 0.84))
    top = e.floor + OPEN
    walls(m, h, wide, (e.floor, top), paint, 3, full)
    if keeping_fine():
        sign = sign_of(good)
        reach = width(sign.name, block=True) * DOT[0] / 2
        side_door(m, h / 3, (e.floor, top), wide, [(-reach, reach)])
        lettering(m, sign.name, (0.0, e.floor + 0.0235), wide + 0.002, sign.ink, block=True)
        numbers(m, h, (e.floor, top), wide, good)
    if full:
        bed = Bed(h - 0.0125, wide - 0.0085, top - 0.0015)
        if good in SHEETED:
            part_sheeted(m, good, bed)
        else:
            loaded(m, good, bed)


def part_sheeted(m: Model, good: Good, bed: Bed, share: float = 0.3) -> None:
    """A load with a tarpaulin drawn over the back `share` of it and roped down to the wagon's
    side."""
    color = pick(TARPAULINS, len(good.value), ord(good.value[0]))
    over, rise = bed.part(0.0, share), LOADS[good].rise
    with m.coarse():
        m.box(over.span, (-bed.wide, bed.wide), (bed.z, bed.z + rise), color)
    loaded(m, good, bed.part(share, 1.0))
    if keeping_fine():
        sheet(
            m,
            Bed(over.half, bed.wide + 0.0015, bed.z, over.u),
            color,
            rise + 0.006,
            3,
            (206, 196, 168),
        )


def _mineral_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A deep planked wagon for coal, ore and stone, its owner's big white letters across its
    sides and a door in each."""
    h, wide = e.half, e.wide
    chassis(m, e, h, shade(paint, 0.84))
    z0, top = e.floor, e.floor + (0.072 if e.generation == 3 else DEEP)
    walls(m, h, wide, (z0, top), paint, 5, full)
    if keeping_fine():
        sign = sign_of(good)
        reaches = spread(sign.name, h - 0.012, _strap(h))
        side_door(m, h / 3, (z0, top), wide, reaches)
        big_letters(m, sign, reaches, (z0 + top) / 2, wide + 0.002)
    if full:
        loaded(m, good, Bed(h - 0.0125, wide - 0.0085, top - 0.0015))


def big_letters(m: Model, sign: Sign, reaches: Reaches, z: float, v: float, size: int = 2) -> None:
    """A name in letters `size` pixels a dot along a wagon's two sides, each where it `reaches`."""
    for letter, (a, b) in zip(sign.name, reaches, strict=True):
        for out in (1.0, -1.0):
            lettering(m, letter, (out * (a + b) / 2, z), v, sign.ink, size, block=True, only=out)


def _strap(h: float) -> Reaches:
    """Where the iron strap between two bays of a side `h` long each way runs."""
    return ((h / 3 - 0.0042, h / 3 + 0.0042),)


# Covered vans ---------------------------------------------------------------------------------


def _far_van(
    m: Model, h: float, wide: float, z: tuple[float, float], paint: RGB, roof: RGB, crown: float
) -> None:
    """A van far out: its body and its roof."""
    with m.coarse():
        m.box((-h, h), (-wide, wide), z, paint)
        m.box((-h - 0.004, h + 0.004), (-wide - 0.004, wide + 0.004), (z[1], crown), roof)


def _far_door(m: Model, good: Good, wide: float, z: tuple[float, float], half: float) -> None:
    """What shows in an open door far out: the load's own colour."""
    load = LOADS[good]
    z0, z1 = z
    middle = z0 + (z1 - z0) * 0.55
    with m.coarse():
        m.box((-half, half), (-wide - 0.001, wide + 0.001), (z0 + 0.008, middle), load.color)
        m.box(
            (-half, half),
            (-wide - 0.001, wide + 0.001),
            (middle, z1 - 0.012),
            load.top or load.color,
        )


def _van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A covered van of planks in a timber frame braced crosswise, its good's name on a board
    over the braces, and a door sliding on a rail along each side: shut on an empty van, and on
    a loaded one drawn back from the goods stacked on two shelves inside."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    chassis(m, e, e.half, shade(paint, 0.8))
    start = len(m.faces)
    z = (e.floor + 0.002, e.top)
    roof, rise = mixed(LEAD, paint, 0.22), 0.022 if e.generation == 3 else 0.026
    _far_van(m, h, wide, z, paint, roof, e.top + rise)
    if full:
        _far_door(m, good, wide, z, DOOR)
    if not keeping_fine():
        return
    waist = z[0] + (z[1] - z[0]) * 0.46
    signed = (-h - DOOR) / 2, (waist + z[1]) / 2
    for span in ((-h, -DOOR), (DOOR, h)):
        if full and span[0] > 0:
            planked_side_pair(m, span, z, wide, paint, 7, 5)
            continue
        _framed_side(m, span, (z[0], waist, z[1]), wide, paint, 7)
        board = sign.board or shade(paint, 0.74)
        a, b = span[0] + 0.0065, span[1] - 0.0065
        painted(m, [(a, b, waist + 0.0085, z[1] - 0.0085, board)], wide, 0.0016)
    _side_sign(m, sign, signed, wide + 0.0022, h - DOOR - 0.014)
    if not full:
        _van_number(m, good, (-signed[0], signed[1]), wide + 0.0022, sign)
    _van_ends(m, h, wide, z, paint)
    if full:
        doorway(m, good, DOOR, wide, (z[0], z[1]), paint)
        _sliding_door(m, (DOOR + 0.003, h - 0.004), z, wide, paint)
    else:
        planked_side_pair(m, (-DOOR, DOOR), z, wide, shade(paint, 0.9), 7, 3)
        _sliding_door(m, (-DOOR + 0.001, DOOR - 0.001), z, wide, paint)
    for a, b in ((-DOOR, DOOR), (DOOR, h - 0.002)):
        for out in (1.0, -1.0):
            ledge(
                m,
                (a, b),
                out * (wide + 0.0006),
                0.004,
                (z[1] - 0.0068, z[1] - 0.0034),
                out,
                IRONWORK,
                BRIGHT_IRON,
            )
    both_sides(m, start)
    canvas_roof(m, h, wide, z[1], rise, roof, 0.085)


def _side_sign(
    m: Model, sign: Sign, middle: tuple[float, float], v: float, room: float = 1.0
) -> None:
    """A name on a wagon's left side, in block letters if the tall ones do not fit in the `room`
    there is along it."""
    block_ = width(sign.name) * DOT[0] > room
    lettering(m, sign.name, middle, v, sign.ink, block=block_, only=1.0)


def _van_number(m: Model, good: Good, middle: tuple[float, float], v: float, sign: Sign) -> None:
    text = str(1000 + int(8999 * roll(len(good.value), ord(good.value[0]), ord(good.value[-1]))))
    lettering(m, text, middle, v, sign.ink, block=True, only=1.0)


def _company_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A firm's van of the 1910s, painted to be seen: upright boards in a frame of steel, the good's
    name in big letters on a broad band, a picture of it by the door on the other side, torpedo
    ventilators along the roof; loaded, its door is drawn back over the picture."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    chassis(m, e, e.half, paint)
    start = len(m.faces)
    z = (e.floor + 0.002, e.top)
    roof, rise = mixed((128, 124, 118), paint, 0.2), 0.026
    body = shade(paint, 1.06)
    _far_van(m, h, wide, z, body, roof, e.top + rise)
    band = (z[1] - 0.0735, z[1] - 0.0075)
    board = sign.board or shade(paint, 0.72)
    with m.coarse():
        for span in ((-h, -DOOR), (DOOR, h)):
            m.box(span, (-wide - 0.001, wide + 0.001), band, board)
    if full:
        _far_door(m, good, wide, z, DOOR)
    if not keeping_fine():
        return
    frame = shade(paint, 0.5)
    for span in ((-h, -DOOR), (DOOR, h)):
        _upright_boards(m, span, z, wide, body)
        a, b = span
        painted(
            m,
            [
                (a, b, z[0], z[0] + 0.0055, frame), (a, a + 0.0052, z[0], z[1], frame),
                (b - 0.0052, b, z[0], z[1], frame), (a, b, band[0] - 0.0085, band[0] - 0.005, shade(board, 0.9)),
                (a + 0.0052, b - 0.0052, band[0], band[1], board),
            ],
            wide,
            0.001,
        )  # fmt: skip
        for out in (1.0, -1.0):
            brace(
                m, (a + 0.006, z[0] + 0.007) if a < 0 else (a + 0.006, band[0] - 0.01),
                (b - 0.006, band[0] - 0.01) if a < 0 else (b - 0.006, z[0] + 0.007), 0.0056, out * (wide + 0.0014), out, frame,
            )  # fmt: skip
    middle, at = (band[0] + band[1]) / 2, (-h - DOOR) / 2
    room = h - DOOR - 0.012
    big_sign(m, sign, (at, middle), wide + 0.002, room)
    if not full:
        stock = STOCKS.get(good)
        if stock is None:
            _van_number(m, good, (-at, middle), wide + 0.002, sign)
        else:
            poster(m, stock, (-at, middle), wide + 0.0016, band[1] - band[0] - 0.004)
    _van_ends(m, h, wide, z, body)
    if full:
        doorway(m, good, DOOR, wide, z, paint)
        _sliding_door(m, (DOOR + 0.003, h - 0.004), z, wide, body)
    else:
        planked_side_pair(m, (-DOOR, DOOR), z, wide, shade(paint, 0.9), 7, 3)
        _sliding_door(m, (-DOOR + 0.001, DOOR - 0.001), z, wide, body)
    for a, b in ((-DOOR, DOOR), (DOOR, h - 0.002)):
        for out in (1.0, -1.0):
            rail = (z[1] - 0.0068, z[1] - 0.0034)
            ledge(m, (a, b), out * (wide + 0.0006), 0.004, rail, out, IRONWORK, BRIGHT_IRON)
    both_sides(m, start)
    canvas_roof(m, h, wide, z[1], rise, roof, 0.1)
    for u in (-h * 0.62, 0.0, h * 0.62):
        _ventilator(m, u, z[1] + rise, roof)


def big_sign(m: Model, sign: Sign, middle: tuple[float, float], v: float, room: float) -> None:
    """A name on a wagon's left side as big as fits in the `room` along it: block letters twice
    the size, bold tall ones, thin ones, or small ones."""
    for size, block_, bold in (
        (2, True, False),
        (1, False, True),
        (1, False, False),
        (1, True, False),
    ):
        if width(sign.name, block_, bold) * size * DOT[0] <= room:
            break
    lettering(m, sign.name, middle, v, sign.ink, size, block_, bold=bold, only=1.0)


def poster(m: Model, stock: Stock, middle: tuple[float, float], v: float, high: float) -> None:
    """A picture of a good pasted on both sides of its van, on a pale sheet in a thin frame."""
    things = stock.things[:2] if len(stock.things) > 1 else stock.things * 2
    long = sum(thing.size[0] + 1 for thing in things) - 1
    tall = max(thing.size[1] for thing in things)
    u, z = middle
    half, rise = (long / 2 + 1.6) * DOT[0], min(high / 2, (tall / 2 + 1.4) * DOT[1])
    sheet_ = [
        (u - half, u + half, z - rise, z + rise, (112, 92, 66)),
        (
            u - half + 0.0016,
            u + half - 0.0016,
            z - rise + 0.0018,
            z + rise - 0.0018,
            (250, 240, 212),
        ),
    ]
    for out in (1.0, -1.0):
        for a, b, c, d, tint in sheet_:
            span = (a, b) if out > 0 else (-b, -a)
            on_side(m, span, (c, d), out * v, out, tint)
    start = -(long * DOT[0]) / 2
    with m.finest():
        for thing in things:
            picture(
                m,
                thing,
                (u + start, z - (thing.size[1] * DOT[1]) / 2),
                v + 0.0006,
                high / DOT[1] - 2,
            )
            start += (thing.size[0] + 1) * DOT[0]


def _ventilator(m: Model, u: float, high: float, color: RGB) -> None:
    """A torpedo ventilator along the middle of a roof."""
    tint = shade(color, 1.16)
    block(
        m, (u - 0.004, u + 0.004), (-0.004, 0.004), (high - 0.004, high + 0.004), shade(color, 0.7)
    )
    rolled(
        m, (u, 0.0, high + 0.0085), ((0.003, -0.0165), (0.0062, -0.0115), (0.0062, 0.0115), (0.003, 0.0165)),
        (shade(tint, 0.8), tint, shade(tint, 0.8)), sides=7, ends=shade(color, 0.6), across=False,
    )  # fmt: skip


def _brake_cab(m: Model, e: Era, back: float, paint: RGB, hidden: float) -> None:
    """A brakeman's cab over the back buffers, high enough to see over the train: boarded, glazed
    all round, with its own arched roof and steps up from the track, its front `hidden` up to
    there by the wagon's end before it."""
    a, b, wide = back + 0.004, back + CAB - 0.004, 0.05
    z0, z1 = e.floor, e.top + 0.026
    body, roof = mixed(paint, (126, 92, 66), 0.3), (112, 108, 104)
    with m.coarse():
        m.box((a, b), (-wide, wide), (z0, z1), body)
        m.box((a - 0.004, b + 0.004), (-wide - 0.004, wide + 0.004), (z1, z1 + 0.012), roof)
    if not keeping_fine():
        return
    for k in range(3):
        c, d = z0 + (z1 - z0) * k / 3, z0 + (z1 - z0) * (k + 1) / 3
        for out in (1.0, -1.0):
            on_side(m, (a, b), (c, d), out * wide, out, shade(body, 0.8))
            for n in range(3):
                p = a + (b - a) * n / 3
                q = a + (b - a) * (n + 1) / 3
                on_side(
                    m,
                    (p + DOT[0] * 0.9, q - DOT[0] * 0.5),
                    (c, d),
                    out * (wide + 0.0003),
                    out,
                    shade(body, 0.98 + 0.1 * roll(n, k)),
                )
        for end, out, low in ((b, 1.0, max(c, hidden)), (a, -1.0, c)):
            if low < d:
                on_end(m, end, (-wide, wide), (low, d), out, shade(body, 0.94 + 0.06 * (k % 2)))
    pane = (z1 - 0.041, z1 - 0.0125)
    for out in (1.0, -1.0):
        middle = (a + b) / 2
        on_side(
            m,
            (middle - 0.0155, middle + 0.0155),
            (pane[0] - 0.004, pane[1] + 0.004),
            out * (wide + 0.0008),
            out,
            shade(body, 1.35),
        )
        on_side(
            m, (middle - 0.011, middle + 0.011), pane, out * (wide + 0.0012), out, (70, 88, 110)
        )
        on_side(
            m,
            (middle - 0.011, middle - 0.006),
            (pane[1] - 0.011, pane[1]),
            out * (wide + 0.0016),
            out,
            (150, 172, 190),
        )
        for low in (e.floor - 0.012, e.floor - 0.034):
            board = tuple(sorted((out * (wide + 0.004), out * (e.wide + 0.002))))
            block(
                m,
                (middle - 0.013, middle + 0.013),
                board,
                (low, low + 0.0034),
                IRONWORK,
                BRIGHT_IRON,
            )
    for end, out in ((b, 1.0), (a, -1.0)):
        for v in (-0.023, 0.023):
            on_end(
                m,
                end + out * 0.0006,
                (v - 0.016, v + 0.016),
                (pane[0] - 0.003, pane[1] + 0.003),
                out,
                shade(body, 1.35),
            )
            on_end(m, end + out * 0.001, (v - 0.0125, v + 0.0125), pane, out, (70, 88, 110))
    start = len(m.faces)
    canvas_roof(m, (b - a) / 2, wide, z1, 0.0125, roof, 0.07)
    m.move(start, (a + b) / 2, 0.0)


def _motor_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A flat wagon for motor cars, three of them roped down behind one another, each in another
    colour, between low ends."""
    h, wide = e.half, e.wide
    chassis(m, e, h, paint)
    z = deck(m, e, h, (168, 92, 70), full)
    step = (2 * h - 0.012) / 3
    for k in range(3 if full else 0):
        u = -h + 0.006 + step * (k + 0.5)
        color = VINTAGE[k]
        with m.coarse():
            m.box((u - 0.07, u + 0.07), (-0.034, 0.034), (z + 0.008, z + 0.044), color)
            m.box(
                (u - 0.072, u + 0.024), (-0.032, 0.032), (z + 0.044, z + 0.073), shade(color, 0.7)
            )
        if keeping_fine():
            start = len(m.faces)
            vintage(m, u, z, 1.0, color)
            grown(m, start, (u, z), 1.2)
    if keeping_fine():
        for u in (-h + 0.0045, h - 0.0045):
            for side in ((0.0, wide - 0.001), (-wide + 0.001, 0.0)):
                block(
                    m,
                    (u - 0.003, u + 0.003),
                    side,
                    (z - 0.001, z + 0.017),
                    (150, 82, 62),
                    (206, 130, 100),
                )


def planked_side_pair(
    m: Model,
    span: tuple[float, float],
    z: tuple[float, float],
    wide: float,
    paint: RGB,
    planks: int,
    seed: int = 0,
) -> None:
    """A closed side of boards on both sides of a wagon, a seam a pixel wide showing between each
    two."""
    z0, step = z[0], (z[1] - z[0]) / planks
    for out in (1.0, -1.0):
        on_side(m, span, z, out * wide, out, shade(paint, 0.7))
        for k in range(planks):
            tint = shade(paint, 0.95 + 0.12 * roll(seed, k, int(out)))
            low = z0 + step * k + (DOT[1] * 0.85 if k else 0.0)
            board = (
                low,
                z0 + step * (k + 1),
            )
            on_side(m, span, board, out * (wide + 0.0003), out, tint)


def _framed_side(
    m: Model,
    span: tuple[float, float],
    z: tuple[float, float, float],
    wide: float,
    paint: RGB,
    planks: int,
) -> None:
    """One closed part of a van's sides: planks within a timber frame, its lower half braced
    crosswise."""
    (a, b), (z0, waist, z1) = span, z
    planked_side_pair(m, span, (z0, z1), wide, paint, planks, int(a * 997) % 50)
    light, dark = shade(paint, 1.28), shade(paint, 0.58)
    painted(
        m,
        [
            (a, a + 0.0046, z0, z1, light), (a + 0.0046, a + 0.0062, z0, z1, dark),
            (b - 0.0046, b, z0, z1, light), (b - 0.0062, b - 0.0046, z0, z1, dark),
            (a, b, waist, waist + 0.0046, light), (a, b, waist - 0.0018, waist, dark),
            (a, b, z0, z0 + 0.004, shade(paint, 0.72)),
        ],
        wide,
        0.0008,
    )  # fmt: skip
    for out in (1.0, -1.0):
        for lean in (True, False):
            low, high = (a, b) if lean else (b, a)
            inward = 0.0075 if lean else -0.0075
            brace(
                m,
                (low + inward, z0 + 0.007),
                (high - inward, waist - 0.005),
                0.005,
                out * (wide + 0.0009),
                out,
                shade(light, 0.97 if lean else 0.9),
            )


def _van_ends(
    m: Model, h: float, wide: float, z: tuple[float, float], paint: RGB, planks: int = 7
) -> None:
    """A van's two ends: planks between four posts, a step ladder up one of them and a lamp iron."""
    z0, z1 = z
    light = shade(paint, 1.2)
    for end, out in ((h, 1.0), (-h, -1.0)):
        planked_end(m, end, out, z, shade(paint, 0.96), planks, wide)
        for v in (-wide, -0.029, 0.0245, wide - 0.0045):
            on_end(m, end + out * 0.0008, (v, v + 0.0045), z, out, light)
            on_end(m, end + out * 0.0008, (v + 0.0045, v + 0.006), z, out, shade(paint, 0.6))
        block(
            m,
            tuple(sorted((end, end + out * 0.005))),
            (-0.003, 0.003),
            (z1 - 0.03, z1 - 0.02),
            IRONWORK,
        )
    for k in range(5):
        low = z0 + 0.012 + (z1 - z0 - 0.024) * k / 4
        block(m, (h, h + 0.005), (0.034, 0.052), (low, low + 0.0028), BRIGHT_IRON)


def _sliding_door(
    m: Model, span: tuple[float, float], z: tuple[float, float], wide: float, paint: RGB
) -> None:
    """A door of upright boards hung from its rail, framed and braced, with an iron handle."""
    (a, b), (z0, z1) = span, z
    low, high, frame = z0 + 0.0035, z1 - 0.005, shade(paint, 1.16)
    count = max(5, round((b - a) / 0.0145))
    patches = [(a, b, low, high, shade(paint, 0.78))]
    for k in range(count):
        c, d = a + (b - a) * k / count, a + (b - a) * (k + 1) / count
        tint = shade(paint, 1.0 + 0.12 * roll(k, int(a * 997)))
        patches.append((c + DOT[0] * 0.85, d, low + 0.001, high - 0.001, tint))
    patches += [
        (a, b, low, low + 0.0046, frame), (a, b, high - 0.0046, high, frame),
        (a, a + 0.0048, low, high, frame), (b - 0.0048, b, low, high, frame),
    ]  # fmt: skip
    painted(m, patches, wide, 0.0028)
    for out in (1.0, -1.0):
        v = out * (wide + 0.0046)
        brace(
            m,
            (a + 0.007, low + 0.006),
            (b - 0.007, high - 0.006),
            0.0052,
            v,
            out,
            shade(frame, 0.96),
        )
        middle = (low + high) / 2
        on_side(
            m,
            (a + 0.0012, a + 0.0038),
            (middle - 0.009, middle + 0.009),
            v + out * 0.0004,
            out,
            BRIGHT_IRON,
        )
        for u in (a + 0.018, b - 0.018):
            on_side(
                m, (u - 0.003, u + 0.003), (z1 - 0.011, z1 - 0.004), v + out * 0.0006, out, IRONWORK
            )


def under(m: Model, start: int, top: float) -> None:
    """Keeps what was built since `start` under a roof at `top`: what lies over it goes, what
    reaches over it ends there."""
    kept = []
    for face in m.faces[start:]:
        if min(z for _, _, z in face.corners) >= top - 1e-6:
            continue
        if max(z for _, _, z in face.corners) > top:
            face = replace(face, corners=[(u, v, min(z, top)) for u, v, z in face.corners])
        kept.append(face)
    m.faces[start:] = kept


def _shelved(
    m: Model, good: Good, half: float, wide: float, z: tuple[float, float], decks: int = 2
) -> None:
    """A good's own load on two shelves one over another, dark behind it."""
    sill, lintel = z
    step = (lintel - sill) / decks
    for k in range(decks):
        low, high = sill + step * k, sill + step * (k + 1)
        for a, b in lengths(-half, half, 0.05):
            for out in (1.0, -1.0):
                on_side(m, (a, b), (low, high), out * 0.0005, out, shade(DARK, 1.0 + 0.2 * k))
    for k in range(decks):
        floor = sill + step * k
        tint = shade(DECK, 0.8 if k == 0 else 1.1)
        for a, b in lengths(-half, half, 0.036):
            for side in ((0.0, wide - 0.003), (-wide + 0.003, 0.0)):
                flat(m, (a, b), side, floor, shade(tint, 0.9 + 0.16 * roll(k, int(a * 997))))
        if k:
            for out in (1.0, -1.0):
                on_side(m, (-half, half), (floor - 0.0038, floor), out * (wide - 0.003), out, tint)
        start = len(m.faces)
        LOADS[good].build(m, Bed(half - 0.006, wide - 0.0125, floor + 0.0006))
        under(m, start, lintel if k + 1 == decks else floor + step + 0.004)


def doorway(
    m: Model, good: Good, half: float, wide: float, z: tuple[float, float], paint: RGB
) -> None:
    """An open door `half` wide each way through a van: the goods standing in it on shelves or
    hung from its ceiling, the dark behind them, the sill and the lintel."""
    z0, z1 = z
    sill, lintel = z0 + 0.004, z1 - 0.005
    for (u, out), piece in itertools.product(
        ((-half, 1.0), (half, -1.0)), lengths(z0, z1, (z1 - z0) / 4 + 1e-6)
    ):
        for side in ((0.0, wide - 0.001), (-wide + 0.001, 0.0)):
            on_end(m, u, side, piece, out, shade(paint, 0.5))
    stock = STOCKS.get(good)
    if stock is not None:
        for a, b in lengths(-half, half, 0.05):
            for side in (wide, -wide):
                ends = tuple(sorted((side, side * 0.9)))
                flat(m, (a, b), ends, sill, shade(DECK, 0.9))
        show(m, stock, half, (sill, lintel), wide - 0.0066)
    else:
        _shelved(m, good, half, wide, (sill, lintel))
    for out in (1.0, -1.0):
        v = out * (wide + 0.0002)
        on_side(m, (-half, half), (z0, sill), v, out, shade(paint, 0.8))
        on_side(m, (-half, half), (lintel, z1), v, out, shade(paint, 0.86))


# Cold vans ------------------------------------------------------------------------------------


def _cold_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """An insulated van, pale outside to keep the sun off, banded in its good's colour: upright
    boards, two leaves of a thick door on long hinges, folded back from what hangs or stands
    inside when it is loaded, and ice hatches over both ends of its white roof."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    body = mixed(PALE, paint, 0.14)
    chassis(m, e, e.half, shade(paint, 0.8))
    start = len(m.faces)
    z = (e.floor + 0.002, e.top)
    roof, rise = mixed(PALE, paint, 0.1), 0.022 if e.generation == 3 else 0.026
    _far_van(m, h, wide, z, body, roof, e.top + rise)
    with m.coarse():
        for span in ((-h, -DOOR), (DOOR, h)):
            band = (z[0] + 0.008, z[0] + 0.036)
            m.box(span, (-wide - 0.001, wide + 0.001), band, paint)
    if full:
        _far_door(m, good, wide, z, DOOR)
    if not keeping_fine():
        return
    half, (z0, z1) = DOOR, z
    for a, b in ((-h, -half), (half, h)):
        _upright_boards(m, (a, b), z, wide, body)
        painted(
            m,
            [
                (a, b, z0, z0 + 0.0045, shade(paint, 0.7)),
                (a + 0.001, b - 0.001, z0 + 0.0075, z0 + 0.0325, paint),
                (a + 0.001, b - 0.001, z0 + 0.0325, z0 + 0.0345, shade(paint, 0.6)),
                (a, a + 0.0042, z0, z1, shade(body, 0.8)),
                (b - 0.0042, b, z0, z1, shade(body, 0.8)),
                (a, b, z1 - 0.0062, z1 - 0.0028, shade(paint, 1.1)),
            ],
            wide,
            0.001,
        )
    _side_sign(m, sign, ((-h - half) / 2, z0 + 0.074), wide + 0.002)
    _pale_ends(m, h, wide, z, body, paint)
    if full:
        doorway(m, good, half, wide, z, body)
        _cold_door(m, (half + 0.001, min(3 * half, h - 0.004)), z, wide, body, True)
    else:
        _upright_boards(m, (-half, half), z, wide, body)
        _cold_door(m, (-half + 0.001, half - 0.001), z, wide, body, False)
    both_sides(m, start)
    canvas_roof(m, h, wide, z1, rise, roof, 0.07)
    for u in (-h + 0.036, h - 0.036):
        for v in (-0.031, 0.031):
            high = z1 + rise * 0.82
            block(m, (u - 0.017, u + 0.017), (v - 0.0165, v + 0.0165), (high - 0.004, high + 0.0065),
                  shade(body, 0.82), shade(body, 1.04))  # fmt: skip
            flat(
                m,
                (u - 0.004, u + 0.004),
                (v - 0.0165, v + 0.0165),
                high + 0.0069,
                shade(IRONWORK, 1.2),
            )


def _upright_boards(
    m: Model, span: tuple[float, float], z: tuple[float, float], wide: float, color: RGB
) -> None:
    """A side of narrow upright boards, the gaps between them showing."""
    (a, b), (z0, z1) = span, z
    count = max(3, round((b - a) / 0.0148))
    for out in (1.0, -1.0):
        on_side(m, span, z, out * wide, out, shade(color, 0.84))
    patches = []
    for k in range(count):
        c, d = a + (b - a) * k / count, a + (b - a) * (k + 1) / count
        tint = shade(color, 0.96 + 0.08 * roll(k, int(a * 997) % 99))
        patches.append((c + DOT[0] * 0.85, d, z0, z1, tint))
    painted(m, patches, wide, 0.0003)


def _pale_ends(
    m: Model, h: float, wide: float, z: tuple[float, float], body: RGB, paint: RGB
) -> None:
    z0, z1 = z
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), z, out, shade(body, 0.76))
        count = 10
        for k in range(count):
            c, d = -wide + 2 * wide * k / count, -wide + 2 * wide * (k + 1) / count
            on_end(
                m,
                end + out * 0.0004,
                (c + 0.001, d),
                z,
                out,
                shade(body, 0.95 + 0.1 * roll(k, int(out))),
            )
        on_end(m, end + out * 0.0008, (-wide, wide), (z0 + 0.0075, z0 + 0.0325), out, paint)
        for v in (-wide, wide - 0.0045):
            on_end(m, end + out * 0.0012, (v, v + 0.0045), z, out, shade(body, 0.8))
    for k in range(5):
        low = z0 + 0.012 + (z1 - z0 - 0.024) * k / 4
        block(m, (h, h + 0.005), (0.034, 0.052), (low, low + 0.0028), BRIGHT_IRON)


def _cold_door(
    m: Model, span: tuple[float, float], z: tuple[float, float], wide: float, body: RGB, open_: bool
) -> None:
    """The thick door of a cold van on three long iron hinges: shut, or swung back flat against
    the side with its padded inside showing."""
    (a, b), (z0, z1) = span, z
    low, high = z0 + 0.003, z1 - 0.006
    patches = [
        (a, b, low, high, shade(body, 0.56)),
        (a + 0.002, b - 0.002, low + 0.002, high - 0.002, shade(body, 0.9 if open_ else 1.04)),
    ]
    if open_:
        patches.append((a + 0.0085, b - 0.0085, low + 0.0095, high - 0.0095, shade(body, 0.74)))
        patches.append((a + 0.01, b - 0.0105, low + 0.011, high - 0.0115, shade(body, 0.96)))
    for k in range(3):
        at = low + (high - low) * (0.13 + 0.37 * k)
        c, d = (a, a + 0.013) if open_ else (a + 0.002, a + (b - a) * 0.6)
        patches.append((c, d, at - 0.0022, at + 0.0022, IRONWORK))
    painted(m, patches, wide, 0.0026)
    if not open_:
        middle = (low + high) / 2 + 0.012
        latch = (b - 0.012, b - 0.0015, middle - 0.0018, middle + 0.0024, BRIGHT_IRON)
        painted(m, [latch], wide, 0.004)


# Airy vans and cattle vans --------------------------------------------------------------------


def _posts_and_roof(
    m: Model,
    e: Era,
    paint: RGB,
    z: tuple[float, float],
    posts: int,
    roof: RGB,
    rails: tuple[float, ...],
    thick: float = 0.0052,
) -> None:
    """What stands over the low sides of an airy van: posts, rails along them and across the
    ends, and its roof."""
    h, wide = e.half - 0.003, e.wide
    z0, z1 = z
    rise = 0.022 if e.generation == 3 else 0.026
    places = [-h + 2 * h * k / (posts - 1) for k in range(posts)]
    light = shade(paint, 1.2)
    for out in (1.0, -1.0):
        v = out * (wide - 0.0035)
        for low in rails:
            for k, (a, b) in enumerate(itertools.pairwise(places)):
                tint = shade(paint, 1.0 + 0.16 * roll(k, int(low * 997), int(out)))
                ledge(m, (a, b), v, 0.003, (low, low + thick), out, tint, shade(tint, 1.14))
        for u in places:
            c = min(max(u, -h + 0.0032), h - 0.0032)
            ledge(m, (c - 0.0032, c + 0.0032), v, 0.0042, (z0, z1), out, light, ends=True)
    for end, out in ((h, 1.0), (-h, -1.0)):
        for low in rails:
            on_end(m, end, (-wide, wide), (low, low + thick), out, shade(paint, 1.06))
        for v in (-wide, -0.026, 0.0205, wide - 0.0055):
            on_end(m, end + out * 0.0006, (v, v + 0.0055), (z0, z1), out, light)
        on_end(m, end, (-wide, wide), (z1 - 0.008, z1), out, shade(paint, 0.9))
    canvas_roof(m, h, wide, z1, rise, roof, 0.085)


def _airy_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A van for what must breathe, fruit, eggs and churns of milk: low planked sides with its
    name on them, and over them open rails under a roof, the goods standing between."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    chassis(m, e, e.half, shade(paint, 0.82))
    z0, low, top = e.floor + 0.002, e.floor + 0.044, e.top - 0.004
    roof = mixed(LEAD, paint, 0.26)
    load = LOADS[good]
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z0, low), paint)
        tint, over = (load.color, load.top or load.color) if full else (INSIDE, INSIDE)
        m.box((-h + 0.01, h - 0.01), (-wide + 0.006, wide - 0.006), (low, (low + top) / 2), tint)
        m.box((-h + 0.01, h - 0.01), (-wide + 0.006, wide - 0.006), ((low + top) / 2, top), over)
        m.box((-h - 0.004, h + 0.004), (-wide - 0.004, wide + 0.004), (top, top + 0.022), roof)
    if not keeping_fine():
        return
    for k, span in enumerate(lengths(-h, h, 2 * h / 3 + 1e-6)):
        planked_side_pair(m, span, (z0, low), wide, paint, 3, k)
        a, b = span
        painted(
            m,
            [
                (a, b, low - 0.0035, low, shade(paint, 1.24)),
                (a, b, z0, z0 + 0.004, shade(paint, 0.7)),
            ],
            wide,
            0.0008,
        )
    for end, out in ((h, 1.0), (-h, -1.0)):
        planked_end(m, end, out, (z0, low), paint, 3, wide)
    lettering(m, sign.name, (0.0, z0 + 0.0205), wide + 0.002, sign.ink, block=True)
    _inside(m, h, (low, top), wide, (84, 68, 54) if full else DARK)
    if full:
        bed = Bed(h - 0.012, wide - 0.0115, low - 0.012)
        start = len(m.faces)
        load.build(m, bed)
        rise = load.rise
        if rise < (top - low) * 0.62:
            load.build(m, Bed(bed.half * 0.93, bed.wide, bed.z + rise * 0.82))
        under(m, start, top - 0.002)
    else:
        for a, b in lengths(-h + 0.006, h - 0.006, 0.05):
            for side in ((0.0, wide - 0.006), (-wide + 0.006, 0.0)):
                flat(
                    m,
                    (a, b),
                    side,
                    low - 0.014,
                    shade(DECK, 0.8 + 0.2 * roll(int(a * 997), int(side[0] * 99))),
                )
    rails = (low + (top - low) * 0.5,) if full else (low + 0.016, low + 0.038)
    _posts_and_roof(m, e, paint, (low, top), 7, roof, rails, 0.0042)


def _inside(m: Model, h: float, z: tuple[float, float], wide: float, color: RGB = DARK) -> None:
    """The dark under a roof, closing the view through an airy van."""
    z0, z1 = z
    for a, b in lengths(-h + 0.018, h - 0.018, 0.06):
        for low, high in ((z0, (z0 + z1) / 2), ((z0 + z1) / 2, z1)):
            for out in (1.0, -1.0):
                on_side(m, (a, b), (low, high), out * 0.0005, out, color)
    for end, out in ((h - 0.004, 1.0), (-h + 0.004, -1.0)):
        for side in ((0.0, wide - 0.004), (-wide + 0.004, 0.0)):
            on_end(m, end, side, (z0, z1), out, shade(color, 0.9))


def _within(m: Model, start: int, end: float) -> None:
    """Keeps what was built since `start` within `end` of the middle along the wagon."""
    m.faces[start:] = [
        replace(face, corners=[(min(max(u, -end), end), v, z) for u, v, z in face.corners])
        for face in m.faces[start:]
    ]


def _far_walls(
    m: Model, h: float, z: tuple[float, float], wide: float, color: RGB, herd: float
) -> None:
    """The dark far side of a stock van, behind the whole herd, which stands `herd` high at its
    foot, for whoever looks in from either side, and the dark within its ends."""
    z0, z1 = z
    heights = [z0, z0 + herd * 0.5, z0 + herd, (z0 + herd + z1) / 2, z1]
    for a, b in lengths(-h + 0.004, h - 0.004, 0.06):
        for low, high in itertools.pairwise(heights):
            for out in (1.0, -1.0):
                on_side(m, (a, b), (low, high), -out * wide, out, color)
    for end, out in ((h - 0.004, 1.0), (-h + 0.004, -1.0)):
        for side in ((0.0, wide), (-wide, 0.0)):
            on_end(m, end, side, (z0, z1), out, shade(color, 0.9))


def stock_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A cattle van: rails round the animals with the lowest boarded, a door of slats in each
    side, their backs and heads in the gaps under the roof, and the floor limed white; hens and
    sheep on two decks."""
    h, wide = e.half - 0.003, e.wide
    herd, tall = HERDS[good], HERDS[good].rise > 0.05
    chassis(m, e, e.half, shade(paint, 0.82))
    z0, top = e.floor + 0.002, e.top
    low = z0 + 0.017
    roof = mixed(LEAD, paint, 0.2)
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z0, low), paint)
        tint = herd.color if full else INSIDE
        m.box((-h + 0.01, h - 0.01), (-wide + 0.006, wide - 0.006), (low, top), tint)
        for rail in (z0 + 0.05, top - 0.012):
            m.box((-h, h), (-wide, wide), (rail, rail + 0.012), paint)
        m.box((-h - 0.004, h + 0.004), (-wide - 0.004, wide + 0.004), (top, top + 0.022), roof)
    if not keeping_fine():
        return
    for k, span in enumerate(lengths(-h, h, 2 * h / 3 + 1e-6)):
        planked_side_pair(m, span, (z0, low), wide, paint, 1, k)
    for end, out in ((h, 1.0), (-h, -1.0)):
        planked_end(m, end, out, (z0, low), paint, 1, wide)
    _far_walls(m, h, (low, top), wide - 0.004, (58, 48, 42), 0.04)
    floor = z0 + 0.008
    for a, b in lengths(-h + 0.004, h - 0.004, 0.05):
        for side in ((0.0, wide - 0.004), (-wide + 0.004, 0.0)):
            flat(m, (a, b), side, floor, shade((206, 196, 168), 0.8 + 0.2 * roll(int(a * 997))))
    if full:
        start = len(m.faces)
        herd.build(m, Bed(h - 0.008, wide - 0.0085, floor + 0.0004))
        _within(m, start, h - 0.006)
    high = top - 0.0035
    if tall:
        rails = (z0 + 0.047, high - 0.004)
    else:
        rails = (z0 + 0.0455, high - 0.004)
    _posts_and_roof(m, e, paint, (low - 0.002, top), 8, roof, rails, 0.0056)
    if tall:
        bars = max(14, round(2 * h / 0.0295))
        with m.finest():
            for k in range(bars + 1):
                u = -h + 0.008 + (2 * h - 0.016) * k / bars
                painted(m, [(u, u + PEN[0], low, high, shade(paint, 1.16))], wide - 0.002, 0.0)


# Peaked, strong and special wagons ------------------------------------------------------------


def _peaked_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A wagon for what the rain would spoil, salt, cement and fertiliser: tall planked sides with
    big letters under a peaked roof of boards, its middle lids folded back from the heap when it
    is loaded."""
    h, wide, sign = e.half - 0.002, e.wide, sign_of(good)
    chassis(m, e, e.half, shade(paint, 0.82))
    z0, eaves = e.floor + 0.001, e.top - 0.034
    ridge = e.top + 0.014
    roof = mixed(LEAD, paint, 0.3)
    load = LOADS[good]
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z0, eaves), paint)
        for span in ((-h, -h / 3), (h / 3, h)) if full else ((-h, h),):
            m.box(span, (-wide, wide), (eaves, eaves + 0.02), roof)
            m.box(span, (-wide * 0.5, wide * 0.5), (eaves + 0.02, ridge), shade(roof, 1.08))
        if full:
            m.box(
                (-h / 3, h / 3),
                (-wide + 0.01, wide - 0.01),
                (eaves, ridge - 0.01),
                load.top or load.color,
            )
    if not keeping_fine():
        return
    cuts = lengths(-h, h, 2 * h / 3 + 1e-6)
    for k, (a, b) in enumerate(cuts):
        planked_side_pair(m, (a, b), (z0, eaves), wide, paint, 5, k)
        for c in (a, b - 0.0042):
            painted(m, [(c, c + 0.0042, z0, eaves, IRONWORK)], wide, 0.001)
    reaches = spread(sign.name, h - 0.012, _strap(h))
    side_door(m, h / 3, (z0, eaves), wide, reaches)
    big_letters(m, sign, reaches, (z0 + eaves) / 2, wide + 0.002)
    for end, out in ((h, 1.0), (-h, -1.0)):
        planked_end(m, end, out, (z0, eaves), paint, 5, wide)
        gable: list[Vec3] = [(end, -wide, eaves), (end, wide, eaves), (end, 0.0, ridge)]
        add(m, gable, shade(paint, 0.92), (out, 0, 0))
        for v in (-wide, -0.0022, wide - 0.0045):
            on_end(m, end + out * 0.0008, (v, v + 0.0045), (z0, eaves), out, IRONWORK)
    if full:
        bed = Bed(h / 3 - 0.004, wide - 0.006, eaves - 0.002)
        heaps = {
            Good.SALT: ((246, 248, 252), (228, 234, 244), (214, 222, 236)),
            Good.CEMENT: ((186, 186, 182), (168, 168, 166), (200, 200, 194)),
        }.get(good, ((226, 212, 164), (206, 194, 142), (238, 226, 184)))
        heap(m, bed, ridge - eaves - 0.004, heaps, 0.015, 0.14, 7)
    _board_roof(m, h, wide, (eaves, ridge), roof, full)


def _board_roof(
    m: Model, h: float, wide: float, z: tuple[float, float], color: RGB, open_: bool
) -> None:
    """A peaked roof of boards running down from its ridge in three lids a side, the middle ones
    folded up on it when it is `open_`."""
    eaves, ridge = z
    over = wide + 0.0045
    slope = (ridge - eaves) / over
    size = math.hypot(over, ridge - eaves)
    for a, b in lengths(-h - 0.004, h + 0.004, (2 * h + 0.008) / 3 + 1e-6):
        middle = abs(a + b) < 0.01
        for out in (1.0, -1.0):
            count = 9
            normal = (0.0, out * (ridge - eaves) / size, over / size)
            reach = 0.3 if open_ and middle else 1.0
            for k in range(count):
                c, d = a + (b - a) * k / count, a + (b - a) * (k + 1) / count
                tint = shade(color, 0.92 + 0.16 * roll(k, int(a * 997), int(out)))
                foot = over * reach
                board: list[Vec3] = [
                    (c, 0.0, ridge), (d, 0.0, ridge), (d, out * foot, ridge - slope * foot), (c, out * foot, ridge - slope * foot)
                ]  # fmt: skip
                add(m, board, shade(tint, 0.6) if k == 0 and not middle else tint, normal)
            if not (open_ and middle):
                edge = tuple(sorted((out * (over - 0.002), out * over)))
                block(m, (a, b), edge, (eaves - 0.005, eaves), shade(color, 0.6), shade(color, 0.8))
    for a, b in lengths(-h - 0.004, h + 0.004, 0.06):
        block(
            m,
            (a, b),
            (-0.005, 0.005),
            (ridge - 0.002, ridge + 0.004),
            shade(color, 0.7),
            shade(color, 0.86),
        )


def strong_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A van of riveted iron plates for gold, silver and diamonds, edged in the metal it carries:
    a barred light at each end of its sides, and a heavy door with a lock, drawn back from the
    bars and chests inside when it is loaded."""
    h, wide, sign = e.half - 0.003, e.wide, sign_of(good)
    trim = {Good.GOLD: (212, 164, 66), Good.SILVER: (188, 196, 208)}.get(good, (140, 194, 222))
    body = shade(paint, 1.2)
    chassis(m, e, e.half, shade(paint, 0.9))
    start = len(m.faces)
    z = z0, z1 = (e.floor + 0.002, e.top)
    rise = 0.02
    roof = mixed((120, 120, 126), paint, 0.4)
    _far_van(m, h, wide, z, body, roof, z1 + rise)
    with m.coarse():
        m.box((-h, h), (-wide - 0.001, wide + 0.001), (z1 - 0.012, z1), trim)
    if full:
        _far_door(m, good, wide, (z0, z1 - 0.006), DOOR)
    if not keeping_fine():
        return
    left = (-h - DOOR) / 2
    for a, b in ((-h, -DOOR), (DOOR, h)):
        for out in (1.0, -1.0):
            on_side(m, (a, b), z, out * wide, out, body)
        middle = (a + b) / 2
        painted(
            m,
            [
                (middle - 0.0008, middle + 0.0008, z0, z1, shade(body, 0.6)),
                (a, a + 0.005, z0, z1, trim), (b - 0.005, b, z0, z1, trim),
                (a, b, z0, z0 + 0.0055, shade(body, 0.7)),
                (a, b, z1 - 0.0062, z1, trim),
                (a + 0.0062, b - 0.0062, z0 + 0.0085, z0 + 0.0093, shade(body, 0.7)),
                (middle - 0.026, middle + 0.026, z1 - 0.046, z1 - 0.0145, shade(trim, 0.9)),
                (middle - 0.0225, middle + 0.0225, z1 - 0.0425, z1 - 0.018, (34, 34, 40)),
                *(
                    (middle + du - 0.0011, middle + du + 0.0011, z1 - 0.0425, z1 - 0.018, BRIGHT_IRON)
                    for du in (-0.015, -0.005, 0.005, 0.015)
                ),
            ],
            wide,
            0.0006,
        )  # fmt: skip
        with m.finest():
            for k in range(9):
                u = a + 0.011 + (b - a - 0.022) * k / 8
                painted(
                    m,
                    [(u, u + PEN[0], z0 + 0.0125, z0 + 0.0125 + PEN[1], shade(body, 1.5))],
                    wide,
                    0.002,
                )
    _side_sign(m, sign, (left, z0 + 0.0345), wide + 0.0024)
    if not full:
        _side_sign(m, Sign("BANK", sign.ink), (-left, z0 + 0.0345), wide + 0.0024)
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), z, out, shade(body, 0.96))
        for v in (-wide, -0.002, wide - 0.005):
            tint = trim if abs(v) > 0.01 else shade(body, 0.7)
            on_end(m, end + out * 0.0006, (v, v + 0.005), z, out, tint)
        on_end(m, end + out * 0.0009, (-wide, wide), (z1 - 0.0062, z1), out, trim)
    if full:
        doorway(m, good, DOOR, wide, (z0, z1 - 0.004), body)
    span = (DOOR + 0.003, h - 0.004) if full else (-DOOR + 0.001, DOOR - 0.001)
    if not full:
        for out in (1.0, -1.0):
            on_side(m, (-DOOR, DOOR), z, out * wide, out, body)
    _strong_door(m, span, (z0 + 0.004, z1 - 0.0075), wide, body, trim)
    both_sides(m, start)
    canvas_roof(m, h, wide, z1, rise, roof, 0.11)


def _strong_door(
    m: Model,
    span: tuple[float, float],
    z: tuple[float, float],
    wide: float,
    body: RGB,
    trim: RGB,
) -> None:
    """A door of thick plate, crossed by two bars and locked in the middle by a wheel."""
    (a, b), (z0, z1) = span, z
    c, middle = (a + b) / 2, (z0 + z1) / 2
    patches = [
        (a, b, z0, z1, shade(body, 0.56)), (a + 0.002, b - 0.002, z0 + 0.002, z1 - 0.002, shade(body, 1.1)),
        (a + 0.008, b - 0.008, z0 + 0.009, z1 - 0.009, shade(body, 0.8)),
        (a + 0.01, b - 0.01, z0 + 0.011, z1 - 0.011, shade(body, 1.0)),
    ]  # fmt: skip
    patches += [
        (a + 0.002, b - 0.002, at - 0.0026, at + 0.0026, shade(body, 1.4))
        for at in (z0 + 0.023, z1 - 0.023)
    ]
    painted(m, patches, wide, 0.0024)
    ring, _ = circle(10)
    for out in (1.0, -1.0):
        for r, lift, tint in (
            (0.0155, 0.0034, trim),
            (0.011, 0.0037, shade(body, 0.5)),
            (0.0045, 0.0042, trim),
        ):
            disc: list[Vec3] = [
                (c + r * p, out * (wide + lift), middle + r * 0.86 * q) for p, q in ring[:-1]
            ]
            add(m, disc, tint, (0, out, 0))
        for turn in (0.5, 1.5, 2.5):
            du, dz = math.cos(turn) * 0.014, math.sin(turn) * 0.012
            brace(
                m,
                (c - du, middle - dz),
                (c + du, middle + dz),
                0.0034,
                out * (wide + 0.004),
                out,
                shade(trim, 1.1),
            )


def plaque(
    m: Model, text: str, middle: tuple[float, float], v: float, ink: RGB, board: RGB
) -> None:
    """A name on a board of its own hung `v` out on both sides of something round, a piece of it
    for each letter, so none is painted under the round side behind it."""
    (u, z), high = middle, 3.6 * DOT[1]
    for out in (1.0, -1.0):
        left = out * u - (width(text, True) - 1) * DOT[0] / 2
        start, _ = on_dots(left, z, v)
        for k, letter in enumerate(text):
            dots = strokes(letter, True)[0]
            a = start - DOT[0] * (0.6 if k else 1.1)
            b = start + DOT[0] * (dots + (0.4 if k + 1 < len(text) else 0.9))
            span = (a, b) if out > 0 else (-b, -a)
            on_side(m, span, (z - high, z + high), out * v, out, shade(board, 0.62))
            on_side(m, span, (z - high + 0.0036, z + high - 0.0036), out * (v + 0.0002), out, board)
            at = start + (dots - 1) * DOT[0] / 2
            lettering(m, letter, (out * at, z), v + 0.0005, ink, block=True, only=out)
            start += (dots + 1) * DOT[0]


def cask_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """Two giant casks lying along a wagon on timber cradles, hooped in iron, their name painted
    on their staves, and at the front a platform with a ladder, where a loaded one carries a few
    kegs besides."""
    h, wide, sign = e.half, e.wide, sign_of(good)
    wine = good == Good.WINE
    wood = (150, 84, 54) if wine else (214, 144, 58)
    hoop = (74, 66, 66) if wine else (236, 204, 120)
    head = (126, 34, 56) if wine else (246, 226, 180)
    chassis(m, e, h, shade(paint, 0.9))
    z = deck(m, e, h, paint, False)
    r = 0.0555 if e.generation == 3 else 0.061
    middle = z + 0.005 + r
    long = (2 * h - 0.07) / 2
    places = [-h + 0.008 + long * (k + 0.5) for k in range(2)]
    with m.coarse():
        for u in places:
            m.box(
                (u - long / 2 + 0.004, u + long / 2 - 0.004),
                (-r, r),
                (z + 0.01, middle + r * 0.7),
                wood,
            )
            m.box(
                (u - long / 2 + 0.02, u + long / 2 - 0.02),
                (-r * 0.6, r * 0.6),
                (z + 0.01, middle + r),
                wood,
            )
    if keeping_fine():
        for u in places:
            half = long / 2 - 0.004
            shares = (-1.0, -0.95, -0.87, -0.79, -0.6, -0.53, 0.53, 0.6, 0.79, 0.87, 0.95, 1.0)
            profile = [(r * (1 - 0.13 * max(0.0, abs(s) - 0.3) ** 1.2), half * s) for s in shares]
            hoops = {0: hoop, 2: hoop, 4: hoop, 6: hoop, 8: hoop, 10: hoop}
            bands = [hoops.get(n, wood) for n in range(len(shares) - 1)]
            near = r * drum(
                m, (u, 0.0, middle), profile, bands, shade(wood, 1.16), (1.0, 0.88, 1.06, 0.94, 1.1)
            )
            ring, _ = circle(14)
            for out in (1.0, -1.0):
                far = u + out * (half + 0.0005)
                disc: list[Vec3] = [
                    (far, r * 0.66 * c, middle + r * 0.66 * s) for c, s in ring[:-1]
                ]
                add(m, disc, head, (out, 0, 0))
            for at in (-half * 0.62, half * 0.62):
                for side in ((0.016, wide - 0.016), (-wide + 0.016, -0.016)):
                    block(
                        m,
                        (u + at - 0.007, u + at + 0.007),
                        side,
                        (z - 0.002, z + 0.018),
                        TIMBER,
                        shade(TIMBER, 1.2),
                    )
            board = (104, 34, 48) if wine else (150, 72, 32)
            painted(
                m, [(u - 0.043, u + 0.043, middle - 0.0215, middle + 0.0235, board)], near, 0.0006
            )
            lettering(m, sign.name, (u, middle + 0.001), near + 0.0012, sign.ink)
            turned(m, (u, 0.0, middle + r - 0.002), ((0.012, 0.0), (0.012, 0.006), (0.009, 0.009)),
                   (IRONWORK, BRIGHT_IRON), sides=8, top=shade(hoop, 1.1) if full else DARK)  # fmt: skip
            if full:
                for out in (1.0, -1.0):
                    tap = (u + half * 0.16, u + half * 0.16 + 0.0062)
                    on_side(
                        m, tap, (middle - 0.046, middle - 0.038), out * (r + 0.0012), out, BRASS
                    )
    front = Bed(0.026, wide - 0.014, z, h - 0.033)
    if not keeping_fine():
        return
    for k in range(4):
        low = z + 0.02 + 0.024 * k
        block(m, (h - 0.063, h - 0.0605), (-0.013, 0.013), (low, low + 0.003), BRIGHT_IRON)
    if full:
        amber = shade(wood, 1.06)
        for layer in range(2):
            for i, j, u, v in front.spots(0.06, 0.062, 2):
                keg(
                    m,
                    (u, v, z + 0.046 * layer),
                    shade(amber, 0.94 + 0.12 * roll(i, j, layer)),
                    head,
                    hoop,
                    0.0245,
                    0.045,
                )


def vat_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """Three tall vats of cedar standing on a wagon, bound in plaited bamboo, for soy sauce and
    miso: lids weighed down with stones over full ones, empty ones open."""
    h, wide, sign = e.half, e.wide, sign_of(good)
    soy = good == Good.SOY_SAUCE
    wood, hoop = ((112, 68, 46), (216, 172, 98)) if soy else ((212, 166, 108), (158, 112, 60))
    chassis(m, e, h, shade(paint, 0.9))
    z = deck(m, e, h, paint, False)
    r = min(wide - 0.007, h / 3 - 0.006)
    high = 0.098 if e.generation == 3 else 0.11
    places = [(-h + 0.006) + (2 * h - 0.012) * (k + 0.5) / 3 for k in range(3)]
    with m.coarse():
        for u in places:
            m.box((u - r * 0.85, u + r * 0.85), (-r * 0.85, r * 0.85), (z, z + high), wood)
            tint = (186, 180, 170) if full else DARK
            m.box(
                (u - r * 0.6, u + r * 0.6), (-r * 0.6, r * 0.6), (z + high, z + high + 0.004), tint
            )
    if not keeping_fine():
        return
    for k, u in enumerate(places):
        w = r * 0.93
        profile = ((w, 0.0), (w, high * 0.07), (w, high * 0.14), (w * 1.02, high * 0.62),
                   (w * 1.03, high * 0.7), (w * 1.06, high * 0.86), (w * 1.07, high * 0.94), (w * 1.08, high))  # fmt: skip
        bands = (wood, hoop, wood, hoop, wood, hoop, shade(wood, 1.1))
        turned(m, (u, 0.0, z), profile, bands, sides=16, tints=(1.0, 0.86, 1.1, 0.94),
               top=shade(wood, 1.24 if full else 0.4))  # fmt: skip
        board = (150, 48, 40) if soy else (134, 78, 40)
        plaque(m, sign.name, (u, z + high * 0.385), w * 1.02 + 0.004, sign.ink, board)
        if full:
            lid = z + high
            turned(m, (u, 0.0, lid - 0.003), ((w * 0.86, 0.0), (w * 0.86, 0.007)), (shade(wood, 0.8),), sides=14,
                   top=shade(hoop, 0.94) if soy else (232, 206, 160))  # fmt: skip
            for n in range(6):
                angle = 2 * math.pi * (n + 0.3 * k) / 5
                far = 0.0 if n == 5 else 0.021
                at = (
                    u + far * math.cos(angle),
                    far * math.sin(angle),
                    lid + (0.004 if n < 5 else 0.013),
                )
                grey = pick(((176, 174, 168), (146, 144, 142), (200, 196, 188)), k, n)
                dome(m, at, 0.0125, 0.0125, (grey, shade(grey, 0.88)), n, 6)


def _tank_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A riveted iron tank lying along the wagon, strapped down between end timbers, with a dome,
    a ladder up to it and the good's name in big letters; a loaded one's lid is shut and its side
    wet under it, an empty one's stands open."""
    h, wide, sign = e.half, e.wide, sign_of(good)
    iron = mixed(paint, (70, 68, 74), 0.1)
    chassis(m, e, h, shade(IRONWORK, 0.86))
    z = deck(m, e, h, shade(IRONWORK, 1.0), False)
    r = 0.054 if e.generation == 3 else 0.06
    half, middle = h - 0.018, z + 0.004 + r
    crown = middle + r
    with m.coarse():
        m.box((-half, half), (-r, r), (z, middle + r * 0.62), iron)
        m.box((-half + 0.004, half - 0.004), (-r * 0.7, r * 0.7), (z, crown), iron)
        m.box((-0.03, 0.03), (-0.026, 0.026), (crown - 0.01, crown + 0.016), shade(iron, 1.15))
    if not keeping_fine():
        return
    seam, count = 0.0024, 3
    profile, bands = [(r * 0.84, -half), (r, -half + 0.006)], [shade(iron, 1.1)]
    cuts = lengths(-half + 0.006, half - 0.006, (2 * half - 0.012) / count + 1e-6)
    for k, (_, b) in enumerate(cuts):
        last = k + 1 == len(cuts)
        profile.append((r, b if last else b - seam))
        bands.append(shade(iron, 0.97 + 0.07 * (k % 2)))
        if not last:
            profile.append((r, b + seam))
            bands.append(shade(iron, 0.66))
    profile.append((r * 0.84, half))
    bands.append(shade(iron, 1.1))
    near = r * drum(m, (0.0, 0.0, middle), profile, bands, shade(iron, 1.04))
    for u in (-half * 0.36, half * 0.36):
        drum(m, (u, 0.0, middle), ((r + 0.001, -0.0034), (r + 0.001, 0.0034)), (BRIGHT_IRON,))
        for side in ((0.02, wide - 0.012), (-wide + 0.012, -0.02)):
            block(m, (u - 0.01, u + 0.01), side, (z - 0.002, z + 0.02), shade(TIMBER, 0.8), TIMBER)
    for end in (h - 0.0125, -h + 0.0125):
        block(m, (end - 0.0045, end + 0.0045), (-wide + 0.006, wide - 0.006), (z - 0.002, z + 0.026),
              shade(TIMBER, 0.86), TIMBER)  # fmt: skip
    board = shade(iron, 0.68) if good == Good.OIL else (250, 232, 160)
    for u in (-half * 0.664, half * 0.664):
        reach = (width(sign.name) / 2 + 2) * DOT[0]
        painted(m, [(u - reach, u + reach, middle - 0.0225, middle + 0.0225, board)], near, 0.0006)
        lettering(m, sign.name, (u, middle), near + 0.0012, sign.ink)
    turned(m, (0.0, 0.0, crown - 0.006), ((0.0285, 0.0), (0.0285, 0.0155), (0.02, 0.0205)), (shade(iron, 1.12), shade(iron, 1.3)),
           sides=12, top=shade(iron, 1.36) if full else DARK)  # fmt: skip
    if full:
        turned(
            m,
            (0.0, 0.0, crown + 0.0145),
            ((0.0075, 0.0), (0.0075, 0.005)),
            (BRASS,),
            sides=7,
            top=BRASS,
        )
        wet = shade(LOADS[good].color, 0.6) if good == Good.OIL else shade(iron, 0.72)
        for out in (1.0, -1.0):
            for du, deep in ((0.034, 0.03), (0.0405, 0.018)):
                on_side(
                    m,
                    (du, du + 0.0042),
                    (middle + r * 0.55 - deep, middle + r * 0.55),
                    out * (r + 0.0018),
                    out,
                    wet,
                )
    else:
        lid: list[Vec3] = [
            (-0.013, 0.0, crown + 0.0145),
            (0.013, 0.0, crown + 0.0145),
            (0.013, 0.0, crown + 0.034),
            (-0.013, 0.0, crown + 0.034),
        ]
        for way in (1.0, -1.0):
            add(m, [(a, way * 0.0006, c) for a, _, c in lid], shade(iron, 1.2), (0, way, 0))
    for out in (1.0, -1.0):
        for du in (-0.009, 0.009):
            on_side(
                m,
                (-0.04 + du - 0.0011, -0.04 + du + 0.0011),
                (z - 0.004, crown - 0.004),
                out * (r + 0.004),
                out,
                BRIGHT_IRON,
            )
        for k in range(8):
            low = z + 0.006 + (crown - z - 0.018) * k / 7
            on_side(m, (-0.049, -0.031), (low, low + 0.0024), out * (r + 0.0043), out, BRIGHT_IRON)


def _gas_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """Long cylinders of gas strapped down side by side, blue with white ends and red guards over
    their valves, a third one on top of two when the wagon is loaded."""
    h, wide, sign = e.half, e.wide, sign_of(good)
    chassis(m, e, h, shade(paint, 0.8))
    z = deck(m, e, h, shade(paint, 0.9), False)
    r = 0.0335 if e.generation == 3 else 0.037
    half = h - 0.03
    blue = (96, 148, 200)
    rows = (
        (wide - r - 0.002, z + 0.004 + r),
        (-wide + r + 0.002, z + 0.004 + r),
        (0.0, z + 0.003 + r * 2.62),
    )[: 3 if full else 2]
    peak = z + (3.66 * r if full else 2 * r) + 0.004
    with m.coarse():
        m.box((-half, half), (-wide + 0.004, wide - 0.004), (z, z + 2 * r), blue)
        if full:
            m.box((-half, half), (-r * 0.8, r * 0.8), (z + 2 * r, z + 3.5 * r), shade(blue, 1.1))
    if not keeping_fine():
        return
    for n, (v, middle) in enumerate(rows):
        cuts = [
            -half,
            -half + 0.012,
            -half + 0.03,
            -half * 0.33,
            half * 0.33,
            half - 0.03,
            half - 0.012,
            half,
        ]
        sizes = (0.5, 0.94, 1.0, 1.0, 1.0, 1.0, 0.94, 0.5)
        profile = [(r * s, c) for s, c in zip(sizes, cuts, strict=True)]
        white = (232, 234, 230)
        tone = shade(blue, 0.96 + 0.06 * n)
        flat_ = drum(
            m,
            (0.0, v, middle),
            profile,
            (white, white, tone, tone, tone, white, white),
            shade(white, 0.8),
        )
        for out in (1.0, -1.0):
            end = out * (half + 0.0055)
            block(m, tuple(sorted((end - 0.0055, end + 0.0055))), (v - 0.006, v + 0.006), (middle - 0.006, middle + 0.006),
                  (206, 52, 44) if full else BRASS)  # fmt: skip
    for u in (-half * 0.66, half * 0.66):
        for side in (1.0, -1.0):
            v = side * (wide - 0.0035)
            block(
                m,
                (u - 0.0034, u + 0.0034),
                tuple(sorted((v - 0.0028, v + 0.0028))),
                (z - 0.004, z + 0.07),
                IRONWORK,
                BRIGHT_IRON,
            )
            brace_: list[Vec3] = [(u - 0.0034, side * (wide - 0.004), z + 0.069), (u + 0.0034, side * (wide - 0.004), z + 0.069),
                                  (u + 0.0034, 0.0, peak), (u - 0.0034, 0.0, peak)]  # fmt: skip
            add(m, brace_, BRIGHT_IRON, way_out(brace_, (u, 0.0, z)))
    out = wide - r - 0.002 + r * flat_
    painted(
        m,
        [(-0.036, 0.036, z + 0.004 + r - 0.0145, z + 0.004 + r + 0.0145, (236, 238, 232))],
        out,
        0.0004,
    )
    lettering(m, sign.name, (0.0, z + 0.004 + r), out + 0.0008, (40, 78, 130), block=True, gap=2)


def _jar_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """Twelve stoneware jars of acid in two rows, each in its own frame of timber and straw,
    stoppered green when they are full and open when they are empty."""
    h, wide, sign = e.half, e.wide, sign_of(good)
    chassis(m, e, h, shade(paint, 0.86))
    z = deck(m, e, h, paint, False)
    clay = (206, 160, 106)
    bed = Bed(h - 0.01, wide - 0.005, z)
    with m.coarse():
        m.box((-h + 0.012, h - 0.012), (-wide + 0.006, wide - 0.006), (z, z + 0.05), clay)
        tint = (112, 170, 84) if full else shade(clay, 0.7)
        m.box((-h + 0.02, h - 0.02), (-wide * 0.6, wide * 0.6), (z + 0.05, z + 0.066), tint)
        m.box((-h, h), (-wide, wide), (z + 0.018, z + 0.03), paint)
    if not keeping_fine():
        return
    count = 6
    for i, j, u, v in bed.spots(2 * bed.half / count, 0.07, 2):
        tone = shade(clay, 0.92 + 0.16 * roll(i, j))
        turned(
            m, (u, v, z),
            ((0.026, 0.0), (0.0305, 0.012), (0.031, 0.036), (0.0235, 0.052), (0.0125, 0.059), (0.0125, 0.066), (0.015, 0.067), (0.0145, 0.0705)),
            (shade(tone, 0.8), tone, shade(tone, 1.1), shade(tone, 1.04), tone, tone, shade(tone, 1.2)),
            sides=11, top=(122, 186, 88) if full else DARK, tints=(1.0, 0.9, 1.06),
        )  # fmt: skip
        if full:
            turned(
                m,
                (u, v, z + 0.0705),
                ((0.0105, 0.0), (0.009, 0.006)),
                ((122, 186, 88),),
                sides=8,
                top=(158, 214, 120),
            )
    frame = shade(paint, 1.14)
    cuts = lengths(-h + 0.004, h - 0.004, 2 * (h - 0.004) / count + 1e-6)
    reach = cuts[len(cuts) // 2][1]
    for side in (1.0, -1.0):
        v = side * (wide - 0.004)
        for a, b in cuts:
            for low in (z + 0.016, z + 0.0385):
                if max(-a, b) > reach + 1e-6:
                    ledge(m, (a, b), v, 0.004, (low, low + 0.0052), side, frame, shade(frame, 1.16))
        for a in [a for a, _ in cuts if abs(a) > reach - 1e-6] + [h - 0.004]:
            c = min(max(a, -h + 0.0065), h - 0.0065)
            block(
                m,
                (c - 0.0028, c + 0.0028),
                tuple(sorted((v, v + side * 0.0046))),
                (z - 0.003, z + 0.048),
                shade(frame, 0.94),
                shade(frame, 1.2),
            )
    for end in (h - 0.006, -h + 0.006):
        for low in (z + 0.016, z + 0.0385):
            block(
                m,
                (end - 0.0022, end + 0.0022),
                (-wide + 0.002, wide - 0.002),
                (low, low + 0.0052),
                frame,
                shade(frame, 1.16),
            )
    board = [(-reach, reach, z + 0.0065, z + 0.0355, shade(paint, 0.62)),
             (-reach + 0.002, reach - 0.002, z + 0.0085, z + 0.0335, shade(paint, 0.82))]  # fmt: skip
    painted(m, board, wide - 0.0002, 0.0)
    lettering(m, sign.name, (0.0, z + 0.021), wide + 0.0006, sign.ink, block=True, gap=2)


def _furniture_van(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A remover's horse-drawn van riding on a flat wagon, lettered in gold, and when it is loaded
    the chairs and tables that did not fit in it standing behind."""
    h, wide = e.half, e.wide
    chassis(m, e, h, shade(paint, 0.82))
    z = deck(m, e, h, paint, False)
    a, b = -h + 0.012, h - 0.158
    body, dark = (146, 44, 42), (104, 30, 32)
    low, high = z + 0.02, e.top + 0.004
    w = wide - 0.009
    with m.coarse():
        m.box((a, b), (-w, w), (low, high), body)
        m.box(
            (a - 0.002, b + 0.002), (-w - 0.002, w + 0.002), (high, high + 0.012), (206, 196, 170)
        )
    if keeping_fine():
        long = (b - a) / 2
        for c, d in ((a, a + long), (a + long, b)):
            for out in (1.0, -1.0):
                on_side(m, (c, d), (low, high), out * w, out, body)
            patches = [
                (c, d, low, low + 0.005, dark), (c, d, high - 0.02, high, (232, 208, 150)),
                (c, d, high - 0.0222, high - 0.02, dark), (c + 0.005, d - 0.005, low + 0.0085, low + 0.0105, BRASS),
                (c + 0.005, d - 0.005, high - 0.0285, high - 0.0265, BRASS),
                (c + 0.005, c + 0.007, low + 0.0085, high - 0.0265, BRASS), (d - 0.007, d - 0.005, low + 0.0085, high - 0.0265, BRASS),
            ]  # fmt: skip
            painted(m, patches, w, 0.0006)
        mid = (a + b) / 2
        for out in (1.0, -1.0):
            for text, du in (("REMO", -long / 2), ("VALS", long / 2)):
                at = (mid + out * du, (low + high) / 2 - 0.008)
                lettering(m, text, at, w + 0.0024, (244, 206, 120), only=out)
        for end, out in ((b, 1.0), (a, -1.0)):
            on_end(m, end, (-w, w), (low, high), out, shade(body, 0.94))
            on_end(m, end + out * 0.0005, (-w, w), (high - 0.02, high), out, (232, 208, 150))
            for v in (-w + 0.004, 0.0008):
                on_end(
                    m,
                    end + out * 0.0007,
                    (v, v + w - 0.0048),
                    (low + 0.005, high - 0.0245),
                    out,
                    dark,
                )
                on_end(
                    m,
                    end + out * 0.0011,
                    (v + 0.002, v + w - 0.0068),
                    (low + 0.007, high - 0.0265),
                    out,
                    shade(body, 1.1),
                )
        _wheels_under(m, (a + 0.032, b - 0.032), z, w)
        start = len(m.faces)
        canvas_roof(m, (b - a) / 2, w, high, 0.013, (222, 212, 186), 0.07)
        m.move(start, (a + b) / 2, 0.0)
    if full:
        loaded(m, good, Bed(0.066, wide - 0.011, z, h - 0.076))


def _wheels_under(m: Model, axles: tuple[float, float], z: float, wide: float) -> None:
    """The small wheels a road van stands on, chocked on the deck."""
    ring, _ = circle(10)
    r = 0.0165
    for u in axles:
        for out in (1.0, -1.0):
            v = out * (wide - 0.004)
            for share, lift, tint in (
                (1.0, 0.0, (64, 56, 52)),
                (0.76, 0.0005, (206, 160, 62)),
                (0.3, 0.001, (64, 56, 52)),
            ):
                disc: list[Vec3] = [
                    (u + r * share * c, v + out * (0.004 + lift), z + r + r * share * s)
                    for c, s in ring[:-1]
                ]
                add(m, disc, tint, (0, out, 0))
            block(
                m,
                (u + r, u + r + 0.01),
                tuple(sorted((v - 0.003, v + 0.003))),
                (z, z + 0.008),
                TIMBER,
            )


# How high over the floor the end of a wagon with a cab behind it hides the cab.
SIDES: dict[Builder, float] = {_open_wagon: OPEN, _mineral_wagon: DEEP}

BUILDERS: dict[Good, Builder] = {
    Good.WINE: cask_wagon,
    Good.BEER: cask_wagon,
    Good.SOY_SAUCE: vat_wagon,
    Good.MISO: vat_wagon,
    Good.OIL: _tank_wagon,
    Good.FUEL: _tank_wagon,
    Good.GAS: _gas_wagon,
    Good.CHEMICALS: _jar_wagon,
    Good.FURNITURE: _furniture_van,
    Good.CARS: _motor_wagon,
}
