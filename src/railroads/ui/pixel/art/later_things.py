"""What gardens, parks and squares have had since the 1900s as lit models in metres
(railroads.ui.pixel.art.lit_scene): greenhouses, garages, swings and slides, goals, paddling pools,
sun loungers and trampolines; clocks, telephone boxes, bus shelters, bicycles in their racks and
fountains playing out of the paving.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
import random

from railroads.ui.pixel.art.figures import Man, bent
from railroads.ui.pixel.art.garden_beds import SOIL
from railroads.ui.pixel.art.garden_things import CLOTHES
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import egg, lettered, limb, loft, oval, ring, sheet, tyred

WHITE = Paint((238, 236, 228))
STEEL = Paint((172, 178, 184))
DARK = Paint((52, 54, 58))
GREEN = Paint((58, 92, 74))
OAK = Paint((150, 118, 82), Stuff.TIMBER)
BRICK = Paint((174, 94, 70), Stuff.BRICK)
CONCRETE = Paint((186, 184, 176))
BRIGHT: tuple[RGB, ...] = ((212, 62, 54), (54, 112, 176), (240, 196, 62), (82, 152, 88))


# At home.


def greenhouse(s: Scene, look: int = 0) -> None:
    """A greenhouse on a brick foot, tomatoes behind its glass."""
    a, b, foot, eaves, top = 1.25, 2.0 + 0.7 * (look % 2), 0.5, 1.65, 2.45
    glass = Paint((214, 230, 228), Stuff.GLAZED, 0.55, 0.7)
    s.box((-a, a), (-b, b), (0, foot), BRICK, SOIL)
    rng = random.Random(700 + look)
    for k in range(round(b * 5)):
        v = -b + 0.3 + 0.4 * k
        if v < b - 0.2:
            leaf = Paint((92, 138, 72)).toned(rng.uniform(0.85, 1.15))
            egg(s, (rng.uniform(-0.6, 0.6), v, 1.0), (0.3, 0.26, 0.5), leaf, 7, 5)
    s.box((-a, a), (-b, b), (foot, eaves), glass)
    with s.placed(turn=90):
        s.gable((-b, b), (-a, a), (eaves, top), glass, glass, 0.06, 0.05, 0.04)
    s.box((a, a + 0.05), (-0.42, 0.42), (0.05, 1.7), WHITE)
    s.box((a + 0.05, a + 0.06), (-0.34, 0.34), (0.35, 1.6), Paint((150, 176, 172)))
    for v in (-b, 0.0, b):
        s.bar((-a, v, eaves), (0, v, top), 0.05, WHITE)
        s.bar((a, v, eaves), (0, v, top), 0.05, WHITE)
    s.bar((0, -b, top), (0, b, top), 0.06, WHITE)


def garage(s: Scene, look: int = 0) -> None:
    """A garage for one car: brick under tiles, boarded, or of concrete panels with a flat roof."""
    a, b, eaves = 2.7, 1.6, 2.25
    wall, roof = (
        (BRICK, Paint((168, 92, 66), Stuff.TILES)),
        (Paint((96, 116, 100), Stuff.BOARDS, 0.17), Paint((112, 106, 100), Stuff.SHINGLES)),
        (CONCRETE, Paint((120, 120, 118))),
    )[look % 3]
    s.box((-a, a), (-b, b), (0, eaves), wall)
    if look % 3 == 2:
        s.box((-a - 0.12, a + 0.12), (-b - 0.12, b + 0.12), (eaves, eaves + 0.16), roof)
        for k in range(1, 5):
            for side in (-1, 1):
                u = -a + 2 * a * k / 5
                s.box(
                    (u - 0.03, u + 0.03),
                    (side * b - 0.02, side * b + 0.02),
                    (0, eaves),
                    wall.toned(0.8),
                )
    else:
        s.gable((-a, a), (-b, b), (eaves, eaves + 1.1), roof, wall, 0.2, 0.16, 0.08)
    door = Paint(((74, 104, 92), (230, 226, 214), (72, 98, 140))[look % 3])
    s.box((a, a + 0.04), (-1.2, 1.2), (0, 2.02), door)
    for z in (0.4, 0.8, 1.2, 1.6):
        s.box((a + 0.04, a + 0.055), (-1.2, 1.2), (z, z + 0.04), door.toned(0.75))
    s.box((-0.6, 0.4), (b, b + 0.03), (1.05, 1.75), WHITE)
    s.box((-0.52, 0.32), (b + 0.03, b + 0.04), (1.12, 1.68), Paint((96, 116, 126)))


def panel_garage(s: Scene, look: int = 0) -> None:
    """A garage put together from concrete panels."""
    garage(s, 2)


def loungers(s: Scene, look: int = 0) -> None:
    """Two sun loungers and a low table under a parasol."""
    one: RGB = BRIGHT[look % 4]
    for v in (-0.75, 0.75):
        for u in (-0.75, 0.6):
            for y in (v - 0.24, v + 0.24):
                s.bar((u, y, 0), (u, y, 0.32), 0.04, WHITE)
        for k in range(6):
            stripe = Paint(one if k % 2 else (240, 236, 226))
            y0, y1 = v - 0.3 + 0.1 * k, v - 0.2 + 0.1 * k
            s.face(
                [(-0.45, y0, 0.36), (0.95, y0, 0.36), (0.95, y1, 0.36), (-0.45, y1, 0.36)],
                stripe,
                (0, 0, 1),
            )
            back = [(-0.45, y0, 0.36), (-0.45, y1, 0.36), (-0.95, y1, 0.82), (-0.95, y0, 0.82)]
            sheet(s, back, stripe)
    s.lathe([(0, 0.05), (0.38, 0.04)], WHITE, sides=6)
    s.lathe([(0.38, 0.28), (0.42, 0.28)], WHITE, WHITE, sides=12)
    s.bar((-0.45, 0, 0), (-0.45, 0, 2.3), 0.04, WHITE)
    _shade(s, (-0.45, 0.0), 1.95, 2.35, 1.15, one)


def _shade(
    s: Scene, at: tuple[float, float], rim: float, top: float, reach: float, one: RGB
) -> None:
    cu, cv = at
    for k in range(8):
        a, b = math.tau * k / 8, math.tau * (k + 1) / 8
        paint = Paint(one if k % 2 else (242, 238, 228))
        corners = [
            (cu, cv, top),
            (cu + reach * math.cos(a), cv + reach * math.sin(a), rim),
            (cu + reach * math.cos(b), cv + reach * math.sin(b), rim),
        ]
        sheet(s, corners, paint)


def garden_set(s: Scene, look: int = 0) -> None:
    """A garden table under its parasol with four chairs."""
    seat = Paint(((236, 234, 226), (92, 122, 98), (150, 118, 82))[look % 3])
    s.lathe([(0, 0.24), (0.04, 0.05), (0.7, 0.05)], seat, sides=8)
    s.lathe([(0.7, 0.55), (0.75, 0.55)], seat, seat.toned(1.05), sides=14)
    for k in range(4):
        with s.placed(
            0.95 * math.cos(k * math.pi / 2 + 0.5),
            0.95 * math.sin(k * math.pi / 2 + 0.5),
            0,
            math.degrees(k * math.pi / 2 + 0.5) + 180,
        ):
            s.box((-0.22, 0.22), (-0.22, 0.22), (0.4, 0.45), seat)
            s.box((-0.25, -0.2), (-0.22, 0.22), (0.45, 0.9), seat)
            for u, v in itertools.product((-0.2, 0.2), (-0.2, 0.2)):
                s.bar((u, v, 0), (u, v, 0.4), 0.035, seat.toned(0.85))
    s.bar((0, 0, 0.75), (0, 0, 2.35), 0.04, seat)
    _shade(s, (0, 0), 2.0, 2.4, 1.35, BRIGHT[(look + 1) % 4])


def paddling_pool(s: Scene, look: int = 0) -> None:
    """An inflated paddling pool, a ball and a bucket in it."""
    one, two = Paint(BRIGHT[look % 4]), Paint(BRIGHT[(look + 2) % 4])
    for k, (z, paint) in enumerate(((0.11, one), (0.3, Paint((244, 242, 236))))):
        rim = [
            (1.35 * math.cos(math.tau * n / 24), 1.35 * math.sin(math.tau * n / 24), z)
            for n in range(25)
        ]
        limb(s, rim, [0.12 - 0.005 * k] * 25, paint, 7)
    with s.shadeless():
        s.face(
            ring((0, 0, 0.24), (1.26, 1.26), 24), Paint((122, 184, 206), Stuff.POOL, 0.6), (0, 0, 1)
        )
    ball(s, 0.4, -0.35, 0.34, 0.17, two, 9)
    ball(s, -0.5, 0.3, 0.3, 0.1, Paint((246, 212, 72)), 8)


def trampoline(s: Scene, look: int = 0) -> None:
    """A round trampoline inside its net."""
    r, bed = 1.75, 0.8
    s.lathe([(bed - 0.04, r), (bed + 0.05, r)], Paint(BRIGHT[1 - look % 2]), sides=24)
    s.face(ring((0, 0, bed + 0.05), (r, r), 24), Paint(BRIGHT[1 - look % 2]), (0, 0, 1))
    s.face(ring((0, 0, bed + 0.06), (r - 0.28, r - 0.28), 24), Paint((46, 48, 54)), (0, 0, 1))
    with s.thin():
        for k in range(8):
            a = math.tau * k / 8
            u, v = r * math.cos(a), r * math.sin(a)
            s.bar((u, v, 0), (u, v, 2.55), 0.045, STEEL)
        for k in range(48):
            a = math.tau * k / 48
            u, v = r * math.cos(a), r * math.sin(a)
            s.bar((u, v, bed), (u, v, 2.5), 0.008, DARK)
        for z in (1.4, 1.95, 2.5):
            rim = ring((0, 0, z), (r, r), 24)
            for p, q in itertools.pairwise([*rim, rim[0]]):
                s.bar(p, q, 0.012 if z < 2.4 else 0.03, DARK)


def rotary_dryer(s: Scene, look: int = 0) -> None:
    """A clothes dryer turning on its pole, hung with washing."""
    rng = random.Random(720 + look)
    s.bar((0, 0, 0), (0, 0, 1.95), 0.045, STEEL)
    tips = [
        (1.25 * math.cos(math.pi / 2 * k + 0.4), 1.25 * math.sin(math.pi / 2 * k + 0.4), 2.05)
        for k in range(4)
    ]
    with s.thin():
        for tip in tips:
            s.bar((0, 0, 1.45), tip, 0.03, STEEL)
        for share in (0.55, 0.78, 1.0):
            spots = [(u * share, v * share, 1.45 + 0.6 * share) for u, v, _ in tips]
            for p, q in itertools.pairwise([*spots, spots[0]]):
                s.bar(p, q, 0.012, WHITE)
                if share == 0.55:
                    continue
                at = 0.12
                while at < 0.8:
                    wide = rng.uniform(0.14, 0.3)
                    if at + wide > 0.92:
                        break
                    a, b = _on(p, q, at), _on(p, q, at + wide)
                    cloth = Paint(CLOTHES[0] if rng.random() < 0.45 else rng.choice(CLOTHES[1:]))
                    long = rng.uniform(0.4, 0.85)
                    drop = [a, b, (b[0], b[1], b[2] - long), (a[0], a[1], a[2] - long)]
                    sheet(s, drop, cloth.toned(rng.uniform(0.94, 1.04)))
                    at += wide + rng.uniform(0.06, 0.14)


def _on(p: Vec, q: Vec, share: float) -> Vec:
    u, v, z = (a + (b - a) * share for a, b in zip(p, q, strict=True))
    return u, v, z


def bins(s: Scene, look: int = 0) -> None:
    """Rubbish bins on wheels, a colour for each kind of rubbish."""
    for k, colour in enumerate(((66, 74, 70), (74, 118, 78), (54, 96, 146))):
        v = (k - 1) * 0.68
        paint = Paint(colour)
        levels = [(0.1, 0, 0.24, 0.23), (0.95, 0, 0.3, 0.28)]
        oval(s, levels, paint, 8, (None, paint), aside=v, squared=0.9)
        s.box((-0.34, 0.32), (v - 0.3, v + 0.3), (0.95, 1.03), paint.toned(1.15))
        for y in (v - 0.22, v + 0.22):
            limb(s, ((-0.24, y - 0.04, 0.12), (-0.24, y + 0.04, 0.12)), (0.12, 0.12), DARK, 9, True)


def motor_mower(s: Scene, look: int = 0) -> None:
    """Someone in shirt sleeves behind a motor mower."""
    who = Man(
        ((196, 84, 68), (92, 128, 170))[look % 2],
        (92, 112, 146),
        short_sleeves=True,
        hair=("brown", "grey")[look % 2],
        right=(0.42, -0.04, -0.34),
        left=(0.42, -0.04, -0.34),
        stride=0.24,
    )
    hands = bent(s, who, 10)
    paint = Paint(((206, 58, 48), (70, 124, 72))[look % 2])
    u, v, z = hands["right"]
    with s.thin():
        for side in (-1, 1):
            s.bar((u, v * side, z), (1.2, 0.22 * side, 0.3), 0.03, DARK)
        s.bar((u, -v, z), (u, v, z), 0.035, DARK)
    s.box((1.1, 1.75), (-0.27, 0.27), (0.12, 0.32), paint)
    s.lathe([(0.32, 0.16), (0.48, 0.13)], DARK, STEEL, at=(1.42, 0), sides=9)
    for x, y in itertools.product((1.15, 1.7), (-0.3, 0.3)):
        limb(s, ((x, y - 0.03, 0.1), (x, y + 0.03, 0.1)), (0.1, 0.1), DARK, 9, True)
    egg(s, (0.95, 0, 0.34), (0.2, 0.22, 0.18), Paint((88, 92, 84)), 8, 5)


def caravan(s: Scene, look: int = 0) -> None:
    """A touring caravan parked on its legs."""
    band = Paint(((92, 142, 168), (214, 140, 72), (108, 148, 108))[look % 3])
    shell = Paint((238, 234, 222))
    profile = (
        (-2.2, 0.75, 1.5),
        (-2.1, 0.5, 2.05),
        (-1.6, 0.42, 2.38),
        (0.0, 0.4, 2.46),
        (1.5, 0.42, 2.36),
        (2.05, 0.6, 1.95),
        (2.2, 0.85, 1.4),
    )
    half = 1.02
    sections = []
    for u, low, high in profile:
        rows = ((low, half - 0.05), (low + 0.12, half), (high - 0.18, half), (high, half - 0.2))
        sections.append([(u, w, z) for z, w in rows] + [(u, -w, z) for z, w in reversed(rows)])
    loft(s, sections, shell, (shell, shell))
    for side in (-1, 1):
        s.box((-1.9, 1.9), (side * half - 0.012, side * half + 0.012), (0.95, 1.2), band)
        for u0, u1 in ((-1.5, -0.6), (0.7, 1.55)):
            s.box(
                (u0, u1),
                (side * half - 0.02, side * half + 0.02),
                (1.4, 1.95),
                Paint((92, 112, 124)),
            )
        tyred(s, (-0.1, side * (half - 0.08), 0.32), 0.32, 0.18, STEEL)
    s.box((-0.35, 0.35), (half - 0.02, half + 0.02), (0.5, 2.1), shell.toned(0.94))
    s.box((-0.2, 0.2), (half + 0.02, half + 0.03), (1.45, 1.95), Paint((92, 112, 124)))
    s.bar((2.1, 0.3, 0.45), (3.1, 0, 0.42), 0.07, STEEL)
    s.bar((2.1, -0.3, 0.45), (3.1, 0, 0.42), 0.07, STEEL)
    s.bar((2.85, 0, 0), (2.85, 0, 0.7), 0.06, STEEL)


# To play on.


def sandpit(s: Scene, look: int = 0) -> None:
    """A sandpit in a timber frame, castles in it and a bucket."""
    half = 1.5
    sand = Paint((226, 202, 148))
    s.face(
        [(-half, -half, 0.12), (half, -half, 0.12), (half, half, 0.12), (-half, half, 0.12)],
        sand,
        (0, 0, 1),
    )
    for (u0, v0), (u1, v1) in itertools.pairwise(
        ((-half, -half), (half, -half), (half, half), (-half, half), (-half, -half))
    ):
        s.bar((u0, v0, 0.13), (u1, v1, 0.13), 0.2, OAK, 0.26)
    rng = random.Random(740 + look)
    for _ in range(5):
        u, v, r = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.12, 0.22)
        s.lathe(
            [(0.12, r), (0.12 + r * 1.1, r * 0.72)],
            sand.toned(1.05),
            sand.toned(1.1),
            at=(u, v),
            sides=9,
        )
    s.lathe([(0.12, 0.09), (0.32, 0.12)], Paint(BRIGHT[look % 4]), DARK, at=(0.7, -0.6), sides=9)
    s.bar((0.4, 0.8, 0.14), (0.75, 0.95, 0.2), 0.05, Paint(BRIGHT[(look + 1) % 4]))


def slide(s: Scene, look: int = 0) -> None:
    """A slide with its ladder."""
    frame, chute = Paint(BRIGHT[look % 4]), Paint((206, 210, 214))
    top: Vec = (-1.1, 0.0, 1.85)
    for v in (-0.26, 0.26):
        s.bar((-1.9, v, 0), (-1.15, v, 2.45), 0.05, frame)
        s.bar((-0.95, v, 0), (-1.05, v, 1.85), 0.05, frame)
    for k in range(6):
        t = (k + 0.7) / 7.4
        s.bar((-1.9 + 0.75 * t, -0.26, 2.45 * t), (-1.9 + 0.75 * t, 0.26, 2.45 * t), 0.035, frame)
    way = [top, (0.2, 0, 1.0), (1.2, 0, 0.42), (1.9, 0, 0.32)]
    for p, q in itertools.pairwise(way):
        s.face(
            [(p[0], -0.25, p[2]), (q[0], -0.25, q[2]), (q[0], 0.25, q[2]), (p[0], 0.25, p[2])],
            chute,
            (0.4, 0, 1),
        )
        for v in (-0.27, 0.27):
            s.bar((p[0], v, p[2] + 0.07), (q[0], v, q[2] + 0.07), 0.035, frame, 0.15)
    for v in (-0.24, 0.24):
        s.bar((1.5, v, 0), (1.5, v, 0.36), 0.04, frame)


def climbing_frame(s: Scene, look: int = 0) -> None:
    """A climbing frame of bright bars: a tower of cubes or a dome."""
    if look % 2:
        rings = [(1.7, 0.0, 8), (1.45, 0.8, 8), (0.85, 1.4, 8), (0.02, 1.65, 8)]
        spots = [
            [
                (
                    r * math.cos(math.tau * (k + 0.5 * n) / count),
                    r * math.sin(math.tau * (k + 0.5 * n) / count),
                    z,
                )
                for k in range(count)
            ]
            for n, (r, z, count) in enumerate(rings)
        ]
        for n, level in enumerate(spots):
            paint = Paint(BRIGHT[(n + look) % 4])
            if 0 < n < 3:
                for p, q in itertools.pairwise([*level, level[0]]):
                    s.bar(p, q, 0.045, paint)
            if n:
                below = spots[n - 1]
                for k, p in enumerate(level):
                    for q in (below[k], below[(k + 1) % 8]):
                        s.bar(p, q, 0.045, paint)
        return
    size = 0.78
    spots3 = [
        (i, j, k)
        for i, j, k in itertools.product(range(4), range(3), range(4))
        if k <= (3 if i in (1, 2) and j < 2 else 2)
    ]
    seen = set(spots3)
    for i, j, k in spots3:
        at = ((i - 1.5) * size, (j - 1) * size, k * size)
        for n, (di, dj, dk) in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
            if (i + di, j + dj, k + dk) in seen and (k > 0 or dk):
                end = ((i + di - 1.5) * size, (j + dj - 1) * size, (k + dk) * size)
                s.bar(at, end, 0.045, Paint(BRIGHT[(n + k) % 4]))


def seesaw(s: Scene, look: int = 0) -> None:
    """A seesaw, one end down."""
    paint = Paint(BRIGHT[(look + 2) % 4])
    for v in (-0.18, 0.18):
        s.bar((-0.3, v, 0), (0, v, 0.6), 0.07, OAK)
        s.bar((0.3, v, 0), (0, v, 0.6), 0.07, OAK)
    s.bar((-1.55, 0, 0.28), (1.55, 0, 0.96), 0.26, paint, 0.07)
    for u, z in ((-1.2, 0.38), (1.2, 0.9)):
        s.bar((u, -0.2, z + 0.28), (u, 0.2, z + 0.28), 0.035, STEEL)
        s.bar((u, 0, z), (u, 0, z + 0.28), 0.035, STEEL)


def goal(s: Scene, look: int = 0) -> None:
    """A football goal with its net."""
    half, high, deep = 1.85, 2.0, 1.0
    with s.thin():
        for v in (-half, half):
            s.bar((0, v, 0), (0, v, high), 0.09, WHITE)
            s.bar((0, v, high), (-deep, v, 0), 0.035, WHITE)
        s.bar((0, -half, high), (0, half, high), 0.09, WHITE)
        s.bar((-deep, -half, 0.02), (-deep, half, 0.02), 0.035, WHITE)
        net = Paint((224, 226, 222))
        for k in range(1, 13):
            v = -half + 2 * half * k / 13
            s.bar((0, v, high), (-deep, v, 0), 0.01, net)
        for k in range(1, 8):
            t = k / 8
            s.bar((-deep * t, -half, high * (1 - t)), (-deep * t, half, high * (1 - t)), 0.01, net)
    if look % 2:
        ball(s, 1.6, 0.4, 0.13, 0.13, WHITE, 8)


# On squares and along streets.


def street_clock(s: Scene, look: int = 0) -> None:
    """A clock on an iron column, a face to each of its four sides."""
    s.lathe([(0, 0.34), (0.3, 0.3), (0.4, 0.14), (2.6, 0.09), (2.75, 0.2)], GREEN, sides=10)
    s.box((-0.4, 0.4), (-0.4, 0.4), (2.75, 3.62), GREEN)
    s.box((-0.47, 0.47), (-0.47, 0.47), (3.62, 3.7), GREEN.toned(1.12))
    s.lathe([(3.7, 0.4), (3.95, 0.16), (4.1, 0.05), (4.3, 0.01)], Paint((214, 176, 92)), sides=8)
    for side in range(4):
        with s.placed(0, 0, 3.18, 90 * side), s.thin():
            dial = [
                (0.415, 0.35 * math.cos(math.tau * k / 20), 0.35 * math.sin(math.tau * k / 20))
                for k in range(20)
            ]
            s.face(dial, Paint((246, 242, 230)), (1, 0, 0))
            for a, long in ((0.7, 0.18), (2.2, 0.27)):
                tip = (0.425, long * math.cos(a), long * math.sin(a))
                s.bar((0.425, 0, 0), tip, 0.04, DARK)


def phone_box(s: Scene, look: int = 0) -> None:
    """A red telephone box under its domed roof."""
    red = Paint((196, 38, 40))
    half, high = 0.45, 2.25
    s.box((-half, half), (-half, half), (0, high), red)
    pane = Paint((222, 232, 228), Stuff.GLAZED, 0.22, 0.24)
    for u, v, way in (
        (half + 0.01, 0, (1, 0, 0)),
        (-half - 0.01, 0, (-1, 0, 0)),
        (0, half + 0.01, (0, 1, 0)),
        (0, -half - 0.01, (0, -1, 0)),
    ):
        wide = [(-0.33, 0.5), (0.33, 0.5), (0.33, 1.95), (-0.33, 1.95)]
        s.face([(u - x * way[1], v + x * way[0], z) for x, z in wide], pane, way)
        sign = [(-0.3, 2.02), (0.3, 2.02), (0.3, 2.15), (-0.3, 2.15)]
        s.face([(u - x * way[1], v + x * way[0], z) for x, z in sign], Paint((244, 238, 220)), way)
    s.box((-half - 0.03, half + 0.03), (-half - 0.03, half + 0.03), (high, high + 0.08), red)
    s.lathe([(high + 0.08, 0.58), (high + 0.2, 0.46), (high + 0.28, 0.2)], red, red, sides=4)


def bus_shelter(s: Scene, look: int = 0) -> None:
    """A bus shelter with a bench, a board with the times and the stop's post beside it."""
    frame = (Paint((86, 112, 98)), STEEL)[look % 2]
    a, b, high = 0.75, 2.1, 2.35
    for u, v in itertools.product((-a, a - 0.35), (-b, b)):
        s.bar((u, v, 0), (u, v, high), 0.07, frame)
    glass = Paint((206, 222, 222), Stuff.GLAZED, 1.0, 1.7)
    s.box((-a - 0.02, -a + 0.02), (-b, b), (0.35, high - 0.15), glass)
    s.box((-a, a - 0.35), (-b - 0.02, -b + 0.02), (0.35, high - 0.15), glass)
    s.box(
        (-a - 0.12, a + 0.1), (-b - 0.15, b + 0.15), (high, high + 0.12), frame, frame.toned(1.15)
    )
    s.box((-a + 0.12, -a + 0.5), (-1.3, 1.3), (0.42, 0.47), OAK)
    for v in (-1.1, 1.1):
        s.bar((-a + 0.3, v, 0), (-a + 0.3, v, 0.42), 0.05, frame)
    s.box((-a + 0.03, -a + 0.05), (1.4, 1.95), (0.9, 1.8), Paint((240, 236, 222)))
    post = (a + 0.25, b + 0.5)
    s.bar((*post, 0), (*post, 2.6), 0.06, STEEL)
    s.box(
        (post[0] - 0.02, post[0] + 0.02),
        (post[1] - 0.24, post[1] + 0.24),
        (2.1, 2.6),
        Paint((206, 56, 48)),
    )
    lettered(s, "BUS", (post[0] + 0.022, post[1], 2.35), (0, 1, 0), (0, 0, 1), (0.09, 0.17), WHITE)


def steel_shelter(s: Scene, look: int = 0) -> None:
    """A bus shelter of steel and glass."""
    bus_shelter(s, 1)


def bike_rack(s: Scene, look: int = 0) -> None:
    """Bicycles leaning in a rack of steel hoops."""
    rng = random.Random(760 + look)
    for k in range(6):
        v = (k - 2.5) * 0.62
        for side in (-0.3, 0.3):
            s.bar((side, v, 0), (side, v, 0.75), 0.04, STEEL)
        s.bar((-0.3, v, 0.75), (0.3, v, 0.75), 0.04, STEEL)
        if (k + look) % 6 == 4:
            continue
        with s.placed(rng.uniform(-0.08, 0.08), v + 0.12, 0, 0, roll=rng.uniform(-6, 6)), s.thin():
            _bicycle(
                s,
                Paint(
                    ((190, 58, 52), (56, 98, 152), (62, 66, 72), (236, 232, 222), (88, 140, 96))[
                        (k * 2 + look) % 5
                    ]
                ),
            )


def _bicycle(s: Scene, paint: Paint) -> None:
    for u in (-0.52, 0.52):
        rim = [
            (u + 0.34 * math.cos(math.tau * k / 14), 0.0, 0.34 + 0.34 * math.sin(math.tau * k / 14))
            for k in range(15)
        ]
        limb(s, rim, [0.024] * 15, DARK, 4)
        for k in range(4):
            a = math.pi * k / 4
            c, n = 0.32 * math.cos(a), 0.32 * math.sin(a)
            s.bar((u - c, 0, 0.34 - n), (u + c, 0, 0.34 + n), 0.008, STEEL)
    seat, crank, head = (-0.22, 0, 0.82), (-0.06, 0, 0.32), (0.36, 0, 0.84)
    for p, q in (
        (seat, crank),
        (crank, head),
        (seat, head),
        ((-0.52, 0, 0.34), seat),
        ((-0.52, 0, 0.34), crank),
        (head, (0.52, 0, 0.34)),
    ):
        s.bar(p, q, 0.035, paint)
    s.box((-0.34, -0.12), (-0.06, 0.06), (0.86, 0.91), DARK)
    s.bar((0.36, 0, 0.84), (0.34, 0, 0.98), 0.03, STEEL)
    s.bar((0.36, -0.25, 0.98), (0.36, 0.25, 0.98), 0.028, DARK)


def wet_stones(s: Scene, look: int = 0) -> None:
    """Paving wet from the water playing out of it (jets)."""
    with s.lying(), s.shadeless():
        s.face(
            ring((0, 0, 0.004), (3.6, 3.6), 28), Paint((116, 128, 134), Stuff.POOL, 0.8), (0, 0, 1)
        )


def jets(s: Scene, look: int = 0) -> None:
    """Jets of water playing straight out of the paving."""
    water = Paint((232, 242, 246))
    with s.thin(), s.shadeless():
        for i, j in itertools.product(range(4), range(4)):
            u, v = (i - 1.5) * 1.35, (j - 1.5) * 1.35
            if math.hypot(u, v) > 2.6:
                continue
            high = 1.1 + 0.7 * math.sin(1.7 * i + 2.3 * j + look)
            limb(
                s,
                ((u, v, 0), (u, v, high * 0.7), (u + 0.05, v, high)),
                (0.035, 0.05, 0.02),
                water,
                5,
            )
            for k in range(6):
                a = math.tau * k / 6
                ball(
                    s,
                    u + 0.16 * math.cos(a),
                    v + 0.16 * math.sin(a),
                    0.05 + 0.12 * (k % 2),
                    0.045,
                    water,
                    4,
                )


def concrete_box(s: Scene, look: int = 0) -> None:
    """A concrete box of low shrubs with a bench along one side, or a round one of flowers."""
    rng = random.Random(780 + look)
    if look % 2:
        s.lathe([(0, 1.05), (0.55, 1.2)], CONCRETE, Paint((92, 74, 56)), sides=20)
        spots = [
            (0.27 * math.sqrt(k) * math.cos(2.4 * k), 0.27 * math.sqrt(k) * math.sin(2.4 * k))
            for k in range(15)
        ]
    else:
        s.box((-0.9, 0.9), (-1.7, 1.7), (0, 0.55), CONCRETE, Paint((92, 74, 56)))
        s.box((0.95, 1.4), (-1.5, 1.5), (0.4, 0.46), OAK)
        for v in (-1.2, 1.2):
            s.box((1.05, 1.3), (v - 0.06, v + 0.06), (0, 0.4), CONCRETE.toned(0.85))
        spots = [
            (-0.55 + 0.55 * i, -1.35 + 0.45 * j) for i, j in itertools.product(range(3), range(7))
        ]
    for u, v in spots:
        ball(s, u, v, 0.68, 0.3, Paint((82, 120, 62)).toned(rng.uniform(0.82, 1.15)), 7)
        if rng.random() < 0.5:
            bloom = Paint(((232, 130, 60), (240, 236, 228), (214, 90, 140))[look % 3])
            ball(s, u + 0.08, v + 0.05, 0.95, 0.07, bloom, 5)
