"""Slender towers of New York that took up Art Deco again, built as lit models in metres after the
real ones: 520 Fifth Avenue, 270 Park Avenue, Rose Hill and 45 Broad Street. u runs along a
tower's front from left to right and v out from it towards the viewer, from the middle of its half
of its hex, so a tower shows its front, in the sun, and the side on its right, in the shade. Those
of the Art Deco years themselves are in railroads.ui.pixel.art.deco_towers."""

import math
import random
from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise

from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.tower_parts import (
    GOLD,
    WARM,
    Glass,
    Grid,
    Side,
    cut_corners,
    cut_sides,
    glow,
    greenery,
    marks,
    narrowed,
    opening,
    panes,
    sides_of,
    spans,
    windows,
)

CANOPY = Paint(GOLD)
PAVED = Paint((176, 168, 156))
ROOFING = Paint((122, 116, 110))

# 520 Fifth Avenue: cream terracotta, taupe piers and frames of bronze.
TERRACOTTA = Paint((255, 240, 208))
COPED = Paint((255, 248, 226))
TAUPE = Paint((182, 156, 126))
BRONZE: RGB = (112, 88, 66)
HOLLOW = Paint((38, 44, 50))
LOBBY = glow((255, 206, 124), 1.25)
PIER, RECESS = 0.42, 0.9


def fifth_avenue(s: Scene) -> None:
    """520 Fifth Avenue in New York, finished in 2026: great arches along the street, floors of
    square and arched windows over them, then block upon block of paired arched windows in cream
    terracotta between taupe piers, each block standing on a dark floor set back, and on top the
    groups of windows ending one above the other like a stair, up to two tiers of tall arches lit
    in gold."""
    rng = random.Random(523)
    glass = panes(rng, BRONZE, 0.14)
    z = _arcade(s, (-5.2, 5.2), (-4.6, 4.6), glass)
    greenery(s, (-4.9, -1.2), (4.15, 4.5), z + 0.05, rng)
    for u, v, rows, rise, flank in (
        ((-4.6, 5.0), (-4.4, 3.9), 4, 0.6, (3, 2)),
        ((-4.3, 4.9), (-4.3, 3.5), 4, 0.7, (3, 2)),
        ((-4.1, 4.8), (-4.2, 3.1), 6, 0.85, (3, 2)),
        ((-3.8, 4.7), (-4.1, 2.7), 3, 1.0, (2, 2)),
    ):
        z = _block(s, u, v, z, rows, Grid(1.98, 0.3, rise=rise), (2, 2, 2), flank, glass)

    stair, v = Grid(1.95, 0.3, rise=1.0), (-4.0, 2.3)
    greenery(s, (-3.3, -1.4), (2.0, 2.35), z + RECESS + 2 * stair.storey, rng)
    for u, rows in (((-3.5, -0.5), 2), ((-0.92, 2.1), 4), ((1.68, 4.6), 5)):
        top = _block(s, u, v, z, rows, stair, (2,), (2, 2), glass)

    def lights() -> Paint:
        return glow(WARM[0], 1.2)

    tall, bars = Grid(3.5, 0.3, 0.05, 0.93, 1.0), (0.36, 0.64)
    top = _block(s, (1.68, 4.6), v, top, 1, tall, (2,), (2, 2), lights, 0.0, bars)
    taller = replace(tall, storey=4.6)
    _block(s, (1.9, 4.6), (-4.0, -0.4), top, 1, taller, (2,), (2,), lights, 0.0, bars)


def _arcade(s: Scene, u: Flat, v: Flat, glass: Glass) -> float:
    """The foot of 520 Fifth Avenue: three great arches a side, lit behind the doors under their
    bronze transoms, two floors of square windows over them and one of arched, under a coping.
    Returns how high it reaches."""
    z = 0.0
    bronze = Paint(BRONZE)
    for side, long in sides_of(s, u, v):
        for third in spans(long, 3):
            bay = lo, hi = narrowed(third, 0.24)
            side.patch((third[0], lo), (0, 5.5), TERRACOTTA)
            side.patch((hi, third[1]), (0, 5.5), TERRACOTTA)
            window = Paint(BRONZE, Stuff.WINDOW, 4, 4)
            opening(side, bay, (0.12, 5.1), (hi - lo) / 2, TERRACOTTA, window, 0.5)
            side.patch(bay, (5.1, 5.5), TERRACOTTA)
            side.patch(bay, (0.12, 1.9), LOBBY, -0.48)
            for at in marks(hi - lo, 4)[1:-1]:
                side.patch((lo + at - 0.05, lo + at + 0.05), (0.12, 1.9), bronze, -0.46)
            side.slab(bay, (1.9, 2.2), bronze, (-0.5, -0.3))
        square, arched = Grid(1.85, 0.3, 0.12, 0.88, 0.0), Grid(2.0, 0.3, 0.06, 0.88, 1.0)
        z = windows(side, (0, long), 5.5, 2, 6, square, TERRACOTTA, glass)
        z = windows(side, (0, long), z, 1, 6, arched, TERRACOTTA, glass)
        side.slab((-0.12, long + 0.12), (z, z + 0.35), COPED, (-0.3, 0.12))
    s.box(narrowed(u, 0.3), narrowed(v, 0.3), (z - 0.5, z + 0.05), HOLLOW, PAVED)
    s.box(narrowed(u, 0.6), narrowed(v, 0.6), (0, z - 0.5), HOLLOW)
    return z


def _block(
    s: Scene,
    u: Flat,
    v: Flat,
    z: float,
    rows: int,
    grid: Grid,
    front: Sequence[int],
    flank: Sequence[int],
    glass: Glass,
    recess: float = RECESS,
    bars: Sequence[float] = (),
) -> float:
    """A block of 520 Fifth Avenue standing on a dark floor set back: groups of so many bays of
    windows along its front and its flank, a pier between one group and the next and at both
    ends, under a coping, and bronze bars across the windows so far up each. Returns how high it
    reaches."""
    foot = z + recess
    top = foot + rows * grid.storey
    s.box((u[0] + 0.02, u[1] - 0.45), (v[0] + 0.02, v[1] - 0.45), (z, foot), HOLLOW)
    s.box((u[0] + 0.02, u[1] - 0.3), (v[0] + 0.02, v[1] - 0.3), (foot, top), HOLLOW, PAVED)
    for (side, long), groups in zip(sides_of(s, u, v), (front, flank), strict=True):
        each = (long - PIER * (len(groups) + 1)) / sum(groups)
        at = 0.0
        for bays in groups:
            side.slab((at, at + PIER), (z, top + 0.3), TAUPE, (-0.3, 0.10))
            group = at + PIER, at + PIER + each * bays
            windows(side, group, foot, rows, bays, grid, TERRACOTTA, glass, TAUPE)
            for share in bars:
                bar = foot + share * grid.storey
                side.patch(group, (bar, bar + 0.1), Paint(BRONZE), 0.02 - grid.deep)
            side.slab(group, (top, top + 0.22), COPED, (-0.3, 0.04))
            at = group[1]
        side.slab((at, long), (z, top + 0.3), TAUPE, (-0.3, 0.10))
    return top


# 270 Park Avenue: fins of bronze over glass that gives back the street below and the sky above,
# its colours at the foot, not quite half way up and at the top.
PARK_BRONZE = Paint((226, 170, 116))
PARK_DARK = Paint((146, 108, 80))
PARK_BRACE = glow((226, 170, 118), 1.3)
SKY_GLASS: tuple[RGB, RGB, RGB] = ((112, 94, 82), (124, 146, 170), (194, 218, 236))
SKY_FROM = 0.45
PARK_STOREY, PARK_FOOT, PARK_DEEP = 1.45, 4.2, 2.9
# How far out either way each of its slabs reaches, and how high.
PARK_SLABS: tuple[Flat, ...] = ((6.0, 18.0), (4.9, 35.0), (3.8, 46.5), (2.7, 55.5), (1.6, 63.0))


def park_avenue(s: Scene) -> None:
    """270 Park Avenue in New York, finished in 2025: slabs of one depth fanned out either side of
    the tallest, stepping down to both ends, bronze fins up its whole front and great diamonds of
    bronze across its ends, over a lobby of lit glass from whose feet its columns fan out."""
    rng = random.Random(270)
    v = (-PARK_DEEP, PARK_DEEP)
    below = PARK_FOOT
    for half, top in PARK_SLABS:
        s.box((-half, half), v, (max(PARK_FOOT, below - 0.5), top), PARK_DARK, PAVED)
        (front, long), (flank, wide) = sides_of(s, (-half, half), v)
        _curtain(front.moved(0.02), long, (below, top), round(long / 1.1), 0.06, rng)
        flank = flank.moved(0.02)
        _curtain(flank, wide, (below, top), 5, 0.02, rng)
        _diamond(flank, wide, (below, top))
        for side, length in ((front, long), (flank, wide)):
            side.slab((0.0, length), (top - 0.3, top + 0.12), PARK_BRONZE, (-0.2, 0.22))
        below = top
    front = Side(s, (0.0, PARK_DEEP))
    fins = [(at, top) for half, top in PARK_SLABS for at in (-half, half)]
    for at, top in (*fins, (-0.55, below), (0.55, below)):
        front.slab((at - 0.17, at + 0.17), (PARK_FOOT, top + 0.12), PARK_BRONZE, (0.0, 0.34))
    half, low = PARK_SLABS[0]
    greenery(s, (5.0, 5.9), (-2.4, 2.4), low + 0.1, rng)
    _fan(s, half, PARK_DEEP, PARK_FOOT)


def _sky_glass(z: float, rng: random.Random) -> Paint:
    """A pane of 270 Park Avenue `z` up: brown from the street below, blue higher up and pale as
    the sky at the top, every one a little its own shade."""
    t = z / PARK_SLABS[-1][1]
    if t < SKY_FROM:
        low, high, k = SKY_GLASS[0], SKY_GLASS[1], t / SKY_FROM
    else:
        low, high, k = SKY_GLASS[1], SKY_GLASS[2], (t - SKY_FROM) / (1 - SKY_FROM)
    tone = rng.uniform(0.88, 1.12)
    r, g, b = (round((a + (c - a) * k) * tone) for a, c in zip(low, high, strict=True))
    return Paint((r, g, b))


def _curtain(side: Side, long: float, z: Flat, bays: int, warm: float, rng: random.Random) -> None:
    """The glass of one of 270 Park Avenue's slabs, storey by storey, a `warm` part of its panes
    lit, with a darker band at every floor."""
    at = z[0]
    while at < z[1] - 0.1:
        top = min(z[1], at + PARK_STOREY)
        for bay in spans(long, bays):
            on = rng.random() < warm
            side.patch(bay, (at, top), glow(rng.choice(WARM), 1.05) if on else _sky_glass(at, rng))
        side.patch((0.0, long), (top - 0.16, top), _sky_glass(at, rng).toned(0.72), 0.01)
        at = top


def _diamond(side: Side, wide: float, z: Flat) -> None:
    """Bronze bars in a great diamond across the end of one of 270 Park Avenue's slabs, within
    bronze edges."""
    low, high = z
    mid, half = wide / 2, (low + high) / 2
    corners = [(mid, high - 0.2), (wide - 0.15, half), (mid, low), (0.15, half)]
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        side.strut(a, b, 0.3, PARK_BRACE, (0.0, 0.12))
    for at in (0.0, wide - 0.3):
        side.slab((at, at + 0.3), z, PARK_BRONZE, (0.0, 0.16))


def _fan(s: Scene, half: float, deep: float, foot: float) -> None:
    """The open foot of 270 Park Avenue: a lobby of lit glass set back, and before it bronze
    columns leaning out from a few feet on the ground to carry the fins above."""
    u, v = (-half, half), (-deep, deep)
    step = Paint((176, 170, 160))
    s.box(narrowed(u, -0.3), (-deep - 0.3, deep + 0.6), (0, 0.14), step, PAVED)
    s.box(narrowed(u, 1.5), narrowed(v, 1.0), (0.1, foot), glow(WARM[0], 1.6))
    for (side, long), feet in zip(sides_of(s, u, v), ((0.17, 0.5, 0.83), (0.5,)), strict=True):
        reach = long / len(feet) / 2
        for at in feet:
            for k in (-1.0, -0.5, 0.0, 0.5, 1.0):
                top = side.point(at * long + k * reach * 0.96, foot, -0.1)
                s.bar(side.point(at * long + k * 0.12, 0.1, -0.6), top, 0.26, PARK_BRONZE)
    s.box(u, v, (foot - 0.1, foot + 0.3), PARK_BRONZE)


# Rose Hill: dark bronze with the light of its rooms in it, its crown lit in gold.
DUSKY = Paint((132, 110, 86))
DUSKIER = Paint((88, 74, 62))
UPLIT = Paint((206, 152, 92)), Paint((158, 122, 84))
ROSE_FRAME: RGB = (58, 48, 40)
ROSE_GRID = Grid(1.6, 0.16, 0.2, 0.96, 0.0, 0.16)
ROSE_FOOT, ROSE_PIER = 4.4, 0.2
CHEVRONS = Paint((176, 118, 50)), Paint((132, 92, 44))


def rose_hill(s: Scene) -> None:
    """Rose Hill in New York, finished in 2021: piers of dark bronze from the street to past the
    roof, rooms with their lights on between them, its corners cut back twice near the top and
    hung with balconies, and a crown of chevrons lit in gold from below between the ends of the
    piers."""
    glass = panes(random.Random(29), ROSE_FRAME, 0.32)
    first, second, top = (ROSE_FOOT + rows * ROSE_GRID.storey for rows in (21, 25, 28))
    for half, deep, z in (
        (4.72, 3.7, (ROSE_FOOT, first)),
        (4.13, 3.15, (first, second)),
        (3.54, 2.6, (second, top)),
    ):
        _rose_shaft(s, half, deep, z, glass)
    z = first
    while z < second - 0.1:
        _rose_balconies(s, z)
        z += ROSE_GRID.storey
    _rose_crown(s, 3.54, 2.6, top)
    _rose_foot(s, 4.72, 3.7, ROSE_FOOT)


def _rose_bays(side: Side, long: float) -> int:
    """How many bays a wall of Rose Hill is divided into: fewer and wider ones on its flank, where
    the piers would hide the windows between them."""
    return round(long / (1.18 if side.from_right else 1.5))


def _rose_shaft(s: Scene, half: float, deep: float, z: Flat, glass: Glass) -> None:
    u, v = (-half, half), (-deep, deep)
    s.box(narrowed(u, 0.2), narrowed(v, 0.2), z, DUSKIER, PAVED)
    rows = round((z[1] - z[0]) / ROSE_GRID.storey)
    for side, long in sides_of(s, u, v):
        bays = _rose_bays(side, long)
        windows(side, (0.0, long), z[0], rows, bays, ROSE_GRID, DUSKIER, glass)
        for k, at in enumerate(marks(long, bays)):
            wide = 0.16 if k in (0, bays) else ROSE_PIER
            side.slab((at - wide, at + wide), z, DUSKY, (0.0, 0.3))
        side.slab((0.0, long), (z[1] - 0.12, z[1] + 0.12), DUSKY, (-0.2, 0.12))


def _rose_balconies(s: Scene, z: float) -> None:
    """A floor of Rose Hill's balconies, one at either end of its front where its corners are cut
    back."""
    v = (2.0, 3.7)
    rail = (z + 0.16, z + 0.62)
    for u in ((-4.72, -4.0), (4.0, 4.72)):
        s.box(u, v, (z, z + 0.16), DUSKY)
        s.box(u, (v[1] - 0.08, v[1]), rail, DUSKIER)
        if u[0] > 0:
            s.box((u[1] - 0.08, u[1]), v, rail, DUSKIER)


def _rose_crown(s: Scene, half: float, deep: float, z: float) -> None:
    """The crown of Rose Hill: tall grilles between the piers, over a ledge panels of chevrons
    lit in gold from below, and the piers' ends standing over the roof."""
    u, v = (-half, half), (-deep, deep)
    s.box(narrowed(u, 0.25), narrowed(v, 0.25), (z, z + 6.4), DUSKIER, ROOFING)
    for side, long in sides_of(s, u, v):
        bays = _rose_bays(side, long)
        for span in spans(long, bays):
            bay = a, b = narrowed(span, ROSE_PIER)
            side.patch(bay, (z + 0.3, z + 2.8), glow((226, 152, 74), 1.0), -0.1)
            for at in marks(b - a, 4)[1:-1]:
                bar = (a + at - 0.05, a + at + 0.05)
                side.patch(bar, (z + 0.3, z + 2.8), DUSKIER, -0.08)
            side.patch(bay, (z + 3.3, z + 5.3), glow((250, 178, 70), 1.2), -0.06)
            mid = (a + b) / 2
            for k in range(4):
                low, paint = z + 3.4 + 0.48 * k, CHEVRONS[min(k, 1)]
                side.strut((a, low), (mid, low + 0.34), 0.13, paint, (-0.06, -0.02))
                side.strut((mid, low + 0.34), (b, low), 0.13, paint, (-0.06, -0.02))
            side.patch(bay, (z + 5.3, z + 6.6), DUSKY)
        side.slab((0.0, long), (z + 2.9, z + 3.2), CANOPY, (-0.2, 0.2))
        for at in marks(long, bays):
            side.slab((at - ROSE_PIER, at + ROSE_PIER), (z, z + 7.3), DUSKY, (-0.2, 0.3))


def _rose_foot(s: Scene, half: float, deep: float, foot: float) -> None:
    """The foot of Rose Hill: its piers lit from below, lit glass between them and a canopy."""
    s.box((-half, half - 0.4), (-deep, deep - 0.4), (0, foot), glow(WARM[0], 1.45))
    for side, long in sides_of(s, (-half, half), (-deep, deep)):
        bays = _rose_bays(side, long)
        side.slab((0.0, long), (foot - 0.5, foot), DUSKY, (-0.3, 0.2))
        for at in marks(long, bays):
            pier = (at - ROSE_PIER, at + ROSE_PIER)
            for z, paint in (((0.0, 1.2), UPLIT[0]), ((1.2, 2.4), UPLIT[1]), ((2.4, foot), DUSKY)):
                side.slab(pier, z, paint, (-0.3, 0.3))
        side.patch((0.0, long), (2.0, 2.25), DUSKIER, -0.3)
    Side(s, (0.0, deep)).slab((-1.5, 1.5), (2.5, 2.8), CANOPY, (0.0, 1.3))


# 45 Broad Street: ribs of copper over pale glass, plaited together into its crown.
COPPERY = Paint((222, 148, 92))
DARK_PANEL = Paint((62, 54, 52))
MESH = Paint((92, 70, 56))
PALE_GLASS: tuple[RGB, ...] = ((146, 176, 186), (126, 158, 174), (166, 192, 198), (112, 144, 162))
FLOOR = Paint((224, 222, 212))
BROAD_STOREY, BROAD_FOOT, BROAD_CROWN, BROAD_TOP = 1.45, 4.0, 52.0, 63.0
# How high each of the two belts of trusses begins, and how high they are.
BELTS, BELT = (BROAD_FOOT + 9 * BROAD_STOREY, BROAD_FOOT + 21 * BROAD_STOREY), 2.2


def broad_street(s: Scene) -> None:
    """45 Broad Street in New York as it was designed: a shaft with its corners cut off, ribs of
    copper up all of it, floors of pale glass behind them and a dark spine up its side, belted
    twice with trusses, its ribs at last plaited into pointed arches that make a crown rising to
    the corner nearest the viewer."""
    rng = random.Random(45)
    u, v, cut = (-3.9, 3.9), (-3.6, 3.6), 1.15
    core = cut_corners(narrowed(u, 0.1), narrowed(v, 0.1), cut)
    s.prism(core, (0, BROAD_CROWN), DARK_PANEL)
    for side, long in cut_sides(s, u, v, cut):
        bays = max(1, round(long / 1.15))
        spine = range(1, bays - 1) if not side.from_right and bays > 2 else range(0)
        starts, ends = (BROAD_FOOT, *(low + BELT for low in BELTS)), (*BELTS, BROAD_CROWN)
        for z in zip(starts, ends, strict=True):
            _floors(side, long, bays, z, spine, rng)
        for low in BELTS:
            _truss(side, long, bays, low)
        for at in marks(long, bays):
            side.slab((at - 0.1, at + 0.1), (0.0, BROAD_CROWN), COPPERY, (0.0, 0.32))
        _plaited(side, long, bays, (u[1], v[1]))
        _doors(side, long, bays, rng)
    roof = cut_corners(narrowed(u, 0.4), narrowed(v, 0.4), cut)
    s.prism(roof, (BROAD_CROWN, BROAD_TOP - 9.0), MESH, ROOFING)


def _floors(side: Side, long: float, bays: int, z: Flat, spine: range, rng: random.Random) -> None:
    """Storeys of pale glass along one of 45 Broad Street's walls with the edge of every floor
    standing out, but for the bays of its dark `spine`."""
    at = z[0]
    while at < z[1] - 0.1:
        top = min(z[1], at + BROAD_STOREY)
        for k, bay in enumerate(spans(long, bays)):
            if k in spine:
                continue
            warm = rng.random() < 0.10
            colour = rng.choice(WARM if warm else PALE_GLASS)
            side.patch(bay, (at, top), glow(colour, 1.1) if warm else Paint(colour))
            # Seen almost edge on, the floors of the far corner would show as a row of dots.
            if side.along[1] <= 0:
                side.slab(bay, (at, at + 0.2), FLOOR, (0.0, 0.14))
        at = top
    for k in spine:
        side.patch(spans(long, bays)[k], z, DARK_PANEL, 0.04)


def _truss(side: Side, long: float, bays: int, low: float) -> None:
    """One of the two belts round 45 Broad Street: crossed bars of copper over the dark."""
    high = low + BELT
    side.patch((0.0, long), (low, high), DARK_PANEL)
    for a, b in spans(long, bays):
        side.strut((a, low), (b, high), 0.16, COPPERY, (0.0, 0.1))
        side.strut((b, low), (a, high), 0.16, COPPERY, (0.0, 0.1))
    for at in (low, high - 0.1):
        side.slab((0.0, long), (at, at + 0.16), COPPERY, (0.0, 0.2))


def _doors(side: Side, long: float, bays: int, rng: random.Random) -> None:
    """The street floor of 45 Broad Street: lit doors under pale glass, and a canopy along its
    front."""
    side.patch((0.0, long), (0.0, BROAD_FOOT), DARK_PANEL, -0.02)
    for span in spans(long, bays):
        bay = narrowed(span, 0.12)
        mid = (bay[0] + bay[1]) / 2
        side.patch(bay, (0.1, 2.3), glow(rng.choice(WARM), 1.25))
        side.patch(bay, (2.45, BROAD_FOOT - 0.4), Paint(PALE_GLASS[1]))
        side.patch((mid - 0.04, mid + 0.04), (0.1, 2.3), DARK_PANEL, 0.02)
    side.slab((0.0, long), (BROAD_FOOT - 0.3, BROAD_FOOT), COPPERY, (0.0, 0.2))
    if side.along == (1.0, 0.0):
        side.slab((long / 2 - 1.2, long / 2 + 1.2), (2.3, 2.5), CANOPY, (0.0, 1.2))


def _plaited(side: Side, long: float, bays: int, peak: Flat) -> None:
    """The crown of 45 Broad Street along one of its walls: a screen of dark mesh, highest by the
    corner at `peak`, before it the ribs bending over to one another in pointed arches and
    crossing."""

    def edge(s: float) -> float:
        u, v, _ = side.point(s, 0.0)
        return BROAD_TOP - 0.72 * (peak[0] - u) - 0.95 * (peak[1] - v)

    low, rise, steps = BROAD_CROWN, 4.6, 7
    for a, b in spans(long, bays):
        side.shape([(a, low), (b, low), (b, edge(b)), (a, edge(a))], MESH, 0.02)
        for start, end in ((a, b), (b, a)):
            points = []
            for k in range(2 * steps + 1):
                t = k / steps
                across = (1 - math.cos(math.pi * t)) / 2
                points.append((start + (end - start) * across, low + rise * t))
            for one, two in pairwise(points):
                if two[1] < min(edge(one[0]), edge(two[0])):
                    side.strut(one, two, 0.17, COPPERY, (0.02, 0.22))
    for at in marks(long, bays):
        side.slab((at - 0.09, at + 0.09), (low, edge(at) + 0.5), COPPERY, (0.0, 0.3))
