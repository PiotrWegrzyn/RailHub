"""The mega mirror works, built as a lit model in metres (railroads.ui.pixel.art.lit_scene): a
palace of mirrors filling its hex. Its front is the gallery of mirrors of Versailles turned
outside in: seventeen mirrors in gilt frames, the middle one as high as the house between columns
under a sun of gilt rays round a mirror. Behind it the round hall where the plates are cast lies
under glass rising in two tiers to a crown, as the winter garden of the kings of Belgium at Laeken
does, with the furnaces and their stacks either side of it. At both its ends stands a pavilion
like the big mirror works' (railroads.ui.pixel.art.mirror_works).

Before the palace lies a basin of still water shaped like a mirror itself, which gives the front
back (Stuff.POOL). u runs along the front and v out from it towards the viewer, from the middle of
the hex."""

import itertools
import math
from collections.abc import Sequence

from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.grand_stations import balustrade, urn
from railroads.ui.pixel.art.harbour import GOLD, Wall, ball, dray
from railroads.ui.pixel.art.lit_scene import (
    CELL_METRES,
    Flat,
    Paint,
    Part,
    Scene,
    Stuff,
    drawn,
    lit,
)
from railroads.ui.pixel.art.mirror_works import (
    BOUNCE,
    BOX_WHITE,
    CREAM,
    DRESSED,
    FLAGS,
    KERB,
    LEAD,
    PANES,
    PLUM,
    SILVER,
    SLATES,
    SMOOTH,
    SOOTY_BRICK,
    STONE,
    carried_mirror,
    curved_gable,
    dray_load,
    entablature,
    flash_on,
    great_mirror,
    heading,
    kept_in,
    mirror_window,
    orange_tree,
    pavilion,
    pilaster,
    plates,
    plum_door,
    ring_of,
    round_mirror,
    sparkle,
    standing_mirror,
)
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import (
    band,
    candelabra,
    gabled,
    gentleman,
    lady,
    lay,
    opening,
    walls,
)

MARBLE = (Paint((250, 246, 234)), Paint((122, 130, 150)))
WATER = Paint((116, 172, 214), Stuff.POOL)
BOX_HEDGE = Paint((70, 106, 52), Stuff.LEAVES)
PLUM_FLOWERS = Paint((150, 84, 168), Stuff.FLOWERS)
GLOW = (Paint((255, 150, 60)), Paint((255, 206, 120)))
SOOT = Paint((58, 46, 42))

# How far from the middle of the hex to each of its edges the works' ground may reach, in metres,
# inside the railing along the road, and how far the corners of that ground lie.
EDGE = FOOT_REACH / 2 * CELL_METRES
CORNER = EDGE / math.cos(math.pi / 6)
# The palace's ground plan: from where to where along u and across v its gallery, the pavilions at
# its ends and the house in its middle run, how high their walls stand, and how many mirrors the
# gallery holds either side of the middle.
GALLERY: Flat = (-19.0, 19.0)
GALLERY_DEEP: Flat = (0.6, 8.0)
WEST: Flat = (-27.6, -19.0)
EAST: Flat = (19.0, 27.6)
PAVILION_DEEP: Flat = (-1.6, 8.8)
MIDDLE: Flat = (-5.6, 5.6)
MIDDLE_DEEP: Flat = (0.6, 11.0)
HIGH, MIDDLE_HIGH = 11.4, 14.6
BAYS = 6
# How high the podium before the middle house stands and how far out it and its steps reach.
PODIUM, PODIUM_FRONT, STEPS_FRONT = 1.3, 12.3, 13.9
# Where the round hall stands, how far out its walls and the drum of its dome reach to their
# corners, and how many sides they have.
HALL_AT: Flat = (0.0, -14.2)
HALL_OUT, HALL_IN = 14.2, 9.9
SIDES = 16
# The basin: how far it reaches either way along u, its straight sides' share of that, and from
# where to where it runs across v; how high its water and its kerb stand.
BASIN, BASIN_STRAIGHT = 11.0, 0.66
BASIN_DEEP: Flat = (15.8, 23.2)
WATER_HIGH, KERB_HIGH = 0.26, 0.44
# Which way round faces the viewer, in degrees from u towards v.
TO_VIEWER = 60.0


# The gallery of mirrors.


def _gallery(s: Scene) -> None:
    """The long front: a row of mirrors as high as the wall in gilt frames, gilt pilasters
    between them and a round mirror over each, a balustrade with urns along its top, and slates
    with round windows in them behind that."""
    s.thing()
    u, v = GALLERY, GALLERY_DEEP
    s.box(u, v, (0.0, 0.95), STONE)
    s.box(u, v, (0.95, HIGH), CREAM)
    front = walls(s, u, v)[0]
    front.block((0.0, front.long), (0.95, 1.12), 0.12, DRESSED)
    middle, reach = front.long / 2, MIDDLE[1]
    bay = (middle - reach) / BAYS
    entablature([front], HIGH)
    eaves = v[1] - 1.5
    gabled(s, u, (v[0] - 1.5, eaves), (HIGH, HIGH + 3.4), SLATES, CREAM, 0.0, 0.0, GOLD)
    for side in (-1.0, 1.0):
        for k in range(BAYS):
            at = middle + side * (reach + bay * (k + 0.5))
            great_mirror(front, at, 1.5, 1.42, 6.8, 0.5)
            round_mirror(front, at, 9.5, 0.40)
            if k % 2 == 1:
                _roof_window(s, u[0] + at, eaves - 0.75, HIGH + 0.55)
        for k in range(1, BAYS):
            pilaster(front, middle + side * (reach + bay * k), (1.12, HIGH - 1.0), 0.34)
        a, b = sorted((side * reach, side * middle))
        balustrade(s, (a, v[1] - 0.1), (b, v[1] - 0.1), HIGH, SMOOTH, 1.05)
        for k in range(1, BAYS):
            urn(s, side * (reach + bay * k), v[1] - 0.1, HIGH + 1.1, GOLD, 1.5)


def _roof_window(s: Scene, u: float, v: float, z: float) -> None:
    """A round window in a gilt frame standing out of the slates under a little roof of lead, its
    front at `v`."""
    s.thing()
    s.box((u - 0.7, u + 0.7), (v - 1.4, v), (z, z + 1.5), SLATES)
    wall = Wall(s, (u - 0.8, v), (u + 0.8, v))
    lay(wall, opening(0.8, z, 1.6, 1.7, 0.8), SMOOTH, 0.02)
    round_mirror(wall, 0.8, z + 0.88, 0.42)
    with s.placed(u, v - 0.7, 0.0):
        s.lathe([(z + 1.5, 0.95), (z + 1.75, 0.8), (z + 2.0, 0.4), (z + 2.1, 0.0)], LEAD, sides=8)


# The house in the middle.


def _middle(s: Scene) -> None:
    """The house in the middle: one mirror as high as it is, and either side of that, behind a
    pair of columns on the podium, a plum door under a mirror of its own; over it a curved gable
    with the works' sun."""
    s.thing()
    u, v = MIDDLE, MIDDLE_DEEP
    s.box(u, v, (0.0, PODIUM), STONE)
    s.box(u, v, (PODIUM, MIDDLE_HIGH), CREAM)
    front, east, _, west = walls(s, u, v)
    entablature([front, east, west], MIDDLE_HIGH)
    half = front.long / 2
    great_mirror(front, half, PODIUM + 0.5, 4.5, 10.6, 1.15)
    for side in (-1.0, 1.0):
        at = half + side * 4.3
        plum_door(front, at, PODIUM, 1.3, 3.3)
        mirror_window(front, at, 5.9, 1.1, 5.0)
    s.thing()
    foot = (u[0] - 0.9, u[1] + 0.9)
    s.box(foot, (v[1], PODIUM_FRONT), (0.0, PODIUM), DRESSED)
    treads = 5
    for k in range(treads):
        out = PODIUM_FRONT + (STEPS_FRONT - PODIUM_FRONT) * (k + 1) / treads
        s.box(foot, (PODIUM_FRONT, out), (0.0, PODIUM * (treads - k) / (treads + 1)), DRESSED)
    for side in (-1.0, 1.0):
        s.thing()
        for at in (3.3, 5.3):
            _column(s, side * at, v[1] + 0.85, (PODIUM, MIDDLE_HIGH - 2.0))
        a, b = sorted((side * 2.75, side * 5.85))
        over: tuple[Flat, Flat] = ((a, b), (v[1], v[1] + 1.4))
        s.box(*over, (MIDDLE_HIGH - 2.0, MIDDLE_HIGH), CREAM)
        sides = walls(s, *over)
        entablature([sides[0], sides[1], sides[3]], MIDDLE_HIGH)
        s.box(
            (a + 0.9, b - 0.9), (v[1] + 0.2, v[1] + 1.2), (MIDDLE_HIGH, MIDDLE_HIGH + 0.7), DRESSED
        )
        urn(s, (a + b) / 2, v[1] + 0.7, MIDDLE_HIGH + 0.7, GOLD, 2.2)
    with s.placed(0.0, 0.0, 0.0, 90):
        roof = (v[0] - 2.0, v[1] - 0.5)
        eaves = (MIDDLE_HIGH, MIDDLE_HIGH + 3.4)
        gabled(s, roof, (u[0], u[1]), eaves, _glass(0.45), SMOOTH, 0.1, 0.0, GOLD)
    curved_gable(s, front, MIDDLE_HIGH, (), 1.6)
    _sun(s, 0.0, v[1] + 0.35, MIDDLE_HIGH + 5.2)


def _column(s: Scene, u: float, v: float, z: Flat) -> None:
    """A round column on a pedestal, gilt at its foot and its head."""
    (low, top), shaft = z, SMOOTH
    s.box((u - 0.52, u + 0.52), (v - 0.52, v + 0.52), (low, low + 1.0), DRESSED)
    s.lathe([(low + 1.0, 0.52), (low + 1.2, 0.52), (low + 1.35, 0.40)], GOLD, sides=12, at=(u, v))
    s.lathe([(low + 1.35, 0.40), (top - 1.1, 0.34)], shaft, sides=12, at=(u, v))
    head = [(top - 1.1, 0.36), (top - 0.75, 0.40), (top - 0.35, 0.58), (top - 0.2, 0.60)]
    s.lathe(head, GOLD, GOLD, sides=12, at=(u, v))
    s.box((u - 0.56, u + 0.56), (v - 0.56, v + 0.56), (top - 0.2, top), DRESSED)


def _sun(s: Scene, u: float, v: float, z: float) -> None:
    """The works' sign over its front: a round mirror in a ring of gilt beads, long and short
    rays of gold bursting from it all round."""
    s.thing()
    wall = Wall(s, (u - 1.0, v), (u + 1.0, v))
    count = 32
    for k in range(count):
        turn = 2 * math.pi * (k + 0.5) / count
        reach = (6.2, 4.3, 5.3, 4.3)[k % 4]
        c, n = math.cos(turn), math.sin(turn)
        half = 0.32 if k % 2 == 0 else 0.24

        def spot(r: float, aside: float, out: float, c: float = c, n: float = n):
            return wall.spot(1.0 + r * c - aside * n, z + r * n + aside * c, out)

        foot, tip = 2.3, spot(reach, 0.0, 0.02)
        ridge = spot(foot, 0.0, 0.4)
        for side in (-1.0, 1.0):
            corners = [spot(foot, side * half, 0.0), ridge, tip]
            s.face(corners, GOLD.toned(1.04), _towards(corners, (0.0, 1.0, 0.0)))
    with s.placed(u, v, z, roll=-90):
        ring = [(0.0, 2.75), (0.3, 2.84), (0.52, 2.6), (0.48, 2.3), (0.34, 2.2)]
        s.lathe(ring, GOLD, sides=32)
        for k in range(28):
            turn = 2 * math.pi * k / 28
            ball(s, 2.56 * math.cos(turn), 2.56 * math.sin(turn), 0.54, 0.19, GOLD.toned(1.1), 6)
    lay(wall, ring_of(1.0, z, 2.22, 2.22, 32), SILVER, 0.36)
    sparkle(s, (u - 1.0, v + 0.7, z + 1.1), 2.2)


def _towards(corners: Sequence[Sequence[float]], way: Sequence[float]) -> tuple[float, ...]:
    """Which way a flat face through three corners looks, of its two sides the one towards
    `way`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners[:3]
    p, q = (bx - ax, by - ay, bz - az), (cx - ax, cy - ay, cz - az)
    n = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    sign = 1.0 if sum(a * b for a, b in zip(n, way, strict=True)) >= 0 else -1.0
    return tuple(sign * a for a in n)


# The round hall.


def _glass(share: float) -> Paint:
    """Plates of glass, paler the higher they lie: `share` of the way up."""
    return Paint((104 + round(96 * share), 168 + round(62 * share), 236), Stuff.MIRROR, 1.15, 1.5)


def _round_hall(s: Scene) -> None:
    """The round hall the plates are cast in: a ring of mirrors under a skirt of glass, over it a
    drum of round-headed windows, a broad dome of glass between gilt ribs, a lantern and a golden
    crown."""
    s.thing()
    (u, v), flat = HALL_AT, math.cos(math.pi / SIDES)
    step = 360 / SIDES
    eaves, sill, drum, spring = 8.2, 13.0, 13.4, 19.0
    skirt = [
        (eaves + (sill - eaves) * math.sin(t), HALL_IN + (HALL_OUT - HALL_IN) * math.cos(t))
        for t in (math.pi / 2 * k / 6 for k in range(7))
    ]
    with s.placed(u, v, 0.0, step / 2):
        s.lathe([(0.0, HALL_OUT), (0.95, HALL_OUT)], STONE, sides=SIDES)
        s.lathe([(0.95, HALL_OUT - 0.1), (eaves, HALL_OUT - 0.1)], CREAM, sides=SIDES)
        for low, high, out, paint in (
            (eaves - 0.86, eaves - 0.66, 0.06, GOLD),
            (eaves - 0.66, eaves - 0.3, 0.2, DRESSED),
            (eaves - 0.3, eaves, 0.36, DRESSED),
        ):
            s.lathe([(low, HALL_OUT + out), (high, HALL_OUT + out)], paint, paint, sides=SIDES)
        _glazed_tier(s, skirt, 0.1, 0.75)
        s.lathe([(sill - 0.6, HALL_IN + 0.1), (spring, HALL_IN + 0.1)], CREAM, sides=SIDES)
        for low, high, out, paint in (
            (sill - 0.1, drum + 0.1, 0.34, DRESSED),
            (spring - 1.0, spring - 0.78, 0.2, GOLD),
            (spring - 0.78, spring - 0.36, 0.36, DRESSED),
            (spring - 0.36, spring, 0.56, DRESSED),
        ):
            s.lathe([(low, HALL_IN + out), (high, HALL_IN + out)], paint, paint, sides=SIDES)
    for k in range(SIDES):
        with s.placed(u, v, 0.0, step * k):
            for radius, at_z, wide, high in (
                (HALL_OUT - 0.1, 1.5, 2.5, 5.2),
                (HALL_IN + 0.1, drum + 0.5, 1.9, 3.7),
            ):
                half = radius * math.sin(math.pi / SIDES)
                wall = Wall(s, (radius * flat, half), (radius * flat, -half))
                mirror_window(wall, half, at_z, wide, high)
                for at in (0.0, 2 * half):
                    wall.patch((at - 0.3, at + 0.3), (at_z - 0.4, at_z + high), DRESSED, 0.07)
    s.thing()
    shape = (
        (0.0, 1.0),
        (0.16, 0.985),
        (0.34, 0.92),
        (0.52, 0.815),
        (0.68, 0.68),
        (0.82, 0.53),
        (0.93, 0.385),
        (1.0, 0.27),
    )
    high = 8.8
    with s.placed(u, v, 0.0, step / 2):
        _glazed_tier(s, [(spring + high * t, HALL_IN * r) for t, r in shape], 0.0, 1.0)
        top = spring + high
        _lantern(s, top)
    flash_on(s, u, v, spring - 2.0, HALL_IN + 1.6)


def _glazed_tier(s: Scene, shape: Sequence[Flat], low: float, high: float) -> None:
    """Glass on the round hall through `shape`, how high each ring of it lies and how far out,
    between gilt ribs at its corners and rings of gilt, paler from `low` to `high` up the
    dome."""
    for k, (one, two) in enumerate(itertools.pairwise(shape)):
        share = low + (high - low) * (k + 0.5) / (len(shape) - 1)
        s.lathe([one, two], _glass(share), sides=SIDES)
    with s.thin():
        for k in range(SIDES):
            c, n = math.cos(2 * math.pi * k / SIDES), math.sin(2 * math.pi * k / SIDES)
            for (z0, r0), (z1, r1) in itertools.pairwise(shape):
                a, b = r0 + 0.07, r1 + 0.07
                s.bar((a * c, a * n, z0), (b * c, b * n, z1), 0.32, GOLD, 0.26)
        for z, r in shape[2:-1:2]:
            s.lathe([(z - 0.07, r + 0.06), (z + 0.07, r + 0.06)], GOLD, sides=SIDES)


def _lantern(s: Scene, z: float) -> None:
    """The lantern over the dome, a ring of windows between white posts under a little dome of
    gold, and the crown on it."""
    s.lathe([(z - 0.2, 3.2), (z + 0.3, 3.2)], GOLD, GOLD.toned(0.9), sides=SIDES)
    s.lathe([(z + 0.3, 2.3), (z + 3.2, 2.3)], PANES, sides=8)
    with s.thin():
        for k in range(8):
            c, n = 2.36 * math.cos(math.pi * k / 4), 2.36 * math.sin(math.pi * k / 4)
            s.bar((c, n, z + 0.3), (c, n, z + 3.2), 0.34, SMOOTH)
    cap = z + 3.2
    s.lathe([(cap, 2.75), (cap + 0.3, 2.75)], DRESSED, DRESSED, sides=8)
    s.lathe(
        [(cap + 0.3, 2.5), (cap + 0.9, 2.25), (cap + 1.5, 1.6), (cap + 1.8, 1.2)], GOLD, sides=8
    )
    with s.placed(0.0, 0.0, cap + 1.7):
        _crown(s)


def _crown(s: Scene) -> None:
    """A golden crown with plum velvet in it: a circlet set with pearls, eight arches meeting
    under an orb and a cross."""
    s.lathe([(0.0, 1.45), (0.25, 1.62), (0.95, 1.62)], GOLD, sides=16)
    velvet = Paint(PLUM.colour).toned(1.15)
    s.lathe([(0.6, 1.5), (1.5, 1.55), (2.3, 1.2), (2.8, 0.5), (2.9, 0.0)], velvet, sides=12)
    for k in range(8):
        turn = math.pi * k / 4
        c, n = math.cos(turn), math.sin(turn)
        ball(s, 1.62 * c, 1.62 * n, 1.2, 0.24, BOX_WHITE, 6)
        ribs = [(1.58, 0.95), (1.9, 1.95), (1.65, 2.9), (0.9, 3.4), (0.1, 3.25)]
        for (a, z0), (b, z1) in itertools.pairwise(ribs):
            s.bar((a * c, a * n, z0), (b * c, b * n, z1), 0.26, GOLD)
    ball(s, 0.0, 0.0, 3.75, 0.52, GOLD, 10)
    s.box((-0.09, 0.09), (-0.09, 0.09), (4.1, 5.4), GOLD)
    s.box((-0.4, 0.4), (-0.08, 0.08), (4.8, 5.0), GOLD)


# The furnaces.


def _furnace_house(s: Scene, side: float) -> None:
    """The house of the furnaces at one `side` of the round hall, slates over cream walls, two
    tall stacks on its ridge and fires glowing in the arches along its end."""
    s.thing()
    u: Flat = (15.2, 23.8) if side > 0 else (-23.8, -15.2)
    v: Flat = (-13.0, -1.6)
    eaves, ridge = 5.6, 8.6
    s.box(u, v, (0.0, 0.95), STONE)
    s.box(u, v, (0.95, eaves), CREAM)
    middle, half = sum(u) / 2, (u[1] - u[0]) / 2
    sides = walls(s, u, v)
    band(sides, (eaves - 0.5, eaves - 0.34), 0.14, GOLD)
    band(sides, (eaves - 0.34, eaves), 0.28, DRESSED)
    with s.placed(middle, 0.0, 0.0, 90):
        gabled(s, v, (-half, half), (eaves, ridge), SLATES, CREAM, 0.4, 0.2, LEAD, DRESSED)
    yard = sides[1]
    for k in range(3):
        at = yard.long * (k + 0.5) / 3
        lay(yard, opening(at, 0.2, 2.2, 4.4, 1.1, 0.32), SOOTY_BRICK, 0.06)
        lay(yard, opening(at, 0.2, 2.2, 4.4, 1.1), SOOT, 0.08)
        lay(yard, opening(at, 0.9, 1.3, 2.0, 0.65), GLOW[0], 0.10)
        lay(yard, opening(at, 0.9, 0.8, 1.4, 0.4), GLOW[1], 0.12)
    for at in (-4.6, -10.0):
        _stack(s, middle, at, (ridge - 1.2, 20.0))


def _stack(s: Scene, u: float, v: float, z: Flat) -> None:
    """A tall chimney of brick on a base of stone, banded in stone, gilt under its head."""
    (low, top), half = z, 0.62
    s.thing()
    s.box((u - 0.9, u + 0.9), (v - 0.9, v + 0.9), (low, low + 1.6), DRESSED)
    s.box((u - half, u + half), (v - half, v + half), (low + 1.6, top - 1.2), SOOTY_BRICK)
    for at in (low + 5.0, low + 8.0):
        ring = half + 0.06
        s.box((u - ring, u + ring), (v - ring, v + ring), (at, at + 0.3), DRESSED)
    for grow, z0, z1, paint in (
        (0.12, top - 1.2, top - 1.0, GOLD),
        (0.2, top - 1.0, top - 0.3, SOOTY_BRICK.toned(0.9)),
        (0.3, top - 0.3, top, SOOTY_BRICK.toned(0.75)),
    ):
        reach = half + grow
        s.box((u - reach, u + reach), (v - reach, v + reach), (z0, z1), paint)
    hole = half * 0.7
    s.face(
        [(u - hole, v - hole, top), (u + hole, v - hole, top)]
        + [(u + hole, v + hole, top), (u - hole, v + hole, top)],
        SOOT,
        (0, 0, 1),
    )


# The court.


def _within(points: Sequence[Flat], reach: float) -> list[Flat]:
    """A convex shape on the ground cut off where the hex ends, `reach` metres out from its middle
    to each of its edges."""
    kept = list(points)
    for k in range(6):
        c, n = math.cos(math.radians(60 * k + 30)), math.sin(math.radians(60 * k + 30))
        cut: list[Flat] = []
        for p, q in zip(kept, [*kept[1:], *kept[:1]], strict=True):
            over, other = p[0] * c + p[1] * n - reach, q[0] * c + q[1] * n - reach
            if over <= 0:
                cut.append(p)
            if (over < 0) != (other < 0) and over != other:
                share = over / (over - other)
                cut.append((p[0] + (q[0] - p[0]) * share, p[1] + (q[1] - p[1]) * share))
        kept = cut
    return kept


def _paved(s: Scene, u: Flat, v: Flat, paint: Paint, z: float, reach: float) -> None:
    """Ground laid over `u` by `v` as far as the hex goes."""
    points = _within([(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])], reach)
    if len(points) > 2:
        s.face([(a, b, z) for a, b in points], paint, (0, 0, 1), (1, 0, 0))


def _court(s: Scene) -> None:
    """The ground: flagstones in the yards of the furnaces, before the palace and round its
    basin, and a terrace of chequered marble along the front."""
    with s.lying():
        _paved(s, (-40.0, 40.0), (-16.0, 2.0), FLAGS, 0.01, EDGE - 0.6)
        for grow, paint, z in ((0.35, KERB, 0.02), (0.0, FLAGS, 0.03)):
            reach = EDGE - 0.6 + grow
            _paved(s, (-40.0, 40.0), (-2.0 - grow, 15.0 + grow), paint, z, reach)
            _paved(s, (-13.6 - grow, 13.6 + grow), (14.0, 40.0), paint, z, reach)
            _paved(s, (-40.0, 40.0), (24.6 - grow, 40.0), paint, z, reach)
        tile = 1.3
        for i in range(-16, 16):
            for j in range(4):
                a, b = i * tile, 8.0 + j * tile
                s.face(
                    [
                        (a, b, 0.05),
                        (a + tile, b, 0.05),
                        (a + tile, b + tile, 0.05),
                        (a, b + tile, 0.05),
                    ],
                    MARBLE[(i + j) % 2],
                    (0, 0, 1),
                )


def _basin_line(grow: float) -> list[Flat]:
    """The outline of the basin `grow` metres out from its water: straight sides and round ends,
    as a mirror in its frame."""
    (near, far), straight = BASIN_DEEP, BASIN * BASIN_STRAIGHT
    middle, half = (near + far) / 2, (far - near) / 2 + grow
    end = BASIN - straight + grow
    turns = [math.pi * k / 12 - math.pi / 2 for k in range(13)]
    right = [(straight + end * math.cos(t), middle + half * math.sin(t)) for t in turns]
    return right + [(-a, b) for a, b in reversed(right)]


def _basin(s: Scene) -> None:
    """The basin of still water before the palace, in a kerb of pale stone with a gilt lip."""
    s.thing()
    water, inner, outer = (_basin_line(grow) for grow in (0.0, 0.12, 0.85))
    s.face([(a, b, WATER_HIGH) for a, b in water], WATER, (0, 0, 1), (1, 0, 0))
    for (one, two), paint, z in (
        ((water, inner), GOLD.toned(1.05), KERB_HIGH),
        ((inner, outer), KERB.toned(1.06), KERB_HIGH),
    ):
        for k in range(len(one)):
            n = (k + 1) % len(one)
            corners = [(*one[k], z), (*one[n], z), (*two[n], z), (*two[k], z)]
            s.face(corners, paint, (0, 0, 1))
    middle = sum(BASIN_DEEP) / 2
    for line, way in ((outer, 1.0), (water, -1.0)):
        for k in range(len(line)):
            (a, b), (c, d) = line[k], line[(k + 1) % len(line)]
            normal = (way * (a + c) / 2, way * ((b + d) / 2 - middle), 0.0)
            s.face([(a, b, 0.0), (c, d, 0.0), (c, d, KERB_HIGH), (a, b, KERB_HIGH)], KERB, normal)


def _bosquet(s: Scene, side: float) -> None:
    """A lawn beside the basin within a clipped hedge, a great mirror in its frame standing in
    the middle of it on a ring of plum flowers."""
    spots = [(15.0, 16.2), (22.4, 16.2), (18.4, 23.2), (15.0, 23.2)]
    line = [(side * a, b) for a, b in spots]
    for p, q in zip(line, [*line[1:], line[0]], strict=True):
        turn = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        long = math.dist(p, q)
        with s.placed(p[0], p[1], 0.0, turn):
            s.box((-0.35, long + 0.35), (-0.35, 0.35), (0.0, 0.8), BOX_HEDGE, BOX_HEDGE.toned(1.12))
    with s.placed(side * 17.7, 19.4, 0.0):
        s.lathe([(0.0, 2.1), (0.5, 2.1)], KERB, PLUM_FLOWERS, sides=16)
        s.lathe([(0.0, 1.3), (0.9, 1.3)], DRESSED, DRESSED, sides=16)
        with s.placed(0.35, 0.0, 0.9, TO_VIEWER):
            standing_mirror(s, 2.6, 4.2)


def _life(s: Scene) -> None:
    """Who and what is about the court: mirrors carried out and loaded for the railway, plates
    in their racks, people come to buy and to look at themselves in the water."""
    for u in (7.6, 12.0, 16.4):
        for side in (-1.0, 1.0):
            with s.placed(side * u, 13.9, 0.04):
                orange_tree(s)
    for side in (-1.0, 1.0):
        for v in (15.6, 24.4):
            with s.placed(side * 12.9, v, 0.04):
                candelabra(s, 4.6, 4)
    with s.placed(-21.0, 12.2, 0.04, 0.0):
        dray(s, 0, dray_load)
    with s.placed(5.4, 26.2, 0.04, 90.0):
        carried_mirror(s)
    for u, v, turn, who in (
        (-10.6, 11.4, 70.0, 0),
        (-9.6, 11.9, 100.0, 1),
        (9.8, 11.6, 200.0, 2),
        (-2.0, 25.2, -100.0, 3),
        (11.4, 25.6, -110.0, 4),
        (12.3, 25.2, -130.0, 5),
        (-14.2, 24.4, -60.0, 6),
        (-4.8, 14.45, 40.0, 7),
    ):
        with s.placed(u, v, 0.04, turn):
            if who % 2:
                lady(s, who, who % 4 == 1)
            else:
                gentleman(s, who)
    with s.placed(28.4, -5.2, 0.03, 0.0):
        plates(s, 4.4, 4)
    with s.placed(22.0, 11.6, 0.04, 60.0):
        plates(s, 4.4, 4)


# The works whole.


def palace(s: Scene) -> None:
    """The mega mirror works."""
    _court(s)
    for side in (-1.0, 1.0):
        _furnace_house(s, side)
    _round_hall(s)
    _gallery(s)
    _middle(s)
    pavilion(s, WEST, PAVILION_DEEP, HIGH, False)
    pavilion(s, EAST, PAVILION_DEEP, HIGH, True)
    _basin(s)
    for side in (-1.0, 1.0):
        _bosquet(s, side)
    _life(s)


def mega_mirror_maker() -> Sprite:
    """The mega mirror works (palace), lit, its shadow kept inside the railing of its hex."""
    s = Scene()
    s.bounce = BOUNCE
    palace(s)
    return kept_in(drawn(lit(s, heading()), Part.WHOLE), (EDGE, CORNER))
