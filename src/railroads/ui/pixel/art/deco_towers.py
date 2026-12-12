"""Towers of the Art Deco years themselves, built as lit models in metres
(railroads.ui.pixel.art.lit_scene): the American Radiator Building in New York, black brick that
ends in gold, and the City Hall of Buffalo, golden sandstone under a crown of coloured tiles. They
stand as the other slender towers do (railroads.ui.pixel.art.slim_towers)."""

import random
from dataclasses import replace

from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.tower_parts import (
    WARM,
    Glass,
    Grid,
    Side,
    arch,
    cut_corners,
    cut_sides,
    glow,
    marks,
    narrowed,
    opening,
    panes,
    sides_of,
    spans,
    windows,
)

# The American Radiator Building: brick as black as coal, set off with cast stone painted gold.
COAL = Paint((92, 80, 74), Stuff.BRICK)
COAL_PIER = Paint((110, 96, 88), Stuff.BRICK)
JET = Paint((54, 48, 46))
GILDED = Paint((250, 206, 114))
GILDED_DEEP = Paint((200, 150, 72))
EMBER = glow((255, 172, 84), 1.2)
RADIATOR_FRAME: RGB = (120, 104, 84)
FLAT_ROOF = Paint((112, 104, 98))
RADIATOR_GRID = Grid(1.75, 0.5, 0.24, 0.92, 0.0, 0.18)
RADIATOR_FOOT = 4.6
# How far either side of the middle its front stands out, and how wide the four piers there are.
BAY_REACH, BAY_PIER = 3.2, 0.42


def radiator_building(s: Scene) -> None:
    """The American Radiator Building in New York, built in 1924: black brick piers running up
    past every step, gold along each parapet and on the end of every pier, tall arched windows
    under a crown of gold, as a hearth of glowing coal."""
    rng = random.Random(1924)
    glass = panes(rng, RADIATOR_FRAME, 0.32)
    first, second, third = (RADIATOR_FOOT + rows * RADIATOR_GRID.storey for rows in (10, 14, 16))
    top = third + 4.6
    u, v = (-5.2, 5.2), (-4.0, 4.0)
    _radiator_foot(s, u, v, rng)
    _radiator_tier(s, u, v, 1.3, (RADIATOR_FOOT, first), (4, 4), glass)
    _front_bay(s, 4.0, 4.6, (RADIATOR_FOOT, first + RADIATOR_GRID.storey), glass)
    _radiator_tier(s, (-4.7, 4.7), (-3.6, 3.5), 1.2, (first, second), (4, 4), glass)
    _radiator_tier(s, (-3.9, 3.9), (-3.1, 3.1), 1.1, (second, third), (4, 3), glass)
    _arched_top(s, (-3.2, 3.2), (-2.6, 2.7), 1.0, (third, top))
    _gold_crown(s, top)


def _pinnacle(s: Scene, u: float, v: float, z: float, size: float, high: float) -> None:
    """A stepped cap of gold over the end of a pier."""
    for wide, low, top, paint in (
        (1.0, 0.0, 0.5, GILDED),
        (0.72, 0.5, 0.82, GILDED_DEEP),
        (0.42, 0.82, 1.0, GILDED),
    ):
        reach = (-size * wide / 2, size * wide / 2)
        across, deep = ((at + reach[0], at + reach[1]) for at in (u, v))
        s.box(across, deep, (z + low * high, z + top * high), paint)


def _radiator_tier(
    s: Scene, u: Flat, v: Flat, cut: float, z: Flat, bays: tuple[int, int], glass: Glass
) -> None:
    """A step of the American Radiator Building with its corners cut off: so many bays of windows
    along its front and its flank and one across each corner, between piers, under a parapet of
    gold."""
    s.prism(cut_corners(narrowed(u, 0.2), narrowed(v, 0.2), cut), z, JET, FLAT_ROOF)
    rows = round((z[1] - z[0]) / RADIATOR_GRID.storey)
    for (side, long), count in zip(cut_sides(s, u, v, cut), (1, bays[0], 1, bays[1]), strict=True):
        windows(side, (0.0, long), z[0], rows, count, RADIATOR_GRID, COAL, glass)
        side.slab((0.0, long), (z[1], z[1] + 0.3), GILDED, (-0.25, 0.06))
        for at in marks(long, count):
            side.slab((at - 0.16, at + 0.16), (z[1] - 0.5, z[1] + 0.75), GILDED, (-0.25, 0.12))
            side.slab((at - 0.13, at + 0.13), (z[0], z[1] - 0.5), COAL_PIER, (0.0, 0.1))


def _between_piers() -> list[Flat]:
    """From where to where along u the three bays between the four piers of the American Radiator
    Building's front run."""
    each = (2 * BAY_REACH - 4 * BAY_PIER) / 3
    starts = [-BAY_REACH + BAY_PIER + k * (each + BAY_PIER) for k in range(3)]
    return [(a, a + each) for a in starts]


def _radiator_foot(s: Scene, u: Flat, v: Flat, rng: random.Random) -> None:
    """The street floors of the American Radiator Building: polished black granite with arches of
    bronze and lit glass, on its front one between every two piers, and a band of gold over
    them."""
    foot = RADIATOR_FOOT
    s.box(narrowed(u, 0.5), narrowed(v, 0.5), (0, foot), JET)
    (front, long), (flank, deep) = sides_of(s, u, v)
    bays = [(a - u[0], b - u[0]) for a, b in _between_piers()]
    arches = [(0.35, bays[0][0] - 0.75), *bays, (bays[-1][1] + 0.75, long - 0.35)]
    for side, reach, openings in (
        (front, long, arches),
        (flank, deep, [narrowed(third, 0.3) for third in spans(deep, 3)]),
    ):
        at = 0.0
        for lo, hi in openings:
            side.patch((at, lo), (0, foot), JET)
            light = glow(rng.choice(WARM), 1.2)
            opening(side, (lo, hi), (0.1, 3.7), (hi - lo) / 2, JET, light, 0.35)
            for bar in marks(hi - lo, 3)[1:-1]:
                bar += lo
                side.patch((bar - 0.05, bar + 0.05), (0.1, 3.5), GILDED_DEEP, -0.33)
            side.patch((lo, hi), (2.3, 2.5), GILDED_DEEP, -0.32)
            side.patch((lo, hi), (3.7, foot), JET)
            at = hi
        side.patch((at, reach), (0, foot), JET)
        side.slab((0.0, reach), (foot - 0.45, foot), GILDED, (-0.2, 0.14))


def _front_bay(s: Scene, back: float, out: float, z: Flat, glass: Glass) -> None:
    """The middle of the American Radiator Building's front standing out from the rest: pairs of
    windows between four strong piers under a parapet notched in gold."""
    u = (-BAY_REACH, BAY_REACH)
    front = Side(s, (0.0, out))
    s.box(narrowed(u, 0.1), (back - 1.0, out - 0.2), z, JET, FLAT_ROOF)
    rows, grid = round((z[1] - z[0]) / RADIATOR_GRID.storey), replace(RADIATOR_GRID, jamb=0.22)
    for bay in _between_piers():
        windows(front, bay, z[0], rows, 2, grid, COAL, glass)
        front.slab(bay, (z[1], z[1] + 0.4), GILDED, (-0.2, 0.04))
        for at in marks(bay[1] - bay[0], 4)[1:-1]:
            notch = (bay[0] + at - 0.1, bay[0] + at + 0.1)
            front.slab(notch, (z[1] + 0.2, z[1] + 0.7), GILDED, (-0.2, 0.06))
    for a in (u[0], *(end for _, end in _between_piers())):
        front.slab((a, a + BAY_PIER), (0.0, z[1] + 0.6), COAL_PIER, (-0.3, 0.2))
        _pinnacle(s, a + BAY_PIER / 2, out - 0.02, z[1] + 0.6, 0.46, 1.0)
    Side(s, (u[1], out), (0.0, -1.0)).patch((0.0, out - back), z, COAL)


def _arched_top(s: Scene, u: Flat, v: Flat, cut: float, z: Flat) -> None:
    """The last floors of the American Radiator Building: tall arched windows between piers that
    end in gold."""
    s.prism(cut_corners(narrowed(u, 0.4), narrowed(v, 0.4), cut), z, JET, FLAT_ROOF)
    low, top = z
    sill, crown = low + 0.4, top - 0.9
    glass = Paint(RADIATOR_FRAME, Stuff.WINDOW, 2, 4)
    for side, long in cut_sides(s, u, v, cut):
        count = max(1, round(long / 1.45))
        for span in spans(long, count):
            bay = lo, hi = narrowed(span, 0.24)
            side.patch((span[0], lo), z, COAL)
            side.patch((hi, span[1]), z, COAL)
            side.patch(bay, (low, sill), COAL)
            opening(side, bay, (sill, crown), (hi - lo) / 2, GILDED, glass)
            side.patch(bay, (crown, top), GILDED_DEEP)
        for at in marks(long, count):
            side.slab((at - 0.2, at + 0.2), (low, top + 0.2), COAL_PIER, (-0.2, 0.22))
            a, b, _ = side.point(at, 0.0, 0.02)
            _pinnacle(s, a, b, top + 0.2, 0.48, 1.3)
        side.slab((0.0, long), (top, top + 0.25), GILDED, (-0.3, 0.08))


def _gold_crown(s: Scene, z: float) -> None:
    """The crown of the American Radiator Building: a lantern of gold with arched openings lit
    from within, between four turrets."""
    for u in (-2.2, 2.2):
        for v in (-1.75, 1.75):
            turret = (u - 0.5, u + 0.5), (v - 0.5, v + 0.5)
            s.box(*turret, (z, z + 1.9), COAL_PIER)
            for side, long in sides_of(s, *turret):
                side.slab((-0.08, long + 0.08), (z + 1.9, z + 3.1), GILDED, (-0.4, 0.08))
                side.patch((0.36, 0.64), (z + 2.0, z + 2.9), GILDED_DEEP, 0.1)
            _pinnacle(s, u, v, z + 3.1, 0.9, 1.0)
    u, v, cut, top = (-2.0, 2.0), (-1.7, 1.7), 0.8, z + 3.6
    s.prism(cut_corners(u, v, cut), (z, top), GILDED, GILDED_DEEP)
    for side, long in cut_sides(s, u, v, cut):
        count = max(1, round(long / 0.95))
        wall = side.moved(0.2)
        for span in spans(long, count):
            bay = lo, hi = narrowed(span, 0.2)
            opening(wall, bay, (z + 0.4, z + 2.9), (hi - lo) / 2, GILDED, EMBER, 0.16)
            wall.patch((span[0], lo), (z, top), GILDED)
            wall.patch((hi, span[1]), (z, top), GILDED)
            wall.patch(bay, (z + 2.9, top), GILDED)
        for at in marks(long, count):
            a, b, _ = side.point(at, 0.0, 0.05)
            _pinnacle(s, a, b, top, 0.5, 1.1)
    s.prism(cut_corners((-1.2, 1.2), (-1.0, 1.0), 0.5), (top, top + 1.1), GILDED, GILDED_DEEP)


# Buffalo City Hall: golden sandstone, and tiles of red, yellow, green and cream.
SANDSTONE = Paint((250, 220, 164), Stuff.ASHLAR, 0.0, 0.5)
SANDSTONE_PIER = Paint((255, 230, 178))
SANDSTONE_DARK = Paint((214, 174, 116))
STEPS = Paint((214, 200, 174))
TILE_RED = Paint((192, 62, 44))
TILE_YELLOW = Paint((246, 196, 84))
TILE_GREEN = Paint((84, 138, 112))
TILE_CREAM = Paint((250, 236, 204))
HALL_FRAME: RGB = (110, 96, 78)
HALL_ROOF = Paint((146, 156, 140))
HALL_MAST = Paint((150, 152, 156))
HALL_GRID = Grid(1.55, 0.42, 0.16, 0.84, 0.0, 0.2)


def city_hall(s: Scene) -> None:
    """The City Hall of Buffalo, built in 1931: a tower of golden sandstone climbing between
    stepped shoulders from a row of columns, windows in narrow strips between its piers, and on
    top an eight-sided crown ringed with zigzags of red and yellow tiles."""
    glass = panes(random.Random(1931), HALL_FRAME, 0.16)
    for rows, u, v, bays in (
        (8, (-6.2, 6.2), (-3.4, 2.0), (9, 4)),
        (13, (-4.9, 4.9), (-3.6, 2.8), (7, 4)),
        (17, (-4.0, 4.0), (-3.5, 3.1), (6, 4)),
        (20, (-3.3, 3.3), (-3.3, 3.3), (6, 5)),
    ):
        _shoulder(s, u, v, rows, bays, glass)
    _portico(s, 3.5, 3.3, 3.2)
    _tiled_crown(s, 20 * HALL_GRID.storey, glass)


def _shoulder(s: Scene, u: Flat, v: Flat, rows: int, bays: tuple[int, int], glass: Glass) -> None:
    """One of the masses of Buffalo's City Hall standing one before another, each higher than the
    last: strips of windows along its front and its flank between piers that end over its roof."""
    top = rows * HALL_GRID.storey
    s.box(narrowed(u, 0.2), narrowed(v, 0.2), (0.0, top), SANDSTONE, HALL_ROOF)
    for (side, long), count in zip(sides_of(s, u, v), bays, strict=True):
        wall = (0.0, long)
        windows(side, wall, 0.0, rows, count, HALL_GRID, SANDSTONE, glass, None, SANDSTONE_DARK)
        for k, at in enumerate(marks(long, count)):
            half = 0.3 if k in (0, count) else 0.16
            pier = (max(0.0, at - half), min(long, at + half))
            side.slab(pier, (0.0, top + 0.35), SANDSTONE_PIER, (-0.2, 0.14))
        side.slab(wall, (top, top + 0.2), SANDSTONE_PIER, (-0.2, 0.06))


def _portico(s: Scene, half: float, back: float, high: float) -> None:
    """The way into Buffalo's City Hall: a row of columns up a few steps, under a frieze with a
    band of colour."""
    out, u = back + 1.5, (-half - 0.15, half + 0.15)
    for k in range(3):
        step = (0.16 * k, 0.16 * (k + 1))
        s.box((-half - 0.3, half + 0.3), (back, out + 0.9 - 0.3 * k), step, STEPS)
    s.box((-half, half), (back - 0.2, back + 0.1), (0.4, high), glow((232, 160, 84), 0.9))
    for at in marks(2 * half - 0.7, 7):
        s.post(at - half + 0.35, out - 0.35, (0.45, high), 0.2, SANDSTONE_PIER)
    s.box(u, (back - 0.2, out), (high, high + 1.1), SANDSTONE, HALL_ROOF)
    front, long = Side(s, (u[0], out)), u[1] - u[0]
    front.patch((0.0, long), (high + 0.25, high + 0.75), TILE_YELLOW, 0.03)
    _zigzag(front, long, (high + 0.28, high + 0.72), 14, TILE_RED, 0.05)


def _zigzag(side: Side, long: float, z: Flat, count: int, paint: Paint, out: float) -> None:
    """A row of triangles standing on their points along a wall."""
    for span in spans(long, count):
        a, b = narrowed(span, 0.04)
        side.shape([((a + b) / 2, z[0]), (b, z[1]), (a, z[1])], paint, out)


def _tiled_crown(s: Scene, z: float, glass: Glass) -> None:
    """The eight-sided crown of Buffalo's City Hall: windows in pairs between piers, arches of
    coloured tiles over them, a ring of red and yellow zigzags, and a low roof with masts."""
    half, cut = 3.0, 1.75
    u = v = (-half, half)
    s.prism(cut_corners(u, v, cut), (z, z + 9.4), SANDSTONE, HALL_ROOF)
    grid = Grid(1.5, 0.36, 0.14, 0.86, 0.0, 0.16)
    low = z + 3 * grid.storey
    band, roof = low + 1.2, low + 4.1
    for side, long in cut_sides(s, u, v, cut):
        wall, whole = side.moved(0.18), (0.0, long)
        windows(wall, whole, z, 3, 2, grid, SANDSTONE, glass, None, TILE_GREEN)
        wall.patch(whole, (low, low + 1.9), SANDSTONE)
        for a, b in spans(long, 2):
            for r, paint, out in (
                (0.5, TILE_RED, 0.02),
                (0.36, TILE_YELLOW, 0.04),
                (0.22, TILE_GREEN, 0.06),
            ):
                wall.shape(arch((a + b) / 2, r, low + 0.25, 1.5 * r), paint, out)
        wall.patch(whole, (band, band + 0.22), TILE_GREEN, 0.04)
        wall.patch(whole, (band + 0.22, band + 2.3), TILE_YELLOW, 0.03)
        _zigzag(wall, long, (band + 0.5, band + 1.95), 3, TILE_RED, 0.06)
        for a, b in spans(long, 3):
            mid, top = (a + b) / 2, band + 1.95
            wedge = [(mid, band + 1.1), (mid + 0.16, top), (mid - 0.16, top)]
            wall.shape(wedge, TILE_CREAM, 0.08)
        wall.slab(whole, (band + 2.3, band + 2.9), SANDSTONE_PIER, (-0.3, 0.1))
        for at, high in ((0.0, z + 6.0), (long / 2, z + 4.9), (long, z + 6.0)):
            wall.slab((at - 0.2, at + 0.2), (z - 0.6, high), SANDSTONE_PIER, (-0.2, 0.24))
            if at != long / 2:
                a, b, _ = wall.point(at, 0.0)
                capital = (a - 0.34, a + 0.34), (b - 0.34, b + 0.34)
                s.box(*capital, (high, high + 0.5), SANDSTONE_DARK)
    dome = cut_corners(narrowed(u, 0.7), narrowed(v, 0.7), cut - 0.4)
    s.prism(dome, (roof - 0.4, roof + 0.7), HALL_ROOF)
    lantern = cut_corners((-1.3, 1.3), (-1.3, 1.3), 0.75)
    s.prism(lantern, (roof + 0.7, roof + 1.5), SANDSTONE_PIER, HALL_ROOF)
    with s.thin():
        for x, y, tall in ((-0.5, 0.3, 2.6), (0.5, 0.0, 3.2), (0.2, -0.6, 2.2)):
            s.rope((x, y, roof + 1.5), (x, y, roof + 1.5 + tall), 0.1, HALL_MAST)
