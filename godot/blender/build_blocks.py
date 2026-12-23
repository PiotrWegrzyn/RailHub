"""Builds the blocks of flats of the trial's later towns in true metres, after the three the game draws: a white one of the 1930s with
balconies sweeping round its corners, a brick one of the 1920s with loggias, and a length of a long one put together of concrete
panels in the 1960s.

Run: blender -b --factory-startup --python godot/blender/build_blocks.py -- OUT_DIR [names] [--quick]

Same conventions as build_homes.py: the front faces -y, z is up, the origin is the middle of the footprint on the ground. All four sides
are dressed, so a block may stand turned any way, and all lie under a flat roof of plum felt, the colour of their tier. The game draws
them as squares of nine metres with six storeys; here each takes two plots of a street, as a tenement does, and has as many floors as
real ones: nine in the two of a street and eleven in the one of panels.
"""

from __future__ import annotations

import math
import random
import sys
from collections.abc import Callable, Iterator, Sequence
from functools import partial
from itertools import cycle, pairwise
from pathlib import Path

from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_models import clear
from building_kit import (
    BRASS,
    CRETONNE,
    GERANIUM,
    GLASS,
    IRON,
    LACE,
    LINEN,
    MARIGOLD,
    OAK,
    PETUNIA,
    RED_BRICK,
    WHITE,
    Hole,
    cuts,
    plaster,
)
from town_kit import SHOP_GLASS, Townhouse, free, square
from train_kit import OUT, Outline, Paint, Tint, arc

QUICK = "--quick" in sys.argv
"""Leaves the faces nobody can see where they are, which takes most of the time: only to look at a model being drawn."""

FELT = Paint((94, 74, 100), "matte")
COPING = Paint((214, 212, 206), "matte")
RENDER = Paint((255, 248, 230), "matte")
STEEL = Paint((40, 54, 58), "matte")
ALUMINIUM = Paint((150, 154, 158), "matte")
BLACK_STONE = Paint((40, 38, 44), "matte")
TRAVERTINE = Paint((226, 200, 156), "matte")
CONCRETE = Paint((206, 200, 184), "matte")
PEBBLES = Paint((142, 134, 122), "matte")
PAVING = Paint((186, 180, 166), "matte")
STONE = Paint((236, 218, 184), "matte")
GLASS_BRICK = Paint((150, 186, 180), "glass")
INK = Paint((30, 30, 34), "matte")
CANVAS = Paint((255, 250, 236), "matte")
CREAM = Paint((250, 240, 214), "matte")
SHEERS = (None, LACE, None, LINEN, LACE, None, CRETONNE, None, LACE)
BLINDS = tuple(
    Paint(rgb, "glass")
    for rgb in ((238, 230, 206), (238, 230, 206), (222, 176, 104), (164, 186, 158), (214, 208, 196))
)
WARES = tuple(
    Paint(rgb, "matte")
    for rgb in ((206, 70, 48), (240, 200, 92), (70, 118, 150), (236, 228, 208), (92, 138, 96))
)
CAKES = tuple(
    Paint(rgb, "matte")
    for rgb in ((228, 178, 96), (188, 110, 52), (246, 232, 208), (206, 92, 112), (112, 62, 38))
)

Curtains = Iterator[Paint | None]


def matte(*rgb: float) -> Paint:
    return Paint(rgb, "matte")


RED_STRIPES, GREEN_STRIPES = matte(206, 84, 44), matte(20, 84, 62)
GILT = matte(236, 214, 160)
GREEN_WOOD = matte(20, 62, 48)
NAVY = matte(34, 66, 112)
ORANGE = matte(226, 122, 34)


def streaked(seed: float, strength: float = 0.06) -> Tint:
    """What rain leaves on a wall over the years: soft lighter and darker runs down it."""
    move = Vector((seed * 3.1, seed * 1.7, seed))

    def tint(p: Vector) -> float:
        run = noise.noise(Vector((p.x * 1.4, 0.0, p.z * 0.16)) + move)
        return 1.0 + strength * (run + 0.5 * noise.noise(p * 0.9 + move))

    return tint


def both(near: float, far: float, side: int) -> tuple[float, float]:
    """A stretch of a wall as far to the left of its middle as to its right, on one `side`."""
    a, b = sorted((side * near, side * far))
    return a, b


class Block(Townhouse):
    """One block of flats, gathered face by face."""

    # Windows

    def glazing(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        wall: Paint,
        frame: Paint,
        rng: random.Random,
        panes: int = 1,
        deep: float = 0.14,
        across: Sequence[float] = (),
        curtains: Curtains | None = None,
        sill: Paint | None = COPING,
        bar: float = 0.035,
    ) -> Hole:
        """A window of plain panes side by side between bars of steel or timber, with more bars `across` it at some shares of its height.
        Behind some panes hang curtains, behind others blinds let down some way. Gives back the opening for `panel`."""
        (x0, x1), (z0, z1) = x, z
        glass = deep + 0.04
        for edge, way in ((x0, 1), (x1, -1)):
            cheek = [(edge, 0, z0), (edge, deep, z0), (edge, deep, z1), (edge, 0, z1)]
            self.face(cheek, wall.shaded(0.86), (way, 0, 0))
        marks = [x0 + (x1 - x0) * k / panes for k in range(panes + 1)]
        for a, b in pairwise(marks):
            pane = [(a, z0), (b, z0), (b, z1), (a, z1)]
            self._sky(
                pane, glass, GLASS.shaded(rng.choice((0.9, 1.0, 1.15, 1.6))), rng.uniform(1.5, 2.1)
            )
            if curtains is None:
                continue
            cloth = next(curtains)
            if cloth is not None:
                self._drapes((a + bar, b - bar), (z0 + bar, z1 - bar), glass, cloth)
            elif rng.random() < 0.3:
                low = z1 - (z1 - z0) * rng.choice((0.25, 0.35, 0.5, 0.75))
                blind = [(a, glass - 0.003, low), (b, glass - 0.003, low)]
                blind += [(b, glass - 0.003, z1), (a, glass - 0.003, z1)]
                self.face(blind, rng.choice(BLINDS).varied(rng, 0.05), (0, -1, 0))
        for k, u in enumerate(marks):
            left, right = (bar if k else 0.0), (bar if k < panes else 0.0)
            wide = 2 * bar if k in (0, panes) else bar
            ends = (u - (wide if left else 0.0), u + (wide if right else 0.0))
            self._glazing_bar(ends, (z0, z1), deep, frame)
        for v in (z0 + bar, z1 - bar, *(z0 + (z1 - z0) * share for share in across)):
            self._glazing_bar((x0, x1), (v - bar, v + bar), deep + 0.004, frame)
        if sill is not None:
            self.sill((x0 - 0.06, x1 + 0.06), z0 + 0.012, 0.09, sill, back=deep, thick=0.05)
        else:
            foot = [(x0, 0.0, z0), (x1, 0.0, z0), (x1, deep, z0), (x0, deep, z0)]
            self.face(foot, PAVING, (0, 0, 1))
        return x0, x1, z0, z1

    def glass_door(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        wall: Paint,
        frame: Paint,
        rng: random.Random,
        leaves: int = 1,
        deep: float = 0.12,
        solid: float = 0.24,
        curtains: Curtains | None = None,
    ) -> Hole:
        """A glazed door, its lowest part a panel."""
        hole = self.glazing(x, z, wall, frame, rng, leaves, deep, (solid,), curtains, None, 0.045)
        low = [(x[0], z[0]), (x[1], z[0]), (x[1], z[0] + solid * (z[1] - z[0]))]
        low.append((x[0], low[-1][1]))
        self.face([(u, deep + 0.03, v) for u, v in low], frame.shaded(0.92), (0, -1, 0))
        with self.fine():
            for k in range(leaves):
                u = x[0] + (x[1] - x[0]) * (k + (0.1 if k else 0.9)) / leaves
                v = z[0] + 0.46 * (z[1] - z[0])
                self.box((u - 0.015, u + 0.015), (deep - 0.05, deep), (v - 0.16, v + 0.16), BRASS)
        return hole

    def glass_bricks(self, x: tuple[float, float], z: tuple[float, float], y: float) -> None:
        """A field of glass bricks in a wall, each with a glint of its own up close."""
        rng = random.Random(round(1000 * (x[0] + z[0])))
        for a, b in pairwise(cuts(*x, 0.9)):
            for c, d in pairwise(cuts(*z, 0.9)):
                field = [(a, y, c), (b, y, c), (b, y, d), (a, y, d)]
                self.face(field, GLASS_BRICK.varied(rng, 0.07), (0, -1, 0))
        with self.fine():
            rows, cols = round((z[1] - z[0]) / 0.2), round((x[1] - x[0]) / 0.2)
            wide, high = (x[1] - x[0]) / cols, (z[1] - z[0]) / rows
            for i in range(cols):
                for j in range(rows):
                    a, c = x[0] + i * wide + 0.012, z[0] + j * high + 0.012
                    b, d = a + wide - 0.024, c + high - 0.024
                    brick = GLASS_BRICK.shaded(rng.uniform(0.86, 1.22))
                    self.face(
                        [
                            (a, y - 0.003, c),
                            (b, y - 0.003, c),
                            (b, y - 0.003, d),
                            (a, y - 0.003, d),
                        ],
                        brick,
                        (0, -1, 0),
                    )

    # Shops

    def plate_glass(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        wall: Paint,
        goods: Sequence[Paint],
        rng: random.Random,
        panes: int = 2,
        riser: float = 0.36,
        frame: Paint = ALUMINIUM,
        dress: str = "boxes",
    ) -> Hole:
        """A shop's window of great panes between thin bars, down nearly to the pavement, dressed with what it sells."""
        (x0, x1), (z0, z1) = x, z
        low = z0 + riser
        self.box((x0, x1), (-0.03, 0.1), (z0, low), wall.shaded(0.8))
        self.box((x0, x1), (-0.06, 0.12), (low, low + 0.05), frame.shaded(1.1))
        foot, glass = low + 0.05, 0.12
        for a, b in pairwise([x0 + (x1 - x0) * k / panes for k in range(panes + 1)]):
            self._sky([(a, foot), (b, foot), (b, z1), (a, z1)], glass, SHOP_GLASS, 1.4)
        self._dressed((x0 + 0.1, x1 - 0.1), foot, glass - 0.004, goods, rng, dress)
        for k in range(panes + 1):
            u = x0 + (x1 - x0) * k / panes
            self.box((max(x0, u - 0.035), min(x1, u + 0.035)), (0.02, glass), (foot, z1), frame)
        self.box((x0, x1), (0.02, glass), (z1 - 0.07, z1), frame)
        return x0, x1, z0, z1

    def signboard(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        board: Paint,
        words: str,
        ink: Paint,
        font: str = "gill",
        height: float = 0.34,
        out: float = 0.1,
        at: float | None = None,
    ) -> None:
        """A plain board along a wall over a shop with its name in raised letters, in its middle or `at` some place along it."""
        self.box(x, (-out, 0.0), z, board)
        with self.fine():
            spot = ((x[0] + x[1]) / 2 if at is None else at, (z[0] + z[1]) / 2)
            self.lettering(words, "right", -out - 0.02, spot, height, ink, font, depth=0.02)

    # Balconies

    def sweep(
        self,
        line: Outline,
        z: float,
        paint: Paint,
        rail: Paint,
        thick: float = 0.2,
        high: float = 0.86,
    ) -> None:
        """The front of a balcony whose floor lies at z, along a line on the ground with its outside on the right: its slab and a solid
        breast of one white face, under a rail of steel on short posts."""
        with self.soft():
            rows = [(0.0, z - thick), (0.0, z + 0.3), (0.0, z + high)]
            self.coping(line, lambda _x, _y: rows, paint, paint.shaded(0.94), 0.13)
        spots = [Vector((*p, z + high)) for p in line]
        ways = [(q - p).normalized() for p, q in pairwise(spots)]
        inner = []
        for i, p in enumerate(spots):
            lean = ways[max(0, i - 1)] + ways[min(i, len(ways) - 1)]
            inner.append(p + Vector((-lean.y, lean.x, 0.0)).normalized() * 0.065)
        up = Vector((0, 0, 0.2))
        with self.fine():
            self.pipe([p + up for p in inner], 0.026, rail, 6, bend=0.0)
            self.pipe([p + up * 0.5 for p in inner], 0.014, rail, 5, bend=0.0)
            for p, q in pairwise(inner):
                n = max(1, round((q - p).length / 1.1))
                for k in range(n):
                    self.tube(p.lerp(q, k / n), p.lerp(q, k / n) + up, 0.016, rail, 5)

    def deck(self, corners: Sequence[tuple[float, float]], z: float, paint: Paint) -> None:
        """A flat floor to a convex outline."""
        self.face([(x, y, z) for x, y in corners], paint, (0, 0, 1))

    def loggia(
        self,
        x: float,
        z: float,
        wide: float,
        high: float,
        wall: Paint,
        back: Paint,
        rng: random.Random,
        curtains: Curtains,
        deep: float = 1.15,
        frame: Paint = WHITE,
    ) -> Hole:
        """A balcony sunk into a wall: its floor, its sides and, at its back, a door and a window. Gives back the opening for `panel`."""
        x0, x1, z1 = x - wide / 2, x + wide / 2, z + high
        self.deck([(x0, 0.0), (x1, 0.0), (x1, deep), (x0, deep)], z, PAVING)
        for edge, way in ((x0, 1), (x1, -1)):
            for a, b in pairwise(cuts(0.0, deep, 0.6)):
                cheek = [(edge, a, z), (edge, b, z), (edge, b, z1), (edge, a, z1)]
                self.face(cheek, wall, (way, 0, 0))
        self.face([(x0, 0.0, z1), (x1, 0.0, z1), (x1, deep, z1), (x0, deep, z1)], back, (0, 0, -1))
        with self.moved(0.0, deep):
            door = (x0 + 0.16, x0 + 0.96)
            holes = [
                self.glass_door(door, (z + 0.04, z + 2.2), back, frame, rng, curtains=curtains)
            ]
            holes.append(
                self.glazing(
                    (x0 + 1.12, x1 - 0.16),
                    (z + 0.8, z + 2.2),
                    back,
                    frame,
                    rng,
                    2,
                    0.1,
                    curtains=curtains,
                )
            )
            self.panel([(x0, z), (x1, z), (x1, z1), (x0, z1)], back, holes, 0.8)
        return x0, x1, z, z1

    # Roofs

    def flat_roof(
        self, half: tuple[float, float], z: float, top: float, wall: Paint, seed: int
    ) -> None:
        """A roof of plum felt in strips behind a low wall under slabs of stone: a building `half` as long and deep, its felt at z and the
        wall's top at `top`."""
        deep, over = 0.28, 0.05
        rng = random.Random(seed)
        for turn in (0, 90, 180, 270):
            long, out = half if turn in (0, 180) else half[::-1]
            with self.on_wall(turn + 180, deep - out):
                inner = long - deep
                self.panel([(-inner, z), (inner, z), (inner, top), (-inner, top)], wall, (), 1.6)
            with self.on_wall(turn, out), self.even():
                a, b, c, d = long + over, long - deep - 0.04, top, top + 0.09
                o, i = -over, deep + 0.04
                self.face([(-a, o, d), (a, o, d), (b, i, d), (-b, i, d)], COPING, (0, 0, 1))
                self.face(
                    [(-a, o, c), (a, o, c), (a, o, d), (-a, o, d)], COPING.shaded(0.94), (0, -1, 0)
                )
                self.face(
                    [(-b, i, c), (b, i, c), (b, i, d), (-b, i, d)], COPING.shaded(0.9), (0, 1, 0)
                )
        reach = half[0] - deep, half[1] - deep
        worn = Vector((seed, 2.0, 5.0))
        with self.tinted(lambda p: 1 + 0.09 * noise.noise(p * 0.45 + worn)):
            for a, b in pairwise(cuts(-reach[0], reach[0], 1.05)):
                strip = FELT.varied(rng, 0.055)
                for c, d in pairwise(cuts(-reach[1], reach[1], 1.3)):
                    self.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], strip, (0, 0, 1))
                with self.fine():
                    seam = [(a, -reach[1], z + 0.003), (a + 0.05, -reach[1], z + 0.003)]
                    seam += [(a + 0.05, reach[1], z + 0.003), (a, reach[1], z + 0.003)]
                    self.face(seam, FELT.shaded(0.72), (0, 0, 1))

    def lift_house(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        wall: Paint,
        slab: Paint,
        over: float = 0.16,
    ) -> None:
        """The hut over a lift and a stair on a flat roof, with a door and louvres in its walls, under a slab."""
        half = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
        with self.moved((x[0] + x[1]) / 2, (y[0] + y[1]) / 2):
            for turn in (0, 90, 180, 270):
                long, out = half if turn in (0, 180) else half[::-1]
                with self.on_wall(turn, out):
                    face = [(-long, z[0]), (long, z[0]), (long, z[1]), (-long, z[1])]
                    self.panel(face, wall, (), 1.2, tint=streaked(turn + 3))
                    if turn in (0, 270):
                        at = -0.35 * long
                        door = [(at - 0.42, z[0] + 0.12), (at + 0.42, z[0] + 0.12)]
                        door += [(at + 0.42, z[0] + 1.95), (at - 0.42, z[0] + 1.95)]
                        self.face([(u, -0.012, v) for u, v in door], STEEL, (0, -1, 0))
                    vent = (0.3 * long - 0.1, 0.3 * long + 0.6), (z[1] - 0.9, z[1] - 0.4)
                    self.box(vent[0], (-0.03, 0.0), vent[1], ALUMINIUM.shaded(0.7))
                    with self.fine():
                        for k in range(6):
                            v = vent[1][0] + 0.04 + 0.08 * k
                            self.box(vent[0], (-0.05, -0.03), (v, v + 0.03), ALUMINIUM)
            a, b = half[0] + over, half[1] + over
            self.box((-a, a), (-b, b), (z[1], z[1] + 0.15), slab)
            self.deck(
                [
                    (-a + 0.1, -b + 0.1),
                    (a - 0.1, -b + 0.1),
                    (a - 0.1, b - 0.1),
                    (-a + 0.1, b - 0.1),
                ],
                z[1] + 0.153,
                FELT,
            )

    def vent(self, x: float, y: float, z: float, paint: Paint, high: float = 0.95) -> None:
        """A stack of flues with openings under its lid."""
        self.box((x - 0.42, x + 0.42), (y - 0.28, y + 0.28), (z, z + high), paint)
        self.box((x - 0.3, x + 0.3), (y - 0.2, y + 0.2), (z + high, z + high + 0.16), INK)
        self.box(
            (x - 0.5, x + 0.5),
            (y - 0.36, y + 0.36),
            (z + high + 0.16, z + high + 0.25),
            paint.shaded(1.06),
        )

    def aerial(self, x: float, y: float, z: float, turn: float, high: float = 2.4) -> None:
        """A television aerial on a mast with two stays."""
        with self.fine(), self.moved(x, y, z, turn):
            self.tube((0, 0, 0), (0, 0, high), 0.024, ALUMINIUM, 6)
            for at, long, many in ((high - 0.12, 0.75, 7), (high - 0.75, 0.5, 4)):
                self.tube((-long, 0, at), (long, 0, at), 0.014, ALUMINIUM, 5)
                for k in range(many):
                    u = long * (2 * k / (many - 1) - 1)
                    reach = 0.42 - 0.2 * k / (many - 1)
                    self.tube((u, -reach, at), (u, reach, at), 0.009, ALUMINIUM, 4)
            for a in (40, 160, 280):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                self.tube((0.9 * c, 0.9 * s, 0.0), (0, 0, high * 0.62), 0.006, ALUMINIUM, 3)


# The white one of the 1930s

GROUND, STOREY, UPPER = 3.75, 3.1, 8
"""How high the first floor of the two blocks of a street lies, how high each floor is and how many lie over the shops."""
ROOF = GROUND + UPPER * STOREY
"""How high their flat roofs are: 28.6 metres, well over the ridge of a tenement."""


def white_block(
    name: str = "home_flats",
    render: Paint = RENDER,
    stripes: Paint = RED_STRIPES,
    signs: Sequence[str] = ("CAFE", "RADIO", "RIVIERA"),
    ink: Paint = GILT,
) -> None:
    """A block of white render after the game's first: balconies with solid breasts sweeping round both its front corners, bands of steel
    windows, a stair tower with one tall window from the canopy over the door to above the roof, round windows, and on the roof a
    pergola and the lift's hut. Shops with great panes of glass lie along the street, faced with black stone."""
    b = Block()
    rng = random.Random(1936)
    curtains: Curtains = cycle(SHEERS)
    long, deep, out = 7.75, 5.45, 1.2
    roof = ROOF
    top = roof + 0.75
    floors = [GROUND + k * STOREY for k in range(UPPER)]
    tint = plaster(3.0, GROUND, 0.035)

    def band(x: tuple[float, float], z: float, panes: int) -> Hole:
        return b.glazing(
            x, (z + 0.92, z + 2.32), render, STEEL, rng, panes, across=(0.72,), curtains=curtains
        )

    for turn in (0, 90, 180, 270):
        front, flank = turn == 0, turn in (90, 270)
        half, away = (deep, long) if flank else (long, deep)
        near = -1 if turn == 90 else 1
        with b.on_wall(turn, away):
            holes: list[Hole] = []
            for z in floors:
                if front:
                    for side in (-1, 1):
                        holes.append(band(both(1.95, 4.55, side), z, 3))
                        door = both(5.0, 5.85, side)
                        holes.append(
                            b.glass_door(
                                door, (z + 0.03, z + 2.32), render, STEEL, rng, curtains=curtains
                            )
                        )
                        holes.append(band(both(6.05, 7.45, side), z, 2))
                elif flank:
                    holes.append(band(both(2.95, 5.1, near), z, 2))
                    holes.append(band(both(-3.45, 2.05, near), z, 6))
                    porthole(b, -4.55 * near, z + 1.75, render)
                else:
                    holes += [band(both(1.9, 6.9, side), z, 5) for side in (-1, 1)]
                    holes.append(
                        b.glazing(
                            (-0.7, 0.7), (z - 0.9, z + 0.75), render, STEEL, rng, 2, across=(0.5,)
                        )
                    )
            if front:
                holes.append((-1.5, 1.5, GROUND, top))
            wall = [(-half, GROUND), (half, GROUND), (half, top), (-half, top)]
            b.panel(wall, render, holes, 1.5, tint=tint)
            street_floor(b, turn, half, near, stripes, signs, ink, rng)
    for side in (-1, 1):
        for k, z in enumerate(floors):
            corner_balcony(b, (long, deep), out, side, z, render, rng, k)
    stair_tower(b, deep, render, rng)
    entrance(b, deep + 0.5, render, signs[2])
    b.flat_roof((long, deep), roof, top, render, 5)
    b.lift_house((-1.5, 1.5), (-2.2, 1.6), (roof, roof + 2.5), render, COPING)
    pergola(b, (-7.0, -2.6), (-4.6, -0.6), roof, rng)
    for x, y in ((4.0, 3.6), (-4.4, 3.8), (6.2, -0.8)):
        b.vent(x, y, roof, render)
    b.aerial(3.2, 0.4, roof, 30)
    b.aerial(-5.6, 2.2, roof, 75, 2.9)
    if not QUICK:
        b.drop_hidden()
    b.save(name)


def porthole(b: Block, x: float, z: float, wall: Paint, r: float = 0.36) -> None:
    """A round window in a ring of white, drawn on the wall."""
    n = 14
    outer, inner = arc(x, z, r + 0.1, 0, 360, n)[:-1], arc(x, z, r, 0, 360, n)[:-1]
    b.face([(u, -0.03, v) for u, v in inner], GLASS.shaded(1.15), (0, -1, 0))
    for i in range(n):
        j = (i + 1) % n
        ring = [(*outer[i], -0.05), (*outer[j], -0.05), (*inner[j], -0.05), (*inner[i], -0.05)]
        b.face([(u, y, v) for u, v, y in ring], wall.shaded(1.02), (0, -1, 0))
        edge = [(*outer[i], 0.0), (*outer[j], 0.0), (*outer[j], -0.05), (*outer[i], -0.05)]
        mid = Vector(outer[i]) + Vector(outer[j]) - 2 * Vector((x, z))
        b.face([(u, y, v) for u, v, y in edge], wall.shaded(0.94), (mid.x, 0, mid.y))
    b.box((x - r, x + r), (-0.045, -0.03), (z - 0.03, z + 0.03), STEEL)
    b.box((x - 0.03, x + 0.03), (-0.045, -0.03), (z - r, z + r), STEEL)


def street_floor(
    b: Block,
    turn: float,
    half: float,
    near: int,
    stripes: Paint,
    signs: Sequence[str],
    ink: Paint,
    rng: random.Random,
) -> None:
    """The white block's ground floor on one of its sides: black stone, and along the street and round both corners plate glass."""
    foot, head = 0.12, 2.95
    holes: list[Hole] = []
    face = TRAVERTINE
    if turn == 0:
        holes.append((-1.5, 1.5, 0.0, GROUND))
        for side, goods in ((-1, CAKES), (1, WARES)):
            holes.append(shopfront(b, both(1.72, 7.6, side), (foot, head), goods, rng))
            words = signs[0 if side < 0 else 1]
            sign = both(1.62, 7.75, side), (head + 0.04, GROUND - 0.2)
            b.signboard(*sign, BLACK_STONE, words, ink, at=side * 3.25)
        b.awning(both(3.05, 7.6, -1), head + 0.02, 1.25, 0.5, (stripes, CANVAS), 0.4)
    elif turn == 180:
        for x in (-5.6, -3.2, 3.2, 5.6):
            holes.append(b.glazing((x - 0.8, x + 0.8), (1.5, 2.8), face, STEEL, rng, 2))
        holes.append(b.glass_door((-0.6, 0.6), (0.05, 2.35), face, STEEL, rng, 2))
    else:
        goods = CAKES if near > 0 else WARES
        glass = both(1.9, 5.05, near)
        holes.append(b.plate_glass(glass, (foot, head), BLACK_STONE, goods, rng, 2))
        for x in (glass[0] - 0.15, glass[1]):
            b.box((x, x + 0.15), (-0.04, 0.0), (0.0, head + 0.04), BLACK_STONE)
        for x in (0.2, -3.2):
            holes.append(b.glazing(both(x - 0.9, x + 0.9, near), (1.5, 2.8), face, STEEL, rng, 2))
        words = signs[0 if near > 0 else 1]
        sign = both(1.6, 5.45, near), (head + 0.04, GROUND - 0.2)
        b.signboard(*sign, BLACK_STONE, words, ink, at=near * 2.3, height=0.28)
    b.ashlar((-half, half), (0.3, GROUND), face, round(turn) + 4, holes, 0.69)
    foot_holes = [(x0, x1, z0 - 0.4, z1) for x0, x1, z0, z1 in holes if z0 < 0.3]
    wall = [(-half, -0.05), (half, -0.05), (half, 0.3), (-half, 0.3)]
    b.panel(wall, BLACK_STONE, foot_holes, 1.3)
    ledge = [(0.0, GROUND - 0.16), (0.07, GROUND - 0.14), (0.07, GROUND), (0.0, GROUND)]
    b.cornice((-half, half), ledge, COPING)


def shopfront(
    b: Block,
    x: tuple[float, float],
    z: tuple[float, float],
    goods: Sequence[Paint],
    rng: random.Random,
) -> Hole:
    """A shop of the white block along the street: a door in black stone beside three great panes. The door is at the end nearer the
    middle of the wall. Gives back the opening for all of it."""
    side = 1 if x[0] > 0 else -1
    near, far = sorted(map(abs, x))
    b.plate_glass(both(near + 1.5, far, side), z, BLACK_STONE, goods, rng, 3)
    b.glass_door(
        both(near + 0.25, near + 1.2, side),
        (z[0], 2.55),
        BLACK_STONE,
        ALUMINIUM,
        rng,
        deep=0.3,
        solid=0.1,
    )
    for a, c in ((near, near + 0.25), (near + 1.2, near + 1.5)):
        b.box(both(a, c, side), (-0.04, 0.3), (0.0, z[1]), BLACK_STONE)
    b.box(both(near + 0.25, near + 1.2, side), (0.02, 0.3), (2.55, z[1]), BLACK_STONE)
    b.box(both(near + 0.2, near + 1.25, side), (-0.35, 0.3), (-0.05, z[0]), PAVING)
    return *both(near, far, side), 0.0, z[1]


def corner_balcony(
    b: Block,
    half: tuple[float, float],
    out: float,
    side: int,
    z: float,
    render: Paint,
    rng: random.Random,
    floor: int,
) -> None:
    """A balcony of the white block round one of its front corners, with flowers along some of it and now and then an awning."""
    long, deep = half
    start, back = 4.85, 2.65
    x, y = side * long, -deep
    turns = arc(x, y, out, -90, -90 + side * 90, 9)
    line = [
        (side * start, y),
        (side * start, y - out),
        *turns,
        (x + side * out, y + back),
        (x, y + back),
    ]
    line = line if side > 0 else line[::-1]
    b.sweep(line, z, render, STEEL)
    floor_paint = PAVING.shaded(0.96)
    for a, c in pairwise(cuts(start, long, 1.0)):
        b.deck(
            [(side * a, y), (side * a, y - out), (side * c, y - out), (side * c, y)], z, floor_paint
        )
    for a, c in pairwise(cuts(0.0, back, 1.0)):
        b.deck(
            [(x, y + a), (x + side * out, y + a), (x + side * out, y + c), (x, y + c)],
            z,
            floor_paint,
        )
    for p, q in pairwise(turns):
        b.deck([(x, y), p, q], z, floor_paint)
    flower = (GERANIUM, PETUNIA, MARIGOLD)[(floor + (side > 0)) % 3]
    if (floor + (side > 0)) % 2:
        edge = [Vector((side * start, y - out, 0)), Vector((side * (long - 0.3), y - out, 0))]
    else:
        edge = [Vector((x + side * out, y + 0.2, 0)), Vector((x + side * out, y + back - 0.1, 0))]
        edge = edge[::-1] if side < 0 else edge
        flower = (PETUNIA, GERANIUM)[floor % 2]
    if side < 0 and (floor + (side > 0)) % 2:
        edge = edge[::-1]
    b.garland(edge, z + 0.93, flower, rng, 0.36)


def stair_tower(b: Block, deep: float, render: Paint, rng: random.Random) -> None:
    """The tower of the white block's stairs: one tall window of many panes up its front, and a thin slab over its head."""
    half, proud, foot, top = 1.5, 0.5, GROUND - 0.2, ROOF + 3.0
    panes = 24 * UPPER // 5
    with b.on_wall(0, deep + proud):
        hole = b.glazing(
            (-0.75, 0.75),
            (GROUND + 0.55, top - 0.75),
            render,
            STEEL,
            rng,
            2,
            0.2,
            [k / panes for k in range(1, panes)],
        )
        wall = [(-half, foot), (half, foot), (half, top), (-half, top)]
        b.panel(wall, render, [hole], 1.4, tint=plaster(7.0, foot, 0.035))
    for turn in (90, 270):
        with b.on_wall(turn, half, 0.0):
            near = -1 if turn == 90 else 1
            a, c = sorted((near * (deep + proud), near * (deep - 2.6)))
            b.panel([(a, foot), (c, foot), (c, top), (a, top)], render, (), 1.4)
            porthole(b, near * (deep - 1.1), top - 1.35, render, 0.3)
    with b.on_wall(180, -(deep - 2.6)):
        b.panel([(-half, ROOF), (half, ROOF), (half, top), (-half, top)], render, (), 1.4)
    b.box(
        (-half - 0.28, half + 0.28), (-deep - proud - 0.32, -deep + 2.85), (top, top + 0.15), COPING
    )
    b.deck(
        [(-half, -deep - proud), (half, -deep - proud), (half, -deep + 2.6), (-half, -deep + 2.6)],
        top + 0.153,
        FELT,
    )


def entrance(b: Block, out: float, render: Paint, words: str) -> None:
    """The door of the white block under a thin canopy with round corners, on two posts, with the house's name standing on it."""
    rng = random.Random(8)
    with b.on_wall(0, out):
        hole = b.glass_door((-0.85, 0.85), (0.16, 2.62), BLACK_STONE, OAK, rng, 2, 0.4, 0.16)
        wall = [(-1.5, -0.05), (1.5, -0.05), (1.5, GROUND - 0.2), (-1.5, GROUND - 0.2)]
        b.panel(wall, BLACK_STONE, [hole], 1.0)
        b.box((-1.2, 1.2), (-0.7, 0.4), (-0.05, 0.16), PAVING)
        b.box((-1.5, 1.5), (-1.05, 0.0), (-0.05, 0.08), PAVING.shaded(0.94))
        plan = [(-2.3, 0.0), *[(u - 1.7, v - 1.0) for u, v in arc(0, 0, 0.6, 180, 270, 5)]]
        plan += [*[(u + 1.7, v - 1.0) for u, v in arc(0, 0, 0.6, 270, 360, 5)], (2.3, 0.0)]
        b.face([(u, v, 3.02) for u, v in plan], COPING, (0, 0, 1))
        with b.soft():
            for p, q in pairwise(plan):
                b.face(
                    [(*p, 2.86), (*q, 2.86), (*q, 3.02), (*p, 3.02)],
                    STEEL,
                    (p[1] - q[1] or 0.0, q[0] - p[0] and -1.0, 0),
                )
        for u in (-1.75, 1.75):
            b.tube((u, -1.25, 0.0), (u, -1.25, 2.9), 0.05, ALUMINIUM, 8)
        with b.fine():
            b.lettering(words, "right", -1.35, (0.0, 3.24), 0.36, STEEL, "gill", 2.9, depth=0.05)
    for side in (-1, 1):
        with b.on_wall(90 * side, 1.5):
            a, c = sorted((-side * out, -side * (out - 0.5)))
            b.panel(
                [(a, -0.05), (c, -0.05), (c, GROUND - 0.2), (a, GROUND - 0.2)], BLACK_STONE, (), 1.0
            )


def pergola(
    b: Block, x: tuple[float, float], y: tuple[float, float], z: float, rng: random.Random
) -> None:
    """A pergola of white posts and beams over a terrace of slabs on a roof, with tubs of green and two deck chairs."""
    for a, c in pairwise(cuts(*x, 0.75)):
        for d, e in pairwise(cuts(*y, 0.8)):
            slab = [
                (a + 0.015, d + 0.015),
                (c - 0.015, d + 0.015),
                (c - 0.015, e - 0.015),
                (a + 0.015, e - 0.015),
            ]
            b.deck(slab, z + 0.05, PAVING.varied(rng, 0.06))
    posts = [x[0] + 0.2 + (x[1] - x[0] - 0.4) * k / 2 for k in range(3)]
    for v in (y[0] + 0.25, y[1] - 0.25):
        for u in posts:
            b.box((u - 0.06, u + 0.06), (v - 0.06, v + 0.06), (z, z + 2.35), WHITE)
        b.box((x[0] - 0.1, x[1] + 0.1), (v - 0.05, v + 0.05), (z + 2.35, z + 2.5), WHITE)
    n = 9
    for k in range(n):
        u = x[0] + (x[1] - x[0]) * (k + 0.5) / n
        b.box(
            (u - 0.045, u + 0.045),
            (y[0] - 0.15, y[1] + 0.15),
            (z + 2.5, z + 2.62),
            WHITE.shaded(0.97),
        )
    for u, v, flower in ((x[0] + 0.4, y[1] - 0.6, GERANIUM), (x[1] - 0.5, y[0] + 0.6, MARIGOLD)):
        b.box((u - 0.3, u + 0.3), (v - 0.3, v + 0.3), (z + 0.05, z + 0.5), CREAM)
        b.flowers((u - 0.28, u + 0.28), (v - 0.24, v + 0.24), z + 0.55, flower, rng)
    for u, cloth in ((x[0] + 1.7, GERANIUM), (x[0] + 2.8, Paint((44, 104, 156), "matte"))):
        seat = [(u - 0.27, y[0] + 0.7, z + 0.32), (u + 0.27, y[0] + 0.7, z + 0.32)]
        seat += [(u + 0.27, y[0] + 1.6, z + 0.95), (u - 0.27, y[0] + 1.6, z + 0.95)]
        b.face(seat, cloth, (0, -0.4, 1))
        for w in (-0.29, 0.29):
            b.bar([(u + w, y[0] + 0.55, z + 0.22), (u + w, y[0] + 1.65, z + 0.99)], 0.05, 0.05, OAK)
            b.bar([(u + w, y[0] + 0.9, z + 0.72), (u + w, y[0] + 1.5, z + 0.06)], 0.05, 0.05, OAK)


# The brick one of the 1920s


def brick_block(
    name: str = "home_flats_2",
    brick: Paint = RED_BRICK,
    stone: Paint = STONE,
    wood: Paint = GREEN_WOOD,
    stripes: Paint = GREEN_STRIPES,
    signs: Sequence[str] = ("BAKERY", "SHOES", "GRANT HOUSE", "TEA", "SOAP"),
    advert: tuple[Paint, Paint] = (NAVY, CANVAS),
) -> None:
    """A block of red brick after the game's second: a floor of cut stone along the street with a tall arched portal in its middle, brick
    piers running up between the windows, loggias sunk into the wall on every floor, a bay of tall windows half a floor out of step
    over the stairs, a stone cornice under a stepped parapet, and stacks with their pots. Its ends carry painted signs."""
    b = Block()
    rng = random.Random(1927)
    curtains: Curtains = cycle((LACE, CRETONNE, None, LINEN, LACE, None, LACE, None, LINEN))
    long, deep = 8.7, 5.5
    roof = ROOF
    top = roof + 1.0
    floors = [GROUND + k * STOREY for k in range(UPPER)]

    def sash(x: float, z: float, wide: float = 1.05, low: float = 0.78, high: float = 2.45) -> Hole:
        head = (x - wide / 2 - 0.12, x + wide / 2 + 0.12)
        b.box(head, (-0.035, 0.0), (z + high, z + high + 0.24), stone)
        dress = {"head": square, "rail": 0.5, "architrave": 0.0, "fan": False, "deep": 0.12}
        dress |= {"curtain": next(curtains), "upright": wide > 0.8}
        return b.arched_window(x, (z + low, z + high), wide, 0.0, brick, stone, **dress)

    for turn in (0, 90, 180, 270):
        flank = turn in (90, 270)
        half, away = (deep, long) if flank else (long, deep)
        near = -1 if turn == 90 else 1
        with b.on_wall(turn, away):
            holes: list[Hole] = []
            for z in floors:
                if turn == 0:
                    for side in (-1, 1):
                        holes += [sash(side * u, z) for u in (6.55, 7.75)]
                        holes.append(
                            b.loggia(side * 3.75, z, 2.7, 2.5, brick, CREAM, rng, curtains)
                        )
                        loggia_front(b, side * 3.75, z, 2.7, stone, rng)
                elif flank:
                    holes += [sash(near * u, z) for u in (4.3, 1.9)]
                    if z in floors[:1]:
                        holes += [sash(near * u, z) for u in (-1.2, -3.9)]
                else:
                    holes += [sash(u, z) for u in (-7.6, -5.4, 5.4, 7.6)]
                    holes += [sash(u, z, 0.7, 1.2) for u in (-2.0, 2.0)]
                    holes.append(sash(0.0, z - 1.5, 1.2))
                    for side in (-1, 1):
                        kitchen_balcony(b, side * 3.65, z, brick, wood, rng, holes)
            if turn == 0:
                holes.append((-1.75, 1.75, GROUND, top))
            wall = [(-half, GROUND), (half, GROUND), (half, top), (-half, top)]
            b.panel(wall, brick, holes, 1.8)
            for u in {0: (5.55, 8.45), 180: (8.45,)}.get(turn, (5.2,)):
                for side in (-1, 1):
                    reach = (side * u - 0.25, side * u + 0.25)
                    b.box(reach, (-0.12, 0.0), (GROUND, roof - 0.35), brick)
                    b.box(
                        (reach[0] - 0.05, reach[1] + 0.05),
                        (-0.17, 0.0),
                        (roof - 0.6, roof - 0.35),
                        stone,
                    )
            if flank:
                painted_sign(
                    b,
                    -near * 2.5,
                    (floors[4] + 0.35, floors[7] + 2.5),
                    signs[3 if near > 0 else 4],
                    advert,
                    rng,
                )
            stone_floor(b, turn, half, near, brick, stone, wood, stripes, signs, rng)
    portal_bay(b, deep, brick, stone, wood, signs[2], rng)
    half = (long, deep)
    b.girdle(
        half,
        [
            (0.0, GROUND - 0.2),
            (0.12, GROUND - 0.16),
            (0.12, GROUND),
            (0.03, GROUND + 0.1),
            (0.0, GROUND + 0.1),
        ],
        stone,
    )
    crown = [
        (0.0, roof - 0.35),
        (0.1, roof - 0.32),
        (0.1, roof - 0.12),
        (0.3, roof),
        (0.42, roof + 0.03),
    ]
    b.girdle(half, [*crown, (0.42, roof + 0.2), (0.0, roof + 0.26)], stone)
    b.flat_roof(half, roof + 0.15, top, brick, 9)
    b.lift_house((-1.6, 1.6), (-1.4, 1.8), (roof + 0.15, roof + 2.5), brick, stone)
    for x, y in ((-6.6, 2.8), (6.4, 3.1), (-4.4, -2.6)):
        b.brick_stack(
            (x - 0.75, x + 0.75),
            (y - 0.36, y + 0.36),
            (roof + 0.15, roof + 2.35),
            31,
            4,
            brick.as_("matte").shaded(0.86),
        )
    b.aerial(3.6, -1.6, roof + 0.15, 15)
    b.aerial(-2.6, 3.4, roof + 0.15, 60, 2.8)
    if not QUICK:
        b.drop_hidden()
    b.save(name)


def loggia_front(
    b: Block, x: float, z: float, wide: float, stone: Paint, rng: random.Random
) -> None:
    """The edge of the brick block's loggias: a slab of stone, a railing of iron and, over some, flowers along it."""
    half = wide / 2
    b.box((x - half, x + half), (-0.1, 0.06), (z - 0.2, z + 0.06), stone)
    line = [Vector((x - half, -0.04, 0)), Vector((x + half, -0.04, 0))]
    b.railing(line, z + 0.06, 0.9, IRON, True)
    if rng.random() < 0.75:
        a = x + rng.choice((-1, 1)) * 0.25 * half
        b.flower_box(a, z + 0.98, 1.4, rng.choice((GERANIUM, PETUNIA, MARIGOLD, GERANIUM)), rng)


def kitchen_balcony(
    b: Block, x: float, z: float, wall: Paint, wood: Paint, rng: random.Random, holes: list[Hole]
) -> None:
    """A small balcony of iron at the brick block's back, before a kitchen's door, with washing hung out over some."""
    holes.append(b.glass_door((x - 0.45, x + 0.45), (z + 0.03, z + 2.3), wall, WHITE, rng))
    b.box((x - 1.1, x + 1.1), (-0.95, 0.0), (z - 0.12, z), PAVING)
    line = [
        Vector((x - 1.05, 0.0, 0)),
        Vector((x - 1.05, -0.9, 0)),
        Vector((x + 1.05, -0.9, 0)),
        Vector((x + 1.05, 0.0, 0)),
    ]
    b.railing(line, z, 0.95, IRON, False)
    if rng.random() < 0.5:
        b.washing((x - 1.0, x + 1.0), -0.96, z + 0.9, (CANVAS, CREAM, *WARES), rng)


def painted_sign(
    b: Block,
    x: float,
    z: tuple[float, float],
    words: str,
    paints: tuple[Paint, Paint],
    rng: random.Random,
) -> None:
    """A sign as old as the house painted on its bare end, its letters one over another, the bricks showing through."""
    ground, ink = paints
    wide, (z0, z1) = 2.7, z
    faded = lambda p: 0.94 + 0.16 * noise.noise(p * 1.7)
    with b.worn(RED_BRICK.shaded(0.7), lambda p: 0.1 + 0.3 * noise.noise(p * 2.3)):
        b.panel(
            [(x - wide / 2, z0), (x + wide / 2, z0), (x + wide / 2, z1), (x - wide / 2, z1)],
            ground,
            (),
            0.45,
            -0.006,
            faded,
        )
    rim = 0.14
    for a, c in (
        ((x - wide / 2 + rim, z0 + rim), (x + wide / 2 - rim, z0 + rim)),
        ((x - wide / 2 + rim, z1 - rim), (x + wide / 2 - rim, z1 - rim)),
    ):
        b._strip(a, c, 0.07, ink.shaded(0.9), -0.009)
    for side in (-1, 1):
        u = x + side * (wide / 2 - rim)
        b._strip((u, z0 + rim), (u, z1 - rim), 0.07, ink.shaded(0.9), -0.009)
    n = len(words)
    step = (z1 - z0 - 0.7) / n
    for k, letter in enumerate(words):
        v = z1 - 0.35 - step * (k + 0.5)
        b.lettering(letter, "right", -0.008, (x, v), min(1.55, 0.78 * step), ink, "slab")


def stone_floor(
    b: Block,
    turn: float,
    half: float,
    near: int,
    brick: Paint,
    stone: Paint,
    wood: Paint,
    stripes: Paint,
    signs: Sequence[str],
    rng: random.Random,
) -> None:
    """The brick block's ground floor on one of its sides: cut stone in courses, with two shops under awnings along the street."""
    foot = 0.3
    holes: list[Hole] = []
    if turn == 0:
        holes.append((-1.75, 1.75, 0.0, GROUND))
        for side, goods in ((-1, CAKES), (1, WARES)):
            window = both(3.7, 7.7, side)
            holes.append(b.shop_window(window, (foot, 2.85), wood, goods, rng, bars=4))
            b.fascia(
                both(2.3, 7.9, side), (2.85, 3.35), wood, signs[0 if side < 0 else 1], height=0.3
            )
            b.awning(both(3.55, 7.85, side), 2.85, 1.15, 0.5, (stripes, CANVAS))
            holes.append(
                b.panel_door(
                    side * 2.95, foot, 0.95, 2.2, wood.shaded(1.25), wood, stone, 0.12, True
                )
            )
            b.steps(side * 2.95, 1.2, foot, 0.4, rng, 1, PAVING)
    else:
        spots = (4.3, 1.9, -1.2, -3.9) if turn != 180 else (-7.4, -5.2, -2.6, 2.6, 5.2, 7.4)
        for u in spots:
            window = both(u - 0.55, u + 0.55, near if turn != 180 else 1)
            holes.append(
                b.glazing(window, (1.25, 2.85), stone, WHITE, rng, 2, across=(0.5,), sill=stone)
            )
        if turn == 180:
            holes.append(b.panel_door(0.0, 0.05, 1.0, 2.3, wood, WHITE, stone, 0.12))
    b.ashlar((-half, half), (0.55, GROUND - 0.15), stone, round(turn) + 5, holes, 0.46)
    gaps = [(x0, x1) for x0, x1, z0, _ in holes if z0 < 0.5]
    b.plinth(2 * half, 0.56, PEBBLES, round(turn) + 6, gaps=gaps)


def portal_bay(
    b: Block, deep: float, brick: Paint, stone: Paint, wood: Paint, words: str, rng: random.Random
) -> None:
    """The middle of the brick block's front, standing out a little: an arched portal of stone, the stairs' tall windows over it and a
    stepped crest above the parapet with a stone in it."""
    half, proud = 1.75, 0.42
    foot, roof = 0.0, ROOF
    steps = [
        (half, roof + 1.0),
        (half, roof + 1.5),
        (1.15, roof + 1.5),
        (1.15, roof + 2.0),
        (0.6, roof + 2.0),
        (0.6, roof + 2.4),
    ]
    with b.on_wall(0, deep + proud):
        spring, r = 2.35, 0.95
        ring = arc(0.0, spring, r, 180, 0, 12)
        for p, q in pairwise(ring):
            crown = GROUND + 0.95
            b.face(
                [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 0, crown), (p[0], 0, crown)],
                stone,
                (0, -1, 0),
            )
            mid = Vector((0.0, spring)) - (Vector(p) + Vector(q)) / 2
            b.face(
                [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 0.55, q[1]), (p[0], 0.55, p[1])],
                stone.shaded(0.86),
                (mid.x, 0, mid.y),
            )
        for side in (-1, 1):
            a, c = both(r, half, side)
            b.ashlar((a, c), (foot, GROUND + 0.95), stone, 40 + side, (), 0.47)
            b.face(
                [
                    (side * r, 0, foot),
                    (side * r, 0.55, foot),
                    (side * r, 0.55, spring),
                    (side * r, 0, spring),
                ],
                stone.shaded(0.86),
                (-side, 0, 0),
            )
        band = arc(0.0, spring, r + 0.26, 180, 0, 12)
        b.band(ring[::-1], 0.0, (-0.07, 0.0), stone.shaded(1.05), band[::-1])
        b.box(
            (-0.17, 0.17), (-0.13, 0.0), (spring + r - 0.05, spring + r + 0.42), stone.shaded(1.05)
        )
        with b.moved(0.0, 0.55):
            b.panel_door(-0.475, 0.32, 0.95, 2.03, wood.shaded(1.15), wood, stone, 0.02, True)
            b.panel_door(0.475, 0.32, 0.95, 2.03, wood.shaded(1.15), wood, stone, 0.02, True)
            fan = [(-r, spring), (r, spring), *arc(0.0, spring, r, 0, 180, 12)[1:-1]]
            b._sky(fan, 0.0, SHOP_GLASS)
            for a in (45, 90, 135):
                tip = (r * math.cos(math.radians(a)), spring + r * math.sin(math.radians(a)))
                b._strip((0.0, spring), tip, 0.05, WHITE, -0.004)
            b.box((-r, r), (-0.03, 0.0), (spring - 0.02, spring + 0.07), WHITE)
        b.box((-r - 0.2, r + 0.2), (-0.4, 0.6), (-0.05, 0.16), PAVING)
        b.box((-r, r), (-0.05, 0.6), (0.16, 0.32), PAVING.shaded(1.04))
        sign = (GROUND + 0.18, GROUND + 0.62)
        b.box((-1.5, 1.5), (-0.04, 0.0), sign, stone.shaded(1.06))
        with b.fine():
            b.lettering(
                words, "right", -0.045, (0.0, sum(sign) / 2), 0.26, stone.shaded(0.3), "roman", 2.5
            )
        holes = []
        for k in range(UPPER):
            low = GROUND + 1.65 + k * STOREY
            if low + 2.0 > roof + 0.6:
                continue
            hole = b.glazing(
                (-0.6, 0.6),
                (low, low + 2.05),
                brick,
                WHITE,
                rng,
                2,
                across=(0.33, 0.66),
                sill=stone,
            )
            for u in (-0.78, 0.6):
                b.box((u, u + 0.18), (-0.05, 0.0), (low - 0.05, low + 2.05), stone)
            b.box((-0.86, 0.86), (-0.08, 0.0), (low + 2.05, low + 2.32), stone)
            holes.append(hole)
        outline = [
            (-half, GROUND + 0.95),
            (half, GROUND + 0.95),
            (half, roof + 1.0),
            (-half, roof + 1.0),
        ]
        b.panel(outline, brick, holes, 1.8)
        for (x1, z0), (_, z1) in pairwise(steps[:1] + steps):
            if z1 - z0 > 0.01:
                b.panel([(-x1, z0), (x1, z0), (x1, z1), (-x1, z1)], brick, (), 1.8)
        for side in (-1, 1):
            b.box(
                both(half - 0.42, half + 0.03, side),
                (-0.07, 0.0),
                (GROUND + 0.95, roof + 0.9),
                brick,
            )
        b.box((-0.45, 0.45), (-0.06, 0.0), (roof + 0.75, roof + 1.75), stone)
        b.box((-0.32, 0.32), (-0.09, -0.06), (roof + 0.9, roof + 1.6), stone.shaded(1.06))
        for x1, z1 in ((half, roof + 1.5), (1.15, roof + 2.0), (0.6, roof + 2.4)):
            b.box((-x1 - 0.06, x1 + 0.06), (-0.07, 0.5), (z1, z1 + 0.1), stone)
    for side in (-1, 1):
        with b.on_wall(90 * side, half):
            a, c = sorted((-side * (deep + proud), -side * deep))
            b.panel([(a, foot), (c, foot), (c, GROUND + 0.95), (a, GROUND + 0.95)], stone, (), 1.8)
            b.panel(
                [(a, GROUND + 0.95), (c, GROUND + 0.95), (c, roof + 1.5), (a, roof + 1.5)],
                brick,
                (),
                1.8,
            )
    for x1, z0, z1 in (
        (half, roof + 1.0, roof + 1.5),
        (1.15, roof + 1.5, roof + 2.0),
        (0.6, roof + 2.0, roof + 2.4),
    ):
        b.box((-x1, x1), (-deep - proud + 0.01, -deep + 0.05), (z0, z1), brick)


# The one of concrete panels of the 1960s

BASEMENT, PANEL, PANELS = 1.0, 2.8, 11
"""How high the lowest flats of a block of panels lie over the ground, how high a panel is and how many stand on one another."""


def panel_block(
    name: str = "home_flats_3",
    colour: Paint = ORANGE,
    number: str = "3",
    concrete: Paint = CONCRETE,
) -> None:
    """A length of a block of concrete panels after the game's third: a grid of joints with every panel a shade of its own, windows in
    strict rows, balconies one over another with fronts of ribbed sheet in one bright colour, stairs lit through glass bricks, and
    the lift's hut, flues and aerials on the roof. Lengths of it stand end to end in a longer block. On its ends is the block's
    number, as tall as a floor."""
    b = Block()
    rng = random.Random(1966 + ord(number[0]))
    curtains: Curtains = cycle(
        (LACE, None, LACE, LINEN, None, LACE, CRETONNE, None, LACE, None, LINEN)
    )
    long, deep = 9.0, 5.4
    roof = BASEMENT + PANELS * PANEL
    top = roof + 0.65
    floors = [BASEMENT + k * PANEL for k in range(PANELS)]

    def window(x: float, z: float, wide: float, panes: int) -> Hole:
        opening = (x - wide / 2, x + wide / 2), (z + 0.88, z + 2.36)
        return b.glazing(
            *opening, concrete, WHITE, rng, panes, 0.09, curtains=curtains, sill=ALUMINIUM
        )

    for turn in (0, 90, 180, 270):
        flank = turn in (90, 270)
        half, away = (deep, long) if flank else (long, deep)
        near = -1 if turn == 90 else 1
        columns = {
            0: (-9.0, -5.45, -1.5, 1.5, 5.45, 9.0),
            180: (-9.0, -6.1, -2.9, 0.0, 2.9, 6.1, 9.0),
        }
        with b.on_wall(turn, away):
            holes: list[Hole] = []
            for k, z in enumerate(floors):
                if turn == 0:
                    for side in (-1, 1):
                        holes.append(window(side * 7.2, z, 2.2, 3))
                        holes += balcony_openings(b, side * 3.55, z, concrete, rng, curtains)
                        panel_balcony(b, side * 3.55, z, colour, rng, (k + (side > 0)) % 3)
                elif flank:
                    holes.append(window(0.0, z, 1.35, 2))
                else:
                    for side in (-1, 1):
                        holes.append(window(side * 1.45, z, 2.1, 3))
                        holes.append(window(side * 7.55, z, 1.4, 2))
                        holes += balcony_openings(b, side * 4.5, z, concrete, rng, curtains)
                        panel_balcony(b, side * 4.5, z, colour, rng, (2 * k + (side > 0)) % 3)
            if turn == 0:
                holes.append((-1.5, 1.5, BASEMENT, roof))
                stair_core(b, floors, roof, concrete, colour, number, rng)
            marks = columns.get(turn, (-5.4, -1.8, 1.8, 5.4))
            for x0, x1 in pairwise(marks):
                for z0, z1 in pairwise([*floors, top]):
                    z1 = top if z1 == roof else z1
                    if z0 >= roof - 0.01:
                        continue
                    one = concrete.varied(rng, 0.035)
                    inside = [
                        h
                        for h in holes
                        if x0 - 0.01 <= h[0] and h[1] <= x1 + 0.01 and h[3] > z0 and h[2] < z1
                    ]
                    face = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
                    b.panel(face, one, inside, 0.9, tint=streaked(turn + 2.0))
            joints(b, marks, floors, top, holes, concrete)
            basement(b, turn, half, marks, colour, rng)
            if flank:
                spot = near * 3.6, floors[-2] + 0.5 * PANEL
                b.lettering(number, "right", -0.012, spot, 2.35, colour, "block")
                b.box(
                    (near * 3.6 - 0.8, near * 3.6 + 0.8),
                    (-0.012, 0.0),
                    (floors[-2] - 0.42, floors[-2] - 0.12),
                    colour,
                )
    b.flat_roof((long, deep), roof, top, concrete, 11)
    b.lift_house((-1.9, 1.9), (-1.6, 2.4), (roof, roof + 2.5), concrete, COPING)
    for x, y in ((-5.4, 1.8), (5.4, 1.8), (-7.4, -2.8), (7.4, -2.8)):
        b.vent(x, y, roof, concrete, 0.8)
    for x, y, turn, high in (
        (-3.6, -1.4, 20, 2.6),
        (3.9, 3.4, 70, 2.2),
        (6.6, -0.6, 35, 3.0),
        (-6.4, 3.6, 0, 2.4),
    ):
        b.aerial(x, y, roof, turn, high)
    if not QUICK:
        b.drop_hidden()
    b.save(name)


def joints(
    b: Block,
    marks: Sequence[float],
    floors: Sequence[float],
    top: float,
    holes: Sequence[Hole],
    concrete: Paint,
) -> None:
    """The sealed joints between panels, across no opening: a soft line a hand wide, which holds together from afar, and up close the
    dark seal in its middle."""
    lines = [((a, z), (c, z)) for z in floors[1:] for a, c in free(marks[0], marks[-1], z, holes)]
    lines += [((x, floors[0]), (x, top)) for x in marks[1:-1]]
    ends = [(marks[0] + 0.05, 1), (marks[-1] - 0.05, -1)]
    with b.even():
        for p, q in lines:
            b._strip(p, q, 0.12, concrete.shaded(0.84), -0.003)
        for x, _ in ends:
            b._strip((x, floors[0]), (x, top), 0.1, concrete.shaded(0.9), -0.003)
        with b.fine():
            for p, q in lines:
                b._strip(p, q, 0.04, concrete.shaded(0.56), -0.006)
            for x, way in ends:
                u = x - way * 0.03
                b._strip((u, floors[0]), (u, top), 0.03, concrete.shaded(0.66), -0.006)


def balcony_openings(
    b: Block, x: float, z: float, wall: Paint, rng: random.Random, curtains: Curtains
) -> list[Hole]:
    """A door and a window side by side behind a balcony."""
    door = b.glass_door(
        (x - 1.35, x - 0.5), (z + 0.05, z + 2.36), wall, WHITE, rng, deep=0.09, curtains=curtains
    )
    window = (x - 0.44, x + 1.4), (z + 0.88, z + 2.36)
    return [door, b.glazing(*window, wall, WHITE, rng, 2, 0.09, curtains=curtains, sill=ALUMINIUM)]


def panel_balcony(
    b: Block, x: float, z: float, colour: Paint, rng: random.Random, kept: int
) -> None:
    """A balcony with a front of ribbed sheet, and what its people keep on it: flowers, washing or nothing."""
    half, out, low, high = 1.65, 1.15, z + 0.08, z + 0.98
    b.box((x - half, x + half), (-out, 0.0), (z - 0.15, z), CONCRETE.shaded(0.98))
    sheets = (
        ((x - half, -out), (x + half, -out)),
        ((x + half, -out), (x + half, 0.0)),
        ((x - half, 0.0), (x - half, -out)),
    )
    sheet = colour.varied(rng, 0.05)
    for p, q in sheets:
        reach = math.dist(p, q) / 2
        with b.facet(p, q):
            b.box((-reach, reach), (-0.025, 0.025), (low, high), sheet)
            b.box((-reach - 0.03, reach + 0.03), (-0.045, 0.045), (high, high + 0.06), ALUMINIUM)
            with b.fine():
                n = round(2 * reach / 0.13)
                for k in range(n):
                    u = reach * (2 * (k + 0.5) / n - 1)
                    b._strip((u, low + 0.02), (u, high - 0.01), 0.05, sheet.shaded(0.72), -0.028)
                    b._strip(
                        (u + 0.05, low + 0.02),
                        (u + 0.05, high - 0.01),
                        0.018,
                        sheet.shaded(1.3),
                        -0.028,
                    )
    if kept == 0:
        flower = rng.choice((GERANIUM, PETUNIA, MARIGOLD))
        with b.moved(0.0, -out - 0.02, 0.0):
            b.flower_box(x + rng.choice((-0.75, 0.0, 0.75)), z + 1.08, 1.6, flower, rng, CREAM)
    elif kept == 1:
        b.washing(
            (x - half + 0.1, x + half - 0.1), -out + 0.25, z + 1.85, (CANVAS, CREAM, *WARES), rng
        )


def stair_core(
    b: Block,
    floors: Sequence[float],
    roof: float,
    concrete: Paint,
    colour: Paint,
    number: str,
    rng: random.Random,
) -> None:
    """The middle of a block of panels: its way in under a slab on steel posts, and over it fields of glass bricks half a floor out of
    step with the flats."""
    top = roof + 0.65
    holes: list[Hole] = []
    for k in range(PANELS):
        low = BASEMENT + 2.0 + k * PANEL
        field = (-1.05, 1.05), (low, min(low + 2.2, roof - 0.3))
        b.glass_bricks(*field, 0.08)
        for edge, way in ((-1.05, 1), (1.05, -1)):
            cheek = [
                (edge, 0, field[1][0]),
                (edge, 0.08, field[1][0]),
                (edge, 0.08, field[1][1]),
                (edge, 0, field[1][1]),
            ]
            b.face(cheek, concrete.shaded(0.86), (way, 0, 0))
        b.sill((-1.1, 1.1), low + 0.01, 0.06, ALUMINIUM, back=0.08, thick=0.04)
        holes.append((*field[0], *field[1]))
    holes.append(b.glass_door((-0.85, 0.85), (0.2, 2.42), concrete, ALUMINIUM, rng, 2, 0.3, 0.12))
    b.panel(
        [(-1.5, -0.05), (1.5, -0.05), (1.5, top), (-1.5, top)],
        concrete.shaded(1.03),
        holes,
        0.9,
        tint=streaked(5.0),
    )
    b.box((-1.3, 1.3), (-1.5, 0.3), (-0.05, 0.2), PAVING)
    b.box((-1.75, 1.75), (-1.95, 0.0), (2.72, 2.9), COPING)
    b.deck([(-1.65, -1.85), (1.65, -1.85), (1.65, -0.02), (-1.65, -0.02)], 2.905, FELT)
    b.box((-1.78, 1.78), (-1.98, -1.95), (2.68, 2.94), colour)
    for u in (-1.6, 1.6):
        b.tube((u, -1.8, 0.0), (u, -1.8, 2.72), 0.055, STEEL, 8)
    b.box((-1.75, -1.62), (-1.6, 0.0), (-0.05, 2.72), PEBBLES.shaded(1.1))
    with b.fine():
        b.lettering(number, "right", -1.985, (0.0, 2.81), 0.2, CANVAS, "block")
        b.box((1.05, 1.32), (-0.04, 0.0), (1.2, 1.62), ALUMINIUM)


def basement(
    b: Block, turn: float, half: float, marks: Sequence[float], colour: Paint, rng: random.Random
) -> None:
    """The foot of a block of panels, of washed pebbles, with a small window to every bay."""
    holes: list[Hole] = [(-1.5, 1.5, -0.05, BASEMENT)] if turn == 0 else []
    for x0, x1 in pairwise(marks):
        x = (x0 + x1) / 2
        if turn == 0 and abs(x) < 1.5:
            continue
        holes.append(
            b.glazing((x - 0.5, x + 0.5), (0.35, 0.78), PEBBLES, STEEL, rng, 2, 0.12, sill=None)
        )
    grit = lambda p: 1 + 0.12 * noise.noise(p * 4.1)
    b.panel(
        [(-half, -0.05), (half, -0.05), (half, BASEMENT), (-half, BASEMENT)],
        PEBBLES,
        holes,
        0.7,
        tint=grit,
    )
    for x0, x1 in ((-half, -1.5), (1.5, half)) if turn == 0 else ((-half, half),):
        ledge = [
            (0.0, BASEMENT - 0.05),
            (0.05, BASEMENT - 0.04),
            (0.05, BASEMENT + 0.02),
            (0.0, BASEMENT + 0.04),
        ]
        b.cornice((x0, x1), ledge, COPING.shaded(0.9))


BUILDS: dict[str, Callable[..., None]] = {
    "home_flats": white_block,
    "home_flats_cream": partial(
        white_block,
        render=matte(250, 220, 158),
        stripes=matte(34, 88, 132),
        signs=("BAR", "TOYS", "ASTORIA"),
    ),
    "home_flats_2": brick_block,
    "home_flats_brown": partial(
        brick_block,
        brick=Paint((158, 84, 62), "brick"),
        stone=matte(226, 216, 196),
        wood=matte(26, 40, 78),
        stripes=matte(150, 38, 34),
        signs=("GROCER", "HATS", "PARK HOUSE", "COLA", "TOYS"),
        advert=(matte(168, 38, 34), CANVAS),
    ),
    "home_flats_3": panel_block,
    "home_flats_yellow": partial(panel_block, colour=matte(240, 184, 44), number="5"),
    "home_flats_blue": partial(panel_block, colour=matte(52, 118, 170), number="8"),
    "home_flats_green": partial(panel_block, colour=matte(84, 142, 92), number="12"),
}
"""The three, and the same in other colours, so that a street of them is not one block over and over."""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    names = [a for a in sys.argv[sys.argv.index("--") + 2 :] if a != "--quick"]
    for name in names or BUILDS:
        BUILDS[name](name)


if __name__ == "__main__":
    main()
