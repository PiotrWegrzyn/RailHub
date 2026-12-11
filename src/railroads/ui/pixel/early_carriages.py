"""The carriages of the first two generations (railroads.ui.pixel.wagon_eras): the pioneers'
first-class carriage, three stagecoach bodies in yellow and black on one frame, after the
Liverpool and Manchester Railway's of 1834, and the compartment coaches of the 1850s in varnished
teak; the mail's in its purple, sorting letters as it runs; and an express's dining car.

Luggage and mail bags ride on the roof when a carriage is full, and only the rails round them when
it is empty.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import math

from railroads.sim.goods import Good
from railroads.ui.pixel.early_wagons import (
    BRASS,
    BRIGHT_IRON,
    INSIDE,
    IRONWORK,
    chassis,
    lengths,
    number,
    planked_side,
)
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_people import diners, passengers
from railroads.ui.pixel.wagon_shapes import (
    Bed,
    add,
    block,
    brace,
    flat,
    on_end,
    on_side,
    pick,
    pillow,
    roll,
    skin,
    turned,
)

YELLOW: RGB = (232, 192, 66)
LACQUER: RGB = (46, 44, 48)
TEAK: RGB = (196, 118, 60)
TEAK_LIGHT: RGB = (222, 148, 86)
TEAK_DARK: RGB = (116, 66, 36)
GILT: RGB = (226, 182, 88)
PURPLE: RGB = (118, 74, 146)
UMBER: RGB = (124, 76, 52)
CREAM: RGB = (246, 232, 194)
CANVAS: RGB = (176, 172, 163)
LEATHER_ROOF: RGB = (84, 76, 70)
GLASS: RGB = (58, 70, 92)
LIT: RGB = (112, 90, 74)
SACKCLOTH: RGB = (226, 212, 178)

# A patch on a carriage's side: from where to where along it and up it, and its colour.
type Patch = tuple[float, float, float, float, RGB]


def carriage(m: Model, good: Good, full: bool, e: Era) -> None:
    """A carriage of the first two generations for passengers or mail."""
    if good == Good.MAIL:
        _mail(m, full, e)
    elif e.generation == 1:
        _stagecoaches(m, full, e)
    else:
        _compartments(m, full, e)


def _painted(m: Model, patches: list[Patch], wide: float, lift: float = 0.0006) -> None:
    """Patches on both sides of a body `wide` out, the later over the earlier."""
    for k, (a, b, c, d, color) in enumerate(patches):
        for out in (1.0, -1.0):
            on_side(m, (a, b), (c, d), out * (wide + lift + 0.00012 * k), out, color)


def _far_body(
    m: Model,
    h: float,
    wide: float,
    z: tuple[float, float],
    colors: tuple[RGB, RGB, RGB],
    crown: float,
) -> None:
    """The body far out: its lower side, its windows' band and its roof."""
    z0, z1 = z
    waist = z0 + (z1 - z0) * 0.52
    lower, upper, roof = colors
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z0, waist), lower)
        m.box((-h, h), (-wide, wide), (waist, z1), upper)
        m.box((-h, h), (-wide - 0.004, wide + 0.004), (z1, crown), roof)


def _roof(
    m: Model, h: float, wide: float, top: float, rise: float, color: RGB, seams: float
) -> None:
    """An arched roof of canvas, its seams across it, a gutter along each eave and soot in the
    middle of it."""
    half, arc = wide + 0.0045, 7
    cuts: list[tuple[float, bool]] = [(-h - 0.005, False), (-h + 0.004, False)]
    inner = lengths(-h + 0.004, h - 0.004, seams)
    for k, (_, b) in enumerate(inner):
        if k + 1 < len(inner):
            cuts += [(b - 0.0022, False), (b + 0.0022, True)]
    cuts += [(h - 0.004, False), (h + 0.005, False)]
    sections = []
    for k, (u, _) in enumerate(cuts):
        less = 0.82 if k in (0, len(cuts) - 1) else 1.0
        sections.append(
            (
                u,
                [
                    (
                        half * math.cos(math.pi * j / arc),
                        top + rise * less * math.sin(math.pi * j / arc),
                    )
                    for j in range(arc + 1)
                ],
            )
        )

    def paint(i: int, j: int) -> RGB:
        if cuts[i + 1][1]:
            return shade(color, 0.74)
        soot = 0.9 if j in (3,) else 1.0
        return shade(color, soot * (0.96 + 0.08 * roll(i, j)))

    skin(m, sections, paint)
    for a, b in lengths(-h - 0.004, h + 0.004, 0.06):
        for out in (1.0, -1.0):
            eave = tuple(sorted((out * half, out * (half + 0.0016))))
            block(
                m, (a, b), eave, (top - 0.004, top + 0.0012), shade(color, 0.56), shade(color, 0.8)
            )


def _lamp(m: Model, u: float, high: float, color: RGB = (92, 90, 90)) -> None:
    """An oil lamp let into the roof, its chimney capped."""
    profile = (
        (0.0095, 0.0),
        (0.0085, 0.007),
        (0.0052, 0.0085),
        (0.0052, 0.013),
        (0.0078, 0.0135),
        (0.0062, 0.0175),
    )
    shades = (color, shade(color, 1.1), shade(color, 0.8), shade(color, 1.2), color)
    turned(m, (u, 0.0, high - 0.003), profile, shades, sides=7, top=shade(color, 1.3))


def _rack(m: Model, span: tuple[float, float], wide: float, z: float) -> None:
    """Low iron rails round a place for luggage on a roof."""
    u0, u1 = span
    for a, b in lengths(u0, u1, 0.06):
        for v in (wide, -wide):
            block(m, (a, b), (v - 0.0016, v + 0.0016), (z + 0.0085, z + 0.0115), BRIGHT_IRON)
    for u in (u0, u1):
        block(m, (u - 0.0016, u + 0.0016), (-wide, wide), (z + 0.0085, z + 0.0115), BRIGHT_IRON)
    for a, _ in [*lengths(u0, u1, 0.045), (u1, 0.0)]:
        for v in (wide, -wide):
            block(m, (a - 0.0017, a + 0.0017), (v - 0.0017, v + 0.0017), (z, z + 0.0085), IRONWORK)


def _luggage(m: Model, bed: Bed, seed: int = 0) -> None:
    """Trunks, hat boxes and carpet bags piled on a roof."""
    hides = (
        (134, 84, 50),
        (96, 60, 42),
        (156, 106, 64),
        (112, 46, 44),
        (72, 84, 72),
        (170, 130, 86),
    )
    for i, j, u, v in bed.spots(0.037, 0.034):
        kind = roll(seed, i, j)
        color = pick(hides, seed, i, j, 1)
        z = bed.z
        if kind < 0.14:
            continue
        if kind < 0.3:
            high = 0.013 + 0.006 * roll(i, j)
            turned(m, (u, v, z), ((0.0128, 0.0), (0.0128, high), (0.0138, high), (0.0138, high + 0.004)),
                   (shade(color, 1.3), color, color), sides=9, top=shade(color, 1.2))  # fmt: skip
            continue
        long, deep, high = 0.0165, 0.0125 + 0.002 * roll(i, j, 2), 0.012 + 0.011 * roll(i, j, 3)
        block(
            m, (u - long, u + long), (v - deep, v + deep), (z, z + high), color, shade(color, 1.12)
        )
        for at in (-0.007, 0.007):
            strap = shade(color, 0.6)
            flat(
                m,
                (u + at - 0.0018, u + at + 0.0018),
                (v - deep, v + deep),
                z + high + 0.0004,
                strap,
            )
            for out in (1.0, -1.0):
                on_side(
                    m,
                    (u + at - 0.0018, u + at + 0.0018),
                    (z, z + high),
                    v + out * (deep + 0.0005),
                    out,
                    strap,
                )
        if kind > 0.8:
            block(m, (u - 0.011, u + 0.011), (v - 0.009, v + 0.009), (z + high, z + high + 0.0095),
                  pick(hides, seed, i, j, 4))  # fmt: skip


def _steps(m: Model, at: float, wide: float, floor: float) -> None:
    """Two iron steps under a door."""
    for low, reach in ((floor - 0.017, 0.002), (floor - 0.036, 0.004)):
        for out in (1.0, -1.0):
            v = tuple(sorted((out * (wide - 0.008), out * (wide + reach))))
            block(m, (at - 0.0115, at + 0.0115), v, (low, low + 0.0035), IRONWORK, BRIGHT_IRON)


# The pioneers' --------------------------------------------------------------------------------


def _coach_body(
    m: Model,
    span: tuple[float, float],
    wide: float,
    z: tuple[float, float, float],
    paint: tuple[RGB, RGB],
) -> None:
    """A stagecoach body: its lower panel curving in at both ends, lined in black, and its upper
    half lacquered."""
    (a, b), (z0, waist, top), (lower, upper) = span, z, paint
    bend = min(0.03, (b - a) * 0.24)
    outline = [(a + bend, z0), (b - bend, z0), (b - bend * 0.3, z0 + 0.011), (b, z0 + 0.03), (b, top),
               (a, top), (a, z0 + 0.03), (a + bend * 0.3, z0 + 0.011)]  # fmt: skip

    def smaller(by: float) -> list[tuple[float, float]]:
        return [(a + bend + by * 0.4, z0 + by), (b - bend - by * 0.4, z0 + by), (b - bend * 0.3 - by, z0 + 0.011 + by * 0.7),
                (b - by, z0 + 0.031), (b - by, waist - by), (a + by, waist - by), (a + by, z0 + 0.031),
                (a + bend * 0.3 + by, z0 + 0.011 + by * 0.7)]  # fmt: skip

    for out in (1.0, -1.0):
        add(m, [(u, out * wide, h) for u, h in outline], lower, (0, out, 0))
        add(m, [(u, out * (wide + 0.0004), h) for u, h in smaller(0.0048)], LACQUER, (0, out, 0))
        add(
            m,
            [(u, out * (wide + 0.0008), h) for u, h in smaller(0.0096)],
            shade(lower, 1.08),
            (0, out, 0),
        )
        on_side(m, (a, b), (waist, top), out * (wide + 0.0005), out, upper)
        on_side(m, (a, b), (waist - 0.002, waist + 0.0026), out * (wide + 0.0009), out, GILT)


def _glazed(
    m: Model,
    at: float,
    half: float,
    z: tuple[float, float],
    wide: float,
    frame: RGB,
    glass: RGB,
    lift: float,
) -> None:
    """A window in both sides: its frame, the glass and a glint across its corner."""
    z0, z1 = z
    _painted(
        m,
        [
            (at - half - 0.0044, at + half + 0.0044, z0 - 0.0044, z1 + 0.0044, frame),
            (at - half, at + half, z0, z1, glass),
            (at - half, at - half + 0.0044, z1 - 0.0115, z1, shade(glass, 1.7)),
        ],
        wide,
        lift,
    )


def _stagecoaches(m: Model, full: bool, e: Era) -> None:
    """Three stagecoach bodies side by side, yellow below and black above, a door with a drop
    light in each between two smaller windows, luggage on the roof and the guard's seat at the
    back."""
    h, wide = e.coach_half, e.wide
    chassis(m, e, h, (196, 156, 60))
    z0, waist, top = e.floor + 0.003, e.floor + 0.05, e.floor + 0.104
    body = h - 0.008
    _far_body(
        m,
        body,
        wide,
        (z0, top),
        (YELLOW, LACQUER, (112, 92, 72) if full else LEATHER_ROOF),
        top + 0.014,
    )
    if not keeping_fine():
        return
    bays = lengths(-body, body, 2 * body / 3 + 1e-6)
    glass = LIT if full else GLASS
    for out in (1.0, -1.0):
        for a, b in lengths(-body, body, 0.05):
            on_side(m, (a, b), (z0 - 0.002, z0 + 0.032), out * (wide - 0.012), out, (74, 60, 40))
    seats = []
    for a, b in bays:
        c = (a + b) / 2
        _coach_body(m, (a + 0.0008, b - 0.0008), wide, (z0, waist, top), (YELLOW, LACQUER))
        light = (waist + 0.0085, top - 0.0105)
        _glazed(m, c, 0.0125, light, wide, YELLOW, glass, 0.0014)
        seats.append(((c - 0.0125, c + 0.0125), light))
        for way in (1.0, -1.0):
            at = c + way * 0.041
            _glazed(m, at, 0.0105, light, wide, shade(YELLOW, 0.92), glass, 0.0014)
            seats.append(((at - 0.0105, at + 0.0105), light))
            edge = c + way * 0.0205
            _painted(
                m,
                [(edge - 0.0012, edge + 0.0012, z0 + 0.004, top - 0.004, (96, 76, 40))],
                wide,
                0.0016,
            )
        _painted(m, [(c + 0.0125, c + 0.0185, waist - 0.0075, waist - 0.0045, BRASS)], wide, 0.002)
        _steps(m, c, wide, e.floor)
    if full:
        passengers(m, seats, wide + 0.001)
    number(m, "P&P", (0.0, (z0 + waist) / 2 + 0.002), wide + 0.002, (70, 52, 30))
    _coach_ends(m, body, wide, (z0, waist, top), YELLOW, LACQUER)
    for a, b in lengths(-body - 0.003, body + 0.003, 0.05):
        block(m, (a, b), (-wide - 0.003, wide + 0.003), (top, top + 0.0065), shade(LACQUER, 1.1),
              shade(LEATHER_ROOF, 0.94 + 0.12 * roll(int(a * 997))), tile=0.034)  # fmt: skip
    roof = top + 0.0065
    _rack(m, (-body + 0.056, body - 0.012), wide - 0.007, roof)
    if full:
        _luggage(m, Bed(body - 0.036, wide - 0.012, roof, 0.022), 5)
    seat = -body + 0.026
    block(
        m,
        (seat - 0.012, seat + 0.014),
        (-0.034, 0.034),
        (roof, roof + 0.0125),
        (104, 46, 42),
        (138, 62, 54),
    )
    block(
        m,
        (seat - 0.016, seat - 0.011),
        (-0.034, 0.034),
        (roof, roof + 0.0285),
        (104, 46, 42),
        (138, 62, 54),
    )


def _coach_ends(
    m: Model, body: float, wide: float, z: tuple[float, float, float], lower: RGB, upper: RGB
) -> None:
    """The ends of a carriage in its sides' colours, lined, with iron steps up one of them."""
    z0, waist, top = z
    for out in (1.0, -1.0):
        end = out * body
        on_end(m, end, (-wide, wide), (z0, top), out, lower)
        on_end(m, end + out * 0.0005, (-wide, wide), (waist, top), out, upper)
        on_end(m, end + out * 0.0008, (-wide, wide), (waist - 0.002, waist + 0.0026), out, GILT)
        for v in (-wide + 0.002, wide - 0.0065):
            on_end(m, end + out * 0.0009, (v, v + 0.0045), (z0, top), out, shade(lower, 0.62))
    for k in range(4):
        z_ = z0 + 0.014 + (top - z0 - 0.02) * k / 3
        block(m, (body, body + 0.006), (0.026, 0.044), (z_, z_ + 0.003), BRIGHT_IRON)


# The 1850s' ------------------------------------------------------------------------------------


def _compartments(m: Model, full: bool, e: Era) -> None:
    """A coach of four compartments in varnished teak: a door with a drop light in each between
    two quarter lights, every panel beaded, a gilt line along the waist, oil lamps in the canvas
    roof, luggage in a rack over the middle, and boards along both sides to step up from."""
    h, wide = e.coach_half, e.wide
    chassis(m, e, h, (86, 62, 48))
    z0, top = e.floor + 0.002, e.floor + 0.118
    body, rise = h - 0.005, 0.021
    _far_body(m, body, wide, (z0, top), (TEAK, shade(TEAK, 0.72), CANVAS), top + rise)
    if not keeping_fine():
        return
    bays = lengths(-body, body, 2 * body / 4 + 1e-6)
    waist = z0 + 0.053
    light = (waist + 0.01, top - 0.013)
    glass = LIT if full else GLASS
    seats = []
    for k, (a, b) in enumerate(bays):
        c = (a + b) / 2
        for out in (1.0, -1.0):
            on_side(
                m, (a, b), (z0, top), out * wide, out, shade(TEAK, 0.96 + 0.07 * roll(k, int(out)))
            )
        post = 0.0225
        patches: list[Patch] = [
            (a, b, z0, z0 + 0.006, shade(TEAK, 0.7)),
            (a, b, waist - 0.0015, waist + 0.0032, GILT),
        ]
        for at in (a, c - post, c + post, b):
            patches.append(
                (max(a, at - 0.0013), min(b, at + 0.0013), z0 + 0.003, top - 0.003, TEAK_DARK)
            )
        for at, half in ((c, 0.0135), (c - 0.0415, 0.0125), (c + 0.0415, 0.0125)):
            patches.append(
                (at - half - 0.002, at + half + 0.002, z0 + 0.0095, waist - 0.007, TEAK_DARK)
            )
            patches.append(
                (at - half + 0.0012, at + half - 0.0012, z0 + 0.0125, waist - 0.01, TEAK_LIGHT)
            )
        patches.append((c - 0.0115, c + 0.0115, top - 0.0065, top - 0.0035, TEAK_DARK))
        patches.append((c + 0.0135, c + 0.0195, waist - 0.0065, waist - 0.0035, BRASS))
        _painted(m, patches, wide)
        for at, half in ((c, 0.0125), (c - 0.0415, 0.0115), (c + 0.0415, 0.0115)):
            _glazed(m, at, half, light, wide, TEAK_LIGHT, glass, 0.0028)
            seats.append(((at - half, at + half), light))
        _lamp(m, c, top + rise)
    if full:
        passengers(m, seats, wide + 0.002)
    _teak_ends(m, body, wide, (z0, waist, top), light, glass)
    _roof(m, body, wide, top, rise, CANVAS, 0.085)
    for a, b in lengths(-body + 0.01, body - 0.01, 0.06):
        for out in (1.0, -1.0):
            board = tuple(sorted((out * (wide - 0.009), out * (wide + 0.0025))))
            block(
                m,
                (a, b),
                board,
                (e.floor - 0.024, e.floor - 0.0195),
                (116, 92, 70),
                (158, 130, 102),
            )
    rack = bays[1][0] + 0.012, bays[2][1] - 0.012
    shelf = top + rise * 0.8
    _rack(m, rack, 0.044, shelf)
    if full:
        half = (rack[1] - rack[0]) / 2
        _luggage(m, Bed(half - 0.004, 0.04, shelf + 0.002), 9)


def _teak_ends(
    m: Model,
    body: float,
    wide: float,
    z: tuple[float, float, float],
    light: tuple[float, float],
    glass: RGB,
) -> None:
    z0, waist, top = z
    for out in (1.0, -1.0):
        end = out * body
        on_end(m, end, (-wide, wide), (z0, top), out, TEAK)
        for v in (-wide + 0.001, -0.0022, wide - 0.0055):
            on_end(m, end + out * 0.0005, (v, v + 0.0045), (z0, top), out, TEAK_DARK)
        on_end(m, end + out * 0.0008, (-wide, wide), (waist - 0.0015, waist + 0.0032), out, GILT)
        for v in (-0.034, 0.034):
            on_end(
                m,
                end + out * 0.0009,
                (v - 0.021, v + 0.021),
                (light[0] - 0.003, light[1] + 0.003),
                out,
                TEAK_LIGHT,
            )
            on_end(m, end + out * 0.0013, (v - 0.0165, v + 0.0165), light, out, glass)
            on_end(
                m,
                end + out * 0.0009,
                (v - 0.021, v + 0.021),
                (z0 + 0.012, waist - 0.01),
                out,
                shade(TEAK, 1.1),
            )
    for k in range(4):
        low = z0 + 0.012 + (top - z0 - 0.018) * k / 3
        block(m, (body, body + 0.006), (0.052, 0.066), (low, low + 0.003), BRIGHT_IRON)


# The mail's and the dining car -----------------------------------------------------------------


def _mail(m: Model, full: bool, e: Era) -> None:
    """A travelling post office in the mail's purple, planked and lined in gold: a door in the
    middle open on the pigeonholes when there are letters to sort, small windows high up to work
    by, a brass letter box, a net on an iron arm to catch bags on the run, and when full mail
    bags on the roof."""
    h, wide = e.coach_half, e.wide
    chassis(m, e, h, (78, 54, 88))
    z0, top = e.floor + 0.002, e.floor + (0.104 if e.generation == 1 else 0.116)
    body, rise = h - 0.005, 0.014 if e.generation == 1 else 0.02
    roof = LEATHER_ROOF if e.generation == 1 else CANVAS
    _far_body(m, body, wide, (z0, top), (PURPLE, shade(PURPLE, 0.8), roof), top + rise)
    if not keeping_fine():
        return
    count = 3 if e.generation == 1 else 5
    waist = z0 + 0.047
    glass = LIT if full else GLASS
    for k, (a, b) in enumerate(lengths(-body, body, 2 * body / count + 1e-6)):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            planked_side(
                m, (a, b), (z0, top), out * wide, out, PURPLE, 6, k + (20 if out > 0 else 0)
            )
        patches: list[Patch] = [
            (a, b, top - 0.006, top - 0.0025, GILT),
            (a, b, z0, z0 + 0.0065, shade(PURPLE, 0.62)),
        ]
        middle = k == count // 2
        if not middle:
            patches.append((a, b, waist, waist + 0.0035, GILT))
            patches += [
                (at, at + 0.0032, z0, top, shade(PURPLE, 0.66)) for at in (a + 0.0005, b - 0.0037)
            ]
        _painted(m, patches, wide, 0.001)
        if middle:
            _sorting_door(m, (c, half - 0.004), (z0 + 0.006, top - 0.009), wide, full)
        else:
            _glazed(m, c, 0.0155, (waist + 0.0105, top - 0.0145), wide, GILT, glass, 0.002)
        if k == count // 2 + 1:
            box = (c - 0.013, c + 0.013, z0 + 0.023, z0 + 0.034)
            _painted(
                m,
                [(*box, BRASS), (c - 0.0095, c + 0.0095, z0 + 0.0275, z0 + 0.0305, (44, 30, 48))],
                wide,
                0.002,
            )
    for out in (1.0, -1.0):
        end = out * body
        on_end(m, end, (-wide, wide), (z0, top), out, PURPLE)
        for n in range(1, 6):
            low = z0 + (top - z0) * n / 6
            on_end(
                m,
                end + out * 0.0004,
                (-wide, wide),
                (low - 0.0008, low + 0.0008),
                out,
                shade(PURPLE, 0.6),
            )
        on_end(m, end + out * 0.0008, (-wide, wide), (top - 0.006, top - 0.0025), out, GILT)
    _catcher(m, body, wide, z0)
    _roof(m, body, wide, top, rise, roof, 0.085)
    ends = (-body * 0.66, body * 0.66)
    for u in ends:
        _lamp(m, u, top + rise)
    rack = (-body * 0.5, body * 0.5)
    shelf = top + rise * 0.8
    _rack(m, rack, wide * 0.66, shelf)
    if full:
        _mail_bags(m, Bed(body * 0.5 - 0.004, wide * 0.6, shelf + 0.001))


def _sorting_door(
    m: Model, at: tuple[float, float], z: tuple[float, float], wide: float, full: bool
) -> None:
    """The door in the middle of a mail van: open on rows of pigeonholes stuffed with letters and
    a bag on the sill, or shut."""
    (c, half), (z0, z1) = at, z
    half = min(half, 0.038)
    if not full:
        shut: list[Patch] = [(c - half, c + half, z0, z1, shade(PURPLE, 0.6)),
                             (c - half + 0.0036, c + half - 0.0036, z0 + 0.0036, z1 - 0.0036, shade(PURPLE, 1.16))]  # fmt: skip
        shut += [
            (u, u + 0.0026, z0 + 0.0036, z1 - 0.0036, shade(PURPLE, 0.8)) for u in (c - 0.0013,)
        ]
        shut.append((c - 0.0015, c + 0.0115, (z0 + z1) / 2 - 0.002, (z0 + z1) / 2 + 0.0025, BRASS))
        _painted(m, shut, wide, 0.0016)
        return
    open_: list[Patch] = [(c - half, c + half, z0, z1, (52, 38, 34))]
    rows, columns = 4, 5
    for r in range(rows):
        for n in range(columns):
            u = c - half + 0.006 + (2 * half - 0.012) * n / columns
            low = z0 + 0.03 + (z1 - z0 - 0.036) * r / rows
            if roll(r, n) < 0.78:
                paper = pick(
                    ((248, 242, 226), (236, 222, 190), (222, 196, 160), (240, 200, 196)), r, n, 2
                )
                open_.append(
                    (u, u + (2 * half - 0.012) / columns - 0.0042, low, low + 0.0085, paper)
                )
    _painted(m, open_, wide, 0.0016)
    for out in (1.0, -1.0):
        for n, (du, color) in enumerate(((-0.018, SACKCLOTH), (0.013, shade(SACKCLOTH, 0.9)))):
            bag: list[Vec3] = [(c + du - 0.015, out * (wide + 0.0046), z0), (c + du + 0.015, out * (wide + 0.0046), z0),
                               (c + du + 0.0125, out * (wide + 0.0046), z0 + 0.018), (c + du + 0.004, out * (wide + 0.0046), z0 + 0.0225),
                               (c + du - 0.004, out * (wide + 0.0046), z0 + 0.0225), (c + du - 0.0125, out * (wide + 0.0046), z0 + 0.018)]  # fmt: skip
            add(m, bag, color, (0, out, 0))
            on_side(m, (c + du - 0.0065, c + du + 0.0065), (z0 + 0.0165, z0 + 0.0195), out * (wide + 0.005), out,
                    (126, 60, 128) if n else (176, 60, 54))  # fmt: skip


def _catcher(m: Model, body: float, wide: float, z0: float) -> None:
    """An iron arm with a net at one end of both sides, folded back along it."""
    a, b = -body + 0.008, -body + 0.05
    for out in (1.0, -1.0):
        v = out * (wide + 0.0046)
        net: list[Vec3] = [
            (a, v, z0 + 0.008),
            (b, v, z0 + 0.014),
            (b, v, z0 + 0.046),
            (a, v, z0 + 0.04),
        ]
        add(m, net, (150, 138, 116), (0, out, 0))
        for k in range(1, 4):
            u = a + (b - a) * k / 4
            on_side(
                m,
                (u - 0.001, u + 0.001),
                (z0 + 0.012, z0 + 0.041),
                v + out * 0.0003,
                out,
                (98, 88, 74),
            )
        for c, d in (((a, z0 + 0.009), (b, z0 + 0.015)), ((a, z0 + 0.039), (b, z0 + 0.045))):
            brace(m, c, d, 0.004, v + out * 0.0005, out, IRONWORK)
        on_side(
            m, (b - 0.003, b + 0.001), (z0 + 0.012, z0 + 0.048), v + out * 0.0006, out, IRONWORK
        )


def _mail_bags(m: Model, bed: Bed) -> None:
    """Mail bags piled on a roof, tied with purple and red cord."""
    for layer, (start, end) in enumerate(((0.0, 1.0), (0.16, 0.84))):
        on = bed.part(start, end).up(0.0155 * layer)
        for i, j, u, v in on.spots(0.052, 0.04, 2 - layer):
            color = shade(SACKCLOTH, 0.9 + 0.14 * roll(layer, i, j))
            pillow(m, (u, v, on.z), (0.05, 0.038, 0.02), color)
            tie = (132, 70, 150) if roll(layer, i, j, 2) < 0.6 else (186, 64, 56)
            flat(m, (u + 0.012, u + 0.0155), (v - 0.0105, v + 0.0105), on.z + 0.0205, tie)


def dining_carriage(m: Model, e: Era) -> None:
    """An express's dining car, umber below and cream above: tables with lamps and white cloths
    at its wide windows, and a kitchen at the back behind small ones, its stovepipe through the
    roof."""
    h, wide = e.coach_half, e.wide
    chassis(m, e, h, (82, 58, 48))
    z0, top = e.floor + 0.002, e.floor + (0.106 if e.generation == 1 else 0.118)
    body, rise = h - 0.005, 0.02
    _far_body(m, body, wide, (z0, top), (UMBER, CREAM, CANVAS), top + rise)
    if not keeping_fine():
        return
    waist = z0 + 0.05
    count = 4 if e.generation == 1 else 5
    bays = lengths(-body, body, 2 * body / count + 1e-6)
    light = (waist + 0.0085, top - 0.013)
    tables = []
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, UMBER)
        patches: list[Patch] = [(a, b, waist, top, CREAM), (a, b, z0, z0 + 0.006, shade(UMBER, 0.66)),
                                (a, b, waist - 0.0015, waist + 0.003, GILT), (a, b, top - 0.0045, top - 0.0015, GILT),
                                (a + 0.007, b - 0.007, z0 + 0.011, waist - 0.0085, shade(UMBER, 0.66)),
                                (a + 0.0105, b - 0.0105, z0 + 0.0145, waist - 0.012, shade(UMBER, 1.14))]  # fmt: skip
        _painted(m, patches, wide)
        if k == 0:
            for at in (c - half * 0.4, c + half * 0.4):
                _glazed(
                    m,
                    at,
                    0.0085,
                    (light[0] + 0.01, light[1]),
                    wide,
                    shade(UMBER, 1.1),
                    (206, 214, 214),
                    0.002,
                )
            continue
        width = half - 0.0115
        _glazed(m, c, width, light, wide, shade(UMBER, 1.1), LIT, 0.002)
        _painted(m, [(c - 0.0013, c + 0.0013, light[0], light[1], shade(UMBER, 1.1))], wide, 0.0032)
        tables += [((c - width, c - 0.0016), light), ((c + 0.0016, c + width), light)]
    diners(m, tables, wide + 0.0014)
    for out in (1.0, -1.0):
        end = out * body
        on_end(m, end, (-wide, wide), (z0, top), out, UMBER)
        on_end(m, end + out * 0.0004, (-wide, wide), (waist, top), out, CREAM)
        on_end(m, end + out * 0.0008, (-wide, wide), (waist - 0.0015, waist + 0.003), out, GILT)
        on_end(
            m,
            end + out * 0.0009,
            (-0.018, 0.018),
            (z0 + 0.004, top - 0.012),
            out,
            shade(UMBER, 0.7),
        )
        on_end(
            m,
            end + out * 0.0013,
            (-0.0135, 0.0135),
            (z0 + 0.008, top - 0.016),
            out,
            shade(UMBER, 1.16),
        )
    _roof(m, body, wide, top, rise, CANVAS, 0.085)
    pipe = (bays[0][0] + bays[0][1]) / 2
    turned(m, (pipe, 0.0, top + rise - 0.004), ((0.0082, 0.0), (0.0082, 0.026), (0.0118, 0.026), (0.0105, 0.032)),
           (IRONWORK, shade(IRONWORK, 1.2), shade(IRONWORK, 1.1)), sides=8, top=INSIDE)  # fmt: skip
    for a, b in bays[1:]:
        _lamp(m, (a + b) / 2, top + rise)
