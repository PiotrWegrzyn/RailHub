"""The wagons and carriages of the first two generations (railroads.ui.pixel.wagon_eras): the
pioneers' black coal wagons shaped like a hopper, low trucks on big spoked wheels with their load
in the open, pens and cages for animals and carriages built like stagecoaches, as on the
Liverpool and Manchester Railway's prints of 1831; and the planked open wagons, cattle wagons and
teak compartment coaches of the 1850s.

Goods ride in the open (railroads.ui.pixel.wagon_loads), as they did before covered vans, so a
loaded wagon shows what it carries; an empty one tells it by its paint (PAINT), which is in the
good's colour, faded. The wheels run on the rails and everything under a wagon stays within its
body.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_loads import HERDS, LOADS, loaded
from railroads.ui.pixel.wagon_shapes import (
    Bed,
    add,
    block,
    brace,
    circle,
    flat,
    ledge,
    on_end,
    on_side,
    pieces,
    roll,
    rolled,
    way_out,
)

# Each good's wagon's paint, when it was new: the good's colour.
PAINT: dict[Good, RGB] = {
    Good.WHEAT: (186, 144, 74),
    Good.APPLES: (162, 70, 56),
    Good.BANANAS: (184, 164, 74),
    Good.DATES: (128, 92, 62),
    Good.ORANGES: (196, 120, 56),
    Good.SUGAR: (122, 138, 84),
    Good.HONEY: (200, 148, 62),
    Good.FISH: (92, 122, 146),
    Good.CANS: (186, 112, 62),
    Good.BREAD: (176, 126, 78),
    Good.LOGS: (116, 90, 66),
    Good.PLANKS: (130, 102, 74),
    Good.WOOD_CHIPS: (150, 120, 82),
    Good.COAL: (92, 90, 94),
    Good.IRON: (150, 84, 64),
    Good.COPPER: (172, 108, 72),
    Good.GOLD: (70, 68, 74),
    Good.DIAMONDS: (78, 88, 110),
    Good.SILVER: (86, 90, 100),
    Good.OIL: (76, 74, 84),
    Good.SALT: (158, 166, 178),
    Good.WOOL: (182, 172, 146),
    Good.COTTON: (186, 182, 168),
    Good.GRAPES: (108, 74, 118),
    Good.COFFEE: (112, 78, 56),
    Good.RUBBER: (84, 82, 78),
    Good.WAX: (192, 176, 118),
    Good.FERTILISER: (158, 154, 112),
    Good.INCENSE: (138, 106, 152),
    Good.FURS: (122, 92, 68),
    Good.SILK: (194, 178, 146),
    Good.COCOA: (138, 86, 56),
    Good.STEEL: (112, 124, 142),
    Good.TOOLS: (104, 118, 140),
    Good.FUEL: (186, 158, 62),
    Good.GAS: (98, 140, 180),
    Good.CHEMICALS: (118, 148, 90),
    Good.FURNITURE: (146, 100, 62),
    Good.CLOTHES: (176, 108, 138),
    Good.BARRELS: (156, 114, 72),
    Good.WINE: (124, 52, 68),
    Good.ELECTRONICS: (68, 92, 116),
    Good.GUNS: (106, 114, 72),
    Good.GOODS: (70, 96, 150),
    Good.CLAY: (162, 102, 72),
    Good.LIMESTONE: (168, 164, 148),
    Good.SAND: (184, 166, 114),
    Good.POTATOES: (150, 122, 82),
    Good.RICE: (184, 170, 132),
    Good.SOYBEANS: (158, 154, 96),
    Good.MAIZE: (200, 160, 64),
    Good.SOY_SAUCE: (102, 66, 52),
    Good.TOFU: (182, 188, 184),
    Good.MISO: (160, 120, 78),
    Good.TEA: (98, 126, 80),
    Good.DRIED_FISH: (158, 136, 98),
    Good.CATTLE: (142, 104, 72),
    Good.PIGS: (136, 98, 84),
    Good.CHICKENS: (182, 158, 112),
    Good.EGGS: (188, 168, 128),
    Good.SHEEP: (104, 136, 132),
    Good.FLAX: (112, 122, 162),
    Good.HOPS: (118, 142, 80),
    Good.MACHINERY: (92, 112, 100),
    Good.BRICKS: (156, 80, 62),
    Good.CEMENT: (148, 148, 144),
    Good.GLASS: (112, 154, 168),
    Good.BEER: (196, 134, 56),
    Good.VODKA: (156, 178, 196),
    Good.SAKE: (186, 168, 136),
    Good.LEATHER: (136, 92, 60),
    Good.SHOES: (112, 76, 56),
    Good.PLASTICS: (186, 92, 100),
    Good.APPLIANCES: (182, 188, 194),
    Good.PAPER: (186, 178, 152),
    Good.NEWSPAPERS: (138, 138, 132),
    Good.REFINED_SUGAR: (136, 152, 190),
    Good.PORCELAIN: (112, 138, 190),
    Good.MEAT: (172, 80, 70),
    Good.MILK: (188, 198, 202),
    Good.DAIRY: (208, 178, 98),
    Good.POTS: (166, 102, 74),
    Good.STOVE_TILES: (92, 126, 158),
    Good.CASTINGS: (86, 88, 94),
    Good.SAUSAGES: (154, 76, 60),
    Good.JUICE: (206, 132, 58),
    Good.COLA: (168, 46, 48),
    Good.LUXURIES: (112, 66, 124),
}
BARE: RGB = (134, 112, 88)
# The soot and dust a wagon's paint fades into, and how far it has.
DUST: RGB = (126, 114, 100)
FADED = 0.24

TIMBER: RGB = (128, 98, 70)
DECK: RGB = (124, 98, 72)
INSIDE: RGB = (70, 56, 44)
IRONWORK: RGB = (88, 84, 82)
WHEEL: RGB = (122, 114, 106)
WELL: RGB = (40, 36, 34)
BRIGHT_IRON: RGB = (146, 140, 132)
BRASS: RGB = (206, 162, 70)
CHALK: RGB = (206, 200, 184)

# How far from the middle the wheels run, over the rails, and half how thick they are; and how
# far within a wagon's sides its solebars stand, with room for the guards and boxes of its axles.
TREAD = 0.0465
THICK = 0.0055
SOLE_WITHIN = 0.0095

# Goods that go in the pioneers' hopper wagons, on trucks between stakes and behind iron bars, and
# all that go by wagon at all.
MINERALS = frozenset(
    {Good.COAL, Good.IRON, Good.COPPER, Good.LIMESTONE, Good.CLAY, Good.SAND, Good.WOOD_CHIPS}
)
STAKED = frozenset({Good.LOGS, Good.PLANKS, Good.STEEL, Good.SUGAR})
BARRED = frozenset({Good.GOLD, Good.SILVER, Good.DIAMONDS})
CARRIED = frozenset(LOADS) | frozenset(HERDS)


def early_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """A wagon of the first two generations for a good, loaded or empty."""
    paint = mixed(PAINT.get(good, BARE), DUST, FADED)
    if good in HERDS:
        _pen(m, good, full, e, paint)
    elif good in BARRED:
        _strong_wagon(m, good, full, e, paint)
    elif good in STAKED:
        _stake_wagon(m, good, full, e, paint)
    elif good in MINERALS and e.dumb:
        _chaldron(m, good, full, e, paint)
    elif e.dumb:
        _truck(m, good, full, e, paint)
    else:
        _open_wagon(m, good, full, e, paint)


def mixed(a: RGB, b: RGB, share: float) -> RGB:
    """`a` with `share` of the way to `b`."""
    return (
        round(a[0] + (b[0] - a[0]) * share),
        round(a[1] + (b[1] - a[1]) * share),
        round(a[2] + (b[2] - a[2]) * share),
    )


def lengths(u0: float, u1: float, longest: float) -> list[tuple[float, float]]:
    return pieces((u0, u1), longest)


# Running gear ----------------------------------------------------------------------------------


def chassis(
    m: Model,
    e: Era,
    h: float,
    paint: RGB,
    axles: tuple[float, ...] | None = None,
    sunk: float = 0.0,
) -> None:
    """A timber frame on spoked wheels: solebars and headstocks `sunk` under the floor, the
    wheels on the rails inside them, each axle in an iron guard under a leaf spring, a hand brake
    along one side, buffers, hooks and a chain."""
    r, top, sole = e.wheel, e.floor - sunk, e.wide - SOLE_WITHIN
    low = top - 0.02
    axles = axles or (h * 0.58, -h * 0.58)
    with m.coarse():
        m.box((-h, h), (-sole, sole), (low, top), paint)
        for u in axles:
            for v in (TREAD, -TREAD):
                m.box(
                    (u - r * 0.9, u + r * 0.9), (v - THICK, v + THICK), (0.0, 2 * r), (70, 64, 60)
                )
    if not keeping_fine():
        return
    for u in axles:
        spoked_pair(m, u, r)
    for a, b in lengths(-h, h, 0.07):
        for out in (1.0, -1.0):
            tint = shade(paint, 0.92 + 0.12 * roll(int(a * 1000), int(out)))
            on_side(m, (a, b), (low, top), out * sole, out, tint)
            on_side(m, (a, b), (low, low + 0.004), out * (sole + 0.0004), out, shade(paint, 0.66))
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-e.wide * 0.96, e.wide * 0.96), (low - 0.001, top), out, shade(paint, 0.9))
    for u in axles:
        for out in (1.0, -1.0):
            axle_guard(m, u, r, low, sole + 0.0012, out)
    _brake(m, axles, r, low, sole + 0.0052)
    _ends(m, e, h, low, top)


def spoked_pair(m: Model, u: float, r: float, color: RGB = WHEEL, spokes: int = 4) -> None:
    """The two wheels of an axle at `u`: a tyre, spokes showing the dark between them and a hub,
    on the side that shows."""
    ring, _ = circle(12)
    for out in (1.0, -1.0):
        v = out * TREAD
        rolled(m, (u, v, r), ((r, -THICK), (r, THICK)), (shade(BRIGHT_IRON, 0.9),), sides=12)
        face = v + out * THICK
        for share, lift, tint in ((1.0, 0.0, shade(BRIGHT_IRON, 1.04)), (0.8, 0.0005, WELL)):
            disc: list[Vec3] = [
                (u + r * share * c, face + out * lift, r + r * share * s) for c, s in ring[:-1]
            ]
            add(m, disc, tint, (0, out, 0))
        far = r * 0.84
        for k in range(spokes):
            turn = math.pi * (k + 0.5) / spokes
            du, dz = math.cos(turn) * far, math.sin(turn) * far
            near = face + out * 0.0009
            brace(m, (u - du, r - dz), (u + du, r + dz), 0.0052, near, out, shade(color, 1.1))
        hub: list[Vec3] = [
            (u + r * 0.24 * c, face + out * 0.0012, r + r * 0.24 * s) for c, s in ring[:-1:2]
        ]
        add(m, hub, shade(BRIGHT_IRON, 1.1), (0, out, 0))


def axle_guard(m: Model, u: float, r: float, low: float, far: float, out: float) -> None:
    """The iron guard `far` out round one end of an axle hanging from the solebar, its axle box, and
    the leaf spring over it."""
    v = out * far
    for lean in (1.0, -1.0):
        brace(
            m,
            (u + lean * 0.021, low + 0.001),
            (u + lean * 0.0075, r - 0.004),
            0.0046,
            v,
            out,
            IRONWORK,
        )
    box, spring, lift = (116, 104, 92), shade(IRONWORK, 1.16), v + out * 0.0006
    ledge(
        m,
        (u - 0.0085, u + 0.0085),
        lift,
        0.0064,
        (r - 0.008, r + 0.006),
        out,
        box,
        (150, 136, 120),
        True,
    )
    ledge(
        m,
        (u - 0.022, u + 0.022),
        lift,
        0.0064,
        (r + 0.0115, r + 0.016),
        out,
        spring,
        shade(spring, 1.2),
    )
    on_side(
        m,
        (u - 0.011, u + 0.011),
        (r + 0.0065, r + 0.0115),
        lift + out * 0.0064,
        out,
        shade(spring, 0.9),
    )


def _brake(m: Model, axles: tuple[float, ...], r: float, low: float, far: float) -> None:
    """A wooden brake block at one wheel on each side, worked by a long iron lever `far` out."""
    front, back = axles[0], axles[-1]
    at = front - r - 0.005
    for out in (1.0, -1.0):
        on_side(
            m,
            (at - 0.005, at + 0.004),
            (r * 0.6, r * 1.5),
            out * (TREAD + 0.005),
            out,
            (112, 78, 50),
        )
        brace(
            m,
            (at, r * 1.05),
            (back + r * 0.7, low - 0.006),
            0.0042,
            out * far,
            out,
            BRIGHT_IRON,
        )


def _ends(m: Model, e: Era, h: float, low: float, top: float) -> None:
    """What joins one wagon to the next: the solebars' own ends bound in iron for buffers at
    first, and later round ones on sprung rams, with a hook and a link of chain between."""
    middle = (low + top) / 2
    ring, _ = circle(8)
    for end, out in ((h, 1.0), (-h, -1.0)):
        for v in (0.046, -0.046):
            if e.dumb:
                ram = tuple(sorted((end, end + out * 0.018)))
                block(
                    m,
                    ram,
                    (v - 0.0105, v + 0.0105),
                    (low, top - 0.001),
                    TIMBER,
                    shade(TIMBER, 1.16),
                )
                flat(
                    m,
                    tuple(sorted((end + out * 0.008, end + out * 0.013))),
                    (v - 0.0105, v + 0.0105),
                    top,
                    IRONWORK,
                )
                continue
            rolled(m, (end, v, middle), _ordered((0.0068, 0.0), (0.0056, out * 0.012)), (IRONWORK,), sides=6,
                   across=False)  # fmt: skip
            rim = _ordered((0.0125, out * 0.012), (0.0125, out * 0.016))
            rolled(m, (end, v, middle), rim, (shade(BRIGHT_IRON, 0.8),), sides=8, across=False)
            face = end + out * 0.016
            add(
                m,
                [(face, v + 0.0125 * c, middle + 0.0125 * s) for c, s in ring[:-1]],
                BRIGHT_IRON,
                (out, 0, 0),
            )
        hook = tuple(sorted((end, end + out * 0.013)))
        block(m, hook, (-0.004, 0.004), (middle - 0.004, middle + 0.005), BRIGHT_IRON)
        on_end(
            m, end + out * 0.014, (-0.0055, 0.0055), (middle - 0.018, middle - 0.003), out, IRONWORK
        )


def _ordered(
    a: tuple[float, float], b: tuple[float, float]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Two points of a profile in the order they lie along the track."""
    return (a, b) if a[1] <= b[1] else (b, a)


# Planks ----------------------------------------------------------------------------------------


def planked_side(
    m: Model,
    u: tuple[float, float],
    z: tuple[float, float],
    v: float,
    out: float,
    color: RGB,
    planks: int,
    seed: int = 0,
) -> None:
    """One bay of a planked side: its boards one over another, each weathered its own way, with
    the gap under each showing dark and grime along the foot."""
    z0, z1 = z
    on_side(m, u, z, v, out, shade(color, 0.6))
    step = (z1 - z0) / planks
    for k in range(planks):
        worn = 0.9 + 0.2 * roll(seed, k, int(u[0] * 997))
        tint = shade(color, worn * (0.9 if k == 0 else 1.0))
        on_side(m, u, (z0 + step * k + 0.0014, z0 + step * (k + 1)), v + out * 0.0003, out, tint)


def planked_end(
    m: Model, end: float, out: float, z: tuple[float, float], color: RGB, planks: int, wide: float
) -> None:
    """An end of boards at `end`, as planked_side."""
    z0, z1 = z
    on_end(m, end, (-wide, wide), z, out, shade(color, 0.6))
    step = (z1 - z0) / planks
    for k in range(planks):
        tint = shade(color, 0.9 + 0.2 * roll(k, int(end * 997)))
        boards = (z0 + step * k + 0.0014, z0 + step * (k + 1))
        on_end(m, end + out * 0.0003, (-wide, wide), boards, out, tint)


def walls(
    m: Model,
    h: float,
    wide: float,
    z: tuple[float, float],
    color: RGB,
    planks: int,
    full: bool,
    bays: int = 3,
    thick: float = 0.0065,
) -> None:
    """The sides and ends of an open body: planked outside, strapped in iron between the bays,
    their edges `thick`, and inside, when it stands empty, the boards and the floor."""
    z0, z1 = z
    with m.coarse():
        m.box((-h, h), (-wide, wide), z, color)
        if not full:
            m.box(
                (-h + 0.02, h - 0.02),
                (-wide + 0.014, wide - 0.014),
                (z1 - 0.001, z1 + 0.001),
                INSIDE,
            )
    if not keeping_fine():
        return
    inner, pale = wide - thick, shade(color, 1.12)
    cuts = lengths(-h, h, 2 * h / bays + 1e-6)
    for bay, (a, b) in enumerate(cuts):
        for out in (1.0, -1.0):
            planked_side(m, (a, b), z, out * wide, out, color, planks, bay + (9 if out > 0 else 0))
            near = out * (wide + 0.001)
            for c, d in ((a, a + 0.0042), (b - 0.0042, b)):
                on_side(m, (c, d), z, near, out, IRONWORK)
            rim = tuple(sorted((out * inner, out * wide)))
            for c, d in lengths(a, b, 0.07):
                flat(m, (c, d), rim, z1, shade(pale, 0.94 + 0.12 * roll(int(c * 997))))
                if not full:
                    on_side(m, (c, d), (z0 + 0.002, z1), out * inner, -out, shade(color, 0.72))
    for end, out in ((h, 1.0), (-h, -1.0)):
        planked_end(m, end, out, z, color, planks, wide)
        for v in (wide - 0.005, -wide + 0.0005):
            on_end(m, end + out * 0.0008, (v, v + 0.0045), z, out, IRONWORK)
        lip = tuple(sorted((end, end - out * thick)))
        flat(m, lip, (-wide, wide), z1 + 0.0002, pale)
        if not full:
            on_end(
                m, end - out * thick, (-inner, inner), (z0 + 0.002, z1), -out, shade(color, 0.72)
            )
    if full:
        _shade_under(m, h - thick, inner, z1 - 0.003)
    else:
        floor_boards(m, h - thick, inner, z0 + 0.002, DECK)


def floor_boards(m: Model, h: float, wide: float, z: float, color: RGB, boards: int = 5) -> None:
    """A floor of boards laid along the wagon, dark in the gaps between them."""
    for a, b in lengths(-h, h, 0.06):
        for half in ((-wide, 0.0), (0.0, wide)):
            flat(m, (a, b), half, z, shade(color, 0.6))
        for k in range(boards):
            c, d = -wide + 2 * wide * k / boards, -wide + 2 * wide * (k + 1) / boards
            flat(
                m,
                (a, b),
                (c + 0.0012, d - 0.0012),
                z + 0.0004,
                shade(color, 0.88 + 0.2 * roll(k, int(a * 997))),
            )


def _shade_under(m: Model, h: float, wide: float, z: float) -> None:
    """The dark a load stands in: the floor of a full wagon."""
    for a, b in lengths(-h, h, 0.06):
        for half in ((-wide, 0.0), (0.0, wide)):
            flat(m, (a, b), half, z, shade(INSIDE, 0.8))


# Wagons ----------------------------------------------------------------------------------------


def _truck(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """The pioneers' goods truck: a low deck over its wheels with a painted rail round its edge,
    the goods piled on it."""
    h = e.half
    chassis(m, e, h, shade(paint, 0.94))
    z = deck(m, e, h, paint, full)
    if full:
        loaded(m, good, Bed(h - 0.012, e.wide - 0.006, z))


def deck(m: Model, e: Era, h: float, paint: RGB, full: bool) -> float:
    """A deck of boards within a low painted rail; where what stands on it stands."""
    z, wide = e.floor + 0.003, e.wide
    rail = z + 0.007
    with m.coarse():
        m.box((-h, h), (-wide, wide), (e.floor - 0.004, z), paint)
    if not keeping_fine():
        return rail
    for a, b in lengths(-h, h, 0.065):
        for out in (1.0, -1.0):
            tint = shade(paint, 1.0 + 0.1 * roll(int(a * 997), int(out)))
            ledge(
                m,
                (a, b),
                out * (wide - 0.005),
                0.005,
                (e.floor - 0.005, rail),
                out,
                tint,
                shade(tint, 1.14),
            )
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), (e.floor - 0.005, rail), out, shade(paint, 1.04))
        flat(
            m,
            tuple(sorted((end, end - out * 0.006))),
            (-wide, wide),
            rail + 0.0002,
            shade(paint, 1.16),
        )
    if full:
        _shade_under(m, h - 0.006, wide - 0.005, rail - 0.002)
    else:
        floor_boards(m, h - 0.006, wide - 0.005, z, DECK)
    for out in (1.0, -1.0):
        for k in range(4):
            u = -h + 0.02 + (2 * h - 0.04) * k / 3
            on_side(m, (u - 0.004, u + 0.004), (e.floor - 0.004, rail - 0.001), out * (wide + 0.0006), out,
                    IRONWORK)  # fmt: skip
    return rail


def _open_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A planked open wagon of the 1850s: three planks high for coal and stone, two for goods,
    with a door in each side and for goods ends rounded up to carry a sheet."""
    h, mineral = e.half, good in MINERALS
    chassis(m, e, h, shade(paint, 0.84))
    top = e.floor + (0.05 if mineral else 0.037)
    walls(m, h, e.wide, (e.floor, top), paint, 3 if mineral else 2, full)
    if keeping_fine():
        _door(m, h / 3, (e.floor, top), e.wide)
        _numbers(m, h, (e.floor, top), e.wide, good)
        if not mineral:
            for end, out in ((h, 1.0), (-h, -1.0)):
                _round_end(m, end, out, top, e.wide, paint)
    if full:
        loaded(m, good, Bed(h - 0.0125, e.wide - 0.0085, top - 0.0015))


def _door(m: Model, half: float, z: tuple[float, float], wide: float) -> None:
    """The ironwork of a door in each side: a hinge strap near each end, a pin, and the braces
    of the bays beside it."""
    z0, z1 = z
    middle = (z0 + z1) / 2
    for out in (1.0, -1.0):
        v = out * (wide + 0.0012)
        for u in (-half * 0.55, half * 0.55):
            on_side(m, (u - 0.0032, u + 0.0032), (z0 + 0.001, z1 - 0.002), v, out, IRONWORK)
        for lean in (1.0, -1.0):
            brace(m, (lean * (half + 0.009), z0 + 0.004), (lean * (3 * half - 0.01), z1 - 0.004), 0.0046, v,
                  out, IRONWORK)  # fmt: skip
        for u in (-half + 0.011, half - 0.011):
            on_side(
                m, (u - 0.003, u + 0.003), (middle - 0.002, middle + 0.002), v, out, BRIGHT_IRON
            )


def _round_end(m: Model, end: float, out: float, top: float, wide: float, paint: RGB) -> None:
    """An end board rising in an arch over the sides' top, to carry a sheet clear of the load."""
    arch = [(-0.94, 0.0), (-0.72, 0.012), (-0.36, 0.0195), (0.0, 0.022), (0.36, 0.0195), (0.72, 0.012),
            (0.94, 0.0)]  # fmt: skip
    points = [(wide * v, top + z) for v, z in arch]
    inner = end - out * 0.006
    for at, way in ((end, out), (inner, -out)):
        add(
            m,
            [(at, v, z) for v, z in points],
            shade(paint, 1.0 if way == out else 0.8),
            (way, 0, 0),
        )
    for (v0, z0), (v1, z1) in itertools.pairwise(points):
        edge: list[Vec3] = [(end, v0, z0), (end, v1, z1), (inner, v1, z1), (inner, v0, z0)]
        add(m, edge, shade(paint, 1.16), way_out(edge, (end, 0.0, top - 0.05)))
    on_end(m, end + out * 0.0006, (-0.0035, 0.0035), (top, top + 0.02), out, IRONWORK)


DIGITS = {
    "0": ("XXX", "X.X", "X.X", "X.X", "XXX"),
    "1": (".X.", "XX.", ".X.", ".X.", "XXX"),
    "2": ("XXX", "..X", "XXX", "X..", "XXX"),
    "3": ("XXX", "..X", ".XX", "..X", "XXX"),
    "4": ("X.X", "X.X", "XXX", "..X", "..X"),
    "5": ("XXX", "X..", "XXX", "..X", "XXX"),
    "6": ("XXX", "X..", "XXX", "X.X", "XXX"),
    "7": ("XXX", "..X", ".X.", ".X.", ".X."),
    "8": ("XXX", "X.X", "XXX", "X.X", "XXX"),
    "9": ("XXX", "X.X", "XXX", "..X", "XXX"),
    "L": ("X..", "X..", "X..", "X..", "XXX"),
    "P": ("XXX", "X.X", "XXX", "X..", "X.."),
    "W": ("X.X", "X.X", "XXX", "XXX", "X.X"),
    "&": (".X.", "X.X", ".X.", "X.X", ".XX"),
}
# How far apart the dots of the numbers painted on a wagon are, along it and up it: a pixel of the
# closest zoom on a sharp screen.
DOT = (0.0049, 0.0057)


def number(m: Model, text: str, middle: tuple[float, float], v: float, color: RGB = CHALK) -> None:
    """A few small figures painted on both sides `v` out round `middle`, (u, z), reading from the
    back on the left side and from the front on the right; seen only at the closest zoom, each
    stroke a line a pixel thick."""
    (u, z), (wide, high) = middle, DOT
    columns = 4 * len(text) - 2
    with m.finest():
        for out in (1.0, -1.0):
            for k, letter in enumerate(text):
                for r, row in enumerate(DIGITS[letter]):
                    for run in _runs(row):
                        a, b = ((4 * k + c - columns / 2) * wide for c in run)
                        span = (u + a, u + b + 0.0004) if out > 0 else (u - b - 0.0004, u - a)
                        low = z + (2 - r) * high
                        on_side(m, span, (low, low + 0.0004), out * v, out, color)


def _runs(row: str) -> list[tuple[int, int]]:
    """Where the strokes in a row of dots start and end."""
    found = []
    for k, mark in enumerate(row):
        if mark == "X":
            if k and row[k - 1] == "X":
                found[-1] = (found[-1][0], k)
            else:
                found.append((k, k))
    return found


def _numbers(m: Model, h: float, z: tuple[float, float], wide: float, good: Good) -> None:
    text = str(100 + int(899 * roll(len(good.value), ord(good.value[0]), ord(good.value[-1]))))
    number(m, text, (-h * 0.68, (z[0] + z[1]) / 2), wide + 0.0016)


def _chaldron(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A chaldron, the coal wagon of the first railways: a deep body of planks strapped in iron,
    tapering in under its upright top to a trap door between the wheels, carried on two beams
    whose ends are its buffers."""
    h, wide, r = e.half, e.wide, e.wheel
    top, waist, foot = 0.144, 0.103, 0.038
    axles = (0.083, -0.083)
    low_half, low_wide = 0.046, 0.03
    body = h - 0.004
    with m.coarse():
        m.box((-body, body), (-wide, wide), (waist - 0.02, top), paint)
        m.box((-0.07, 0.07), (-0.04, 0.04), (foot, waist - 0.02), shade(paint, 0.8))
        if not full:
            m.box((-body + 0.02, body - 0.02), (-wide + 0.014, wide - 0.014), (top - 0.001, top + 0.001),
                  INSIDE)  # fmt: skip
        for u in axles:
            for v in (TREAD, -TREAD):
                m.box(
                    (u - r * 0.9, u + r * 0.9), (v - THICK, v + THICK), (0.0, 2 * r), (70, 64, 60)
                )
    if full:
        loaded(m, good, Bed(body - 0.012, wide - 0.008, top - 0.0015))
    if not keeping_fine():
        return
    for u in axles:
        spoked_pair(m, u, r)
    beam = (0.05, 0.066)
    spans = lengths(-h - 0.016, h + 0.016, 0.06)
    for k, (a, b) in enumerate(spans):
        for out in (1.0, -1.0):
            tint = shade(TIMBER, 0.86 + 0.14 * roll(int(a * 997)))
            ledge(
                m,
                (a, b),
                out * 0.026,
                0.011,
                beam,
                out,
                tint,
                shade(TIMBER, 1.1),
                k in (0, len(spans) - 1),
            )
    for end, out in ((h, 1.0), (-h, -1.0)):
        hook = tuple(sorted((end, end + out * 0.014)))
        block(m, hook, (-0.004, 0.004), (0.053, 0.061), BRIGHT_IRON)
        on_end(m, end + out * 0.015, (-0.006, 0.006), (0.036, 0.054), out, IRONWORK)
        block(
            m,
            tuple(sorted((end - out * 0.01, end))),
            (-0.04, 0.04),
            (0.051, 0.0665),
            shade(TIMBER, 0.9),
        )
    rows = 3
    for k in range(rows):
        z0, z1 = (foot + (waist - foot) * n / rows for n in (k, k + 1))
        (h0, w0), (h1, w1) = (
            (low_half + (body - low_half) * n / rows, low_wide + (wide - low_wide) * n / rows)
            for n in (k, k + 1)
        )
        tint = 1.12 + 0.06 * k
        for out in (1.0, -1.0):
            marks = (-1.0, -0.62, -0.55, -0.04, 0.04, 0.55, 0.62, 1.0)
            for n, (c, d) in enumerate(itertools.pairwise(marks)):
                strap = n in (1, 5)
                corners: list[Vec3] = [(h0 * c, out * w0, z0), (h0 * d, out * w0, z0),
                                       (h1 * d, out * w1, z1), (h1 * c, out * w1, z1)]  # fmt: skip
                plank = shade(paint, (tint + 0.14 * roll(k, n)) * (0.92 if n == 3 else 1.0))
                add(m, corners, IRONWORK if strap else plank, way_out(corners, (0.0, 0.0, 0.09)))
            face: list[Vec3] = [(out * h0, -w0, z0), (out * h0, w0, z0), (out * h1, w1, z1),
                                (out * h1, -w1, z1)]  # fmt: skip
            add(m, face, shade(paint, tint), way_out(face, (0.0, 0.0, 0.09)))
    _upright_top(m, body, wide, (waist, top), paint, full)
    text = "189L218" if good == Good.COAL else "57L203"
    number(m, text, (0.0, (waist + top) / 2 - 0.003), wide + 0.0016)


def _upright_top(
    m: Model, body: float, wide: float, z: tuple[float, float], paint: RGB, full: bool
) -> None:
    """The upright top of a chaldron, two boards deep, straps running up it to an iron rim."""
    z0, z1 = z
    for a, b in lengths(-body, body, 2 * body / 3 + 1e-6):
        for out in (1.0, -1.0):
            planked_side(m, (a, b), z, out * wide, out, paint, 2, int(out))
            on_side(m, (a, b), (z1 - 0.0055, z1), out * (wide + 0.001), out, IRONWORK)
            for c in (a, b - 0.0045):
                on_side(m, (c, c + 0.0045), z, out * (wide + 0.0013), out, IRONWORK)
            rim = tuple(sorted((out * (wide - 0.007), out * wide)))
            for c, d in lengths(a, b, 0.05):
                flat(m, (c, d), rim, z1, shade(IRONWORK, 1.1))
                if not full:
                    inside = out * (wide - 0.007)
                    on_side(m, (c, d), (z0 - 0.01, z1), inside, -out, shade(paint, 0.7))
    for end, out in ((body, 1.0), (-body, -1.0)):
        planked_end(m, end, out, z, paint, 2, wide)
        on_end(m, end + out * 0.0006, (-wide, wide), (z1 - 0.0055, z1), out, IRONWORK)
        lip = tuple(sorted((end, end - out * 0.007)))
        flat(m, lip, (-wide, wide), z1 + 0.0002, shade(IRONWORK, 1.1))
        if not full:
            on_end(
                m,
                end - out * 0.007,
                (-wide + 0.007, wide - 0.007),
                (z0 - 0.01, z1),
                -out,
                shade(paint, 0.7),
            )
    if full:
        _shade_under(m, body - 0.007, wide - 0.007, z1 - 0.004)
    else:
        floor_boards(m, body - 0.007, wide - 0.007, z0 - 0.008, INSIDE)


def _stake_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A truck with iron stakes along its sides and bolsters across it for long things: logs,
    planks, girders and cane."""
    h, wide = e.half, e.wide
    chassis(m, e, h, shade(paint, 0.9))
    z = deck(m, e, h, paint, False)
    high = z + (0.054 if good != Good.PLANKS else 0.03)
    stakes = (-h * 0.78, -h * 0.26, h * 0.26, h * 0.78)
    with m.coarse():
        for u in (-h * 0.7, h * 0.7):
            m.box((u - 0.006, u + 0.006), (-wide, wide), (z, high), shade(paint, 0.8))
    if keeping_fine():
        for u in stakes:
            for half in ((-wide + 0.004, 0.0), (0.0, wide - 0.004)):
                block(m, (u - 0.007, u + 0.007), half, (z - 0.004, z + 0.005), TIMBER)
            for v in (wide - 0.0035, -wide + 0.0035):
                block(m, (u - 0.0034, u + 0.0034), (v - 0.0034, v + 0.0034), (z - 0.004, high), IRONWORK,
                      BRIGHT_IRON)  # fmt: skip
    if full:
        loaded(m, good, Bed(h - 0.006, wide - 0.009, z + 0.005))


def _strong_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A wagon for gold, silver and diamonds: a cage of iron bars bolted to the deck, its corners
    and rails in the metal it carries, locked over the ingots and strongboxes."""
    h, wide = e.half, e.wide
    trim = {Good.GOLD: (204, 158, 62), Good.SILVER: (180, 188, 200)}.get(good, (136, 186, 214))
    chassis(m, e, h, shade(paint, 0.9))
    z = deck(m, e, h, shade(paint, 1.16), full)
    body, top = h - 0.02, z + 0.072
    if full:
        loaded(m, good, Bed(body - 0.012, wide - 0.016, z))
    with m.coarse():
        for u in (-body, body):
            m.box((u - 0.006, u + 0.006), (-wide, wide), (z, top), paint)
        m.box((-body, body), (-wide, wide), (top - 0.008, top), trim)
        m.box((-body, body), (-wide, wide), (z, z + 0.008), shade(paint, 1.2))
    if not keeping_fine():
        return
    bars = max(8, round(2 * body / 0.024))
    for out in (1.0, -1.0):
        v = out * (wide - 0.002)
        for k in range(bars + 1):
            u = -body + 2 * body * k / bars
            for way in (out, -out):
                on_side(
                    m, (u - 0.0024, u + 0.0024), (z, top), v + way * 0.0012, way, shade(paint, 1.3)
                )
        for a, b in lengths(-body, body, 0.06):
            for low, tall in (
                (z - 0.001, 0.011),
                (top - 0.004, 0.008),
                ((z + top) / 2 - 0.0025, 0.005),
            ):
                tint = trim if tall == 0.008 else shade(paint, 1.2)
                inner, beam = out * (wide - 0.006), (low, low + tall)
                ledge(m, (a, b), inner, 0.006, beam, out, tint, shade(tint, 1.08))
                if tall == 0.008:
                    on_side(m, (a, b), beam, inner, -out, shade(tint, 0.86))
    for end in (body, -body):
        for k in range(6):
            v = -wide + 0.006 + (2 * wide - 0.012) * k / 5
            for way in (1.0, -1.0):
                on_end(
                    m,
                    end + way * 0.0012,
                    (v - 0.0024, v + 0.0024),
                    (z, top),
                    way,
                    shade(paint, 1.3),
                )
        for low, tall in ((z - 0.001, 0.011), (top - 0.004, 0.008)):
            tint = trim if tall == 0.008 else shade(paint, 1.2)
            block(
                m,
                (end - 0.003, end + 0.003),
                (-wide, wide),
                (low, low + tall),
                tint,
                shade(tint, 1.08),
            )
        for v in (wide - 0.004, -wide + 0.004):
            block(m, (end - 0.0055, end + 0.0055), (v - 0.0055, v + 0.0055), (z, top + 0.008), trim,
                  shade(trim, 1.14))  # fmt: skip
    for k in range(1, 5):
        u = -body + 2 * body * k / 5
        block(m, (u - 0.0024, u + 0.0024), (-wide + 0.003, wide - 0.003), (top - 0.001, top + 0.002),
              shade(paint, 1.2))  # fmt: skip
    for out in (1.0, -1.0):
        on_side(
            m,
            (-0.0085, 0.0085),
            (z + 0.026, z + 0.043),
            out * (wide + 0.001),
            out,
            shade(trim, 0.9),
        )
        on_side(
            m, (-0.0025, 0.0025), (z + 0.03, z + 0.038), out * (wide + 0.0014), out, (30, 28, 30)
        )


def _pen(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A wagon for animals, open to the sky: rails round cattle and pigs, a cage of two decks for
    sheep and coops for hens."""
    h, wide = e.half, e.wide
    tall = HERDS[good].rise > 0.05
    chassis(m, e, h, shade(paint, 0.88))
    z = deck(m, e, h, paint, full)
    top = z + (0.092 if tall else 0.05)
    body = h - 0.004
    if full:
        herd = HERDS[good]
        with m.coarse():
            m.box(
                (-body + 0.01, body - 0.01),
                (-wide + 0.01, wide - 0.01),
                (z, z + herd.rise),
                herd.color,
            )
        if keeping_fine():
            herd.build(m, Bed(body - 0.008, wide - 0.008, z))
    with m.coarse():
        for low in (z + 0.012, top - 0.01):
            m.box((-body, body), (-wide, wide), (low, low + 0.008), paint)
    if not keeping_fine():
        return
    posts = max(4, round(2 * body / 0.075) + 1)
    places = [-body + 2 * body * k / (posts - 1) for k in range(posts)]
    if tall:
        rails = (z + 0.001, z + 0.044, top - 0.006)
    else:
        rails = (z + 0.018, top - 0.008)
    for out in (1.0, -1.0):
        v = tuple(sorted((out * (wide - 0.005), out * wide)))
        for k, u in enumerate(places):
            a = min(max(u, -body + 0.0035), body - 0.0035)
            post = (z - 0.004, top + 0.003)
            block(m, (a - 0.0035, a + 0.0035), v, post, shade(paint, 0.86), shade(paint, 1.1))
            if k + 1 == posts:
                continue
            b = places[k + 1]
            for n, low in enumerate(rails):
                thick = 0.0072 if n != 1 or not tall else 0.0055
                tint = shade(paint, 0.96 + 0.16 * roll(k, n, int(out)))
                inner = out * (wide - 0.005)
                ledge(m, (u, b), inner, 0.005, (low, low + thick), out, tint, shade(tint, 1.1))
                on_side(m, (u, b), (low, low + thick), inner, -out, shade(tint, 0.86))
            if tall:
                for j in range(1, 5):
                    c = u + (b - u) * j / 5
                    for way in (out, -out):
                        near = out * (wide - 0.0025) + way * 0.001
                        on_side(
                            m,
                            (c - 0.0021, c + 0.0021),
                            (z, top - 0.004),
                            near,
                            way,
                            shade(paint, 1.08),
                        )
    for end, out in ((body, 1.0), (-body, -1.0)):
        u = tuple(sorted((end, end - out * 0.005)))
        for low in rails:
            block(m, u, (-wide, wide), (low, low + 0.0072), shade(paint, 0.98), shade(paint, 1.12))
        for v in (-wide * 0.34, wide * 0.34):
            for way in (1.0, -1.0):
                on_end(m, end - out * 0.0025 + way * 0.001, (v - 0.003, v + 0.003), (z, top), way,
                       shade(paint, 0.92))  # fmt: skip
