"""The trial's second station, after the one at Chester, Vermont: one and a half storeys of red brick under slate, a skirt canopy
of brown sheet metal on curved brackets all round it, and a lattice footbridge over the line as at Cromford."""

import math
import random
from itertools import pairwise

from building_kit import GERANIUM, WHITE, Paint, cuts
from masonry_kit import AHEAD, COPING, EDGE, FLOOR, LEAD, Masonry, Opening
from mathutils import Vector
from station_kit import between
from train_people import Look

ROSE_BRICK = Paint((200, 74, 58), "brick")
PLATFORM_BRICK = Paint((224, 96, 72), "brick")
ARCH_BRICK = Paint((224, 98, 72), "matte")
SAGE = Paint((84, 145, 123), "matte")
SAGE_DARK = Paint((58, 98, 86), "matte")
SAGE_DOOR = Paint((78, 112, 92), "matte")
BROWN_METAL = Paint((152, 114, 92), "matte")
DARK_SLATE = Paint((78, 78, 90), "matte")
PLINTH = Paint((186, 172, 138), "matte")
CAP = Paint((206, 188, 152), "matte")
GILT = Paint((255, 190, 50), "matte")
INK = Paint((40, 30, 24), "matte")
LAMP_GREEN = Paint((48, 86, 74), "matte")
MAROON = Paint((112, 14, 26), "matte")
CREAM_IRON = Paint((255, 246, 208), "matte")
BUFF = Paint((226, 186, 122), "matte")
BUFF_DARK = Paint((184, 148, 98), "matte")
BRIDGE_PLANK = Paint((131, 102, 66), "matte")
SILVER_TIMBER = Paint((142, 138, 126), "matte")
LEAVES = Paint((62, 118, 34), "matte")
BARK = Paint((112, 82, 56), "matte")
WHITE_BLOOM = Paint((255, 252, 240), "matte")

HOUSE = (-0.7, 3.9)
HALF, DEEP = 10.7, 4.3
EAVES, RIDGE = FLOOR + 6.1, FLOOR + 8.9
PITCH = (RIDGE - EAVES) / DEEP
CANOPY = (2.1, FLOOR + 4.2, FLOOR + 3.48)
"""How far the skirt canopy comes out, and how high it is at the wall and at its edge."""
SIDES = ((0, DEEP, HALF), (90, HALF, DEEP), (180, DEEP, HALF), (270, HALF, DEEP))
"""The four walls: which way each is turned, how far it stands from the house's middle and half its length."""


def skirted_station(quick: bool) -> None:
    b = Masonry()
    rng = random.Random(1852)
    with b.moved(*HOUSE):
        walls(b, rng)
        canopy(b)
        roof(b)
        dormer(b, rng)
    b.stone_platform((-19.0, 27.0), (EDGE, -0.4), FLOOR, 21, PLATFORM_BRICK)
    footbridge(b, 21.4)
    platform_life(b, rng)
    yard(b, rng)
    if not quick:
        b.drop_hidden()
    b.save("station_l2")


def walls(b: Masonry, rng: random.Random) -> None:
    foot = FLOOR + 0.35
    openings = {
        0: ((-9.0, -6.6, -1.8, 1.9, 6.7, 9.0), (-4.2, 4.2)),
        90: ((-2.1, 2.1), ()),
        180: ((-8.7, -5.7, 0.0, 5.7, 8.7), (-2.9, 2.9)),
        270: ((-2.1, 2.1), ()),
    }
    for turn, out, reach in SIDES:
        windows, doors = openings[turn]
        with b.on_wall(turn, out):
            holes = []
            for k, x in enumerate(windows):
                at = Opening(x, FLOOR + 0.68, 1.1, 2.5, 0.17)
                holes.append(b.arched_window(at, rng, SAGE, ROSE_BRICK, sill=CAP))
                b.ring(at, 0.22, ARCH_BRICK, 300 + turn + k)
            for k, x in enumerate(doors):
                at = Opening(x, FLOOR, 1.35, 3.1, 0.2)
                holes.append(
                    b.arched_door(at, SAGE_DOOR, SAGE, ROSE_BRICK, light=0.62, glazed=True)
                )
                b.ring(at, 0.24, ARCH_BRICK, 320 + turn + k)
            outline = [(-reach, foot), (reach, foot), (reach, EAVES), (-reach, EAVES)]
            if turn % 180:
                outline.insert(3, (0.0, RIDGE))
                holes += gable_window(b, rng)
            gaps = [h[:2] for h in holes if h[2] < foot]
            under = [(-reach - 0.06, -0.2), (reach + 0.06, -0.2)]
            under += [(reach + 0.06, foot - 0.07), (-reach - 0.06, foot - 0.07)]
            b.ashlar(under, PLINTH, 41 + turn, 0.37, holes=holes, y=-0.06)
            for u0, u1 in between(-reach, reach, gaps):
                ends = (int(u0 <= -reach), int(u1 >= reach))
                b.moulding(
                    (u0, u1),
                    [(0.06, foot - 0.07), (0.085, foot - 0.07), (0.085, foot - 0.02), (0.0, foot)],
                    PLINTH.shaded(1.1),
                    ends,
                )
            b.panel(outline, ROSE_BRICK, holes)
            arcade(b, reach)


def gable_window(b: Masonry, rng: random.Random) -> list:
    """The three round-headed lights in a gable, the middle one the highest, in one sage surround."""
    foot = EAVES + 0.22
    holes = []
    for x, tall in ((-0.78, 1.2), (0.78, 1.2), (0.0, 1.66)):
        at = Opening(x, foot, 0.58, tall, 0.29)
        holes.append(
            b.arched_window(at, rng, WHITE, ROSE_BRICK, (0, 1), sill=None, meet=0.5, ring=0.055)
        )
        b.ring(at, 0.1, SAGE, 5, 0.05, 0.3, foot=tall - 0.29, spread=0.0)
    b.box((-1.3, 1.3), (-0.14, 0.0), (foot - 0.13, foot), SAGE, 0.015, SAGE.shaded(1.2))
    for x in (-1.1, 1.1):
        b.box((x - 0.06, x + 0.06), (-0.1, 0.0), (foot - 0.32, foot - 0.13), SAGE_DARK)
    return holes


def arcade(b: Masonry, reach: float) -> None:
    """The band of sage scallops under the eaves, a moulding over it."""
    top = EAVES - 0.46
    n = round(2 * reach / 0.6)
    b.scallops((-reach, -0.1, top), (reach, -0.1, top), n, 0.08, 0.24, SAGE, AHEAD, 0.09, 0.05)
    lines = [(0.1, top - 0.02), (0.16, top), (0.16, top + 0.07), (0.11, top + 0.1)]
    lines += [(0.11, top + 0.26), (0.22, top + 0.34), (0.22, top + 0.42), (0.0, top + 0.44)]
    b.moulding((-reach, reach), lines, SAGE)


def canopy(b: Masonry) -> None:
    out, high, low = CANOPY
    pitch, long = (high - low) / out, math.hypot(out, high - low)
    spots = {
        0: (-10.4, -7.8, -5.4, -3.0, 0.0, 3.0, 5.4, 7.9, 10.4),
        90: (-4.0, 0.0, 4.0),
        180: (-10.4, -7.2, -4.3, -1.5, 1.5, 4.3, 7.2, 10.4),
        270: (-4.0, 0.0, 4.0),
    }
    for turn, wall, reach in SIDES:
        with b.on_wall(turn, wall):
            shape = [(-reach - out, 0.0), (reach + out, 0.0), (reach, long), (-reach, long)]
            with b.on_slope((0.0, -out, low), 0, pitch):
                b.seamed(shape, BROWN_METAL, 200 + turn)
            for u0, u1 in pairwise(cuts(-reach - out, reach + out, 2.4)):
                line = [(u0, -out, low + 0.015), (u1, -out, low + 0.015)]
                b.board(line, 0.22, SAGE, AHEAD, 0.06)
            bead = [
                (-reach - out, -out - 0.012, low - 0.18),
                (reach + out, -out - 0.012, low - 0.18),
            ]
            b.board(bead, 0.05, SAGE_DARK, AHEAD, 0.05)
            b.trim((-reach, reach), (high - 0.03, high + 0.12), LEAD, 0.03)
            corner = ((reach + out, -out, low + 0.02), (reach, 0.0, high + 0.02))
            b.tube(*corner, 0.045, BROWN_METAL.shaded(0.8), 6)
        for x in spots[turn]:
            with b.on_wall(turn, wall, x, low + 0.03):
                b.curved_bracket(out - 0.12, 1.75, SAGE)
    for turn, wall, x in ((0, DEEP, 4.2), (90, HALF, 0.0), (270, HALF, 0.0)):
        with b.on_wall(turn, wall + out + 0.05, x):
            b.box((-1.6, 1.6), (-0.029, 0.02), (low - 0.18, low + 0.46), SAGE_DARK)
            b.framed_words("NOWY SACZ", 3.2, 0.64, low - 0.18, GILT, INK, SAGE_DARK)


def roof(b: Masonry) -> None:
    over, verge, thick = 0.75, 0.8, 0.1
    reach, x1 = DEEP + over, HALF + verge
    low, top = EAVES - over * PITCH + thick, RIDGE + thick
    long = reach * math.hypot(1.0, PITCH)
    for facing, corner in ((0, (-x1, -reach, low)), (180, (x1, reach, low))):
        with b.on_slope(corner, facing, PITCH):
            shape = [(0.0, 0.0), (2 * x1, 0.0), (2 * x1, long), (0.0, long)]
            b.slates(shape, DARK_SLATE, 61 + facing, run=4 if facing else 1)
        way = -1 if facing == 0 else 1
        eave = [(u, way * reach, low - 0.01) for u in cuts(-x1, x1, 2.4)]
        b.board(eave, 0.2, SAGE_DARK, (0, way, 0), 0.05)
        ends = [(way * u, way * (reach + 0.05), low - 0.03) for u in (-x1, x1)]
        b.gutter(*ends, (0, way, 0), SAGE_DARK.shaded(0.8), 0.08)
        for x in (-HALF + 0.25, HALF - 0.25):
            y = way * (DEEP + 0.07)
            line = [(x, way * (reach + 0.05), low - 0.08), (x, way * (reach + 0.02), low - 0.24)]
            line += [(x, y, low - 0.62), (x, y, CANOPY[1] + 0.05)]
            b.downpipe(line, SAGE_DARK.shaded(0.8), 0.05)
        under = [(-x1, way * DEEP), (x1, way * DEEP), (x1, way * reach), (-x1, way * reach)]
        b.soffit(under, low - 0.12, SAGE_DARK)
    b.capping((-x1, 0.0, top + 0.01), (x1, 0.0, top + 0.01), DARK_SLATE.shaded(0.72), 65, 0.13, 0.5)
    for end in (-1, 1):
        x = end * (x1 + 0.03)
        for way in (-1, 1):
            foot, head = (x, way * (reach + 0.05), low - 0.02), (x, 0.0, top)
            b.scallops(foot, head, 9, 0.27, 0.17, SAGE, (end, 0, 0), 0.07, 0.045)
            line = [foot, head] if way * end < 0 else [head, foot]
            b.board(
                [(u + end * 0.03, v, w + 0.02) for u, v, w in line],
                0.09,
                SAGE.shaded(1.08),
                (end, 0, 0),
                0.03,
            )
            eave_return(b, end, way, reach, x1, low)
    for x in (-6.9, 6.9):
        b.chimney((x - 0.5, x + 0.5), (-0.45, 0.45), (RIDGE - 0.75, RIDGE + 1.55), ROSE_BRICK, CAP)
        b.pot((x, 0.0), RIDGE + 1.68, 0.16, 0.55)


def eave_return(b: Masonry, end: int, way: int, reach: float, x1: float, low: float) -> None:
    """The eave of the long side carried a little way round the corner of a gable, boxed in under a small roof of its own."""
    near, far = way * (reach - 0.02), way * (DEEP - 1.15)
    xs = tuple(sorted((end * (HALF - 0.02), end * (x1 - 0.02))))
    ys = tuple(sorted((near, far)))
    b.box(xs, ys, (low - 0.6, low - 0.16), SAGE)
    b.box(
        (xs[0] - 0.05, xs[1] + 0.05),
        (ys[0] - 0.05, ys[1] + 0.05),
        (low - 0.24, low - 0.13),
        SAGE.shaded(1.08),
    )
    clear = way * (reach - 0.55)
    wide = abs(far - clear) + 0.06
    with b.on_slope((end * (x1 + 0.06), (clear + far) / 2, low - 0.12), 90 * end % 360, 0.42):
        shape = [(-wide / 2, 0.0), (wide / 2, 0.0), (wide / 2, 0.92), (-wide / 2, 0.92)]
        b.slates(shape, DARK_SLATE, 71 + end + way)
    peak = low - 0.12 + 0.42 * 0.85
    side = [
        (end * (x1 + 0.05), far - way * 0.05, low - 0.13),
        (end * HALF, far - way * 0.05, low - 0.13),
    ]
    b.face([*side, (end * HALF, far - way * 0.05, peak)], SAGE, (0, -way, 0))


def dormer(b: Masonry, rng: random.Random) -> None:
    half, front, foot, eaves = 2.2, DEEP + 0.5, EAVES - 0.5, EAVES + 0.4
    pitch = 2.0 / half
    with b.on_wall(0, front):
        at = Opening(0.0, EAVES + 0.2, 0.85, 1.4, 0.425)
        hole = b.arched_window(at, rng, WHITE, ROSE_BRICK, sill=CAP, ring=0.06)
        b.ring(at, 0.13, SAGE, 81, 0.05, 0.3, foot=0.975, spread=0.0)
        outline = [(-half, foot), (half, foot), (half, eaves), (0.0, eaves + 2.0), (-half, eaves)]
        b.panel(outline, ROSE_BRICK, [hole])
    main = (-DEEP, EAVES + 0.1, PITCH)
    for way in (-1, 1):
        back = -DEEP + (eaves - EAVES - 0.1) / PITCH
        cheek = [(way * half, -front, foot), (way * half, back, foot), (way * half, back, eaves)]
        b.face([*cheek, (way * half, -front, eaves)], ROSE_BRICK, (way, 0, 0))
    reach, low, top = b.cross_roof(0.0, half, -front, eaves, pitch, main, DARK_SLATE, 83, 0.36, 0.4)
    y = -front - 0.43
    for way in (-1, 1):
        foot_, head = (way * reach, y, low - 0.02), (0.0, y, top)
        b.scallops(foot_, head, 5, 0.2, 0.14, SAGE, AHEAD, 0.06, 0.035)
        line = [foot_, head] if way < 0 else [head, foot_]
        b.board([(u, v - 0.03, w + 0.02) for u, v, w in line], 0.08, SAGE.shaded(1.08), AHEAD, 0.03)
    b.finial((0.0, y + 0.05, top + 0.02), 0.75, SAGE, 0.045)


# The footbridge


def footbridge(b: Masonry, x: float) -> None:
    """The bridge over both tracks: two iron arches filled with lattice between piers of buff stone, a flight of steps down from
    each towards the station."""
    near, far, deck = -3.9, -15.7, 5.5
    span, wide, rise = near - far, 0.95, 0.95

    def camber(v: float) -> float:
        share = (v - far) / span
        return deck + 4 * rise * share * (1 - share)

    n = 60
    spots = [far + span * i / n for i in range(n + 1)]
    rng = random.Random(97)
    for k, (v0, v1) in enumerate(pairwise(spots)):
        plank = BRIDGE_PLANK.varied(rng, 0.12)
        corners = [(x - wide, v0), (x + wide, v0), (x + wide, v1), (x - wide, v1)]
        b.face([(u, v, camber(v)) for u, v in corners], plank, (0, 0, 1))
        with b.fine():
            if k:
                line = [
                    (x - wide, v0 - 0.008),
                    (x + wide, v0 - 0.008),
                    (x + wide, v0 + 0.008),
                    (x - wide, v0 + 0.008),
                ]
                b.face([(u, v, camber(v) + 0.002) for u, v in line], plank.shaded(0.4), (0, 0, 1))
    for side in (-1, 1):
        at = x + side * (wide + 0.04)
        for v0, v1 in pairwise(spots[::4]):
            for u, way in ((at + side * 0.05, side), (at - side * 0.05, -side)):
                rib = [(u, v0, camber(v0) - 0.42), (u, v1, camber(v1) - 0.42)]
                rib += [(u, v1, camber(v1) + 0.06), (u, v0, camber(v0) + 0.06)]
                b.face(rib, MAROON, (way, 0, 0))
            for w, up, tone in ((-0.42, -1, 0.7), (0.06, 1, 1.15)):
                edge = [(at - 0.09, v0, camber(v0) + w), (at + 0.09, v0, camber(v0) + w)]
                edge += [(at + 0.09, v1, camber(v1) + w), (at - 0.09, v1, camber(v1) + w)]
                b.face(edge, MAROON.shaded(tone), (0, 0, up))
        b.lattice(
            lambda u, w, at=at: (at, far + u, camber(far + u) + 0.06 + w),
            span,
            1.06,
            0.36,
            CREAM_IRON,
            (side, 0, 0),
            0.055,
        )
        rail = [(at, v, camber(v) + 1.16) for v in spots[::4]]
        b.bar(rail, 0.13, 0.09, MAROON)
        for k in range(7):
            v = far + span * k / 6
            b.box(
                (at - 0.05, at + 0.05), (v - 0.05, v + 0.05), (camber(v), camber(v) + 1.14), MAROON
            )
    for v, ground, way in ((near + 0.95, FLOOR, 1), (far - 0.95, 0.0, -1)):
        pier(b, x, v, ground, deck, way)


def pier(b: Masonry, x: float, y: float, ground: float, deck: float, way: int) -> None:
    """A landing of the footbridge on its pier of buff stone, and the steps down from it, which run along the track."""
    half, deep = 1.08, 0.95
    for turn, out, reach in (
        (0, deep, half),
        (90, half, deep),
        (180, deep, half),
        (270, half, deep),
    ):
        with b.moved(x, y), b.on_wall(turn, out):
            shape = [
                (-reach, ground - 0.2),
                (reach, ground - 0.2),
                (reach, deck - 0.3),
                (-reach, deck - 0.3),
            ]
            b.ashlar(shape, BUFF, 500 + turn + way, 0.36, (0.45, 0.8))
            b.moulding(
                (-reach, reach),
                [(0.09, ground), (0.09, ground + 0.42), (0.0, ground + 0.5)],
                BUFF_DARK,
            )
            band = ground + 0.62 * (deck - ground)
            b.moulding(
                (-reach, reach),
                [(0.0, band), (0.05, band + 0.03), (0.05, band + 0.2), (0.0, band + 0.23)],
                BUFF_DARK,
            )
            crown = [(0.0, deck - 0.42), (0.12, deck - 0.3), (0.12, deck - 0.02), (0.1, deck)]
            b.moulding((-reach, reach), crown, BUFF.shaded(1.08))
    b.flags(
        (x - half - 0.1, x + half + 0.1),
        (y - deep - 0.1, y + deep + 0.1),
        deck,
        505 + way,
        BUFF,
        0.6,
        (0.6, 0.9),
    )
    rails = [((x + half, y - deep), (x + half, y + deep))]
    rails.append(((x - half, y + way * deep), (x + half, y + way * deep)))
    for (u0, v0), (u1, v1) in rails:
        railing(b, Vector((u0, v0, deck)), Vector((u1, v1, deck)), 0.36)
    steps = round((deck - ground) / 0.21)
    tread, tall = 0.31, (deck - ground) / steps
    run, wide = steps * tread, 0.78
    top = Vector((x - half - 0.1, y, deck))
    rng = random.Random(510 + way)
    for k in range(steps):
        u, z = top.x - k * tread, deck - (k + 1) * tall
        stone = BRIDGE_PLANK.varied(rng, 0.1).shaded(1.05)
        if k < steps - 1:
            b.box((u - tread - 0.03, u + 0.02), (y - wide, y + wide), (z - 0.06, z), stone, 0.0)
        with b.fine():
            b.box(
                (u - tread - 0.035, u - tread),
                (y - wide, y + wide),
                (z - 0.06, z + 0.004),
                stone.shaded(1.25),
            )
    foot = Vector((top.x - run, y, ground))
    for side in (-1, 1):
        off = Vector((0, side * (wide + 0.05), 0))
        a, c = top + off, foot + off
        string = [
            a + Vector((0.05, 0, 0.1)),
            c + Vector((0.0, 0, 0.12)),
            c + Vector((0.12, 0, -0.02)),
            a + Vector((0.05, 0, -0.34)),
        ]
        for face_, w in ((1, 0.045), (-1, -0.045)):
            b.face([p + Vector((0, w, 0)) for p in string], MAROON, (0, face_, 0))
        lid = [string[0] + Vector((0, w, 0)) for w in (-0.045, 0.045)] + [
            string[1] + Vector((0, w, 0)) for w in (0.045, -0.045)
        ]
        b.face(lid, MAROON.shaded(1.15), (-0.5, 0, 1))
        railing(b, c + Vector((0.08, 0, 0.1)), a + Vector((0, 0, 0.1)), 0.36)
    for k in (0.36, 0.72):
        u, z = top.x - run * k, deck - (deck - ground) * k
        for side in (-1, 1):
            v = y + side * (wide + 0.02)
            b.box((u - 0.07, u + 0.07), (v - 0.07, v + 0.07), (ground, z - 0.1), MAROON)
            b.box((u - 0.13, u + 0.13), (v - 0.13, v + 0.13), (ground - 0.05, ground + 0.1), BUFF)
    if not ground:
        b.flags(
            (foot.x - 1.6, foot.x + 0.4),
            (y - 1.15, y + 1.15),
            0.06,
            515,
            BUFF_DARK,
            0.58,
            (0.5, 0.9),
        )


def railing(b: Masonry, foot: Vector, head: Vector, every: float) -> None:
    """A lattice between two posts and under a rail, a metre high, along a line that may climb."""
    along = head - foot
    long = math.hypot(along.x, along.y)
    side = Vector((-along.y, along.x, 0)).normalized()
    b.lattice(
        lambda u, w: foot + along * (u / long) + Vector((0, 0, w + 0.04)),
        long,
        0.98,
        every,
        CREAM_IRON,
        side,
        0.05,
    )
    lift = Vector((0, 0, 1.06))
    b.bar([foot + lift, head + lift], 0.11, 0.08, MAROON)
    n = max(1, round(long / 1.9))
    for k in range(n + 1):
        p = foot + along * (k / n)
        b.box(
            (p.x - 0.045, p.x + 0.045), (p.y - 0.045, p.y + 0.045), (p.z - 0.05, p.z + 1.05), MAROON
        )


# What stands about


def platform_life(b: Masonry, rng: random.Random) -> None:
    z = FLOOR
    for x in (-17.4, 11.7, 25.4):
        with b.moved(x, -5.2, z):
            b.lantern(3.4, LAMP_GREEN)
    for x in (-9.0, 7.4):
        with b.moved(x, -1.05, z):
            b.seat(2.3, SAGE_DARK, rng)
    leather = [
        Paint(rgb, "matte") for rgb in ((150, 72, 30), (182, 132, 72), (128, 26, 30), (44, 60, 104))
    ]
    loads = [
        (-0.78, 0.08, 4, leather[0], (1.0, 0.56, 0.5)),
        (0.35, -0.12, -6, leather[2], (1.02, 0.6, 0.56)),
        (-0.1, 0.1, 10, leather[3], (0.78, 0.5, 0.46)),
        (-0.7, 0.1, 13, leather[1], (0.8, 0.46, 0.4)),
    ]
    with b.moved(-13.6, -3.3, z, -6):
        b.trolley(rng, LAMP_GREEN, loads)
    with b.about(2.0, -4.4, z, -70):
        b.stationmaster()
    violet = Look(
        Paint((122, 46, 140), "matte"), "bonnet", Paint((112, 70, 44), "matte"), lady=True
    )
    with b.about(-5.2, -4.2, z, -110):
        b.lady_with_parasol(
            violet, Paint((226, 200, 236), "matte"), Paint((168, 104, 190), "matte")
        )
    blue = Look(
        Paint((38, 84, 160), "matte"),
        "straw",
        Paint((226, 190, 112), "matte"),
        lady=True,
        shawl=Paint((232, 226, 206), "matte"),
    )
    with b.about(6.6, -4.0, z, -30):
        b.gentleman(blue)
    with b.about(7.5, -3.7, z, -110):
        b.gentleman(
            Look(
                Paint((40, 76, 48), "matte"),
                "straw",
                Paint((226, 190, 112), "matte"),
                legs=Paint((150, 138, 112), "matte"),
            )
        )
    with b.moved(8.7, -3.9, z, 8):
        b.trunk((1.15, 0.6, 0.6), Paint((140, 26, 26), "matte"))
    for x, y, flower in (
        (-11.0, -0.95, GERANIUM),
        (10.6, -0.95, WHITE_BLOOM),
        (12.0, -0.95, GERANIUM),
    ):
        with b.moved(x, y, z):
            b.planter(flower, rng)


def yard(b: Masonry, rng: random.Random) -> None:
    road = [(-28.0, 9.0), (-19.0, 8.0), (-9.0, 11.2), (6.0, 11.4), (15.0, 12.6), (24.0, 17.0)]

    def off(p: tuple[float, float]) -> float:
        spot = Vector(p)
        best = 1e9
        for s, t in pairwise(road):
            a, along = Vector(s), Vector(t) - Vector(s)
            share = max(0.0, min(1.0, (spot - a).dot(along) / along.length_squared))
            best = min(best, (spot - a - along * share).length)
        return best

    def inside(x: float, y: float) -> float:
        by_road = 2.3 - off((x, y)) - 0.45 * max(0.0, abs(x + 1.0) - 15.0)
        by_house = (1.0 - math.hypot((x + 1.6) / 16.5, (y - 5.0) / 9.0)) * 8.0
        return min(max(by_road, by_house), y + 0.7)

    ruts = [([(u, v + side) for u, v in road], 0.34) for side in (-0.85, 0.85)]
    b.yard(inside, (-24.0, 22.0), (-0.5, 17.0), 27, worn=ruts)
    for y0, y1 in ((0.3, 3.1), (4.7, 7.5)):
        with b.moved(-14.6, 0.0, 0.0):
            b.bed((-0.7, 0.7), (y0, y1), WHITE_BLOOM, 31)
    with b.moved(12.0, 1.0):
        b.bush(1.1, 3)
    with b.moved(16.6, 6.4):
        b.broadleaf(10.0, 7.2, 8, LEAVES, BARK)
    for x in (-2.9, 2.9):
        with b.moved(HOUSE[0] - x, HOUSE[1] + DEEP, 0.0, 180):
            b.steps(0.0, 1.7, FLOOR - 0.02, 1.2, rng, 4, COPING)
    for x in (13.0, 14.7, 16.4, 18.1):
        with b.moved(x, -0.2, FLOOR - 0.2):
            b.bollard(1.2, SILVER_TIMBER)
    with b.moved(-18.6, 7.9, 0.0, 188):
        b.dray(Paint((168, 160, 150), "matte"), Paint((84, 80, 78), "matte"), rng, 5)
    grass = [(rng.uniform(-18.8, 26.8), EDGE - rng.uniform(0.0, 0.2)) for _ in range(60)]
    grass += [(rng.uniform(10.5, 26.5), rng.uniform(-0.3, 0.1)) for _ in range(40)]
    b.tufts(grass, 13)
