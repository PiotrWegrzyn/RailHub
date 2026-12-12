"""What stands, lies and floats in a port (railroads.ui.pixel.art.ports), built in metres as lit
models (railroads.ui.pixel.art.lit_scene) after real harbours: what every quay has, its bollards,
lamps, crates, barrels and people; and what an old harbour of timber sails and lifts with, a
slewing crane worked by a treadwheel, a warehouse of timber and brick and a galeas.

Each builds round its own middle on the ground, its length along u, and is set down by
Scene.placed. Ships float with their waterline at z = 0."""

import itertools
import math
import random
from collections.abc import Callable, Sequence

from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff

OAK = Paint((98, 70, 48), Stuff.TIMBER)
DARK_OAK = Paint((72, 52, 38), Stuff.TIMBER)
WEATHERED = Paint((150, 130, 104), Stuff.TIMBER)
TARRED = Paint((54, 48, 44), Stuff.TIMBER)
PINE = Paint((190, 154, 108), Stuff.TIMBER)
IRON = Paint((50, 50, 54), Stuff.STEEL)
GOLD = Paint((232, 194, 92))
ROPE = Paint((150, 130, 96))
TARRED_ROPE = Paint((52, 46, 40))
WIRE = Paint((58, 58, 62))
SACKING = Paint((196, 174, 128), Stuff.CANVAS)
TARPAULIN = Paint((74, 92, 78), Stuff.CANVAS)
CRATE = Paint((176, 134, 84), Stuff.PLANKS, 0.26)
BARREL = Paint((138, 92, 56), Stuff.BOARDS, 0.16)
HOOP = Paint((66, 58, 52))
GLASS = Paint((70, 88, 108))
LAMPLIGHT = Paint((250, 226, 150))
SKIN = Paint((222, 178, 146))
COATS = (
    Paint((58, 78, 112)),
    Paint((132, 62, 48)),
    Paint((92, 96, 78)),
    Paint((70, 66, 70)),
    Paint((168, 140, 92)),
)
TROUSERS = (Paint((62, 58, 58)), Paint((92, 78, 62)), Paint((54, 62, 80)))
DECK = Paint((178, 152, 114), Stuff.PLANKS, 0.24)

# How much bigger than their true size people and horses are drawn, as those walking the streets
# round are (railroads.ui.pixel.art.parts.BEAST): at their true size they would be specks.
FIGURE = 1.45


# What any quay has.


def bollard(s: Scene) -> None:
    """A cast-iron bollard with a round head."""
    s.lathe(
        [(0.0, 0.34), (0.12, 0.30), (0.5, 0.20), (0.56, 0.34), (0.74, 0.32), (0.84, 0.14)],
        IRON,
        IRON,
        sides=10,
    )


def mooring_post(s: Scene, high: float = 1.1) -> None:
    s.lathe([(0.0, 0.24), (high, 0.22), (high + 0.1, 0.12)], TARRED, TARRED, sides=8)


def pile_cluster(s: Scene, top: float, foot: float) -> None:
    """Three tarred piles bound together with rope, standing in the water at the corner of a
    quay or off a jetty's end."""
    for k in range(3):
        a = math.radians(120 * k + 30)
        s.lathe(
            [(foot, 0.30), (top - 0.25 * k, 0.26)],
            TARRED.toned(1.0 + 0.14 * k),
            WEATHERED,
            (0.28 * math.cos(a), 0.28 * math.sin(a)),
            8,
        )
    s.lathe([(top - 1.1, 0.64), (top - 0.75, 0.64)], ROPE, ROPE, sides=10)


def boulder(s: Scene, size: float, seed: int) -> None:
    """A rough block of stone half sunk in the water, dark and weedy round its foot."""
    rng = random.Random(seed)
    sides = 7
    turn = rng.uniform(0, 1)
    ring = [
        (
            size * rng.uniform(0.78, 1.12) * math.cos(2 * math.pi * (k + turn) / sides),
            size * rng.uniform(0.78, 1.12) * math.sin(2 * math.pi * (k + turn) / sides),
        )
        for k in range(sides)
    ]
    high = size * rng.uniform(0.75, 1.15)
    stone = Paint((146, 142, 132), Stuff.PLAIN).toned(rng.uniform(0.82, 1.08))
    weed = Paint((92, 98, 78), Stuff.PLAIN)
    for low, top, inner, outer, paint in (
        (0.0, high * 0.35, 0.98, 1.0, weed),
        (high * 0.35, high, 0.62, 0.98, stone),
    ):
        for (a, b), (c, d) in itertools.pairwise([*ring, ring[0]]):
            s.face(
                [
                    (a * outer, b * outer, low),
                    (c * outer, d * outer, low),
                    (c * inner, d * inner, top),
                    (a * inner, b * inner, top),
                ],
                paint.toned(rng.uniform(0.92, 1.08)),
                (a + c, b + d, 0.6 * size),
            )
    s.face([(a * 0.62, b * 0.62, high) for a, b in ring], stone.toned(1.06), (0, 0, 1), (1, 0, 0))


def crate(s: Scene, size: float = 1.1, tone: float = 1.0, high: float | None = None) -> None:
    """A wooden crate with battens along its edges."""
    h, high = size / 2, size if high is None else high
    wood = CRATE.toned(tone)
    s.box((-h, h), (-h, h), (0.0, high), wood)
    batten = wood.toned(0.78)
    for side in (-1.0, 1.0):
        for low in (0.02, high - 0.16):
            s.box(
                (-h - 0.03, h + 0.03), (side * h - 0.03, side * h + 0.03), (low, low + 0.14), batten
            )
            s.box(
                (side * h - 0.03, side * h + 0.03), (-h - 0.03, h + 0.03), (low, low + 0.14), batten
            )


def barrel(s: Scene, size: float = 1.0) -> None:
    """A cask standing on its end, its staves bulging within three hoops."""
    r, h = 0.34 * size, 0.95 * size
    s.lathe([(0.0, r * 0.82), (h / 2, r), (h, r * 0.82)], BARREL, BARREL.toned(0.8), sides=10)
    for at in (0.14, 0.5, 0.86):
        wide = r * (0.82 + 0.18 * (1 - abs(at - 0.5) * 2)) + 0.02
        s.lathe([(h * at - 0.035, wide), (h * at + 0.035, wide)], HOOP, sides=10)


def barrel_lying(s: Scene, size: float = 1.0) -> None:
    """A cask on its side, along u."""
    with s.placed(-0.475 * size, 0.0, 0.34 * size, lean=0.0):
        r, h = 0.34 * size, 0.95 * size
        ring = [(math.cos(math.pi * k / 5), math.sin(math.pi * k / 5)) for k in range(11)]
        sections = [
            [(u * h, r * wide * c, r * wide * z) for c, z in ring]
            for u, wide in ((0.0, 0.82), (0.5, 1.0), (1.0, 0.82))
        ]
        s.skin(sections, BARREL, (0.0, 0.0))
        for end, way in ((0, -1.0), (2, 1.0)):
            s.face(sections[end][:-1], BARREL.toned(0.82), (way, 0, 0), (0, 1, 0))


def barrels(s: Scene, count: int, rows: int = 1) -> None:
    """Casks lying in a row along v, chocked, fewer in each row laid over them."""
    for row in range(rows):
        for k in range(count - row):
            with s.placed(0.0, (k - (count - row - 1) / 2) * 0.70, row * 0.60):
                barrel_lying(s)


def sack(s: Scene, tone: float = 1.0) -> None:
    """A full sack lying down."""
    paint = SACKING.toned(tone)
    ring = [(-1.0, 0.0), (-0.86, 0.6), (-0.3, 1.0), (0.3, 1.0), (0.86, 0.6), (1.0, 0.0)]
    sections = []
    for u, wide, high in (
        (-0.5, 0.12, 0.10),
        (-0.34, 0.29, 0.30),
        (0.34, 0.29, 0.30),
        (0.5, 0.14, 0.12),
    ):
        sections.append([(u, v * wide, z * high) for v, z in ring])
    s.skin(sections, paint, (0.0, 0.0))


def sacks(s: Scene, across: int, deep: int, tiers: int, seed: int = 1) -> None:
    """Sacks stacked `across` by `deep`, each tier a little smaller."""
    rng = random.Random(seed)
    for tier in range(tiers):
        for i in range(across - tier):
            for j in range(deep - (tier + 1) // 2):
                with s.placed(
                    (i - (across - tier - 1) / 2) * 0.98 + rng.uniform(-0.06, 0.06),
                    (j - (deep - (tier + 1) // 2 - 1) / 2) * 0.60 + rng.uniform(-0.04, 0.04),
                    tier * 0.27,
                    rng.uniform(-7, 7),
                ):
                    sack(s, rng.uniform(0.86, 1.1))


def rope_coil(s: Scene, radius: float = 0.5) -> None:
    s.lathe([(0.0, radius), (0.24, radius), (0.30, radius * 0.86)], ROPE, sides=12)
    s.lathe([(0.30, radius * 0.86), (0.12, radius * 0.45)], ROPE.toned(0.62), sides=12)


def planks(s: Scene, long: float, wide: float, high: float, tone: float = 1.0) -> None:
    """Sawn planks stacked to dry on bearers, with sticks between the layers."""
    for at in (-long * 0.34, 0.0, long * 0.34):
        s.box((at - 0.1, at + 0.1), (-wide / 2, wide / 2), (0.0, 0.2), DARK_OAK)
    layers = max(1, round(high / 0.32))
    for k in range(layers):
        z = 0.2 + k * 0.32
        wood = Paint((198, 164, 116), Stuff.PLANKS, 0.26).toned(tone * (0.92 + 0.06 * (k % 3)))
        shift = 0.12 * ((k * 7) % 3 - 1)
        s.box((-long / 2 + shift, long / 2 + shift), (-wide / 2, wide / 2), (z, z + 0.25), wood)
        for at in (-long * 0.34, 0.0, long * 0.34):
            s.box((at - 0.05, at + 0.05), (-wide / 2, wide / 2), (z + 0.25, z + 0.32), DARK_OAK)


def logs(s: Scene, long: float, count: int, radius: float = 0.30, seed: int = 3) -> None:
    """Tree trunks piled lengthways, `count` in the lowest row, between stakes."""
    rng = random.Random(seed)
    ring = [(math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)) for k in range(9)]
    for row in range(count):
        for k in range(count - row):
            v = (k - (count - row - 1) / 2) * 2 * radius
            z = radius + row * radius * 1.74
            r = radius * rng.uniform(0.84, 1.0)
            a, b = -long / 2 + rng.uniform(-0.4, 0.4), long / 2 + rng.uniform(-0.4, 0.4)
            bark = Paint((118, 90, 64), Stuff.TIMBER).toned(rng.uniform(0.85, 1.15))
            sections = [[(u, v + r * c, z + r * h) for c, h in ring] for u in (a, b)]
            s.skin(sections, bark, (v, z))
            for end, way in ((0, -1.0), (1, 1.0)):
                s.face(sections[end][:-1], Paint((214, 180, 128)), (way, 0, 0), (0, 1, 0))
    for at in (-long * 0.3, long * 0.3):
        for side in (-1.0, 1.0):
            s.post(at, side * (count * radius + 0.12), (0.0, radius * 2.6), 0.07, OAK, sides=6)


def lamp(s: Scene, high: float = 4.4) -> None:
    """A gas lamp on a cast-iron post."""
    s.lathe([(0.0, 0.20), (0.5, 0.16), (0.6, 0.09), (high, 0.06)], IRON, sides=8)
    s.box((-0.34, 0.34), (-0.03, 0.03), (high - 0.5, high - 0.44), IRON)
    s.lathe([(high, 0.14), (high + 0.55, 0.24)], LAMPLIGHT, sides=6)
    s.lathe([(high + 0.55, 0.30), (high + 0.8, 0.08), (high + 0.95, 0.02)], IRON, sides=6)


def person(s: Scene, look: int = 0, load: bool = False) -> None:
    """Someone at work on the quay, facing along u, with a sack on their shoulder if asked."""
    coat, trousers = COATS[look % len(COATS)], TROUSERS[look % len(TROUSERS)]
    with s.placed(scale=FIGURE):
        for side in (-0.1, 0.1):
            step = 0.10 if side > 0 else -0.06
            s.box((step - 0.08, step + 0.10), (side - 0.075, side + 0.075), (0.0, 0.82), trousers)
        s.box((-0.13, 0.15), (-0.22, 0.22), (0.78, 1.42), coat)
        for side in (-0.27, 0.27):
            s.box((-0.06, 0.09), (side - 0.06, side + 0.06), (0.84, 1.38), coat.toned(0.88))
        s.lathe([(1.42, 0.09), (1.5, 0.13), (1.64, 0.13), (1.7, 0.08)], SKIN, SKIN, sides=8)
        cap = (Paint((60, 56, 58)), Paint((196, 170, 112)), Paint((46, 58, 88)))[look % 3]
        s.lathe([(1.62, 0.17), (1.66, 0.15), (1.76, 0.12)], cap, cap, sides=8)
        if load:
            with s.placed(-0.05, 0.18, 1.5, 8):
                sack(s)


def handcart(s: Scene, load: Callable[[Scene], None] | None = None) -> None:
    """A two-wheeled handcart resting on its shafts' feet."""
    s.box((-0.8, 0.9), (-0.45, 0.45), (0.62, 0.74), Paint((152, 112, 72), Stuff.PLANKS, 0.2))
    for side in (-0.45, 0.45):
        s.box((-0.8, 0.9), (side - 0.04, side + 0.04), (0.74, 1.0), OAK)
        s.bar((0.9, side * 0.8, 0.72), (2.0, side * 0.8, 0.62), 0.07, OAK)
        wheel(s, -0.05, side * 1.24, 0.55, 10, DARK_OAK)
    if load is not None:
        with s.placed(0.0, 0.0, 0.74):
            load(s)


def wheel(s: Scene, u: float, v: float, radius: float, spokes: int, paint: Paint) -> None:
    """A spoked wheel standing along u at (u, v)."""
    with s.thin():
        ring = [
            (
                u + radius * math.cos(2 * math.pi * k / 16),
                radius + radius * math.sin(2 * math.pi * k / 16),
            )
            for k in range(17)
        ]
        for (u0, z0), (u1, z1) in itertools.pairwise(ring):
            s.bar((u0, v, z0), (u1, v, z1), 0.09, paint)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            s.bar(
                (u, v, radius),
                (u + radius * math.cos(a), v, radius + radius * math.sin(a)),
                0.05,
                paint.toned(1.3),
            )
        s.box((u - 0.09, u + 0.09), (v - 0.1, v + 0.1), (radius - 0.09, radius + 0.09), paint)


HORSES = (Paint((126, 82, 52)), Paint((76, 58, 46)), Paint((206, 198, 186)))


def horse(s: Scene, look: int = 0) -> None:
    """A heavy horse standing, its head towards u."""
    coat = HORSES[look % len(HORSES)]
    mane = coat.toned(0.45) if look < 2 else coat.toned(0.8)
    hoof = Paint((52, 44, 40)) if look < 2 else Paint((232, 226, 214))
    ring = [(math.sin(math.pi * k / 4), -math.cos(math.pi * k / 4)) for k in range(9)]

    def barrel_of(sections: Sequence[tuple[float, float, float, float]], paint: Paint) -> None:
        """A rounded body through (u, z, half width, half height)."""
        rings = [[(u, w * c, z + h * k) for c, k in ring] for u, z, w, h in sections]
        s.skin(rings, paint)
        for end in (rings[0], rings[-1]):
            s.face(end[:-1], paint)

    barrel_of(
        [
            (-0.98, 1.22, 0.08, 0.14),
            (-0.88, 1.20, 0.28, 0.34),
            (-0.45, 1.16, 0.33, 0.39),
            (0.25, 1.14, 0.31, 0.38),
            (0.62, 1.22, 0.25, 0.36),
            (0.78, 1.30, 0.14, 0.22),
        ],
        coat,
    )
    s.bar((0.56, 0.0, 1.36), (1.06, 0.0, 1.98), 0.24, coat, 0.40)
    s.bar((0.98, 0.0, 2.02), (1.42, 0.0, 1.68), 0.19, coat, 0.26)
    s.bar((0.48, 0.0, 1.60), (0.96, 0.0, 2.18), 0.08, mane, 0.16)
    for side in (-0.06, 0.06):
        s.box((0.96, 1.02), (side - 0.03, side + 0.03), (2.08, 2.24), coat)
    for u in (-0.72, 0.46):
        for side in (-0.17, 0.17):
            swing = 0.08 * (1 if (u > 0) == (side > 0) else -1)
            s.bar((u, side, 1.0), (u + swing, side, 0.16), 0.15, coat)
            s.box(
                (u + swing - 0.12, u + swing + 0.12), (side - 0.11, side + 0.11), (0.0, 0.2), hoof
            )
    s.bar((-0.98, 0.0, 1.38), (-1.14, 0.0, 0.66), 0.10, mane)


def dray(s: Scene, look: int = 0, load: Callable[[Scene], None] | None = None) -> None:
    """A horse drawing a long flat four-wheeled dray with `load` on it."""
    with s.placed(scale=1.2):
        bed = Paint((154, 112, 70), Stuff.PLANKS, 0.24)
        s.box((-2.9, 0.7), (-0.85, 0.85), (0.86, 1.0), bed, ends=OAK)
        for side in (-0.85, 0.85):
            s.box((-2.9, 0.7), (side - 0.05, side + 0.05), (1.0, 1.12), OAK)
        for u, r in ((-2.2, 0.56), (0.1, 0.44)):
            for side in (-0.72, 0.72):
                wheel(s, u, side, r, 10, Paint((150, 52, 42)))
        s.box((0.5, 0.9), (-0.6, 0.6), (1.0, 1.36), OAK)
        for side in (-0.36, 0.36):
            s.bar((0.7, side, 0.82), (3.4, side, 1.08), 0.07, OAK)
        with s.placed(2.5, 0.0):
            horse(s, look)
        s.lathe([(1.02, 0.34), (1.30, 0.34)], Paint((58, 42, 34)), at=(2.98, 0.0), sides=8)
        if load is not None:
            with s.placed(-1.15, 0.0, 1.0):
                load(s)
    with s.placed(0.9, 0.0, 1.15 * 1.2):
        _seated(s, 3)


def _seated(s: Scene, look: int) -> None:
    """Someone sitting, facing along u."""
    coat, trousers = COATS[look % len(COATS)], TROUSERS[look % len(TROUSERS)]
    with s.placed(scale=FIGURE):
        s.box((-0.05, 0.42), (-0.18, 0.18), (0.18, 0.34), trousers)
        s.box((0.34, 0.46), (-0.18, 0.18), (-0.2, 0.2), trousers.toned(0.9))
        s.box((-0.14, 0.14), (-0.22, 0.22), (0.3, 0.92), coat)
        s.lathe([(0.92, 0.09), (1.0, 0.13), (1.14, 0.13), (1.2, 0.08)], SKIN, SKIN, sides=8)
        s.lathe([(1.12, 0.2), (1.15, 0.15), (1.26, 0.12)], Paint((70, 62, 56)), Paint((70, 62, 56)))


def tree(s: Scene, high: float, seed: int, leaves: tuple[int, int, int] = (92, 124, 58)) -> None:
    """A broad leafy tree: a forking trunk under a crown of clumps of leaves."""
    rng = random.Random(seed)
    trunk = Paint((98, 80, 62), Stuff.TIMBER)
    s.lathe([(0.0, 0.34), (0.5, 0.24), (high * 0.5, 0.17)], trunk, sides=8)
    for _ in range(3):
        a = rng.uniform(0, 2 * math.pi)
        s.bar(
            (0.0, 0.0, high * 0.34),
            (high * 0.2 * math.cos(a), high * 0.2 * math.sin(a), high * 0.62),
            0.16,
            trunk,
        )
    clumps = [(0.0, 0.0, high * 0.80, high * 0.21)]
    for ring, count, out, up, size in (
        (0, 7, 0.27, 0.50, 0.17),
        (1, 6, 0.23, 0.67, 0.17),
        (2, 3, 0.10, 0.84, 0.14),
    ):
        for k in range(count):
            a = 2 * math.pi * (k + 0.4 * ring) / count + rng.uniform(-0.2, 0.2)
            clumps.append(
                (
                    high * out * math.cos(a),
                    high * out * math.sin(a),
                    high * (up + rng.uniform(-0.03, 0.03)),
                    high * size * rng.uniform(0.9, 1.12),
                )
            )
    for u, v, z, r in clumps:
        green = Paint(leaves, Stuff.LEAVES).toned(0.80 + 0.34 * (z / high - 0.4))
        ball(s, u, v, z, r, green)


def ball(
    s: Scene, u: float, v: float, z: float, radius: float, paint: Paint, sides: int = 10
) -> None:
    """A ball with its middle at (u, v, z)."""
    steps = max(4, sides // 2)
    profile = [
        (
            z - radius * math.cos(math.pi * k / steps),
            max(0.0, radius * math.sin(math.pi * k / steps)),
        )
        for k in range(steps + 1)
    ]
    s.lathe(profile, paint, at=(u, v), sides=sides)


def flagstaff(s: Scene, high: float, colours: Sequence[Paint], long: float = 2.2) -> None:
    """A white staff flying a flag of `colours` in stripes, out along u."""
    s.lathe([(0.0, 0.16), (0.3, 0.10), (high, 0.05)], Paint((236, 232, 222)), sides=8)
    ball(s, 0.0, 0.0, high + 0.1, 0.14, GOLD, 8)
    flag(s, (0.06, 0.0, high - 0.1), long, 0.42 * len(colours), colours)


def flag(s: Scene, at: Sequence[float], long: float, high: float, colours: Sequence[Paint]) -> None:
    """A flag streaming out along u from its upper corner at `at`, rippling."""
    u0, v0, z1 = at
    stripe = high / len(colours)
    steps = 6
    with s.thin():
        for k in range(steps):
            a, b = k / steps, (k + 1) / steps
            wave = [0.16 * long * t * math.sin(5.2 * t + 0.4) * 0.5 for t in (a, b)]
            drop = [0.10 * long * t * t for t in (a, b)]
            for n, colour in enumerate(colours):
                top = z1 - n * stripe
                s.face(
                    [
                        (u0 + long * a, v0 + wave[0], top - stripe - drop[0]),
                        (u0 + long * b, v0 + wave[1], top - stripe - drop[1]),
                        (u0 + long * b, v0 + wave[1], top - drop[1]),
                        (u0 + long * a, v0 + wave[0], top - drop[0]),
                    ],
                    colour,
                )


def blue_peter(s: Scene, at: Sequence[float], long: float) -> None:
    """The blue flag with a white middle a ship about to sail flies."""
    blue, white = Paint((44, 70, 138)), Paint((238, 236, 228))
    flag(s, at, long, 1.2, (blue, blue, blue))
    u, v, z = at
    with s.thin():
        for side in (-0.03, 0.03):
            s.face(
                [
                    (u + long * 0.34, v + long * 0.06 + side, z - 0.86),
                    (u + long * 0.72, v - long * 0.02 + side, z - 0.90),
                    (u + long * 0.72, v - long * 0.02 + side, z - 0.48),
                    (u + long * 0.34, v + long * 0.06 + side, z - 0.42),
                ],
                white,
            )


# Ships' hulls.


def _fair(t: float, stern: tuple[float, float, float], bow: tuple[float, float]) -> float:
    """How full a hull is `t` of the way along it from stern to bow, from 0 to 1: `stern` is how
    wide its very end is, over what share of the length it fills out and how soon, `bow` the same
    to its point."""
    least, share, power = stern
    out = 1.0
    if t < share:
        out = least + (1 - least) * (1 - (1 - t / share) ** power)
    if t > 1 - bow[0]:
        out = min(out, 1 - ((t - (1 - bow[0])) / bow[0]) ** bow[1])
    return max(0.0, out)


class Hull:
    """A ship's hull floating at z = 0, its bow towards u: `long` overall and `wide` amidships,
    its deck `deck` up amidships and rising `sheer` (stern, bow) at its ends, its bulwark
    `bulwark` over that. `rake` is how far its stem and its stern lean out from the waterline to
    the rail."""

    def __init__(
        self,
        long: float,
        wide: float,
        deck: float,
        sheer: tuple[float, float],
        bulwark: float,
        rake: tuple[float, float],
        stern: tuple[float, float, float] = (0.55, 0.22, 2.0),
        bow: tuple[float, float] = (0.30, 2.0),
        tuck: float = 0.86,
    ) -> None:
        self.long, self.wide, self.deck, self.sheer = long, wide, deck, sheer
        self.bulwark, self.rake, self.stern, self.bow = bulwark, rake, stern, bow
        self.tuck = tuck
        self.stations = [k / 26 for k in range(27)]

    def sheer_at(self, t: float) -> float:
        """How high the deck is `t` of the way along."""
        aft, fore = self.sheer
        return (
            self.deck + aft * max(0.0, 1 - t / 0.5) ** 2 + fore * max(0.0, (t - 0.5) / 0.5) ** 2.2
        )

    def point(self, t: float, up: float, inset: float = 0.0) -> tuple[float, float, float]:
        """The spot on the hull's starboard side `t` along it and `up` from the waterline (0) to
        the rail (1)."""
        aft, fore = self.rake
        low, high = -self.long / 2 + aft, self.long / 2 - fore
        u0, u1 = low - aft * up, high + fore * up
        stern = (self.stern[0] * (0.35 + 0.65 * up), self.stern[1], self.stern[2])
        full = _fair(t, stern, (self.bow[0] * (1.25 - 0.25 * up), self.bow[1]))
        half = self.wide / 2 * full * (self.tuck + (1 - self.tuck) * up) - inset
        z = (self.sheer_at(t) + self.bulwark) * up
        return u0 + (u1 - u0) * t, max(half, 0.0), z

    def at(self, t: float, z: float) -> tuple[float, float, float]:
        """The spot on the starboard side `t` along the hull at height `z`."""
        return self.point(t, z / (self.sheer_at(t) + self.bulwark))

    def sides(self, s: Scene, bands: Sequence[tuple[float, float, Paint]], inner: Paint) -> None:
        """The hull's plates in `bands` from the waterline up, each from one share of the way to
        the rail to another, its bulwark's inside and its rail."""
        for side in (-1.0, 1.0):
            for low, high, paint in bands:
                steps = max(1, round((high - low) / 0.34))
                rows = [low + (high - low) * k / steps for k in range(steps + 1)]
                sections = [
                    [(u, side * v, z) for u, v, z in (self.point(t, up) for up in rows)]
                    for t in self.stations
                ]
                for one, two in itertools.pairwise(sections):
                    for j in range(len(rows) - 1):
                        a, b, c, d = one[j], two[j], two[j + 1], one[j + 1]
                        normal = _out_of(a, b, c, side)
                        if normal is not None:
                            s.face([a, b, c], paint, normal, (1, 0, 0))
                        normal = _out_of(a, c, d, side)
                        if normal is not None:
                            s.face([a, c, d], paint, normal, (1, 0, 0))
            for t0, t1 in itertools.pairwise(self.stations):
                deck0 = self.sheer_at(t0) / (self.sheer_at(t0) + self.bulwark)
                deck1 = self.sheer_at(t1) / (self.sheer_at(t1) + self.bulwark)
                corners = [
                    self.point(t0, deck0, 0.14),
                    self.point(t1, deck1, 0.14),
                    self.point(t1, 1.0, 0.14),
                    self.point(t0, 1.0, 0.14),
                ]
                corners = [(u, side * v, z) for u, v, z in corners]
                if corners[0][1] != 0 or corners[1][1] != 0:
                    for a, b, c in (corners[:3], (corners[0], *corners[2:])):
                        normal = _out_of(a, b, c, side)
                        if normal is not None:
                            s.face([a, b, c], inner, (-normal[0], -normal[1], -normal[2]))
                out0, out1 = self.point(t0, 1.0, -0.06), self.point(t1, 1.0, -0.06)
                in0, in1 = self.point(t0, 1.0, 0.16), self.point(t1, 1.0, 0.16)
                rail = [(u, side * v, z + 0.03) for u, v, z in (out0, out1, in1, in0)]
                s.face([rail[0], rail[1], rail[2]], inner.toned(0.9), (0, 0, 1), (1, 0, 0))
                s.face([rail[0], rail[2], rail[3]], inner.toned(0.9), (0, 0, 1), (1, 0, 0))
        for low, high, paint in bands:
            a, b = self.point(0.0, low), self.point(0.0, high)
            s.face(
                [(a[0], -a[1], a[2]), (a[0], a[1], a[2]), (b[0], b[1], b[2]), (b[0], -b[1], b[2])],
                paint,
                (-1, 0, 0),
            )
        self._stern_within(s, inner)

    def _stern_within(self, s: Scene, inner: Paint) -> None:
        """The inside of the stern's bulwark and the rail over it."""
        up = self.sheer_at(0.0) / (self.sheer_at(0.0) + self.bulwark)
        (u0, low, z0), (u1, high, z1) = self.point(0.0, up, 0.14), self.point(0.0, 1.0, 0.14)
        foot, top = u0 + 0.14, u1 + 0.14
        s.face(
            [(foot, -low, z0), (foot, low, z0), (top, high, z1), (top, -high, z1)],
            inner,
            (z1 - z0, 0, u0 - u1),
        )
        wide = self.point(0.0, 1.0)[1]
        rail = [(u1 - 0.06, -wide), (u1 - 0.06, wide), (u1 + 0.16, wide), (u1 + 0.16, -wide)]
        s.face([(u, v, z1 + 0.03) for u, v in rail], inner.toned(0.9), (0, 0, 1))

    def decked(self, s: Scene, paint: Paint) -> None:
        for t0, t1 in itertools.pairwise(self.stations):
            z0, z1 = self.sheer_at(t0), self.sheer_at(t1)
            a = self.point(t0, z0 / (z0 + self.bulwark), 0.1)
            b = self.point(t1, z1 / (z1 + self.bulwark), 0.1)
            s.face(
                [(a[0], -a[1], z0), (b[0], -b[1], z1), (b[0], b[1], z1), (a[0], a[1], z0)],
                paint,
                (0, 0, 1),
                (1, 0, 0),
            )


def _out_of(
    a: Sequence[float], b: Sequence[float], c: Sequence[float], side: float
) -> tuple[float, float, float] | None:
    """The way out of a triangle on a hull's `side`, or None if it has no size."""
    p = [b[k] - a[k] for k in range(3)]
    q = [c[k] - a[k] for k in range(3)]
    n = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    if n[0] ** 2 + n[1] ** 2 + n[2] ** 2 < 1e-12:
        return None
    if n[1] * side < 0 or (n[1] == 0 and n[0] < 0):
        n = (-n[0], -n[1], -n[2])
    return n


def mast(
    s: Scene, u: float, z: tuple[float, float], radius: float, paint: Paint, v: float = 0.0
) -> None:
    s.lathe([(z[0], radius), (z[1], radius * 0.55)], paint, paint, (u, v), 8)


def shrouds(s: Scene, u: float, top: float, foot: float, half: float, spread: float = 0.9) -> None:
    """The stays of a mast down to both rails, with ratlines across them."""
    for side in (-1.0, 1.0):
        feet = [(u + du, side * half, foot) for du in (-spread, 0.0, spread)]
        for at in feet:
            s.rope((u, 0.0, top), at, 0.05, TARRED_ROPE)
        for k in range(2, 9):
            t = k / 10
            a, b = feet[0], feet[-1]
            p = [(a[i] + ((u, 0.0, top)[i] - a[i]) * t) for i in range(3)]
            q = [(b[i] + ((u, 0.0, top)[i] - b[i]) * t) for i in range(3)]
            s.rope(p, q, 0.035, TARRED_ROPE)


def furled(
    s: Scene, a: Sequence[float], b: Sequence[float], fat: float, paint: Paint, ties: int = 6
) -> None:
    """A sail rolled up and tied along a spar from `a` to `b`, lumpy between its ties."""
    ring = [(math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)) for k in range(9)]
    sections = []
    steps = ties * 2
    for k in range(steps + 1):
        t = k / steps
        wide = fat * (0.62 + 0.38 * (k % 2)) * (1 - 0.35 * t)
        at = [a[i] + (b[i] - a[i]) * t for i in range(3)]
        sections.append([(at[0], at[1] + wide * c, at[2] + wide * z - wide * 0.4) for c, z in ring])
    s.skin(sections, paint)
    for k in range(1, ties):
        t = k / ties
        at = [a[i] + (b[i] - a[i]) * t for i in range(3)]
        r = fat * 0.72 * (1 - 0.35 * t)
        for (c0, z0), (c1, z1) in itertools.pairwise(ring):
            s.rope(
                (at[0], at[1] + r * c0, at[2] + r * z0 - r * 0.5),
                (at[0], at[1] + r * c1, at[2] + r * z1 - r * 0.5),
                0.06,
                ROPE,
            )


# An old harbour.

CRANE_BOARDS = Paint((138, 102, 72), Stuff.BOARDS, 0.28)
CRANE_COPPER = Paint((112, 146, 128), Stuff.COPPER)


def treadwheel_crane(
    s: Scene, reach: float = 9.4, load: Callable[[Scene], None] | None = None
) -> None:
    """A slewing harbour crane of timber, after the old one at Lüneburg as measured: a round
    house of boards 8 m across for the treadwheels under a skirt of copper, on it a narrow house
    that turns, and out of that a long boarded jib rising to a gilt ball and vane 17 m up, its
    rope hanging `reach` metres out along u."""
    radius, wall = 3.85, 3.5
    s.lathe(
        [(0.0, radius + 0.18), (0.35, radius + 0.18)],
        Paint((158, 150, 136), Stuff.ASHLAR),
        sides=16,
    )
    s.lathe([(0.35, radius), (wall, radius)], CRANE_BOARDS, sides=16)
    for k in range(16):
        a = math.radians(22.5 * k)
        c, n = math.cos(a), math.sin(a)
        s.bar((radius * c, radius * n, 0.35), (radius * c, radius * n, wall), 0.2, DARK_OAK)
    s.thing()
    s.lathe(
        [(wall - 0.16, radius + 0.5), (wall, radius + 0.5), (6.1, 1.35)], CRANE_COPPER, sides=16
    )
    s.lathe([(5.9, 1.45), (6.35, 1.45)], OAK, sides=12)
    with s.placed(0.0, 0.0, 0.0, 112):
        s.box(
            (radius - 0.1, radius + 0.08),
            (-0.75, 0.75),
            (0.35, 2.6),
            Paint((82, 96, 74), Stuff.BOARDS, 0.3),
        )
    house_u, half, floor, eaves, ridge = (-2.2, 2.1), 1.45, 6.3, 8.9, 11.6
    s.thing()
    s.box(house_u, (-half, half), (floor, eaves), CRANE_BOARDS)
    for side in (-1.0, 1.0):
        s.face(
            [
                (-0.4, side * (half + 0.03), 7.2),
                (0.5, side * (half + 0.03), 7.2),
                (0.5, side * (half + 0.03), 8.2),
                (-0.4, side * (half + 0.03), 8.2),
            ],
            Paint((60, 48, 40), Stuff.BOARDS, 0.22),
            (0, side, 0),
        )
        for at in (house_u[0], 0.9, house_u[1]):
            s.box(
                (at - 0.09, at + 0.09),
                (side * half - 0.06, side * half + 0.06),
                (floor, eaves),
                DARK_OAK,
            )
    s.gable(house_u, (-half, half), (eaves, ridge), CRANE_COPPER, CRANE_BOARDS, 0.22, 0.2)
    # The tail that balances the jib.
    for side in (-0.9, 0.9):
        s.bar((-1.8, side, floor + 0.15), (-3.6, side, floor + 0.15), 0.22, OAK)
    s.box((-3.8, -2.9), (-1.1, 1.1), (floor + 0.02, floor + 0.5), DARK_OAK)
    tip_z, wide = 17.2, 0.62
    foot, root = (house_u[1] - 0.5, floor + 0.1), (house_u[1] - 0.5, ridge - 0.25)
    under, over = (reach, tip_z - 1.25), (reach, tip_z)
    s.thing()
    for side in (-1.0, 1.0):
        at = side * wide
        s.face(
            [
                (foot[0], at, foot[1]),
                (under[0], at * 0.8, under[1]),
                (over[0], at * 0.8, over[1]),
                (root[0], at, root[1]),
            ],
            CRANE_BOARDS,
            (0, side, 0),
        )
        s.bar((foot[0], at * 1.06, foot[1]), (under[0], at * 0.86, under[1]), 0.17, DARK_OAK)
        s.bar((root[0], at * 1.06, root[1]), (over[0], at * 0.86, over[1]), 0.17, DARK_OAK)
        for t in (0.3, 0.6):
            low = [foot[k] + (under[k] - foot[k]) * t for k in range(2)]
            high = [root[k] + (over[k] - root[k]) * t for k in range(2)]
            s.bar((low[0], at * 1.04, low[1]), (high[0], at * 1.04, high[1]), 0.13, DARK_OAK)
    s.face(
        [
            (foot[0], -wide, foot[1]),
            (under[0], -wide * 0.8, under[1]),
            (under[0], wide * 0.8, under[1]),
            (foot[0], wide, foot[1]),
        ],
        CRANE_BOARDS.toned(0.7),
        (1, 0, -1),
    )
    s.face(
        [
            (under[0], -wide * 0.8, under[1]),
            (under[0], wide * 0.8, under[1]),
            (over[0], wide * 0.8, over[1]),
            (over[0], -wide * 0.8, over[1]),
        ],
        CRANE_BOARDS,
        (1, 0, 0),
    )
    for side in (-1.0, 1.0):
        top0, top1 = (root[0] - 0.2, root[1] + 0.62), (over[0] + 0.35, over[1] + 0.50)
        out0 = (root[0] - 0.2, side * (wide + 0.28), root[1] - 0.05)
        out1 = (over[0] + 0.35, side * (wide * 0.8 + 0.24), over[1] - 0.08)
        s.face(
            [out0, out1, (top1[0], 0.0, top1[1]), (top0[0], 0.0, top0[1])],
            CRANE_COPPER,
            (-0.4, side, 1.0),
        )
    s.lathe([(tip_z + 0.35, 0.10), (tip_z + 1.5, 0.05)], IRON, at=(reach, 0.0), sides=6)
    ball(s, reach, 0.0, tip_z + 1.55, 0.26, GOLD, 10)
    s.lathe([(tip_z + 1.8, 0.04), (tip_z + 2.9, 0.03)], IRON, at=(reach, 0.0), sides=6)
    flag(s, (reach - 0.9, 0.0, tip_z + 2.85), 0.95, 0.5, (GOLD,))
    hook = 5.4
    s.rope((reach + 0.1, 0.0, under[1] + 0.2), (reach + 0.1, 0.0, hook), 0.09, ROPE)
    s.box((reach - 0.06, reach + 0.26), (-0.14, 0.14), (hook - 0.1, hook + 0.35), IRON)
    if load is not None:
        with s.placed(reach + 0.1, 0.0, hook - 1.7):
            load(s)
            for du, dv in ((-0.5, -0.4), (-0.5, 0.4), (0.5, -0.4), (0.5, 0.4)):
                s.rope((0.0, 0.0, 1.62), (du, dv, 0.55), 0.05, ROPE)


INFILL = Paint((176, 92, 66), Stuff.BRICK)
LIMEWASH = Paint((234, 228, 210), Stuff.PLASTER)
SHUTTER = Paint((72, 104, 84), Stuff.BOARDS, 0.22)
OX_BLOOD = Paint((132, 50, 42), Stuff.BOARDS, 0.24)
PANTILES = Paint((168, 84, 60), Stuff.TILES)
FIELDSTONE = Paint((150, 144, 130), Stuff.ASHLAR)
CASEMENT = Paint((236, 232, 220), Stuff.WINDOW, 2, 2)


class Wall:
    """A wall of a building, to lay doors, windows and timbers on: `a` and `b` are its feet as it
    is seen from outside, from its left end to its right."""

    def __init__(self, s: Scene, a: Sequence[float], b: Sequence[float]) -> None:
        self.s = s
        self.a = a
        du, dv = b[0] - a[0], b[1] - a[1]
        self.long = math.hypot(du, dv)
        self.way = (du / self.long, dv / self.long)
        self.out = (-self.way[1], self.way[0])

    def spot(self, along: float, z: float, out: float = 0.0) -> tuple[float, float, float]:
        (du, dv), (nu, nv) = self.way, self.out
        return (self.a[0] + du * along + nu * out, self.a[1] + dv * along + nv * out, z)

    def patch(
        self, along: tuple[float, float], z: tuple[float, float], paint: Paint, out: float = 0.03
    ) -> None:
        """A flat patch standing `out` from the wall."""
        (l0, l1), (z0, z1) = along, z
        s0, s1, s2, s3 = (
            self.spot(l0, z0, out),
            self.spot(l1, z0, out),
            self.spot(l1, z1, out),
            self.spot(l0, z1, out),
        )
        self.s.face([s0, s1, s2, s3], paint, (*self.out, 0.0))

    def slant(
        self,
        p: tuple[float, float],
        q: tuple[float, float],
        wide: float,
        paint: Paint,
        out: float = 0.05,
    ) -> None:
        """A timber `wide` laid on the wall from `p` to `q`, each along it and up."""
        dl, dz = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dl, dz) or 1.0
        nl, nz = -dz / length * wide / 2, dl / length * wide / 2
        self.s.face(
            [
                self.spot(p[0] - nl, p[1] - nz, out),
                self.spot(q[0] - nl, q[1] - nz, out),
                self.spot(q[0] + nl, q[1] + nz, out),
                self.spot(p[0] + nl, p[1] + nz, out),
            ],
            paint,
            (*self.out, 0.0),
        )

    def block(
        self, along: tuple[float, float], z: tuple[float, float], out: float, paint: Paint
    ) -> None:
        """A block standing `out` from the wall, such as a sill, a cornice or a step."""
        (l0, l1), (z0, z1) = along, z
        corners = [
            self.spot(l0, 0.0)[:2],
            self.spot(l1, 0.0)[:2],
            self.spot(l1, 0.0, out)[:2],
            self.spot(l0, 0.0, out)[:2],
        ]
        self.s.prism(corners, (z0, z1), paint)

    def window(
        self,
        middle: float,
        low: float,
        wide: float,
        high: float,
        paint: Paint = CASEMENT,
        shutters: Paint | None = None,
        sill: Paint | None = None,
    ) -> None:
        self.patch((middle - wide / 2, middle + wide / 2), (low, low + high), paint, 0.04)
        if sill is not None:
            self.block(
                (middle - wide / 2 - 0.1, middle + wide / 2 + 0.1), (low - 0.14, low), 0.16, sill
            )
        if shutters is not None:
            leaf = wide * 0.52
            for at in (middle - wide / 2 - leaf, middle + wide / 2):
                self.patch((at, at + leaf), (low - 0.04, low + high + 0.04), shutters, 0.08)


def walls_of(s: Scene, half_u: float, half_v: float) -> list[Wall]:
    """The four walls of a building round its middle: the long one facing +v, the end at +u, the
    long one facing -v and the end at -u."""
    a, b = half_u, half_v
    return [
        Wall(s, (-a, b), (a, b)),
        Wall(s, (a, b), (a, -b)),
        Wall(s, (a, -b), (-a, -b)),
        Wall(s, (-a, -b), (-a, b)),
    ]


def timber_warehouse(s: Scene, long: float = 17.0, deep: float = 10.0) -> None:
    """A merchants' warehouse of three floors by the quay: brick below, oak frames filled with
    brick above under a steep roof of pantiles, loading doors one over another up the middle of
    both long sides to a hoist in a gabled dormer, its ridge along u."""
    hu, hv = long / 2, deep / 2
    ground, eaves, ridge = 3.3, 8.6, 15.4
    s.box((-hu - 0.12, hu + 0.12), (-hv - 0.12, hv + 0.12), (0.0, 0.7), FIELDSTONE)
    s.box((-hu, hu), (-hv, hv), (0.7, eaves), INFILL)
    post, rail = 0.24, 0.26
    for number, wall in enumerate(walls_of(s, hu, hv)):
        length = wall.long
        long_side = number % 2 == 0
        bays = round(length / 1.7)
        for low, high in ((ground, ground + rail), (6.0, 6.0 + rail), (eaves - rail, eaves)):
            wall.patch((0.0, length), (low, high), DARK_OAK, 0.07)
        for k in range(bays + 1):
            at = length * k / bays
            a, b = max(0.0, at - post / 2), min(length, at + post / 2)
            wall.patch((a, b), (ground, eaves), DARK_OAK, 0.06)
        for low, high in ((ground + rail, 6.0), (6.0 + rail, eaves - rail)):
            step = length / bays
            for at, way in ((step * 0.06, 1.0), (length - step * 0.06, -1.0)):
                wall.slant((at, low), (at + way * step * 0.9, high), 0.2, DARK_OAK)
        middle = length / 2
        if long_side:
            for low, high in ((0.1, 2.75), (3.65, 5.85), (6.35, 8.2)):
                wall.patch((middle - 1.15, middle + 1.15), (low, high), DARK_OAK, 0.09)
                wall.patch((middle - 1.0, middle + 1.0), (low + 0.02, high - 0.14), OX_BLOOD, 0.11)
                wall.patch((middle - 0.04, middle + 0.04), (low, high - 0.14), DARK_OAK, 0.13)
                for hinge in (low + 0.4, high - 0.6):
                    for side in (-1.0, 1.0):
                        wall.patch(
                            tuple(sorted((middle + side * 0.95, middle + side * 0.3))),  # type: ignore[arg-type]
                            (hinge, hinge + 0.1),
                            IRON,
                            0.14,
                        )
            for k in range(bays):
                at = length * (k + 0.5) / bays
                if abs(at - middle) < 1.9:
                    continue
                wall.window(
                    at,
                    1.35,
                    0.95,
                    1.1,
                    Paint((224, 218, 202), Stuff.WINDOW, 2, 2),
                    SHUTTER,
                    FIELDSTONE,
                )
                if k % 2 == 0:
                    wall.window(at, 4.15, 0.8, 1.0)
                    wall.window(at, 6.75, 0.8, 0.85)
        else:
            wall.window(middle - length * 0.25, 1.35, 0.95, 1.1, CASEMENT, SHUTTER, FIELDSTONE)
            wall.window(middle + length * 0.25, 1.35, 0.95, 1.1, CASEMENT, SHUTTER, FIELDSTONE)
            for low in (4.15, 6.75):
                for side in (-0.5, 0.5):
                    wall.window(middle + side * length * 0.36, low, 0.8, 0.95)
    s.thing()
    gable = Paint((150, 118, 84), Stuff.BOARDS, 0.3)
    s.gable((-hu, hu), (-hv, hv), (eaves + 0.12, ridge), PANTILES, gable, 0.55, 0.4)
    for end, way in ((-hu, -1.0), (hu, 1.0)):
        for z0, z1 in ((10.0, 11.0), (12.2, 13.0)):
            half = 0.42
            at = end + way * 0.05
            corners = [(at, -half, z0), (at, half, z0), (at, half, z1), (at, -half, z1)]
            s.face(corners, CASEMENT, (way, 0, 0))
    s.box(
        (-hu - 0.42, hu + 0.42), (-0.16, 0.16), (ridge - 0.06, ridge + 0.16), PANTILES.toned(0.85)
    )
    for side in (-1.0, 1.0):
        with s.placed(0.0, side * hv, 0.0, 90 * side):
            _hoist_dormer(s, eaves, ridge, hv)
    for at in (-hu + 2.6, hu - 2.9):
        s.box((at - 0.45, at + 0.45), (0.5, 1.3), (12.2, 16.6), INFILL.toned(0.9))
        s.box((at - 0.55, at + 0.55), (0.4, 1.4), (16.6, 16.85), FIELDSTONE)


def _hoist_dormer(s: Scene, eaves: float, ridge: float, half: float) -> None:
    """The gabled dormer over a warehouse's loading doors, facing +u from the wall at u = 0, its
    beam out over the yard with a rope and a load."""
    front, wide = 0.28, 1.55
    top = eaves + 2.5
    board = Paint((150, 118, 84), Stuff.BOARDS, 0.26)
    s.thing()
    s.box((-half * 0.62, front), (-wide, wide), (eaves - 0.5, top), board)
    s.gable((-half * 0.8, front), (-wide, wide), (top, top + 1.9), PANTILES, board, 0.3, 0.45)
    at = front + 0.04
    s.face(
        [
            (at, -0.85, eaves + 0.2),
            (at, 0.85, eaves + 0.2),
            (at, 0.85, eaves + 2.2),
            (at, -0.85, eaves + 2.2),
        ],
        OX_BLOOD,
        (1, 0, 0),
    )
    s.face(
        [
            (at + 0.01, -0.04, eaves + 0.2),
            (at + 0.01, 0.04, eaves + 0.2),
            (at + 0.01, 0.04, eaves + 2.2),
            (at + 0.01, -0.04, eaves + 2.2),
        ],
        DARK_OAK,
        (1, 0, 0),
    )
    s.bar((front - 0.6, 0.0, top + 0.85), (front + 1.75, 0.0, top + 0.85), 0.2, DARK_OAK, 0.26)
    s.bar((front, 0.0, top + 0.1), (front + 1.1, 0.0, top + 0.75), 0.12, DARK_OAK)
    s.rope((front + 1.55, 0.0, top + 0.7), (front + 1.55, 0.0, 4.4), 0.07, ROPE)
    with s.placed(front + 1.55, 0.0, 3.4):
        crate(s, 0.9, 1.05)


def harbour_house(s: Scene) -> None:
    """The harbour master's house: two low floors of whitewashed plaster with green shutters
    under red pantiles, a door with a hood and steps, its ridge along u and its front at +v."""
    hu, hv, eaves, ridge = 4.6, 3.6, 5.0, 8.4
    s.box((-hu - 0.08, hu + 0.08), (-hv - 0.08, hv + 0.08), (0.0, 0.5), FIELDSTONE)
    s.box((-hu, hu), (-hv, hv), (0.5, eaves), LIMEWASH)
    for number, wall in enumerate(walls_of(s, hu, hv)):
        length = wall.long
        wall.block((0.0, length), (eaves - 0.2, eaves), 0.12, Paint((210, 202, 182)))
        spots = (0.18, 0.5, 0.82) if number % 2 == 0 else (0.28, 0.72)
        for k, share in enumerate(spots):
            at = length * share
            if number % 2 == 0 and k == 1:
                wall.patch((at - 0.62, at + 0.62), (0.5, 2.75), Paint((210, 202, 182)), 0.06)
                wall.patch((at - 0.48, at + 0.48), (0.5, 2.62), SHUTTER, 0.09)
                wall.block((at - 0.8, at + 0.8), (0.0, 0.48), 0.85, FIELDSTONE)
                wall.block((at - 0.85, at + 0.85), (2.78, 2.94), 0.7, OAK)
            else:
                wall.window(at, 1.15, 0.85, 1.2, CASEMENT, SHUTTER, FIELDSTONE)
            wall.window(at, 3.35, 0.8, 1.05, CASEMENT, SHUTTER, FIELDSTONE)
    s.thing()
    s.gable((-hu, hu), (-hv, hv), (eaves + 0.14, ridge), PANTILES, LIMEWASH, 0.4, 0.25)
    for end, way in ((-hu, -1.0), (hu, 1.0)):
        at = end + way * 0.04
        s.face(
            [(at, -0.35, 5.7), (at, 0.35, 5.7), (at, 0.35, 6.6), (at, -0.35, 6.6)],
            CASEMENT,
            (way, 0, 0),
        )
    s.box(
        (-hu - 0.25, hu + 0.25), (-0.15, 0.15), (ridge - 0.06, ridge + 0.14), PANTILES.toned(0.85)
    )
    for at in (-hu + 0.8, hu - 0.8):
        s.box((at - 0.4, at + 0.4), (-0.4, 0.4), (ridge - 0.9, ridge + 1.3), INFILL)
        s.box((at - 0.48, at + 0.48), (-0.48, 0.48), (ridge + 1.3, ridge + 1.5), FIELDSTONE)
        s.lathe(
            [(ridge + 1.5, 0.15), (ridge + 1.95, 0.12)], Paint((176, 96, 64)), at=(at, 0.0), sides=8
        )


def open_shed(s: Scene, long: float = 9.0, deep: float = 5.0) -> None:
    """A shed of old boards open along +v, its roof of shingles sloping down to oak posts."""
    hu, hv = long / 2, deep / 2
    back, front = 4.1, 3.0
    wood = Paint((132, 108, 82), Stuff.BOARDS, 0.3)
    s.box((-hu, hu), (-hv, -hv + 0.16), (0.0, back), wood)
    for end in (-1.0, 1.0):
        at = end * hu
        s.face([(at, -hv, 0.0), (at, hv * 0.5, 0.0), (at, hv * 0.5, 3.3), (at, -hv, back)], wood)
    bays = round(long / 3)
    for k in range(bays + 1):
        at = -hu + long * k / bays
        s.box((at - 0.12, at + 0.12), (hv - 0.24, hv), (0.0, front), OAK)
        s.bar((at, hv - 0.12, front - 0.1), (at, -hv, back - 0.1), 0.16, OAK)
    s.box((-hu, hu), (hv - 0.24, hv), (front - 0.2, front), OAK)
    over = 0.45
    rise = (back - front) / deep
    a, b = -hu - over, hu + over
    low, high = front - over * rise + 0.12, back + over * rise + 0.12
    roof = Paint((142, 122, 98), Stuff.SHINGLES)
    s.thing()
    s.face(
        [(a, hv + over, low), (b, hv + over, low), (b, -hv - over, high), (a, -hv - over, high)],
        roof,
        (0, rise, 1),
    )
    s.face(
        [
            (a, hv + over, low - 0.16),
            (b, hv + over, low - 0.16),
            (b, hv + over, low),
            (a, hv + over, low),
        ],
        roof.toned(0.6),
        (0, 1, 0),
    )
    for at, way in ((a, -1.0), (b, 1.0)):
        s.face(
            [
                (at, hv + over, low - 0.16),
                (at, -hv - over, high - 0.16),
                (at, -hv - over, high),
                (at, hv + over, low),
            ],
            roof.toned(0.7),
            (way, 0, 0),
        )


TAN_SAIL = Paint((150, 70, 46), Stuff.CANVAS)
SPAR = Paint((190, 148, 92), Stuff.TIMBER)


def galeas(s: Scene) -> None:
    """A coasting galeas 24 m long: a tarred hull with a green strake and a white rail, a round
    bow with a long bowsprit, two masts with their tan sails furled, hatches open over a hold of
    sacks, a deckhouse, a boat in davits and a wheel by the stern."""
    hull = Hull(
        23.0, 6.0, 1.45, (0.75, 1.15), 0.75, (1.5, 0.9), (0.62, 0.20, 2.0), (0.24, 1.9), 0.90
    )
    tar = Paint((58, 52, 50), Stuff.HULL)
    hull.sides(
        s,
        [
            (0.0, 0.16, Paint((128, 60, 46), Stuff.HULL)),
            (0.16, 0.62, tar),
            (0.62, 0.80, Paint((66, 112, 84))),
            (0.80, 1.0, Paint((232, 226, 208))),
        ],
        Paint((196, 172, 128)),
    )
    hull.decked(s, DECK)
    deck = hull.deck
    for side in (-1.0, 1.0):
        s.thing()
        u0 = hull.at(0.42, 1.2)
        with s.placed(u0[0], side * (u0[1] + 0.14), 0.95, roll=0.0):
            s.prism(
                [(-1.5, -0.07), (1.1, -0.07), (1.1, 0.07), (-1.5, 0.07)],
                (-0.75, 1.05),
                Paint((126, 86, 56), Stuff.TIMBER),
            )
    # The holds.
    for u0, u1, open_ in ((0.4, 4.4, True), (-4.6, -1.6, False)):
        z = deck + 0.04
        s.box((u0 - 0.14, u1 + 0.14), (-1.5, 1.5), (z, z + 0.5), OAK)
        if open_:
            s.face(
                [
                    (u0, -1.35, z + 0.51),
                    (u1, -1.35, z + 0.51),
                    (u1, 1.35, z + 0.51),
                    (u0, 1.35, z + 0.51),
                ],
                Paint((44, 36, 30)),
                (0, 0, 1),
            )
            with s.placed((u0 + u1) / 2, 0.0, z + 0.3):
                sacks(s, 3, 4, 2, 5)
        else:
            s.box((u0, u1), (-1.36, 1.36), (z + 0.5, z + 0.66), TARPAULIN)
    s.box(
        (-9.2, -5.9),
        (-1.5, 1.5),
        (deck + 0.2, deck + 1.95),
        Paint((226, 218, 196), Stuff.BOARDS, 0.3),
    )
    s.box((-9.4, -5.7), (-1.7, 1.7), (deck + 1.95, deck + 2.1), Paint((76, 108, 88)))
    for side in (-1.0, 1.0):
        for at in (-8.5, -7.5, -6.6):
            s.face(
                [
                    (at - 0.24, side * 1.53, deck + 1.0),
                    (at + 0.24, side * 1.53, deck + 1.0),
                    (at + 0.24, side * 1.53, deck + 1.5),
                    (at - 0.24, side * 1.53, deck + 1.5),
                ],
                Paint((214, 176, 84), Stuff.WINDOW, 1, 1),
                (0, side, 0),
            )
    s.box((-8.2, -7.6), (0.6, 1.1), (deck + 2.1, deck + 2.9), IRON)
    with s.placed(-10.0, 0.0, deck + 0.55):
        with s.placed(turn=90):
            wheel(s, 0.0, 0.0, 0.6, 8, OAK)
        s.box((-0.3, -0.1), (-0.2, 0.2), (0.0, 0.9), OAK)
    # Masts and what hangs on them.
    main, mizzen = 5.2, -5.2
    mast(s, main, (deck, 17.6), 0.21, SPAR)
    mast(s, mizzen, (deck, 13.0), 0.17, SPAR)
    for u, top in ((main, 17.6), (mizzen, 13.0)):
        ball(s, u, 0.0, top + 0.08, 0.13, GOLD, 8)
    s.bar((10.2, 0.0, 2.9), (15.4, 0.0, 4.5), 0.24, SPAR)
    boom = [(main - 0.3, 0.0, 4.4), (mizzen + 1.3, 0.0, 4.9)]
    gaff = [(main - 0.3, 0.0, 5.7), (mizzen + 2.2, 0.0, 6.4)]
    s.bar(*boom, 0.2, SPAR)
    furled(s, (main - 0.5, 0.0, 5.05), (mizzen + 1.6, 0.0, 5.55), 0.52, TAN_SAIL, 7)
    s.bar(*gaff, 0.17, SPAR)
    boom = [(mizzen - 0.3, 0.0, 4.6), (-12.9, 0.0, 5.2)]
    s.bar(*boom, 0.17, SPAR)
    furled(s, (mizzen - 0.4, 0.0, 5.15), (-12.2, 0.0, 5.6), 0.42, TAN_SAIL, 6)
    s.bar((mizzen - 0.3, 0.0, 5.8), (-11.4, 0.0, 6.2), 0.14, SPAR)
    furled(s, (9.4, 0.0, 2.95), (14.6, 0.0, 4.5), 0.26, TAN_SAIL.toned(1.1), 5)
    half = hull.wide / 2 - 0.05
    shrouds(s, main, 14.2, hull.deck + 0.95, half)
    shrouds(s, mizzen, 10.4, hull.deck + 1.1, half * 0.92, 0.7)
    for a, b in (
        ((main, 0.0, 17.2), (15.2, 0.0, 4.5)),
        ((main, 0.0, 14.2), (11.6, 0.0, 3.4)),
        ((main, 0.0, 17.0), (mizzen, 0.0, 12.6)),
        ((mizzen, 0.0, 12.6), (-12.4, 0.0, 5.3)),
        ((main, 0.0, 12.0), (mizzen + 2.4, 0.0, 6.3)),
        ((mizzen, 0.0, 10.0), (-11.2, 0.0, 6.2)),
    ):
        s.rope(a, b, 0.05, TARRED_ROPE)
    blue_peter(s, (main, 0.0, 17.5), -1.9)
    for at in ((7.9, 0.9), (7.4, -1.0)):
        with s.placed(*at, hull.sheer_at(0.83) + 0.05):
            rope_coil(s, 0.4)
    s.box((7.9, 8.5), (-0.5, 0.5), (deck + 0.4, deck + 1.1), IRON)


def rowing_boat(s: Scene, paint: Paint, oars: bool = True) -> None:
    """An open boat of 5 m with its thwarts and oars."""
    hull = Hull(5.2, 1.8, 0.32, (0.16, 0.30), 0.26, (0.3, 0.35), (0.6, 0.3, 2.0), (0.46, 1.8), 0.72)
    hull.sides(s, [(0.0, 0.72, paint), (0.72, 1.0, Paint((230, 224, 206)))], Paint((170, 132, 88)))
    for t0, t1 in itertools.pairwise(hull.stations):
        a, b = hull.point(t0, 0.3, 0.1), hull.point(t1, 0.3, 0.1)
        s.face(
            [(a[0], -a[1], 0.16), (b[0], -b[1], 0.16), (b[0], b[1], 0.16), (a[0], a[1], 0.16)],
            Paint((132, 98, 66), Stuff.PLANKS, 0.2),
            (0, 0, 1),
            (1, 0, 0),
        )
    for at in (-1.3, 0.0, 1.2):
        s.box((at - 0.14, at + 0.14), (-0.76, 0.76), (0.40, 0.46), PINE)
    if oars:
        for side in (-0.35, 0.35):
            s.bar((-1.9, side, 0.52), (1.7, side * 0.7, 0.56), 0.08, PINE)


def upturned_boat(s: Scene, paint: Paint) -> None:
    """A boat lying keel up on trestles to be tarred."""
    for at in (-1.4, 1.4):
        s.box((at - 0.08, at + 0.08), (-0.9, 0.9), (0.42, 0.56), OAK)
        for side in (-0.8, 0.8):
            s.bar((at - 0.25, side, 0.0), (at, side, 0.5), 0.1, OAK)
            s.bar((at + 0.25, side, 0.0), (at, side, 0.5), 0.1, OAK)
    sections = []
    for k in range(13):
        t = k / 12
        full = _fair(t, (0.5, 0.35, 2.0), (0.45, 1.8))
        half, high = 0.9 * full, 0.72 * (0.35 + 0.65 * full)
        sections.append(
            [
                (-2.6 + 5.2 * t, half * math.cos(a), 0.56 + high * math.sin(a))
                for a in (math.pi * j / 8 for j in range(9))
            ]
        )
    s.skin(sections, paint, (0.0, 0.5))
    s.bar((-2.6, 0.0, 0.95), (2.5, 0.0, 1.0), 0.1, OAK, 0.14)


def net_rack(s: Scene, long: float = 7.0) -> None:
    """Fishing nets hung over poles to dry."""
    for at in (-long / 2, 0.0, long / 2):
        s.post(at, 0.0, (0.0, 2.7), 0.09, WEATHERED, sides=6)
    for z in (2.55, 1.7):
        s.bar((-long / 2, 0.0, z), (long / 2, 0.0, z), 0.09, WEATHERED)
    net = Paint((120, 100, 74), Stuff.CANVAS)
    steps = 16
    for side in (-1.0, 1.0):
        with s.thin():
            for k in range(steps):
                a, b = -long / 2 + long * k / steps, -long / 2 + long * (k + 1) / steps
                low = [0.55 + 0.35 * math.sin(k * 1.9 + side) for k in (k, k + 1)]
                out = [0.35 + 0.16 * math.sin(k * 2.6) for k in (k, k + 1)]
                if k % 5 == 4:
                    continue
                s.face(
                    [
                        (a, side * out[0], low[0]),
                        (b, side * out[1], low[1]),
                        (b, 0.0, 2.62),
                        (a, 0.0, 2.62),
                    ],
                    net.toned(0.92 + 0.1 * (k % 2)),
                )


STRIPES = (
    (Paint((196, 62, 50), Stuff.CANVAS), Paint((238, 232, 216), Stuff.CANVAS)),
    (Paint((58, 100, 148), Stuff.CANVAS), Paint((238, 232, 216), Stuff.CANVAS)),
    (Paint((84, 132, 92), Stuff.CANVAS), Paint((238, 232, 216), Stuff.CANVAS)),
)
FISH = Paint((186, 196, 204))


def fish_stall(s: Scene, stripe: int = 0) -> None:
    """A stall selling the catch, its trays of fish on a sloping board under a striped awning,
    its front to +v."""
    hu, hv = 1.7, 1.0
    for u in (-hu, hu):
        s.post(u, -hv, (0.0, 2.9), 0.06, OAK, sides=6)
        s.post(u, hv, (0.0, 2.35), 0.06, OAK, sides=6)
    s.box((-hu, hu), (-0.5, hv - 0.2), (0.72, 0.82), CRATE)
    for u in (-hu + 0.2, hu - 0.2):
        for v in (-0.4, hv - 0.35):
            s.box((u - 0.05, u + 0.05), (v - 0.05, v + 0.05), (0.0, 0.72), OAK)
    for k in range(4):
        u = -1.28 + 0.85 * k
        s.box((u - 0.37, u + 0.37), (-0.42, hv - 0.28), (0.82, 0.94), CRATE.toned(1.1))
        tone = (1.0, 0.82, 1.12, 0.92)[k]
        s.box((u - 0.31, u + 0.31), (-0.36, hv - 0.34), (0.90, 1.0), FISH.toned(tone))
    bands = 8
    for k in range(bands):
        a, b = -hu - 0.2 + (2 * hu + 0.4) * k / bands, -hu - 0.2 + (2 * hu + 0.4) * (k + 1) / bands
        paint = STRIPES[stripe % len(STRIPES)][k % 2]
        s.face(
            [(a, hv + 0.35, 2.3), (b, hv + 0.35, 2.3), (b, -hv - 0.2, 2.95), (a, -hv - 0.2, 2.95)],
            paint,
        )
        s.face(
            [
                (a, hv + 0.36, 2.02),
                (b, hv + 0.36, 2.02),
                (b, hv + 0.36, 2.32),
                (a, hv + 0.36, 2.32),
            ],
            paint.toned(0.92),
        )
    with s.placed(1.0, hv + 0.8, 0.0):
        basket(s)
    with s.placed(0.2, hv + 0.95, 0.0):
        basket(s)


def basket(s: Scene) -> None:
    """A round basket full of fish."""
    s.lathe([(0.0, 0.28), (0.42, 0.38)], Paint((166, 126, 76), Stuff.PLANKS, 0.12), sides=10)
    s.lathe([(0.38, 0.35), (0.50, 0.18)], FISH, FISH, sides=10)


def pump(s: Scene) -> None:
    """A town pump over its trough."""
    s.box((-0.3, 0.3), (-0.3, 0.3), (0.0, 1.7), OAK)
    s.box((-0.4, 0.4), (-0.4, 0.4), (1.7, 1.86), DARK_OAK)
    s.bar((0.3, 0.0, 1.2), (0.85, 0.0, 1.12), 0.12, IRON)
    s.bar((-0.2, 0.0, 1.55), (-0.95, 0.0, 0.9), 0.08, IRON)
    s.box((0.5, 2.1), (-0.5, 0.5), (0.0, 0.62), FIELDSTONE)
    s.face(
        [(0.62, -0.38, 0.63), (1.98, -0.38, 0.63), (1.98, 0.38, 0.63), (0.62, 0.38, 0.63)],
        Paint((84, 128, 146)),
        (0, 0, 1),
    )


def lobster_pot(s: Scene) -> None:
    ring = [(math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)) for k in range(7)]
    sections = [[(u, 0.32 * c, 0.46 * z) for c, z in ring] for u in (-0.45, 0.45)]
    s.skin(sections, Paint((150, 116, 72), Stuff.BOARDS, 0.14), (0.0, 0.0))
    for k in (0, 1):
        s.face(sections[k], Paint((92, 72, 50)))


def jetty(s: Scene, long: float, wide: float, water: float) -> None:
    """A jetty of weathered planks on tarred piles running out along u over water lying at
    `water`."""
    deck = Paint((164, 142, 112), Stuff.PLANKS, 0.3)
    s.face(
        [
            (0.0, -wide / 2, 0.0),
            (0.0, wide / 2, 0.0),
            (long, wide / 2, 0.0),
            (long, -wide / 2, 0.0),
        ],
        deck,
        (0, 0, 1),
    )
    for side in (-wide / 2, wide / 2):
        s.box((0.0, long), (side - 0.1, side + 0.1), (-0.34, 0.04), OAK)
    s.box((long - 0.1, long + 0.08), (-wide / 2, wide / 2), (-0.34, 0.04), OAK)
    bays = round(long / 2.6)
    for k in range(1, bays + 1):
        at = long * k / bays - 0.2
        s.box((at - 0.12, at + 0.12), (-wide / 2 - 0.2, wide / 2 + 0.2), (-0.6, -0.34), DARK_OAK)
        for side in (-wide / 2, wide / 2):
            s.post(at, side, (water - 0.1, 0.85 if k % 2 == 0 else 0.1), 0.17, TARRED, WEATHERED, 8)
