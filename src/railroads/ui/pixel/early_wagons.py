"""The wagons and carriages of the first two generations (railroads.ui.pixel.wagon_eras): the
pioneers' black coal wagons shaped like a hopper, low trucks on big spoked wheels with their load
in the open, pens and cages for animals and carriages built like stagecoaches, as on the
Liverpool and Manchester Railway's prints of 1831; and the planked open wagons, cattle wagons and
teak compartment coaches of the 1850s.

Goods ride in the open (railroads.ui.pixel.wagon_loads), as they did before covered vans, so a
loaded wagon shows what it carries; an empty one tells it by its paint, in the good's colour
(railroads.ui.pixel.wagon_paint), faded. The wheels run on the rails and everything under a wagon stays within its
body.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_bodies import (
    BRIGHT_IRON,
    CHALK,
    INSIDE,
    IRONWORK,
    THICK,
    TIMBER,
    TREAD,
    chassis,
    deck,
    floor_boards,
    lengths,
    number,
    planked_end,
    planked_side,
    shade_under,
    side_door,
    spoked_pair,
    walls,
)
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_loads import HERDS, LOADS, loaded
from railroads.ui.pixel.wagon_paint import faded
from railroads.ui.pixel.wagon_shapes import (
    Bed,
    add,
    block,
    flat,
    ledge,
    on_end,
    on_side,
    roll,
    way_out,
)

# Goods that go in the pioneers' hopper wagons, on trucks between stakes and behind iron bars, and
# all that go by wagon at all.
MINERALS = frozenset(
    {Good.COAL, Good.IRON, Good.COPPER, Good.LIMESTONE, Good.CLAY, Good.SAND, Good.WOOD_CHIPS}
)
STAKED = frozenset({Good.LOGS, Good.PLANKS, Good.STEEL, Good.SUGAR})
BARRED = frozenset({Good.GOLD, Good.SILVER, Good.DIAMONDS})
CARRIED = frozenset(LOADS) | frozenset(HERDS)
# The colour of a number on a pale wagon, where chalk would not show.
TAR: RGB = (84, 76, 66)


def early_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """A wagon of the first two generations for a good, loaded or empty."""
    paint = faded(good)
    if good in HERDS:
        _pen(m, good, full, e, paint)
    elif good in BARRED:
        _strong_wagon(m, good, full, e, paint)
    elif good in STAKED:
        stake_wagon(m, good, full, e, paint)
    elif good in MINERALS and e.dumb:
        _chaldron(m, good, full, e, paint)
    elif e.dumb:
        _truck(m, good, full, e, paint)
    else:
        _open_wagon(m, good, full, e, paint)


def _truck(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """The pioneers' goods truck: a low deck over its wheels with a painted rail round its edge,
    the goods piled on it."""
    h = e.half
    chassis(m, e, h, shade(paint, 0.94))
    z = deck(m, e, h, paint, full)
    if full:
        loaded(m, good, Bed(h - 0.012, e.wide - 0.006, z))


def _open_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
    """A planked open wagon of the 1850s: three planks high for coal and stone, two for goods,
    with a door in each side and for goods ends rounded up to carry a sheet."""
    h, mineral = e.half, good in MINERALS
    chassis(m, e, h, shade(paint, 0.84))
    top = e.floor + (0.05 if mineral else 0.037)
    walls(m, h, e.wide, (e.floor, top), paint, 3 if mineral else 2, full)
    if keeping_fine():
        side_door(m, h / 3, (e.floor, top), e.wide)
        numbers(m, h, (e.floor, top), e.wide, good)
        if not mineral:
            for end, out in ((h, 1.0), (-h, -1.0)):
                _round_end(m, end, out, top, e.wide, paint)
    if full:
        loaded(m, good, Bed(h - 0.0125, e.wide - 0.0085, top - 0.0015))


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


def numbers(m: Model, h: float, z: tuple[float, float], wide: float, good: Good) -> None:
    text = str(100 + int(899 * roll(len(good.value), ord(good.value[0]), ord(good.value[-1]))))
    color = CHALK if sum(faded(good)) < 430 else TAR
    number(m, text, (-h * 0.68, (z[0] + z[1]) / 2), wide + 0.0016, color)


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
        shade_under(m, body - 0.007, wide - 0.007, z1 - 0.004)
    else:
        floor_boards(m, body - 0.007, wide - 0.007, z0 - 0.008, INSIDE)


def stake_wagon(m: Model, good: Good, full: bool, e: Era, paint: RGB) -> None:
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
