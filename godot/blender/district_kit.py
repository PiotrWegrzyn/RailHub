"""What the example districts of the Godot trial are laid out with: grounds, homes, fences, trees and things in their places.

A district takes two cells by two. It is measured in metres from its corner at the left of the screen: x runs to the upper right and
y to the lower right, so the viewer stands towards -x and +y. Ways are told in degrees from x round towards y: 180 looks to the lower
left, where the light comes from, and 90 to the lower right.
"""

from __future__ import annotations

import itertools
import math
import random
from collections.abc import Iterable, Sequence
from typing import NamedTuple

import numpy as np
from estate_things import room

Spot = tuple[float, float]

CELL, PLOT = 72.0, 9.0
LANES = (4.5, 76.5, 148.5)
"""Where the roads round a district's cells run, both ways."""
SPAN = 153.0
"""How far a district reaches with the roads along all its edges."""
KERB = 2.9
"""How far a street's kerbs stand from its middle in a town."""
BLOCKS = ((7.4, 73.6), (79.4, 145.6))
"""Where the blocks between a town's streets begin and end, both ways."""
MARGIN = 13.5
EACH = 4
"""Pictures of the ground hold this many spots a metre and lie this far past a district's edge."""
DEEPEST = 2.0
"""How many metres in from an edge, or out from it, the pictures of the ground still tell apart."""
FENCE = 4.5
STEP = 0.14
"""How high a pavement lies above its street."""
UPPER_RIGHT, LOWER_RIGHT, LOWER_LEFT, UPPER_LEFT = 0.0, 90.0, 180.0, 270.0
VIEWER = 135.0

SOFT = ("earth", "gravel", "lawn", "damp")
HARD = ("setts_y", "setts_x", "arches", "flags")

WEAR = {
    "well": 1.7,
    "pump": 1.3,
    "swing": 1.6,
    "haystack": 2.6,
    "woodpile": 1.5,
    "chopping_block": 1.7,
    "hen_house": 1.9,
    "sty": 2.9,
    "privy": 1.0,
    "shed": 1.8,
    "kennel": 1.1,
    "feeding_hens": 1.4,
    "chopping": 0.8,
    "trough": 1.6,
    "pen": 3.0,
    "washing": 0.0,
    "round_bench": 1.6,
    "village_bench": 0.7,
    "on_a_bench": 0.7,
    "water_butt": 0.7,
    "barrow": 0.6,
}
"""How far round some things the grass is worn away, in metres."""


def way(degrees: float) -> tuple[float, float]:
    a = math.radians(degrees)
    return math.cos(a), math.sin(a)


TOWERS = {
    "radiator": (13.3, 11.8, 9.8),
    "city_hall": (17.1, 16.0, 9.8),
    "rose": (11.2, 9.0, 8.8),
    "fifth": (10.7, 9.7, 9.5),
    "park": (15.2, 8.4, 7.7),
    "broad": (10.2, 9.4, 8.5),
}
"""The ground of the skyscrapers: from the middle of each to its sides, to its front and to its back, in metres."""
ROOM = {
    "stall": (1.6, 2.9),
    "market_hall": (4.6, 6.6),
    "market_cross": (2.3, 2.3),
    "merry_go_round": (4.9, 4.9),
    "fountain": (5.1, 5.1),
    "monument": (4.3, 4.3),
    "kiosk": (2.6, 2.6),
    "bill_column": (1.3, 1.3),
    "cafe_table": (2.1, 2.1),
    "crocks": (2.3, 2.6),
    "poultry": (1.7, 1.9),
    "sacks": (1.1, 1.4),
    "barrels": (1.2, 1.6),
    "pumpkins": (1.7, 2.1),
    "pen": (2.5, 3.1),
    "market_cart": (3.8, 1.5),
    "flower_seller": (1.9, 2.7),
    "organ_grinder": (2.0, 1.2),
    "puppet_booth": (4.1, 1.6),
    "parterre": (2.3, 3.9),
    "rose_bed": (1.4, 4.8),
    "statue": (2.0, 2.0),
    "bandstand": (4.8, 4.3),
    "candelabra": (0.9, 0.9),
    "palm_house": (4.1, 6.0),
    "border": (1.0, 4.9),
    "round_bed": (2.2, 2.2),
    "bed": (1.4, 5.0),
    "well": (1.4, 2.1),
    "pump": (1.2, 1.2),
    "trough": (0.8, 2.3),
    "bench": (0.7, 1.0),
    "on_a_bench": (0.7, 1.0),
    "omnibus": (3.7, 1.1),
    "landau": (3.3, 1.0),
    "hansom": (2.7, 1.0),
    "dray": (4.0, 1.1),
    "gig": (2.2, 1.0),
    "tub": (0.8, 0.8),
    "shed": (2.4, 2.7),
    "haystack": (2.9, 2.9),
    "woodpile": (1.2, 3.1),
    "hen_house": (2.3, 1.6),
    "picnic": (1.8, 1.9),
    **{f"tower_{kind}": (aside, max(reach)) for kind, (aside, *reach) in TOWERS.items()},
    "garden_seat": (3.7, 1.1),
    "motor_cab": (2.0, 1.0),
    "tourer": (2.0, 1.0),
    "upright_saloon": (2.1, 1.0),
    "open_top": (3.3, 1.2),
    "croquet": (2.2, 2.2),
    "swing": (1.6, 1.7),
    "washing": (0.7, 4.2),
    "privy": (1.3, 1.3),
    "coal_cart": (3.0, 1.8),
    "decker": (4.2, 1.3),
    "coach": (4.0, 1.2),
    "square_bus": (5.0, 1.3),
    "van": (2.3, 0.9),
    "square_van": (2.5, 1.0),
    "ice_cream_van": (2.5, 1.1),
    **{kind: (2.0, 0.8) for kind in ("small", "tiny", "hatch", "high_cab", "roundback")},
    **{
        kind: (2.6, 1.0) for kind in ("saloon", "packed_saloon", "finned", "taxi", "boxy", "estate")
    },
    **room(),
}
"""How far some things reach from their middle ahead and to either side, for people to keep clear of."""
DEEP = {
    "house": (4.6, 5.0),
    "tenement": (9.1, 6.2),
    **{f"flats_{kind}": (9.0, 6.6) for kind in ("3", "yellow", "blue", "green")},
    "flats": (9.25, 6.7),
}
"""How far a home reaches to either side of its middle, and before and behind it. Lengths of a block of panels stand wall to wall."""


def size_of(model: str) -> Spot:
    return next(size for kind, size in DEEP.items() if kind in model)


class Home(NamedTuple):
    model: str
    x: float
    y: float
    front: float


class Ground:
    """How deep every spot of a district lies inside each stuff, in metres: below nothing it lies outside."""

    def __init__(self, span: float = SPAN, margin: float = MARGIN) -> None:
        self.span, self.margin = span, margin
        n = round((span + 2 * margin) * EACH)
        line = (np.arange(n) + 0.5) / EACH - margin
        self.x, self.y = np.meshgrid(line, line)
        self.depth = {stuff: np.full((n, n), -9.0) for stuff in (*SOFT, *HARD)}

    def _near(self, low: Spot, high: Spot) -> tuple[slice, slice]:
        n = self.x.shape[0]
        ends = [
            (
                max(0, math.floor((a + self.margin - 3) * EACH)),
                min(n, math.ceil((b + self.margin + 3) * EACH)),
            )
            for a, b in zip(low, high, strict=True)
        ]
        return slice(*ends[1]), slice(*ends[0])

    def _lay(self, stuff: str, part: tuple[slice, slice], depth: np.ndarray, off: bool) -> None:
        held = self.depth[stuff][part]
        self.depth[stuff][part] = np.minimum(held, -depth) if off else np.maximum(held, depth)

    def line(
        self, stuff: str, points: Sequence[Spot], half: float, off: bool = False, soft: float = 1.0
    ) -> None:
        """A path along some points, `half` as wide as it is."""
        for a, b in itertools.pairwise(points):
            low, high = np.minimum(a, b) - half, np.maximum(a, b) + half
            part = self._near(tuple(low), tuple(high))
            px, py = self.x[part] - a[0], self.y[part] - a[1]
            run = np.subtract(b, a)
            long = max(float(run @ run), 1e-9)
            t = np.clip((px * run[0] + py * run[1]) / long, 0, 1)
            self._lay(stuff, part, (half - np.hypot(px - t * run[0], py - t * run[1])) * soft, off)

    def disc(
        self,
        stuff: str,
        at: Spot,
        radius: float,
        off: bool = False,
        long: float = 1.0,
        turn: float = 0.0,
    ) -> None:
        """A round of it, or a longish one `long` times as long along `turn`."""
        reach = radius * max(long, 1.0)
        part = self._near((at[0] - reach, at[1] - reach), (at[0] + reach, at[1] + reach))
        c, s = way(turn)
        px, py = self.x[part] - at[0], self.y[part] - at[1]
        u, v = (px * c + py * s) / long, -px * s + py * c
        self._lay(stuff, part, radius - np.hypot(u, v), off)

    def ring(self, stuff: str, at: Spot, radius: float, half: float) -> None:
        reach = radius + half
        part = self._near((at[0] - reach, at[1] - reach), (at[0] + reach, at[1] + reach))
        self._lay(
            stuff,
            part,
            half - abs(np.hypot(self.x[part] - at[0], self.y[part] - at[1]) - radius),
            False,
        )

    def band(self, stuff: str, low: Spot, high: Spot, corner: float, wide: float) -> None:
        """A strip `wide` metres wide inside the edge of an oblong with rounded corners."""
        part = self._near(low, high)
        depth = self._oblong(part, low, high, corner)
        self._lay(stuff, part, np.minimum(depth, wide - depth), False)

    def _oblong(
        self, part: tuple[slice, slice], low: Spot, high: Spot, corner: float
    ) -> np.ndarray:
        middle, half = np.add(low, high) / 2, np.subtract(high, low) / 2
        qx = abs(self.x[part] - middle[0]) - half[0] + corner
        qy = abs(self.y[part] - middle[1]) - half[1] + corner
        return (
            corner
            - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
            - np.minimum(np.maximum(qx, qy), 0)
        )

    def box(
        self, stuff: str, low: Spot, high: Spot, corner: float = 0.0, off: bool = False
    ) -> None:
        """An oblong, its corners rounded."""
        part = self._near(low, high)
        self._lay(stuff, part, self._oblong(part, low, high, corner), off)

    def shape(self, stuff: str, points: Sequence[Spot], off: bool = False) -> None:
        """Whatever lies inside a closed line."""
        ring = np.asarray(points, float)
        part = self._near(tuple(ring.min(0)), tuple(ring.max(0)))
        x, y = self.x[part], self.y[part]
        far, inside = np.full(x.shape, 1e9), np.zeros(x.shape, bool)
        for a, b in zip(ring, np.roll(ring, -1, 0), strict=True):
            run = b - a
            t = np.clip(
                ((x - a[0]) * run[0] + (y - a[1]) * run[1]) / max(float(run @ run), 1e-9), 0, 1
            )
            far = np.minimum(far, np.hypot(x - a[0] - t * run[0], y - a[1] - t * run[1]))
            if a[1] != b[1]:
                crossed = (a[1] > y) != (b[1] > y)
                inside ^= crossed & (x < a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
        self._lay(stuff, part, np.where(inside, far, -far), off)

    def picture(self, stuffs: Sequence[str]) -> np.ndarray:
        whole = np.stack([self.depth[stuff] for stuff in stuffs], -1)
        return np.clip(np.round((0.5 + whole / (2 * DEEPEST)) * 255), 0, 255).astype(np.uint8)


class District:
    """One example district being laid out."""

    def __init__(self, name: str, seed: int, span: float = SPAN, margin: float = MARGIN) -> None:
        self.name = name
        self.rng = random.Random(seed)
        self.ground = Ground(span, margin)
        self.shared: tuple[int, int] = (0, 0)
        """Which of its things a neighbour of its kind has as well, such as the fence between them."""
        self.homes: list[Home] = []
        self.things: list[tuple[str, float, float, float, float, float]] = []
        self.trees: list[tuple[str, float, float, float]] = []
        self.hedges: list[tuple[str, float, float]] = []
        self.plats: list[tuple[Spot, Spot, float]] = []
        """The blocks that lie a step above their streets inside a kerb: two corners and how round they are."""
        self.ponds: list[list[Spot]] = []
        self.asphalt = False
        """Whether its streets are laid with asphalt instead of setts."""

    # Homes ------------------------------------------------------------------------------------

    def home(self, model: str, x: float, y: float, front: float) -> None:
        self.homes.append(Home(f"home_{model}", x, y, front))

    def height(self, x: float, y: float) -> float:
        """How high the ground lies at a spot."""
        inside = any(a[0] < x < b[0] and a[1] < y < b[1] for a, b, _ in self.plats)
        return STEP if inside else 0.0

    def row(
        self, front: float, line: float, start: float, *models: str | float, walk: float = 0.0
    ) -> list[Spot]:
        """Homes side by side with their doors on a line, from `start` on; a number leaves so many metres free between two. Before them
        may run a walk of flagstones, from under their walls on."""
        spots, first = [], start
        for model in models:
            if isinstance(model, float):
                start += model
                continue
            aside, deep = size_of(model)
            u, back = start + aside, deep if front in (LOWER_RIGHT, UPPER_RIGHT) else -deep
            spot = (u, line - back) if front in (LOWER_RIGHT, UPPER_LEFT) else (line - back, u)
            self.home(model, *spot, front)
            spots.append(spot)
            start += 2 * aside
        if walk:
            out = 1 if front in (LOWER_RIGHT, UPPER_RIGHT) else -1
            low, high = sorted((line - 2.0 * out, line + walk * out))
            if front in (LOWER_RIGHT, UPPER_LEFT):
                self.ground.box("flags", (first - 0.4, low), (start + 0.4, high))
            else:
                self.ground.box("flags", (low, first - 0.4), (high, start + 0.4))
        return spots

    def tower(self, kind: str, x: float, y: float) -> tuple[Spot, Spot]:
        """A skyscraper, its front to the lower left on one line and its side to the lower right on another. Gives back the ground it
        takes."""
        aside, before, behind = TOWERS[kind]
        self.things.append((f"tower_{kind}_0", x + before, y - aside, LOWER_RIGHT, 0.0, 1.0))
        return (x, y - 2 * aside), (x + before + behind, y)

    # Things -----------------------------------------------------------------------------------

    def look(self, kind: str, many: int, at: Spot) -> int:
        """The look whose twin stands furthest off."""
        near = [math.inf] * many
        for name, x, y, *_ in self.things:
            other, _, look = name.rpartition("_")
            if other == kind:
                near[int(look)] = min(near[int(look)], math.dist(at, (x, y)))
        first = self.rng.randrange(many)
        return max(((first + k) % many for k in range(many)), key=near.__getitem__)

    def put(
        self,
        kind: str,
        x: float,
        y: float,
        facing: float = VIEWER,
        look: int | None = None,
        stray: float = 0.0,
        up: float = 0.0,
        worn: bool = True,
    ) -> None:
        """Something standing at a spot and facing some way, in a look of its own unless one is asked for."""
        many = LOOKS[kind]
        x, y = x + self.rng.uniform(-stray, stray), y + self.rng.uniform(-stray, stray)
        facing += self.rng.uniform(-1, 1) * (25.0 if stray else 1.5)
        self.things.append(
            (
                f"{kind}_{self.look(kind, many, (x, y)) if look is None else look % many}",
                x,
                y,
                facing,
                up,
                1.0,
            )
        )
        if worn and WEAR.get(kind):
            self.ground.disc("earth", (x, y), WEAR[kind] * self.rng.uniform(0.85, 1.1))

    def free(self, x: float, y: float, room: float) -> bool:
        """Whether nothing of any size stands within so many metres of a spot."""
        for h in self.homes:
            aside, deep = size_of(h.model)
            half = (aside, deep) if h.front in (LOWER_RIGHT, UPPER_LEFT) else (deep, aside)
            if abs(x - h.x) < half[0] + room and abs(y - h.y) < half[1] + room:
                return False
        for name, tx, ty, a, _, _ in self.things:
            ahead, aside = ROOM.get(name.rsplit("_", 1)[0], (0.45, 0.45))
            c, s = way(a)
            u, v = (x - tx) * c + (y - ty) * s, -(x - tx) * s + (y - ty) * c
            if abs(u) < ahead + room and abs(v) < aside + room:
                return False
        if any(math.dist((x, y), (tx, ty)) < 0.7 + room for _, tx, ty, _ in self.trees):
            return False
        return not any(self._in_pond(ring, x, y) for ring in self.ponds)

    @staticmethod
    def _in_pond(ring: list[Spot], x: float, y: float) -> bool:
        """Whether a spot lies in a pond or on its bank."""
        mx, my = np.mean(ring, 0)
        away = math.dist((x, y), (mx, my))
        near = min(
            ring,
            key=lambda p: abs(
                math.remainder(
                    math.atan2(p[1] - my, p[0] - mx) - math.atan2(y - my, x - mx), math.tau
                )
            ),
        )
        return away < math.dist(near, (mx, my)) + 1.0

    def crowd(
        self,
        kinds: str,
        low: Spot,
        high: Spot,
        many: int,
        room: float = 0.5,
        lawns: Sequence[tuple[Spot, Spot]] = (),
    ) -> None:
        """People here and there in an oblong, wherever nothing stands and off the lawns named."""
        tries = 0
        while many and tries < 4000:
            tries += 1
            x, y = self.rng.uniform(low[0], high[0]), self.rng.uniform(low[1], high[1])
            if any(a[0] < x < b[0] and a[1] < y < b[1] for a, b in lawns):
                continue
            if self.free(x, y, room):
                self.someone(kinds, x, y, stray=0.0)
                many -= 1

    def someone(
        self, kinds: str, x: float, y: float, facing: float | None = None, stray: float = 0.6
    ) -> None:
        """Somebody of some kinds, on their way anywhere unless told."""
        kind = self.rng.choice(kinds.split())
        self.put(kind, x, y, self.rng.uniform(0, 360) if facing is None else facing, stray=stray)

    def fence(
        self, kind: str, a: Spot, b: Spot, gates: Iterable[float] = (), out: float | None = None
    ) -> None:
        """A fence from one spot to another in lengths of about half a plot, with gates in it as many metres along as told. It faces
        `out`, or to the right of its way. A hedge has gaps for gates."""
        run = np.subtract(b, a)
        long = float(np.hypot(*run))
        many = max(1, round(long / FENCE))
        held = {min(many - 1, max(0, math.floor(g / long * many))) for g in gates}
        if kind == "hedge":
            self.hedge(
                a, b, held if a[0] <= b[0] and a[1] <= b[1] else {many - 1 - k for k in held}
            )
            return
        facing = math.degrees(math.atan2(run[1], run[0])) - 90.0
        if out is not None and math.cos(math.radians(facing - out)) < 0:
            facing += 180.0
        fx, fy = way(facing)
        for k in range(many):
            x, y = np.add(a, run * (k + 0.5) / many)
            self.things.append(
                (
                    f"{kind}_gate_0" if k in held else f"{kind}_0",
                    float(x),
                    float(y),
                    facing,
                    0.0,
                    long / many / FENCE,
                )
            )
            if k in held and kind not in ("railings", "chains"):
                self.ground.line(
                    "earth", [(x - 1.4 * fx, y - 1.4 * fy), (x + 1.8 * fx, y + 1.8 * fy)], 0.8
                )

    def hedge(self, a: Spot, b: Spot, gaps: Iterable[int] = ()) -> None:
        """A clipped hedge along x or along y, with gaps in it."""
        many = max(1, round(math.dist(a, b) / FENCE))
        held = {g % many for g in gaps}
        along = "hedge_x" if abs(b[0] - a[0]) > abs(b[1] - a[1]) else "hedge_y"
        lo = (min(a[0], b[0]), min(a[1], b[1]))
        for k in range(many):
            if k not in held:
                x, y = (
                    (lo[0] + k * FENCE, lo[1]) if along == "hedge_x" else (lo[0], lo[1] + k * FENCE)
                )
                self.hedges.append((along, x, y))

    def tree(
        self, kind: str, x: float, y: float, size: float | None = None, stray: float = 0.0
    ) -> None:
        """A tree of one of some kinds."""
        one = self.rng.choice(kind.split())
        x, y = x + self.rng.uniform(-stray, stray), y + self.rng.uniform(-stray, stray)
        self.trees.append((one, x, y, (size or 1.0) * self.rng.uniform(0.92, 1.08)))

    def trees_along(
        self, kind: str, a: Spot, b: Spot, many: int, size: float | None = None, pits: bool = False
    ) -> None:
        """So many trees evenly along a line, each in a pit of bare earth where the ground is paved."""
        for k in range(many):
            x, y = np.add(a, np.subtract(b, a) * (k / max(many - 1, 1)))
            self.trees.append(
                (
                    self.rng.choice(kind.split()),
                    float(x),
                    float(y),
                    (size or 1.0) * self.rng.uniform(0.95, 1.05),
                )
            )
            if pits:
                self.pit(float(x), float(y))

    def pit(self, x: float, y: float) -> None:
        """Where a tree stands in paving: a square of earth between flat stones."""
        for stuff in ("arches", "setts_x", "setts_y"):
            self.ground.box(stuff, (x - 0.9, y - 0.9), (x + 0.9, y + 0.9), 0.2, off=True)
        self.ground.band("flags", (x - 1.15, y - 1.15), (x + 1.15, y + 1.15), 0.2, 0.42)
        self.ground.box("earth", (x - 0.8, y - 0.8), (x + 0.8, y + 0.8), 0.2)

    # Grounds ----------------------------------------------------------------------------------

    def street(self, a: Spot, b: Spot, half: float, gutters: bool = False) -> None:
        """A street of setts laid in courses across it, wetter and darker along its kerbs."""
        level = abs(b[0] - a[0]) > abs(b[1] - a[1])
        low, high = np.minimum(a, b), np.maximum(a, b)
        aside = np.array((0.0, half) if level else (half, 0.0))
        self.ground.box("setts_x" if level else "setts_y", tuple(low - aside), tuple(high + aside))
        if gutters:
            for s in (-1, 1):
                side = aside * (s * (half - 0.5) / half)
                self.ground.line("damp", [tuple(a + side), tuple(b + side)], 0.3)

    def streets(self) -> None:
        """All the streets of a town, crossing one another, with a row of long stones for their edge where the country begins."""
        a, b = LANES[0] - KERB, LANES[-1] + KERB
        for line in LANES:
            self.street((line, a), (line, b), KERB + 0.3, True)
            self.street((a, line), (b, line), KERB + 0.3, True)
        # The blocks' corners are round, so a crossing reaches further than its streets.
        for x in LANES:
            for y in LANES:
                reach = KERB + 3.0
                low, high = (
                    (max(a, x - reach), max(a, y - reach)),
                    (min(b, x + reach), min(b, y + reach)),
                )
                self.ground.box("setts_x", low, high)
                self.ground.box("damp", low, high, off=True)
        self.ground.band("flags", (a - 0.55, a - 0.55), (b + 0.55, b + 0.55), 0.6, 0.6)

    def lamps(
        self, kind: str, low: Spot, high: Spot, every: float = 16.0, aside: float = 0.55
    ) -> None:
        """Lamps along the kerbs round a block."""
        (x0, y0), (x1, y1) = low, high
        many = max(2, round((x1 - x0) / every))
        for k in range(many):
            u = (k + 0.5) / many
            for x, y, facing in (
                (x0 + (x1 - x0) * u, y0 + aside, UPPER_LEFT),
                (x0 + (x1 - x0) * u, y1 - aside, LOWER_RIGHT),
                (x0 + aside, y0 + (y1 - y0) * u, LOWER_LEFT),
                (x1 - aside, y0 + (y1 - y0) * u, UPPER_RIGHT),
            ):
                self.put(f"lamp_{kind}", x, y, facing)

    def walkers(
        self, kinds: str, low: Spot, high: Spot, many: int, walk: float = 1.15, reach: float = 0.55
    ) -> None:
        """People on the pavement round a block, most of them walking along it."""
        (x0, y0), (x1, y1) = low, high
        tries = 0
        while many and tries < 2000:
            tries += 1
            side, off = self.rng.randrange(4), walk + self.rng.uniform(-reach, reach)
            x, y = self.rng.uniform(x0 + 2, x1 - 2), self.rng.uniform(y0 + 2, y1 - 2)
            x, y = ((x, y0 + off), (x, y1 - off), (x0 + off, y), (x1 - off, y))[side]
            if not self.free(x, y, 0.25):
                continue
            along = self.rng.choice((0.0, 180.0)) + (0.0 if side < 2 else 90.0)
            facing = along if self.rng.random() < 0.8 else self.rng.uniform(0, 360)
            self.someone(kinds, x, y, facing, stray=0.0)
            many -= 1

    def block(self, low: Spot, high: Spot, corner: float = 3.0, walk: float = 2.1) -> None:
        """A block of a town with a pavement of flagstones all round it, a step above the street."""
        self.plats.append((low, high, corner))
        self.ground.band("flags", low, high, corner, walk)

    def island(self, low: Spot, high: Spot, corner: float = 0.8, edge: float = 0.5) -> None:
        """A piece of lawn in the paving, edged with flat stones."""
        for stuff in ("arches", "setts_x", "setts_y", "gravel", "flags"):
            self.ground.box(stuff, low, high, corner, off=True)
        self.ground.box("lawn", low, high, corner)
        self.ground.band(
            "flags",
            (low[0] - edge, low[1] - edge),
            (high[0] + edge, high[1] + edge),
            corner + edge,
            edge,
        )

    def dirt_lane(self, a: Spot, b: Spot, wide: float = 4.6) -> None:
        """A lane of trodden earth with two ruts and grass between them."""
        run = np.subtract(b, a)
        side = np.array((-run[1], run[0])) / np.hypot(*run)
        many = max(2, round(float(np.hypot(*run)) / 6))
        drift = [self.rng.uniform(-0.22, 0.22) for _ in range(many + 1)]
        drift[0] = drift[-1] = 0.0
        middle = [np.add(a, run * k / many) + side * drift[k] for k in range(many + 1)]
        for s in (-1, 1):
            self.ground.line(
                "earth", [tuple(p + side * s * 0.95) for p in middle], wide / 2 - 0.95 - 0.35
            )
            self.ground.line("damp", [tuple(p + side * s * 0.78) for p in middle], 0.24)

    def lanes(self, edges: Iterable[tuple[Spot, Spot]]) -> None:
        for a, b in edges:
            self.dirt_lane(a, b)

    def path(self, *points: Spot, half: float = 0.65) -> None:
        """A path people wore into the grass."""
        self.ground.line("earth", points, half)

    def every_edge(self) -> list[tuple[Spot, Spot]]:
        """The roads along every edge of the district's cells."""
        ends = list(itertools.pairwise(LANES))
        across = [((a, line), (b, line)) for line in LANES for a, b in ends]
        return across + [((line, a), (line, b)) for line in LANES for a, b in ends]

    def going(
        self,
        kind: str,
        lane: str,
        line: float,
        at: float,
        on: bool,
        aside: float = 1.15,
        look: int | None = None,
    ) -> None:
        """Somebody or something going along a road that runs along x or y, on the right of the way it goes: on as x or y grows, or
        back."""
        s = 1 if on else -1
        if lane == "x":
            self.put(kind, at, line + s * aside, 0.0 if on else 180.0, look)
        else:
            self.put(kind, line - s * aside, at, 90.0 if on else 270.0, look)

    def pond(
        self, at: Spot, half: tuple[float, float], turn: float = 0.0, wave: float = 0.12
    ) -> list[Spot]:
        """A pond of no regular shape."""
        c, s = way(turn)
        phases = [self.rng.uniform(0, math.tau) for _ in range(3)]
        ring = []
        for k in range(40):
            a = math.tau * k / 40
            r = 1 + wave * sum(math.sin((n + 2) * a + p) / (n + 1) for n, p in enumerate(phases))
            u, v = half[0] * r * math.cos(a), half[1] * r * math.sin(a)
            ring.append((at[0] + u * c - v * s, at[1] + u * s + v * c))
        self.ponds.append(ring)
        self.ground.shape(
            "earth", [(at[0] + (x - at[0]) * 1.07, at[1] + (y - at[1]) * 1.07) for x, y in ring]
        )
        return ring

    def as_dict(self, place: Spot) -> dict:
        """The district as the scene reads it, its corner at a place on the map."""

        def moved(x: float, y: float) -> list[float]:
            return [round(x + place[0], 3), round(y + place[1], 3)]

        return {
            "name": self.name,
            "at": list(place),
            "span": [-self.ground.margin, self.ground.span + 2 * self.ground.margin],
            "asphalt": self.asphalt,
            "shared": list(self.shared),
            "homes": [
                [h.model, *moved(h.x, h.y), round(h.front, 1), self.height(h.x, h.y)]
                for h in self.homes
            ],
            "things": [
                [name, *moved(x, y), round(a, 1), round(up + self.height(x, y), 3), round(s, 3)]
                for name, x, y, a, up, s in self.things
            ],
            "trees": [
                [name, *moved(x, y), round(s, 3), self.height(x, y)] for name, x, y, s in self.trees
            ],
            "hedges": [
                [name, *moved(x, y), self.height(x + 1, y + 1)] for name, x, y in self.hedges
            ],
            "plats": [[*moved(*a), *moved(*b), corner] for a, b, corner in self.plats],
            "ponds": [[[*moved(*p), self.height(*p)] for p in ring] for ring in self.ponds],
        }


LOOKS: dict[str, int] = {}
"""How many looks each kind of thing has, from the game's own tables."""


def learn(looks: dict[str, int]) -> None:
    LOOKS.update(looks)
