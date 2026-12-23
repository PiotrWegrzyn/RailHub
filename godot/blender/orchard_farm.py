"""The fruit farm of the Godot trial, after the game's own (`railroads.ui.pixel.art.estates.orchard`), in metres: a farmhouse of cream
limewash with a pear trained flat over its gable, a fruit store of tarred boards with its white doors folded back on crates of
apples, a brick dovecote and a cider press.

The store is drawn with its doors to the viewer, -y, and then turned to look along -x, into the sun.
"""

import math
import random
from itertools import pairwise

from building_kit import FOLIAGE, IRON, LACE, MARIGOLD, OAK, PETUNIA, WHITE, cuts, plaster
from farm_kit import SHADE, STRAW, Farm
from mathutils import Vector, noise
from station_kit import DEAL, HOOP, STAVES
from town_kit import Townhouse
from train_kit import Paint, patches

CREAM = Paint((255, 232, 190), "matte")
ROOF = Paint((112, 36, 22), "matte")
STORE_ROOF = Paint((142, 54, 32), "matte")
TILE = Paint((158, 46, 20), "matte")
FOOT = Paint((150, 62, 40), "matte")
JOINT = Paint((150, 116, 88), "matte")
TAR = Paint((50, 47, 46), "matte")
GREEN = Paint((52, 112, 34), "matte")
CART_GREEN = Paint((46, 92, 44), "matte")
LADDER_WOOD = Paint((214, 170, 104), "matte")
WICKER = Paint((186, 134, 70), "matte")
POMACE = Paint((126, 80, 34), "matte")
CIDER = Paint((206, 136, 34), "matte")
LEDGE = Paint((190, 170, 142), "matte")
DOVE = Paint((250, 248, 240), "matte")
PEAR = Paint((224, 194, 62), "matte")
APPLES = (
    Paint((188, 24, 20), "matte"),
    Paint((212, 60, 30), "matte"),
    Paint((140, 170, 44), "matte"),
    Paint((168, 20, 26), "matte"),
)
PEAR_LEAVES = (
    Paint((42, 92, 30), "matte"),
    Paint((66, 122, 38), "matte"),
    Paint((108, 158, 58), "matte"),
)
BLOOMS = (
    Paint((214, 34, 48), "matte"),
    MARIGOLD,
    Paint((250, 246, 232), "matte"),
    Paint((168, 84, 186), "matte"),
    PETUNIA,
)

HOUSE_AT = -11.6, 3.7
STORE_AT = 12.0, 1.4
DOVECOTE_AT = -21.4, 4.4
PRESS_AT = 1.6, 4.6
CART_AT = 5.2, -3.2, -24.0
CRATE_LONG, CRATE_DEEP, CRATE_HIGH = 0.6, 0.45, 0.32


class Fruitery(Farm, Townhouse):
    """A fruit farm: its house, its store and what stands about its yard."""

    def crate(self, fruit: Paint | None, rng: random.Random) -> None:
        """A slatted picking crate about the origin, heaped with `fruit` or left dark inside."""
        x, y, high = CRATE_LONG / 2, CRATE_DEEP / 2, CRATE_HIGH
        wood = DEAL.varied(rng, 0.12)
        with self.slight():
            for turn, long, deep in ((0, x, y), (90, y, x), (180, x, y), (270, y, x)):
                with self.on_wall(turn, deep):
                    back = [(-long, 0), (long, 0), (long, high - 0.03), (-long, high - 0.03)]
                    self.face([(u, 0.014, v) for u, v in back], wood.shaded(0.36), (0, -1, 0))
                    for k in range(3):
                        z0 = 0.008 + 0.106 * k
                        slat = [(-long, z0), (long, z0), (long, z0 + 0.08), (-long, z0 + 0.08)]
                        self.face([(u, 0, v) for u, v in slat], wood.varied(rng, 0.1), (0, -1, 0))
                    with self.fine():
                        for way in (-1, 1):
                            self.box(
                                sorted((way * long, way * (long - 0.05))),
                                (-0.012, 0.0),
                                (0, high),
                                wood.shaded(1.1),
                            )
            if fruit is None:
                lid = [(-x, -y), (x, -y), (x, y), (-x, y)]
                self.face([(u, v, high - 0.03) for u, v in lid], wood.shaded(0.4), (0, 0, 1))
            else:
                with self.moved(z=high - 0.15):
                    self._heaped((x - 0.02, 0.02 - y, y - 0.02), fruit, rng)

    def crates(self, stacks: list[tuple[float, float, int]], rng: random.Random) -> None:
        """Stacks of crates, each at a spot and so many high, only the topmost heaped."""
        for u, v, many in stacks:
            for k in range(many):
                fruit = rng.choice((*APPLES, PEAR))
                with self.moved(
                    u + rng.uniform(-0.03, 0.03),
                    v + rng.uniform(-0.03, 0.03),
                    k * (CRATE_HIGH + 0.012),
                    rng.uniform(-5, 5),
                ):
                    self.crate(fruit if k == many - 1 else None, rng)

    def basket(self, fruit: Paint, rng: random.Random) -> None:
        """A round picking basket with a bow handle, heaped with fruit."""
        with self.slight():
            sides = [(0.0, 0.2), (0.12, 0.25), (0.28, 0.29), (0.31, 0.3), (0.31, 0.25)]
            for k, (one, two) in enumerate(pairwise(sides)):
                self.turned(
                    (0, 0, 0),
                    (0, 0, 1),
                    [one, two],
                    WICKER.shaded(0.86 + 0.09 * k),
                    12,
                    caps=False,
                )
            self.ball((0, 0, 0.26), 0.25, fruit.shaded(0.8), 10, 0.5)
            hoop = [
                (0.29 * math.cos(t), 0, 0.3 + 0.32 * math.sin(t))
                for t in (math.pi * k / 8 for k in range(9))
            ]
            self.pipe(hoop, 0.018, WICKER.shaded(0.7), 5, 0.0)
            with self.fine():
                for _ in range(26):
                    t, r = rng.uniform(0, math.tau), 0.22 * math.sqrt(rng.random())
                    at = Vector((r * math.cos(t), r * math.sin(t), 0.36 - 1.4 * r * r))
                    self._fruit(at, 0.056, fruit.varied(rng, 0.18), rng)

    def picking_ladder(self, x: float, tall: float, out: float) -> None:
        """A long ladder leant on a wall, splayed at its foot and narrow at its top."""
        with self.slight():
            foot, head = 0.36, 0.13
            for side in (-1, 1):
                a, b = (x + side * foot, -out, 0.0), (x + side * head, -0.09, tall)
                self.bar([a, b], 0.075, 0.05, LADDER_WOOD, (0, -1, 0))
            n = round(tall / 0.32)
            for k in range(1, n):
                t = k / n
                half = foot + (head - foot) * t
                y, z = -out + (out - 0.09) * t, tall * t
                self.box(
                    (x - half, x + half),
                    (y - 0.022, y + 0.022),
                    (z - 0.022, z + 0.022),
                    LADDER_WOOD.shaded(0.86),
                )

    def louvre(self, x: float, z: float, wide: float, tall: float) -> tuple[float, ...]:
        """A white frame with slats that let the air in and keep the rain and the light out."""
        half, slats = wide / 2, 5
        for side in (-1, 1):
            at = x + side * (half + 0.05)
            self.lath((at, z - 0.1), (at, z + tall + 0.1), 0.1, 0.05, WHITE, 0.0, at)
        for at in (z - 0.05, z + tall + 0.05):
            self.lath((x - half, at), (x + half, at), 0.1, 0.052, WHITE, 0.0, at)
        self.sill((x - half - 0.14, x + half + 0.14), z - 0.09, 0.1, WHITE, 0.03, 0.05)
        with self.slight(), self.even():
            back = [(x - half, z), (x + half, z), (x + half, z + tall), (x - half, z + tall)]
            self.face([(u, 0.05, v) for u, v in back], WHITE.shaded(0.3), (0, -1, 0))
            each = tall / slats
            for k in range(slats):
                z0 = z + each * k
                slat = [(x - half, -0.03, z0), (x + half, -0.03, z0)]
                slat += [(x + half, 0.03, z0 + 0.86 * each), (x - half, 0.03, z0 + 0.86 * each)]
                self.face(slat, WHITE._replace(tints=(1.0, 1.0, 0.74, 0.74)), (0, -1, 1))
        return x - half, x + half, z, z + tall


def _settled(ridge: float, eave: float, ends: tuple[float, float], sag: float, seed: float):
    """An old roof along x: down a little between its gables, the more the higher, and not quite even."""

    def down(p: Vector) -> Vector:
        along = max(0.0, min(1.0, (p.x - ends[0]) / (ends[1] - ends[0])))
        high = max(0.0, min(1.0, (p.z - eave) / (ridge - eave)))
        waver = 0.02 * noise.noise(Vector((p.x * 0.7, p.y * 0.5 + seed, p.z * 0.5)))
        return p + Vector((0, 0, (waver - sag * high) * 4 * along * (1 - along)))

    return down


def tiled_roof(
    b: Fruitery,
    half: tuple[float, float],
    eave: float,
    ridge: float,
    over: tuple[float, float],
    paint: Paint,
    seed: int,
    sag: float = 0.05,
) -> None:
    """A roof of plain tiles, its ridge along x, over walls `half` as long and as deep, with white boards up its gables."""
    long, deep = half
    pitch = (ridge - eave) / deep
    out, reach = deep + over[0], long + over[1]
    low = ridge - pitch * out
    slant = out * math.hypot(1.0, pitch)
    box = [(-reach, 0.0), (reach, 0.0), (reach, slant), (-reach, slant)]
    with (
        b.bent(_settled(ridge, low, (-reach, reach), sag, seed)),
        b.toned(patches(1.9, 0.08, seed * 1.3)),
    ):
        for turn, way in ((0, -1), (180, 1)):
            with b.on_slope((0.0, way * out, low), turn, pitch):
                b.tiles(box, paint, seed + turn, 0.19, 0.2, 0.022, 0.13)
            for x0, x1 in pairwise(cuts(-reach + 0.02, reach - 0.02, 1.2)):
                under = [(x0, way * out, low), (x1, way * out, low), (x1, 0, ridge), (x0, 0, ridge)]
                b.face([(x, y, z - 0.07) for x, y, z in under], OAK.shaded(0.7), (0, way, -1))
        b.capping((-reach, 0, ridge + 0.01), (reach, 0, ridge + 0.01), paint.shaded(1.2), seed + 1)
    for turn in (90, 270):
        with b.on_wall(turn, 0.0):
            line = [(-out, low + 0.02), (0.0, ridge + 0.02), (out, low + 0.02)]
            b.verge(line, 0.2, -reach - 0.03, WHITE, seed=seed + turn)
    for turn in (0, 180):
        with b.moved(turn=turn):
            b.lath(
                (-reach + 0.03, low - 0.08),
                (reach - 0.03, low - 0.08),
                0.14,
                out - 0.05,
                WHITE,
                out - 0.1,
            )


# The house


def farmhouse(b: Fruitery) -> None:
    """Two storeys of cream limewash on a foot of brick, white sashes and an orchard-green door under a hood of tiles, a brick
    stack at each end of its ridge, a pear trained flat over its gable and a garden of flowers behind white pickets."""
    rng = random.Random(1850)
    long, deep, eave, ridge, floor = 4.5, 3.25, 5.6, 9.0, 0.36
    pane = {"casing": 0.0, "proud": 0.0, "deep": 0.09, "bars": (1, 1), "apron": False}
    with b.on_wall(0, deep):
        holes = []
        for x in (-3.1, -1.5, 1.5, 3.1):
            holes.append(b.sash_window(x, 1.2, 0.86, 1.5, rng, blind=LACE, **pane))
        for x in (-3.1, -1.5, 0.0, 1.5, 3.1):
            holes.append(b.sash_window(x, 3.55, 0.86, 1.4, rng, blind=LACE, **pane))
        holes.append(b.panel_door(0.0, floor, 0.98, 2.1, GREEN, WHITE, CREAM))
        outline = [(-long, 0.6), (long, 0.6), (long, eave - 0.06), (-long, eave - 0.06)]
        b.panel(outline, CREAM, holes, tint=plaster(3))
        for ends in ((-long - 0.05, -0.6), (0.6, long + 0.05)):
            _brick_foot(b, ends, 0.6, 31)
        b.steps(0.0, 1.5, floor, 0.72, rng)
        b.hood(0.0, 2.78, TILE, WHITE, 78, 0.86, 0.8, 0.4)
        _front_garden(b, (-long + 0.1, long - 0.1), 1.75, rng)
    gable = [(-deep, 0.6), (deep, 0.6), (deep, eave), (0, ridge - 0.12), (-deep, eave)]
    with b.on_wall(270, long):
        holes = [b.sash_window(-1.95, 3.55, 0.86, 1.4, rng, blind=LACE, **pane)]
        holes.append(b.window(0.0, (6.15, 7.2), 0.72, CREAM, rail=0.62, curtain=LACE))
        b.panel(gable, CREAM, holes, tint=plaster(8))
        _brick_foot(b, (-deep - 0.05, deep + 0.05), 0.6, 33)
        _espalier(b, 0.55, 4.3, 4, rng)
    with b.on_wall(90, long):
        b.panel(gable, CREAM, tint=plaster(5))
        _brick_foot(b, (-deep - 0.05, deep + 0.05), 0.6, 35)
    with b.on_wall(180, deep):
        b.panel(outline, CREAM, tint=plaster(6))
    tiled_roof(b, (long, deep), eave, ridge, (0.42, 0.3), ROOF, 11)
    low = eave - 0.42 * (ridge - eave) / deep
    y = -deep - 0.47
    b.gutter((-long - 0.25, y, low - 0.04), (long + 0.25, y, low - 0.04), (0, -1, 0))
    line = [(long - 0.2, y, low - 0.1), (long - 0.2, y, low - 0.2)]
    line += [(long - 0.2, -deep - 0.09, low - 0.6), (long - 0.2, -deep - 0.09, 0.1)]
    b.downpipe(line)
    for x in (-long + 0.75, long - 0.75):
        b.brick_stack((x - 0.36, x + 0.36), (-0.36, 0.36), (ridge - 0.7, ridge + 1.05), 17, 2, FOOT)


def _brick_foot(b: Fruitery, x: tuple[float, float], high: float, seed: int) -> None:
    """The brick foot of a wall, a little proud of it, under a sloping course."""
    b.bricks(x, (0.0, high - 0.04), FOOT, seed, -0.06, JOINT)
    for u, v in pairwise(cuts(*x, 1.0)):
        top = [(u, -0.07, high - 0.05), (v, -0.07, high - 0.05), (v, 0.0, high), (u, 0.0, high)]
        b.face(top, FOOT.shaded(1.14), (0, -0.5, 1))


def _espalier(b: Fruitery, x: float, wide: float, tiers: int, rng: random.Random) -> None:
    """A pear tree trained flat against a wall: a straight stem and level arms on wires, all in leaf and hung with ripe pears."""
    bark, y = Paint((96, 70, 46), "matte"), -0.11
    top = 1.0 + 0.82 * (tiers - 1)
    with b.slight():
        b.tube((x, y, 0.0), (x, y, top + 0.25), 0.075, bark, 7)
        for k in range(tiers):
            z = 1.0 + 0.82 * k
            half = wide / 2 * (1.0 - 0.07 * k)
            for side in (-1, 1):
                arm = [(x, y, z - 0.22), (x + side * 0.3, y, z), (x + side * half, y, z + 0.03)]
                b.pipe(arm, 0.042, bark, 6, 0.12)
                _in_leaf(b, x, (x + side * 0.16, x + side * (half + 0.08)), z, y, rng)
                for i in range(3):
                    at = x + side * (0.45 + (half - 0.5) * (i + rng.uniform(0.1, 0.8)) / 3)
                    drop = z - rng.uniform(0.17, 0.24)
                    with b.moved(at, y - 0.1, drop):
                        pear = [
                            (-0.1, 0.0),
                            (-0.06, 0.075),
                            (0.0, 0.085),
                            (0.07, 0.05),
                            (0.14, 0.0),
                        ]
                        b.turned((0, 0, 0), (0, 0, 1), pear, PEAR.varied(rng, 0.1), 7, caps=False)
        _in_leaf(b, x, (x - 0.3, x + 0.3), top + 0.36, y, rng)


def _in_leaf(
    b: Fruitery, stem: float, ends: tuple[float, float], z: float, y: float, rng: random.Random
) -> None:
    """Leaves along an arm of an espalier: sprigs from afar and single leaves up close, before the deep green between them."""
    low, high = sorted(ends)
    spots = cuts(low - 0.05, high + 0.05, 0.13)
    edges = [(rng.uniform(0.07, 0.15), rng.uniform(0.13, 0.24)) for _ in spots]
    for (u, a), (v, c) in pairwise(zip(spots, edges, strict=True)):
        ring = [(u, z - a[0]), (v, z - c[0]), (v, z + c[1]), (u, z + a[1])]
        shade = PEAR_LEAVES[0].shaded(rng.uniform(0.7, 0.9))
        b.face([(at, y + 0.05, up) for at, up in ring], shade, (0, -1, 0))
    for long, apart, near in ((0.24, 0.055, False), (0.115, 0.0125, True)):
        for _ in range(round((high - low) / apart)):
            u = rng.uniform(low, high)
            up = z + rng.gauss(0.05, 0.1)
            out = Vector((rng.gauss(0, 0.5), -1.0, rng.uniform(0.0, 0.9))).normalized()
            way = out.cross(
                Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
            ).normalized()
            at = Vector((u, y - rng.uniform(0.02, 0.2), up))
            size = long * rng.uniform(0.7, 1.25)
            side = out.cross(way) * size * 0.32
            tone = rng.choice(PEAR_LEAVES).shaded(rng.uniform(0.76, 1.24) * (0.94 + 0.9 * (up - z)))
            ring = [at, at + way * 0.5 * size - side, at + way * size, at + way * 0.5 * size + side]
            if near:
                with b.fine():
                    b.face(ring, tone, out)
            else:
                b.face(ring, tone, out)


def _front_garden(b: Fruitery, x: tuple[float, float], out: float, rng: random.Random) -> None:
    """Beds of flowers at the foot of a wall and along the white pickets that close them in, with a path to the door between."""
    gate = 0.72
    with b.slight():
        path = [(-0.55, -out), (0.55, -out), (0.55, -0.7), (-0.55, -0.7)]
        b.face([(u, v, 0.045) for u, v in path], Paint((206, 178, 132), "matte"), (0, 0, 1))
        for low, high in ((x[0], -gate), (gate, x[1])):
            for near, far, tall in (
                (-0.5, -0.12, 0.5),
                (-0.95, -0.55, 0.32),
                (-out + 0.12, -out + 0.5, 0.2),
            ):
                a = low + 0.08
                while a < high - 0.2:
                    run = min(high - 0.05 - a, rng.uniform(0.7, 1.15))
                    leaves = FOLIAGE.towards(PEAR_LEAVES[2], rng.uniform(0, 0.8))
                    flower = rng.choice(BLOOMS)
                    b.flowers(
                        (a, a + run), (near, far), tall * rng.uniform(0.6, 1.1), flower, rng, leaves
                    )
                    a += run
            soil = [(low, -out + 0.06), (high, -out + 0.06), (high, -0.02), (low, -0.02)]
            b.face([(u, v, 0.04) for u, v in soil], Paint((92, 74, 40), "matte"), (0, 0, 1))
        for k in range(7):
            u = x[0] + 0.45 + 1.36 * k
            if abs(u) > gate + 0.1:
                _hollyhock(b, (u, -0.3), rng.uniform(1.5, 2.05), rng.choice(BLOOMS), rng)
    b.pickets((x[0], -out), (-gate, -out), 0.0, 5, 0.85)
    b.pickets((gate, -out), (x[1], -out), 0.0, 6, 0.85)
    b.pickets((x[0], -0.08), (x[0], -out), 0.0, 7, 0.85)
    b.pickets((x[1], -out), (x[1], -0.08), 0.0, 8, 0.85)
    with b.moved(-gate + 0.02, -out - 0.02, 0, -68):
        b.pickets((0.0, 0.0), (1.2, 0.0), 0.0, 9, 0.8)


def _hollyhock(
    b: Fruitery, at: tuple[float, float], tall: float, flower: Paint, rng: random.Random
) -> None:
    """A tall stem set with round flowers up its length, with broad leaves at its foot."""
    x, y = at
    lean = rng.uniform(-0.06, 0.06)
    b.tube((x, y, 0), (x + lean, y, tall), 0.018, PEAR_LEAVES[1], 5)
    for k in range(6):
        t = rng.uniform(0, math.tau)
        spot = (x + 0.12 * math.cos(t), y + 0.1 * math.sin(t), 0.16 + 0.09 * k)
        b.leaf(spot, 0.15, (math.cos(t), math.sin(t) - 0.4, 0.6), rng.choice(PEAR_LEAVES), rng)
    n = round(tall * 5)
    for k in range(n):
        z = 0.42 + (tall - 0.42) * k / n
        t = k * 2.4
        r = 0.085 * (1.2 - 0.7 * k / n)
        spot = (x + lean * z / tall + 0.06 * math.cos(t), y - 0.05, z)
        b.head(spot, r, flower.varied(rng, 0.1), rng)


# The store


def fruit_store(b: Fruitery) -> None:
    """Tarred boards on a foot of brick, louvres that keep the apples cool, wide white doors folded back on a floor full of crates,
    and over them in the gable the door of the loft with its beam and hook."""
    rng = random.Random(7)
    long, deep, eave, ridge, foot = 5.5, 3.0, 3.8, 7.2, 0.45
    door, tall, leaf = (-1.5, 1.4), 3.0, 1.45
    with b.on_wall(0, deep):
        holes = [(*door, 0.0, tall)]
        holes.append(b.louvre(-4.25, 2.15, 0.9, 0.95))
        holes.append(b.louvre(4.1, 2.15, 0.9, 0.95))
        outline = [(-long, foot), (long, foot), (long, eave - 0.1), (-long, eave - 0.1)]
        b.weatherboards(outline, TAR, holes, 3, spread=0.12)
        for ends in ((-long - 0.05, door[0]), (door[1], long + 0.05)):
            _brick_foot(b, ends, foot, 41)
        for at in (-long + 0.08, long - 0.08):
            b.lath((at, foot), (at, eave - 0.1), 0.17, 0.05, WHITE)
        for edge, way in ((door[0], -1), (door[1], 1)):
            b.lath((edge + way * 0.06, 0.0), (edge + way * 0.06, tall), 0.13, 0.055, WHITE)
            a, c = sorted((edge + way * 0.12, edge + way * (0.12 + leaf)))
            with b.moved(y=-0.06):
                b.braced_door((a, c), (0.12, tall - 0.05), WHITE.shaded(0.95), WHITE, 50 + way)
                for z in (0.6, tall - 0.55):
                    b.strap_hinge(edge + way * 0.13, z, way * 0.8, 0.088)
        b.lath((door[0] - 0.14, tall + 0.08), (door[1] + 0.14, tall + 0.08), 0.18, 0.07, WHITE)
        _inside(b, door, tall, rng)
        b.picking_ladder(2.5, 3.5, 1.05)
        b.picking_ladder(3.5, 3.1, 0.95)
    gable = [(-deep, foot), (deep, foot), (deep, eave), (0, ridge - 0.1), (-deep, eave)]
    with b.on_wall(90, long):
        holes = [b.louvre(0.0, 1.05, 1.15, 1.05), (-0.55, 0.55, 4.0, 5.35)]
        b.weatherboards(gable, TAR.shaded(1.12), holes, 5, spread=0.12)
        _brick_foot(b, (-deep - 0.05, deep + 0.05), foot, 43)
        for at in (-deep + 0.08, deep - 0.08):
            b.lath((at, foot), (at, eave - 0.05), 0.17, 0.05, WHITE)
        _loft_door(b, (4.0, 5.35), 0.55, rng)
    with b.on_wall(270, long):
        b.weatherboards(gable, TAR, (), 6)
    with b.on_wall(180, deep):
        b.weatherboards(outline, TAR, (), 7)
    tiled_roof(b, (long, deep), eave, ridge, (0.4, 0.28), STORE_ROOF, 23, 0.09)


def _inside(b: Fruitery, door: tuple[float, float], tall: float, rng: random.Random) -> None:
    """What shows of the store through its doors: a dark room with crates of apples stacked up to its lintel."""
    a, c = door
    back = 3.2
    with b.even(), b.slight():
        wall = [(a - 0.6, 0.0), (c + 0.6, 0.0), (c + 0.6, tall + 0.4), (a - 0.6, tall + 0.4)]
        b.face([(u, back, v) for u, v in wall], SHADE.shaded(1.2), (0, -1, 0))
        for u, way in ((a - 0.6, 1), (c + 0.6, -1)):
            side = [(u, 0.0, 0.0), (u, back, 0.0), (u, back, tall + 0.4), (u, 0.0, tall + 0.4)]
            b.face(side, SHADE.shaded(1.5), (way, 0, 0))
        floor = [(a - 0.6, 0.0), (c + 0.6, 0.0), (c + 0.6, back), (a - 0.6, back)]
        b.face([(u, v, 0.03) for u, v in floor], Paint((92, 68, 44), "matte"), (0, 0, 1))
        roof = [(u, v, tall + 0.4) for u, v in floor]
        b.face(roof, SHADE, (0, 0, -1))
        for u, way in ((a, 1), (c, -1)):
            cheek = [(u, -0.02, 0.0), (u, 0.14, 0.0), (u, 0.14, tall), (u, -0.02, tall)]
            b.face(cheek, WHITE.shaded(0.62), (way, 0, 0))
    for row, (y, many) in enumerate(((1.45, (5, 6, 6, 5)), (0.75, (3, 5, 2, 4)))):
        for k, high in enumerate(many):
            u = a + 0.38 + (c - a - 0.76) * k / (len(many) - 1)
            for up in range(high):
                fruit = APPLES[(k + up + row) % 4] if (k + up) % 5 else PEAR
                with b.moved(u + rng.uniform(-0.02, 0.02), y, up * (CRATE_HIGH + 0.05)):
                    b.crate(fruit, rng)


def _loft_door(b: Fruitery, z: tuple[float, float], half: float, rng: random.Random) -> None:
    """The door of the loft in the gable, half open on the dark, under a beam with a hook for hauling up baskets."""
    low, high = z
    for side in (-1, 1):
        b.lath(
            (side * (half + 0.06), low - 0.12),
            (side * (half + 0.06), high + 0.12),
            0.12,
            0.05,
            WHITE,
        )
    for at in (low - 0.06, high + 0.06):
        b.lath((-half, at), (half, at), 0.12, 0.052, WHITE)
    with b.even(), b.slight():
        dark = [(-half, low), (half, low), (half, high), (-half, high)]
        b.face([(u, 0.4, v) for u, v in dark], SHADE, (0, -1, 0))
        for u, way in ((-half, 1), (half, -1)):
            side = [(u, 0.0, low), (u, 0.4, low), (u, 0.4, high), (u, 0.0, high)]
            b.face(side, WHITE.shaded(0.5), (way, 0, 0))
        b.face(
            [(-half, 0, low), (half, 0, low), (half, 0.4, low), (-half, 0.4, low)], OAK, (0, 0, 1)
        )
    with b.moved(half + 0.02, -0.06, 0.0, -28):
        b.braced_door((0.0, half * 1.9), (low, high), WHITE.shaded(0.95), WHITE, 71)
    beam = high + 0.62
    b.timber(
        (-0.09, 0.09), (-1.15, 0.4), (beam - 0.1, beam + 0.1), OAK.shaded(1.25), 0.012, 0.12, 3
    )
    with b.slight():
        b.tube((0, -1.0, beam - 0.1), (0, -1.0, beam - 0.32), 0.03, IRON, 6)
        b.turned(
            (-0.05, -1.0, beam - 0.4), (0.05, -1.0, beam - 0.4), [(0, 0.1), (0.1, 0.1)], IRON, 10
        )
        b.tube(
            (0, -1.09, beam - 0.4),
            (0, -1.09, low + 0.35),
            0.014,
            Paint((196, 164, 110), "matte"),
            5,
        )
        with b.moved(0, -1.09, low - 0.28):
            b.basket(APPLES[0], rng)


# The dovecote


def dovecote(b: Fruitery) -> None:
    """A little tower of the same brick as the house's foot under a pyramid of tiles with a white lantern, rows of holes round it
    over ledges of stone, and white doves on them."""
    rng = random.Random(77)
    half, eave, rise, over = 1.3, 5.0, 1.9, 0.32
    rows = (3.15, 4.05)
    for turn in (0, 90, 180, 270):
        with b.on_wall(turn, half):
            b.bricks((-half, half), (0.0, eave), FOOT, 80 + turn, 0.0, JOINT)
            b.bricks(
                (-half - 0.04, half + 0.04),
                (eave - 0.16, eave),
                FOOT.shaded(1.1),
                81 + turn,
                -0.04,
                JOINT,
            )
            if turn in (90, 180):
                continue
            for z in rows:
                with b.even():
                    for u in (-0.84, -0.28, 0.28, 0.84):
                        ring = [(u - 0.12, z), (u + 0.12, z), (u + 0.12, z + 0.2)]
                        ring += [
                            (u + 0.12 * math.cos(t), z + 0.2 + 0.12 * math.sin(t))
                            for t in (math.pi * k / 5 for k in range(1, 5))
                        ]
                        ring += [(u - 0.12, z + 0.2)]
                        b.face([(p, -0.012, q) for p, q in ring], SHADE, (0, -1, 0))
                with b.slight():
                    b.box(
                        (-half - 0.1, half + 0.1),
                        (-0.2, 0.0),
                        (z - 0.11, z - 0.03),
                        LEDGE,
                        0.012,
                        LEDGE.shaded(1.2),
                    )
            birds = (
                (-0.55, rows[0], 1),
                (0.05, rows[1], -1),
                (0.95, rows[1], 1),
                (0.62, rows[0], -1),
            )
            for u, z, way in birds[: 4 if turn == 270 else 3]:
                with b.moved(u, -0.13, z - 0.03):
                    _dove(b, way)
    with b.on_wall(270, half + 0.04):
        b.plank_door(0.0, 0.06, 0.82, 1.72, Paint((112, 70, 34), "matte"), WHITE, rng, FOOT, 0.02)
        b.lath((-0.58, 1.93), (0.58, 1.93), 0.15, 0.03, LEDGE)
    pitch = rise / half
    reach = half + over
    low = eave - over * pitch
    slant = reach * math.hypot(1.0, pitch)
    for turn in (0, 90, 180, 270):
        with b.on_wall(turn, 0.0), b.on_slope((0.0, -reach, low), 0, pitch):
            b.tiles([(-reach, 0), (reach, 0), (0, slant)], TILE, 90 + turn, 0.19, 0.2, 0.022, 0.13)
        with b.moved(turn=turn):
            b.lath(
                (-reach + 0.02, low - 0.06),
                (reach - 0.02, low - 0.06),
                0.11,
                reach - 0.03,
                WHITE,
                reach - 0.08,
            )
            b.capping(
                (0, 0, eave + rise + 0.01),
                (reach, -reach, low + 0.02),
                TILE.shaded(1.2),
                95 + turn,
                0.1,
                0.32,
            )
    base, c = eave + rise - 0.42, 0.3
    b.box((-c, c), (-c, c), (base, base + 0.62), WHITE, 0.015)
    for turn in (0, 270):
        with b.on_wall(turn, c), b.even(), b.slight():
            hole = [
                (-0.13, base + 0.18),
                (0.13, base + 0.18),
                (0.13, base + 0.42),
                (0, base + 0.54),
            ]
            b.face([(u, -0.003, v) for u, v in [*hole, (-0.13, base + 0.42)]], SHADE, (0, -1, 0))
    tip = Vector((0, 0, base + 1.12))
    e = c + 0.13
    ring = [Vector((u, v, base + 0.6)) for u, v in ((-e, -e), (e, -e), (e, e), (-e, e))]
    for p, q in pairwise([*ring, ring[0]]):
        b.face([p, q, tip], TILE.shaded(1.05), (p + q) / 2 - Vector((0, 0, base)))
    b.ball(tip, 0.07, IRON, 8)
    with b.slight():
        b.tube(tip, tip + Vector((0, 0, 0.55)), 0.018, IRON, 5)
        vane = tip + Vector((0, 0, 0.5))
        for flip in (1, -1):
            arrow = [
                (-0.34, -0.09),
                (-0.2, 0.0),
                (0.24, -0.02),
                (0.36, 0.05),
                (0.2, 0.12),
                (-0.34, 0.11),
            ]
            b.face([vane + Vector((u, 0.0, v)) for u, v in arrow][::flip], IRON, (0, -flip, 0))


def _dove(b: Fruitery, way: int) -> None:
    """A white dove sitting on a ledge, its head to one side."""
    with b.slight():
        body = [(-0.17, 0.0), (-0.1, 0.045), (0.0, 0.085), (0.09, 0.065), (0.14, 0.03)]
        b.turned((0, 0, 0.1), (way, 0, 0.16), body, DOVE, 8)
        b.ball((way * 0.14, 0, 0.2), 0.05, DOVE, 8)
        b.tube(
            (way * 0.18, 0, 0.2), (way * 0.225, 0, 0.19), 0.014, Paint((206, 120, 60), "matte"), 4
        )
        tail = [
            (-way * 0.12, -0.03, 0.09),
            (-way * 0.12, 0.03, 0.09),
            (-way * 0.3, 0.045, 0.05),
            (-way * 0.3, -0.045, 0.05),
        ]
        b.face(tail, DOVE.shaded(0.86), (0, 0, 1))


# What stands about the yard


def cider_press(b: Fruitery) -> None:
    """A heavy bed of oak with a lip and a spout, the cheese of pomace and straw on it under a pressing board, an iron screw in a
    beam over it, and a tub catching the cider."""
    rng = random.Random(3)
    oak = Paint((128, 84, 46), "matte")
    for k in range(4):
        a = -0.8 + 0.4 * k
        b.timber((-0.95, 0.95), (a, a + 0.39), (0.46, 0.72), oak.varied(rng, 0.1), 0.012, 0.14, k)
    for x in (-0.7, 0.7):
        for y in (-0.62, 0.62):
            b.box((x - 0.1, x + 0.1), (y - 0.1, y + 0.1), (0.0, 0.47), oak.shaded(0.76), 0.012)
    for side in (-1, 1):
        b.box(
            (-0.95, 0.95), sorted((side * 0.8, side * 0.72)), (0.72, 0.82), oak.shaded(1.1), 0.008
        )
        b.box(
            sorted((side * 0.95, side * 0.87)), (-0.8, 0.8), (0.72, 0.82), oak.shaded(1.06), 0.008
        )
    z = 0.73
    with b.slight():
        wet = [(-0.87, -0.72), (0.87, -0.72), (0.87, 0.72), (-0.87, 0.72)]
        b.face([(u, v, z) for u, v in wet], CIDER.shaded(0.72), (0, 0, 1))
        for k in range(7):
            straw = k % 2 == 0
            r, thick = (0.6, 0.06) if straw else (0.53, 0.115)
            b.box(
                (-r, r),
                (-r, r),
                (z, z + thick),
                STRAW.shaded(1.1) if straw else POMACE.varied(rng, 0.12),
                0.02,
            )
            if straw:
                with b.fine():
                    ends = []
                    for _ in range(60):
                        side, along = rng.randrange(4), rng.uniform(-r, r)
                        p = Vector((along, -r + 0.05, z + rng.uniform(0.01, thick)))
                        q = p + Vector(
                            (
                                rng.uniform(-0.05, 0.05),
                                -rng.uniform(0.1, 0.2),
                                rng.uniform(-0.07, 0.03),
                            )
                        )
                        turn = side * math.pi / 2
                        c, s = math.cos(turn), math.sin(turn)
                        ends.append(
                            tuple((v.x * c - v.y * s, v.x * s + v.y * c, v.z) for v in (p, q))
                        )
                    b.stalks(ends, rng, 0.014, STRAW.shaded(1.25))
            z += thick
    b.box((-0.58, 0.58), (-0.58, 0.58), (z, z + 0.12), oak.shaded(1.12), 0.014)
    b.box((-0.2, 0.2), (-0.5, 0.5), (z + 0.12, z + 0.26), oak, 0.014)
    for y in (-0.93, 0.93):
        b.timber(
            (-0.15, 0.15), (y - 0.13, y + 0.13), (0.0, 2.62), oak.varied(rng, 0.08), 0.014, 0.14, y
        )
    b.timber((-0.2, 0.2), (-1.25, 1.25), (2.3, 2.66), oak.shaded(1.08), 0.016, 0.14, 8)
    b.tube((0, 0, z + 0.26), (0, 0, 2.95), 0.065, IRON, 10)
    with b.fine():
        for k in range(round((2.3 - z - 0.3) / 0.06)):
            at = z + 0.3 + 0.06 * k
            b.turned(
                (0, 0, at),
                (0, 0, at + 1),
                [(0, 0.065), (0.02, 0.085), (0.04, 0.065)],
                IRON.shaded(1.5),
                10,
                caps=False,
            )
    with b.moved(0, 0, z + 0.5, 38):
        b.tube((-1.15, 0, 0), (1.15, 0, 0), 0.036, oak.shaded(1.25), 7)
        b.turned((0, 0, -0.08), (0, 0, 0.08), [(0, 0.13), (0.16, 0.13)], IRON, 8)
    with b.moved(-1.3, 0.0, 0.0):
        with b.slight():
            b.bar([(0.4, 0, 0.74), (0.02, 0, 0.62)], 0.16, 0.04, oak.shaded(0.9))
            b.tube((0.06, 0, 0.62), (0.03, 0, 0.36), 0.022, CIDER, 5)
        side = [(0.0, 0.36), (0.42, 0.4), (0.42, 0.36), (0.36, 0.355)]
        b.turned((0, 0, 0), (0, 0, 1), side, STAVES.shaded(1.15), 16, caps=False)
        for z0 in (0.07, 0.3):
            r = 0.365 + 0.095 * z0
            b.turned(
                (0, 0, z0),
                (0, 0, z0 + 1),
                [(0, r + 0.008), (0.045, r + 0.012)],
                HOOP,
                16,
                caps=False,
            )
        b.turned((0, 0, 0), (0, 0, 1), [(0.35, 0.36), (0.351, 0.0)], CIDER, 16, caps=False)


def handcart(b: Fruitery) -> None:
    """A green cart on two wheels, its shafts down on the ground, loaded with crates of apples."""
    rng = random.Random(6)
    with b.moved(z=0.0):
        for k in range(5):
            a = -0.55 + 0.22 * k
            b.timber(
                (-0.95, 0.95), (a, a + 0.21), (0.62, 0.67), DEAL.varied(rng, 0.1), 0.006, 0.12, k
            )
        for side in (-1, 1):
            y = side * 0.58
            b.box(
                (-1.0, 1.0),
                (y - 0.03, y + 0.03),
                (0.56, 0.86),
                CART_GREEN,
                0.01,
                CART_GREEN.shaded(1.4),
            )
            shaft = [(-0.9, side * 0.5, 0.6), (-1.7, side * 0.46, 0.5), (-2.35, side * 0.42, 0.05)]
            b.pipe(shaft, 0.034, CART_GREEN.shaded(0.9), 7, 0.4)
            with b.moved(0.1, side * 0.74, 0, 0 if side < 0 else 180):
                b.spoked_wheel(
                    0.55, 10, Paint((150, 60, 24), "matte"), 0.05, 0.08, turn=rng.uniform(0, 30)
                )
        b.tube((0.1, -0.74, 0.55), (0.1, 0.74, 0.55), 0.03, IRON, 6)
        b.box((0.96, 1.02), (-0.58, 0.58), (0.56, 0.86), CART_GREEN, 0.01, CART_GREEN.shaded(1.4))
        for u, v, z in (
            (-0.6, -0.27, 0),
            (-0.6, 0.27, 0),
            (0.05, -0.27, 0),
            (0.05, 0.27, 0),
            (0.66, -0.27, 0),
            (0.66, 0.27, 0),
            (-0.3, 0.0, 1),
            (0.36, 0.02, 1),
        ):
            with b.moved(u, v, 0.68 + z * (CRATE_HIGH + 0.05), rng.uniform(-4, 4)):
                b.crate(rng.choice(APPLES), rng)


# The farmstead


def farmstead_orchard() -> None:
    b = Fruitery()
    rng = random.Random(12)
    with b.moved(*HOUSE_AT):
        farmhouse(b)
    with b.moved(*STORE_AT, 0, -90):
        fruit_store(b)
    with b.moved(*DOVECOTE_AT):
        dovecote(b)
    with b.moved(*PRESS_AT, 0, 12):
        cider_press(b)
    with b.moved(-0.5, 5.6, 0, 24):
        b.crates([(0.0, 0.0, 2), (0.68, 0.06, 1), (0.2, -0.56, 1)], rng)
    x, y, turn = CART_AT
    with b.moved(x, y, 0, turn):
        handcart(b)
    with b.moved(8.3, 0.0, 0, -90):
        b.crates(
            [(-3.6, 0.1, 4), (-2.95, 0.12, 3), (-2.3, 0.1, 4), (-3.3, -0.45, 2), (-2.6, -0.5, 1)],
            rng,
        )
    for u, v, fruit in (
        (0.4, 2.7, APPLES[1]),
        (-0.3, 3.2, PEAR),
        (6.3, -4.8, APPLES[0]),
        (7.3, -2.9, APPLES[2]),
    ):
        with b.moved(u, v):
            b.basket(fruit, rng)
    for u, v in ((4.4, 5.4), (5.15, 5.2), (4.6, 4.6)):
        with b.moved(u, v):
            b.barrel(rng, 0.34, 0.92)
    b.litter((1.4, 4.4), (1.2, 1.0), 90, 3)
    b.drop_unseen()
    b.save("farmstead_orchard")


BUILDS = {"farmstead_orchard": farmstead_orchard}
