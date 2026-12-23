"""The trial's first station, after the depot at Wauseon, Ohio: cream weatherboards over a green wainscot, a long shingled roof
on wooden brackets, a bay for the agent to watch the line from, a lower freight end and a platform of planks."""

import math
import random
from itertools import pairwise

from building_kit import GERANIUM, MARIGOLD, WHITE, Paint, cuts
from mathutils import Vector, noise
from station_kit import Station, between, off_line
from train_people import Look

PLATFORM_H = 0.9
EDGE_Y = -6.0

CREAM_BOARDS = Paint((252, 220, 132), "matte")
GREEN = Paint((46, 88, 56), "matte")
WAINSCOT = Paint((50, 84, 60), "matte")
DOOR = Paint((40, 74, 52), "matte")
DEPOT_SHINGLES = Paint((92, 74, 60), "matte")
FREIGHT_BOARDS = Paint((244, 218, 150), "matte")
FOOT = Paint((168, 154, 124), "matte")
BOARD = Paint((255, 248, 226), "matte")
INK = Paint((30, 28, 30), "matte")
OLD_BRICK = Paint((150, 66, 42), "brick")
FLASHING = Paint((74, 64, 58), "matte")
LEAVES = Paint((74, 122, 34), "matte")
BARK = Paint((112, 82, 56), "matte")


def timber_depot(quick):
    b = Station()
    rng = random.Random(1851)
    b.wooden_platform((-20.0, 17.5), (EDGE_Y, -1.5), PLATFORM_H, 11)
    with b.moved(-1.4, 1.7):
        depot_house(b, rng)
    with b.moved(9.3, 1.3):
        freight_end(b, rng)
    depot_platform_life(b, rng)
    depot_yard(b, rng)
    if not quick:
        b.drop_hidden()
    b.save("station_l1")


def depot_house(b, rng):
    """The long part, 15.6 by 6.4 m, about its own middle, its front to the track."""
    floor, eaves, top = PLATFORM_H, PLATFORM_H + 3.95, PLATFORM_H + 5.85
    foot, belt, half, deep = floor + 0.2, floor + 1.12, 7.8, 3.2
    sash, tall = floor + 1.32, 1.75
    walls = (
        (0, deep, half, (-6.2, -4.3, 3.8, 5.8), -2.2),
        (90, half, deep, (-1.3, 1.3), None),
        (180, deep, half, (-5.4, -2.8, 2.8, 5.4), 0.0),
        (270, half, deep, (-1.3, 1.3), None),
    )
    for turn, out, reach, windows, door in walls:
        with b.on_wall(turn, out):
            holes = [b.sash_window(x, sash, 0.95, tall, rng) for x in windows]
            if door is not None:
                holes.append(b.depot_door(door, floor, 1.12, 2.75, 0.5, DOOR))
            b.plinth(2 * reach, foot, FOOT, 31 + turn, proud=0.05)
            oblong = [(-reach, foot), (reach, foot), (reach, belt), (-reach, belt)]
            b.upright_boards(oblong, WAINSCOT, holes, 41 + turn)
            boards = [(-reach, belt), (reach, belt), (reach, eaves), (-reach, eaves)]
            if turn % 180:
                boards.insert(3, (0.0, top))
            b.weatherboards(boards, CREAM_BOARDS, holes, 51 + turn)
            for u0, u1 in between(-reach, reach, [h[:2] for h in holes if h[2] <= belt]):
                b.trim((u0, u1), (belt, belt + 0.12), GREEN, 0.085)
            b.trim((-reach, reach), (eaves - 0.3, eaves), WHITE, 0.055)
            for u0, u1 in ((-reach - 0.05, 0.2 - reach), (reach - 0.2, reach + 0.05)):
                b.trim((u0, u1), (belt + 0.12, eaves), WHITE, 0.05)
                b.trim((u0, u1), (foot, belt), GREEN, 0.05)
    pitch = (top - eaves) / deep
    at, wide = 0.4, 1.55
    notch = (at - wide - 0.02, at + wide + 0.02, 5)
    ends = (-half - 0.95, half + 0.95)
    depot_roof(b, ends, deep, 1.1, eaves, pitch, DEPOT_SHINGLES, 61, notch=notch)
    bay(b, rng, at, wide, deep, floor, belt, sash, tall)
    bay_gable(
        b, at, wide, deep + 0.95, floor + 3.92, lambda y: eaves + 0.1 + (y + deep) * pitch, pitch
    )
    for turn, spots in (
        (0, (-7.55, -5.25, -3.2, 2.6, 4.8, 7.55)),
        (180, (-7.5, -4.1, 1.4, 4.1, 7.5)),
    ):
        for x in spots:
            with b.on_wall(turn, deep, x, eaves - 0.92 * pitch):
                b.stick_bracket(0.92, 1.0, GREEN)
    for turn in (90, 270):
        for y, z, drop in (
            (-3.0, eaves - 0.12, 1.0),
            (0.0, top - 0.3, 0.86),
            (3.0, eaves - 0.12, 1.0),
        ):
            with b.on_wall(turn, half, y, z):
                b.stick_bracket(0.88, drop, GREEN)
    with b.on_wall(270, half + 0.93):
        gable_name(b, "PODGORZE", eaves + 0.1, top - 0.14, 2.68)
    stack = top + 1.6
    b.chimney((-3.25, -2.35), (-0.45, 0.45), (top - 0.7, stack), OLD_BRICK, FOOT)
    b.pot((-2.8, 0.0), stack + 0.12, 0.14, 0.5)


def gable_name(b, words, z, ridge, tie):
    """The station's name out in the light, on a tie between the two boards of a gable's verge that reaches `tie` to each side,
    a post over it up to the `ridge`."""
    half, deep = 1.6, 0.6
    b.box((-tie, tie), (0.0, 0.11), (z - 0.13, z), GREEN, 0.012, GREEN.shaded(1.25))
    b.box((-0.06, 0.06), (0.0, 0.11), (z + deep, ridge), GREEN, 0.012, GREEN.shaded(1.25))
    b.box((-half, half), (-0.029, 0.03), (z, z + deep), GREEN.shaded(0.9))
    b.framed_words(words, 2 * half, deep, z, BOARD, INK, GREEN)


def bay(b, rng, at, half, wall, floor, belt, sash, tall):
    """The agent's bay, windows on its three sides and the station's name over them, rising through the eaves into a gable."""
    out, under = 0.95, floor + 3.92
    front, side = wall + out, at + half
    pitch = 0.62
    with b.on_wall(0, front, at):
        holes = [
            b.sash_window(x, sash, 0.74, tall, rng, casing=0.13, apron=False)
            for x in (-1.0, 0.0, 1.0)
        ]
        peak = [(half, under), (0.0, under + pitch * half), (-half, under)]
        bay_wall(b, [(-half, belt), (half, belt), *peak], floor, holes, 81)
        for u0, u1 in ((-half - 0.03, 0.18 - half), (half - 0.18, half + 0.03)):
            b.trim((u0, u1), (floor, under), WHITE, 0.03)
    for turn, off, x0 in ((90, side, -front), (270, half - at, wall)):
        with b.on_wall(turn, off):
            middle = x0 + out / 2
            holes = [
                b.sash_window(middle, sash, 0.56, tall, rng, bars=(0, 0), casing=0.1, apron=False)
            ]
            sides = [(x0, belt), (x0 + out, belt), (x0 + out, under), (x0, under)]
            bay_wall(b, sides, floor, holes, 85 + turn)


def bay_gable(b, at, half, front, eaves, roof, slope):
    """The roof of the small gable over the bay, running back into the long one, whose top lies at `roof(y)` and climbs by
    `slope` for each metre in."""
    pitch, over, out, thick = 0.62, 0.3, 0.34, 0.08
    reach, y0 = half + over, -front - out
    low, top = eaves - over * pitch + thick, eaves + half * pitch + thick

    def meets(z):
        return (z - roof(0.0)) / slope

    back, near = meets(top) + 0.06, meets(low) + 0.06
    long = reach * math.hypot(1.0, pitch)
    with b.bent(settled(61)):
        with b.on_slope((at - reach, back, low), 270, pitch):
            b.shingles(
                [(back - near, 0.0), (back - y0, 0.0), (back - y0, long), (0.0, long)],
                DEPOT_SHINGLES,
                63,
            )
        with b.on_slope((at + reach, y0, low), 90, pitch):
            b.shingles(
                [(0.0, 0.0), (near - y0, 0.0), (back - y0, long), (0.0, long)], DEPOT_SHINGLES, 64
            )
        b.saddle(
            (at, y0 - 0.03, top + 0.02),
            (at, back, top + 0.02),
            DEPOT_SHINGLES.shaded(0.82),
            pitch,
            65,
        )
        for way in (-1, 1):
            foot, head = Vector((at + way * reach, meets(low), low)), Vector((at, meets(top), top))
            lift, outer, inner = (
                Vector((0, 0, 0.055)),
                Vector((way * 0.12, 0, 0)),
                Vector((0, -0.12, 0)),
            )
            for c, d in pairwise(cuts(0.0, 1.0, 0.2)):
                u, v = foot.lerp(head, c) + lift, foot.lerp(head, d) + lift
                b.face([u, u + outer, v + outer, v], FLASHING, (0, 0, 1))
                b.face([u, u + inner, v + inner, v], FLASHING, (0, 0, 1))
            verge = [(at + way * reach, y0, low - 0.01), (at + way * reach, near, low - 0.01)]
            b.board(verge, 0.13, GREEN, (way, 0, 0), 0.035)
        rake = [(at - reach, y0, low - 0.01), (at, y0, top - 0.01), (at + reach, y0, low - 0.01)]
        b.board(rake, 0.2, GREEN, (0, -1, 0), 0.045)
    with b.on_wall(0, front + out + 0.08, at):
        b.box((-1.66, 1.66), (-0.029, 0.03), (eaves - 0.46, eaves + 0.1), GREEN.shaded(0.9))
        b.framed_words("PODGORZE", 3.32, 0.56, eaves - 0.46, BOARD, INK, GREEN)
        for x in (-1.3, 1.3):
            b.box((x - 0.05, x + 0.05), (0.03, out + 0.08), (eaves - 0.34, eaves - 0.24), GREEN)


def bay_wall(b, boards, floor, holes, seed):
    """A side of the bay: weatherboards to an outline that starts with its foot, over a green wainscot down to the platform."""
    (x0, belt), (x1, _) = boards[:2]
    b.upright_boards([(x0, floor), (x1, floor), (x1, belt), (x0, belt)], WAINSCOT, holes, seed)
    b.weatherboards(boards, CREAM_BOARDS, holes, seed + 1)
    b.trim((x0, x1), (belt, belt + 0.1), GREEN, 0.07)


def settled(seed):
    """An old roof's lines: a few centimetres out of true from place to place."""

    def by(p):
        return p + Vector((0, 0, 0.028 * noise.noise(Vector((p.x * 0.4, p.y * 0.4, seed)))))

    return by


def depot_roof(b, x, half, over, eaves, pitch, shingle, seed, ends=(True, True), notch=None):
    """A shingled roof with its ridge along x over walls `half` to each side, out by `over` at its eaves, with green boards
    along its eaves and verges. A `notch` (x, x, courses) leaves room in its front eaves for a gable."""
    thick = 0.1
    (x0, x1), reach = x, half + over
    low, top = eaves - over * pitch + thick, eaves + half * pitch + thick
    long = reach * math.hypot(1.0, pitch) + 0.05
    with b.bent(settled(seed)):
        for facing, corner in ((0, (x0, -reach, low)), (180, (x1, reach, low))):
            gap = (notch[0] - x0, notch[1] - x0, notch[2]) if notch and facing == 0 else None
            with b.on_slope(corner, facing, pitch):
                area = [(-0.05, 0.0), (x1 - x0 + 0.05, 0.0), (x1 - x0 + 0.05, long), (-0.05, long)]
                b.shingles(area, shingle, seed + facing, notch=gap)
            way = -1 if facing == 0 else 1
            for u0, u1 in between(x0, x1, [notch[:2]] if gap else []):
                eave = [(u, way * reach, low - 0.01) for u in cuts(u0, u1, 2.5)]
                b.board(eave, 0.15, GREEN, (0, way, 0), 0.04)
        for end, way, shown in ((x0, -1, ends[0]), (x1, 1, ends[1])):
            if shown:
                rake = [(end, -reach, low - 0.01), (end, 0.0, top - 0.01), (end, reach, low - 0.01)]
                b.board(rake, 0.27, GREEN, (way, 0, 0), 0.05)
        b.saddle(
            (x0 - 0.05, 0, top + 0.02),
            (x1 + 0.05, 0, top + 0.02),
            shingle.shaded(0.82),
            pitch,
            seed,
        )


def freight_end(b, rng):
    """The lower freight room at the depot's far end, 5.8 by 5.6 m, its sliding doors to the track and to the yard."""
    floor, eaves, top = PLATFORM_H, PLATFORM_H + 3.15, PLATFORM_H + 4.65
    foot, half, deep = floor + 0.2, 2.9, 2.8
    pitch = (top - eaves) / deep
    for turn, out, reach, door in (
        (0, deep, half, -0.2),
        (90, half, deep, None),
        (180, deep, half, 0.0),
    ):
        with b.on_wall(turn, out):
            holes = []
            if door is None:
                holes = [
                    b.sash_window(
                        0.0, floor + 1.5, 0.9, 0.95, rng, bars=(1, 0), casing=0.12, blind=None
                    )
                ]
            b.plinth(2 * reach, foot, FOOT, 131 + turn, proud=0.05)
            shape = [(-reach, foot), (reach, foot), (reach, eaves), (-reach, eaves)]
            if turn == 90:
                shape.insert(3, (0.0, top))
            b.upright_boards(
                shape, FREIGHT_BOARDS, holes, 141 + turn, 0.29, 0.05, FREIGHT_BOARDS.shaded(1.04)
            )
            for u0, u1 in ((-reach - 0.05, 0.17 - reach), (reach - 0.17, reach + 0.05)):
                b.trim((u0, u1), (foot, eaves), WHITE, 0.05)
            b.trim((-reach, reach), (foot, foot + 0.14), GREEN, 0.045)
            if door is not None:
                b.trim((-reach, reach), (eaves - 0.2, eaves), WHITE, 0.055)
                b.sliding_door(door, floor + 0.04, 2.2, 2.45, WAINSCOT, WHITE, 151 + turn)
                for x in (-2.3, 2.3):
                    with b.moved(x, 0, eaves - 0.7 * pitch):
                        b.stick_bracket(0.68, 0.8, GREEN, 0.11)
    depot_roof(
        b,
        (-half, half + 0.6),
        deep,
        0.8,
        eaves,
        pitch,
        DEPOT_SHINGLES.shaded(0.96),
        161,
        (False, True),
    )


def depot_platform_life(b, rng):
    """What stands about on the depot's platform, and who."""
    z = PLATFORM_H
    with b.moved(-7.0, -2.0, z):
        b.seat(2.2, Paint((74, 112, 70), "matte"), rng)
    with b.moved(-13.4, -2.9, z, -45):
        b.name_board("PODGORZE", 3.4, BOARD, INK, GREEN)
    for x in (-17.3, 14.9):
        with b.moved(x, -5.3, z):
            b.lantern(3.1, GREEN)
    leather = [
        Paint(rgb, "matte") for rgb in ((122, 58, 24), (156, 108, 58), (104, 30, 26), (44, 56, 76))
    ]
    loads = [
        (-0.78, 0.08, 4, leather[0], (1.0, 0.56, 0.5)),
        (0.35, -0.12, -6, leather[2], (1.02, 0.6, 0.56)),
        (-0.76, 0.1, 13, leather[1], (0.8, 0.46, 0.4)),
        (0.98, 0.2, 80, leather[3], (0.86, 0.46, 0.42)),
    ]
    with b.moved(10.6, -3.7, z, -8):
        b.trolley(rng, GREEN, loads)
    for x, y in ((4.6, -2.3), (5.35, -2.12), (5.02, -2.85)):
        with b.moved(x, y, z, rng.uniform(0, 90)):
            b.churn()
    with b.moved(13.4, -2.6, z, -12):
        b.crate((1.0, 1.0, 0.95), rng)
    with b.moved(13.5, -2.65, z + 0.95, 6):
        b.crate((0.78, 0.72, 0.6), rng)
    with b.moved(14.6, -2.4, z):
        b.barrel(rng)
    for x, y, flower in ((-3.0, -1.95, GERANIUM), (7.0, -1.95, MARIGOLD)):
        with b.moved(x, y, z):
            b.planter(flower, rng)
    with b.moved(-8.6, -4.4, z, -10):
        b.trunk((1.0, 0.55, 0.5), leather[0])
    with b.about(2.2, -4.5, z, -60):
        b.stationmaster()
    with b.about(-9.6, -4.15, z, -75):
        dress = Paint((172, 34, 40), "matte")
        look = Look(dress, "bonnet", Paint((238, 214, 160), "matte"), lady=True)
        b.lady_with_parasol(look, Paint((255, 238, 190), "matte"), Paint((236, 206, 146), "matte"))
    with b.about(-10.9, -3.85, z, -40):
        b.gentleman(Look(Paint((46, 54, 82), "matte"), "top"), leather[0])


def depot_yard(b, rng):
    """The gravelled yard behind the depot, where its goods come and go by road, and what grows round it."""
    road = [(-21.0, 9.4), (-10.0, 9.2), (2.0, 9.0), (10.0, 10.6), (18.5, 15.0)]

    def inside(x, y):
        spot = Vector((x, y))
        along = min(off_line(spot, Vector(p), Vector(q)) for p, q in pairwise(road))
        by_road = 2.1 - along - 0.5 * max(0.0, abs(x) - 10.0)
        by_ruts = 0.62 - abs(along - 0.85) - 0.16 * max(0.0, abs(x) - 13.5)
        by_house = (1.0 - math.hypot((x + 1.0) / 13.6, (y - 4.6) / 7.6)) * 7.6
        return min(max(by_road, by_ruts, by_house), y + 1.9)

    ruts = [([(x, y + off) for x, y in road], 0.32) for off in (-0.85, 0.85)]
    b.yard(inside, (-20.0, 17.5), (-1.7, 15.2), 7, worn=ruts)
    b.pickets((-19.2, -1.25), (-9.7, -1.25), 0.0, 9)
    with b.moved(-1.4, 4.9, 0.0, 180):
        b.steps(0.0, 1.5, PLATFORM_H - 0.02, 1.1, rng, 4, Paint((150, 112, 66), "matte"))
    with b.moved(0.6, 9.0, 0.0, 172):
        b.dray(Paint((122, 60, 26), "matte"), Paint((46, 30, 24), "matte"), rng)
    with b.moved(13.6, 8.0):
        b.telegraph_pole(8.2)
    for x, y, size, seed in ((-10.9, 0.0, 1.15, 3), (-11.9, 3.3, 0.95, 4), (14.1, -0.3, 1.0, 5)):
        with b.moved(x, y):
            b.bush(size, seed)
    with b.moved(16.4, 3.9):
        b.broadleaf(9.0, 6.6, 6, LEAVES, BARK)
    grass = [(rng.uniform(-19.5, -9.8), rng.uniform(-1.2, -0.8)) for _ in range(40)]
    grass += [(-9.3 + rng.uniform(-0.25, -0.02), rng.uniform(-1.4, 4.9)) for _ in range(20)]
    grass += [(rng.uniform(-19.8, 17.2), EDGE_Y - rng.uniform(0.0, 0.25)) for _ in range(70)]
    b.tufts(grass, 13)
