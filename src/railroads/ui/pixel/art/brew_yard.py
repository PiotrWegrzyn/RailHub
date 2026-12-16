"""What stands about the yard of a brewery, in metres as lit models
(railroads.ui.pixel.art.lit_scene): casks stacked like walls, the wagons and vans the beer
leaves in by rail, the bank they are loaded from, hops on their poles and in sacks, and who works
there.

Each thing builds round its own middle on the ground and is set down by Scene.placed."""

import math
import random
from collections.abc import Sequence

from railroads.ui.pixel.art.brew_parts import BLACK_TIMBER, GILT
from railroads.ui.pixel.art.carts import cask
from railroads.ui.pixel.art.figures import Man, man, tool
from railroads.ui.pixel.art.harbour import SACKING, ball
from railroads.ui.pixel.art.hop_farm import BINE, HOPS
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.pit_parts import (
    GAUGE,
    RAIL_HEAD,
    SOOT,
    WAGON_FLOOR,
    WAGON_HALF,
    WAGON_IRON,
    wagon_frame,
)
from railroads.ui.pixel.art.street_parts import lettered

OAK_STAVES = Paint((196, 136, 78), Stuff.BOARDS, 0.12)
HOP_PLANKS = Paint((52, 98, 66), Stuff.PLANKS, 0.2)
IVORY_BOARDS = Paint((232, 226, 206), Stuff.BOARDS, 0.22)
VAN_ROOF = Paint((176, 174, 166))
DECKING = Paint((158, 134, 102), Stuff.PLANKS, 0.24)
HOP_POLE = Paint((146, 120, 88), Stuff.TIMBER)
BREWER = Man(coat=(226, 222, 212), trousers=(70, 66, 68), hat="cap", apron=(240, 236, 226))
DRAYMAN = Man(coat=(96, 72, 54), trousers=(62, 60, 64), hat="cap", apron=(146, 108, 70))
STOKER = Man(
    coat=(70, 74, 88), trousers=(54, 52, 56), hat="cap", sleeves=(196, 186, 170), short_sleeves=True
)


def casks(s: Scene, rows: Sequence[int], radius: float = 0.42, long: float = 1.06) -> None:
    """Casks on their sides stacked like a wall, their heads towards v, `rows` of them from the
    ground up."""
    for tier, count in enumerate(rows):
        for k in range(count):
            at = ((k - (count - 1) / 2) * 2.04 * radius, 0.0, radius * (1 + 1.74 * tier))
            tone = 0.92 + 0.05 * ((k * 3 + tier * 5) % 4)
            cask(s, at, radius, long, OAK_STAVES.toned(tone), 90)
    reach = (rows[0] / 2) * 2.04 * radius
    for side in (-0.3, 0.3):
        s.box((-reach, reach), (side - 0.07, side + 0.07), (0.0, 0.08), BLACK_TIMBER)


def standing_casks(s: Scene, across: int, deep: int) -> None:
    """Casks standing on their heads in rows, waiting to be loaded."""
    for i in range(across):
        for j in range(deep):
            u, v = (i - (across - 1) / 2) * 0.94, (j - (deep - 1) / 2) * 0.94
            staves = OAK_STAVES.toned(0.9 + 0.05 * ((3 * i + 5 * j) % 4))
            with s.placed(u, v):
                s.lathe(
                    [(0.0, 0.34), (0.5, 0.42), (1.0, 0.34)], staves, staves.toned(1.12), sides=10
                )
                for z, reach in ((0.12, 0.385), (0.36, 0.425), (0.64, 0.425), (0.88, 0.385)):
                    s.lathe([(z - 0.03, reach), (z + 0.03, reach)], BLACK_TIMBER, sides=10)


def cask_wagon(s: Scene) -> None:
    """A wagon of the brewery's own with low sides, painted hop green, casks two deep on its floor."""
    wagon_frame(s)
    s.thing()
    half, wide, floor, high = WAGON_HALF, 1.25, WAGON_FLOOR, WAGON_FLOOR + 0.62
    s.box((-half, half), (-wide, wide), (floor - 0.06, floor + 0.02), WAGON_IRON)
    for side in (-1.0, 1.0):
        s.box((-half, half), (side * wide - 0.05, side * wide + 0.05), (floor, high), HOP_PLANKS)
        s.box((side * half - 0.05, side * half + 0.05), (-wide, wide), (floor, high), HOP_PLANKS)
        for u in (-half + 0.08, -1.5, 1.5, half - 0.08):
            at = side * (wide + 0.08)
            s.box((u - 0.06, u + 0.06), (at - 0.04, at + 0.04), (floor - 0.1, high), WAGON_IRON)
    middle = (0.0, wide + 0.06, (floor + high) / 2)
    lettered(s, "BEER", middle, (1, 0, 0), (0, 0, 1), (0.34, 0.4), GILT)
    for tier, count in enumerate((6, 5)):
        for k in range(count):
            for side in (-0.56, 0.56):
                at = ((k - (count - 1) / 2) * 0.92, side, floor + 0.45 + 0.76 * tier)
                cask(s, at, 0.44, 1.06, OAK_STAVES.toned(0.92 + 0.05 * ((k * 3 + tier) % 4)), 90)


def beer_van(s: Scene) -> None:
    """A covered van for beer in barrels and bottles: ivory boards between black irons under a round
    roof, with a sliding door in its side."""
    wagon_frame(s)
    s.thing()
    half, wide, floor, high = WAGON_HALF, 1.25, WAGON_FLOOR, 3.1
    s.box((-half, half), (-wide, wide), (floor, high), IVORY_BOARDS)
    for side in (-1.0, 1.0):
        at = side * (wide + 0.03)
        for u in (-half + 0.07, -1.9, 1.9, half - 0.07):
            s.box((u - 0.07, u + 0.07), (at - 0.04, at + 0.04), (floor, high), WAGON_IRON)
        s.box((-0.95, 0.95), (at - 0.06, at + 0.06), (floor + 0.05, high - 0.1), HOP_PLANKS)
        s.box((-1.05, 2.0), (at - 0.08, at + 0.08), (high - 0.16, high - 0.06), WAGON_IRON)
        end = side * (half + 0.03)
        for v in (-wide + 0.07, 0.0, wide - 0.07):
            s.box((end - 0.04, end + 0.04), (v - 0.07, v + 0.07), (floor, high), WAGON_IRON)
    turns = [math.pi * k / 10 for k in range(11)]
    arch = [(1.36 * math.cos(t), high + 0.5 * math.sin(t)) for t in turns]
    s.skin(
        [[(u, v, z) for v, z in arch] for u in (-half - 0.12, half + 0.12)], VAN_ROOF, (0.0, 0.0)
    )
    for side in (-1.0, 1.0):
        face = [(side * (half + 0.02), v * 0.92, z) for v, z in arch]
        s.face(face, IVORY_BOARDS, (side, 0, 0), (0, 1, 0))
    lettered(s, "BEER", (0.0, wide + 0.1, 2.35), (1, 0, 0), (0, 0, 1), (0.34, 0.5), GILT)


def street_rails(s: Scene, u: Flat, v: float) -> None:
    """A siding let into the setts of a yard: only the heads of its rails show, each with the dark
    groove beside it that the wheels' flanges run in."""
    with s.thin():
        for side in (-1.0, 1.0):
            rail = v + side * GAUGE / 2
            s.box(u, (rail - 0.06, rail + 0.06), (0.0, 0.05), RAIL_HEAD)
            groove = rail - side * 0.12
            s.box(u, (groove - 0.05, groove + 0.05), (0.0, 0.02), SOOT)


def loading_bank(s: Scene, u: Flat, v: Flat, high: float) -> None:
    """The bank beside the rails the casks are rolled over: a floor of planks on black posts."""
    s.thing()
    s.box(u, v, (high - 0.22, high), BLACK_TIMBER, DECKING)
    posts = max(2, round((u[1] - u[0]) / 2.4))
    for k in range(posts + 1):
        at = u[0] + 0.15 + (u[1] - u[0] - 0.3) * k / posts
        for side in (v[0] + 0.12, v[1] - 0.12):
            s.box(
                (at - 0.12, at + 0.12), (side - 0.12, side + 0.12), (0.0, high - 0.2), BLACK_TIMBER
            )


def hop_row(s: Scene, long: float, plants: int, high: float = 4.8, seed: int = 1) -> None:
    """A row of hops grown on poles along u: a pole at either end with a wire from top to top, and
    from every plant two bines trained up to it, thin at their feet, full under the wire and hung
    with pale cones."""
    rng = random.Random(seed)
    half = long / 2
    for side in (-half, half):
        s.bar((side, 0.0, 0.0), (side, 0.0, high + 0.3), 0.16, HOP_POLE)
    s.rope((-half, 0.0, high), (half, 0.0, high), 0.05, HOP_POLE)
    for plant in range(plants):
        foot = long * ((plant + 0.5) / plants - 0.5)
        for side in (-1, 1):
            reach = side * long / plants * rng.uniform(0.20, 0.30)
            steps = round(high / 0.36)
            for k in range(steps):
                t = (k + rng.uniform(0.2, 0.8)) / steps
                u, v = foot + reach * t + rng.uniform(-0.1, 0.1), rng.uniform(-0.12, 0.12)
                size = (0.15 + 0.23 * t**0.8) * rng.uniform(0.85, 1.2)
                green = Paint(BINE, Stuff.LEAVES).toned(rng.uniform(0.84, 1.12) + 0.10 * t)
                ball(s, u, v, 0.2 + (high - 0.25) * t, size, green, 8)
                if t > 0.25 and rng.random() < 0.62:
                    cone = Paint(HOPS, Stuff.LEAVES).toned(rng.uniform(0.98, 1.2))
                    at = u + rng.uniform(-0.2, 0.2), v + 0.8 * size, 0.1 + (high - 0.25) * t
                    ball(s, *at, rng.uniform(0.11, 0.16), cone, 6)


def hop_sacks(s: Scene, count: int, seed: int = 3) -> None:
    """Open sacks of picked hops standing together, heaped with pale green cones."""
    rng = random.Random(seed)
    for k in range(count):
        with s.placed(0.92 * (k - (count - 1) / 2), 0.34 * (k % 2), 0.0, 40 * k):
            s.lathe([(0.0, 0.34), (0.2, 0.43), (0.72, 0.42), (0.86, 0.36)], SACKING, sides=12)
            s.lathe([(0.82, 0.40), (0.92, 0.40)], SACKING.toned(1.12), sides=12)
            for _ in range(9):
                turn, out = rng.uniform(0, math.tau), rng.uniform(0.0, 0.24)
                cone = Paint(HOPS, Stuff.LEAVES).toned(rng.uniform(0.94, 1.2))
                at = out * math.cos(turn), out * math.sin(turn), 1.0 - 0.45 * out
                ball(s, *at, rng.uniform(0.13, 0.19), cone, 6)


def men(s: Scene, spots: Sequence[tuple[float, float, float, Man]], floor: float = 0.0) -> None:
    for u, v, turn, one in spots:
        with s.placed(u, v, floor, turn):
            man(s, one)


def stokers(s: Scene, spots: Sequence[tuple[float, float, float]]) -> None:
    """The men who feed the fires, each with his shovel over his shoulder."""
    for u, v, turn in spots:
        with s.placed(u, v, 0.0, turn):
            tool(s, man(s, STOKER)["right"], "shovel")
