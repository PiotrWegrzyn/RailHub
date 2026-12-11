"""The wheat fields of farms, each a model filling the fence round its hex before the farmyard
(railroads.ui.pixel.scenery): a stand of ripe wheat as tall as the farm's people, every stalk of it
drawn from its foot to its ear, ploughed in lands with a furrow between them along an edge of the
hex, with poppies and cornflowers at its edges. In some fields the harvest has begun: the lands cut
so far are stubble with the sheaves stood in stooks along them, and reapers work at the edge of the
wheat still standing. One field in a great many has crop circles pressed into it overnight
(railroads.ui.building_spots.EASTER_EGG_ODDS), and the wheat of a field a minor river runs through
stands in tufts (TUFTS) along its rows on both the river's banks.

A field is worked out at once for all its pixels, a slice of the stalks at a time from the ground
up: at any pixel the slice furthest up belongs to the stalk nearest the viewer."""

import math
import random
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

import numpy as np
import numpy.typing as npt
from PIL import Image

from railroads.ui.building_spots import FARMSTEAD_HEADLAND, FARMSTEAD_OUT
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.art.fillers import _fill_paste, _fill_person
from railroads.ui.pixel.art.groves import M, _metres
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.ground_palette import ROW_TURNS
from railroads.ui.pixel.noise import noise

type Floats = npt.NDArray[np.float32]
type Mask = npt.NDArray[np.bool_]

# How far a field reaches from the middle of its cell towards each edge, in art pixels, up to the
# fence and the farmyard, and how far its edge frays.
REACH = (0.5 - FENCE_INSET) * PIXEL_CELL_WIDTH - 0.6
BACK = (FARMSTEAD_OUT - FARMSTEAD_HEADLAND) * PIXEL_CELL_WIDTH - 0.5
FRAY = 0.2
# How tall wheat stands and how far its ears nod in the wind, in art pixels, and how tall stubble.
TALL = 0.56
NOD = 0.14
STUBBLE = 0.07
# How many lands it is ploughed in either side of the one in the middle, how wide each is and the
# furrows between them, in art pixels on the ground, how many rows the wheat of each is sown in and
# how far apart the rows of its stubble are.
LANDS = 3
LAND = 3.6
FURROW = 0.12
SOWN = 4
DRILL = 0.42
# How many stalks of a hundred spots on the ground.
THICK = 0.34
# Wheat from the foot of its stalks to its ears, stubble and the soil between it.
STALKS: tuple[RGB, ...] = (
    (104, 76, 38),
    (150, 110, 52),
    (194, 150, 72),
    (224, 180, 90),
    (246, 214, 130),
)
# Straw shaded from the light turns warmer, not greyer: how much each of its colours dims with it.
WARMTH = np.array((0.8, 1.0, 1.35), dtype=np.float32)
STRAW: RGB = (232, 206, 142)
SOIL: RGB = (172, 138, 90)
SHEAF: RGB = (232, 198, 112)
POPPY: RGB = (206, 50, 38)
CORNFLOWER: RGB = (86, 108, 196)


@dataclass(frozen=True)
class WheatLook:
    """One look of a wheat field: how likely a field is to show it against the others, which way
    its lands run (ROW_TURNS), how many of them are cut, from the front of the field back, whether
    reapers are at work, and whether crop circles are pressed into it."""

    share: float
    way: int
    cut: int = 0
    reapers: bool = False
    circled: bool = False


WHEAT_LOOKS = (
    WheatLook(3, 0),
    WheatLook(3, 1),
    WheatLook(1, 0, 2, True),
    WheatLook(1, 1, 3),
    WheatLook(1, 1, 1, True),
    WheatLook(1, 0, 1),
)


# Crop circles: circles and rings, each (how far along a line across the field its middle lies, its
# inside radius, its outside radius), joined by paths (from, to, half width) along that line, in art
# pixels on the ground round a point CIRCLES_DOWN down from the middle of the cell. The wheat of
# their field stands CIRCLED_TALL as tall as other wheat, so they show over it, and lies pressed flat
# in them, pale and combed round each middle in SPOKES streaks.
CIRCLES = (
    (0.0, 0.0, 2.3),
    (0.0, 3.6, 4.9),
    (8.4, 0.0, 1.5),
    (-7.7, 0.0, 0.7),
    (-7.7, 1.5, 2.5),
    (11.0, 0.0, 0.7),
)
PATHS = ((2.3, 11.0, 0.45), (-7.7, -2.3, 0.45))
CIRCLES_DOWN = 2.2
CIRCLED_TALL = 0.6
PRESSED: RGB = (250, 234, 176)
SPOKES = 14


# Where a minor river runs through a farm its wheat stands in tufts along the rows of a field
# (railroads.ui.pixel.wheat), each TUFT_LONG art pixels of a row, thinning out over TUFT_FRAY at
# either end and bare of soil there, so that where two meet they grow into each other, grown as at
# each of TUFTS in a whole field: in which row, from its middle towards the front, and how far along
# it.
ROW = LAND / SOWN
TUFT_LONG = 4.0
TUFT_FRAY = 1.3
TUFTS = ((-3, -5.0), (2, -2.0), (5, 3.0), (-6, 4.0), (0, 6.0), (7, 0.0), (-2, 1.0), (3, -7.0))


def on_rows(along: Floats, across: Floats, way: int) -> tuple[Floats, Floats]:
    """Where on the ground, in art pixels from the middle of the cell, points `along` a field's
    rows and `across` them towards the front of the field lie, the rows running `way`."""
    turn = ROW_TURNS[way]
    ax, ay = math.cos(turn), math.sin(turn)
    sign = -1 if way else 1
    return along * ax - across * ay * sign, along * ay + across * ax * sign


def field_room(x: Floats, y: Floats) -> Floats:
    """How far inside the edge of a field points (`x`, `y`) art pixels on the ground from the
    middle of its cell lie, below 0 outside it."""
    half, high = x / 2, y * math.sqrt(3) / 2
    out = np.maximum(np.abs(x), np.maximum(np.abs(half + high), np.abs(half - high)))
    return np.minimum(REACH - out, y + BACK)


class _Field:
    """The ground of a field, a spot to each pixel of its picture, and its picture as it grows."""

    def __init__(self, look: WheatLook, seed: int, tuft: tuple[int, float] | None = None) -> None:
        self.k = k = fineness()
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        wide = math.ceil((REACH + 1.5) * k)
        up, down = (
            math.ceil((BACK / 2 + 1.5) * k),
            math.ceil((REACH / math.cos(math.pi / 6) / 2 + 1) * k),
        )
        self.foot = (wide, up)
        yy, xx = np.mgrid[-up:down, -wide:wide].astype(np.float32) + 0.5
        self.x, self.y = xx / k, 2 * yy / k
        self.rgb = np.zeros((*xx.shape, 3), dtype=np.float32)
        self.alpha = np.zeros(xx.shape, dtype=np.float32)
        turn = ROW_TURNS[look.way]
        self.along = self.x * math.cos(turn) + self.y * math.sin(turn)
        self.across = self.y * math.cos(turn) - self.x * math.sin(turn)
        if look.way:
            self.across = -self.across
        fray = (self.noise(0.9, 1) - 0.5) * 2 * FRAY + (self.noise(0.2, 2) - 0.5) * FRAY
        self.inside = field_room(self.x, self.y) + fray
        self.thick = np.ones(self.x.shape, dtype=np.float32)
        land = self.across / LAND + 0.5
        self.land = np.clip(np.floor(land), -LANDS, LANDS).astype(np.int64)
        off = np.clip(land - self.land, 0, 1)
        self.from_furrow = np.minimum(off, 1 - off) * LAND
        self.in_row = (off * SOWN) % 1
        cut = self.land > LANDS - look.cut
        self.field = sown = self.inside > 0
        if tuft is not None:
            row, middle = tuft
            ends = TUFT_LONG / 2 - np.abs(self.along - middle)
            self.thick = np.clip(ends / TUFT_FRAY, 0, 1)
            sown = (ends > 0) & (np.abs(self.across - (row + 0.5) * ROW) < ROW * 0.56)
            self.field = sown & (ends > TUFT_FRAY * (0.8 + 0.4 * self.noise(0.25, 8)))
        self.stubble = self.field & cut
        self.pressed, self.combed = self._circles() if look.circled else (cut & False, self.x)
        self.wheat = sown & ~cut & (self.from_furrow > FURROW) & ~self.pressed
        self.tall = TALL * (CIRCLED_TALL if look.circled else 1.0)
        self.waves = 1.0 if tuft is None else 0.0

    def _circles(self) -> tuple[Mask, Floats]:
        """Where crop circles press the wheat flat, and how the stalks pressed there lie, from 0 to
        1: combed round each circle's middle and along each path."""
        x, y = self.x, self.y - CIRCLES_DOWN
        flat = np.zeros(x.shape, dtype=bool)
        lay = np.zeros(x.shape, dtype=np.float32)
        for middle, inner, outer in CIRCLES:
            out = np.hypot(x - middle, y)
            inside = (out >= inner) & (out < outer) & ~flat
            lay[inside] = np.sin(np.arctan2(y, x - middle) * SPOKES + out * 4)[inside]
            flat |= inside
        for start, end, half in PATHS:
            inside = (np.abs(y) < half) & (x >= start) & (x <= end) & ~flat
            lay[inside] = np.sin(y * 9)[inside]
            flat |= inside
        return flat & self.field, 0.5 + 0.5 * lay

    def wind(self) -> Floats:
        """How far the wheat leans into the light where the wind runs through it, from 0 to 1, in
        long waves across the field."""
        broad = noise(self.x / 9, self.y / 4.5, 1.0, self.seed + 4)
        return (0.7 * broad + 0.3 * noise(self.x / 3.4, self.y / 1.8, 1.0, self.seed + 7)).astype(
            np.float32
        )

    def noise(self, size: float, seed: int) -> Floats:
        """Noise over the ground varying over `size` art pixels."""
        return noise(self.x / size, self.y / size, 1.0, seed).astype(np.float32)

    def random(self) -> Floats:
        return self.rng.random(self.x.shape, dtype=np.float32)

    def lay_ground(self) -> None:
        """The soil the field stands on, paler where it is stubble, and the shade the standing wheat
        throws to its right on the stubble and the grass beside it."""
        rows = np.abs((self.across / DRILL) % 1 - 0.5) * 2
        straw = np.clip(1.5 * rows - 0.35 + (self.random() - 0.5) * 0.7, 0, 1)[..., None]
        bare = np.asarray(SOIL, np.float32) * (0.86 + 0.28 * self.noise(0.5, 3))[..., None]
        stubble = bare + (np.asarray(STRAW, np.float32) * 0.94 - bare) * straw
        dark = np.asarray(STALKS[0], np.float32) * (0.8 + 0.3 * self.random())[..., None]
        self.rgb[:] = np.where(self.stubble[..., None], stubble, dark)
        lying = np.asarray(PRESSED, np.float32) * (0.82 + 0.2 * self.combed)[..., None]
        self.rgb[self.pressed] = lying[self.pressed]
        self.alpha[:] = self.field
        step = round(0.5 * self.k)
        shade_on = np.zeros(self.field.shape, dtype=np.float32)
        for n in range(1, step + 1):
            moved = np.roll(self.wheat, (n // 4, n), axis=(0, 1))
            shade_on = np.maximum(shade_on, moved * (1 - 0.6 * n / step))
        shade_on *= ~self.wheat
        self.rgb *= (1 - 0.4 * shade_on)[..., None]
        grass = ~self.field & (shade_on > 0)
        self.rgb[grass] = (20, 26, 16)
        self.alpha[grass] = 0.34 * shade_on[grass]

    def grow(self) -> None:
        """Stands the stubble and the wheat on the ground, a slice up at a time."""
        wave = (self.wind() - 0.5) * self.waves
        ripple = noise(self.along / 1.9, self.across / 0.6, 1.0, self.seed + 5) - 0.5
        uneven = 0.86 + 0.22 * self.noise(0.45, 6) + 0.12 * self.random()
        edge = np.clip((self.from_furrow - FURROW) / 0.3, 0, 1)
        crest = np.sin(np.pi * self.in_row)
        tall = self.tall * self.k * uneven * (0.84 + 0.16 * edge) * (0.82 + 0.18 * crest)
        tall *= 1 + 0.2 * wave
        light = 1.05 + 0.3 * wave + 0.16 * ripple + 0.2 * (0.45 - self.in_row)
        light += 0.26 * (self.random() - 0.5)
        thick = THICK * (0.45 + 0.55 * np.sqrt(crest)) * self.thick
        wheat = self.wheat & (self.random() < thick)
        self._stand(wheat, np.where(wheat, tall, 0), light, STALKS, NOD * self.k)
        rows = np.abs((self.across / DRILL) % 1 - 0.5) < 0.2
        short = self.stubble & rows & (self.random() < 0.3)
        low = STUBBLE * self.k * (0.6 + 0.7 * self.random())
        straw = (shade(STRAW, 0.72), STRAW, shade(STRAW, 1.08))
        self._stand(short, np.where(short, low, 0), 0.9 + 0.2 * self.random(), straw, 0)

    def _stand(
        self, rooted: Mask, tall: Floats, light: Floats, ramp: tuple[RGB, ...], nod: float
    ) -> None:
        """Stands a stalk on every pixel `rooted`, `tall` pixels high, coloured by `ramp` from foot
        to tip and lit by `light`, its tip `nod` pixels aside and its ear twice as thick."""
        colours = np.asarray(ramp, dtype=np.float32)
        rows, cols = np.nonzero(rooted)
        order = np.argsort(rows, kind="stable")
        rows, cols = rows[order], cols[order]
        high, bright = tall[rows, cols], light[rows, cols]
        width = rooted.shape[1]
        for up in range(math.ceil(float(high.max(initial=0))) + 1):
            here = high >= up
            part = up / np.maximum(high[here], 1)
            at = part * (len(ramp) - 1)
            low = np.minimum(at.astype(np.int64), len(ramp) - 2)
            colour = colours[low] + (colours[low + 1] - colours[low]) * (at - low)[:, None]
            colour = colour * bright[here][:, None] ** WARMTH
            y = rows[here] - up
            x = cols[here] + np.rint(nod * part**2).astype(np.int64)
            ear = part > 0.66
            for aside, dim, those in ((1, 0.8, ear), (0, 1.0, np.ones(len(x), dtype=bool))):
                ok = those & (y >= 0) & (x + aside >= 0) & (x + aside < width)
                self.rgb[y[ok], x[ok] + aside] = colour[ok] * dim
                self.alpha[y[ok], x[ok] + aside] = 1

    def flower(self, rng: random.Random) -> None:
        """Poppies and cornflowers along the edges of the field, where no seed was sown."""
        edge = self.wheat & (self.inside < 0.55) & (self.inside > 0.1)
        rows, cols = np.nonzero(edge)
        if not len(rows):
            return
        size = max(1, round(self.k / 11))
        for n in range(90):
            at = rng.randrange(len(rows))
            y, x = rows[at] - round(rng.uniform(0.5, 1.0) * TALL * self.k), cols[at]
            colour = np.asarray(POPPY if n % 3 else CORNFLOWER, np.float32)
            self.rgb[y : y + size, x : x + size] = colour * rng.uniform(0.85, 1.2)
            self.alpha[y : y + size, x : x + size] = 1
            self.rgb[y + size - 1, x : x + size] = colour * 0.7

    def picture(self) -> Sprite:
        pixels = np.concatenate([np.clip(self.rgb, 0, 255), self.alpha[..., None] * 255], axis=-1)
        return Sprite(Image.fromarray(np.rint(pixels).astype(np.uint8), "RGBA"), self.foot)


def wheat_field(look: int) -> Sprite:
    """A field of wheat in one of WHEAT_LOOKS, standing round the middle of its cell."""
    return _grown(WHEAT_LOOKS[look], 900 + look)


def _grown(shown: WheatLook, seed: int) -> Sprite:
    """A field as `shown`, everything left to chance in it picked by `seed`."""
    field = _Field(shown, seed)
    field.lay_ground()
    field.grow()
    rng = random.Random(seed + 20)
    field.flower(rng)
    grown = field.picture()
    if shown.circled:
        return grown
    for x, y, thing in sorted(_on_stubble(field, shown, rng), key=lambda one: one[1]):
        _fill_paste(
            grown.image, thing, field.foot[0] + x * field.k, field.foot[1] + y / 2 * field.k
        )
    return grown


def _on_stubble(
    field: _Field, look: WheatLook, rng: random.Random
) -> list[tuple[float, float, Sprite]]:
    """What stands on the stubble of a field: stooks in a row along the middle of every land cut,
    and reapers at the edge of the wheat if they are at work; each with where it stands from the
    middle of the cell, in art pixels on the ground."""
    if not look.cut:
        return []
    lands = range(LANDS - look.cut + 1, LANDS + 1)
    things = []
    for land in lands:
        off = (land + 0.14) * LAND
        for step in range(-8, 9):
            along = (step + 0.5 * (land % 2)) * 2.6 + rng.uniform(-0.15, 0.15)
            x, y = on_rows(along, off, look.way)
            if field_room(x, y) > 1.3:
                things.append((x, y, _metres(partial(_stook, rng.randrange(1000)))))
    if look.reapers:
        off = lands[0] * LAND - 0.33 * LAND
        for n, along in enumerate((-3.4, -0.2, 3.1)):
            x, y = on_rows(along, off, look.way)
            things.append((x, y, _metres(partial(_harvester, 940 + n, n < 2))))
    return things


def _stook(seed: int) -> Sprite:
    """A stook: sheaves of wheat stood up in two rows leaning on each other, ears together at the
    top, each tied round its middle."""
    rng = random.Random(seed)
    p = Painter(8, 8, (4, 6))
    p.blob(-0.9 * M, -0.35 * M, 2.0 * M, 0.5 * M, (24, 22, 14), 84)
    sheaves = [(-0.75, -0.3), (0.0, -0.36), (0.75, -0.3), (-0.5, 0.25), (0.3, 0.3), (0.95, 0.2)]
    for x, y in sheaves:
        lean = -x * 0.42
        for n in range(15):
            spread = (n / 7 - 1) * rng.uniform(0.8, 1.1)
            tone = shade(SHEAF, 1.05 - 0.2 * spread - 0.1 * x + rng.uniform(-0.12, 0.12))
            foot = ((x + 0.36 * spread) * M, (y / 2 + 0.08 * rng.random()) * M)
            tied = ((x + lean * 0.6 + 0.16 * spread) * M, (y / 2 - 1.15) * M)
            ear = ((x + lean + 0.42 * spread) * M, (y / 2 - rng.uniform(1.75, 2.1)) * M)
            _bar(
                p,
                foot,
                tied,
                0.13 * M,
                (round(tone[0] * 0.84), round(tone[1] * 0.74), round(tone[2] * 0.66)),
            )
            _bar(p, tied, ear, 0.14 * M, tone)
            p.blob(
                ear[0] - 0.09 * M,
                ear[1] - 0.12 * M,
                ear[0] + 0.09 * M,
                ear[1] + 0.12 * M,
                shade(tone, 1.1),
            )
        band = (y / 2 - 1.15) * M
        _bar(
            p,
            ((x + lean * 0.6 - 0.18) * M, band),
            ((x + lean * 0.6 + 0.18) * M, band),
            0.1 * M,
            (150, 112, 56),
        )
    return p.sprite()


def _harvester(seed: int, reaps: bool) -> Sprite:
    """A man mowing with his scythe, or a woman binding a sheaf."""
    rng = random.Random(seed)
    person = _fill_person(0, 0, rng, "man" if reaps else "woman").sprite
    if not reaps:
        return person
    p = Painter(8, 6, (4, 5))
    _bar(p, (0.35 * M, -1.25 * M), (-0.95 * M, -0.12 * M), 0.07 * M, (126, 94, 60))
    blade = [(-0.95, -0.14), (-0.5, 0.06), (0.1, 0.12), (-0.45, 0.16), (-1.0, 0.0)]
    p.polygon([(x * M, y * M) for x, y in blade], (196, 202, 206))
    scythe = p.sprite()
    picture = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    _fill_paste(picture, person, 48, 72)
    _fill_paste(picture, scythe, 48, 72)
    return Sprite(picture, (48, 72))


def wheat_tuft(index: int) -> Sprite:
    """One of TUFTS of wheat, standing round the middle of its stretch of a row."""
    row, along = TUFTS[index]
    field = _Field(WHEAT_LOOKS[0], 900, (row, along))
    field.lay_ground()
    field.grow()
    image = field.picture().image
    left, top, right, bottom = image.getbbox() or (0, 0, 1, 1)
    x, y = on_rows(along, (row + 0.5) * ROW, WHEAT_LOOKS[0].way)
    foot = (
        field.foot[0] + round(x * field.k) - left,
        field.foot[1] + round(y * TILT * field.k) - top,
    )
    return Sprite(image.crop((left, top, right, bottom)), foot)


def circled_field() -> Sprite:
    """A field of wheat with crop circles pressed into it."""
    return _grown(WheatLook(0, 0, circled=True), 915)


# Every sprite of the fields, by name: the looks a field shows, the one with crop circles and the
# tufts of a field a river runs through.
CIRCLED = "wheat_circles"
WHEAT: dict[str, Callable[[], Sprite]] = {
    **{f"wheat_field_{n}": partial(wheat_field, n) for n in range(len(WHEAT_LOOKS))},
    CIRCLED: circled_field,
    **{f"wheat_tuft_{n}": partial(wheat_tuft, n) for n in range(len(TUFTS))},
}
