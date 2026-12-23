"""The trial's third station, after the one at Point of Rocks, Maryland: red brick banded with pale stone under steep slates, wall
dormers with cream stick-work, a low gabled wing for baggage at one end and at the other a tower running up through a flared
roof and a belfry into a spire."""

import math
import random
from itertools import pairwise

from building_kit import GERANIUM, IRON, MARIGOLD, Paint, cuts
from carriages import growler
from masonry_kit import AHEAD, EDGE, FLOOR, LEAD, Masonry, Opening
from mathutils import Vector
from station_kit import between
from train_people import Look

BRICK = Paint((186, 78, 50), "brick")
STACK = Paint((202, 84, 52), "brick")
PAVING = Paint((170, 86, 64), "brick")
BANDS = Paint((220, 202, 166), "matte")
BASE = Paint((196, 180, 148), "matte")
SLATE = Paint((84, 77, 87), "matte")
PALE_SLATE = Paint((112, 104, 108), "matte")
METAL = Paint((98, 90, 86), "matte")
BROWN = Paint((106, 66, 44), "matte")
CREAM = Paint((244, 226, 184), "matte")
OAK = Paint((112, 74, 50), "matte")
PLANK_DOOR = Paint((138, 100, 70), "matte")
BOARD = Paint((246, 238, 214), "matte")
INK = Paint((44, 34, 28), "matte")
WALL_STONE = Paint((172, 162, 142), "matte")
LAMP_IRON = Paint((62, 62, 68), "matte")
CHOCOLATE = Paint((122, 74, 48), "matte")
DECK = Paint((142, 112, 76), "matte")
LEAVES = Paint((84, 122, 40), "matte")
BARK = Paint((112, 82, 56), "matte")
PINK = Paint((228, 96, 104), "matte")

MAIN = ((-5.4, 7.4), (0.0, 9.0))
EAVES, TOP = FLOOR + 6.9, FLOOR + 12.6
PITCH = (TOP - EAVES) / 4.5
OVER, ENDS, CLIP, THICK = 0.65, 0.55, 2.3, 0.1
SLOPE = (0.0, EAVES + THICK, PITCH)
"""A point of the main roof's front slope and how steeply it climbs."""
DORMERS = ((-2.6, 1.7, EAVES + 1.25, 1.0), (3.4, 1.25, EAVES + 0.75, 0.0))
"""Those in the front wall: the middle of each, half its width, its eaves and how much of its gable is clipped."""
TOWER = ((6.6, 12.6), (-0.35, 5.65))
TOWER_EAVES = FLOOR + 9.0
WING = ((-14.8, -5.4), (-1.2, 9.6))
WING_EAVES, WING_TOP = FLOOR + 3.9, FLOOR + 7.5
COURSES = (0.95, 2.55, 4.2, 5.7, 7.3)
"""How high over the floor the bands of stone run."""


def spire_station(quick: bool) -> None:
    b = Masonry()
    rng = random.Random(1873)
    house(b, rng)
    house_roof(b)
    for number, dormer in enumerate(DORMERS):
        wall_dormer(b, rng, number, *dormer)
    chimneys(b)
    tower(b, rng)
    wing(b, rng)
    canopy(b)
    b.stone_platform((-31.0, 31.0), (EDGE, 0.0), FLOOR, 31, WALL_STONE, PAVING)
    b.stone_platform((-28.0, 28.0), (-17.3, -14.2), FLOOR, 41, WALL_STONE, PAVING, far_rim=0.55)
    covered_bridge(b, 22.4)
    platform_life(b, rng)
    yard(b, rng)
    if not quick:
        b.drop_hidden()
    b.save("station_l3")


# The walls


def lights(b, rng, spots, foot, wide, tall, seed, hood=0.24, rise=0.22):
    """Windows in a row under hoods of stone, each a rounded head over two sashes."""
    holes = []
    for k, x in enumerate(spots):
        at = Opening(x, foot, wide, tall, rise)
        holes.append(b.arched_window(at, rng, CREAM, BRICK, sill=BANDS))
        b.ring(at, hood, BANDS, seed + k, 0.05, 0.34, foot=0.26, spread=0.035)
    return holes


def banded(b, half, eaves, holes, seed, gable=None, cornice=(), courses=COURSES):
    """A wall of brick on a base of pale stone with more of it in bands. Its cornice leaves out the oblongs in `cornice`."""
    foot = FLOOR + 0.55
    outline = [(-half, foot), (half, foot), (half, eaves), (-half, eaves)]
    if gable:
        outline.insert(3, (0.0, gable))
    b.panel(outline, BRICK, holes, step=1.25)
    under = [(-half - 0.07, -0.2), (half + 0.07, -0.2)]
    under += [(half + 0.07, foot - 0.08), (-half - 0.07, foot - 0.08)]
    b.ashlar(under, BASE, seed, 0.42, holes=holes, y=-0.07)
    for u0, u1 in between(-half, half, [h[:2] for h in holes if h[2] < foot]):
        cap = [(0.07, foot - 0.08), (0.1, foot - 0.08), (0.1, foot - 0.02), (0.0, foot + 0.03)]
        b.moulding((u0, u1), cap, BANDS, (int(u0 <= -half), int(u1 >= half)))
    for z in courses:
        if FLOOR + z < eaves - 0.75:
            b.string_course((-half, half), (FLOOR + z, FLOOR + z + 0.2), BANDS, 0.05, holes)
    if cornice is not None:
        b.dentils((-half, half), (eaves - 0.74, eaves - 0.5), 0.12, BANDS, 0.52, cornice)
        for u0, u1 in between(-half, half, [h[:2] for h in cornice]):
            line = [(0.02, eaves - 0.5), (0.14, eaves - 0.5), (0.18, eaves - 0.34)]
            line += [(0.18, eaves - 0.16), (0.0, eaves - 0.12)]
            b.moulding((u0, u1), line, BROWN, (int(u0 <= -half), int(u1 >= half)))


def house(b: Masonry, rng: random.Random) -> None:
    middle = sum(MAIN[0]) / 2
    taken = [(at - half - middle, at + half - middle, 0.0, 99.0) for at, half, *_ in DORMERS]
    with b.side(*MAIN, 0) as half:
        holes = lights(b, rng, (-4.8, 0.1, 2.7), FLOOR + 0.75, 1.1, 2.6, 300)
        for k, x in enumerate((-2.35, 4.75)):
            at = Opening(x, FLOOR, 1.35, 3.2, 0.24)
            holes.append(b.arched_door(at, OAK, CREAM, BRICK, light=0.6, glazed=True))
            b.ring(at, 0.24, BANDS, 320 + k, 0.05, 0.34, foot=0.26, spread=0.035)
        holes += [(u + 0.04, v - 0.04, FLOOR + 4.45, 99.0) for u, v, *_ in taken]
        banded(b, half, EAVES, holes, 41, cornice=taken)
    with b.side(*MAIN, 180) as half:
        holes = lights(b, rng, (-4.2, 0.0, 4.2), FLOOR + 1.15, 1.1, 2.15, 330)
        holes += lights(b, rng, (-4.2, 0.0, 4.2), FLOOR + 4.6, 1.0, 1.75, 340)
        banded(b, half, EAVES, holes, 43)
    clipped = (CLIP / PITCH, TOP - CLIP)
    for turn in (90, 270):
        with b.side(*MAIN, turn) as half:
            holes = lights(b, rng, (-2.1, 2.1), FLOOR + 4.6, 1.0, 1.75, 350) if turn == 270 else []
            banded(b, half, EAVES, holes, 44 + turn, cornice=() if turn == 270 else None)
            gable = [
                (-half, EAVES),
                (half, EAVES),
                (clipped[0], clipped[1]),
                (-clipped[0], clipped[1]),
            ]
            if turn == 270:
                at = Opening(0.0, EAVES + 1.0, 1.24, 1.24, 0.62)
                b.panel(gable, BRICK, [at.hole])
                b.face([(u, 0.0, v) for u, v in at.outline(0.0, 12)], BANDS, AHEAD)
                b.spandrels(at, BRICK, 12)
                with b.moved(0.0, -0.01, at.z + 0.62):
                    b.quatrefoil(0.6, BANDS, CREAM)
                b.string_course(
                    (-3.5, 3.5), (EAVES + 0.7, EAVES + 0.86), BANDS, 0.05, [at.hole], (0, 0)
                )
            else:
                b.panel(gable, BRICK)


# The roofs


def patterned(row: int) -> Paint:
    """Three courses of paler slates run across the roof every three metres or so."""
    return PALE_SLATE if row % 13 in (7, 8, 10) else SLATE


def house_roof(b: Masonry) -> None:
    (x0, x1), low, top = (MAIN[0][0] - ENDS, MAIN[0][1]), EAVES - OVER * PITCH + THICK, TOP + THICK
    hyp = math.hypot(1.0, PITCH)
    reach = CLIP / PITCH
    hip, long, cut = 1.1 * reach, (4.5 + OVER) * hyp, (4.5 + OVER - reach) * hyp
    gaps = []
    for at, half, eaves, _ in DORMERS:
        up = ((eaves - 0.3 - EAVES - THICK) / PITCH + OVER) * hyp
        gaps.append((at - half - x0, at + half - x0, 0.0, 0.24 * round(up / 0.24)))
    wide = x1 - x0
    front = [(0.0, 0.0), (wide - 0.8, 0.0), (wide, 1.9), (wide, long), (hip, long), (0.0, cut)]
    with b.on_slope((x0, -OVER, low), 0, PITCH):
        b.slates(front, SLATE, 61, gaps=gaps, rows=patterned)
    back = [(0.0, 0.0), (wide, 0.0), (wide, cut), (wide - hip, long), (0.0, long)]
    with b.on_slope((x1, 9.0 + OVER, low), 180, PITCH):
        b.slates(back, SLATE, 62, run=4, plain=True)
    with b.on_slope((x0, 4.5 + reach, top - CLIP), 270, CLIP / hip):
        shape = [(0.0, 0.0), (2 * reach, 0.0), (reach, math.hypot(hip, CLIP))]
        b.slates(shape, SLATE, 63, rows=patterned)
    peak = (x0 + hip, 4.5, top + 0.01)
    b.capping(peak, (x1, 4.5, top + 0.01), SLATE.shaded(0.72), 65, 0.12, 0.5)
    for way in (-1, 1):
        b.capping(
            peak, (x0, 4.5 + way * reach, top - CLIP + 0.01), SLATE.shaded(0.72), 66, 0.1, 0.5
        )
    b.cresting((x0 + hip + 0.2, 4.5, top + 0.1), (6.4, 4.5, top + 0.1))
    edges = [x0, *(m for at, half, *_ in DORMERS for m in (at - half, at + half)), 6.6]
    for a, c in zip(edges[::2], edges[1::2], strict=True):
        b.board([(a, -OVER, low - 0.01), (c, -OVER, low - 0.01)], 0.2, BROWN, AHEAD, 0.05)
        b.gutter(
            (a, -OVER - 0.05, low - 0.03), (c, -OVER - 0.05, low - 0.03), AHEAD, BROWN.shaded(0.7)
        )
        b.soffit([(a, -OVER), (c, -OVER), (c, 0.0), (a, 0.0)], low - 0.14, BROWN.shaded(0.8))
        for u in (a, c):
            if x0 < u < 6.5:
                side = [
                    (u, -OVER, low - 0.2),
                    (u, 0.02, low - 0.2),
                    (u, 0.02, EAVES + 0.06),
                    (u, -OVER, low),
                ]
                b.face(side, BROWN, (1 if u == c else -1, 0, 0))
    b.board(
        [(x1, 9.0 + OVER, low - 0.01), (x0, 9.0 + OVER, low - 0.01)], 0.2, BROWN, (0, 1, 0), 0.05
    )
    x = x0 - 0.03
    for way in (-1, 1):
        foot = Vector((x, 4.5 + way * (4.5 + OVER + 0.04), low - 0.03))
        head = Vector((x, 4.5 + way * reach, top - CLIP))
        line = [foot, head] if way > 0 else [head, foot]
        b.board(line, 0.34, BROWN, (-1, 0, 0), 0.07)
        b.board([p + Vector((-0.02, 0, 0.03)) for p in line], 0.1, CREAM, (-1, 0, 0), 0.05)
    b.board(
        [(x, 4.5 + reach, top - CLIP), (x, 4.5 - reach, top - CLIP)], 0.3, BROWN, (-1, 0, 0), 0.07
    )
    truss(b, x + 0.02, low, top)


def truss(b: Masonry, x: float, low: float, top: float) -> None:
    """The sticks crossed in the gable's peak: a collar on two braces that swing out from the verges."""
    z = top - CLIP - 1.55
    reach = (top - z) / PITCH
    b.bar([(x, 4.5 - reach, z), (x, 4.5 + reach, z)], 0.12, 0.16, CREAM)
    b.bar([(x, 4.5, z - 0.35), (x, 4.5, top - CLIP - 0.2)], 0.12, 0.14, CREAM, up=(0, 1, 0))
    b.finial((x, 4.5, z - 0.3), -0.5, CREAM, 0.05)
    for way in (-1, 1):
        turns = [math.radians(6 * i) for i in range(12)]
        r = 0.92 * reach
        curve = [(x, 4.5 + way * r * math.cos(t), z - 1.05 + 1.15 * math.sin(t)) for t in turns]
        b.bar(curve, 0.1, 0.13, CREAM)


def wall_dormer(b, rng, number: int, at: float, half: float, eaves: float, clip: float) -> None:
    """A dormer that carries the wall up through the eaves, cream sticks in its gable."""
    front, foot, pitch = 0.09, FLOOR + 4.4, 1.25
    with b.on_wall(0, front, at):
        if number == 0:
            holes = lights(b, rng, (-0.76, 0.76), FLOOR + 4.85, 1.02, 2.5, 360, 0.2)
        else:
            holes = lights(b, rng, (0.0,), FLOOR + 4.85, 1.15, 2.4, 365, rise=0.575)
        rise = half * pitch
        outline = [(-half, foot), (half, foot), (half, eaves), (0.0, eaves + rise), (-half, eaves)]
        if clip:
            cut = clip / pitch
            outline[3:4] = [(cut, eaves + rise - clip), (-cut, eaves + rise - clip)]
        b.panel(outline, BRICK, holes)
        b.string_course((-half, half), (FLOOR + 4.4, FLOOR + 4.62), BANDS, 0.06)
        b.string_course((-half, half), (eaves - 1.2, eaves - 1.02), BANDS, 0.045, holes)
    for way in (-1, 1):
        meet = (eaves - EAVES - THICK) / PITCH
        x = at + way * half
        side = [
            (x, -front, foot),
            (x, 0.0, foot),
            (x, 0.0, EAVES),
            (x, meet + 0.05, eaves),
            (x, -front, eaves),
        ]
        b.face(side, BRICK, (way, 0, 0))
    reach, low, top = b.cross_roof(
        at, half, -front, eaves, pitch, SLOPE, SLATE, 80 + 5 * number, 0.32, 0.42, clip=clip
    )
    y = -front - 0.44
    stick_gable(b, at, y, reach, low, top, clip, pitch)


def stick_gable(b, at, y, reach, low, top, clip, pitch) -> None:
    cut = clip / pitch
    for way in (-1, 1):
        foot, head = (
            Vector((at + way * (reach + 0.03), y, low - 0.03)),
            Vector((at + way * cut, y, top - clip)),
        )
        line = [foot, head] if way < 0 else [head, foot]
        b.board(line, 0.24, CREAM, AHEAD, 0.07)
    if clip:
        b.board([(at - cut, y, top - clip), (at + cut, y, top - clip)], 0.22, CREAM, AHEAD, 0.07)
    z = low + 0.42 * (top - low)
    half = (top - z) / pitch - 0.1
    b.bar([(at - half, y, z), (at + half, y, z)], 0.09, 0.13, CREAM)
    b.bar([(at, y, z - 0.3), (at, y, top - clip - 0.15)], 0.09, 0.13, CREAM, up=(1, 0, 0))
    r, tall = reach - 0.14, z - low - 0.02
    turns = [math.pi * i / 14 for i in range(15)]
    arch = [(at + r * math.cos(t), y + 0.01, low - 0.05 + tall * math.sin(t)) for t in turns]
    b.bar(arch, 0.08, 0.12, CREAM)
    if not clip:
        b.finial((at, y + 0.03, top), 0.85, CREAM, 0.045)


def chimneys(b: Masonry) -> None:
    """The twin stacks on the ridge, joined at their foot and under one slab of stone."""
    y0, y1, foot = 4.06, 4.94, TOP - 0.9
    b.box((0.14, 1.72), (y0 - 0.06, y1 + 0.06), (foot, TOP + 0.45), STACK)
    b.box((0.08, 1.78), (y0 - 0.12, y1 + 0.12), (TOP + 0.45, TOP + 0.58), BANDS, 0.03)
    for x0, x1 in ((0.18, 0.84), (1.02, 1.68)):
        b.box((x0, x1), (y0, y1), (TOP + 0.58, TOP + 2.3), STACK)
        b.box((x0 - 0.05, x1 + 0.05), (y0 - 0.05, y1 + 0.05), (TOP + 1.05, TOP + 1.17), BANDS)
        for k in range(2):
            out = 0.05 + 0.05 * k
            b.box(
                (x0 - out, x1 + out),
                (y0 - out, y1 + out),
                (TOP + 2.0 + 0.15 * k, TOP + 2.15 + 0.15 * k),
                STACK,
            )
    b.box(
        (0.02, 1.84),
        (y0 - 0.16, y1 + 0.16),
        (TOP + 2.3, TOP + 2.48),
        BANDS,
        0.035,
        BANDS.shaded(1.06),
    )
    for x in (0.51, 1.35):
        b.pot((x, 4.5), TOP + 2.48, 0.16, 0.5)


# The tower


def tower(b: Masonry, rng: random.Random) -> None:
    for turn in (0, 90, 180, 270):
        with b.side(*TOWER, turn) as half:
            holes = []
            if turn != 270:
                holes = lights(b, rng, (-0.74, 0.74), FLOOR + 0.75, 1.15, 2.6, 400 + turn, 0.16)
                holes += lights(
                    b, rng, (-0.74, 0.74), FLOOR + 5.1, 1.12, 2.1, 410 + turn, 0.16, 0.56
                )
            banded(b, half, TOWER_EAVES, holes, 45 + turn)
    middle = (9.6, 2.65)
    e = TOWER_EAVES
    levels = [(e - 0.12, 3.7, 3.7), (e + 0.5, 3.2, 3.2), (e + 2.2, 2.15, 2.15), (e + 4.6, 1.4, 1.4)]
    with b.moved(*middle):
        b.steep_roof(levels, SLATE, 500, run=2, rows=patterned, seen=(0, 270))
        for turn in (0, 90, 180, 270):
            with b.on_wall(turn, 3.7):
                b.board([(-3.7, 0.0, e - 0.12), (3.7, 0.0, e - 0.12)], 0.22, BROWN, AHEAD, 0.06)
        rim = 3.7
        b.soffit([(-rim, -rim), (rim, -rim), (rim, rim), (-rim, rim)], e - 0.24, BROWN.shaded(0.8))
        for turn in (0, 90, 180, 270):
            with b.moved(turn=turn):
                lucarne(b, e, 540 + turn)
        belfry(b, e + 4.6)


def lucarne(b: Masonry, eaves: float, seed: int) -> None:
    """A little three-cornered dormer on the tower's roof, louvred."""
    front, z, half, pitch = -2.92, eaves + 0.8, 0.78, 1.85
    main = (-3.2, eaves + 0.5, 1.7 / 1.05)
    reach, low, top = b.cross_roof(
        0.0, half, front, z + 0.12, pitch, main, SLATE, seed, 0.1, 0.12, 0.05, 0.05
    )
    peak = z + 0.12 + half * pitch
    b.face(
        [
            (-half, front, z - 0.1),
            (half, front, z - 0.1),
            (half, front, z + 0.12),
            (0.0, front, peak),
            (-half, front, z + 0.12),
        ],
        CREAM,
        AHEAD,
    )
    hole = [(-0.42, z + 0.14), (0.42, z + 0.14), (0.0, z + 0.92)]
    b.face([(u, front - 0.004, v) for u, v in hole], Paint((56, 58, 70), "matte"), AHEAD)
    with b.fine():
        for k in range(4):
            v, w = z + 0.2 + 0.16 * k, 0.35 - 0.085 * k
            b.box((-w, w), (front - 0.03, front), (v, v + 0.05), BROWN)
    for way in (-1, 1):
        line = [(way * (reach + 0.02), front - 0.13, low - 0.01), (0.0, front - 0.13, top)]
        b.board(line if way < 0 else line[::-1], 0.17, CREAM, AHEAD, 0.05)


def belfry(b: Masonry, base: float) -> None:
    """The cupola on the tower, a quatrefoil of glass in a cream panel on each side, and the spire over it."""
    half, high = 1.3, 2.4
    box = ((-half, half), (-half, half))
    for turn in (0, 90, 180, 270):
        with b.side(*box, turn):
            b.panel([(-half, base), (half, base), (half, base + high), (-half, base + high)], CREAM)
            for u in (-half + 0.11, half - 0.11):
                b.box(
                    (u - 0.13, u + 0.13),
                    (-0.05, 0.0),
                    (base + 0.1, base + high - 0.1),
                    BROWN.shaded(0.8),
                )
            with b.moved(0.0, 0.0, base + 1.24):
                b.quatrefoil(0.88, BROWN.shaded(0.8), CREAM, n=18)
            foot = [(0.2, base - 0.12), (0.2, base + 0.08), (0.1, base + 0.2), (0.0, base + 0.2)]
            b.moulding((-half, half), foot, BROWN)
            b.dentils(
                (-half, half), (base + high - 0.22, base + high - 0.02), 0.2, BROWN.shaded(0.8), 0.4
            )
            line = [
                (0.02, base + high - 0.02),
                (0.28, base + high - 0.02),
                (0.36, base + high + 0.12),
            ]
            line += [(0.36, base + high + 0.3), (0.0, base + high + 0.34)]
            b.moulding((-half, half), line, CREAM)
    s = base + high + 0.32
    b.soffit([(-1.95, -1.95), (1.95, -1.95), (1.95, 1.95), (-1.95, 1.95)], s + 0.03, BROWN)
    levels = [
        (s + 0.05, 1.98, 1.98),
        (s + 0.6, 1.36, 1.36),
        (s + 1.95, 0.95, 0.95),
        (s + 5.5, 0.03, 0.03),
    ]
    b.steep_roof(levels, SLATE, 600, 0.05, 0.22, 0.26, 2, patterned, seen=(0, 270))
    for turn in (0, 90, 180, 270):
        with b.on_wall(turn, 1.98):
            b.board([(-1.98, 0.0, s + 0.05), (1.98, 0.0, s + 0.05)], 0.1, BROWN, AHEAD, 0.05)
    tip = s + 5.35
    b.turned(
        (0, 0, tip),
        (0, 0, 99),
        [(0.0, 0.13), (0.3, 0.09), (0.42, 0.2), (0.54, 0.09), (0.8, 0.045), (2.3, 0.02)],
        IRON,
        8,
    )
    for turn in (0, 90):
        with b.moved(turn=turn):
            b.box((-0.42, 0.42), (-0.022, 0.022), (tip + 1.5, tip + 1.56), IRON)
            for u in (-0.42, 0.42):
                b.ball((u, 0.0, tip + 1.53), 0.05, IRON, 6)
    b.ball((0, 0, tip + 1.53), 0.09, IRON, 8)


# The baggage wing


def wing(b: Masonry, rng: random.Random) -> None:
    with b.side(*WING, 0) as half:
        holes = lights(b, rng, (0.45, 2.95), FLOOR + 1.0, 1.15, 2.3, 430)
        banded(b, half, WING_EAVES, holes, 46, WING_TOP, None)
        with b.moved(0.0, -0.06, 0.0):
            b.sliding_door(-2.6, FLOOR, 2.0, 2.7, PLANK_DOOR, OAK, 5)
        b.box((-2.15, 2.15), (-0.09, 0.0), (WING_EAVES + 0.42, WING_EAVES + 1.14), BROWN)
        with b.moved(0.0, -0.07, 0.0):
            b.framed_words("TARNOW", 4.2, 0.72, WING_EAVES + 0.42, BOARD, INK, BROWN)
        b.string_course(
            (-half + 0.3, half - 0.3),
            (WING_EAVES + 0.05, WING_EAVES + 0.22),
            BANDS,
            0.05,
            (),
            (0, 0),
        )
    with b.side(*WING, 180) as half:
        banded(
            b,
            half,
            WING_EAVES,
            lights(b, rng, (-2.1, 2.1), FLOOR + 1.0, 1.15, 2.3, 435),
            47,
            WING_TOP,
            None,
        )
    with b.side(*WING, 270) as half:
        holes = lights(b, rng, (-3.3, 0.0, 3.3), FLOOR + 0.85, 1.1, 2.2, 440)
        banded(b, half, WING_EAVES, holes, 48, courses=COURSES[:2])
    with b.side(*WING, 90) as half:
        banded(b, half, WING_EAVES, [], 49, courses=COURSES[:2])
    middle, half = sum(WING[0]) / 2, 4.7
    pitch = (WING_TOP - WING_EAVES) / half
    over, out = 0.85, 0.8
    reach, (y0, y1) = half + over, (WING[1][0] - out, WING[1][1] + 0.4)
    low, top = WING_EAVES - over * pitch + THICK, WING_TOP + THICK
    hyp, deep = math.hypot(1.0, pitch), y1 - y0
    shape = [(0.0, 0.0), (deep, 0.0), (deep, reach * hyp), (0.0, reach * hyp)]
    with b.on_slope((middle - reach, y1, low), 270, pitch):
        b.slates(shape, SLATE, 71, run=2, rows=patterned)
    with b.on_slope((middle + reach, y0, low), 90, pitch):
        b.slates(
            shape,
            SLATE,
            72,
            run=4,
            gaps=[(-y0, 99.0, 0.0, 0.24 * round(over * hyp / 0.24))],
            rows=patterned,
        )
    b.capping((middle, y0, top + 0.01), (middle, y1, top + 0.01), SLATE.shaded(0.72), 73, 0.12, 0.5)
    for x, way, end in ((middle - reach, -1, y1), (middle + reach, 1, 0.0)):
        line = [(x, end, low - 0.01), (x, y0, low - 0.01)]
        b.board(line if way < 0 else line[::-1], 0.2, BROWN, (way, 0, 0), 0.05)
        b.gutter(
            (x + way * 0.05, y0, low - 0.03),
            (x + way * 0.05, end, low - 0.03),
            (way, 0, 0),
            BROWN.shaded(0.7),
        )
        under = [(x, y0), (x - way * over, y0), (x - way * over, end), (x, end)]
        b.soffit(under, low - 0.14, BROWN.shaded(0.8))
    y = y0 - 0.03
    for way in (-1, 1):
        foot, head = (
            Vector((middle + way * (reach + 0.04), y, low - 0.03)),
            Vector((middle, y, top)),
        )
        line = [foot, head] if way < 0 else [head, foot]
        b.board(line, 0.34, BROWN, AHEAD, 0.07)
        b.board([p + Vector((0, -0.02, 0.03)) for p in line], 0.1, CREAM, AHEAD, 0.05)
    z = top - 1.5
    spread = (top - z) / pitch - 0.2
    b.bar([(middle - spread, y, z), (middle + spread, y, z)], 0.12, 0.16, BROWN.shaded(1.1))
    b.bar(
        [(middle, y, z - 0.4), (middle, y, top - 0.1)], 0.12, 0.16, BROWN.shaded(1.1), up=(1, 0, 0)
    )
    for way in (-1, 1):
        b.bar(
            [(middle, y, z - 0.25), (middle + way * 0.62 * spread, y, z + 0.52)],
            0.1,
            0.12,
            BROWN.shaded(1.1),
            up=(0, -1, 0),
        )
    b.finial((middle, y + 0.04, top), 1.3, BROWN.shaded(0.9), 0.07)
    x, z = WING[0][1] - 0.02, low + over * pitch
    apron = [
        (x - 0.12, 0.0, z + 0.03),
        (x, 0.0, z + 0.12),
        (x, y1, z + 0.12),
        (x - 0.12, y1, z + 0.03),
    ]
    b.face(apron, LEAD, (-1, 0, 1))


def canopy(b: Masonry) -> None:
    out, high, low = 2.3, FLOOR + 4.35, FLOOR + 3.6
    pitch = (high - low) / out
    edge, hyp = -0.35 - out, math.hypot(1.0, pitch)
    for x0, x1, back, seed in ((-5.4, 6.6, 0.0, 91), (6.6, 13.3, -0.35, 92)):
        long = (back - edge) * hyp
        with b.on_slope((x0, edge, low), 0, pitch):
            b.seamed([(0.0, 0.0), (x1 - x0, 0.0), (x1 - x0, long), (0.0, long)], METAL, seed)
        z = low + (back - edge) * pitch
        b.box((x0, min(x1, 12.6)), (back - 0.03, back), (z - 0.03, z + 0.1), LEAD)
    for u0, u1 in pairwise(cuts(-5.4, 13.3, 2.4)):
        b.board([(u0, edge, low + 0.015), (u1, edge, low + 0.015)], 0.22, BROWN, AHEAD, 0.06)
    b.board(
        [(-5.4, edge - 0.012, low - 0.17), (13.3, edge - 0.012, low - 0.17)],
        0.05,
        CREAM,
        AHEAD,
        0.04,
    )
    side = [
        (13.3, edge, low - 0.2),
        (13.3, -0.35, low - 0.2),
        (13.3, -0.35, high),
        (13.3, edge, low),
    ]
    b.face(side, BROWN, (1, 0, 0))
    for x in (-5.1, -2.6, -0.1, 2.4, 4.9, 7.0, 9.6, 12.2):
        wall = 0.35 if x > 6.6 else 0.0
        with b.on_wall(0, wall, x, low + 0.02):
            b.curved_bracket(out - 0.1 + 0.35 - wall, 1.75, BROWN)


# The footbridge


def covered_bridge(b: Masonry, x: float) -> None:
    """A timber footbridge under a roof of slates, boarded to the waist and glazed over it, its steps running down towards the
    station from both ends."""
    y0, y1, deck, half = -17.1, -2.1, 5.5, 1.1
    waist, head = deck + 1.05, deck + 2.15
    for turn, way in ((270, -1), (90, 1)):
        with b.side((x - half, x + half), (y0, y1), turn) as reach:
            open_ = []
            if way < 0:
                open_ = [
                    (-reach + 0.12, -reach + 1.78, deck, head),
                    (reach - 1.78, reach - 0.12, deck, head),
                ]
            for u0, u1 in between(-reach, reach, [h[:2] for h in open_]):
                shape = [(u0, deck - 0.1), (u1, deck - 0.1), (u1, waist), (u0, waist)]
                b.upright_boards(shape, CHOCOLATE, (), 21 + turn, 0.16 if way < 0 else 0.4)
                b.box(
                    (u0, u1),
                    (-0.05, 0.03),
                    (waist - 0.05, waist + 0.07),
                    CREAM,
                    0.012,
                    CREAM.shaded(1.05),
                )
                n = max(1, round((u1 - u0) / 1.22))
                for k in range(n):
                    a, c = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
                    b._pane((a + 0.05, c - 0.05), (waist + 0.07, head), 0.0, None)
                    with b.slight():
                        b.box(
                            ((a + c) / 2 - 0.02, (a + c) / 2 + 0.02),
                            (-0.02, 0.0),
                            (waist, head),
                            CREAM,
                        )
                        b.box((a, c), (-0.02, 0.0), (waist + 0.66, waist + 0.7), CREAM)
                for k in range(n + 1):
                    u = u0 + (u1 - u0) * k / n
                    b.box((u - 0.06, u + 0.06), (-0.04, 0.02), (waist, head), CREAM)
            b.box((-reach, reach), (-0.06, 0.02), (head, head + 0.16), CREAM, 0.012)
            b.box(
                (-reach, reach),
                (-0.08, 0.1),
                (deck - 0.52, deck - 0.08),
                CHOCOLATE.shaded(0.72),
                0.02,
            )
            for a, c, *_ in open_:
                b.face(
                    [(a, 1.9, deck), (c, 1.9, deck), (c, 1.9, head), (a, 1.9, head)],
                    CHOCOLATE.shaded(0.6),
                    AHEAD,
                )
                b.face(
                    [(a, 0.0, deck), (c, 0.0, deck), (c, 1.9, deck), (a, 1.9, deck)],
                    DECK.shaded(0.8),
                    (0, 0, 1),
                )
                for u, look in ((a, 1), (c, -1)):
                    b.box((u - 0.06, u + 0.06), (-0.05, 0.05), (deck, head), CREAM)
                    b.face(
                        [(u, 0.0, deck), (u, 1.9, deck), (u, 1.9, head), (u, 0.0, head)],
                        CHOCOLATE.shaded(0.7),
                        (look, 0, 0),
                    )
    for turn in (0, 180):
        with b.side((x - half, x + half), (y0, y1), turn):
            shape = [(-half, deck - 0.5), (half, deck - 0.5), (half, waist), (-half, waist)]
            b.upright_boards(shape, CHOCOLATE, (), 31 + turn, 0.16)
            b._pane((-half + 0.1, half - 0.1), (waist + 0.07, head), 0.0, None)
            b.box((-half, half), (-0.05, 0.0), (waist - 0.05, waist + 0.07), CREAM)
            for u in (-half + 0.05, 0.0, half - 0.05):
                b.box((u - 0.05, u + 0.05), (-0.04, 0.0), (waist, head), CREAM)
            gable = [
                (-half, head),
                (half, head),
                (half, head + 0.16),
                (0.0, head + 0.16 + 0.55 * half),
                (-half, head + 0.16),
            ]
            b.upright_boards(gable, CREAM, (), 33 + turn, 0.16)
    pitch, over, out = 0.55, 0.34, 0.4
    reach, low, top = (
        half + over,
        head + 0.16 - over * pitch + 0.06,
        head + 0.16 + half * pitch + 0.06,
    )
    long, deep = reach * math.hypot(1.0, pitch), y1 - y0 + 2 * out
    shape = [(0.0, 0.0), (deep, 0.0), (deep, long), (0.0, long)]
    for facing, corner in ((270, (x - reach, y1 + out, low)), (90, (x + reach, y0 - out, low))):
        with b.on_slope(corner, facing, pitch):
            b.slates(shape, SLATE, 140 + facing, run=2 if facing == 270 else 4)
        way = -1 if facing == 270 else 1
        line = [(x + way * reach, y1 + out, low), (x + way * reach, y0 - out, low)]
        b.board(line if way < 0 else line[::-1], 0.14, CREAM, (way, 0, 0), 0.05)
    b.capping((x, y0 - out, top), (x, y1 + out, top), SLATE.shaded(0.72), 143, 0.09, 0.5)
    for y, way in ((y0 - out - 0.02, -1), (y1 + out + 0.02, 1)):
        for side in (-1, 1):
            foot, peak = Vector((x + side * (reach + 0.02), y, low)), Vector((x, y, top + 0.02))
            line = [foot, peak] if side * way > 0 else [peak, foot]
            n = 5
            b.scallops(foot, peak, n, 0.12, 0.1, CREAM, (0, way, 0), 0.05)
        b.finial((x, y, top), 0.7, CREAM, 0.045)
    for y, ground in ((-3.0, FLOOR), (-16.2, FLOOR)):
        legs(b, x, y, ground, deck - 0.5)
        flight(b, x - half, y, ground, deck)


def legs(b: Masonry, x: float, y: float, ground: float, top: float) -> None:
    """The trestle under one end of the bridge."""
    dark = CHOCOLATE.shaded(0.8)
    spots = [(x - 0.95, y - 0.72), (x + 0.95, y - 0.72), (x + 0.95, y + 0.72), (x - 0.95, y + 0.72)]
    for u, v in spots:
        b.box(
            (u - 0.11, u + 0.11), (v - 0.11, v + 0.11), (ground, top), dark, 0.02, dark.shaded(1.3)
        )
        b.box((u - 0.2, u + 0.2), (v - 0.2, v + 0.2), (ground - 0.05, ground + 0.16), BASE, 0.03)
    for (u0, v0), (u1, v1) in zip(spots, spots[1:] + spots[:1], strict=True):
        way = (0, 1, 0) if abs(u1 - u0) > 0.1 else (1, 0, 0)
        for a, c in ((ground + 0.4, top - 0.35), (top - 0.35, ground + 0.4)):
            b.bar(
                [(u0, v0, a), (u1, v1, c)],
                0.09,
                0.13,
                dark.shaded(1.1),
                up=(0, 0, 1)
                if abs(a - c) < 0.1
                else Vector(way).cross(Vector((u1 - u0, v1 - v0, c - a))),
            )
        b.bar([(u0, v0, top - 0.1), (u1, v1, top - 0.1)], 0.12, 0.2, dark)


def flight(b: Masonry, x: float, y: float, ground: float, deck: float) -> None:
    """Steps from the bridge down along the platform towards -x, between boarded sides."""
    n = round((deck - ground) / 0.2)
    tall, tread, wide = (deck - ground) / n, 0.3, 0.8
    rng = random.Random(round(y * 7))
    for k in range(n - 1):
        u, z = x - k * tread, deck - (k + 1) * tall
        wood = DECK.varied(rng, 0.1)
        b.box((u - tread - 0.03, u + 0.02), (y - wide, y + wide), (z - 0.05, z), wood)
        with b.slight():
            b.face(
                [
                    (u - tread, y - wide, z - tall),
                    (u - tread, y + wide, z - tall),
                    (u - tread, y + wide, z - 0.05),
                    (u - tread, y - wide, z - 0.05),
                ],
                wood.shaded(0.62),
                (-1, 0, 0),
            )
        with b.fine():
            b.box(
                (u - tread - 0.036, u - tread),
                (y - wide, y + wide),
                (z - 0.05, z + 0.003),
                wood.shaded(1.3),
            )
    run = (n - 1) * tread
    slope = tall / tread
    for side in (-1, 1):
        at = y + side * (wide + 0.04)

        def climb(p: Vector, at: float = at) -> Vector:
            return Vector((x - run + p.x, at + p.y, ground + 0.1 + slope * p.x + p.z))

        with b.bent(climb), b.moved(run / 2, -0.035, 0.0):
            shape = [(-run / 2, -0.2), (run / 2, -0.2), (run / 2, 0.98), (-run / 2, 0.98)]
            b.upright_boards(shape, CHOCOLATE, (), 51 + side, 0.16)
        with b.bent(climb):
            back = [(0.0, 0.035, -0.2), (run, 0.035, -0.2), (run, 0.035, 0.98), (0.0, 0.035, 0.98)]
            b.face(back, CHOCOLATE, (0, 1, 0))
            b.box((-0.05, run), (-0.07, 0.07), (0.98, 1.07), CREAM, 0.015)
            b.box((-0.02, run), (-0.055, 0.055), (-0.26, -0.12), CHOCOLATE.shaded(0.72))
        b.box(
            (x - run - 0.12, x - run + 0.06),
            (at - 0.09, at + 0.09),
            (ground, ground + 1.3),
            CREAM,
            0.02,
        )
        b.ball((x - run - 0.03, at, ground + 1.37), 0.1, CREAM, 8)
    for share in (0.42, 0.8):
        u, z = x - run * share, deck - (deck - ground) * share
        for v in (y - wide - 0.02, y + wide + 0.02):
            if z - ground > 0.8:
                b.box(
                    (u - 0.08, u + 0.08),
                    (v - 0.07, v + 0.07),
                    (ground, z - 0.15),
                    CHOCOLATE.shaded(0.8),
                )


# What stands about


def platform_life(b: Masonry, rng: random.Random) -> None:
    z = FLOOR
    for x in (-28.4, -14.9, 14.3):
        with b.moved(x, -5.2, z):
            b.lantern(3.6, LAMP_IRON)
    for x in (-20.0, 0.0, 14.0):
        with b.moved(x, -16.9, z):
            b.lantern(3.6, LAMP_IRON)
    for x, y, turn in (
        (-3.9, -0.75, 0),
        (0.95, -0.75, 0),
        (9.6, -1.15, 0),
        (-10.0, -16.75, 180),
        (6.0, -16.75, 180),
    ):
        with b.moved(x, y, z, turn):
            b.seat(2.1, BROWN.shaded(0.8), rng)
    leather = [
        Paint(rgb, "matte") for rgb in ((150, 72, 30), (182, 132, 72), (128, 26, 30), (44, 60, 104))
    ]
    loads = [
        (-0.78, 0.08, 4, leather[2], (1.0, 0.56, 0.5)),
        (0.35, -0.12, -6, leather[3], (1.02, 0.6, 0.56)),
        (-0.1, 0.1, 10, leather[1], (0.78, 0.5, 0.46)),
        (-0.7, 0.1, 13, leather[0], (0.8, 0.46, 0.4)),
    ]
    with b.moved(-18.0, -3.6, z, -4):
        b.trolley(rng, Paint((44, 82, 70), "matte"), loads)
    for x, y, turn, size in (
        (-13.3, -3.1, 4, (1.15, 0.9, 0.8)),
        (-12.0, -3.4, -8, (0.95, 0.8, 0.7)),
        (-13.2, -3.1, -12, (0.8, 0.66, 0.6)),
    ):
        with b.moved(x, y, z + (0.8 if size[0] == 0.8 else 0.0), turn):
            b.crate(size, rng)
    with b.moved(-11.0, -2.7, z):
        b.barrel(rng)
    with b.about(-0.4, -4.5, z, -80):
        b.stationmaster()
    straw = Paint((226, 190, 112), "matte")
    rose = Look(Paint((176, 36, 62), "matte"), "bonnet", Paint((112, 70, 44), "matte"), lady=True)
    with b.about(3.6, -4.3, z, -40):
        b.gentleman(rose)
    brown = Look(Paint((104, 74, 46), "matte"), "top", legs=Paint((90, 70, 50), "matte"))
    with b.about(4.6, -4.0, z, -130):
        b.gentleman(brown)
    with b.moved(5.8, -4.2, z, -6):
        b.trunk((1.15, 0.6, 0.6), leather[3])
    green = Look(Paint((44, 124, 86), "matte"), "straw", straw, lady=True)
    with b.about(-7.6, -4.2, z, -100):
        b.gentleman(green)
    sand = Look(Paint((214, 184, 124), "matte"), "bonnet", straw, lady=True)
    with b.about(10.6, -4.4, z, -120):
        b.lady_with_parasol(sand, Paint((74, 160, 128), "matte"), Paint((214, 232, 214), "matte"))
    with b.about(11.7, -4.1, z, -110):
        b.gentleman(Look(Paint((44, 44, 52), "matte"), "top"), leather[0])
    with b.about(-3.0, -15.6, z, 70):
        b.gentleman(Look(Paint((60, 74, 110), "matte"), "straw", straw), leather[1])
    for x, y, words in ((-23.6, -0.75, 3.8), (-14.6, -16.55, 3.4)):
        with b.moved(x, y, z):
            b.name_board("TARNOW", words, BOARD, INK, BROWN, 0.58, 1.6)
    for x, y, flower in ((-15.6, -1.9, GERANIUM), (-6.3, -2.0, MARIGOLD), (13.3, -1.0, PINK)):
        with b.moved(x, y, z):
            b.planter(flower, rng)


def yard(b: Masonry, rng: random.Random) -> None:
    def inside(x: float, y: float) -> float:
        west = (1.0 - math.hypot((x + 20.5) / 6.5, (y - 4.4) / 5.6)) * 6.0
        east = (1.0 - math.hypot((x - 14.0) / 4.5, (y - 3.0) / 5.0)) * 4.0
        return min(max(west, east), y - 0.1)

    ruts = [([(-29.0, 9.5 + s), (-22.0, 6.0 + s), (-15.0, 4.8 + s)], 0.34) for s in (-0.7, 0.7)]
    b.yard(inside, (-28.0, 19.0), (0.0, 11.0), 27, step=0.62, worn=ruts)
    for y0, y1, flower in ((0.7, 3.0, PINK), (6.6, 9.0, MARIGOLD)):
        with b.moved(-16.4, 0.0, 0.0):
            b.bed((-0.6, 0.6), (y0, y1), flower, 31)
    with b.moved(19.8, 8.4):
        b.broadleaf(8.0, 6.0, 8, LEAVES, BARK, 0.35)
    for a, c in ((-30.6, -26.6), (-24.6, -15.2)):
        b.pickets((a, 0.12), (c, 0.12), FLOOR - 0.35, 5, 1.25, CREAM)
    with b.moved(-21.4, 4.6, 0.0, 187):
        growler(
            b,
            Paint((36, 78, 62), "matte"),
            Paint((108, 62, 32), "matte"),
            Paint((40, 30, 26), "matte"),
            Paint((168, 44, 28), "matte"),
            Paint((140, 34, 28), "matte"),
        )
    grass = [(rng.uniform(-30, 30), EDGE - rng.uniform(0.0, 0.2)) for _ in range(60)]
    grass += [(rng.uniform(-27, 27), -17.3 - rng.uniform(0.02, 0.25)) for _ in range(60)]
    b.tufts(grass, 13)
