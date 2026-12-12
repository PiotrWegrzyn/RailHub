"""The ground animals are kept on, each a piece of landscape filling the fence round its hex under
the buildings and animals of its farm (railroads.ui.pixel.art.herds,
railroads.ui.pixel.art.sheep_farm), every blade of its grass drawn like the stalks of a field
(railroads.ui.pixel.art.stands.Patch): a flowering meadow with a pond for cattle, the short turf of
a hillside with stones in it for sheep, a yard scratched bare and strewn with straw and corn for
hens, and ground rooted up to mud and standing water for pigs.

Where a minor river runs through such a farm its ground lies in clumps instead, up to the river's
banks on either side (railroads.ui.pixel.farm_lands), and over the river where the farm's buildings
stand, under which it runs in a culvert. Spots and ways are given in art pixels on the ground from
the middle of the cell."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.art.painter import RGB, fineness, shade
from railroads.ui.pixel.art.parts import SCALE
from railroads.ui.pixel.art.stands import Floats, Mask, Patch
from railroads.ui.pixel.noise import noise

# How far the ground reaches from the middle of its cell towards each edge, in art pixels: to the
# fence round it.
REACH = (0.5 - FENCE_INSET) * PIXEL_CELL_WIDTH - 0.1
# How many art pixels of the picture all of it covers.
WHOLE = 2 * math.sqrt(3) * REACH**2 / 2
# How far a clump of the ground by a river reaches from its middle, in art pixels, how many of them
# differ, and how far inside the fence the ground of one is as its grass grows.
CLUMP = 1.9
CLUMPS = 8
DEEP_INSIDE = 6.0
# Grass from its foot to its tip: the meadow's, lush and grazed short, the sheep's turf, and what is
# left standing round a yard.
MEADOW: tuple[RGB, ...] = ((52, 86, 34), (88, 134, 50), (134, 178, 72), (176, 208, 100))
GRAZED: tuple[RGB, ...] = ((74, 110, 46), (116, 156, 64), (156, 190, 88))
TURF: tuple[RGB, ...] = ((84, 104, 58), (126, 146, 82), (166, 180, 112))
RANK: tuple[RGB, ...] = ((86, 106, 54), (128, 146, 76), (174, 182, 112))
BUTTERCUP: RGB = (246, 212, 62)
DAISY: RGB = (250, 248, 240)
CLOVER: RGB = (214, 132, 176)
SORREL: RGB = (176, 92, 66)
EARTH: RGB = (150, 118, 80)
MUD: RGB = (108, 78, 54)
WET: RGB = (74, 56, 44)
SCRATCHED: RGB = (186, 154, 106)
ROOTED: RGB = (126, 92, 62)
POOL: RGB = (122, 124, 120)
HEATHER: tuple[RGB, ...] = ((168, 108, 164), (196, 138, 188), (136, 84, 140))
STRAW: RGB = (222, 192, 118)
CORN: RGB = (244, 206, 84)
POND: RGB = (72, 108, 116)
SKY: RGB = (176, 206, 218)
REEDS: tuple[RGB, ...] = ((62, 84, 40), (104, 132, 60), (158, 172, 88))
STONE: RGB = (176, 172, 158)


class Pasture(Patch):
    """The ground of an animal farm as it is drawn, all of it or one clump."""

    def __init__(self, seed: int, clump: bool = False) -> None:
        tall = REACH / math.cos(math.pi / 6) / 2
        reach = (REACH + 0.6, tall + 0.8, tall + 0.4)
        if clump:
            reach = (CLUMP + 0.8, CLUMP / 2 + 1.0, CLUMP / 2 + 0.5)
        super().__init__(seed, fineness() / SCALE, reach)
        # How far off across the farm a clump is grown as, so no two are alike, in art pixels.
        self.away = (seed * 7.3 % 91, seed * 3.7 % 83) if clump else (0.0, 0.0)
        if clump:
            frayed = 0.9 * (self.noise(0.9, 30) - 0.5) + 0.5 * (self.noise(0.25, 2) - 0.5)
            share = np.clip((CLUMP - np.hypot(self.x, self.y) + frayed) * 1.6, 0, 1)
            self.land = share > 0.35
            self.alpha[:] = share * self.land
            self.inside = np.full(self.x.shape, DEEP_INSIDE, dtype=np.float32)
        else:
            half, high = self.x / 2, self.y * math.sqrt(3) / 2
            out = np.maximum(np.abs(self.x), np.maximum(np.abs(half + high), np.abs(half - high)))
            self.inside = REACH - out + 0.12 * (self.noise(0.25, 2) - 0.5)
            self.land = self.inside > 0
            self.alpha[:] = self.land
        # How bare of grass each spot is, from 0 to 1.
        self.bare = np.zeros(self.x.shape, dtype=np.float32)

    def noise(self, size: float, seed: int) -> Floats:
        across, down = self.away
        x, y = (self.x + across) / size, (self.y + down) / size
        return noise(x, y, 1.0, seed).astype(np.float32)

    def share(self, many: int) -> int:
        """As many of the `many` things lying about a whole farm as fall to this ground."""
        return round(many * float(self.land.sum()) / (WHOLE * self.k**2))

    def tread(self, trodden: Sequence[Trodden]) -> None:
        """Treads the grass off the ground where it is `trodden`."""
        fray = 0.9 * (self.noise(0.7, 31) - 0.5) + 0.6 * (self.noise(0.22, 32) - 0.5)
        for ground in trodden:
            share = np.zeros(self.x.shape, dtype=np.float32)
            for x, y, reach in ground.rounds:
                left, top = (
                    self.foot[0] + (x - 1.4 * reach) * self.k,
                    self.foot[1] + (y - 1.4 * reach) * self.k / 2,
                )
                box = (
                    slice(max(0, int(top)), max(0, int(top + 1.4 * reach * self.k) + 2)),
                    slice(max(0, int(left)), max(0, int(left + 2.8 * reach * self.k) + 2)),
                )
                out = np.hypot(self.x[box] - x, self.y[box] - y) / reach
                share[box] = np.maximum(
                    share[box], np.clip((1 - out) * 2.6 + 1.5 * fray[box], 0, 1)
                )
            self.lay_bare(ground.share * share, *SOILS[ground.surface])

    def litter(self, colour: RGB, many: int, long: float, at: Mask) -> None:
        """Strews `many` straws of `colour`, up to `long` art pixels long, over the spots `at`."""
        rows, cols = np.nonzero(at)
        if not len(rows):
            return
        picked = self.rng.integers(len(rows), size=many)
        turns, tones = self.rng.uniform(0, math.pi, many), self.rng.uniform(0.75, 1.15, many)
        steps = max(2, round(long * self.k))
        for n, (row, col) in enumerate(
            zip(rows[picked].tolist(), cols[picked].tolist(), strict=True)
        ):
            reach = np.arange(steps) * self.rng.uniform(0.5, 1.0)
            y = np.rint(row + reach * math.sin(turns[n]) / 2).astype(np.int64)
            x = np.rint(col + reach * math.cos(turns[n])).astype(np.int64)
            ok = (y >= 0) & (y < self.x.shape[0]) & (x >= 0) & (x < self.x.shape[1])
            self.rgb[y[ok], x[ok]] = np.asarray(colour, np.float32) * tones[n]

    def cover(self, colours: Floats, share: Floats) -> None:
        """Lays ground of `colours` over what lies there, as much of it as `share` says."""
        self.rgb += (colours - self.rgb) * np.clip(share, 0, 1)[..., None]

    def lay_bare(self, share: Floats, soil: RGB = EARTH, size: float = 0.3) -> None:
        """Treads the grass off the ground down to `soil`, as far as `share` says."""
        self.cover(self.earth(soil, size), share)
        self.bare = np.maximum(self.bare, share)

    def grow(
        self,
        ramp: Sequence[RGB],
        tall: Floats,
        thick: Floats | float,
        light: Floats | float = 1.0,
        nod: float = 0.1,
    ) -> None:
        """Grass in the colours of `ramp` standing `tall` art pixels high and `thick` on the ground
        wherever it is not bare."""
        here = self.land & (self.random() < thick * (1 - self.bare) ** 1.4)
        uneven = 0.6 + 0.8 * self.random()
        high = np.where(here, np.maximum(tall * self.k * uneven, 1), 0)
        lit = np.broadcast_to(light, here.shape) * (0.9 + 0.22 * self.random())
        self.stalks(here, high, lit, ramp, nod * self.k)

    def pond(self, x: float, y: float, across: float, down: float) -> Mask:
        """A pond round a spot, its water deep in the middle and shining where the sky is in it, its
        rim trodden to mud where the herd comes down to drink; gives back where reeds may stand."""
        turn = np.arctan2((self.y - y) / down, (self.x - x) / across)
        wave = 0.12 * np.sin(2 * turn + 1.1) + 0.07 * np.sin(3 * turn + 0.4)
        out = np.hypot((self.x - x) / across, (self.y - y) / down) - wave
        out += 0.1 * (self.noise(0.5, 33) - 0.5)
        self.lay_bare(np.clip((1.34 - out) * 4, 0, 1), MUD)
        shine = np.clip(1.6 * self.noise(1.7, 34) - 0.5 + 0.5 * (0.6 - out), 0, 1)
        ripple = 0.95 + 0.1 * np.sin(self.y * 9 + 3 * self.noise(0.8, 35))
        deep = np.asarray(POND, np.float32) * (1.08 - 0.3 * np.clip(1 - out, 0, 1))[..., None]
        water = deep + (np.asarray(SKY, np.float32) - deep) * (0.85 * shine)[..., None]
        self.cover(water * ripple[..., None], np.clip((1 - out) * 14, 0, 1))
        self.bare = np.where(out < 1.05, 1.0, self.bare).astype(np.float32)
        return (out > 0.94) & (out < 1.2)

    def stones(self, spots: Sequence[tuple[float, float, float]]) -> None:
        """Grey stones lying in the turf, each at a spot and so many art pixels across."""
        for x, y, size in spots:
            out = np.hypot((self.x - x) / size, (self.y - y) / (size * 1.2))
            out += 0.5 * (self.noise(size * 0.8, 36) - 0.5)
            up = np.clip((1 - out) * 5, 0, 1)
            lit = 0.92 + 0.5 * np.clip((x - self.x + (y - self.y) * 0.8) / size, -0.6, 0.6)
            grain = 0.9 + 0.2 * self.noise(0.1, 37)
            shadow = np.clip(
                (
                    1.1
                    - np.hypot(
                        (self.x - x - 0.35 * size) / size, (self.y - y - 0.2 * size) / (size * 1.2)
                    )
                )
                * 4,
                0,
                1,
            )
            self.rgb *= (1 - 0.45 * shadow * (1 - up))[..., None]
            self.cover(np.asarray(STONE, np.float32) * (lit * grain)[..., None], up)
            self.bare = np.maximum(self.bare, up)


@dataclass(frozen=True)
class Trodden:
    """Ground the animals tread bare: the rounds of it, each where its middle lies and how many art
    pixels it reaches from there, what shows where the grass is gone (SOILS), and how fully it
    is."""

    rounds: tuple[tuple[float, float, float], ...]
    surface: str
    share: float = 1.0


# The ground showing where the grass is gone, and how big its clods are, in art pixels.
SOILS: dict[str, tuple[RGB, float]] = {
    "earth": (EARTH, 0.3),
    "mud": (MUD, 0.18),
    "gravel": ((176, 164, 142), 0.12),
    "sand": ((214, 190, 138), 0.2),
}


def meadow(
    field: Pasture,
    trodden: Sequence[Trodden] = (),
    pond: tuple[float, float, float, float] | None = None,
) -> None:
    """A cattle pasture: deep grass full of buttercups, daisies, clover and sorrel, grazed short in
    broad patches and `trodden` along the herd's ways, with a `pond` in it if given, the spot of its
    middle and how far it reaches across and down, and reeds along its far side."""
    short = _grassed(field, MEADOW[0], GRAZED[0])
    field.tread(trodden)
    reeds = np.zeros(field.x.shape, dtype=bool)
    if pond is not None:
        _, y, _, down = pond
        reeds = field.pond(*pond) & (field.y < y + 0.1 * down) & (field.random() < 0.16)
    light = 1.02 + 0.3 * (field.noise(4.6, 45) - 0.5)
    field.grow(GRAZED, 0.09 + 0.05 * (1 - short), 0.42 * short, light + 0.04, 0.06)
    field.grow(MEADOW, 0.28 - 0.16 * short, 0.4 * (1 - short), light, 0.1)
    tall = np.where(reeds, 0.62 * field.k * (0.6 + 0.6 * field.random()), 0)
    field.stalks(reeds, tall, 0.9 + 0.2 * field.random(), REEDS, 0.12 * field.k)
    green = field.land & (field.bare < 0.25)
    drifts = green & (field.noise(1.4, 46) > 0.55)
    field.fleck((BUTTERCUP, BUTTERCUP, DAISY), field.share(620), drifts, 0.2)
    field.fleck((DAISY, CLOVER, BUTTERCUP, SORREL), field.share(380), green, 0.22)


def hillside(field: Pasture, trodden: Sequence[Trodden] = ()) -> None:
    """A sheep run: turf nibbled short and pale with rank grass and heather left in patches of it,
    grey stones lying about, `trodden` at its gates."""
    rank = 1 - _grassed(field, TURF[0], TURF[0])
    field.tread(trodden)
    rows, cols = np.nonzero(field.land & (field.inside > 1))
    picked = field.rng.integers(len(rows), size=max(1, field.share(26)))
    spots = zip(field.x[rows, cols][picked], field.y[rows, cols][picked], strict=True)
    field.stones([(float(x), float(y), field.rng.uniform(0.14, 0.34)) for x, y in spots])
    light = 1.0 + 0.26 * (field.noise(3.8, 47) - 0.5)
    field.grow(TURF, 0.08, 0.45, light, 0.05)
    field.grow(RANK, 0.2, 0.24 * np.clip(rank - 0.3, 0, 1), light, 0.12)
    green = field.land & (field.bare < 0.25)
    heath = green & (field.noise(1.6, 48) > 0.6)
    field.fleck(HEATHER, field.share(1700), heath, 0.18)
    field.fleck((DAISY, BUTTERCUP), field.share(160), green, 0.1)


def hen_yard(field: Pasture, trodden: Sequence[Trodden] = ()) -> None:
    """A yard hens have the run of: earth scratched bare, strewn with straw and scattered corn, its
    grass left standing only in tufts and along the fence."""
    _grassed(field, MEADOW[0], GRAZED[0])
    away = np.clip((field.inside - 0.9) / 1.6, 0, 1)
    patches = np.clip((field.noise(1.9, 49) * 0.7 + field.noise(0.5, 50) * 0.3 - 0.36) * 5, 0, 1)
    field.lay_bare(away * np.clip(0.42 + 0.7 * patches, 0, 1), SCRATCHED, 0.22)
    field.tread(trodden)
    scratches = np.clip((field.noise(0.16, 51) - 0.6) * 6, 0, 1) * away
    field.cover(field.earth(shade(SCRATCHED, 0.82), 0.1), 0.5 * scratches * field.bare)
    strewn = field.land & (field.bare > 0.4) & (field.noise(1.1, 52) > 0.4)
    field.litter(STRAW, field.share(2600), 0.22, strewn)
    field.grow(MEADOW, 0.18, 0.36, 1.0, 0.1)
    fed = field.land & (field.bare > 0.5) & (field.noise(0.9, 53) > 0.5)
    field.fleck((CORN,), field.share(1500), fed, 0.02)
    field.fleck((BUTTERCUP, DAISY), field.share(160), field.land & (field.bare < 0.2), 0.2)


def pig_ground(field: Pasture, trodden: Sequence[Trodden] = ()) -> None:
    """Ground pigs have rooted up: brown earth turned over in clods, mud shining wet where they lie,
    pools of water standing in it, and grass left only along the fences."""
    _grassed(field, MEADOW[0], GRAZED[0])
    rooted = np.clip((field.inside - 0.5) / 1.2, 0, 1)
    turf = np.clip((field.noise(2.2, 54) * 0.7 + field.noise(0.6, 55) * 0.3 - 0.6) * 7, 0, 1)
    field.lay_bare(rooted * (1 - 0.9 * turf), ROOTED, 0.2)
    field.tread(trodden)
    clods = field.noise(0.13, 56)
    tone = 0.74 + 0.52 * clods
    field.rgb *= (1 + (tone - 1) * field.bare)[..., None]
    wet = np.clip((field.noise(1.5, 57) * 0.75 + field.noise(0.4, 58) * 0.25 - 0.56) * 7, 0, 1)
    wet *= field.bare * np.clip((field.inside - 1.5) / 1.5, 0, 1)
    field.cover(np.asarray(WET, np.float32) * (0.9 + 0.3 * clods)[..., None], 0.8 * wet)
    pools = np.clip((wet * field.noise(0.55, 59) - 0.52) * 12, 0, 1)
    shine = np.asarray(POOL, np.float32) * (0.82 + 0.4 * field.noise(0.8, 60))[..., None]
    field.cover(shine, pools)
    field.litter(STRAW, field.share(420), 0.2, field.land & (field.bare > 0.5))
    field.grow(MEADOW, 0.2, 0.4, 0.98, 0.1)
    grassy = field.land & (field.bare < 0.2)
    field.fleck((BUTTERCUP, DAISY, SORREL), field.share(130), grassy, 0.2)


def _grassed(field: Pasture, lush: RGB, short: RGB) -> Floats:
    """The ground under grass, `lush` or cropped `short`; gives back how short it is everywhere."""
    grown = field.noise(3.2, 41) * 0.6 + field.noise(1.1, 42) * 0.4
    cropped = np.clip((grown - 0.46) * 6, 0, 1)
    deep = np.asarray(lush, np.float32) * (0.9 + 0.3 * field.noise(0.6, 43))[..., None]
    low = np.asarray(short, np.float32) * (0.9 + 0.3 * field.noise(0.6, 44))[..., None]
    field.rgb[:] = deep + (low - deep) * cropped[..., None]
    return cropped
